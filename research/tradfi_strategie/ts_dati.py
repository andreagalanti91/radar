"""TradFi strategie · DATI. Riusa la cache e il codice di research/tradfi (tf_dati: importato, non modificato) e legge i dati
delle chiavi (FRED, Tiingo, BCE) da TS_CHIAVI o research/tradfi_strategie/cache_chiavi/ (ignorata da git: le condizioni d'uso
vietano la redistribuzione; i file arrivano come artifact del workflow, DATI_CHIAVI.md).

Nessun rendimento di variante si calcola qui.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TF = HERE.parent / "tradfi"
for p in (str(TF), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import ts_motore as M  # noqa: E402
import ts_varianti as V  # noqa: E402

CHIAVI = Path(os.environ.get("TS_CHIAVI", HERE / "cache_chiavi"))
FINE = "2026-12-18"


@dataclass
class Dati:
    serie: dict                      # asset → chiusure giornaliere (pd.Series)
    classe: dict                     # asset → classe di STRUMENTI
    div: dict                        # asset → dividendo annuo dichiarato (serie di solo prezzo)
    rf_idx: pd.Series                # indice della liquidità
    fine: str = FINE
    eventi: pd.DataFrame | None = None       # F6
    azioni: dict | None = None               # F6: ticker → chiusure rettificate
    tassi: pd.DataFrame | None = None        # F7: mensili, percento annuo, colonne USD + V.VALUTE_USD
    extra: dict = field(default_factory=dict)  # descrittivi (Nasdaq-100, Nikkei)


def valute_usd(serie: dict) -> dict:
    """USD per unità di valuta dai cambi BCE già convertiti (tf_dati): EUR, GBP, AUD diretti; JPY, CHF, CAD inversi."""
    return {"EUR": serie["EURUSD"], "GBP": serie["GBPUSD"], "AUD": serie["AUDUSD"],
            "JPY": 1.0 / serie["USDJPY"], "CHF": 1.0 / serie["USDCHF"], "CAD": 1.0 / serie["USDCAD"]}


def reali(con_chiavi: bool = False) -> Dati:
    import tf_dati as D
    serie, classe, div = {}, {}, {}
    for a in V.INDICI:
        serie[a] = D.leggi(a)["close"]
        classe[a], div[a] = "indice", D.LUNGHI[a][4]
    for a in V.SETTORI:
        serie[a], classe[a], div[a] = D.leggi(a)["close"], "settore", 0.0
    serie["KF_MKT"], classe["KF_MKT"], div["KF_MKT"] = D.leggi("KF_MKT")["close"], "mercato", 0.0
    for a in V.ENERGIA:
        serie[a], classe[a], div[a] = D.leggi(a)["close"], "energia", 0.0
    for a in V.VALUTE:
        serie[a], classe[a], div[a] = D.leggi(a)["close"], "valuta", 0.0
    for a, s in valute_usd(serie).items():
        serie[a], classe[a], div[a] = s, "valuta", 0.0
    rf = D._kf_csv("F-F_Research_Data_Factors_daily_CSV.zip")["RF"]
    dati = Dati(serie=serie, classe=classe, div=div, rf_idx=M.indice_rf(rf, FINE))
    if con_chiavi:
        carica_chiavi(dati)
    return dati


# ================================================================================================ dati delle chiavi (fase 2b)
FRED_TASSI = {   # valuta → serie FRED in ordine di preferenza (mensili OCSE: interbancario 3 mesi, poi tasso overnight)
    "USD": ["IR3TIB01USM156N", "IRSTCI01USM156N"],
    "EUR": ["IR3TIB01EZM156N", "IRSTCI01EZM156N"],
    "JPY": ["IR3TIB01JPM156N", "IRSTCI01JPM156N"],
    "GBP": ["IR3TIB01GBM156N", "IRSTCI01GBM156N"],
    "CHF": ["IR3TIB01CHM156N", "IRSTCI01CHM156N"],
    "AUD": ["IR3TIB01AUM156N", "IRSTCI01AUM156N"],
    "CAD": ["IR3TIB01CAM156N", "IRSTCI01CAM156N"],
}
FRED_INDICI = {"NDX": "NASDAQ100", "N225": "NIKKEI225"}           # solo descrittivi
BCE_EURIBOR = "FM/M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA"              # EUR: ripiego dopo le serie FRED


def _fred(nome: str) -> pd.Series:
    p = CHIAVI / "fred" / f"{nome}.json"
    if not p.exists():
        return pd.Series(dtype=float)
    obs = json.loads(p.read_text())["observations"]
    s = pd.Series({pd.Timestamp(o["date"]): pd.to_numeric(o["value"], errors="coerce") for o in obs}, dtype=float)
    return s.dropna().sort_index()


def tassi_mensili() -> pd.DataFrame | None:
    """Tasso a breve mensile per valuta (percento annuo): la prima serie della lista; i mesi mancanti si riempiono con la
    successiva (EUR anche con l'Euribor 3 mesi della BCE). Nessun valore inventato oltre l'ultimo dato."""
    cols = {}
    for v, lista in FRED_TASSI.items():
        s = pd.Series(dtype=float)
        for nome in lista:
            x = _fred(nome)
            s = x if not len(s) else s.combine_first(x)
        if v == "EUR":
            p = CHIAVI / "bce" / "euribor3m.csv"
            if p.exists():
                x = pd.read_csv(p, usecols=["TIME_PERIOD", "OBS_VALUE"])
                x = pd.Series(pd.to_numeric(x["OBS_VALUE"], errors="coerce").to_numpy(),
                              index=pd.to_datetime(x["TIME_PERIOD"])).dropna()
                s = x if not len(s) else s.combine_first(x)
        if len(s):
            s.index = s.index.to_period("M").to_timestamp()
            cols[v] = s
    if len(cols) < len(FRED_TASSI):
        return None
    return pd.DataFrame(cols).sort_index()


def azioni_tiingo() -> dict:
    """ticker fja05680 → chiusure rettificate (adjClose) da cache_chiavi/tiingo/prezzi/<ticker fja>.json."""
    d = CHIAVI / "tiingo" / "prezzi"
    out = {}
    if not d.exists():
        return out
    for p in sorted(d.glob("*.json")):
        x = json.loads(p.read_text())
        if not x:
            continue
        df = pd.DataFrame(x)
        s = pd.Series(df["adjClose"].astype(float).to_numpy(), index=pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize())
        out[p.stem.replace("__", "/")] = s[s.index <= FINE].sort_index()
    return out


def carica_chiavi(dati: Dati) -> None:
    import tf_dati as D
    import ts_regole as R
    t = tassi_mensili()
    if t is not None:
        dati.tassi = t
    az = azioni_tiingo()
    if az:
        cst = pd.read_csv(D.CACHE / "sp500_costituenti.csv")
        ev = R.eventi_sp500(cst)
        dati.azioni = az
        dati.eventi = R.filtra_eventi(ev, az, dati.serie["SPX"].index)
    for k, nome in FRED_INDICI.items():
        s = _fred(nome)
        if len(s):
            dati.extra[k] = s[s.index <= FINE]


def impronte_chiavi(scrivi: bool = False) -> pd.DataFrame:
    rows = [dict(file=str(p.relative_to(CHIAVI)), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), byte=p.stat().st_size)
            for p in sorted(CHIAVI.rglob("*")) if p.is_file()] if CHIAVI.exists() else []
    out = pd.DataFrame(rows, columns=["file", "sha256", "byte"])
    if scrivi:
        out.to_csv(HERE / "impronte_chiavi.csv", index=False)
    return out
