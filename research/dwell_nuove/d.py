"""Otto strategie sui livelli Dwell (PREREG.md). Motore, conto e apprendimento da ../orari_e_coppie/o.py."""
import sys, itertools; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "orari_e_coppie")]
import numpy as np, o; G, P = 1440, itertools.product
NOMI = {1: "vuoto", 2: "falsa rottura", 3: "calamita", 4: "migrazione", 5: "rientro nella fascia", 6: "accettazione", 7: "corsa lunga", 8: "compressione"}
GRI = {1: list(P((.025, .04), (.003, .006), (0, 1))), 2: list(P((.003, .008), (16, 48), (0, 1))), 3: list(P((3, 7), (.02, .04), (.5, 1.))), 4: list(P((5, 10, 20), (0, 1), (0, 1))), 5: list(P((1, 5, 10), (1, 4), (0, .015))), 6: list(P((32, 96), (3, 10), (0, 1))), 7: list(P((3, 7), (1.5, 2.), (0, 1))), 8: list(P((.02, .03), (48, 96), (0, 1)))}
o.GRI = GRI; clip = lambda S: np.clip(S, .004, .06); I0 = 33
class Mon(o.Mon):
    def __init__(s, a, seme=None):
        super().__init__(a); s.c15 = s.C[14::15].copy(); s.h15, s.l15 = s.H.reshape(-1, 15).max(1), s.L.reshape(-1, 15).min(1); s.pro = {}; s.posa(seme)
    def posa(s, seme):
        s.seme = seme; f = lambda r: (lambda z: [np.asarray(z[1][z[0][g]:z[0][g + 1]], float) for g in range(s.D.ng)])(s.D.fonte(r, seme)); s.lv = f(False); s.mem = f(True)
    def profilo(s, n):
        """(prezzo dominante, bordo basso, bordo alto) del tempo al prezzo negli n giorni chiusi prima del giorno g."""
        if n not in s.pro:
            b = np.log(1.001); a, z = np.floor(np.log(s.l15) / b).astype(int), np.floor(np.log(s.h15) / b).astype(int); a0 = a.min(); K = z.max() - a0 + 2; D = np.zeros((s.D.ng, K), np.float32); i = np.arange(len(a)) // 96
            np.add.at(D, (i, a - a0), 1); np.add.at(D, (i, z - a0 + 1), -1); D = np.cumsum(D, 1); out = np.full((s.D.ng, 3), np.nan)
            for g in range(n, s.D.ng): x = D[g - n:g].sum(0); u = np.cumsum(x) / x.sum(); out[g] = np.exp((np.array([np.argmax(x), np.searchsorted(u, .15), np.searchsorted(u, .85)]) + a0 + .5) * b)
            s.pro[n] = out
        return s.pro[n]
def entra(z, R):
    """R: righe (indice della candela a 15 minuti chiusa, verso, distanza assoluta stop [prezzo], obiettivo [prezzo o rapporto negativo], minuti). Ingresso all'apertura del minuto dopo."""
    if not R: return o.ev([], [], [], [], [], [])
    R = np.array(sorted(R), float); e = (R[:, 0].astype(int) + 1) * 15; k = e < z.n - 1; R, e = R[k], e[k]; p, s = z.O[e], R[:, 1]; S = (p - R[:, 2]) * s / p; T = np.where(R[:, 3] > 0, (R[:, 3] - p) * s / p, -R[:, 3] * clip(S)); k = (S > .001) & (T > .003); return o.ev(e[k], s[k], p[k], clip(S[k]), T[k], R[k, 4])
def trend(z, g, s, f): return not f or z.tr[g] == s
def f1(z, v):
    gap, b, f = v; R = []
    for g in range(I0, z.D.ng):
        L = z.lv[g]; c = z.c15[g * 96 - 1:(g + 1) * 96]
        for j in range(len(L) - 1):
            if L[j + 1] / L[j] - 1 < gap: continue
            for s, da, a in ((1, L[j], L[j + 1]), (-1, L[j + 1], L[j])):
                t = da * (1 + s * b); x = (c[:-1] - t) * s; y = (c[1:] - t) * s; i = np.flatnonzero((x < 0) & (y >= 0) & ((c[1:] - da * (1 + s * 3 * b)) * s < 0))
                if len(i) and trend(z, g, s, f): R.append((g * 96 + i[0], s, da * (1 - s * .005), a, 5 * G))
    return entra(z, R)
def dopo(L, j, s, dmin=.008):
    k = j + s
    while 0 <= k < len(L) and abs(L[k] / L[j] - 1) < dmin: k += s
    return L[k] if 0 <= k < len(L) else L[j] * (1 + s * .02)
def f2(z, v):
    x, w, ob = v; R = []
    for g in range(I0, z.D.ng):
        L = z.lv[g]
        for j, l in enumerate(L):
            for s in (-1, 1):                                                  # s: verso dell'operazione; -1 = falsa rottura verso l'alto
                for i in np.flatnonzero(((z.c15[g * 96:(g + 1) * 96] - l * (1 + s * .001)) * s >= 0) & ((z.c15[g * 96 - 1:(g + 1) * 96 - 1] - l * (1 + s * .001)) * s < 0)) + g * 96:
                    y = z.h15[i - w:i + 1].max() if s < 0 else z.l15[i - w:i + 1].min()
                    if (l * (1 - s * x) - y) * s >= 0 and (z.c15[i - w - 1] - l) * s > 0: R.append((i, s, y * (1 - s * .001), -2. if ob else dopo(L, j, s), 2 * G)); break
    return entra(z, R)
