import ctypes, itertools, sys, subprocess
from pathlib import Path
import numpy as np
Q = Path(__file__).resolve().parent; sys.path.append(str(Q.parent / "dwell_strategia2")); import m
so = Q / "cache" / "h.so"; subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "h.c"), "-lm"], check=True) if not so.exists() or so.stat().st_mtime < (Q / "h.c").stat().st_mtime else None
Z = ctypes.CDLL(str(so)); MODI = ["stop (nessuna copertura)", "blocco, tolto al rientro", "blocco, incassato al livello dopo", "mezza copertura", "rovescio doppio"]; SS = [.01, .015, .025]; TT = [.01, .02, "livello dopo"]; FIL = [(), (5,), (2,), (2, 5)]; LATI = ["short", "long", "entrambi", "doppio libro"]
VAR = list(itertools.product(range(5), range(3), range(3), range(2), range(4), range(4)))
nome = lambda v: f"{MODI[v[0]]} | difesa {SS[v[1]]*100:g}% | obiettivo {TT[v[2]] if v[2]==2 else str(int(TT[v[2]]*100))+'%'} | {m.FON[v[3]]} | {' + '.join(m.FIL[i] for i in FIL[v[4]]) or 'nessun filtro'} | {LATI[v[5]]}"
def esiti(B, E, mo, S, t):
    k = ("h", mo, S, t)
    if k not in E["es"]:
        n = len(E["e"]); X = np.maximum(np.where(E["S"] == .025, .025, E["S"] - .002), S + .005); T = E["T"] if t == "livello dopo" else np.full(n, t); a = np.ascontiguousarray(np.c_[E["e"], E["s"], E["p"], np.full(n, E["ce"]), np.full(n, S), T, X].astype(float)); o = np.zeros((n, 5))
        Z.copri(m.N(B.n), *map(m.p, (B.O, B.H, B.L, B.C, a)), n, mo, m.W(m.CM), m.W(m.CT), m.W(m.FU), m.p(o)); W = [np.full(n, S), np.full(n, 2 * S), X + .01, np.full(n, 1.5 * S), np.full(n, 2 * S)][mo]; E["es"][k] = np.c_[o, W, X]
    return E["es"][k]
def opera(B, v, da=2018, a=2026, seme=None):
    mo, S, T, f, c, la = v; E = B.eventi(0, f, seme); r = esiti(B, E, mo, SS[S], TT[T]); y = B.anno[E["e"]]; M = (y >= da) & (y <= a); 
    for i in FIL[c]: M &= E["x"][:, i]
    if la < 2: M &= E["s"] == (-1, 1)[la]
    t = []; lib = {1: -1, -1: -1}
    for i in np.nonzero(M)[0]:
        s = int(E["s"][i]); q = lib[s] if la == 3 else max(lib.values())
        if E["e"][i] > q: t.append(i); lib[s] = r[i, 1]
    t = np.array(t, int); t = t[np.argsort(r[t, 1], kind="stable")] if len(t) else t
    return dict(e=E["e"][t], s=E["s"][t], p=E["p"][t], r=r[t, 0], x=r[t, 1].astype(int), peg=r[t, 2], mot=r[t, 3], cop=r[t, 4], S=r[t, 5], anno=B.anno[r[t, 1].astype(int)] if len(t) else y[t])
def conto(t, anni, la): return m.conto(t, anni, *((.005, .5) if la == 3 else (.01, 1.0)))
