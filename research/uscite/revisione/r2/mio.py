"""Simulatore indipendente del revisore (non importa research/uscite/regole.py).
Contabilita' in dollari per lotti: equity = cassa + q*(C - p0). Segnali settimanali: radar.weekly.weekly_bars / _decide."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "dati_nuovi")); sys.path.insert(0, str(ROOT / "research" / "w32_asset2"))
from radar import weekly as W
import motore as M
import lib as L
L.setp(W)
SLIP, FS, FP = 0.001, 0.001, 0.0005
END = "2026-11-24"
CAMP = {"BTC18": ("BTC", True, "2018-01-01", END), "BTC21": ("BTC", False, "2021-01-01", END), "ETH21": ("ETH", False, "2021-01-11", END),
        "BTCIS": ("BTC", True, "2018-01-01", "2022-12-31"), "ETHIS": ("ETH", False, "2021-01-11", "2022-12-31"),
        "BTCOOS": ("BTC", False, "2023-01-01", END), "ETHOOS": ("ETH", False, "2023-01-01", END)}
_fr = {}
def frame(asset, lungo, end=END):
    k = (asset, lungo)
    if k not in _fr:
        f = M.frame(asset, long=lungo); _fr[k] = f[f["close"].notna()]
    f = _fr[k]
    return f[f.index <= end]

def flusso3(asset):
    """pf14z aggregato Binance+Bybit+OKX, ricostruito in proprio (groupby, senza pivot)."""
    d = pd.read_csv(ROOT / "research/uscite/dati/cz_storico.csv", parse_dates=["date"])
    d = d[d["date"] < d["date"].max()]
    d = d[(d.asset == asset) & d.ex.isin(["binance", "bybit", "okx"])]
    g = d.groupby("date").agg(n=("ex", "nunique"), v=("v", "sum"), bv=("bv", "sum"), nn=("v", "count"), nb=("bv", "count"))
    ok = (g.n == 3) & (g.nn == 3) & (g.nb == 3)
    v = g.v.where(ok); bv = g.bv.where(ok)
    delta = 2 * bv - v
    r = delta.rolling(14).sum() / v.rolling(14).sum()
    return (r - r.rolling(180, min_periods=90).mean()) / r.rolling(180, min_periods=90).std()

def seg_flow(f, asset, n=14):
    z = flusso3(asset).reindex(f.index)
    s = z.where(z.notna(), f["pf14z"])
    lf = s.rolling(3, min_periods=2).mean().shift(1)
    neg = (lf < 0).astype(int); pos = (lf > 0).astype(int)
    return (neg.rolling(n).sum() == n).to_numpy(), (pos.rolling(n).sum() == n).to_numpy(), lf

def sim(camp, sl=None, tp=(), scal=None, rest=None, flow=None, rientro="A", finestre=None, cap0=10000.0, skip=None, sig=None):
    """rest=(Z,quota,att); scal=(A,d,s); flow=(n,att,quota); tp=((liv,quota),..). Ritorna dict."""
    asset, lungo, start, end = CAMP[camp]
    f = frame(asset, lungo, end); w = W.weekly_bars(f)
    ix = f.index; O, H, Lw, C = (f[c].to_numpy(float) for c in ("open", "high", "low", "close")); FU = f["funding"].fillna(0).to_numpy(float)
    sg = sig if sig is not None else (seg_flow(f, asset, flow[0]) if flow else None)
    i0 = ix.searchsorted(pd.Timestamp(start))
    cassa = cap0; pos = None; pend = None; blocco = -1; fpend = False
    eq = np.full(len(ix), np.nan); ops = []

    def esegui(fr_q, px, i, why):
        """vende la quantita' q (con segno) al prezzo px"""
        nonlocal cassa, pos, blocco
        q = fr_q
        if abs(q) >= abs(pos["q"]) * (1 - 1e-9): q = pos["q"]
        cassa += q * (px - pos["p0"]) - abs(q) * px * pos["fee"]
        pos["fills"].append((str(ix[i].date()), px, q / pos["q0"], why))
        pos["q"] -= q
        if abs(pos["q"]) < 1e-15 * max(1.0, abs(pos["q0"])) or pos["q"] == 0:
            pos["q"] = 0.0
            pos.update(exit=str(ix[i].date()), i1=i, reason=why, pnl=cassa / pos["eq0"] - 1, exit_px=px)
            ops.append(pos)
            if rientro == "N" and why in ("sl", "scal", "rest", "tp") and finestre:
                for a, b in finestre:
                    if a <= i <= b: blocco = max(blocco, b)
            pos = None
    blocco_ref = [blocco]
    for i in range(i0, len(ix)):
        d = ix[i]
        if pend is not None:
            if pend[0] == "exit" and pos is not None:
                esegui(pos["q"], O[i] * (1 - SLIP * pos["s"]), i, pend[1])
            elif pend[0] == "enter" and pos is None and i > blocco:
                s, wk = pend[1], pend[2]
                ex = min(1.0, 0.25 / (2.5 * wk["atr"] / wk["close"]))
                p0 = O[i] * (1 + SLIP * s); q = s * ex * cassa / p0; fee = FS if s > 0 else FP
                eq0 = cassa; cassa -= abs(q) * p0 * fee
                pos = dict(signal=str(pend[3].date()), entry=str(d.date()), i0=i, s=s, p0=p0, q=q, q0=q, fee=fee, eq0=eq0, expo=ex,
                           stop=float(wk["close"] - s * 2.5 * wk["atr"]), best=O[i], atr=float(wk["atr"]), fills=[], mfe=0.0,
                           lv_scal=None, lv_rest=None, rest_done=False, flow_done=False, tpd=set(), n_ord=len(ops))
                pos["stop0"] = pos["stop"]
            pend = None
        if pos is not None and fpend:
            fpend = False
            if not pos["flow_done"]:
                pos["flow_done"] = True
                esegui(flow[2] * pos["q0"], O[i] * (1 - SLIP * pos["s"]), i, "flow")
        fpend = False if pos is None else fpend
        if pos is not None:
            s, p0 = pos["s"], pos["p0"]
            tl = pos["best"] - s * 2.5 * pos["atr"]
            pos["stop"] = max(pos["stop"], tl) if s > 0 else min(pos["stop"], tl)
            ordini = [(pos["stop"], 1.0, "stop" if pos["stop"] == pos["stop0"] else "trail")]
            if sl is not None: ordini.append((p0 * (1 - sl * s), 1.0, "sl"))
            if pos["lv_scal"] is not None: ordini.append((pos["lv_scal"], 1.0, "scal"))
            if pos["lv_rest"] is not None and not pos["rest_done"]: ordini.append((pos["lv_rest"], rest[1], "rest"))
            ordini.sort(key=lambda o: -s * o[0])
            hit = False
            for lv, quota, why in ordini:
                if pos is None: break
                if (s > 0 and Lw[i] <= lv) or (s < 0 and H[i] >= lv):
                    px = (min(O[i], lv) if s > 0 else max(O[i], lv)) * (1 - SLIP * s); hit = True
                    if why == "rest": pos["rest_done"] = True
                    esegui(quota * pos["q0"] if quota < 1 else pos["q"], px, i, why)
            if pos is not None and not hit:
                for k, (lv, qf) in enumerate(tp):
                    if pos is None: break
                    if k in pos["tpd"]: continue
                    lvl = p0 * (1 + lv * s)
                    if (s > 0 and H[i] >= lvl) or (s < 0 and Lw[i] <= lvl):
                        px = (max(O[i], lvl) if s > 0 else min(O[i], lvl)) * (1 - SLIP * s)
                        pos["tpd"].add(k); esegui(qf * pos["q0"], px, i, "tp")
            if pos is not None:
                if s < 0: cassa -= pos["q"] * C[i] * FU[i]
                pos["best"] = max(pos["best"], C[i]) if s > 0 else min(pos["best"], C[i])
                pos["mfe"] = max(pos["mfe"], (H[i] / p0 - 1) if s > 0 else (1 - Lw[i] / p0))
                g = (pos["best"] / p0 - 1) * s
                if scal is not None and g >= scal[0] - 1e-12:
                    A, dd, st = scal
                    lvl = p0 * (1 + (A + np.floor((g - A) / st + 1e-9) * st - dd) * s)
                    pos["lv_scal"] = lvl if pos["lv_scal"] is None else (max(pos["lv_scal"], lvl) if s > 0 else min(pos["lv_scal"], lvl))
                if rest is not None and g >= rest[2] - 1e-12:
                    lvl = p0 * (1 + (1 - rest[0]) * g * s)
                    pos["lv_rest"] = lvl if pos["lv_rest"] is None else (max(pos["lv_rest"], lvl) if s > 0 else min(pos["lv_rest"], lvl))
                if flow and not pos["flow_done"] and g >= flow[1] - 1e-12 and sg[0 if s > 0 else 1][i]:
                    fpend = True
        eq[i] = cassa + (pos["q"] * (C[i] - pos["p0"]) if pos is not None else 0.0)
        if d.dayofweek == 6 and d in w.index:
            wk = w.loc[d]
            if pos is not None: pos["atr"] = float(wk["atr"])
            dec = W._decide(wk, pos["s"] if pos is not None else 0)
            pend = dec + (wk, d) if dec else None
    if pos is not None:
        i = len(ix) - 1
        pos.update(exit=None, i1=i, reason="aperta", pnl=(eq[i] - abs(pos["q"]) * C[i] * pos["fee"]) / pos["eq0"] - 1, exit_px=C[i])
        pos["fills"].append((str(ix[i].date()), C[i], pos["q"] / pos["q0"], "aperta"))
        ops.append(pos)
    for t in ops:
        t["real"] = sum(fr * (px / t["p0"] - 1) * t["s"] for _, px, fr, _ in t["fills"])
    e = pd.Series(eq[i0:], ix[i0:])
    return dict(ops=ops, eq=e, f=f, w=w)

def met(e, cap=10000.0):
    e = e.dropna(); return float(e.iloc[-1]), float((e / e.cummax() - 1).min() * 100)

def riga(r):
    fin, dd = met(r["eq"]); pn = [t["pnl"] for t in r["ops"]]
    return dict(fin=round(fin), dd=round(dd, 1), n=len(pn), peggiore=round(min(pn) * 100, 1), wr=round(100 * np.mean(np.array(pn) > 0), 1))

def fin_w32(camp):
    r = sim(camp); return [(t["i0"], t["i1"]) for t in r["ops"]]
