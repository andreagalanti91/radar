"""ALC Ultimate · motore per lo studio research/alc (PREREG.md).

Il motore è quello ORIGINALE di research/alc/originale/verifica_alc.py (classe Engine, importata senza modifiche).
EngineX ne copia `step` riga per riga con quattro aggiunte, tutte spente per default (test: EngineX con i default
riproduce Engine candela per candela, tests in test_alc.py):
  - abl_magnet / abl_flow / abl_sweep: l'ingresso del bias (magnete, CVD, esito sweep) vale 0 nel punteggio e
    nell'Auto-learn (ablazione, PREREG par. 4). Il percorso non cambia (usa self.mag e il proprio CVD).
  - dlt: delta taker reale della candela (in unità base) al posto di volume × CLV (variante D2).
  - all_events: copia di ogni evento di sweep (l'originale ne tiene solo 50), per Bounce Rate e base casuale.
Le altre varianti usano solo parametri già presenti nell'originale: use_oi (D1), mmr (D3), sweep_max_atr = -1 (A4).

Metriche (tutte funzioni pure su array numpy): precisione senza sovrapposizioni, aspettativa in R con commissioni,
percorso contro scenario opposto, Bounce Rate contro tocchi casuali alla stessa distanza, lift delle fasce sulle
liquidazioni reali Hyperliquid, bootstrap a blocchi settimanali/giornalieri, Holm, Wilson.
"""
from __future__ import annotations

import importlib.util
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_ORIG = os.path.join(HERE, "originale", "verifica_alc.py")
_spec = importlib.util.spec_from_file_location("verifica_alc_originale", _ORIG)
orig = importlib.util.module_from_spec(_spec)
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True     # originale/ è in sola lettura: niente __pycache__
try:
    _spec.loader.exec_module(orig)
finally:
    sys.dont_write_bytecode = _dwb
Engine = orig.Engine

FEE = 0.0005             # commissione per lato (PREREG par. 5)
MIN_PER_WEEK = 7 * 1440


