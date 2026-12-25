"""Uso: run.py ricerca | confronto | prova | tutte | spot"""
import sys, json, numpy as np, h, m
from multiprocessing import Pool
from collections import Counter
def ricerca():
    B = m.Min("BTC"); R = []
    for v in h.VAR:
        t = h.opera(B, v, 2018, 2022)
        if len(t["r"]) < 100: continue
        c = h.conto(t, 5, v[5])
        if c["pf"] >= 1.10 and c["anni"] >= 4 and c["dd"] <= .25: R.append((v, c))
    R.sort(key=lambda x: -x[1]["cagr"] / x[1]["dd"]); S, k = [], Counter()
    for v, c in R:
        if k[v[0]] < 2 and len(S) < 6: S.append((v, c)); k[v[0]] += 1
    print("ammesse", len(R), Counter(h.MODI[v[0]] for v, _ in R))
    for v, c in S: print(h.nome(v), "\n    ", m.st(c))
    json.dump([v for v, _ in S], open("finaliste.json", "w"))
def confronto():
    for sy in ("BTC", "ETH"):
        B = m.Min(sy); C = {v: h.conto(h.opera(B, v), 9, v[5]) for v in h.VAR}; V0 = [v for v in h.VAR if v[0] == 0 and C[v]["n"] >= 100]; print(sy, "gruppi", len(V0))
        for mo in range(5):
            q = [C[(mo,) + v[1:]] for v in V0]; b = [C[v] for v in V0]; print(f"  {h.MODI[mo]:36s} in utile {np.mean([x['fine']>1e4 for x in q])*100:3.0f}%  conto mediano {np.median([x['fine'] for x in q]):6.0f}  calo mediano {np.median([x['dd'] for x in q])*100:4.1f}%  vinte {np.median([x['wr'] for x in q])*100:4.1f}%  media per op {np.median([x['g'].mean() for x in q])*1e4:5.1f} pb  batte lo stop {np.mean([x['fine']>y['fine'] for x,y in zip(q,b)])*100:3.0f}%")
def _p(a):
    B = m.Min("BTC"); return [[(lambda g: g.mean() if len(g) else 0)(h.conto(h.opera(B, v, 2023, 2026, s), 4, v[5])["g"]) for v in a[1]] for s in a[0]]
def prova():
    S = [tuple(x) for x in json.load(open("finaliste.json"))]
    if not S: return print("nessuna finalista")
    B = m.Min("BTC"); E = m.Min("ETH"); P = np.vstack(Pool(3).map(_p, [(list(range(1000 + i, 1300, 6)), S) for i in range(6)])); ps = []
    for i, v in enumerate(S): c = h.conto(h.opera(B, v, 2023, 2026), 4, v[5]); ps.append((1 + (P[:, i] >= c["g"].mean()).sum()) / 301); print(h.nome(v), "\n   2023-26", m.st(c), "p", round(ps[-1], 3), "\n   2018-26", m.st(h.conto(h.opera(B, v), 9, v[5])), "\n   ETH    ", m.st(h.conto(h.opera(E, v), 9, v[5])))
    k = 0
    for r, i in enumerate(np.argsort(ps)): k = max(k, min(1, ps[i] * (len(ps) - r))); print("Holm", h.nome(S[i]), round(k, 3))
def tutte():
    B = m.Min("BTC"); E = m.Min("ETH"); R = []
    for v in h.VAR:
        c = h.conto(h.opera(B, v), 9, v[5])
        if c["n"] >= 100: R.append((v, c, h.conto(h.opera(B, v, 2018, 2022), 5, v[5])["fine"], h.conto(h.opera(B, v, 2023, 2026), 4, v[5])["fine"], h.conto(h.opera(E, v), 9, v[5])))
    u = [x for x in R if x[1]["fine"] > 1e4]; d = [x for x in u if x[2] > 1e4 and x[3] > 1e4]; e = [x for x in d if x[4]["fine"] > 1e4]; print("combinazioni", len(R), "in utile", len(u), "nei due periodi", len(d), "anche ETH", len(e))
    for j, L in ((0, h.MODI), (1, h.SS), (2, h.TT), (3, m.FON), (4, h.FIL), (5, h.LATI)):
        for k, q in enumerate(L): z = [x for x in R if x[0][j] == k]; print("  ", q if j != 4 else " + ".join(m.FIL[i] for i in q) or "nessun filtro", len(z), "in utile", f"{np.mean([x[1]['fine']>1e4 for x in z])*100:.0f}%", "nei due", f"{np.mean([x[2]>1e4 and x[3]>1e4 for x in z])*100:.0f}%")
    for t, W in (("nei due periodi", d), ("anche ETH", e)):
        print(t)
        for v, c, a, b, k in sorted(W, key=lambda x: -x[1]["cagr"] / x[1]["dd"])[:10]: print(h.nome(v), "\n    ", m.st(c), "|", round(a), "/", round(b), "| ETH", m.st(k))
def spot():
    for sy in ("BTC", "ETH"):
        B = m.Min(sy); c = B.C.reshape(-1, 1440)[:, -1]; g0 = int(np.nonzero(B.anno == 2018)[0][0] // 1440); P = c[g0 - 1:]; f = lambda e: (e[-1] ** (365.25 / (len(e) - 1)) - 1, (1 - e / np.maximum.accumulate(e)).max()); e0 = P / P[0]; a, d = f(e0); print(sy, f"solo spot: x{e0[-1]:.2f} annuo {a*100:.1f}% calo {d*100:.1f}%")
        for q in (.5, 1.0):
            R = []
            for v in h.VAR:
                if v[0] or v[5]: continue
                t = h.opera(B, v); add = np.zeros(len(P))
                for e, x, p, r in zip(t["e"], t["x"], t["p"], t["r"]):
                    ge, gx = e // 1440 - g0 + 1, x // 1440 - g0 + 1; pre = 0
                    for g in range(ge, gx + 1): z = r if g == gx else -(P[g] / p - 1); add[g] += (z - pre) * p / P[g - 1]; pre = z
                e = np.cumprod(np.r_[1, 1 + P[1:] / P[:-1] - 1 + q * add[1:]]); a2, d2 = f(e); R.append((a2, d2, e[-1], v))
            print(f"  copertura {q*100:.0f}%: varianti {len(R)}, più rendimento {sum(x[0] > a for x in R)}, meno calo {sum(x[1] < d for x in R)}, entrambi {sum(x[0] > a and x[1] < d for x in R)}; mediana annuo {np.median([x[0] for x in R])*100:.1f}% calo {np.median([x[1] for x in R])*100:.1f}%")
            for a2, d2, z, v in sorted(R, key=lambda x: -x[0])[:3]: print(f"     x{z:.2f} annuo {a2*100:.1f}% calo {d2*100:.1f}%", h.nome(v))
if __name__ == "__main__": globals()[sys.argv[1]]()
