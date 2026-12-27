"""Versione giornaliera (PREREG, aggiunta 1): un modello nuovo ogni mezzanotte UTC, previsione = media degli ultimi 8. Uso: ogni_giorno.py modelli | prossimo"""
import pickle, sys, time; from multiprocessing import Pool; import numpy as np, pr as p
K, GI, ULT = p.K, 1440, 8; G0, G1 = p.TRIM[0] // GI, int(p.pd.Timestamp("2026-12-25").value // 86_400_000_000_000)
PAR = dict(objective="l2", learning_rate=.03, num_leaves=8, min_data_in_leaf=200, feature_fraction=.5, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, verbose=-1, num_threads=1, force_col_wise=True)
def prepara(T):
    X = np.concatenate([p.matrice(t, True) for t in T.values()]); c = lambda n: np.concatenate([t[n] for t in T.values()]); return dict(X=X, A=c("A"), fine=c("fine"), finec=c("finec"), R=c("R"), Rc=c("Rc"), da=np.cumsum([0] + [len(t["A"]) for t in T.values()]))
def un_giorno(a):
    """Modello nato alla mezzanotte del giorno g: vede solo tocchi chiusi prima, prevede i tocchi dei giorni g ... g+7."""
    import lightgbm as lgb; g, verso = a; fin, R = ("fine", "R") if verso > 0 else ("finec", "Rc"); tr = _D[fin] < g * GI; k = np.nonzero((_D["A"] >= g * GI) & (_D["A"] < (g + ULT) * GI))[0]
    if not len(k): return a, k, np.zeros(0)
    return a, k, lgb.train({**PAR, "seed": g % 9973}, lgb.Dataset(_D["X"][tr], _D[R][tr]), 200).predict(_D["X"][k], num_threads=1)
def modelli(T=None, versi=(1, -1), da=None):
    global _D
    T = T or pickle.load(open(K / "T.pkl", "rb")); _D = prepara(T); n = len(_D["A"]); S = {v: np.zeros((n, 2)) for v in versi}; t0 = time.time()
    with Pool(4) as q:
        for j, ((g, v), k, y) in enumerate(q.imap_unordered(un_giorno, [(g, v) for g in range((da or G0) - ULT + 1, G1)[::-1] for v in versi], chunksize=4)):
            S[v][k, 0] += y; S[v][k, 1] += 1
            if j % 500 == 499: print(j + 1, round(time.time() - t0), "s", flush=True)
    return {("tutto" if v > 0 else "segui"): {a: np.where((x := S[v][_D["da"][i]:_D["da"][i + 1]])[:, 1] == ULT, x[:, 0] / np.maximum(x[:, 1], 1), np.nan) for i, a in enumerate(T)} for v in versi}
def correggi(T, V, verso=1):
    """Correzione rifatta ogni mezzanotte sui tocchi già previsti e già chiusi: retta su tutte le monete più scarto della moneta attenuato con 200 casi."""
    fin, R = ("fine", "R") if verso > 0 else ("finec", "Rc"); O = {}; c = lambda f: np.concatenate([f(a)[np.isfinite(V[a])] for a in T]); x, y, t = c(lambda a: V[a]), c(lambda a: T[a][R]), c(lambda a: T[a][fin]); mo = np.concatenate([np.full(np.isfinite(V[a]).sum(), i) for i, a in enumerate(T)]); o = np.argsort(t, kind="stable"); x, y, t, mo = x[o], y[o], t[o], mo[o]; s = [np.r_[0, np.cumsum(u)] for u in (np.ones(len(x)), x, y, x * x, x * y)]
    for i, a in enumerate(T):
        e = T[a]["A"]; j = np.searchsorted(t, e // GI * GI, "left"); n, sx, sy, xx, xy = (u[j] for u in s); m = mo == i; sm = [np.r_[0, np.cumsum(u * m)][j] for u in (np.ones(len(x)), x, y)]
        with np.errstate(all="ignore"): B = np.maximum((n * xy - sx * sy) / (n * xx - sx * sx), 0); A = (sy - B * sx) / n; z = A + B * V[a] + (sm[2] - A * sm[0] - B * sm[1]) / (sm[0] + 200)
        O[a] = np.where((n >= 500) & (e >= p.TRIM[4]), z, np.nan)
    return O
def _log(g):
    from sklearn.linear_model import LogisticRegression
    X, b, y, e, fin = _L; tr, te = fin < g * GI, (e >= g * GI) & (e < (g + 1) * GI)
    if not te.any(): return te, None
    mu, sd = np.nanmean(X[tr], 0), np.nanstd(X[tr], 0) + 1e-9; n = lambda M: np.nan_to_num(np.clip((M - mu) / sd, -4, 4)); return np.nonzero(te)[0], LogisticRegression(C=.01, max_iter=500).fit(np.c_[b[tr] * 3, n(X[tr])], y[tr]).predict_proba(np.c_[b[te] * 3, n(X[te])])[:, 1]
def prossimo():
    """Parte C con riaddestramento giornaliero (secondo sguardo dichiarato nel PREREG)."""
    global _L
    import json, esegui as E
    z = p.P.carica(p.h.Mon("BTC")); eth = p.h.Mon("ETH"); I = E.istanti(z); e = I[:, 0].astype(int); y = I[:, 3]; b = np.log(I[:, 2] / I[:, 1]); pb = I[:, 2] / (I[:, 1] + I[:, 2]); x = np.zeros((len(e), 7)); x[:, 0] = e; x[:, 1] = -1; x[:, 2] = x[:, 3] = z.C[e - 1]; X, _ = p.h.dati(z, x); X = np.c_[np.delete(X, [14, 15, 20, 21, 24], 1), p.fonti(z, x, (z, eth))]; _L = X, b, y, e, e + I[:, 4]; q = np.full(len(e), np.nan); an = z.anno[e]; g0 = int(np.nonzero(z.anno == 2021)[0][0]) // GI
    with Pool(4) as po:
        for te, v in po.imap_unordered(_log, range(g0, z.n // GI), chunksize=16):
            if v is not None: q[te] = v
    k = (an >= 2021) & np.isfinite(q); w = z.sett[e // GI]; d = (pb - y) ** 2 - (q - y) ** 2; t = p.h.tsett(d[k], w[k]); o = dict(casi=int(k.sum()), brier_distanza=((pb - y) ** 2)[k].mean(), brier_modello=((q - y) ** 2)[k].mean(), t=t, p=E.pv(t), periodi=[d[k & (an >= c) & (an <= f)].mean() for c, f in ((2021, 2023), (2024, 2026))], giuste_distanza=((pb > .5) == y)[k].mean(), giuste_modello=((q > .5) == y)[k].mean()); json.dump(o, open("prossimo_giorno.json", "w"), indent=1, default=float); print(o)
if __name__ == "__main__":
    if sys.argv[1] == "modelli": pickle.dump(modelli(), open(K / "VG.pkl", "wb"))
    if sys.argv[1] == "prossimo": prossimo()
    print("fine", sys.argv[1], flush=True)
