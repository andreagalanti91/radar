"""Scarico e costruzione dei dati per lo studio scalping_squeeze (PREREG.md, par. 3).

Fonte: https://data.binance.vision (futures UM, pubblici, nessuna chiave).
  - klines 1m mensili BTCUSDT / ETHUSDT          01/2020 -> 11/2026
  - fundingRate mensile                          01/2020 -> 11/2026
  - metrics giornalieri (OI ogni 5 min)          BTC dal 2020-09-01, ETH dal 2021-12-01
Ogni zip si verifica con il suo .CHECKSUM (sha256). Cache fuori dal repo (SQ_CACHE).
Costruisce in cache: build/{SYM}_1m.npz, build/{SYM}_funding.npz, build/{SYM}_oi.npz.
Nel repo scrive solo dati/manifest.csv.gz e dati/qualita.txt (nessun rendimento).

Uso:  python3 -I sq_data.py                 (tutto, incrementale)
      python3 -I sq_data.py --prova 2024-05   (un solo mese, per i tempi)
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dati")
CACHE = os.environ.get(
    "SQ_CACHE",
    "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache_binance")
BASE = "https://data.binance.vision/data/futures/um"
UA = {"User-Agent": "python-research-client/1.0 (public data download)"}
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
KL_START = date(2020, 1, 1)
END = date(2026, 11, 30)                       # ultimo giorno incluso (PREREG par. 3)
OI_START = {"BTCUSDT": date(2020, 9, 1), "ETHUSDT": date(2021, 12, 1)}


def months(a: date, b: date):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def _get(url: str, tries: int = 4) -> bytes | None:
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"download fallito: {url}")


def fetch(rel: str) -> tuple[str | None, str, int, str]:
    """Scarica BASE/rel in CACHE/raw/rel con verifica sha256. Ritorna (path, sha, byte, stato)."""
    dest = os.path.join(CACHE, "raw", rel)
    ok = dest + ".ok"
    if os.path.exists(dest) and os.path.exists(ok):
        sha = open(ok).read().strip()
        return dest, sha, os.path.getsize(dest), "cache"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    data = _get(f"{BASE}/{rel}")
    if data is None:
        return None, "", 0, "404"
    sha = hashlib.sha256(data).hexdigest()
    ck = _get(f"{BASE}/{rel}.CHECKSUM")
    state = "senza_checksum"
    if ck is not None:
        exp = ck.decode().split()[0].strip().lower()
        if exp != sha:                          # un secondo tentativo, poi errore
            data = _get(f"{BASE}/{rel}")
            sha = hashlib.sha256(data).hexdigest()
            if exp != sha:
                raise RuntimeError(f"checksum diverso: {rel}")
        state = "checksum_ok"
    with open(dest + ".part", "wb") as f:
        f.write(data)
    os.replace(dest + ".part", dest)
    with open(ok, "w") as f:
        f.write(sha)
    return dest, sha, len(data), state


def read_zip(path: str, ncol: int) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    first = raw[:300].decode("utf-8", "ignore").split("\n")[0]
    header = 0 if any(ch.isalpha() for ch in first.split(",")[0]) else None
    df = pd.read_csv(io.BytesIO(raw), header=header).iloc[:, :ncol]
    df.columns = range(df.shape[1])          # deviazione 1: nomi per posizione
    return df


def to_minutes(ts: np.ndarray) -> np.ndarray:
    """ms (o us) dall'epoca -> minuti interi."""
    ts = ts.astype("int64")
    ts = np.where(ts > 10**14, ts // 1000, ts)  # eventuali microsecondi
    return ts // 60000


def jobs_for(sym: str, first: date, last: date, prova: str | None):
    kl, fu, me = [], [], []
    for y, m in months(first, last):
        tag = f"{y}-{m:02d}"
        if prova and tag != prova:
            continue
        kl.append(f"monthly/klines/{sym}/1m/{sym}-1m-{tag}.zip")
        fu.append(f"monthly/fundingRate/{sym}/{sym}-fundingRate-{tag}.zip")
    d = OI_START[sym]
    while d <= last:
        if not prova or d.strftime("%Y-%m") == prova:
            me.append(f"daily/metrics/{sym}/{sym}-metrics-{d.isoformat()}.zip")
        d += timedelta(days=1)
    return kl, fu, me


def build(sym: str, prova: str | None, log: list[str], manifest: list[tuple]) -> None:
    kl, fu, me = jobs_for(sym, KL_START, END, prova)
    with ThreadPoolExecutor(12) as ex:
        rk = list(ex.map(fetch, kl))
        rf = list(ex.map(fetch, fu))
        rm = list(ex.map(fetch, me))
    for rel, r in zip(kl + fu + me, rk + rf + rm):
        manifest.append((rel, r[1], r[2], r[3]))
    for name, rs, rels in (("klines", rk, kl), ("funding", rf, fu), ("metrics", rm, me)):
        miss = [rel.rsplit("/", 1)[1] for rel, r in zip(rels, rs) if r[0] is None]
        nock = sum(1 for r in rs if r[3] == "senza_checksum")
        log.append(f"{sym} {name}: file {len(rels)}, mancanti {len(miss)} {miss[:5]}, senza checksum {nock}")

    bd = os.path.join(CACHE, "build" + ("_prova" if prova else ""))
    os.makedirs(bd, exist_ok=True)

    # klines 1m
    frames = [read_zip(r[0], 5) for r in rk if r[0]]
    k = pd.concat(frames, ignore_index=True)
    k.columns = ["open_time", "open", "high", "low", "close"]
    t = to_minutes(k["open_time"].to_numpy())
    o = pd.DataFrame({"t": t, "o": k["open"].astype(float), "h": k["high"].astype(float),
                      "l": k["low"].astype(float), "c": k["close"].astype(float)})
    o = o.drop_duplicates("t", keep="last").sort_values("t")
    endm = ((END - date(1970, 1, 1)).days + 1) * 1440          # primo minuto dopo la fine dei dati
    o = o[o["t"] < endm]
    np.savez_compressed(os.path.join(bd, f"{sym}_1m.npz"), t=o["t"].to_numpy(np.int64),
                        o=o["o"].to_numpy(), h=o["h"].to_numpy(), l=o["l"].to_numpy(), c=o["c"].to_numpy())
    span = int(o["t"].iloc[-1] - o["t"].iloc[0] + 1)
    log.append(f"{sym} 1m: {len(o)} candele, {pd.to_datetime(o['t'].iloc[0], unit='m')} -> "
               f"{pd.to_datetime(o['t'].iloc[-1], unit='m')}, minuti mancanti {span - len(o)}")
    day = o["t"] // 1440
    cnt = day.value_counts()
    bad = cnt[cnt < 0.95 * 1440]
    log.append(f"{sym} 1m: giorni con < 95% dei minuti: {len(bad)} "
               f"{[str(pd.to_datetime(d * 1440, unit='m').date()) for d in sorted(bad.index)[:10]]}")

    # funding
    frames = [read_zip(r[0], 3) for r in rf if r[0]]
    f = pd.concat(frames, ignore_index=True)
    f.columns = ["calc_time", "interval_h", "rate"]
    ft = to_minutes(f["calc_time"].to_numpy())
    f = pd.DataFrame({"t": ft, "rate": f["rate"].astype(float), "iv": f["interval_h"]})
    f = f.drop_duplicates("t", keep="last").sort_values("t")
    f = f[f["t"] < endm]
    np.savez_compressed(os.path.join(bd, f"{sym}_funding.npz"), t=f["t"].to_numpy(np.int64),
                        rate=f["rate"].to_numpy())
    off = int(((f["t"] % 480) != 0).sum())
    gaps = np.diff(f["t"].to_numpy())
    log.append(f"{sym} funding: {len(f)} settlement, fuori dalla griglia 8 h {off}, intervalli diversi da 8 h "
               f"{int((gaps != 480).sum())}, colonna intervallo {sorted(f['iv'].unique().tolist())}")

    # metrics (OI)
    frames = []
    for r in rm:
        if not r[0]:
            continue
        try:
            frames.append(read_zip(r[0], 3))
        except Exception as e:                  # file illeggibile: si dichiara, non si inventa
            log.append(f"{sym} metrics illeggibile {os.path.basename(r[0])}: {e}")
    if frames:
        m = pd.concat(frames, ignore_index=True)
        m.columns = ["create_time", "symbol", "oi"]
        dt = pd.to_datetime(m["create_time"], utc=True)
        mt = (dt - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(minutes=1)
        m = pd.DataFrame({"t": mt.to_numpy(np.int64), "oi": pd.to_numeric(m["oi"], errors="coerce")})
        m = m.dropna().drop_duplicates("t", keep="last").sort_values("t")
        m = m[m["t"] < endm]
        np.savez_compressed(os.path.join(bd, f"{sym}_oi.npz"), t=m["t"].to_numpy(np.int64),
                            oi=m["oi"].to_numpy())
        per_day = (m["t"] // 1440).value_counts()
        low = per_day[per_day < 280]
        log.append(f"{sym} OI: {len(m)} campioni, {pd.to_datetime(m['t'].iloc[0], unit='m')} -> "
                   f"{pd.to_datetime(m['t'].iloc[-1], unit='m')}, giorni con < 280 campioni {len(low)} "
                   f"{[str(pd.to_datetime(d * 1440, unit='m').date()) for d in sorted(low.index)[:10]]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prova", help="un solo mese AAAA-MM (prova dei tempi, nessun file nel repo)")
    a = ap.parse_args()
    t0 = time.time()
    log: list[str] = [f"fonte {BASE}, fine dati {END}, cache {CACHE}"]
    manifest: list[tuple] = []
    for sym in SYMBOLS:
        build(sym, a.prova, log, manifest)
    log.append(f"tempo {time.time() - t0:.0f} s")
    print("\n".join(log))
    if a.prova:
        return
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "qualita.txt"), "w") as fh:
        fh.write("\n".join(log) + "\n")
    with gzip.open(os.path.join(OUT, "manifest.csv.gz"), "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "sha256", "byte", "stato"])
        w.writerows(sorted(manifest))


if __name__ == "__main__":
    sys.exit(main())
