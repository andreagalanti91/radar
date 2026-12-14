"""ALC Ultimate — Adaptive Liquidation Clusters: motore per lo studio (research/alc). NON più nel giro né nella pagina.

TOLTO DAL TOOL il 14/12/2026: verificato senza vantaggio (lezione 147: direzione ~48%, percorso come lo scenario opposto,
fasce con lift 0,89; dal vivo dal 12/12 direzione 4 su 14, target 4 su 21). Il giro non chiama più giro(); le candele del
grafico della vista Breve arrivano da radar/grafico_breve.py, che riusa solo candele_binance / candele_okx e hl_reali di qui.
Fino al 14/12/2026 era report["alc"], file a parte alc.json.

STIME, NON LIQUIDAZIONI REALI. Il motore individua dove probabilmente si sono aperte posizioni a leva (volume o open interest
anomali, massimi e minimi swing), calcola dove verrebbero liquidate (25x, 50x, 100x), raggruppa i prezzi in cluster, segna gli
sweep e ne misura l'esito (BOUNCE / CASCADE), stima una direzione (Bias, pUp) e disegna un percorso con cono. Nel test
dell'autore la direzione indovinata è come il caso (46,9% su 1.303 previsioni, BTCUSDT spot 4h): è uno SCENARIO, non un
segnale. Nessun avviso Telegram, nessun effetto su W3.2.

Origine: research/alc/originale/ (file dell'utente, non modificati). La classe Engine qui sotto è la copia di Engine di
verifica_alc.py (port 1:1 del Pine v2.9), con due cambi marcati «[radar]» e nessuna regola o default cambiato:
  M1 storico delle fasce liquidate e pallini degli sweep (nel Pine ci sono, nella copia Python no: servono al grafico);
  M2 step() accetta il delta taker reale della candela.

Migliorie sui dati (MIGLIORIE, ognuna spegnibile per confronto: giro(..., migliorie={"oi_reale": False}) ):
  (a) oi_reale      open interest reale per candela. Candele Binance perp → OI Binance (fapi openInterestHist 15m); candele
                    OKX → OI OKX 15m (rubik open-interest-history, circa 15 giorni) e, per le candele più vecchie, OI OKX
                    orario interpolato linearmente sui 15 minuti (approssimazione dichiarata). Spenta: PROXY (solo volume),
                    come l'originale senza OI. L'originale usava l'OI del simbolo TradingView se c'era, altrimenti PROXY.
  (b) delta_taker   delta = taker buy − taker sell al posto della stima dalla candela (volume × CLV). Candele Binance perp:
                    taker_buy_base della candela. Candele OKX: quota taker delle candele Binance SPOT 15m (data-api, stessa
                    ora) applicata al volume della candela perp (approssimazione dichiarata: flusso spot, non perp).
                    Spenta o senza dati per una candela: stima dell'originale.
  (c) mmr_exchange  formula di liquidazione isolata (uguale per Bybit, Binance e OKX: long = entry × (1 − 1/leva) ÷ (1 − MMR),
                    short = entry × (1 + 1/leva) ÷ (1 + MMR)) con l'MMR del primo scaglione dell'exchange delle candele
                    (MMR_EXCHANGE, APPROSSIMAZIONE: 0,4–0,5% per BTC/ETH; gli scaglioni reali dipendono dal nozionale).
                    Spenta: 0,5% di Bybit come l'originale. Hyperliquid non si stima: le sue liquidazioni sono reali
                    (data/liqsnap, posizioni on-chain) e si sovrappongono al grafico per confronto (chiave "hl").

Fonti (nell'ordine): candele perp 15m Binance fapi (con taker buy; bloccata dagli USA, dove girano i runner) → OKX swap
(history-candles, volume in moneta). Bybit non si usa: dai runner USA è bloccato e il radar non lo raggiunge via REST.
Calcolo su N_CALC = 2.000 candele chiuse (calc_bars_count del Pine), ricalcolato a ogni giro (deterministico, nessuno stato
salvato). In uscita le ultime N_OUT candele, fasce, cluster, sweep, pannello, bias, percorso e Path hit rate.
Uso da radar/cli.py: report["alc"] = _soft("liquidazioni stimate ALC", lambda: mod("alc").giro(now)).
"""
from __future__ import annotations

import bisect
import math
import time
from pathlib import Path

