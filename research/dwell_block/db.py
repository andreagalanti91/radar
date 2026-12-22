"""dwell_block · blocchi (zone di permanenza compresse) e operazioni. Funzioni pure su array a 15 minuti."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

COSTO, RISCHIO, LEVA = 0.0010, 0.01, 3.0
VAR = ("V1", "V2", "V3", "V4", "V5", "V6", "V7")


@dataclass(frozen=True)
class B:
    finestra: int = 480
    fascia: float = 0.001
    q: float = 80.0
    unione: int = 2
    minimo: int = 4
    coil: float = 0.75
    dentro: float = 0.70
    n_dentro: int = 48
    vita: int = 480
    fuori: float = 0.25


def media(x, n):
    c = np.cumsum(np.r_[0.0, x]); o = np.full(len(x), np.nan); o[n - 1:] = (c[n:] - c[:-n]) / n; return o


def atr(H, L, C, n): p = np.r_[C[0], C[:-1]]; return media(np.maximum(H, p) - np.minimum(L, p), n)


def blocchi(H, L, C, p: B = B()) -> list[tuple]:
    """(nascita, basso, alto): noto alla chiusura della candela di nascita. Dopo la nascita si aspetta l'uscita o la scadenza."""
    b = np.log1p(p.fascia); lo, hi, k = (np.floor(np.log(x) / b).astype(np.int64) for x in (L, H, C)); z = lo.min(); n = hi.max() - z + 2; lo, hi, k = lo - z, hi - z, k - z
    t = np.zeros(n, np.int32); aF, aS = atr(H, L, C, 24), atr(H, L, C, p.finestra); out = []; libero = 0; W = p.finestra
    for i in range(len(C)):
        t[lo[i]:hi[i] + 1] += 1
        if i >= W: t[lo[i - W]:hi[i - W] + 1] -= 1
        if i < W or i < libero or not aF[i] <= p.coil * aS[i]: continue
        a, z1 = lo[i - W + 1:i + 1].min(), hi[i - W + 1:i + 1].max(); x = t[a:z1 + 1]; caldo = x >= np.percentile(x, p.q); j = k[i] - a
        if not caldo[j]: continue
        def bordo(passo):
            u, vuoto, q = j, 0, j
            while 0 <= q + passo < len(x) and vuoto <= p.unione:
                q += passo
                if caldo[q]: u, vuoto = q, 0
                else: vuoto += 1
            return u
        u, v = bordo(-1), bordo(1)
        if v - u + 1 < p.minimo: continue
        lo_, hi_ = np.exp((u + a + z) * b), np.exp((v + a + z + 1) * b); c = C[i - p.n_dentro + 1:i + 1]
        if ((c >= lo_) & (c <= hi_)).mean() < p.dentro: continue
        out.append((i, lo_, hi_)); g = p.fuori * aS[i]; f = np.flatnonzero((C[i + 1:i + 1 + p.vita] > hi_ + g) | (C[i + 1:i + 1 + p.vita] < lo_ - g)); libero = i + 1 + (f[0] if len(f) else p.vita)
    return out


def esegui(O, H, L, C, F, i, v, stop, trail=None, tmax=192, R=2.0):
    """Ingresso all'apertura di i. Ritorna (uscita, R netto) o None. trail = distanza in prezzo (V7)."""
    if i >= len(O): return None
    e = O[i]; r = v * (e - stop)
    if not r > 0: return None
    z = min(i + tmax, len(O))
    if trail is None:
        s = L[i:z] <= stop if v > 0 else H[i:z] >= stop; ob = e + v * R * r; o = H[i:z] >= ob if v > 0 else L[i:z] <= ob; a, b = (int(np.argmax(x)) if x.any() else 10 ** 9 for x in (s, o))
        if a <= b and a < 10 ** 9: u = i + a; px = min(O[u], stop) if v > 0 else max(O[u], stop)
        elif b < 10 ** 9: u, px = i + b, ob
        else: u, px = z - 1, C[z - 1]
    else:
        m = np.maximum.accumulate(np.r_[e, C[i:z - 1]]) if v > 0 else np.minimum.accumulate(np.r_[e, C[i:z - 1]]); st = np.maximum(stop, m - trail) if v > 0 else np.minimum(stop, m + trail)
        s = L[i:z] <= st if v > 0 else H[i:z] >= st
        if s.any(): a = int(np.argmax(s)); u = i + a; px = min(O[u], st[a]) if v > 0 else max(O[u], st[a])
        else: u, px = z - 1, C[z - 1]
    fu = v * e * (F[u] - F[i - 1])
    return u, (v * (px - e) - COSTO * (e + px) - fu) / r, r / e


def operazioni(D: dict, bl: list, var: str, p: B = B(), sovrapposte: bool = False) -> list[tuple]:
    """D: O,H,L,C, F (funding cumulato), aS (ATR 5 giorni), aD (ATR giornaliero noto), d (delta cumulato), w (verso di W3.2 per candela). → (ingresso, uscita, verso, R, rischio %)"""
    O, H, L, C = D["O"], D["H"], D["L"], D["C"]; out, occ = [], -1
    for i, lo, hi in bl:
        g = p.fuori * D["aS"][i]; c = C[i + 1:i + 1 + p.vita]; f = np.flatnonzero((c > hi + g) | (c < lo - g))
        if not len(f): continue
        x = i + 1 + int(f[0]); v = 1 if C[x] > hi else -1; k, w, stop, trail, tm = x + 1, v, lo if v > 0 else hi, None, 192
        if var == "V2" and v * (C[i] - C[max(i - p.finestra, 0)]) >= 0: continue
        if var == "V5" and v * (D["d"][x] - D["d"][i - p.n_dentro]) >= 0: continue
        if var == "V6" and D["w"][min(x + 1, len(C) - 1)] != v: continue
        if var == "V3":
            q = slice(x + 1, x + 193); t = np.flatnonzero((L[q] <= hi) & (C[q] > hi) if v > 0 else (H[q] >= lo) & (C[q] < lo)); r = np.flatnonzero(C[q] < hi if v > 0 else C[q] > lo)
            if not len(t) or len(r) and r[0] < t[0]: continue
            k = x + 2 + int(t[0])
        if var == "V4":
            q = slice(x + 1, x + 13); t = np.flatnonzero((C[q] <= hi) if v > 0 else (C[q] >= lo))
            if not len(t): continue
            z = x + 1 + int(t[0]); k, w = z + 1, -v; stop = H[x:z + 1].max() if v > 0 else L[x:z + 1].min()
        if var == "V7": trail, tm = 2.5 * D["aD"][x], 1920
        if k <= occ and not sovrapposte: continue
        r = esegui(O, H, L, C, D["F"], k, w, stop, trail, tm)
        if r: out.append((k, r[0], w, r[1], r[2])); occ = r[0]
    return out


def size(rischio_pct: float) -> float: return min(RISCHIO, LEVA * rischio_pct)      # frazione del conto persa a 1R
