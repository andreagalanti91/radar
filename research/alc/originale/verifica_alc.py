#!/usr/bin/env python3
"""
ALC Ultimate — verifica incrociata con dati reali Bybit
=======================================================

Due modalità:

  snapshot  Scarica da Bybit le stesse candele (e l'open interest) che TradingView mostra per
            BYBIT:BTCUSDT.P, esegue lo stesso motore dell'indicatore Pine (stesse regole, stessi
            default) e stampa il pannello. Confronta i numeri con il pannello su TradingView:
            se coincidono, l'indicatore calcola esattamente quello che deve.

              python3 verifica_alc.py snapshot
              python3 verifica_alc.py snapshot --at "2026-12-11 21:30" --tz Europe/Rome
              python3 verifica_alc.py snapshot --data proxy        # come "PROXY" su TradingView

  live      Resta collegato al feed pubblico Bybit delle LIQUIDAZIONI REALI (allLiquidation) e
            delle candele a 5 minuti. Per ogni liquidazione reale misura se il prezzo si trovava su
            una fascia stimata dall'indicatore, e per ogni candela confronta gli sweep stimati con le
            liquidazioni avvenute davvero. Ogni N minuti stampa un report e salva i CSV.

              pip install websockets
              python3 verifica_alc.py live --report-min 30

  forecast  Previsione a 2 giorni per più crypto (perpetual Bybit, candele 1h): scenario del percorso,
            probabilità di salita, forchetta storica a 48h e storico del modello su ogni asset.

              python3 verifica_alc.py forecast
              python3 verifica_alc.py forecast --symbols BTCUSDT,ETHUSDT,SOLUSDT --hours 48

  backtest  Esegue il modulo Bias & projection su molti mesi di dati Bybit e misura quante proiezioni
            hanno raggiunto il target prima dell'invalidazione (hit rate, R:R, aspettativa in R).

              python3 verifica_alc.py backtest --bars 30000

Richiede Python 3.9+. 'snapshot' usa solo la libreria standard; 'live' richiede 'websockets'.
Eseguilo da un server da cui Bybit è raggiungibile (Bybit blocca alcune regioni, es. gli USA).
Solo dati pubblici: nessuna chiave API.
"""
import argparse
import asyncio
import csv
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://api.bybit.com"
WS_URL = "wss://stream.bybit.com/v5/public/linear"
INTERVAL_MS = 5 * 60 * 1000
KLINE_INTERVAL = "5"
OI_INTERVAL = "5min"
_INTERVALS = {5: ("5", "5min"), 15: ("15", "15min"), 30: ("30", "30min"), 60: ("60", "1h"), 240: ("240", "4h")}


def set_interval(minutes):
    """Timeframe delle candele (minuti): 5, 15, 30, 60 o 240."""
    global INTERVAL_MS, KLINE_INTERVAL, OI_INTERVAL
    if minutes not in _INTERVALS:
        raise SystemExit(f"Timeframe non supportato: {minutes}. Usa uno tra {sorted(_INTERVALS)}")
    INTERVAL_MS = minutes * 60 * 1000
    KLINE_INTERVAL, OI_INTERVAL = _INTERVALS[minutes]
TIER_NAMES = ["10x", "25x", "50x", "100x"]
TIER_LEV = [10.0, 25.0, 50.0, 100.0]


# ════════════════════════════════════ REST (Bybit v5, public) ════════════════════════════════════
def bybit_get(path, params, retries=4):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    last_err = None
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "alc-verifier/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read().decode())
            if d.get("retCode") != 0:
                raise RuntimeError(f"Bybit retCode {d.get('retCode')}: {d.get('retMsg')}")
            return d["result"]
        except Exception as e:  # network hiccup or rate limit: back off and retry
            last_err = e
            time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"Richiesta fallita {url}: {last_err}")


def fetch_klines(symbol, n, end_ms):
    """Ultime n candele 5m CHIUSE con start + 5min <= end_ms, in ordine cronologico."""
    rows = {}
    end = end_ms - INTERVAL_MS  # last bar that is fully closed at end_ms starts at or before this
    while len(rows) < n:
        res = bybit_get("/v5/market/kline", {"category": "linear", "symbol": symbol, "interval": KLINE_INTERVAL,
                                             "end": end, "limit": 1000})
        lst = res.get("list") or []
        if not lst:
            break
        for k in lst:
            st = int(k[0])
            if st + INTERVAL_MS <= end_ms:
                rows[st] = (st, float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5]))
        oldest = min(int(k[0]) for k in lst)
        if oldest - 1 >= end:
            break
        end = oldest - 1
    out = sorted(rows.values())
    return out[-n:]


def fetch_oi(symbol, start_ms, end_ms):
    """Open interest 5min {timestamp_ms: oi} tra start e end."""
    out = {}
    cursor = None
    for _ in range(200):
        p = {"category": "linear", "symbol": symbol, "intervalTime": OI_INTERVAL,
             "startTime": start_ms, "endTime": end_ms, "limit": 200}
        if cursor:
            p["cursor"] = cursor
        res = bybit_get("/v5/market/open-interest", p)
        for r in res.get("list") or []:
            out[int(r["timestamp"])] = float(r["openInterest"])
        cursor = res.get("nextPageCursor")
        if not cursor or not res.get("list"):
            break
    return out


def fetch_mmr(symbol):
    """MMR del primo scaglione di rischio (quello delle posizioni normali)."""
    try:
        res = bybit_get("/v5/market/risk-limit", {"category": "linear", "symbol": symbol})
        lst = res.get("list") or []
        if not lst:
            return None, None
        first = min(lst, key=lambda x: float(x.get("riskLimitValue", 0) or 0))
        raw = float(first["maintenanceMargin"])
        mmr = raw / 100.0 if raw > 0.05 else raw  # accept both "0.005" and "0.5" (percent) formats
        return mmr, first
    except Exception as e:
        print(f"  (MMR non letto da Bybit: {e}; uso 0,5%)")
        return None, None


def oi_for_bar(oi_map, start_ms):
    """OI di fine candela (timestamp = start + 5min); se manca, quello di inizio candela."""
    v = oi_map.get(start_ms + INTERVAL_MS)
    return v if v is not None else oi_map.get(start_ms)


