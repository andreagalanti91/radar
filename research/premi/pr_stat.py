"""premi · STATISTICA (funzioni pure): alfa settimanale con errore standard a blocchi, Holm, vantaggio minimo rilevabile, metriche."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

ANNO = 365.25 / 7        # settimane per anno


def t_sf(t: float, df: float) -> float:
    """P(T > t) per la t di Student (integrazione numerica; scipy non è installato)."""
    if t < 0:
        return 1.0 - t_sf(-t, df)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    # sostituzione x = t + u/(1−u), u in (0,1)
    u = (np.arange(20000) + 0.5) / 20000
    x = t + u / (1 - u)
    y = c * (1 + x * x / df) ** (-(df + 1) / 2) / (1 - u) ** 2
    return float(y.mean())


def t_ppf(p: float, df: float) -> float:
    """Quantile p (> 0,5) della t di Student per bisezione."""
    a, b = 0.0, 60.0
    for _ in range(60):
        m = (a + b) / 2
        a, b = (m, b) if t_sf(m, df) > 1 - p else (a, m)
    return (a + b) / 2


def pesi_blocchi(n: int, L: float, B: int, rng) -> np.ndarray:
    """Bootstrap stazionario (Politis–Romano, circolare): matrice B × n dei conteggi di ogni osservazione."""
    out = np.zeros((B, n), np.float64)
    i = rng.integers(0, n, B)
    for _ in range(n):
        out[np.arange(B), i] += 1
        nuovo = rng.random(B) < 1 / L
        i = np.where(nuovo, rng.integers(0, n, B), (i + 1) % n)
    return out


def ols_pesato(W: np.ndarray, X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Coefficienti OLS per ogni riga di pesi W (B × n)."""
    XX = np.einsum("bn,ni,nj->bij", W, X, X, optimize=True)
    Xy = np.einsum("bn,ni,n->bi", W, X, y, optimize=True)
    return np.linalg.solve(XX + 1e-14 * np.eye(X.shape[1]), Xy[..., None])[..., 0]


def nw_se(X: np.ndarray, e: np.ndarray, lag: int) -> np.ndarray:
    u = X * e[:, None]
    S = u.T @ u
    for k in range(1, lag + 1):
        g = u[k:].T @ u[:-k]
        S += (1 - k / (lag + 1)) * (g + g.T)
    A = np.linalg.inv(X.T @ X)
    n, k = X.shape
    return np.sqrt(np.diag(A @ S @ A) * n / (n - k))


def alfa(y: pd.Series, F: pd.DataFrame | None, L: float, B: int = 4000, seme: int = 20261221) -> dict:
    """Intercetta di y su F (o media se F è None), in punti percentuali l'anno, con ES = max(blocchi, Newey–West), t e p a una coda
    (t di Student con n/L − k gradi di libertà, prudente: conta i blocchi e non le settimane)."""
    y = y.dropna()
    X = np.ones((len(y), 1)) if F is None else np.column_stack([np.ones(len(y)), F.reindex(y.index).to_numpy(float)])
    ok = np.isfinite(X).all(1)
    X, v = X[ok], y.to_numpy(float)[ok]
    n, k = X.shape
    b = np.linalg.lstsq(X, v, rcond=None)[0]
    rng = np.random.default_rng(seme)
    bb = ols_pesato(pesi_blocchi(n, L, B, rng), X, v)
    es_b = float(bb[:, 0].std(ddof=1)) * math.sqrt(n / (n - k))
    es_n = float(nw_se(X, v - X @ b, int(round(L)))[0])
    es = max(es_b, es_n)
    df = max(n / L - k, 3.0)
    t = float(b[0] / es) if es > 0 else 0.0
    q = t_ppf(0.95, df)
    return dict(n=n, alfa=100 * ANNO * b[0], es=100 * ANNO * es, es_blocchi=100 * ANNO * es_b, es_nw=100 * ANNO * es_n, t=t, df=df,
                p=t_sf(t, df), lo90=100 * ANNO * (b[0] - q * es), hi90=100 * ANNO * (b[0] + q * es), beta=[float(x) for x in b[1:]])


def mde(es: float, df: float, a: float, potenza: float = 0.80) -> float:
    """Vantaggio minimo rilevabile (stessa unità di es) a una coda con livello a."""
    return (t_ppf(1 - a, df) + t_ppf(potenza, df)) * es


def holm(ps: dict[str, float], a: float = 0.05) -> tuple[dict[str, float], dict[str, bool]]:
    """p corretti (Holm, monotoni) ed esito."""
    m, corr, mx = len(ps), {}, 0.0
    for i, k in enumerate(sorted(ps, key=ps.get)):
        mx = max(mx, min(1.0, ps[k] * (m - i)))
        corr[k] = mx
    return corr, {k: v <= a for k, v in corr.items()}


def metriche(eq: pd.Series) -> dict:
    e = eq.dropna()
    a = (e.index[-1] - e.index[0]).days / 365.25
    r = float(e.iloc[-1] / e.iloc[0])
    dd = float((e / e.cummax() - 1).min())
    g = e.pct_change().dropna()
    c = r ** (1 / a) - 1
    return dict(finale=round(10000 * r), rend=round(100 * (r - 1), 1), cagr=round(100 * c, 2), dd=round(100 * dd, 2),
                vol=round(100 * float(g.std() * math.sqrt(365.25)), 1), mar=round((r - 1) / abs(dd), 2) if dd < 0 else np.nan)


def per_anno(eq: pd.Series) -> dict:
    e = eq.dropna()
    fin = e.groupby(e.index.year).last()
    prec = pd.Series([e.iloc[0], *fin.iloc[:-1]], fin.index)
    return {str(k): round(100 * float(v), 2) for k, v in (fin / prec - 1).items()}


def senza_mesi_migliori(y: pd.Series, k: int = 3) -> pd.Series:
    """Toglie i k mesi solari con la somma più alta."""
    m = y.groupby(y.index.to_period("M")).sum().nlargest(k).index
    return y[~y.index.to_period("M").isin(m)]
