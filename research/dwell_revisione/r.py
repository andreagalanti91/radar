"""Revisione del piano Dwell: stop e obiettivi diversi sugli stessi tocchi forti."""
import ctypes, subprocess, sys; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_schemi")]
import numpy as np, h; from q import m
so = Q / "cache/r.so"; so.parent.mkdir(exist_ok=True); subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "r.c")], check=True) if not so.exists() or so.stat().st_mtime < (Q / "r.c").stat().st_mtime else None
Z = ctypes.CDLL(str(so)); MON = "BTC ETH BNB SOL XRP LTC".split(); CO, CT = .0009, .0004      # costi allo stop e all'obiettivo
def forti(z, seme=None):
    """Solo tocchi forti dei livelli del giorno: minuto, verso, livello, ingresso, posto nel range 7 giorni, volatilità, anno, settimana + livelli del giorno."""
    off, lv, _ = z.D.fonte(False, seme); t = z.tocchi(False, seme); e = t[:, 0].astype(int); k = (e > 11 * 1440) & (z.anno[e] >= 2018); t, e = t[k], e[k]; d = -t[:, 1]; k = (z.C[e - 1] / z.C[e - 1441] - 1) * -d >= .03; t, e, d = t[k], e[k], d[k]; i = np.argsort(e, kind="stable"); t, e, d = t[i], e[i], d[i]
    l = t[:, 2] / (1 + d * .001); g = e // 1440; H, L = (np.array([f(a[j - 10080:j]) for j in e]) if len(e) else np.zeros(0) for a, f in ((z.H, np.max), (z.L, np.min))); c = z.C[e - 1]; po = np.where(d < 0, c - L, H - c) / np.maximum(H - L, 1e-9)
    return dict(e=e, d=d, l=l, p=t[:, 2], dopo=np.maximum(t[:, 5], 0), po=po, vo=np.nan_to_num(z.sg[g], nan=.03), y=z.anno[e], w=z.sett[g], lv=[lv[off[j]:off[j + 1]] for j in g])
def piano(F, stop="1,5%", cor=""):
    """Ingresso, stop, obiettivo per ogni tocco e maschera dei tocchi presi. cor: lettere delle correzioni."""
    n = len(F["e"]); d, l, p = F["d"], F["l"], F["p"]; sl = np.full(n, .015) if stop == "1,5%" else np.clip(F["vo"] / 2, .008, .03); T = np.empty(n); ok = np.ones(n, bool); A = .001 if "a" in cor else 0.
    for i in range(n):
        v = F["lv"][i]; di = d[i]; q = (v / l[i] - 1) * di; dietro = -q[(q < -1e-6) & (q >= -sl[i])]
        if "e" in cor and len(dietro): ok[i] = False
        if "d" in cor and len(dietro): sl[i] = min(max(sl[i], dietro.max() + .005), .03)
        S = l[i] * (1 - di * sl[i]); per = (p[i] - S) * di / p[i] + CO; G = 1.5 if "c" in cor else 1. if "b" in cor else 0; u = np.sort((v * (1 - di * A) / p[i] - 1) * di); u = u[(u >= .008 - A) & (u <= .06)]
        if G: u = u[(u - CT) / per >= G]; T[i] = p[i] * (1 + di * (u[0] if len(u) else (1.5 if G > 1 else 1.2) * per + CT))
        else:
            D = (F["dopo"][i] * (1 - di * A) / p[i] - 1) * di if F["dopo"][i] > 0 else 0; T[i] = p[i] * (1 + di * (D if .008 - A <= D <= .06 else .02))
    if "f" in cor: ok &= F["po"] <= .6
    if "g" in cor: ok &= d > 0
    S = l * (1 - d * sl); return S, T, ok, (p - S) * d / p + CO
def esiti(z, F, S, T, dur=14400):
    ev = np.ascontiguousarray(np.c_[F["e"], F["d"], F["p"], S, T].astype(float)); o = np.zeros((max(len(ev), 1), 4)); Z.sim(m.N(z.n), m.p(z.O), m.p(z.H), m.p(z.L), m.p(z.C), m.p(ev), len(ev), m.N(dur), m.p(o)); return o[:len(ev)]
def corri(z, F, stop="1,5%", cor=""):
    """Una posizione alla volta: indici presi, risultato, peggio, R (1 = perdita allo stop), motivo."""
    S, T, ok, per = piano(F, stop, cor); o = esiti(z, F, S, T); f, lib = [], -1
    for j in np.nonzero(ok)[0]:
        if F["e"][j] > lib: f.append(j); lib = o[j, 1]
    f = np.array(f, int); return dict(i=f, r=o[f, 0], peg=o[f, 2], x=o[f, 1].astype(int), mot=o[f, 3].astype(int), per=per[f], R=o[f, 0] / per[f], y=F["y"][f], w=F["w"][f], d=F["d"][f], gp=((T - F["p"]) * F["d"] / F["p"] - CT)[f] / per[f], e=F["e"][f], p=F["p"][f], S=S[f], T=T[f], l=F["l"][f])
def conto(t, da=2018, a=2026, ris=.005, cap=6e4, tetto=1.):
    k = (t["y"] >= da) & (t["y"] <= a); r, u = t["r"][k], np.minimum(tetto, ris / t["per"][k]); g = u * r; e = np.r_[1, np.cumprod(1 + g)]; pic = np.maximum.accumulate(e); dd = max((1 - e[:-1] * (1 + u * t["peg"][k]) / pic[:-1]).max(initial=0), (1 - e / pic).max()); ne = -g[g < 0].sum()
    return dict(n=int(k.sum()), vinte=float((r > 0).mean()) if k.any() else 0., fine=float(cap * e[-1]), dd=float(dd), pf=float(g[g > 0].sum() / ne) if ne else 9.9, R=float(t["R"][k].mean()) if k.any() else 0.)
