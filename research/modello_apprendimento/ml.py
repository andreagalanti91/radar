"""modello_apprendimento · motori puri. R = rendimenti settimanali (righe = domeniche, colonne = strategie). I pesi della riga t usano solo R[:t+1] e valgono per la settimana t+1."""
import numpy as np
import pandas as pd

MINIMO = 52


def _z(R):
    s = np.full_like(R, np.nan)
    for t in range(MINIMO, len(R)): s[t] = R[t - MINIMO:t].std(0, ddof=1)
    s = np.where(s > 1e-4, s, np.nan); return np.clip(R / s, -5, 5), s


def _tetto(w, m=0.40):
    """Normalizza a 1 (0 se nessuna positiva) con massimo m per strategia; l'eccesso va alle altre positive, se non basta resta fermo."""
    w = np.where(np.isfinite(w), np.maximum(w, 0), 0.0); fermi = np.zeros(len(w), bool); out = np.zeros(len(w)); resto = 1.0
    for _ in range(len(w)):
        s = w[~fermi].sum()
        if s <= 0 or resto <= 1e-12: break
        x = np.where(fermi, 0, w * resto / s); alti = x > m + 1e-12
        if not alti.any(): out += x; break
        out[alti] = m; fermi |= alti; resto = 1 - out.sum()
    return out


def uguali(R): return np.where(np.arange(len(R))[:, None] >= MINIMO - 1, 1 / R.shape[1], 0.0) * np.ones_like(R)


def l1(R, k=1.0):
    z, _ = _z(R); T, N = R.shape; e = k * np.sqrt(8 * np.log(N) / 104) / 6; w = np.ones(N) / N; W = np.zeros((T, N))
    for t in range(MINIMO - 1, T):
        w = w * np.exp(e * np.nan_to_num(z[t])); w = 0.98 * w / w.sum() + 0.02 / N; W[t] = w
    return W


def l2(R, n=52):
    T, N = R.shape; W = np.zeros((T, N))
    for t in range(MINIMO - 1, T):
        x = R[max(0, t - n + 1):t + 1]; s = x.std(0, ddof=1); q = np.where(s > 1e-4, x.mean(0) / np.where(s > 0, s, 1), -9)
        for j in np.argsort(-q, kind="stable")[:3]: W[t, j] = 1 / 3 if q[j] > 0 else 0
    return W


def l3(R, nulle=52):
    T, N = R.shape; W = np.zeros((T, N))
    for t in range(MINIMO - 1, T):
        x = R[:t + 1]; s = x.std(0, ddof=1); s = np.where(s > 1e-4, s, np.nan); W[t] = _tetto((x / s).sum(0) / (t + 1 + nulle) / s)
    return W


def l4(R, ctx, pen=100.0):
    """ctx: (T, 2) = segno di BTC a 13 settimane e volatilità alta/bassa (±1), noti alla riga t."""
    z, s = _z(R); z0 = np.nan_to_num(z); T, N = R.shape; c = np.vstack([np.zeros(N), np.cumsum(z0, 0)]); W = np.zeros((T, N))
    m = np.stack([(c[np.arange(T) + 1] - c[np.maximum(np.arange(T) + 1 - n, 0)]) / n * np.sqrt(n) for n in (4, 13, 52)], -1)
    X = np.concatenate([m, m * ctx[:, None, :1], m * ctx[:, None, 1:]], -1); b = None
    for t in range(MINIMO - 1, T):
        if t >= 2 * MINIMO - 26 and (b is None or t % 4 == 0):
            A, y = X[MINIMO:t].reshape(-1, X.shape[2]), z0[MINIMO + 1:t + 1].reshape(-1); b = np.linalg.solve(A.T @ A + pen * np.eye(A.shape[1]), A.T @ y)
        v = R[max(0, t - 51):t + 1].std(0, ddof=1); v = np.where(v > 1e-4, v, np.nan); W[t] = _tetto((X[t] @ b if b is not None else np.ones(N)) / v)
    return W


def conto(R, W, costo=0.0015):
    """Rendimenti settimanali netti del conto: pesi della riga t-1 sulla riga t, ribilanciati ogni settimana."""
    P = np.vstack([np.zeros(R.shape[1]), W[:-1]]); lordo = (P * R).sum(1); prima = np.vstack([np.zeros(R.shape[1]), (P * (1 + R) / (1 + lordo)[:, None])[:-1]]); return lordo - np.abs(P - prima).sum(1) * costo


def num(r: pd.Series) -> dict:
    e = np.concatenate([[1], np.cumprod(1 + r.to_numpy())]); a = len(r) / 52.18; c = e[-1] ** (1 / a) - 1; d = (e / np.maximum.accumulate(e) - 1).min(); s = r.std()
    return dict(finale=round(1e4 * e[-1]), cagr=round(100 * c, 1), dd=round(100 * d, 1), sharpe=round(float(r.mean() / s * 52.18 ** .5), 2) if s > 0 else 0.0, mar=round(c / -d, 2) if d < 0 else 0.0)
