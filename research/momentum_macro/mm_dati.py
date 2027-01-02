"""momentum_macro · voci, punteggio e prezzi (PREREG + DEVIAZIONI). Funzioni pure: prendono le serie grezze, non leggono esiti."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATI = HERE / "dati"
VOCI = ["liquidita", "moneta", "inflazione", "sussidi", "disoccupazione", "produzione", "credito", "tassi", "dollaro"]
NOMI = dict(liquidita="Liquidità netta", moneta="Moneta (M2)", inflazione="Inflazione (CPI)", sussidi="Richieste di sussidio",
            disoccupazione="Disoccupazione", produzione="Produzione ind.", credito="Spread credito", tassi="Treasury 2 anni", dollaro="Dollaro")
LAG = dict(WALCL=8, WTREGEN=8, ICNSA=8, DTWEXBGS=8, RRPONTSYD=1, BAA10Y=1, DGS2=1)   # giorni fra la data del dato e quando si usa
EPOCA = ["M2SL", "INDPRO", "UNRATE", "CPIAUCNS"]
G13 = 91
MAX_ETA, MAX_MESI, MIN_VOCI = 45, 3, 4
MESI = pd.date_range("1985-12-31", "2026-12-31", freq="ME")


# ------------------------------------------------------------------ lettura
def leggi() -> dict:
    r = {}
    for s in LAG:
        d = pd.read_csv(DATI / f"{s}.csv.gz", index_col=0, parse_dates=True)[s].astype(float)
        r[s] = d.sort_index()
    for s in EPOCA:
        r[s] = pd.read_csv(DATI / f"{s}_epoca.csv.gz", parse_dates=["vintage", "date"])
    c = pd.read_csv(DATI / "CPIAUCNS.csv.gz", index_col=0, parse_dates=True)["CPIAUCNS"].astype(float)
    r["CPI_oggi"] = c
    return r


def tronca(r: dict, T: pd.Timestamp) -> dict:
    """Solo ciò che era uscito entro T (per il test sull'anticipazione del futuro)."""
    o = {s: r[s][r[s].index + pd.Timedelta(days=LAG[s]) <= T] for s in LAG}
    for s in EPOCA:
        o[s] = r[s][r[s]["vintage"] <= T]
    c = r["CPI_oggi"]
    o["CPI_oggi"] = c[c.index + pd.offsets.MonthEnd(2) <= T]       # mese m noto a fine mese m+1
    return o


# ------------------------------------------------------------------ voci
def nota(s: pd.Series, lag: int, t: pd.Timestamp, eta: int = MAX_ETA) -> tuple[float, pd.Timestamp | None]:
    """(valore, data) dell'ultimo dato usabile in t; NaN se manca o è troppo vecchio."""
    k = s.index.searchsorted(t - pd.Timedelta(days=lag), side="right") - 1
    if k < 0 or (t - s.index[k]).days > eta:
        return np.nan, None
    return float(s.iloc[k]), s.index[k]


def segno(x: float, tol: float = 1e-9) -> float:
    return np.nan if not np.isfinite(x) else float(np.sign(x)) if abs(x) > tol else 0.0


def liquidita(r: dict, t: pd.Timestamp) -> tuple[float, pd.Timestamp | None]:
    """WALCL e WTREGEN in milioni, RRPONTSYD in miliardi → milioni."""
    a, d = nota(r["WALCL"], LAG["WALCL"], t)
    b, _ = nota(r["WTREGEN"], LAG["WTREGEN"], t)
    c, _ = nota(r["RRPONTSYD"], LAG["RRPONTSYD"], t, 10 ** 6)
    return a - b - (0.0 if np.isnan(c) else c) * 1000, d


def mensile(r: dict, s: str, t: pd.Timestamp) -> pd.Series:
    """Valori noti a fine mese t, con i mesi mancanti = NaN; vuota se l'ultimo mese è troppo vecchio."""
    e = r[s]
    v = e[e["vintage"] == t].set_index("date")["value"] if s in r else pd.Series(dtype=float)
    if s == "CPIAUCNS" and not len(v):                              # prima dell'archivio: mese m noto a fine mese m+1
        c = r["CPI_oggi"]
        v = c[(c.index + pd.offsets.MonthEnd(2) <= t) & (c.index > t - pd.DateOffset(months=27))]
    if not len(v):
        return v
    v = v.sort_index()
    v = v.reindex(pd.date_range(v.index[0], v.index[-1], freq="MS"))
    u = v.index[-1]
    return v if (t.year - u.year) * 12 + t.month - u.month <= MAX_MESI else v.iloc[:0]


def _x(v: pd.Series, k: int) -> float:
    """Valore k mesi prima dell'ultimo (0 = ultimo)."""
    return float(v.iloc[-1 - k]) if len(v) > k else np.nan


def media3(v: pd.Series, k: int = 0) -> float:
    x = [_x(v, k + j) for j in range(3)]
    x = [a for a in x if np.isfinite(a)]
    return float(np.mean(x)) if len(x) >= 2 else np.nan


def voci(r: dict, t: pd.Timestamp) -> dict:
    """{voce: (segno, valore di oggi, valore di confronto, data del dato)} a fine mese t."""
    o = {}
    p = t - pd.Timedelta(days=G13)
    a, d = liquidita(r, t); b, _ = liquidita(r, p)
    o["liquidita"] = (segno(a - b), a / 1000, b / 1000, d)          # miliardi
    v = mensile(r, "M2SL", t)
    y = lambda k: 100 * (_x(v, k) / _x(v, k + 12) - 1)              # noqa: E731
    o["moneta"] = (segno(y(0) - y(3)), y(0), y(3), v.index[-1] if len(v) else None)
    v = mensile(r, "CPIAUCNS", t)
    z = lambda k: round(100 * (_x(v, k) / _x(v, k + 12) - 1), 1)    # noqa: E731
    o["inflazione"] = (segno(-(z(0) - z(3)), 1e-6), z(0), z(3), v.index[-1] if len(v) else None)
    s = r["ICNSA"]
    k = s.index.searchsorted(t - pd.Timedelta(days=LAG["ICNSA"]), side="right")
    w = s.iloc[max(0, k - 69):k]
    if len(w) == 69 and (t - w.index[-1]).days <= MAX_ETA:          # 4 + 52 + 13 settimane
        m = w.rolling(4).mean().to_numpy()
        a, b = 100 * (m[-1] / m[-53] - 1), 100 * (m[-14] / m[-66] - 1)
        o["sussidi"] = (segno(-(a - b)), a, b, w.index[-1])
    else:
        o["sussidi"] = (np.nan, np.nan, np.nan, None)
    v = mensile(r, "UNRATE", t)
    a, b = media3(v), media3(v, 3)
    o["disoccupazione"] = (np.nan if not np.isfinite(a - b) else (1.0 if a <= b + 1e-9 else -1.0), a, b, v.index[-1] if len(v) else None)
    v = mensile(r, "INDPRO", t)
    o["produzione"] = (segno(_x(v, 0) - _x(v, 3)), _x(v, 0), _x(v, 3), v.index[-1] if len(v) else None)
    for n, s, g in (("credito", "BAA10Y", -1), ("tassi", "DGS2", -1), ("dollaro", "DTWEXBGS", -1)):
        a, d = nota(r[s], LAG[s], t); b, _ = nota(r[s], LAG[s], p)
        o[n] = (segno(g * (a - b)), a, b, d)
    return o


def tabella(r: dict, mesi=MESI) -> pd.DataFrame:
    """Segni delle voci per fine mese."""
    return pd.DataFrame({t: {k: v[0] for k, v in voci(r, t).items()} for t in mesi}).T[VOCI].astype(float)


def punteggio(S: pd.DataFrame, senza: tuple = ()) -> pd.Series:
    c = [x for x in VOCI if x not in senza]
    return S[c].mean(axis=1).where(S[c].notna().sum(axis=1) >= MIN_VOCI)


# ------------------------------------------------------------------ prezzi
def _csv(p: Path, c: str = "close") -> pd.Series:
    return pd.read_csv(p, index_col=0, parse_dates=True)[c].astype(float).dropna()


def _attacca(a: pd.Series, b: pd.Series) -> pd.Series:
    """Continua a con le variazioni di b dopo l'ultima data comune."""
    u = a.index.intersection(b.index)[-1]
    x = b[b.index > u] / b[u] * a[u]
    return pd.concat([a[:u], x])


def spx() -> pd.Series:
    d = ROOT / "research" / "multi_asset" / "data"
    p, tr = _csv(d / "SPX.csv.gz"), _csv(d / "SPXTR.csv.gz")
    p = _attacca(p, _csv(DATI / "SP500.csv.gz", "SP500"))
    tr = _attacca(tr, p)
    i = tr.index[0]
    return pd.concat([p[:i].iloc[:-1] / p[i] * tr[i], tr])["1984":]


def oro() -> tuple[pd.Series, pd.Series]:
    """(medie mensili della Banca Mondiale indicizzate a fine mese, future giornalieri prolungati con PAXG)."""
    m = pd.read_csv(DATI / "oro_banca_mondiale.csv")
    m = pd.Series(m["oro_medio"].to_numpy(float), index=pd.to_datetime(m["mese"] + "-01") + pd.offsets.MonthEnd(0))
    f = _csv(ROOT / "research" / "multi_asset" / "data" / "GOLD.csv.gz")
    return m, _attacca(f, pd.read_csv(DATI / "paxg.csv", index_col=0, parse_dates=True)["close"])


def btc_frame() -> pd.DataFrame:
    return pd.read_csv(DATI / "btc_frame.csv.gz", index_col=0, parse_dates=True)


def btc() -> pd.Series:
    f = btc_frame()["close"]
    b = _csv(ROOT / "research" / "margini_w32" / "dati" / "bitstamp_btcusd_1d.csv.gz")
    return pd.concat([b[b.index < f.index[0]], f])


def cassa() -> pd.Series:
    """Indice della liquidità: DFF composto per giorno di calendario (base 360)."""
    d = pd.read_csv(DATI / "DFF.csv.gz", index_col=0, parse_dates=True)["DFF"]["1984":]
    d = d.reindex(pd.date_range(d.index[0], "2027-01-02")).ffill()
    return (1 + d / 36000).cumprod().shift(1, fill_value=1.0)


def dopo(p: pd.Series, t: pd.Timestamp) -> tuple[float, pd.Timestamp | None]:
    """Primo prezzo di chiusura dopo t (entro 7 giorni)."""
    k = p.index.searchsorted(t, side="right")
    if k >= len(p) or (p.index[k] - t).days > 7:
        return np.nan, None
    return float(p.iloc[k]), p.index[k]


def futuro(p: pd.Series, c: pd.Series, mesi: pd.DatetimeIndex, h: int, medie: pd.Series | None = None) -> pd.Series:
    """Rendimento logaritmico in eccesso fra il primo prezzo dopo t e il primo dopo t+h mesi. medie = oro prima dei future:
    per le partenze precedenti al primo prezzo di p si usano le medie dei mesi t+1 e t+h+1."""
    o = {}
    for t in mesi:
        e = t + pd.offsets.MonthEnd(h)
        if medie is not None and t < p.index[0] + pd.offsets.MonthEnd(0):
            i, j = t + pd.offsets.MonthEnd(1), e + pd.offsets.MonthEnd(1)
            o[t] = np.log(medie.get(j, np.nan) / medie.get(i, np.nan)) - np.log(c[j] / c[i])
            continue
        (a, i), (b, j) = dopo(p, t), dopo(p, e)
        o[t] = np.nan if i is None or j is None else np.log(b / a) - np.log(c[j] / c[i])
    return pd.Series(o, dtype=float)


def sopra_media(p: pd.Series, mesi: pd.DatetimeIndex, n: int = 10) -> pd.Series:
    """1 se l'ultima chiusura del mese è sopra la media delle ultime n chiusure mensili (compresa), 0 altrimenti."""
    m = p.resample("ME").last()
    a = m.rolling(n).mean()
    return (m > a).astype(float).where(a.notna()).reindex(mesi)


if __name__ == "__main__":                                          # congela BTC e PAXG (nessun esito)
    import sys
    sys.path[:0] = [str(ROOT)]
    import radar.data as D
    from radar.features import build_features
    ft = build_features(D.load_all()); ft = ft[ft["close"].notna()]
    old = pd.read_csv(ROOT / "research/w32_ufficiale/f_lungo.csv.gz", index_col=0, parse_dates=True)
    fl = pd.concat([old[old.index < ft.index[0]], ft[[c for c in old if c in ft]]]).sort_index()
    for c in ("pf14z", "funding"):
        fl[c] = ft[c].reindex(fl.index).fillna(old[c].reindex(fl.index))
    fl.to_csv(DATI / "btc_frame.csv.gz", float_format="%.17g")
    g = pd.read_csv(ROOT / "data" / "macro.csv"); g = g[g["key"] == "gold"].set_index("date")["close"]
    g.to_csv(DATI / "paxg.csv")
    print(fl.index[0].date(), fl.index[-1].date(), len(fl), g.index[0], g.index[-1])