# ════════════════════════════════════ ENGINE (port 1:1 of the Pine script) ════════════════════════════════════
class Engine:
    """Stesse regole e stessi default di ALC_Ultimate.pine (v2.2, preset Custom)."""

    def __init__(self, mmr=0.005, tiers_on=(False, True, True, True), tier_mult=(1.0, 1.0, 1.0, 1.0),
                 use_oi=True, vol_len=50, spike=1.5, piv=5, piv_boost=1.5, weight_cap=6.0,
                 max_per_tier=20, drop_rule="Oldest", max_age=1500, zone_atr=0.30, min_cluster_n=3,
                 min_cluster_w=0.0, imb_atr=15.0, atr_len=14, regime_len=300, sweep_by="Wick",
                 bounce_atr=0.50, horizon=5, cascade_atr=0.0, merge_bars=0, min_event_w=0.0,
                 stats_events=50, cvd_len=50, cvd_thr=5.0, w_magnet=0.50, w_flow=0.25, w_sweep=0.25,
                 bias_thr=20, sweep_decay=20, min_inv_atr=0.5, proj_max_bars=100,
                 auto_learn=True, learn_h=12, learn_rate=0.05, learn_min_mv=0.25,
                 path_speed=0.35, sweep_max_atr=4.0, path_every=6):
        self.__dict__.update(locals())
        del self.__dict__["self"]
        self.o, self.h, self.l, self.c, self.v, self.oi, self.t = [], [], [], [], [], [], []
        self.tr, self.atr, self.drv, self.delta = [], [], [], []
        self.levels = []              # dict(price, weight, tier, side, born, chk)
        self.tier_cnt = [0, 0, 0, 0]
        self.bnd = [None, None]       # highest long-liq level, lowest short-liq level
        self.events = []              # dict(side, count, weight, pw, ref, atr, born, last, result)
        self.last_ev = {1: None, -1: None}
        self.use_oi_now = False
        self.last_sweep = {"long_n": 0, "short_n": 0, "long_w": 0.0, "short_w": 0.0}
        self.last_res_sign, self.last_res_bar = 0, None
        self.prev_dir, self.score, self.bias_dir = 0, 0.0, 0
        self.projs = []        # rolling sample (same size as the panel's Bias Hit Rate)
        self.all_projs = []    # every projection, for the backtest report
        self.lw = [2.0 * w_magnet, 2.0 * w_flow, 2.0 * w_sweep]
        self.lb, self.n_learn, self.acc_n, self.acc_ok = 0.0, 0, 0, 0
        self.h_mag, self.h_flow, self.h_sw, self.h_pup = [], [], [], []
        self.p_up = 0.5
        self.paths = []        # every saved path scenario (for the backtest)
        self.mag = (0.0, 0.0)

    # ---- helpers mirroring ta.* --------------------------------------------------------------
    @staticmethod
    def _sma(arr, n):
        if len(arr) < n:
            return None
        return sum(arr[-n:]) / n

    def _percentrank(self, arr, n):
        if len(arr) < n + 1 or arr[-1] is None or any(x is None for x in arr[-n - 1:]):
            return None
        cur = arr[-1]
        return 100.0 * sum(1 for x in arr[-n - 1:-1] if x <= cur) / n

    def _push_level(self, p, w, t, s, born, i):
        self.levels.append({"price": p, "weight": w, "tier": t, "side": s, "born": born, "chk": i})
        k = 0 if s == 1 else 1
        b = self.bnd[k]
        self.bnd[k] = p if b is None else (max(b, p) if s == 1 else min(b, p))
        self.tier_cnt[t] += 1
        if self.tier_cnt[t] > self.max_per_tier:
            ri = -1
            if self.drop_rule == "Oldest":
                for j, L in enumerate(self.levels):
                    if L["tier"] == t:
                        ri = j
                        break
            else:
                ww = 1e20
                for j, L in enumerate(self.levels):
                    if L["tier"] == t and L["weight"] < ww:
                        ww, ri = L["weight"], j
            if ri >= 0:
                del self.levels[ri]
                self.tier_cnt[t] -= 1

    def _add_anchor(self, entry, w, lshare, born, i, low_after=None, high_after=None):
        wc = min(w, self.weight_cap)
        for t in range(4):
            if self.tiers_on[t] and self.tier_mult[t] > 0:
                lev, m = TIER_LEV[t], self.tier_mult[t]
                pL = entry * (1.0 - 1.0 / lev) / (1.0 - self.mmr)
                pS = entry * (1.0 + 1.0 / lev) / (1.0 + self.mmr)
                if low_after is None or pL < low_after:
                    self._push_level(pL, wc * m * lshare, t, 1, born, i)
                if high_after is None or pS > high_after:
                    self._push_level(pS, wc * m * (1.0 - lshare), t, -1, born, i)

    # ---- one closed bar ------------------------------------------------------------------------
    def step(self, t_ms, o, h, l, c, v, oi):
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
        # open interest driver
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

        # 5) bias & projection (same order as the Pine script)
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
        wsum = self.w_magnet + self.w_flow + self.w_sweep
        score_fixed = 100.0 * (self.w_magnet * magnet + self.w_flow * flow + self.w_sweep * sweep_c) / wsum if wsum > 0 else 0.0
        # Auto-learn: online logistic regression, same update as the Pine script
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
        # path scenarios: score the open ones, then save the current one every `path_every` bars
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

    def _clusters(self):
        c, atr = self.c[-1], self.atr[-1]
        cwid = self.zone_atr * atr
        out = []
        for side in (1, -1):
            pts = sorted((L["price"], L["weight"], L["tier"]) for L in self.levels if L["side"] == side)
            g = []
            for p, w, t in pts:
                if g and p - g[-1][0] > cwid:
                    out.append(g)
                    g = []
                g.append((p, w, t))
            if g:
                out.append(g)
        return [(sum(p * w for p, w, _ in g) / sum(w for _, w, _ in g), sum(w for _, w, _ in g), len(g)) for g in out]

    def nearest_targets(self, heavy=False):
        c, atr = self.c[-1], self.atr[-1]
        cl = self._clusters() if self.levels and atr is not None else []
        if not cl:
            return (None, None, None, None) if heavy else (None, None)
        need_n = min(self.min_cluster_n, max(x[2] for x in cl))
        sig = [x for x in cl if x[2] >= need_n and x[1] >= self.min_cluster_w]
        up = min((x[0] for x in sig if x[0] > c), default=None)
        dn = max((x[0] for x in sig if x[0] < c), default=None)
        if not heavy:
            return up, dn
        rng = self.imb_atr * atr
        hu = max(((x[1], x[0]) for x in sig if x[0] > c and x[0] - c <= rng), default=(0, None))[1]
        hd = max(((x[1], x[0]) for x in sig if x[0] < c and c - x[0] <= rng), default=(0, None))[1]
        return up, dn, hu, hd

    def path_scenario(self):
        """Stesse regole del percorso tratteggiato: (dir, target, sweep, n1, n2)."""
        mA, mB = self.mag
        c, atr = self.c[-1], self.atr[-1]
        if mA + mB <= 0 or atr is None:
            return 0, None, None, 0, 0
        u, d, hu, hd = self.nearest_targets(heavy=True)
        pdir = 1 if mA >= mB else -1
        prim = (hu if hu is not None else u) if pdir == 1 else (hd if hd is not None else d)
        opp = d if pdir == 1 else u
        vs = sum(self.v[-self.cvd_len:]) if len(self.v) >= self.cvd_len else 0.0
        ratio = sum(self.delta[-self.cvd_len:]) / vs if vs > 0 else 0.0
        cvd = "LONG" if ratio > self.cvd_thr / 100 else "SHORT" if ratio < -self.cvd_thr / 100 else "NEUTRAL"
        flow_opp = (pdir == 1 and cvd == "SHORT") or (pdir == -1 and cvd == "LONG") or \
                   (self.auto_learn and ((pdir == 1 and self.p_up < 0.45) or (pdir == -1 and self.p_up > 0.55)))
        if prim is None:
            return 0, None, None, 0, 0
        spd = max(self.path_speed * atr, 1e-9)
        y0, sw, n1 = c, None, 0
        if opp is not None and abs(c - opp) <= self.sweep_max_atr * atr and flow_opp:
            sw = opp - pdir * self.zone_atr * atr / 2.0
            n1 = max(2, min(200, int(round(abs(sw - c) / spd))))
            y0 = sw
        n2 = max(2, min(480 - n1, int(round(abs(prim - y0) / spd))))
        return pdir, prim, sw, n1, n2

    def invalidation_for(self, d, tgt, opp):
        c, atr = self.c[-1], self.atr[-1]
        d_t = abs(tgt - c)
        d_o = d_t if opp is None else min(abs(c - opp), d_t)
        d_o = max(d_o, self.min_inv_atr * atr)
        return c - d * d_o

    # ---- dashboard -----------------------------------------------------------------------------
    def in_zone(self, price, side):
        """True se 'price' cade dentro una fascia attiva del lato indicato (1 long, -1 short)."""
        atr = self.atr[-1]
        if atr is None:
            return False, None
        half = self.zone_atr * atr / 2.0
        best = None
        for L in self.levels:
            if L["side"] == side:
                d = abs(price - L["price"])
                if best is None or d < best[0]:
                    best = (d, L)
        if best is None:
            return False, None
        return best[0] <= half, (best[0] / atr, best[1])

    def panel(self):
        c, atr = self.c[-1], self.atr[-1]
        tier_count = [0, 0, 0, 0]
        n_long = n_short = 0
        w_above = w_below = 0.0
        imb_r = self.imb_atr * atr
        for L in self.levels:
            tier_count[L["tier"]] += 1
            if L["side"] == 1:
                n_long += 1
            else:
                n_short += 1
            if L["price"] > c and L["price"] - c <= imb_r:
                w_above += L["weight"]
            if L["price"] < c and c - L["price"] <= imb_r:
                w_below += L["weight"]
        # clusters: overlapping zones of the same side (gap between neighbours <= zone width)
        cwid = self.zone_atr * atr
        clusters = []
        for side in (1, -1):
            pts = sorted((L["price"], L["weight"], L["tier"]) for L in self.levels if L["side"] == side)
            g = []
            for p, w, t in pts:
                if g and p - g[-1][0] > cwid:
                    clusters.append(g)
                    g = []
                g.append((p, w, t))
            if g:
                clusters.append(g)
        cl = [(sum(p * w for p, w, _ in g) / sum(w for _, w, _ in g), sum(w for _, w, _ in g), len(g)) for g in clusters]
        near = near_below = None
        if cl:
            need_n = min(self.min_cluster_n, max(x[2] for x in cl))
            sig = [x for x in cl if x[2] >= need_n and x[1] >= self.min_cluster_w]
            if sig:
                near = min(sig, key=lambda x: abs(x[0] - c))
                below = [x for x in sig if x[0] < c]
                near_below = max(below, key=lambda x: x[0]) if below else None
        r = w_above / max(w_below, 1e-9)
        if w_above + w_below <= 0:
            imb = "—"
        else:
            imb = ("▲▲ BULLISH" if r >= 2.0 else "▲ BULLISH" if r >= 1.25 else
                   "▼▼ BEARISH" if r <= 0.5 else "▼ BEARISH" if r <= 0.8 else "◆ NEUTRAL")
        if len(self.v) >= self.cvd_len and sum(self.v[-self.cvd_len:]) > 0:
            ratio = sum(self.delta[-self.cvd_len:]) / sum(self.v[-self.cvd_len:])
        else:
            ratio = 0.0
        cvd = "LONG" if ratio > self.cvd_thr / 100 else "SHORT" if ratio < -self.cvd_thr / 100 else "NEUTRAL"
        nb = sum(1 for e in self.events if e["result"] == 1)
        nc = sum(1 for e in self.events if e["result"] == 2)
        npend = sum(1 for e in self.events if e["result"] == 0)
        rk = self._atr_rank
        regime = "—" if rk is None else "EXTREME" if rk >= 95 else "HIGH" if rk >= 80 else "LOW" if rk <= 20 else "NORMAL"
        return {
            "close": c, "atr": atr, "tiers": tier_count, "active": len(self.levels),
            "long": n_long, "short": n_short,
            "nearest": None if near is None else {"price": near[0], "atr_dist": abs(near[0] - c) / atr,
                                                   "levels": near[2], "weight": near[1]},
            "nearest_below": None if near_below is None else near_below[0],
            "imbalance": imb, "imb_ratio": r, "cvd": cvd, "cvd_ratio": ratio,
            "bounce": nb, "cascade": nc, "pending": npend,
            "data": "OI" if self.use_oi_now else "PROXY", "regime": regime,
            "score": self.score, "bias_dir": self.bias_dir,
        }


