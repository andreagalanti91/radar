"""due_motori · motore del secondo libro: long/short fra monete sul flusso, pochi nomi liquidi, permanenza (isteresi), 7 tranche. Funzioni pure."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "premi"), str(HERE.parent / "coro")]
import pr_ls as L  # noqa: E402


@dataclass(frozen=True)
class D:
    liq_min: float = 50e6      # $ al giorno, mediana a 30 giorni
    n: int | None = 8          # posti per lato; None = quintile (P3 originale)
    tieni: float = 0.40        # si resta finché la moneta è nel miglior (peggior) 40% della classifica
    fascia: float = 0.5        # posizione tenuta ribilanciata solo se vale meno di (1−fascia) o più di 1/(1−fascia) volte l'obiettivo
    n_min: int = 20


def matrici(pn: dict) -> dict:
    lr = np.log(pn["close"]).diff()
    g = {k: pn[k].to_numpy(float) for k in ("open", "close")}
    return dict(cal=pn["open"].index, O=g["open"], C=g["close"], F=pn["f"].fillna(0.0).to_numpy(float), S=L.segnali(pn)["P3"].to_numpy(float),
                liq=pn["quote_volume"].rolling(30, min_periods=30).median().to_numpy(float), vol=lr.rolling(60, min_periods=45).std().to_numpy(float),
                eta=pn["close"].notna().cumsum().to_numpy(float), fok=pn["f"].rolling(7).count().to_numpy(float), serie=pn["open"].columns)


def ammesse(M: dict, i: int, d: D) -> np.ndarray:
    """Monete ammesse con i dati fino alla chiusura del giorno i."""
    with np.errstate(invalid="ignore"):
        return (M["eta"][i] >= 120) & (M["liq"][i] >= d.liq_min) & (M["vol"][i] > 0) & (M["fok"][i] >= 6) & np.isfinite(M["S"][i])


def scegli(s: np.ndarray, amm: np.ndarray, prima: np.ndarray, d: D) -> np.ndarray:
    """+1 / −1 / 0 per moneta. Chi è già dentro resta se è ancora ammesso e nella sua fascia; i posti liberi vanno ai migliori."""
    ok = np.flatnonzero(amm); out = np.zeros(len(s))
    if len(ok) < d.n_min: return out
    o = ok[np.argsort(s[ok], kind="stable")]
    n = max(int(round(len(ok) * 0.2)), 1) if d.n is None else d.n
    k = max(int(len(ok) * d.tieni), n) if d.n is not None else n
    for lato, cl in ((1, o[::-1]), (-1, o)):
        dentro = [x for x in cl[:k] if prima[x] * lato > 0][:n]
        for x in cl:
            if len(dentro) >= n: break
            if x not in dentro: dentro.append(x)
        out[dentro] = lato
    return out


def libro(M: dict, g: int, d: D = D(), mult: float = 1.0, senza: np.ndarray | None = None, storia: bool = False) -> dict:
    """Una tranche che decide ogni settimana ed esegue all'apertura del giorno g (0 = lunedì) con i dati fino a due giorni prima, come P3.
    Capitale 1, +50% / −50%. Equity a chiusura (eq) e all'apertura prima degli ordini (eo), ordini e rotazione per giorno."""
    cal, O, C, F = M["cal"], M["O"], M["C"], M["F"]
    N, K = O.shape; q = np.zeros(K); ult = np.full(K, np.nan); cassa = 1.0
    eq, eo, ordini, rot, contr = np.ones(N), np.ones(N), np.zeros(N), np.zeros(N), np.zeros(K)
    pl = np.zeros((N, K)) if storia else None                                                 # guadagno cumulato per moneta a ogni chiusura
    dow = cal.dayofweek.to_numpy(); u = L.U(n_min=2, quota=0.5); reg, ap = [], {}      # registro delle posizioni chiuse e aperte

    def chiudi(x, i, resta=0.0):      # resta: valore della posizione opposta aperta nello stesso ordine (non è perdita di quella chiusa)
        a = ap.pop(x); reg.append(dict(serie=M["serie"][x], lato=a[1], dal=cal[a[0]], al=cal[i], pnl=(contr[x] + resta - a[2]) / a[3], val=a[3] / a[4], usd=contr[x] + resta - a[2]))

    for i in range(2, N):
        v = np.flatnonzero(q)
        via = v[~np.isfinite(O[i, v])]                                                        # delistata: ultimo prezzo, slittamento 1%
        if len(via):
            c = np.abs(q[via]) * ult[via] * (L.COMM + L.SLIP_DELIST) * mult
            cassa += (q[via] * ult[via] - c).sum(); contr[via] += q[via] * ult[via] - c; q[via] = 0; ordini[i] += len(via)
            for x in via: chiudi(x, i)
        v = np.flatnonzero(q); e = cassa + (q[v] * O[i, v]).sum(); eo[i] = e
        if dow[i] == g:
            j = i - 2; amm = ammesse(M, j, d)
            if senza is not None: amm = amm & ~senza
            lati = scegli(M["S"][j], amm, q, d)
            w = np.zeros(K); sel = lati != 0
            if sel.any(): w = L.pesi(lati, sel, M["vol"][j], u)
            w = np.where(np.isfinite(O[i]), w, 0.0)
            nuovo = np.where(w != 0, w * e / np.where(np.isfinite(O[i]), O[i], 1.0), 0.0)
            with np.errstate(all="ignore"): r = q / nuovo
            fermo = (q != 0) & (nuovo != 0) & (r > 1 - d.fascia) & (r < 1 / max(1 - d.fascia, 1e-9)) if d.fascia > 0 else np.zeros(K, bool)
            nuovo = np.where(fermo, q, nuovo); dq = nuovo - q; m = np.flatnonzero(dq); vecchio, c0 = q, contr.copy()
            va = np.abs(dq[m]) * O[i, m]; c = va * (L.COMM + L.slip(M["liq"][j, m])) * mult
            cassa -= (dq[m] * O[i, m]).sum() + c.sum(); contr[m] -= dq[m] * O[i, m] + c; q = nuovo
            ordini[i] += len(m); rot[i] = va.sum() / e
            for x in m:
                if vecchio[x] * nuovo[x] > 0 and abs(nuovo[x]) > abs(vecchio[x]): a = ap[x]; ap[x] = (*a[:3], a[3] + abs(dq[x]) * O[i, x], a[4])   # aggiunta: conta nel capitale messo
                if vecchio[x] and vecchio[x] * nuovo[x] <= 0: chiudi(x, i, nuovo[x] * O[i, x])
                if nuovo[x] and vecchio[x] * nuovo[x] <= 0: ap[x] = (i, int(np.sign(nuovo[x])), contr[x] + nuovo[x] * O[i, x] if vecchio[x] else c0[x], abs(nuovo[x]) * O[i, x], e)
        v = np.flatnonzero(q)
        fu = q[v] * O[i, v] * F[i, v]; cassa -= fu.sum(); contr[v] -= fu
        ult[v] = C[i, v]; eq[i] = cassa + (q[v] * C[i, v]).sum()
        if storia: pl[i] = contr; pl[i, v] += q[v] * C[i, v]
    contr[v] += q[v] * ult[v]
    return dict(eq=pd.Series(eq, cal), eo=pd.Series(eo, cal), ordini=pd.Series(ordini, cal), rot=pd.Series(rot, cal), contr=pd.Series(contr, M["serie"]), reg=pd.DataFrame(reg), pl=pl,
                aperte=pd.DataFrame([dict(serie=M["serie"][x], lato=a[1], dal=cal[a[0]], val=a[3] / a[4], usd=contr[x] - a[2]) for x, a in ap.items()]))


def fattori(M: dict, d: D, btc: pd.DataFrame) -> pd.DataFrame:
    """Giornalieri: media semplice delle monete ammesse (note due giorni prima) e BTC, prezzo meno funding."""
    C, F = M["C"], M["F"]; r = np.full(len(C), np.nan)
    for i in range(3, len(C)):
        a = ammesse(M, i - 2, d) & np.isfinite(C[i]) & np.isfinite(C[i - 1])
        if a.sum() >= d.n_min: r[i] = (C[i, a] / C[i - 1, a] - 1 - F[i, a]).mean()
    b = btc["close"].reindex(M["cal"]).pct_change() - btc["f"].reindex(M["cal"]).fillna(0)
    return pd.DataFrame({"mercato": r, "btc": b}, index=M["cal"])


def sett(r: pd.Series | pd.DataFrame):
    """Rendimenti giornalieri → settimane intere (lunedì–domenica), composti."""
    x = (1 + r).resample("W-SUN").prod() - 1
    return x[(r.iloc[:, 0] if isinstance(r, pd.DataFrame) else r).resample("W-SUN").count() == 7]
