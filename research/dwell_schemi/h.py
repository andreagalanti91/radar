"""Archivio dei tocchi Dwell e cinque metodi per riconoscere gli schemi (PREREG.md)."""
import itertools, sys; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_scaletta")]
import numpy as np, s, q; from q import m, W
UNI, SCA, FINO = ("unico", .015, 0, 0), ("3 ordini fino a 0,8%", .015, 0, 0), 14400; RU = s.rischio("unico", .015); ANNI = range(2021, 2027)
CTX = "corsa 1h,corsa 4h,corsa 24h,corsa 3g,corsa 7g,corsa 1h in vol,corsa 24h in vol,corsa 7g in vol,ampiezza 24h,volatilità,lato VWAP mese,media 200,posto range 24h,posto range 7g,distanza obiettivo,distanza livello oltre,volume 1h,volume 24h,flusso 1h,flusso 24h,del giorno,numero tondo,ora,giorno settimana,lato".split(",")
class Mon(q.Mon):
    def __init__(z, a):
        super().__init__(a); z.a = a; k = np.load(m.K / f"{a}USDT_1m.npz"); i0 = int(z.g0.value // 60_000_000_000) - int(k["t0"]); z.tk = np.r_[0, np.cumsum(np.nan_to_num(k["x"][i0:i0 + z.n, 5]))]
def grezzi(z, x, piano):
    """Esito di ogni setup da solo: r, uscita, peggio, motivo, ordini presi, medio."""
    x = np.ascontiguousarray(x[:, :5]); ing, sl, ob, ges = piano; of, pe = (np.array(a, float) for a in s.ING[ing]); o = np.zeros((max(len(x), 1), 6)); s.Z.scala(m.N(z.n), m.p(z.O), m.p(z.H), m.p(z.L), m.p(z.C), m.p(x), len(x), len(of), m.p(of), m.p(pe), W(sl), W(ob), ges, m.N(FINO), m.p(o)); return o[:len(x)]
def setup(z, seme=None):
    """Righe: minuto, verso (+1 long), livello, primo prezzo, livello dopo, livello oltre, del giorno."""
    off, lv, _ = z.D.fonte(False, seme); P = []
    for mem in (False, True):
        t = z.tocchi(mem, seme); e = t[:, 0].astype(int); k = (e > 11 * 1440) & (z.anno[e] >= 2018); t, e = t[k], e[k]; v = t[:, 1]; l = t[:, 2] / (1 - v * .001)
        if mem: k = np.array([off[i // 1440] == off[i // 1440 + 1] or np.abs(lv[off[i // 1440]:off[i // 1440 + 1]] / x - 1).min() >= .006 for i, x in zip(e, l)], bool); t, e, v, l = t[k], e[k], v[k], l[k]
        P.append(np.c_[e, -v, l, t[:, 2], np.maximum(t[:, 5], 0), np.maximum(t[:, 4], 0), np.full(len(e), not mem)])
    x = np.concatenate(P); return np.ascontiguousarray(x[np.argsort(x[:, 0], kind="stable")].astype(float))
def dati(z, x):
    """Contesto e forma: solo minuti fino a e-1, girati nel verso dell'operazione (positivo = il prezzo corre verso il livello)."""
    e, d, l = x[:, 0].astype(int), x[:, 1], x[:, 2]; c = z.C[e - 1]; g = e // 1440; vo = np.clip(np.nan_to_num(z.sg[g], nan=.04), .008, .15); r = lambda n: (c / z.C[e - 1 - n] - 1) * -d
    def est(n): a = [(z.H[i - n:i].max(), z.L[i - n:i].min()) for i in e]; return np.array(a).reshape(-1, 2).T
    H1, L1 = est(1440); H7, L7 = est(10080); po = lambda H, L: np.where(d < 0, (c - L), (H - c)) / np.maximum(H - L, 1e-9); lon = lambda y: np.where(y > 0, np.minimum(np.abs(y / l - 1), .15), .15); tf = lambda n: ((2 * (z.tk[e] - z.tk[e - n]) / np.maximum(z.v[e] - z.v[e - n], 1e-9)) - 1) * -d; vr = lambda n: np.log(np.maximum((z.v[e] - z.v[e - n]) / n, 1e-9) / np.maximum((z.v[e] - z.v[e - 10080]) / 10080, 1e-9)); ps = 10 ** np.floor(np.log10(l)) / 10
    X = np.c_[r(60), r(240), r(1440), r(4320), r(10080), r(60) / vo, r(1440) / vo, r(10080) / vo, H1 / L1 - 1, vo, (c / z.vm[e - 1] - 1) * -d, z.D.tr[g] * -d, po(H1, L1), po(H7, L7), lon(x[:, 4]), lon(x[:, 5]), vr(60), vr(1440), tf(60), tf(1440), x[:, 6], np.abs(l / (np.round(l / ps) * ps) - 1), (e % 1440) // 60, (z.g0.weekday() + g) % 7, d]
    F = np.concatenate([(z.C[e[:, None] - 1 - np.arange(24, 0, -1) * 60] / l[:, None] - 1) * -d[:, None], (z.C[e[:, None] - 1 - np.arange(20, 0, -1) * 360] / l[:, None] - 1) * -d[:, None]], 1) / vo[:, None]
    return np.nan_to_num(X), np.clip(np.nan_to_num(F), -6, 6)
def archivio(z, seme=None, scala=False):
    x = setup(z, seme); X, F = dati(z, x); o = grezzi(z, x, UNI); e = x[:, 0].astype(int); T = dict(x=x, X=X, F=F, o=o, y=z.anno[e], yx=z.anno[np.minimum(o[:, 1].astype(int), z.n - 1)], R=np.clip(o[:, 0] / RU, -1.5, 4), w=z.sett[e // 1440])
    if scala: T["o3"] = grezzi(z, x, SCA)
    return T
def tsett(r, w):
    if len(r) < 2: return 0.
    _, i = np.unique(w, return_inverse=True); u = r.mean(); return u / max(np.sqrt((np.bincount(i, r - u) ** 2).sum()) / len(r), 1e-9)
# ---- i cinque metodi: ognuno riceve (contesto, forma, R, anno, settimana) del passato e i setup nuovi, e risponde sì/no
def famiglie(P, N):
    from sklearn.cluster import KMeans
    X, F, R, y, w = P; mo = KMeans(12, n_init=3, random_state=0).fit(F); L = mo.labels_; ok = [k for k in range(12) if R[L == k].mean() > 0 and tsett(R[L == k], w[L == k]) >= 2]; return np.isin(mo.predict(N[1]), ok), ok
def fasce(X, Z): return np.stack([np.digitize(Z[:, j], np.unique(np.quantile(X[:, j], (1 / 3, 2 / 3))), right=True) for j in range(X.shape[1])], 1)
def regole(P, N):
    X, F, R, y, w = P; A, B = fasce(X, X), fasce(X, N[0]); c = [(j, k) for j in range(X.shape[1]) for k in np.unique(A[:, j])]; M = np.stack([A[:, j] == k for j, k in c], 1); MB = np.stack([B[:, j] == k for j, k in c], 1); f = M.astype(np.float32); n = f.T @ f; u = f.T @ (f * R[:, None].astype(np.float32)) / np.maximum(n, 1); ok, si = [], np.zeros(len(B), bool)
    for a, b in zip(*np.nonzero(np.triu((n >= 150) & (u > 0)))):
        if a != b and c[a][0] == c[b][0]: continue
        k = M[:, a] & M[:, b]; yy = np.unique(y[k])
        if tsett(R[k], w[k]) >= 3 and np.mean([R[k & (y == v)].mean() > 0 for v in yy]) >= .7: ok.append((c[a], c[b])); si |= MB[:, a] & MB[:, b]
    return si, ok
def alberi(X, F, R, N, seme=0):
    import lightgbm as lgb; return lgb.train(dict(objective="l2", learning_rate=.03, num_leaves=8, min_data_in_leaf=200, feature_fraction=.5, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, verbose=-1, seed=seme, num_threads=1), lgb.Dataset(np.c_[X, F], R), 200).predict(np.c_[N[0], N[1]])
def simili(X, F, R, N, k=200):
    mu, sd = X.mean(0), X.std(0) + 1e-9; g = lambda X, F: np.c_[np.clip((X - mu) / sd, -4, 4) / np.sqrt(X.shape[1]), F / F0 / np.sqrt(F.shape[1])].astype(np.float32); F0 = F.std() + 1e-9; A, B = g(X, F), g(*N); a2 = (A * A).sum(1); o = np.zeros(len(B)); R = R.astype(np.float32)
    for i in range(0, len(B), 1000): D = a2 - 2 * B[i:i + 1000] @ A.T; o[i:i + 1000] = R[np.argpartition(D, k, 1)[:, :k]].mean(1)
    return o
posto = lambda v, rif: np.searchsorted(np.sort(rif), v) / len(rif)
def voti(P, N, quota=.07):
    """Alberi, simili e unione: soglia dai voti dati al passato lasciando fuori un anno alla volta."""
    X, F, R, y, _ = P; cv = np.zeros((len(R), 2)); f = lambda k, n: np.c_[alberi(X[k], F[k], R[k], n), simili(X[k], F[k], R[k], n)]
    for v in np.unique(y): k = y == v; cv[k] = f(~k, (X[k], F[k]))
    V = f(np.ones(len(R), bool), N); un = lambda a: (posto(a[:, 0], cv[:, 0]) + posto(a[:, 1], cv[:, 1])) / 2; U = un(V); q = np.quantile(cv, 1 - quota, 0); return (V[:, 0] > max(q[0], 0)), (V[:, 1] > max(q[1], 0)), U > np.quantile(un(cv), 1 - quota), np.c_[V, U]
NOMI = ("famiglie di forma", "regole a coppie", "alberi", "simili", "unione")
def passato(T, A): return [np.concatenate([t[c][t["yx"] < A] for t in T.values()]) for c in ("X", "F", "R", "y", "w")]
def impara(T, anni=ANNI, su="BTC"):
    """Per ogni anno: scelte dei cinque metodi sui tocchi di `su`, addestrati solo su operazioni già chiuse. Riga -1 = non operato."""
    t = T[su]; S = np.zeros((len(t["y"]), 5), bool); V = np.full((len(t["y"]), 3), np.nan); note = {}
    for A in anni:
        P = passato(T, A); i = np.nonzero(t["y"] == A)[0]; N = (t["X"][i], t["F"][i]); a, fa = famiglie(P, N); b, re = regole(P, N); c, d, u, v = voti(P, N); S[i] = np.c_[a, b, c, d, u]; V[i] = v; note[A] = dict(famiglie=len(fa), regole=re)
    return S, V, note
def conto(t, k, da=2021, a=2026, o="o", R=RU):
    """Una posizione alla volta fra i setup scelti (maschera k)."""
    i = np.nonzero(k & (t["y"] >= da) & (t["y"] <= a))[0]; f, lib = [], -1
    for j in i:
        if t["x"][j, 0] > lib: f.append(j); lib = t[o][j, 1]
    f = np.array(f, int); return f, s.conto(dict(r=t[o][f, 0], peg=t[o][f, 2], R=np.full(len(f), R), anno=t["y"][f]), da, a)
def forte(t): return (t["x"][:, 6] > 0) & (t["X"][:, 2] >= .03)
def voto(T, su="BTC", anni=ANNI, seme=0, senza=()):
    """Voto degli alberi fuori campione per i tocchi di `su`: per ogni anno addestrato su operazioni chiuse prima."""
    t = T[su]; v = np.full(len(t["y"]), np.nan); D = {a: x for a, x in T.items() if a not in senza}
    for A in anni: X, F, R, _, _ = passato(D, A); i = np.nonzero(t["y"] == A)[0]; v[i] = alberi(X, F, R, (t["X"][i], t["F"][i]), seme)
    return v