ASSETS = ("BTC", "ETH")
TF_MIN = 15
TF_MS = TF_MIN * 60 * 1000
N_CALC = 2000                 # Pine calc_bars_count = 2000 (v2.9 light)
N_OUT = 480                   # candele nel report (5 giorni a 15m: 120 candele orarie per la vista 1h)
CONE_K = 0.5                  # Pine coneK (larghezza del cono: ATR × √candele)
PATH_PUNTI = 160              # punti massimi del percorso in uscita (campionati)
TIMEOUT = 12
BUDGET_S = 75.0               # tempo massimo di rete per asset: oltre, si calcola con quello che c'è
TIER_NAMES = ["10x", "25x", "50x", "100x"]
TIER_LEV = [10.0, 25.0, 50.0, 100.0]
MIGLIORIE = {"oi_reale": True, "delta_taker": True, "mmr_exchange": True}
MMR_ORIGINALE = 0.005         # Bybit, come l'originale
MMR_EXCHANGE = {"Binance": {"BTC": 0.004, "ETH": 0.005}, "OKX": {"BTC": 0.004, "ETH": 0.004}}   # approssimazione, primo scaglione
SYMBOL = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
OKX_INST = {"BTC": "BTC-USDT-SWAP", "ETH": "ETH-USDT-SWAP"}
FAPI = "https://fapi.binance.com"
SPOT = "https://data-api.binance.vision/api/v3/klines"
OKX = "https://www.okx.com/api/v5"
OKX_PAUSA = 0.45              # rubik: 5 richieste ogni 2 secondi
HL_STATE = {"BTC": "hl_state.json", "ETH": "hl_eth_state.json"}
HL_MAX = 4                    # cluster reali Hyperliquid per lato
NOTA = ("Stime da volume, open interest e flusso, non liquidazioni reali. Verifica sui nostri dati (lezione 147, BTC ed ETH 5m e 15m dal 2021): la direzione indicata è giusta circa il 48% delle volte, meno di una moneta, perché a 1–3 ore il prezzo tende a ritracciare; il percorso vale quanto lo scenario opposto e le fasce non catturano le liquidazioni reali di Hyperliquid meglio del caso. Resta contesto visivo. Non è un segnale.")
_sleep = time.sleep           # sostituibile nei test



# ════════════════════════════════════ ENGINE (copia di verifica_alc.Engine, port 1:1 del Pine) ════════════════════════════════════
class Engine:
    """Stesse regole e stessi default di ALC_Ultimate.pine (v2.2, preset Custom).
    [radar] Copia di research/alc/originale/verifica_alc.py (classe Engine). Cambi, tutti marcati «[radar]»:
    M1 storico delle fasce liquidate (grigie) e pallini degli sweep, come nel Pine (swept, maxSweptDraw = 80; swP);
    M2 step() accetta un delta taker reale per candela (miglioria b); senza, resta la stima dalla candela dell'originale.
    Nessuna regola e nessun default cambiati."""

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
        # [radar] M1: fasce liquidate (grigie fino alla candela dello sweep) e pallini, come swept/swP del Pine
        self.max_swept = 80           # Pine maxSweptDraw (default 80)
        self.swept = []               # dict(price, weight, tier, side, born, died)
        self.dots = []                # (bar, price, tier, side): il livello più pesante di ogni leva e lato toccato nella candela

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
    def step(self, t_ms, o, h, l, c, v, oi, delta=None):
        # [radar] M2: `delta` = volume taker buy − taker sell della candela (miglioria b); None = stima dell'originale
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
        if delta is not None:   # [radar] M2
            self.delta.append(float(delta))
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
                        if self.max_swept > 0:   # [radar] M1 (Pine: array.push(swept, …); array.shift oltre maxSweptDraw)
                            self.swept.append(dict(L, died=i))
                            if len(self.swept) > self.max_swept:
                                self.swept.pop(0)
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
        if swept_now:   # [radar] M1: pallini (Pine swP: il più pesante per leva e lato nella candela)
            best = {}
            for L in swept_now:
                k = (L["tier"], L["side"])
                if k not in best or L["weight"] > best[k]["weight"]:
                    best[k] = L
            self.dots.extend((i, L["price"], L["tier"], L["side"]) for L in best.values())
            if len(self.dots) > 2000:
                del self.dots[:-1000]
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


