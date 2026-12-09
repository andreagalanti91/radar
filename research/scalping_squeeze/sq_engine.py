"""Motore dello studio scalping_squeeze (regole in PREREG.md, par. 5-10).

Tempi in minuti interi dall'epoca (UTC). Candela 1m con apertura a minuto i: O[i], H[i], L[i], C[i].
Decisione all'istante t: si conosce C[t-1] (candela chiusa), l'OI con ora <= t-5 e il funding con ora <= t-1.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, replace

import numpy as np

DAY = 1440


# ----------------------------------------------------------------------------- dati
class Asset:
    def __init__(self, sym, t, o, h, l, c, fund_t, fund_rate, oi_t=None, oi=None):
        self.sym = sym
        t = np.asarray(t, np.int64)
        self.m0 = int(t[0] // DAY * DAY)
        n = int((t[-1] // DAY + 1) * DAY - self.m0)
        self.O, self.H, self.L, self.C = (np.full(n, np.nan) for _ in range(4))
        i = t - self.m0
        self.O[i], self.H[i], self.L[i], self.C[i] = o, h, l, c
        self.day0 = self.m0 // DAY
        self.ndays = n // DAY
        # ultima chiusura valida e sua età (per P(t) con tolleranza di 5 minuti)
        valid = ~np.isnan(self.C)
        idx = np.where(valid, np.arange(n), -1)
        self.last_valid = np.maximum.accumulate(idx)
        self.fund_t = np.asarray(fund_t, np.int64)
        self.fund_r = np.asarray(fund_rate, float)
        self.oi_t = np.asarray(oi_t if oi_t is not None else [], np.int64)
        self.oi = np.asarray(oi if oi is not None else [], float)
        self._daily_prep()

    def _daily_prep(self):
        v = ~np.isnan(self.C)
        self.day_frac = v.reshape(self.ndays, DAY).mean(axis=1)
        # chiusura oraria = chiusura della candela :59 (ultima valida entro l'ora)
        nh = self.ndays * 24
        hc = np.full(nh, np.nan)
        ends = np.arange(nh) * 60 + 59
        lv = self.last_valid[ends]
        ok = (lv >= 0) & (ends - lv < 60)
        hc[ok] = self.C[lv[ok]]
        hr = np.diff(np.log(hc), prepend=np.nan)          # rendimento dell'ora h (fra h-1 e h)
        self.sig1h = np.full(self.ndays, np.nan)
        for d in range(30, self.ndays):
            w = hr[(d - 30) * 24:d * 24]                   # solo ore precedenti al giorno d
            w = w[~np.isnan(w)]
            if len(w) >= 600:
                self.sig1h[d] = w.std(ddof=1)
        self.day_ok = (self.day_frac >= 0.95) & ~np.isnan(self.sig1h)

    # indice di giorno locale <-> minuto assoluto
    def dstart(self, d):
        return self.m0 + d * DAY

    def price_at(self, T):
        """P(t) = chiusura della candela aperta a t-1 (o l'ultima valida entro 5 minuti)."""
        T = np.asarray(T, np.int64)
        i = T - 1 - self.m0
        out = np.full(i.shape, np.nan)
        inside = (i >= 0) & (i < len(self.C))
        lv = np.full(i.shape, -1)
        lv[inside] = self.last_valid[i[inside]]
        ok = inside & (lv >= 0) & (i - lv <= 4)
        out[ok] = self.C[lv[ok]]
        return out

    def oi_at(self, X, max_age=15):
        X = np.asarray(X, np.int64)
        out = np.full(X.shape, np.nan)
        if len(self.oi_t) == 0:
            return out
        j = np.searchsorted(self.oi_t, X, side="right") - 1
        ok = j >= 0
        jj = np.where(ok, j, 0)
        ok &= self.oi_t[jj] >= X - max_age
        out[ok] = self.oi[jj[ok]]
        return out

    def fund_at(self, T):
        """(ultimo tasso con ora <= t-1, tasso precedente)."""
        T = np.asarray(T, np.int64)
        j = np.searchsorted(self.fund_t, T - 1, side="right") - 1
        last = np.where(j >= 0, self.fund_r[np.maximum(j, 0)], np.nan)
        prev = np.where(j >= 1, self.fund_r[np.maximum(j - 1, 0)], np.nan)
        return last, prev


def load_asset(sym: str, build_dir: str) -> Asset:
    k = np.load(os.path.join(build_dir, f"{sym}_1m.npz"))
    f = np.load(os.path.join(build_dir, f"{sym}_funding.npz"))
    p = os.path.join(build_dir, f"{sym}_oi.npz")
    oi = np.load(p) if os.path.exists(p) else None
    return Asset(sym, k["t"], k["o"], k["h"], k["l"], k["c"], f["t"], f["rate"],
                 oi["t"] if oi is not None else None, oi["oi"] if oi is not None else None)


# ----------------------------------------------------------------------------- regole
@dataclass(frozen=True)
class Cfg:
    side: int = -1                # -1 H1 fade (short), +1 H2 ride (long)
    N: int = 240                  # finestra della spinta, minuti
    k: float = 2.0                # soglia in sigma
    use_oi: bool = True
    oi_thr: float = 0.0
    use_fund: bool = True
    fund_mode: str = "le0"        # "le0" | "flip"
    last_dec: int = 1200          # ultima decisione < 20:00
    stop_mult: float = 1.5        # stop a stop_mult * sigma4h
    target_R: float | None = None
    delay: int = 1                # minuti
    slip: float = 0.0002
    fee: float = 0.0005
    risk: float = 0.01
    lev_cap: float = 3.0
    exit_min: int = 1435          # 23:55


def triggers(a: Asset, cfg: Cfg, abs_days) -> dict[int, int]:
    """Per ogni giorno (numero assoluto dall'epoca) ritorna {giorno locale: t_decisione assoluto} del primo stato vero."""
    loc = np.asarray(abs_days, int) - a.day0
    days = np.asarray([d for d in loc if 0 <= d < a.ndays and a.day_ok[d]], int)
    if len(days) == 0:
        return {}
    grid = np.arange(cfg.N, cfg.last_dec, 5)
    T = (a.m0 + days[:, None] * DAY + grid[None, :]).astype(np.int64)
    P, P0 = a.price_at(T), a.price_at(T - cfg.N)
    thr = cfg.k * a.sig1h[days][:, None] * math.sqrt(cfg.N / 60.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        cond = np.log(P / P0) >= thr
        if cfg.use_oi:
            o1, o0 = a.oi_at(T - 5), a.oi_at(T - 5 - cfg.N)
            cond &= (o1 / o0 - 1.0) > cfg.oi_thr
        if cfg.use_fund:
            last, prev = a.fund_at(T)
            fc = last <= 0
            if cfg.fund_mode == "flip":
                fc &= prev > 0
            cond &= fc
    cond = np.nan_to_num(cond, nan=False).astype(bool)
    has = cond.any(axis=1)
    first = cond.argmax(axis=1)
    return {int(d): int(T[r, first[r]]) for r, d in enumerate(days) if has[r]}


def simulate(a: Asset, t_dec: int, cfg: Cfg) -> dict | None:
    """Un trade con capitale 1 (R e frazioni non dipendono dal capitale: tutto è lineare nella quantità)."""
    side, slip = cfg.side, cfg.slip
    d = (t_dec - a.m0) // DAY
    i_x = int(d * DAY + cfg.exit_min)
    i_e = int(t_dec - a.m0 + cfg.delay)
    k = 0
    while i_e < i_x and np.isnan(a.O[i_e]) and k < 5:   # candela mancante: la prima valida entro 5 minuti
        i_e += 1
        k += 1
    if i_e >= i_x or np.isnan(a.O[i_e]):
        return None
    raw = a.O[i_e]
    fill = raw * (1 + side * slip)
    s4 = a.sig1h[d] * 2.0
    stop = fill * math.exp(-side * cfg.stop_mult * s4)
    dist = abs(fill - stop)
    E = 1.0
    qty = cfg.risk * E / dist
    capped = qty * fill > cfg.lev_cap * E
    if capped:
        qty = cfg.lev_cap * E / fill
    L, H, O = a.L[i_e:i_x], a.H[i_e:i_x], a.O[i_e:i_x]
    with np.errstate(invalid="ignore"):
        hit_s = (L <= stop) if side > 0 else (H >= stop)
        j_s = int(np.argmax(hit_s)) if hit_s.any() else None
        j_t = None
        if cfg.target_R:
            tgt = fill + side * cfg.target_R * dist
            hit_t = (H >= tgt) if side > 0 else (L <= tgt)
            j_t = int(np.argmax(hit_t)) if hit_t.any() else None
    if j_s is not None and (j_t is None or j_s <= j_t):          # stesso minuto: prima lo stop (prudente)
        o = O[j_s]
        px = stop if np.isnan(o) else (min(o, stop) if side > 0 else max(o, stop))
        reason, i_out, t_end = "stop", i_e + j_s, a.m0 + i_e + j_s + 1
    elif j_t is not None:
        o = O[j_t]
        px = tgt if np.isnan(o) else (max(o, tgt) if side > 0 else min(o, tgt))
        reason, i_out, t_end = "target", i_e + j_t, a.m0 + i_e + j_t + 1
    else:
        px = a.O[i_x]
        if np.isnan(px):
            lv = a.last_valid[i_x - 1]
            px = a.C[lv]
        reason, i_out, t_end = "eod", i_x, a.m0 + i_x
    exit_fill = px * (1 - side * slip)
    gross = side * qty * (exit_fill - fill)
    fees = cfg.fee * qty * (fill + exit_fill)
    t_in = a.m0 + i_e
    js = np.searchsorted(a.fund_t, t_in, side="right")
    fund = 0.0
    while js < len(a.fund_t) and a.fund_t[js] < t_end:
        T = a.fund_t[js]
        mk = a.O[T - a.m0] if 0 <= T - a.m0 < len(a.O) and not np.isnan(a.O[T - a.m0]) else fill
        fund += -side * a.fund_r[js] * qty * mk
        js += 1
    net = gross - fees + fund
    return dict(asset=a.sym, day=int(a.day0 + d), t_dec=int(t_dec), t_in=int(t_in), t_out=int(t_end),
                tod=int(t_dec - a.m0 - d * DAY), side=side, reason=reason, entry=fill, exit=exit_fill,
                gross=gross, fees=fees, funding=fund, r_eq=net, R=net / cfg.risk, capped=bool(capped),
                notional=qty * fill, risk=cfg.risk)


def eligible(a: Asset, day_from: int, day_to: int) -> np.ndarray:
    """Giorni validi (assoluti) fra day_from e day_to inclusi."""
    d = np.arange(max(day_from, a.day0), min(day_to, a.day0 + a.ndays - 1) + 1)
    return d[a.day_ok[d - a.day0]]


def run_trades(a: Asset, cfg: Cfg, abs_days) -> list[dict]:
    tr = triggers(a, cfg, abs_days)
    out = []
    for d in sorted(tr):
        r = simulate(a, tr[d], cfg)
        if r is not None:
            out.append(r)
    return out


# ----------------------------------------------------------------------------- conto e misure
def replay(trades: list[dict], day_from: int, day_to: int, start: float = 10_000.0, skip=frozenset()):
    """Conto unico: ogni trade rischia l'1% del capitale realizzato all'ingresso.
    Ritorna (saldi giornalieri realizzati per day_from..day_to, lista $ per trade)."""
    tr = sorted((t for i, t in enumerate(trades) if i not in skip), key=lambda x: x["t_in"])
    eq = start
    open_ = []                    # (t_out, r_eq, eq_at_entry)
    pnl = []
    for t in tr:
        for o in sorted([o for o in open_ if o[0] <= t["t_in"]]):
            eq += o[1] * o[2]
            open_.remove(o)
        open_.append((t["t_out"], t["r_eq"], eq))
        pnl.append((t, t["r_eq"] * eq))
    # saldi di fine giornata (tutti flat entro le 23:55)
    bal = np.full(day_to - day_from + 1, start)
    by_day = {}
    for t, p in pnl:
        by_day[t["day"]] = by_day.get(t["day"], 0.0) + p
    acc = start
    for k, d in enumerate(range(day_from, day_to + 1)):
        acc += by_day.get(d, 0.0)
        bal[k] = acc
    return bal, pnl


def max_dd(bal: np.ndarray) -> tuple[float, int, int]:
    peak = np.maximum.accumulate(np.concatenate([[bal[0]], bal]))[1:]
    dd = bal / peak - 1
    j = int(np.argmin(dd))
    i = int(np.argmax(bal[: j + 1])) if j > 0 else 0
    return float(dd[j]), i, j


def metrics(trades: list[dict], day_from: int, day_to: int, start: float = 10_000.0) -> dict:
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    bal, pnl = replay(tr, day_from, day_to, start)
    years = (day_to - day_from + 1) / 365.25
    fin = float(bal[-1])
    dd, i_pk, i_tr = max_dd(bal)
    cagr = (fin / start) ** (1 / years) - 1 if fin > 0 else -1.0
    wins = [p for _, p in pnl if p > 0]
    loss = [p for _, p in pnl if p <= 0]
    pf = (sum(wins) / -sum(loss)) if loss and sum(loss) < 0 else (math.inf if wins else float("nan"))
    R = [t["R"] for t in tr]
    return dict(n=len(tr), final=fin, ret=fin / start - 1, cagr=cagr, dd=dd,
                mar=(cagr / -dd) if dd < 0 else math.inf, wr=(len(wins) / len(tr)) if tr else float("nan"),
                pf=pf, meanR=float(np.mean(R)) if R else float("nan"),
                dd_from=day_from + i_pk, dd_to=day_from + i_tr, capped=sum(t["capped"] for t in tr),
                stops=sum(t["reason"] == "stop" for t in tr),
                fundR=float(np.mean([t["funding"] / t["risk"] for t in tr])) if tr else 0.0,
                costR=float(np.mean([t["fees"] / t["risk"] for t in tr])) if tr else 0.0)


def without_best(trades, day_from, day_to, k=3, start=10_000.0):
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    _, pnl = replay(tr, day_from, day_to, start)
    by_id = {id(t): p for t, p in pnl}
    order = sorted(range(len(tr)), key=lambda i: -by_id[id(tr[i])])
    top = set(order[:k])
    keep = [t for i, t in enumerate(tr) if i not in top]
    return metrics(keep, day_from, day_to, start), [tr[i] for i in order[:k]]


def year_table(trades, day_from, day_to, start=10_000.0):
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    bal, _ = replay(tr, day_from, day_to, start)
    days = np.arange(day_from, day_to + 1)
    yrs = (days.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970)
    out = {}
    prev = start
    for y in np.unique(yrs):
        m = yrs == y
        end = float(bal[m][-1])
        n = sum(1 for t in tr if int(np.datetime64(int(t["day"]), "D").astype("datetime64[Y]").astype(int)) + 1970 == y)
        out[int(y)] = dict(ret=end / prev - 1, n=n, dd=max_dd(bal[m] / bal[m][0] * 1.0)[0])
        prev = end
    return out


# ----------------------------------------------------------------------------- placebo e Holm
def placebo_random_days(assets: dict, trades: list[dict], elig: dict, cfg: Cfg, B=2000, seed=20261209):
    """(a) giorni a caso: per asset stesso n, giorni validi estratti senza reinserimento,
    orari = permutazione degli orari reali. Statistica: R netto medio."""
    rng = np.random.default_rng(seed)
    obs = float(np.mean([t["R"] for t in trades])) if trades else float("nan")
    by = {}
    for t in trades:
        by.setdefault(t["asset"], []).append(t["tod"])
    cache = {}
    stats = np.empty(B)
    for b in range(B):
        Rs = []
        for sym, tods in by.items():
            a = assets[sym]
            days = rng.choice(elig[sym], size=len(tods), replace=False)
            for d, tod in zip(days, rng.permutation(tods)):
                key = (sym, int(d), int(tod))
                if key not in cache:
                    r = simulate(a, int(a.m0 + (d - a.day0) * DAY + tod), cfg)
                    cache[key] = r["R"] if r else np.nan
                Rs.append(cache[key])
        stats[b] = np.nanmean(Rs)
    p = (1 + int((stats >= obs).sum())) / (B + 1)
    return obs, p, stats


def placebo_subset(trades: list[dict], control: list[dict], B=2000, seed=20261210):
    """(b) n trade estratti a caso dal controllo (solo spinta), stesso verso/campione/ritardo."""
    rng = np.random.default_rng(seed)
    obs = float(np.mean([t["R"] for t in trades])) if trades else float("nan")
    cR = np.array([t["R"] for t in control])
    n = len(trades)
    if n == 0 or n > len(cR):
        return obs, float("nan"), np.array([])
    stats = np.array([rng.choice(cR, n, replace=False).mean() for _ in range(B)])
    return obs, (1 + int((stats >= obs).sum())) / (B + 1), stats


def holm(pvals: dict) -> dict:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


# ----------------------------------------------------------------------------- dati sintetici (solo test e tempi)
def synthetic_asset(sym="SYN", days=120, seed=0, start_day=18262, squeeze_days=()) -> Asset:
    """Passeggiata casuale 1m con OI e funding finti. squeeze_days: giorni locali con spinta forzata alle 06:00."""
    rng = np.random.default_rng(seed)
    n = days * DAY
    r = rng.normal(0, 0.0007, n)
    for d in squeeze_days:
        r[d * DAY + 300:d * DAY + 360] += 0.0006       # +3,6% fra 05:00 e 06:00
    c = 30000 * np.exp(np.cumsum(r))
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0002, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0002, n)))
    t = start_day * DAY + np.arange(n)
    ft = start_day * DAY + np.arange(0, n, 480)
    fr = rng.normal(0.00005, 0.0001, len(ft))
    oit = start_day * DAY + np.arange(0, n, 5)
    oi = 50000 * np.exp(np.cumsum(rng.normal(0, 0.001, len(oit))))
    for d in squeeze_days:
        fr[(d * DAY) // 480: (d * DAY) // 480 + 1] = -0.0001
        k0 = (d * DAY) // 5
        oi[k0 + 50:] *= 1.03
    return Asset(sym, t, o, h, l, c, ft, fr, oit, oi)
