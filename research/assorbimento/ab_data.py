"""Dati dello studio assorbimento (PREREG.md, par. 3).

Fonte unica: https://data.binance.vision (pubblica, nessuna chiave), User-Agent generico.
  - PERP USD-M  klines 1m BTCUSDT / ETHUSDT 01/2020 -> 11/2026: gli zip sono già nella cache dello studio
    scalping_squeeze (SQ_CACHE/raw/monthly/klines/...); qui si rileggono per POSIZIONE prendendo anche
    volume, quote_volume e taker_buy_quote (sq_data.py legge solo 5 colonne).
  - SPOT        klines 1m BTCUSDT / ETHUSDT 01/2020 -> 11/2026: scaricati in SQ_CACHE/raw/spot/monthly/klines/...
    con verifica del .CHECKSUM (sha256).
  - funding: SQ_CACHE/build/{SYM}_funding.npz (costruito da sq_data.py), riusato com'è.

Colonne dei klines (per posizione, con o senza riga d'intestazione):
  0 open_time | 1 open | 2 high | 3 low | 4 close | 5 volume | 6 close_time | 7 quote_volume | 8 count
  | 9 taker_buy_volume | 10 taker_buy_quote_volume | 11 ignore
ATTENZIONE: gli zip SPOT dal 2025 hanno i tempi in MICROsecondi (prima millisecondi): to_minutes() li riconosce.

Delta taker per minuto ($) = taker_buy_quote - (quote_volume - taker_buy_quote) = 2 * taker_buy_quote - quote_volume.

Costruisce in cache: build/{SYM}_abs_perp.npz e build/{SYM}_abs_spot.npz (t in minuti dall'epoca, o, h, l, c, v, qv, tbq).
Nel repo scrive solo dati/manifest.csv.gz (file, sha256, byte, stato) e dati/qualita.txt. Nessun rendimento.

Uso:  python3 -I ab_data.py                  (scarica lo spot, costruisce tutto; incrementale)
      python3 -I ab_data.py --solo-build     (non scarica: usa solo gli zip presenti)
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
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dati")
CACHE = os.environ.get(
    "SQ_CACHE",
    "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache_binance")
ROOT = "https://data.binance.vision/data"
UA = {"User-Agent": "python-research-client/1.0 (public data download)"}
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
START = date(2020, 1, 1)
END = date(2026, 11, 30)                       # ultimo giorno incluso (PREREG par. 3)
COLS = (0, 1, 2, 3, 4, 5, 7, 10)               # posizioni lette
NAMES = ("t", "o", "h", "l", "c", "v", "qv", "tbq")


def months(a: date, b: date):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def rel_perp(sym: str, y: int, m: int) -> str:
    return f"monthly/klines/{sym}/1m/{sym}-1m-{y}-{m:02d}.zip"           # sotto raw/ (cache dello squeeze)


def rel_spot(sym: str, y: int, m: int) -> str:
    return f"spot/monthly/klines/{sym}/1m/{sym}-1m-{y}-{m:02d}.zip"      # sotto raw/spot/


def url_of(rel: str) -> str:
    if rel.startswith("spot/"):
        return f"{ROOT}/{rel}"
    return f"{ROOT}/futures/um/{rel}"


def _get(url: str, tries: int = 4) -> bytes | None:
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"download fallito: {url}")


def verify(data: bytes, checksum_text: str) -> bool:
    """True se lo sha256 di data è quello scritto nel file .CHECKSUM ("<sha>  <nome>")."""
    exp = checksum_text.split()[0].strip().lower()
    return hashlib.sha256(data).hexdigest() == exp


def fetch(rel: str, download: bool = True) -> tuple[str | None, str, int, str]:
    """CACHE/raw/rel con verifica sha256. Ritorna (path, sha, byte, stato)."""
    dest = os.path.join(CACHE, "raw", rel)
    ok = dest + ".ok"
    if os.path.exists(dest) and os.path.exists(ok):
        return dest, open(ok).read().strip(), os.path.getsize(dest), "cache"
    if not download:
        return None, "", 0, "assente"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    data = _get(url_of(rel))
    if data is None:
        return None, "", 0, "404"
    ck = _get(url_of(rel) + ".CHECKSUM")
    state = "senza_checksum"
    if ck is not None:
        if not verify(data, ck.decode()):       # un secondo tentativo, poi errore
            data = _get(url_of(rel))
            if data is None or not verify(data, ck.decode()):
                raise RuntimeError(f"checksum diverso: {rel}")
        state = "checksum_ok"
    sha = hashlib.sha256(data).hexdigest()
    with open(dest + ".part", "wb") as f:
        f.write(data)
    os.replace(dest + ".part", dest)
    with open(ok, "w") as f:
        f.write(sha)
    return dest, sha, len(data), state


def to_minutes(ts) -> np.ndarray:
    """Tempi dall'epoca in millisecondi O microsecondi -> minuti interi. Soglia 1e14: in ms è l'anno 5138,
    in microsecondi è il 03/03/1973: nessuna ambiguità per dati 2017-2100."""
    ts = np.asarray(ts).astype("int64")
    ms = np.where(ts >= 10**14, ts // 1000, ts)
    return ms // 60000


def parse_klines(raw: bytes) -> dict:
    """CSV dei klines (con o senza intestazione) -> dict di array per POSIZIONE di colonna."""
    first = raw[:400].decode("utf-8", "ignore").split("\n")[0]
    header = 0 if any(ch.isalpha() for ch in first.split(",")[0]) else None
    df = pd.read_csv(io.BytesIO(raw), header=header)
    if df.shape[1] < 11:
        raise ValueError(f"klines con {df.shape[1]} colonne (attese 12)")
    out = {"t": to_minutes(df.iloc[:, 0].to_numpy())}
    for pos, name in zip(COLS[1:], NAMES[1:]):
        out[name] = df.iloc[:, pos].to_numpy(dtype=float)
    return out


def read_zip(path: str) -> dict:
    with zipfile.ZipFile(path) as z:
        return parse_klines(z.read(z.namelist()[0]))


def assemble(parts: list[dict], end: date = END) -> dict:
    """Unisce i mesi: ordina per tempo, toglie i duplicati (resta l'ultimo), taglia dopo la fine dei dati."""
    cat = {k: np.concatenate([p[k] for p in parts]) for k in NAMES}
    order = np.argsort(cat["t"], kind="stable")
    cat = {k: v[order] for k, v in cat.items()}
    keep = np.r_[cat["t"][1:] != cat["t"][:-1], True]
    endm = ((end - date(1970, 1, 1)).days + 1) * 1440
    keep &= cat["t"] < endm
    return {k: v[keep] for k, v in cat.items()}


def delta_usd(qv, tbq):
    """Delta taker in $: acquisti aggressivi meno vendite aggressive."""
    return 2.0 * np.asarray(tbq, float) - np.asarray(qv, float)


def quality(tag: str, d: dict) -> list[str]:
    t = d["t"]
    span = int(t[-1] - t[0] + 1)
    miss = span - len(t)
    day = t // 1440
    u, cnt = np.unique(day, return_counts=True)
    alld = np.arange(day[0], day[-1] + 1)
    full = np.zeros(len(alld), int)
    full[u - day[0]] = cnt
    bad = alld[full < 0.95 * 1440]
    gaps = np.nonzero(np.diff(t) > 1)[0]
    big = sorted(((int(t[g + 1] - t[g] - 1), int(t[g] + 1)) for g in gaps), reverse=True)[:8]
    dl = delta_usd(d["qv"], d["tbq"])
    lines = [
        f"{tag}: {len(t)} minuti, {pd.to_datetime(int(t[0]), unit='m')} -> {pd.to_datetime(int(t[-1]), unit='m')}, "
        f"minuti mancanti {miss}",
        f"{tag}: giorni con < 95% dei minuti: {len(bad)} {[str(np.datetime64(int(x), 'D')) for x in bad[:12]]}",
        f"{tag}: buchi più lunghi (minuti, inizio): "
        f"{[(n, str(pd.to_datetime(s, unit='m'))) for n, s in big]}",
        f"{tag}: taker_buy_quote > quote_volume {int((d['tbq'] > d['qv'] * (1 + 1e-9) + 1e-6).sum())}, "
        f"quote_volume < 0 {int((d['qv'] < 0).sum())}, volume zero {int((d['qv'] == 0).sum())}, "
        f"OHLC incoerenti {int(((d['h'] < np.maximum(d['o'], d['c'])) | (d['l'] > np.minimum(d['o'], d['c']))).sum())}, "
        f"NaN {int(sum(np.isnan(d[k]).sum() for k in NAMES[1:]))}",
        f"{tag}: |delta| medio per minuto {np.abs(dl).mean():,.0f} $",
    ]
    return lines


def build(sym: str, download: bool, log: list[str], manifest: list[tuple]) -> None:
    bd = os.path.join(CACHE, "build")
    os.makedirs(bd, exist_ok=True)
    ym = list(months(START, END))
    for market, relf in (("perp", rel_perp), ("spot", rel_spot)):
        rels = [relf(sym, y, m) for y, m in ym]
        with ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda r: fetch(r, download), rels))
        for rel, r in zip(rels, res):
            manifest.append((rel, r[1], r[2], r[3]))
        miss = [rel.rsplit("/", 1)[1] for rel, r in zip(rels, res) if r[0] is None]
        nock = sum(1 for r in res if r[3] == "senza_checksum")
        mb = sum(r[2] for r in res) / 1e6
        log.append(f"{sym} {market}: file attesi {len(rels)}, presenti {len(rels) - len(miss)}, mancanti {len(miss)} "
                   f"{miss[:6]}, senza checksum {nock}, {mb:.0f} MB")
        parts, micro = [], 0
        for rel, r in zip(rels, res):
            if r[0] is None:
                continue
            with zipfile.ZipFile(r[0]) as z:
                raw = z.read(z.namelist()[0])
            p = parse_klines(raw)
            # controllo esplicito dell'unità: il primo minuto del file deve cadere nel mese del nome
            y, m = (int(x) for x in rel.rsplit("-1m-", 1)[1][:7].split("-"))
            d0 = np.datetime64(int(p["t"][0]) * 60, "s").astype("datetime64[M]")
            if str(d0) != f"{y}-{m:02d}":
                raise RuntimeError(f"tempi fuori dal mese del file: {rel} -> {d0}")
            first = raw[:400].decode("utf-8", "ignore").split("\n")
            tok = first[1 if any(ch.isalpha() for ch in first[0].split(",")[0]) else 0].split(",")[0]
            micro += int(len(tok) >= 16)
            parts.append(p)
        if not parts:
            log.append(f"{sym} {market}: nessun file, niente da costruire")
            continue
        d = assemble(parts)
        log.append(f"{sym} {market}: file con tempi in microsecondi {micro}")
        log.extend(quality(f"{sym} {market}", d))
        np.savez_compressed(os.path.join(bd, f"{sym}_abs_{market}.npz"), **d)
        if market == "perp":                    # coerenza con la serie usata dagli studi 144 e 145
            old = os.path.join(bd, f"{sym}_1m.npz")
            if os.path.exists(old):
                k = np.load(old)
                same = (len(k["t"]) == len(d["t"]) and np.array_equal(k["t"], d["t"])
                        and all(np.array_equal(k[a], d[a]) for a in "ohlc"))
                log.append(f"{sym} perp: OHLC identico a build/{sym}_1m.npz (studi 144-145): {'sì' if same else 'NO'}")
    f = os.path.join(bd, f"{sym}_funding.npz")
    log.append(f"{sym} funding: {'presente' if os.path.exists(f) else 'ASSENTE (lanciare sq_data.py)'} "
               f"({len(np.load(f)['t']) if os.path.exists(f) else 0} settlement)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo-build", action="store_true", help="non scarica nulla")
    a = ap.parse_args()
    t0 = time.time()
    log = [f"fonte {ROOT} (spot e futures/um), fine dati {END}, cache {CACHE}"]
    manifest: list[tuple] = []
    for sym in SYMBOLS:
        build(sym, not a.solo_build, log, manifest)
    log.append(f"tempo {time.time() - t0:.0f} s")
    print("\n".join(log))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "qualita.txt"), "w") as fh:
        fh.write("\n".join(log) + "\n")
    with gzip.open(os.path.join(OUT, "manifest.csv.gz"), "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "sha256", "byte", "stato"])
        w.writerows(sorted(manifest))


if __name__ == "__main__":
    sys.exit(main())