# ════════════════════════════════════ percorso e cluster (stesse regole del Pine) ════════════════════════════════════
def path_price_at(c, pdir, prim, sw, n1, n2, t):
    """Prezzo del percorso tratteggiato dopo t candele (copia di verifica_alc.path_price_at, stessa curva del Pine)."""
    ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * x)  # noqa: E731
    if sw is not None and n1 > 0:
        if t <= n1:
            return c + (sw - c) * ease(t / n1)
        c, t = sw, t - n1
    return prim if t >= n2 else c + (prim - c) * ease(t / n2)


def cluster_dettaglio(eng: Engine) -> list[dict]:
    """Cluster significativi (stessa regola di Engine._clusters / nearest_targets: fasce dello stesso lato con distanza fra
    vicine ≤ larghezza della fascia, almeno min_cluster_n livelli o i più densi disponibili) con estremi, nascita e leva del
    livello più pesante (Pine: cB, cT, cLo, cHi) per disegnarli."""
    c, atr = eng.c[-1], eng.atr[-1]
    if not eng.levels or atr is None:
        return []
    cwid = eng.zone_atr * atr
    gr = []
    for side in (1, -1):
        pts = sorted((L["price"], L["weight"], L["tier"], L["born"]) for L in eng.levels if L["side"] == side)
        g = []
        for x in pts:
            if g and x[0] - g[-1][0] > cwid:
                gr.append((side, g))
                g = []
            g.append(x)
        if g:
            gr.append((side, g))
    need_n = min(eng.min_cluster_n, max(len(g) for _, g in gr))
    out = []
    for side, g in gr:
        W = sum(x[1] for x in g)
        if len(g) < need_n or W < eng.min_cluster_w or W <= 0:
            continue
        P = sum(x[0] * x[1] for x in g) / W
        out.append({"p": P, "lo": g[0][0], "hi": g[-1][0], "n": len(g), "w": W, "side": side,
                    "tier": max(g, key=lambda x: x[1])[2], "born": min(x[3] for x in g), "atr_dist": abs(P - c) / atr})
    return out


def bias_target(eng: Engine) -> dict:
    """Target e invalidazione della proiezione del Bias (Pine 835–851: solo con Bias ≠ NEUTRAL) e target alternativi."""
    up, dn = eng.nearest_targets()
    d = eng.bias_dir
    tgt = (up if d == 1 else dn) if d != 0 else None
    inv = eng.invalidation_for(d, tgt, dn if d == 1 else up) if tgt is not None else None
    c = eng.c[-1]
    rr = abs(tgt - c) / max(abs(c - inv), 1e-9) if tgt is not None else None
    return {"dir": d, "score": eng.score, "forte": abs(eng.score) >= 2 * eng.bias_thr, "p_up": eng.p_up,
            "target": tgt, "inv": inv, "rr": rr, "su": up, "giu": dn}


# ════════════════════════════════════ dati ════════════════════════════════════
def _json(get, url, params):
    r = get(url, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def _scaduto(deadline) -> bool:
    return deadline is not None and time.monotonic() > deadline


IV_MS = {"15m": TF_MS, "1h": 3600_000}   # intervalli scaricabili (anche radar/grafico_breve.py, candele del grafico della vista Breve)
OKX_BAR = {"15m": "15m", "1h": "1H"}


def candele_binance(asset: str, end_ms: int, get, n: int = N_CALC, deadline=None, iv: str = "15m") -> list[tuple]:
    """Candele perp CHIUSE (apertura + intervallo ≤ end_ms, 15m di default) da Binance fapi: [(t, o, h, l, c, v, taker_buy)], in ordine."""
    tf = IV_MS[iv]
    rows, end = {}, end_ms - tf
    for _ in range(4):
        js = _json(get, FAPI + "/fapi/v1/klines", {"symbol": SYMBOL[asset], "interval": iv, "limit": min(1500, n + 1), "endTime": end})
        if not isinstance(js, list) or not js:
            break
        for k in js:
            t = int(k[0])
            if t + tf <= end_ms:
                rows[t] = (t, float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5]), float(k[9]))
        if len(rows) >= n or _scaduto(deadline):
            break
        end = min(int(k[0]) for k in js) - 1
    return sorted(rows.values())[-n:]


