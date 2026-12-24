"""Censimento di tutte le combinazioni su 2018-26: chi guadagna, dove, e le migliori per timeframe (elenco a posteriori, dichiarato)."""
import json, numpy as np, pandas as pd, rs, run
from concurrent.futures import ThreadPoolExecutor
d = rs.carica(); D = rs.Dati(d); E = rs.Dati(rs.carica("ETHUSDT"), "ETHUSDT")
with ThreadPoolExecutor(4) as ex: X, Y, T, W = (run.tutto(q, a, b, ex) for q, a, b in ((D, run.A, run.B), (D, run.B, run.FINE), (D, run.A, run.FINE), (E, run.A, run.FINE)))
n = T[..., 0] >= 60; e = T[..., 2]; u2 = (X[..., 2] > 1) & (Y[..., 2] > 1) & n
print("con >=60 op", n.sum(), "in utile 2018-26", (n & (e > 1)).sum(), round((n & (e > 1)).sum() / n.sum(), 3), "| in utile in entrambi i periodi", u2.sum(), round(u2.sum() / n.sum(), 3), "| anche su ETH", (u2 & (W[..., 2] > 1)).sum())
for i, tf in enumerate(run.TFS): print(" ", tf, "in utile", round((n[i] & (e[i] > 1)).sum() / n[i].sum(), 2), "entrambi", round(u2[i].sum() / n[i].sum(), 2), "conto mediano", round(np.median(e[i][n[i]]) * 1e4))
print("finaliste su tutto il periodo")
def r(f): f = tuple(f); g = lambda R: f"{R[f][2]*1e4:.0f}"; return dict(regola=rs.nome(run.TFS[f[0]], f[1], f[2:]), op=int(T[f][0]), vinte=round(T[f][1] * 100, 1), conto=round(e[f] * 1e4), annuo=round((max(e[f], 1e-9) ** (1 / 8.98) - 1) * 100, 1), calo=round(T[f][3] * 100, 1), pf=round(T[f][4], 2), anni=int(T[f][5]), p1=g(X), p2=g(Y), eth=round(W[f][2] * 1e4))
pd.set_option("display.width", 330, "display.max_colwidth", 140)
print(pd.DataFrame([r(f) for f in json.load(open("finaliste.json"))]).to_string())
mar = np.where(u2, (np.maximum(e, 1e-9) ** (1 / 8.98) - 1) / np.maximum(T[..., 3], .01), -np.inf)
def migliori(m, k=1):
    o = []; visti = set()
    for q in np.argsort(-m, axis=None)[:4000]:
        f = np.unravel_index(q, m.shape)
        if not np.isfinite(m[f]): break
        c = (f[0], f[1], f[2])
        if c in visti: continue
        visti.add(c); o.append(r(f))
        if len(o) == k: break
    return o
ok = (T[..., 1] >= .55) & (T[..., 3] <= .15); print("in utile in entrambi, vinte>=55, calo<=15:", (u2 & ok).sum(), "e anche ETH in utile:", (u2 & ok & (W[..., 2] > 1)).sum())
print("A) vinte>=55%, calo<=15%, migliori rendimento/calo"); print(pd.DataFrame(migliori(np.where(ok, mar, -np.inf), 8)).to_string())
print("B) stesse, in utile anche su ETH"); print(pd.DataFrame(migliori(np.where(ok & (W[..., 2] > 1), mar, -np.inf), 6)).to_string())
print("C) migliore per timeframe (vinte>=55, calo<=15)"); print(pd.DataFrame([x for i in range(4) for x in migliori(np.where((np.arange(4) == i).reshape(4, 1, 1, 1, 1, 1, 1) & ok, mar, -np.inf), 1)]).to_string())
print("D) piu' guadagno, calo<=25%, qualunque quota di vinte"); print(pd.DataFrame(migliori(np.where(u2 & (T[..., 3] <= .25), e, -np.inf), 8)).to_string())
json.dump({"A": migliori(np.where(ok, mar, -np.inf), 12), "D": migliori(np.where(u2 & (T[..., 3] <= .25), e, -np.inf), 12), "F": [r(f) for f in json.load(open("finaliste.json"))]}, open("cache/altre.json", "w"))
def tf_(c): return [[run.TFS[i], p, int(R[i, 3][c][0]), float(R[i, 3][c][1]), float(R[i, 3][c][2] * 1e4), float(R[i, 3][c][3]), float(R[i, 3][c][4])] for i in range(4) for p, R in (("2018–2026", T), ("2018–2022", X), ("2023–2026", Y))]
json.dump({"4h": tf_((1, 3, 2, 0, 2)), "1h": tf_((1, 15, 5, 0, 2))}, open("cache/tf.json", "w"))
