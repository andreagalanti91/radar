"""Blocchi A e B del PREREG. Uso: python run.py  (richiede l'archivio scaricato)"""
import sys, json, numpy as np, pandas as pd, bal as B
from concurrent.futures import ProcessPoolExecutor as PP
def prep(m): D = B.carica(m); return m, D, B.griglia(D, m), B.fund(m)
def ev(G, v=1, **k): return {m: [t for t in B.accensioni(G[m], verso=v, **k) if B.DA <= t < B.FINE] for m in G}
def dopo(X, m, t, h):
    j = int((t - X[m]["i"][0]) / B.MIN) - 1; e = j + h; return np.log(X[m]["c"][e] / X[m]["c"][j]) if e < len(X[m]["c"]) else np.nan
if __name__ == "__main__":
    with PP(4) as ex: R = list(ex.map(prep, B.M))
    X = {r[0]: r[1] for r in R}; G = {r[0]: r[2] for r in R}; F = {r[0]: r[3] for r in R}; SU, GIU = ev(G), ev(G, -1); pd.to_pickle((G, SU, GIU), B.RAW + "/griglie.pkl")
    print("accensioni su ", {m: len(v) for m, v in SU.items()}, "\naccensioni giù", {m: len(v) for m, v in GIU.items()})
    print("\nA · rendimento dopo (%, media | mediana | quota > 0), fra parentesi momenti a caso"); r = np.random.default_rng(1)
    for nome, E in (("SU", SU), ("GIU", GIU)):
        for gr, ms in (("BTC", ["BTC"]), ("ETH SOL", ["ETH", "SOL"]), ("ZEC", ["ZEC"]), ("tutte", B.M)):
            for per, a, b in (("sviluppo", B.DA, B.TAGLIO), ("prova", B.TAGLIO, B.FINE)):
                L = [(m, t) for m in ms for t in E[m] if a <= t < b]; s = f"{nome} {gr:8}{per:9}n {len(L):4} "
                for h, nh in ((15, "15m"), (60, "1h"), (240, "4h"), (1440, "24h"), (4320, "72h")):
                    q = 100 * np.array([dopo(X, m, t, h) for m, t in L]); idx = {m: G[m].index[(G[m].index >= a) & (G[m].index < b)] for m in ms}; c = 100 * np.array([dopo(X, m, idx[m][r.integers(len(idx[m]))], h) for m, _ in L for _ in range(10)]); s += f"| {nh} {np.nanmean(q):+.2f} {np.nanmedian(q):+.2f} {100*np.nanmean(q>0):.0f}% ({np.nanmean(c):+.2f}) "
                print(s)
    K = ["B1", "B2", "B3", "B4", "B5", "B6", "B7"]; out, P, TT = [], [], []
    for k in K + ["GIU"]:
        E = GIU if k == "GIU" else SU; T = B.regola(k, X, G, F, E); TT.append(T.assign(regola=k)); a, b = T[T.g < B.TAGLIO], T[T.g >= B.TAGLIO]; p = B.p_settimane(T); P += [p] if k != "GIU" else []
        x2, r5 = B.regola(k, X, G, F, E, cx=2.), B.regola(k, X, G, F, E, ritardo=5); out.append(dict(regola=k, **B.misure(T), R_svil=round(a.R.mean(), 3), R_prova=round(b.R.mean(), 3), n_prova=len(b), PF_prova=B.misure(b).get("PF"), p=round(p, 4), R_costi2=round(x2.R.mean(), 3), R_rit5=round(r5.R.mean(), 3)))
    V = dict(z5=dict(z=5), z7=dict(z=7), v3=dict(vx=3), v8=dict(vx=8), q52=dict(q=.52), q58=dict(q=.58)); vic = {k: [] for k in K}
    for n, kw in V.items():
        E = ev(G, **kw)
        for k in K: vic[k].append(round(B.regola(k, X, G, F, E).R.mean(), 3))
    for h in (12, 48):
        for k in K: vic[k].append(round(B.regola(k, X, G, F, SU, ore=h).R.mean(), 3))
    O = pd.DataFrame(out); O["holm"] = list(np.round(B.holm(P), 3)) + [np.nan]; O["vicini+"] = [sum(v > 0 for v in vic[k]) if k in vic else np.nan for k in O.regola]; pd.set_option("display.width", 250); print("\nB · regole"); print(O.to_string(index=False)); print("vicini", json.dumps(vic))
    T = pd.concat(TT); T.to_csv("operazioni.csv", index=False, float_format="%.6g"); print("\nper moneta (R medio, n)"); print(T.groupby(["regola", "m"]).R.agg(["mean", "size"]).unstack(0).round(2).to_string()); print("\nper anno"); print(T.groupby(["regola", T.g.dt.year]).R.agg(["mean", "size"]).unstack(0).round(2).to_string())
    O.to_csv("regole.csv", index=False)
