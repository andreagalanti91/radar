"""coro · motore. Membri = varianti di W3.2 (radar/weekly.py) calcolate insieme; voto; conto separato o condiviso. Nessun parametro si ottimizza."""
from __future__ import annotations

import itertools
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from radar import weekly as W  # noqa: E402

GIORNI = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
SMAS, KS, FS = (30, 40, 50), (2.0, 2.5, 3.0), (2 / 3, 1.0, np.inf)
FAMIGLIA = list(itertools.product(range(7), SMAS, KS, FS))
C_LONG, C_SHORT = W.FEE_SPOT + W.SLIP, W.FEE_PERP + W.SLIP


def _settimane(f: pd.DataFrame, g: int) -> dict:
    """Candele settimanali che chiudono nel giorno g e grandezze di W3.2, per ogni SMA (stesse formule di weekly.weekly_bars)."""
    r = f"W-{GIORNI[g]}"
    w = f[["open", "high", "low", "close"]].resample(r).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    w["flow"] = W.live_flow(f).resample(r).last()
    w["f7"] = f["funding"].fillna(0).rolling(7).mean().resample(r).last()
    w = w[w.index <= f.index[-1]]
    c = w["close"]
    e20, e21 = c.ewm(span=W.EMA_T, adjust=False).mean(), c.ewm(span=W.EMA_X, adjust=False).mean()
    tr = pd.concat([w["high"] - w["low"], (w["high"] - c.shift()).abs(), (w["low"] - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / W.ATR_N, adjust=False).mean()
    m = c.ewm(span=W.MACD_P[0], adjust=False).mean() - c.ewm(span=W.MACD_P[1], adjust=False).mean()
    ms = m.ewm(span=W.MACD_P[2], adjust=False).mean()
    out = {}
    for n in SMAS:
        s = c.rolling(n).mean()
        ab = (c > s).astype(int)
        eta = ab.groupby((ab == 0).cumsum()).cumsum()
        f1 = (eta < W.OLD_TREND) | ((m > ms) & (m > 0))
        lo = (c > s) & (e20 > e20.shift(1)) & (c > e21) & (w["flow"] > 0) & f1
        sh = (c < s) & (s < s.shift(4)) & (e20 < e20.shift(1)) & (c < e21) & (w["flow"] < 0)
        out[n] = (lo.to_numpy(bool), sh.to_numpy(bool))
    return dict(idx=w.index, c=c.to_numpy(float), e21=e21.to_numpy(float), atr=atr.to_numpy(float), flow=w["flow"].to_numpy(float),
                f7=w["f7"].to_numpy(float), sma=out)


def voti(f: pd.DataFrame, membri=None, start: str | None = None, tocco: bool = False) -> tuple[np.ndarray, list]:
    """Matrice giorni × membri: esposizione decisa alla chiusura del giorno (si esegue all'apertura dopo) e, con tocco=True (stop dentro la
    giornata, come W.simulate), l'elenco degli eventi (giorno, membro, tipo, prezzo) per il confronto con il motore del tool."""
    membri = membri or FAMIGLIA
    g_, n_, k_, fs = (np.array([m[j] for m in membri]) for j in range(4))
    N, M, idx = len(f), len(membri), f.index
    O, H, L, C = (f[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    sett = {g: _settimane(f, g) for g in set(g_.tolist())}
    pos_w = {g: s["idx"].get_indexer(idx) for g, s in sett.items()}
    gruppi = {g: np.where(g_ == g)[0] for g in sett}
    masch = {(g, n): np.where((g_ == g) & (n_ == n))[0] for g in sett for n in SMAS}
    side, expo = np.zeros(M), np.zeros(M)
    best, atr, stop = np.zeros(M), np.zeros(M), np.zeros(M)
    esce = np.zeros(M, bool)                                                    # uscita in sospeso
    entra, e_c, e_a = np.zeros(M), np.zeros(M), np.ones(M)                      # ingresso in sospeso: lato, chiusura e ATR del segnale
    out, eventi = np.zeros((N, M)), []
    i0 = idx.searchsorted(pd.Timestamp(start)) if start else 0
    dow = idx.dayofweek.to_numpy()
    hot, cold = W.FUND_HOT * fs, W.FUND_COLD * fs
    for i in range(i0, N):
        if esce.any():
            if tocco: eventi += [(i, m, "exit", O[i]) for m in np.where(esce)[0]]
            side[esce] = expo[esce] = 0.0; esce[:] = False
        e = entra != 0
        if e.any():
            side[e] = entra[e]
            r = np.where(entra[e] > 0, W.R_LONG, W.R_SHORT)
            expo[e] = np.minimum(1.0, r / (k_[e] * e_a[e] / e_c[e]))
            best[e], atr[e], stop[e] = O[i], e_a[e], e_c[e] - entra[e] * k_[e] * e_a[e]
            if tocco: eventi += [(i, m, "enter", O[i]) for m in np.where(e)[0]]
            entra[:] = 0.0
        v = side != 0
        if v.any():
            tl = best - side * k_ * atr
            stop = np.where(side > 0, np.maximum(stop, tl), np.where(side < 0, np.minimum(stop, tl), stop))
            if tocco:
                t = v & np.where(side > 0, L[i] <= stop, H[i] >= stop)
                eventi += [(i, m, "stop", min(O[i], stop[m]) if side[m] > 0 else max(O[i], stop[m])) for m in np.where(t)[0]]
                side[t] = expo[t] = 0.0
            else:
                esce |= v & np.where(side > 0, C[i] <= stop, C[i] >= stop)
            best = np.where(side > 0, np.maximum(best, C[i]), np.where(side < 0, np.minimum(best, C[i]), best))
        g = int(dow[i])
        if g in sett and pos_w[g][i] >= 0:
            s, j, q = sett[g], pos_w[g][i], gruppi[g]
            c, e21, a, fl, f7 = s["c"][j], s["e21"][j], s["atr"][j], s["flow"][j], s["f7"][j]
            v = side[q] != 0
            atr[q[v]] = a
            lu = side[q] > 0
            via = v & np.where(lu, (c < e21) | ((f7 > hot[q]) & (fl < 0)), (c > e21) | ((f7 < cold[q]) & (fl > 0)))
            esce[q[via]] = True
            for n in SMAS:
                mm = masch[(g, n)]
                if len(mm):
                    lo, sh = s["sma"][n][0][j], s["sma"][n][1][j]
                    if lo or sh:
                        z = mm[side[mm] == 0]
                        entra[z], e_c[z], e_a[z] = (1.0 if lo else -1.0), c, a
        out[i] = np.where(esce, 0.0, side * expo)
        e = entra != 0
        if e.any():
            r = np.where(entra[e] > 0, W.R_LONG, W.R_SHORT)
            out[i, e] = entra[e] * np.minimum(1.0, r / (k_[e] * e_a[e] / e_c[e]))
    return out, eventi


def conto(T: pd.DataFrame, f: dict[str, pd.DataFrame], condiviso: bool, banda: float = 0.10, costi: float = 1.0, ritardo: int = 0,
          leva: float = 1.0, forzate: dict | None = None) -> dict:
    """Conto in dollari (parte da 1). T: obiettivo deciso alla chiusura del giorno, per asset. Condiviso: Σ|peso| ≤ leva sul capitale totale;
    separato: un conto per asset, capitale iniziale diviso in parti uguali. forzate {(asset, giorno): prezzo}: stop toccato dentro la giornata."""
    A = list(T.columns)
    idx = T.index
    P = {a: {k: f[a][k].reindex(idx).to_numpy(float) for k in ("open", "close")} for a in A}
    FU = {a: f[a]["funding"].reindex(idx).fillna(0).to_numpy(float) for a in A}
    X = T.shift(1 + ritardo).fillna(0.0).to_numpy(float) * leva
    if not condiviso:
        X = np.clip(X, -leva, leva)
        cassa, conti = np.full(len(A), 1 / len(A)), [[j] for j in range(len(A))]
    else:
        cassa, conti = np.array([1.0]), [list(range(len(A)))]
    fatto = np.zeros(len(A))                      # ultimo obiettivo eseguito (serve solo con DERIVA)
    q, eq, ordini, lordo = np.zeros(len(A)), np.zeros(len(idx)), 0, np.zeros(len(idx))

    def scambia(k, j, dq, px):
        nonlocal ordini
        nuovo = q[j] + dq
        # parte in spot (quantità positiva) e parte in perpetuo (negativa) dello scambio
        spot, perp = abs(max(nuovo, 0) - max(q[j], 0)), abs(min(nuovo, 0) - min(q[j], 0))
        cassa[k] -= dq * px + costi * px * (spot * C_LONG + perp * C_SHORT)
        q[j] = nuovo; ordini += 1

    for i in range(len(idx)):
        for k, js in enumerate(conti):
            e = cassa[k] + sum(q[j] * P[A[j]]["open"][i] for j in js)
            x = X[i, js].copy()
            s = np.abs(x).sum()
            if s > leva: x *= leva / s
            cur = np.array([q[j] * P[A[j]]["open"][i] / e for j in js])
            fare = (np.abs(x - (np.where(cur != 0, fatto[js], 0.0) if DERIVA else cur)) >= banda) | ((x == 0) & (cur != 0)) | (x * cur < 0)
            if fare.any() and np.where(fare, np.abs(x), np.abs(cur)).sum() > leva + 1e-9: fare = np.abs(x - cur) > 1e-6   # mai oltre il tetto
            for j, xx, d in sorted(zip(js, x, fare), key=lambda z: abs(z[1])):          # prima le riduzioni
                if d: scambia(k, j, xx * e / P[A[j]]["open"][i] - q[j], P[A[j]]["open"][i]); fatto[j] = xx
            for j in js:
                px = (forzate or {}).get((A[j], idx[i]))
                if px is not None and q[j]: scambia(k, j, -q[j], px)
                if q[j] < 0: cassa[k] -= q[j] * P[A[j]]["close"][i] * FU[A[j]][i]
        eq[i] = cassa.sum() + sum(q[j] * P[A[j]]["close"][i] for j in range(len(A)))
        lordo[i] = sum(abs(q[j]) * P[A[j]]["close"][i] for j in range(len(A))) / eq[i]
    return dict(eq=pd.Series(eq, idx), ordini=ordini, lordo=pd.Series(lordo, idx))


DERIVA = False      # deviazione 1: True = quantità ferme (come W3.2), si ordina solo quando cambia l'obiettivo


def fase(g: int) -> types.ModuleType:
    """radar/weekly.py con la settimana che chiude nel giorno g (stesso metodo di research/revisione_dic22)."""
    s = Path(W.__file__).read_text().replace("W-SUN", f"W-{GIORNI[g]}").replace("day.dayofweek == 6", f"day.dayofweek == {g}")
    m = types.ModuleType("radar.w_fase"); m.__package__ = "radar"; m.__file__ = W.__file__
    exec(compile(s, "w_fase", "exec"), m.__dict__)
    return m


def sharpe(r: np.ndarray, ax: int = 0) -> np.ndarray:
    return r.mean(ax) / r.std(ax, ddof=1) * np.sqrt(365.25 / 7)


def sett(e: pd.Series) -> pd.Series:
    return e.resample("W-SUN").last().pct_change().dropna()


def num(e: pd.Series) -> dict:
    e = e / e.iloc[0]; y = (e.index[-1] - e.index[0]).days / 365.25
    c, d = float(e.iloc[-1]) ** (1 / y) - 1, float((e / e.cummax() - 1).min())
    return dict(finale=round(1e4 * float(e.iloc[-1])), cagr=round(100 * c, 1), dd=round(100 * d, 1), sharpe=round(float(sharpe(sett(e).to_numpy())), 2),
                mar=round(c / -d, 2) if d else np.nan)
