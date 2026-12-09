"""Motore dello studio failed_breakout (regole in PREREG.md, par. 5-9).

Tempi in minuti interi dall'epoca (UTC). Griglia 1m da m0 (mezzanotte): O[i], H[i], L[i], C[i] della candela aperta a m0+i.
Candele 4h allineate a 00/04/08/12/16/20 UTC: la barra b copre i minuti [b*240, (b+1)*240).
Una decisione presa alla chiusura della barra c usa solo barre <= c; l'ingresso avviene nella barra c+1.

Il lato long (failed breakdown) si ottiene applicando la logica short ai prezzi negati
(H' = -L, L' = -H, O' = -O, C' = -C): la simmetria è garantita per costruzione.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

import numpy as np

DAY = 1440
BAR = 240


# ----------------------------------------------------------------------------- dati
def bars_from_minutes(O, H, L, C, bar=BAR, min_frac=0.95):
    nb = len(O) // bar
    o, h, l, c = (x[: nb * bar].reshape(nb, bar) for x in (O, H, L, C))
    v = ~np.isnan(c)
    frac = v.mean(axis=1)
    has = v.any(axis=1)
    first = np.argmax(v, axis=1)
    last = bar - 1 - np.argmax(v[:, ::-1], axis=1)
    r = np.arange(nb)
    O4, C4 = o[r, first].copy(), c[r, last].copy()
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            H4, L4 = np.nanmax(h, axis=1), np.nanmin(l, axis=1)
    valid = has & (frac >= min_frac)
    for x in (O4, H4, L4, C4):
        x[~valid] = np.nan
    return O4, H4, L4, C4, valid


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


def pivot_highs(H, k=2):
    """ph[j]: H[j] > dei k massimi precedenti e >= dei k successivi (noto alla chiusura di j+k)."""
    nb = len(H)
    ph = np.zeros(nb, bool)
    with np.errstate(invalid="ignore"):
        for j in range(k, nb - k):
            hj = H[j]
            if np.isnan(hj):
                continue
            left, right = H[j - k:j], H[j + 1:j + k + 1]
            if np.isnan(left).any() or np.isnan(right).any():
                continue
            ph[j] = hj > left.max() and hj >= right.max()
    return ph


class Bars:
    """Barre 4h in un verso: side=-1 prezzi veri (short), side=+1 prezzi negati (long)."""

    def __init__(self, O4, H4, L4, C4, valid, atr, day_of_bar, side):
        self.side = side
        if side < 0:
            self.O, self.H, self.L, self.C = O4, H4, L4, C4
        else:
            self.O, self.H, self.L, self.C = -O4, -L4, -H4, -C4
        self.valid = valid
        self.atr = atr
        self.day = day_of_bar                     # giorno assoluto di ogni barra
        self.nb = len(O4)
        self.refresh()

    def refresh(self):
        """Ricalcola pivot e validità (dopo una modifica dei prezzi, solo nei test)."""
        self.ph = pivot_highs(self.H)             # nel verso long: minimi di swing (negati)
        self.pl = pivot_highs(-self.L)            # nel verso long: massimi di swing (negati)
        self.cvalid = np.cumsum(np.r_[0, ~self.valid])  # barre non valide cumulate

    def all_valid(self, a, b):
        """barre a..b incluse tutte valide."""
        if a < 0 or b >= self.nb:
            return False
        return self.cvalid[b + 1] - self.cvalid[a] == 0


# ----------------------------------------------------------------------------- regole
@dataclass(frozen=True)
class Cfg:
    side: int = -1             # -1 failed breakout (short), +1 failed breakdown (long)
    level: str = "swing"       # "swing" | "pdh" (giorno precedente) | "pwh" (settimana precedente)
    N: int = 30                # candele 4h della finestra del livello e del floor
    confirm: int = 1           # candele utili per la conferma (1 = solo la successiva)
    buf_atr: float = 0.1       # stop = estremo dello sweep + buf_atr * ATR14
    floor_R: float | None = 2.5  # spazio minimo fino al floor in R; None = nessun filtro
    target_R: float = 2.0
    K: int = 12                # uscita per tempo dopo K candele 4h dall'ingresso
    delay: int = 5             # minuti dopo l'apertura della candela d'ingresso
    slip: float = 0.0002
    fee: float = 0.0005
    risk: float = 0.01
    lev_cap: float = 3.0


def level_at(B: Bars, t: int, cfg: Cfg):
    """Livello (massimo da rompere) per la candela di sweep t; None se non definito o già rotto prima di t."""
    if cfg.level == "swing":
        a, b = t - cfg.N, t - 3
        if a < 2 or not B.all_valid(a - 2, t):
            return None
        js = np.nonzero(B.ph[a:b + 1])[0]
        if len(js) == 0:
            return None
        hs = B.H[a + js]
        lev = float(hs.max())
        jstar = a + int(js[np.nonzero(hs == lev)[0][-1]])
        if jstar + 1 <= t - 1 and np.max(B.H[jstar + 1:t]) > lev:   # già rotto: non è il primo sweep
            return None
        return lev
    # giorno / settimana precedente (UTC; settimana da lunedì)
    if cfg.level == "pdh":
        per = B.day
    elif cfg.level == "pwh":
        per = (B.day + 3) // 7                    # 1970-01-01 era giovedì: lunedì = inizio
    else:
        raise ValueError(cfg.level)
    cur = per[t]
    prev_idx = np.nonzero(per[:t] == cur - 1)[0]
    if len(prev_idx) == 0:
        return None
    a = int(prev_idx[0])
    if not B.all_valid(a, t):
        return None
    lev = float(np.max(B.H[prev_idx]))
    cur_before = np.arange(int(prev_idx[-1]) + 1, t)
    if len(cur_before) and np.max(B.H[cur_before]) > lev:
        return None
    return lev


def floor_at(B: Bars, e: int, ref: float, N: int):
    """Floor: minimo di swing più basso fra le barre e-N..e-3 (confermati entro e-1), sotto ref. None = nessun floor."""
    a, b = e - N, e - 3
    if a < 2:
        return None
    js = np.nonzero(B.pl[a:b + 1])[0]
    if len(js) == 0:
        return None
    lows = B.L[a + js]
    lows = lows[lows < ref]
    return float(lows.min()) if len(lows) else None


def setup_at(B: Bars, t: int, cfg: Cfg) -> dict | None:
    """Setup con candela di sweep t. Usa solo barre <= c (conferma). Prezzi nel verso di B (short)."""
    lev = level_at(B, t, cfg)
    if lev is None:
        return None
    if not (B.H[t] > lev and B.C[t] < lev):
        return None
    atr = B.atr[t]
    if np.isnan(atr):
        return None
    stop = B.H[t] + cfg.buf_atr * atr
    trig = B.L[t]
    c = None
    for k in range(1, cfg.confirm + 1):
        x = t + k
        if x >= B.nb - 1 or not B.valid[x]:
            return None
        if B.H[x] > stop:                         # lo stop è già superato prima della conferma: annullato
            return None
        if B.C[x] < trig:
            c = x
            break
    if c is None:
        return None
    e = c + 1
    if e >= B.nb or not B.valid[e]:
        return None
    ref = B.C[c]
    risk_ref = stop - ref
    if risk_ref <= 0:
        return None
    fl = floor_at(B, e, ref, cfg.N)
    room = math.inf if fl is None else (ref - fl) / risk_ref
    ok = True if cfg.floor_R is None else room >= cfg.floor_R
    s = B.side
    # valori riportati nel verso dei prezzi veri
    sgn = -1.0 if s > 0 else 1.0
    return dict(t=t, c=c, e=e, side=s, level=sgn * lev, sweep=sgn * B.H[t], trig=sgn * trig,
                stop=sgn * stop, atr=float(atr), atr_e=float(B.atr[c]), ref=sgn * ref,
                floor=(sgn * fl if fl is not None else None), room_R=room, filt_ok=ok)


def find_setups(B: Bars, cfg: Cfg) -> list[dict]:
    """Tutti i setup (filtro del floor marcato, non applicato); uno per barra d'ingresso (il primo)."""
    out, seen = [], set()
    for t in range(cfg.N + 2, B.nb - 2):
        s = setup_at(B, t, cfg)
        if s is not None and s["e"] not in seen:
            seen.add(s["e"])
            out.append(s)
    return out


