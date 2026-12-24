"""Candele spot Binance a 15 minuti dal 2018 (API pubblica dei dati), con volume in dollari e acquisti aggressivi (taker)."""
import json, sys, time, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
Q = Path(__file__).parent / "cache"
MS = 15 * 60 * 1000
def pagina(a):
    s, t = a
    for k in range(6):
        try:
            return json.load(u.urlopen(u.Request(f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=15m&startTime={t}&endTime={t+1000*MS-1}&limit=1000",
                                                 headers={"User-Agent": "RadarSignal/1.0"}), timeout=20))
        except Exception as e:
            err = e; time.sleep(1 + 2 * k)
    raise err
def main(s, da="2017-10-01", a="2026-12-24"):
    t0, t1 = (int(pd.Timestamp(x).timestamp() * 1000) for x in (da, a))
    with ThreadPoolExecutor(4) as p:
        r = [x for g in p.map(pagina, [(s, t) for t in range(t0, t1, 1000 * MS)]) for x in g]
    d = pd.DataFrame([[pd.Timestamp(x[0], unit="ms"), *map(float, (x[1], x[2], x[3], x[4], x[7], x[10]))] for x in r],
                     columns=["t", "open", "high", "low", "close", "q", "tbq"]).drop_duplicates("t").sort_values("t")
    d = d[d.t < pd.Timestamp(a)]
    d.to_csv(Q / f"{s}_15m.csv.gz", index=False)
    g = d.t.diff().dt.total_seconds() / 900
    print(s, len(d), d.t.iloc[0], d.t.iloc[-1], "buchi", int((g > 1).sum()), "candele mancanti", int((g[g > 1] - 1).sum()))
if __name__ == "__main__":
    main(sys.argv[1])
