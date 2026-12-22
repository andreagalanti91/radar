"""tre_nuove · simbolo DefiLlama → serie Binance, accettata solo se il prezzo dell'ultimo giorno coincide (±20/25%): i simboli si ripetono. Uso: python mappa.py <cartella emissions>"""
import json, sys, urllib.request
from pathlib import Path
import pandas as pd
D = Path(__file__).resolve().parent / "dati"; E = Path(sys.argv[1])
f = pd.read_csv(D / "sblocchi.csv.gz"); a = pd.read_csv(D.parents[1] / "premi/cache/alt_1d.csv.gz", usecols=["serie", "data", "close"]).sort_values("data").groupby("serie").tail(1).set_index("serie")
MUL = {"": 1, "1000": 1e3, "1000000": 1e6, "1M": 1e6}
cer = lambda s: next(((p + s + "USDT", m) for p, m in MUL.items() if p + s + "USDT" in a.index), None)  # noqa: E731
x = f[["progetto", "simbolo"]].drop_duplicates().dropna(); x["c"] = x["simbolo"].map(cer); x = x.dropna(); x["serie"] = x["c"].str[0]; x["molt"] = x["c"].str[1].astype(float)
x["tok"] = [json.loads((E / f"{p}.json").read_text())["metadata"]["token"] for p in x["progetto"]]; x["ult"] = x["serie"].map(a["data"]); pr = {}
for d, g in x.groupby("ult"):
    for i in range(0, len(g), 30):
        u = f"https://coins.llama.fi/prices/historical/{int(pd.Timestamp(d).timestamp()) + 86000}/" + ",".join(g["tok"][i:i + 30]) + "?searchWidth=24h"
        pr.update({k: v["price"] for k, v in json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read())["coins"].items()})
x["r"] = x["tok"].map(pr) * x["molt"] / x["serie"].map(a["close"]); ok = x["r"].between(.8, 1.25)
print(len(x), "candidati,", ok.sum(), "accettati"); print(x[~ok][["progetto", "serie", "ult", "r"]].to_string())
x[ok].drop_duplicates("serie")[["progetto", "simbolo", "serie"]].to_csv(D / "mappa.csv", index=False)
