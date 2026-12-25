"""Scaletta, stop e obiettivo (PREREG.md)."""
import ctypes, itertools, subprocess, sys; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "infraday_migliora")]
import numpy as np, q; from q import m, W
so = Q / "cache/sc.so"; subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "sc.c"), "-lm"], check=True) if not so.exists() or so.stat().st_mtime < (Q / "sc.c").stat().st_mtime else None
Z = ctypes.CDLL(str(so)); K, RIS, FINO = 6e4, .005, 14400
ING = {"unico": ((0,), (1,)), "2 ordini fino a 0,8%": ((0, .008), (.5, .5)), "3 ordini fino a 0,8%": ((0, .004, .008), (1 / 3,) * 3), "3 ordini crescenti fino a 0,8%": ((0, .004, .008), (1 / 6, 2 / 6, 3 / 6)), "3 ordini fino a 1,2%": ((0, .006, .012), (1 / 3,) * 3)}
SL, OB, GES = (.015, .02, .025, .03), (0, .015, .02, .03), (0, 1, 2); PIANI = list(itertools.product(ING, SL, OB, GES))
def tocchi(z, seme=None, forte=True, soglia=.03):
    t = z.tocchi(False, seme); t = t[t[:, 0] > 11 * 1440]; e = t[:, 0].astype(int); t, e = t[z.anno[e] >= 2018], e[z.anno[e] >= 2018]; v = t[:, 1]; cor = (z.C[e - 1] / z.C[e - 1441] - 1) * v; M = cor >= soglia if forte else cor < soglia if forte is False else cor > -9
    t, e, v = t[M], e[M], v[M]; i = np.argsort(e, kind="stable"); t, e, v = t[i], e[i], v[i]; return np.ascontiguousarray(np.c_[e, -v, t[:, 2] / (1 - v * .001), t[:, 2], np.maximum(t[:, 5], 0)].astype(float))
def rischio(ing, sl): of, pe = ING[ing]; return sum(p * (sl - (o if o else -.001)) for o, p in zip(of, pe)) + .0009
def opera(z, x, piano):
    ing, sl, ob, ges = piano; of, pe = (np.array(a, float) for a in ING[ing]); o = np.zeros((max(len(x), 1), 6)); Z.scala(m.N(z.n), m.p(z.O), m.p(z.H), m.p(z.L), m.p(z.C), m.p(x), len(x), len(of), m.p(of), m.p(pe), W(sl), W(ob), ges, m.N(FINO), m.p(o)); f, lib = [], -1
    for j in range(len(x)):
        if x[j, 0] > lib: f.append(j); lib = o[j, 1]
    f = np.array(f, int); e = x[f, 0].astype(int); return dict(e=e, s=x[f, 1], l=x[f, 2], r=o[f, 0], x=o[f, 1].astype(int), peg=o[f, 2], mot=o[f, 3].astype(int), np=o[f, 4].astype(int), av=o[f, 5], anno=z.anno[e], R=np.full(len(f), rischio(ing, sl)))
def conto(t, a=2018, b=2026):
    k = (t["anno"] >= a) & (t["anno"] <= b); r, p = t["r"][k], t["peg"][k]; u = np.minimum(1, RIS / t["R"][k]); g = u * r; e = np.r_[1, np.cumprod(1 + g)]; pic = np.maximum.accumulate(e); dd = max((1 - e[:-1] * (1 + u * p) / pic[:-1]).max(initial=0), (1 - e / pic).max()); ne = -g[g < 0].sum()
    return dict(n=len(r), vinte=(r > 0).mean() if len(r) else 0, fine=K * e[-1], dd=dd, pf=g[g > 0].sum() / ne if ne else 9.9, media=(r / t["R"][k]).mean() if len(r) else 0)
def scegli(C):
    """Opzione col conto mediano più alto per ogni dimensione. C: {piano: conto finale}."""
    return tuple(max(D, key=lambda x: np.median([v for p, v in C.items() if p[i] == x])) for i, D in enumerate((ING, SL, OB, GES)))
