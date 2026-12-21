"""uscite_ideali · MOTORE: W3.2 (radar/weekly.py) + regole d'uscita aggiunte (PREREG.md §4–§5). Non modifica radar/.

Il ciclo giornaliero è quello di radar.weekly.simulate: weekly_bars, exposure, _decide e le costanti (stop e trailing 2,5 ATRw
a cricchetto, uscite della domenica EMA21 e distribuzione, rischio 25%, commissioni 0,1% spot / 0,05% perp, slittamento 0,1%,
funding reale sugli short) sono IMPORTATI, non riscritti. Con Regola() vuota il motore coincide con radar.weekly.simulate
(controllo: test_ui.py su dati sintetici, ui_run.py --verifica sui frame reali, stampa solo lo scarto).
Estende research/uscite/regole.py (simula) e research/tp_capitolazione/tp_cap_engine.py (eventi di eccesso) con le famiglie
nuove; le definizioni già usate (F1, F2, F3, F4, META-30G, eccesso) sono le stesse e sono confrontate con quei motori nei test.

Ordine nel giorno i (come regole.simula):
 1. apertura: ordine settimanale in sospeso (uscita / ingresso di W3.2), poi ordini della regola in sospeso (uscite parziali o
    totali decise alla chiusura precedente), poi uscite forzate del placebo, poi acquisto dell'opzione in sospeso;
 2. dentro la candela: ordini di stop al tocco dal più protettivo (W3.2, sl, scalini, tetto, trailing aggiuntivo) al livello o
    all'apertura se il prezzo apre oltre, slittamento e commissioni; poi le prese a limite (mai nel giorno di uno stop);
 3. chiusura: funding, miglior chiusura, MFE al tocco, livelli e attivazioni (validi da domani), scadenza dell'opzione, equity;
 4. domenica: ATR ed EMA21 dell'ultima settimana chiusa, decisione di W3.2 (con il blocco del rientro C/N), regole settimanali;
 5. regole giornaliere su chiusura (calendario, dati, eccesso, opzione) se non c'è un ordine settimanale in sospeso.
Tutte le decisioni usano solo dati chiusi: prezzi fino alla chiusura del giorno, dati di flusso/funding ritardati di un giorno,
DVOL della chiusura precedente all'esecuzione.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

import ui_dati as D

W = D.W
K_W32 = 2.5
ADDED = {"sl", "tp", "scal", "tetto", "tetto_s", "trail2", "dati", "cal", "tempo", "ecc", "veloce", "plac"}


# ================================================================================================ regola
@dataclass(frozen=True)
class Regola:
    nome: str = "W3.2"
    sl: float | None = None        # stop a −sl dal prezzo d'ingresso (F0 di research/uscite)
    tp: tuple = ()                 # prese a limite ((guadagno, quota della quantità iniziale), ...)
    tp_r: tuple = ()               # prese a limite in multipli R dello stop iniziale ((m, quota), ...)
    scal: tuple | None = None      # stop a scalini (A, d, s) sulla miglior chiusura (F2)
    tetto: tuple | None = None     # tetto alla restituzione (((att, blocco), ...), quota): stop che conserva `blocco` del guadagno
                                   # massimo in chiusura, scaglione più alto raggiunto; quota 1 = tutto, < 1 = una volta
    tetto_s: tuple | None = None   # tetto su chiusura settimanale (att, blocco): tutto al lunedì
    dati: tuple | None = None      # (fonte "FLOW"/"FUND", att, quota, par)
    cal: tuple | None = None       # calendario (att, N giorni, quota): META-30G
    tempo: tuple | None = None     # (settimane, guadagno minimo in chiusura settimanale, quota)
    ecc: tuple | None = None       # eccesso (lati "S"/"LS", m_A, z_B, quota) come tp_capitolazione / eccesso_short
    veloce: tuple | None = None    # uscita veloce (tipo "ema"/"macd", par, guadagno minimo, quota)
    trail2: tuple | None = None    # trailing aggiuntivo (att, k, base "w"/"d", quota)
    sar: tuple | None = None       # accelerazione (att, passo, k_min): k scende di `passo` a ogni nuova miglior chiusura settimanale
    volx: tuple | None = None      # espansione di volatilità (att, mult, win, k2)
    opz: tuple | None = None       # protezione con opzioni (att, giorni, ("otm", x) | ("blocco", b))
    rientro: str = "A"             # dopo un'uscita totale aggiunta: "A" logica W3.2, "C" con inversione, "N" niente fino a fine W3.2


W32 = Regola()


# ================================================================================================ contesto
def contesto(f: pd.DataFrame, start: str, asset: str | None = None, nome: str = "", dvol: np.ndarray | None = None) -> dict:
    """Array e candele settimanali di un frame (colonne open, high, low, close, pf14z, funding). asset "BTC"/"ETH" attiva il
    flusso aggregato e il DVOL; None = alt o sintetico (pf14z del frame, niente opzioni). dvol = serie DVOL esplicita (dati sintetici)."""
    f = f[f["close"].notna()]
    w = W.weekly_bars(f)
    c = w["close"]
    w = w.copy()
    w["ema10"] = c.ewm(span=10, adjust=False).mean()
    m12 = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    w["m12"], w["s12"] = m12, m12.ewm(span=9, adjust=False).mean()
    w["m12p"], w["s12p"] = w["m12"].shift(1), w["s12"].shift(1)
    w["m8p"], w["s8p"] = w["macd"].shift(1), w["macd_sig"].shift(1)
    cols = ["close", "atr", "ema21", "ema10", "long", "short", "dist_long", "dist_short", "m12", "s12", "m12p", "s12p",
            "macd", "macd_sig", "m8p", "s8p"]
    dom = {d: {k: (bool(v) if k in ("long", "short", "dist_long", "dist_short") else float(v)) for k, v in r.items()}
           for d, r in w[cols].iterrows()}
    idx = f.index
    return dict(nome=nome, asset=asset, f=f, w=w, idx=idx, t0=int(idx.searchsorted(pd.Timestamp(start))), start=start,
                O=f["open"].to_numpy(float), H=f["high"].to_numpy(float), Lo=f["low"].to_numpy(float),
                C=f["close"].to_numpy(float), FU=f["funding"].fillna(0).to_numpy(float), dom=dom,
                atrd=D.atr_giornaliero(f), _sig={},
                dvol=np.asarray(dvol, float) if dvol is not None else (D.dvol(asset, idx) if asset else np.full(len(idx), np.nan)))


def _segnali(cx: dict, fonte: str, par: tuple) -> tuple:
    k = (fonte, par)
    if k not in cx["_sig"]:
        p = dict(par)
        if fonte == "FLOW":
            cx["_sig"][k] = D.segnali_flow(cx["f"], cx["asset"], int(p.get("n", 14)))
        elif fonte == "FUND":
            cx["_sig"][k] = D.segnali_funding(cx["f"], float(p.get("q", 0.90)))
        else:
            raise ValueError(fonte)
    return cx["_sig"][k]


# ================================================================================================ opzioni (Black-Scholes, r = 0)
def _N(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs(S: float, K: float, sigma: float, tau: float, call: bool) -> float:
    """Prezzo Black-Scholes europeo con tasso 0 (tau in anni). tau ≤ 0 o sigma ≤ 0: valore intrinseco."""
    intr = max(S - K, 0.0) if call else max(K - S, 0.0)
    if tau <= 0 or sigma <= 0 or not np.isfinite(sigma):
        return intr
    v = sigma * math.sqrt(tau)
    d1 = (math.log(S / K) + 0.5 * v * v) / v
    d2 = d1 - v
    return S * _N(d1) - K * _N(d2) if call else K * _N(-d2) - S * _N(-d1)


OPZ_ASK, OPZ_BID = 1.15, 0.95        # volatilità d'acquisto = DVOL × 1,15 (spread e skew, prudente); di vendita/valutazione × 0,95
OPZ_FEE, OPZ_FEE_CAP, OPZ_SETTLE = 0.0003, 0.125, 0.00015   # Deribit: 0,03% del sottostante (max 12,5% del premio); consegna 0,015%


def _fee_opz(S: float, prem: float, rate: float = OPZ_FEE) -> float:
    return min(rate * S, OPZ_FEE_CAP * prem)


# ================================================================================================ simulazione
def simula(cx: dict, rg: Regola | None = None, forz: np.ndarray | None = None, forz_opz: np.ndarray | None = None,
           finestre: list | None = None, r_rischio: float | None = None, slip: float | None = None) -> dict:
    """W3.2 + regola. forz = quote (della quantità iniziale; ≥ 1 = tutto) da vendere all'apertura del giorno (placebo);
    forz_opz = giorni di acquisto forzato dell'opzione (placebo); finestre = [(i_ingresso, i_uscita)] di W3.2 per il rientro N;
    r_rischio = rischio allo stop iniziale (solo per «W3.2 a rischio ridotto», lezione 101); slip = slittamento (sensibilità)."""
    rg = rg or W32
    idx, O, H, Lo, C, FU, dom, t0 = (cx[k] for k in ("idx", "O", "H", "Lo", "C", "FU", "dom", "t0"))
    ATRD, DV = cx["atrd"], cx["dvol"]
    n = len(idx)
    SLIP = W.SLIP if slip is None else slip
    old_r = (W.R_LONG, W.R_SHORT)
    if r_rischio is not None:
        W.R_LONG = W.R_SHORT = r_rischio
    sig = _segnali(cx, rg.dati[0], rg.dati[3]) if rg.dati is not None else None
    dates = idx.normalize()
    cash, qty, cost, side, pend, tr = 1.0, 0.0, 0.0, 0, None, None
    frate, fperp = W.FEE_PERP, 1.0
    trades, eq = [], np.full(n, np.nan)
    pend_open: list = []
    pend_opz = None
    blocco = {1: None, -1: None}
    blocco_fino = -1
    opt = None
    n_opz = 0

    def vendi(dq: float, px: float, i: int, motivo: str) -> None:
        nonlocal cash, qty, cost
        tutto = abs(dq) >= abs(qty) * (1 - 1e-9)
        if tutto:
            dq, c = qty, cost
        else:
            c = cost * dq / qty
        cash += dq * px - c - abs(dq) * px * frate
        tr["real"] += (dq / tr["q0"]) * (px / tr["px0"] - 1) * side
        tr["uscite"].append((i, px, dq / tr["q0"], motivo))
        if tutto:
            qty, cost = 0.0, 0.0
        else:
            qty, cost = qty - dq, cost - c

    def vendi_opz(i: int, S: float, sigma: float) -> None:
        nonlocal cash, opt
        tau = max(opt["exp"] - i, 0) / 365.0
        v = bs(S, opt["K"], sigma, tau, opt["call"])
        cash += opt["q"] * (v - _fee_opz(S, v))
        tr["opz"].append((i, "vendita", round(v, 6)))
        opt = None

    def chiudi(px: float, i: int, motivo: str) -> None:
        nonlocal qty, cost, side, tr, blocco_fino, pend_open, pend_opz
        if opt is not None:
            sg = DV[i - 1] if i > 0 and np.isfinite(DV[i - 1]) else opt["sig0"] * 100
            vendi_opz(i, px, sg / 100 * OPZ_BID)
        vendi(qty, px, i, motivo)
        mv = (px / tr["px0"] - 1) * side
        tr["mfe"] = max(tr["mfe"], mv)
        tr.update(exit=str(idx[i].date()), i_exit=i, exit_px=round(px, 2), reason=motivo, pnl=cash / tr["eq0"] - 1, move=mv)
        trades.append(tr)
        if motivo in ADDED:
            if rg.rientro == "N" and finestre:
                for a, b in finestre:
                    if a <= i <= b:
                        blocco_fino = max(blocco_fino, b)
            if rg.rientro == "C" and rg.veloce is not None:
                blocco[side] = rg.veloce
        tr, qty, cost, side, pend_open, pend_opz = None, 0.0, 0.0, 0, [], None

    def esegui_quota(quota: float, px: float, i: int, motivo: str) -> None:
        dq = min(abs(quota * tr["q0"]), abs(qty)) * side
        if quota >= 1.0 or abs(dq) >= abs(qty) * (1 - 1e-9):
            chiudi(px, i, motivo)
        else:
            vendi(dq, px, i, motivo)

    def compra_opz(i: int, forced: bool = False) -> None:
        nonlocal cash, opt, n_opz
        att, giorni, spec = rg.opz
        s_prev = DV[i - 1]
        if not np.isfinite(s_prev):
            return
        Cp = C[i - 1]
        G = (tr["best"] / tr["px0"] - 1) * side
        if spec[0] == "otm":
            K = Cp * (1 - side * spec[1])
        else:
            K = tr["px0"] * (1 + side * spec[1] * max(G, 0.0))
        S = O[i]
        sigma = s_prev / 100 * OPZ_ASK
        call = side < 0
        prem = bs(S, K, sigma, giorni / 365.0, call)
        q = abs(qty)
        cash -= q * (prem + _fee_opz(S, prem))
        exp_d = dates[i] + pd.Timedelta(days=giorni)
        exp_i = int(min(dates.searchsorted(exp_d), n - 1))
        opt = dict(K=K, call=call, q=q, exp=exp_i, sig0=s_prev / 100, prem=prem)
        tr["opz"].append((i, "acquisto", round(prem, 6), round(K, 6), exp_i))
        tr["opz_attiva"] = True
        n_opz += 1

    try:
        for i in range(t0, n):
            day = idx[i]
            # ---------------------------------------------------------------- 1. apertura
            if pend is not None:
                if pend[0] == "exit" and side:
                    chiudi(O[i] * (1 - SLIP * side), i, pend[1])
                elif pend[0] == "enter" and not side and i > blocco_fino:
                    side, wk = pend[1], pend[2]
                    lt = W.exposure(side, wk["close"], wk["atr"])
                    fs = min(lt, 1.0) / lt if side > 0 else 0.0
                    frate, fperp = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP, 1 - fs
                    px = O[i] * (1 + SLIP * side)
                    q = side * lt * cash / px
                    qty, cost = q, q * px
                    cash -= abs(q) * px * frate
                    stop0 = float(wk["close"] - side * W.STOP_K * wk["atr"])
                    r0 = abs(px - stop0) / px
                    tps = sorted([(lv, qf) for lv, qf in rg.tp] + [(m * r0, qf) for m, qf in rg.tp_r])
                    tr = dict(signal=str(pend[3].date()), entry=str(day.date()), i_entry=i, side="long" if side > 0 else "short",
                              entry_px=round(px, 2), px0=px, q0=q, expo=round(lt, 3), eq0=cash + abs(q) * px * frate,
                              stop0=stop0, stop=stop0, best=O[i], best_c=None, i_att_c=None, curatr=float(wk["atr"]),
                              curema=float(wk["ema21"]), best_w=None, uscite=[], real=0.0, mfe=0.0, tps=tps, tp_fatti=set(),
                              prot=None, pav=None, tetto_fatto=False, t2=None, t2_on=False, t2_fatto=False, k_sar=K_W32,
                              sar_on=False, volx_on=False, fatti=set(), opz=[], opz_attiva=False)
                pend = None
            if side and pend_open:
                todo, pend_open = pend_open, []
                for quota, motivo in todo:
                    if not side:
                        break
                    if motivo in tr["fatti"]:
                        continue
                    tr["fatti"].add(motivo)
                    esegui_quota(quota, O[i] * (1 - SLIP * side), i, motivo)
            if side and forz is not None and forz[i] > 0 and i > tr["i_entry"]:
                esegui_quota(float(forz[i]), O[i] * (1 - SLIP * side), i, "plac")
            if side and opt is None and rg.opz is not None and i > tr["i_entry"]:
                if pend_opz is not None or (forz_opz is not None and forz_opz[i]):
                    compra_opz(i)
            pend_opz = None
            # ---------------------------------------------------------------- 2. dentro la candela
            if side:
                px0 = tr["px0"]
                tl = tr["best"] - side * W.TRAIL_K * tr["curatr"]
                tr["stop"] = max(tr["stop"], tl) if side > 0 else min(tr["stop"], tl)
                kk = None                                    # trailing aggiuntivo: trail2 (k fisso), sar (k che scende), volx (k2)
                if rg.trail2 is not None and tr["t2_on"]:
                    kk, base, tr["t2_q"] = rg.trail2[1], rg.trail2[2], rg.trail2[3]
                elif rg.sar is not None and tr["sar_on"] and tr["k_sar"] < K_W32 - 1e-12:
                    kk, base, tr["t2_q"] = tr["k_sar"], "w", 1.0
                elif rg.volx is not None and tr["volx_on"]:
                    kk, base, tr["t2_q"] = rg.volx[3], "w", 1.0
                if kk is not None and not tr["t2_fatto"]:
                    a_ = tr["curatr"] if base == "w" else ATRD[i - 1]
                    lvl = tr["best"] - side * kk * a_
                    tr["t2"] = lvl if tr["t2"] is None else (max(tr["t2"], lvl) if side > 0 else min(tr["t2"], lvl))
                ordini = [(tr["stop"], 1.0, "stop" if tr["stop"] == tr["stop0"] else "trail")]
                if rg.sl is not None:
                    ordini.append((px0 * (1 - rg.sl * side), 1.0, "sl"))
                if tr["prot"] is not None:
                    ordini.append((tr["prot"], 1.0, "scal"))
                if tr["pav"] is not None and not tr["tetto_fatto"]:
                    ordini.append((tr["pav"], rg.tetto[1], "tetto"))
                if tr["t2"] is not None and not tr["t2_fatto"]:
                    ordini.append((tr["t2"], tr["t2_q"], "trail2"))
                if len(ordini) > 1:
                    ordini.sort(key=lambda o: -side * o[0])
                toccato = False
                for lvl, quota, motivo in ordini:
                    if not side:
                        break
                    if (side > 0 and Lo[i] <= lvl) or (side < 0 and H[i] >= lvl):
                        px = (min(O[i], lvl) if side > 0 else max(O[i], lvl)) * (1 - SLIP * side)
                        toccato = True
                        if quota >= 1.0:
                            chiudi(px, i, motivo)
                        else:
                            if motivo == "tetto":
                                tr["tetto_fatto"] = True
                            if motivo == "trail2":
                                tr["t2_fatto"] = True
                            esegui_quota(quota, px, i, motivo)
                if side and not toccato and tr["tps"]:
                    for k, (lv, qf) in enumerate(tr["tps"]):
                        if not side:
                            break
                        if k in tr["tp_fatti"]:
                            continue
                        lvl = px0 * (1 + lv * side)
                        if (side > 0 and H[i] >= lvl) or (side < 0 and Lo[i] <= lvl):
                            px = (max(O[i], lvl) if side > 0 else min(O[i], lvl)) * (1 - SLIP * side)
                            tr["tp_fatti"].add(k)
                            esegui_quota(qf, px, i, "tp")
            # ---------------------------------------------------------------- 3. chiusura
            if side:
                px0 = tr["px0"]
                cash -= fperp * qty * C[i] * FU[i]
                tr["best"] = max(tr["best"], C[i]) if side > 0 else min(tr["best"], C[i])
                tr["best_c"] = C[i] if tr["best_c"] is None else (max(tr["best_c"], C[i]) if side > 0 else min(tr["best_c"], C[i]))
                tr["mfe"] = max(tr["mfe"], (H[i] / px0 - 1) if side > 0 else (1 - Lo[i] / px0))
                G = (tr["best"] / px0 - 1) * side
                if rg.scal is not None and G >= rg.scal[0] - 1e-12:
                    A, d, s = rg.scal
                    lvl = px0 * (1 + (A + int(np.floor((G - A) / s + 1e-9)) * s - d) * side)
                    tr["prot"] = lvl if tr["prot"] is None else (max(tr["prot"], lvl) if side > 0 else min(tr["prot"], lvl))
                if rg.tetto is not None and not tr["tetto_fatto"]:
                    bl = None
                    for att, b in rg.tetto[0]:
                        if G >= att - 1e-12:
                            bl = b
                    if bl is not None:
                        lvl = px0 * (1 + bl * G * side)
                        tr["pav"] = lvl if tr["pav"] is None else (max(tr["pav"], lvl) if side > 0 else min(tr["pav"], lvl))
                if tr["i_att_c"] is None and rg.cal is not None and (tr["best_c"] / px0 - 1) * side >= rg.cal[0] - 1e-12:
                    tr["i_att_c"] = i
                # attivazioni del trailing aggiuntivo (il livello si calcola all'apertura di domani, come il trailing di W3.2)
                if rg.trail2 is not None and G >= rg.trail2[0] - 1e-12:
                    tr["t2_on"] = True
                if rg.sar is not None and G >= rg.sar[0] - 1e-12:
                    tr["sar_on"] = True
                if rg.volx is not None and not tr["volx_on"] and G >= rg.volx[0] - 1e-12:
                    att, mult, win, k2 = rg.volx
                    lo_ = max(0, i - win)
                    if i - lo_ >= win // 2 and ATRD[i] > mult * float(np.median(ATRD[lo_:i])):
                        tr["volx_on"] = True
                if rg.opz is not None and not tr["opz_attiva"] and G >= rg.opz[0] - 1e-12:
                    tr["opz_attiva"] = True
                if opt is not None and i >= opt["exp"]:
                    pay = max(C[i] - opt["K"], 0.0) if opt["call"] else max(opt["K"] - C[i], 0.0)
                    cash += opt["q"] * (pay - (_fee_opz(C[i], pay, OPZ_SETTLE) if pay > 0 else 0.0))
                    tr["opz"].append((i, "scadenza", round(pay, 6)))
                    opt = None
            ov = 0.0
            if opt is not None:
                sg = DV[i] if np.isfinite(DV[i]) else opt["sig0"] * 100
                ov = opt["q"] * bs(C[i], opt["K"], sg / 100 * OPZ_BID, max(opt["exp"] - i, 0) / 365.0, opt["call"])
            eq[i] = cash + (qty * C[i] - cost if side else 0.0) + ov
            # ---------------------------------------------------------------- 4. domenica
            if day.weekday() == 6 and day in dom:
                wk = dom[day]
                if side:
                    tr["curatr"], tr["curema"] = wk["atr"], wk["ema21"]
                for sd in (1, -1):
                    if blocco[sd] is not None and _inversione(blocco[sd], wk, sd):
                        blocco[sd] = None
                d = W._decide(wk, side)
                if d and d[0] == "enter" and blocco[d[1]] is not None:
                    d = None
                pend = d + (wk, day) if d else None
                if side:
                    px0 = tr["px0"]
                    gw = (wk["close"] / px0 - 1) * side
                    if rg.sar is not None:
                        if tr["best_w"] is not None and tr["sar_on"] and side * (wk["close"] - tr["best_w"]) > 0:
                            tr["k_sar"] = max(rg.sar[2], tr["k_sar"] - rg.sar[1])
                        tr["best_w"] = wk["close"] if tr["best_w"] is None else (max(tr["best_w"], wk["close"]) if side > 0 else min(tr["best_w"], wk["close"]))
                    if pend is None:
                        G = (tr["best"] / px0 - 1) * side
                        if rg.veloce is not None and "veloce" not in tr["fatti"] and gw >= rg.veloce[2] - 1e-12 and _contro(rg.veloce, wk, side):
                            pend_open.append((rg.veloce[3], "veloce"))
                        if rg.tempo is not None and "tempo" not in tr["fatti"]:
                            if (day - pd.Timestamp(tr["entry"])).days >= 7 * rg.tempo[0] - 1 and gw >= rg.tempo[1] - 1e-12:
                                pend_open.append((rg.tempo[2], "tempo"))
                        if rg.tetto_s is not None and G >= rg.tetto_s[0] - 1e-12 and gw < rg.tetto_s[1] * G:
                            pend_open.append((1.0, "tetto_s"))
            # ---------------------------------------------------------------- 5. regole giornaliere su chiusura
            if side and pend is None:
                px0 = tr["px0"]
                G = (tr["best"] / px0 - 1) * side
                if rg.cal is not None and "cal" not in tr["fatti"] and tr["i_att_c"] is not None and i == tr["i_att_c"] + rg.cal[1] \
                        and G >= rg.cal[0] - 1e-12:
                    pend_open.append((rg.cal[2], "cal"))
                if sig is not None and "dati" not in tr["fatti"] and G >= rg.dati[1] - 1e-12 and sig[0 if side > 0 else 1][i]:
                    pend_open.append((rg.dati[2], "dati"))
                if rg.ecc is not None and "ecc" not in tr["fatti"] and not tr.get("ecc_ev") and i > tr["i_entry"] \
                        and (rg.ecc[0] == "LS" or side < 0):
                    ref = C[i - 3] if i - 3 >= tr["i_entry"] else tr["entry_px"]
                    if side * (C[i] - ref) >= rg.ecc[1] * tr["curatr"] or side * (C[i] - tr["curema"]) >= rg.ecc[2] * tr["curatr"]:
                        tr["ecc_ev"] = i
                        pend_open.append((rg.ecc[3], "ecc"))
                if rg.opz is not None and opt is None and tr["opz_attiva"]:
                    pend_opz = i
    finally:
        W.R_LONG, W.R_SHORT = old_r
    aperta = None
    if side:
        i = n - 1
        mv = (C[i] / tr["px0"] - 1) * side
        aperta = dict(tr, exit=None, i_exit=i, reason="aperta", move=mv, real=tr["real"] + (qty / tr["q0"]) * mv,
                      pnl=(eq[i] - abs(qty) * C[i] * frate) / tr["eq0"] - 1)
    return {"trades": trades, "open": aperta, "equity": pd.Series(eq[t0:], idx[t0:]) * 10000.0, "n_opz": n_opz}


def _contro(v: tuple, wk: dict, side: int) -> bool:
    """Condizione dell'uscita veloce alla chiusura della domenica (contro la posizione)."""
    tipo, par = v[0], v[1]
    if tipo == "ema":
        return side * (wk["close"] - wk["ema10"]) < 0
    m, s, mp, sp = (wk["m12"], wk["s12"], wk["m12p"], wk["s12p"]) if par == (12, 26, 9) else (wk["macd"], wk["macd_sig"], wk["m8p"], wk["s8p"])
    if not (np.isfinite(mp) and np.isfinite(sp)):
        return False
    return side * (m - s) < 0 and side * (mp - sp) >= 0          # incrocio nella settimana appena chiusa


def _inversione(v: tuple, wk: dict, side: int) -> bool:
    """Rientro C: il blocco del lato `side` cade quando la condizione dell'uscita veloce si è invertita."""
    if v[0] == "ema":
        return side * (wk["close"] - wk["ema10"]) > 0
    m, s = (wk["m12"], wk["s12"]) if v[1] == (12, 26, 9) else (wk["macd"], wk["macd_sig"])
    return side * (m - s) > 0


def tutte(r: dict) -> list:
    return r["trades"] + ([r["open"]] if r["open"] else [])


def finestre(r: dict) -> list:
    """(i_ingresso, i_uscita) delle operazioni di una corsa (W3.2): finestre dei confronti e del rientro N."""
    return [(t["i_entry"], t["i_exit"]) for t in tutte(r)]


def uscite_aggiunte(r: dict) -> list:
    """[(i, quota, motivo)] delle uscite aggiunte dalla regola (non di W3.2), per il placebo e i conteggi."""
    return [(u[0], u[2], u[3]) for t in tutte(r) for u in t["uscite"] if u[3] in ADDED]