def print_panel(p, eng, when):
    print()
    print("┌──────────────────── ALC Ultimate (verifica) ────────────────────┐")
    print(f"  Candela chiusa:  {when}   close {p['close']:.1f}   ATR {p['atr']:.1f}")
    for t in range(4):
        print(f"  ● {TIER_NAMES[t]:<5} {p['tiers'][t]:>4}")
    print(f"  Active          {p['active']:>4}")
    print(f"  Long / Short    {p['long']} / {p['short']}")
    print("  HTF Levels      OFF")
    if p["nearest"]:
        n = p["nearest"]
        print(f"  Nearest Cluster {n['atr_dist']:.1f} ATR   (a {n['price']:.1f})")
        print(f"  Cluster Density {n['levels']}L / {n['weight']:.1f}W")
    else:
        print("  Nearest Cluster —")
    print(f"  Liq Imbalance   {p['imbalance']}   (sopra/sotto = {p['imb_ratio']:.2f})")
    print(f"  CVD Bias        {p['cvd']}   ({100 * p['cvd_ratio']:+.1f}% del volume)")
    res = p["bounce"] + p["cascade"]
    br = f"{100 * p['bounce'] / res:.1f}% ({res} events)" if res else "— (0 events)"
    print(f"  Bounce Rate     {br}   + {p['pending']} PENDING")
    print(f"  Data / Regime   {p['data']} | {p['regime']}")
    print(f"  Zones: ATRx{eng.zone_atr:g}   Piv: {eng.piv}")
    if p["nearest_below"]:
        print(f"  Etichetta grigia sulla scala prezzi: {p['nearest_below']:.1f}")
    bd = p["bias_dir"]
    print(f"  Bias            {'▲ LONG' if bd == 1 else '▼ SHORT' if bd == -1 else '◆ NEUTRAL'} {p['score']:+.0f}")
    if bd != 0:
        up, dn = eng.nearest_targets()
        tgt = up if bd == 1 else dn
        if tgt is not None:
            inv = eng.invalidation_for(bd, tgt, dn if bd == 1 else up)
            print(f"  Target          {tgt:.1f} ({abs(tgt - p['close']) / p['atr']:.1f} ATR)   Invalidation {inv:.1f}")
    ph = sum(1 for q in eng.projs if q["result"] == 1)
    pf = sum(1 for q in eng.projs if q["result"] == 2)
    px = sum(1 for q in eng.projs if q["result"] == 3)
    print(f"  Bias Hit Rate   {100 * ph / (ph + pf):.1f}% ({ph}/{ph + pf}) · {px} exp" if ph + pf else "  Bias Hit Rate   — (0)")
    if eng.auto_learn:
        acc = f"{100 * eng.acc_ok / eng.acc_n:.1f}% ({eng.acc_n})" if eng.acc_n else "—"
        print(f"  Auto-learn      P↑ {100 * eng.p_up:.0f}% · acc {acc}")
        print(f"  Learned weights M {eng.lw[0]:+.2f} · F {eng.lw[1]:+.2f} · S {eng.lw[2]:+.2f}")
    print("└──────────────────────────────────────────────────────────────────┘")
    print("  Sweep Log (ultime 50 candele, max 6):")
    shown = 0
    last_i = len(eng.c) - 1
    for e in reversed(eng.events):
        if last_i - e["born"] > 50 or shown >= 6:
            break
        res_txt = ["PENDING", "BOUNCE", "CASCADE"][e["result"]]
        side = "▼ LONG " if e["side"] == 1 else "▲ SHORT"
        print(f"    {side}  count {e['count']:<3} {res_txt:<8} @ {e['ref']:.1f}  ({fmt_time(e['time'])})")
        shown += 1
    if shown == 0:
        print("    —")


