"""Addendum 1: modello leggero e livelli oltre il terzo. Uso: leggero.py dati | esito"""
import json, pickle, sys, numpy as np, pandas as pd, a as A; from multiprocessing import Pool; import lightgbm as lgb
P1 = dict(objective="binary", learning_rate=.1, num_leaves=8, min_data_in_leaf=500, feature_fraction=.6, bagging_fraction=.5, bagging_freq=1, lambda_l2=20, verbose=-1, seed=0, num_threads=1, monotone_constraints=A.MONO)
def lontani(q):
    i, n = q; z = A.h.Mon("BTC"); return A.istanti(z, 480, da=i, di=n)
def fetta(k):
    an, col = k; t0 = pd.Timestamp(f"{an}-01-01").value // 60_000_000_000; X, Y = [], []
    for x, g in R.values(): m = A.tempo(x, g) + A.F72 < t0; X.append(x[m, 3:24]); Y.append(x[m, 24 + col])
    b = lgb.train(P1, lgb.Dataset(np.concatenate(X), np.concatenate(Y)), 100); return an, col, b.predict(BX[BA == an][:, 3:24], num_threads=1), b.predict(LX[LA == an][:, 3:24], num_threads=1)
if __name__ == "__main__" and sys.argv[1] == "dati":
    with Pool(4) as p: x = np.concatenate(p.map(lontani, [(i, 4) for i in range(4)]))
    x = x[np.argsort(x[:, 0], kind="stable")]; np.save(A.K / "L.npy", x); print(len(x), np.bincount(x[:, 19].astype(int)), x[:, 24:].mean(0))
if __name__ == "__main__" and sys.argv[1] == "esito":
    R = pickle.load(open(A.K / "A.pkl", "rb")); BX, g0 = R["BTC"]; LX = np.load(A.K / "L.npy"); LX = LX[LX[:, 19] >= 3]; LX[:, 19] = 2; an = lambda x: pd.to_datetime(A.tempo(x, g0) * 60, unit="s").year.values; BA, LA = an(BX), an(LX); p, l = np.full((len(BX), 3), np.nan), np.full((len(LX), 3), np.nan)
    with Pool(4) as q:
        for a, c, u, v in q.imap_unordered(fetta, [(a, c) for a in range(2026, 2020, -1) for c in range(3)]): p[BA == a, c] = u; l[LA == a, c] = v
    J = json.load(open(A.Q / "arrivo.json")); k = BA >= 2021; b = lambda v, y: ((v - y) ** 2).mean(); a_ = b(p[k][:, :2], BX[k][:, 24:26]); b_ = b(p[k][:, 2], BX[k][:, 26]); o = {n: dict(prima=J[n]["brier_prima"], pieno=J[n]["brier_nuovo"], leggero=float(v), resta=float((J[n]["brier_prima"] - v) / (J[n]["brier_prima"] - J[n]["brier_nuovo"]))) for n, v in (("A", a_), ("B", b_))}; T = A.tabella(LX); o["lontani"] = {f"{u}-{w}": dict(casi=int(m.sum()), tabella=float(b(T[m], LX[m][:, 24:26])), modello=float(b(l[m][:, :2], LX[m][:, 24:26]))) for u, w in ((2021, 2023), (2024, 2026)) for m in [(LA >= u) & (LA <= w)]}
    m = LA >= 2021; o["lontani_forte"] = dict(base=float(LX[m, 26].mean()), brier_base=float(b(LX[m, 26].mean(), LX[m, 26])), modello=float(b(l[m, 2], LX[m, 26]))); json.dump(o, open(A.Q / "leggero.json", "w"), indent=1); [print(x, y) for x, y in o.items()]
