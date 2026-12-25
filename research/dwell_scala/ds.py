"""Dati, livelli e chiamate al motore (PREREG.md)."""
import ctypes, os, subprocess, sys, itertools
from pathlib import Path
import numpy as np, pandas as pd
Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "range_swing"), str(Q.parent / "dwell_levels")]
import rs, dl_levels as dl
K = Q / "cache"; K.mkdir(exist_ok=True); so = K / "ds.so"
if not so.exists() or so.stat().st_mtime < (Q / "ds.c").stat().st_mtime: subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "ds.c"), "-lm"], check=True)
Z = ctypes.CDLL(str(so)); p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
FONTI = {"oggi": 0, "ritorno3": 288, "ritorno7": 672}; GRAD = {"uno": 1, "due": 2, "tre": 3}; OB = ["livello", "1%", "2%", "meta"]; LATO = {"short": 1, "long": -1, "entrambi": 0}; FIL = ["nessuno", "media200"]
VAR = list(itertools.product(FONTI, GRAD, range(4), LATO, range(2))); ALTRE = "ETH BNB SOL XRP ADA DOGE LTC LINK BCH TRX AVAX".split()


def continui(d):
    d = d[d.close.notna()]; d = d[d.index[0].normalize() + pd.Timedelta(days=1):]; return d.iloc[:len(d) // 96 * 96]


def giornalieri(d):
    """Livelli di ogni giorno con le 960 candele precedenti."""
    b = dl.griglia(.001); lo, hi = np.log(d.low.values) / b, np.log(d.high.values) / b; a, z = np.floor(lo).astype(int), np.floor(hi).astype(int); base = a.min(); W = z.max() - base + 2; n = len(d) // 96; T = np.zeros((n, 0)); out = []
    q = d.q.values; tp, vp = [], []
    for g in range(n):                                              # profilo di ogni giorno, poi somma mobile di 10 giorni
        t, v = {}, {}; i0 = a[g * 96:g * 96 + 96].min(); L = z[g * 96:g * 96 + 96].max() - i0 + 1; t, v = np.zeros(L), np.zeros(L)
        for i in range(g * 96, g * 96 + 96):
            x, y = a[i] - i0, z[i] - i0; t[x:y + 1] += 1
            if y == x: v[x] += q[i]
            else: e = np.arange(a[i], z[i] + 1); o = np.minimum(e + 1, hi[i]) - np.maximum(e, lo[i]); v[x:y + 1] += q[i] * o / (hi[i] - lo[i])
        tp.append((i0, t)); vp.append(v)
        if g < 9: out.append(None); continue
        k0 = min(x[0] for x in tp[g - 9:g + 1]); k1 = max(x[0] + len(x[1]) for x in tp[g - 9:g + 1]); A, B = np.zeros(k1 - k0), np.zeros(k1 - k0)
        for (i0, t), v in zip(tp[g - 9:g + 1], vp[g - 9:g + 1]): A[i0 - k0:i0 - k0 + len(t)] += t; B[i0 - k0:i0 - k0 + len(v)] += v
        out.append((k0, A, B))
    liv = [np.array([])]
    for x in out[:-1]:                                              # il giorno g usa i 10 giorni che finiscono a mezzanotte
        if x is None: liv.append(np.array([])); continue
        k0, A, B = x; P = .5 * A / A.sum() + (.5 * B / B.sum() if B.sum() > 0 else .5 * A / A.sum()); r, dd = dl.n_fasce(.005, b), dl.n_fasce(.01, b); s = np.percentile(P, 70); pk = [i for i in range(len(P)) if P[i] > s and P[i] == P[max(0, i - r):i + r + 1].max() and P[i] > P[max(0, i - r):i + r + 1].min() + 1e-9 * P.max()]
        t = []
        for i in sorted(pk, key=lambda i: (-P[i], i)):
            if all(abs(i - j) >= dd for j in t): t.append(i)
        liv.append(np.sort(np.exp((np.array(t, float) + k0 + .5) * b)))
    return liv


class Dati:
    def __init__(s, sym="BTC"):
        d = s.d = continui(rs.carica(sym + "USDT")); s.O, s.H, s.L, s.C = (np.ascontiguousarray(d[k].values, float) for k in ("open", "high", "low", "close")); s.n = len(d); s.ng = s.n // 96; s.g0 = d.index[0]
        f = K / f"liv_{sym}_{s.ng}.npy"
        if not f.exists(): np.save(f, np.array(giornalieri(d), dtype=object), allow_pickle=True)
        s.liv = list(np.load(f, allow_pickle=True)); c = pd.Series(s.C[95::96]); s.tr = np.r_[0, np.sign(c - c.rolling(200).mean()).fillna(0).values[:-1]].astype(np.int8); s.sett = (d.index[::96] - pd.Timestamp("2017-01-02")).days.values // 7; s.lista = {}

    def fonte(s, ritorno, seme=None):
        """Livelli per giorno (elenco piatto, inizio di ogni giorno, età dell'ultimo tocco)."""
        z = (ritorno, seme)
        if z in s.lista: return s.lista[z]
        liv = s.liv
        if seme is not None: r = np.random.default_rng(seme); m = r.choice([-1, 1], 600) * r.uniform(.01, .04, 600); liv = [x * (1 + m[w]) for x, w in zip(liv, s.sett)]
        if ritorno:
            out = []
            for g in range(s.ng):
                t = []; visti = set()
                for h in range(g, max(-1, g - 61), -1):
                    for x in liv[h]:
                        q = int(np.log(x) * 1e4)
                        if q in visti: continue
                        visti.add(q)
                        if all(abs(x / y - 1) >= .006 for y in t): t.append(x)
                out.append(np.sort(np.array(t)))
            liv = out
        off = np.r_[0, np.cumsum([len(x) for x in liv])].astype(np.int32); lv = np.concatenate([np.asarray(x, float) for x in liv]) if off[-1] else np.zeros(1); e = np.zeros(len(lv), np.int32); Z.eta(s.ng, p(off), p(lv), p(s.H), p(s.L), p(e)); s.lista[z] = (off, lv, e); return s.lista[z]

    def barra(s, t): return int(np.clip((pd.Timestamp(t) - s.g0) / pd.Timedelta(minutes=15), 0, s.n))

    def opera(s, v, da="2018-01-01", a="2027-01-01", seme=None):
        f, g, o, l, fi = v; off, lv, e = s.fonte(FONTI[f] > 0, seme); out = np.zeros((20000, 9)); k = Z.sim(s.n, p(s.O), p(s.H), p(s.L), p(s.C), p(off), p(lv), p(e), p(s.tr), max(s.barra(da), 96 * 11), s.barra(a), FONTI[f], GRAD[g], o, LATO[l], fi, p(out), 20000); return out[:k].copy()

    def reazione(s, f, da="2018-01-01", a="2027-01-01", seme=None):
        off, lv, e = s.fonte(FONTI[f] > 0, seme); out = np.zeros((60000, 6)); k = Z.reaz(s.n, p(s.H), p(s.L), p(s.C), p(off), p(lv), p(e), max(s.barra(da), 96 * 11), s.barra(a), FONTI[f], p(out), 60000); return out[:k].copy()


def conto(t, rischio=.02, cap=1.0, anni=None):
    """t: uscita di opera. Conto da 10.000 $, calo con i minimi dentro le operazioni."""
    if not len(t): return dict(n=0, wr=0, fine=1e4, dd=0, pf=0, g=np.zeros(0))
    q = np.minimum(cap, rischio / (t[:, 4] + .0014)); g = q * t[:, 3]; e = np.r_[1, np.cumprod(1 + g)]; pic = np.maximum.accumulate(e[:-1]); giu = e[:-1] * (1 + q * t[:, 6]); dd = max(0, (1 - giu / pic).max(), (1 - e / np.maximum.accumulate(e)).max()); ne = -g[g < 0].sum()
    return dict(n=len(t), wr=(t[:, 3] > 0).mean(), fine=e[-1] * 1e4, dd=dd, pf=g[g > 0].sum() / ne if ne else 9.99, g=g)


nome = lambda v: f"{v[0]} | {v[1]} | obiettivo {OB[v[2]]} | {v[3]} | filtro {FIL[v[4]]}"
