"""uscite · REGOLE e MOTORE comuni (libreria della fase 2; da committare insieme a PREREG.md, prima di qualsiasi rendimento).

W3.2 (radar/weekly.py) resta identica: segnali, dimensione, stop iniziale, trailing 2,5 ATRw a cricchetto, uscite della domenica
(EMA21, distribuzione), costi. Questo file aggiunge SOLO regole d'uscita; con Regola() vuota riproduce radar.weekly.simulate
(verifica: python3 regole.py → verifica.txt). Non modifica radar/ (costanti e funzioni importate, nessuna copia delle regole).

Famiglie (PREREG.md §4; tutte le percentuali sono sul PREZZO D'INGRESSO eseguito, «guadagno» = movimento a favore, long e short):
  F0(sl)                 stop a −sl dal prezzo d'ingresso; vale lo stop più protettivo fra questo e quello di W3.2.
  F1(griglia)            prese parziali a limite: ((livello, quota della quantità iniziale), ...); il resto segue W3.2.
  F2(A, d, s)            stop a scalini: quando la MIGLIOR CHIUSURA giornaliera raggiunge +A, +A+s, +A+2s … lo stop sale a
                         (scalino − d). Esempio A 0,20, s 0,10, d 0,15: +20→+5, +30→+15, +40→+25, +50→+35 …
  F3(Z, quota, att)      limite di restituzione: dopo che la miglior chiusura ha raggiunto +att, stop al livello che conserva
                         (1 − Z) del guadagno massimo in chiusura; quota 1,0 = esce tutto, 0,5 = esce metà (una volta).
  F4(fonte, att, quota)  uscita parziale informata dai dati (una definizione per fonte: FLOW, OI, LIQ, DVOL, MVRV), solo dopo
                         +att di miglior chiusura, una volta per operazione, all'apertura del giorno dopo il segnale.
  F5(f1, prot)           combinazione F0 + una griglia F1 + una protezione F2/F3 (scelte in IS con scegli_is, PREREG §6).
Ogni famiglia F1–F5 include F0 (sl 0,20) salvo sl=None (solo per la riga descrittiva «senza F0»).

Esecuzione (candele giornaliere; «controllo orario» = tocco del minimo/massimo del giorno, come lo stop di W3.2 nel backtest):
- ordini di stop (W3.2, F0, F2, F3): scattano al tocco, dal livello più alto al più basso per un long (specchio per lo short),
  al livello o all'apertura se il prezzo apre oltre, slittamento e commissioni di W3.2. I livelli di F2/F3 si aggiornano sulla
  chiusura giornaliera (come il trailing di W3.2) e valgono dal giorno dopo: nessuna ambiguità d'ordine dentro la candela.
- prese a limite (F1): al tocco, al livello o all'apertura se apre oltre, con slittamento (prudente) e commissioni. Nel giorno in
  cui scatta un qualsiasi ordine di stop le prese NON si eseguono (prudente: vale lo stop).
- F4: segnale letto alla chiusura del giorno t con dati fino a t−1 (ritardo di un giorno), esecuzione all'apertura di t+1.
- rientro dopo un'uscita totale aggiunta: "A" = logica di W3.2 invariata (da flat, alla domenica, si entra se il segnale è vero);
  "N" = nessun nuovo ingresso finché l'operazione originale di W3.2 non è finita (sensibilità).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "dati_nuovi")); sys.path.insert(0, str(ROOT / "research" / "w32_asset2"))
from radar import weekly as W  # noqa: E402
import motore as M  # noqa: E402  (frame ufficiali)
import lib as L  # noqa: E402  (setp: R 0,25 · k 2,5)

END = M.END                                  # 2026-11-24 (frame congelati, come le lezioni 132–134)
IS_END, OOS_START = "2022-12-31", "2023-01-01"
# (asset, periodo) → (frame lungo?, inizio, fine)
PERIODI = {
    ("BTC", "2018"): (True, "2018-01-01", END), ("BTC", "2021"): (False, "2021-01-01", END), ("ETH", "2021"): (False, "2021-01-11", END),
    ("BTC", "IS"): (True, "2018-01-01", IS_END), ("ETH", "IS"): (False, "2021-01-11", IS_END),
    ("BTC", "OOS"): (False, OOS_START, END), ("ETH", "OOS"): (False, OOS_START, END),
}
RIF = {("BTC", "2018"): 242755, ("BTC", "2021"): 84820, ("ETH", "2021"): 39572}      # W3.2 ufficiale (equity finale, 10.000 $)
SL = 0.20            # vincolo dell'utente
ATT = 0.15           # attivazione di F3 e F4 (miglior chiusura ≥ +15%)
M_HOLM = 14          # numero di varianti giudicate (PREREG §4)


# ====================================================================================== regole
@dataclass(frozen=True)
class Regola:
    nome: str = "W3.2"
    sl: float | None = None            # F0
    tp: tuple = ()                     # F1: ((livello, quota), ...)
    scal: tuple | None = None          # F2: (A, d, s)
    rest: tuple | None = None          # F3: (Z, quota, att)
    dati: tuple | None = None          # F4: (fonte, att, quota, parametri come tuple di coppie)
    rientro: str = "A"


W32 = Regola()
G1 = ((0.10, 1 / 3), (0.20, 1 / 3))                                   # 1/3 a +10%, 1/3 a +20%, resto con W3.2
G2 = ((0.10, 0.25), (0.15, 0.25), (0.20, 0.25), (0.30, 0.25))         # 25% a +10/+15/+20/+30% (a +30% la posizione è chiusa)
GRIGLIE = {"G1": G1, "G2": G2}
F2_GRIGLIA = [(A, d) for A in (0.15, 0.20, 0.30) for d in (0.10, 0.15, 0.20) if d <= A]   # 8 configurazioni, s = 0,10
F2_ESEMPIO = (0.20, 0.15)                                             # +20→+5, +30→+15, +40→+25 (esempio dell'incarico)
F3_VARIANTI = [(0.33, 1.0), (0.50, 1.0), (0.33, 0.5), (0.50, 0.5)]    # (Z, quota)
F4_FONTI = ("FLOW", "OI", "LIQ", "DVOL", "MVRV")
F4_PAR = {"FLOW": (("n", 14),), "OI": (("q", 0.05), ("n", 3)), "LIQ": (("k", 5.0), ("win", 90)), "DVOL": (("q", 0.90),), "MVRV": (("q", 0.10),)}
F4_VICINI = {"FLOW": [(("n", 7),), (("n", 21),)], "OI": [(("q", 0.025), ("n", 3)), (("q", 0.10), ("n", 3))],
             "LIQ": [(("k", 3.0), ("win", 90)), (("k", 8.0), ("win", 90))], "DVOL": [(("q", 0.80),), (("q", 0.95),)],
             "MVRV": [(("q", 0.05),), (("q", 0.20),)]}


def F0(sl: float = SL, rientro: str = "A") -> Regola:
    return Regola(nome=f"F0 stop −{sl:.0%}", sl=sl, rientro=rientro)


def F1(griglia: str | tuple = "G1", scala: float = 1.0, sl: float | None = SL, rientro: str = "A") -> Regola:
    """griglia: "G1", "G2" o tupla esplicita; scala moltiplica i livelli (vicini: 0,75 e 1,25)."""
    g = GRIGLIE[griglia] if isinstance(griglia, str) else tuple(griglia)
    g = tuple((round(lv * scala, 6), q) for lv, q in g)
    nm = griglia if isinstance(griglia, str) else "griglia"
    return Regola(nome=f"F1 {nm}" + (f" ×{scala:g}" if scala != 1 else ""), sl=sl, tp=g, rientro=rientro)


def F2(A: float = F2_ESEMPIO[0], d: float = F2_ESEMPIO[1], s: float = 0.10, sl: float | None = SL, rientro: str = "A") -> Regola:
    return Regola(nome=f"F2 scalini +{A:.0%}/−{d:.0%}", sl=sl, scal=(A, d, s), rientro=rientro)


def F3(Z: float = 0.33, quota: float = 1.0, att: float = ATT, sl: float | None = SL, rientro: str = "A") -> Regola:
    return Regola(nome=f"F3 restituzione {Z:.0%} {'tutto' if quota >= 1 else 'metà'}" + (f" att {att:.0%}" if att != ATT else ""),
                  sl=sl, rest=(Z, quota, att), rientro=rientro)


def F4(fonte: str, att: float = ATT, quota: float = 0.5, par: tuple | None = None, sl: float | None = SL) -> Regola:
    assert fonte in F4_FONTI
    par = F4_PAR[fonte] if par is None else tuple(par)
    return Regola(nome=f"F4 {fonte} " + ",".join(f"{k}={v:g}" for k, v in par) + (f" att {att:.0%}" if att != ATT else ""),
                  sl=sl, dati=(fonte, att, quota, par))


def F5(f1: Regola, prot: Regola, sl: float | None = SL, rientro: str = "A") -> Regola:
    """Combinazione: F0 + griglia di f1 + protezione di prot (F2 o F3)."""
    return Regola(nome=f"F5 = F0 + [{f1.nome}] + [{prot.nome}]", sl=sl, tp=f1.tp, scal=prot.scal, rest=prot.rest, rientro=rientro)


def senza_f0(r: Regola) -> Regola:
    return replace(r, nome=r.nome + " (senza F0)", sl=None)


def con_rientro(r: Regola, modo: str) -> Regola:
    return replace(r, nome=r.nome + f" (rientro {modo})", rientro=modo)


# ====================================================================================== dati delle uscite F4 (disponibili alla data)
def _serie_cz(nome: str) -> pd.DataFrame:
    """cz_storico (v, bv) o cz_oi_liq (oi_usd, liq_long_usd, liq_short_usd): Coinalyze giornaliero per exchange.
    Si scarta l'ultimo giorno del file (può essere incompleto)."""
    p = HERE / "dati" / f"cz_{nome}.csv"
    if not p.exists() and nome == "storico":
        p = ROOT / "research" / "timeframe" / "cz" / "cz_storico.csv"
    d = pd.read_csv(p, parse_dates=["date"])
    return d[d["date"] < d["date"].max()]