def candele_okx(asset: str, end_ms: int, get, n: int = N_CALC, deadline=None, iv: str = "15m") -> list[tuple]:
    """Candele swap CONFERMATE (15m di default) da OKX (history-candles, 300 per pagina): [(t, o, h, l, c, volCcy, None)]."""
    tf = IV_MS[iv]
    rows, after = {}, end_ms - tf + 1
    for _ in range(12):
        js = _json(get, OKX + "/market/history-candles", {"instId": OKX_INST[asset], "bar": OKX_BAR[iv], "limit": 300, "after": after})
        d = js.get("data") or []
        if not d:
            break
        for k in d:
            t = int(k[0])
            if t + tf <= end_ms and str(k[8]) == "1":
                rows[t] = (t, float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[6]), None)
        if len(rows) >= n or _scaduto(deadline):
            break
        after = min(int(k[0]) for k in d)
    return sorted(rows.values())[-n:]


def taker_spot(asset: str, t0: int, end_ms: int, get, deadline=None) -> dict:
    """{apertura: (volume, taker_buy_base)} delle candele Binance SPOT 15m (data-api.binance.vision) da t0 a end_ms."""
    out, end = {}, end_ms - TF_MS
    for _ in range(4):
        js = _json(get, SPOT, {"symbol": SYMBOL[asset], "interval": "15m", "limit": 1000, "endTime": end})
        if not isinstance(js, list) or not js:
            break
        for k in js:
            out[int(k[0])] = (float(k[5]), float(k[9]))
        oldest = min(int(k[0]) for k in js)
        if oldest <= t0 or _scaduto(deadline):
            break
        end = oldest - 1
    return out


def oi_okx(asset: str, t0: int, end_ms: int, get, period: str = "15m", deadline=None) -> dict:
    """{istante: OI in moneta (oiCcy)} da OKX rubik open-interest-history, 100 per pagina, dal più recente a t0."""
    out, end = {}, end_ms
    for _ in range(40):
        js = _json(get, OKX + "/rubik/stat/contracts/open-interest-history",
                   {"instId": OKX_INST[asset], "period": period, "limit": 100, "end": end})
        d = js.get("data") or []
        if not d:
            break
        for x in d:
            out[int(x[0])] = float(x[2])
        oldest = min(int(x[0]) for x in d)
        if oldest <= t0 or _scaduto(deadline):
            break
        end = oldest - 1
        _sleep(OKX_PAUSA)
    return out


def oi_binance(asset: str, t0: int, end_ms: int, get, deadline=None) -> dict:
    """{istante: OI in moneta} da Binance fapi openInterestHist 15m (solo gli ultimi 30 giorni), 500 per pagina."""
    out, end = {}, end_ms
    for _ in range(6):
        js = _json(get, FAPI + "/futures/data/openInterestHist", {"symbol": SYMBOL[asset], "period": "15m", "limit": 500, "endTime": end})
        if not isinstance(js, list) or not js:
            break
        for x in js:
            out[int(x["timestamp"])] = float(x["sumOpenInterest"])
        oldest = min(int(x["timestamp"]) for x in js)
        if oldest <= t0 or _scaduto(deadline):
            break
        end = oldest - 1
    return out


def _interp(punti: dict, chiavi: list, t: int):
    """Valore interpolato linearmente in t fra i due campioni (orari) che lo racchiudono; None fuori dai campioni o su un buco
    di oltre 3 ore (nessun valore inventato). `chiavi` = sorted(punti)."""
    j = bisect.bisect_left(chiavi, t)
    if j < len(chiavi) and chiavi[j] == t:
        return punti[t]
    if j == 0 or j >= len(chiavi):
        return None
    a, b = chiavi[j - 1], chiavi[j]
    if b - a > 3 * 3600_000:
        return None
    return punti[a] + (punti[b] - punti[a]) * (t - a) / (b - a)


def serie_oi(kl: list[tuple], m15: dict, m1h: dict) -> tuple[list, dict]:
    """OI per candela come oi_for_bar dell'originale (fine candela, altrimenti inizio); dove manca il dato a 15 minuti, OI
    orario interpolato. Ritorna (valori, conteggi per fonte)."""
    out, n = [], {"15m": 0, "1h_interpolato": 0, "assente": 0}
    ch = sorted(m1h)
    for k in kl:
        t = k[0]
        v = m15.get(t + TF_MS)
        if v is None:
            v = m15.get(t)
        if v is not None:
            n["15m"] += 1
        elif m1h:
            v = _interp(m1h, ch, t + TF_MS)
            n["1h_interpolato" if v is not None else "assente"] += 1
        else:
            n["assente"] += 1
        out.append(v)
    return out, n


