"""Scaglioni e copertura · MOTORI. `conto` = W3.2 con entrate/uscite scaglionate o copertura (stessi segnali, stop e trailing di
radar.weekly.simulate; con cfg vuota dà lo stesso conto al centesimo). `possesso` = BTC già posseduti con copertura. `dca` = acquisti periodici."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from sc_dati import W

SLIP, F_SPOT, F_PERP = W.SLIP, W.FEE_SPOT, W.FEE_PERP
O_FEE, O_SPR = 0.0003, 0.04                      # opzioni: commissione sul nozionale, mezzo spread sul premio
N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))  # noqa: E731


def black(tipo: str, F: float, K: float, T: float, v: float) -> float:
    """Prezzo Black-76 a tasso zero in dollari per 1 BTC. tipo 'P' o 'C'; T in anni; v = volatilità annua (0,60 = 60%)."""
    if T <= 0 or v <= 0:
        return max(0.0, K - F) if tipo == "P" else max(0.0, F - K)
    s = v * math.sqrt(T)
    d1 = math.log(F / K) / s + s / 2
    d2 = d1 - s
    return K * N(-d2) - F * N(-d1) if tipo == "P" else F * N(d1) - K * N(d2)


def _arr(f: pd.DataFrame):
    return (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))


def conto(f: pd.DataFrame, cfg: dict | None = None, start: str = W.START, capital: float = 60000.0, w: pd.DataFrame | None = None,
          dv: np.ndarray | None = None) -> dict:
    """cfg (chiavi facoltative, una sola idea per volta):
      tempo=(0,2,4)                 entrate in parti uguali alle aperture dei giorni 0+k
      limite=(0.5,14,mercato?)      metà subito, metà con limite a 0,5 ATR per 14 giorni; poi a mercato oppure niente
      favore=((0.5,),28|None)       1/(n+1) subito, le altre alla prima chiusura oltre ogni soglia in ATR, entro i giorni indicati
      tp=(("pct",.10),("R",1),...)  con fraz = frazione della quantità iniziale per ogni livello
      resto=True                    U5; scala_uscita=(0,2,4)  U6
      perp20=(.20,.5)               B1; opz=(.10,5,30,None|.20)  B2/B3 (distanza, punti di volatilità, giorni, soglia di guadagno)
      hedge=.05                     B4"""
    cfg = cfg or {}
    f = f[f["close"].notna()]
    w = W.weekly_bars(f) if w is None else w
    idx = f.index
    O, H, L, C = _arr(f)
    FU = f["funding"].fillna(0).to_numpy(float)
    dom = {d: r for d, r in zip(w.index, w.to_dict("records"))}
    t0 = idx.searchsorted(pd.Timestamp(start))
    cash, qty, cost, side, vs, pend, tr = 1.0, 0.0, 0.0, 0, 0, None, None
    hq = hcost = 0.0
    op: dict | None = None
    st: dict = {}
    fee, fperp = F_PERP, 1.0
    trades, eq = [], np.full(len(idx), np.nan)
    tot = dict(commissioni=0.0, scivolamento=0.0, funding=0.0, premi=0.0, incassi_opz=0.0)
    conta = dict(doppio_b4=0, stop_con_hedge=0)

    def paga(x: float, k: str) -> None:
        nonlocal cash
        cash -= x; tot[k] += x; tr["costi"] = tr.get("costi", 0.0) + x

    def compra(notional: float, i: int, raw: float) -> None:
        nonlocal qty, cost
        px = raw * (1 + SLIP * side)
        q = side * notional / px
        qty += q; cost += q * px
        paga(abs(q) * px * fee, "commissioni")
        tot["scivolamento"] += abs(q) * raw * SLIP
        tr["n_in"] += 1

    def vendi(p: float, raw: float) -> float:
        """Chiude la frazione p della posizione al prezzo raw (scivolamento a parte)."""
        nonlocal cash, qty, cost
        px = raw * (1 - SLIP * side)
        cash += p * (qty * px - cost)
        paga(abs(p * qty) * px * fee, "commissioni")
        tot["scivolamento"] += abs(p * qty) * raw * SLIP
        qty, cost = (0.0, 0.0) if p >= 1 else (qty * (1 - p), cost * (1 - p))
        tr["n_out"] += 1
        return px

    def h_apri(q: float, raw: float) -> None:
        nonlocal hq, hcost
        px = raw * (1 + SLIP * np.sign(q))
        hq, hcost = q, q * px
        paga(abs(q) * px * F_PERP, "commissioni"); tot["scivolamento"] += abs(q) * raw * SLIP
        tr["n_h"] = tr.get("n_h", 0) + 1

    def h_chiudi(raw: float) -> None:
        nonlocal hq, hcost, cash
        if not hq:
            return
        px = raw * (1 - SLIP * np.sign(hq))
        cash += hq * px - hcost
        tr["pnl_h"] = tr.get("pnl_h", 0.0) + hq * px - hcost
        paga(abs(hq) * px * F_PERP, "commissioni"); tot["scivolamento"] += abs(hq) * raw * SLIP
        hq = hcost = 0.0

    def o_val(F: float, i_ap: int, i_vol: int) -> float:
        """Valore teorico di 1 opzione all'apertura del giorno i_ap con la DVOL del giorno i_vol."""
        return black(op["tipo"], F, op["K"], (op["scad"] - i_ap) / 365, dv[i_vol] / 100 + op["bump"])

    def o_compra(i: int) -> None:
        nonlocal op, cash, qty, cost
        dist, punti, gg, _ = cfg["opz"]
        F, tipo = O[i], "P" if side > 0 else "C"
        op = dict(tipo=tipo, K=F * (1 - side * dist), scad=i + gg, bump=punti / 100)
        pr = o_val(F, i, i - 1)
        lordo = pr * (1 + O_SPR)
        uno = lordo + F * O_FEE
        n = abs(qty)
        liq = cash - cost if side > 0 else math.inf           # contante libero: lo spot è pagato per intero
        if side > 0 and n * uno > max(liq, 0.0):              # contante insufficiente: si vende spot per pagare il premio
            netto = F * (1 - SLIP) * (1 - fee)
            d = min((n * uno - max(liq, 0.0)) / (netto + uno), n)
            vendi(d / n, F); tr["n_out"] -= 1
            n = abs(qty)
        op["n"] = n
        cash -= n * lordo; tot["premi"] += n * lordo
        paga(n * F * O_FEE, "commissioni")
        tr["premi"] = tr.get("premi", 0.0) + n * lordo; tr["n_opz"] = tr.get("n_opz", 0) + 1

    def o_vendi(F: float, i: int) -> None:
        nonlocal op, cash
        if op is None:
            return
        scaduta = i >= op["scad"]
        v = o_val(F, i, i - 1)
        inc = op["n"] * v * (1.0 if scaduta else 1 - O_SPR)
        cash += inc; tot["incassi_opz"] += inc; tr["inc_opz"] = tr.get("inc_opz", 0.0) + inc
        if v > 0:
            paga(op["n"] * F * O_FEE, "commissioni")
        op = None

    def chiudi(raw: float, i: int, perche: str) -> None:
        nonlocal tr, side, vs
        h_chiudi(raw); o_vendi(raw, i)
        px = vendi(1.0, raw)
        tr.update(exit=idx[i], i1=i, exit_px=px, exit_raw=raw, reason=tr.get("reason") or perche, pnl=cash / tr["eq0"] - 1)
        trades.append(tr)
        tr, side, vs = None, 0, 0

    for i in range(t0, len(idx)):
        day = idx[i]
        # ---------------------------------------------------------------- ordini all'apertura
        if pend is not None:
            if pend[0] == "exit" and vs:
                if cfg.get("resto"):
                    tr["reason"] = pend[1]; vendi(0.5, O[i]); vs = 0
                elif cfg.get("scala_uscita"):
                    tr["reason"] = pend[1]; g = cfg["scala_uscita"]
                    st["usc"] = [i + k for k in g[1:]]; st["add"] = []
                    vendi(1 / len(g), O[i]); vs = 0
                else:
                    chiudi(O[i], i, pend[1])
            elif pend[0] == "enter" and not vs:
                if side:
                    chiudi(O[i], i, "nuovo ingresso")
                side = vs = pend[1]
                wk = pend[2]
                lt = W.exposure(side, wk["close"], wk["atr"])
                fee, fperp = (F_SPOT, 0.0) if side > 0 else (F_PERP, 1.0)
                e0 = cash
                tr = dict(signal=pend[3], entry=day, i0=i, side=side, expo=lt, atr=wk["atr"], eq0=e0, best=O[i], curatr=wk["atr"],
                          stop0=wk["close"] - side * W.STOP_K * wk["atr"], entry_px=O[i] * (1 + SLIP * side), n_in=0, n_out=0)
                tr["stop"] = tr["stop0"]
                st = dict(tp=0, add=[], lim=None, fav=[], usc=[], h20=False, parte=lt * e0)
                px = tr["entry_px"]
                if "tempo" in cfg:
                    st["parte"] /= len(cfg["tempo"]); st["add"] = [i + k for k in cfg["tempo"][1:]]
                elif "limite" in cfg:
                    a, gg, _ = cfg["limite"]
                    st["parte"] /= 2; st["lim"], st["lim_fine"] = px - side * a * tr["atr"], i + gg - 1
                elif "favore" in cfg:
                    a, gg = cfg["favore"]
                    st["parte"] /= len(a) + 1; st["fav"] = [px + side * k * tr["atr"] for k in a]
                    st["fav_fine"] = i + gg - 1 if gg else len(idx)
                compra(st["parte"], i, O[i])
                tr["q0"] = abs(qty)
                if "opz" in cfg and cfg["opz"][3] is None:
                    o_compra(i)
            pend = None
        if side:
            while st["usc"] and st["usc"][0] == i:
                st["usc"].pop(0)
                if st["usc"]:
                    vendi(1 / (len(st["usc"]) + 1), O[i])
                else:
                    chiudi(O[i], i, "scala"); break
        if side and vs:
            while st["add"] and st["add"][0] == i:
                st["add"].pop(0); compra(st["parte"], i, O[i])
            if op is not None and i >= op["scad"]:
                o_vendi(O[i], i); o_compra(i)
            if st.get("nuovo_h"):
                h_apri(-cfg["perp20"][1] * qty, O[i]); st["nuovo_h"] = False
            if st.get("nuova_o"):
                o_compra(i); st["nuova_o"] = False
        # ---------------------------------------------------------------- durante il giorno
        if side:
            tl = tr["best"] - side * W.TRAIL_K * tr["curatr"]
            stop = tr["stop"] = max(tr["stop"], tl) if side > 0 else min(tr["stop"], tl)
            contro, pro = (L[i], H[i]) if side > 0 else (H[i], L[i])     # estremo sfavorevole e favorevole
            if st["lim"] is not None and (contro - st["lim"]) * side <= 0:
                compra(st["parte"], i, min(O[i], st["lim"]) if side > 0 else max(O[i], st["lim"])); st["lim"] = None
            preso = (contro - stop) * side <= 0
            raw_stop = min(O[i], stop) if side > 0 else max(O[i], stop)
            if "hedge" in cfg:
                lv, ing = tr["entry_px"] * (1 - side * cfg["hedge"]), tr["entry_px"]
                giu, su = (contro - lv) * side <= 0, (pro - ing) * side >= 0
                ap = min(O[i], lv) if side > 0 else max(O[i], lv)
                if preso:
                    if not hq and giu and (ap - raw_stop) * side > 0:       # il livello di copertura viene prima dello stop
                        h_apri(-qty, ap); conta["stop_con_hedge"] += 1
                elif hq:
                    if su:
                        h_chiudi(max(O[i], ing) if side > 0 else min(O[i], ing))
                        if (C[i] - lv) * side <= 0:
                            h_apri(-qty, lv); conta["doppio_b4"] += 1
                elif giu:
                    h_apri(-qty, ap)
                    if (C[i] - ing) * side >= 0:
                        h_chiudi(ing); conta["doppio_b4"] += 1
            if preso:
                chiudi(raw_stop, i, "stop" if stop == tr["stop0"] else "trail")
            else:
                while "tp" in cfg and st["tp"] < len(cfg["tp"]):
                    u, v = cfg["tp"][st["tp"]]
                    lvl = tr["entry_px"] * (1 + side * v) if u == "pct" else tr["entry_px"] + side * v * W.STOP_K * tr["atr"]
                    if (pro - lvl) * side < 0:
                        break
                    vendi(cfg["fraz"] * tr["q0"] / abs(qty), max(O[i], lvl) if side > 0 else min(O[i], lvl)); st["tp"] += 1
                fu = (fperp * qty + hq) * C[i] * FU[i]
                if fu:
                    cash -= fu; tot["funding"] += fu; tr["funding"] = tr.get("funding", 0.0) + fu
                tr["best"] = max(tr["best"], C[i]) if side > 0 else min(tr["best"], C[i])
                # soglie lette in chiusura → ordini di domani
                if vs and st["lim"] is not None and i >= st["lim_fine"]:
                    st["lim"] = None
                    if cfg["limite"][2]:
                        st["add"] = [i + 1]
                while vs and st["fav"] and i <= st["fav_fine"] and (C[i] - st["fav"][0]) * side >= 0:
                    st["fav"].pop(0); st["add"].append(i + 1)
                su = (C[i] / tr["entry_px"] - 1) * side
                if "perp20" in cfg and not st["h20"] and su >= cfg["perp20"][0]:
                    st["h20"] = st["nuovo_h"] = True
                if "opz" in cfg and cfg["opz"][3] is not None and not st["h20"] and su >= cfg["opz"][3]:
                    st["h20"] = st["nuova_o"] = True
        eq[i] = cash + ((qty * C[i] - cost) + (hq * C[i] - hcost) + (op["n"] * o_val(C[i], i + 1, i) if op else 0.0) if side else 0.0)
        # ---------------------------------------------------------------- decisione della domenica
        if day in dom and day.weekday() == 6:
            wk = dom[day]
            if side:
                tr["curatr"] = wk["atr"]
            d = W._decide(wk, vs)
            pend = d + (wk, day) if d else None
    out = dict(trades=trades, e=eq[t0:], idx=idx[t0:], tot={k: v * capital for k, v in tot.items()}, capital=capital, open=None, conta=conta, t0=t0)
    if side:
        i = len(idx) - 1
        fine = eq[i] - abs(qty) * C[i] * fee - abs(hq) * C[i] * F_PERP
        out["open"] = dict(tr, exit=None, i1=i, reason="aperta", pnl=fine / tr["eq0"] - 1)
    return out