def _agg(asset: str, nome: str, col: str, vuoto_zero: bool = False) -> pd.Series:
    """Somma dei tre exchange (Binance, Bybit, OKX) nei soli giorni in cui tutti e tre hanno la riga."""
    x = _serie_cz(nome)
    x = x[(x.asset == asset) & x.ex.isin(("binance", "bybit", "okx"))]
    rig = x.pivot_table(index="date", columns="ex", values="t", aggfunc="count")
    g = x.pivot_table(index="date", columns="ex", values=col, aggfunc="first", dropna=False).reindex(rig.index)   # una riga per exchange e giorno
    pieno = rig.reindex(columns=["binance", "bybit", "okx"]).notna().all(axis=1)
    if vuoto_zero:
        g = g.fillna(0.0)
    else:
        pieno &= g.reindex(columns=["binance", "bybit", "okx"]).notna().all(axis=1)
    return g.sum(axis=1).where(pieno)


def flusso_aggregato(asset: str) -> pd.Series:
    """pf14z dei tre exchange insieme (come research/timeframe/cz_test.py): delta 14 g / volume 14 g, z a 180 g."""
    from radar.features import _z
    v, bv = _agg(asset, "storico", "v"), _agg(asset, "storico", "bv")
    delta = 2 * bv - v
    return _z(delta.rolling(14).sum() / v.rolling(14).sum(), 180)


def _quant_passato(x: pd.Series, q: float, win: int, minobs: int) -> pd.Series:
    """Quantile q dei `win` valori PRECEDENTI (escluso il giorno)."""
    return x.shift(1).rolling(win, min_periods=minobs).quantile(q)


@lru_cache(maxsize=None)
def _segnali_cache(asset: str, lungo: bool, fonte: str, par: tuple):
    return _segnali(M.frame(asset, long=lungo), asset, fonte, dict(par))


def segnali(asset: str, lungo: bool, fonte: str, par: tuple | None = None):
    """(sig_long, sig_short): Serie booleane giornaliere sull'indice del frame. True nel giorno t = alla CHIUSURA di t la
    condizione è vera usando dati fino a t−1; l'uscita parziale si esegue all'apertura di t+1. Niente dato = False (buco dichiarato)."""
    return _segnali_cache(asset, lungo, fonte, F4_PAR[fonte] if par is None else tuple(par))


