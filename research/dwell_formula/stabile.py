"""Quanto dipende l'aggancio alle linee da data, storia e borsa (esplorativo, dopo il passo 1). Uso: stabile.py <cartella>"""
import sys, numpy as np, pandas as pd, formula as F
B = F.BERS; D = lambda L: np.abs(np.log(B[:, None] / L[None])).min(1) if len(L) else np.ones(8)
for nome in ("k3", "bin"):
    k = pd.read_pickle(f"{sys.argv[1]}/{nome}.pkl"); g = k.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    for m in ("ombre*tempo", "tempo", "ombre"):
        for st in (730, 900, 1095, 1300, 1500, 9999):
            r = []
            for fine in ("2026-09-01", "2026-11-25", "2026-12-07", "2026-12-14", "2026-12-18", "2026-12-25", "2027-01-01"):
                q = g[g.index < fine]; q = q[q.index >= pd.Timestamp(fine) - pd.Timedelta(days=st)]; p, S = F.punteggi(q.to_numpy(), 39000, 54000); d = D(F.livelli(p, S[m], 39000, 54000)); r.append(f"{(d <= .0025).sum()}/{(d <= .005).sum()}")
            print(f"{nome:4}{m:12}{st:5}g ", "  ".join(r))
