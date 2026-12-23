"""Candele orarie spot Binance BTC ed ETH dal 08/2017 (pagine da 1.000, dieci alla volta)."""
import json, time, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
H = Path(__file__).resolve().parent; FINE = int(pd.Timestamp("2026-12-22 23:00", tz="UTC").timestamp() * 1000)
def pagina(x):
    s, a = x
    for k in range(5):
        try: return json.load(u.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol={s}USDT&interval=1h&limit=1000&startTime={a}&endTime={min(a + 1000 * 3600000 - 1, FINE)}", timeout=20))
        except Exception as e: err = e; time.sleep(1 + k)
    raise err
if __name__ == "__main__":
    for s in ("BTC", "ETH"):
        with ThreadPoolExecutor(10) as P: r = [z for p in P.map(pagina, [(s, a) for a in range(1502942400000, FINE, 1000 * 3600000)]) for z in p]
        d = pd.DataFrame([[pd.Timestamp(z[0], unit="ms")] + [float(q) for q in z[1:6]] for z in r], columns=["t", "open", "high", "low", "close", "vol"]).drop_duplicates("t").set_index("t"); d.to_pickle(H / f"cache/{s}.pkl"); print(s, len(d), d.index[0], d.index[-1], "ore mancanti", len(pd.date_range(d.index[0], d.index[-1], freq="h")) - len(d))
