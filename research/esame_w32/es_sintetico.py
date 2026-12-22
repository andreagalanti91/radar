"""esame_w32 · MERCATI SINTETICI (nessun dato reale) per falsi positivi, potenza e prova della pipeline.

Prezzo giornaliero con code grasse (t a 4 gradi) e volatilità a regimi, vol. annua circa 55% (BTC) e 75% (ETH, alt), fattore di
mercato comune fra le monete. `trend` = forza delle tendenze persistenti (0 = passeggiata casuale con la sola deriva media: nessuna
regola può avere tempismo). `info` = quanto il flusso conosce la tendenza vera delle settimane successive (0 = nulla). Il flusso è
comunque legato al rendimento passato a 14 giorni (correlazione circa 0,3 come sui dati reali) più un disturbo con memoria."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _regimi(n: int, rng, trend: float) -> np.ndarray:
    mu, i = np.zeros(n), 0
    while i < n:
        L = int(rng.integers(50, 260))
        mu[i:i + L] = trend * rng.choice([1.0, -1.0, 0.0], p=[0.42, 0.33, 0.25]) * rng.uniform(0.6, 1.6) * 0.0035
        i += L
    return mu


def comune(n: int, rng, trend: float) -> dict:
    vol, i = np.zeros(n), 0
    while i < n:
        L = int(rng.integers(40, 200))
        vol[i:i + L] = rng.uniform(0.6, 1.4)
        i += L
    return dict(mu=_regimi(n, rng, trend), eps=rng.standard_t(4, n) / np.sqrt(2.0), vol=vol)


def mercato(rng, idx: pd.DatetimeIndex, com: dict, trend: float, info: float, vol_ann: float = 0.55, corr: float = 0.7,
            deriva: float = 0.25, p0: float = 100.0, legame: float = 0.35) -> pd.DataFrame:
    n = len(idx)
    sig = vol_ann / np.sqrt(365) * com["vol"]
    mu = corr * com["mu"] + (1 - corr) * _regimi(n, rng, trend)
    eps = np.sqrt(corr) * com["eps"] + np.sqrt(1 - corr) * rng.standard_t(4, n) / np.sqrt(2.0)
    lp = np.log(p0) + np.cumsum(mu + deriva / 365 + sig * eps)
    c = np.exp(lp)
    o = np.r_[p0, c[:-1]]
    hi = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, 1, n)) * sig * 0.6)
    lo = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 1, n)) * sig * 0.6)
    r14 = pd.Series(lp).diff(14).fillna(0).to_numpy()
    ar, e = np.zeros(n), rng.normal(0, 1, n)
    for t in range(1, n):
        ar[t] = 0.93 * ar[t - 1] + 0.3676 * e[t]
    pas = np.clip(r14 / (sig * np.sqrt(14)), -3, 3) / 1.2
    fut = pd.Series(mu).rolling(28).mean().shift(-28).fillna(0).to_numpy()
    fut = fut / (fut.std() + 1e-12)
    pf = legame * pas + info * fut + np.sqrt(max(1 - legame ** 2, 0.05)) * ar
    r20 = pd.Series(lp).diff(20).fillna(0).to_numpy()
    fu = 0.0001 + 0.0009 * np.tanh(3 * r20) + rng.normal(0, 0.00015, n)
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, pf14z=pf, funding=fu), index=idx)


def universo(seme: int, n_alt: int = 0, trend: float = 0.0, info: float = 0.0, fine: str = "2026-11-24") -> dict:
    """{'BTC18','BTC21','ETH21': frame, 'ALT': {nome: (frame, inizio)}}"""
    rng = np.random.default_rng([seme, 77])
    idx = pd.date_range("2016-01-01", fine, freq="D")
    com = comune(len(idx), rng, trend)
    b = mercato(rng, idx, com, trend, info, 0.55, 0.9)
    e = mercato(rng, idx, com, trend, info, 0.75, 0.75)
    out = dict(BTC18=b, BTC21=b[b.index >= "2019-09-01"], ETH21=e[e.index >= "2019-09-01"], ALT={})
    for k in range(n_alt):
        f = mercato(rng, idx, com, trend, info, rng.uniform(0.7, 1.1), 0.65, p0=float(rng.uniform(0.5, 50)))
        st = str((pd.Timestamp("2020-06-01") + pd.Timedelta(days=int(rng.integers(0, 1500)))).date())
        out["ALT"][f"S{k:03d}"] = (f[f.index >= "2019-09-01"], st)
    return out


def minuti_finti(f: pd.DataFrame, rng, barre: int = 24) -> dict:
    """Candele dentro la giornata coerenti con l'OHLC giornaliero (percorso apertura → estremo → estremo → chiusura)."""
    f = f[f.index >= "2020-01-01"]
    n = len(f)
    O, H, L, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    su = rng.random(n) < 0.5
    a, b = np.where(su, H, L), np.where(su, L, H)
    t = barre // 3
    seg = np.concatenate([np.linspace(O, a, t, endpoint=False), np.linspace(a, b, t, endpoint=False), np.linspace(b, C, barre - 2 * t + 1)]).T
    o, c = seg[:, :-1].ravel(), seg[:, 1:].ravel()
    g = np.repeat(np.array([(d - pd.Timestamp(0)).days for d in f.index], dtype=np.int64), barre)
    ms = g * 86_400_000 + np.tile(np.arange(barre) * (86_400_000 // barre), n)
    k = np.ones(len(o), bool)                                  # come i dati veri: qualche buco e un giorno che manca del tutto
    for a in rng.integers(0, len(o) - barre, 8):
        k[a:a + barre // 6] = False
    k[(n // 2) * barre:(n // 2 + 1) * barre] = False
    return {q: v[k] for q, v in dict(t=ms, g=g, o=o, h=np.maximum(o, c), l=np.minimum(o, c), c=c).items()}
