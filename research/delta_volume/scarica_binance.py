#!/usr/bin/env python3
"""Serie al minuto del delta volume BTCUSDT (Binance PERP USD-M e SPOT) da data.binance.vision.

Uso:
    python3 -I research/delta_volume/scarica_binance.py            # scarica (riprende) + costruisce + controlli
    python3 -I research/delta_volume/scarica_binance.py --solo-qc  # rifà solo i controlli sui file già costruiti

Fonte: klines 1m pubblici (mensili; per i mesi non ancora pubblicati i giornalieri fino a ieri UTC).
Ogni zip viene verificato con il suo .CHECKSUM (SHA256) quando disponibile; i file già presenti e
verificati non vengono riscaricati (ripresa). Nessuna chiave, User-Agent standard di urllib.

Delta (USD) = 2 * taker_buy_quote - quote_volume  (come "Delta Volume" di TradingView).
Dal 2025 i klines spot hanno open_time in microsecondi: normalizzati a millisecondi.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

BASE = "https://data.binance.vision/data"
QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, "dati")
RAW = os.path.join(DATI, "raw")
INIZIO = dt.date(2020, 1, 1)
MERCATI = {
    "perp": "futures/um",
    "spot": "spot",
}
COLONNE = ["open_time", "open", "high", "low", "close", "volume", "close_time",
           "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def http_get(url, tentativi=4):
    """Ritorna i byte, oppure None se 404. Solleva dopo tentativi falliti."""
    for i in range(tentativi):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:  # rete
            err = e
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"download fallito {url}: {err}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def scarica(mercato, freq, nome):
    """Scarica un zip (con checksum) in raw/<mercato>/. Ritorna (path|None, stato_checksum)."""
    cartella = os.path.join(RAW, mercato)
    os.makedirs(cartella, exist_ok=True)
    dest = os.path.join(cartella, nome)
    ok_flag = dest + ".ok"
    if os.path.exists(dest) and os.path.exists(ok_flag):
        with open(ok_flag) as f:
            return dest, f.read().strip()
    url = f"{BASE}/{MERCATI[mercato]}/{freq}/klines/BTCUSDT/1m/{nome}"
    dati = http_get(url)
    if dati is None:
        return None, "404"
    cs = http_get(url + ".CHECKSUM")
    if cs is not None:
        atteso = cs.decode().split()[0].strip().lower()
        reale = hashlib.sha256(dati).hexdigest()
        if atteso != reale:
            # un secondo tentativo, poi errore
            dati = http_get(url)
            reale = hashlib.sha256(dati).hexdigest()
            if atteso != reale:
                raise RuntimeError(f"checksum errato {nome} ({mercato})")
        stato = "checksum_ok"
    else:
        stato = "checksum_assente"
    tmp = dest + ".part"
    with open(tmp, "wb") as f:
        f.write(dati)
    os.replace(tmp, dest)
    with open(ok_flag, "w") as f:
        f.write(stato)
    return dest, stato


def mesi(fino_a):
    d = INIZIO
    while d <= fino_a:
        yield d
        d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def scarica_mercato(mercato, oggi, report):
    ieri = oggi - dt.timedelta(days=1)
    file_ok = []

    def mese(m):
        nome = f"BTCUSDT-1m-{m:%Y-%m}.zip"
        p, st = scarica(mercato, "monthly", nome)
        if p is not None:
            return [(p, st, nome)]
        # mese non pubblicato: giornalieri
        out = []
        g = m
        while g.month == m.month and g <= ieri:
            nd = f"BTCUSDT-1m-{g:%Y-%m-%d}.zip"
            pd_, sd = scarica(mercato, "daily", nd)
            if pd_ is not None:
                out.append((pd_, sd, nd))
            else:
                out.append((None, "404", nd))
            g += dt.timedelta(days=1)
        return out

    with ThreadPoolExecutor(max_workers=4) as ex:
        for ris in ex.map(mese, list(mesi(ieri))):
            for p, st, nome in ris:
                report["file"].append({"mercato": mercato, "file": nome, "stato": st})
                if p is not None:
                    file_ok.append(p)
    return sorted(file_ok)


def leggi_zip(path):
    with zipfile.ZipFile(path) as z:
        nomi = [n for n in z.namelist() if n.endswith(".csv")]
        with z.open(nomi[0]) as f:
            raw = f.read()
    df = pd.read_csv(io.BytesIO(raw), header=None, names=COLONNE, dtype=str)
    # alcune annate futures hanno l'intestazione
    df = df[pd.to_numeric(df["open_time"], errors="coerce").notna()]
    return df


def costruisci(mercato, files):
    parti = [leggi_zip(p) for p in files]
    df = pd.concat(parti, ignore_index=True)
    ot = df["open_time"].astype("int64")
    # microsecondi (spot dal 2025): > 1e14 -> /1000
    ot = np.where(ot > 10**14, ot // 1000, ot)
    out = pd.DataFrame({"t_ms": ot.astype("int64")})
    for c in ["open", "high", "low", "close", "volume", "quote_volume",
              "taker_buy_base", "taker_buy_quote"]:
        out[c] = df[c].astype("float64").values
    out["trades"] = df["trades"].astype("int64").values
    out = out[out["t_ms"] >= int(pd.Timestamp(INIZIO, tz="UTC").timestamp() * 1000)]
    out = out.sort_values("t_ms", kind="stable").reset_index(drop=True)
    out["delta_usd"] = 2 * out["taker_buy_quote"] - out["quote_volume"]
    out.insert(0, "t", pd.to_datetime(out["t_ms"], unit="ms", utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return out


def salva(df, mercato):
    try:
        import pyarrow  # noqa: F401
        p = os.path.join(DATI, f"{mercato}_1m.parquet")
        df.to_parquet(p, index=False)
    except ImportError:
        p = os.path.join(DATI, f"{mercato}_1m.csv.gz")
        tmp = p + ".part"
        df.to_csv(tmp, index=False, compression="gzip", float_format="%.8g")
        os.replace(tmp, p)
    return p


def carica(mercato):
    for est, fn in (("parquet", pd.read_parquet), ("csv.gz", pd.read_csv)):
        p = os.path.join(DATI, f"{mercato}_1m.{est}")
        if os.path.exists(p):
            return fn(p)
    raise FileNotFoundError(mercato)


# ----------------------------------------------------------------- controlli

def qc_serie(df):
    """Controlli puri su una serie (testabili senza rete)."""
    t = df["t_ms"].to_numpy()
    dup = int(pd.Series(t).duplicated().sum())
    tu = np.unique(t)
    ris = {"righe": int(len(df)), "duplicati": dup}
    if len(tu) == 0:
        ris["vuota"] = True
        return ris
    ris["da"] = pd.to_datetime(tu[0], unit="ms", utc=True).isoformat()
    ris["a"] = pd.to_datetime(tu[-1], unit="ms", utc=True).isoformat()
    non_allineati = int((tu % 60000 != 0).sum())
    ris["non_allineati_al_minuto"] = non_allineati
    atteso = pd.date_range(pd.to_datetime(tu[0], unit="ms", utc=True),
                           pd.to_datetime(tu[-1], unit="ms", utc=True), freq="1min")
    presenti = pd.DatetimeIndex(pd.to_datetime(tu, unit="ms", utc=True))
    mancanti = atteso.difference(presenti)
    ris["minuti_mancanti"] = int(len(mancanti))
    per_mese = pd.Series(1, index=mancanti).groupby(mancanti.strftime("%Y-%m")).sum()
    ris["mancanti_per_mese"] = {k: int(v) for k, v in per_mese.items()}
    # buchi contigui più lunghi
    buchi = []
    if len(mancanti):
        s = pd.Series(mancanti)
        gruppo = (s.diff() != pd.Timedelta(minutes=1)).cumsum()
        for _, g in s.groupby(gruppo):
            buchi.append((g.iloc[0].isoformat(), g.iloc[-1].isoformat(), int(len(g))))
        buchi.sort(key=lambda x: -x[2])
    ris["buchi_maggiori"] = buchi[:15]
    qv = df["quote_volume"].to_numpy()
    d = df["delta_usd"].to_numpy()
    tol = 1e-6 * np.maximum(qv, 1.0)
    ris["delta_fuori_range"] = int(((d < -qv - tol) | (d > qv + tol)).sum())
    ris["quote_volume_negativo"] = int((qv < 0).sum())
    ris["ohlc_incoerenti"] = int(((df["high"] < df[["open", "close", "low"]].max(axis=1)) |
                                  (df["low"] > df[["open", "close", "high"]].min(axis=1))).sum())
    ris["minuti_volume_zero"] = int((df["volume"] == 0).sum())
    ris["taker_buy_oltre_volume"] = int((df["taker_buy_base"] > df["volume"] * (1 + 1e-9)).sum())
    return ris


def confronto_api(df, url_base, n=3):
    """Confronta n minuti a campione con un'API klines pubblica. Ritorna dict (o errore)."""
    rng = np.random.default_rng(42)
    idx = rng.choice(len(df), size=n, replace=False)
    out = []
    for i in sorted(idx):
        r = df.iloc[i]
        url = f"{url_base}?symbol=BTCUSDT&interval=1m&startTime={int(r.t_ms)}&limit=1"
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                k = json.loads(resp.read())[0]
        except Exception as e:
            return {"raggiungibile": False, "errore": str(e)[:200], "url": url_base}
        ot = int(k[0]); ot = ot // 1000 if ot > 10**14 else ot
        api_delta = 2 * float(k[10]) - float(k[7])
        out.append({"t": r.t, "file_quote_volume": float(r.quote_volume), "api_quote_volume": float(k[7]),
                    "file_delta": float(r.delta_usd), "api_delta": api_delta,
                    "stesso_open_time": ot == int(r.t_ms),
                    "uguale": ot == int(r.t_ms) and abs(api_delta - r.delta_usd) < 1 and
                    abs(float(k[7]) - r.quote_volume) < 1})
    return {"raggiungibile": True, "url": url_base, "campioni": out}


