"""Griglia su BTC -> cache/griglia.npz, scelta.json"""
import json, numpy as np, motore as M; from multiprocessing import Pool
ANNI = np.arange(2018, 2027)
def lavoro(fu):
    f, j = fu; E = G["E"][M.FAM[f]]; z = G["z"]; u = M.USC[j]; o, R = M.uscita(z, E, u); y = z.anno[E[:, 0].astype(int)]; w = z.sett[E[:, 0].astype(int) // 1440]; O = []
    for a in M.FIL:
        i = M.scelti(E, o, M.maschera(E, a)); r, p, q, yy = o[i, 0], o[i, 2], R[i], y[i]; v = yy <= 2025; c1, d1 = M.conto(r[v], p[v], q[v]); c2, d2 = M.conto(r[~v], p[~v], q[~v]); rr = r / q
        O.append([v.sum(), c1, d1, M.h.tsett(rr[v], w[i][v]) if v.sum() > 30 else 0, rr[v].mean() if v.any() else 0, (~v).sum(), c2, d2, rr[~v].mean() if (~v).any() else 0, (r[~v] > 0).mean() if (~v).any() else 0, *[rr[yy == A].sum() for A in ANNI], *[M.h.tsett(rr[yy < A], w[i][yy < A]) if (yy < A).sum() > 60 else 0 for A in range(2022, 2027)], *[(yy == A).sum() for A in ANNI], M.conto(r[yy <= 2021], p[yy <= 2021], q[yy <= 2021])[0], M.conto(r[v & (yy > 2021)], p[v & (yy > 2021)], q[v & (yy > 2021)])[0]])
    return O
G = {}
if __name__ == "__main__":
    M.estendi(); z = G["z"] = M.h.Mon("BTC"); G["E"] = M.eventi(z); print("fine dati", z.g0 + M.pd.Timedelta(minutes=z.n), {f: len(a) for f, a in G["E"].items()}, flush=True)
    jobs = [(f, j) for f in range(3) for j in range(36)]
    with Pool(4) as p: X = np.array(p.map(lavoro, jobs, chunksize=3)).reshape(3, 36, 72, -1)
    np.savez(M.Q / "cache/griglia.npz", X=X)
