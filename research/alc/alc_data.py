"""Dati per lo studio research/alc (PREREG.md, par. 3).

Fonti, tutte già in cache (SQ_CACHE, scaricate da research/scalping_squeeze/sq_data.py con verifica sha256):
  - raw/monthly/klines/{SYM}/1m/*.zip   klines 1m dei perp USDT-M, 2020-01 → 2026-11. Colonne lette PER POSIZIONE
    (i file recenti hanno l'intestazione, i vecchi no: lezione 144): 0 open_time, 1 open, 2 high, 3 low, 4 close,
    5 volume, 7 quote_volume, 9 taker_buy_volume, 10 taker_buy_quote_volume.
  - raw/daily/metrics/{SYM}/*.zip       OI ogni 5 minuti (colonna 0 create_time, 2 sum_open_interest), BTC dal
    2020-09, ETH dal 2021-12. OI ≤ 0 o mancante = nessun dato (audit del 30/10, errore 1).
Liquidazioni reali Hyperliquid/Lighter: data/liqsnap/{hl,lighter}[_eth]_YYYY-MM.csv.gz (radar/liqsnap.py: fasce dello
0,25% relative al prezzo medio, colonne ts, mid, k, long_usd, short_usd, n_long, n_short; più membri gzip in coda).

Costruisce in SQ_CACHE/alc_build/{SYM}_{5,15}m.npz: t (minuto d'inizio), o, h, l, c, v, qv, tbv, tbq, oi (nan = manca),
dlt = v · (2·tbq/qv − 1) (delta taker in unità base: squilibrio misurato in quote, scalato sul volume della candela).

Uso:  python3 -I alc_data.py build          (costruisce le candele 5m e 15m)
      python3 -I alc_data.py conteggi       (solo conteggi: candele, copertura OI, fotografie Hyperliquid)
"""
from __future__ import annotations

import argparse
import csv
import glob
import gzip
import io
import os
import sys
import zipfile
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CACHE = os.environ.get("SQ_CACHE",
                       "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache_binance")
BUILD = os.path.join(CACHE, "alc_build")
LIQ_DIR = os.path.join(REPO, "data", "liqsnap")
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TFS = [5, 15]
KL_COLS = [0, 1, 2, 3, 4, 5, 7, 9, 10]
KL_NAMES = ["t", "o", "h", "l", "c", "v", "qv", "tbv", "tbq"]
END_MIN = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() // 60)    # primo minuto escluso


def read_zip_by_position(path: str, cols: list[int]) -> pd.DataFrame:
    """CSV dentro uno zip, con o senza intestazione, colonne scelte per posizione."""
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    first = raw[:300].decode("utf-8", "ignore").split("\n")[0]
    header = 0 if any(ch.isalpha() for ch in first.split(",")[0]) else None
    df = pd.read_csv(io.BytesIO(raw), header=header)
    df = df.iloc[:, cols]
    df.columns = list(range(len(cols)))
    return df


def to_minutes(ts: np.ndarray) -> np.ndarray:
    ts = np.asarray(ts).astype("int64")
    ts = np.where(ts > 10**14, ts // 1000, ts)      # microsecondi → millisecondi
    return ts // 60000


def load_1m(sym: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(CACHE, "raw", "monthly", "klines", sym, "1m", f"{sym}-1m-*.zip")))
    frames = [read_zip_by_position(f, KL_COLS) for f in files]
    k = pd.concat(frames, ignore_index=True)
    k.columns = KL_NAMES
    k["t"] = to_minutes(k["t"].to_numpy())
    for col in KL_NAMES[1:]:
        k[col] = k[col].astype(float)
    k = k.drop_duplicates("t", keep="last").sort_values("t")
    return k[k["t"] < END_MIN].reset_index(drop=True)


