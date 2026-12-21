"""TradFi strategie · EQUITY SEMPLIFICATA, PLACEBO E «SENZA I 3 MIGLIORI» (PREREG.md §8). Funzioni pure.

Bootstrap a blocchi, Holm e paniere si riusano da research/tradfi/tf_stat.py (importato, non modificato).

Equity semplificata (uguale per variante e placebo, come tf_stat.placebo): pesi tenuti ricostruiti dalle decisioni (esecuzione
alla quotazione successiva, nessuna deriva dei pesi), rendimento giornaliero in eccesso sulla liquidità
  g_t = 1 + Σ_j H_jt·(r_jt + y_jt) − Σ_j fin_j·max(H_jt, 0)·rf_t − Σ_j c_j·|H_jt − H_j,t−1|,
con r = rendimento della chiusura, y = dividendo/carry per giorni di calendario, c = commissione + slittamento per lato.
Statistica = CAGR/|DD| del percorso (paniere = media dei percorsi per asset, capitali separati).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import tf_stat as TS

B_BOOT, BLOCCO, B_PLAC, SEME = TS.B_BOOT, TS.BLOCCO, TS.B_PLAC, TS.SEME


# ================================================================================================ pesi tenuti
class Piano:
    """Una simulazione: chiusure (calendario × asset), pesi obiettivo, strumenti, rendimenti annui, campione."""

    def __init__(self, C: pd.DataFrame, target: pd.DataFrame | None, strumenti: dict, rend: pd.DataFrame | None,
                 rf_idx: pd.Series, start: str, end: str, iniziale: dict | None = None, ribilancia: bool = False,
                 componenti: dict | None = None):
        self.C = C[C.index <= pd.Timestamp(end)]
        self.target, self.strumenti, self.rend = target, strumenti, rend
        self.start, self.end, self.iniziale, self.ribilancia = start, end, iniziale, ribilancia
        self.componenti = componenti or {}
        idx = self.C.index
        self.t0 = int(idx.searchsorted(pd.Timestamp(start)))
        self.idx = idx[self.t0:]
        Cs = self.C.ffill()
        R = (Cs / Cs.shift(1) - 1).fillna(0.0).to_numpy(float, copy=True)[self.t0:]
        R[0] = 0.0
        gcal = np.r_[0, np.diff(idx.values.astype("datetime64[D]").astype(np.int64))].astype(float)[self.t0:]
        Y = np.zeros_like(R) if rend is None else \
            rend.reindex(columns=self.C.columns).reindex(idx, method="ffill").fillna(0.0).to_numpy(float)[self.t0:]
        self.R = R + Y * gcal[:, None] / 365.0
        rfi = rf_idx.reindex(rf_idx.index.union(idx)).ffill().reindex(idx).to_numpy(float)
        self.rf = np.r_[0.0, rfi[1:] / rfi[:-1] - 1][self.t0:].copy()
        self.rf[0] = 0.0
        cols = list(self.C.columns)
        self.fin = np.array([strumenti[c].finanziato for c in cols], float)
        self.cost = np.array([strumenti[c].fee + strumenti[c].slip for c in cols], float)
        self.Q = self.C.notna().to_numpy()[self.t0:]
        self.anni = max((self.idx[-1] - self.idx[0]).days / 365.25, 1e-9)

    def esecuzioni(self, target: pd.DataFrame | None) -> list:
        """Per colonna: righe (relative al campione) di esecuzione e pesi, dalle decisioni dal primo giorno del campione."""
        cols = list(self.C.columns)
        n = len(self.idx)
        out = [([], []) for _ in cols]
        if self.iniziale:
            for c, w in self.iniziale.items():
                j = cols.index(c)
                q = np.nonzero(self.Q[:, j])[0]
                if len(q):
                    out[j][0].append(int(q[0]))
                    out[j][1].append(float(w))
        if target is None or not len(target):
            return out
        t = target[(target.index >= self.idx[0]) & (target.index <= self.idx[-1])]
        rows = self.idx.get_indexer(t.index)
        for c in t.columns:
            if c not in cols:
                continue
            j = cols.index(c)
            v = t[c].to_numpy(float)
            q = np.nonzero(self.Q[:, j])[0]
            for r, w in zip(rows, v):
                if w != w:
                    continue
                k = np.searchsorted(q, r, side="right")
                if k < len(q):
                    out[j][0].append(int(q[k]))
                    out[j][1].append(float(w))
        return out

    def pesi(self, target: pd.DataFrame | None = None) -> np.ndarray:
        """H[t, j] = peso tenuto sul rendimento della riga t (eseguito a una riga precedente)."""
        target = self.target if target is None else target
        n, k = len(self.idx), self.C.shape[1]
        H = np.zeros((n, k))
        for j, (rr, ww) in enumerate(self.esecuzioni(target)):
            if not rr:
                continue
            o = np.argsort(rr, kind="stable")
            rr, ww = np.asarray(rr)[o], np.asarray(ww)[o]
            col = np.zeros(n)
            for r, w in zip(rr, ww):
                if r + 1 < n:
                    col[r + 1:] = w
            H[:, j] = col
        return H

    def percorso(self, H: np.ndarray, costi: bool = True) -> np.ndarray:
        dH = np.abs(np.diff(np.vstack([np.zeros((1, H.shape[1])), H]), axis=0))
        g = 1 + (H * self.R).sum(1) - (self.fin * np.maximum(H, 0)).sum(1) * self.rf - (dH * self.cost).sum(1) * bool(costi)
        return np.cumprod(g)


def s_percorsi(piani: list, percorsi: list) -> float:
    """CAGR/|DD| del paniere (media dei percorsi per piano sul calendario unione, ultimo valore) o del solo percorso."""
    if len(piani) == 1:
        return TS._cd_arr(np.r_[1.0, percorsi[0]], piani[0].anni)
    uni = piani[0].idx
    for p in piani[1:]:
        uni = uni.union(p.idx)
    M = np.full((len(uni), len(piani)), np.nan)
    for j, (p, x) in enumerate(zip(piani, percorsi)):
        M[uni.get_indexer(p.idx), j] = x
    M = pd.DataFrame(M).ffill().fillna(1.0).to_numpy()
    anni = (uni[-1] - uni[0]).days / 365.25
    return TS._cd_arr(np.r_[1.0, M.mean(1)], anni)


# ================================================================================================ placebo
def _episodi_col(h: np.ndarray) -> list:
    s = np.sign(h)
    out, k, n = [], 0, len(h)
    while k < n:
        if s[k] != 0:
            a = k
            while k + 1 < n and s[k + 1] == s[a]:
                k += 1
            out.append((a, h[a:k + 1].copy()))
        k += 1
    return out


def _rimescola_col(h: np.ndarray, rng) -> np.ndarray:
    """Stessi episodi (profilo dei pesi), ordine e intervalli casuali (composizioni uniformi) nel campione."""
    ep = _episodi_col(h)
    n = len(h)
    if not ep:
        return h.copy()
    K = len(ep)
    lib = n - sum(len(p) for _, p in ep)
    out = np.zeros(n)
    tagli = np.sort(rng.choice(lib + K, K, replace=False)) - np.arange(K)
    gaps = np.diff(np.r_[0, tagli])
    pos = 0
    for g, j in zip(gaps, rng.permutation(K)):
        pos += g
        p = ep[j][1]
        out[pos:pos + len(p)] = p
        pos += len(p)
    return out


def _mese_col(h: np.ndarray, mesi: np.ndarray, rng) -> np.ndarray:
    """Ogni episodio spostato a un inizio casuale dentro lo stesso mese di calendario (stessa durata e profilo)."""
    out = np.zeros(len(h))
    n = len(h)
    for a, p in _episodi_col(h):
        righe = np.nonzero(mesi == mesi[a])[0]
        s = int(rng.choice(righe))
        e = min(n, s + len(p))
        out[s:e] = p[:e - s]
    return out


def placebo(tipo: str, piani: list, B: int = B_PLAC, seme: int = SEME, extra: dict | None = None) -> dict:
    """Base casuale nello stesso periodo (PREREG §8 K5). p = (1 + #{placebo ≥ variante}) / (B + 1)."""
    rng = np.random.default_rng(seme)
    Hs = [p.pesi() for p in piani]
    # ADDENDUM 2 (21/12/2026): il placebo «mensile» rimescola i pesi ogni mese e ruota ~3 volte più della variante: con i costi
    # il confronto misurava la rotazione. Per questo tipo variante e placebo si confrontano entrambi al lordo dei costi.
    costi = tipo != "mensile"
    vera = s_percorsi(piani, [p.percorso(H, costi) for p, H in zip(piani, Hs)])
    sims = np.empty(B)
    if tipo == "mensile":
        prep = []
        for p in piani:
            t = p.target[(p.target.index >= p.idx[0]) & (p.target.index <= p.idx[-1])]
            prep.append(t)
    if tipo == "shift":
        comp = [p.componenti for p in piani]
    if tipo == "mese":
        mesi = [p.idx.year.to_numpy() * 12 + p.idx.month.to_numpy() for p in piani]
    for b in range(B):
        perc = []
        if tipo == "shift":
            n = len(piani[0].idx)
            off = int(rng.integers(252, max(253, n - 252)))
        for k, (p, H) in enumerate(zip(piani, Hs)):
            if tipo == "episodi":
                Hb = np.column_stack([_rimescola_col(H[:, j], rng) for j in range(H.shape[1])])
            elif tipo == "mese":
                Hb = np.column_stack([_mese_col(H[:, j], mesi[k], rng) for j in range(H.shape[1])])
            elif tipo == "mensile":
                t = prep[k]
                v = t.to_numpy(float)
                idx = np.argsort(rng.random(v.shape), axis=1)
                vp = np.take_along_axis(v, idx, axis=1)
                Hb = p.pesi(pd.DataFrame(vp, index=t.index, columns=t.columns))
            elif tipo == "shift":
                c = comp[k]
                if "vol" in c:                                     # F3 × F1: si sposta solo la componente di volatilità
                    Hv, Hs1 = c["_Hv"], c["_Hf"]
                    Hb = np.roll(Hv, off % len(Hv), axis=0) * Hs1
                else:
                    Hb = np.roll(H, off % len(H), axis=0)
            elif tipo == "eventi":
                Hb = extra["genera"](p, rng)
            else:
                raise ValueError(tipo)
            perc.append(p.percorso(Hb, costi))
        sims[b] = s_percorsi(piani, perc)
    sims = sims[np.isfinite(sims)]
    return dict(vera=float(vera), p=float((1 + (sims >= vera).sum()) / (len(sims) + 1)), mediana=float(np.median(sims)))


def prepara_shift(piani: list) -> None:
    """Per F3 × F1: pesi tenuti delle due componenti (volatilità e segnale F1) alle stesse date."""
    for p in piani:
        c = p.componenti
        if "vol" in c:
            c["_Hv"] = p.pesi(c["vol"])
            c["_Hf"] = p.pesi(c["f1"])


# ================================================================================================ senza i 3 migliori
def senza_episodi(eq: pd.Series, grf: np.ndarray, t0: int, episodi: list, capitale: float = 10000.0) -> pd.Series:
    """Equity (di un asset o del portafoglio) senza gli episodi dati: nei loro giorni si toglie il guadagno attribuito
    all'asset e la quota finanziata rende la liquidità (giorni del trade resi piatti)."""
    e = eq.to_numpy(float)
    prev = np.r_[capitale, e[:-1]]
    r = e / prev - 1
    for ep in episodi:
        for i, pnl, fv in zip(ep["righe"], ep["pnl"], ep["fval"]):
            k = i - t0
            r[k] += (-pnl + fv * grf[i]) / prev[k]
    return pd.Series(capitale * np.cumprod(1 + r), eq.index)


def senza_mesi(ev: pd.Series, ec: pd.Series, k: int = 3) -> pd.Series:
    """F3: nei k mesi con il guadagno in dollari più alto della variante rispetto al confronto, la variante riceve i
    rendimenti giornalieri del confronto."""
    df = pd.concat([ev, ec], axis=1).ffill().dropna()
    rv, rc = df.iloc[:, 0].pct_change().fillna(0), df.iloc[:, 1].pct_change().fillna(0)
    mese = df.index.to_period("M")
    mv = (1 + rv).groupby(mese).prod() - 1
    mc = (1 + rc).groupby(mese).prod() - 1
    e0 = df.iloc[:, 0].groupby(mese).first() / (1 + rv.groupby(mese).first())   # equity alla fine del mese prima
    guad = (mv - mc) * e0
    top = guad.sort_values(ascending=False).index[:k]
    r = rv.copy()
    sel = mese.isin(top)
    r[sel] = rc[sel]
    return df.iloc[0, 0] * (1 + r).cumprod()
