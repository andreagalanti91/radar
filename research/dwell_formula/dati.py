"""Candele al minuto di BTC dal 2020. Bybit: archivio MT4 (ora del file = UTC+3, corretta qui) + scambi giornalieri dove manca; buchi da Binance. Uso: dati.py <cartella con k.pkl e g/*.csv>"""
import sys, glob, numpy as np, pandas as pd
S = sys.argv[1]; k = pd.read_pickle(S + "/k.pkl")[list("ohlc")]; k.index = k.index - pd.Timedelta(hours=3); z = np.load("../dwell_2026/cache/BTCUSDT_1m.npz"); x = z["x"]
b = pd.DataFrame(x[:, :4], pd.to_datetime(int(z["t0"]) + np.arange(len(x)), unit="m"), list("ohlc")).dropna(); b[b.index >= "2017-08-17"].to_pickle(S + "/bin.pkl"); b = b[b.index >= "2020-01-01"]
g = pd.concat([pd.read_csv(f, header=None, names=list("tohlcv")) for f in sorted(glob.glob(S + "/g/*.csv"))]); g.index = pd.to_datetime(g.t, unit="s"); g = g[list("ohlc")]
k = pd.concat([k[~k.index.isin(g.index)], g]).sort_index(); j = pd.concat([k.c, b.c], axis=1, join="inner", keys=["y", "b"]); s = (j.y / j.b - 1).abs(); m = s.groupby(s.index.to_period("M")).mean() * 100
print("scarto medio mensile %%: massimo %.3f (%s), mediano %.3f" % (m.max(), m.idxmax(), m.median())); print(m[m > .15].round(3).to_string())
pd.concat([k, b[~b.index.isin(k.index)]]).sort_index().to_pickle(S + "/k3.pkl")