def _segnali(f: pd.DataFrame, asset: str, fonte: str, p: dict):
    f = f[f["close"].notna()]
    ix = f.index
    c = f["close"]
    if fonte == "FLOW":
        # flusso perp aggregato dei 3 exchange dove esiste, altrimenti il pf14z del frame (Binance / proxy): stessa media a
        # 3 giorni ritardata di un giorno di W3.2 (live_flow). Contro la posizione per n giorni consecutivi.
        z = flusso_aggregato(asset).reindex(ix)
        s = z.where(z.notna(), f["pf14z"])
        lf = s.rolling(W.FLOW_N, min_periods=2).mean().shift(1)
        n = int(p["n"])
        sl_ = (lf < 0).rolling(n).sum() == n
        ss_ = (lf > 0).rolling(n).sum() == n
        return sl_.fillna(False), ss_.fillna(False)
    if fonte == "OI":
        # pulizia della leva dal lato della posizione: open interest aggregato in MONETE (USD / chiusura) che scende in n giorni
        # più del quantile q dei 365 giorni precedenti, con il prezzo che negli stessi n giorni va CONTRO la posizione.
        oi = (_agg(asset, "oi_liq", "oi_usd").reindex(ix) / c)
        n = int(p["n"])
        ch = oi / oi.shift(n) - 1
        thr = _quant_passato(ch, p["q"], 365, 180)
        giu = (ch < thr) & thr.notna() & ch.notna()
        mv = c / c.shift(n) - 1
        return (giu & (mv < 0)).shift(1, fill_value=False), (giu & (mv > 0)).shift(1, fill_value=False)
    if fonte == "LIQ":
        # picco di liquidazioni del lato della posizione: liquidazioni giornaliere aggregate ≥ k × mediana dei `win` giorni precedenti.
        out = []
        for col in ("liq_long_usd", "liq_short_usd"):
            x = _agg(asset, "oi_liq", col, vuoto_zero=True).reindex(ix)
            med = x.shift(1).rolling(int(p["win"]), min_periods=int(p["win"] * 2 / 3)).median()
            out.append(((x >= p["k"] * med) & (med > 0) & x.notna()).shift(1, fill_value=False))
        return out[0], out[1]
    if fonte == "DVOL":
        # volatilità implicita estrema: DVOL (chiusura giornaliera) sopra il quantile q dei 365 giorni precedenti; vale per i due lati.
        d = pd.read_csv(ROOT / "research" / "opzioni_direzione" / "dati" / f"dvol_{asset}_1D.csv", parse_dates=["t"]).set_index("t")["close"]
        d.index = d.index.normalize()
        d = d[~d.index.duplicated()].reindex(ix)
        thr = _quant_passato(d, p["q"], 365, 180)
        hot = ((d > thr) & thr.notna() & d.notna()).shift(1, fill_value=False)
        return hot, hot
    if fonte == "MVRV":
        # zone della lezione 125: euforia = MVRV sopra il quantile 1−q dei 1.460 giorni precedenti (contro il long);
        # capitolazione = sotto il quantile q (contro lo short).
        path = ROOT / "research" / "utxo_pl" / "mvrv.csv" if asset == "BTC" else ROOT / "research" / "dati_nuovi" / "data" / "mvrv" / "eth_mvrv.csv"
        m = pd.read_csv(path, parse_dates=["date"]).set_index("date")["mvrv"].astype(float)
        lo = _quant_passato(m, p["q"], 1460, 1460)
        hi = _quant_passato(m, 1 - p["q"], 1460, 1460)
        euf = ((m > hi) & hi.notna()).reindex(ix, fill_value=False).shift(1, fill_value=False)
        cap = ((m < lo) & lo.notna()).reindex(ix, fill_value=False).shift(1, fill_value=False)
        return euf, cap
    raise ValueError(fonte)


# ====================================================================================== motore
@lru_cache(maxsize=None)
def contesto(asset: str, periodo: str):
    lungo, start, end = PERIODI[(asset, periodo)]
    f = M.frame(asset, long=lungo)
    f = f[f["close"].notna()]
    f = f[f.index <= end]
    L.setp(W)
    w = W.weekly_bars(f)
    return dict(asset=asset, periodo=periodo, lungo=lungo, f=f, w=w, idx=f.index, t0=int(f.index.searchsorted(pd.Timestamp(start))),
                O=f["open"].to_numpy(float), H=f["high"].to_numpy(float), Lo=f["low"].to_numpy(float), C=f["close"].to_numpy(float),
                FU=f["funding"].fillna(0).to_numpy(float), dom={d: w.loc[d] for d in w.index})


