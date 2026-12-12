"""Motore dello studio assorbimento (regole in PREREG.md, par. 5-9).

Tempi in minuti interi dall'epoca (UTC). Griglia 1m da m0 (mezzanotte UTC): O[i], H[i], L[i], C[i], D[i] (delta taker
perp in $), SD[i] (delta taker spot in $) della candela aperta a m0+i; NaN = minuto mancante.
Una decisione all'indice i (istante m0+i, multiplo della griglia) usa solo candele con indice < i (già chiuse).

Il lato short (assorbimento di acquisti su un massimo) usa le stesse funzioni in coordinate riflesse:
massimi e minimi scambiati e cambiati di segno, rendimento e delta cambiati di segno.

Le funzioni di conto (replay, max_dd, metrics, without_best, year_table, holm) sono riprese da
research/failed_breakout/fb_engine.py (lezione 145), senza modifiche di sostanza.
"""
from __future__ import annotations

import math
import os
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

DAY = 1440
HOUR = 60


# ----------------------------------------------------------------------------- configurazioni (chiavi delle cache)
@dataclass(frozen=True)
class SigCfg:
    """TUTTI i parametri che determinano gli eventi. La cache degli eventi ha in chiave (asset, SigCfg intero)."""
    side: int = 1              # +1 long (vendite assorbite su un minimo), -1 short (acquisti assorbiti su un massimo)
    W: int = 60                # minuti della finestra di assorbimento
    grid: int = 15             # minuti fra due valutazioni
    k: float = 3.0             # soglia del delta in z-score
    sweep_h: int = 24          # ore del minimo da spazzare
    measure: str = "reg"       # "reg" (regressione delta -> rendimento) | "clv" (chiusura nella metà alta del range)
    frac: float = 0.5          # reg: assorbito se r >= frac * r_atteso (r_atteso < 0)
    clv_min: float = 0.5       # clv: assorbito se (C - L) / (H - L) >= clv_min
    look_days: int = 30        # giorni della storia per z-score e regressione
    min_hist: float = 0.8      # quota minima di finestre valide nella storia
    min_sweep: float = 0.95    # quota minima di minuti validi nelle sweep_h ore
    absorbed: bool = True      # False = controllo "sweep senza assorbimento" (complemento)


@dataclass(frozen=True)
class TradeCfg:
    entry: str = "A"           # "A" stop-entry alla rottura del massimo della finestra | "B" subito
    M_h: int = 4               # ore di validità dell'ordine A
    spot: str | None = None    # None | "pos" (delta spot a favore nei S minuti dopo) | "neg" (complemento)
    S: int = 15                # minuti della conferma spot
    wait: int = 0              # minuti d'attesa senza condizione (solo per i controlli di tempo)
    buf_atr: float = 0.1       # stop = estremo della finestra -/+ buf_atr * ATR14 1h
    min_dist_atr: float = 0.5  # distanza minima ingresso-stop in ATR, altrimenti nessun trade
    target_R: float = 2.0
    T_h: int = 24              # uscita per tempo, ore dall'ingresso
    delay: int = 1             # minuti fra la decisione e l'ordine
    slip: float = 0.0002
    fee: float = 0.0005
    risk: float = 0.01
    lev_cap: float = 3.0


# ----------------------------------------------------------------------------- dati
def bars_from_minutes(O, H, L, C, bar=HOUR, min_frac=0.95):
    nb = len(O) // bar
    o, h, l, c = (x[: nb * bar].reshape(nb, bar) for x in (O, H, L, C))
    v = ~np.isnan(c)
    frac = v.mean(axis=1)
    has = v.any(axis=1)
    first = np.argmax(v, axis=1)
    last = bar - 1 - np.argmax(v[:, ::-1], axis=1)
    r = np.arange(nb)
    Ob, Cb = o[r, first].copy(), c[r, last].copy()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        Hb, Lb = np.nanmax(h, axis=1), np.nanmin(l, axis=1)
    valid = has & (frac >= min_frac)
    for x in (Ob, Hb, Lb, Cb):
        x[~valid] = np.nan
    return Ob, Hb, Lb, Cb, valid