class EngineX(Engine):
    """Engine originale + interruttori di ablazione, delta reale e registro completo degli eventi."""

    def __init__(self, abl_magnet=False, abl_flow=False, abl_sweep=False, **kw):
        super().__init__(**kw)
        self.abl_magnet, self.abl_flow, self.abl_sweep = abl_magnet, abl_flow, abl_sweep
        self.all_events = []

    # Copia di Engine.step (verifica_alc.py righe 234-457). Le sole differenze sono marcate con  # [X]
    def step(self, t_ms, o, h, l, c, v, oi, dlt=None):  # [X] dlt
        i = len(self.c)
        self.t.append(t_ms); self.o.append(o); self.h.append(h); self.l.append(l); self.c.append(c)
        self.v.append(v or 0.0); self.oi.append(oi)
        prev_c = self.c[-2] if i > 0 else None
        tr = h - l if prev_c is None else max(h - l, abs(h - prev_c), abs(l - prev_c))
        self.tr.append(tr)
        n = self.atr_len
        if i + 1 < n:
            atr = None
        elif i + 1 == n:
            atr = sum(self.tr[-n:]) / n
        else:
            atr = (self.atr[-1] * (n - 1) + tr) / n
        self.atr.append(atr)
        atr_rank = self._percentrank(self.atr, self.regime_len)

        vol_avg = self._sma(self.v, self.vol_len)
        rel_vol = self.v[-1] / vol_avg if vol_avg is not None and vol_avg > 0 else 1.0
        oi_now = oi if self.use_oi else None
        oi_prev = self.oi[-2] if (self.use_oi and i > 0) else None
        d_oi = (oi_now - oi_prev) if (oi_now is not None and oi_prev is not None) else None
        if not hasattr(self, "_absdoi"):
            self._absdoi = []
        self._absdoi.append(abs(d_oi) if d_oi is not None else 0.0)
        d_oi_avg = self._sma(self._absdoi, self.vol_len)
        oi_rel = max(d_oi or 0.0, 0.0) / d_oi_avg if d_oi_avg is not None and d_oi_avg > 0 else 0.0
        self.use_oi_now = oi_now is not None and oi_prev is not None
        drv = oi_rel if self.use_oi_now else rel_vol
        self.drv.append(drv)

        clv = ((c - l) - (h - c)) / (h - l) if h > l else 0.0
        long_share = 0.5 + 0.3 * clv
        entry = (h + l + c) / 3.0
        if dlt is not None:                                            # [X] delta taker reale
            self.delta.append(float(dlt))
        else:
            self.delta.append(self.v[-1] * clv if h > l else 0.0)

        piv = self.piv
        ph = pl = None
        hi_after = lo_after = None
        if i >= 2 * piv:
            cidx = i - piv
            left_h, right_h = self.h[cidx - piv:cidx], self.h[cidx + 1:i + 1]
            left_l, right_l = self.l[cidx - piv:cidx], self.l[cidx + 1:i + 1]
            if self.h[cidx] > max(left_h) and self.h[cidx] >= max(right_h):
                ph = self.h[cidx]
            if self.l[cidx] < min(left_l) and self.l[cidx] <= min(right_l):
                pl = self.l[cidx]
        if i + 1 >= piv:
            hi_after, lo_after = max(self.h[-piv:]), min(self.l[-piv:])
        drv_piv = self.drv[i - piv] if i >= piv else None

        in_window = atr is not None
        zone_half = self.zone_atr * atr / 2.0 if atr is not None else 0.0

        # 1) sweeps
        edge = zone_half if self.sweep_by == "Zone edge" else 0.0
        hi_long, lo_short = self.bnd
        can_hit = (hi_long is not None and l <= hi_long + edge) or (lo_short is not None and h >= lo_short - edge)
        do_prune = self.max_age > 0 and i % 25 == 0
        sl_n = ss_n = 0
        sl_w = ss_w = sl_pw = ss_pw = 0.0
        swept_now = []
        if in_window and self.levels and (can_hit or do_prune):
            n_hi = n_lo = None
            for j in range(len(self.levels) - 1, -1, -1):
                L = self.levels[j]
                gone = False
                if i > L["chk"]:
                    if L["side"] == 1:
                        hit = (c <= L["price"]) if self.sweep_by == "Close" else (l <= L["price"] + edge)
                    else:
                        hit = (c >= L["price"]) if self.sweep_by == "Close" else (h >= L["price"] - edge)
                    if hit:
                        if L["side"] == 1:
                            sl_n += 1; sl_w += L["weight"]; sl_pw += L["price"] * L["weight"]
                        else:
                            ss_n += 1; ss_w += L["weight"]; ss_pw += L["price"] * L["weight"]
                        swept_now.append(L)
                        gone = True
                    elif self.max_age > 0 and i - L["born"] > self.max_age:
                        gone = True
                if gone:
                    del self.levels[j]
                    self.tier_cnt[L["tier"]] -= 1
                elif L["side"] == 1:
                    n_hi = L["price"] if n_hi is None else max(n_hi, L["price"])
                else:
                    n_lo = L["price"] if n_lo is None else min(n_lo, L["price"])
            self.bnd = [n_hi, n_lo]
        self.last_sweep = {"long_n": sl_n, "short_n": ss_n, "long_w": sl_w, "short_w": ss_w, "levels": swept_now}

        # 2) events
        for side, cnt, w, pw in ((1, sl_n, sl_w, sl_pw), (-1, ss_n, ss_w, ss_pw)):
            if in_window and cnt > 0 and w >= self.min_event_w and w > 0:
                ev = self.last_ev[side]
                if ev is not None and ev["result"] == 0 and i - ev["last"] <= self.merge_bars:
                    ev["count"] += cnt; ev["weight"] += w; ev["pw"] += pw
                    ev["ref"] = ev["pw"] / ev["weight"]; ev["last"] = i
                else:
                    ev = {"side": side, "count": cnt, "weight": w, "pw": pw, "ref": pw / w, "atr": atr,
                          "born": i, "last": i, "result": 0, "time": t_ms}
                    self.events.append(ev)
                    self.all_events.append(ev)                         # [X] registro completo
                    self.last_ev[side] = ev
        while len(self.events) > self.stats_events:
            self.events.pop(0)
        res_sum = 0
        for e in reversed(self.events):
            if i - e["born"] > self.horizon + 4 * self.merge_bars + 50:
                break
            if e["result"] == 0:
                rec = (c - e["ref"]) if e["side"] == 1 else (e["ref"] - c)
                if rec >= self.bounce_atr * e["atr"]:
                    e["result"] = 1
                elif self.cascade_atr > 0 and -rec >= self.cascade_atr * e["atr"]:
                    e["result"] = 2
                elif i - e["last"] >= self.horizon:
                    e["result"] = 1 if rec > 0 else 2
                if e["result"] == 1:
                    res_sum += 1 if e["side"] == 1 else -1
                elif e["result"] == 2:
                    res_sum += -1 if e["side"] == 1 else 1
        if res_sum != 0:
            self.last_res_sign, self.last_res_bar = (1 if res_sum > 0 else -1), i

        # 3) anchors
        if in_window:
            if drv >= self.spike:
                self._add_anchor(entry, drv, long_share, i, i)
            if ph is not None:
                self._add_anchor(ph, max(drv_piv or 0.0, 0.5) * self.piv_boost, 0.5, i - piv, i, lo_after, hi_after)
            if pl is not None:
                self._add_anchor(pl, max(drv_piv or 0.0, 0.5) * self.piv_boost, 0.5, i - piv, i, lo_after, hi_after)
        self._atr_rank = atr_rank

        # 5) bias & projection
        mag_a = mag_b = 0.0
        if in_window and self.levels:
            rng = self.imb_atr * atr
            for L in self.levels:
                d = abs(L["price"] - c)
                if 0 < d <= rng:
                    wd = L["weight"] / (1.0 + d / atr)
                    if L["price"] > c:
                        mag_a += wd
                    else:
                        mag_b += wd
        magnet = (mag_a - mag_b) / (mag_a + mag_b) if mag_a + mag_b > 0 else 0.0
        self.mag = (mag_a, mag_b)
        vs = sum(self.v[-self.cvd_len:]) if len(self.v) >= self.cvd_len else 0.0
        ratio = sum(self.delta[-self.cvd_len:]) / vs if vs > 0 else 0.0
        flow = max(-1.0, min(1.0, ratio / 0.15))
        sweep_c = 0.0 if self.last_res_bar is None else self.last_res_sign * math.exp(-(i - self.last_res_bar) / self.sweep_decay)
        if self.abl_magnet:                                            # [X] ablazioni del bias
            magnet = 0.0
        if self.abl_flow:
            flow = 0.0
        if self.abl_sweep:
            sweep_c = 0.0
        wsum = self.w_magnet + self.w_flow + self.w_sweep
        score_fixed = 100.0 * (self.w_magnet * magnet + self.w_flow * flow + self.w_sweep * sweep_c) / wsum if wsum > 0 else 0.0
        H = self.learn_h
        if self.auto_learn and in_window and i >= H:
            mv = c - self.c[i - H]
            xm, xf, xs = self.h_mag[i - H], self.h_flow[i - H], self.h_sw[i - H]
            if abs(mv) >= self.learn_min_mv * atr:
                y = 1.0 if mv > 0 else 0.0
                pp = 1.0 / (1.0 + math.exp(-(self.lb + self.lw[0] * xm + self.lw[1] * xf + self.lw[2] * xs)))
                g = y - pp
                self.lw[0] += self.learn_rate * (g * xm - 0.001 * self.lw[0])
                self.lw[1] += self.learn_rate * (g * xf - 0.001 * self.lw[1])
                self.lw[2] += self.learn_rate * (g * xs - 0.001 * self.lw[2])
                self.lb += self.learn_rate * g
                self.n_learn += 1
                p_then = self.h_pup[i - H]
                if p_then is not None and abs(2.0 * p_then - 1.0) * 100.0 >= self.bias_thr:
                    self.acc_n += 1
                    self.acc_ok += int((p_then > 0.5) == (y > 0.5))
        p_up = 1.0 / (1.0 + math.exp(-(self.lb + self.lw[0] * magnet + self.lw[1] * flow + self.lw[2] * sweep_c)))
        self.h_mag.append(magnet); self.h_flow.append(flow); self.h_sw.append(sweep_c); self.h_pup.append(p_up)
        self.p_up = p_up
        score = 100.0 * (2.0 * p_up - 1.0) if self.auto_learn else score_fixed
        bias_dir = 1 if score >= self.bias_thr else -1 if score <= -self.bias_thr else 0
        turn_long = in_window and bias_dir == 1 and self.prev_dir != 1
        turn_short = in_window and bias_dir == -1 and self.prev_dir != -1
        self.prev_dir, self.score, self.bias_dir = bias_dir, score, bias_dir
        for q in reversed(self.projs):
            if i - q["born"] > self.proj_max_bars + 5:
                break
            if q["result"] == 0 and i > q["born"]:
                hit_t = h >= q["target"] if q["dir"] == 1 else l <= q["target"]
                hit_i = l <= q["invalid"] if q["dir"] == 1 else h >= q["invalid"]
                if hit_i:
                    q["result"], q["closed"] = 2, i
                elif hit_t:
                    q["result"], q["closed"] = 1, i
                elif i - q["born"] >= self.proj_max_bars:
                    q["result"], q["closed"] = 3, i
        if turn_long or turn_short:
            up, dn = self.nearest_targets()
            d = 1 if turn_long else -1
            tgt = up if d == 1 else dn
            if tgt is not None:
                inv = self.invalidation_for(d, tgt, dn if d == 1 else up)
                q = {"dir": d, "entry": c, "target": tgt, "invalid": inv, "born": i, "time": t_ms,
                     "score": score, "result": 0, "rr": abs(tgt - c) / max(abs(c - inv), 1e-9)}
                self.projs.append(q)
                self.all_projs.append(q)
        while len(self.projs) > self.stats_events:
            self.projs.pop(0)
        for r in reversed(self.paths):
            if i - r["born"] > 730:
                break
            if r["born"] < i <= r["deadline"]:
                if r["sweep"] is not None and not r["swept"]:
                    if (r["dir"] == 1 and l <= r["sweep"]) or (r["dir"] == -1 and h >= r["sweep"]):
                        r["swept"] = True
                if not r["tgt_hit"] and ((r["dir"] == 1 and h >= r["target"]) or (r["dir"] == -1 and l <= r["target"])):
                    r["tgt_hit"], r["in_order"] = True, r["swept"]
                if not r["mir_hit"] and ((r["dir"] == 1 and l <= r["mirror"]) or (r["dir"] == -1 and h >= r["mirror"])):
                    r["mir_hit"] = True
        if in_window and i % self.path_every == 0:
            pdir, prim, sw, n1, n2 = self.path_scenario()
            if pdir != 0 and prim is not None:
                dist = abs(prim - c)
                self.paths.append({"dir": pdir, "target": prim, "mirror": c - pdir * dist, "sweep": sw, "born": i,
                                   "deadline": i + max(4, int(round(1.5 * (n1 + n2)))), "swept": False,
                                   "tgt_hit": False, "mir_hit": False, "in_order": False, "dist_atr": dist / atr})


