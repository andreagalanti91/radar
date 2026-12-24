"""Tabella descrittiva per timeframe: le migliori del 2018-22 (votate) e cosa hanno fatto nel 2023-26; quota di tenuta delle ammesse; utile per conferme."""
import numpy as np, pandas as pd, rs, run
from concurrent.futures import ThreadPoolExecutor
d = rs.carica(); D = rs.Dati(d)
with ThreadPoolExecutor(4) as ex: X = run.tutto(D, run.A, run.B, ex); Y = run.tutto(D, run.B, run.FINE, ex)
v, mar, med, amm = run.voti(X, 5); print("ammesse", amm.sum(), "in utile dopo", round((Y[..., 2][amm] > 1).mean(), 2), "vinte prima/dopo", round(X[..., 1][amm].mean(), 3), round(Y[..., 1][amm].mean(), 3), "calo prima/dopo", round(np.median(X[..., 3][amm]), 3), round(np.median(Y[..., 3][amm]), 3), "fine mediana dopo", round(np.median(Y[..., 2][amm]) * 1e4))
print("ammesse che passano anche dopo (utile, vinte>=50, calo<=15, pf>=1.2):", int((amm & (Y[..., 2] > 1) & (Y[..., 1] >= .5) & (Y[..., 3] <= .15) & (Y[..., 4] >= 1.2)).sum()))
for i, tf in enumerate(run.TFS):
    a = amm[i]; print(tf, "ammesse", a.sum(), "in utile dopo", round((Y[i][..., 2][a] > 1).mean(), 2), "vinte prima/dopo", round(X[i][..., 1][a].mean() * 100), round(Y[i][..., 1][a].mean() * 100), "calo mediano dopo", round(np.median(Y[i][..., 3][a]) * 100, 1), "fine mediana dopo", round(np.median(Y[i][..., 2][a]) * 1e4))
for s, n in enumerate(rs.SETUP): a = amm[:, :, s]; print(n, "ammesse", a.sum(), "in utile dopo", round((Y[:, :, s][..., 2][a] > 1).mean(), 2), "vinte dopo", round(Y[:, :, s][..., 1][a].mean() * 100), "fine mediana", round(np.median(Y[:, :, s][..., 2][a]) * 1e4))
print("stessa regola, altri timeframe, 2018-22 e 2023-26")
for i, tf in enumerate(run.TFS): print(tf, [(int(o[0]), round(o[1] * 100, 1), round(o[2] * 1e4), round(o[3] * 100, 1), round(o[4], 2)) for o in (R[i, 3, 1, 3, 2, 1, 2] for R in (X, Y))])
print("riconquista del mid settimanale, 1h: esito per numero di conferme (tutti i segnali, long+short)")
t = pd.concat([D.una("1h", 3, (1, 0, 2, 1, 2), a, b, 1) for a, b in ((run.A, run.B), (run.B, run.FINE))]); t["k"] = t["mask"].map(lambda m: bin(m).count("1")); t["per"] = np.where(t.ingresso < "2023", "18-22", "23-26")
print(t.groupby(["per", "k"]).r.agg(["size", lambda x: round((x > 0).mean() * 100), lambda x: round(x.mean() * 100, 2)]).T.to_string())
for b, n in ((1, "volume"), (2, "delta"), (4, "VWAP mese"), (8, "VWAP giorno"), (16, "POC davanti"), (32, "tendenza 200g"), (64, "laterale")): print(n, {p: [(("si" if y else "no"), len(g), round((g.r > 0).mean() * 100), round(g.r.mean() * 100, 2)) for y, g in z.groupby((z["mask"] & b) > 0)] for p, z in t.groupby("per")})