# ----------------------------------------------------------------------------- mercato e simulazione 1m
class Market:
    def __init__(self, sym, t, o, h, l, c, fund_t, fund_rate):
        self.sym = sym
        t = np.asarray(t, np.int64)
        self.m0 = int(t[0] // DAY * DAY)
        n = int((t[-1] // DAY + 1) * DAY - self.m0)
        self.O, self.H, self.L, self.C = (np.full(n, np.nan) for _ in range(4))
        i = t - self.m0
        self.O[i], self.H[i], self.L[i], self.C[i] = o, h, l, c
        self.n = n
        self.day0 = self.m0 // DAY
        valid = ~np.isnan(self.C)
        self.last_valid = np.maximum.accumulate(np.where(valid, np.arange(n), -1))
        self.fund_t = np.asarray(fund_t, np.int64)
        self.fund_r = np.asarray(fund_rate, float)
        O4, H4, L4, C4, v4 = bars_from_minutes(self.O, self.H, self.L, self.C)
        self.bars = (O4, H4, L4, C4, v4)
        self.atr = atr_wilder(H4, L4, C4, 14)
        self.bar_day = self.day0 + (np.arange(len(O4)) * BAR) // DAY
        self._B = {}

    def B(self, side):
        if side not in self._B:
            O4, H4, L4, C4, v4 = self.bars
            self._B[side] = Bars(O4, H4, L4, C4, v4, self.atr, self.bar_day, side)
        return self._B[side]


def load_market(sym: str, build_dir: str) -> Market:
    k = np.load(os.path.join(build_dir, f"{sym}_1m.npz"))
    f = np.load(os.path.join(build_dir, f"{sym}_funding.npz"))
    return Market(sym, k["t"], k["o"], k["h"], k["l"], k["c"], f["t"], f["rate"])


def simulate(m: Market, e_bar: int, stop: float, cfg: Cfg, side: int, extra=None) -> dict | None:
    """Un trade con capitale 1 (tutto è lineare nella quantità). Ingresso all'apertura della candela 1m
    e_bar*240 + delay; stop fisso, target target_R, uscita per tempo dopo K candele 4h."""
    i_e = e_bar * BAR + cfg.delay
    k = 0
    while i_e < m.n and np.isnan(m.O[i_e]) and k < 5:
        i_e += 1
        k += 1
    if i_e >= m.n or np.isnan(m.O[i_e]):
        return None
    raw = m.O[i_e]
    fill = raw * (1 + side * cfg.slip)
    dist = side * (fill - stop)
    if dist <= 0:                                 # ingresso già oltre lo stop: nessun trade
        return dict(skip="oltre_stop")
    qty = cfg.risk / dist
    capped = qty * fill > cfg.lev_cap
    if capped:
        qty = cfg.lev_cap / fill
    tgt = fill + side * cfg.target_R * dist
    i_x = i_e + cfg.K * BAR
    end_data = i_x >= m.n
    i_x = min(i_x, m.n)
    L, H, O = m.L[i_e:i_x], m.H[i_e:i_x], m.O[i_e:i_x]
    with np.errstate(invalid="ignore"):
        hit_s = (L <= stop) if side > 0 else (H >= stop)
        hit_t = (H >= tgt) if side > 0 else (L <= tgt)
    j_s = int(np.argmax(hit_s)) if hit_s.any() else None
    j_t = int(np.argmax(hit_t)) if hit_t.any() else None
    if j_s is not None and (j_t is None or j_s <= j_t):          # stesso minuto: prima lo stop
        o = O[j_s]
        px = stop if np.isnan(o) else (min(o, stop) if side > 0 else max(o, stop))
        reason, t_end = "stop", m.m0 + i_e + j_s + 1
    elif j_t is not None:
        o = O[j_t]
        px = tgt if np.isnan(o) else (max(o, tgt) if side > 0 else min(o, tgt))
        reason, t_end = "target", m.m0 + i_e + j_t + 1
    else:
        if not end_data and not np.isnan(m.O[i_x]):
            px = m.O[i_x]
        else:
            px = m.C[m.last_valid[i_x - 1]]
        reason, t_end = ("fine_dati" if end_data else "tempo"), m.m0 + i_x
    exit_fill = px * (1 - side * cfg.slip)
    gross = side * qty * (exit_fill - fill)
    fees = cfg.fee * qty * (fill + exit_fill)
    t_in = m.m0 + i_e
    js = np.searchsorted(m.fund_t, t_in, side="right")
    fund = 0.0
    while js < len(m.fund_t) and m.fund_t[js] < t_end:
        T = int(m.fund_t[js])
        mk = m.O[T - m.m0] if 0 <= T - m.m0 < m.n and not np.isnan(m.O[T - m.m0]) else fill
        fund += -side * m.fund_r[js] * qty * mk
        js += 1
    net = gross - fees + fund
    # valutazione a fine giornata (mark-to-market lordo) per i giorni in cui il trade resta aperto
    marks = []
    T = (t_in // DAY + 1) * DAY
    while T < t_end:
        j = T - 1 - m.m0
        cl = m.C[m.last_valid[j]] if m.last_valid[j] >= 0 else fill
        marks.append((int((T - 1) // DAY), float(side * qty * (cl - fill))))
        T += DAY
    out = dict(asset=m.sym, day=int(t_in // DAY), t_in=int(t_in), t_out=int(t_end), side=side, reason=reason,
               entry=fill, stop=stop, target=tgt, exit=exit_fill, gross=gross, fees=fees, funding=fund,
               r_eq=net, R=net / cfg.risk, capped=bool(capped), notional=qty * fill, marks=marks,
               d_atr=float(side * (raw - stop) / m.atr[e_bar - 1]) if e_bar >= 1 and not np.isnan(m.atr[e_bar - 1]) else np.nan)
    if extra:
        out.update(extra)
    return out


def run_trades(m: Market, cfg: Cfg, day_from: int, day_to: int, setups=None) -> list[dict]:
    """Setup filtrati e simulati in ordine; una sola posizione per asset (setup durante un trade aperto: saltati)."""
    B = m.B(cfg.side)
    S = setups if setups is not None else find_setups(B, cfg)
    out, busy_until = [], -1
    for s in S:
        if cfg.floor_R is not None and not (s["room_R"] is None or s["room_R"] >= cfg.floor_R):
            continue
        d = int(m.bar_day[s["e"]])
        if d < day_from or d > day_to:
            continue
        t_e = m.m0 + s["e"] * BAR + cfg.delay
        if t_e < busy_until:
            continue
        r = simulate(m, s["e"], s["stop"], cfg, cfg.side,
                     extra=dict(sweep_bar=s["t"], level=s["level"], room_R=s["room_R"]))
        if r is None or "skip" in r:
            continue
        out.append(r)
        busy_until = r["t_out"]
    return out


# ----------------------------------------------------------------------------- conto e misure
def replay(trades: list[dict], day_from: int, day_to: int, start: float = 10_000.0):
    """Conto unico; ogni trade rischia l'1% del capitale REALIZZATO all'ingresso. Saldi giornalieri a fine giornata
    con i trade aperti valutati al prezzo (lordo). Ritorna (saldi day_from..day_to, lista (trade, $))."""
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
    return dict(n=n, final=fin, ret=fin / start - 1, cagr=cagr, dd=dd,
                mar=(cagr / -dd) if dd < 0 else math.inf, wr=(len(wins) / n) if n else float("nan"),
                pf=pf, meanR=float(np.mean(R)) if R else float("nan"), per_anno=n / years,
                target=(sum(t["reason"] == "target" for t in tr) / n) if n else float("nan"),
                stop=(sum(t["reason"] == "stop" for t in tr) / n) if n else float("nan"),
                tempo=(sum(t["reason"] in ("tempo", "fine_dati") for t in tr) / n) if n else float("nan"),
                dd_from=day_from + max(i_pk - 1, 0), dd_to=day_from + max(i_tr - 1, 0),
                capped=sum(t["capped"] for t in tr),
                fundR=float(np.mean([t["funding"] / 0.01 for t in tr])) if tr else 0.0,
                costR=float(np.mean([t["fees"] / 0.01 for t in tr])) if tr else 0.0)


def without_best(trades, day_from, day_to, k=3, start=10_000.0):
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    _, pnl = replay(tr, day_from, day_to, start)
    order = sorted(range(len(tr)), key=lambda i: -pnl[i][1]) if tr else []
    # pnl è nello stesso ordine di tr ordinati per t_in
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
def entry_bars(m: Market, day_from: int, day_to: int) -> np.ndarray:
    """Barre candidate per gli ingressi casuali: valide, con ATR della barra precedente, giorno nel campione."""
    O4, H4, L4, C4, v4 = m.bars
    b = np.arange(1, len(O4))
    ok = v4[b] & ~np.isnan(m.atr[b - 1]) & (m.bar_day[b] >= day_from) & (m.bar_day[b] <= day_to)
    return b[ok]


def placebo_random_entries(markets: dict, trades: list[dict], cand: dict, cfg_by_side: dict, B=2000, seed=20261209):
    """(a) ingressi casuali: per asset e lato stesso numero di trade, barre d'ingresso estratte senza reinserimento,
    distanza dello stop in ATR = permutazione di quelle reali, stesso target e stesse uscite. Statistica: R netto medio."""
    rng = np.random.default_rng(seed)
    obs = float(np.mean([t["R"] for t in trades])) if trades else float("nan")
    groups = {}
    for t in trades:
        if not np.isnan(t["d_atr"]):
            groups.setdefault((t["asset"], t["side"]), []).append(t["d_atr"])
    stats = np.empty(B)
    for b in range(B):
        Rs = []
        for (sym, side), dl in groups.items():
            m = markets[sym]
            cfg = cfg_by_side[side]
            bars = rng.choice(cand[sym], size=len(dl), replace=False)
            for eb, da in zip(bars, rng.permutation(dl)):
                raw_i = int(eb) * BAR + cfg.delay
                if raw_i >= m.n or np.isnan(m.O[raw_i]):
                    continue
                stop = m.O[raw_i] - side * da * m.atr[int(eb) - 1]
                r = simulate(m, int(eb), stop, cfg, side)
                if r is not None and "skip" not in r:
                    Rs.append(r["R"])
        stats[b] = np.mean(Rs) if Rs else np.nan
    p = (1 + int(np.nansum(stats >= obs))) / (B + 1)
    return obs, p, stats


def placebo_subset(trades: list[dict], control: list[dict], B=2000, seed=20261210):
    """(b) il filtro del floor aggiunge? n trade estratti a caso dalla variante senza filtro."""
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
def synthetic_market(sym="SYN", days=200, seed=0, start_day=18262, effect=0.0, eff_side=-1, eff_cfg=None,
                     vol=0.0007) -> Market:
    """Passeggiata casuale 1m. effect > 0: dopo ogni setup del verso eff_side (rilevato in modo causale, barra per
    barra) si aggiunge una deriva a favore del trade pari a effect * ATR nelle 12 ore successive all'ingresso."""
    rng = np.random.default_rng(seed)
    n = days * DAY
    r = rng.normal(0, vol, n)
    wick_h = rng.random(n) < 0.003               # qualche stoppino, sopra e sotto
    wick_l = rng.random(n) < 0.003
    r_h = np.abs(rng.normal(0, vol * 0.3, n)) + wick_h * np.abs(rng.normal(0, vol * 6, n))
    r_l = np.abs(rng.normal(0, vol * 0.3, n)) + wick_l * np.abs(rng.normal(0, vol * 6, n))
    t = start_day * DAY + np.arange(n)
    ft = start_day * DAY + np.arange(0, n, 480)
    fr = rng.normal(0.00005, 0.0001, len(ft))

    def prices(r):
        c = 30000 * np.exp(np.cumsum(r))
        o = np.concatenate([[30000.0], c[:-1]])
        h = np.maximum(o, c) * (1 + r_h)
        l = np.minimum(o, c) * (1 - r_l)
        return o, h, l, c

    if effect <= 0:
        o, h, l, c = prices(r)
        return Market(sym, t, o, h, l, c, ft, fr)
    cfg = eff_cfg or Cfg(side=eff_side)
    nb = n // BAR
    done_e = set()
    t_b = cfg.N + 2
    # passata in avanti: si ricalcolano le barre solo fino al punto necessario
    while t_b < nb - 2:
        o, h, l, c = prices(r)
        mk = Market(sym, t, o, h, l, c, ft, fr)
        B = mk.B(cfg.side)
        found = None
        for tt in range(t_b, nb - 2):
            s = setup_at(B, tt, cfg)
            if s is not None and s["e"] not in done_e and (cfg.floor_R is None or s["filt_ok"]):
                found = s
                break
        if found is None:
            break
        done_e.add(found["e"])
        i0 = found["e"] * BAR
        i1 = min(i0 + 720, n)
        r[i0:i1] += cfg.side * effect * found["atr"] / abs(found["ref"]) / (i1 - i0)
        t_b = found["e"] + 1
    o, h, l, c = prices(r)
    return Market(sym, t, o, h, l, c, ft, fr)