def aggregate(k: pd.DataFrame, tf: int) -> dict:
    """Candele 1m → tf minuti (inizio allineato a multipli di tf dall'epoca). Candele parziali tenute, contate a parte."""
    b = (k["t"].to_numpy() // tf) * tf
    g = pd.DataFrame({"b": b, "o": k["o"], "h": k["h"], "l": k["l"], "c": k["c"], "v": k["v"], "qv": k["qv"],
                      "tbv": k["tbv"], "tbq": k["tbq"]}).groupby("b", sort=True)
    a = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), qv=("qv", "sum"),
              tbv=("tbv", "sum"), tbq=("tbq", "sum"), n=("o", "size"))
    out = {"t": a.index.to_numpy(np.int64)}
    for col in ("o", "h", "l", "c", "v", "qv", "tbv", "tbq"):
        out[col] = a[col].to_numpy(float)
    out["n1m"] = a["n"].to_numpy(np.int64)
    return out


def delta_taker(v: np.ndarray, qv: np.ndarray, tbq: np.ndarray) -> np.ndarray:
    """Delta taker in unità base: v · (acquisti taker − vendite taker) / volume, misurati in quote."""
    with np.errstate(divide="ignore", invalid="ignore"):
        imb = np.where(qv > 0, 2.0 * tbq / qv - 1.0, 0.0)
    return v * imb


