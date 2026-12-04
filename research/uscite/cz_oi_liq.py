"""Storico giornaliero Coinalyze di open interest (USD) e liquidazioni long/short (USD) dei perp BTC/ETH su Binance, Bybit, OKX.
Gira SOLO nel workflow manuale cz_storico.yml (segreto COINALYZE_API_KEY); scrive cz_oi_liq.csv (artifact). Nessuna chiave nel repo."""
import os, sys, time, datetime as dt
import pandas as pd, requests
KEY = os.environ.get("COINALYZE_API_KEY", "").strip()
if not KEY: sys.exit("manca COINALYZE_API_KEY")
SYM = {"BTC": {"binance": "BTCUSDT_PERP.A", "bybit": "BTCUSDT.6", "okx": "BTCUSDT_PERP.3"},
       "ETH": {"binance": "ETHUSDT_PERP.A", "bybit": "ETHUSDT.6", "okx": "ETHUSDT_PERP.3"}}
def get(path, params):
    for _ in range(6):
        r = requests.get(f"https://api.coinalyze.net/v1/{path}", params=params, headers={"api_key": KEY}, timeout=30)
        if r.status_code == 429: time.sleep(float(r.headers.get("Retry-After", 5)) + 1); continue
        r.raise_for_status(); return r.json()
    raise RuntimeError("429 ripetuti")
rows = {}
for asset, m in SYM.items():
    inv = {v: k for k, v in m.items()}
    for y in range(2019, 2027):
        fr = int(dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc).timestamp()); to = int(dt.datetime(y + 1, 1, 1, tzinfo=dt.timezone.utc).timestamp()) - 1
        base = {"symbols": ",".join(m.values()), "interval": "daily", "from": fr, "to": to, "convert_to_usd": "true"}
        for x in get("open-interest-history", base):
            for h in x.get("history") or []:
                rows.setdefault((asset, inv[x["symbol"]], h["t"]), {})["oi_usd"] = h.get("c")
        time.sleep(1.5)
        for x in get("liquidation-history", base):
            for h in x.get("history") or []:
                d = rows.setdefault((asset, inv[x["symbol"]], h["t"]), {}); d["liq_long_usd"], d["liq_short_usd"] = h.get("l"), h.get("s")
        time.sleep(1.5)
d = pd.DataFrame([dict(asset=a, ex=e, t=t, **v) for (a, e, t), v in rows.items()])
d["date"] = pd.to_datetime(d["t"], unit="s").dt.date
d = d.drop_duplicates(["asset", "ex", "date"]).sort_values(["asset", "ex", "date"]); d.to_csv("cz_oi_liq.csv", index=False)
print(d.groupby(["asset", "ex"]).agg(dal=("date", "min"), al=("date", "max"), n=("date", "count"), oi=("oi_usd", "count"), liq=("liq_long_usd", "count")))
