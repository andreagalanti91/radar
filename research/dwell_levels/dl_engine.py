"""Dwell Levels · motore del backtest «da livello a livello» (PREREG.md par. 5–9).

Tempi in minuti dall'epoca (come le cache Binance); barre 15m UTC costruite dai minuti. Una decisione alla chiusura della barra b
usa solo minuti < inizio di b+1 e i livelli del giorno (calcolati con le sole candele chiuse prima della mezzanotte).
Il conto, le misure, il placebo (b) e Holm seguono research/assorbimento/ab_engine.py (stesse convenzioni), riscritti qui per
non dipendere da un'altra cartella.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, replace

import numpy as np

import dl_levels as dlv

DAY = 1440
BAR = 15
BPD = DAY // BAR       # 96 barre al giorno
WICK = 1.5             # sintetico: ampiezza degli stoppini a 1 minuto in sigma


# ----------------------------------------------------------------------------------------------------------- configurazioni
@dataclass(frozen=True)
class SigCfg:
    tol: float = 0.001             # tolleranza del tocco (frazione del livello)
    avvicinamento: int = 4         # chiusure 15m precedenti tutte dal lato di partenza, oltre la tolleranza
    candele_rifiuto: int = 1       # 1: tocco e chiusura dal lato di partenza nella stessa candela; 2: anche entro la successiva


@dataclass(frozen=True)
class TradeCfg:
    lati: tuple = (1, -1)          # +1 long, -1 short
    uscita: str = "L1"             # "L1": tutto al primo livello; "scalini": metà al primo, metà al secondo
    rr_su: str | None = "L1"       # filtro rapporto target/stop sul livello "L1", "L2" o nessuno (None)
    rr_min: float = 1.5
    margine_atr: float = 0.1       # stop = livello successivo +/- margine * ATR14 15m
    K: int = 192                   # uscita per tempo, in barre 15m (48 ore)
    delay: int = 1                 # minuti dopo l'apertura della barra successiva
    fee: float = 0.0005
    slip: float = 0.0002
    risk: float = 0.01
    lev_cap: float = 3.0
    cooldown_h: int = 24           # un trade per livello (+/- metà della distanza minima) ogni N ore
    dist_livello: float = 0.01     # distanza minima fra livelli della configurazione (per il cooldown)


# ----------------------------------------------------------------------------------------------------------- mercato
def atr_wilder(H, L, C, n=14):
    """ATR di Wilder sulle barre valide; le barre non valide ripetono l'ultimo valore (NaN prima del riscaldamento)."""
    out = np.full(len(C), np.nan)
    prev_c, val, cnt, buf = np.nan, np.nan, 0, []
    for i in range(len(C)):
        if np.isnan(C[i]):
            out[i] = val if cnt >= n else np.nan
            continue
        tr = H[i] - L[i] if np.isnan(prev_c) else max(H[i] - L[i], abs(H[i] - prev_c), abs(L[i] - prev_c))
        prev_c = C[i]
        cnt += 1
        if cnt < n:
            buf.append(tr)
        elif cnt == n:
            buf.append(tr)
            val = float(np.mean(buf))
        else:
            val = (val * (n - 1) + tr) / n
        out[i] = val if cnt >= n else np.nan
    return out


