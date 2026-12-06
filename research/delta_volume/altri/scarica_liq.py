#!/usr/bin/env python3
"""Liquidazioni BTC storiche aggregate per ora -> liq_1h.csv (t, long_liq_usd, short_liq_usd, n, fonte).

Fonti (tutte pubbliche, senza chiavi):
  binance_cm  data.binance.vision futures/cm/daily/liquidationSnapshot/BTCUSD_PERP (2023-06-25 -> 2024-10-14;
              perpetuo inverso coin-margined, 1 contratto = 100 USD; "snapshot" = al massimo 1 ordine/s).
  gate        api.gateio.ws /futures/usdt/liq_orders BTC_USDT, finestre di 1 h (conserva ~13 mesi).
  radar_*     raccolta nostra, letta da un ref git (default HEAD; --ref per un ramo con dati più freschi):
              data/liq_events/ dal 2026-11-10 (OKX paginato = completo; deribit/dydx/kraken/lighter a finestra corta);
              data/liquidations.csv (OKX dal 2026-10-30) usato solo prima di liq_events perché incompleto.
Lato: "long" = posizione long liquidata (ordine di vendita forzata), "short" = short liquidata.

Righe a zero: solo per le ore COPERTE da una fonte completa (binance_cm nei giorni presenti, gate dal
primo evento, radar_okx fra primo e ultimo evento salvo pause di raccolta > 20 h). Per le fonti a
finestra corta (radar_deribit/dydx/kraken/lighter) si scrivono solo le ore con eventi.
Ore assenti = non coperte (nessun dato inventato).

  python3 -I scarica_liq.py [--ref origin/ramo] [--gate-da 2025-10-01] [--senza-gate]
"""
import argparse
import datetime as dt
import glob
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

QUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(QUI, "..", "..", ".."))
RAW = os.path.join(QUI, "raw")
USCITA = os.path.join(QUI, "liq_1h.csv")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
VISION = "https://data.binance.vision/"
CM_PREFIX = "data/futures/cm/daily/liquidationSnapshot/BTCUSD_PERP/"
CM_USD_PER_CONTRATTO = 100.0
GATE_URL = "https://api.gateio.ws/api/v4/futures/usdt/liq_orders"
GATE_MULT = 0.0001  # quanto_multiplier di BTC_USDT (/futures/usdt/contracts/BTC_USDT)


def _get(url, tentativi=4):
    for k in range(tentativi):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as e:
            if k == tentativi - 1:
                raise
            print(f"  riprovo {url[:90]}: {e}", file=sys.stderr)
            time.sleep(3 * (k + 1))


# ---------------- parser puri ----------------
def parse_binance_cm(df):
    """liquidationSnapshot cm -> eventi (ts ms, side, usd). SELL = long liquidata, BUY = short liquidata.
    Righe identiche ripetute nel file si contano una volta (duplicati dello snapshot)."""
    df = df.drop_duplicates()
    df = df[df["order_status"].isin(["FILLED", "PARTIALLY_FILLED"])]
    return pd.DataFrame({"ts": df["time"].astype("int64"),
                         "side": df["side"].map({"SELL": "long", "BUY": "short"}),
                         "usd": df["accumulated_fill_quantity"].astype(float) * CM_USD_PER_CONTRATTO})


def parse_gate(rows):
    """Come radar/liqsources.parse_gate: size>0 = long liquidata; usd = |size|*mult*prezzo."""
    out = []
    for r in rows:
        size = float(r.get("size") or 0) or -float(r.get("order_size") or 0)
        px = float(r.get("fill_price") or 0) or float(r.get("order_price") or 0)
        if not size or px <= 0:
            continue
        out.append({"ts": int(r["time"]) * 1000, "side": "long" if size > 0 else "short",
                    "usd": abs(size) * GATE_MULT * px})
    return pd.DataFrame(out, columns=["ts", "side", "usd"])


def orario(ev, fonte, ore_coperte=None):
    """Eventi (ts ms, side, usd) -> righe orarie. ore_coperte: DatetimeIndex di ore da includere anche a zero."""
    if len(ev):
        h = pd.to_datetime(ev["ts"], unit="ms", utc=True).dt.floor("h")
        p = ev.assign(h=h).pivot_table(index="h", columns="side", values="usd", aggfunc="sum", fill_value=0.0)
        n = ev.assign(h=h).groupby("h").size()
    else:
        p, n = pd.DataFrame(), pd.Series(dtype="int64")
    for c in ("long", "short"):
        if c not in p:
            p[c] = 0.0
    if ore_coperte is not None:
        p = p.reindex(p.index.union(ore_coperte), fill_value=0.0)
    out = pd.DataFrame({"t": p.index, "long_liq_usd": p["long"].round(0).values,
                        "short_liq_usd": p["short"].round(0).values})
    out["n"] = out["t"].map(n).fillna(0).astype("int64").values
    out["fonte"] = fonte
    return out


