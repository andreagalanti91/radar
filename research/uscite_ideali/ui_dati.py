"""uscite_ideali · DATI (sola lettura; PREREG.md §3). Nessun file del repo viene scritto da questo modulo.

Principali (frame congelati al 24/11/2026, gli stessi delle lezioni 132–142 e di research/uscite):
  BTC18 = research/w32_ufficiale/f_lungo.csv.gz dal 01/01/2018 · BTC21 = f_tool.csv.gz dal 01/01/2021 ·
  ETH21 = research/w32_asset2 (cfeats "ETH") dal 11/01/2021.
Alt (conferma per potenza): monete di radar/scanner_universo.json (129, BTC ed ETH esclusi) con i file seme di
research/w32_asset2/crypto/data (cfeats: storia dal 01/09/2019, fine = ultimo giorno del perp ≤ 24/11/2026), test dal giorno
`completa_da` di universe.csv (o dal campo `da` dello scanner se più tardi), almeno 365 giorni di test, liquidità: mediana del
volume giornaliero del perp in dollari (volume × chiusura) sul periodo di test ≥ 5 M$. Sensibilità: tutte le valutabili/brevi
di universe.csv (anche delistate), stessi filtri.
Fonti delle uscite: flusso perp aggregato Binance+Bybit+OKX (research/uscite/regole.flusso_aggregato, solo BTC/ETH; altrove il
pf14z del frame, come la riserva del registro sulla carta), funding del frame, DVOL Deribit giornaliero
(research/opzioni_direzione/dati/dvol_{BTC,ETH}_1D.csv, dal 24/03/2021).
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, ROOT / "research" / "dati_nuovi", ROOT / "research" / "w32_asset2", ROOT / "research" / "uscite"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
from radar import weekly as W  # noqa: E402

END = "2026-11-24"
S_FINE, P_INIZIO = "2023-12-31", "2024-01-01"          # sviluppo (S) fino al 2023, prova (P) dal 2024
NV = ("2018-01-01", "2020-12-31")                        # anni non visti di BTC (fetta della corsa dal 2018)
PRINCIPALI = {"BTC18": ("BTC", True, "2018-01-01"), "BTC21": ("BTC", False, "2021-01-01"), "ETH21": ("ETH", False, "2021-01-11")}
RIF_W32 = {"BTC18": 242755, "BTC21": 84820, "ETH21": 39572}   # equity ufficiale (research/uscite/README.md, dati al 24/11/2026)
LIQ_MIN_USD = 5e6
MIN_GIORNI = 365
SEED_DIR = ROOT / "research" / "w32_asset2" / "crypto" / "data"
DVOL_DIR = ROOT / "research" / "opzioni_direzione" / "dati"


# ------------------------------------------------------------------------------------------------ frame
def frame_principale(nome: str) -> pd.DataFrame:
    import motore as M  # research/dati_nuovi/motore.py (frame ufficiali)
    asset, lungo, _ = PRINCIPALI[nome]
    f = M.frame(asset, long=lungo)
    return f[(f["close"].notna()) & (f.index <= END)]


def frame_alt(ticker: str) -> pd.DataFrame | None:
    import lib as L  # research/w32_asset2/lib.py
    f = L.cfeats(ticker)
    if f is None:
        return None
    return f[(f["close"].notna()) & (f.index <= END)]


def _perp(ticker: str) -> pd.DataFrame | None:
    p = SEED_DIR / f"{ticker}_perp.csv.gz"
    return pd.read_csv(p, index_col=0, parse_dates=True) if p.exists() else None


@lru_cache(maxsize=2)
def universo(tipo: str = "scanner") -> pd.DataFrame:
    """Elenco delle alt con inizio del test, fine, giorni, liquidità e inclusione (colonna `incluso`, `motivo`).
    tipo "scanner" (primario) o "tutte" (sensibilità: valutabili e brevi di universe.csv, anche delistate)."""
    u = pd.read_csv(ROOT / "research" / "w32_asset2" / "crypto" / "universe.csv").set_index("ticker")
    if tipo == "scanner":
        sc = json.loads((ROOT / "radar" / "scanner_universo.json").read_text())["monete"]
        el = [(m["ticker"], m.get("da")) for m in sc]
    else:
        x = u[u["classe"].isin(["valutabile", "breve"])]
        el = [(t, None) for t in x.index]
    rows = []
    for t, da in el:
        if t in ("BTC", "ETH"):
            continue
        st = u.loc[t, "completa_da"] if t in u.index else None
        r = dict(ticker=t, inizio=None, fine=None, giorni=0, liq_musd=np.nan, incluso=False, motivo="")
        if not isinstance(st, str):
            rows.append(dict(r, motivo="senza inizio della versione completa")); continue
        if isinstance(da, str) and da > st:
            st = da
        f = frame_alt(t)
        pp = _perp(t)
        if f is None or pp is None or not len(f):
            rows.append(dict(r, inizio=st, motivo="senza dati")); continue
        fine = f.index[-1]
        giorni = (fine - pd.Timestamp(st)).days
        x = pp[(pp.index >= st) & (pp.index <= fine)]
        liq = float((x["volume"] * x["close"]).median()) if len(x) else np.nan
        r.update(inizio=st, fine=str(fine.date()), giorni=giorni, liq_musd=round(liq / 1e6, 2))
        if giorni < MIN_GIORNI:
            r["motivo"] = f"test < {MIN_GIORNI} giorni"
        elif not (liq >= LIQ_MIN_USD):
            r["motivo"] = "liquidità < 5 M$/giorno"
        else:
            r["incluso"] = True
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ fonti delle uscite
def _flow_base(f: pd.DataFrame, agg: pd.Series | None) -> pd.Series:
    """Media a 3 giorni ritardata di un giorno (come W3.2 live_flow) del flusso aggregato dove esiste, altrimenti pf14z."""
    s = f["pf14z"] if agg is None else agg.reindex(f.index).where(lambda z: z.notna(), f["pf14z"])
    return s.rolling(W.FLOW_N, min_periods=2).mean().shift(1)


def segnali_flow(f: pd.DataFrame, asset: str | None, n: int = 14) -> tuple[np.ndarray, np.ndarray]:
    """F4-FLOW (research/uscite/regole.py _segnali "FLOW"): contro il long = flusso < 0 da n giorni consecutivi, contro lo short
    = flusso > 0. Vero nel giorno t = alla chiusura di t (dati fino a t−1); l'uscita si esegue all'apertura di t+1."""
    agg = None
    if asset in ("BTC", "ETH"):
        import regole as R  # research/uscite/regole.py
        agg = R.flusso_aggregato(asset)
    lf = _flow_base(f, agg)
    a = ((lf < 0).rolling(n).sum() == n).fillna(False)
    b = ((lf > 0).rolling(n).sum() == n).fillna(False)
    return a.to_numpy(bool), b.to_numpy(bool)


def segnali_funding(f: pd.DataFrame, q: float = 0.90, win: int = 365) -> tuple[np.ndarray, np.ndarray]:
    """A10 FUND: funding medio a 7 giorni del frame, ritardato di un giorno; contro il long se sopra il quantile q dei `win`
    valori precedenti (lato long affollato), contro lo short se sotto il quantile 1 − q. Minimo 180 osservazioni."""
    x = f["funding"].fillna(0).rolling(7).mean().shift(1)
    hi = x.shift(1).rolling(win, min_periods=180).quantile(q)
    lo = x.shift(1).rolling(win, min_periods=180).quantile(1 - q)
    a = ((x > hi) & hi.notna()).fillna(False)
    b = ((x < lo) & lo.notna()).fillna(False)
    return a.to_numpy(bool), b.to_numpy(bool)


def dvol(asset: str, idx: pd.DatetimeIndex) -> np.ndarray:
    """Chiusura giornaliera del DVOL (in punti, es. 55 = 55%) sull'indice del frame; buchi riempiti al più per 3 giorni;
    NaN dove manca (prima del 24/03/2021, alt). Il valore del giorno t è noto alla chiusura di t."""
    if asset not in ("BTC", "ETH"):
        return np.full(len(idx), np.nan)
    d = pd.read_csv(DVOL_DIR / f"dvol_{asset}_1D.csv", parse_dates=["t"]).set_index("t")["close"]
    d.index = d.index.normalize()
    d = d[~d.index.duplicated(keep="last")]
    return d.reindex(idx).ffill(limit=3).to_numpy(float)


def atr_giornaliero(f: pd.DataFrame, n: int = 14) -> np.ndarray:
    """ATR di Wilder a n giorni sulle candele giornaliere (valore del giorno t noto alla chiusura di t)."""
    c = f["close"]
    tr = pd.concat([f["high"] - f["low"], (f["high"] - c.shift()).abs(), (f["low"] - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean().to_numpy(float)
