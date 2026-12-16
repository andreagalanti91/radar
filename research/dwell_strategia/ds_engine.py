"""Dwell strategia · motore (PREREG.md par. 5–9).

Riusa research/dwell_levels/dl_engine.py (importato, non copiato): Market (minuti, barre 15m, ATR di Wilder), scan dei rifiuti,
geometria, simula_trade, run_variant (R-conf = V1 di quello studio), replay, metrics, without_best, year_table, Holm,
synthetic_market. Qui si aggiungono: ordine fermo al livello (R-ord), rottura con prosecuzione (B), filtri T (tendenza
settimanale di W3.2) e F (flusso perp: funding e OI), simulazione con commissione d'ingresso maker e uscita «rientro», placebo
(b) con bacini filtrati per lato e filtro.
Tempi: minuti dall'epoca (assoluti) o indici di minuto dal m0 del mercato (relativi), come in dl_engine.
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass

import numpy as np

_DL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dwell_levels")
if _DL not in sys.path:
    sys.path.insert(0, _DL)
import dl_engine as E  # noqa: E402
import dl_levels as dlv  # noqa: E402

DAY, BAR, BPD = E.DAY, E.BAR, E.BPD
RIMBALZO, ROTTURA = ("ord", "conf"), ("rott",)


# ----------------------------------------------------------------------------------------------------------- configurazione
@dataclass(frozen=True)
class DsCfg:
    ingresso: str = "ord"          # "ord" = R-ord, "conf" = R-conf, "rott" = B
    filtro: str | None = None      # None, "T" (tendenza W3.2), "F" (flusso perp)
    lati: tuple = (1, -1)
    # R-ord
    tol_ord: float = 0.001         # l'ordine si arma con una chiusura 1m ad almeno tol dai due livelli della cella
    k_stop: float = 3.0            # stop = livello -/+ k * ATR14 15m dell'ultima barra chiusa all'esecuzione
    penetrazione: float = 0.0      # esecuzione solo se il prezzo passa il livello di questa frazione (stress 0,05%)
    # R-conf (regole di V1 di research/dwell_levels)
    tol_conf: float = 0.001
    avvicinamento: int = 4
    candele_rifiuto: int = 1
    rr_min: float = 1.5
    # B
    x_atr: float = 1.0             # chiusura 15m oltre il livello di almeno x * ATR14 15m
    avv_rott: int = 4
    # comuni
    margine_atr: float = 0.1       # stop oltre il livello successivo (R-conf) o precedente (B, stop duro)
    K: int = 192                   # uscita per tempo in barre 15m (48 h)
    delay: int = 1
    fee: float = 0.0005            # taker
    fee_maker: float = 0.0002      # ingresso con ordine limite (R-ord)
    slip: float = 0.0002
    risk: float = 0.01
    lev_cap: float = 3.0
    cooldown_h: int = 24
    dist_livello: float = 0.01

    def trade_cfg(self) -> E.TradeCfg:
        """TradeCfg di dl_engine per R-conf (V1: tutto a L1, filtro RR >= 1,5 su L1)."""
        return E.TradeCfg(lati=self.lati, uscita="L1", rr_su="L1", rr_min=self.rr_min, margine_atr=self.margine_atr,
                          K=self.K, delay=self.delay, fee=self.fee, slip=self.slip, risk=self.risk, lev_cap=self.lev_cap,
                          cooldown_h=self.cooldown_h, dist_livello=self.dist_livello)

    def sig_cfg(self) -> E.SigCfg:
        return E.SigCfg(tol=self.tol_conf, avvicinamento=self.avvicinamento, candele_rifiuto=self.candele_rifiuto)


# ----------------------------------------------------------------------------------------------------------- dati
def load_market(sym: str, build_dir: str, nome: str) -> E.Market:
    """Market di dl_engine + open interest a 5 minuti (build/{sym}_oi.npz, t in minuti dall'epoca)."""
    m = E.load_market(sym, build_dir, nome)
    p = os.path.join(build_dir, f"{sym}_oi.npz")
    if os.path.exists(p):
        z = np.load(p)
        m.oi_t, m.oi_v = np.asarray(z["t"], np.int64), np.asarray(z["oi"], float)
    else:
        m.oi_t, m.oi_v = np.array([], np.int64), np.array([])
    prepara_flusso(m)
    m.regime = {}
    return m


def prepara_flusso(m: E.Market) -> None:
    m.fund_cs = np.r_[0.0, np.cumsum(m.fund_r)]
    if not hasattr(m, "oi_t"):
        m.oi_t, m.oi_v = np.array([], np.int64), np.array([])


def regime_settimanale(date_idx, close) -> dict[int, int]:
    """Tendenza settimanale di W3.2 (radar/weekly.py, weekly_bars): candele W-SUN delle chiusure giornaliere spot;
    rialzista = chiusura > SMA40 e EMA20 in salita; ribassista = chiusura < SMA40, SMA40 sotto quella di 4 settimane prima ed
    EMA20 in calo; altrimenti neutra. La tendenza della settimana chiusa la domenica S vale per i giorni S+1 … S+7 (la decisione
    di un giorno usa l'ultima domenica PRIMA di quel giorno). Ritorna {giorno UTC dall'epoca: +1 / -1 / 0}."""
    import pandas as pd
    s = pd.Series(np.asarray(close, float), index=pd.DatetimeIndex(date_idx)).dropna()
    c = s.resample("W-SUN").last()
    c = c[c.index <= s.index[-1]]
    sma = c.rolling(40).mean()
    ema20 = c.ewm(span=20, adjust=False).mean()
    up = (c > sma) & (ema20 > ema20.shift(1))
    dn = (c < sma) & (sma < sma.shift(4)) & (ema20 < ema20.shift(1))
    out: dict[int, int] = {}
    for S, u, d in zip(c.index, up.to_numpy(), dn.to_numpy()):
        g = int(np.datetime64(S.date(), "D").astype(int))
        r = 1 if u else (-1 if d else 0)
        for k in range(1, 8):
            out[g + k] = r
    return out


def regime_da_mercato(m: E.Market) -> dict[int, int]:
    """Tendenza dalle chiusure giornaliere (23:59 UTC) del mercato stesso: usata solo sui dati sintetici."""
    days = m.giorni()
    cl = np.array([m.C[m.last_valid[(d - m.day0 + 1) * DAY - 1]] if m.last_valid[(d - m.day0 + 1) * DAY - 1] >= 0
                   else np.nan for d in days])
    return regime_settimanale(days.astype("datetime64[D]"), cl)


def folla(m: E.Market, t_abs) -> np.ndarray:
    """Affollamento alla decisione (minuti assoluti, vettoriale): +1 long affollati, -1 short affollati, 0 nessuno,
    NaN sconosciuto. fdev = media degli ultimi 3 funding regolati (t_regolamento <= t) - media degli ultimi 90 (30 giorni);
    dOI = OI(t - 5) / OI(t - 5 - 1440) - 1 con l'ultimo campione a 5 minuti non oltre ciascun istante e al massimo 60 minuti
    prima. Folla = segno(fdev) se dOI > 0, altrimenti 0 (OI in calo o fermo: nessun affollamento nuovo)."""
    t = np.atleast_1d(np.asarray(t_abs, np.int64))
    out = np.full(len(t), np.nan)
    js = np.searchsorted(m.fund_t, t, side="right")
    okf = js >= 90
    jj = np.where(okf, js, 90)
    fdev = (m.fund_cs[jj] - m.fund_cs[jj - 3]) / 3 - (m.fund_cs[jj] - m.fund_cs[jj - 90]) / 90
    if len(m.oi_t) == 0:
        return out
    ta, tb = t - 5, t - 5 - DAY
    ia = np.searchsorted(m.oi_t, ta, side="right") - 1
    ib = np.searchsorted(m.oi_t, tb, side="right") - 1
    ok = okf & (ia >= 0) & (ib >= 0)
    ia_, ib_ = np.maximum(ia, 0), np.maximum(ib, 0)
    ok &= (ta - m.oi_t[ia_] <= 60) & (tb - m.oi_t[ib_] <= 60)
    with np.errstate(all="ignore"):
        doi = m.oi_v[ia_] / m.oi_v[ib_] - 1
    ok &= np.isfinite(doi) & (m.oi_v[ib_] > 0)
    sf = np.where(fdev > 1e-12, 1.0, np.where(fdev < -1e-12, -1.0, 0.0))
    val = np.where(doi > 0, sf, 0.0)
    out[ok] = val[ok]
    return out


def filtro_ok(m: E.Market, side: int, t_abs: int, filtro: str | None, ingresso: str) -> bool:
    """T: lato uguale alla tendenza W3.2 del giorno. F: rimbalzo (ord, conf) contro la folla (folla = -lato); rottura con la
    folla (folla = lato). Dato mancante: nessun trade."""
    if filtro is None:
        return True
    if filtro == "T":
        return m.regime.get(int(t_abs // DAY), 0) == side
    if filtro == "F":
        f = folla(m, t_abs)[0]
        if not np.isfinite(f):
            return False
        return f == (-side if ingresso in RIMBALZO else side)
    raise ValueError(filtro)


def filtro_vettoriale(m: E.Market, sides, t_abs, filtro: str | None, ingresso: str) -> np.ndarray:
    """filtro_ok su molti candidati insieme (stessa regola)."""
    sides = np.asarray(sides, int)
    t_abs = np.asarray(t_abs, np.int64)
    if filtro is None:
        return np.ones(len(sides), bool)
    if filtro == "T":
        return np.array([m.regime.get(int(t // DAY), 0) == s for s, t in zip(sides, t_abs)], bool)
    f = folla(m, t_abs) if len(t_abs) else np.array([])
    want = -sides if ingresso in RIMBALZO else sides
    return np.isfinite(f) & (f == want)


def maschera_filtro_barre(m: E.Market, side: int, filtro: str | None, ingresso: str) -> np.ndarray:
    """Per ogni barra 15m, True se il filtro ammette il lato con decisione alla chiusura della barra (placebo b)."""
    t_end = m.m0 + BAR * (np.arange(m.nb) + 1)
    if filtro is None:
        return np.ones(m.nb, bool)
    if filtro == "T":
        g = t_end // DAY
        return np.array([m.regime.get(int(x), 0) == side for x in g])
    f = folla(m, t_end)
    want = -side if ingresso in RIMBALZO else side
    return np.isfinite(f) & (f == want)


# ----------------------------------------------------------------------------------------------------------- R-ord
def scan_ordini(m: E.Market, levels: dict[int, np.ndarray], tol: float, delay: int, penetrazione: float = 0.0) -> list:
    """Esecuzioni possibili degli ordini fermi al livello. Per ogni giorno UTC con i suoi livelli e ogni cella [S, U] fra due
    livelli adiacenti: gli ordini long a S (target U) e short a U (target S) si armano a ogni minuto con chiusura in
    [S(1 + tol), U(1 - tol)] e sono attivi dal minuto a + 1 + delay; il long si cancella se un minuto successivo
    all'armamento tocca U (massimo >= U), lo short se tocca S (minimo <= S); tutto si cancella a fine giorno UTC. Esecuzione
    al primo minuto attivo con minimo < S (1 - penetrazione) (long) o massimo > U (1 + penetrazione) (short). Un'esecuzione
    per episodio di armamento: la successiva richiede un armamento dopo il minuto dell'esecuzione precedente."""
    out = []
    for d in sorted(levels):
        Ls = np.sort(np.asarray(levels[d], float))
        if len(Ls) < 2:
            continue
        i0 = (d - m.day0) * DAY
        if i0 < 0 or i0 >= m.n:
            continue
        i1 = min(i0 + DAY, m.n)
        c, h, lo = m.C[i0:i1], m.H[i0:i1], m.L[i0:i1]
        vc = np.isfinite(c)
        if not vc.any():
            continue
        cmin, cmax = np.nanmin(c), np.nanmax(c)
        idx = np.arange(i1 - i0)
        for i in range(len(Ls) - 1):
            S, U = Ls[i], Ls[i + 1]
            if not (S * (1 + tol) <= cmax and U * (1 - tol) >= cmin):
                continue
            with np.errstate(invalid="ignore"):
                inner = vc & (c >= S * (1 + tol)) & (c <= U * (1 - tol))
            if not inner.any():
                continue
            last_arm = np.maximum.accumulate(np.where(inner, idx, -1))
            for side in (1, -1):
                with np.errstate(invalid="ignore"):
                    if side > 0:
                        reset, fill = h >= U, lo < S * (1 - penetrazione)
                    else:
                        reset, fill = lo <= S, h > U * (1 + penetrazione)
                last_reset = np.maximum.accumulate(np.where(reset, idx, -1))
                # a(j) = ultimo armamento <= j - 1 - delay; r(j) = ultimo reset <= j - 1
                a_j = np.full(len(idx), -1)
                sh = 1 + delay
                if len(idx) > sh:
                    a_j[sh:] = last_arm[: len(idx) - sh]
                r_j = np.full(len(idx), -1)
                r_j[1:] = last_reset[:-1]
                cand = np.nonzero(fill & (a_j >= 0) & (r_j <= a_j))[0]
                prev = -1
                for j in cand:
                    if a_j[j] <= prev:
                        continue
                    prev = int(j)
                    out.append(dict(j=int(i0 + j), a=int(i0 + a_j[j]), side=side, level=float(S if side > 0 else U),
                                    target=float(U if side > 0 else S), day=int(d)))
    out.sort(key=lambda x: (x["j"], x["side"]))
    # stesso minuto, lati opposti: ambiguo
    jj = [x["j"] for x in out]
    for k, x in enumerate(out):
        x["ambiguo"] = (k > 0 and jj[k - 1] == x["j"] and out[k - 1]["side"] != x["side"]) or \
                       (k + 1 < len(out) and jj[k + 1] == x["j"] and out[k + 1]["side"] != x["side"])
    return out


# ----------------------------------------------------------------------------------------------------------- B
def scan_rotture(m: E.Market, levels: dict[int, np.ndarray], x_atr: float, avv: int) -> list:
    """Rotture: barra b con chiusura >= L + x * ATR[b] (long), almeno una delle `avv` chiusure precedenti < L e tutte
    < L + x * ATR[b] (prima chiusura oltre la soglia); short speculare. Più livelli nella stessa barra: il più lontano
    (long: il più alto). Long e short nella stessa barra: ambigui."""
    rmax = E._roll_extreme(m.Cb, avv, np.max)
    rmin = E._roll_extreme(m.Cb, avv, np.min)
    out = []
    for d in sorted(levels):
        Ls = np.sort(np.asarray(levels[d], float))
        if not len(Ls):
            continue
        j0 = (d - m.day0) * BPD
        if j0 < 0 or j0 >= m.nb:
            continue
        j1 = min(j0 + BPD, m.nb)
        C, A, P, Q = (x[j0:j1, None] for x in (m.Cb, m.atr15, rmin, rmax))
        L = Ls[None, :]
        with np.errstate(invalid="ignore"):
            up = (C >= L + x_atr * A) & (P < L) & (Q < L + x_atr * A)
            dn = (C <= L - x_atr * A) & (Q > L) & (P > L - x_atr * A)
        for b in np.nonzero(up.any(axis=1) | dn.any(axis=1))[0]:
            sides = []
            if up[b].any():
                sides.append((1, float(Ls[np.nonzero(up[b])[0].max()])))
            if dn[b].any():
                sides.append((-1, float(Ls[np.nonzero(dn[b])[0].min()])))
            for s, lev in sides:
                out.append(dict(b_dec=int(j0 + b), side=s, level=lev, day=int(d), ambiguo=len(sides) == 2))
    return out


def geometria_rottura(Ls: np.ndarray, L: float, side: int, close: float, atr: float, margine: float) -> dict:
    """Target = primo livello oltre la chiusura di decisione nella direzione della rottura; stop duro = livello precedente
    (dall'altra parte di L) -/+ margine * ATR; rientro = chiusura 15m dall'altra parte di L."""
    Ls = np.sort(np.asarray(Ls, float))
    if side > 0:
        oltre, prima = Ls[Ls > close], Ls[Ls < L]
        t = oltre[0] if len(oltre) else np.nan
        stop = prima[-1] - margine * atr if len(prima) else np.nan
    else:
        oltre, prima = Ls[Ls < close], Ls[Ls > L]
        t = oltre[-1] if len(oltre) else np.nan
        stop = prima[0] + margine * atr if len(prima) else np.nan
    return dict(t1=float(t), stop=float(stop))


# ----------------------------------------------------------------------------------------------------------- simulazione
def simula(m: E.Market, i_e: int, raw: float, fill: float, stop: float, tgt: float, side: int, cfg: DsCfg,
           fee_in: float, Kmin: int, solo_stop_primo: bool = False, rientro: tuple | None = None,
           extra: dict | None = None) -> dict | None:
    """Trade con capitale 1, rischio cfg.risk allo stop (nozionale massimo cfg.lev_cap). i_e = minuto d'ingresso.
    solo_stop_primo: ordine limite eseguito DENTRO il minuto i_e: in quel minuto si controlla solo lo stop (se tocca, stop;
    il target nello stesso minuto non conta), poi dal minuto dopo. Dal minuto controllato in poi: stesso minuto stop e target
    -> stop; apertura oltre lo stop -> uscita all'apertura; target come limite ma con commissione taker e slippage (prudente).
    rientro = (L, prima_barra): uscita all'apertura del minuto (b' + 1) * 15 + delay dopo la prima barra b' >= prima_barra
    con chiusura dall'altra parte di L. Uscita per tempo Kmin minuti dopo i_e. None se il prezzo eseguito è oltre lo stop."""
    dist = side * (fill - stop)
    if not dist > 0 or not side * (tgt - fill) > 0:
        return None
    qty = cfg.risk / dist
    capped = qty * fill > cfg.lev_cap
    if capped:
        qty = cfg.lev_cap / fill
    i_x = i_e + Kmin
    end_data = i_x >= m.n
    i_x = min(i_x, m.n)
    reason = None
    if solo_stop_primo:
        lo0 = m.L[i_e] if side > 0 else m.H[i_e]
        if np.isfinite(lo0) and side * (lo0 - stop) <= 0:
            px, reason, i_out = stop, "stop", i_e + 1
        k0 = i_e + 1
    else:
        k0 = i_e
    if reason is None:
        Lm, Hm, Om = m.L[k0:i_x], m.H[k0:i_x], m.O[k0:i_x]
        with np.errstate(invalid="ignore"):
            hit_s = (Lm <= stop) if side > 0 else (Hm >= stop)
            hit_t = (Hm >= tgt) if side > 0 else (Lm <= tgt)
        j_s = int(np.argmax(hit_s)) if hit_s.any() else None
        j_t = int(np.argmax(hit_t)) if hit_t.any() else None
        j_r = None
        if rientro is not None:
            Lr, b0 = rientro
            b1 = min((i_x - 1) // BAR, m.nb - 1)
            if b1 >= b0:
                Cb = m.Cb[b0:b1 + 1]
                with np.errstate(invalid="ignore"):
                    back = (Cb < Lr) if side > 0 else (Cb > Lr)
                if back.any():
                    ir = (b0 + int(np.argmax(back)) + 1) * BAR + cfg.delay
                    if ir < i_x and ir < m.n and np.isfinite(m.O[ir]):
                        j_r = ir - k0
        inf = 1 << 60
        js_, jt_, jr_ = (inf if x is None else x for x in (j_s, j_t, j_r))
        if jr_ < inf and jr_ <= min(js_, jt_):          # il rientro esce all'APERTURA del minuto: prima di stop e target
            px, reason, i_out = float(m.O[k0 + j_r]), "rientro", k0 + j_r
        elif js_ < inf and js_ <= jt_:                   # stesso minuto stop e target: prima lo stop
            o = Om[j_s]
            px = stop if np.isnan(o) else (min(o, stop) if side > 0 else max(o, stop))
            reason, i_out = "stop", k0 + j_s + 1
        elif jt_ < inf:
            o = Om[j_t]
            px = tgt if np.isnan(o) else (max(o, tgt) if side > 0 else min(o, tgt))
            reason, i_out = "target", k0 + j_t + 1
        else:
            px = m.O[i_x] if (not end_data and np.isfinite(m.O[i_x])) else m.C[m.last_valid[i_x - 1]]
            reason, i_out = ("fine_dati" if end_data else "tempo"), i_x
    exit_fill = px * (1 - side * cfg.slip)
    gross = side * qty * (exit_fill - fill)
    lordo = side * qty * (px - raw)
    fees = fee_in * qty * fill + cfg.fee * qty * exit_fill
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
    net = gross - fees + fund
    out = dict(asset=m.sym, day=int(t_in // DAY), t_in=int(t_in), t_out=int(t_end), side=side, reason=reason, entry=fill,
               raw=raw, stop=stop, targets=[tgt], gross=gross, fees=fees, funding=fund, r_eq=net, R=net / cfg.risk,
               R_lordo=lordo / cfg.risk, capped=bool(capped), notional=qty * fill, marks=marks, dist_pct=dist / fill,
               hit_t1=reason == "target")
    if extra:
        out.update(extra)
    return out


def _cool_ok(cool: list, t: int, lL: float, half: float) -> bool:
    return not any(u > t and abs(lL - v) < half for u, v in cool)


def run(m: E.Market, levels: dict[int, np.ndarray], cands: list, cfg: DsCfg) -> tuple[list, dict]:
    """Tutta la storia dell'asset, una posizione alla volta. R-conf: candidati filtrati e poi run_variant di dl_engine
    (identico a V1). R-ord e B: qui sotto. Ritorna (trade, conteggi)."""
    if cfg.ingresso == "conf":
        tc = cfg.trade_cfg()
        okf = filtro_vettoriale(m, [c["side"] for c in cands], [m.m0 + (c["b_dec"] + 1) * BAR for c in cands],
                                cfg.filtro, "conf")
        keep = [c for c, ok in zip(cands, okf) if c["ambiguo"] or ok]
        return E.run_variant(m, levels, keep, tc)
    okf = filtro_vettoriale(m, [c["side"] for c in cands],
                            [m.m0 + (c["j"] if cfg.ingresso == "ord" else (c["b_dec"] + 1) * BAR) for c in cands],
                            cfg.filtro, cfg.ingresso)
    out, cnt, free = [], {}, -1
    cool: list = []
    half = math.log1p(cfg.dist_livello) / 2
    lab = lambda k: cnt.__setitem__(k, cnt.get(k, 0) + 1)  # noqa: E731
    for c, ok_f in zip(cands, okf):
        if c["side"] not in cfg.lati:
            continue
        if c["ambiguo"]:
            lab("ambiguo")
            continue
        side = c["side"]
        if cfg.ingresso == "ord":
            j = c["j"]
            if c["a"] < free or j < free:
                lab("occupato")
                continue
            t_dec = j
        else:
            t_dec = (c["b_dec"] + 1) * BAR
            if t_dec < free:
                lab("occupato")
                continue
        lL = math.log(c["level"])
        if not _cool_ok(cool, t_dec, lL, half):
            lab("cooldown")
            continue
        if not ok_f:
            lab("filtro")
            continue
        if cfg.ingresso == "ord":
            b = j // BAR - 1
            atr = float(m.atr15[b]) if b >= 0 else float("nan")
            if not np.isfinite(atr):
                lab("senza_atr")
                continue
            o = m.O[j]
            L0 = c["level"]
            fill = (min(o, L0) if side > 0 else max(o, L0)) if np.isfinite(o) else L0
            stop = L0 - side * cfg.k_stop * atr
            tr = simula(m, j, fill, fill, stop, c["target"], side, cfg, cfg.fee_maker, cfg.K * BAR, solo_stop_primo=True,
                        extra=dict(level=L0, a=c["a"], b_dec=b, atr=atr, atr_pct=atr / L0, rr1=abs(c["target"] - fill) /
                                   abs(fill - stop) if fill != stop else float("nan")))
            i_e = j
        else:
            b = c["b_dec"]
            close, atr = float(m.Cb[b]), float(m.atr15[b])
            if not np.isfinite(atr):
                lab("senza_atr")
                continue
            g = geometria_rottura(levels[c["day"]], c["level"], side, close, atr, cfg.margine_atr)
            if not (np.isfinite(g["t1"]) and np.isfinite(g["stop"])):
                lab("senza_geometria")
                continue
            i_e = t_dec + cfg.delay
            if i_e >= m.n or np.isnan(m.O[i_e]):
                lab("dati")
                continue
            raw = float(m.O[i_e])
            fill = raw * (1 + side * cfg.slip)
            tr = simula(m, i_e, raw, fill, g["stop"], g["t1"], side, cfg, cfg.fee, cfg.K * BAR,
                        rientro=(c["level"], b + 1),
                        extra=dict(level=c["level"], b_dec=b, atr=atr, atr_pct=atr / close, close_dec=close,
                                   rr1=abs(g["t1"] - close) / abs(close - g["stop"])))
        if tr is None:
            lab("oltre_ingresso")
            continue
        lab("ingresso")
        out.append(tr)
        free = tr["t_out"] - m.m0
        cool.append((i_e + cfg.cooldown_h * 60, lL))
    return out, cnt


def candidati(m: E.Market, levels: dict, cfg: DsCfg) -> list:
    if cfg.ingresso == "ord":
        return scan_ordini(m, levels, cfg.tol_ord, cfg.delay, cfg.penetrazione)
    if cfg.ingresso == "conf":
        return E.scan(m, levels, cfg.sig_cfg())
    return scan_rotture(m, levels, cfg.x_atr, cfg.avv_rott)


def chiave_candidati(cfg: DsCfg) -> tuple:
    """Parametri da cui dipendono i candidati (per riusarli fra filtri)."""
    if cfg.ingresso == "ord":
        return ("ord", cfg.tol_ord, cfg.delay, cfg.penetrazione)
    if cfg.ingresso == "conf":
        return ("conf", cfg.tol_conf, cfg.avvicinamento, cfg.candele_rifiuto)
    return ("rott", cfg.x_atr, cfg.avv_rott)


# ----------------------------------------------------------------------------------------------------------- misure
def metrics(trades: list, day_from: int, day_to: int, start: float = 10_000.0) -> dict:
    """metrics di dl_engine + errore standard dell'R netto medio, durata media in ore, quota di uscite per rientro."""
    x = E.metrics(trades, day_from, day_to, start)
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    R = np.array([t["R"] for t in tr])
    x["seR"] = float(R.std(ddof=1) / math.sqrt(len(R))) if len(R) > 1 else float("nan")
    x["sdR"] = float(R.std(ddof=1)) if len(R) > 1 else float("nan")
    x["dur_h"] = float(np.mean([(t["t_out"] - t["t_in"]) / 60 for t in tr])) if tr else float("nan")
    x["rientro"] = (sum("rientro" in t["reason"] for t in tr) / len(tr)) if tr else float("nan")
    return x


def without_best(trades: list, day_from: int, day_to: int, k: int = 3, start: float = 10_000.0) -> dict:
    """Come dl_engine.without_best (toglie i k trade con il P&L in $ più alto nel conto), con le misure di metrics."""
    tr = [t for t in trades if day_from <= t["day"] <= day_to]
    _, pnl = E.replay(tr, day_from, day_to, start)
    top = set(sorted(range(len(pnl)), key=lambda i: -pnl[i][1])[:k])
    return metrics([p[0] for i, p in enumerate(pnl) if i not in top], day_from, day_to, start)


def equity_giornaliera(trades: list, day_from: int, day_to: int, start: float = 10_000.0) -> np.ndarray:
    return E.replay([t for t in trades if day_from <= t["day"] <= day_to], day_from, day_to, start)[0]


# ----------------------------------------------------------------------------------------------------------- placebo (b)
def bacini(m: E.Market, day_from: int, day_to: int, side: int, filtro: str | None, ingresso: str) -> dict:
    """Barre 15m del campione (decisione alla chiusura) con ATR finito e filtro ammesso per il lato, ordinate per ATR/prezzo."""
    b = np.arange(max(0, (day_from - m.day0) * BPD), min(m.nb - 1, (day_to - m.day0 + 1) * BPD))
    v = m.atr15[b] / m.Cb[b]
    ok = np.isfinite(v)
    if filtro is not None:
        ok &= maschera_filtro_barre(m, side, filtro, ingresso)[b]
    b, v = b[ok], v[ok]
    o = np.argsort(v, kind="stable")
    return dict(b=b[o], vol=v[o])


def placebo_ingressi(markets: dict, trades: list, pools: dict, cfg: DsCfg, B: int = 1000, seed: int = 0,
                     band: float = 0.01):
    """(b) ingressi casuali con la stessa geometria: per ogni trade reale una barra estratta dal bacino (asset, lato) del
    campione con ATR/prezzo vicino (+/- band dei ranghi) e filtro ammesso; ingresso all'apertura del minuto (b + 1) * 15 +
    ritardo; stop, target (e livello di rientro per B) alle stesse distanze in % del prezzo d'ingresso del trade reale; stessi
    costi (R-ord: commissione maker, nessuno slippage d'ingresso; R-conf e B: taker e slippage), stessa uscita per tempo.
    Statistica: R netto medio; p = (1 + #{placebo >= osservato o non definito}) / (B + 1)."""
    rng = np.random.default_rng(seed)
    obs = float(np.mean([t["R"] for t in trades])) if trades else float("nan")
    stats = np.full(B, np.nan)
    if not trades:
        return obs, float("nan"), stats
    plan = []
    for t in trades:
        c = pools[(t["asset"], t["side"])]
        N = len(c["b"])
        if N == 0:
            continue
        h = max(int(band * N), 1)
        lo = int(np.clip(np.searchsorted(c["vol"], t["atr_pct"]) - h, 0, max(N - 2 * h, 0)))
        hi = min(lo + 2 * h, N)
        ref = t["raw"]
        rel_s, rel_t = t["stop"] / ref - 1, t["targets"][0] / ref - 1
        rel_l = t["level"] / ref - 1 if cfg.ingresso == "rott" else None
        plan.append((markets[t["asset"]], c["b"], lo, hi, t["side"], rel_s, rel_t, rel_l))
    tc = cfg.trade_cfg()
    durate = []
    for k in range(B):
        Rs = []
        for m, cb, lo, hi, side, rs, rt, rl in plan:
            b = int(cb[rng.integers(lo, hi)])
            i_e = (b + 1) * BAR + cfg.delay
            if i_e >= m.n or np.isnan(m.O[i_e]):
                continue
            raw = float(m.O[i_e])
            if cfg.ingresso == "conf":
                tr = E.simula_trade(m, i_e, raw, raw * (1 + rs), [(1.0, raw * (1 + rt))], side, tc)
            elif cfg.ingresso == "ord":
                tr = simula(m, i_e, raw, raw, raw * (1 + rs), raw * (1 + rt), side, cfg, cfg.fee_maker, cfg.K * BAR)
            else:
                tr = simula(m, i_e, raw, raw * (1 + side * cfg.slip), raw * (1 + rs), raw * (1 + rt), side, cfg, cfg.fee,
                            cfg.K * BAR, rientro=(raw * (1 + rl), i_e // BAR))
            if tr is not None:
                Rs.append(tr["R"])
                if k < 20:
                    durate.append((tr["t_out"] - tr["t_in"]) / 60)
        stats[k] = np.mean(Rs) if Rs else np.nan
    p = (1 + int(np.sum(~(stats < obs)))) / (B + 1)
    placebo_ingressi.durata_h = float(np.mean(durate)) if durate else float("nan")
    return obs, p, stats


# ----------------------------------------------------------------------------------------------------------- sintetico
def mercato_sintetico(sym: str, days: int, seed: int, rho: float = 0.0, sticky: float = 1.0, oi: bool = True) -> E.Market:
    """synthetic_market di dl_engine + OI a 5 minuti (passeggiata casuale indipendente dal prezzo) e funding casuale
    (0,01% ± rumore), tendenza dalle chiusure giornaliere sintetiche. Nessun effetto del flusso sul prezzo."""
    m = E.synthetic_market(sym, days, seed=seed, rho=rho, sticky=sticky)
    rng = np.random.default_rng(seed + 1000)
    m.fund_r = 0.0001 + 0.0001 * rng.standard_normal(len(m.fund_t))
    if oi:
        m.oi_t = np.arange(m.m0, m.m0 + m.n, 5, dtype=np.int64)
        m.oi_v = 1e5 * np.exp(np.cumsum(0.002 * rng.standard_normal(len(m.oi_t))))
    else:
        m.oi_t, m.oi_v = np.array([], np.int64), np.array([])
    prepara_flusso(m)
    m.regime = regime_da_mercato(m)
    return m
