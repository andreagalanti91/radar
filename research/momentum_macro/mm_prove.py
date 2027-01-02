"""momentum_macro · M1–M11: pendenza del rendimento futuro in eccesso sul punteggio, p da spostamento circolare. → p_mercati.csv"""
from __future__ import annotations

import numpy as np
import pandas as pd

import mm_dati as M

MIN_SP = 12
INIZIO = dict(SPX="1986-01-31", ORO="1986-01-31", BTC="2014-01-31")


def _b(X: np.ndarray, y: np.ndarray, z: np.ndarray | None) -> np.ndarray:
    """Coefficiente di ogni riga di X in y = a + b·x + c·z (Frisch–Waugh)."""
    Z = np.ones((len(y), 1)) if z is None else np.c_[np.ones(len(y)), z]
    Q, _ = np.linalg.qr(Z)
    Xr = X - (X @ Q) @ Q.T
    return (Xr @ y) / (Xr * Xr).sum(axis=1)


def prova(x, y, z=None) -> dict:
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = None if z is None else np.asarray(z, float)
    n = len(y)
    sp = np.arange(MIN_SP, n - MIN_SP + 1)
    b = float(_b(x[None, :], y, z)[0])
    B = _b(np.array([np.roll(x, k) for k in sp]), y, z)
    return dict(b=b, n=n, n_sp=len(sp), p=float((1 + (B >= b - 1e-12).sum()) / (1 + len(sp))))


def serie() -> dict:
    """{mercato: (prezzi, medie mensili o None)}"""
    m, f = M.oro()
    return dict(SPX=(M.spx(), None), ORO=(f, m), BTC=(M.btc(), None))


def campione(s: pd.Series, mk: str, h: int, sr: dict, c: pd.Series, trend: bool = False) -> pd.DataFrame:
    p, medie = sr[mk]
    t = s.index[s.index >= INIZIO[mk]]
    d = pd.DataFrame(dict(x=s.reindex(t), y=M.futuro(p, c, t, h, medie)))
    if trend:
        d["z"] = M.sopra_media(p, t)
    return d.dropna()


def fra(d: pd.DataFrame) -> tuple[float, float]:
    """Pendenza nelle due metà."""
    k = len(d) // 2
    f = lambda q: float(_b(q["x"].to_numpy()[None, :], q["y"].to_numpy(), q["z"].to_numpy() if "z" in q else None)[0])  # noqa: E731
    return f(d.iloc[:k]), f(d.iloc[k:])


ELENCO = [(f"M{i + 1}", mk, h, False) for i, (mk, h) in enumerate((a, b) for a in ("SPX", "ORO", "BTC") for b in (3, 6, 12))] + \
         [("M10", "SPX", 6, True), ("M11", "BTC", 6, True)]


def main() -> None:
    r = M.leggi()
    S = M.tabella(r)
    S.to_csv(M.HERE / "voci_segni.csv")
    s = M.punteggio(S); s.to_csv(M.HERE / "punteggio.csv", header=["punteggio"])
    sr, c = serie(), M.cassa()
    o = []
    for n, mk, h, tr in ELENCO:
        d = campione(s, mk, h, sr, c, tr)
        a, b = fra(d)
        q = dict(prova=n, mercato=mk, mesi=h, tendenza=tr, dal=d.index[0].date(), al=d.index[-1].date(), **prova(d["x"], d["y"], d["z"] if tr else None),
                 corr=d["x"].corr(d["y"]), meta1=a, meta2=b)
        for v in M.VOCI:                                     # descrittivo: senza una voce alla volta
            e = campione(M.punteggio(S, (v,)), mk, h, sr, c, tr)
            q[f"senza_{v}"] = float(_b(e["x"].to_numpy()[None, :], e["y"].to_numpy(), e["z"].to_numpy() if tr else None)[0])
        o.append(q)
    pd.DataFrame(o).to_csv(M.HERE / "p_mercati.csv", index=False, float_format="%.5f")


if __name__ == "__main__":
    main()