def load_oi(sym: str) -> tuple[np.ndarray, np.ndarray]:
    files = sorted(glob.glob(os.path.join(CACHE, "raw", "daily", "metrics", sym, f"{sym}-metrics-*.zip")))
    frames = []
    for f in files:
        try:
            frames.append(read_zip_by_position(f, [0, 2]))
        except Exception as e:                       # file illeggibile: si dichiara, non si inventa
            print(f"  metrics illeggibile {os.path.basename(f)}: {e}")
    m = pd.concat(frames, ignore_index=True)
    m.columns = ["ct", "oi"]
    dt = pd.to_datetime(m["ct"], utc=True)
    t = ((dt - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(minutes=1)).to_numpy(np.int64)
    oi = pd.to_numeric(m["oi"], errors="coerce").to_numpy(float)
    d = pd.DataFrame({"t": t, "oi": oi}).dropna().drop_duplicates("t", keep="last").sort_values("t")
    d = d[d["t"] < END_MIN]
    return d["t"].to_numpy(np.int64), d["oi"].to_numpy(float)


def oi_for_bars(bar_t: np.ndarray, tf: int, oi_t: np.ndarray, oi_v: np.ndarray) -> np.ndarray:
    """OI di fine candela (minuto inizio + tf); se manca, quello d'inizio (come oi_for_bar dell'originale). ≤ 0 → nan."""
    lut = dict(zip(oi_t.tolist(), oi_v.tolist()))
    out = np.full(len(bar_t), np.nan)
    for i, s in enumerate(bar_t.tolist()):
        x = lut.get(s + tf)
        if x is None or not x > 0:
            x = lut.get(s)
        if x is not None and x > 0:
            out[i] = x
    return out


def build(sym: str) -> list[str]:
    log = []
    k = load_1m(sym)
    span = int(k["t"].iloc[-1] - k["t"].iloc[0] + 1)
    log.append(f"{sym} 1m: {len(k)} candele, minuti mancanti {span - len(k)}")
    oi_t, oi_v = load_oi(sym)
    log.append(f"{sym} OI: {len(oi_t)} campioni, OI ≤ 0: {int((oi_v <= 0).sum())}")
    os.makedirs(BUILD, exist_ok=True)
    for tf in TFS:
        a = aggregate(k, tf)
        a["oi"] = oi_for_bars(a["t"], tf, oi_t, oi_v)
        a["dlt"] = delta_taker(a["v"], a["qv"], a["tbq"])
        np.savez_compressed(os.path.join(BUILD, f"{sym}_{tf}m.npz"), **a)
        log.append(f"{sym} {tf}m: {len(a['t'])} candele, parziali {int((a['n1m'] < tf).sum())}, "
                   f"con OI {int(np.isfinite(a['oi']).sum())}")
    return log


def load_bars(sym: str, tf: int, t_from: int | None = None, t_to: int | None = None) -> dict:
    z = np.load(os.path.join(BUILD, f"{sym}_{tf}m.npz"))
    d = {k: z[k] for k in z.files}
    m = np.ones(len(d["t"]), bool)
    if t_from is not None:
        m &= d["t"] >= t_from
    if t_to is not None:
        m &= d["t"] < t_to
    return {k: v[m] for k, v in d.items()}


# ──────────────────────────────── liquidazioni reali (data/liqsnap) ────────────────────────────────
def load_liqsnap(prefix: str = "hl") -> dict:
    """{minuto UTC della fotografia: {"mid": prezzo, "bins": {k: (long_usd, short_usd)}}} da {prefix}_YYYY-MM.csv.gz.
    prefix: 'hl', 'lighter', 'hl_eth', 'lighter_eth'. Il nome 'hl_*' esclude 'hl_eth_*' se prefix='hl'."""
    out: dict = defaultdict(lambda: {"mid": None, "bins": {}})
    pat = os.path.join(LIQ_DIR, f"{prefix}_[0-9][0-9][0-9][0-9]-[0-9][0-9].csv.gz")
    for f in sorted(glob.glob(pat)):
        with gzip.open(f, "rt") as fh:
            for row in csv.reader(fh):
                if not row or row[0] == "ts":
                    continue
                ts = datetime.strptime(row[0], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
                m = int(ts.timestamp() // 60)
                s = out[m]
                s["mid"] = float(row[1])
                k = int(row[2])
                a, b = s["bins"].get(k, (0.0, 0.0))
                s["bins"][k] = (a + float(row[3]), b + float(row[4]))
    return dict(out)


def counts() -> None:
    """Solo conteggi (PREREG: nessun esito sui dati reali in fase 1)."""
    for sym in SYMBOLS:
        for tf in TFS:
            p = os.path.join(BUILD, f"{sym}_{tf}m.npz")
            if not os.path.exists(p):
                print(f"{sym} {tf}m: non costruito")
                continue
            d = load_bars(sym, tf)
            t = d["t"]
            def n_in(a, b):
                return int(((t >= a) & (t < b)).sum())
            dev = (int(datetime(2021, 1, 1, tzinfo=timezone.utc).timestamp() // 60),
                   int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp() // 60))
            print(f"{sym} {tf}m: {len(t)} candele totali ({pd.to_datetime(t[0], unit='m')} → {pd.to_datetime(t[-1], unit='m')}), "
                  f"sviluppo {n_in(*dev)}, prova {n_in(dev[1], END_MIN)}, con OI {int(np.isfinite(d['oi']).sum())}, "
                  f"qv=0 {int((d['qv'] <= 0).sum())}")
    for pre in ("hl", "hl_eth", "lighter", "lighter_eth"):
        s = load_liqsnap(pre)
        if not s:
            print(f"{pre}: nessuna fotografia")
            continue
        ks = sorted(s)
        inside = [m for m in ks if m < END_MIN]
        days = {m // 1440 for m in inside}
        tot = [sum(a + b for a, b in s[m]["bins"].values()) for m in inside]
        print(f"{pre}: {len(ks)} fotografie {pd.to_datetime(ks[0], unit='m')} → {pd.to_datetime(ks[-1], unit='m')}; "
              f"coperte dalle candele Binance (< 2026-12-01): {len(inside)} in {len(days)} giorni; "
              f"nozionale in fascia ±15% mediano {np.median(tot) / 1e6 if tot else float('nan'):.0f} M$")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "conteggi"])
    a = ap.parse_args()
    if a.cmd == "build":
        for sym in SYMBOLS:
            for line in build(sym):
                print(line)
    else:
        counts()
    return 0


if __name__ == "__main__":
    sys.exit(main())
