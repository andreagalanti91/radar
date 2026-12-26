"""Tocchi forti Dwell e posizioni aperte dei futures (PREREG.md)."""
import itertools, sys; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_revisione")]
import numpy as np, pandas as pd, r; from r import h, m; import ds, dl_levels as dl
K = Q / "cache"; MON = r.MON; T0 = pd.Timestamp("2020-01-01").value // 60_000_000_000; RIT = 10; CON = ("scarica", "premio", "folla")
def carica(z):
    """Posizioni allineate ai minuti di z: riga j = valore noto al minuto assoluto T0 + 5j. Buchi riempiti in avanti fino a 3 ore."""
    x = pd.DataFrame(np.load(K / f"POS_{z.a}.npz")["x"]).ffill(limit=36); z.oi, z.ls, pr = (x[j].values for j in range(3)); z.pr = pd.Series(pr).rolling(12, min_periods=6).mean().values
    z.lm = np.log(x[1]).rolling(8640, min_periods=4320).median().values; z.pm = x[2].rolling(8640, min_periods=4320).median().values; z.t0 = int(z.g0.value // 60_000_000_000) - T0; return z
def indice(z, e): return (np.asarray(e) + z.t0 - RIT) // 5
def condizioni(z, F):
    """n x 3 con 1 = condizione vera, 0 = falsa, nan = dato mancante. La corsa va nel verso -d."""
    i = indice(z, F["e"]); ok = i >= 288; j = np.where(ok, i, 288); s = -F["d"]; v = np.c_[-(z.oi[j] / z.oi[j - 288] - 1), (z.pr[j] - z.pm[j]) * s, (np.log(z.ls[j]) - z.lm[j]) * s]; return np.where(ok[:, None] & np.isfinite(v), (v > 0).astype(float), np.nan)
def aperture(z):
    """Posizioni aperte (aumento di open interest) in ogni candela da 15 minuti di z.D; nan se manca."""
    n = z.D.ng * 96; i = (np.arange(n) * 15 + z.t0) // 5; a = np.full(n, np.nan); k = i >= 0; a[k] = z.oi[i[k] + 3] - z.oi[i[k]] if i[-1] + 3 < len(z.oi) else z.oi[np.minimum(i[k] + 3, len(z.oi) - 1)] - z.oi[i[k]]; return np.where(np.isfinite(a), np.maximum(a, 0), np.nan)
def profili(d, w=None):
    """Profilo giornaliero: tempo e volume, oppure solo il peso w. Copia della costruzione di dwell_scala/ds.py."""
    b = dl.griglia(.001); lo, hi = np.log(d.low.values) / b, np.log(d.high.values) / b; a, z = np.floor(lo).astype(int), np.floor(hi).astype(int); q = d.q.values if w is None else w; out = []
    for g in range(len(d) // 96):
        s = slice(g * 96, g * 96 + 96); i0 = a[s].min(); L = z[s].max() - i0 + 1; t, v = np.zeros(L), np.zeros(L)
        if w is not None and not np.isfinite(q[s]).all(): out.append(None); continue
        for i in range(g * 96, g * 96 + 96):
            x, y = a[i] - i0, z[i] - i0; t[x:y + 1] += 1
            if y == x: v[x] += q[i]
            else: c = np.arange(a[i], z[i] + 1); v[x:y + 1] += q[i] * (np.minimum(c + 1, hi[i]) - np.maximum(c, lo[i])) / (hi[i] - lo[i])
        out.append((i0, t, v))
    return out
def livelli(P, giorni=10, raggio=.005, dist=.01, solo=False):
    """Livelli di ogni giorno dai profili dei `giorni` precedenti (chiusi a mezzanotte). solo: pesa soltanto il secondo profilo."""
    b = dl.griglia(.001); r1, dd = dl.n_fasce(raggio, b), dl.n_fasce(dist, b); out = []
    for g in range(len(P)):
        W = P[max(0, g - giorni):g]
        if g < giorni or any(x is None for x in W): out.append(np.array([])); continue
        k0 = min(x[0] for x in W); k1 = max(x[0] + len(x[1]) for x in W); A, B = np.zeros(k1 - k0), np.zeros(k1 - k0)
        for i0, t, v in W: A[i0 - k0:i0 - k0 + len(t)] += t; B[i0 - k0:i0 - k0 + len(v)] += v
        if B.sum() <= 0: out.append(np.array([])); continue
        p = B / B.sum() if solo else .5 * A / A.sum() + .5 * B / B.sum(); s = np.percentile(p, 70); q = pd.Series(np.r_[np.full(r1, -1.), p, np.full(r1, -1.)]); mx = q.rolling(2 * r1 + 1).max().values[2 * r1:]; q = pd.Series(np.r_[np.full(r1, 9.), p, np.full(r1, 9.)]); mn = q.rolling(2 * r1 + 1).min().values[2 * r1:]
        pk = np.nonzero((p > s) & (p == mx) & (p > mn + 1e-9 * p.max()))[0]; t = []
        for i in sorted(pk, key=lambda i: (-p[i], i)):
            if all(abs(i - j) >= dd for j in t): t.append(i)
        out.append(np.sort(np.exp((np.array(t, float) + k0 + .5) * b)))
    return out
class Con:
    """La stessa moneta con altri livelli del giorno: sostituisce i livelli solo dentro il blocco with."""
    def __init__(s, z, liv): s.z, s.liv = z, liv
    def __enter__(s): z = s.z; s.old = z.D.liv, z.D.lista, z.tt; z.D.liv, z.D.lista, z.tt = s.liv, {}, {}; return z
    def __exit__(s, *_): s.z.D.liv, s.z.D.lista, s.z.tt = s.old
def sub(F, k): return {c: ([x for x, y in zip(v, k) if y] if c == "lv" else v[k]) for c, v in F.items()}
def vicino(F, liv, q=.005):
    """1 se nei livelli del giorno liv ce n'è uno entro q dal livello toccato, nan se quel giorno non ce ne sono."""
    return np.array([np.nan if not len(liv[e // 1440]) else float(np.abs(liv[e // 1440] / l - 1).min() <= q) for e, l in zip(F["e"], F["l"])])
def guida(z, F, g):
    """Regola 7: la moneta guida g, nell'ultima ora, entro 0,3% di un suo livello dopo una corsa ≥3% nello stesso verso."""
    e = F["e"] + int((z.g0 - g.g0).total_seconds() // 60); o = np.full(len(e), np.nan)
    for n, (i, d) in enumerate(zip(e, F["d"])):
        if i < 11 * 1440 or i >= g.n: continue
        lv = g.D.liv[i // 1440]; H, L = g.H[i - 60:i].max(), g.L[i - 60:i].min(); o[n] = float((g.C[i - 1] / g.C[i - 1441] - 1) * -d >= .03 and len(lv) > 0 and bool(((lv <= H * 1.003) & (lv >= L * .997)).any()))
    return o
# ---- regola 8
LARGHE = list(itertools.product((30, 90), (0, 3, 7), (.03, .05)))
def larghi(z, v, seme=None):
    """Operazioni del Dwell largo con i livelli già sostituiti (Con)."""
    _, corsa, sl = v; t = z.tocchi(False, seme); e = t[:, 0].astype(int); k = (e > 100 * 1440) & (z.anno[e] >= 2018); t, e = t[k], e[k]; d = -t[:, 1]; sg = np.nan_to_num(z.sg[e // 1440], nan=9)
    if corsa: k = (z.C[e - 1] / z.C[e - 1 - corsa * 1440] - 1) * -d >= sg * np.sqrt(corsa); t, e, d = t[k], e[k], d[k]
    i = np.argsort(e, kind="stable"); t, e, d = t[i], e[i], d[i]; p = t[:, 2]; l = p / (1 + d * .001); S = l * (1 - d * sl); per = (p - S) * d / p + r.CO; D = np.where(t[:, 5] > 0, (t[:, 5] * (1 - d * .001) / p - 1) * d, 0); D = np.where((D >= sl) & (D <= .15), D, 2 * sl); T = p * (1 + d * D)
    F = dict(e=e, d=d, p=p); o = r.esiti(z, F, S, T, 43200); f, lib = [], -1
    for j in range(len(e)):
        if e[j] > lib: f.append(j); lib = o[j, 1]
    f = np.array(f, int); return dict(r=o[f, 0], peg=o[f, 2], x=o[f, 1].astype(int), mot=o[f, 3].astype(int), per=per[f], R=o[f, 0] / per[f], y=z.anno[e[f]], w=z.sett[e[f] // 1440], d=d[f], e=e[f], p=p[f])
def tw(R, w): return h.tsett(np.asarray(R), np.asarray(w))