def simula(cx: dict, regola: Regola | None = None, per_trade=None, sig=None, finestre=None, r_rischio: float | None = None) -> dict:
    """W3.2 + regola d'uscita. per_trade(k) → Regola per la k-esima operazione (placebo sui livelli); sig = (long, short) array
    booleani per F4 (se None si calcolano dalla fonte della regola); finestre = [(i_ingresso, i_uscita)] di W3.2 per il rientro "N";
    r_rischio = rischio allo stop iniziale diverso da 0,25 (solo per il confronto «W3.2 a rischio ridotto»)."""
    regola = regola or W32
    idx, O, H, Lo, C, FU, dom, t0 = (cx[k] for k in ("idx", "O", "H", "Lo", "C", "FU", "dom", "t0"))
    L.setp(W, r_rischio or 0.25)
    SLIP = W.SLIP
    cash, qty, cost, side, pend, tr = 1.0, 0.0, 0.0, 0, None, None
    frate, fperp = W.FEE_PERP, 1.0
    trades, eq = [], np.full(len(idx), np.nan)
    rg, ntr, pend_dati, blocco_fino = regola, 0, False, -1
    if sig is None and regola.dati is not None and per_trade is None:
        a, b = segnali(cx["asset"], cx["lungo"], regola.dati[0], regola.dati[3])
        sig = (a.reindex(idx, fill_value=False).to_numpy(bool), b.reindex(idx, fill_value=False).to_numpy(bool))

    def vendi(dq: float, px: float, i: int, motivo: str) -> None:
        nonlocal cash, qty, cost
        tutto = abs(dq) >= abs(qty) * (1 - 1e-9)
        if tutto:
            dq, c = qty, cost
        else:
            c = cost * dq / qty
        cash += dq * px - c - abs(dq) * px * frate
        tr["real"] += (dq / tr["q0"]) * (px / tr["px0"] - 1) * side
        tr["uscite"].append((str(idx[i].date()), round(px, 2), round(dq / tr["q0"], 4), motivo))
        if tutto:
            qty, cost = 0.0, 0.0
        else:
            qty, cost = qty - dq, cost - c

    def chiudi(px: float, i: int, motivo: str) -> None:
        nonlocal qty, cost, side, tr, pend_dati, blocco_fino
        vendi(qty, px, i, motivo)
        mv = (px / tr["px0"] - 1) * side
        tr["mfe"] = max(tr["mfe"], mv)
        tr.update(exit=str(idx[i].date()), i_exit=i, exit_px=round(px, 2), reason=motivo, pnl=cash / tr["eq0"] - 1, move=mv)
        trades.append(tr)
        if rg.rientro == "N" and motivo in ("sl", "scal", "rest", "tp") and finestre:
            for a, b in finestre:
                if a <= i <= b:
                    blocco_fino = max(blocco_fino, b)
        tr, qty, cost, side, pend_dati = None, 0.0, 0.0, 0, False

    for i in range(t0, len(idx)):
        day = idx[i]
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
                rg = per_trade(ntr) if per_trade else regola
                ntr += 1
                tr = dict(signal=str(pend[3].date()), entry=str(day.date()), i_entry=i, side="long" if side > 0 else "short",
                          entry_px=round(px, 2), px0=px, q0=q, expo=round(lt, 3), eq0=cash + abs(q) * px * frate,
                          stop0=float(wk["close"] - side * W.STOP_K * wk["atr"]), best=O[i], curatr=float(wk["atr"]),
                          uscite=[], real=0.0, mfe=0.0, tp_fatti=set(), prot=None, pav=None, rest_fatta=False, dati_fatta=False,
                          i_att=None, regola=rg.nome)
                tr["stop"] = tr["stop0"]
            pend = None
        if side and pend_dati:                                   # F4: uscita parziale all'apertura dopo il segnale
            pend_dati = False
            if not tr["dati_fatta"]:
                tr["dati_fatta"] = True
                dq = min(abs(rg.dati[2] * tr["q0"]), abs(qty)) * side
                px = O[i] * (1 - SLIP * side)
                if abs(dq) >= abs(qty) * (1 - 1e-9):
                    chiudi(px, i, "dati")
                else:
                    vendi(dq, px, i, "dati")
        if side:
            px0 = tr["px0"]
            tl = tr["best"] - side * W.TRAIL_K * tr["curatr"]
            stop = max(tr["stop"], tl) if side > 0 else min(tr["stop"], tl)
            tr["stop"] = stop
            ordini = [(stop, 1.0, "stop" if stop == tr["stop0"] else "trail")]
            if rg.sl is not None:
                ordini.append((px0 * (1 - rg.sl * side), 1.0, "sl"))
            if tr["prot"] is not None:
                ordini.append((tr["prot"], 1.0, "scal"))
            if tr["pav"] is not None and not tr["rest_fatta"]:
                ordini.append((tr["pav"], rg.rest[1], "rest"))
            if len(ordini) > 1:
                ordini.sort(key=lambda o: -side * o[0])          # long: prima il livello più alto; short: il più basso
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
                        tr["rest_fatta"] = True
                        dq = min(abs(quota * tr["q0"]), abs(qty)) * side
                        if abs(dq) >= abs(qty) * (1 - 1e-9):
                            chiudi(px, i, motivo)
                        else:
                            vendi(dq, px, i, motivo)
            if side and not toccato and rg.tp:                   # prese a limite (mai nel giorno di uno stop)
                for k, (lv, qf) in enumerate(rg.tp):
                    if not side:
                        break
                    if k in tr["tp_fatti"]:
                        continue
                    lvl = px0 * (1 + lv * side)
                    if (side > 0 and H[i] >= lvl) or (side < 0 and Lo[i] <= lvl):
                        px = (max(O[i], lvl) if side > 0 else min(O[i], lvl)) * (1 - SLIP * side)
                        tr["tp_fatti"].add(k)
                        dq = min(abs(qf * tr["q0"]), abs(qty)) * side
                        if abs(dq) >= abs(qty) * (1 - 1e-9):
                            chiudi(px, i, "tp")
                        else:
                            vendi(dq, px, i, "tp")
            if side:
                cash -= fperp * qty * C[i] * FU[i]
                tr["best"] = max(tr["best"], C[i]) if side > 0 else min(tr["best"], C[i])
                tr["mfe"] = max(tr["mfe"], (H[i] / px0 - 1) if side > 0 else (1 - Lo[i] / px0))
                g = (tr["best"] / px0 - 1) * side                 # guadagno massimo in chiusura: livelli validi da domani
                if rg.scal is not None and g >= rg.scal[0] - 1e-12:
                    A, d, s = rg.scal
                    lvl = px0 * (1 + (A + int(np.floor((g - A) / s + 1e-9)) * s - d) * side)
                    tr["prot"] = lvl if tr["prot"] is None else (max(tr["prot"], lvl) if side > 0 else min(tr["prot"], lvl))
                if rg.rest is not None and g >= rg.rest[2] - 1e-12:
                    lvl = px0 * (1 + (1 - rg.rest[0]) * g * side)
                    tr["pav"] = lvl if tr["pav"] is None else (max(tr["pav"], lvl) if side > 0 else min(tr["pav"], lvl))
                if tr["i_att"] is None and g >= ATT - 1e-12:
                    tr["i_att"] = i
                if rg.dati is not None and sig is not None and not tr["dati_fatta"] and g >= rg.dati[1] - 1e-12 and sig[0 if side > 0 else 1][i]:
                    pend_dati = True
        eq[i] = cash + (qty * C[i] - cost if side else 0.0)
        if day.dayofweek == 6 and day in dom:
            wk = dom[day]
            if side:
                tr["curatr"] = float(wk["atr"])
            d = W._decide(wk, side)
            pend = d + (wk, day) if d else None
    L.setp(W)
    aperta = None
    if side:
        i = len(idx) - 1
        mv = (C[i] / tr["px0"] - 1) * side
        aperta = dict(tr, exit=None, i_exit=i, reason="aperta", move=mv, real=tr["real"] + (qty / tr["q0"]) * mv,
                      pnl=(eq[i] - abs(qty) * C[i] * frate) / tr["eq0"] - 1)
    return {"trades": trades, "open": aperta, "equity": pd.Series(eq[t0:], idx[t0:]) * 10000.0}


