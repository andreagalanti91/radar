"""Archivio dei tocchi con tutte le fonti, memoria degli errori e modelli riaddestrati ogni trimestre (PREREG.md)."""
import ctypes, sys; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_posizioni"), str(Q.parent / "dwell_schemi"), "/tmp/claude-0/s/531790966300/scratchpad/pysk"]
import numpy as np, pandas as pd, h, pos as P; from h import s, q, m; r = P.r; K = Q / "cache"; MON = "BTC ETH BNB SOL XRP LTC".split(); GI = 1440
sys.path.insert(0, str(Q))                                                                              # esegui.py e gli altri file di questa cartella prima degli omonimi
s.Z = ctypes.CDLL(str(Q.parent / "dwell_revisione/cache/sc_a.so"))                                     # obiettivo 0,1% prima del livello dopo, come online
PZ, TZ = Q / "x", pd.Timestamp("2017-01-01")
giorno = lambda d: (pd.to_datetime(d) - TZ).dt.days.values
def serie(nome, col):
    """Dato giornaliero: v[g] = valore dell'ultimo giorno chiuso prima di g (giorni dal 2017), buchi fino a 5 giorni."""
    d = pd.read_csv(K / f"{nome}.csv"); v = np.full(3700, np.nan); g = giorno(d.date) + 1; k = (g >= 0) & (g < 3700); v[g[k]] = d[col].values[k]; return pd.Series(v).ffill(limit=5).values
