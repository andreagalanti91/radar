"""DVOL giornaliero di BTC (Deribit, API pubblica) → dati/dvol_btc_1d.csv. A pagine, dal 24/03/2021 all'ultimo giorno chiuso."""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={a}&end_timestamp={b}&resolution=1D"
ms = lambda d: int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() * 1000)  # noqa: E731
a0, b, righe = ms("2021-03-24"), ms("2027-01-01"), {}
while True:
    q = urllib.request.Request(URL.format(a=a0, b=b), headers={"User-Agent": "research-client/1.0"})
    r = json.load(urllib.request.urlopen(q, timeout=30))["result"]
    for t, o, h, l, c in r["data"]:
        righe[datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m-%d")] = (o, h, l, c)
    if not r.get("continuation") or not r["data"] or r["continuation"] <= a0:
        break
    b = r["continuation"]; time.sleep(0.3)
with open(HERE / "dati/dvol_btc_1d.csv", "w") as fh:
    fh.write("date,open,high,low,close\n")
    for d in sorted(righe):
        fh.write(d + "," + ",".join(str(x) for x in righe[d]) + "\n")
print(len(righe), min(righe), max(righe))