@lru_cache(maxsize=None)
def base(asset: str, periodo: str) -> dict:
    """W3.2 com'è nello stesso contesto (riferimento e finestre delle operazioni originali)."""
    return simula(contesto(asset, periodo), W32)


def finestre(asset: str, periodo: str) -> list:
    b = base(asset, periodo)
    return [(t["i_entry"], t["i_exit"]) for t in b["trades"] + ([b["open"]] if b["open"] else [])]


# ====================================================================================== metriche comuni
def _tutte(r: dict) -> list:
    return r["trades"] + ([r["open"]] if r["open"] else [])


def restituzione(tr: list, soglia: float = 0.10) -> float:
    """Restituzione mediana del guadagno massimo (%), sulle operazioni con MFE ≥ soglia: (MFE − movimento realizzato) / MFE.
    MFE = massimo movimento a favore al tocco fra l'ingresso e la chiusura dell'ultima parte; movimento realizzato = media delle
    uscite pesata per la quota di quantità iniziale (operazione aperta: ultima chiusura)."""
    q = [(t["mfe"] - t["real"]) / t["mfe"] for t in tr if t["mfe"] >= soglia]
    return float(np.median(q) * 100) if q else np.nan


def metriche_eq(e: pd.Series, capitale: float = 10000.0) -> dict:
    e = e.dropna()
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    fin = float(e.iloc[-1])
    dd = float((e / e.cummax() - 1).min())
    cagr = (fin / capitale) ** (1 / yrs) - 1 if yrs > 0 else 0.0
    return dict(fin=round(fin), rend=round((fin / capitale - 1) * 100, 1), cagr=round(cagr * 100, 1), dd=round(dd * 100, 1),
                mar=round((fin / capitale - 1) / abs(dd), 2) if dd < 0 else np.nan, cd=round(cagr / abs(dd), 3) if dd < 0 else np.nan)


def metriche(r: dict) -> dict:
    """Capitale finale (10.000 $), rendimento, CAGR, DD giornaliero, MAR (rendimento/DD, come radar.weekly.metrics), CAGR/DD,
    operazioni, win rate, perdita peggiore per operazione (sul capitale), restituzione mediana, uscite aggiunte."""
    tr = _tutte(r)
    pn = np.array([t["pnl"] for t in tr]) if tr else np.zeros(0)
    extra = sum(1 for t in tr for u in t["uscite"] if u[3] in ("sl", "tp", "scal", "rest", "dati"))
    toccate = sum(1 for t in tr if any(u[3] in ("sl", "tp", "scal", "rest", "dati") for u in t["uscite"]))
    m = metriche_eq(r["equity"])
    m.update(n=len(tr), wr=round(float((pn > 0).mean() * 100), 1) if len(pn) else np.nan,
             peggiore=round(float(pn.min() * 100), 1) if len(pn) else np.nan, rest_med=round(restituzione(tr), 1),
             uscite_agg=extra, op_toccate=toccate)
    return m


def run(asset: str, periodo: str, regola: Regola | None = None, dettaglio: bool = False):
    """Esegue una regola su un campione: asset "BTC"/"ETH", periodo "2018" (solo BTC), "2021", "IS", "OOS".
    Ritorna le metriche (dict); con dettaglio=True anche il risultato grezzo (operazioni, equity)."""
    regola = regola or W32
    cx = contesto(asset, periodo)
    r = simula(cx, regola, finestre=finestre(asset, periodo) if regola.rientro == "N" else None)
    m = dict(regola=regola.nome, asset=asset, periodo=periodo, **metriche(r))
    return (m, r) if dettaglio else m


def insieme(periodo: str, regola: Regola | None = None, dettaglio: bool = False):
    """BTC + ETH a capitali separati (10.000 $ ciascuno, somma delle due equity; periodo "2021" o "OOS", "IS" solo descrittivo
    dal 2021-01-11). Metriche su 20.000 $; operazioni dei due asset insieme."""
    regola = regola or W32
    rb, re_ = run("BTC", periodo, regola, True)[1], run("ETH", periodo, regola, True)[1]
    return _insieme(rb, re_, regola.nome, periodo, dettaglio)


def _insieme(rb: dict, re_: dict, nome: str, periodo: str, dettaglio: bool = False):
    e = pd.concat([rb["equity"], re_["equity"]], axis=1).dropna()
    e = e.sum(axis=1)
    r = {"trades": rb["trades"] + re_["trades"], "open": None, "equity": e}
    tr = _tutte(rb) + _tutte(re_)
    pn = np.array([t["pnl"] for t in tr])
    m = metriche_eq(e, 20000.0)
    m.update(n=len(tr), wr=round(float((pn > 0).mean() * 100), 1), peggiore=round(float(pn.min() * 100), 1),
             rest_med=round(restituzione(tr), 1))
    m = dict(regola=nome, asset="BTC+ETH", periodo=periodo, **m)
    return (m, r) if dettaglio else m


def senza_migliore(asset: str, periodo: str, r: dict) -> dict:
    """Equity senza l'episodio migliore: i rendimenti giornalieri dentro la finestra dell'operazione di W3.2 con il pnl più alto
    (ingresso escluso → uscita inclusa) si azzerano; la stessa finestra si toglie a W3.2 e alla variante."""
    b = base(asset, periodo)
    best = max(_tutte(b), key=lambda t: t["pnl"])
    e = r["equity"].dropna()
    ret = e.pct_change().fillna(e.iloc[0] / 10000.0 - 1)
    a, z = contesto(asset, periodo)["idx"][best["i_entry"]], contesto(asset, periodo)["idx"][best["i_exit"]]
    ret[(ret.index >= a) & (ret.index <= z)] = 0.0
    return metriche_eq(10000.0 * (1 + ret).cumprod())


