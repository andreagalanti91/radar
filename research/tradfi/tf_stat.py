"""TradFi · PANIERI, PROVE E CRITERI (PREREG.md §7–§8). Funzioni pure: nessun accesso ai dati.

Paniere di classe = capitali uguali e separati per asset (10.000 $ divisi in parti uguali all'inizio del campione, nessun
ribilanciamento), come i capitali separati di BTC ed ETH e lo scanner: equity = somma delle equity per asset sul calendario
unione (giorni mancanti di un asset = ultimo valore).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CAP = 10000.0
B_BOOT, BLOCCO, B_PLAC, SEME = 5000, 63, 2000, 7


# ================================================================================================ paniere
def paniere(eqs: dict[str, pd.Series]) -> pd.Series:
    """eqs: asset → equity (da 10.000 $ ciascuna). Ritorna l'equity del paniere da 10.000 $."""
    df = pd.concat({k: v / CAP for k, v in eqs.items() if v is not None and len(v.dropna())}, axis=1).sort_index()
    df = df.ffill().fillna(1.0)
    # punto di partenza = 10.000 $ il giorno prima della prima seduta (così entrano anche costi e rendimento del primo giorno)
    df = pd.concat([pd.DataFrame(1.0, index=[df.index[0] - pd.Timedelta(days=1)], columns=df.columns), df])
    return df.mean(axis=1) * CAP


def misure(e: pd.Series) -> dict:
    e = e.dropna()
    anni = max((e.index[-1] - e.index[0]).days / 365.25, 1e-9)
    tot = float(e.iloc[-1] / e.iloc[0])
    dd = float((e / e.cummax() - 1).min())
    cagr = tot ** (1 / anni) - 1 if tot > 0 else -1.0
    return dict(finale=round(CAP * tot), rend=round((tot - 1) * 100, 1), cagr=round(cagr * 100, 2), dd=round(dd * 100, 1),
                mar=round((tot - 1) / abs(dd), 2) if dd < 0 else np.nan, cagr_dd=cagr / abs(dd) if dd < 0 else np.nan)


def _cd_arr(x: np.ndarray, anni: float) -> float:
    dd = float((x / np.maximum.accumulate(x) - 1).min())
    tot = x[-1] / x[0]
    cagr = tot ** (1 / anni) - 1 if tot > 0 else -1.0
    return cagr / abs(dd) if dd < 0 else np.inf


# ================================================================================================ senza i migliori
def senza_migliori(eqs: dict[str, pd.Series], trades: dict[str, list], k: int = 3) -> pd.Series:
    """Paniere senza i k trade con il contributo in dollari più alto (pnl × capitale all'ingresso, scala del paniere): nei loro
    giorni l'asset resta piatto (rendimento giornaliero 0 dall'ingresso all'uscita)."""
    cand = []
    for a, ts in trades.items():
        for t in ts:
            cand.append((t["pnl"] * t["eq0"], a, t))      # eq0 = capitale dell'asset all'ingresso (unità del capitale iniziale)
    cand.sort(key=lambda x: -x[0])
    via = cand[:k]
    out = dict(eqs)
    for _, a, t in via:
        e = out[a]
        r = pd.concat([pd.Series([CAP], index=[e.index[0] - pd.Timedelta(days=1)]), e]).pct_change().fillna(0.0).iloc[1:]
        d0, d1 = pd.Timestamp(t["entry"]), pd.Timestamp(t.get("exit") or e.index[-1])
        r[(r.index >= d0) & (r.index <= d1)] = 0.0
        out[a] = CAP * (1 + r).cumprod()
    return paniere(out)


# ================================================================================================ bootstrap a blocchi
def bootstrap_delta(ev: pd.Series, ec: pd.Series, B: int = B_BOOT, blocco: int = BLOCCO, seme: int = SEME) -> dict:
    """Δ = CAGR/DD(variante) − CAGR/DD(confronto) con bootstrap a blocchi mobili (stessi blocchi per le due serie).
    p unilaterale = (1 + #{Δ* ≤ 0}) / (B + 1); IC 90% percentile."""
    df = pd.concat([ev, ec], axis=1).ffill().dropna()
    rv, rc = df.iloc[:, 0].pct_change().fillna(0).to_numpy(), df.iloc[:, 1].pct_change().fillna(0).to_numpy()
    n = len(rv)
    anni = (df.index[-1] - df.index[0]).days / 365.25
    d0 = _cd_arr(np.cumprod(1 + rv), anni) - _cd_arr(np.cumprod(1 + rc), anni)
    rng = np.random.default_rng(seme)
    nb = int(np.ceil(n / blocco))
    ds = np.empty(B)
    for b in range(B):
        st = rng.integers(0, n - blocco + 1, nb)
        ii = (st[:, None] + np.arange(blocco)[None, :]).ravel()[:n]
        ds[b] = _cd_arr(np.cumprod(1 + rv[ii]), anni) - _cd_arr(np.cumprod(1 + rc[ii]), anni)
    ds = ds[np.isfinite(ds)]
    return dict(delta=float(d0), p=float((1 + (ds <= 0).sum()) / (len(ds) + 1)),
                ic5=float(np.percentile(ds, 5)), ic95=float(np.percentile(ds, 95)))


