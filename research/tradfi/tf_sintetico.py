"""TradFi · MERCATI SINTETICI (nessun dato reale) per i test e la prova della pipeline.

Sedute dal lunedì al venerdì 1995–2026. effetto=False: passeggiata casuale a code grasse senza deriva né memoria (nessuna
regola di tendenza può avere un vantaggio vero); volume indipendente dal prezzo. effetto=True: regimi di tendenza persistenti
(60–300 sedute) con deriva ±, così una regola di tendenza ha un vantaggio vero; volume più alto nei giorni nel verso del regime.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def mercato(seme: int, effetto: bool = False, inizio: str = "1995-01-02", fine: str = "2026-12-18", vol: float = 0.012,
            ohlc: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(seme)
    idx = pd.bdate_range(inizio, fine)
    n = len(idx)
    mu = np.zeros(n)
    if effetto:
        i = 0
        while i < n:
            L = int(rng.integers(60, 300))
            mu[i:i + L] = rng.choice([1, -1, 0], p=[0.45, 0.35, 0.20]) * vol * rng.uniform(0.15, 0.30)
            i += L
    eps = rng.standard_t(4, n) / np.sqrt(2.0) * vol
    lr = mu + eps
    c = 100 * np.exp(np.cumsum(lr))
    if ohlc:
        o = np.r_[c[0], c[:-1]] * np.exp(rng.normal(0, vol * 0.2, n))
        hi = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, vol * 0.5, n)))
        lo = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, vol * 0.5, n)))
    else:
        o = hi = lo = c
    v = rng.lognormal(10, 0.4, n)
    if effetto:
        v = v * np.where(np.sign(lr) == np.sign(mu), 1.3, 1.0)
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, volume=v), index=idx)


def dati(effetto: bool = False, seme0: int = 100, n_per_classe: dict | None = None) -> tuple[dict, dict]:
    """Stessa forma dei dati reali per tf_run.pipeline: {classe: {asset: (frame, dividendo)}}, {classe: serie di riferimento}."""
    n_per_classe = n_per_classe or {"indice": 5, "settore": 12, "energia": 3, "valuta": 6, "azione": 20}
    out, rif = {}, {}
    k = seme0
    for cl, n in n_per_classe.items():
        out[cl] = {}
        for j in range(n):
            out[cl][f"{cl}_{j}"] = (mercato(k, effetto, ohlc=(cl == "azione")), 0.0)
            k += 1
        rif[cl] = mercato(k, effetto)["close"]
        k += 1
    return out, rif