def atr_wilder(H, L, C, n=14):
    """ATR di Wilder; una barra non valida azzera il conteggio (servono n barre valide di fila per ripartire)."""
    nb = len(H)
    prevC = np.r_[np.nan, C[:-1]]
    with np.errstate(invalid="ignore"):
        tr = np.fmax(H - L, np.fmax(np.abs(H - prevC), np.abs(L - prevC)))
    tr[np.isnan(H) | np.isnan(L)] = np.nan
    out = np.full(nb, np.nan)
    cnt, val, buf = 0, np.nan, []
    for i in range(nb):
        x = tr[i]
        if np.isnan(x):
            cnt, val, buf = 0, np.nan, []
            continue
        cnt += 1
        if cnt < n:
            buf.append(x)
        elif cnt == n:
            buf.append(x)
            val = float(np.mean(buf))
            out[i] = val
        else:
            val = (val * (n - 1) + x) / n
            out[i] = val
    return out


class Market:
    def __init__(self, sym, t, o, h, l, c, delta, fund_t, fund_rate, spot_t=None, spot_delta=None):
        self.sym = sym
        t = np.asarray(t, np.int64)
        self.m0 = int(t[0] // DAY * DAY)
        n = int((t[-1] // DAY + 1) * DAY - self.m0)
        self.n = n
        self.day0 = self.m0 // DAY
        self.O, self.H, self.L, self.C, self.D, self.SD = (np.full(n, np.nan) for _ in range(6))
        i = t - self.m0
        self.O[i], self.H[i], self.L[i], self.C[i], self.D[i] = o, h, l, c, delta
        if spot_t is not None:
            st = np.asarray(spot_t, np.int64) - self.m0
            ok = (st >= 0) & (st < n)
            self.SD[st[ok]] = np.asarray(spot_delta, float)[ok]
        self.fund_t = np.asarray(fund_t, np.int64)
        self.fund_r = np.asarray(fund_rate, float)
        self.refresh()

    def refresh(self):
        """Ricalcola le grandezze derivate (dopo una modifica dei prezzi: solo nei test)."""
        valid = ~np.isnan(self.C)
        self.last_valid = np.maximum.accumulate(np.where(valid, np.arange(self.n), -1))
        _, Hb, Lb, Cb, _ = bars_from_minutes(self.O, self.H, self.L, self.C, HOUR)
        self.atr1h = atr_wilder(Hb, Lb, Cb, 14)
        self._ev = {}                              # cache degli eventi: chiave = SigCfg intero

    def atr_at(self, i: int) -> float:
        """ATR14 1h dell'ultima candela oraria UTC interamente chiusa prima dell'indice i."""
        hb = i // HOUR - 1
        return float(self.atr1h[hb]) if 0 <= hb < len(self.atr1h) else float("nan")


def load_market(sym: str, build_dir: str) -> Market:
    k = np.load(os.path.join(build_dir, f"{sym}_abs_perp.npz"))
    s = np.load(os.path.join(build_dir, f"{sym}_abs_spot.npz"))
    f = np.load(os.path.join(build_dir, f"{sym}_funding.npz"))
    return Market(sym, k["t"], k["o"], k["h"], k["l"], k["c"], 2.0 * k["tbq"] - k["qv"], f["t"], f["rate"],
                  s["t"], 2.0 * s["tbq"] - s["qv"])


# ----------------------------------------------------------------------------- evento di assorbimento
def _roll_min(x, w, minp):
    return pd.Series(x).rolling(w, min_periods=minp).min().to_numpy()


def scan(m: Market, cfg: SigCfg) -> dict:
    """Tutti i punti della griglia con delta estremo e sweep (assorbiti e non). Coordinate riflesse per lo short.
    Ritorna array: i (indice del minuto di decisione), z, r, rhat, b, clv, absorbed (1 sì, 0 no, -1 misura non
    definita), level (prezzo vero da rompere per l'ingresso A), ext (estremo vero della finestra: base dello stop), atr.
    Ogni grandezza all'indice i dipende solo da minuti < i."""
    s, W, g = cfg.side, cfg.W, cfg.grid
    if W % g or DAY % g:
        raise ValueError("W e il giorno devono essere multipli della griglia")
    n = m.n
    lo, hi = (m.L, m.H) if s > 0 else (-m.H, -m.L)
    d = s * m.D / 1e6                                   # milioni di $, nel verso riflesso
    lnO, lnC = np.log(m.O), np.log(m.C)
    idx = np.arange(0, n + 1, g)                        # istanti di decisione (anche n: finestra che chiude i dati)
    # somme e validità della finestra [i-W, i)
    bad = np.isnan(d) | np.isnan(m.C) | np.isnan(m.O)
    cs = np.r_[0.0, np.cumsum(np.where(np.isnan(d), 0.0, d))]
    cb = np.r_[0, np.cumsum(bad)]
    a = idx - W
    okw = a >= 0
    a0 = np.where(okw, a, 0)
    Dw = cs[idx] - cs[a0]
    okw &= (cb[idx] - cb[a0]) == 0
    last = np.clip(idx - 1, 0, n - 1)
    with np.errstate(invalid="ignore"):
        r = s * (lnC[last] - lnO[a0])
    mnW = _roll_min(lo, W, W)                           # mnW[j] = min di lo su [j-W+1, j]
    mxW = -_roll_min(-hi, W, W)
    NS = cfg.sweep_h * HOUR
    mnP = _roll_min(lo, NS, int(math.ceil(cfg.min_sweep * NS)))
    loW, hiW = mnW[last], mxW[last]
    jp = idx - W - 1
    loP = np.where(jp >= 0, mnP[np.clip(jp, 0, n - 1)], np.nan)
    Dw = np.where(okw, Dw, np.nan)
    r = np.where(okw, r, np.nan)
    # storia: finestre che finiscono in (i - W - look_days, i - W], sulla stessa griglia
    q, P = W // g, cfg.look_days * DAY // g
    v = ~np.isnan(Dw) & ~np.isnan(r)
    x, y = np.where(v, Dw, 0.0), np.where(v, r, 0.0)

    def csum(z):
        return np.r_[0.0, np.cumsum(z)]

    Sx, Sy, Sxx, Sxy, Sn = csum(x), csum(y), csum(x * x), csum(x * y), csum(v.astype(float))
    G = np.arange(len(idx))
    e = G - q + 1                                       # fine (esclusa) della storia
    b0 = e - P
    okh = b0 >= 0
    e_, b_ = np.clip(e, 0, len(idx)), np.clip(b0, 0, len(idx))
    cnt = Sn[e_] - Sn[b_]
    okh &= cnt >= cfg.min_hist * P
    with np.errstate(invalid="ignore", divide="ignore"):
        mx = (Sx[e_] - Sx[b_]) / cnt
        my = (Sy[e_] - Sy[b_]) / cnt
        vx = (Sxx[e_] - Sxx[b_]) / cnt - mx * mx
        cxy = (Sxy[e_] - Sxy[b_]) / cnt - mx * my
        sd = np.sqrt(np.where(vx > 0, vx, np.nan) * cnt / (cnt - 1))
        z = (Dw - mx) / sd
        bb = cxy / vx
        rhat = my + bb * (Dw - mx)
        clv = (s * m.C[last] - loW) / (hiW - loW)
    hb = idx // HOUR - 1                                # ultima candela oraria chiusa prima di i (come atr_at)
    atr = np.where((hb >= 0) & (hb < len(m.atr1h)), m.atr1h[np.clip(hb, 0, len(m.atr1h) - 1)], np.nan)
    with np.errstate(invalid="ignore"):
        base = okw & okh & ~np.isnan(z) & (z <= -cfg.k)
        n_delta = int(base.sum())
        ev = base & ~np.isnan(loP) & (loW < loP) & ~np.isnan(atr)
        if cfg.measure == "reg":
            defined = (bb > 0) & (rhat < 0)
            ab = r >= cfg.frac * rhat
        elif cfg.measure == "clv":
            defined = (hiW - loW) > 0
            ab = clv >= cfg.clv_min
        else:
            raise ValueError(cfg.measure)
    k = np.nonzero(ev)[0]
    absorbed = np.where(defined[k], ab[k].astype(int), -1)
    return dict(i=idx[k].astype(np.int64), z=z[k], r=r[k], rhat=rhat[k], b=bb[k], clv=clv[k], absorbed=absorbed,
                level=(hiW[k] if s > 0 else -hiW[k]), ext=(loW[k] if s > 0 else -loW[k]), atr=atr[k],
                n_delta=n_delta, side=s)


def events(m: Market, cfg: SigCfg) -> list[dict]:
    """Eventi della variante (assorbiti, oppure il complemento se cfg.absorbed è False), in ordine di tempo."""
    key = cfg                                           # dataclass congelata: tutti i parametri sono in chiave
    if key not in m._ev:
        sc = scan(m, cfg)
        want = 1 if cfg.absorbed else 0
        m._ev[key] = [dict(i=int(sc["i"][j]), side=cfg.side, level=float(sc["level"][j]), ext=float(sc["ext"][j]),
                           atr=float(sc["atr"][j]), z=float(sc["z"][j]), r=float(sc["r"][j]),
                           rhat=float(sc["rhat"][j]), clv=float(sc["clv"][j]))
                      for j in range(len(sc["i"])) if sc["absorbed"][j] == want]
    return m._ev[key]


def episodes(evs: list[dict], gap: int) -> list[dict]:
    """Primo evento di ogni grappolo: un evento è nuovo se dista almeno gap minuti dal precedente."""
    out, prev = [], None
    for e in evs:
        if prev is None or e["i"] - prev >= gap:
            out.append(e)
        prev = e["i"]
    return out


# ----------------------------------------------------------------------------- ingresso
def attempt_entry(m: Market, ev: dict, tc: TradeCfg) -> dict:
    """Dalla decisione all'eventuale ingresso. Non legge nulla dopo il minuto d'ingresso.
    stato: "ingresso" | "annullato" (stop toccato prima dell'ingresso) | "scaduto" | "spot_no" | "spot_mancante"
    | "stretto" | "oltre_stop" | "dati". libero = indice dal quale l'asset accetta un nuovo evento."""
    s, i0 = ev["side"], ev["i"]
    atr = ev["atr"]
    stop = ev["ext"] - s * tc.buf_atr * atr
    wait = tc.wait + (tc.S if tc.spot else 0)
    i_ord = i0 + wait + tc.delay
    base = dict(stato="", stop=stop, libero=i0, i_ord=i_ord)
    if i_ord >= m.n:
        return {**base, "stato": "dati"}
    if tc.spot:
        sd = m.SD[i0:i0 + tc.S]
        if len(sd) < tc.S or np.isnan(sd).any():
            return {**base, "stato": "spot_mancante"}
        favore = s * float(sd.sum()) > 0
        if favore != (tc.spot == "pos"):
            return {**base, "stato": "spot_no"}

    def stop_hit(a, b):
        seg = m.L[a:b] if s > 0 else m.H[a:b]
        with np.errstate(invalid="ignore"):
            h = (seg <= stop) if s > 0 else (seg >= stop)
        return int(np.argmax(h)) if h.any() else None

    j = stop_hit(i0, i_ord)                             # fra la decisione e l'ordine
    if j is not None:
        return {**base, "stato": "annullato", "libero": i_ord}
    if tc.entry == "B":
        if np.isnan(m.O[i_ord]):
            return {**base, "stato": "dati"}
        i_e, raw, full_bar = i_ord, float(m.O[i_ord]), True
    elif tc.entry == "A":
        end = min(i0 + wait + tc.M_h * HOUR, m.n)
        lev = ev["level"]
        seg = m.H[i_ord:end] if s > 0 else m.L[i_ord:end]
        with np.errstate(invalid="ignore"):
            trig = (seg >= lev) if s > 0 else (seg <= lev)
        jt = int(np.argmax(trig)) if trig.any() else None
        jc = stop_hit(i_ord, end)
        if jc is not None and (jt is None or jc < jt):
            return {**base, "stato": "annullato", "libero": i_ord + jc + 1}
        if jt is None:
            return {**base, "stato": "scaduto", "libero": end}
        i_e = i_ord + jt
        o = m.O[i_e]
        if np.isnan(o):
            raw, full_bar = lev, False
        else:
            gap = (o >= lev) if s > 0 else (o <= lev)   # apre già oltre il livello: eseguito all'apertura
            raw, full_bar = (float(o), True) if gap else (lev, False)
    else:
        raise ValueError(tc.entry)
    fill = raw * (1 + s * tc.slip)
    dist = s * (fill - stop)
    out = {**base, "i_e": i_e, "raw": raw, "fill": fill, "full_bar": full_bar, "libero": i0}
    if dist <= 0:
        return {**out, "stato": "oltre_stop"}
    if dist < tc.min_dist_atr * atr:
        return {**out, "stato": "stretto"}
    return {**out, "stato": "ingresso"}


# ----------------------------------------------------------------------------- simulazione 1m
def simulate(m: Market, i_e: int, fill: float, stop: float, side: int, tc: TradeCfg, full_bar: bool = True,
             extra: dict | None = None) -> dict:
    """Un trade con capitale 1 (tutto è lineare nella quantità). Stop fisso, target target_R, uscita dopo T_h ore.
    full_bar False (ingresso A a metà candela): nel minuto d'ingresso vale solo lo stop (caso peggiore)."""
    dist = side * (fill - stop)
    qty = tc.risk / dist
    capped = qty * fill > tc.lev_cap
    if capped:
        qty = tc.lev_cap / fill
    tgt = fill + side * tc.target_R * dist
    i_x = i_e + tc.T_h * HOUR
    end_data = i_x >= m.n
    i_x = min(i_x, m.n)
    L, H, O = m.L[i_e:i_x], m.H[i_e:i_x], m.O[i_e:i_x]
    with np.errstate(invalid="ignore"):
        hit_s = (L <= stop) if side > 0 else (H >= stop)
        hit_t = (H >= tgt) if side > 0 else (L <= tgt)
    if not full_bar and len(hit_t):
        hit_t = hit_t.copy()
        hit_t[0] = False
    j_s = int(np.argmax(hit_s)) if hit_s.any() else None
    j_t = int(np.argmax(hit_t)) if hit_t.any() else None
    if j_s is not None and (j_t is None or j_s <= j_t):          # stesso minuto: prima lo stop
        o = O[j_s]
        if np.isnan(o) or (j_s == 0 and not full_bar):
            px = stop
        else:
            px = min(o, stop) if side > 0 else max(o, stop)      # apre oltre lo stop: si esce all'apertura
        reason, i_out = "stop", i_e + j_s + 1
    elif j_t is not None:
        o = O[j_t]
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
    fees = tc.fee * qty * (fill + exit_fill)
    t_in, t_end = m.m0 + i_e, m.m0 + i_out
    js = np.searchsorted(m.fund_t, t_in, side="right")
    fund = 0.0
    while js < len(m.fund_t) and m.fund_t[js] < t_end:
        T = int(m.fund_t[js]) - m.m0
        mk = m.O[T] if 0 <= T < m.n and not np.isnan(m.O[T]) else fill
        fund += -side * m.fund_r[js] * qty * mk
        js += 1
    net = gross - fees + fund
    marks = []                                        # valutazione a fine giornata dei giorni in cui resta aperto
    T = (t_in // DAY + 1) * DAY
    while T < t_end:
        j = T - 1 - m.m0
        cl = m.C[m.last_valid[j]] if m.last_valid[j] >= 0 else fill
        marks.append((int((T - 1) // DAY), float(side * qty * (cl - fill))))
        T += DAY
    out = dict(asset=m.sym, day=int(t_in // DAY), t_in=int(t_in), t_out=int(t_end), side=side, reason=reason,
               entry=fill, stop=stop, target=tgt, exit=exit_fill, gross=gross, fees=fees, funding=fund,
               r_eq=net, R=net / tc.risk, capped=bool(capped), notional=qty * fill, marks=marks, dist_pct=dist / fill)
    if extra:
        out.update(extra)
    return out


def run_variant(m: Market, sc: SigCfg, tc: TradeCfg) -> tuple[list[dict], dict]:
    """Tutta la storia dell'asset: una posizione (o un ordine in attesa) alla volta; gli eventi che arrivano
    nel frattempo si ignorano. Ritorna (trade, conteggi degli esiti)."""
    out, counts, free = [], {}, -1
    for ev in events(m, sc):
        if ev["i"] < free:
            counts["occupato"] = counts.get("occupato", 0) + 1
            continue
        a = attempt_entry(m, ev, tc)
        counts[a["stato"]] = counts.get(a["stato"], 0) + 1
        if a["stato"] != "ingresso":
            free = max(free, a["libero"])
            continue
        atr = ev["atr"]
        r = simulate(m, a["i_e"], a["fill"], a["stop"], ev["side"], tc, a["full_bar"],
                     extra=dict(t_ev=int(m.m0 + ev["i"]), z=ev["z"], r_win=ev["r"], r_att=ev["rhat"],
                                level=ev["level"], atr=atr, atr_pct=float(atr / a["raw"]),
                                d_atr=float(ev["side"] * (a["raw"] - a["stop"]) / atr)))
        out.append(r)
        free = r["t_out"] - m.m0
    return out, counts


# ----------------------------------------------------------------------------- conto e misure (da fb_engine.py)
def replay(trades: list[dict], day_from: int, day_to: int, start: float = 10_000.0):
    """Conto unico; ogni trade rischia l'1% del capitale REALIZZATO all'ingresso. Saldi di fine giornata con i trade
    aperti valutati al prezzo (lordo). Ritorna (saldi day_from..day_to, lista (trade, $))."""
    tr = sorted(trades, key=lambda x: x["t_in"])
    eq = start
    open_ = []
    pnl = []
    for t in tr:
        for o in sorted([o for o in open_ if o[0] <= t["t_in"]], key=lambda o: o[0]):
            eq += o[1]
            open_.remove(o)
        p = t["r_eq"] * eq
        open_.append((t["t_out"], p))
        pnl.append((t, p, eq))
    nd = day_to - day_from + 1
    real = np.zeros(nd)
    unreal = np.zeros(nd)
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
    dd, i_pk, i_tr = max_dd(np.r_[start, bal])
    cagr = (fin / start) ** (1 / years) - 1 if fin > 0 else -1.0
    wins = [p for _, p in pnl if p > 0]
    loss = [p for _, p in pnl if p <= 0]
    pf = (sum(wins) / -sum(loss)) if loss and sum(loss) < 0 else (math.inf if wins else float("nan"))
    R = [t["R"] for t in tr]
    n = len(tr)
    nan = float("nan")
    return dict(n=n, final=fin, ret=fin / start - 1, cagr=cagr, dd=dd,
                mar=(cagr / -dd) if dd < 0 else math.inf, wr=(len(wins) / n) if n else nan,
                pf=pf, meanR=float(np.mean(R)) if R else nan, per_anno=n / years,
                target=(sum(t["reason"] == "target" for t in tr) / n) if n else nan,
                stop=(sum(t["reason"] == "stop" for t in tr) / n) if n else nan,
                tempo=(sum(t["reason"] in ("tempo", "fine_dati") for t in tr) / n) if n else nan,
                dd_from=day_from + max(i_pk - 1, 0), dd_to=day_from + max(i_tr - 1, 0),
                capped=sum(t["capped"] for t in tr),
                fundR=float(np.mean([t["funding"] / 0.01 for t in tr])) if tr else 0.0,
                costR=float(np.mean([t["fees"] / 0.01 for t in tr])) if tr else 0.0,
                dist=float(np.median([t["dist_pct"] for t in tr])) if tr else nan)


def without_best(trades, day_from, day_to, k=3, start=10_000.0):
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    _, pnl = replay(tr, day_from, day_to, start)
    order = sorted(range(len(pnl)), key=lambda i: -pnl[i][1])
    trs = [p[0] for p in pnl]
    top = set(order[:k])
    keep = [t for i, t in enumerate(trs) if i not in top]
    return metrics(keep, day_from, day_to, start), [trs[i] for i in order[:k]]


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


# ----------------------------------------------------------------------------- placebo e Holm
def entry_candidates(m: Market, day_from: int, day_to: int, grid: int, delay: int) -> dict:
    """Istanti di decisione possibili per gli ingressi casuali: sulla griglia, con ATR e apertura validi, nel
    campione. Ordinati per volatilità (ATR14 1h / prezzo) per l'estrazione a pari volatilità."""
    i = np.arange(max(0, (day_from - m.day0) * DAY), min(m.n - delay - 1, (day_to - m.day0 + 1) * DAY), grid)
    i = i[i >= HOUR]
    atr = m.atr1h[i // HOUR - 1]
    px = m.O[i + delay]
    ok = ~np.isnan(atr) & ~np.isnan(px)
    i, v = i[ok], (atr / px)[ok]
    o = np.argsort(v, kind="stable")
    return dict(i=i[o], vol=v[o])


def placebo_random_entries(markets: dict, trades: list[dict], cand: dict, tc: TradeCfg, B=2000, seed=20261212,
                           match=True, band=0.01):
    """(a) ingressi casuali: per ogni trade reale un ingresso a mercato in un istante estratto a caso dello stesso
    asset e campione, stesso lato, stessa distanza dello stop in ATR, stesso target, stessa uscita per tempo, stessi
    costi. match=True: l'istante è estratto fra i candidati con volatilità (ATR/prezzo) più vicina a quella del trade
    (fascia di +/- band dei ranghi), così la distanza dello stop in % e quindi il costo in R sono confrontabili;
    match=False: fra tutti i candidati. Statistica: R netto medio. p = (1 + #{placebo >= osservato}) / (B + 1)."""
    rng = np.random.default_rng(seed)
    obs = float(np.mean([t["R"] for t in trades])) if trades else float("nan")
    stats = np.full(B, np.nan)
    if not trades:
        return obs, float("nan"), stats
    plan = []
    for t in trades:
        c = cand[t["asset"]]
        N = len(c["i"])
        if match:
            h = max(int(band * N), 1)
            lo = int(np.clip(np.searchsorted(c["vol"], t["atr_pct"]) - h, 0, max(N - 2 * h, 0)))
            hi = min(lo + 2 * h, N)
        else:
            lo, hi = 0, N
        plan.append((markets[t["asset"]], c["i"], lo, hi, t["side"], t["d_atr"]))
    for b in range(B):
        Rs = []
        for m, ci, lo, hi, side, da in plan:
            i0 = int(ci[rng.integers(lo, hi)])
            i_e = i0 + tc.delay
            raw = m.O[i_e]
            stop = raw - side * da * m.atr_at(i0)
            fill = raw * (1 + side * tc.slip)
            if side * (fill - stop) <= 0:
                continue
            Rs.append(simulate(m, i_e, fill, stop, side, tc, True)["R"])
        stats[b] = np.mean(Rs) if Rs else np.nan
    p = (1 + int(np.nansum(stats >= obs))) / (B + 1)
    return obs, p, stats


def placebo_labels(tr_a: list[dict], tr_b: list[dict], B=2000, seed=20261213):
    """(b)/(c) la condizione aggiunge? Differenza di R netto medio fra i trade con la condizione (a) e quelli del
    complemento (b); le etichette si permutano fra i due gruppi. p a una coda (a migliore di b)."""
    ra, rb = np.array([t["R"] for t in tr_a]), np.array([t["R"] for t in tr_b])
    if len(ra) == 0 or len(rb) == 0:
        return float("nan"), float("nan"), np.array([])
    obs = float(ra.mean() - rb.mean())
    allr = np.r_[ra, rb]
    rng = np.random.default_rng(seed)
    na = len(ra)
    stats = np.empty(B)
    for i in range(B):
        p = rng.permutation(allr)
        stats[i] = p[:na].mean() - p[na:].mean()
    return obs, (1 + int((stats >= obs).sum())) / (B + 1), stats


def holm(pvals: dict) -> dict:
    items = sorted(pvals.items(), key=lambda kv: (math.inf if math.isnan(kv[1]) else kv[1]))
    mm = len(items)
    out, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        if math.isnan(p):                              # nessun trade: resta nella famiglia, p = 1
            p = 1.0
        run = max(run, min(1.0, (mm - i) * p))
        out[k] = run
    return out


# ----------------------------------------------------------------------------- dati sintetici (solo test e tempi)
def synthetic_market(sym="SYN", days=200, seed=0, start_day=18262, n_abs=0, n_prop=0, effect=0.0, side=1,
                     spot_follow=0.5, vol=0.0007, rho=0.5) -> Market:
    """Passeggiata casuale 1m con delta taker correlato al rendimento (rho). Episodi piantati (lato side):
      - n_abs "assorbimenti": 60 minuti di delta molto negativo su un nuovo minimo a 24 h, con il prezzo che scende
        poco; nelle 6 ore dopo la finestra una deriva a favore pari a effect (rendimento log);
        con probabilità spot_follow il delta spot dei 15 minuti dopo è positivo, altrimenti negativo;
      - n_prop "sweep proporzionali": stesso delta, discesa del 3%, nessuna deriva.
    Gli episodi sono piantati in avanti senza usare il rilevatore (quindi senza look-ahead del rilevatore)."""
    rng = np.random.default_rng(seed)
    n = days * DAY
    z = rng.standard_t(4, n) / math.sqrt(2.0)
    volu = 2e6 * np.exp(rng.normal(0, 0.5, n))
    delta = 0.25 * volu * z
    eps = rng.normal(0, 1, n)
    r = vol * (rho * z + math.sqrt(1 - rho * rho) * eps)
    sz = 0.6 * z + 0.8 * rng.normal(0, 1, n)
    svol = 1e6 * np.exp(rng.normal(0, 0.5, n))
    sdelta = 0.25 * svol * sz
    kinds = ["abs"] * n_abs + ["prop"] * n_prop
    rng.shuffle(kinds)
    planted = []
    if kinds:
        step = max((n - 40 * DAY) // len(kinds), 2 * DAY)
        cur = 35 * DAY
        for num, kind in enumerate(kinds):
            cur = max(cur, 35 * DAY + num * step)       # episodi distribuiti su tutto il periodo
            a = max(cur - DAY, 0)
            b = min(cur + step, n - 2 * DAY)
            if b - cur < 2 * HOUR:
                break
            lp = np.cumsum(r[a:b])                      # log-prezzo locale (il livello assoluto non conta)
            mn = pd.Series(lp).rolling(DAY, min_periods=DAY).min().to_numpy()
            cand = np.nonzero((np.arange(a, b) >= cur) & ((np.arange(a, b) + 1) % 15 == 0)
                              & (lp - mn < 0.004))[0]
            if len(cand) == 0:
                cur = b
                continue
            j = int(cand[0])
            s0 = a + j + 1                              # primo minuto della finestra piantata (multiplo di 15)
            gap = float(lp[j] - mn[j])
            sgn = -1.0 * side                           # long: vendite
            delta[s0:s0 + 60] = sgn * 0.25 * volu[s0:s0 + 60] * 3.5
            noise = rng.normal(0, vol * 0.2, 60)
            if kind == "abs":
                path = np.r_[np.full(20, -(gap + 0.003) / 20), np.full(40, 0.002 / 40)]
                r[s0:s0 + 60] = side * path + noise
                r[s0 + 60:s0 + 420] += side * effect / 360
                up = rng.random() < spot_follow
                sdelta[s0 + 60:s0 + 75] = (1 if up else -1) * side * 0.25 * svol[s0 + 60:s0 + 75] * 1.5
            else:
                path = np.full(60, -(gap + 0.03) / 60)
                r[s0:s0 + 60] = side * path + noise
            planted.append((kind, s0 + 60))
            cur = s0 + 3 * DAY
    qv = np.maximum(volu, np.abs(delta) / 0.9)
    c = 30000 * np.exp(np.cumsum(r))
    o = np.concatenate([[30000.0], c[:-1]])
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol * 0.3, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol * 0.3, n)))
    t = start_day * DAY + np.arange(n)
    ft = start_day * DAY + np.arange(0, n, 480)
    fr = rng.normal(0.00005, 0.0001, len(ft))
    mk = Market(sym, t, o, h, l, c, delta, ft, fr, t, sdelta)
    mk.planted = planted
    mk.qv = qv
    return mk