# ================================================================================================ placebo
def _percorso(O: np.ndarray, C: np.ndarray, t0: int, blocchi: list, costo: float) -> np.ndarray:
    """Equity semplificata (da 1) sulle righe t0..fine: dentro un trade rendimento giornaliero = verso × esposizione ×
    rendimento della chiusura (ingresso all'apertura del giorno d'ingresso, uscita alla chiusura del giorno d'uscita), costo
    (commissione + slittamento) × esposizione a ogni lato. Usata per la variante e per il placebo allo stesso modo."""
    n = len(C)
    m = np.zeros(n)
    c = np.zeros(n)
    rr = np.zeros(n)
    rr[1:] = C[1:] / C[:-1] - 1
    first = np.zeros(n)
    for ie, ix, s, x in blocchi:
        m[ie + 1:ix + 1] = s * x
        first[ie] = s * x * (C[ie] / O[ie] - 1)
        c[ie] += costo * x
        c[ix] += costo * x
    g = 1 + m * rr + first - c
    return np.cumprod(g[t0:])


def _blocchi(r: dict) -> list:
    tr = r["trades"] + ([r["open"]] if r["open"] else [])
    return [(t["i_entry"], t["i_exit"], 1 if t["side"] == "long" else -1, float(t["expo"])) for t in tr]


def placebo(ris: dict[str, dict], costo: float, B: int = B_PLAC, seme: int = SEME) -> dict:
    """Base casuale nello stesso periodo: per ogni asset gli stessi trade (durata in sedute, verso, esposizione) in ordine
    casuale e con intervalli casuali (uniformi sulle composizioni) fra l'inizio e la fine del campione. Statistica: CAGR/DD del
    paniere con l'equity semplificata (_percorso) per la variante e per ogni placebo. p = (1 + #{placebo ≥ variante}) / (B + 1)."""
    rng = np.random.default_rng(seme)
    att, uni = {}, None
    base = {}
    for a, r in ris.items():
        O, C = r["prezzi"]["open"].to_numpy(float), r["prezzi"]["close"].to_numpy(float)
        t0, bl = r["t0"], _blocchi(r)
        idx = r["prezzi"].index[t0:]
        base[a] = (O, C, t0, bl, idx)
        uni = idx if uni is None else uni.union(idx)
    pos = {a: uni.get_indexer(v[4]) for a, v in base.items()}
    anni = (uni[-1] - uni[0]).days / 365.25

    def basket(eq_by_a: dict) -> float:
        M = np.full((len(eq_by_a), len(uni)), np.nan)
        for j, (a, e) in enumerate(eq_by_a.items()):
            M[j, pos[a]] = e
        M = pd.DataFrame(M.T).ffill().fillna(1.0).to_numpy()
        return _cd_arr(M.mean(axis=1), anni)

    vera = basket({a: _percorso(O, C, t0, bl, costo) for a, (O, C, t0, bl, _) in base.items()})
    sims = np.empty(B)
    for b in range(B):
        eqd = {}
        for a, (O, C, t0, bl, _) in base.items():
            n = len(C) - t0
            dur = [ix - ie for ie, ix, _, _ in bl]
            K = len(bl)
            libero = n - sum(d + 1 for d in dur)
            if K == 0 or libero < 0:
                eqd[a] = np.ones(n)
                continue
            ordine = rng.permutation(K)
            tagli = np.sort(rng.choice(libero + K, K, replace=False)) - np.arange(K)
            gaps = np.diff(np.r_[0, tagli])
            nb, p = [], t0
            for k, j in enumerate(ordine):
                p += gaps[k]
                ie = p
                ix = ie + dur[j]
                nb.append((ie, ix, bl[j][2], bl[j][3]))
                p = ix + 1
            eqd[a] = _percorso(O, C, t0, nb, costo)
        sims[b] = basket(eqd)
    sims = sims[np.isfinite(sims)]
    return dict(vera=float(vera), p=float((1 + (sims >= vera).sum()) / (len(sims) + 1)),
                mediana=float(np.median(sims)), pct=float((sims < vera).mean()))


# ================================================================================================ Holm
def holm(p: dict) -> dict:
    """p corretti con Holm (passo discendente) sulla famiglia intera."""
    ks = sorted(p, key=lambda k: p[k])
    m = len(ks)
    out, run = {}, 0.0
    for r, k in enumerate(ks):
        run = max(run, min(1.0, (m - r) * p[k]))
        out[k] = run
    return out
