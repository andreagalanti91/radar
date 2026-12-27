"""Regola 6, arrivo calmo (PREREG, aggiunta 2): prova unica su sei monete nuove, poi contorno su BTC."""
import json, pickle, sys, numpy as np, pandas as pd, pr as p, esegui as E; from pr import h
NUOVE = "ADA DOGE LINK BCH TRX AVAX".split(); J = h.CTX.index("volume 1h"); SOGLIA = float(open("soglia.txt").read())
def mon(a):
    z = h.Mon(a); x = h.setup(z); X, _ = h.dati(z, x); o, per = p.esito(z, x, x[:, 1], x[:, 4], 0.); e = x[:, 0].astype(int); co = X[:, 2] >= .03; return dict(x=x, X=X, o=o, per=per, oc=o, perc=per, R=np.clip(o[:, 0] / per, -1.5, 4), y=z.anno[e], w=z.sett[e // 1440], grado=np.where(co & (x[:, 6] > 0), 2, np.where(co, 1, 0)))
def confronto(L, gr, a=2018, b=2026):
    c = lambda n, i: np.concatenate([(t[n] if i is None else t[n][:, i])[(t["grado"] == gr) & (t["y"] >= a) & (t["y"] <= b)] for t in L]); v, R, w = c("X", J), c("R", None), c("w", None); k = np.exp(v) <= SOGLIA; d = R[k].mean() - R[~k].mean(); f = np.where(k, (R - R[k].mean()) / k.sum(), -(R - R[~k].mean()) / (~k).sum()); _, i = np.unique(w, return_inverse=True); t = d / np.sqrt((np.bincount(i, f) ** 2).sum()); return dict(calmi=int(k.sum()), agitati=int((~k).sum()), R_calmi=R[k].mean(), R_agitati=R[~k].mean(), giuste_calmi=(R[k] > 0).mean(), giuste_agitati=(R[~k] > 0).mean(), t=t, p=E.pv(t))
if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(2) as q: N = dict(zip(NUOVE, q.map(mon, NUOVE)))
    T = pickle.load(open(p.K / "T.pkl", "rb")); o = dict(soglia=SOGLIA, prova=confronto(list(N.values()), 2), nuove_medi=confronto(list(N.values()), 1), per_moneta={a: confronto([t], 2) for a, t in N.items()}, vecchie_forti=confronto(list(T.values()), 2), btc=confronto([T["BTC"]], 2), btc_18_22=confronto([T["BTC"]], 2, 2018, 2022), btc_23_26=confronto([T["BTC"]], 2, 2023, 2026)); t = T["BTC"]; k = np.exp(t["X"][:, J]) <= SOGLIA
    for n, m in (("forti", t["grado"] == 2), ("forti calmi", (t["grado"] == 2) & k), ("forti agitati", (t["grado"] == 2) & ~k)): o["conto " + n] = E.conto(p.opera(t, m), 2018, 2026) | {"21-26": E.conto(p.opera(t, m))}
    json.dump(o, open("calmo.json", "w"), indent=1, default=float)
    for n, v in o.items(): print(n, {a: (round(float(b), 3) if not isinstance(b, dict) else round(b["fine"])) for a, b in v.items()} if n != "per_moneta" and isinstance(v, dict) else {a: (b["calmi"], round(b["R_calmi"], 3), b["agitati"], round(b["R_agitati"], 3)) for a, b in v.items()} if isinstance(v, dict) else v)