# ---------------------------------------------------------------------- confronto obbligatorio della lezione 101
@lru_cache(maxsize=None)
def _w32_r(asset: str, periodo: str, r: float) -> tuple:
    x = simula(contesto(asset, periodo), W32, r_rischio=r)
    m = metriche_eq(x["equity"])
    return m["fin"], m["dd"], x["equity"]


def w32_rischio_ridotto(asset: str, periodo: str, dd_obiettivo: float) -> dict:
    """W3.2 con rischio allo stop iniziale r ≤ 0,25 (griglia 0,005): il più alto r il cui DD giornaliero non supera dd_obiettivo
    (in %, negativo). asset "BTC+ETH" = stesso r sui due conti. Ritorna r, capitale finale e DD."""
    for r in np.round(np.arange(0.25, 0.0499, -0.005), 3):
        if asset == "BTC+ETH":
            e = pd.concat([_w32_r("BTC", periodo, float(r))[2], _w32_r("ETH", periodo, float(r))[2]], axis=1).dropna().sum(axis=1)
            m = metriche_eq(e, 20000.0)
            fin, dd = m["fin"], m["dd"]
        else:
            fin, dd, _ = _w32_r(asset, periodo, float(r))
        if dd >= dd_obiettivo:
            return dict(r=float(r), fin=fin, dd=dd)
    return dict(r=np.nan, fin=np.nan, dd=np.nan)


# ---------------------------------------------------------------------- scelta in IS (PREREG §6): solo BTC 2018–2022 ed ETH 2021–2022
def punteggio_is(regola: Regola) -> dict:
    """Riferimento = F0 da solo (lo stop −20% è comune a tutte le famiglie: la scelta misura l'effetto marginale della regola).
    Ammissibile se, su BTC IS ed ETH IS: capitale ≥ 90% del riferimento e perdita peggiore non peggiore (tolleranza 0,5 punti).
    Punteggio = media sui due campioni di max(ΔDD / 3, Δrestituzione / 15) (punti di miglioramento divisi per le soglie)."""
    out, amm, pt, rap = {}, True, [], []
    for a in ("BTC", "ETH"):
        v, b = run(a, "IS", regola), run(a, "IS", F0() if regola.sl is not None else W32)
        ratio = v["fin"] / b["fin"]
        ddg, rsg = v["dd"] - b["dd"], b["rest_med"] - v["rest_med"]
        amm &= bool(ratio >= 0.90 and v["peggiore"] >= b["peggiore"] - 0.5)
        pt.append(max(ddg / 3, (rsg if rsg == rsg else -9) / 15)); rap.append(ratio)
        out.update({f"{a}_fin": v["fin"], f"{a}_rapporto": round(ratio, 3), f"{a}_dd": v["dd"], f"{a}_ddgain": round(ddg, 1),
                    f"{a}_rest": v["rest_med"], f"{a}_restgain": round(rsg, 1), f"{a}_peggiore": v["peggiore"]})
    return dict(regola=regola.nome, ammissibile=amm, punteggio=round(float(np.mean(pt)), 3), rapporto=round(float(np.mean(rap)), 3), **out)


def scegli_f2() -> tuple:
    """F2: fra le 8 configurazioni della griglia, la migliore per punteggio IS fra le ammissibili che hanno almeno metà dei vicini
    di griglia (A o d adiacente) ammissibili; a parità (entro 0,05) il rapporto di capitale più alto. Se nessuna è ammissibile
    e stabile: F2_ESEMPIO (dichiarato «non selezionabile in IS»). Ritorna ((A, d), tabella IS)."""
    As, ds = (0.15, 0.20, 0.30), (0.10, 0.15, 0.20)
    tab = {c: punteggio_is(F2(*c)) for c in F2_GRIGLIA}
    def vicini(c):
        ia, id_ = As.index(c[0]), ds.index(c[1])
        v = [(As[j], c[1]) for j in (ia - 1, ia + 1) if 0 <= j < 3] + [(c[0], ds[j]) for j in (id_ - 1, id_ + 1) if 0 <= j < 3]
        return [x for x in v if x in tab]
    ok = [c for c in F2_GRIGLIA if tab[c]["ammissibile"] and np.mean([tab[v]["ammissibile"] for v in vicini(c)]) >= 0.5]
    df = pd.DataFrame([dict(A=c[0], d=c[1], stabile=c in ok, **tab[c]) for c in F2_GRIGLIA])
    if not ok:
        return F2_ESEMPIO, df
    top = max(tab[c]["punteggio"] for c in ok)
    return max((c for c in ok if tab[c]["punteggio"] >= top - 0.05), key=lambda c: tab[c]["rapporto"]), df


def scegli_f5(f2_scelta: tuple) -> tuple:
    """F5 = F0 + la griglia F1 con il punteggio IS più alto + la protezione (F2 scelta o una delle 4 F3) con il punteggio IS più
    alto fra le ammissibili (se nessuna è ammissibile: il punteggio più alto). Ritorna (Regola F5, tabella IS dei candidati)."""
    c1 = [F1("G1"), F1("G2")]
    cp = [F2(*f2_scelta)] + [F3(Z, q) for Z, q in F3_VARIANTI]
    t1, tp = [punteggio_is(r) for r in c1], [punteggio_is(r) for r in cp]
    b1 = c1[int(np.argmax([t["punteggio"] for t in t1]))]
    amm = [i for i, t in enumerate(tp) if t["ammissibile"]] or list(range(len(cp)))
    bp = cp[max(amm, key=lambda i: tp[i]["punteggio"])]
    return F5(b1, bp), pd.DataFrame(t1 + tp)


# ---------------------------------------------------------------------- placebo (PREREG §8)
def _cd_insieme_oos(rb: dict, re_: dict) -> float:
    return _insieme(rb, re_, "", "OOS")["cd"]


