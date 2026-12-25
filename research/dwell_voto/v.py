import itertools, sys
from pathlib import Path
import numpy as np
Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_copertura"), str(Q.parent / "dwell_strategia2")]; import m
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
MOD = ["lineare", "alberi"]; USC = {1: "obiettivo 2%", 3: "livello dopo"}; QUO = [.05, .10]; VAR = list(itertools.product(range(2), USC, range(2))); PASSO = {"BTC": 1000., "ETH": 100.}
nome = lambda v: f"{MOD[v[0]]} | {USC[v[1]]} | migliore {int(QUO[v[2]] * 100)}%"
NOMI = "corsa 24h,corsa 4h,corsa 1h,corsa 7g,VWAP mese,media 200,posizione range,ampiezza 24h,livello oltre,livello obiettivo,numero tondo,memoria,lato,fine settimana,ora sen,ora cos".split(",")

def tocchi(B, sym, seme=None):
    """Tutti i tocchi con caratteristiche ed esiti; solo dati fino alla chiusura del minuto prima (e-1)."""
    P = []
    for f in (1, 0):
        E = B.eventi(0, f, seme); P.append(np.c_[E["e"], E["s"], E["p"], E["S"], E["T"], np.full(len(E["e"]), f), *(B.esiti(E, 2, u)[:, :3] for u in USC)])
    a = np.concatenate(P); a = a[np.lexsort((-a[:, 5], a[:, 0]))]; k = a[:, 0] * 2 + (a[:, 1] > 0); a = a[np.sort(np.unique(k, return_index=True)[1])]; a = a[a[:, 0] > 10081]
    e, s = a[:, 0].astype(int), a[:, 1]; c = B.C[e - 1]; g = e // 1440; liv = a[:, 2] * (1 - s * .001); r = lambda n: -(c / B.C[e - 1 - n] - 1) * s
    H = np.lib.stride_tricks.sliding_window_view(B.H, 1440); L = np.lib.stride_tricks.sliding_window_view(B.L, 1440); amp = np.array([H[i - 1440].max() / L[i - 1440].min() - 1 for i in e]); w = np.maximum(B.wh[g] - B.wl[g], 1e-9); ps = PASSO[sym]
    pos = np.nan_to_num((c - B.wl[g]) / w, nan=.5); o = (e % 1440) / 1440 * 2 * np.pi; gg = (B.g0.weekday() + g) % 7
    X = np.c_[r(1440), r(240), r(60), r(10080), (c / B.vm[e - 1] - 1) * s, B.D.tr[g] * s, np.where(s < 0, pos, 1 - pos), amp, a[:, 3], a[:, 4], abs(liv / (np.round(liv / ps) * ps) - 1), a[:, 5], s, gg >= 5, np.sin(o), np.cos(o)]
    return dict(e=e, s=s, p=a[:, 2], X=X, y=B.anno[e], S=np.full(len(e), .015), esi={u: a[:, 6 + 3 * i:9 + 3 * i] for i, u in enumerate(USC)}, yx={u: B.anno[np.minimum(a[:, 7 + 3 * i].astype(int), B.n - 1)] for i, u in enumerate(USC)})

def voti(mo, X, y, Xp):
    lo, hi = np.percentile(X, [1, 99], axis=0); X, Xp = np.clip(X, lo, hi), np.clip(Xp, lo, hi); mu, sd = X.mean(0), X.std(0) + 1e-9
    f = Ridge(alpha=100.) if mo == 0 else HistGradientBoostingRegressor(max_iter=150, max_depth=2, learning_rate=.03, min_samples_leaf=100, early_stopping=False, random_state=0)
    return f.fit((X - mu) / sd, y).predict((Xp - mu) / sd)

def impara(T, mo, u, anni=range(2021, 2027)):
    """Voto e soglie per ogni tocco degli anni operati; per l'anno A solo operazioni chiuse prima di A. T: {moneta: tocchi}."""
    X, y, a, ax, r = (np.concatenate([f(t) for t in T.values()]) for f in (lambda t: t["X"], lambda t: t["y"], lambda t: t["y"], lambda t: t["yx"][u], lambda t: t["esi"][u][:, 0])); r = np.clip(r, -.03, .06); out = {}
    for A in anni:
        M = (ax < A) & (y >= 2018); cv = np.full(M.sum(), np.nan); aa = y[M]
        for b in np.unique(aa): z = aa == b; cv[z] = voti(mo, X[M][~z], r[M][~z], X[M][z])
        q = [max(0., np.quantile(cv, 1 - k)) for k in QUO]
        for sy, t in T.items(): i = np.nonzero(t["y"] == A)[0]; out.setdefault(sy, []).append((i, voti(mo, X[M], r[M], t["X"][i]), q))
    return out

def opera(T, imp, u, k):
    """Operazioni delle due monete, una posizione per moneta, in ordine di uscita."""
    O = []
    for j, (sy, t) in enumerate(T.items()):
        lib = -1
        for i, vo, q in imp[sy]:
            for n, x in zip(i, vo):
                if x > q[k] and t["e"][n] > lib: r = t["esi"][u][n]; lib = int(r[1]); O.append((lib, t["e"][n], j, t["s"][n], t["p"][n], r[0], r[2], x, t["y"][n]))
    return np.array(sorted(O), float).reshape(-1, 9)

def conto(O, moneta=None, rischio=.01, anni=6):
    """Conto unico composto: la posizione è 1% / (stop + costi) del capitale all'ultima uscita."""
    if moneta is not None: O = O[O[:, 2] == moneta]
    t = dict(r=O[:, 5], S=np.full(len(O), .015), peg=O[:, 6], anno=O[:, 8]); return m.conto(t, anni, rischio)