def fmt_time(ms, tz=None):
    d = dt.datetime.fromtimestamp(ms / 1000, tz=dt.timezone.utc)
    if tz:
        d = d.astimezone(tz)
    return d.strftime("%Y-%m-%d %H:%M %Z")


def get_tz(name):
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        print(f"Fuso orario '{name}' non trovato, uso UTC.")
        return None


def build_engine(args, mmr, auto_learn=None):
    al = (getattr(args, "engine", "auto") != "fixed") if auto_learn is None else auto_learn
    return Engine(mmr=mmr, use_oi=(args.data != "proxy"), max_per_tier=args.max_per_tier, auto_learn=al)


def load_history(args, end_ms):
    print(f"Scarico {args.bars} candele 5m di {args.symbol} da Bybit…")
    kl = fetch_klines(args.symbol, args.bars, end_ms)
    if not kl:
        raise SystemExit("Nessuna candela ricevuta da Bybit.")
    oi_map = {}
    if args.data != "proxy":
        print("Scarico l'open interest 5min…")
        oi_map = fetch_oi(args.symbol, kl[0][0], kl[-1][0] + INTERVAL_MS)
        cov = sum(1 for k in kl if oi_for_bar(oi_map, k[0]) is not None)
        print(f"  OI disponibile su {cov}/{len(kl)} candele")
    return kl, oi_map


