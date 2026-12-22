"""flussi_spot · candele giornaliere spot Binance (data-api pubblica) per i simboli USDT, anche tolti dalla quotazione, che hanno un perp in premi/cache.
Scrive cache/spot_1d.csv.gz (serie, data, quote, tbq). Uso: python3 -I fs_scarica.py"""
import hashlib, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd, requests
HERE = Path(__file__).resolve().parent; B = "https://data-api.binance.vision/api/v3"; FINE = pd.Timestamp("2026-12-01")
S = requests.Session(); S.headers["User-Agent"] = "RadarSignal/1.0 (+https://github.com/andreagalanti91/radar)"
def g(p, **k):
    for i in range(5):
        r = S.get(B + p, params=k, timeout=25)
        if r.status_code == 200: return r.json()
        if r.status_code in (429, 418): time.sleep(int(r.headers.get("retry-after", 20)))
        else: time.sleep(2 * (i + 1))
    r.raise_for_status()
def base(s): return re.sub(r"^(1000000|1000|1M)(?=[A-Z])", "", re.sub(r"_?SETTLED", "", s.split("#")[0]))
def k(s):
    o, t = [], int(pd.Timestamp("2019-09-01").timestamp() * 1000)
    while True:
        j = g("/klines", symbol=s, interval="1d", limit=1000, startTime=t); o += j
        if len(j) < 1000: break
        t = j[-1][0] + 86400000
    d = pd.DataFrame(o)
    if not len(d): return None
    return pd.DataFrame({"spot": s, "data": pd.to_datetime(d[0], unit="ms"), "quote": d[7].astype(float).round(0), "tbq": d[10].astype(float).round(0)}).query("data < @FINE")
if __name__ == "__main__":
    perp = pd.read_csv(HERE.parent / "premi/cache/alt_1d.csv.gz", usecols=["serie"])["serie"].unique()
    noti = {x["symbol"]: x["status"] for x in g("/exchangeInfo")["symbols"]}; vuole = sorted({base(s) for s in perp}); ci = [s for s in vuole if s in noti]
    with ThreadPoolExecutor(8) as ex: d = pd.concat([x for x in ex.map(k, ci) if x is not None])
    p = HERE / "cache/spot_1d.csv.gz"; d.to_csv(p, index=False, compression={"method": "gzip", "mtime": 0})
    tolti = sum(noti[s] != "TRADING" for s in ci)
    (HERE / "MANIFEST.txt").write_text(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  cache/spot_1d.csv.gz  {p.stat().st_size}\n")
    print("perp", len(vuole), "· con spot", len(ci), "di cui non più scambiati", tolti, "· senza spot", len(vuole) - len(ci), "· righe", len(d))
