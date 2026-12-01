"""Storico giornaliero Coinalyze dei perp BTC/ETH su Binance, Bybit, OKX (volume e volume in acquisto a mercato).
Gira SOLO nel workflow manuale cz_storico.yml (segreto COINALYZE_API_KEY); scrive cz_storico.csv (artifact). Nessuna chiave nel repo."""
import os, sys, time, datetime as dt
import pandas as pd, requests
KEY = os.environ.get("COINALYZE_API_KEY", "").strip()
if not KEY: sys.exit("manca COINALYZE_API_KEY")
SYM = {"BTC": {"binance": "BTCUSDT_PERP.A", "bybit": "BTCUSDT.6", "okx": "BTCUSDT_PERP.3"},
       "ETH": {"binance": "ETHUSDT_PERP.A", "bybit": "ETHUSDT.6", "okx": "ETHUSDT_PERP.3"}}
rows = []
def get(params):
    for _ in range(5):
        r = requests.get("https://api.coinalyze.net/v1/ohlcv-history", params=params, headers={"api_key": KEY}, timeout=30)
        if r.status_code == 429: time.sleep(float(r.headers.get("Retry-After", 5)) + 1); continue
        r.raise_for_status(); return r.json()
    raise RuntimeError("429 ripetuti")
for asset, m in SYM.items():
    inv = {v: k for k, v in m.items()}
    for y in range(2019, 2027):
        fr = int(dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc).timestamp()); to = int(dt.datetime(y + 1, 1, 1, tzinfo=dt.timezone.utc).timestamp()) - 1
        for x in get({"symbols": ",".join(m.values()), "interval": "daily", "from": fr, "to": to}):
            for h in x.get("history") or []:
                rows.append(dict(asset=asset, ex=inv[x["symbol"]], t=h["t"], o=h.get("o"), c=h.get("c"), v=h.get("v"), bv=h.get("bv")))
        time.sleep(1.5)
d = pd.DataFrame(rows); d["date"] = pd.to_datetime(d["t"], unit="s").dt.date
d.drop_duplicates(["asset", "ex", "date"]).sort_values(["asset", "ex", "date"]).to_csv("cz_storico.csv", index=False)
print(d.groupby(["asset", "ex"])["date"].agg(["min", "max", "count"]))
