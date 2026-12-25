import ctypes, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
Q = Path(__file__).resolve().parent; DATI = Q.parent / "dwell_strategia2" / "cache"; so = Q / "cache" / "s.so"; so.parent.mkdir(exist_ok=True)
if not so.exists() or so.stat().st_mtime < (Q / "s.cpp").stat().st_mtime: subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", str(so), str(Q / "s.cpp")], check=True)
Z = ctypes.CDLL(str(so)); p = lambda a: a.ctypes.data_as(ctypes.c_void_p); N = ctypes.c_long; W = ctypes.c_double; K = 100
SET = {"breve": (.015, .03, 3), "medio": (.03, .06, 10), "ampio": (.06, .12, 30)}; SOG = [1.5, 2.5]; G0 = 25246080      # 1/1/2018 in minuti
NOMI = "1 ora,4 ore,1 giorno,3 giorni,7 giorni,30 giorni,volatilità 1g/30g,volatilità 30g,range 7g,range 30g,media 200g,VWAP mese".split(",")

def minuti(sy):
    z = np.load(DATI / f"{sy}USDT_1m.npz"); x = z["x"][:, :5].astype(float); t0 = int(z["t0"]); c = x[:, 3]; i = np.maximum.accumulate(np.where(np.isnan(c), 0, np.arange(len(c)))); c = c[i]
    for j in range(3): x[:, j] = np.where(np.isnan(x[:, j]), c, x[:, j])
    x[:, 3] = c; x[:, 4] = np.nan_to_num(x[:, 4]); k = -t0 % 1440; return t0 + k, np.ascontiguousarray(x[k:])      # parte da mezzanotte

def foto(t0, x, e):
    """12 numeri per ogni istante e (indice di minuto): solo dati fino a e-1."""
    H, L, C, V = x[:, 1], x[:, 2], x[:, 3], x[:, 4]; ho = len(C) // 60; h = C[59:ho * 60:60]; lr = np.diff(np.log(h), prepend=np.log(h[0])); s1, s2 = np.r_[0, np.cumsum(lr)], np.r_[0, np.cumsum(lr ** 2)]; q = e // 60
    vol = lambda n: np.sqrt(np.maximum((s2[q] - s2[q - n]) / n - ((s1[q] - s1[q - n]) / n) ** 2, 1e-12)) * np.sqrt(24)            # giornaliera
    v30 = vol(720); c = C[e - 1]; r = lambda m: np.log(c / C[e - 1 - m]) / (v30 * np.sqrt(m / 1440)); hh, ll = H[:ho * 60].reshape(-1, 60).max(1), L[:ho * 60].reshape(-1, 60).min(1)
    def rng(n): a = np.lib.stride_tricks.sliding_window_view(hh, n)[q - n].max(1); b = np.lib.stride_tricks.sliding_window_view(ll, n)[q - n].min(1); return (c - b) / np.maximum(a - b, 1e-9)
    g = C[1439:len(C) // 1440 * 1440:1440]; cg = np.r_[0, np.cumsum(g)]; d = e // 1440; m200 = (cg[d] - cg[d - 200]) / 200
    gg = np.arange(len(C) // 1440 + 1) + t0 // 1440; mm = np.repeat(gg.astype("datetime64[D]").astype("datetime64[M]").astype(int), 1440)[:len(C)]; st = np.maximum.accumulate(np.where(np.r_[True, mm[1:] != mm[:-1]], np.arange(len(C)), 0)); tp = (H + L + C) / 3
    a, b = np.r_[0, np.cumsum(tp * V)], np.r_[0, np.cumsum(V)]; j = st[e - 1]; vw = (a[e] - a[j]) / np.maximum(b[e] - b[j], 1e-9)
    return np.c_[r(60), r(240), r(1440), r(4320), r(10080), r(43200), np.log(vol(24) / v30), np.log(v30), rng(168), rng(720), np.log(c / m200) / v30, np.log(c / vw) / v30]

def istanti(t0, x, da=G0): e = np.arange(200 * 1440, len(x) - 1, 240); return e[t0 + e >= da]
def esiti(x, e, s, S, T, g):
    o = np.zeros((len(e), 4)); a = [np.ascontiguousarray(x[:, j]) for j in range(4)]; e = np.ascontiguousarray(e, dtype=np.int64); Z.esiti(N(len(x)), *map(p, a), p(e), len(e), s, W(S), W(T), N(g * 1440), p(o)); return o
def primo(x, e, giu, su, g):
    o = np.zeros(len(e), np.int32); a = [np.ascontiguousarray(x[:, j]) for j in range(3)]; e = np.ascontiguousarray(e, dtype=np.int64); Z.primo(N(len(x)), *map(p, a), p(e), len(e), W(giu), W(su), N(g * 1440), p(o)); return o
def norma(X, rif): m, s = rif.mean(0), rif.std(0) + 1e-9; return np.clip((X - m) / s, -3, 3).astype(np.float32)
def simili(Qx, tq, P, tp, chiuso, mon, k=K, gap=1440):
    Qx, P = np.ascontiguousarray(Qx), np.ascontiguousarray(P); o = np.full((len(Qx), k), -1, np.int32); tq, tp, ch = (np.ascontiguousarray(a, dtype=np.int64) for a in (tq, tp, chiuso)); mon = np.ascontiguousarray(mon, dtype=np.int32); b = np.linspace(0, len(Qx), 5).astype(int)
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda ij: Z.simili(len(Qx), p(Qx), p(tq), len(P), p(P), p(tp), p(ch), p(mon), P.shape[1], k, N(gap), p(o), int(ij[0]), int(ij[1])), zip(b[:-1], b[1:])))
    return o

