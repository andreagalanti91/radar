import sys, json; sys.path.insert(0, "/home/user/radar")
import numpy as np, pandas as pd, rs, run, controlli as K, confronto as Z
from c2 import V, b
A, F = "2018-01-01", "2026-12-24"; d = rs.carica(); D = rs.Dati(d)
for k, nm in (("V4", "operazioni_4h.csv"), ("V5", "operazioni_1h.csv"), ("F1", "operazioni_f1.csv")):
    tf, r, c = V[k]; t = D.una(tf, r, c, A, F); t.to_csv(nm, index=False); q = rs.conto(t); print(k, b(t), "PF", round(q["pf"], 2), "long", b(t[t.lato > 0]), "short", b(t[t.lato < 0])); u = t.iloc[-3:][["ingresso", "uscita", "lato", "p_in", "r", "sd", "tp"]]; print(u.to_string())
t = pd.read_csv("operazioni_4h.csv"); x = K.indipendente(d, A, F, 4, 1, 30); print("riscrittura 4h", len(x), len(t), (x.e.values == t.e.values).all() and (x.x.values == t.x.values).all() if len(x) == len(t) else "DIVERSE", np.abs(x.r.values - t.r.values).max() if len(x) == len(t) else "")
W = {k: [] for k in V}; M = {k: [] for k in V}
for s in "ETH BNB SOL XRP ADA DOGE LTC LINK BCH TRX AVAX".split():
    e = rs.carica(s + "USDT"); e = e[e.close.notna()]; e = e[e.index[0].normalize() + pd.Timedelta(days=1):]; E = rs.Dati(e, "ETHUSDT" if s == "ETH" else "BTCUSDT"); n = len(E.C)
    if s != "ETH": E.cl, E.cs = np.arange(n) * .0003 / 96, np.zeros(n)
    for k, (tf, r, c) in V.items():
        q = E.una(tf, r, c, max(pd.Timestamp(A), e.index[0]), F); q["s"] = s; W[k].append(q); g = rs.conto(q); M[k].append((s, g["n"], round(g["wr"], 3), round(g["fine"]), round(g["dd"], 3), round(g["pf"], 2)))
json.dump(M, open("cache/monete.json", "w"))
for k in V:
    q = pd.concat(W[k]); q["v"] = np.minimum(1, .02 / q.sd) * q.r; q["w"] = q.ingresso.dt.to_period("W")
    for nm, z in (("tutto", q), ("18-22", q[q.ingresso < "2023"]), ("23-26", q[q.ingresso >= "2023"])):
        g = z.groupby("w").v.sum(); m = z.v.mean(); es = np.sqrt(((g - z.groupby("w").size() * m) ** 2).sum()) / len(z); print(k, nm, "op", len(z), "vinte", round((z.r > 0).mean() * 100, 1), "media sul conto % ", round(m * 100, 3), "t (per settimana)", round(m / es, 2))
f = D.n // 16; rh, rl, poc, lat, vm, vd, tr = D.livelli("4h", 3); print("ora: range settimana prec.", rl[-1], (rl[-1] + rh[-1]) / 2, rh[-1], "VWAP mese", round(vm[-1]), "chiusura", D.C[-1], D.idx[-1], "min/max settimana", D.L[D.idx >= "2026-12-21"].min(), D.H[D.idx >= "2026-12-21"].max())
from radar import weekly as wk; from radar.data import load_all; from radar.features import build_features
fb = build_features(load_all()); fb = fb[fb.close.notna()][:"2026-12-21"]; w = wk.simulate(fb, start="2021-01-01")["equity"].dropna()
for k, nm in (("4h", "operazioni_4h.csv"), ("1h", "operazioni_1h.csv")):
    e = Z.giorn(pd.read_csv(nm, parse_dates=["ingresso", "uscita"]), D); e = e[w.index[0]:w.index[-1]]; m = pd.DataFrame({"w": w.resample("ME").last().pct_change(), "r": e.resample("ME").last().pct_change()}).dropna(); mix = (1 + (w.pct_change().fillna(0) + e.pct_change().fillna(0)) / 2).cumprod(); som = (1 + w.pct_change().fillna(0) + e.pct_change().fillna(0)).cumprod(); print(k, "dal 2021:", Z.mis(e), "| W3.2 BTC", Z.mis(w), "| meta e meta", Z.mis(mix), "| correlazione", round(m.corr().iloc[0, 1], 2))
