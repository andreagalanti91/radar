"""TradFi strategie · MOTORE A PESI OBIETTIVO (PREREG.md §3). Nessun accesso ai dati: funzioni pure.

Convenzioni (uguali per varianti, vicini e confronti):
- `chiusure`: calendario unione (indice) × asset (colonne), NaN dove l'asset non quota. Serie di sola chiusura.
- `target`: giorni di decisione × asset, peso obiettivo (frazione dell'equity del portafoglio; > 0 long, < 0 short), NaN =
  nessuna decisione. Decisione alla chiusura del giorno; ESECUZIONE alla chiusura della prima quotazione successiva dello
  stesso asset, con slittamento nel verso dell'operazione e commissione sul controvalore. Si parte flat: contano solo le
  decisioni dal primo giorno del campione (come tf_engine.simulate per T40); `iniziale` = pesi eseguiti alla prima quotazione
  dal primo giorno (compra e tieni).
- `ribilancia=False`: si opera solo quando il peso obiettivo cambia rispetto all'ultimo eseguito (T40, BH, F1, F4, F5, F6);
  `True`: a ogni decisione si riporta il peso esatto (F2, F3, F1-VT, F7).
- Strumenti FINANZIATI (indici/ETF, settori, azioni): il long usa la liquidità; lo short non la usa (incasso non remunerato)
  e paga il prestito annuo. Strumenti NON FINANZIATI (future/forward: energia, valute): nessun uso di liquidità, guadagni e
  perdite regolati ogni giorno. La liquidità rende il tasso privo di rischio (indice `rf_idx`); la liquidità negativa (leva
  oltre 1x) paga RF + SPREAD.
- `rend`: rendimento annuo per asset e giorno (dividendo dichiarato delle serie di solo prezzo o carry delle valute), per giorni
  di calendario: incassato dai long, pagato dagli short. Come tf_engine: niente ratei nel giorno in cui l'asset esegue un ordine.
- Fine campione: la posizione aperta resta aperta; `equity_close` toglie la sola commissione di chiusura (come tf_engine).
Con rf_idx costante, un solo asset finanziato, target T40/BH e ribilancia=False il motore coincide con tf_engine.simulate
(regola "sma"/"bh", convenzione chiusura): test_ts.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

SPREAD = 0.005          # costo annuo oltre RF sulla liquidità negativa (leva > 1x)
CAP = 10000.0


@dataclass(frozen=True)
class Strumento:
    finanziato: bool = True
    fee: float = 0.0005
    slip: float = 0.0005
    prestito: float = 0.0


def indice_rf(rf_giorno: pd.Series, fine: str) -> pd.Series:
    """Indice della liquidità: prodotto di (1 + RF giornaliero) sulle sedute della serie; dopo l'ultimo dato, l'ultimo tasso
    giornaliero su ogni giorno lavorativo fino a `fine` (dichiarato in PREREG §3)."""
    r = rf_giorno.dropna().sort_index()
    extra = pd.bdate_range(r.index[-1] + pd.Timedelta(days=1), fine)
    if len(extra):
        r = pd.concat([r, pd.Series(r.iloc[-1], index=extra)])
    return (1 + r).cumprod()


def _decisioni(target: pd.DataFrame | None, idx: pd.DatetimeIndex, jpos: dict) -> dict:
    dec: dict = {}
    if target is None or not len(target):
        return dec
    t = target[[c for c in target.columns if c in jpos]]
    t = t[t.index <= idx[-1]]
    if not len(t):
        return dec
    rows = idx.get_indexer(t.index)
    if (rows < 0).any():
        raise ValueError(f"date di decisione fuori calendario: {list(t.index[rows < 0][:3])}")
    vals = t.to_numpy(float)
    cj = [jpos[c] for c in t.columns]
    rr, cc = np.nonzero(~np.isnan(vals))
    for r, c in zip(rr.tolist(), cc.tolist()):
        dec.setdefault(int(rows[r]), []).append((cj[c], float(vals[r, c])))
    return dec


def simula(chiusure: pd.DataFrame, target: pd.DataFrame | None, strumenti: dict, rf_idx: pd.Series, start: str,
           end: str | None = None, rend: pd.DataFrame | None = None, iniziale: dict | None = None,
           ribilancia: bool = False, capitale: float = CAP, spread: float = SPREAD) -> dict:
    C = chiusure
    if end is not None:
        C = C[C.index <= pd.Timestamp(end)]
    cols = list(C.columns)
    jpos = {c: j for j, c in enumerate(cols)}
    idx = C.index
    n = len(idx)
    t0 = int(idx.searchsorted(pd.Timestamp(start)))
    Qa = C.notna().to_numpy()
    Pa = C.ffill().to_numpy(float)
    dd = idx.values.astype("datetime64[D]").astype(np.int64)
    rfi = rf_idx.reindex(rf_idx.index.union(idx)).ffill().reindex(idx).to_numpy(float)
    if np.isnan(rfi[t0:]).any():
        raise ValueError("indice della liquidità senza valori nel campione")
    grf = np.r_[0.0, rfi[1:] / rfi[:-1] - 1]
    gcal = np.r_[0, np.diff(dd)].astype(float)
    Ya = None if rend is None else rend.reindex(columns=cols).reindex(idx, method="ffill").fillna(0.0).to_numpy(float)
    fin = [strumenti[c].finanziato for c in cols]
    fee = [strumenti[c].fee for c in cols]
    slip = [strumenti[c].slip for c in cols]
    pres = [strumenti[c].prestito for c in cols]
    dec = _decisioni(target, idx, jpos)
    grl, gcl = grf.tolist(), gcal.tolist()

    cache: dict = {}

    def col(j: int):
        if j not in cache:
            q = Qa[:, j]
            g = np.zeros(n)
            qi = np.nonzero(q)[0]
            if len(qi) > 1:
                g[qi[1:]] = np.diff(dd[qi])
            cache[j] = (Pa[:, j].tolist(), q.tolist(), g.tolist(), None if Ya is None else Ya[:, j].tolist())
        return cache[j]

    cash = 1.0
    u: dict = {}          # unità
    pr: dict = {}         # prezzo di regolamento (posizioni regolate)
    pl: dict = {}         # ultimo prezzo visto (attribuzione dei long finanziati)
    wl: dict = {}         # ultimo peso obiettivo eseguito
    pend: dict = {}       # j → (peso, riga della decisione)
    ep: dict = {}         # episodi aperti: j → dict
    episodi: list = []
    eq = np.full(n, np.nan)
    if iniziale:
        for c, w in iniziale.items():
            pend[jpos[c]] = (float(w), t0 - 1)

    def apri(j, i, side, E):
        ep[j] = dict(asset=cols[j], i_entry=i, entry=idx[i], side=side, e0=E * capitale, righe=[], pnl=[], fval=[])

    def chiudi(j, i):
        e = ep.pop(j)
        e.update(i_exit=i, exit=idx[i])
        episodi.append(e)

    for i in range(t0, n):
        if i > t0:
            cash *= (1 + grl[i]) if cash >= 0 else (1 + grl[i] + spread * gcl[i] / 365.0)
        ese = []
        for j, (w, r) in list(pend.items()):
            if i > r and col(j)[1][i]:
                if not ribilancia and abs(w - wl.get(j, 0.0)) < 1e-12:
                    pend.pop(j)                             # peso invariato: nessun ordine
                else:
                    ese.append(j)
        ese_s = set(ese)
        pnl_g: dict = {}
        fv_g: dict = {}
        for j, uj in u.items():
            P, Q, G, Y = col(j)
            if not Q[i]:
                continue
            p = P[i]
            if fin[j] and uj > 0:
                pnl = uj * (p - pl[j])
                fv_g[j] = uj * pl[j]
            else:
                pnl = uj * (p - pr[j])
                cash += pnl
                pr[j] = p
            pl[j] = p
            if j not in ese_s:
                g = G[i]
                a = uj * p * (Y[i] if Y is not None else 0.0) * g / 365.0
                if uj < 0 and pres[j]:
                    a -= -uj * p * pres[j] * g / 365.0
                cash += a
                pnl += a
            pnl_g[j] = pnl
        E = cash + sum(uj * col(j)[0][i] for j, uj in u.items() if fin[j] and uj > 0)
        for j in ese:
            w, _ = pend.pop(j)
            P = col(j)[0]
            p = P[i]
            u0 = u.get(j, 0.0)
            raw = w * E / p
            if abs(raw - u0) <= 1e-12 * max(1.0, abs(u0)):
                wl[j] = w
                continue
            sg = 1.0 if raw > u0 else -1.0
            px = p * (1 + slip[j] * sg)
            u1 = w * E / px if w != 0 else 0.0
            if fin[j]:
                cash -= (max(u1, 0.0) - max(u0, 0.0)) * px
                cash -= (min(u1, 0.0) - min(u0, 0.0)) * (px - p)
            else:
                cash -= (u1 - u0) * (px - p)
            costo = abs(u1 - u0) * px * fee[j]
            cash -= costo
            pnl_g[j] = pnl_g.get(j, 0.0) - (u1 - u0) * (px - p) - costo
            pr[j] = p
            pl[j] = p
            wl[j] = w
            s0 = int(u0 > 0) - int(u0 < 0)
            s1 = int(u1 > 0) - int(u1 < 0)
            if s0 and s1 != s0:                        # chiusura (anche nel giro di segno)
                ep[j]["righe"].append(i)
                ep[j]["pnl"].append(pnl_g.pop(j) * capitale)
                ep[j]["fval"].append(fv_g.pop(j, 0.0) * capitale)
                chiudi(j, i)
            if s1 and s1 != s0:
                apri(j, i, s1, E)
            if u1 == 0:
                u.pop(j, None)
            else:
                u[j] = u1
        for j, v in pnl_g.items():
            if j in ep:
                ep[j]["righe"].append(i)
                ep[j]["pnl"].append(v * capitale)
                ep[j]["fval"].append(fv_g.get(j, 0.0) * capitale)
        E = cash + sum(uj * col(j)[0][i] for j, uj in u.items() if fin[j] and uj > 0)
        eq[i] = E
        for j, w in dec.get(i, ()):
            pend[j] = (w, i)
        for j in list(cache):                       # libera le colonne inattive (molti asset: F6)
            if j not in u and j not in pend and j not in ep and len(cache) > 64:
                cache.pop(j)
    equity = pd.Series(eq[t0:] * capitale, idx[t0:])
    aperti = []
    last = n - 1
    chiusura = 0.0
    for j, uj in u.items():
        p = Pa[last, j]
        chiusura += abs(uj) * p * fee[j]
    for j, e in list(ep.items()):
        e.update(i_exit=None, exit=None)
        aperti.append(e)
    ec = equity.copy()
    if len(ec):
        ec.iloc[-1] = (eq[last] - chiusura) * capitale
    for e in episodi + aperti:
        e["pnl_tot"] = float(np.sum(e["pnl"]))
        e["ret"] = e["pnl_tot"] / e["e0"] if e["e0"] else np.nan
    return dict(equity=equity, equity_close=ec, episodi=episodi, aperti=aperti, t0=t0, idx=idx, grf=grf,
                pending={cols[j]: w for j, (w, r) in pend.items()})


# ================================================================================================ misure
def eccesso(e: pd.Series, rf_idx: pd.Series) -> pd.Series:
    """Equity in eccesso sulla liquidità: prodotto di (1 + r_t − rf_t) sullo stesso calendario."""
    e = e.dropna()
    rfi = rf_idx.reindex(rf_idx.index.union(e.index)).ffill().reindex(e.index)
    r = e.pct_change().fillna(0.0)
    rf = (rfi / rfi.shift(1) - 1).fillna(0.0)
    return e.iloc[0] * (1 + r - rf).cumprod()


def misure(e: pd.Series) -> dict:
    e = e.dropna()
    anni = max((e.index[-1] - e.index[0]).days / 365.25, 1e-9)
    tot = float(e.iloc[-1] / e.iloc[0])
    dd = float((e / e.cummax() - 1).min())
    cagr = tot ** (1 / anni) - 1 if tot > 0 else -1.0
    return dict(finale=round(CAP * tot), rend=round((tot - 1) * 100, 1), cagr=round(cagr * 100, 2), dd=round(dd * 100, 1),
                mar=round((tot - 1) / abs(dd), 2) if dd < 0 else np.nan, cagr_dd=cagr / abs(dd) if dd < 0 else np.nan)


def statistica(e: pd.Series, rf_idx: pd.Series) -> dict:
    """S = CAGR/|DD| dell'equity in eccesso sulla liquidità (criteri K1–K5) e CAGR in eccesso."""
    x = eccesso(e, rf_idx)
    m = misure(x)
    return dict(S=m["cagr_dd"] if m["dd"] < 0 else (np.inf if m["cagr"] > 0 else np.nan), cagr_ecc=m["cagr"],
                dd_ecc=m["dd"])