class Market:
    def __init__(self, sym, t, o, h, l, c, qv, fund_t, fund_rate):
        self.sym = sym
        t = np.asarray(t, np.int64)
        self.m0 = int(t[0] // DAY * DAY)
        self.n = int((t[-1] // DAY + 1) * DAY - self.m0)
        self.day0 = self.m0 // DAY
        self.O, self.H, self.L, self.C, self.V = (np.full(self.n, np.nan) for _ in range(5))
        i = t - self.m0
        self.O[i], self.H[i], self.L[i], self.C[i], self.V[i] = o, h, l, c, qv
        self.fund_t = np.asarray(fund_t, np.int64)
        self.fund_r = np.asarray(fund_rate, float)
        self.refresh()

    def refresh(self):
        """Ricalcola barre 15m, ATR e indici (anche dopo una modifica dei prezzi nei test)."""
        valid = ~np.isnan(self.C)
        self.last_valid = np.maximum.accumulate(np.where(valid, np.arange(self.n), -1))
        nb = self.n // BAR
        O, H, L, C, V = (x[: nb * BAR].reshape(nb, BAR) for x in (self.O, self.H, self.L, self.C, self.V))
        cnt = (~np.isnan(C)).sum(axis=1)
        ok = cnt >= 14                                         # almeno il 95% dei minuti (14 su 15)
        with np.errstate(all="ignore"):
            first = np.argmax(~np.isnan(O), axis=1)
            last = BAR - 1 - np.argmax(~np.isnan(C[:, ::-1]), axis=1)
            r = np.arange(nb)
            self.Ob = np.where(ok, O[r, first], np.nan)
            self.Cb = np.where(ok, C[r, last], np.nan)
            self.Hb = np.where(ok, np.nanmax(np.where(np.isnan(H), -np.inf, H), axis=1), np.nan)
            self.Lb = np.where(ok, np.nanmin(np.where(np.isnan(L), np.inf, L), axis=1), np.nan)
            self.Vb = np.where(ok, np.nansum(V, axis=1), np.nan)
        self.nb = nb
        self.atr15 = atr_wilder(self.Hb, self.Lb, self.Cb, 14)
        self.t15_ms = (self.m0 + BAR * np.arange(nb)) * 60_000

    def giorni(self):
        return np.arange(self.day0, self.day0 + self.n // DAY)


def load_market(sym: str, build_dir: str, nome: str | None = None) -> Market:
    """sym = simbolo Binance dei file (BTCUSDT); nome = etichetta dell'asset nei trade (BTC)."""
    k = np.load(os.path.join(build_dir, f"{sym}_abs_perp.npz"))
    f = np.load(os.path.join(build_dir, f"{sym}_funding.npz"))
    return Market(nome or sym, k["t"], k["o"], k["h"], k["l"], k["c"], k["qv"], f["t"], f["rate"])


def livelli_mercato(m: Market, cfg: dlv.LevelCfg, giorni=None) -> dict[int, np.ndarray]:
    ok = ~np.isnan(m.Cb)
    g = m.giorni() if giorni is None else giorni
    return dlv.livelli_giornalieri(m.t15_ms[ok], m.Lb[ok], m.Hb[ok], m.Vb[ok], g, cfg)


# ----------------------------------------------------------------------------------------------------------- segnali
def _roll_extreme(x: np.ndarray, n: int, fn) -> np.ndarray:
    """out[b] = fn(x[b-n .. b-1]); NaN se manca una barra o non ci sono n barre."""
    out = np.full(len(x), np.nan)
    if len(x) <= n:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, n)          # w[j] = x[j .. j+n-1]
    with np.errstate(all="ignore"):
        v = fn(w, axis=1)
    v[np.isnan(w).any(axis=1)] = np.nan
    out[n:] = v[: len(x) - n]
    return out


def _rifiuti_lato(Hs, Cs, prev_ext, Ls, tol, rif2):
    """Logica SHORT su (eventualmente) prezzi negati. Hs, Cs, prev_ext: barre del giorno (+1 barra dopo, per rif2).
    Ls: livelli (stessa trasformazione). Ritorna lista (barra_decisione_rel, indice_livello, reach, barra_tocco_rel)."""
    nb = len(Hs) - 1                                    # l'ultima serve solo come seconda candela
    if nb <= 0 or not len(Ls):
        return []
    thr = Ls - tol * np.abs(Ls)
    H, C, P = Hs[:nb, None], Cs[:nb, None], prev_ext[:nb, None]
    with np.errstate(invalid="ignore"):
        tocco = (P < thr[None, :]) & (H >= thr[None, :])
        uno = tocco & (C < thr[None, :])
    out = []
    for b, j in zip(*np.nonzero(uno)):
        out.append((int(b), int(j), float(Hs[b]), int(b)))
    if rif2:
        with np.errstate(invalid="ignore"):
            oltre = tocco & (C >= thr[None, :])
            C2 = Cs[1: nb + 1, None]
            due = oltre & (C2 < thr[None, :])
        for b, j in zip(*np.nonzero(due)):
            out.append((int(b) + 1, int(j), float(max(Hs[b], Hs[b + 1])), int(b)))
    return out


def scan(m: Market, levels: dict[int, np.ndarray], sc: SigCfg) -> list[dict]:
    """Candidati: per barra di decisione e lato il livello più lontano toccato (short: il più alto; long: il più basso).
    Se nella stessa barra di decisione ci sono un long e uno short: entrambi scartati (stato «ambiguo»)."""
    rmax = _roll_extreme(m.Cb, sc.avvicinamento, np.max)
    rmin = _roll_extreme(m.Cb, sc.avvicinamento, np.min)
    rif2 = sc.candele_rifiuto >= 2
    per_barra: dict[int, dict] = {}
    for d in sorted(levels):
        Ls = np.asarray(levels[d], float)
        if not len(Ls):
            continue
        j0 = (d - m.day0) * BPD
        if j0 < 0 or j0 >= m.nb:
            continue
        j1 = min(j0 + BPD + 1, m.nb)
        Hs, Ls_b, Cs = m.Hb[j0:j1], m.Lb[j0:j1], m.Cb[j0:j1]
        if j1 - j0 == BPD:                              # ultimo giorno dei dati: nessuna seconda candela
            Hs, Ls_b, Cs = np.r_[Hs, np.nan], np.r_[Ls_b, np.nan], np.r_[Cs, np.nan]
        for side, (HH, CC, PP, LL) in ((-1, (Hs, Cs, rmax[j0:j0 + BPD], Ls)),
                                       (1, (-Ls_b, -Cs, -rmin[j0:j0 + BPD], -Ls))):
            PP = np.r_[PP, np.nan][: len(HH)]
            for bd, jl, reach, bt in _rifiuti_lato(HH, CC, PP, LL, sc.tol, rif2):
                bdec = j0 + bd
                lev = Ls[jl]
                key = (bdec, side)
                cur = per_barra.get(bdec, {}).get(side)
                better = cur is None or (lev > cur["level"] if side < 0 else lev < cur["level"])
                if better:
                    per_barra.setdefault(bdec, {})[side] = dict(b_dec=bdec, b_touch=j0 + bt, side=side, level=float(lev),
                                                                reach=float(reach if side < 0 else -reach), day=int(d))
    out = []
    for bdec in sorted(per_barra):
        s = per_barra[bdec]
        if len(s) == 2:
            for v in s.values():
                out.append(dict(v, ambiguo=True))
        else:
            out.extend(dict(v, ambiguo=False) for v in s.values())
    return out


def geometria(Ls: np.ndarray, L: float, side: int, close: float, atr: float, margine: float) -> dict:
    """Stop oltre il livello successivo nella direzione contraria (+/- margine ATR); target i due livelli successivi nella
    direzione del trade oltre la chiusura di decisione. Valori NaN se mancano."""
    Ls = np.sort(np.asarray(Ls, float))
    if side < 0:
        su = Ls[Ls > L]
        stop = su[0] + margine * atr if len(su) else np.nan
        giu = Ls[Ls < close][::-1]
    else:
        giu_ = Ls[Ls < L]
        stop = giu_[-1] - margine * atr if len(giu_) else np.nan
        giu = Ls[Ls > close]
    t1 = giu[0] if len(giu) > 0 else np.nan
    t2 = giu[1] if len(giu) > 1 else np.nan
    den = side * (close - stop)
    rr1 = side * (t1 - close) / den if den > 0 else np.nan
    rr2 = side * (t2 - close) / den if den > 0 else np.nan
    return dict(stop=float(stop), t1=float(t1), t2=float(t2), rr1=float(rr1), rr2=float(rr2))


# ----------------------------------------------------------------------------------------------------------- simulazione
def simula_gamba(m: Market, i_e: int, raw: float, fill: float, stop: float, tgt: float, side: int, qty: float,
                 Kmin: int, tc: TradeCfg) -> dict:
    """Una gamba (quantità qty) con stop e target fissi e uscita per tempo dopo Kmin minuti. Stesso minuto: prima lo stop;
    apertura oltre lo stop: uscita all'apertura; target come limite ma con commissione taker e slippage (prudente)."""
    i_x = i_e + Kmin
    end_data = i_x >= m.n
    i_x = min(i_x, m.n)
    Lm, Hm, Om = m.L[i_e:i_x], m.H[i_e:i_x], m.O[i_e:i_x]
    with np.errstate(invalid="ignore"):
        hit_s = (Lm <= stop) if side > 0 else (Hm >= stop)
        hit_t = (Hm >= tgt) if side > 0 else (Lm <= tgt)
    j_s = int(np.argmax(hit_s)) if hit_s.any() else None
    j_t = int(np.argmax(hit_t)) if hit_t.any() else None
    if j_s is not None and (j_t is None or j_s <= j_t):
        o = Om[j_s]
        px = stop if np.isnan(o) else (min(o, stop) if side > 0 else max(o, stop))
        reason, i_out = "stop", i_e + j_s + 1
    elif j_t is not None:
        o = Om[j_t]
        px = tgt if np.isnan(o) else (max(o, tgt) if side > 0 else min(o, tgt))
        reason, i_out = "target", i_e + j_t + 1
    else:
        if not end_data and not np.isnan(m.O[i_x]):
            px = m.O[i_x]
        else:
            px = m.C[m.last_valid[i_x - 1]]
        reason, i_out = ("fine_dati" if end_data else "tempo"), i_x
    exit_fill = px * (1 - side * tc.slip)
    gross = side * qty * (exit_fill - fill)
    lordo = side * qty * (px - raw)                      # prima di commissioni, slippage e funding
    fees = tc.fee * qty * (fill + exit_fill)
    t_in, t_end = m.m0 + i_e, m.m0 + i_out
    js = np.searchsorted(m.fund_t, t_in, side="right")
    fund = 0.0
    while js < len(m.fund_t) and m.fund_t[js] < t_end:
        T = int(m.fund_t[js]) - m.m0
        mk = m.O[T] if 0 <= T < m.n and not np.isnan(m.O[T]) else fill
        fund += -side * m.fund_r[js] * qty * mk
        js += 1
    marks = []
    T = (t_in // DAY + 1) * DAY
    while T < t_end:
        j = T - 1 - m.m0
        cl = m.C[m.last_valid[j]] if m.last_valid[j] >= 0 else fill
        marks.append((int((T - 1) // DAY), float(side * qty * (cl - fill))))
        T += DAY
    return dict(reason=reason, i_out=i_out, t_out=int(t_end), exit=exit_fill, gross=gross, lordo=lordo, fees=fees,
                funding=fund, marks=marks)


def simula_trade(m: Market, i_e: int, raw: float, stop: float, targets: list[tuple[float, float]], side: int,
                 tc: TradeCfg, extra: dict | None = None) -> dict | None:
    """Trade con capitale 1: rischio tc.risk allo stop sulla quantità totale; targets = [(quota, prezzo)].
    None se il prezzo eseguito è già oltre lo stop o oltre un target."""
    fill = raw * (1 + side * tc.slip)
    dist = side * (fill - stop)
    if not dist > 0 or any(not side * (t - fill) > 0 for _, t in targets):
        return None
    qty = tc.risk / dist
    capped = qty * fill > tc.lev_cap
    if capped:
        qty = tc.lev_cap / fill
    legs = [simula_gamba(m, i_e, raw, fill, stop, t, side, qty * f, tc.K * BAR, tc) for f, t in targets]
    net = sum(g["gross"] - g["fees"] + g["funding"] for g in legs)
    md: dict[int, float] = {}
    for g in legs:
        for d, v in g["marks"]:
            md[d] = md.get(d, 0.0) + v
    t_in = m.m0 + i_e
    out = dict(asset=m.sym, day=int(t_in // DAY), t_in=int(t_in), t_out=max(g["t_out"] for g in legs), side=side,
               reason="/".join(g["reason"] for g in legs), entry=fill, raw=raw, stop=stop,
               targets=[t for _, t in targets], gross=sum(g["gross"] for g in legs), fees=sum(g["fees"] for g in legs),
               funding=sum(g["funding"] for g in legs), r_eq=net, R=net / tc.risk,
               R_lordo=sum(g["lordo"] for g in legs) / tc.risk, capped=bool(capped), notional=qty * fill,
               marks=sorted(md.items()), dist_pct=dist / fill,
               hit_t1=legs[0]["reason"] == "target")
    if extra:
        out.update(extra)
    return out


def run_variant(m: Market, levels: dict[int, np.ndarray], cands: list[dict], tc: TradeCfg) -> tuple[list[dict], dict]:
    """Tutta la storia dell'asset, una posizione alla volta; i candidati durante un trade aperto si ignorano."""
    out, cnt, free = [], {}, -1
    cool: list[tuple[int, float]] = []
    half = math.log1p(tc.dist_livello) / 2
    lab = lambda k: cnt.__setitem__(k, cnt.get(k, 0) + 1)
    for c in cands:
        if c["side"] not in tc.lati:
            continue
        i_d = (c["b_dec"] + 1) * BAR                    # inizio della barra successiva (minuti dal m0)
        if c["ambiguo"]:
            lab("ambiguo")
            continue
        if i_d < free:
            lab("occupato")
            continue
        lL = math.log(c["level"])
        if any(u > i_d and abs(lL - v) < half for u, v in cool):
            lab("cooldown")
            continue
        side, b = c["side"], c["b_dec"]
        close, atr = float(m.Cb[b]), float(m.atr15[b])
        if not np.isfinite(atr):
            lab("senza_atr")
            continue
        g = geometria(levels[c["day"]], c["level"], side, close, atr, tc.margine_atr)
        if not np.isfinite(g["stop"]):
            lab("senza_stop")
            continue
        if not np.isfinite(g["t1"]) or (tc.uscita == "scalini" or tc.rr_su == "L2") and not np.isfinite(g["t2"]):
            lab("senza_target")
            continue
        if not side * (c["reach"] - g["stop"]) > 0:
            lab("oltre_stop_rifiuto")
            continue
        if tc.rr_su is not None:
            rr = g["rr1"] if tc.rr_su == "L1" else g["rr2"]
            if not rr >= tc.rr_min:
                lab("rr_basso")
                continue
        i_e = i_d + tc.delay
        if i_e >= m.n or np.isnan(m.O[i_e]):
            lab("dati")
            continue
        tg = [(1.0, g["t1"])] if tc.uscita == "L1" else [(0.5, g["t1"]), (0.5, g["t2"])]
        tr = simula_trade(m, i_e, float(m.O[i_e]), g["stop"], tg, side, tc,
                          extra=dict(level=c["level"], b_dec=b, rr1=g["rr1"], rr2=g["rr2"], atr=atr,
                                     atr_pct=atr / close, close_dec=close))
        if tr is None:
            lab("oltre_ingresso")
            continue
        lab("ingresso")
        out.append(tr)
        free = tr["t_out"] - m.m0
        cool.append((i_e + tc.cooldown_h * 60, lL))
    return out, cnt


# ----------------------------------------------------------------------------------------------------------- conto e misure
def replay(trades: list[dict], day_from: int, day_to: int, start: float = 10_000.0):
    """Conto unico; ogni trade rischia l'1% del capitale REALIZZATO all'ingresso. Saldi di fine giornata con i trade aperti
    valutati alla chiusura (lordo). Ritorna (saldi day_from..day_to, lista (trade, $))."""
    tr = sorted(trades, key=lambda x: x["t_in"])
    eq, open_, pnl = start, [], []
    for t in tr:
        for o in sorted([o for o in open_ if o[0] <= t["t_in"]], key=lambda o: o[0]):
            eq += o[1]
            open_.remove(o)
        p = t["r_eq"] * eq
        open_.append((t["t_out"], p))
        pnl.append((t, p, eq))
    nd = day_to - day_from + 1
    real, unreal = np.zeros(nd), np.zeros(nd)
    for t, p, e0 in pnl:
        dx = min(max((t["t_out"] - 1) // DAY, day_from), day_to) - day_from
        real[dx] += p
        for d, f in t["marks"]:
            if day_from <= d <= day_to:
                unreal[d - day_from] += f * e0
    bal = start + np.cumsum(real) + unreal
    return bal, [(t, p) for t, p, _ in pnl]


def max_dd(bal: np.ndarray) -> tuple[float, int, int]:
    peak = np.maximum.accumulate(bal)
    dd = bal / peak - 1
    j = int(np.argmin(dd))
    i = int(np.argmax(bal[: j + 1]))
    return float(dd[j]), i, j


def metrics(trades: list[dict], day_from: int, day_to: int, start: float = 10_000.0) -> dict:
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    bal, pnl = replay(tr, day_from, day_to, start)
    years = (day_to - day_from + 1) / 365.25
    fin = float(bal[-1])
    dd, _, _ = max_dd(np.r_[start, bal])
    cagr = (fin / start) ** (1 / years) - 1 if fin > 0 else -1.0
    wins = [p for _, p in pnl if p > 0]
    loss = [p for _, p in pnl if p <= 0]
    pf = (sum(wins) / -sum(loss)) if loss and sum(loss) < 0 else (math.inf if wins else float("nan"))
    n = len(tr)
    nan = float("nan")
    R = [t["R"] for t in tr]
    return dict(n=n, final=fin, ret=fin / start - 1, cagr=cagr, dd=dd, mar=(cagr / -dd) if dd < 0 else math.inf,
                wr=(len(wins) / n) if n else nan, pf=pf, meanR=float(np.mean(R)) if R else nan,
                lordoR=float(np.mean([t["R_lordo"] for t in tr])) if tr else nan, per_anno=n / years,
                t1=(sum(t["hit_t1"] for t in tr) / n) if n else nan,
                stop=(sum(t["reason"].startswith("stop") for t in tr) / n) if n else nan,
                tempo=(sum("tempo" in t["reason"] or "fine_dati" in t["reason"] for t in tr) / n) if n else nan,
                capped=sum(t["capped"] for t in tr),
                fundR=float(np.mean([t["funding"] / 0.01 for t in tr])) if tr else 0.0,
                costR=float(np.mean([t["fees"] / 0.01 for t in tr])) if tr else 0.0,
                dist=float(np.median([t["dist_pct"] for t in tr])) if tr else nan)


def without_best(trades, day_from, day_to, k=3, start=10_000.0):
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    _, pnl = replay(tr, day_from, day_to, start)
    order = sorted(range(len(pnl)), key=lambda i: -pnl[i][1])
    top = set(order[:k])
    return metrics([p[0] for i, p in enumerate(pnl) if i not in top], day_from, day_to, start)


def year_table(trades, day_from, day_to, start=10_000.0):
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    bal, _ = replay(tr, day_from, day_to, start)
    days = np.arange(day_from, day_to + 1)
    yrs = days.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    out, prev = {}, start
    for y in np.unique(yrs):
        msk = yrs == y
        end = float(bal[msk][-1])
        n = sum(1 for t in tr if int(np.datetime64(int(t["day"]), "D").astype("datetime64[Y]").astype(int)) + 1970 == y)
        out[int(y)] = dict(ret=end / prev - 1, n=n, dd=max_dd(np.r_[prev, bal[msk]])[0])
        prev = end
    return out


def senza_anno_migliore(yt: dict) -> float:
    """Rendimento composto togliendo l'anno con il rendimento più alto."""
    if not yt:
        return float("nan")
    best = max(yt, key=lambda y: yt[y]["ret"])
    return float(np.prod([1 + v["ret"] for y, v in yt.items() if y != best]) - 1)


# ----------------------------------------------------------------------------------------------------------- placebo e Holm
def sposta_livelli(levels: dict[int, np.ndarray], rng: np.random.Generator, blocco: int, zmin=0.2, zmax=0.5,
                   gap_def: float = math.log1p(0.01)) -> dict[int, np.ndarray]:
    """Placebo (a): per blocchi di `blocco` giorni consecutivi z = segno casuale * U(zmin, zmax); ogni livello del giorno d
    si sposta in log-prezzo di z * G_d, con G_d = mediana delle distanze logaritmiche fra livelli adiacenti del giorno
    (gap_def se il giorno ha meno di 2 livelli). Le distanze fra i livelli del giorno restano identiche."""
    out = {}
    zb: dict[int, float] = {}
    for d in sorted(levels):
        Ls = np.asarray(levels[d], float)
        bk = d // blocco
        if bk not in zb:
            zb[bk] = float(rng.choice([-1.0, 1.0]) * rng.uniform(zmin, zmax))
        if not len(Ls):
            out[d] = Ls
            continue
        G = float(np.median(np.diff(np.log(Ls)))) if len(Ls) >= 2 else gap_def
        out[d] = np.exp(np.log(Ls) + zb[bk] * G)
    return out


def entry_candidates(m: Market, day_from: int, day_to: int) -> dict:
    """Barre 15m (decisione alla chiusura) possibili per il placebo (b), ordinate per volatilità ATR15/prezzo."""
    b = np.arange(max(0, (day_from - m.day0) * BPD), min(m.nb - 1, (day_to - m.day0 + 1) * BPD))
    v = m.atr15[b] / m.Cb[b]
    ok = np.isfinite(v)
    b, v = b[ok], v[ok]
    o = np.argsort(v, kind="stable")
    return dict(b=b[o], vol=v[o])


def placebo_ingressi(markets: dict, trades: list[dict], cand: dict, tc: TradeCfg, B=2000, seed=20261214, band=0.01):
    """(b) ingressi casuali con la stessa geometria: per ogni trade reale una barra di decisione estratta fra quelle dello
    stesso asset e campione con volatilità vicina (+/- band dei ranghi); stesso lato; stop e target alle stesse distanze in
    % del prezzo d'apertura grezzo; stessa uscita (L1 o scalini), K, ritardo e costi. Statistica: R netto medio.
    p = (1 + #{placebo >= osservato}) / (B + 1); ripetizioni senza trade contano come >= (prudenza)."""
    rng = np.random.default_rng(seed)
    obs = float(np.mean([t["R"] for t in trades])) if trades else float("nan")
    stats = np.full(B, np.nan)
    if not trades:
        return obs, float("nan"), stats
    plan = []
    for t in trades:
        c = cand[t["asset"]]
        N = len(c["b"])
        h = max(int(band * N), 1)
        lo = int(np.clip(np.searchsorted(c["vol"], t["atr_pct"]) - h, 0, max(N - 2 * h, 0)))
        hi = min(lo + 2 * h, N)
        rel_s = t["stop"] / t["raw"] - 1
        rel_t = [x / t["raw"] - 1 for x in t["targets"]]
        q = [1.0] if len(rel_t) == 1 else [0.5, 0.5]
        plan.append((markets[t["asset"]], c["b"], lo, hi, t["side"], rel_s, list(zip(q, rel_t))))
    for k in range(B):
        Rs = []
        for m, cb, lo, hi, side, rs, rt in plan:
            b = int(cb[rng.integers(lo, hi)])
            i_e = (b + 1) * BAR + tc.delay
            if i_e >= m.n or np.isnan(m.O[i_e]):
                continue
            raw = float(m.O[i_e])
            tr = simula_trade(m, i_e, raw, raw * (1 + rs), [(f, raw * (1 + x)) for f, x in rt], side, tc)
            if tr is not None:
                Rs.append(tr["R"])
        stats[k] = np.mean(Rs) if Rs else np.nan
    p = (1 + int(np.sum(~(stats < obs)))) / (B + 1)
    return obs, p, stats


def p_placebo(obs: float, stats: np.ndarray) -> float:
    """p = (1 + #{placebo >= osservato o non definito}) / (B + 1)."""
    if not np.isfinite(obs):
        return float("nan")
    return (1 + int(np.sum(~(np.asarray(stats) < obs)))) / (len(stats) + 1)


def holm(pvals: dict) -> dict:
    items = sorted(pvals.items(), key=lambda kv: (math.inf if math.isnan(kv[1]) else kv[1]))
    mm = len(items)
    out, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        if math.isnan(p):
            p = 1.0
        run = max(run, min(1.0, (mm - i) * p))
        out[k] = run
    return out


# ----------------------------------------------------------------------------------------------------------- sintetico
def synthetic_market(sym="SYN", days=120, seed=0, start_day=18262, rho=0.0, sticky=1.0, spacing=0.03,
                     vol_day=0.03, funding=0.0001) -> Market:
    """Passeggiata casuale a 1 minuto. Modello con effetto (solo test e controllo di potenza): livelli nascosti ogni
    `spacing` in log-prezzo; entro +/-0,25% da un livello la volatilità è moltiplicata per `sticky` e il volume per 3
    (tempo e volume al prezzo si accumulano lì); un passo che attraversa un livello è riflesso con probabilità `rho`
    (rifiuto). rho = 0 e sticky = 1: nessun effetto."""
    rng = np.random.default_rng(seed)
    n = days * DAY
    sig = vol_day / math.sqrt(DAY)
    g = math.log1p(spacing)
    phase = rng.uniform(0, g)
    p = np.empty(n + 1)
    p[0] = math.log(30000.0)
    z = rng.standard_normal(n)
    u = rng.uniform(size=n)
    near = np.zeros(n, bool)
    x = p[0]
    for i in range(n):
        q = (x - phase) / g
        k = round(q)
        dist = abs(q - k) * g
        s = sig * (sticky if dist < 0.0025 else 1.0)
        near[i] = dist < 0.0025
        y = x + s * z[i]
        if rho > 0:
            a, b_ = math.floor((x - phase) / g), math.floor((y - phase) / g)
            if a != b_ and u[i] < rho:
                lev = phase + g * (max(a, b_))
                y = 2 * lev - y
                if math.floor((y - phase) / g) != a:     # riflessione oltre il livello opposto: resta sul livello
                    y = x
        x = y
        p[i + 1] = x
    c = np.exp(p[1:])
    o = np.exp(p[:-1])
    w = np.abs(rng.standard_normal(n)) * sig * WICK
    h = np.maximum(o, c) * np.exp(w)
    l = np.minimum(o, c) * np.exp(-np.abs(rng.standard_normal(n)) * sig * WICK)
    qv = c * np.exp(rng.normal(2.0, 0.5, n)) * (1 + np.abs(p[1:] - p[:-1]) / sig) * np.where(near, 3.0, 1.0)
    t = start_day * DAY + np.arange(n)
    ft = np.arange(start_day * DAY, start_day * DAY + n, 480)
    mk = Market(sym, t, o, h, l, c, qv, ft, np.full(len(ft), funding))
    mk.hidden = np.exp(phase + g * np.arange(0, int(30 / g)))
    return mk
