"""quotazioni_nuove · MOTORE: short sui perp appena quotati, coperto con BTC. Funzioni pure; riusa il motore settimanale di research/premi.

Decisione con i dati fino alla chiusura di sabato, esecuzione all'apertura di lunedì, quantità ferme 7 giorni. Per non dipendere dal
giorno scelto, ogni regola è la media di 7 sotto-portafogli (settimana che inizia lunedì, martedì, …): lezione 156. Il sotto-portafoglio
k si ottiene spostando il calendario di k giorni e usando lo stesso motore."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "premi"))
import pr_ls as L  # noqa: E402

BTC = "BTCUSDT"
MATURE = 180          # oltre questa età una moneta è «matura»: mercato di confronto e placebo


@dataclass(frozen=True)
class R:
    da: int = 15             # età minima in giorni con scambi, a sabato
    a: int = 180             # età massima
    sotto: bool = False      # solo se la chiusura di sabato è sotto la chiusura del primo giorno di quotazione
    liq_min: float = 5e6
    n_min: int = 5
    corta: float = 0.50      # somma massima degli short sul capitale
    tetto: float = 0.05      # peso massimo per moneta
    invvol: bool = False
    max_n: int = 0           # 0 = tutte; altrimenti le max_n con più volume
    copertura: str = "btc"   # "btc" oppure "mercato" (monete mature a pesi uguali)


def prepara(pn: dict, fase: int = 0) -> dict:
    """Matrici settimanali della fase indicata, con età, liquidità (mediana fino a 30 giorni, minimo 3) e primo prezzo."""
    if fase:
        pn = {k: v.set_axis(v.index - pd.Timedelta(days=fase)) for k, v in pn.items()}
    S = L.settimane(pn)
    g = lambda x: x.reindex(S["sab"]).to_numpy(float)  # noqa: E731
    c = pn["close"]
    S["liq"] = g(pn["quote_volume"].rolling(30, min_periods=3).median())
    S["volb"] = g(np.log(c).diff().rolling(60, min_periods=10).std())
    S["fok3"] = g(pn["f"].rolling(3).count())
    S["c_sab"] = g(c)
    primo = c.apply(pd.Series.first_valid_index)
    S["c_primo"] = np.array([c.at[primo[s], s] for s in c.columns])
    inizio = c.index[0] + pd.Timedelta(days=7)
    # nuove solo le serie vere: niente riquotazioni (#n), niente SETTLED, niente monete già presenti all'inizio dell'archivio
    S["vera"] = np.array(["#" not in s and "SETTLED" not in s and primo[s] > inizio and s != BTC for s in c.columns])
    S["ib"] = list(c.columns).index(BTC)
    return S


def mature(S: dict, liq_min: float = 5e6) -> np.ndarray:
    with np.errstate(invalid="ignore"):
        m = (S["eta"] > MATURE) & (S["liq"] >= liq_min) & (S["fok3"] >= 3)
    m[:, S["ib"]] = False
    return m


def nuove(S: dict, r: R) -> np.ndarray:
    with np.errstate(invalid="ignore"):
        m = (S["eta"] >= r.da) & (S["eta"] <= r.a) & (S["liq"] >= r.liq_min) & (S["fok3"] >= 3) & S["vera"]
        if r.sotto:
            m &= S["c_sab"] < S["c_primo"]
    return m


def pesi(sel: np.ndarray, S: dict, r: R) -> np.ndarray:
    """Short a pesi uguali: min(corta / n, tetto) per moneta; long di copertura dello stesso importo."""
    W = np.zeros(sel.shape)
    mat = mature(S) if r.copertura == "mercato" else None
    for k in range(len(sel)):
        i = np.flatnonzero(sel[k])
        if r.max_n and len(i) > r.max_n:
            i = i[np.argsort(-S["liq"][k, i], kind="stable")[:r.max_n]]
        if len(i) < r.n_min:
            continue
        x = np.ones(len(i))
        if r.invvol:
            v = S["volb"][k, i]
            x = 1 / np.where(np.isfinite(v) & (v > 0), v, np.nanmedian(v))
        x = np.minimum(x / x.sum() * r.corta, r.tetto)
        W[k, i] = -x
        W[k] = np.where(S["vivo_lun"][k], W[k], 0.0)      # moneta sparita la domenica: non si vende
        tot = -W[k].sum()
        if r.copertura == "btc":
            W[k, S["ib"]] = tot
        else:
            j = np.flatnonzero(mat[k] & S["vivo_lun"][k])
            if len(j) < 10:
                W[k] = 0.0
            else:
                W[k, j] += tot / len(j)
    return W


def fattori(S: dict) -> pd.DataFrame:
    btc = pd.Series(np.nan_to_num(S["R"][:, S["ib"]]) - S["FU"][:, S["ib"]], S["lun"])
    return L.fattori(S, mature(S), btc)


def media_fasi(serie: list[pd.Series | pd.DataFrame]):
    """Media dei 7 sotto-portafogli per settimana (etichetta = lunedì); solo settimane presenti in tutte le fasi."""
    ix = serie[0].index
    for s in serie[1:]:
        ix = ix.intersection(s.index)
    return sum(s.reindex(ix) for s in serie) / len(serie)


def corri(SS: list[dict], r: R, mult: float = 1.0) -> dict:
    """Regola r su tutte le fasi: serie settimanali medie, fattori medi e pesi per fase."""
    WW = [pesi(nuove(S, r), S, r) for S in SS]
    q = [L.corri(W, S, mult) for W, S in zip(WW, SS)]
    out = {k: media_fasi([x[k] for x in q]) for k in ("prezzo", "funding", "costi", "lordo", "netto", "rot", "n")}
    att = media_fasi([pd.Series(L.attive(W).astype(float), S["lun"]) for W, S in zip(WW, SS)]) >= 1
    return dict(out, W=WW, attive=att)


def placebo(SS: list[dict], WW: list[np.ndarray], rng) -> pd.Series:
    """Ogni moneta nuova è sostituita, per tutta la sua finestra, da una moneta matura estratta a caso (matura e liquida al primo
    lunedì della finestra), con gli stessi pesi. La stessa sostituzione vale in tutte le fasi. Ritorna il netto medio."""
    q = []
    S0, W0 = SS[0], WW[0]
    M = [mature(S) for S in SS]
    nomi = np.flatnonzero((np.abs(np.dstack([(W < 0).any(0) for W in WW])).any(2)).ravel())
    u = {j: rng.random() for j in nomi}
    for S, W, m in zip(SS, WW, M):
        P = np.zeros_like(W); ib = S["ib"]; P[:, ib] = W[:, ib]
        for j in nomi:
            if j == ib:
                continue
            k = np.flatnonzero(W[:, j] < 0)
            if not len(k):
                continue
            c = np.flatnonzero(m[k[0]])
            if not len(c):
                continue
            z = c[int(u[j] * len(c))]
            v = k[S["vivo_lun"][k, z]]
            P[v, z] += W[v, j]
        q.append(L.corri(P, S)["netto"])
    return media_fasi(q)
