"""Eventi delle famiglie A–H (PREREG.md) e apprendimento anno per anno."""
import sys, itertools; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "infraday_migliora"), str(Q.parent / "dwell_strategia2")]
import numpy as np, pandas as pd, q, m
CT = .0007; G = 1440; RIS = .005
class Mon(q.Mon):
    def __init__(s, a):
        super().__init__(a); s.a = a; n = s.D.ng; s.gg = pd.date_range(s.g0, periods=n, freq="D"); g = s.gg.tz_localize("UTC"); ny = lambda h, mi: ((s.gg + pd.Timedelta(hours=h, minutes=mi)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None) - s.g0) // pd.Timedelta(minutes=1)
        s.ny = lambda h, mi=0: np.asarray(ny(h, mi), int); s.cl = s.C[G - 1::G]; s.hi, s.lo = s.H.reshape(-1, G).max(1), s.L.reshape(-1, G).min(1); s.wd = s.gg.weekday.values; s.S = np.clip(np.nan_to_num(s.sg, nan=.03), .01, .06)
        amp = (s.hi / s.lo - 1); s.stretta = np.r_[False, amp[:-1] <= pd.Series(amp).rolling(20).quantile(.33).values[:-1]]; md = pd.Series(s.cl).rolling(20).mean().values; s.tr = np.r_[0, np.sign(s.cl - np.nan_to_num(md, nan=1e18))[:-1]]
def ev(e, sg, p, S, T, dur): return dict(e=np.asarray(e, int), s=np.asarray(sg, float), p=np.asarray(p, float), S=np.asarray(S, float), T=np.asarray(T, float), dur=np.asarray(dur, int))
def rottura(z, da, fr, fino, chiude, giorni, filtro, ob):
    """Range [da, fr), rottura in [fr, fino), chiusura a `chiude` (minuti assoluti per giorno)."""
    E = []
    for g in np.flatnonzero(giorni):
        a, b, c, d = da[g], fr[g], fino[g], chiude[g]
        if a < 33 * G or d >= z.n: continue
        if filtro == 1 and not z.stretta[g]: continue
        h, l = z.H[a:b].max(), z.L[a:b].min(); su, giu = z.H[b:c] > h, z.L[b:c] < l; i, j = (np.argmax(x) if x.any() else 1 << 30 for x in (su, giu))
        if i == j: continue                                                   # nessuna rottura, o tutte e due nello stesso minuto
        v = 1 if i < j else -1; e = b + min(i, j)
        if filtro == 2 and z.tr[g] != v: continue
        p = max(h, z.O[e]) if v > 0 else min(l, z.O[e]); S = np.clip((p / l - 1) if v > 0 else (h / p - 1), .003, .04); E.append((e, v, p, S, 2 * S if ob else 9., d - e))
    return ev(*np.array(E).T) if E else ev([], [], [], [], [], [])
