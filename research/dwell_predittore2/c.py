"""Parti C e D: fin dove arriva il tocco, e la previsione R con più storia. Uso: c.py esiti | modelli_c | modelli_d"""
import json, pickle, sys; from pathlib import Path; from multiprocessing import Pool; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_predittore")]
import numpy as np, pr as p; r = p.r; K = Q / "cache"; TG = (.01, .015, .02, .03, .05); DOD = "BTC ETH BNB SOL XRP LTC ADA DOGE LINK BCH TRX AVAX".split(); TRIM = [t for t in p.TRIM]
def uno(a):
    t = pickle.load(open(p.K / "TB.pkl", "rb"))[a]; z = p.h.Mon(a); x = t["x"]; e, d, l, px = x[:, 0].astype(int), x[:, 1], x[:, 2], x[:, 3]; S = l * (1 - d * .015); per = (px - S) * d / px + r.CO; t0 = t["A"] - e; O = [r.esiti(z, dict(e=e, d=d, p=px), S, px * (1 + d * T)).copy() for T in TG]; return a, dict(X=t["X"], A=t["A"], fine=t["fine"], R=t["R"], Rp=t["o"][:, 0] / t["per"], grado=t["grado"], y=t["y"], w=t["w"], d=d, per=per, RT=np.stack([o[:, 0] / per for o in O], 1), PT=np.stack([o[:, 3] == 2 for o in O], 1), fT=np.stack([o[:, 1] + t0 for o in O], 1), t=t["x"][:, 0], u=t["o"][:, 1])
def esiti():
    with Pool(4) as q: D = dict(q.imap_unordered(uno, DOD))
    pickle.dump({a: D[a] for a in DOD}, open(K / "C.pkl", "wb")); print({a: len(t["A"]) for a, t in D.items()}); b = D["BTC"]; [print("BTC", n, (b["grado"] == g).sum(), "quote", b["PT"][b["grado"] == g].mean(0).round(3), "R per obiettivo", b["RT"][b["grado"] == g].mean(0).round(3), "piano attuale", b["Rp"][b["grado"] == g].mean().round(3)) for g, n in ((2, "forte"), (1, "medio"), (0, "debole"))]
PAR = dict(learning_rate=.03, num_leaves=8, min_data_in_leaf=200, feature_fraction=.5, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, verbose=-1, num_threads=1, force_col_wise=True)
def _c(k):
    import lightgbm as lgb; i, c = k; a, b = TRIM[i], TRIM[i + 1]; m = _D["fT"][:, c] < a; q = np.nonzero((_D["A"] >= a) & (_D["A"] < b))[0]; o = np.zeros(len(q))
    for s in range(2): o += lgb.train({**PAR, "objective": "binary", "seed": s}, lgb.Dataset(_D["X"][m], _D["PT"][m, c]), 200).predict(_D["X"][q], num_threads=1) / 2
    return c, q, o
def _d(k):
    import lightgbm as lgb; i, n = k; a, b = TRIM[i], TRIM[i + 1]; m = (_D["fine"] < a) & (_D["mon"] < n); q = np.nonzero((_D["A"] >= a) & (_D["A"] < b))[0]; o = np.zeros(len(q))
    for s in range(4): o += lgb.train({**PAR, "objective": "l2", "seed": s}, lgb.Dataset(_D["X"][m], _D["R"][m]), 200).predict(_D["X"][q], num_threads=1) / 4
    return n, q, o
def unisci():
    global _D
    C = pickle.load(open(K / "C.pkl", "rb")); _D = {n: np.concatenate([t[n] for t in C.values()]) for n in ("A", "fine", "R", "PT", "fT")}; _D["X"] = np.concatenate([t["X"] for t in C.values()]).astype(np.float32); _D["mon"] = np.concatenate([np.full(len(t["A"]), i) for i, t in enumerate(C.values())])
def modelli_c():
    unisci(); P = np.full((len(_D["A"]), 5), np.nan)
    with Pool(2) as q:
        for c, i, o in q.imap_unordered(_c, [(i, c) for i in range(8, 32)[::-1] for c in range(5)]): P[i, c] = o
    np.save(K / "PC.npy", P)
def modelli_d():
    unisci(); P = np.full((len(_D["A"]), 13), np.nan)
    with Pool(2) as q:
        for n, i, o in q.imap_unordered(_d, [(i, n) for i in range(32)[::-1] for n in (6, 12)]): P[i, n] = o
    np.save(K / "PD.npy", P[:, [6, 12]])
if __name__ == "__main__": globals()[sys.argv[1]](); print("fine", sys.argv[1], flush=True)
