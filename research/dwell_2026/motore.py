"""Eventi, filtri, uscite e conto (PREREG.md)."""
import sys, itertools; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_schemi")]
import numpy as np, pandas as pd, h; from h import s, m, W, q as qm; ds = m.ds
FAM = ("rimbalzo", "rottura", "ritorno"); CO = (0, .02, .03, .04); VO = ("qualsiasi", "sotto", "sopra"); TR = ("qualsiasi", "a favore", "contro"); LI = ("anche memoria", "del giorno"); ST = (.01, .015, .025); OB = ("livello", .02, .04); DU = (1, 10); BE = (0, .015)
FIL = list(itertools.product(range(4), range(3), range(3), range(2))); USC = list(itertools.product(range(3), range(3), range(2), range(2)))
nome = lambda f, a, u: f"{FAM[f]} | corsa ≥{CO[a[0]]*100:g}% | volume {VO[a[1]]} | media 200 {TR[a[2]]} | livelli {LI[a[3]]} | stop {ST[u[0]]*100:g}% | obiettivo {OB[u[1]] if u[1] == 0 else f'{OB[u[1]]*100:g}%'} | {DU[u[2]]} g | pari {'sì' if u[3] else 'no'}"
def estendi():
    """BTC fino all'ultimo giorno chiuso scaricato in cache/btc_coda.npy: copia dell'archivio in cache, l'originale non si tocca."""
    c = np.load(Q / "cache/btc_coda.npy"); f = Q / "cache/BTCUSDT_1m.npz"; z = np.load(m.K / "BTCUSDT_1m.npz"); t0 = int(z["t0"]); x = z["x"]; n = int(c[-1, 0]) - t0 + 1; y = np.full((n, 6), np.nan); y[:len(x)] = x[:n]; i = c[:, 0].astype(int) - t0; k = np.isnan(y[i, 3]); y[i[k]] = c[k, 1:]
    if not f.exists(): np.savez(f, t0=t0, x=y)
    b = pd.DataFrame(c[:, 1:], index=pd.to_datetime(c[:, 0] * 60, unit="s"), columns=["open", "high", "low", "close", "q", "tbq"]).resample("15min").agg(dict(open="first", high="max", low="min", close="last", q="sum", tbq="sum")); ca = ds.rs.carica
    def nuova(sym):
        d = ca(sym)
        if sym != "BTCUSDT": return d
        e = b[b.index > d.index[-1]].copy(); e["buco"] = False; return pd.concat([d, e])
    ds.rs.carica = nuova; m.K = Q / "cache"
def eventi(z, seme=None):
    """{famiglia: righe (minuto, verso, prezzo, costo, obiettivo-livello, corsa, volume sopra, media a favore, del giorno)}"""
    x = h.setup(z, seme); x = x[x[:, 0] + 1 < z.n]; e, d, l = x[:, 0].astype(int), x[:, 1], x[:, 2]; cor = (z.C[e - 1] / z.C[e - 1441] - 1) * -d; V = lambda b: z.v[b] - z.v[b - 60]; us = lambda b: np.mean([V(b - 1440 * i) for i in range(1, 8)], 0); tr = z.D.tr
    R = {"rimbalzo": np.c_[e, d, x[:, 3], np.full(len(e), m.CM), x[:, 4], cor, V(e) > us(e), tr[e // 1440] * d, x[:, 6]]}
    k = np.flatnonzero(e + 730 < z.n); t = e[k, None] + 60 * np.arange(1, 13); ol = (z.C[t - 1] / l[k, None] - 1) * -d[k, None]; su = (ol >= .003) & (ol <= .015); k2 = su.any(1); j = np.argmax(su, 1)[k2]; i = k[k2]; b = e[i] + 60 * (j + 1); dd = -d[i]; vb = V(b) > us(b); R["rottura"] = np.c_[b, dd, z.O[b], np.full(len(b), m.CT), x[i, 5], cor[i], vb, tr[b // 1440] * dd, x[i, 6]]
    rit = []
    for a, v, p, r in zip(b, dd, l[i] * (1 + dd * .001), range(len(b))):
        w = slice(a, min(a + 2880, z.n)); c = np.flatnonzero(z.L[w] <= p if v > 0 else z.H[w] >= p)
        if len(c): rit.append((a + c[0], v, p, m.CM, x[i[r], 5], cor[i[r]], vb[r], tr[(a + c[0]) // 1440] * v, x[i[r], 6]))
    R["ritorno"] = np.array(rit); return {f: a[np.argsort(a[:, 0], kind="stable")] for f, a in R.items()}
def uscita(z, E, u):
    a, b, c, g = u; n = len(E); T = np.where(E[:, 4] > 0, (E[:, 4] / E[:, 2] - 1) * E[:, 1] - .001, .02) if b == 0 else np.full(n, OB[b]); T = np.where((T < .007) | (T > .06), .02, T); S = np.full(n, ST[a]); x = np.ascontiguousarray(np.c_[E[:, 0], E[:, 1], E[:, 2], E[:, 3], S, T].astype(float)); o = np.zeros((n, 4)); qm.Z.esci(m.N(z.n), m.p(z.O), m.p(z.H), m.p(z.L), m.p(z.C), m.p(x), n, W(BE[g]), W(0), W(.01), m.N(DU[c] * 1440), m.p(o)); return o, S + E[:, 3] + m.CT
def maschera(E, a):
    k = E[:, 5] >= CO[a[0]] if a[0] else np.ones(len(E), bool)
    if a[1]: k &= (E[:, 6] > 0) == (a[1] == 2)
    if a[2]: k &= E[:, 7] == (1 if a[2] == 1 else -1)
    return k & (E[:, 8] > 0) if a[3] else k
def scelti(E, o, k):
    f, lib = [], -1
    for i in np.flatnonzero(k):
        if E[i, 0] > lib: f.append(i); lib = o[i, 1]
    return np.array(f, int)
def conto(r, peg, R, ris=.005):
    if not len(r): return 60000., 0.
    u = np.minimum(1, ris / R); e = np.r_[1, np.cumprod(1 + u * r)]; pic = np.maximum.accumulate(e); return 6e4 * e[-1], max((1 - e[:-1] * (1 + u * peg) / pic[:-1]).max(), (1 - e / pic).max())
