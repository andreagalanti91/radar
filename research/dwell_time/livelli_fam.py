"""dwell_time · famiglie di livelli L1–L6 (PREREG.md sez. 4), senza dati futuri.

Ogni livello del giorno t (UTC) usa SOLO le candele orarie con apertura < t 00:00 (quindi il giornaliero fino a t-1) e resta
fisso per tutte le ore del giorno t. Il giornaliero è ricostruito dalle candele orarie Binance spot (stessa fonte per BTC ed ETH).
- L1 struttura: radar.livelli.struttura(giornaliero fino a t-1, px = chiusura di t-1) (la mappa del tool, importata non riscritta)
- L2 estremi: massimo e minimo dei 20 e dei 55 giorni completi precedenti (4 livelli)
- L3 EMA 21 settimane: EMA(21, adjust=False) delle chiusure settimanali W-SUN complete fino a t-1 (la EMA21w di W3.2)
- L4 numeri tondi: multipli di 5.000 $ (BTC) / 250 $ (ETH) entro ±20% dalla chiusura di t-1
- L5 profilo di volume 30 giorni: ultime 720 ore, griglia logaritmica fissa a passi dello 0,5%, volume in USDT ripartito
  sulla parte del range orario che cade in ogni fascia; POC, VAH e VAL (area di valore 70%, espansione classica dal POC)
- L6 tempo al prezzo (TPO) 30 giorni: stessa griglia; per fascia il numero di ore il cui range la tocca; fino a 3 picchi locali
  (il più alto per primo, a parità il più vicino alla chiusura di t-1) distanti almeno 4 fasce (~2%) l'uno dall'altro
Chiave di ogni livello (serve al placebo): prezzo in centesimi (L1, L2, L4, L5, L6); L3 chiave unica 0.
ATR giornaliero noto al giorno t = ATR(14) di Wilder fino a t-1, stessa formula di radar.livelli.atr.
Uso (lo chiama esegui.py): costruisci(asset) -> (giorni, livelli) e salva dati/livelli_<ASSET>.csv.gz, dati/giorni_<ASSET>.csv.gz.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[1]
DATI = QUI / "dati"
sys.path.insert(0, str(ROOT))
from radar import livelli  # noqa: E402

FAMIGLIE = {"L1": "supporti e resistenze di struttura (mappa del tool)", "L2": "massimi e minimi a 20 e 55 giorni",
            "L3": "EMA 21 settimane (quella di W3.2)", "L4": "numeri tondi", "L5": "profilo di volume 30 giorni (POC, VAH, VAL)",
            "L6": "tempo al prezzo 30 giorni (picchi TPO)"}
INIZIO_LIVELLI = "2018-01-25"      # una settimana prima degli eventi (sez. 8): serve solo alla finestra di freschezza
PASSO_TONDO = {"BTC": 5000.0, "ETH": 250.0}
RAGGIO_TONDO = 0.20
GIORNI_PROFILO = 30
B = float(np.log(1.005))           # fascia della griglia logaritmica fissa
QUOTA_VA = 0.70
TPO_PICCHI, TPO_DIST = 3, 4
EXT = (20, 55)
EMA_W = 21
ATR_N = 14


# ------------------------------------------------------------------------------------------------------------ dati
def carica_orario(asset: str) -> pd.DataFrame:
    """Candele orarie su griglia completa; `manca` = ora assente nella fonte (prezzi riempiti con l'ultima chiusura, volume 0)."""
    h = pd.read_csv(DATI / f"{asset}_1h.csv.gz", index_col=0)
    h.index = pd.to_datetime(h.index, format="ISO8601")   # deviazione 2: pandas 3 non converte formati misti (.000)
    h = h.sort_index()
    h = h[~h.index.duplicated(keep="last")]
    g = pd.date_range(h.index[0], h.index[-1], freq="h")
    h = h.reindex(g)
    h["manca"] = h["close"].isna()
    h["close"] = h["close"].ffill()
    for c in ("open", "high", "low"):
        h[c] = h[c].fillna(h["close"])
    for c in ("volume", "quote_volume", "taker_buy_quote"):
        h[c] = h[c].fillna(0.0)
    h.index.name = "t"
    return h


def giornaliero(h: pd.DataFrame) -> pd.DataFrame:
    """Giornaliero UTC dalle sole ore presenti (giorni senza ore esclusi)."""
    x = h[~h["manca"]]
    d = x.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last", "quote_volume": "sum"})
    d["ore"] = x["close"].resample("1D").count()
    return d[d["ore"] > 0]


def atr_serie(d: pd.DataFrame, n: int = ATR_N) -> pd.Series:
    """Stessa formula di radar.livelli.atr, come serie: il valore in t è livelli.atr(d.loc[:t])."""
    c = d["close"]
    tr = pd.concat([d["high"] - d["low"], (d["high"] - c.shift()).abs(), (d["low"] - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


# ------------------------------------------------------------------------------------------------------------ profili
def _fasce(lo: np.ndarray, hi: np.ndarray):
    ll, lh = np.log(lo), np.log(hi)
    k0, k1 = int(np.floor(ll.min() / B)), int(np.floor(lh.max() / B))
    k = np.arange(k0, k1 + 1)
    return ll, lh, k, k * B, (k + 1) * B


def profilo(lo: np.ndarray, hi: np.ndarray, cl: np.ndarray, vol: np.ndarray):
    """Volume e TPO per fascia della griglia fissa. Ritorna (k, volume, tpo)."""
    ll, lh, k, e0, e1 = _fasce(lo, hi)
    ov = np.clip(np.minimum(lh[:, None], e1[None, :]) - np.maximum(ll[:, None], e0[None, :]), 0.0, None)
    span = lh - ll
    zero = span <= 0
    w = ov / np.where(zero, 1.0, span)[:, None]
    tocca = (ov > 0)
    if zero.any():
        kc = np.clip(np.floor(np.log(cl[zero]) / B).astype(int) - k[0], 0, len(k) - 1)
        w[zero] = 0.0
        tocca[zero] = False
        w[np.nonzero(zero)[0], kc] = 1.0
        tocca[np.nonzero(zero)[0], kc] = True
    return k, (w * vol[:, None]).sum(axis=0), tocca.sum(axis=0)


def _centro(k: int) -> float:
    return float(np.exp((k + 0.5) * B))


def livelli_profilo(lo, hi, cl, vol, px: float) -> tuple[list[float], list[float]]:
    """(L5: POC, VAH, VAL) e (L6: fino a 3 picchi TPO)."""
    k, v, tpo = profilo(lo, hi, cl, vol)
    l5 = []
    if v.sum() > 0:
        p = int(np.argmax(v))
        a = b = p
        tot, acc = v.sum(), v[p]
        while acc < QUOTA_VA * tot and (a > 0 or b < len(v) - 1):
            su = v[b + 1] if b < len(v) - 1 else -1.0
            giu = v[a - 1] if a > 0 else -1.0
            if su >= giu:
                b += 1
                acc += v[b]
            else:
                a -= 1
                acc += v[a]
        l5 = [_centro(k[p]), float(np.exp((k[b] + 1) * B)), float(np.exp(k[a] * B))]
    pad = np.r_[-1, tpo, -1]
    loc = np.nonzero((tpo >= pad[:-2]) & (tpo >= pad[2:]) & (tpo > 0))[0]
    kpx = np.floor(np.log(px) / B)
    loc = sorted(loc, key=lambda i: (-tpo[i], abs(k[i] - kpx)))
    sel: list[int] = []
    for i in loc:
        if all(abs(i - j) >= TPO_DIST for j in sel):
            sel.append(int(i))
        if len(sel) == TPO_PICCHI:
            break
    return l5, [_centro(k[i]) for i in sel]


def tondi(px: float, passo: float) -> list[float]:
    a, b = int(np.ceil(px * (1 - RAGGIO_TONDO) / passo)), int(np.floor(px * (1 + RAGGIO_TONDO) / passo))
    return [float(m * passo) for m in range(max(a, 1), b + 1)]


# ------------------------------------------------------------------------------------------------------------ un giorno
def livelli_giorno(h_prima: pd.DataFrame, asset: str, t: pd.Timestamp) -> dict[str, list[float]]:
    """Definizione diretta su dati TRONCATI (solo ore con apertura < giorno t): usata dal controllo anti look-ahead."""
    d = giornaliero(h_prima)
    px = float(d["close"].iloc[-1])
    out = {"L1": [float(z["prezzo"]) for z in livelli.struttura(d[["open", "high", "low", "close"]], px)]}
    l2 = []
    for n in EXT:
        if len(d) >= n:
            l2 += [float(d["high"].iloc[-n:].max()), float(d["low"].iloc[-n:].min())]
    out["L2"] = l2
    wk = d["close"].resample("W-SUN").last()
    wk = wk[wk.index <= d.index[-1]]
    e = wk.ewm(span=EMA_W, adjust=False, min_periods=EMA_W).mean().dropna()
    out["L3"] = [float(e.iloc[-1])] if len(e) else []
    out["L4"] = tondi(px, PASSO_TONDO[asset])
    x = h_prima[~h_prima["manca"]]
    x = x[(x.index >= t - pd.Timedelta(days=GIORNI_PROFILO)) & (x.index < t)]
    l5, l6 = livelli_profilo(x["low"].to_numpy(float), x["high"].to_numpy(float), x["close"].to_numpy(float),
                             x["quote_volume"].to_numpy(float), px)
    out["L5"], out["L6"] = l5, l6
    return out


# ------------------------------------------------------------------------------------------------------------ tutto lo storico
def costruisci(asset: str, h: pd.DataFrame | None = None, salva: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """giorni: indice = giorno t, colonne close_prev, atr_prev (noti all'inizio di t); livelli: day, fam, value, key."""
    h = carica_orario(asset) if h is None else h
    d = giornaliero(h)
    atr = atr_serie(d)
    hi = {n: d["high"].rolling(n).max() for n in EXT}
    lo = {n: d["low"].rolling(n).min() for n in EXT}
    wk = d["close"].resample("W-SUN").last()
    wk = wk[wk.index <= d.index[-1]]
    ema = wk.ewm(span=EMA_W, adjust=False, min_periods=EMA_W).mean()
    hx = h[~h["manca"]]

    LO, HI, CL, VO = (hx[c].to_numpy(float) for c in ("low", "high", "close", "quote_volume"))
    righe, gg = [], []
    giorni = d.index[d.index >= pd.Timestamp(INIZIO_LIVELLI)]
    for t in giorni:
        i = d.index.get_loc(t)
        if i < 1 or d.index[i - 1] != t - pd.Timedelta(days=1):
            continue                                     # giorno precedente assente: nessun livello (dichiarato nei controlli)
        prev = d.index[i - 1]
        px = float(d["close"].iloc[i - 1])
        gg.append({"day": t, "close_prev": px, "atr_prev": float(atr.iloc[i - 1])})
        add = lambda fam, vals: righe.extend({"day": t, "fam": fam, "value": float(v), "key": int(round(v * 100))}
                                            for v in vals if np.isfinite(v))
        add("L1", [z["prezzo"] for z in livelli.struttura(d[["open", "high", "low", "close"]].iloc[:i], px)])
        add("L2", [s.iloc[i - 1] for n in EXT for s in (hi[n], lo[n]) if i >= n])
        e = ema[ema.index <= prev]
        if len(e) and np.isfinite(e.iloc[-1]):
            righe.append({"day": t, "fam": "L3", "value": float(e.iloc[-1]), "key": 0})
        add("L4", tondi(px, PASSO_TONDO[asset]))
        a, b = hx.index.searchsorted(t - pd.Timedelta(days=GIORNI_PROFILO)), hx.index.searchsorted(t)
        if b - a > 0:
            l5, l6 = livelli_profilo(LO[a:b], HI[a:b], CL[a:b], VO[a:b], px)
            add("L5", l5)
            add("L6", l6)
    G = pd.DataFrame(gg).set_index("day")
    Lv = pd.DataFrame(righe)
    if salva:
        G.to_csv(DATI / f"giorni_{asset}.csv.gz")
        Lv.to_csv(DATI / f"livelli_{asset}.csv.gz", index=False)
    return G, Lv


def verifica_troncamento(asset: str, h: pd.DataFrame, G: pd.DataFrame, Lv: pd.DataFrame, n: int = 12,
                         seme: int = 20261207) -> list[str]:
    """Per n giorni a caso: i livelli ricalcolati sui soli dati con apertura < t coincidono con la tabella. Ritorna gli errori."""
    rng = np.random.default_rng([seme, 0 if asset == "BTC" else 1])
    giorni = G.index[G.index >= pd.Timestamp("2018-03-01")]
    err = []
    for t in sorted(rng.choice(giorni, size=min(n, len(giorni)), replace=False)):
        t = pd.Timestamp(t)
        ref = livelli_giorno(h[h.index < t], asset, t)
        tab = Lv[Lv["day"] == t]
        for fam in FAMIGLIE:
            a = sorted(round(v, 6) for v in ref[fam])
            b = sorted(round(v, 6) for v in tab.loc[tab["fam"] == fam, "value"])
            if len(a) != len(b) or not np.allclose(a, b, rtol=1e-9, atol=1e-6):
                err.append(f"{asset} {t.date()} {fam}: troncato {a[:6]} tabella {b[:6]}")
        atr_ref = livelli.atr(giornaliero(h[h.index < t])[["open", "high", "low", "close"]])
        if not np.isclose(atr_ref, G.loc[t, "atr_prev"], rtol=1e-9):
            err.append(f"{asset} {t.date()} ATR: troncato {atr_ref} tabella {G.loc[t, 'atr_prev']}")
    return err
