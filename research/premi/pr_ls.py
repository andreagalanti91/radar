"""premi · MOTORE P2/P3: portafoglio settimanale long/short fra monete (perp USDT-M Binance), neutrale in dollari. Funzioni pure.

Calendario: segnale con i dati fino alla chiusura di SABATO, esecuzione all'apertura di lunedì 00:00 UTC (un giorno intero di
ritardo, come W3.2), quantità ferme fino al lunedì dopo. Ordine e nomi delle matrici: righe = giorni o lunedì, colonne = serie.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

COMM = 0.0005
FASCE = ((100e6, 0.0005), (20e6, 0.0010), (0.0, 0.0020))     # slittamento per lato secondo il volume mediano a 30 giorni
SLIP_DELIST = 0.01                                           # chiusura forzata per delisting: slittamento per lato


@dataclass(frozen=True)
class U:
    liq_min: float = 5e6       # dollari al giorno, mediana dei 30 giorni fino a sabato
    eta_min: int = 120         # giorni di storia (serve al pf14z)
    n_min: int = 20            # sotto, niente posizione
    quota: float = 0.20        # quintili
    pesi: str = "invvol"       # oppure "uguali"
    tetto: float = 2.0         # peso massimo = tetto × peso uguale


def pannello(d: pd.DataFrame, escluse: set[str]) -> dict[str, pd.DataFrame]:
    """Da formato lungo (serie, data, open, high, low, close, quote_volume, tbs, f) a matrici sul calendario intero."""
    simb = d["serie"].str.split("#").str[0].str.replace(r"_?SETTLED", "", regex=True)
    d = d[~simb.isin(escluse)]
    cal = pd.date_range(d["data"].min(), d["data"].max(), freq="D")
    out = {}
    for c in ("open", "high", "low", "close", "quote_volume", "tbs", "f"):
        out[c] = d.pivot(index="data", columns="serie", values=c).reindex(cal)
    return out


def _z(s: pd.DataFrame, n: int) -> pd.DataFrame:      # identica a radar/features.py
    r = s.rolling(n, min_periods=n // 2)
    return (s - r.mean()) / r.std()


def pf14z(pn: dict, n: int = 14) -> pd.DataFrame:
    """Flusso taker del perp di W3.2: (acquisti − vendite) / volume a 14 giorni, z a 180. In valore invece che in quantità
    (l'archivio compatto tiene il volume in dollari): sul rapporto a 14 giorni la differenza è trascurabile (test)."""
    v = pn["quote_volume"]
    d = v * (2 * pn["tbs"] - 1)
    fl = d.rolling(n).sum() / v.rolling(n).sum()
    return _z(fl, 180)


def segnali(pn: dict) -> dict[str, pd.DataFrame]:
    """Punteggio a fine giornata (riga D = dati fino alla chiusura di D). Alto = si compra."""
    f = pn["f"]
    lr = np.log(pn["close"]).diff()
    pf = pf14z(pn)
    v = pn["quote_volume"]; fl = (v * (2 * pn["tbs"] - 1)).rolling(14).sum() / v.rolling(14).sum()
    return {
        "P2": -f.rolling(7, min_periods=6).mean(),
        "P2_3g": -f.rolling(3, min_periods=3).mean(),
        "P2_14g": -f.rolling(14, min_periods=12).mean(),
        "P3": pf.rolling(3, min_periods=2).mean(),            # = live_flow di W3.2: media di giovedì, venerdì, sabato
        "P3_7g": pf14z(pn, 7).rolling(3, min_periods=2).mean(),
        "P3_grezzo": fl,                                       # livello del flusso, senza lo z sulla propria storia
        "MOM14": lr.rolling(14).sum(),
        "MOM30": lr.rolling(30).sum(),
    }


def settimane(pn: dict) -> dict:
    """Matrici settimanali. Lunedì t: decisione con la riga di sabato (t − 2 giorni)."""
    o, c, f = pn["open"], pn["close"], pn["f"].fillna(0.0)
    cal = o.index
    lun = cal[(cal.day_of_week == 0) & (cal >= cal[0] + pd.Timedelta(days=9)) & (cal + pd.Timedelta(days=7) <= cal[-1])]
    sab = lun - pd.Timedelta(days=2)
    pos = cal.get_indexer(lun)
    O, C, F = o.to_numpy(float), c.to_numpy(float), f.to_numpy(float)
    nT, nS = len(lun), O.shape[1]
    R = np.full((nT, nS), np.nan); FU = np.zeros((nT, nS)); DEL = np.zeros((nT, nS), bool); FM = np.zeros((nT, nS))
    Fraw = pn["f"].to_numpy(float)
    for k, i in enumerate(pos):
        o0 = O[i]
        vivo = np.isfinite(o0)
        ult = o0.copy(); acceso = vivo.copy()
        for d in range(7):
            ok = np.isfinite(O[i + d]) & acceso
            caduti = acceso & ~ok
            DEL[k] |= caduti
            acceso = ok
            FU[k, ok] += (F[i + d] * O[i + d] / o0)[ok]          # il long paga f sul valore del giorno
            FM[k, ok & ~np.isfinite(Fraw[i + d])] += 1
            ult = np.where(ok, C[i + d], ult)
        fin = acceso & np.isfinite(O[i + 7])
        DEL[k] |= acceso & ~fin
        ult = np.where(fin, O[i + 7], ult)
        R[k] = np.where(vivo, ult / o0 - 1, np.nan)
    lr = np.log(c).diff()
    liq = pn["quote_volume"].rolling(30, min_periods=30).median()
    vol = lr.rolling(60, min_periods=45).std()
    eta = c.notna().cumsum()
    g = lambda x: x.reindex(sab).to_numpy(float)
    return dict(lun=lun, sab=sab, serie=o.columns, R=R, FU=FU, DEL=DEL, FM=FM, liq=g(liq), vol=g(vol), eta=g(eta),
                fok=g(pn["f"].rolling(7).count()), vivo_lun=np.isfinite(O[pos]))


def ammesse(S: dict, u: U) -> np.ndarray:
    """Universo noto alla data: storia, liquidità, volatilità e funding misurati fino a sabato. La candela di lunedì serve solo a
    poter eseguire (una moneta tolta di domenica non si compra e la sua quota resta in contanti)."""
    with np.errstate(invalid="ignore"):
        return (S["eta"] >= u.eta_min) & (S["liq"] >= u.liq_min) & (S["vol"] > 0) & (S["fok"] >= 6)


def pesi(score: np.ndarray, amm: np.ndarray, vol: np.ndarray, u: U) -> np.ndarray:
    """Pesi di un lunedì: +0,5 sulle monete col punteggio più alto, −0,5 su quelle col più basso (esposizione lorda 1×)."""
    w = np.zeros(len(score))
    ok = np.flatnonzero(amm & np.isfinite(score))
    if len(ok) < u.n_min:
        return w
    n = max(int(round(len(ok) * u.quota)), 1)
    o = ok[np.argsort(score[ok], kind="stable")]
    for idx, seg in ((o[-n:], 0.5), (o[:n], -0.5)):
        x = 1 / vol[idx] if u.pesi == "invvol" else np.ones(n)
        x = x / x.sum(); cap = u.tetto / n
        for _ in range(20):
            su = x > cap + 1e-12
            if not su.any(): break
            ecc = (x[su] - cap).sum(); x[su] = cap
            lib = x < cap - 1e-12
            if not lib.any(): break
            x[lib] += ecc * x[lib] / x[lib].sum()
        w[idx] = seg * x
    return w


def slip(liq: np.ndarray) -> np.ndarray:
    s = np.full(liq.shape, FASCE[-1][1])
    for lim, v in FASCE[::-1]:
        s = np.where(np.nan_to_num(liq) >= lim, v, s)
    return s


def matrice_pesi(score: np.ndarray, S: dict, amm: np.ndarray, u: U) -> np.ndarray:
    W = np.vstack([pesi(score[k], amm[k], S["vol"][k], u) for k in range(len(score))])
    return np.where(S["vivo_lun"], W, 0.0)


def corri(W: np.ndarray, S: dict, mult: float = 1.0) -> dict:
    """Rendimenti settimanali del portafoglio sul capitale: prezzo, funding, costi, netto; rotazione (somma |Δpeso|)."""
    R, FU, DEL = np.nan_to_num(S["R"]), S["FU"], S["DEL"]
    c_ent = (COMM + slip(S["liq"])) * mult
    prezzo = (W * R).sum(1); fund = -(W * FU).sum(1)
    costi = np.zeros(len(W)); rot = np.zeros(len(W)); prec = np.zeros(W.shape[1])
    for k in range(len(W)):
        dw = np.abs(W[k] - prec); rot[k] = dw.sum()
        costi[k] = (dw * c_ent[k]).sum()
        fine = W[k] * (1 + R[k])
        costi[k] += (np.abs(fine[DEL[k]]) * (COMM + SLIP_DELIST) * mult).sum()
        fine[DEL[k]] = 0.0
        prec = fine / max(1 + prezzo[k] + fund[k] - costi[k], 1e-6)
    ix = S["lun"]
    ser = lambda x: pd.Series(x, ix)
    return dict(prezzo=ser(prezzo), funding=ser(fund), costi=ser(costi), lordo=ser(prezzo + fund), netto=ser(prezzo + fund - costi),
                rot=ser(rot), n=ser((W != 0).sum(1)))


def fattori(S: dict, amm: np.ndarray, btc: pd.Series) -> pd.DataFrame:
    """Mercato = media semplice dei perp ammessi (prezzo e funding, long); BTC = perp di BTC netto del funding."""
    c = amm & S["vivo_lun"]
    n = c.sum(1)
    m = np.where(n > 0, np.where(c, np.nan_to_num(S["R"]) - S["FU"], 0.0).sum(1) / np.maximum(n, 1), np.nan)
    return pd.DataFrame({"mercato": m, "btc": btc.reindex(S["lun"]).to_numpy(float)}, index=S["lun"])


def attive(W: np.ndarray) -> np.ndarray:
    """Settimane dalla prima con posizioni in poi (dove l'universo scende sotto il minimo il rendimento è zero)."""
    k = np.flatnonzero(np.abs(W).sum(1) > 0)
    m = np.zeros(len(W), bool)
    if len(k): m[k[0]:] = True
    return m


def giornaliera(W: np.ndarray, S: dict, pn: dict, costi: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Equity giornaliera alle chiusure (quantità ferme nella settimana) e minimo di giornata prudente: tutti gli short al massimo e
    tutti i long al minimo del giorno nello stesso istante."""
    O, C, H, Lo = (pn[c].to_numpy(float) for c in ("open", "close", "high", "low"))
    F = pn["f"].fillna(0.0).to_numpy(float); cal = pn["open"].index
    pos = cal.get_indexer(S["lun"]); e = 1.0; out, mn, ix = [], [], []
    for k, i in enumerate(pos):
        att = np.flatnonzero(W[k])
        q = e * W[k, att] / O[i, att]; base = e * (1 - float(costi.iloc[k])); fu = 0.0
        ult = O[i, att].copy(); vivo = np.ones(len(att), bool)
        for d in range(7):
            vivo &= np.isfinite(O[i + d, att])
            peg = np.where(q > 0, Lo[i + d, att], H[i + d, att])
            mn.append(base + fu + (q * (np.where(vivo, peg, ult) - O[i, att])).sum())
            fu -= (q * np.where(vivo, np.nan_to_num(O[i + d, att]) * F[i + d, att], 0.0)).sum()
            ult = np.where(vivo, C[i + d, att], ult)
            out.append(base + fu + (q * (ult - O[i, att])).sum()); ix.append(cal[i + d])
        fin = vivo & np.isfinite(O[i + 7, att])
        ult = np.where(fin, O[i + 7, att], ult)
        e = base + fu + (q * (ult - O[i, att])).sum()
    return pd.Series(out, ix), pd.Series(mn, ix)


# ------------------------------------------------------------------------------------------------ placebo a pari rotazione
def punteggi_casuali(T: int, N: int, rho: float, rng) -> np.ndarray:
    """Punteggi AR(1) indipendenti fra monete e dai prezzi: la persistenza rho regola la rotazione."""
    x = np.empty((T, N)); x[0] = rng.standard_normal(N)
    s = np.sqrt(1 - rho * rho)
    for t in range(1, T):
        x[t] = rho * x[t - 1] + s * rng.standard_normal(N)
    return x


def tara_rho(rot_oss: float, S: dict, amm: np.ndarray, u: U, sel: np.ndarray, seme: int = 1, copie: int = 3) -> float:
    """rho per cui la rotazione media del placebo è quella della regola (bisezione; usa i pesi, non i rendimenti della regola)."""
    a, b = 0.0, 0.999
    for _ in range(12):
        m = (a + b) / 2; r = []
        for z in range(copie):
            W = matrice_pesi(punteggi_casuali(*S["R"].shape, m, np.random.default_rng(seme + z)), S, amm, u)
            r.append(corri(W, S)["rot"].to_numpy()[sel].mean())
        a, b = (m, b) if np.mean(r) > rot_oss else (a, m)
    return (a + b) / 2