# ==================================================================================================== BTC già posseduti
def possesso(f: pd.DataFrame, base: dict, cfg: dict, start: str, dv: np.ndarray | None = None, contanti: bool = False) -> dict:
    """60.000 $ già in BTC (valore 1 all'apertura di `start`). base = risultato di conto(f, {}) sugli stessi giorni (posizioni di W3.2).
    cfg: short=(quota, "short"|"non_long") oppure opz=(gambe, giorni) con gamba = (tipo, distanza, punti di volatilità, +1 comprata/−1 venduta).
    A ogni chiusura della copertura il risultato si regola in BTC; con contanti=True resta in contanti (solo controllo)."""
    f = f[f["close"].notna()]
    idx = f.index
    O, _, _, C = _arr(f)
    FU = f["funding"].fillna(0).to_numpy(float)
    t0 = idx.searchsorted(pd.Timestamp(start))
    n, cash, h, hc = 1.0 / O[t0], 0.0, 0.0, 0.0
    cs = F_SPOT + SLIP
    eq = np.full(len(idx), np.nan)
    tot = dict(commissioni=0.0, scivolamento=0.0, funding=0.0, premi=0.0, incassi_opz=0.0)
    ep, cur, legs, scad = [], None, [], None

    def spesa(x, k):
        nonlocal cash
        cash -= x; tot[k] += x

    def regola(px):
        """Contante → BTC (o BTC venduti per coprire una perdita), con i costi dello spot."""
        nonlocal n, cash
        if contanti or not cash:
            return
        d = cash / (px * (1 + cs)) if cash > 0 else cash / (px * (1 - cs))
        tot["commissioni"] += abs(d) * px * F_SPOT; tot["scivolamento"] += abs(d) * px * SLIP
        n += d; cash = 0.0

    def apri(i, raw):
        nonlocal h, hc, cur
        cur = dict(entry=idx[i], i0=i, eq0=n * raw + cash, c0=cash)
        px = raw * (1 - SLIP)
        h = -cfg["short"][0] * n; hc = h * px
        spesa(-h * px * F_PERP, "commissioni"); tot["scivolamento"] += -h * raw * SLIP

    def chiudi(i, raw):
        nonlocal h, hc, cash, cur
        px = raw * (1 + SLIP)
        cash += h * px - hc
        spesa(-h * px * F_PERP, "commissioni"); tot["scivolamento"] += -h * raw * SLIP
        cur.update(exit=idx[i], i1=i, pnl=(cash - cur["c0"]) / cur["eq0"]); ep.append(cur)
        h = hc = 0.0; cur = None
        regola(raw)

    def uno(g, F, ia, iv):
        return black(g["tipo"], F, g["K"], (scad - ia) / 365, dv[iv] / 100 + g["bump"])

    def o_apri(i):
        nonlocal legs, scad, n, cash, cur
        gambe, gg = cfg["opz"]
        F = O[i]; scad = i + gg
        legs = [dict(tipo=t, K=F * (1 + (-d if t == "P" else d)), bump=b / 100, s=s) for t, d, b, s in gambe]
        cur = dict(entry=idx[i], i0=i, eq0=n * F)
        netto = 0.0                                                   # esborso per 1 BTC coperto (negativo = incasso)
        for g in legs:
            g["p"] = uno(g, F, i, i - 1) * (1 + g["s"] * O_SPR)
            netto += g["s"] * g["p"] + F * O_FEE
        # si vendono (o comprano) BTC finché il premio è pagato e ogni BTC rimasto è coperto
        m = n * F * (1 - cs) / (F * (1 - cs) + netto) if netto > 0 else n * F * (1 + cs) / (F * (1 + cs) + netto)
        d = abs(m - n) * F
        tot["commissioni"] += d * F_SPOT + m * F * O_FEE * len(legs); tot["scivolamento"] += d * SLIP
        for g in legs:
            tot["premi" if g["s"] > 0 else "incassi_opz"] += m * g["p"]
        cur["esborso"] = m * netto; n = m

    def o_chiudi(i):
        nonlocal legs, cash, cur
        F, inc = O[i], 0.0
        for g in legs:
            v = uno(g, F, i, i - 1)
            inc += n * (g["s"] * v - (F * O_FEE if v > 0 else 0.0))
            tot["commissioni"] += n * F * O_FEE if v > 0 else 0.0
            tot["incassi_opz" if g["s"] > 0 else "premi"] += n * v
        cur.update(exit=idx[i], i1=i, pnl=(inc - cur["esborso"]) / cur["eq0"]); ep.append(cur)
        cash += inc; legs, cur = [], None
        regola(F)

    lato = np.zeros(len(idx), int)
    eventi: dict[int, list] = {}
    for t in base["trades"] + ([base["open"]] if base["open"] else []):
        eventi.setdefault(t["i0"], []).append(("in", t["side"], None))
        if t["exit"] is not None:
            eventi.setdefault(t["i1"], []).append(("out", t["side"], t["exit_raw"]))
    del lato
    modo = cfg["short"][1] if "short" in cfg else None
    if modo == "non_long":
        apri(t0, O[t0])
    for i in range(t0, len(idx)):
        for tipo, s, raw in eventi.get(i, []):
            if modo == "short" and s < 0:
                apri(i, O[i]) if tipo == "in" else chiudi(i, raw)
            elif modo == "non_long" and s > 0:
                chiudi(i, O[i]) if tipo == "in" else apri(i, raw)
        if "opz" in cfg:
            if legs and i >= scad:
                o_chiudi(i)
            if not legs:
                o_apri(i)
        if h:
            spesa(h * C[i] * FU[i], "funding")
        eq[i] = n * C[i] + cash + (h * C[i] - hc) + sum(g["s"] * n * uno(g, C[i], i + 1, i) for g in legs)
    out = dict(trades=ep, e=eq[t0:], idx=idx[t0:], tot={k: v * base["capital"] for k, v in tot.items()}, capital=base["capital"], open=None, t0=t0, n=n)
    if cur:
        i = len(idx) - 1
        if h:
            g = cash - cur["c0"] + h * C[i] * (1 + SLIP) - hc + h * C[i] * F_PERP
        else:
            g = sum(l["s"] * n * uno(l, C[i], i + 1, i) for l in legs) - cur["esborso"]
        out["open"] = dict(cur, exit=None, i1=i, pnl=g / cur["eq0"])
    return out