class Archivio:
    def __init__(s):
        s.x, s.t0, X, t, m, e = {}, {}, [], [], [], []
        for j, sy in enumerate(("BTC", "ETH")): s.t0[j], s.x[j] = minuti(sy); i = istanti(s.t0[j], s.x[j]); e.append(i); X.append(foto(s.t0[j], s.x[j], i)); t.append(i + s.t0[j]); m.append(np.full(len(i), j))
        s.e, s.X, s.t, s.m = e, np.concatenate(X), np.concatenate(t), np.concatenate(m); s.anno = (s.t.astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970)
    def esiti(s, no):
        S, T, g = SET[no]; R = [np.concatenate([esiti(s.x[j], s.e[j], la, S, T, g) for j in (0, 1)]) for la in (1, -1)]; off = np.where(s.m == 0, s.t0[0], s.t0[1]); ch = np.maximum(R[0][:, 1], R[1][:, 1]).astype(np.int64) + off + (R[0][:, 2] == 0) * 10 ** 9 + (R[1][:, 2] == 0) * 10 ** 9
        return R, ch
    def vicini(s, ch, anni=range(2021, 2027)):
        out = np.full((len(s.t), K), -1, np.int32)
        for A in anni: rif = s.X[s.anno < A]; q = np.flatnonzero(s.anno == A); P = norma(s.X, rif); out[q] = simili(P[q], s.t[q], P, s.t, ch, s.m)
        return out

def decide(R, I, q):
    """Per le richieste q: lato, media netta e t dei simili, probabilità di obiettivo del lato scelto."""
    v = I[q]; a = np.stack([R[0][:, 0][v], R[1][:, 0][v]]); mu = a.mean(2); se = a.std(2) / np.sqrt(v.shape[1]) + 1e-9; la = mu.argmax(0); i = np.arange(len(q)); w = np.stack([R[0][:, 2][v] == 2, R[1][:, 2][v] == 2]).mean(2); return np.where(la == 0, 1, -1), mu[la, i], (mu / se)[la, i], w[la, i]
def opera(A, R, q, la, tt, so):
    O = []
    for j in (0, 1):
        lib = -1; z = np.flatnonzero((A.m[q] == j) & (tt >= so))
        for k in z[np.argsort(A.t[q][z])]:
            i = q[k]; r = R[0 if la[k] > 0 else 1][i]; 
            if A.t[i] <= lib or r[2] == 0: continue
            lib = int(r[1]) + A.t0[j]; O.append((lib, A.t[i], j, la[k], r[0], r[3], A.anno[i], r[2], i))
    return np.array(sorted(O), float).reshape(-1, 9)
def conto(O, S, rischio=.01, c0=1e4):
    if not len(O): return dict(n=0, wr=0, fine=c0, dd=0, pf=0, anni=0)
    q = min(1., rischio / (S + .0014)); g = q * O[:, 4]; e = np.r_[1, np.cumprod(1 + g)]; pic = np.maximum.accumulate(e); dd = max((1 - e / pic).max(), (1 - e[:-1] * (1 + q * O[:, 5]) / pic[:-1]).max()); ne = -g[g < 0].sum()
    return dict(n=len(O), wr=(g > 0).mean(), fine=e[-1] * c0, dd=dd, pf=g[g > 0].sum() / ne if ne else 9.99, anni=int(sum(np.prod(1 + g[O[:, 6] == y]) > 1 for y in np.unique(O[:, 6]))))