# ════════════════════════════════════ SNAPSHOT ════════════════════════════════════
def cmd_snapshot(args):
    tz = get_tz(args.tz)
    if args.at:
        local = dt.datetime.strptime(args.at, "%Y-%m-%d %H:%M")
        local = local.replace(tzinfo=tz or dt.timezone.utc)
        end_ms = int(local.timestamp() * 1000)
    else:
        end_ms = int(time.time() * 1000)
    mmr, tier = fetch_mmr(args.symbol)
    if mmr is not None:
        print(f"MMR ufficiale Bybit (primo scaglione): {100 * mmr:.3f}%  — l'indicatore usa 0,5%")
    mmr_used = args.mmr / 100.0 if args.mmr is not None else 0.005
    kl, oi_map = load_history(args, end_ms)
    eng = build_engine(args, mmr_used)
    for st, o, h, l, c, v in kl:
        eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
    p = eng.panel()
    print_panel(p, eng, fmt_time(kl[-1][0] + INTERVAL_MS, tz))
    # levels file for a line-by-line comparison with the chart
    fn = os.path.join(args.out, "livelli_attivi.csv")
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["leva", "lato", "prezzo", "peso", "nato_il"])
        for L in sorted(eng.levels, key=lambda x: -x["price"]):
            w.writerow([TIER_NAMES[L["tier"]], "long (sotto)" if L["side"] == 1 else "short (sopra)",
                        f"{L['price']:.1f}", f"{L['weight']:.2f}", fmt_time(eng.t[L["born"]], tz)])
    print(f"\nLivelli attivi salvati in {fn}")
    print("Confronta questi valori con il pannello su TradingView (stesso simbolo BYBIT:BTCUSDT.P, 5m,")
    print("stessa candela, Data source uguale: OI o PROXY).")


# ════════════════════════════════════ BACKTEST ════════════════════════════════════
def summarize_projs(projs, label):
    done = [q for q in projs if q["result"] in (1, 2)]
    hits = [q for q in done if q["result"] == 1]
    exp_n = sum(1 for q in projs if q["result"] == 3)
    if not done:
        print(f"  {label}: nessuna proiezione conclusa")
        return
    hit_rate = len(hits) / len(done)
    avg_rr = sum(q["rr"] for q in done) / len(done)
    breakeven = sum(1 / (1 + q["rr"]) for q in done) / len(done)
    expectancy = sum(q["rr"] if q["result"] == 1 else -1.0 for q in done) / len(done)
    print(f"  {label}: {len(done)} concluse (+{exp_n} scadute) · hit rate {100 * hit_rate:.1f}% · "
          f"R:R medio 1:{avg_rr:.2f} · pareggio a {100 * breakeven:.1f}% · aspettativa {expectancy:+.2f} R")


def summarize_paths(eng):
    last = len(eng.c) - 1
    done = [r for r in eng.paths if last > r["deadline"]]
    if not done:
        print("  Percorso predittivo: nessuno scenario concluso")
        return
    def line(rs, label):
        if not rs:
            return
        hit = sum(r["tgt_hit"] for r in rs) / len(rs)
        mir = sum(r["mir_hit"] for r in rs) / len(rs)
        dist = sum(r["dist_atr"] for r in rs) / len(rs)
        print(f"    {label}: {len(rs)} scenari · target raggiunto {100 * hit:.1f}% vs scenario opposto {100 * mir:.1f}% "
              f"(distanza media {dist:.1f} ATR) → vantaggio {100 * (hit - mir):+.1f} punti")
    print("  Percorso predittivo (target entro 1,5× il tempo stimato):")
    line(done, "Tutti          ")
    sw = [r for r in done if r["sweep"] is not None]
    line(sw, "Con sweep prima")
    line([r for r in done if r["sweep"] is None], "Diretti        ")
    if sw:
        io = sum(r["in_order"] for r in sw) / len(sw)
        print(f"    Sweep avvenuto prima del target: {100 * io:.1f}% degli scenari con sweep")
    half = len(done) // 2
    line(done[:half], "Prima metà     ")
    line(done[half:], "Seconda metà   ")


def cmd_backtest(args):
    mmr_used = args.mmr / 100.0 if args.mmr is not None else 0.005
    kl, oi_map = load_history(args, int(time.time() * 1000))
    tz = get_tz(args.tz)
    print()
    print(f"══════ BACKTEST proiezioni · {args.symbol} 5m · {fmt_time(kl[0][0], tz)} → {fmt_time(kl[-1][0], tz)} ══════")
    engines = {}
    for name, al in (("AUTO-LEARN", True), ("FIXED WEIGHTS", False)):
        eng = build_engine(args, mmr_used, auto_learn=al)
        for st, o, h, l, c, v in kl:
            eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
        engines[name] = eng
        pr = eng.all_projs
        print(f"\n  ── {name} ──  proiezioni aperte: {len(pr)}")
        if al:
            acc = f"{100 * eng.acc_ok / eng.acc_n:.1f}% su {eng.acc_n} previsioni" if eng.acc_n else "—"
            print(f"  Precisione direzionale fuori campione (orizzonte {eng.learn_h} candele): {acc}")
            print(f"  Pesi appresi: magnete {eng.lw[0]:+.2f} · CVD {eng.lw[1]:+.2f} · sweep {eng.lw[2]:+.2f} · base {eng.lb:+.2f}")
        summarize_projs(pr, "Tutte        ")
        summarize_projs([q for q in pr if q["dir"] == 1], "Solo LONG    ")
        summarize_projs([q for q in pr if q["dir"] == -1], "Solo SHORT   ")
        summarize_projs([q for q in pr if abs(q["score"]) >= 2 * eng.bias_thr], "Bias forte   ")
        half = len(pr) // 2
        summarize_projs(pr[:half], "Prima metà   ")
        summarize_projs(pr[half:], "Seconda metà ")
        summarize_paths(eng)
    eng = engines["AUTO-LEARN"]
    pr = eng.all_projs
    print()
    print("  Lettura: 'aspettativa' > 0 R significa che, entrando a ogni segnale con stop all'invalidazione e")
    print("  target al cluster, in media si guadagna (commissioni escluse). Se è vicina a 0 il bias non ha")
    print("  potere predittivo su questo periodo. Confronta prima e seconda metà: deve tenere in entrambe.")
    fn = os.path.join(args.out, "proiezioni.csv")
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["aperta", "direzione", "score", "ingresso", "target", "invalidazione", "rr", "esito", "candele"])
        for q in pr:
            w.writerow([fmt_time(q["time"], tz), "LONG" if q["dir"] == 1 else "SHORT", f"{q['score']:.0f}",
                        f"{q['entry']:.1f}", f"{q['target']:.1f}", f"{q['invalid']:.1f}", f"{q['rr']:.2f}",
                        ["APERTA", "TARGET", "INVALIDATA", "SCADUTA"][q["result"]],
                        (q.get("closed", len(eng.c) - 1) - q["born"])])
    print(f"  Dettaglio di ogni proiezione in {fn}")