def dca(O: np.ndarray, C: np.ndarray, s: int, H: int, parti: int) -> np.ndarray:
    """Conto (da 1) per H giorni dall'apertura del giorno s: `parti` acquisti uguali ogni 7 giorni, costo dello spot, resto in contanti."""
    k = np.arange(0, H)
    acq = (k % 7 == 0) & (k // 7 < parti)
    btc = np.cumsum(np.where(acq, 1 / parti / (O[s:s + H] * (1 + SLIP) * (1 + F_SPOT)), 0.0))
    return 1 - np.cumsum(acq) / parti + btc * C[s:s + H]


VARIANTI = {
    "E1": ("E", "3 parti, giorni 0-2-4", dict(tempo=(0, 2, 4))),
    "E2": ("E", "3 parti, giorni 0-7-14", dict(tempo=(0, 7, 14))),
    "E3": ("E", "metà + limite 0,5 ATR, poi resta metà", dict(limite=(0.5, 14, False))),
    "E4": ("E", "metà + limite 0,5 ATR, poi a mercato", dict(limite=(0.5, 14, True))),
    "E5": ("E", "metà + metà a +0,5 ATR (28 giorni)", dict(favore=((0.5,), 28))),
    "E6": ("E", "un terzo, +0,5 ATR, +1 ATR", dict(favore=((0.5, 1.0), None))),
    "U1": ("U", "un terzo a +10% e +20%", dict(tp=(("pct", .10), ("pct", .20)), fraz=1 / 3)),
    "U2": ("U", "metà a +1R", dict(tp=(("R", 1),), fraz=1 / 2)),
    "U3": ("U", "un terzo a +1R e +2R", dict(tp=(("R", 1), ("R", 2)), fraz=1 / 3)),
    "U4": ("U", "un quarto a +15, +30, +45%", dict(tp=(("pct", .15), ("pct", .30), ("pct", .45)), fraz=1 / 4)),
    "U5": ("U", "metà all'uscita, metà con lo stop", dict(resto=True)),
    "U6": ("U", "uscita in 3 parti, giorni 0-2-4", dict(scala_uscita=(0, 2, 4))),
    "B1": ("B", "perp contrario a metà da +20%", dict(perp20=(.20, .5))),
    "B2": ("B", "opzione 1 mese al 10%, sempre", dict(opz=(.10, 5, 30, None))),
    "B3": ("B", "opzione 1 mese al 10%, da +20%", dict(opz=(.10, 5, 30, .20))),
    "B4": ("B", "hedge classico a -5%", dict(hedge=.05)),
    "A1": ("A", "short 100% se W3.2 è short", dict(short=(1.0, "short"))),
    "A2": ("A", "short 50% se W3.2 è short", dict(short=(0.5, "short"))),
    "A3": ("A", "short 100% se W3.2 non è long", dict(short=(1.0, "non_long"))),
    "A4": ("A", "put 3 mesi al 20% sotto", dict(opz=((("P", .20, 8, 1),), 91))),
    "A5": ("A", "put 3 mesi al 10% sotto", dict(opz=((("P", .10, 5, 1),), 91))),
    "A6": ("A", "collar put -20% / call +30%", dict(opz=((("P", .20, 8, 1), ("C", .30, 0, -1)), 91))),
}
CON_OPZ = ("B2", "B3", "A4", "A5", "A6")
