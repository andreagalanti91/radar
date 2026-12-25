"""Uso: run.py reazione | ricerca | prova | monete | tutte"""
import sys, json, numpy as np, pandas as pd, ds
from multiprocessing import Pool
from collections import Counter
A1, B1, A2, B2 = "2018-01-01", "2023-01-01", "2023-01-01", "2027-01-01"
def anni(da, a): return (min(pd.Timestamp(a), pd.Timestamp("2026-12-24")) - pd.Timestamp(da)).days / 365.25
def riga(D, v, da, a, seme=None): c = ds.conto(D.opera(v, da, a, seme)); c["cagr"] = (c["fine"] / 1e4) ** (1 / anni(da, a)) - 1; return c
def st(c): return f"{c['n']:4d} op  vinte {c['wr']*100:5.1f}%  conto {c['fine']:7.0f}  annuo {c['cagr']*100:6.1f}%  calo {c['dd']*100:5.1f}%  PF {c['pf']:.2f}"
def quota(r, z, m): x = r[m][:, 2 + z]; x = x[x != 0]; return (x > 0).mean() * 100 if len(x) else np.nan, len(x)
def _pl(s):
    D = ds.Dati("BTC"); o = {}
    for f in ds.FONTI:
        r = D.reazione(f, seme=s); o[f] = [[quota(r, z, m)[0] for z in range(4)] for m in (r[:, 1] > 0, r[:, 1] < 0)]
    return o
def reazione():
    D = ds.Dati("BTC"); P = Pool(4).map(_pl, range(200))
    for f in ds.FONTI:
        r = D.reazione(f); an = (D.g0 + pd.to_timedelta(r[:, 0] * 15, unit="m")).year
        for i, (nm, m) in enumerate((("resistenza", r[:, 1] > 0), ("supporto", r[:, 1] < 0))):
            print(f"{f:9s} {nm:10s} tocchi {m.sum():5d}", end="")
            for z, x in enumerate((.5, 1, 2, 3)): q, n = quota(r, z, m); a = np.array([p[f][i][z] for p in P]); print(f" | {x}%: {q:4.1f} caso {a.mean():4.1f}±{a.std():3.1f} p {(1+(a>=q).sum())/201:.3f} [{quota(r, z, m & (an < 2023))[0]:4.1f}/{quota(r, z, m & (an >= 2023))[0]:4.1f}]", end="")
            print()
def ricerca():
    D = ds.Dati("BTC"); R = [(v, riga(D, v, A1, B1)) for v in ds.VAR]; ok = [(v, c) for v, c in R if c["n"] >= 60 and c["fine"] > 1e4 and c["dd"] <= .25]; print("varianti", len(R), "in utile", sum(c["fine"] > 1e4 for _, c in R), "ammesse", len(ok)); S, k = [], Counter()
    for v, c in sorted(ok, key=lambda x: -x[1]["cagr"] / x[1]["dd"]):
        if k[v[2]] < 2 and len(S) < 5: S.append(v); k[v[2]] += 1; print(ds.nome(v), st(c))
    json.dump(S, open("finaliste.json", "w"))
def _pp(a):
    s, S = a; D = ds.Dati("BTC"); return [riga(D, v, A2, B2, s)["g"].mean() if len(D.opera(v, A2, B2, s)) else 0 for v in S]
def prova():
    S = [tuple(x) for x in json.load(open("finaliste.json"))]; D = ds.Dati("BTC"); P = np.array(Pool(4).map(_pp, [(s, S) for s in range(1000, 1500)])); ps = []
    for i, v in enumerate(S): c = riga(D, v, A2, B2); ps.append((1 + (P[:, i] >= c["g"].mean()).sum()) / 501); print(ds.nome(v), "\n   2023-26:", st(c), " p", round(ps[-1], 3)); print("   2018-26:", st(riga(D, v, A1, B2)))
    o = np.argsort(ps); h = 0
    for r, i in enumerate(o): h = max(h, min(1, ps[i] * (len(ps) - r))); print("Holm", ds.nome(S[i]), round(h, 3))
def _m(s):
    D = ds.Dati(s); S = [tuple(x) for x in json.load(open("finaliste.json"))]; return s, [riga(D, v, max(A1, str(D.g0)[:10]), B2) for v in S], {f: [[quota(r, z, r[:, 1] * w > 0) for z in range(4)] for w in (1, -1)] for f in ds.FONTI for r in [D.reazione(f)]}
def monete():
    R = Pool(4).map(_m, ds.ALTRE); S = json.load(open("finaliste.json"))
    for i, v in enumerate(S): print(ds.nome(v), "in utile", sum(r[1][i]["fine"] > 1e4 for r in R), "/ 11:", " ".join(f"{r[0]} {r[1][i]['fine']:.0f}" for r in R))
    for f in ds.FONTI:
        for w, nm in enumerate(("resistenza", "supporto")): print(f, nm, "respinto (11 monete)", [round(sum(r[2][f][w][z][0] * r[2][f][w][z][1] for r in R) / sum(r[2][f][w][z][1] for r in R), 1) for z in range(4)], "tocchi", sum(r[2][f][w][1][1] for r in R))
def tutte():
    D = ds.Dati("BTC"); R = [(v, riga(D, v, A1, B2), riga(D, v, A1, B1), riga(D, v, A2, B2)) for v in ds.VAR]; u = [x for x in R if x[1]["fine"] > 1e4]; e = [x for x in u if x[2]["fine"] > 1e4 and x[3]["fine"] > 1e4]; print("in utile 2018-26:", len(u), "su", len(R), "| in entrambi i periodi:", len(e))
    for j, nm in ((0, "fonte"), (1, "ingressi"), (2, "obiettivo"), (3, "lato"), (4, "filtro")):
        for k in dict.fromkeys(v[j] for v, *_ in R): z = [x for x in R if x[0][j] == k]; print(f"  {nm:9s} {k!s:9s} in utile {np.mean([x[1]['fine']>1e4 for x in z])*100:4.0f}%  mediana conto {np.median([x[1]['fine'] for x in z]):6.0f}  vinte {np.median([x[1]['wr'] for x in z])*100:4.1f}%  calo {np.median([x[1]['dd'] for x in z])*100:4.1f}%")
    for v, a, b, c in sorted(u, key=lambda x: -x[1]["cagr"] / x[1]["dd"])[:14]: print(ds.nome(v), "|", st(a), "|", round(b["fine"]), "/", round(c["fine"]))
if __name__ == "__main__": globals()[sys.argv[1]]()