def ore_tra(a, b):
    return pd.date_range(pd.Timestamp(a).floor("h"), pd.Timestamp(b).floor("h"), freq="h", tz="UTC")


# ---------------- fonti ----------------
def binance_cm():
    d = os.path.join(RAW, "binance_cm")
    os.makedirs(d, exist_ok=True)
    xml = _get(f"{S3}?prefix={CM_PREFIX}").decode()
    chiavi = sorted(k for k in re.findall(r"<Key>([^<]+\.zip)</Key>", xml))
    eventi, giorni = [], []
    for k in chiavi:
        dest = os.path.join(d, os.path.basename(k))
        if not os.path.exists(dest):
            open(dest + ".part", "wb").write(_get(VISION + k))
            os.replace(dest + ".part", dest)
        with zipfile.ZipFile(dest) as z:
            df = pd.read_csv(z.open(z.namelist()[0]))
        eventi.append(parse_binance_cm(df))
        giorni.append(re.search(r"(\d{4}-\d{2}-\d{2})\.zip", k).group(1))
    ev = pd.concat(eventi, ignore_index=True)
    ore = pd.DatetimeIndex([]).tz_localize("UTC")
    for g in giorni:
        ore = ore.union(pd.date_range(g, periods=24, freq="h", tz="UTC"))
    giorni_tutti = pd.date_range(min(giorni), max(giorni), freq="D").strftime("%Y-%m-%d")
    mancanti = sorted(set(giorni_tutti) - set(giorni))
    print(f"binance_cm: {len(giorni)} giorni {min(giorni)} -> {max(giorni)}, {len(ev)} eventi, "
          f"giorni mancanti {mancanti}")
    return orario(ev, "binance_cm_BTCUSD_PERP", ore)


def gate(da, a):
    """Interroga ora per ora (spezza la finestra se tocca il limite di 1000). Cache per giorno in raw/gate/."""
    d = os.path.join(RAW, "gate")
    os.makedirs(d, exist_ok=True)

    def finestra(f, t):
        rows = json.loads(_get(f"{GATE_URL}?contract=BTC_USDT&from={f}&to={t}&limit=1000"))
        time.sleep(0.2)
        if len(rows) >= 1000 and t - f > 60:
            m = (f + t) // 2
            return finestra(f, m) + finestra(m + 1, t)
        return rows

    oggi = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    for g in pd.date_range(da, a, freq="D").strftime("%Y-%m-%d"):
        dest = os.path.join(d, g + ".json")
        if os.path.exists(dest):
            continue
        t0 = int(pd.Timestamp(g, tz="UTC").timestamp())
        ore = [t0 + 3600 * h for h in range(24) if t0 + 3600 * h <= time.time()]
        with ThreadPoolExecutor(4) as ex:  # ~4 x 4 req/s, sotto il limite Gate di 200 req/10 s
            rows = [r for parte in ex.map(lambda f: finestra(f, f + 3599), ore) for r in parte]
        if g != oggi:  # il giorno in corso non si mette in cache
            json.dump(rows, open(dest + ".part", "w"))
            os.replace(dest + ".part", dest)
        print(f"gate {g}: {len(rows)} eventi", flush=True)
    tutti = []
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        tutti += json.load(open(f))
    ev = parse_gate(tutti).drop_duplicates()
    if not len(ev):
        return orario(ev, "gate_BTC_USDT")
    primo = pd.to_datetime(ev.ts.min(), unit="ms", utc=True)
    ultimo_giorno = max(os.path.basename(f)[:10] for f in glob.glob(os.path.join(d, "*.json")))
    ore = ore_tra(primo, pd.Timestamp(ultimo_giorno, tz="UTC") + pd.Timedelta(hours=23))
    print(f"gate: {len(ev)} eventi, primo {primo}, ultimo giorno in cache {ultimo_giorno}")
    return orario(ev, "gate_BTC_USDT", ore)


def git_csv(ref, percorso):
    try:
        txt = subprocess.run(["git", "-C", REPO, "show", f"{ref}:{percorso}"], check=True,
                             capture_output=True, text=True).stdout
        return pd.read_csv(io.StringIO(txt)) if txt.strip() else None
    except subprocess.CalledProcessError:
        return None


def pause_okx(cov, ore):
    """Toglie le ore non coperte per pause di raccolta > 20 h (l'API OKX conserva < 24 h)."""
    if cov is None:
        return ore
    giri = pd.to_datetime(cov[(cov.exchange == "okx") & (cov.stato == "ok")]["run"], utc=True).sort_values().tolist()
    for a, b in zip(giri[:-1], giri[1:]):
        if b - a > pd.Timedelta(hours=20):
            print(f"radar_okx: pausa di raccolta {a} -> {b}, ore escluse")
            ore = ore[(ore <= a.floor("h")) | (ore >= (b - pd.Timedelta(hours=20)).floor("h"))]
    return ore