def f3(z, v):
    eta, d, st = v; R = []
    for g in range(I0, z.D.ng):
        c = z.c15[g * 96 - 1:(g + 1) * 96]; da = max(0, (g - eta) * 96)
        for l in z.mem[g]:
            if ((z.h15[da:g * 96] >= l * .999) & (z.l15[da:g * 96] <= l * 1.001)).any(): continue
            for s in (1, -1):
                t = l * (1 - s * d); i = np.flatnonzero(((c[:-1] - t) * s < 0) & ((c[1:] - t) * s >= 0) & ((l * (1 - s * .003) - c[1:]) * s > 0))
                if len(i): k = g * 96 + i[0]; p = z.c15[k]; R.append((k, s, p - s * st * abs(l - p), l * (1 - s * .001), 5 * G))
    return entra(z, R)
def f4(z, v):
    n, k, lo = v; m = z.profilo(n)[:, 0]; st = np.zeros(z.D.ng)
    for g in range(I0 + 6, z.D.ng):
        x = m[g] / m[g - 5] - 1; c = z.cl[g - 1]; s = np.sign(x)
        if s and abs(x) >= max(k * z.S[g], .001) and (c - m[g]) * s > 0 and not (lo and s < 0): st[g] = s
        elif st[g - 1] and (c - m[g]) * st[g - 1] > 0 and x * st[g - 1] > 0: st[g] = st[g - 1]      # finche' dura
    i = np.flatnonzero((st != 0) & (st != np.r_[0, st[:-1]])); f = np.r_[np.flatnonzero(np.diff(st) != 0) + 1, z.D.ng]; d = np.array([f[np.searchsorted(f, a, "right")] - a for a in i], int); e = i * G; return o.ev(e, st[i], z.O[e], np.clip(2 * z.S[i], .02, .1), np.full(len(i), 9.), d * G)
def f5(z, v):
    n, h, lar = v; m = z.profilo(n); R = []
    for g in range(I0, z.D.ng):
        _, a, b = m[g]; w = b - a; q = g * 96
        if not b > a or w / a < lar: continue
        for s, da, al in ((1, a, b), (-1, b, a)):
            for i in range(q, q + 96, 1 if h == 1 else 4):
                j = i if h == 1 else i + 3; dd = [j - h, j]                      # le due chiusure dentro
                if all(a < z.c15[k] < b for k in dd) and ((z.c15[j - 2 * h - 3:j - 2 * h + 1] - da) * s < 0).all() and j < q + 96: R.append((j, s, da - s * .3 * w, al, 5 * G)); break
    return entra(z, R)
def f6(z, v):
    w, d, f = v; R = []; c = z.c15
    for g in range(I0, z.D.ng):
        for l in z.lv[g]:
            for s in (1, -1):
                x = (c[g * 96 - w - 96:(g + 1) * 96] - l) * s > 0; u = np.r_[0, np.cumsum(x)]; i = np.arange(w + 96, len(x)); ok = (u[i + 1] - u[i + 1 - w] == w) & (u[i + 1 - w] - u[i + 1 - w - 96] == 0); k = np.flatnonzero(ok)
                if len(k) and trend(z, g, s, f): R.append((g * 96 + k[0], s, l * (1 - s * .005), -99., d * G))
    return entra(z, R)
def f7(z, v):
    d, k, ob = v; t = z.tocchi(False, z.seme); e = t[:, 0].astype(int); t, e = t[e > I0 * G], e[e > I0 * G]; s = -t[:, 1]; p = t[:, 2]; S = z.S[e // G]; r = (z.C[e - 1] / z.C[e - 1 - d * G] - 1) * -s; T = np.where(t[:, 5] > 0, (t[:, 5] / p - 1) * s, .02); T = np.where(T < .008, .02, T); T = 1.5 * S if ob else T; M = r >= k * S * np.sqrt(d); return o.ev(e[M], s[M], p[M], S[M], T[M], np.full(M.sum(), 10 * G))
def f8(z, v):
    lar, w, ob = v; R = []; c = z.c15
    for g in range(I0, z.D.ng):
        L = z.lv[g]
        for j in range(len(L) - 1):
            a, b = L[j], L[j + 1]
            if b / a - 1 > lar: continue
            for i in range(g * 96, (g + 1) * 96):
                s = 1 if c[i] > b * 1.002 else -1 if c[i] < a * .998 else 0
                if s and a * .998 <= c[i - 1] <= b * 1.002 and (c[i - w:i] >= a * .998).all() and (c[i - w:i] <= b * 1.002).all(): R.append((i, s, (a + b) / 2, c[i] + s * 2 * (b - a) if ob == 0 else dopo(L, j + 1 if s > 0 else j, s), 3 * G)); break
    return entra(z, R)
FU = {1: f1, 2: f2, 3: f3, 4: f4, 5: f5, 6: f6, 7: f7, 8: f8}
def una(z, fam=GRI): return {(f, v): o.esiti(z, FU[f](z, v)) for f in fam for v in GRI[f]}
def insieme(A, B): return {k: o.unisci([A[k], B[k]]) for k in A}