# ════════════════════════════════════ FORECAST (multi-asset, 2 days) ════════════════════════════════════
def path_price_at(c, pdir, prim, sw, n1, n2, t):
    """Prezzo del percorso tratteggiato dopo t candele (stessa curva disegnata su TradingView)."""
    ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * x)
    if sw is not None and n1 > 0:
        if t <= n1:
            return c + (sw - c) * ease(t / n1)
        c, t = sw, t - n1
    return prim if t >= n2 else c + (prim - c) * ease(t / n2)


def cmd_forecast(args):
    set_interval(args.interval)
    horizon = max(2, int(round(args.hours * 60 / args.interval)))
    symbols = [x.strip().upper() for x in args.symbols.split(",") if x.strip()]
    tz = get_tz(args.tz)
    now_ms = int(time.time() * 1000)
    rows = []
    for sym in symbols:
        try:
            mmr, _ = fetch_mmr(sym)
            mmr = mmr if mmr is not None else 0.005
            kl = fetch_klines(sym, args.bars, now_ms)
            if len(kl) < 400:
                print(f"{sym}: storico troppo corto ({len(kl)} candele), salto")
                continue
            oi_map = fetch_oi(sym, kl[0][0], kl[-1][0] + INTERVAL_MS) if args.data != "proxy" else {}
            eng = Engine(mmr=mmr, use_oi=(args.data != "proxy"), auto_learn=True, learn_h=horizon,
                         path_every=max(1, horizon // 4))
            for st, o, h, l, c, v in kl:
                eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
            c, atr = eng.c[-1], eng.atr[-1]
            # historical distribution of moves over the same horizon (independent of the model)
            rets = sorted(eng.c[i + horizon] / eng.c[i] - 1 for i in range(len(eng.c) - horizon))
            q = lambda f: rets[min(len(rets) - 1, int(f * len(rets)))]
            p10, p50, p90 = q(0.10), q(0.50), q(0.90)
            pdir, prim, sw, n1, n2 = eng.path_scenario()
            last = len(eng.c) - 1
            done = [r for r in eng.paths if last > r["deadline"]]
            hit = sum(r["tgt_hit"] for r in done) / len(done) if done else None
            mir = sum(r["mir_hit"] for r in done) / len(done) if done else None
            acc = eng.acc_ok / eng.acc_n if eng.acc_n else None
            eff = eng.acc_n / horizon if eng.acc_n else 0
            path_ok = done and len(done) >= 30 and hit - mir >= 0.05
            model_ok = acc is not None and eff >= 20 and acc >= 0.53
            verdict = "SEGNALE" if path_ok and model_ok else "DEBOLE" if path_ok or model_ok else "SOLO SCENARIO"
            p_at = path_price_at(c, pdir, prim, sw, n1, n2, horizon) if pdir != 0 and prim is not None else None
            rows.append({
                "asset": sym, "price": c, "atr": atr, "p_up": eng.p_up, "score": eng.score,
                "dir": pdir, "sweep": sw, "target": prim, "eta_h": (n1 + n2) * args.interval / 60 if pdir else None,
                "sweep_eta_h": n1 * args.interval / 60 if sw is not None else None, "path_at_h": p_at,
                "p10": c * (1 + p10), "p50": c * (1 + p50), "p90": c * (1 + p90),
                "path_hit": hit, "path_opp": mir, "path_n": len(done), "acc": acc, "acc_eff_n": eff,
                "mmr": mmr, "data": "OI" if eng.use_oi_now else "PROXY", "verdict": verdict,
                "weights": tuple(round(w, 2) for w in eng.lw),
            })
            print(f"  {sym}: ok")
        except Exception as e:
            print(f"  {sym}: errore ({e})")
    if not rows:
        raise SystemExit("Nessuna previsione generata.")
    stamp = dt.datetime.now(tz or dt.timezone.utc).strftime("%Y-%m-%d %H:%M %Z")
    H = args.hours
    print()
    print(f"══════ PREVISIONI {H:g}h · candele {args.interval}m · {stamp} ══════")
    fp = lambda x: "—" if x is None else (f"{x:,.2f}" if x < 100 else f"{x:,.0f}" if x >= 10000 else f"{x:,.1f}")
    for r in rows:
        arrow = "▲" if r["dir"] == 1 else "▼" if r["dir"] == -1 else "◆"
        print(f"\n  {r['asset']}  prezzo {fp(r['price'])}  · dati {r['data']} · MMR {100 * r['mmr']:.2f}%")
        print(f"    Modello: P(su in {H:g}h) {100 * r['p_up']:.0f}%  · score {r['score']:+.0f}")
        if r["dir"] != 0 and r["target"] is not None:
            sc = (f"sweep {fp(r['sweep'])} (~{r['sweep_eta_h']:.0f}h) → " if r["sweep"] is not None else "")
            print(f"    Percorso: {arrow} {sc}target {fp(r['target'])} (~{r['eta_h']:.0f}h) · prezzo previsto a {H:g}h {fp(r['path_at_h'])}")
        else:
            print("    Percorso: nessun cluster utile")
        print(f"    Forchetta storica a {H:g}h: {fp(r['p10'])} – {fp(r['p90'])} (mediana {fp(r['p50'])}; 80% dei casi passati)")
        ph = "—" if r["path_hit"] is None else f"{100 * r['path_hit']:.0f}% vs {100 * r['path_opp']:.0f}% opposto ({r['path_n']})"
        ac = "—" if r["acc"] is None else f"{100 * r['acc']:.1f}% (~{r['acc_eff_n']:.0f} indipendenti)"
        print(f"    Storico su questo asset: percorso {ph} · precisione modello {ac}")
        if r["dir"] != 0:
            agree = (r["dir"] == 1) == (r["p_up"] > 0.5)
            print(f"    Percorso e modello: {'CONCORDI' if agree else 'DISCORDI (scenario meno affidabile)'}")
        print(f"    Verdetto: {r['verdict']}")
    print("\n  SEGNALE = percorso e modello hanno battuto il caso su questo asset; DEBOLE = solo uno dei due;")
    print("  SOLO SCENARIO = nessun vantaggio misurato: usa la forchetta storica, non la direzione.")
    fn = os.path.join(args.out, "previsioni.csv")
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["generata", "asset", "prezzo", "p_su", "direzione", "sweep", "target", "eta_ore", f"prezzo_percorso_{H:g}h",
                    f"p10_{H:g}h", f"p50_{H:g}h", f"p90_{H:g}h", "percorso_hit", "percorso_opposto", "scenari", "precisione",
                    "indipendenti", "dati", "verdetto"])
        for r in rows:
            w.writerow([stamp, r["asset"], r["price"], round(r["p_up"], 3), r["dir"], r["sweep"], r["target"], r["eta_h"],
                        r["path_at_h"], r["p10"], r["p50"], r["p90"], r["path_hit"], r["path_opp"], r["path_n"], r["acc"],
                        round(r["acc_eff_n"]), r["data"], r["verdict"]])
    print(f"  Salvate in {fn}")


# ════════════════════════════════════ LIVE ════════════════════════════════════
class LiveStats:
    def __init__(self):
        self.liqs = []           # per liquidation: dict
        self.samples = {1: [0, 0], -1: [0, 0]}  # side -> [in_zone_count, total]
        self.bars = []           # per closed bar: dict
        self.cur_bar_liq = {1: 0.0, -1: 0.0}
        self.side_check = {"Buy": [0, 0], "Sell": [0, 0]}  # S -> [inferred long, total]


def report(stats, eng, out_dir):
    liqs = stats.liqs
    print("\n════════════ REPORT verifica liquidazioni reali ════════════")
    print(f"  Liquidazioni reali registrate: {len(liqs)}   candele chiuse: {len(stats.bars)}")
    if liqs:
        for side, name in ((1, "LONG"), (-1, "SHORT")):
            sub = [x for x in liqs if x["side"] == side]
            if not sub:
                continue
            notional = sum(x["notional"] for x in sub)
            in_z = sum(x["notional"] for x in sub if x["in_zone"])
            near1 = sum(x["notional"] for x in sub if x["dist_atr"] is not None and x["dist_atr"] <= 1.0)
            s_in, s_tot = stats.samples[side]
            base = s_in / s_tot if s_tot else float("nan")
            hit = in_z / notional if notional else float("nan")
            lift = hit / base if base and base > 0 else float("nan")
            print(f"  {name:5s}: {len(sub)} liquidazioni, {notional:,.0f} USDT")
            print(f"         dentro una fascia stimata: {100 * hit:.1f}% del controvalore"
                  f"   (prezzo dentro una fascia nel {100 * base:.1f}% del tempo → lift {lift:.2f}×)")
            print(f"         entro 1 ATR da un livello stimato: {100 * near1 / notional:.1f}%")
        for k, (lng, tot) in stats.side_check.items():
            if tot:
                print(f"  Campo S='{k}': nel {100 * lng / tot:.0f}% dei casi era una liquidazione LONG (dedotta dal prezzo)")
    if stats.bars:
        sw = [b for b in stats.bars if b["sweep_long"] + b["sweep_short"] > 0]
        nsw = [b for b in stats.bars if b["sweep_long"] + b["sweep_short"] == 0]
        avg = lambda xs: sum(b["liq_long"] + b["liq_short"] for b in xs) / len(xs) if xs else float("nan")
        a_sw, a_nsw = avg(sw), avg(nsw)
        print(f"  Candele con sweep stimato: {len(sw)}  → liquidazioni reali medie {a_sw:,.0f} USDT")
        print(f"  Candele senza sweep:       {len(nsw)}  → liquidazioni reali medie {a_nsw:,.0f} USDT")
        if a_nsw and a_nsw > 0 and not math.isnan(a_sw):
            print(f"  Rapporto: sulle candele con sweep le liquidazioni reali sono {a_sw / a_nsw:.1f}× la norma")
        agree = tot = 0
        for b in sw:
            if b["sweep_long"] > 0 and b["sweep_short"] == 0:
                tot += 1; agree += b["liq_long"] >= b["liq_short"]
            elif b["sweep_short"] > 0 and b["sweep_long"] == 0:
                tot += 1; agree += b["liq_short"] >= b["liq_long"]
        if tot:
            print(f"  Lato giusto (long/short) negli sweep stimati: {100 * agree / tot:.0f}% di {tot} candele")
    p = eng.panel()
    res = p["bounce"] + p["cascade"]
    br = f"{100 * p['bounce'] / res:.1f}% ({res})" if res else "—"
    print(f"  Pannello ora: Active {p['active']}  Long/Short {p['long']}/{p['short']}  Bounce Rate {br}")
    print("═════════════════════════════════════════════════════════════")
    with open(os.path.join(out_dir, "liquidazioni_reali.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_utc", "S_bybit", "lato_dedotto", "prezzo_fallimento", "prezzo_trigger_stimato",
                    "qty", "notional_usdt", "dentro_fascia", "dist_atr_livello", "leva_livello"])
        for x in liqs:
            w.writerow([fmt_time(x["T"]), x["S"], "LONG" if x["side"] == 1 else "SHORT", x["p"],
                        f"{x['trigger']:.1f}", x["v"], f"{x['notional']:.0f}", x["in_zone"],
                        "" if x["dist_atr"] is None else f"{x['dist_atr']:.2f}", x["tier"] or ""])
    with open(os.path.join(out_dir, "candele.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bar_utc", "sweep_long_stimati", "sweep_short_stimati", "liq_long_reali_usdt", "liq_short_reali_usdt"])
        for b in stats.bars:
            w.writerow([fmt_time(b["t"]), b["sweep_long"], b["sweep_short"], f"{b['liq_long']:.0f}", f"{b['liq_short']:.0f}"])


async def cmd_live(args):
    try:
        import websockets
    except ImportError:
        raise SystemExit("Per la modalità live: pip install websockets")
    mmr, _ = fetch_mmr(args.symbol)
    mmr_used = args.mmr / 100.0 if args.mmr is not None else 0.005
    kl, oi_map = load_history(args, int(time.time() * 1000))
    eng = build_engine(args, mmr_used)
    for st, o, h, l, c, v in kl:
        eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
    last_start = kl[-1][0]
    price_ref = kl[-1][4]
    stats = LiveStats()
    print_panel(eng.panel(), eng, fmt_time(last_start + INTERVAL_MS, get_tz(args.tz)))
    print(f"\nCollegato al feed Bybit: liquidazioni reali + candele 5m. Report ogni {args.report_min} min. Ctrl+C per uscire.")
    next_report = time.time() + args.report_min * 60

    async def latest_oi(start_ms):
        if args.data == "proxy":
            return None
        try:
            res = await asyncio.to_thread(bybit_get, "/v5/market/open-interest",
                                          {"category": "linear", "symbol": args.symbol, "intervalTime": "5min", "limit": 3})
            m = {int(r["timestamp"]): float(r["openInterest"]) for r in res.get("list") or []}
            return oi_for_bar(m, start_ms)
        except Exception:
            return None

    while True:
        try:
            async with websockets.connect(WS_URL, ping_interval=None, max_size=2 ** 22) as ws:
                await ws.send(json.dumps({"op": "subscribe",
                                          "args": [f"allLiquidation.{args.symbol}", f"kline.5.{args.symbol}"]}))
                last_ping = time.time()
                while True:
                    if time.time() - last_ping > 20:
                        await ws.send(json.dumps({"op": "ping"}))
                        last_ping = time.time()
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=5)
                    except asyncio.TimeoutError:
                        raw = None
                    if raw:
                        msg = json.loads(raw)
                        topic = msg.get("topic", "")
                        if topic.startswith("kline."):
                            for k in msg.get("data") or []:
                                price_ref = float(k["close"])
                                for side in (1, -1):
                                    z, _ = eng.in_zone(price_ref, side)
                                    stats.samples[side][0] += int(z)
                                    stats.samples[side][1] += 1
                                st = int(k["start"])
                                if k.get("confirm") and st > last_start:
                                    oi = await latest_oi(st)
                                    eng.step(st, float(k["open"]), float(k["high"]), float(k["low"]),
                                             float(k["close"]), float(k["volume"]), oi)
                                    last_start = st
                                    ls = eng.last_sweep
                                    stats.bars.append({"t": st, "sweep_long": ls["long_n"], "sweep_short": ls["short_n"],
                                                       "liq_long": stats.cur_bar_liq[1], "liq_short": stats.cur_bar_liq[-1]})
                                    stats.cur_bar_liq = {1: 0.0, -1: 0.0}
                        elif topic.startswith("allLiquidation."):
                            for x in msg.get("data") or []:
                                p, v = float(x["p"]), float(x["v"])
                                # side from price: a long's bankruptcy price sits BELOW the market
                                side = 1 if p < price_ref else -1
                                trigger = p / (1 - mmr_used) if side == 1 else p / (1 + mmr_used)
                                inz, info = eng.in_zone(trigger, side)
                                rec = {"T": int(x["T"]), "S": x.get("S", ""), "side": side, "p": p, "v": v,
                                       "notional": p * v, "trigger": trigger, "in_zone": inz,
                                       "dist_atr": info[0] if info else None,
                                       "tier": TIER_NAMES[info[1]["tier"]] if info else None}
                                stats.liqs.append(rec)
                                stats.cur_bar_liq[side] += p * v
                                sc = stats.side_check.setdefault(rec["S"], [0, 0])
                                sc[0] += int(side == 1)
                                sc[1] += 1
                    if time.time() >= next_report:
                        report(stats, eng, args.out)
                        next_report = time.time() + args.report_min * 60
        except KeyboardInterrupt:
            raise
        except Exception as e:
            print(f"Connessione persa ({e}); riconnessione tra 5 s…")
            await asyncio.sleep(5)


