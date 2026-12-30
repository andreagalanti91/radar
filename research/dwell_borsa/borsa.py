"""Stesse operazioni Infraday su Binance spot e su Bitget perpetual (PREREG.md)."""
import ctypes, json, sys; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_schemi"), str(Q)]
import numpy as np, h; from h import s
s.Z = ctypes.CDLL(str(Q.parent / "dwell_revisione/cache/sc_a.so")); CM, CT, FU, FINO, RU = .0002, .0007, .0003, 14400, s.rischio("unico", .015)
def carica():
    """Binance al minuto, Bitget allineato agli stessi minuti, primo minuto di Bitget, origine in ms."""
    z = h.Mon("BTC"); b = np.load(Q / "cache/bitget_1m.npy"); g0 = int(z.g0.value // 1_000_000); i = ((b[:, 0] - g0) // 60000).astype(int); k = (i >= 0) & (i < z.n); W = np.full((z.n, 4), np.nan); W[i[k]] = b[k, 1:]
    return z, W, int(i[0]), g0
def opera(P, d, e0, scad, p, sl, tp, mark=None, preso=None):
    """Un ordine limite a p attivo da e0 a scad; poi stop o obiettivo. P: O,H,L,C. Come sc.c: stop prima dell'obiettivo nello stesso minuto, obiettivo mai nel minuto d'ingresso.
    Rende (minuto d'ingresso o -1, uscita, motivo, rendimento, peggio)."""
    if preso is None:
        x = P[e0:scad]; t = np.nonzero((x[:, 2] <= p) if d > 0 else (x[:, 1] >= p))[0]
        if not len(t): return -1, scad, 0, 0., 0.
        e = e0 + int(t[0])
    else: e = preso
    x = P[e:min(e + FINO, len(P))]; con, fav = (x[:, 2], x[:, 1]) if d > 0 else (x[:, 1], x[:, 2]); y = con if mark is None else mark(e, len(x), d)
    a = np.nonzero((y - sl) * d <= 0)[0]; b = np.nonzero((fav[1:] - tp) * d >= 0)[0]; a = a[0] if len(a) else 1 << 40; b = b[0] + 1 if len(b) else 1 << 40
    if min(a, b) >= 1 << 40: j, m, q, c = len(x), 4, P[min(e + FINO, len(P) - 1), 3], CT
    elif a <= b: j, m, c = int(a), 1, CT; q = (sl if j == 0 or (x[j, 0] - sl) * d >= 0 else x[j, 0]) if mark is None else x[j, 3]
    else: j, m, q, c = int(b), 2, tp, CM
    peg = np.nanmin((con[:max(j + 1, 1)] / p - 1) * d) - CM if j else 0.; r = (q / p - 1) * d - CM - c - (FU / 1440 * (j + 1) if d > 0 else 0); return e, e + j, m, r, min(peg if m != 1 else r, r, 0.)
def conto(R, anno, a=2019, b=2026):
    k = (anno >= a) & (anno <= b); c = s.conto(dict(r=np.array(R)[k, 3], peg=np.array(R)[k, 4], R=np.full(k.sum(), RU), anno=anno[k]), a, b); return dict(n=c["n"], vinte=round(100 * float(c["vinte"]), 1), fine=round(float(c["fine"])), calo=round(100 * float(c["dd"]), 1))
def setup(z, da):
    """Tocchi forti dal giorno `da`: minuto del tocco, verso, livello, prezzo d'ordine, stop, obiettivo, minuto dell'avviso."""
    x = h.setup(z); e = x[:, 0].astype(int); k = (x[:, 6] > 0) & ((z.C[e - 1] / z.C[e - 1441] - 1) * -x[:, 1] >= .03) & (e > da + 2880); x = x[k]; o = h.grezzi(z, x, h.UNI); f, lib = [], -1
    for j in range(len(x)):
        if x[j, 0] > lib: f.append(j); lib = o[j, 1]
    x, o = x[f], o[f]; V = []
    for (e, d, l, p, T, *_), w in zip(x, o):
        e = int(e); u = (T / p - 1) * d; tp = T * (1 - d * .001) if T > 0 and .008 <= u <= .06 else p * (1 + d * .02); v = np.arange(e - 720, e); di = (z.C[v] / p - 1) * d; ok = np.nonzero((di > 0) & (di <= .008))[0]; V.append((e, d, l, p, l * (1 - d * .015), tp, e - 720 + int(ok[0]) if len(ok) else e))
    return V, o