def radar(ref, gate_api=None):
    """Raccolta del radar. OKX: data/liq_events (paginato, completo) dal 2026-11-10; prima solo
    data/liquidations.csv, che risulta PARZIALE (~1/4 dei dollari di liq_events nelle ore in comune):
    per quel tratto solo ore con eventi, fonte radar_okx_csv_parziale."""
    out = []
    mesi = subprocess.run(["git", "-C", REPO, "ls-tree", "--name-only", ref, "data/liq_events/"],
                          capture_output=True, text=True).stdout.split()
    parti = [git_csv(ref, m) for m in mesi if re.search(r"\d{4}-\d{2}\.csv$", m)]
    parti = [p for p in parti if p is not None]
    ev = pd.concat(parti, ignore_index=True).drop_duplicates(subset=["exchange", "id"]) if parti else None
    inizio_ev = None
    if ev is not None:
        e = ev[ev.exchange == "okx"][["ts", "side", "usd"]]
        if len(e):
            inizio_ev = pd.to_datetime(e.ts.min(), unit="ms", utc=True).floor("h") + pd.Timedelta(hours=1)
            ore = ore_tra(inizio_ev, pd.to_datetime(e.ts.max(), unit="ms", utc=True))
            ore = pause_okx(git_csv(ref, "data/liq_events/coverage.csv"), ore)
            e = e[pd.to_datetime(e.ts, unit="ms", utc=True) >= inizio_ev]  # prima ora: parziale
            out.append(orario(e, "radar_okx", ore))
            print(f"radar_okx (liq_events): {len(e)} eventi dal {inizio_ev}")
        for ex in ("deribit", "dydx", "kraken", "lighter"):
            e = ev[ev.exchange == ex]
            if len(e):
                out.append(orario(e[["ts", "side", "usd"]], f"radar_{ex}"))
                print(f"radar_{ex}: {len(e)} eventi (solo ore con eventi)")
        g = ev[ev.exchange == "gate"]
        if len(g) and gate_api is not None and len(gate_api):  # controllo incrociato, non va in uscita
            r = orario(g[["ts", "side", "usd"]], "x").set_index("t")
            a = gate_api.set_index("t").reindex(r.index)
            tot_r, tot_a = (r.long_liq_usd + r.short_liq_usd).sum(), (a.long_liq_usd + a.short_liq_usd).sum()
            print(f"controllo gate: raccolta radar {tot_r/1e6:.1f} M$ contro API {tot_a/1e6:.1f} M$ nelle stesse "
                  f"{len(r)} ore (la raccolta guarda solo le ultime 3 h a ogni giro)")
    okx = git_csv(ref, "data/liquidations.csv")
    if okx is not None:
        ts = pd.to_datetime(okx["time"], utc=True).dt.as_unit("ms").astype("int64")
        e = pd.DataFrame({"ts": ts, "side": okx["liquidated"], "usd": okx["usd"]}).drop_duplicates()
        if inizio_ev is not None:
            e = e[pd.to_datetime(e.ts, unit="ms", utc=True) < inizio_ev]
        if len(e):
            out.append(orario(e, "radar_okx_csv_parziale"))
            print(f"radar_okx_csv_parziale: {len(e)} eventi (solo ore con eventi, prima di liq_events)")
    return out


def controlli(df):
    """Controlli di qualità: valori negativi, ore duplicate per fonte, confronto gate API vs raccolta radar."""
    neg = (df[["long_liq_usd", "short_liq_usd"]] < 0).sum().sum()
    dup = df.duplicated(subset=["t", "fonte"]).sum()
    print(f"controlli: valori negativi {neg}, ore duplicate {dup}")
    for f, g in df.groupby("fonte"):
        print(f"  {f}: {len(g)} ore {g.t.min()} -> {g.t.max()}, ore con eventi {(g.n > 0).sum()}, "
              f"long {g.long_liq_usd.sum()/1e6:.1f} M$, short {g.short_liq_usd.sum()/1e6:.1f} M$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--gate-da", default="2025-10-01")
    ap.add_argument("--senza-gate", action="store_true")
    a = ap.parse_args()
    parti, gate_api = [], None
    fonti = [("binance_cm", binance_cm)]
    if not a.senza_gate:
        fonti.append(("gate", lambda: gate(a.gate_da, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"))))
    fonti.append(("radar", lambda: radar(a.ref, gate_api)))
    for nome, fn in fonti:
        try:
            r = fn()
            if nome == "gate":
                gate_api = r
            parti += r if isinstance(r, list) else [r]
        except Exception as e:  # una fonte rotta non ferma le altre
            print(f"ERRORE fonte {nome}: {type(e).__name__}: {e}")
    df = pd.concat(parti, ignore_index=True).sort_values(["t", "fonte"])
    df["t"] = pd.to_datetime(df["t"], utc=True).dt.strftime("%Y-%m-%dT%H:%MZ")
    controlli(df.assign(t=pd.to_datetime(df.t)))
    df[["t", "long_liq_usd", "short_liq_usd", "n", "fonte"]].to_csv(USCITA, index=False)
    print(f"{USCITA}: {len(df)} righe")


if __name__ == "__main__":
    main()