def placebo(regola: Regola, n: int = 1000, seme: int = 20261204) -> dict:
    """Statistica: CAGR/DD di BTC + ETH insieme in OOS (2023→). p = (1 + n. placebo ≥ variante) / (n + 1).
    Livelli a caso (per operazione): F0 sl ~ U[0,10; 0,35]; F1 stessi numero di prese e quote, livelli ~ U[0,05; 0,60] ordinati;
    F2 A ~ U[0,10; 0,40], d ~ U[0,05; min(A; 0,30)]; F3 Z ~ U[0,15; 0,85], attivazione ~ U[0,05; 0,40] (quota invariata).
    Giorni a caso (F4): stesso numero di uscite parziali della variante per asset, in operazioni scelte a caso fra quelle con
    almeno un giorno utile (miglior chiusura ≥ attivazione), giorno uniforme fra i giorni utili. Nel placebo F0 resta com'è
    (sl 0,20) tranne che per F0 stessa: isola l'effetto della famiglia."""
    rng = np.random.default_rng(seme)
    veri = {a: simula(contesto(a, "OOS"), regola) for a in ("BTC", "ETH")}
    t_var = _cd_insieme_oos(veri["BTC"], veri["ETH"])
    solo_f0 = regola.tp == () and regola.scal is None and regola.rest is None and regola.dati is None

    def estrai(_k):
        r = regola
        if solo_f0:
            return replace(r, sl=float(rng.uniform(0.10, 0.35)))
        if r.tp:
            lv = np.sort(rng.uniform(0.05, 0.60, len(r.tp)))
            r = replace(r, tp=tuple((float(x), q) for x, (_, q) in zip(lv, r.tp)))
        if r.scal is not None:
            A = float(rng.uniform(0.10, 0.40))
            r = replace(r, scal=(A, float(rng.uniform(0.05, min(A, 0.30))), r.scal[2]))
        if r.rest is not None:
            r = replace(r, rest=(float(rng.uniform(0.15, 0.85)), r.rest[1], float(rng.uniform(0.05, 0.40))))
        return r

    utili = {}
    if regola.dati is not None:                                   # giorni utili dalla corsa con il solo F0 (le parziali non cambiano il percorso)
        for a in ("BTC", "ETH"):
            cx = contesto(a, "OOS")
            b = simula(cx, replace(regola, dati=None))
            att = regola.dati[1]
            C, px = cx["C"], None
            lista = []
            for t in _tutte(b):
                sg = 1 if t["side"] == "long" else -1
                best, gg = cx["O"][t["i_entry"]], []
                for i in range(t["i_entry"], t["i_exit"]):       # il segnale del giorno i si esegue a i+1: serve i < uscita
                    best = max(best, C[i]) if sg > 0 else min(best, C[i])
                    if (best / t["px0"] - 1) * sg >= att:
                        gg.append(i)
                if gg:
                    lista.append(gg)
            k = sum(1 for t in _tutte(veri[a]) for u in t["uscite"] if u[3] == "dati")
            utili[a] = (lista, k, len(cx["idx"]))
    out = []
    for _ in range(n):
        rr = {}
        for a in ("BTC", "ETH"):
            cx = contesto(a, "OOS")
            if regola.dati is not None:
                lista, k, nn = utili[a]
                s = np.zeros(nn, bool)
                for j in rng.choice(len(lista), size=min(k, len(lista)), replace=False) if lista and k else []:
                    s[int(rng.choice(lista[j]))] = True
                rr[a] = simula(cx, regola, sig=(s, s))
            else:
                rr[a] = simula(cx, regola, per_trade=estrai)
        out.append(_cd_insieme_oos(rr["BTC"], rr["ETH"]))
    out = np.array(out)
    return dict(regola=regola.nome, t_variante=t_var, t_w32=_cd_insieme_oos(base("BTC", "OOS"), base("ETH", "OOS")),
                placebo_mediana=float(np.median(out)), p=float((1 + (out >= t_var).sum()) / (n + 1)), n=n)


def holm(ps: dict, m: int = M_HOLM, a: float = 0.05) -> dict:
    """Holm su m = 14 varianti dichiarate (anche se alcune non sono eseguibili: contano come non passate)."""
    ordine = sorted(ps, key=ps.get)
    ok, stop = {}, False
    for i, k in enumerate(ordine):
        stop = stop or ps[k] > a / (m - i)
        ok[k] = not stop
    return ok


# ---------------------------------------------------------------------- tabella standard di una variante (fase 2)
CAMPIONI = [("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021"), ("BTC", "IS"), ("ETH", "IS"), ("BTC", "OOS"), ("ETH", "OOS")]


def tabella(regola: Regola, famiglia: str, ruolo: str = "variante") -> list:
    """Righe standard per ris_<famiglia>.csv: i 7 campioni + insieme 2021 e insieme OOS, con a fianco W3.2, il capitale senza
    l'episodio migliore e W3.2 a rischio ridotto allo stesso DD (lezione 101)."""
    righe = []
    for a, p in CAMPIONI:
        v, r = run(a, p, regola, True)
        b, rb = run(a, p, W32, True)
        sm, smb = senza_migliore(a, p, r), senza_migliore(a, p, rb)
        rr = w32_rischio_ridotto(a, p, v["dd"]) if v["dd"] > b["dd"] else dict(r=0.25, fin=b["fin"], dd=b["dd"])
        righe.append(dict(famiglia=famiglia, ruolo=ruolo, **v, w32_fin=b["fin"], w32_dd=b["dd"], w32_rest=b["rest_med"],
                          w32_peggiore=b["peggiore"], w32_n=b["n"], w32_wr=b["wr"], rapporto=round(v["fin"] / b["fin"], 3),
                          ddgain=round(v["dd"] - b["dd"], 1), restgain=round(b["rest_med"] - v["rest_med"], 1),
                          senza_migl_fin=sm["fin"], senza_migl_dd=sm["dd"], w32_senza_migl_fin=smb["fin"], w32_senza_migl_dd=smb["dd"],
                          ridotto_r=rr["r"], ridotto_fin=rr["fin"], ridotto_dd=rr["dd"]))
    for p in ("2021", "OOS"):
        v, b = insieme(p, regola), insieme(p, W32)
        rr = w32_rischio_ridotto("BTC+ETH", p, v["dd"]) if v["dd"] > b["dd"] else dict(r=0.25, fin=b["fin"], dd=b["dd"])
        righe.append(dict(famiglia=famiglia, ruolo=ruolo, **v, w32_fin=b["fin"], w32_dd=b["dd"], w32_rest=b["rest_med"],
                          w32_peggiore=b["peggiore"], w32_n=b["n"], w32_wr=b["wr"], rapporto=round(v["fin"] / b["fin"], 3),
                          ddgain=round(v["dd"] - b["dd"], 1), restgain=round(b["rest_med"] - v["rest_med"], 1),
                          ridotto_r=rr["r"], ridotto_fin=rr["fin"], ridotto_dd=rr["dd"]))
    return righe