def serie_delta(kl: list[tuple], spot: dict) -> tuple[list, dict]:
    """Delta taker per candela (miglioria b): taker buy − taker sell. Candele con taker buy proprio (Binance perp):
    2·tb − v. Altrimenti quota taker della candela spot Binance della stessa apertura applicata al volume perp:
    v · (2·tb_spot / v_spot − 1). Senza dati: None (stima dell'originale)."""
    out, n = [], {"perp": 0, "spot": 0, "stima": 0}
    for t, _o, _h, _l, _c, v, tb in kl:
        if tb is not None:
            out.append(2.0 * tb - v)
            n["perp"] += 1
            continue
        s = spot.get(t)
        if s and s[0] > 0:
            out.append(v * (2.0 * s[1] / s[0] - 1.0))
            n["spot"] += 1
        else:
            out.append(None)
            n["stima"] += 1
    return out, n


def hl_reali(asset: str, prezzo: float, data_dir: Path, now_s: float) -> dict | None:
    """Cluster di liquidazione REALI Hyperliquid (posizioni on-chain salvate da radar/liqsnap, sola lettura): stessi
    fasce e regola dei cluster di radar/liqsnap e di radar/breve, ma fino a HL_MAX per lato."""
    import json
    p = Path(data_dir) / "liqsnap" / HL_STATE[asset]
    if not p.exists() or not prezzo:
        return None
    from . import liqsnap
    state = json.loads(p.read_text())
    acc, _ = liqsnap.merge_state(state.get("acc") or {}, {}, now_s)
    pos = [x for v in acc.values() for x in v.get("p", [])]
    if not pos:
        return None
    b, st = liqsnap.bins(liqsnap.dedupe(pos)[0], prezzo)
    lv = [dict(c, lato="short") for c in liqsnap.clusters(b, prezzo, "short")[:HL_MAX]] + \
         [dict(c, lato="long") for c in liqsnap.clusters(b, prezzo, "long")[:HL_MAX]]
    return {"livelli": [{"prezzo": c["price"], "usd": c["usd"], "n": c["n"], "lato": c["lato"]} for c in lv],
            "posizioni": int(st["positions"]), "conti": len(acc), "ora": state.get("last_hour")}


# ════════════════════════════════════ calcolo e uscita ════════════════════════════════════
def calcola(kl: list[tuple], oi: list | None = None, delta: list | None = None, mmr: float = MMR_ORIGINALE,
            use_oi: bool = True) -> Engine:
    """Esegue il motore sulle candele chiuse kl = [(t_ms, o, h, l, c, v, …)]. Deterministico."""
    eng = Engine(mmr=mmr, use_oi=use_oi)
    for j, k in enumerate(kl):
        eng.step(k[0], k[1], k[2], k[3], k[4], k[5], oi[j] if oi else None, delta[j] if delta else None)
    return eng


def _r(x, nd):
    return None if x is None or not math.isfinite(x) else round(float(x), nd)