# ════════════════════════════════════ varianti (PREREG par. 4) ════════════════════════════════════
MMR_BYBIT = 0.005        # default dell'originale (Bybit, primo scaglione)
MMR_BINANCE = 0.004      # Binance USDⓈ-M BTCUSDT/ETHUSDT, scaglione 1 (0-300k USDT), letto il 12/12/2026

VARIANTS = {
    # nome: (kwargs EngineX, usa OI reale, usa delta taker reale)
    "V0": ({}, False, False),
    "A1": ({"abl_magnet": True}, False, False),
    "A2": ({"abl_flow": True}, False, False),
    "A3": ({"abl_sweep": True}, False, False),
    "A4": ({"sweep_max_atr": -1.0}, False, False),
    "D1": ({"use_oi": True}, True, False),
    "D2": ({}, False, True),
    "D3": ({"mmr": MMR_BINANCE}, False, False),
}
# misure su cui ogni variante differisce dall'originale (le altre sono identiche a V0 per costruzione)
MEASURES = {"V0": ("P", "R", "PA", "B"), "A1": ("P", "R"), "A2": ("P", "R"), "A3": ("P", "R"), "A4": ("PA",),
            "D1": ("P", "R", "PA", "B"), "D2": ("P", "R", "PA"), "D3": ("P", "R", "PA", "B")}


