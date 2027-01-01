"""Ricerca della famiglia rottura su livelli a caso -> finti.json"""
import json, numpy as np, motore as M; from multiprocessing import Pool
def mondo(seme):
    E = M.eventi(z, seme)["rottura"]; y = z.anno[E[:, 0].astype(int)]; w = z.sett[E[:, 0].astype(int) // 1440]; ma = [M.maschera(E, a) for a in M.FIL]; best = (-9,)
    for u in M.USC:
        o, R = M.uscita(z, E, u)
        for k in ma:
            i = M.scelti(E, o, k); v = y[i] <= 2025; r, p, q, yy = o[i, 0], o[i, 2], R[i], y[i]
            if not 80 <= v.sum() <= 480: continue
            rr = r / q; t = M.h.tsett(rr[v], w[i][v])
            if t <= best[0] or sum(rr[yy == A].sum() > 0 for A in range(2018, 2026)) < 6: continue
            c, d = M.conto(r[v], p[v], q[v])
            if d > .10 or M.conto(r[yy <= 2021], p[yy <= 2021], q[yy <= 2021])[0] <= 6e4 or M.conto(r[v & (yy > 2021)], p[v & (yy > 2021)], q[v & (yy > 2021)])[0] <= 6e4: continue
            n = yy >= 2026; best = (float(t), float(c), float(M.conto(r[n], p[n], q[n])[0]))
    return best
if __name__ == "__main__":
    M.estendi(); z = M.h.Mon("BTC")
    with Pool(4) as p: R = p.map(mondo, [None, *range(100, 124)], chunksize=1)
    print("vero", R[0]); c = [r for r in R[1:]]; print(c); T = np.array([r[0] for r in c]); print("quota a caso con t >=", float((T >= R[0][0]).mean()), "senza nessuna ammessa", int((T < 0).sum()), "in utile 2026", np.mean([r[2] > 6e4 for r in c if len(r) > 1])); json.dump(dict(vero=R[0], caso=c, quota=float((T >= R[0][0]).mean())), open(M.Q / "finti.json", "w"))