SPILLO = ("2018-10-15", 7091.41)     # massimo Binance 7.680 $ (de-peg di USDT, una candela di 4 ore); 7.091,41 = massimo delle altre 4h del giorno


def run_senza_spillo(periodo: str, regola: Regola) -> dict:
    """BTC "2018" o "IS" con il massimo giornaliero del 15/10/2018 sostituito (solo per il tocco degli ordini: candele
    settimanali, ATR e segnali di W3.2 restano quelli ufficiali). Sensibilità dichiarata nel PREREG §8."""
    cx = dict(contesto("BTC", periodo))
    H = cx["H"].copy()
    H[cx["idx"].get_loc(pd.Timestamp(SPILLO[0]))] = SPILLO[1]
    cx["H"] = H
    r = simula(cx, regola, finestre=finestre("BTC", periodo) if regola.rientro == "N" else None)
    return dict(regola=regola.nome + " (senza spillo 15/10/2018)", asset="BTC", periodo=periodo, **metriche(r))


def giudica(righe: list, righe_vicini: list | None = None, holm_ok: bool | None = None) -> dict:
    """Criteri «via di mezzo» (PREREG §7) dalle righe di tabella() della variante e dei suoi vicini (lista di liste).
    Tolleranze: «non peggiore» = DD entro 1 punto, restituzione entro 5 punti, perdita peggiore entro 0,5 punti.
    (f) placebo + Holm si passa da fuori (holm_ok), dopo aver raccolto i p di tutte le 14 varianti."""
    x = {(r["asset"], r["periodo"]): r for r in righe}
    S = [("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021"), ("BTC+ETH", "2021")]
    prot = lambda r: r["ddgain"] >= 3 or r["restgain"] >= 15
    non_peggio = lambda r: r["ddgain"] >= -1 and r["restgain"] >= -5
    agisce = lambda r: r.get("op_toccate", 1) > 0
    c = {}
    c["a"] = all(x[k]["rapporto"] >= 0.90 for k in S)
    c["b"] = prot(x[("BTC+ETH", "2021")]) and all(prot(x[k]) or not agisce(x[k]) for k in S[:3])
    c["c"] = all(x[k]["peggiore"] >= x[k]["w32_peggiore"] - 0.5 for k in S[:3])
    per = [("BTC", "IS"), ("ETH", "IS"), ("BTC", "OOS"), ("ETH", "OOS"), ("BTC+ETH", "OOS")]
    c["d"] = (all(x[k]["rapporto"] >= 0.90 and non_peggio(x[k]) for k in per) and prot(x[("BTC+ETH", "OOS")])
              and any(agisce(x[k]) for k in per[:2]) and any(agisce(x[k]) for k in per[2:4]))
    if righe_vicini is not None:
        ok = True
        for rv in righe_vicini:
            v = {(r["asset"], r["periodo"]): r for r in rv}
            a, o = v[("BTC+ETH", "2021")], v[("BTC+ETH", "OOS")]
            ok &= a["rapporto"] >= 0.90 and o["rapporto"] >= 0.90 and non_peggio(a) and (a["ddgain"] > 0 or a["restgain"] > 0)
        c["e"] = bool(ok)
    else:
        c["e"] = None
    c["f"] = holm_ok
    c["g"] = all(x[k]["senza_migl_fin"] >= 0.90 * x[k]["w32_senza_migl_fin"] and x[k]["senza_migl_dd"] >= x[k]["w32_senza_migl_dd"] - 1 for k in S[:3])
    c["h"] = all(x[k]["fin"] > x[k]["ridotto_fin"] for k in S + [("BTC+ETH", "OOS")] if x[k]["ddgain"] > 0)
    c["passa"] = all(v is True for v in c.values())
    return c


def buy_hold(asset: str, periodo: str) -> dict:
    cx = contesto(asset, periodo)
    c = cx["f"]["close"].iloc[cx["t0"]:]
    e = c / (cx["O"][cx["t0"]] * (1 + W.SLIP)) * (1 - W.FEE_SPOT) * (1 - W.FEE_SPOT) * 10000.0
    return dict(regola="Buy & hold", asset=asset, periodo=periodo, **metriche_eq(e))


# ====================================================================================== verifica (solo W3.2: nessuna variante)
if __name__ == "__main__":
    out = ["Verifica del motore (solo W3.2 e configurazioni degeneri che non scattano mai: nessun rendimento di variante)"]
    degeneri = [Regola(nome="sl 99%", sl=0.99), Regola(nome="tp +900%", tp=((9.0, 0.5),)), Regola(nome="scalini da +900%", scal=(9.0, 0.15, 0.10)),
                Regola(nome="restituzione da +900%", rest=(0.33, 1.0, 9.0)), Regola(nome="rientro N senza uscite", rientro="N")]
    for (a, p), rif in RIF.items():
        cx = contesto(a, p)
        L.setp(W)
        ref = W.simulate(cx["f"], start=PERIODI[(a, p)][1])
        mio = simula(cx, W32)
        diff = float((ref["equity"] - mio["equity"]).abs().max())
        nt = (len(ref["trades"]) + bool(ref["open"]), len(mio["trades"]) + bool(mio["open"]))
        dg = max(float((simula(cx, g, finestre=finestre(a, p)).get("equity") - mio["equity"]).abs().max()) for g in degeneri)
        ok = diff < 1e-6 and abs(ref["equity"].iloc[-1] - rif) <= 1 and nt[0] == nt[1] and dg < 1e-6
        out.append(f"{a} dal {PERIODI[(a, p)][1]}: radar.weekly {ref['equity'].iloc[-1]:,.0f} $ · motore {mio['equity'].iloc[-1]:,.0f} $ · "
                   f"scarto massimo dell'equity {diff:.2e} $ · operazioni {nt[0]} = {nt[1]} · degeneri {dg:.2e} $ · rif. {rif:,} $ · {'OK' if ok else 'DIVERSO'}")
    txt = "\n".join(out)
    print(txt)
    (HERE / "verifica.txt").write_text(txt + "\n")
