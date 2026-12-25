"""Si riesce a seguirla? Anticipo dell'avviso, avvisi senza ingresso, ingresso a mercato in ritardo. Conto 60.000 $, rischio 0,5%."""
import sys, json, pickle; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / x) for x in ("dwell_copertura", "dwell_strategia2")]
import numpy as np, h, m
B = m.Min("BTC"); R, P = [], []
for a in range(2018, 2027): r, p = pickle.load(open(Q / f"cache/{a}.pkl", "rb")); R += [(*x, a) for x in r]; P += p
o = h.opera(B, (0, 1, 2, 0, 1, 2)); E = B.eventi(0, 0); ob = {int(e): float(T) for e, T in zip(E["e"], E["T"])}; q = min(1, .005 / .0159)
def conto(L, K=6e4):
    e = pk = 1; dd = 0; g = []
    for r, peg in L: dd = max(dd, 1 - e * (1 + q * peg) / pk); u = e * q * r; e += u; g.append(q * r); pk = max(pk, e); dd = max(dd, 1 - e / pk)
    g = np.array(g); return dict(n=len(g), vinte=round((g > 0).mean() * 100), fine=round(K * e), pct=round((e - 1) * 100, 1), calo=round(-dd * 100, 1), pf=round(g[g > 0].sum() / -g[g < 0].sum(), 2))
peg = {int(e): float(x) for e, x in zip(o["e"], o["peg"])}; tutto = [(x[3], peg[x[0]]) for x in R]; print("tutte", conto(tutto))
ant = []
for x in R: z = [x[0] - p[0] for p in P if p[2] == x[1] and 0 <= x[0] - p[0] < 1440 and abs(p[1] * (1 + x[1] * .001) / x[2] - 1) < .002]; ant.append(max(z) if z else -1)
ant = np.array(ant); print("con avviso prima", (ant >= 1).mean().round(3), "almeno 2 min", (ant >= 2).mean().round(3), "5 min", (ant >= 5).mean().round(3), "mediana", np.median(ant[ant >= 0])); 
for k in (1, 2, 5): print(f"ordine messo entro {k} min dall'avviso", conto([t for t, z in zip(tutto, ant) if z >= k]))
ent = [x[0] for x in R]; print("avvisi", len(P), "seguiti da ingresso entro 24 ore", np.mean([any(p[0] <= e < p[0] + 1440 for e in ent) for p in P]).round(3))
def mercato(k):
    L = []
    for x in R:
        e = x[0] + k; s = x[1]; p = B.O[e]; st, tp = x[2] * (1 - s * .015), x[2] * (1 + s * ob[x[0]])
        if (p - st) * s <= 0 or (tp - p) * s <= 0: continue
        a, b = B.H[e:e + 14400], B.L[e:e + 14400]; con, fav = (b, a) if s > 0 else (a, b); i = np.flatnonzero((con - st) * s <= 0); j = np.flatnonzero((fav - tp) * s >= 0); i = i[0] if len(i) else 1 << 30; j = j[0] if len(j) else 1 << 30; f = min(i, j, len(a) - 1)
        u = st if i <= j and i < 1 << 30 else tp if j < 1 << 30 else B.C[e + f]; r = (u / p - 1) * s - .0007 - (.0002 if j < i else .0007) - (.0003 / 1440 * f if s > 0 else 0); L.append((r, min(r, ((con[:f + 1] / p - 1) * s).min() - .0007)))
    return conto(L)
for k in (1, 2, 5, 10): print(f"a mercato {k} min dopo il tocco", mercato(k))
s = np.array([x[1] for x in R]); r = np.array([x[3] for x in R]); an = np.array([x[5] for x in R]); print("long", conto([t for t, z in zip(tutto, s) if z > 0]), "short", conto([t for t, z in zip(tutto, s) if z < 0])); print("dal 2023", conto([t for t, z in zip(tutto, an) if z >= 2023]))
u = 60000; anni = []; e = 1
for a in range(2018, 2027): v = np.prod(1 + q * r[an == a]); anni.append([a, int((an == a).sum()), round((v - 1) * 100, 1), round(6e4 * e * (v - 1))]); e *= v
print(anni); best = np.sort(r)[::-1]; print("senza le 5 migliori", round(6e4 * np.prod(1 + q * best[5:]))); c = conto(tutto); print("vinta", (r[r > 0].mean() * 100).round(2), "persa", (r[r < 0].mean() * 100).round(2), "ore", np.median([(x[4] - x[0]) / 60 for x in R]))
for y in P: pass
json.dump(dict(**c, anni=anni, vinta=round(r[r > 0].mean() * 100, 2), persa=round(r[r < 0].mean() * 100, 2), ore=round(float(np.median([(x[4] - x[0]) / 60 for x in R])), 1), dal="01/01/2018", al="24/12/2026"), open(Q / "riferimento.json", "w"))
