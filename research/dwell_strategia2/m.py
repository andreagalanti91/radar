import ctypes, itertools, sys, subprocess
from pathlib import Path
import numpy as np, pandas as pd
Q = Path(__file__).resolve().parent; sys.path.append(str(Q.parent / "dwell_scala")); import ds
K = Q / "cache"; so = K / "m.so"
if not so.exists() or so.stat().st_mtime < (Q / "m.c").stat().st_mtime: subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "m.c"), "-lm"], check=True)
Z = ctypes.CDLL(str(so)); p = lambda a: a.ctypes.data_as(ctypes.c_void_p); N = ctypes.c_long; W = ctypes.c_double
ING = ["tocco", "rifiuto", "cambio"]; FON = ["oggi", "ritorno"]; FIL = {1: "VWAP mese a favore", 2: "VWAP mese contrario", 3: "media 200 a favore", 4: "estremo del range settimanale", 5: "corsa 3% in 24 ore", 6: "vicino a max/meta/min settimana"}
CTX = [()] + [(i,) for i in FIL] + [c for c in itertools.combinations(FIL, 2) if c != (1, 2)]; STOP = [.005, .01, .015, .025, "livello"]; USC = ["tutto 1%", "tutto 2%", "tutto 3%", "livello dopo", "meta 1%, resto al livello", "meta 1%, resto mobile 1,5%", "terzi 1%-2%-mobile 2%"]; LATO = {"short": -1, "long": 1, "entrambi": 0}
VAR = list(itertools.product(range(3), range(2), range(len(CTX)), range(5), range(7), LATO)); CM, CT, FU = .0002, .0007, .0003
nome = lambda v: f"{ING[v[0]]} | {FON[v[1]]} | {' + '.join(FIL[i] for i in CTX[v[2]]) or 'nessun filtro'} | stop {STOP[v[3]] if STOP[v[3]]=='livello' else str(STOP[v[3]]*100)+'%'} | {USC[v[4]]} | {v[5]}"

