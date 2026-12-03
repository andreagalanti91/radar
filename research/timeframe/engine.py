"""timeframe · W3.2 su candele di durata diversa (4 ore, 1–14 giorni) con fase di ancoraggio variabile.

Regole di W3.2 identiche a radar/weekly.py (stesse costanti importate, nessuna copia modificata delle regole):
- candele di N unità base (unità = 1 giorno, oppure 4 ore per il caso "4h"), con fase p (0..N-1) = quale unità chiude la candela;
- alla chiusura della candela: decisione (_decide di radar.weekly applicata alla candela), eseguita all'apertura dell'unità dopo;
- stop iniziale e trailing 2,5 ATR della candela, a cricchetto, controllati su ogni unità base (minimo/massimo);
- funding pagato su ogni unità (funding giornaliero / unità per giorno), commissioni e slittamento come W3.2;
- flusso = live_flow (media 3 giorni di pf14z ritardata di 1 giorno) all'ultima unità della candela; fund7 = media 7 giorni.
mode "a": parametri in numero di candele (SMA 40, EMA 20/21, ATR 14, MACD 8/21/5, età del trend 16, pendenza SMA 4) = cambia solo il ritmo.
mode "b": parametri a orizzonte costante in giorni (SMA 280 g, EMA 140/147 g, ATR 98 g, MACD 56/147/35 g, età 112 g, pendenza 28 g)
          convertiti in candele: round(giorni / durata della candela in giorni), minimo 2.
Con N = 7 giorni, fase domenica e mode "a" il motore deve riprodurre radar.weekly.simulate (verifica in verifica.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from radar import weekly as W  # noqa: E402

BASE_DAYS = {"1d": 1.0, "4h": 1 / 6}


def params(n_units: int, unit: str, mode: str) -> dict:
    p = dict(sma=W.SMA, ema_t=W.EMA_T, ema_x=W.EMA_X, atr=W.ATR_N, macd=W.MACD_P, old=W.OLD_TREND, slope=4)
    if mode == "a":
        return p
    days = n_units * BASE_DAYS[unit]
    k = lambda n: max(2, int(round(n * 7 / days)))
    return dict(sma=k(W.SMA), ema_t=k(W.EMA_T), ema_x=k(W.EMA_X), atr=k(W.ATR_N), macd=tuple(k(x) for x in W.MACD_P),
                old=k(W.OLD_TREND), slope=k(4))


def bars(f: pd.DataFrame, n: int, phase: int, P: dict, unit: str = "1d") -> pd.DataFrame:
    """Candele chiuse di n unità; la candela termina sulle unità con (posizione − phase) % n == n − 1."""
    pos = np.arange(len(f))
    gid = (pos - phase - (n - 1)) // n            # le unità con (pos − phase) % n == n − 1 chiudono il gruppo
    gid = np.where((pos - phase) % n == n - 1, gid, gid + 1)
    g = pd.Series(gid, index=f.index)
    agg = f.groupby(g).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                           flow=("flow", "last"), fund7=("fund7", "last"), end=("close", lambda s: s.index[-1]),
                           cnt=("close", "size"))
    agg = agg[agg["cnt"] == n].set_index("end")          # solo candele complete
    c = agg["close"]
    w = agg
    w["sma"] = c.rolling(P["sma"]).mean()
    w["ema20"] = c.ewm(span=P["ema_t"], adjust=False).mean()
    w["ema21"] = c.ewm(span=P["ema_x"], adjust=False).mean()
    tr = pd.concat([w["high"] - w["low"], (w["high"] - c.shift()).abs(), (w["low"] - c.shift()).abs()], axis=1).max(axis=1)
    w["atr"] = tr.ewm(alpha=1 / P["atr"], adjust=False).mean()
    up = (c > w["sma"]) & (w["ema20"] > w["ema20"].shift(1))
    dn = (c < w["sma"]) & (w["sma"] < w["sma"].shift(P["slope"])) & (w["ema20"] < w["ema20"].shift(1))
    above = (c > w["sma"]).astype(int)
    w["trend_age"] = above.groupby((above == 0).cumsum()).cumsum()
    m = c.ewm(span=P["macd"][0], adjust=False).mean() - c.ewm(span=P["macd"][1], adjust=False).mean()
    w["macd"], w["macd_sig"] = m, m.ewm(span=P["macd"][2], adjust=False).mean()
    w["f1_ok"] = (w["trend_age"] < P["old"]) | ((w["macd"] > w["macd_sig"]) & (w["macd"] > 0))
    w["long"] = (up & (c > w["ema21"]) & (w["flow"] > 0) & w["f1_ok"]).fillna(False)
    w["short"] = (dn & (c < w["ema21"]) & (w["flow"] < 0)).fillna(False)
    w["dist_long"] = ((w["fund7"] > W.FUND_HOT) & (w["flow"] < 0)).fillna(False)
    w["dist_short"] = ((w["fund7"] < W.FUND_COLD) & (w["flow"] > 0)).fillna(False)
    return w


def prepare(daily: pd.DataFrame, unit: str = "1d", intraday: pd.DataFrame | None = None) -> pd.DataFrame:
    """Unità base con open/high/low/close, flow e fund7 (dati giornalieri disponibili alla fine dell'unità) e funding per unità."""
    d = daily[daily["close"].notna()].copy()
    d["flow"] = W.live_flow(d)
    d["fund7"] = d["funding"].fillna(0).rolling(7).mean()
    if unit == "1d":
        d["fu"] = d["funding"].fillna(0)
        return d[["open", "high", "low", "close", "flow", "fund7", "fu"]]
    x = intraday.copy()
    day = x.index.normalize()
    # flusso e fund7 giornalieri: valore del giorno corrente (live_flow è già ritardato di un giorno → disponibile da mezzanotte)
    x["flow"] = d["flow"].reindex(day).to_numpy()
    x["fund7"] = d["fund7"].shift(1).reindex(day).to_numpy()   # fund7 include il giorno: per l'intraday si usa quello di ieri
    x["fu"] = d["funding"].fillna(0).reindex(day).to_numpy() / 6
    return x[["open", "high", "low", "close", "flow", "fund7", "fu"]].dropna(subset=["close"])


def simulate(u: pd.DataFrame, n: int, phase: int, mode: str = "a", unit: str = "1d", start: str = "2021-01-01",
             end: str | None = None, best_daily: bool = False) -> dict:
    """best_daily (solo esplorativo, fuori dal PREREG): con unità 4h il massimo/minimo favorevole del trailing si aggiorna
    solo sulla chiusura giornaliera (unità delle 20:00 UTC), come in W3.2; il controllo dello stop resta su ogni unità."""
    P = params(n, unit, mode)
    if end:
        u = u[u.index <= pd.Timestamp(end) + pd.Timedelta(hours=23, minutes=59)]
    w = bars(u, n, phase, P, unit)
    idx = u.index
    O, H, L, C, FU = (u[k].to_numpy(float) for k in ("open", "high", "low", "close", "fu"))
    t0 = idx.searchsorted(pd.Timestamp(start))
    ends = set(w.index)
    cash, qty, cost, side, pend, tr = 1.0, 0.0, 0.0, 0, None, None
    frate, fperp = W.FEE_PERP, 1.0
    trades, eq = [], np.full(len(idx), np.nan)

    def close_all(px, i, reason):
        nonlocal cash, qty, cost, side, tr
        cash += qty * px - cost - abs(qty) * px * frate
        tr.update(exit=str(idx[i]), exit_px=px, reason=reason, pnl=cash / tr["eq0"] - 1)
        trades.append(tr)
        tr, qty, cost, side = None, 0.0, 0.0, 0

    for i in range(t0, len(idx)):
        if pend is not None:
            if pend[0] == "exit" and side:
                close_all(O[i] * (1 - W.SLIP * side), i, pend[1])
            elif pend[0] == "enter" and not side:
                side, wk = pend[1], pend[2]
                lt = W.exposure(side, wk["close"], wk["atr"])
                fs = min(lt, 1.0) / lt if side > 0 else 0.0
                frate, fperp = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP, 1 - fs
                px = O[i] * (1 + W.SLIP * side)
                q = side * lt * cash / px
                qty, cost = q, q * px
                cash -= abs(q) * px * frate
                tr = dict(signal=str(pend[3]), entry=str(idx[i]), side=side, entry_px=px, eq0=cash + abs(q) * px * frate,
                          stop0=float(wk["close"] - side * W.STOP_K * wk["atr"]), best=O[i], curatr=float(wk["atr"]))
                tr["stop"] = tr["stop0"]
            pend = None
        if side:
            tl = tr["best"] - side * W.TRAIL_K * tr["curatr"]
            stop = max(tr["stop"], tl) if side > 0 else min(tr["stop"], tl)
            tr["stop"] = stop
            if (side > 0 and L[i] <= stop) or (side < 0 and H[i] >= stop):
                px = (min(O[i], stop) if side > 0 else max(O[i], stop)) * (1 - W.SLIP * side)
                close_all(px, i, "stop" if stop == tr["stop0"] else "trail")
            else:
                cash -= fperp * qty * C[i] * FU[i]
                if not best_daily or idx[i].hour == 20:
                    tr["best"] = max(tr["best"], C[i]) if side > 0 else min(tr["best"], C[i])
        eq[i] = cash + (qty * C[i] - cost if side else 0.0)
        if idx[i] in ends:
            wk = w.loc[idx[i]]
            if side:
                tr["curatr"] = float(wk["atr"])
            d = W._decide(wk, side)
            pend = d + (wk, idx[i]) if d else None
    e = pd.Series(eq[t0:], idx[t0:])
    op = None
    if side:
        op = dict(tr, pnl=(eq[-1] - abs(qty) * C[-1] * frate) / tr["eq0"] - 1)
        e.iloc[-1] = eq[-1] - abs(qty) * C[-1] * frate     # posizione aperta valutata alla chiusura con commissione
    return {"trades": trades, "open": op, "equity": e, "n_bars": len(w)}


def metrics(r: dict, capital: float = 10000.0) -> dict:
    e = r["equity"].dropna()
    daily = e.resample("1D").last().dropna()
    fin = float(daily.iloc[-1]) * capital
    yrs = (daily.index[-1] - daily.index[0]).days / 365.25
    cagr = (daily.iloc[-1] / daily.iloc[0]) ** (1 / yrs) - 1 if yrs > 0 else 0.0
    dd = float((daily / daily.cummax() - 1).min())
    pn = [t["pnl"] for t in r["trades"]]
    return dict(fin=round(fin), cagr=round(cagr * 100, 1), dd=round(dd * 100, 1), cd=round(cagr / abs(dd), 2) if dd < 0 else np.nan,
                n=len(pn) + (1 if r["open"] else 0), wr=round(100 * np.mean([p > 0 for p in pn]), 0) if pn else np.nan)