def make_engine(variant: str, **extra) -> EngineX:
    kw, _, _ = VARIANTS[variant]
    base = {"mmr": MMR_BYBIT, "use_oi": False}      # originale come su TradingView senza OI: PROXY di volume
    base.update(kw)
    base.update(extra)
    return EngineX(**base)


def run_engine(bars: dict, variant: str, tf_min: int, record_at: dict | None = None, **extra) -> dict:
    """Esegue la variante su tutte le candele. bars: array t (minuto d'inizio), o, h, l, c, v, oi (nan = manca), dlt.
    record_at: {indice candela: chiave} → copia dei livelli dopo quella candela (per il lift). Ritorna un dizionario
    compatto (array numpy + liste) con tutto ciò che serve alle metriche."""
    eng = make_engine(variant, **extra)
    _, use_oi, use_dlt = VARIANTS[variant]
    t, o, h, l, c, v = (bars[k] for k in ("t", "o", "h", "l", "c", "v"))
    n = len(t)
    oi = bars.get("oi")
    dl = bars.get("dlt")
    snaps = {}
    step = eng.step
    for i in range(n):
        oi_i = None
        if use_oi and oi is not None:
            x = oi[i]
            oi_i = float(x) if x == x and x > 0 else None      # OI mancante o ≤ 0 → nessun dato (audit, errore 1)
        d_i = float(dl[i]) if (use_dlt and dl is not None) else None
        step(int(t[i]) * 60000, float(o[i]), float(h[i]), float(l[i]), float(c[i]), float(v[i]), oi_i, d_i)
        if record_at is not None and i in record_at:
            snaps[record_at[i]] = {"c": eng.c[-1], "atr": eng.atr[-1],
                                   "levels": [(L["price"], L["tier"], L["side"]) for L in eng.levels]}
    return pack(eng, snaps, bars, tf_min, variant)


def pack(eng: EngineX, snaps: dict, bars: dict, tf_min: int, variant: str) -> dict:
    nan = float("nan")
    projs = [(q["dir"], q["entry"], q["target"], q["invalid"], q["born"], q["result"], q.get("closed", -1), q["score"])
             for q in eng.all_projs]
    paths = [(r["dir"], r["target"], r["mirror"], nan if r["sweep"] is None else r["sweep"], r["born"], r["deadline"],
              int(r["tgt_hit"]), int(r["mir_hit"]), int(r["in_order"]), r["dist_atr"]) for r in eng.paths]
    events = [(e["side"], e["ref"], e["atr"], e["born"], e["last"], e["result"], e["count"]) for e in eng.all_events]
    return {
        "variant": variant, "tf": tf_min, "t": np.asarray(bars["t"], dtype=np.int64),
        "o": np.asarray(bars["o"], float), "h": np.asarray(bars["h"], float), "l": np.asarray(bars["l"], float),
        "c": np.asarray(bars["c"], float),
        "atr": np.array([nan if a is None else a for a in eng.atr]),
        "pup": np.array(eng.h_pup), "learn_h": eng.learn_h, "bias_thr": eng.bias_thr, "learn_min_mv": eng.learn_min_mv,
        "horizon": eng.horizon, "bounce_atr": eng.bounce_atr, "proj_max_bars": eng.proj_max_bars,
        "projs": np.array(projs, dtype=float).reshape(-1, 8),
        "paths": np.array(paths, dtype=float).reshape(-1, 10),
        "events": np.array(events, dtype=float).reshape(-1, 7),
        "weights": (list(eng.lw), eng.lb), "snaps": snaps,
    }


# ════════════════════════════════════ statistica ════════════════════════════════════
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (nan_(), nan_())
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return mid - half, mid + half


def nan_() -> float:
    return float("nan")


def binom_p_greater(k: int, n: int, p0: float = 0.5) -> float:
    """P(X ≥ k) con X ~ Bin(n, p0): p unilaterale esatto (somma in log per n grandi)."""
    if n == 0:
        return 1.0
    lp, lq = math.log(p0), math.log(1 - p0)
    terms = [math.lgamma(n + 1) - math.lgamma(j + 1) - math.lgamma(n - j + 1) + j * lp + (n - j) * lq for j in range(k, n + 1)]
    if not terms:
        return 0.0
    m = max(terms)
    return min(1.0, math.exp(m) * sum(math.exp(x - m) for x in terms))


