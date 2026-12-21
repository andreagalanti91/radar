"""TradFi strategie · MERCATI SINTETICI (nessun dato reale) con la stessa forma dei dati reali (ts_dati.Dati, stessi nomi).

effetto=False: nessun vantaggio possibile per nessuna famiglia — rendimenti indipendenti a code grasse con deriva e volatilità
costanti, nessun effetto di calendario, nessuna deriva dopo gli eventi d'indice, parità scoperta dei tassi (il cambio compensa
in media il carry).
effetto=True: un effetto vero per ogni famiglia — regimi di tendenza (F1) e settoriali (F2), volatilità a grappoli con media
costante (F3), ritorno alla media a 2–6 sedute (F4), deriva a fine/inizio mese e prefestiva (F5), deriva dopo uscite/ingressi
dall'indice (F6), carry non compensato dal cambio (F7).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

import ts_motore as M
import ts_regole as R
import ts_varianti as V
from ts_dati import Dati

INIZIO, FINE = "1985-01-01", "2026-12-18"


def _calendari():
    b = pd.bdate_range(INIZIO, FINE)
    fest = USFederalHolidayCalendar().holidays(INIZIO, FINE)
    nyse = b.difference(fest)
    fx = b[~(((b.month == 12) & (b.day == 25)) | ((b.month == 1) & (b.day == 1)))]
    return nyse, fx


def _regimi(rng, n, lmin, lmax, ampiezza, p=(0.45, 0.35, 0.20)):
    mu = np.zeros(n)
    i = 0
    while i < n:
        L = int(rng.integers(lmin, lmax))
        mu[i:i + L] = rng.choice([1, -1, 0], p=list(p)) * ampiezza * rng.uniform(0.5, 1.0)
        i += L
    return mu


def _eps(rng, n):
    return rng.standard_t(4, n) / np.sqrt(2.0)


def dati(effetto: bool | set = False, seme: int = 1) -> Dati:
    """effetto: False (nessuno), True (tutti) o un insieme di famiglie {"F1", ..., "F7"} (prova di potenza per famiglia)."""
    rng = np.random.default_rng(seme)
    E = {f"F{k}" for k in range(1, 8)} if effetto is True else (set(effetto) if effetto else set())
    nyse, fxcal = _calendari()
    n = len(nyse)
    sd = 0.17 / np.sqrt(252)
    vol = np.ones(n)
    if "F3" in E:                                                 # F3: volatilità a grappoli, media costante
        lv = np.zeros(n)
        for i in range(1, n):
            lv[i] = 0.985 * lv[i - 1] + 0.12 * rng.standard_normal()
        vol = np.exp(lv - lv.mean())
    fattore = 0.06 / 252 + sd * vol * _eps(rng, n)
    if "F1" in E:
        fattore += _regimi(rng, n, 60, 300, 0.08 * sd)            # F1: circa ±15–20% l'anno nei regimi
    if "F4" in E:                                                 # F4: ritorno alla media a 2–6 sedute (catturabile
        base = fattore - 0.06 / 252                               # anche entrando alla chiusura successiva)
        somma = pd.Series(base).rolling(5).sum().shift(2).fillna(0.0).to_numpy()
        fattore = fattore - 0.05 * somma
    if "F5" in E:
        tom = np.zeros(n, bool)
        for m in nyse.get_indexer(R.fine_mese(nyse)):            # F5: sedute −1..+3 e prefestive
            tom[m:min(n, m + 4)] = True
        fe = R.festivi(nyse)
        pre = np.unique(nyse.searchsorted(fe) - 1)
        fattore[tom] += 0.0015
        fattore[pre[pre >= 0]] += 0.002
    serie, classe, div = {}, {}, {}

    def da_lr(lr, idx):
        return pd.Series(100 * np.exp(np.cumsum(lr)), index=idx)

    serie["SPX"] = da_lr(fattore - 0.019 / 252, nyse)
    serie["OEX"] = da_lr(fattore - 0.019 / 252 + 0.002 * rng.standard_normal(n), nyse)
    serie["DJX"] = da_lr(0.95 * fattore - 0.021 / 252 + 0.004 * rng.standard_normal(n), nyse)
    for a in V.INDICI:
        classe[a], div[a] = "indice", {"SPX": 0.019, "OEX": 0.019, "DJX": 0.021}[a]
    sett = []
    for k, a in enumerate(V.SETTORI):
        beta = rng.uniform(0.7, 1.3)
        lr = beta * fattore + 0.008 * vol * _eps(rng, n)
        if "F2" in E:
            lr = lr + _regimi(rng, n, 120, 400, 0.15 * sd, p=(0.4, 0.4, 0.2))   # F2
        sett.append(lr)
        serie[a], classe[a], div[a] = da_lr(lr, nyse), "settore", 0.0
    serie["KF_MKT"], classe["KF_MKT"], div["KF_MKT"] = da_lr(np.mean(sett, axis=0), nyse), "mercato", 0.0
    m = len(fxcal)
    for a, s in (("BRENT", 0.35), ("HEATOIL", 0.35)):
        lr = s / np.sqrt(252) * _eps(rng, m)
        if "F1" in E:
            lr += _regimi(rng, m, 60, 300, 0.08 * s / np.sqrt(252))
        serie[a], classe[a], div[a] = da_lr(lr, fxcal), "energia", 0.0
    # tassi (percento annuo, mensili) e valute: USD per unità
    mesi = pd.date_range(INIZIO, FINE, freq="MS")
    medie = dict(USD=3.0, EUR=2.0, JPY=0.3, GBP=4.0, CHF=1.0, AUD=5.0, CAD=3.5)
    tassi = {}
    for v, mu in medie.items():
        x = np.zeros(len(mesi))
        x[0] = mu
        for i in range(1, len(mesi)):
            x[i] = x[i - 1] + 0.05 * (mu - x[i - 1]) + 0.25 * rng.standard_normal()
        tassi[v] = np.maximum(x, -0.5)
    tassi = pd.DataFrame(tassi, index=mesi)
    car = R.carry(pd.DataFrame(index=fxcal, columns=V.VALUTE_USD, dtype=float), tassi, 1).fillna(0.0)
    gg = np.r_[1, np.diff(fxcal.values.astype("datetime64[D]").astype(np.int64))]
    usd = {}
    for v in V.VALUTE_USD:
        lr = 0.09 / np.sqrt(252) * _eps(rng, m)
        if "F7" not in E:                                         # parità scoperta: il cambio compensa il carry
            lr = lr - car[v].to_numpy() * gg / 365.0
        if "F1" in E:
            lr = lr + _regimi(rng, m, 60, 300, 0.08 * 0.09 / np.sqrt(252))
        usd[v] = da_lr(lr, fxcal)
    serie.update({"EURUSD": usd["EUR"], "GBPUSD": usd["GBP"], "AUDUSD": usd["AUD"], "USDJPY": 1 / usd["JPY"],
                  "USDCHF": 1 / usd["CHF"], "USDCAD": 1 / usd["CAD"]})
    for a in V.VALUTE:
        classe[a], div[a] = "valuta", 0.0
    for v in V.VALUTE_USD:
        serie[v], classe[v], div[v] = usd[v], "valuta", 0.0
    # eventi d'indice e titoli
    azioni, ev = {}, []
    k = 0
    for anno in range(2000, 2027):
        giorni = nyse[(nyse.year == anno)]
        for tipo in ("uscita", "ingresso"):
            for _ in range(15):
                d = giorni[int(rng.integers(0, len(giorni) - 30))] if anno == 2026 else giorni[int(rng.integers(0, len(giorni)))]
                t = f"T{k:04d}"
                k += 1
                lr = 1.0 * fattore + 0.018 * _eps(rng, n)
                if "F6" in E:
                    p = nyse.get_indexer([d])[0]
                    lr[p + 1:p + 21] += (0.05 if tipo == "uscita" else -0.04) / 20
                inizio = max(0, nyse.get_indexer([d])[0] - int(rng.integers(300, 3000)))
                fine = min(n, nyse.get_indexer([d])[0] + int(rng.integers(100, 3000)))
                azioni[t] = da_lr(lr, nyse).iloc[inizio:fine]
                ev.append(dict(data=d, ticker=t, tipo=tipo, escluso=""))
    rf = pd.Series(0.02 / 252, index=nyse)
    return Dati(serie=serie, classe=classe, div=div, rf_idx=M.indice_rf(rf, FINE), eventi=pd.DataFrame(ev), azioni=azioni,
                tassi=tassi)
