"""margini_w32 · motore di ricerca per le idee H1–H6 della revisione esterna (PREREG.md). Non modifica radar/.

Estende research/w33_verifica/motore.py (già verificato identico a radar.weekly.simulate): la classe Sim eredita da quella
di w33_verifica esecuzione, ritardi in ore, slippage, blocchi, evento "eccesso short" e contabilità; qui si riscrivono solo
l'ingresso (_enter), il giorno (step_rest), l'evento (_event) e la chiusura (_close_all) per aggiungere le modifiche.
TUTTE le modifiche sono spente per default: a modifiche spente il motore deve coincidere al centesimo con
radar.weekly.simulate (identita.py, eseguito per primo).

Segnali settimanali — bars(f, ...), ricalcolati dalle colonne di radar.weekly.weekly_bars:
- h_in, h_out (H1): banda sul flusso. Ingresso long solo con flusso > +h_in (short: < −h_in); l'uscita per distribuzione
  richiede flusso < −h_out (long) / > +h_out (short). h = 0 è W3.2.
- mag (placebo H1): serie settimanale la cui grandezza |mag| sostituisce |flusso| nel confronto con h (il SEGNO resta
  quello vero).
- fund=(hot, cold) (H2a): soglie assolute sul funding medio 7 giorni (W3.2: +0,0009 / −0,0003).
- fund_z=z (H2b): distribuzione long se funding_z ≥ z, short se funding_z ≤ −z (funding_z = z-score 180 giorni del funding
  medio 7 giorni, colonna di radar.features, ultimo valore della settimana); il flusso resta com'è.
- fund_alt (placebo H2): serie settimanale che sostituisce fund7 (H2a) o funding_z (H2b).
- mode="noflow" (H6 primario): W3.2 senza filtro di flusso e senza distribuzione (long = regime + EMA21 + F1; short =
  regime + EMA21). mode="S" (H6 secondario): nessun long; short a ogni chiusura settimanale sotto la EMA21w.

Ciclo giornaliero — Sim(...):
- trail_mode (H3): None = W3.2 (ATRw corrente, aggiornato ogni domenica, a cricchetto); "best" = ATRw del momento in cui
  la miglior chiusura si aggiorna (chandelier); "entry" = ATRw della settimana del segnale per tutto il trade. Il cricchetto
  resta sempre. trail_k: moltiplicatore del trailing (W3.2: 2,5; lo stop iniziale resta 2,5).
- skip_k, skip_dir (H4a): all'esecuzione, se |prezzo grezzo − chiusura del segnale| > skip_k·ATRw (skip_dir="abs") oppure
  se il prezzo si è mosso nella direzione del trade di oltre skip_k·ATRw (skip_dir="adverse") l'ingresso salta; la domenica
  successiva la regola decide di nuovo. skip_signals (placebo H4a): domeniche di segnale da saltare.
- anchor (H4b): "stop" = stop iniziale = prezzo d'ingresso eseguito − lato·2,5·ATRw (esposizione invariata, sulla chiusura
  del segnale); "stop+expo" = anche l'esposizione calcolata sul prezzo eseguito.
- cut=(n, fattore) (H5): dopo n stop consecutivi in perdita (uscita "stop" o "trail" con P&L del trade < 0, definizione di
  radar/guard.py: un trade chiuso in altro modo azzera il conteggio) il rischio R dei nuovi ingressi è moltiplicato per
  fattore finché un trade non chiude con P&L > 0. half_idx (placebo H5): numeri d'ordine degli ingressi a rischio dimezzato.
- forced_day={segnale: t}, forced_q (placebo H6): vende la quota forced_q del trade (long o short) all'apertura dopo la
  chiusura del giorno t; se forced_day non è None l'evento xs è ignorato.
- bars=DataFrame: barre settimanali già calcolate (placebo); hg=dict: griglia oraria già calcolata.
Ereditati da w33_verifica: R, xs, block, slip, delay (0, 4/8/12/24 ore con hourly=, "1d"), size_hook, tp (non usato).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[1]
sys.path.insert(0, str(ROOT))
_spec = importlib.util.spec_from_file_location("motore33", QUI.parent / "w33_verifica" / "motore.py")
M33 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M33)
W = M33.W
hourly_grid = M33.hourly_grid

STOP_REASONS = ("stop", "trail")          # come radar/guard.py


# ---------------------------------------------------------------------------------------------------- segnali settimanali
def ruota(s: pd.Series, k: int) -> pd.Series:
    """Rotazione circolare di k giorni dei soli valori validi (placebo: stessa distribuzione, tempi sbagliati)."""
    v = s.dropna()
    out = s.copy()
    out.loc[v.index] = np.roll(v.to_numpy(), k)
    return out


def settimanale(s: pd.Series) -> pd.Series:
    return s.resample("W-SUN").last()


def bars(f: pd.DataFrame, h_in: float = 0.0, h_out: float = 0.0, mag: pd.Series | None = None, fund: tuple | None = None,
         fund_z: float | None = None, fund_alt: pd.Series | None = None, mode: str = "w32") -> pd.DataFrame:
    w = W.weekly_bars(f)
    if h_in == 0 and h_out == 0 and mag is None and fund is None and fund_z is None and fund_alt is None and mode == "w32":
        return w                                                    # W3.2: colonne di radar.weekly, nessun ricalcolo
    c, fl = w["close"], w["flow"]
    up = (c > w["sma"]) & (w["ema20"] > w["ema20"].shift(1))
    dn = (c < w["sma"]) & (w["sma"] < w["sma"].shift(4)) & (w["ema20"] < w["ema20"].shift(1))
    m = fl.abs() if mag is None else mag.reindex(w.index).abs()
    f_long, f_short = (fl > 0) & (m > h_in), (fl < 0) & (m > h_in)
    d_long, d_short = (fl < 0) & (m > h_out), (fl > 0) & (m > h_out)
    if fund_z is None:
        fu = w["fund7"] if fund_alt is None else fund_alt.reindex(w.index)
        hot, cold = fund if fund is not None else (W.FUND_HOT, W.FUND_COLD)
        is_hot, is_cold = fu > hot, fu < cold
    else:
        fz = (settimanale(f["funding_z"]) if fund_alt is None else fund_alt).reindex(w.index)
        is_hot, is_cold = fz >= fund_z, fz <= -fund_z
    w = w.copy()
    if mode == "w32":
        w["long"] = (up & (c > w["ema21"]) & f_long & w["f1_ok"]).fillna(False)
        w["short"] = (dn & (c < w["ema21"]) & f_short).fillna(False)
        w["dist_long"] = (is_hot & d_long).fillna(False)
        w["dist_short"] = (is_cold & d_short).fillna(False)
    elif mode == "noflow":
        w["long"] = (up & (c > w["ema21"]) & w["f1_ok"]).fillna(False)
        w["short"] = (dn & (c < w["ema21"])).fillna(False)
        w["dist_long"] = w["dist_short"] = False
    elif mode == "S":
        w["long"] = False
        w["short"] = (c < w["ema21"]).fillna(False)
        w["dist_long"] = w["dist_short"] = False
    else:
        raise ValueError(mode)
    return w


# ---------------------------------------------------------------------------------------------------- ciclo giornaliero
class Sim(M33.Sim):
    def __init__(self, f: pd.DataFrame, bars: pd.DataFrame | None = None, trail_mode: str | None = None,
                 trail_k: float = W.TRAIL_K, skip_k: float | None = None, skip_dir: str = "abs",
                 skip_signals: set | None = None, anchor: str | None = None, cut: tuple | None = None,
                 half_idx: set | None = None, hg: dict | None = None, **kw):
        delay, hourly = kw.pop("delay", 0), kw.pop("hourly", None)
        super().__init__(f, delay=0, **kw)
        self.delay = delay
        if isinstance(delay, int) and delay > 0:
            if hg is None and hourly is None:
                raise ValueError("ritardo in ore senza candele orarie")
            self.hg = hg if hg is not None else hourly_grid(hourly, self.idx)
            self.hk = self.O / self.hg["o"][:, 0]
        if bars is not None:
            self.w = bars
        if trail_mode not in (None, "best", "entry") or skip_dir not in ("abs", "adverse") or \
                anchor not in (None, "stop", "stop+expo"):
            raise ValueError("opzione non valida")
        self.trail_mode, self.trail_k = trail_mode, trail_k
        self.skip_k, self.skip_dir, self.skip_signals = skip_k, skip_dir, skip_signals
        self.anchor, self.cut, self.half_idx = anchor, cut, half_idx
        self.nstop, self.reduced, self.n_ent, self.n_half = 0, False, 0, 0
        self.skips: list[dict] = []
        self._upd = False

    # -------------------------------------------------------------------------------------------- ingresso
    def _enter(self, i: int, p: dict) -> None:
        side, wk = p["side"], p["wk"]
        day = self.idx[i]
        if self._blocked(day):
            self.n_skip += 1
            return
        sig = str(p["day"].date())
        raw = self._mkt_px(i)
        gap = (raw - float(wk["close"])) / float(wk["atr"])            # distanza dalla chiusura del segnale, in ATRw
        far = False
        if self.skip_signals is not None and sig in self.skip_signals:
            far = True
        elif self.skip_k is not None:
            far = (abs(gap) > self.skip_k) if self.skip_dir == "abs" else (side * gap > self.skip_k)
        if far:
            self.skips.append(dict(signal=sig, day=str(day.date()), side="long" if side > 0 else "short", px=round(raw, 2),
                                   sig_close=float(wk["close"]), gap_atr=round(gap, 3)))
            return
        r = self.R[0] if side > 0 else self.R[1]
        half = False
        if self.cut is not None and self.reduced:
            r, half = r * self.cut[1], True
        if self.half_idx is not None and self.n_ent in self.half_idx:
            r, half = r * 0.5, True
        if self.size_hook is not None:
            r2 = self.size_hook(self, i, side, wk, r)
            if r2 is None or r2 <= 0:
                self.n_cap += 1
                return
            if r2 < r:
                self.n_cap += 1
            r = r2
        px = raw * (1 + self.slip * side)
        ref = px if self.anchor == "stop+expo" else wk["close"]
        lt = 1.0 * min(1.0, r / (W.STOP_K * wk["atr"] / ref))
        fs = min(lt, 1.0) / lt if side > 0 else 0.0
        self.frate, self.fperp = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP, 1 - fs
        q = side * lt * self.cash / px
        self.qty, self.cost = q, q * px
        self.cash -= abs(q) * px * self.frate
        self.side = side
        base = px if self.anchor else wk["close"]
        tr = dict(signal=sig, entry=str(day.date()), side="long" if side > 0 else "short",
                  entry_px=round(px, 2), sig_close=float(wk["close"]), atr=float(wk["atr"]), expo=round(lt, 3),
                  market="spot" if side > 0 else "perp", eq0=self.cash + abs(q) * px * self.frate,
                  stop0=float(base - side * W.STOP_K * wk["atr"]), best=self.O[i], curatr=float(wk["atr"]),
                  curema=float(wk["ema21"]), i0=i, r=r, half=half, ord=self.n_ent, gap_atr=round(gap, 3),
                  atr_best=float(wk["atr"]), part_done=0, part_day=None, part_px=None, part_kind=None, tp_lvl=None)
        tr["stop"] = tr["stop0"]
        self.tr = tr
        self.n_ent += 1
        self.n_half += half

    # -------------------------------------------------------------------------------------------- chiusura (H5)
    def _close_all(self, px: float, i: int, reason: str) -> None:
        super()._close_all(px, i, reason)
        t = self.trades[-1]
        if t["pnl"] > 0:
            self.nstop, self.reduced = 0, False
        elif reason in STOP_REASONS and t["pnl"] < 0:
            self.nstop += 1
            if self.cut is not None and self.nstop >= self.cut[0]:
                self.reduced = True
        else:
            self.nstop = 0

    # -------------------------------------------------------------------------------------------- evento parziale
    def _event(self, i: int) -> bool:
        tr, C = self.tr, self.C
        if tr["part_done"] or i <= tr["i0"]:
            return False
        if self.forced_day is not None:
            return self.forced_day.get(tr["signal"]) == i
        x = self.xs
        if self.side > 0 or x is None:
            return False
        if x.get("a") is not None:
            ref = C[i - 3] if i - 3 >= tr["i0"] else tr["entry_px"]
            if (ref - C[i]) >= x["a"] * tr["curatr"]:
                return True
        if x.get("b") is not None and (tr["curema"] - C[i]) >= x["b"] * tr["curatr"]:
            return True
        return False

    # -------------------------------------------------------------------------------------------- giorno
    def _trail_atr(self, tr: dict) -> float:
        if self.trail_mode is None:
            return tr["curatr"]
        return tr["atr_best"] if self.trail_mode == "best" else tr["atr"]

    def step_rest(self, i: int) -> None:
        idx, H, L, C = self.idx, self.H, self.L, self.C
        day = idx[i]
        s = self.side
        self._upd = False
        if s:
            tr = self.tr
            tl = tr["best"] - s * self.trail_k * self._trail_atr(tr)
            stop = max(tr["stop"], tl) if s > 0 else min(tr["stop"], tl)
            tr["stop"] = stop
            if (s > 0 and L[i] <= stop) or (s < 0 and H[i] >= stop):
                px = self._stop_px(i, stop) * (1 - self.slip * s)
                self._close_all(px, i, "stop" if stop == tr["stop0"] else "trail")
            else:
                self.cash -= self.fperp * self.qty * C[i] * self.FU[i]
                old = tr["best"]
                tr["best"] = max(tr["best"], C[i]) if s > 0 else min(tr["best"], C[i])
                if tr["best"] != old:
                    tr["atr_best"], self._upd = tr["curatr"], True
        self.eq[i] = self.cash + (self.qty * C[i] - self.cost if self.side else 0.0)
        lag = self._lag_days()
        if day.dayofweek == 6 and day in self.w.index:
            wk = self.w.loc[day]
            if self.side:
                self.tr["curatr"], self.tr["curema"] = float(wk["atr"]), float(wk["ema21"])
                if self._upd:                       # miglior chiusura aggiornata oggi: vale l'ATRw della settimana appena chiusa
                    self.tr["atr_best"] = float(wk["atr"])
            d = W._decide(wk, self.side)
            if d and (self.pend is None or self.pend["k"] == "part"):
                self.pend = (dict(k="exit", reason=d[1], at=i + 1 + lag) if d[0] == "exit" else
                             dict(k="enter", side=d[1], wk=wk, day=day, at=i + 1 + lag))
        if self.side and self.pend is None and self._event(i):
            forced = self.forced_day is not None
            self.pend = dict(k="part", q=self.forced_q if forced else self.xs["q"], kind="placebo" if forced else "xs",
                             t=i, at=i + 1 + lag)

    def result(self) -> dict:
        out = super().result()
        out.update(skips=self.skips, n_half=self.n_half, n_ent=self.n_ent)
        return out


def prep(f: pd.DataFrame, end: str | None = None) -> pd.DataFrame:
    f = f[f["close"].notna()]
    return f[f.index <= pd.Timestamp(end)] if end else f


def simulate(f: pd.DataFrame, sig: dict | None = None, end: str | None = None, **kw) -> dict:
    """sig = argomenti di bars() (segnali settimanali); kw = argomenti di Sim. Senza sig e senza kw: W3.2."""
    f = prep(f, end)
    if "bars" not in kw and sig:
        kw["bars"] = bars(f, **sig)
    return Sim(f, **kw).run()
