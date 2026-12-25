"""Prova della regola unica su monete mai usate al minuto (PREREG, aggiunta)."""
import numpy as np, h, m
from multiprocessing import Pool
V = (0, 1, 1, 0, 1, 2)
def uno(sy):
    X = m.Min(sy); assert np.isfinite(X.C).all() and abs(X.C[::1440][5:] / X.D.C[::96][5:] - 1).max() < .1; t = h.opera(X, V); z = [h.opera(X, V, seme=s)["r"] for s in range(7000, 7060)]; return sy, t["r"], t["anno"], h.conto(t, len(np.unique(t["anno"])), 2), z
if __name__ == "__main__":
    R = Pool(2).map(uno, ["BNB", "SOL", "XRP", "LTC"], chunksize=1)
    for sy, r, y, c, z in R: k = np.array([x.mean() for x in z]); print(sy, m.st(c), f"media {r.mean()*1e4:+.1f} pb, a caso {k.mean()*1e4:+.1f}, p {(1+(k>=r.mean()).sum())/61:.3f} |", " ".join(f"{a}:{100*(np.prod(1+.01/.0159*r[y==a])-1):+.0f}%" for a in np.unique(y)))
    T = np.concatenate([x[1] for x in R]); K = np.array([np.concatenate([x[4][i] for x in R]).mean() for i in range(60)]); print(f"TUTTE {len(T)} op, media {T.mean()*1e4:+.1f} pb, a caso {K.mean()*1e4:+.1f}, p {(1+(K>=T.mean()).sum())/61:.3f}, monete positive {sum(x[1].mean()>0 for x in R)}/4")
