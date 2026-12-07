"""tp_capitolazione · motore di ricerca (PREREG.md, 07/12/2026). Non modifica radar/.

Il ciclo giornaliero è quello di radar.weekly.simulate (W3.2): costanti, weekly_bars, exposure e _decide sono IMPORTATI da
radar.weekly, non riscritti. Un solo aggancio facoltativo (`rule`), con ordini eseguiti all'apertura come gli ordini settimanali:
- evento alla chiusura del giorno t (posizione aperta, non uscita nel giorno t, t > giorno d'ingresso, primo evento del trade):
    ("A", m): s * (C[t] - Rif) >= m * ATRw, Rif = C[t-3] o il prezzo d'ingresso se t-3 precede l'ingresso;
    ("B", z): s * (C[t] - EMA21w) >= z * ATRw;
  ATRw ed EMA21w = ultima candela settimanale chiusa (curatr/curema, aggiornati la domenica come il trailing di W3.2).
- azione all'apertura di t+1:
    ("sell", f): chiude la frazione f della quantità in essere (slippage e commissione del mercato della posizione);
    ("trail", k2): da t+1 il trailing dell'intera posizione è k2 ATRw dalla miglior chiusura (a cricchetto);
    ("sell_re", f): come sell, più UN rientro della stessa quantità al lunedì dopo la prima domenica in cui W3.2 è ancora in
                     posizione e la chiusura settimanale è tornata almeno al prezzo di vendita (short >=, long <=).
- forced: {data d'ingresso (str): indice del giorno-evento} per il placebo: l'evento scatta in quel giorno (se il trade è ancora
  aperto e il giorno è dopo l'ingresso) invece che con la regola; i trade non in elenco non hanno eventi.
Con rule=None il motore deve coincidere al centesimo con radar.weekly.simulate (controllo in tp_cap_run.py, eseguito per primo).
Ordine nel giorno: ordini all'apertura (uscita/ingresso settimanale, evento, rientro) -> stop/trailing -> funding -> equity
-> domenica: aggiornamento ATR/EMA21, decisione settimanale, rientro -> evento.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from radar import weekly as W  # noqa: E402

assert W.R_LONG == W.R_SHORT == 0.25 and W.STOP_K == W.TRAIL_K == 2.5, "W3.2 attesa: rischio 25%, 2,5 ATRw"


def simulate(f: pd.DataFrame, start: str = W.START, end: str | None = None, capital: float = 10000.0,
             rule: dict | None = None, forced: dict | None = None) -> dict:
    """rule = {"ev": ("A", m) | ("B", z), "act": ("sell", f) | ("trail", k2) | ("sell_re", f)} oppure None (W3.2 pura)."""
    f = f[f["close"].notna()]
    if end:
        f = f[f.index <= pd.Timestamp(end)]
    w = W.weekly_bars(f)
    idx = f.index
    O, H, L, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    FU = f["funding"].fillna(0).to_numpy(float)
    t0 = idx.searchsorted(pd.Timestamp(start))
    cash, qty, cost, side, pend, tr = 1.0, 0.0, 0.0, 0, None, None
    frate, fperp = W.FEE_PERP, 1.0
    trades, eq = [], np.full(len(idx), np.nan)
    ev, act = (rule["ev"], rule["act"]) if rule else (None, None)
    n_ev = 0

    def close_part(frac: float, px: float) -> float:
        nonlocal cash, qty, cost
        q, cst = qty * frac, cost * frac
        cash += q * px - cst - abs(q) * px * frate
        qty, cost = qty - q, cost - cst
        return q

    def close_all(px: float, i: int, reason: str) -> None:
        nonlocal cash, qty, cost, side, tr
        cash += qty * px - cost - abs(qty) * px * frate
        tr.update(exit=str(idx[i].date()), exit_px=round(px, 2), reason=reason, pnl=cash / tr["eq0"] - 1,
                  move=(px / tr["entry_px"] - 1) * side, i1=i)
        trades.append(tr)
        tr, qty, cost, side = None, 0.0, 0.0, 0

    def event_today(i: int) -> bool:
        if tr["ev_done"] or i <= tr["i0"]:
            return False
        if forced is not None:
            return forced.get(tr["entry"]) == i
        if ev is None:
            return False
        if ev[0] == "A":
            ref = C[i - 3] if i - 3 >= tr["i0"] else tr["entry_px"]
            return side * (C[i] - ref) >= ev[1] * tr["curatr"]
        return side * (C[i] - tr["curema"]) >= ev[1] * tr["curatr"]

    for i in range(t0, len(idx)):
        day = idx[i]
        if pend is not None:
            k = pend["k"]
            if k == "exit" and side:
                close_all(O[i] * (1 - W.SLIP * side), i, pend["reason"])
            elif k == "enter" and not side:
                side, wk = pend["side"], pend["wk"]
                lt = W.exposure(side, wk["close"], wk["atr"])
                fs = min(lt, 1.0) / lt if side > 0 else 0.0
                frate, fperp = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP, 1 - fs
                px = O[i] * (1 + W.SLIP * side)
                q = side * lt * cash / px
                qty, cost = q, q * px
                cash -= abs(q) * px * frate
                tr = dict(signal=str(pend["day"].date()), entry=str(day.date()), side="long" if side > 0 else "short",
                          entry_px=round(px, 2), sig_close=float(wk["close"]), atr=float(wk["atr"]), expo=round(lt, 3),
                          eq0=cash + abs(q) * px * frate, stop0=float(wk["close"] - side * W.STOP_K * wk["atr"]),
                          best=O[i], curatr=float(wk["atr"]), curema=float(wk["ema21"]), ext=O[i], i0=i, k=W.TRAIL_K,
                          ev_done=0, ev_day=None, ev_px=None, sold_q=0.0, re_done=0, re_day=None, re_px=None)
                tr["stop"] = tr["stop0"]
            elif k == "event" and side:
                tr["ev_done"], tr["ev_day"] = 1, str(idx[pend["t"]].date())
                n_ev += 1
                if act[0] in ("sell", "sell_re"):
                    px = O[i] * (1 - W.SLIP * side)
                    tr["sold_q"], tr["ev_px"] = close_part(act[1], px), round(px, 2)
                else:
                    tr["k"], tr["ev_px"] = act[1], round(O[i], 2)
            elif k == "reent" and side:
                px = O[i] * (1 + W.SLIP * side)
                q = tr["sold_q"]
                qty, cost = qty + q, cost + q * px
                cash -= abs(q) * px * frate
                tr["re_done"], tr["re_day"], tr["re_px"] = 1, str(day.date()), round(px, 2)
            pend = None
        if side:
            tl = tr["best"] - side * tr["k"] * tr["curatr"]
            stop = max(tr["stop"], tl) if side > 0 else min(tr["stop"], tl)   # a cricchetto, come W3.2
            tr["stop"] = stop
            tr["ext"] = max(tr["ext"], H[i]) if side > 0 else min(tr["ext"], L[i])
            if (side > 0 and L[i] <= stop) or (side < 0 and H[i] >= stop):
                px = (min(O[i], stop) if side > 0 else max(O[i], stop)) * (1 - W.SLIP * side)
                close_all(px, i, "stop" if stop == tr["stop0"] else ("trail" if tr["k"] == W.TRAIL_K else "trail2"))
            else:
                cash -= fperp * qty * C[i] * FU[i]
                tr["best"] = max(tr["best"], C[i]) if side > 0 else min(tr["best"], C[i])
        eq[i] = cash + (qty * C[i] - cost if side else 0.0)
        if day.dayofweek == 6 and day in w.index:
            wk = w.loc[day]
            if side:
                tr["curatr"], tr["curema"] = float(wk["atr"]), float(wk["ema21"])
            d = W._decide(wk, side)
            if d:
                pend = (dict(k="exit", reason=d[1]) if d[0] == "exit" else dict(k="enter", side=d[1], wk=wk, day=day))
            elif (side and act is not None and act[0] == "sell_re" and tr["ev_done"] and tr["sold_q"] and not tr["re_done"]
                  and side * (wk["close"] - tr["ev_px"]) <= 0):   # short: chiusura >= vendita; long: <=
                pend = dict(k="reent")
        if side and pend is None and (rule is not None or forced is not None) and event_today(i):
            pend = dict(k="event", t=i)
    out = {"trades": trades, "equity": pd.Series(eq[t0:], idx[t0:]) * capital, "weekly": w, "open": None,
           "n_ev": n_ev, "index": idx}
    if side:
        i = len(idx) - 1
        out["open"] = dict(tr, last=float(C[i]), move=(C[i] / tr["entry_px"] - 1) * side, pnl=(eq[i] / tr["eq0"] - 1),
                           pnl_close=(eq[i] - abs(qty) * C[i] * frate) / tr["eq0"] - 1, i1=None)
    return out


def events_desc(f: pd.DataFrame, trade: dict, idx: pd.DatetimeIndex, weekly: pd.DataFrame) -> dict:
    """Descrittivo (sez. 8): giorni-evento di un trade W3.2 per tutte le definizioni, con ATRw/EMA21w dell'ultima settimana chiusa
    (come nel motore: aggiornati alla chiusura della domenica, valori della settimana del segnale fino alla prima domenica)."""
    C = f["close"].reindex(idx).to_numpy(float)
    s = 1 if trade["side"] == "long" else -1
    i0 = trade["i0"]
    i1 = trade["i1"] if trade.get("i1") is not None else len(idx)
    atr, ema = trade["atr"], float(weekly.loc[pd.Timestamp(trade["signal"]), "ema21"])
    R = abs(trade["entry_px"] - trade["stop0"])
    out = {k: [] for k in ("A1.5", "A2.0", "B3", "B4", "C1.5", "C2")}
    best = trade["entry_px"]
    for i in range(i0, i1):
        best = max(best, C[i]) if s > 0 else min(best, C[i])
        d = idx[i]
        if d.dayofweek == 6 and d in weekly.index:   # come il motore: la domenica si aggiorna prima di cercare l'evento
            atr, ema = float(weekly.loc[d, "atr"]), float(weekly.loc[d, "ema21"])
        if i > i0:
            ref = C[i - 3] if i - 3 >= i0 else trade["entry_px"]
            for m in (1.5, 2.0):
                if s * (C[i] - ref) >= m * atr:
                    out[f"A{m}"].append(i)
            for z in (3, 4):
                if s * (C[i] - ema) >= z * atr:
                    out[f"B{z}"].append(i)
            for x, key in ((1.5, "C1.5"), (2.0, "C2")):
                if s * (best - trade["entry_px"]) >= x * R:
                    out[key].append(i)
    return out
