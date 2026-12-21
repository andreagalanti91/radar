"""premi · SCARICO dall'archivio pubblico data.binance.vision (nessuna chiave, nessuna API bloccata).

Uso:  python3 -I research/premi/pr_scarica.py elenco|alt|buchi|btceth   (riprendibile: i file già presenti non si riscaricano)
  elenco  = simboli dei perp USDT-M (candele e funding mensili) così come sono nell'archivio, delistati compresi
  alt     = candele 1d mensili e funding mensile di ogni simbolo ...USDT dell'elenco (comprese le versioni SETTLED dei delistati)
  buchi   = giorni mancanti nei file mensili (l'archivio ne ha: fine febbraio e 1–2 aprile 2022) presi dai file giornalieri
  btceth  = candele 1h mensili spot, perp e prezzo di riferimento (mark) di BTC ed ETH, e funding mensile
I file grezzi vanno in RAW (scratchpad): sono dati esterni, letti solo come CSV dentro lo zip. pr_pannelli.py li riduce ai
file compatti in research/premi/cache. Si ferma al mese FINE (compreso).
"""
from __future__ import annotations

import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

RAW = Path(os.environ.get("PREMI_RAW", "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/premi/raw"))
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DL = "https://data.binance.vision/"
FINE = "2026-11"
UA = {"User-Agent": "research-backtest/1.0 (public archive reader)"}
S = requests.Session()
S.headers.update(UA)
S.mount("https://", requests.adapters.HTTPAdapter(pool_connections=16, pool_maxsize=16))


def _get(url: str, params=None) -> requests.Response:
    for k in range(6):
        try:
            r = S.get(url, params=params, timeout=60)
            if r.status_code == 200:
                return r
        except requests.RequestException:
            r = None
        if r is not None and r.status_code == 404:
            raise FileNotFoundError(url)
        time.sleep(1.5 * 2 ** k)
    raise RuntimeError(f"scarico fallito: {url}")


def lista(prefix: str, cartelle: bool) -> list[str]:
    out, marker = [], ""
    while True:
        p = {"prefix": prefix, "marker": marker}
        if cartelle:
            p["delimiter"] = "/"
        t = _get(S3, p).text
        el = re.findall(r"<CommonPrefixes><Prefix>([^<]+)</Prefix>", t) if cartelle else re.findall(r"<Key>([^<]+)</Key>", t)
        out += el
        if "<IsTruncated>true</IsTruncated>" not in t or not el:
            return out
        m = re.search(r"<NextMarker>([^<]+)</NextMarker>", t)
        marker = m.group(1) if m else el[-1]


def scarica(key: str) -> int:
    dst = RAW / key
    if dst.exists() and dst.stat().st_size > 0:
        return 0
    dst.parent.mkdir(parents=True, exist_ok=True)
    b = _get(DL + key).content
    tmp = dst.with_suffix(".part")
    tmp.write_bytes(b)
    tmp.rename(dst)
    return 1


def mese(key: str) -> str:
    m = re.search(r"(\d{4}-\d{2})\.zip$", key)
    return m.group(1) if m else ""


def chiavi(prefix: str) -> list[str]:
    return [k for k in lista(prefix, False) if k.endswith(".zip") and mese(k) and mese(k) <= FINE]


def buchi() -> None:
    """Per ogni simbolo prova i file giornalieri dei giorni assenti fra la prima e l'ultima candela mensile."""
    from pr_pannelli import candele
    import pandas as pd
    ks = []
    for d in sorted((RAW / "data/futures/um/monthly/klines").glob("*/1d")):
        s = d.parent.name
        k = candele(f"data/futures/um/monthly/klines/{s}/1d")
        if k is None or not re.search(r"USDT(_?SETTLED)*$", s):
            continue
        m = pd.date_range(k.index[0], k.index[-1], freq="D").difference(k.index)
        ks += [f"data/futures/um/daily/klines/{s}/1d/{s}-1d-{x.date()}.zip" for x in m]
    def prova(key):
        try:
            return scarica(key)
        except FileNotFoundError:
            return -1
    with ThreadPoolExecutor(12) as ex:
        r = list(ex.map(prova, ks))
    print(len(ks), "giorni mancanti:", sum(x >= 0 for x in r), "recuperati dai file giornalieri,", sum(x < 0 for x in r), "assenti anche lì")


def main(cosa: str) -> None:
    if cosa == "buchi":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        return buchi()
    RAW.mkdir(parents=True, exist_ok=True)
    fsim = RAW / "simboli.txt"
    if cosa == "elenco":
        a = {x.rstrip("/").split("/")[-1] for x in lista("data/futures/um/monthly/klines/", True)}
        b = {x.rstrip("/").split("/")[-1] for x in lista("data/futures/um/monthly/fundingRate/", True)}
        fsim.write_text("\n".join(sorted(a)) + "\n")
        (RAW / "simboli_funding.txt").write_text("\n".join(sorted(b)) + "\n")
        print(len(a), "simboli con candele,", len(b), "con funding")
        return
    if cosa == "alt":
        sim = [s for s in fsim.read_text().split() if re.search(r"USDT(_?SETTLED)*$", s)]
        pref = [f"data/futures/um/monthly/klines/{s}/1d/" for s in sim] + [f"data/futures/um/monthly/fundingRate/{s}/" for s in sim]
    else:
        pref = []
        for s in ("BTCUSDT", "ETHUSDT"):
            pref += [f"data/spot/monthly/klines/{s}/1h/", f"data/futures/um/monthly/klines/{s}/1h/",
                     f"data/futures/um/monthly/markPriceKlines/{s}/1h/", f"data/futures/um/monthly/fundingRate/{s}/"]
    with ThreadPoolExecutor(12) as ex:
        ks = [k for l in ex.map(chiavi, pref) for k in l]
        print(len(ks), "file da avere", flush=True)
        n = 0
        for i, r in enumerate(ex.map(scarica, ks)):
            n += r
            if i % 2000 == 0:
                print(i, "controllati,", n, "nuovi", flush=True)
    print("finito:", len(ks), "file,", n, "nuovi")


if __name__ == "__main__":
    main(sys.argv[1])
