"""Scaglioni e copertura · STATISTICA: CAGR a pari calo massimo, bootstrap appaiato a blocchi di 91 giorni, Holm su 22 prove."""
from __future__ import annotations

import sys

import numpy as np

from sc_dati import ROOT

sys.path.insert(0, str(ROOT / "research" / "esame_w32"))
from es_stat import G365, curve, dd, dd_righe, holm, rend, scala_dd  # noqa: E402,F401

B, BLOCCO, SEME, M_PROVE = 4000, 91, 20270102, 22


def pari_calo(A: np.ndarray, R: np.ndarray):
    """Righe = ricampionamenti. Il conto con il calo più profondo si riduce con una quota costante (≤ 1) fino al calo dell'altro.
    Ritorna (CAGR variante − CAGR riferimento, quota variante, quota riferimento)."""
    y = A.shape[1] / G365
    da, dr = dd_righe(curve(A)), dd_righe(curve(R))
    wa, wr = np.ones(len(A)), np.ones(len(A))
    k = da < dr
    if k.any():
        wa[k] = scala_dd(A[k], dr[k], 1.0, 16)
    if (~k).any():
        wr[~k] = scala_dd(R[~k], da[~k], 1.0, 16)
    wa[(da >= dr)], wr[(dr >= da)] = 1.0, 1.0
    c = lambda X, w: curve(w[:, None] * X)[:, -1] ** (1 / y) - 1  # noqa: E731
    return c(A, wa) - c(R, wr), wa, wr


def prova(a: np.ndarray, r: np.ndarray, lotto: int = 250, n: int = B) -> dict:
    a, r = np.asarray(a, float), np.asarray(r, float)
    T = len(a)
    rng = np.random.default_rng(SEME)
    d, wa, wr = pari_calo(a[None], r[None])
    k = -(-T // BLOCCO)
    out = []
    for j in range(0, n, lotto):
        ini = rng.integers(0, T, size=(min(lotto, n - j), k))
        pos = ((ini[:, :, None] + np.arange(BLOCCO)) % T).reshape(len(ini), -1)[:, :T]
        out.append(pari_calo(a[pos], r[pos])[0])
    x = np.concatenate(out)
    return dict(delta=float(d[0]), wa=float(wa[0]), wr=float(wr[0]), p=float((1 + (x <= 0).sum()) / (n + 1)),
                ic=(float(np.quantile(x, .025)), float(np.quantile(x, .975))))


def met(e: np.ndarray) -> dict:
    e = np.asarray(e, float)
    c, d = e[-1] ** (G365 / len(e)) - 1, dd(e)
    return dict(finale=60000 * e[-1], cagr=c, calo=d, rapporto=c / abs(d) if d < 0 else np.nan)