def uscita(eng: Engine, nd: int = 1, n_out: int = N_OUT) -> dict:
    """Dizionario compatto per il grafico e il pannello (prezzi arrotondati a nd decimali, tempi in secondi UTC)."""
    last = len(eng.c) - 1
    i0 = max(0, last - n_out + 1)
    ts = lambda i: int(eng.t[max(0, i)] // 1000)  # noqa: E731
    P = lambda x: _r(x, nd)  # noqa: E731
    p = eng.panel()
    c, atr = eng.c[-1], eng.atr[-1]
    cand = [[ts(i), P(eng.o[i]), P(eng.h[i]), P(eng.l[i]), P(eng.c[i]), _r(eng.v[i], 2)] for i in range(i0, last + 1)]
    fasce = [[P(L["price"]), L["tier"], L["side"], _r(L["weight"], 2), ts(L["born"])] for L in eng.levels]
    liq = [[P(S["price"]), S["tier"], S["side"], _r(S["weight"], 2), ts(S["born"]), ts(S["died"])] for S in eng.swept if S["died"] >= i0]
    dots = [[ts(b), P(px), t, s] for b, px, t, s in eng.dots if b >= i0]
    ev = [{"t": ts(e["born"]), "lato": e["side"], "n": e["count"], "ref": P(e["ref"]), "esito": ["PENDING", "BOUNCE", "CASCADE"][e["result"]]}
          for e in eng.events]
    cl = [{"p": P(x["p"]), "lo": P(x["lo"]), "hi": P(x["hi"]), "n": x["n"], "w": _r(x["w"], 1), "side": x["side"], "tier": x["tier"],
           "da": ts(x["born"]), "atr": _r(x["atr_dist"], 1)} for x in cluster_dettaglio(eng)]
    bt = bias_target(eng)
    # Bias Hit Rate (Pine: projs, ultime stats_events) e Path hit rate (Pine: ultimi 150 scenari, conclusi)
    ph = sum(1 for q in eng.projs if q["result"] == 1)
    pf = sum(1 for q in eng.projs if q["result"] == 2)
    px_ = sum(1 for q in eng.projs if q["result"] == 3)
    done = [r for r in eng.paths[-150:] if last > r["deadline"]]
    done_all = [r for r in eng.paths if last > r["deadline"]]
    perc = None
    pdir, prim, sw, n1, n2 = eng.path_scenario() if atr is not None else (0, None, None, 0, 0)
    if pdir != 0 and prim is not None:
        tot = n1 + n2
        passo = max(1, math.ceil(tot / PATH_PUNTI))
        tt = sorted(set(list(range(0, tot + 1, passo)) + [n1, tot]))
        pts = [[t, P(path_price_at(c, pdir, prim, sw, n1, n2, t)), P(CONE_K * atr * math.sqrt(t))] for t in tt]
        perc = {"dir": pdir, "target": P(prim), "sweep": P(sw), "n1": n1, "n2": n2, "ore": _r(tot * TF_MIN / 60, 1),
                "punti": pts, "inv": P(bt["inv"]) if bt["dir"] == pdir else None,
                "concordi": (pdir == 1) == (eng.p_up > 0.5)}
    near = p["nearest"]
    pan = {"tiers": p["tiers"], "tiers_on": list(eng.tiers_on), "active": p["active"], "long": p["long"], "short": p["short"],
           "htf": "OFF",
           "nearest": None if near is None else {"atr": _r(near["atr_dist"], 2), "prezzo": P(near["price"]), "L": near["levels"],
                                                  "W": _r(near["weight"], 1)},
           "nearest_below": P(p["nearest_below"]), "imbalance": p["imbalance"], "imb_ratio": _r(p["imb_ratio"], 2),
           "cvd": p["cvd"], "cvd_ratio": _r(p["cvd_ratio"], 4), "bounce": p["bounce"], "cascade": p["cascade"], "pending": p["pending"],
           "data": p["data"], "regime": p["regime"], "zone_atr": eng.zone_atr, "piv": eng.piv,
           "bias_hit": {"hit": ph, "fail": pf, "exp": px_},
           "auto_learn": {"p_up": _r(eng.p_up, 4), "acc_ok": eng.acc_ok, "acc_n": eng.acc_n, "pesi": [_r(w, 2) for w in eng.lw],
                          "orizzonte": eng.learn_h},
           "path_hit": {"n": len(done), "hit": sum(r["tgt_hit"] for r in done), "opp": sum(r["mir_hit"] for r in done),
                        "n_tutti": len(done_all), "hit_tutti": sum(r["tgt_hit"] for r in done_all),
                        "opp_tutti": sum(r["mir_hit"] for r in done_all)}}
    return {"t": ts(last), "close": P(c), "atr": _r(atr, nd + 1), "zona": _r(eng.zone_atr * atr / 2.0, nd + 1) if atr else None,
            "candele": cand, "fasce": fasce, "liquidate": liq, "pallini": dots, "sweep": ev, "cluster": cl, "pannello": pan,
            "bias": {k: (P(v) if k in ("target", "inv", "su", "giu") else _r(v, 2) if isinstance(v, float) else v) for k, v in bt.items()},
            "percorso": perc}


def _ms(now) -> int:
    if now is None:
        return int(time.time() * 1000)
    if isinstance(now, (int, float)):
        return int(now * 1000) if now < 1e11 else int(now)
    import pandas as pd
    t = pd.Timestamp(now)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return int(t.timestamp() * 1000)


def asset_giro(asset: str, end_ms: int, get, data_dir: Path, mig: dict) -> dict:
    """Un asset: candele (Binance perp → OKX), OI e delta secondo le migliorie accese, motore, uscita, liquidazioni HL."""
    deadline = time.monotonic() + BUDGET_S
    note, kl, ex = [], [], None
    for nome, fn in (("Binance", candele_binance), ("OKX", candele_okx)):
        try:
            kl = fn(asset, end_ms, get, deadline=deadline)
        except Exception as e:  # noqa: BLE001
            note.append(f"candele {nome} non lette ({type(e).__name__})")
            kl = []
        if len(kl) >= 400:
            ex = nome
            break
        if kl:
            note.append(f"candele {nome}: storico troppo corto ({len(kl)})")
    if not ex:
        return {"ok": False, "note": note}
    t0 = kl[0][0]
    oi, oi_n, oi_src = None, None, None
    if mig.get("oi_reale"):
        m15, m1h = {}, {}
        srcs = ((("Binance", oi_binance),) if ex == "Binance" else ()) + (("OKX", oi_okx),)
        for nome, fn in srcs:
            try:
                m15 = fn(asset, t0, end_ms, get, deadline=deadline)
            except Exception as e:  # noqa: BLE001
                note.append(f"OI {nome} non letto ({type(e).__name__})")
                m15 = {}
            if m15:
                oi_src = nome
                break
        if oi_src == "OKX" and (not m15 or min(m15) > t0 + TF_MS):
            try:
                m1h = oi_okx(asset, t0 - 3600_000, min(m15) if m15 else end_ms, get, period="1H", deadline=deadline)
            except Exception as e:  # noqa: BLE001
                note.append(f"OI orario OKX non letto ({type(e).__name__})")
        if m15 or m1h:
            oi, oi_n = serie_oi(kl, m15, m1h)
    delta, d_n = None, None
    if mig.get("delta_taker"):
        spot = {}
        if any(k[6] is None for k in kl):
            try:
                spot = taker_spot(asset, t0, end_ms, get, deadline=deadline)
            except Exception as e:  # noqa: BLE001
                note.append(f"taker spot Binance non letto ({type(e).__name__})")
        delta, d_n = serie_delta(kl, spot)
    mmr = MMR_EXCHANGE[ex][asset] if mig.get("mmr_exchange") else MMR_ORIGINALE
    eng = calcola(kl, oi, delta, mmr=mmr, use_oi=oi is not None)
    nd = 1 if asset == "BTC" else 2
    out = uscita(eng, nd)
    hl = None
    try:
        hl = hl_reali(asset, eng.c[-1], data_dir, end_ms / 1000)
    except Exception as e:  # noqa: BLE001
        note.append(f"liquidazioni Hyperliquid non lette ({type(e).__name__})")
    out.update({"ok": True, "exchange": ex, "fonte": f"{ex} perp 15m", "n_calc": len(kl), "mmr": mmr, "hl": hl,
                "fonti": {"candele": f"{ex} perp 15m ({len(kl)} candele chiuse)",
                          "oi": None if oi is None else {"fonte": oi_src or "OKX", **oi_n},
                          "delta": d_n, "mmr": (f"primo scaglione {ex}, approssimazione" if mig.get("mmr_exchange") else "Bybit, come l'originale")},
                "note": note})
    return out


def giro(now=None, get=None, data_dir: Path | None = None, migliorie: dict | None = None, assets=ASSETS) -> dict:
    """report["alc"]: un blocco per asset (BTC, ETH). Ogni asset è isolato: un errore lascia {"ok": False, "note": [...]}."""
    if get is None:
        import requests
        get = requests.get
    if data_dir is None:
        from .data import DATA_DIR
        data_dir = DATA_DIR
    mig = dict(MIGLIORIE, **(migliorie or {}))
    end_ms = _ms(now)
    out = {"versione": 1, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(end_ms / 1000)), "tf": "15m", "nota": NOTA,
           "migliorie": mig, "tier_names": TIER_NAMES, "cone_k": CONE_K, "asset": {}}
    for a in assets:
        try:
            out["asset"][a] = asset_giro(a, end_ms, get, Path(data_dir), mig)
        except Exception as e:  # noqa: BLE001
            print(f"[alc] {a} non calcolato: {e!r}")
            out["asset"][a] = {"ok": False, "note": [f"calcolo non riuscito ({type(e).__name__})"]}
    return out
