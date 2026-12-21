"""uscite_ideali · MERCATI SINTETICI per test, potenza e prova della pipeline (nessun dato reale).

Prezzo giornaliero a regimi (tendenza su, giù, laterale; durata 60–400 giorni) con rumore a code grasse; candele OHLC dal
percorso; pf14z = segnale rumoroso della tendenza recente (così W3.2 apre operazioni nei due versi); funding legato al
rendimento a 20 giorni; DVOL sintetico legato alla volatilità realizzata a 30 giorni.
effetto=True aggiunge una struttura che una buona uscita può sfruttare: dopo un rialzo (ribasso) di oltre il 45% in 60 giorni la
tendenza si inverte per 20–40 giorni (eccesso che rientra). Con effetto=False il prezzo non ha memoria degli eccessi.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def mercato(seme: int, inizio: str = "2016-06-01", fine: str = "2026-11-24", effetto: bool = False, p0: float = 100.0) -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(seme)
    idx = pd.date_range(inizio, fine, freq="D")
    n = len(idx)
    mu = np.zeros(n)
    sig = np.zeros(n)
    i = 0
    while i < n:
        L = int(rng.integers(60, 400))
        k = rng.choice(3, p=[0.42, 0.33, 0.25])
        m = (0.0035, -0.0030, 0.0)[k] * rng.uniform(0.6, 1.6)
        mu[i:i + L] = m
        sig[i:i + L] = rng.uniform(0.022, 0.048)
        i += L
    eps = rng.standard_t(4, n) / np.sqrt(2.0)
    lp = np.empty(n)
    lp[0] = np.log(p0)
    inv_fino, inv_mu = -1, 0.0
    for t in range(1, n):
        m = mu[t]
        if effetto:
            if t <= inv_fino:
                m = inv_mu
            elif t > 60:
                r60 = lp[t - 1] - lp[t - 61]
                if abs(r60) > np.log(1.45):
                    inv_fino = t + int(rng.integers(20, 40))
                    inv_mu = -np.sign(r60) * 0.006
                    m = inv_mu
        lp[t] = lp[t - 1] + m + sig[t] * eps[t]
    c = np.exp(lp)
    o = np.r_[c[0], c[:-1]] * np.exp(rng.normal(0, 0.002, n))
    hi = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, 1, n)) * sig * 0.6)
    lo = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 1, n)) * sig * 0.6)
    r14 = pd.Series(lp).diff(14)
    s14 = pd.Series(sig) * np.sqrt(14)
    ar = np.zeros(n)
    for t in range(1, n):
        ar[t] = 0.93 * ar[t - 1] + rng.normal(0, 0.35)
    pf = (0.8 * (r14 / s14).clip(-3, 3) + ar).to_numpy()
    r20 = pd.Series(lp).diff(20).fillna(0).to_numpy()
    fu = 0.0001 + 0.0006 * np.tanh(4 * r20) + rng.normal(0, 0.00015, n)
    f = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, pf14z=pf, funding=fu), index=idx)
    rv = pd.Series(np.diff(lp, prepend=lp[0])).rolling(30, min_periods=5).std().bfill().to_numpy() * np.sqrt(365) * 100
    dv = np.clip(rv * rng.uniform(0.95, 1.15) + rng.normal(0, 3, n), 20, 200)
    dv[: int(n * 0.45)] = np.nan                       # come il DVOL reale: storia solo dalla seconda metà
    return f, dv


def universo(n_alt: int = 20, seme: int = 1, effetto: bool = False) -> dict:
    """Tre «principali» sintetici (come BTC18, BTC21, ETH21) e n_alt alt sintetiche con inizi diversi (2020–2024)."""
    rng = np.random.default_rng(seme)
    out = {}
    fb, dvb = mercato(seme * 1000 + 1, effetto=effetto)
    fe, dve = mercato(seme * 1000 + 2, effetto=effetto)
    out["BTC18"] = (fb, "2018-01-01", dvb)
    out["BTC21"] = (fb[fb.index >= "2019-09-01"], "2021-01-01", dvb[-len(fb[fb.index >= "2019-09-01"]):])
    out["ETH21"] = (fe[fe.index >= "2019-09-01"], "2021-01-11", dve[-len(fe[fe.index >= "2019-09-01"]):])
    for k in range(n_alt):
        f, _ = mercato(seme * 1000 + 10 + k, inizio="2019-09-01", effetto=effetto, p0=float(rng.uniform(0.5, 50)))
        st = str((pd.Timestamp("2020-06-01") + pd.Timedelta(days=int(rng.integers(0, 4 * 365)))).date())
        out[f"ALT:S{k:03d}"] = (f, st, None)
    return out