def aperto(z, e, sg, dur, S=None):
    e = np.asarray(e, int); ok = (e > 33 * G) & (e < z.n - 1); e = e[ok]; sg = np.broadcast_to(sg, ok.shape)[ok] if np.ndim(sg) else np.full(len(e), sg); dur = np.broadcast_to(dur, ok.shape)[ok]; k = sg != 0; e, sg, dur = e[k], sg[k], dur[k]; return ev(e, sg, z.O[e], z.S[e // G], np.full(len(e), 9.), dur)
def fA(z, v): k, f, ob = v; a = z.ny(9, 30); return rottura(z, a, a + k, z.ny(15), z.ny(16), z.wd < 5, f, ob)
def fB(z, v): f, ob = v; x = np.arange(z.D.ng) * G; return rottura(z, x, x + 420, x + 960, x + 1260, np.ones(z.D.ng, bool), f, ob)
def fC(z, v):
    h, k, d = v; e = z.ny(h); x = np.arange(z.D.ng) * G; ok = (e < z.n - 1) & (x > 33 * G); e, x = e[ok], x[ok]; r = z.C[e - 1] / z.O[x] - 1; sg = np.where(abs(r) >= k * z.S[x // G], np.sign(r), 0); return aperto(z, e, sg, np.where(d == 0, x + G - e, 720))
def fD(z, v):
    h, d, c = v; x = np.arange(z.D.ng) * G; e = x + h * 60; g = np.arange(z.D.ng); mx, mn = (pd.Series(y).rolling(10).agg(f).shift(1).values for y, f in ((z.hi, "max"), (z.lo, "min"))); p = z.C[e - 1]; ok = np.ones(len(e), bool) if c == 0 else p >= mx * .995 if c == 1 else p <= mn * 1.005; return aperto(z, e[ok], 1., d * 60)
def fE(z, v):
    k, segue, d = v; do = np.flatnonzero(z.wd == 6); do = do[do > 33]; e = do * G + 23 * 60; v0 = z.C[(do - 2) * G + 21 * 60 - 1]; r = z.C[e - 1] / v0 - 1; sg = np.where(abs(r) >= k * z.S[do], np.sign(r) * (1 if segue else -1), 0); return aperto(z, e, sg, d * 60)
def fG(z, v, b):
    """z = ETH, b = BTC. Movimento scalato: volatilita' giornaliera per radice del tempo."""
    k, h, d = v; e = np.arange(33 * G, z.n - 1, 60); w = np.sqrt(h / 24); rb = b.C[e - 1] / b.C[e - 1 - h * 60] - 1; re = z.C[e - 1] / z.C[e - 1 - h * 60] - 1; g = e // G; sg = np.where((abs(rb) >= k * b.S[g] * w) & (re * np.sign(rb) < .5 * abs(rb)), np.sign(rb), 0); return aperto(z, e, sg, d * 60)
def fH(z, v): a, b = v; pr = np.flatnonzero(z.gg.day == 1); pr = pr[(pr > 40)]; return aperto(z, (pr - a) * G, 1., (a + b) * G)
GRI = {"A": list(itertools.product((30, 60), (0, 1, 2), (0, 1))), "B": list(itertools.product((0, 1, 2), (0, 1))), "C": list(itertools.product((15, 16), (.5, 1.), (0, 1))), "D": list(itertools.product((20, 21, 22), (2, 4), (0, 1, 2))), "E": list(itertools.product((.5, 1.), (0, 1), (24, 48))),
       "F": list(itertools.product((10, 20, 40), (1.5, 2.), (0, 1))), "G": list(itertools.product((1.5, 2.5), (1, 4), (4, 12, 24))), "H": list(itertools.product((1, 3), (3, 5)))}
NOMI = {"A": "apertura americana", "B": "range asiatico", "C": "spinta del pomeriggio", "D": "ore serali", "E": "fine settimana", "F": "coppia ETH/BTC", "G": "ETH insegue BTC", "H": "giro del mese"}
FU = dict(A=fA, B=fB, C=fC, D=fD, E=fE, H=fH)
def esiti(z, E):
    k = len(E["e"]); vuoto = dict(e=np.zeros(0, int), s=np.zeros(0), p=np.zeros(0), r=np.zeros(0), x=np.zeros(0, int), peg=np.zeros(0), mot=np.zeros(0), S=np.zeros(0), anno=np.zeros(0, int), w=np.zeros(0, int), a=np.zeros(0, "U3"))
    if not k: return vuoto
    o = np.zeros((k, 4)); a = np.ascontiguousarray(np.c_[E["e"], E["s"], E["p"], np.full(k, CT), E["S"], E["T"]].astype(float))
    for d in np.unique(E["dur"]): i = np.flatnonzero(E["dur"] == d); y = np.ascontiguousarray(a[i]); u = np.zeros((len(i), 4)); q.Z.esci(m.N(z.n), m.p(z.O), m.p(z.H), m.p(z.L), m.p(z.C), m.p(y), len(i), q.W(0), q.W(0), q.W(0), m.N(int(d)), m.p(u)); o[i] = u
    t, lib = [], -1
    for j in range(k):
        if E["e"][j] > lib: t.append(j); lib = o[j, 1]
    e = E["e"][t]; return dict(e=e, s=E["s"][t], p=E["p"][t], r=o[t, 0], x=o[t, 1].astype(int), peg=o[t, 2], mot=o[t, 3], S=E["S"][t], anno=z.anno[o[t, 1].astype(int)], w=z.sett[e // G], a=np.full(len(t), z.a))
def fF(b, z, v):
    """Coppia: s=+1 long ETH e short BTC. Decisione alla chiusura UTC, ingresso all'apertura dopo; esito in parte del nozionale di una gamba."""
    n, k, segue = v; R = np.log(z.cl / b.cl); M = pd.Series(R).rolling(n); Zs = ((R - M.mean()) / M.std()).values; me = M.mean().values; T = []; g = 45
    while g < len(R) - 1:
        if not abs(Zs[g]) >= k: g += 1; continue
        d = np.sign(Zs[g]) * (1 if segue else -1); oe, ob = z.O[(g + 1) * G], b.O[(g + 1) * G]; peg = -2 * CT
        for f in range(g + 1, min(g + 21, len(R))):
            r = d * ((z.cl[f] / oe - 1) - (b.cl[f] / ob - 1)); peg = min(peg, r - 2 * CT); fine = r <= -.10 or f == min(g + 20, len(R) - 1) or ((R[f] - me[f]) * np.sign(Zs[g]) <= 0)
            if fine: break
        T.append(((g + 1) * G, d, oe, r - 4 * CT, (f + 1) * G - 1, min(peg, r - 4 * CT), 1 if r <= -.10 else 4, .10)); g = f
    T = np.array(T); return dict(e=T[:, 0].astype(int), s=T[:, 1], p=T[:, 2], r=T[:, 3], x=T[:, 4].astype(int), peg=T[:, 5], mot=T[:, 6], S=T[:, 7], anno=z.anno[T[:, 4].astype(int)], w=z.sett[T[:, 0].astype(int) // G], a=np.full(len(T), "E/B"))
def unisci(L): L = [t for t in L if len(t["e"])] or L[:1]; t = {k: np.concatenate([x[k] for x in L]) for k in L[0]}; i = np.argsort(t["x"], kind="stable"); return {k: x[i] for k, x in t.items()}
def taglia(t, M): return {k: x[M] for k, x in t.items()}
def tutte(MM):
    """{(famiglia, variante): operazioni}; MM = {moneta: Mon}. BTC serve a F e G."""
    O = {}
    for f, V in GRI.items():
        for v in V:
            if f == "F": O[f, v] = fF(MM["BTC"], MM["ETH"], v)
            elif f == "G": O[f, v] = unisci([esiti(z, fG(z, v, MM["BTC"])) for a, z in MM.items() if a != "BTC"])
            else: O[f, v] = unisci([esiti(z, FU[f](z, v)) for z in MM.values()])
    return O
def stat(t):
    r = t["r"] / (t["S"] + 2 * CT); n = len(r)
    if n < 5: return 0., 0., n
    u = r.mean(); _, i = np.unique(t["w"], return_inverse=True); return u, u / np.sqrt((np.bincount(i, r - u) ** 2).sum()) * n, n
def impara(O, anni=range(2021, 2027), tmin=1., nmin=30, scelta=None):
    """Per ogni anno la variante migliore sul solo passato. Ritorna {famiglia: (operazioni fuori campione, scelte)}."""
    R = {}
    for f, V in GRI.items():
        P, C = [], []
        for y in anni:
            b = max(((stat(taglia(O[f, v], O[f, v]["anno"] < y)), v) for v in V), key=lambda x: x[0][1] if x[0][2] >= nmin else -9)
            if b[0][1] < tmin or b[0][2] < nmin: C.append((y, None, b[0][1])); continue
            t = O[f, b[1]]; g1 = t["anno"] == y; C.append((y, b[1], b[0][1])); P.append(taglia(t, g1))
        R[f] = (unisci(P) if P else taglia(O[f, V[0]], np.zeros(len(O[f, V[0]]["e"]), bool)), C)
    return R
def conto(t, ris=RIS, K=6e4):
    n = len(t["r"])
    if not n: return dict(n=0, wr=0, fine=K, dd=0, pf=0, anni={})
    u = np.minimum(1, ris / (t["S"] + 2 * CT)); g = u * t["r"]; e = np.r_[1, np.cumprod(1 + g)]; pic = np.maximum.accumulate(e[:-1]); dd = max((1 - e[:-1] * (1 + u * t["peg"]) / pic).max(), (1 - e / np.maximum.accumulate(e)).max()); ne = -g[g < 0].sum()
    return dict(n=n, wr=(t["r"] > 0).mean(), fine=e[-1] * K, dd=dd, pf=g[g > 0].sum() / ne if ne else 9.99, anni={int(y): float(np.prod(1 + g[t["anno"] == y]) - 1) for y in np.unique(t["anno"])})