def main():
    ap = argparse.ArgumentParser(description="Verifica incrociata ALC Ultimate con dati reali Bybit")
    ap.add_argument("mode", choices=["snapshot", "live", "backtest", "forecast"])
    ap.add_argument("--symbols", default="BTCUSDT,ETHUSDT,SOLUSDT,TRXUSDT,XRPUSDT,BNBUSDT,DOGEUSDT",
                    help="forecast: perpetual Bybit separati da virgola")
    ap.add_argument("--interval", type=int, default=60, help="forecast: minuti per candela (5, 15, 30, 60, 240)")
    ap.add_argument("--hours", type=float, default=48, help="forecast: orizzonte in ore")
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--bars", type=int, default=3000, help="candele calcolate (come 'Calculated bars')")
    ap.add_argument("--data", choices=["auto", "proxy"], default="auto", help="auto = usa l'OI (come 'OI'), proxy = solo volume")
    ap.add_argument("--max-per-tier", type=int, default=20)
    ap.add_argument("--engine", choices=["auto", "fixed"], default="auto", help="Bias engine: auto = Auto-learn (default), fixed = pesi fissi")
    ap.add_argument("--mmr", type=float, default=None, help="MMR in %% (default 0,5 come l'indicatore)")
    ap.add_argument("--at", help="snapshot a una data/ora, es. '2026-12-11 21:30'")
    ap.add_argument("--tz", default="Europe/Rome", help="fuso orario di --at e delle date stampate")
    ap.add_argument("--report-min", type=int, default=30)
    ap.add_argument("--out", default=".", help="cartella dei CSV")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if args.mode == "snapshot":
        cmd_snapshot(args)
    elif args.mode == "backtest":
        cmd_backtest(args)
    elif args.mode == "forecast":
        cmd_forecast(args)
    else:
        try:
            asyncio.run(cmd_live(args))
        except KeyboardInterrupt:
            print("\nInterrotto.")


if __name__ == "__main__":
    main()