def finestra(df, da, a):
    m = (df["t"] >= da) & (df["t"] <= a)
    return df.loc[m, ["t", "close", "quote_volume", "taker_buy_quote", "delta_usd", "trades"]]


def scrivi_qualita(qc, report, perp, spot):
    righe = ["# Qualità serie delta volume BTCUSDT (Binance, 1m)", "",
             f"Generato: {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC da `scarica_binance.py`.", "",
             "Fonte: https://data.binance.vision (klines 1m mensili; giornalieri per i mesi non ancora pubblicati).",
             "Delta (USD) = 2 * taker_buy_quote - quote_volume.", "",
             "Note: i minuti mancanti non sono ricostruiti (nessun dato inventato). Sullo spot corrispondono a",
             "fermi/manutenzioni di Binance; sul perp Binance pubblica invece candele a volume zero durante i fermi",
             "(vedi \"minuti con volume zero\"). La colonna `t` è l'apertura del minuto in UTC; `t_ms` in millisecondi.", ""]
    stati = pd.DataFrame(report["file"]) if report.get("file") else pd.DataFrame()
    if len(stati):
        righe += ["## File scaricati", "", "| mercato | stato | n |", "|---|---|---|"]
        for (m, s), n in stati.groupby(["mercato", "stato"]).size().items():
            righe.append(f"| {m} | {s} | {n} |")
        mancati = stati[stati.stato == "404"]
        if len(mancati):
            righe += ["", "File non trovati (404): " + ", ".join(f"{a}/{b}" for a, b in zip(mancati.mercato, mancati.file))]
        righe.append("")
    for nome in ("perp", "spot"):
        q = qc[nome]
        righe += [f"## {nome.upper()}", "",
                  f"- righe: {q['righe']:,}", f"- periodo: {q.get('da')} → {q.get('a')}",
                  f"- duplicati: {q['duplicati']}", f"- minuti non allineati: {q.get('non_allineati_al_minuto')}",
                  f"- minuti mancanti: {q.get('minuti_mancanti'):,}",
                  f"- delta fuori da [-quote_volume, +quote_volume]: {q.get('delta_fuori_range')}",
                  f"- OHLC incoerenti: {q.get('ohlc_incoerenti')}",
                  f"- taker_buy_base > volume: {q.get('taker_buy_oltre_volume')}",
                  f"- minuti con volume zero: {q.get('minuti_volume_zero'):,}", ""]
        if q.get("mancanti_per_mese"):
            righe += ["Minuti mancanti per mese:", "", "| mese | mancanti |", "|---|---|"]
            righe += [f"| {k} | {v} |" for k, v in q["mancanti_per_mese"].items()]
            righe.append("")
            righe += ["Buchi contigui maggiori:", "", "| da | a | minuti |", "|---|---|---|"]
            righe += [f"| {a} | {b} | {n} |" for a, b, n in q["buchi_maggiori"]]
            righe.append("")
    righe += ["## Confronto a campione con API pubbliche", ""]
    for nome, c in qc["api"].items():
        if not c.get("raggiungibile"):
            righe.append(f"- {nome}: {c['url']} NON raggiungibile da questo ambiente ({c['errore']})")
        else:
            for s in c["campioni"]:
                righe.append(f"- {nome} {s['t']}: file delta {s['file_delta']:,.0f} / api {s['api_delta']:,.0f}; "
                             f"quote_vol file {s['file_quote_volume']:,.0f} / api {s['api_quote_volume']:,.0f} → "
                             f"{'OK' if s['uguale'] else 'DIVERSO'}")
    righe.append("")
    for titolo, da, a in (("Verifica 2026-12-05 04:20–04:28 UTC", "2026-12-05T04:20:00Z", "2026-12-05T04:28:00Z"),
                          ("Stessa finestra letta come ora italiana (04:20–04:28 CET = 03:20–03:28 UTC)",
                           "2026-12-05T03:20:00Z", "2026-12-05T03:28:00Z")):
        righe += [f"## {titolo}", ""]
        fp, fs = finestra(perp, da, a), finestra(spot, da, a)
        j = fp.merge(fs, on="t", how="outer", suffixes=("_perp", "_spot")).sort_values("t")
        righe += ["| minuto UTC | close perp | delta perp (M$) | vol perp (M$) | delta spot (M$) | vol spot (M$) |",
                  "|---|---|---|---|---|---|"]
        for _, r in j.iterrows():
            righe.append(f"| {r.t} | {r.close_perp:,.1f} | {r.delta_usd_perp/1e6:+.2f} | {r.quote_volume_perp/1e6:.2f} | "
                         f"{r.delta_usd_spot/1e6:+.2f} | {r.quote_volume_spot/1e6:.2f} |")
        righe.append("")
    g = perp[perp["t"].str.startswith("2026-12-05")]
    forti = g[g["delta_usd"] <= -4e6].sort_values("delta_usd")
    righe += [f"Minuti del 2026-12-05 con delta perp ≤ −4 M$: {len(forti)} su {len(g)} "
              f"(sotto: i 25 più negativi; elenco completo in qc.json → giorno_0512_forti).", ""]
    forti = forti.head(25)
    if len(forti):
        sp = spot.set_index("t")["delta_usd"]
        righe += ["| minuto UTC | delta perp (M$) | delta spot (M$) | close perp |", "|---|---|---|---|"]
        for _, r in forti.iterrows():
            ds = sp.get(r.t, np.nan)
            righe.append(f"| {r.t} | {r.delta_usd/1e6:+.2f} | {ds/1e6:+.2f} | {r.close:,.1f} |")
    else:
        righe.append("nessuno")
    righe.append("")
    with open(os.path.join(DATI, "QUALITA.md"), "w") as f:
        f.write("\n".join(righe))


