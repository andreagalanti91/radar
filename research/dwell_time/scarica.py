#!/usr/bin/env python3
"""dwell_time · download delle candele ORARIE spot Binance BTCUSDT ed ETHUSDT (PREREG.md sez. 3). Solo rete e dati/.

Fonte: https://data.binance.vision/data/spot/{monthly,daily}/klines/<SIMBOLO>/1h/ (zip mensili dal 2017-08; per il mese in
corso gli zip giornalieri). Ogni zip si verifica con il suo .CHECKSUM (SHA256). Le ore dopo l'ultimo zip pubblicato e fino al
taglio si completano da https://data-api.binance.vision/api/v3/klines (stesso mercato, stessa candela).
Taglio: ultima ora dell'ultimo giorno UTC CHIUSO (ieri), oppure CUT=AAAA-MM-GG da ambiente (incluso).

Scrive in research/dwell_time/dati/ (cartella dedicata ai dati scaricati: gli script stanno fuori, si lancia con python3 -I):
- raw/<SIMBOLO>/*.zip (+ .ok con lo stato del checksum)
- BTC_1h.csv.gz, ETH_1h.csv.gz: t (apertura UTC), open, high, low, close, volume (base), quote_volume (USDT), taker_buy_quote
- qualita.json: righe, prima/ultima ora, ore mancanti (elenco dei buchi > 1 ora), duplicati, candele incoerenti, stato dei
  checksum, confronto della chiusura giornaliera ricostruita con data/spot.csv e data/eth_spot.csv (solo lettura).
Nessun rendimento, nessun evento: lo script non legge i livelli.
Uso: python3 -I research/dwell_time/scarica.py
"""
from __future__ import annotations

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

QUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(QUI))
DATI = os.path.join(QUI, "dati")
RAW = os.path.join(DATI, "raw")
BASE = "https://data.binance.vision/data/spot"
API = "https://data-api.binance.vision/api/v3/klines"
SIMBOLI = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
INIZIO = dt.date(2017, 8, 1)
COLONNE = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "trades",
           "taker_buy_base", "taker_buy_quote", "ignore"]
TIENI = ["open", "high", "low", "close", "volume", "quote_volume", "taker_buy_quote"]
DAILY_REPO = {"BTC": "spot.csv", "ETH": "eth_spot.csv"}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def taglio() -> dt.date:
    c = os.environ.get("CUT")
    if c:
        return dt.date.fromisoformat(c)
    return dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)


def http_get(url: str, tentativi: int = 4):
    """Byte della risposta, None se 404; dopo `tentativi` errori di rete solleva."""
    err = None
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


def scarica_zip(simbolo: str, freq: str, nome: str):
    cart = os.path.join(RAW, simbolo)
    os.makedirs(cart, exist_ok=True)
    dest = os.path.join(cart, nome)
    flag = dest + ".ok"
    if os.path.exists(dest) and os.path.exists(flag):
        with open(flag) as f:
            return dest, f.read().strip()
    url = f"{BASE}/{freq}/klines/{simbolo}/1h/{nome}"
    dati = http_get(url)
    if dati is None:
        return None, "404"
    cs = http_get(url + ".CHECKSUM")
    stato = "checksum_assente"
    if cs is not None:
        atteso = cs.decode().split()[0].strip().lower()
        if hashlib.sha256(dati).hexdigest() != atteso:
            dati = http_get(url)
            if dati is None or hashlib.sha256(dati).hexdigest() != atteso:
                raise RuntimeError(f"checksum errato {nome}")
        stato = "checksum_ok"
    with open(dest + ".part", "wb") as f:
        f.write(dati)
    os.replace(dest + ".part", dest)
    with open(flag, "w") as f:
        f.write(stato)
    return dest, stato


def mesi(fino: dt.date):
    d = INIZIO
    while d <= fino:
        yield d
        d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def scarica_simbolo(simbolo: str, cut: dt.date, rep: list) -> list[str]:
    def mese(m: dt.date):
        p, st = scarica_zip(simbolo, "monthly", f"{simbolo}-1h-{m:%Y-%m}.zip")
        if p is not None:
            return [(p, st, f"{m:%Y-%m}")]
        out, g = [], m
        while g.month == m.month and g <= cut:
            pd_, sd = scarica_zip(simbolo, "daily", f"{simbolo}-1h-{g:%Y-%m-%d}.zip")
            out.append((pd_, sd, f"{g:%Y-%m-%d}"))
            g += dt.timedelta(days=1)
        return out

    files = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for ris in ex.map(mese, list(mesi(cut))):
            for p, st, nome in ris:
                rep.append({"simbolo": simbolo, "file": nome, "stato": st})
                if p is not None:
                    files.append(p)
    return sorted(files)


