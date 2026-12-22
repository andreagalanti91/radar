"""tre_nuove · dati: sblocchi (DefiLlama), oro (GLD, Yahoo), BTC lungo (CoinMetrics). Uso: python scarica.py <cartella emissions>"""
import csv, gzip, io, json, sys, time, urllib.request
from pathlib import Path

import pandas as pd

QUI = Path(__file__).resolve().parent; DATI = QUI / "dati"; E = Path(sys.argv[1])


def get(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read()
        except Exception:
            if k == 3: raise
            time.sleep(2 * k + 1)


def sblocchi():
    d = {}
    for p in sorted(E.glob("*.json")):
        x = json.loads(p.read_text()); m = x.get("metadata") or {}
        if m.get("token") and m.get("events"): d[p.stem] = (m["token"], m["events"], x)
    tok = sorted({v[0] for v in d.values()}); sim = {}
    for i in range(0, len(tok), 40):
        r = json.loads(get("https://coins.llama.fi/prices/current/" + ",".join(tok[i:i + 40])))["coins"]; sim.update({k: v.get("symbol", "").upper() for k, v in r.items()})
    righe = []
    for nome, (t, ev, x) in d.items():
        s = sim.get(t, "")
        # offerta già sbloccata alla vigilia dell'evento = somma delle categorie documentate, dal calendario
        off = {}
        for c in (x.get("documentedData") or {}).get("data") or []:
            for r in c.get("data") or []: off[r["timestamp"]] = off.get(r["timestamp"], 0) + (r.get("unlocked") or 0)
        so = pd.Series(off).sort_index() if off else pd.Series(dtype=float)
        for e in ev:
            if e.get("unlockType") != "cliff" or not e.get("noOfTokens"): continue
            ts = int(e["timestamp"]); g = so[so.index < ts - 43200]
            righe.append([nome, s, pd.Timestamp(ts, unit="s").date(), e.get("category"), float(sum(z or 0 for z in e["noOfTokens"])), float(g.iloc[-1]) if len(g) else 0.0, (x.get("supplyMetrics") or {}).get("maxSupply")])
    f = pd.DataFrame(righe, columns=["progetto", "simbolo", "data", "categoria", "token", "circolante", "massima"])
    f.sort_values(["progetto", "data"]).to_csv(DATI / "sblocchi.csv.gz", index=False)
    print(len(f), "sblocchi in blocco;", f.simbolo.nunique(), "simboli;", (f.simbolo == "").sum(), "senza simbolo")


def oro():
    j = json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/GLD?period1=1100000000&period2=1796083200&interval=1d"))["chart"]["result"][0]
    s = pd.Series(j["indicators"]["adjclose"][0]["adjclose"], index=pd.to_datetime(j["timestamp"], unit="s").date, name="gld").dropna(); s.index.name = "data"
    s.to_csv(DATI / "gld.csv"); print("GLD", s.index[0], s.index[-1], len(s))


def btc():
    u = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d&start_time=2011-01-01&end_time=2026-11-30&page_size=10000"
    r = json.loads(get(u))["data"]; s = pd.Series([float(x["PriceUSD"]) for x in r], index=[x["time"][:10] for x in r], name="btc"); s.index.name = "data"
    s.to_csv(DATI / "btc.csv"); print("BTC", s.index[0], s.index[-1], len(s))


if __name__ == "__main__": sblocchi(); oro(); btc()