def holm(pvals: dict) -> dict:
    """Holm step-down: {chiave: p} → {chiave: p corretto}. m = numero di chiavi."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out, run = {}, 0.0
    for r, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - r) * p))
        out[k] = run
    return out


def block_bootstrap(values: np.ndarray, blocks: np.ndarray, stat, B: int = 2000, seed: int = 7,
                    extra: np.ndarray | None = None) -> np.ndarray:
    """Ricampiona i blocchi (es. settimane) con reinserimento e ricalcola stat(values[, extra]) sui campioni."""
    rng = np.random.default_rng(seed)
    ub, inv = np.unique(blocks, return_inverse=True)
    idx_by = [np.flatnonzero(inv == j) for j in range(len(ub))]
    out = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, len(ub), len(ub))
        ii = np.concatenate([idx_by[j] for j in pick]) if len(pick) else np.array([], int)
        out[b] = stat(values[ii]) if extra is None else stat(values[ii], extra[ii])
    return out


def boot_p_greater(theta: float, boots: np.ndarray, null: float = 0.0) -> float:
    """p unilaterale H0: θ ≤ null, con la distribuzione bootstrap traslata sul nullo."""
    shifted = boots - np.nanmean(boots) + null
    return float((1 + np.sum(shifted >= theta)) / (len(boots) + 1))


def week_of(t_min: np.ndarray) -> np.ndarray:
    return (np.asarray(t_min, dtype=np.int64) + 3 * 1440) // MIN_PER_WEEK      # settimane da lunedì (1970-01-01 è giovedì)


# ════════════════════════════════════ misure (PREREG par. 2) ════════════════════════════════════
def precision_nonoverlap(res: dict, i_from: int, i_to: int) -> dict:
    """Una previsione ogni H candele (i ≡ 0 mod H) nato in [i_from, i_to): direzione di P↑ se |score| ≥ soglia;
    esito = segno di c[i+H] − c[i], escluse le mosse < learn_min_mv × ATR (stessa regola dell'Auto-learn)."""
    H, thr, mv_min = res["learn_h"], res["bias_thr"], res["learn_min_mv"]
    c, atr, pup = res["c"], res["atr"], res["pup"]
    n_all = len(c)
    start = i_from + ((-i_from) % H)
    idx = np.arange(start, min(i_to, n_all - H), H)
    idx = idx[np.isfinite(atr[idx])]
    score = 100.0 * (2.0 * pup[idx] - 1.0)
    act = np.abs(score) >= thr
    mv = c[idx + H] - c[idx]
    big = np.abs(mv) >= mv_min * atr[idx + H]
    sel = idx[act & big]
    ok = ((pup[sel] > 0.5) == (c[sel + H] - c[sel] > 0)).astype(float)
    k, n = int(ok.sum()), int(len(ok))
    lo, hi = wilson(k, n)
    return {"n": n, "k": k, "prec": k / n if n else nan_(), "lo": lo, "hi": hi, "p": binom_p_greater(k, n),
            "idx": sel, "ok": ok, "n_grid": int(len(idx)), "n_active": int(act.sum())}


def projection_r(res: dict, i_from: int, i_to: int, fee: float = FEE) -> dict:
    """R di ogni proiezione nata in [i_from, i_to) e chiusa: target (uscita al target), invalidazione (uscita
    all'invalidazione o all'apertura se il prezzo l'ha già superata), scaduta (chiusura). Commissioni su ingresso e
    uscita. R netto = (uscita − ingresso)·dir/rischio − fee·(ingresso + uscita)/rischio."""
    P = res["projs"]
    o, c = res["o"], res["c"]
    if len(P) == 0:
        return {"n": 0, "R": np.array([]), "Rg": np.array([]), "born": np.array([], int), "dir": np.array([]),
                "exit": np.array([]), "closed": np.array([], int), "entry": np.array([]), "result": np.array([], int),
                "target": np.array([]), "invalid": np.array([]), "stuck": 0}
    d, e, tg, inv, born, result, closed = (P[:, j] for j in range(7))
    born = born.astype(int); closed = closed.astype(int); result = result.astype(int)
    T = int(res["proj_max_bars"])
    stuck = int(((born >= i_from) & (born < i_to) & (result == 0) & (born < len(c) - T - 6)).sum())
    m = (born >= i_from) & (born < i_to) & (result > 0)
    d, e, tg, inv, born, result, closed = d[m], e[m], tg[m], inv[m], born[m], result[m], closed[m]
    ex = np.where(result == 1, tg, np.where(result == 2, inv, c[closed]))
    gap = (result == 2) & (((d == 1) & (o[closed] < inv)) | ((d == -1) & (o[closed] > inv)))
    ex = np.where(gap, o[closed], ex)
    risk = np.abs(e - inv)
    Rg = d * (ex - e) / risk
    R = Rg - fee * (e + ex) / risk
    return {"n": int(len(R)), "R": R, "Rg": Rg, "born": born, "dir": d, "exit": ex, "closed": closed,
            "entry": e, "result": result, "target": tg, "invalid": inv, "stuck": stuck}


def mirror_r(res: dict, rr: dict, fee: float = FEE) -> np.ndarray:
    """R netto della proiezione SPECULARE (stesso ingresso, direzione opposta, target e invalidazione riflessi
    rispetto all'ingresso), con le stesse regole: invalidazione controllata prima del target, scadenza a
    proj_max_bars, uscita all'apertura se il prezzo ha già superato l'invalidazione. Serve al placebo di direzione."""
    o, h, l, c = res["o"], res["h"], res["l"], res["c"]
    T = int(res["proj_max_bars"])
    n = len(c)
    out = np.full(rr["n"], np.nan)
    for q in range(rr["n"]):
        b, d, e = int(rr["born"][q]), -rr["dir"][q], rr["entry"][q]
        tg, inv = 2 * e - rr["target"][q], 2 * e - rr["invalid"][q]
        k_end = min(n - 1, b + T)
        if k_end <= b:
            continue
        hh, ll = h[b + 1:k_end + 1], l[b + 1:k_end + 1]
        hit_i = (ll <= inv) if d == 1 else (hh >= inv)
        hit_t = (hh >= tg) if d == 1 else (ll <= tg)
        fi = np.flatnonzero(hit_i); ft = np.flatnonzero(hit_t)
        ki = fi[0] if len(fi) else 10**9
        kt = ft[0] if len(ft) else 10**9
        if ki == 10**9 and kt == 10**9:
            if b + T > n - 1:
                continue                                    # non concluso alla fine dei dati
            k, ex = b + T, c[b + T]
        elif ki <= kt:
            k = b + 1 + ki
            ex = inv
            if (d == 1 and o[k] < inv) or (d == -1 and o[k] > inv):
                ex = o[k]
        else:
            k, ex = b + 1 + kt, tg
        risk = abs(e - inv)
        out[q] = d * (ex - e) / risk - fee * (e + ex) / risk
    return out


def path_stats(res: dict, i_from: int, i_to: int) -> dict:
    """Scenari del percorso nati in [i_from, i_to) e conclusi (scadenza < ultima candela): target raggiunto contro
    scenario opposto alla stessa distanza (come summarize_paths dell'originale)."""
    Q = res["paths"]
    last = len(res["c"]) - 1
    if len(Q) == 0:
        return {"n": 0}
    born, dl = Q[:, 4].astype(int), Q[:, 5].astype(int)
    m = (born >= i_from) & (born < i_to) & (dl < last)
    hit, mir = Q[m, 6], Q[m, 7]
    sw = np.isfinite(Q[m, 3])
    return {"n": int(m.sum()), "hit": float(hit.mean()) if m.any() else nan_(), "mir": float(mir.mean()) if m.any() else nan_(),
            "diff": hit - mir, "born": born[m], "n_sweep": int(sw.sum()), "in_order": Q[m, 8][sw]}


def bounce_outcome(c: np.ndarray, side: float, ref: float, atr_e: float, i: int, horizon: int, bounce_atr: float) -> int:
    """Esito di uno sweep con merge_bars = 0 e cascade_atr = 0 (default): 1 BOUNCE, 2 CASCADE, 0 non concluso.
    Stessa regola di Engine.step, valutata dalla candela dello sweep compresa."""
    n = len(c)
    for k in range(i, min(n, i + horizon + 1)):
        rec = (c[k] - ref) if side == 1 else (ref - c[k])
        if rec >= bounce_atr * atr_e:
            return 1
        if k - i >= horizon:
            return 1 if rec > 0 else 2
    return 0


def bounce_stats(res: dict, i_from: int, i_to: int, K: int = 20, seed: int = 11, max_tries: int = 1000,
                 win_days: float = 3.0, x_tol: float = 0.10) -> dict:
    """Bounce Rate degli sweep nati in [i_from, i_to) contro la base: per ogni sweep, K tocchi casuali di un livello posto
    alla stessa distanza in ATR dalla chiusura precedente, stesso lato, con la candela del tocco che chiude alla stessa
    distanza dal livello (±x_tol ATR), stessa regola d'esito, su candele entro ±win_days giorni dallo sweep (stesso regime
    di volatilità; escluse le candele a ≤ horizon dallo sweep). La base misura quindi il movimento DOPO la chiusura della
    candela dello sweep, l'unico negoziabile."""
    E = res["events"]
    c, h, l, atr = res["c"], res["h"], res["l"], res["atr"]
    H, ba = int(res["horizon"]), float(res["bounce_atr"])
    if len(E) == 0:
        return {"n": 0}
    side, ref, ea, born, result = E[:, 0], E[:, 1], E[:, 2], E[:, 3].astype(int), E[:, 5].astype(int)
    m = (born >= i_from) & (born < i_to) & (result > 0) & (born >= 1)
    side, ref, ea, born, result = side[m], ref[m], ea[m], born[m], result[m]
    rng = np.random.default_rng(seed)
    tf = int(res["tf"])
    W = max(H + 2, int(round(win_days * 1440 / tf)))
    real = (result == 1).astype(float)
    base = np.full(len(born), np.nan)
    for q in range(len(born)):
        dist = max(0.0, side[q] * (c[born[q] - 1] - ref[q]) / ea[q])       # distanza in ATR sotto/sopra la chiusura precedente
        x_real = side[q] * (c[born[q]] - ref[q]) / ea[q]                    # chiusura dello sweep rispetto al livello
        lo_j, hi_j = max(1, born[q] - W), min(len(c) - H - 1, born[q] + W + 1)
        got = []
        for _ in range(max_tries):
            js = rng.integers(lo_j, hi_j, 64)
            js = js[np.abs(js - born[q]) > H]
            aj = atr[js]
            ok = np.isfinite(aj)
            js, aj = js[ok], aj[ok]
            lvl = c[js - 1] - side[q] * dist * aj
            touch = (l[js] <= lvl) if side[q] == 1 else (h[js] >= lvl)
            touch &= np.abs(side[q] * (c[js] - lvl) / aj - x_real) <= x_tol
            for j, lv, a in zip(js[touch], lvl[touch], aj[touch]):
                r = bounce_outcome(c, side[q], lv, a, int(j), H, ba)
                if r:
                    got.append(1.0 if r == 1 else 0.0)
                if len(got) >= K:
                    break
            if len(got) >= K:
                break
        if got:
            base[q] = float(np.mean(got))
    ok = np.isfinite(base)
    return {"n": int(ok.sum()), "br": float(real[ok].mean()) if ok.any() else nan_(),
            "base": float(base[ok].mean()) if ok.any() else nan_(), "diff": real[ok] - base[ok], "born": born[ok],
            "n_no_base": int((~ok).sum())}


def equity_1x(res: dict, rr: dict, t0_idx: int, t1_idx: int | None = None, fee: float = FEE) -> dict:
    """Strategia descrittiva: 10.000 $ a 1x, una proiezione alla volta (le altre si saltano), ingresso alla chiusura del
    segnale, uscita come in projection_r, commissioni per lato. DD giornaliero sul mark-to-market."""
    c, t = res["c"], res["t"]
    n = len(c)
    ret = np.zeros(n)
    busy_until, trades = -1, []
    order = np.argsort(rr["born"], kind="stable")
    for q in order:
        b, cl = int(rr["born"][q]), int(rr["closed"][q])
        if b <= busy_until or b < t0_idx or (t1_idx is not None and b >= t1_idx):
            continue
        d, e, ex = rr["dir"][q], rr["entry"][q], rr["exit"][q]
        px = c[b:cl + 1].copy()
        px[-1] = ex
        r = d * (px[1:] / px[:-1] - 1.0)
        ret[b + 1:cl + 1] += r
        ret[b + 1] -= fee
        ret[cl] -= fee * ex / e
        trades.append(d * (ex / e - 1.0) - fee * (1 + ex / e))
        busy_until = cl
    end = n if t1_idx is None else min(n, max(t1_idx, busy_until + 1))     # fino all'uscita dell'ultimo trade
    eq = 10000.0 * np.cumprod(1.0 + ret[t0_idx:end])
    day = t[t0_idx:end] // 1440
    last_of_day = np.r_[np.flatnonzero(np.diff(day)), len(day) - 1]
    deq = eq[last_of_day]
    dd = float((deq / np.maximum.accumulate(deq) - 1).min()) if len(deq) else nan_()
    tr = np.array(trades)
    years = (t[end - 1] - t[t0_idx]) / (365.25 * 1440)
    cagr = (eq[-1] / 10000.0) ** (1 / years) - 1 if years > 0 else nan_()
    bh = c[t0_idx:end][last_of_day] / c[t0_idx]
    bh_dd = float((bh / np.maximum.accumulate(bh) - 1).min())
    return {"final": float(eq[-1]), "ret": float(eq[-1] / 10000.0 - 1), "dd": dd, "trades": int(len(tr)),
            "wr": float((tr > 0).mean()) if len(tr) else nan_(), "mar": cagr / abs(dd) if dd < 0 else nan_(),
            "bh_final": float(10000.0 * bh[-1]), "bh_dd": bh_dd}


# ════════════════════════════════════ lift sulle liquidazioni reali (PREREG par. 1) ════════════════════════════════════
BIN = 0.0025       # fasce di data/liqsnap (0,25%)
FINE = 100         # punti per fascia nella griglia fine


def zone_cover(zones_rel: list[tuple[float, float]], kmin: int, kmax: int) -> np.ndarray:
    """Quota di ogni fascia k ∈ [kmin, kmax] coperta dall'unione delle zone (intervalli relativi [a, b))."""
    nb = kmax - kmin + 1
    grid = np.zeros(nb * FINE, dtype=bool)
    x0 = kmin * BIN
    dx = BIN / FINE
    for a, b in zones_rel:
        ia = int(math.ceil((a - x0) / dx - 0.5))
        ib = int(math.ceil((b - x0) / dx - 0.5))
        ia, ib = max(ia, 0), min(ib, nb * FINE)
        if ib > ia:
            grid[ia:ib] = True
    return grid.reshape(nb, FINE).mean(axis=1)


def lift_hour(snap: dict, hl_bins: dict, side: int, X: float, zone_atr: float = 0.30, tier: int | None = None) -> tuple[float, float]:
    """Per una fotografia oraria: (nozionale catturato, nozionale atteso se le liquidazioni fossero uniformi nello spazio).
    side 1 = liquidazioni long (sotto il prezzo) contro livelli long dell'Engine; -1 = short sopra contro livelli short.
    hl_bins: {k: (long_usd, short_usd)}. La finestra ±X usa solo fasce intere."""
    c, atr = snap["c"], snap["atr"]
    nk = int(round(X / BIN))
    kmin, kmax = (-nk, -1) if side == 1 else (0, nk - 1)
    half = zone_atr * atr / 2.0
    zones = [((p - half) / c - 1.0, (p + half) / c - 1.0) for p, t, s in snap["levels"]
             if s == side and (tier is None or t == tier)]
    cov = zone_cover(zones, kmin, kmax)
    j = 0 if side == 1 else 1
    notional = np.array([hl_bins.get(k, (0.0, 0.0))[j] for k in range(kmin, kmax + 1)])
    N = notional.sum()
    return float((notional * cov).sum()), float(N * cov.mean())


LIFT_NK = 40       # fasce per lato precalcolate (±10%, la finestra più larga)


def snap_arrays(snap: dict, hl_bins: dict, zone_atr: float = 0.30) -> tuple[np.ndarray, np.ndarray]:
    """Per una fotografia: copertura delle zone (2 lati × 4 gruppi di leva [tutte, 25x, 50x, 100x] × LIFT_NK fasce,
    ordinate dalla più vicina al prezzo alla più lontana) e nozionale reale (2 lati × LIFT_NK) nello stesso ordine.
    Lato 0 = long (sotto il prezzo), 1 = short (sopra). Con la finestra ±X si usano le prime X/0,25% fasce."""
    cov = np.zeros((2, 4, LIFT_NK))
    nott = np.zeros((2, LIFT_NK))
    c, atr = snap["c"], snap["atr"]
    half = zone_atr * atr / 2.0
    for si, side in enumerate((1, -1)):
        kmin, kmax = (-LIFT_NK, -1) if side == 1 else (0, LIFT_NK - 1)
        for gi, tier in enumerate((None, 1, 2, 3)):
            zones = [((p - half) / c - 1.0, (p + half) / c - 1.0) for p, t, s in snap["levels"]
                     if s == side and (tier is None or t == tier)]
            cv = zone_cover(zones, kmin, kmax)
            cov[si, gi] = cv[::-1] if side == 1 else cv
        j = 0 if side == 1 else 1
        nv = np.array([hl_bins.get(k, (0.0, 0.0))[j] for k in range(kmin, kmax + 1)])
        nott[si] = nv[::-1] if side == 1 else nv
    return cov, nott


def lift_parts(cov: np.ndarray, nott: np.ndarray, X: float, sides: tuple, group: int) -> tuple[float, float]:
    """(catturato, atteso) di una fotografia con coperture e nozionali da snap_arrays (stessa definizione di lift_hour)."""
    nk = int(round(X / BIN))
    cap = exp_ = 0.0
    for si in sides:
        cv, nv = cov[si, group, :nk], nott[si, :nk]
        cap += float((nv * cv).sum())
        exp_ += float(nv.sum() * cv.mean())
    return cap, exp_


def lift_aggregate(cap: np.ndarray, exp_: np.ndarray, days: np.ndarray, B: int = 2000, seed: int = 5) -> dict:
    lift = cap.sum() / exp_.sum() if exp_.sum() > 0 else nan_()
    ud, inv = np.unique(days, return_inverse=True)
    cd = np.bincount(inv, weights=cap); ed = np.bincount(inv, weights=exp_)
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        pick = rng.integers(0, len(ud), len(ud))
        den = ed[pick].sum()
        bs.append(cd[pick].sum() / den if den > 0 else np.nan)
    bs = np.array(bs)
    return {"lift": float(lift), "lo": float(np.nanpercentile(bs, 2.5)), "hi": float(np.nanpercentile(bs, 97.5)),
            "hours": int(len(cap)), "days": int(len(ud))}


# ════════════════════════════════════ dati sintetici (test di onestà, tempi) ════════════════════════════════════
def synthetic_bars(n_bars: int, tf: int = 5, seed: int = 1, p0: float = 30000.0) -> dict:
    """Passeggiata aleatoria a 1 minuto aggregata a tf minuti: nessuna informazione sul futuro per costruzione.
    Prezzo martingala (log-incrementi con correzione −σ²/2), volatilità a regimi lenti, massimi e minimi di ogni
    minuto estratti dal ponte browniano (percorso continuo: un livello toccato è attraversato davvero, quindi
    l'uscita al prezzo dello stop o del target non regala lo scavalcamento), volume legato a |rendimento| (come nei
    dati veri), quota taker e OI casuali."""
    rng = np.random.default_rng(seed)
    m = n_bars * tf
    lr = np.cumsum(rng.normal(0, 0.002, m))
    sig = 0.0006 * np.clip(np.exp(lr - lr.mean()), 0.3, 3.0)          # volatilità a regimi lenti
    x = rng.normal(0, 1, m) * sig - 0.5 * sig ** 2                     # E[exp(x)] = 1: martingala
    lp = np.log(p0) + np.cumsum(x)
    px = np.exp(lp)
    prev = np.r_[p0, px[:-1]]
    up = 0.5 * (x + np.sqrt(x ** 2 - 2 * sig ** 2 * np.log(rng.random(m))))     # massimo del ponte browniano
    dn = 0.5 * (x - np.sqrt(x ** 2 - 2 * sig ** 2 * np.log(rng.random(m))))     # minimo del ponte browniano
    hi = prev * np.exp(up)
    lo = prev * np.exp(dn)
    vol = 10.0 * rng.lognormal(0, 0.5, m) * (1 + 300 * np.abs(x))
    tb = np.clip(rng.normal(0.5, 0.05, m), 0.05, 0.95)
    k = lambda a: a.reshape(n_bars, tf)
    o = k(prev)[:, 0]; c = k(px)[:, -1]
    h = k(hi).max(axis=1); l = k(lo).min(axis=1)
    v = k(vol).sum(axis=1)
    qv = k(vol * px).sum(axis=1)
    tbq = k(vol * px * tb).sum(axis=1)
    tbv = k(vol * tb).sum(axis=1)
    oi = 50000.0 * np.exp(np.cumsum(rng.normal(0, 0.002, n_bars)))
    t0 = 26_000_000 - (26_000_000 % tf)          # minuti dall'epoca (~2019), allineati
    t = t0 + tf * np.arange(n_bars, dtype=np.int64)
    dlt = v * np.where(qv > 0, 2 * tbq / qv - 1, 0.0)
    return {"t": t, "o": o, "h": h, "l": l, "c": c, "v": v, "qv": qv, "tbv": tbv, "tbq": tbq, "oi": oi, "dlt": dlt}