def leggi_zip(path: str) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        nome = [n for n in z.namelist() if n.endswith(".csv")][0]
        raw = z.read(nome)
    df = pd.read_csv(io.BytesIO(raw), header=None, names=COLONNE, dtype=str)
    return df[pd.to_numeric(df["open_time"], errors="coerce").notna()]


def a_frame(df: pd.DataFrame) -> pd.DataFrame:
    ot = df["open_time"].astype("int64").to_numpy()
    ot = np.where(ot > 10 ** 14, ot // 1000, ot)            # dal 2025 gli zip spot sono in microsecondi
    out = pd.DataFrame({c: pd.to_numeric(df[c]).to_numpy(float) for c in TIENI},
                       index=pd.DatetimeIndex(pd.to_datetime(ot, unit="ms"), name="t"))
    return out


def completa_api(simbolo: str, dopo: pd.Timestamp, fino: pd.Timestamp) -> pd.DataFrame:
    """Ore (dopo, fino] dall'API pubblica (massimo 1000 per richiesta)."""
    parti, start = [], int((dopo + pd.Timedelta(hours=1)).timestamp() * 1000)
    fine = int(fino.timestamp() * 1000)
    while start <= fine:
        url = f"{API}?symbol={simbolo}&interval=1h&startTime={start}&endTime={fine}&limit=1000"
        b = http_get(url)
        rows = json.loads(b.decode()) if b else []
        if not rows:
            break
        parti.append(pd.DataFrame([r[:12] for r in rows], columns=COLONNE).astype(str))
        start = int(rows[-1][0]) + 3600 * 1000
    return a_frame(pd.concat(parti)) if parti else pd.DataFrame(columns=TIENI)


def qualita(h: pd.DataFrame, asset: str, cut: dt.date) -> dict:
    griglia = pd.date_range(h.index[0], pd.Timestamp(cut) + pd.Timedelta(hours=23), freq="h")
    manca = griglia.difference(h.index)
    buchi, cur = [], None
    for t in manca:
        if cur and t == cur[1] + pd.Timedelta(hours=1):
            cur[1] = t
        else:
            if cur:
                buchi.append(cur)
            cur = [t, t]
    if cur:
        buchi.append(cur)
    q = {"righe": int(len(h)), "prima": str(h.index[0]), "ultima": str(h.index[-1]), "ore_mancanti": int(len(manca)),
         "buchi_oltre_1h": [{"da": str(a), "a": str(b), "ore": int((b - a) / pd.Timedelta(hours=1)) + 1}
                            for a, b in buchi if b > a],
         "duplicati": int(h.index.duplicated().sum()),
         "incoerenti": int(((h["high"] < h[["open", "close"]].max(axis=1)) | (h["low"] > h[["open", "close"]].min(axis=1))
                            | (h[["open", "high", "low", "close"]] <= 0).any(axis=1)).sum())}
    p = os.path.join(ROOT, "data", DAILY_REPO[asset])           # solo lettura: controllo incrociato
    if os.path.exists(p):
        rep = pd.read_csv(p, index_col=0, parse_dates=True)["close"]
        g = h["close"].resample("1D").last()
        x = pd.concat([g, rep], axis=1, keys=["orario", "repo"]).dropna()
        r = (x["orario"] / x["repo"] - 1).abs()
        q["confronto_repo"] = {"giorni": int(len(x)), "diff_mediana": float(r.median()), "diff_max": float(r.max()),
                               "giorni_oltre_0_5pct": int((r > 0.005).sum())}
    return q


def main() -> None:
    cut = taglio()
    os.makedirs(DATI, exist_ok=True)
    rep, out = [], {"taglio": str(cut), "creato_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
                    "fonte": BASE, "asset": {}}
    for asset, sim in SIMBOLI.items():
        log("scarico", sim)
        files = scarica_simbolo(sim, cut, rep)
        h = pd.concat([a_frame(leggi_zip(p)) for p in files]).sort_index()
        h = h[~h.index.duplicated(keep="last")]
        fino = pd.Timestamp(cut) + pd.Timedelta(hours=23)
        api_ore = 0
        if h.index[-1] < fino:
            extra = completa_api(sim, h.index[-1], fino)
            api_ore = int(len(extra))
            h = pd.concat([h, extra]).sort_index()
            h = h[~h.index.duplicated(keep="first")]
        h = h[h.index <= fino]
        h.to_csv(os.path.join(DATI, f"{asset}_1h.csv.gz"))
        q = qualita(h, asset, cut)
        q["ore_da_api"] = api_ore
        q["checksum"] = {s: sum(1 for r in rep if r["simbolo"] == sim and r["stato"] == s)
                         for s in ("checksum_ok", "checksum_assente", "404")}
        out["asset"][asset] = q
        log(asset, {k: v for k, v in q.items() if k != "buchi_oltre_1h"})
    with open(os.path.join(DATI, "qualita.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
