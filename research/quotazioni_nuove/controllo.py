"""Controllo indipendente dopo il verdetto (descrittivo): studio di eventi scritto da zero, senza qn_motore/pr_ls. Per ogni quotazione: short dal 15° al 180° giorno,
long BTC dello stesso importo, senza ribilanciare; prezzo e funding separati. Più l'unione con W3.2."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; R = H.parents[1]; sys.path[:0] = [str(R)]
d = pd.read_csv(R / "research/premi/cache/alt_1d.csv.gz", parse_dates=["data"])
esc = {x + "USDT" for r in (R / "research/premi/escluse.txt").read_text().splitlines() for x in r.split("#")[0].split()}
btc = d[d.serie == "BTCUSDT"].set_index("data"); r = []
for s, g in d[~d.serie.isin(esc) & ~d.serie.str.contains("#|SETTLED")].groupby("serie"):
    if g.data.iloc[0] < pd.Timestamp("2020-01-08") or len(g) < 22: continue
    g = g.set_index("data"); x = g.iloc[15:180]; b = btc.reindex(x.index)
    if g.quote_volume.iloc[:15].median() < 5e6 or x.f.isna().mean() > .05: continue
    p0 = x.open.iloc[0]; fs = (x.f * x.open / p0).sum(); fb = (b.f * b.open / b.open.iloc[0]).sum()
    r.append(dict(serie=s, anno=x.index[0].year, dopo=x.index[0] >= pd.Timestamp("2025-02-10"), gg=len(x), moneta=x.close.iloc[-1] / p0 - 1, btc=b.close.iloc[-1] / b.open.iloc[0] - 1,
                  fund_short=fs, fund_btc=-fb, sotto=g.close.iloc[14] < g.close.iloc[0], max=x.high.max() / p0 - 1))
e = pd.DataFrame(r); e["prezzo"] = e.btc - e.moneta; e["totale"] = e.prezzo + e.fund_short + e.fund_btc
o = [f"{len(e)} quotazioni · rendimenti in % dell'importo per evento, dal 15° al 180° giorno (o fine dati), senza costi"]
t = lambda g: pd.Series({"n": len(g), "moneta mediana": 100 * g.moneta.median(), "moneta media": 100 * g.moneta.mean(), "scese contro BTC %": 100 * (g.prezzo > 0).mean(), "short+BTC prezzo medio": 100 * g.prezzo.mean(),
                         "funding short medio": 100 * g.fund_short.mean(), "totale medio": 100 * g.totale.mean(), "totale mediano": 100 * g.totale.median(), "raddoppiate %": 100 * (g["max"] >= 1).mean()})
o += [e.groupby("anno")[e.columns.tolist()].apply(t).round(1).to_string(), "\ntutte / dal 10/02/2025 / sotto il primo giorno al 15°:", pd.DataFrame({"tutte": t(e), "D": t(e[e.dopo]), "sotto": t(e[e.sotto])}).round(1).to_string()]
s = pd.read_csv(H / "settimane.csv", index_col=0, parse_dates=True)
from radar import weekly as W; import radar.data as D; from radar.features import build_features
f = build_features(D.load_all()); f = f[f.close.notna()]; q = W.simulate(f)["equity"]
w = pd.Series([q.asof(x + pd.Timedelta(days=6)) / q.asof(x - pd.Timedelta(days=1)) - 1 for x in s.index], s.index)["2021-01-11":]
o.append("\nUnione con W3.2 (settimanale dal 01/2021, solo descrittivo):")
def m(y): e_ = (1 + y).cumprod(); a = len(y) / 52.18; dd = (e_ / e_.cummax().clip(lower=1) - 1).min(); c = e_.iloc[-1] ** (1 / a) - 1; return f"CAGR {100*c:.1f}% DD settimanale {100*dd:.1f}% CAGR/DD {c/-dd:.2f}"
for n in ("N1", "N2"):
    y = s[f"{n} netto"].reindex(w.index).fillna(0); o.append(f"  {n}: correlazione {w.corr(y):+.2f}; W3.2 {m(w)}; 80/20 {m(.8*w+.2*y)}; 80/20 con liquidità a zero {m(.8*w)}")
(H / "controllo.txt").write_text("\n".join(o) + "\n"); print("\n".join(o))
