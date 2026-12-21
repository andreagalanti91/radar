"""TradFi · MOTORE. W3.2 (radar/weekly.py) reso generico per settimana, flusso, forza relativa, costi e convenzione di prezzo.

Con Cfg() (valori predefiniti = W3.2 di BTC: settimana W-SUN, flusso pf14z, distribuzione, costi 0,1% spot long / 0,05% perp
short, slittamento 0,1%, funding reale) il motore coincide con radar.weekly.simulate (test_tf.py e tf_run.py --verifica: scarto 0
su trade ed equity con i dati di data/). Le costanti di W3.2 si leggono da radar.weekly, non si riscrivono.

Differenze generiche (nessuna tocca BTC con Cfg()):
- giorno della decisione = ultimo giorno di dati della settimana (W-SUN: la domenica; W-FRI: il venerdì, o il giovedì se il
  venerdì la borsa è chiusa). Il calendario di borsa è noto in anticipo: non è uno sguardo al futuro sui prezzi;
- esecuzione alla prima apertura successiva in un giorno ammesso (esegui_dow; None = qualunque giorno, come W3.2);
- convenzione "chiusura" per le serie senza OHLC: open = high = low = close (lo fa il caricatore, non il motore): ingresso e
  uscita alla chiusura del primo giorno dopo la decisione, stop controllati e riempiti sulle chiusure;
- flusso: None = W3.2-P (nessuna condizione di flusso), altrimenti la colonna indicata con la stessa trasformazione di W3.2
  (media di 3 giorni ritardata di 1: radar.weekly.live_flow);
- forza relativa (rs_sett): long solo se il rendimento a N settimane supera quello del riferimento, short solo se è sotto;
- costi per lato separati per long e short, prestito annuo sugli short, dividendo annuo dichiarato sulle serie di solo prezzo
  (il long lo incassa, lo short lo paga), funding giornaliero (colonna "funding"; sui long solo se funding_long).
Regole di confronto: regola="sma" (tendenza banale: long 1x se la chiusura settimanale è sopra la SMA, altrimenti fuori) e
regola="bh" (compra e tieni dal primo giorno del periodo).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from radar import weekly as W  # noqa: E402


@dataclass(frozen=True)
class Cfg:
    nome: str = "W3.2"
    regola: str = "w32"                 # "w32" | "sma" (tendenza banale) | "bh" (compra e tieni)
    sett: str = "W-SUN"                 # TradFi: "W-FRI"
    flusso: str | None = "pf14z"        # None = W3.2-P; "vp14z" = W3.2-V
    dist: bool = True                   # uscita per distribuzione (serve il funding)
    rs_sett: int | None = None          # W3.2-RS: settimane del confronto con il riferimento
    sma: int = W.SMA
    ema_t: int = W.EMA_T
    ema_x: int = W.EMA_X
    atr_n: int = W.ATR_N
    stop_k: float = W.STOP_K
    trail_k: float = W.TRAIL_K
    r_long: float = W.R_LONG
    r_short: float = W.R_SHORT
    old_trend: int = W.OLD_TREND
    macd: tuple = W.MACD_P
    fee_long: float = W.FEE_SPOT
    fee_short: float = W.FEE_PERP
    slip: float = W.SLIP
    funding_long: bool = False          # BTC: long in spot (niente funding); perp HIP-3: True
    prestito: float = 0.0               # costo annuo del prestito sugli short
    dividendo: float = 0.0              # rendimento annuo da dividendi delle serie di solo prezzo
    esegui_dow: tuple | None = None     # giorni della settimana ammessi per l'esecuzione (0 = lunedì); None = tutti


BTC = Cfg()


def _z(s: pd.Series, n: int) -> pd.Series:
    """Come radar.features._z."""
    return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()


def pressione_volume(f: pd.DataFrame, n: int = 14, zn: int = 180) -> pd.Series:
    """W3.2-V: volume con segno (regola del tick giornaliero: + se la chiusura sale, − se scende, 0 se ferma) su n sedute diviso
    il volume delle stesse sedute, in z-score su zn sedute: la stessa costruzione di pf14z con il segno al posto del taker."""
    v = f["volume"].astype(float)
    d = np.sign(f["close"].diff()).fillna(0) * v
    return _z(d.rolling(n).sum() / v.rolling(n).sum(), zn)


def barre(f: pd.DataFrame, cfg: Cfg, rif: pd.Series | None = None, ammesso: pd.Series | None = None) -> pd.DataFrame:
    """Candele settimanali chiuse con le stesse colonne di radar.weekly.weekly_bars. Con Cfg() = weekly_bars.
    `ammesso` (serie giornaliera booleana, es. appartenenza all'S&P 500 in quel giorno): nuovi ingressi solo se vera alla
    decisione; le uscite non dipendono da essa."""
    w = f[["open", "high", "low", "close"]].resample(cfg.sett).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    w = w[w["close"].notna()]
    if cfg.flusso is not None:
        x = f[cfg.flusso].rolling(W.FLOW_N, min_periods=2).mean().shift(1)    # = radar.weekly.live_flow
        w["flow"] = x.resample(cfg.sett).last().reindex(w.index)
    else:
        w["flow"] = np.nan
    fu = f["funding"] if "funding" in f else pd.Series(0.0, index=f.index)
    w["fund7"] = fu.fillna(0).rolling(7).mean().resample(cfg.sett).last().reindex(w.index)
    c = w["close"]
    w["sma"] = c.rolling(cfg.sma).mean()
    w["ema20"] = c.ewm(span=cfg.ema_t, adjust=False).mean()
    w["ema21"] = c.ewm(span=cfg.ema_x, adjust=False).mean()
    tr = pd.concat([w["high"] - w["low"], (w["high"] - c.shift()).abs(), (w["low"] - c.shift()).abs()], axis=1).max(axis=1)
    w["atr"] = tr.ewm(alpha=1 / cfg.atr_n, adjust=False).mean()
    up = (c > w["sma"]) & (w["ema20"] > w["ema20"].shift(1))
    dn = (c < w["sma"]) & (w["sma"] < w["sma"].shift(4)) & (w["ema20"] < w["ema20"].shift(1))
    above = (c > w["sma"]).astype(int)
    w["trend_age"] = above.groupby((above == 0).cumsum()).cumsum()
    m = c.ewm(span=cfg.macd[0], adjust=False).mean() - c.ewm(span=cfg.macd[1], adjust=False).mean()
    w["macd"], w["macd_sig"] = m, m.ewm(span=cfg.macd[2], adjust=False).mean()
    w["f1_ok"] = (w["trend_age"] < cfg.old_trend) | ((w["macd"] > w["macd_sig"]) & (w["macd"] > 0))
    fl_l = (w["flow"] > 0) if cfg.flusso is not None else True
    fl_s = (w["flow"] < 0) if cfg.flusso is not None else True
    w["long"] = (up & (c > w["ema21"]) & fl_l & w["f1_ok"]).fillna(False)
    w["short"] = (dn & (c < w["ema21"]) & fl_s).fillna(False)
    if cfg.rs_sett:
        if rif is None:
            raise ValueError("W3.2-RS senza serie di riferimento")
        rw = rif.resample(cfg.sett).last().reindex(w.index).ffill(limit=1)
        rs = c.pct_change(cfg.rs_sett, fill_method=None) - rw.pct_change(cfg.rs_sett, fill_method=None)
        w["rs"] = rs
        w["long"] = w["long"] & (rs > 0).fillna(False)
        w["short"] = w["short"] & (rs < 0).fillna(False)
    if cfg.dist and cfg.flusso is not None:
        w["dist_long"] = ((w["fund7"] > W.FUND_HOT) & (w["flow"] < 0)).fillna(False)
        w["dist_short"] = ((w["fund7"] < W.FUND_COLD) & (w["flow"] > 0)).fillna(False)
    else:
        w["dist_long"] = False
        w["dist_short"] = False
    if cfg.regola == "sma":                                  # tendenza banale: dentro se sopra la SMA, fuori se sotto
        w["long"] = (c > w["sma"]).fillna(False)
        w["short"] = False
    if ammesso is not None:
        am = ammesso.reindex(f.index).fillna(False).astype(bool).resample(cfg.sett).last().reindex(w.index)
        am = am.fillna(False).astype(bool)
        w["ammesso"] = am
        if cfg.regola != "sma":
            w["long"] = w["long"] & am
            w["short"] = w["short"] & am
        else:                                                # tendenza banale: fuori (uscita) quando il titolo esce dall'indice
            w["long"] = w["long"] & am
    return w[w.index <= f.index[-1]]


def _decide(wk, side: int, cfg: Cfg):
    if cfg.regola == "sma":
        if side and not wk["long"]:
            return ("exit", "sma")
        if not side and wk["long"]:
            return ("enter", 1)
        return None
    return W._decide(wk, side)


def _expo(side: int, close: float, atr: float, cfg: Cfg) -> float:
    if cfg.regola in ("sma", "bh"):
        return 1.0
    return min(1.0, (cfg.r_long if side > 0 else cfg.r_short) / (cfg.stop_k * atr / close))


def simulate(f: pd.DataFrame, cfg: Cfg = BTC, start: str = W.START, end: str | None = None, rif: pd.Series | None = None,
             capital: float = 10000.0, ammesso: pd.Series | None = None) -> dict:
    """Come radar.weekly.simulate (stesso ordine nel giorno, stessi arrotondamenti nei trade). `end` taglia i dati: la posizione
    aperta resta aperta e le metriche la chiudono all'ultima chiusura con la commissione (come radar.weekly.metrics)."""
    f = f[f["close"].notna()]
    if end is not None:
        f = f[f.index <= pd.Timestamp(end)]
    w = barre(f, cfg, rif, ammesso)
    idx = f.index
    O, H, L, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    FU = (f["funding"].fillna(0).to_numpy(float) if "funding" in f else np.zeros(len(idx)))
    gg = np.r_[1.0, np.diff(idx.values).astype("timedelta64[D]").astype(float)]     # giorni di calendario fra due righe
    # giorno della decisione: ultima riga di ogni settimana chiusa (W-SUN con dati giornalieri completi = la domenica)
    lab = pd.Series(idx, index=idx).resample(cfg.sett).last().dropna()
    lab = lab[lab.index <= idx[-1]]
    dec = {pd.Timestamp(d): pd.Timestamp(l) for l, d in lab.items() if pd.Timestamp(l) in w.index}
    t0 = idx.searchsorted(pd.Timestamp(start))
    cash, qty, cost, side, pend, tr = 1.0, 0.0, 0.0, 0, None, None
    frate, fperp, g_in = cfg.fee_short, 1.0, -1
    trades, eq = [], np.full(len(idx), np.nan)
    slip = cfg.slip

    def close_all(px: float, i: int, reason: str) -> None:
        nonlocal cash, qty, cost, side, tr
        cash += qty * px - cost - abs(qty) * px * frate
        tr.update(exit=str(idx[i].date()), exit_px=round(px, 2), reason=reason, pnl=cash / tr["eq0"] - 1,
                  move=(px / tr["entry_px"] - 1) * side, i_exit=i)
        trades.append(tr)
        tr, qty, cost, side = None, 0.0, 0.0, 0

    if cfg.regola == "bh" and t0 < len(idx):
        pend = ("enter", 1, None, idx[t0])
    for i in range(t0, len(idx)):
        day = idx[i]
        if pend is not None and (cfg.esegui_dow is None or day.dayofweek in cfg.esegui_dow):
            if pend[0] == "exit" and side:
                close_all(O[i] * (1 - slip * side), i, pend[1])
            elif pend[0] == "enter" and not side:
                side, wk = pend[1], pend[2]
                lt = 1.0 if wk is None else _expo(side, wk["close"], wk["atr"], cfg)
                frate = cfg.fee_long if side > 0 else cfg.fee_short
                fperp = 1.0 if (side < 0 or cfg.funding_long) else 0.0
                px = O[i] * (1 + slip * side)
                g_in = i                                       # nessun rateo (dividendo, prestito) per i giorni prima dell'ingresso
                q = side * lt * cash / px
                qty, cost = q, q * px
                cash -= abs(q) * px * frate
                if wk is None:
                    s0 = np.nan
                    tr = dict(signal=str(pend[3].date()), entry=str(day.date()), side="long", entry_px=round(px, 2),
                              expo=1.0, eq0=cash + abs(q) * px * frate, stop0=-np.inf, stop=-np.inf, best=O[i], curatr=0.0,
                              i_entry=i)
                else:
                    s0 = float(wk["close"] - side * cfg.stop_k * wk["atr"])
                    tr = dict(signal=str(pend[3].date()), entry=str(day.date()), side="long" if side > 0 else "short",
                              entry_px=round(px, 2), sig_close=float(wk["close"]), atr=float(wk["atr"]), expo=round(lt, 3),
                              market="spot" if side > 0 else "perp", eq0=cash + abs(q) * px * frate,
                              stop0=s0, best=O[i], curatr=float(wk["atr"]), i_entry=i)
                    tr["stop"] = tr["stop0"]
            pend = None
        if side:
            if cfg.regola == "w32":
                tl = tr["best"] - side * cfg.trail_k * tr["curatr"]
                stop = max(tr["stop"], tl) if side > 0 else min(tr["stop"], tl)
                tr["stop"] = stop
                hit = (side > 0 and L[i] <= stop) or (side < 0 and H[i] >= stop)
            else:
                hit = False
            if hit:
                px = (min(O[i], stop) if side > 0 else max(O[i], stop)) * (1 - slip * side)
                close_all(px, i, "stop" if stop == tr["stop0"] else "trail")
            else:
                cash -= fperp * qty * C[i] * FU[i]
                gi = 0.0 if i == g_in else gg[i]
                if cfg.prestito and side < 0:
                    cash -= abs(qty) * C[i] * cfg.prestito * gi / 365.0
                if cfg.dividendo:
                    cash += qty * C[i] * cfg.dividendo * gi / 365.0
                tr["best"] = max(tr["best"], C[i]) if side > 0 else min(tr["best"], C[i])
        eq[i] = cash + (qty * C[i] - cost if side else 0.0)
        if cfg.regola != "bh" and day in dec:
            wk = w.loc[dec[day]]
            if side:
                tr["curatr"] = float(wk["atr"])
            d = _decide(wk, side, cfg)
            pend = d + (wk, day) if d else None
    out = {"trades": trades, "equity": pd.Series(eq[t0:], idx[t0:]) * capital, "weekly": w, "open": None, "pending": None,
           "t0": t0, "prezzi": f[["open", "close"]]}
    if side:
        i = len(idx) - 1
        out["open"] = dict(tr, last=float(C[i]), move=(C[i] / tr["entry_px"] - 1) * side, pnl=(eq[i] / tr["eq0"] - 1),
                           pnl_close=(eq[i] - abs(qty) * C[i] * frate) / tr["eq0"] - 1, i_exit=i)
        out["equity_close"] = out["equity"].copy()
        out["equity_close"].iloc[-1] = (eq[i] - abs(qty) * C[i] * frate) * capital
    else:
        out["equity_close"] = out["equity"]
    if pend is not None:
        out["pending"] = {"kind": pend[0], "arg": pend[1], "date": str(pend[3].date())}
    return out


def metriche(r: dict) -> dict:
    """Capitale finale da 10.000 $, rendimento, CAGR, DD giornaliero, CAGR/DD, MAR, trade (aperta inclusa), win rate."""
    e = r["equity_close"].dropna()
    if len(e):          # base = capitale iniziale (simulate con capital = 10.000) il giorno prima della prima seduta
        e = pd.concat([pd.Series([10000.0], index=[e.index[0] - pd.Timedelta(days=1)]), e])
    trades = r["trades"] + ([dict(r["open"], pnl=r["open"]["pnl_close"])] if r["open"] else [])
    pn = np.array([t["pnl"] for t in trades]) if trades else np.zeros(0)
    if len(e) < 2:
        return dict(finale=np.nan, rend=np.nan, cagr=np.nan, dd=np.nan, cagr_dd=np.nan, mar=np.nan, n=len(trades), wr=np.nan)
    anni = max((e.index[-1] - e.index[0]).days / 365.25, 1e-9)
    tot = float(e.iloc[-1] / e.iloc[0] - 1)
    dd = float((e / e.cummax() - 1).min())
    cagr = (1 + tot) ** (1 / anni) - 1 if tot > -1 else -1.0
    return dict(finale=round(float(e.iloc[-1]), 0), rend=round(tot * 100, 1), cagr=round(cagr * 100, 2),
                dd=round(dd * 100, 1), cagr_dd=round(cagr / abs(dd), 3) if dd < 0 else np.nan,
                mar=round(tot / abs(dd), 2) if dd < 0 else np.nan, n=len(trades),
                wr=round(float((pn > 0).mean() * 100), 1) if len(pn) else np.nan)


def cagr_dd(e: pd.Series | np.ndarray, giorni: float | None = None) -> float:
    e = np.asarray(e, float)
    e = e[~np.isnan(e)]
    if len(e) < 2 or e[0] <= 0:
        return np.nan
    dd = float((e / np.maximum.accumulate(e) - 1).min())
    anni = (giorni if giorni is not None else len(e) * 365.25 / 252) / 365.25
    tot = e[-1] / e[0]
    cagr = tot ** (1 / max(anni, 1e-9)) - 1 if tot > 0 else -1.0
    return cagr / abs(dd) if dd < 0 else np.nan