def dvol():
    """DVOL ogni 12 ore: istante di chiusura (minuti Unix) e valore."""
    import requests; f = K / "dvol.npy"
    if not f.exists():
        o = {}
        for a in range(2021, 2027):
            for x, y in ((f"{a}-01-01", f"{a}-07-01"), (f"{a}-07-01", f"{a+1}-01-01")):
                j = requests.get("https://www.deribit.com/api/v2/public/get_volatility_index_data", params=dict(currency="BTC", start_timestamp=int(pd.Timestamp(x).value // 10**6), end_timestamp=int(pd.Timestamp(y).value // 10**6), resolution=43200), timeout=30).json(); o |= {k[0] // 60000 + 720: k[4] for k in j["result"]["data"]}
        np.save(f, np.array(sorted(o.items()), float))
    return np.load(f)
def ultimo(T, V, t): i = np.searchsorted(T, t, "right") - 1; return np.where(i >= 0, V[np.maximum(i, 0)], np.nan)
def esito(z, x, d, dopo, costo):
    """Operazione nel verso d dal prezzo del tocco: stop 1,5% oltre il livello, obiettivo 0,1% prima di `dopo` se fra 0,8% e 6%, altrimenti 2%. costo: extra all'ingresso."""
    l, p_ = x[:, 2], x[:, 3]; S = l * (1 - d * .015); D = np.where(dopo > 0, (dopo * (1 - d * .001) / p_ - 1) * d, 0); T = p_ * (1 + d * np.where((D >= .007) & (D <= .06), D, .02)); o = r.esiti(z, dict(e=x[:, 0].astype(int), d=d, p=p_), S, T).copy(); per = (p_ - S) * d / p_ + r.CO + costo; o[:, 0] -= costo; o[:, 2] -= costo; return o, per
def fonti(z, x, altre):
    """Dati di futures, umore e altre monete, noti prima del tocco. Verso della corsa = -d."""
    e, d = x[:, 0].astype(int), x[:, 1]; v = -d; A = e + z.t0 + P.T0; i = P.indice(z, e); ok = lambda n: np.where(i >= n, i, 0); g = lambda a, n=0: np.where(i >= n, a[np.maximum(i - n, 0)], np.nan); G = A // GI - TZ.value // 86_400_000_000_000
    dv = dvol(); d0, d1 = ultimo(dv[:, 0], dv[:, 1], A - 10), ultimo(dv[:, 0], dv[:, 1], A - 10 - GI); vo = np.nan_to_num(z.sg[e // GI], nan=.04) * np.sqrt(365) * 100
    fu, fg, mv, tk, tl = (serie(*a)[G] for a in (("eth_funding" if z.a == "ETH" else "funding", "funding"), ("fng", "fng"), ("mvrv", "mvrv"), ("metrics", "taker_buy_share"), ("metrics", "top_ls"))); f7 = pd.Series(serie("funding", "funding")).rolling(7).mean().values[G]
    def corsa(o, n):
        j = e + int((z.g0 - o.g0).total_seconds() // 60); k = (j > n + 1) & (j <= o.n); return np.where(k, o.C[np.where(k, j, n + 2) - 1] / o.C[np.where(k, j, n + 2) - 1 - n] - 1, np.nan) * v
    return np.c_[g(z.oi) / g(z.oi, 48) - 1, g(z.oi) / g(z.oi, 288) - 1, g(z.oi) / g(z.oi, 2016) - 1, (g(z.pr) - g(z.pm)) * v, g(z.pr) * v, (np.log(g(z.ls)) - g(z.lm)) * v, np.log(g(z.ls) / g(z.ls, 288)) * v, fu * v, f7 * v, (tk - .5) * v, np.log(tl), fg, (fg - 50) * v, mv, d0, d0 / d1 - 1, d0 / vo, *(corsa(o, n) for o in altre for n in (240, GI))]
NOMI = "oi 4h,oi 24h,oi 7g,premio scarto,premio,conti scarto,conti 24h,funding,funding 7g,taker futures,conti grandi,paura avidità,paura avidità verso,mvrv,dvol,dvol 24h,dvol su reale,BTC 4h,BTC 24h,ETH 4h,ETH 24h,errori 5 grado,errori 20 grado,errori 20 tutte,errore stesso livello".split(",")
def memoria(T):
    """Memoria degli errori: usa solo tocchi chiusi (uscita) prima del minuto del nuovo tocco."""
    tu = np.concatenate([t["fine"] for t in T.values()]); R = np.concatenate([t["R"] for t in T.values()]); o = np.argsort(tu, kind="stable"); tu, cs = tu[o], np.r_[0, np.cumsum(R[o])]
    for a, t in T.items():
        n = len(t["R"]); M = np.full((n, 4), np.nan); A = t["A"]; g = t["grado"]
        for c in range(3):
            k = np.nonzero(g == c)[0]; f = np.argsort(t["fine"][k], kind="stable"); fi, ri = t["fine"][k][f], np.r_[0, np.cumsum(t["R"][k][f])]; j = np.searchsorted(fi, A[k], "left")
            for q_, w in ((0, 5), (1, 20)): M[k, q_] = np.where(j >= w, (ri[j] - ri[np.maximum(j - w, 0)]) / w, np.nan)
        j = np.searchsorted(tu, A, "left"); M[:, 2] = np.where(j >= 20, (cs[j] - cs[np.maximum(j - 20, 0)]) / 20, np.nan); l = t["x"][:, 2]
        for i in range(n):
            k = np.arange(max(0, i - 400), i); k = k[(np.abs(l[k] / l[i] - 1) <= .003) & (t["fine"][k] < A[i])]
            if len(k): M[i, 3] = t["R"][k[-1]]
        t["M"] = M
    return T
def archivio(seme=None, monete=MON):
    Z = {a: P.carica(h.Mon(a)) for a in dict.fromkeys((*monete, "BTC", "ETH"))}; T = {}
    for a in monete:
        z = Z[a]; x = h.setup(z, seme); X, F = h.dati(z, x); d = x[:, 1]; o, per = esito(z, x, d, x[:, 4], 0.); c, pc = esito(z, x, -d, x[:, 5], .0005); e = x[:, 0].astype(int); t0 = z.t0 + P.T0; co = X[:, 2] >= .03
        T[a] = dict(x=x, X=X, F=F, E=fonti(z, x, (Z["BTC"], Z["ETH"])), o=o, per=per, R=np.clip(o[:, 0] / per, -1.5, 4), oc=c, perc=pc, Rc=np.clip(c[:, 0] / pc, -1.5, 4), A=e + t0, fine=o[:, 1].astype(int) + t0, finec=c[:, 1].astype(int) + t0, y=z.anno[e], w=z.sett[e // GI], grado=np.where(co & (x[:, 6] > 0), 2, np.where(co, 1, 0)))
    return memoria(T)
TRIM = [int(pd.Timestamp(f"{a}-{b:02d}-01").value // 60_000_000_000) for a in range(2019, 2027) for b in (1, 4, 7, 10)]; TRIM.append(int(pd.Timestamp("2027-01-01").value // 60_000_000_000))
def matrice(t, tutto): return np.c_[t["X"], t["F"], t["E"], t["M"]] if tutto else np.c_[t["X"], t["F"]]
def fetta(T, i, tutto, verso, semi=8):
    """Previsioni del trimestre i, addestrate sui tocchi chiusi prima del suo inizio."""
    import lightgbm as lgb; a, b = TRIM[i], TRIM[i + 1]; fin, R = ("fine", "R") if verso > 0 else ("finec", "Rc"); X = np.concatenate([matrice(t, tutto)[t[fin] < a] for t in T.values()]); Y = np.concatenate([t[R][t[fin] < a] for t in T.values()]); N = {m_: np.nonzero((t["A"] >= a) & (t["A"] < b))[0] for m_, t in T.items()}; o = {m_: np.zeros(len(k)) for m_, k in N.items()}
    for se in range(semi):
        g = lgb.train(dict(objective="l2", learning_rate=.03, num_leaves=8, min_data_in_leaf=200, feature_fraction=.5, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, verbose=-1, seed=se, num_threads=1), lgb.Dataset(X, Y), 200)
        for m_, k in N.items():
            if len(k): o[m_] += g.predict(matrice(T[m_], tutto)[k], num_threads=1) / semi
    return {m_: (N[m_], o[m_]) for m_ in T}
def correggi(T, V, verso=1):
    """Previsione corretta con gli errori: ogni trimestre retta esito = a + b x previsione sui tocchi già chiusi e già previsti, più lo scarto della moneta attenuato con 200 casi."""
    fin, R = ("fine", "R") if verso > 0 else ("finec", "Rc"); O = {a: np.full(len(v), np.nan) for a, v in V.items()}
    for a, b in zip(TRIM[4:-1], TRIM[5:]):
        k = {m_: np.isfinite(V[m_]) & (T[m_][fin] < a) for m_ in T}; v, y = (np.concatenate([c[m_][k[m_]] for m_ in T]) for c in (V, {m_: T[m_][R] for m_ in T})); B, A = np.polyfit(v, y, 1); B = max(B, 0); A = y.mean() - B * v.mean()
        for m_ in T: sc = (T[m_][R][k[m_]] - A - B * V[m_][k[m_]]).sum() / (k[m_].sum() + 200); n = (T[m_]["A"] >= a) & (T[m_]["A"] < b); O[m_][n] = A + B * V[m_][n] + sc
    return O
def adattiva(t, anni=3, n0=50):
    """Media degli ultimi 3 anni di tocchi chiusi per grado e verso, attenuata con n0 casi a zero."""
    v = np.zeros(len(t["R"])); c = t["grado"] * 2 + (t["x"][:, 1] > 0)
    for j in np.unique(c):
        k = np.nonzero(c == j)[0]; f = np.argsort(t["fine"][k], kind="stable"); fi, cs = t["fine"][k][f], np.r_[0, np.cumsum(t["R"][k][f])]; b = np.searchsorted(fi, t["A"][k], "left"); a = np.searchsorted(fi, t["A"][k] - int(anni * 365.25 * GI), "left"); v[k] = (cs[b] - cs[a]) / (b - a + n0)
    return v
def opera(t, k, verso=None):
    """Una posizione alla volta fra i tocchi k. verso: -1 dove si segue la corsa invece di respingerla."""
    i = np.nonzero(k)[0]; c = np.zeros(len(k), bool) if verso is None else verso < 0; o = np.where(c[:, None], t["oc"], t["o"]); per = np.where(c, t["perc"], t["per"]); f, lib = [], -1
    for j in i:
        if t["x"][j, 0] > lib: f.append(j); lib = o[j, 1]
    f = np.array(f, int); return dict(i=f, r=o[f, 0], peg=o[f, 2], per=per[f], R=o[f, 0] / per[f], y=t["y"][f], w=t["w"][f], d=t["x"][f, 1] * np.where(c[f], -1, 1), mot=o[f, 3].astype(int), u=o[f, 1].astype(int))