def controlli(perp, spot, report):
    qc = {"perp": qc_serie(perp), "spot": qc_serie(spot), "api": {}}
    qc["api"]["perp (fapi)"] = confronto_api(perp, "https://fapi.binance.com/fapi/v1/klines")
    qc["api"]["spot (data-api.binance.vision)"] = confronto_api(spot, "https://data-api.binance.vision/api/v3/klines")
    g = perp[perp["t"].str.startswith("2026-12-05") & (perp["delta_usd"] <= -4e6)].sort_values("delta_usd")
    qc["giorno_0512_forti"] = [[r.t, round(r.delta_usd)] for r in g.itertuples()]
    with open(os.path.join(DATI, "qc.json"), "w") as f:
        json.dump(qc, f, indent=1, default=str)
    scrivi_qualita(qc, report, perp, spot)
    return qc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo-qc", action="store_true")
    ap.add_argument("--oggi", help="data UTC di riferimento (default: oggi)")
    a = ap.parse_args()
    oggi = dt.date.fromisoformat(a.oggi) if a.oggi else dt.datetime.now(dt.timezone.utc).date()
    os.makedirs(RAW, exist_ok=True)
    rep_path = os.path.join(DATI, "download.json")
    if a.solo_qc:
        report = json.load(open(rep_path)) if os.path.exists(rep_path) else {"file": []}
        perp, spot = carica("perp"), carica("spot")
    else:
        report = {"file": [], "oggi": str(oggi)}
        serie = {}
        for m in MERCATI:
            log(f"download {m} …")
            files = scarica_mercato(m, oggi, report)
            log(f"{m}: {len(files)} file; costruzione serie")
            serie[m] = costruisci(m, files)
            p = salva(serie[m], m)
            log(f"{m}: {len(serie[m]):,} righe → {p}")
        with open(rep_path, "w") as f:
            json.dump(report, f, indent=1)
        perp, spot = serie["perp"], serie["spot"]
    controlli(perp, spot, report)
    log("QUALITA.md scritto")


if __name__ == "__main__":
    sys.exit(main())