class Min:
    def __init__(s, sym="BTC"):
        z = np.load(K / f"{sym}USDT_1m.npz"); x = z["x"]; s.D = ds.Dati(sym); t0 = int(z["t0"]); i0 = int(s.D.g0.value // 60_000_000_000) - t0; n = s.D.ng * 1440; x = x[i0:i0 + n]; c = pd.Series(x[:, 3]).ffill().values; s.n = n; s.g0 = s.D.g0
        s.O, s.H, s.L = (np.ascontiguousarray(np.where(np.isnan(x[:, j]), c, x[:, j])) for j in (0, 1, 2)); s.C = np.ascontiguousarray(c); q = np.nan_to_num(x[:, 4]); d = s.D.d
        i = s.g0 + pd.to_timedelta(np.arange(n), unit="m"); s.anno = i.year.values; m = (i.year * 12 + i.month).values; tp = (s.H + s.L + s.C) / 3; a, b = np.cumsum(tp * q), np.cumsum(q); st = np.r_[True, m[1:] != m[:-1]]; j = np.maximum.accumulate(np.where(st, np.arange(n), 0)); s.vm = (a - np.where(j > 0, a[j - 1], 0)) / np.maximum(b - np.where(j > 0, b[j - 1], 0), 1e-9)
        g = pd.DataFrame(dict(h=s.H.reshape(-1, 1440).max(1), l=s.L.reshape(-1, 1440).min(1)), index=i[::1440]); lun = g.index - pd.to_timedelta(g.index.weekday, unit="D"); w = g.groupby(lun).agg(h=("h", "max"), l=("l", "min")).shift(1); s.wh, s.wl = w.h.reindex(lun).values, w.l.reindex(lun).values; s.ev = {}
    def eventi(s, ing, f, seme=None):
        k = (ing, f, seme)
        if k in s.ev: return s.ev[k]
        if ("t", f, seme) not in s.ev:
            off, lv, e = s.D.fonte(f == 1, seme); o = np.zeros((60000, 6)); n = Z.tocchi(N(s.n), p(s.H), p(s.L), p(s.C), s.D.ng, p(off), p(lv), p(e), 288 if f else 0, p(o), 60000); s.ev[("t", f, seme)] = o[:n].copy()
        t = s.ev[("t", f, seme)]; n = len(t); r = np.zeros((n, 2))
        if ing == 0: e, sg, pr, ce = t[:, 0], -t[:, 1], t[:, 2], CM
        elif ing == 1: Z.rifiuto(N(s.n), p(s.O), p(s.H), p(s.L), p(s.C), p(t), n, p(r)); e, sg, pr, ce = r[:, 0], -t[:, 1], r[:, 1], CT
        else: Z.cambio(N(s.n), p(s.H), p(s.L), p(s.C), p(t), n, p(r)); e, sg, pr, ce = r[:, 0], t[:, 1], r[:, 1], CM
        ok = e > 1440; e, sg, pr, t = e[ok].astype(int), sg[ok], pr[ok], t[ok]; con, die = (t[:, 4], t[:, 5]) if ing < 2 else (t[:, 5], t[:, 4])      # livello oltre lo stop / nel verso dell'obiettivo
        S = np.where(con > 0, -(con / pr - 1) * sg + .002, .025); S = np.where((S < .008) | (S > .05), .025, S); T = np.where(die > 0, (die / pr - 1) * sg, .02); T = np.where((T < .008) | (T > .06), .02, T)
        c = s.C[e - 1]; g = e // 1440; q = (s.wh[g] - s.wl[g]) / 4; l = t[:, 3]; x = np.zeros((len(e), 7), bool); x[:, 1] = (c - s.vm[e - 1]) * sg > 0; x[:, 2] = ~x[:, 1]; x[:, 3] = s.D.tr[g] == sg; x[:, 4] = np.where(sg < 0, l >= s.wh[g] - q, l <= s.wl[g] + q); x[:, 5] = (c / s.C[e - 1441] - 1) * -sg >= .03; x[:, 6] = np.min([abs(l / z - 1) for z in (s.wh[g], s.wl[g], (s.wh[g] + s.wl[g]) / 2)], axis=0) <= .005
        o = np.argsort(e, kind="stable"); s.ev[k] = dict(e=e[o], s=sg[o], p=pr[o], ce=ce, S=S[o], T=T[o], x=x[o], es={}); return s.ev[k]
    def esiti(s, E, st, u):
        if (st, u) not in E["es"]:
            n = len(E["e"]); S = E["S"] if STOP[st] == "livello" else np.full(n, STOP[st]); a = np.ascontiguousarray(np.c_[E["e"], E["s"], E["p"], np.full(n, E["ce"]), S, E["T"]].astype(float)); o = np.zeros((n, 4)); Z.esiti(N(s.n), p(s.O), p(s.H), p(s.L), p(s.C), p(a), n, u, W(CM), W(CT), W(FU), p(o)); E["es"][(st, u)] = np.c_[o, S]
        return E["es"][(st, u)]
    def opera(s, v, da=2018, a=2026, seme=None):
        ing, f, c, st, u, la = v; E = s.eventi(ing, f, seme); r = s.esiti(E, st, u); y = s.anno[E["e"]]; m = (y >= da) & (y <= a)
        for i in CTX[c]: m &= E["x"][:, i]
        if LATO[la]: m &= E["s"] == LATO[la]
        i = np.nonzero(m)[0]; e, x = E["e"][i], r[i, 1]; t = []; lib = -1
        for j in range(len(i)):
            if e[j] > lib: t.append(i[j]); lib = x[j]
        t = np.array(t, int); return dict(e=E["e"][t], s=E["s"][t], p=E["p"][t], r=r[t, 0], x=r[t, 1].astype(int), peg=r[t, 2], mot=r[t, 3], S=r[t, 4], anno=y[t])

def conto(t, anni=9, rischio=.01, cap=1.0):
    if len(t["r"]) == 0: return dict(n=0, wr=0, fine=1e4, dd=0, pf=0, cagr=0, anni=0, g=np.zeros(0))
    q = np.minimum(cap, rischio / (t["S"] + .0009)); g = q * t["r"]; e = np.r_[1, np.cumprod(1 + g)]; pic = np.maximum.accumulate(e[:-1]); dd = max((1 - e[:-1] * (1 + q * t["peg"]) / pic).max(), (1 - e / np.maximum.accumulate(e)).max()); ne = -g[g < 0].sum()
    return dict(n=len(g), wr=(g > 0).mean(), fine=e[-1] * 1e4, dd=dd, pf=g[g > 0].sum() / ne if ne else 9.99, cagr=e[-1] ** (1 / anni) - 1, anni=sum(np.prod(1 + g[t["anno"] == y]) > 1 for y in np.unique(t["anno"])), g=g)
st = lambda c: f"{c['n']:4d} op vinte {c['wr']*100:4.1f}% conto {c['fine']:6.0f} annuo {c['cagr']*100:5.1f}% calo {c['dd']*100:4.1f}% PF {c['pf']:.2f} anni+ {c['anni']}"
