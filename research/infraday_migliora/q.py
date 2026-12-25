"""Modifiche a Infraday su sei monete (PREREG.md)."""
import ctypes, itertools, subprocess, sys; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_strategia2")]
import numpy as np, m
so = Q / "cache/q.so"; subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "q.c"), "-lm"], check=True) if not so.exists() or so.stat().st_mtime < (Q / "q.c").stat().st_mtime else None
Z = ctypes.CDLL(str(so)); W = ctypes.c_double; MON = "BTC ETH BNB SOL XRP LTC".split(); QUOTA = .005
MOD = {1: "livelli in memoria", 2: "corsa relativa", 3: "stop relativo", 4: "stop in pari a +1,5%", 5: "metà a +1%, poi pari", 6: "conferma a 15 minuti", 7: "uscita dopo 24 ore", 8: "obiettivo ≥1,5%", 9: "volume alto", 10: "lato teso del VWAP mese", 11: "nel verso della media 200", 12: "corsa ≥4%", 13: "pausa dopo uno stop"}
nome = lambda v: " + ".join(MOD[i] for i in v) or "base (online)"

class Mon(m.Min):
    def __init__(s, a):
        super().__init__(a); g = s.C[1439::1440]; r = np.diff(np.log(g)); s.sg = np.full(s.D.ng, np.nan)
        for i in range(32, s.D.ng): s.sg[i] = r[i - 31:i - 1].std(ddof=1)                # giorno i: rendimenti chiusi entro la mezzanotte
        z = np.load(m.K / f"{a}USDT_1m.npz"); i0 = int(s.g0.value // 60_000_000_000) - int(z["t0"]); v = np.r_[0, np.cumsum(np.nan_to_num(z["x"][i0:i0 + s.n, 4]))]; s.v = v; s.tt = {}; s.sett = ((s.g0.value // 60_000_000_000 + np.arange(s.D.ng) * 1440) // 1440 + 3) // 7
    def tocchi(s, mem, seme):
        k = (mem, seme)
        if k not in s.tt: off, lv, e = s.D.fonte(mem, seme); o = np.zeros((60000, 6)); n = m.Z.tocchi(m.N(s.n), m.p(s.H), m.p(s.L), m.p(s.C), s.D.ng, m.p(off), m.p(lv), m.p(e), 0, m.p(o), 60000); s.tt[k] = o[:n].copy()
        return s.tt[k]
    def opera(s, v=(), da=2018, a=2026, seme=None):
        t = s.tocchi(1 in v, seme); n = len(t); sg = -t[:, 1]; e, pr, ce = t[:, 0].astype(int), t[:, 2], .0002
        if 6 in v: r = np.zeros((n, 2)); m.Z.rifiuto(m.N(s.n), m.p(s.O), m.p(s.H), m.p(s.L), m.p(s.C), m.p(t), n, m.p(r)); e, pr, ce = r[:, 0].astype(int), r[:, 1], .0007
        ok = e > 11 * 1440; ok &= (s.anno[np.maximum(e, 0)] >= da) & (s.anno[np.maximum(e, 0)] <= a); t, sg, e, pr = t[ok], sg[ok], e[ok], pr[ok]; g = e // 1440; c = s.C[e - 1]; sig = s.sg[g]
        T = np.where(t[:, 5] > 0, (t[:, 5] / pr - 1) * sg, .02); T = np.where((T < .008) | (T > .06), .02, T); S = np.clip(np.nan_to_num(sig, nan=.03) / 2, .008, .03) if 3 in v else np.full(len(e), .015)
        cor = (c / s.C[e - 1441] - 1) * -sg; M = cor >= np.maximum(np.maximum(np.nan_to_num(sig, nan=9), .015) if 2 in v else 0 if 12 in v else .03, .04 if 12 in v else 0)
        if 8 in v: M &= T >= .015
        if 9 in v: M &= (s.v[e] - s.v[e - 60]) >= 2 * (s.v[e - 60] - s.v[e - 60 - 10080]) / 168
        if 10 in v: M &= (c - s.vm[e - 1]) * sg < 0
        if 11 in v: M &= s.D.tr[g] == sg
        e, sg, pr, S, T = e[M], sg[M], pr[M], S[M], T[M]; i = np.argsort(e, kind="stable"); e, sg, pr, S, T = e[i], sg[i], pr[i], S[i], T[i]; k = len(e); o = np.zeros((max(k, 1), 4))
        x = np.ascontiguousarray(np.c_[e, sg, pr, np.full(k, ce), S, T].astype(float)); Z.esci(m.N(s.n), m.p(s.O), m.p(s.H), m.p(s.L), m.p(s.C), m.p(x), k, W(.015 if 4 in v else 0), W(.5 if 5 in v else 0), W(.01), m.N(1440 if 7 in v else 14400), m.p(o))
        q, lib = [], -1
        for j in range(k):
            if e[j] > lib: q.append(j); lib = o[j, 1] + (1440 if 13 in v and o[j, 3] == 1 else 0)
        q = np.array(q, int); return dict(e=e[q], s=sg[q], p=pr[q], r=o[q, 0], x=o[q, 1].astype(int), peg=o[q, 2], mot=o[q, 3], S=S[q], T=T[q], anno=s.anno[e[q]], w=s.sett[e[q] // 1440])

conto = lambda t, anni=9, ris=QUOTA: m.conto(t, anni, ris, 1.0)
def insieme(L):
    """Media per unità di rischio (r/stop) e in punti base, t raggruppato per settimana."""
    r = np.concatenate([t["r"] / (t["S"] + .0009) for t in L]); w = np.concatenate([t["w"] for t in L]); b = np.concatenate([t["r"] for t in L]).mean() * 1e4 if len(r) else 0
    if len(r) < 30: return 0, 0, 0, len(r)
    u = r.mean(); _, i = np.unique(w, return_inverse=True); se = np.sqrt((np.bincount(i, r - u) ** 2).sum()) / len(r); return u, u / se, b, len(r)
