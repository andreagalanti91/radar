"""w33_verifica · motore di ricerca della "W3.3" proposta dalla revisione esterna (PREREG.md). Non modifica radar/.

Riscritto da zero dalla specifica (il codice esterno radar/weekly33.py non è disponibile). Il ciclo giornaliero è quello di
radar.weekly.simulate (W3.2): costanti, weekly_bars e _decide sono IMPORTATI da radar.weekly. A modifiche spente il motore
deve coincidere al centesimo con radar.weekly.simulate (controllo d'identità in identita.py, eseguito per primo).

Modifiche (tutte spente per default):
- R=(r_long, r_short): rischio allo stop iniziale (W3.2: 0,25/0,25); esposizione = min(1, r / (2,5·ATRw/close)).
- tp=(m, q): LONG, vende la quota q della quantità iniziale quando il massimo del giorno tocca ingresso + m·R
  (R = prezzo d'ingresso eseguito − stop iniziale); fill al livello (all'apertura se l'apertura è già oltre), con slippage e
  commissione spot; una volta per trade; nel giorno in cui scatta lo stop vale lo stop (nessuna presa). Ordine limite già
  presente sul mercato: nessun ritardo di esecuzione.
- xs=dict(q, a, b): SHORT, evento alla chiusura del giorno t (t > giorno d'ingresso, nessuna uscita nel giorno t, primo
  evento del trade): discesa (Rif − C[t]) ≥ a·ATRw con Rif = C[t−3] (il prezzo d'ingresso se t−3 precede l'ingresso),
  oppure (EMA21w − C[t]) ≥ b·ATRw; ATRw ed EMA21w dell'ultima settimana chiusa (aggiornati la domenica). Azione: chiude la
  quota q all'apertura successiva. a o b = None disattiva il ramo. Stesse definizioni di research/tp_capitolazione (A, B).
- forced_day={segnale: t}, forced_q: placebo, vende la quota forced_q di un LONG all'apertura dopo la chiusura del giorno t (indice).
- forced_mult={segnale: m}: placebo, livello del TP long a m·R per quel trade.
- block=[(lo, hi)]: nessun nuovo ingresso con esecuzione in [lo, hi] (togliere un trade).
- slip: slippage per lato su tutti i fill (W3.2: 0,1%).
- delay: ritardo di esecuzione degli ordini a mercato. 0 = W3.2. "1d" = apertura del giorno dopo per ordini settimanali,
  evento short e stop/trailing (stop: apertura del giorno dopo il tocco). Interi 4/8/12/24 = ore, con le candele orarie
  (hourly=DataFrame): ordini settimanali ed evento all'apertura dell'ora D del giorno di esecuzione (24: giorno dopo);
  stop/trailing all'apertura dell'ora (tocco + D), tocco = prima ora con minimo (massimo per gli short) oltre lo stop. I
  prezzi orari sono riscalati sull'apertura giornaliera del frame (rapporto ora/ora 0) per non mescolare fonti diverse.
  Approssimazioni (dichiarate): l'uscita ritardata si registra nel giorno del tocco; nel giorno d'ingresso ritardato lo stop
  si controlla sul minimo/massimo dell'intera giornata.
- size_hook(sim, i, side, wk, r) -> r effettivo (None o ≤ 0: ingresso saltato): tetto di rischio di portafoglio.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from radar import weekly as W  # noqa: E402

assert W.R_LONG == W.R_SHORT == 0.25 and W.STOP_K == W.TRAIL_K == 2.5, "W3.2 attesa: rischio 25%, 2,5 ATRw"


def hourly_grid(h: pd.DataFrame, days: pd.DatetimeIndex) -> dict:
    """Matrici giorno × 24 ore (apertura, massimo, minimo) allineate ai giorni del frame; ore mancanti riempite con la
    chiusura precedente (apertura = massimo = minimo)."""
    full = pd.date_range(days[0], days[-1] + pd.Timedelta(hours=23), freq="h")
    x = h.reindex(full)
    c = x["close"].ffill()
    o = x["open"].fillna(c.shift(1)).fillna(c)
    hi = x["high"].fillna(o)
    lo = x["low"].fillna(o)
    n = len(days)
    return {"o": o.to_numpy(float).reshape(n, 24), "h": hi.to_numpy(float).reshape(n, 24),
            "l": lo.to_numpy(float).reshape(n, 24), "miss": int(x["open"].isna().sum())}


class Sim:
    def __init__(self, f: pd.DataFrame, start: str = W.START, end: str | None = None, capital: float = 10000.0,
                 R: tuple = (W.R_LONG, W.R_SHORT), tp: tuple | None = None, xs: dict | None = None,
                 forced_day: dict | None = None, forced_q: float = 0.5, forced_mult: dict | None = None, block: list | None = None,
                 slip: float = W.SLIP, delay=0, hourly: pd.DataFrame | None = None, size_hook=None):
        f = f[f["close"].notna()]
        if end:
            f = f[f.index <= pd.Timestamp(end)]
        self.f, self.w, self.idx = f, W.weekly_bars(f), f.index
        self.O, self.H, self.L, self.C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.FU = f["funding"].fillna(0).to_numpy(float)
        self.t0 = self.idx.searchsorted(pd.Timestamp(start))
        self.capital, self.R, self.tp, self.xs, self.slip, self.delay = capital, R, tp, xs, slip, delay
        self.forced_day, self.forced_q, self.forced_mult = forced_day, forced_q, forced_mult
        self._last_i = None
        self.block = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in (block or [])]
        self.size_hook = size_hook
        self.hg = None
        if isinstance(delay, int) and delay > 0:
            if hourly is None:
                raise ValueError("ritardo in ore senza candele orarie")
            self.hg = hourly_grid(hourly, self.idx)
            self.hk = self.O / self.hg["o"][:, 0]          # riscalatura sull'apertura giornaliera del frame
        self.cash, self.qty, self.cost, self.side, self.pend, self.tr = 1.0, 0.0, 0.0, 0, None, None
        self.frate, self.fperp = W.FEE_PERP, 1.0
        self.trades, self.eq = [], np.full(len(self.idx), np.nan)
        self.n_tp = self.n_ev = self.n_skip = self.n_cap = 0

    # ------------------------------------------------------------------------------------------------ esecuzione
    def _lag_days(self) -> int:
        return 1 if self.delay in ("1d", 24) else 0

    def _mkt_px(self, i: int) -> float:
        """Prezzo grezzo (senza slippage) di un ordine a mercato eseguito nel giorno i (apertura + ritardo in ore)."""
        if isinstance(self.delay, int) and 0 < self.delay < 24:
            return float(self.hg["o"][i, self.delay] * self.hk[i])
        return float(self.O[i])

    def _stop_px(self, i: int, stop: float) -> float:
        """Prezzo grezzo d'uscita di uno stop toccato nel giorno i."""
        s, O = self.side, self.O
        if self.delay == 0:
            return min(O[i], stop) if s > 0 else max(O[i], stop)
        n = len(self.idx)
        if self.delay == "1d":
            return float(O[i + 1]) if i + 1 < n else float(self.C[i])
        k = self.hk[i]
        row = self.hg["l"][i] * k if s > 0 else self.hg["h"][i] * k
        hit = np.nonzero(row <= stop)[0] if s > 0 else np.nonzero(row >= stop)[0]
        h0 = int(hit[0]) if len(hit) else int(np.argmin(row) if s > 0 else np.argmax(row))
        t = h0 + self.delay
        d, hh = i + t // 24, t % 24
        if d >= n:
            return float(self.C[-1])
        return float(self.hg["o"][d, hh] * self.hk[d])

    def _close_part(self, frac: float, px: float) -> float:
        q, cst = self.qty * frac, self.cost * frac
        self.cash += q * px - cst - abs(q) * px * self.frate
        self.qty, self.cost = self.qty - q, self.cost - cst
        return q

    def _close_all(self, px: float, i: int, reason: str) -> None:
        self.cash += self.qty * px - self.cost - abs(self.qty) * px * self.frate
        tr = self.tr
        tr.update(exit=str(self.idx[i].date()), exit_px=round(px, 2), reason=reason, pnl=self.cash / tr["eq0"] - 1,
                  move=(px / tr["entry_px"] - 1) * self.side, i1=i)
        self.trades.append(tr)
        self.tr, self.qty, self.cost, self.side = None, 0.0, 0.0, 0

    def _blocked(self, day: pd.Timestamp) -> bool:
        return any(a <= day <= b for a, b in self.block)

    def _enter(self, i: int, p: dict) -> None:
        side, wk = p["side"], p["wk"]
        day = self.idx[i]
        if self._blocked(day):
            self.n_skip += 1
            return
        r = self.R[0] if side > 0 else self.R[1]
        if self.size_hook is not None:
            r2 = self.size_hook(self, i, side, wk, r)
            if r2 is None or r2 <= 0:
                self.n_cap += 1
                return
            if r2 < r:
                self.n_cap += 1
            r = r2
        lt = 1.0 * min(1.0, r / (W.STOP_K * wk["atr"] / wk["close"]))
        fs = min(lt, 1.0) / lt if side > 0 else 0.0
        self.frate, self.fperp = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP, 1 - fs
        px = self._mkt_px(i) * (1 + self.slip * side)
        q = side * lt * self.cash / px
        self.qty, self.cost = q, q * px
        self.cash -= abs(q) * px * self.frate
        self.side = side
        tr = dict(signal=str(p["day"].date()), entry=str(day.date()), side="long" if side > 0 else "short",
                  entry_px=round(px, 2), sig_close=float(wk["close"]), atr=float(wk["atr"]), expo=round(lt, 3),
                  market="spot" if side > 0 else "perp", eq0=self.cash + abs(q) * px * self.frate,
                  stop0=float(wk["close"] - side * W.STOP_K * wk["atr"]), best=self.O[i], curatr=float(wk["atr"]),
                  curema=float(wk["ema21"]), i0=i, r=r, part_done=0, part_day=None, part_px=None, part_kind=None)
        tr["stop"] = tr["stop0"]
        R1 = abs(px - tr["stop0"])
        m = None
        if side > 0 and self.tp is not None:
            m = self.tp[0]
            if self.forced_mult is not None:
                m = self.forced_mult.get(tr["signal"])
        tr["tp_lvl"] = (px + m * R1) if m is not None else None
        self.tr = tr

    # ------------------------------------------------------------------------------------------------ giorno
    def step_open(self, i: int) -> None:
        p = self.pend
        if p is None or i < p["at"]:
            return
        k = p["k"]
        if k == "exit" and self.side:
            self._close_all(self._mkt_px(i) * (1 - self.slip * self.side), i, p["reason"])
        elif k == "enter" and not self.side:
            self._enter(i, p)
        elif k == "part" and self.side:
            px = self._mkt_px(i) * (1 - self.slip * self.side)
            self._close_part(p["q"], px)
            self.tr.update(part_done=1, part_day=str(self.idx[i].date()), part_px=round(px, 2), part_kind=p["kind"])
            self.n_ev += 1
        self.pend = None

    def _event(self, i: int) -> bool:
        tr, C, s = self.tr, self.C, self.side
        if tr["part_done"] or i <= tr["i0"]:
            return False
        if s > 0:
            return self.forced_day is not None and self.forced_day.get(tr["signal"]) == i
        x = self.xs
        if x is None:
            return False
        if x.get("a") is not None:
            ref = C[i - 3] if i - 3 >= tr["i0"] else tr["entry_px"]
            if (ref - C[i]) >= x["a"] * tr["curatr"]:
                return True
        if x.get("b") is not None and (tr["curema"] - C[i]) >= x["b"] * tr["curatr"]:
            return True
        return False

    def step_rest(self, i: int) -> None:
        idx, H, L, C = self.idx, self.H, self.L, self.C
        day = idx[i]
        s = self.side
        if s:
            tr = self.tr
            tl = tr["best"] - s * W.TRAIL_K * tr["curatr"]
            stop = max(tr["stop"], tl) if s > 0 else min(tr["stop"], tl)
            tr["stop"] = stop
            if (s > 0 and L[i] <= stop) or (s < 0 and H[i] >= stop):
                px = self._stop_px(i, stop) * (1 - self.slip * s)
                self._close_all(px, i, "stop" if stop == tr["stop0"] else "trail")
            else:
                if tr["tp_lvl"] is not None and not tr["part_done"] and H[i] >= tr["tp_lvl"]:
                    px = max(self.O[i], tr["tp_lvl"]) * (1 - self.slip)
                    self._close_part(self.tp[1], px)
                    tr.update(part_done=1, part_day=str(day.date()), part_px=round(px, 2), part_kind="tp")
                    self.n_tp += 1
                self.cash -= self.fperp * self.qty * C[i] * self.FU[i]
                tr["best"] = max(tr["best"], C[i]) if s > 0 else min(tr["best"], C[i])
        self.eq[i] = self.cash + (self.qty * C[i] - self.cost if self.side else 0.0)
        lag = self._lag_days()
        if day.dayofweek == 6 and day in self.w.index:
            wk = self.w.loc[day]
            if self.side:
                self.tr["curatr"], self.tr["curema"] = float(wk["atr"]), float(wk["ema21"])
            d = W._decide(wk, self.side)
            if d and (self.pend is None or self.pend["k"] == "part"):
                self.pend = (dict(k="exit", reason=d[1], at=i + 1 + lag) if d[0] == "exit" else
                             dict(k="enter", side=d[1], wk=wk, day=day, at=i + 1 + lag))
        if self.side and self.pend is None and self._event(i):
            q = self.xs["q"] if self.side < 0 else self.forced_q
            self.pend = dict(k="part", q=q, kind="xs" if self.side < 0 else "placebo", t=i, at=i + 1 + lag)

    def run(self) -> dict:
        for i in range(self.t0, len(self.idx)):
            self.step_open(i)
            self.step_rest(i)
        return self.result()

    def result(self) -> dict:
        idx, t0 = self.idx, self.t0
        out = {"trades": self.trades, "equity": pd.Series(self.eq[t0:], idx[t0:]) * self.capital, "weekly": self.w,
               "open": None, "pending": None, "index": idx, "n_tp": self.n_tp, "n_ev": self.n_ev, "n_skip": self.n_skip,
               "n_cap": self.n_cap}
        if self.side:
            i = len(idx) - 1
            tr = self.tr
            out["open"] = dict(tr, last=float(self.C[i]), move=(self.C[i] / tr["entry_px"] - 1) * self.side,
                               pnl=(self.eq[i] / tr["eq0"] - 1),
                               pnl_close=(self.eq[i] - abs(self.qty) * self.C[i] * self.frate) / tr["eq0"] - 1, i1=None)
        if self.pend is not None and self.pend["k"] in ("exit", "enter"):
            p = self.pend
            out["pending"] = {"kind": p["k"], "arg": p.get("reason", p.get("side")), "date": None}
        return out

    # ------------------------------------------------------------------------------------------------ portafoglio
    def risk_now(self) -> float:
        """Rischio aperto in unità di equity iniziale: perdita se il prezzo andasse allo stop corrente (≥ 0)."""
        if not self.side:
            return 0.0
        i = self._last_i
        if i is None:
            return 0.0
        d = (self.C[i] - self.tr["stop"]) if self.side > 0 else (self.tr["stop"] - self.C[i])
        return abs(self.qty) * max(0.0, d)

    def equity_now(self) -> float:
        i = self._last_i
        if i is None or np.isnan(self.eq[i]):
            return self.cash
        return float(self.eq[i])


def simulate(f: pd.DataFrame, **kw) -> dict:
    return Sim(f, **kw).run()


def portfolio(frames: dict, start: str, end: str | None = None, capital: dict | None = None, R: dict | None = None,
              cap: float | None = None, **kw) -> dict:
    """BTC ed ETH con capitali separati (10.000 $ ciascuno) in parallelo giorno per giorno. cap = tetto congiunto: al momento
    di un ingresso il rischio allo stop iniziale (r·equity dell'asset) non può superare cap × (equity BTC + equity ETH) −
    rischio aperto dell'altro asset (quantità × distanza dallo stop corrente alla chiusura precedente). kw per asset:
    kw_<ASSET>=dict(...) oppure comuni."""
    capital = capital or {a: 10000.0 for a in frames}
    R = R or {a: (W.R_LONG, W.R_SHORT) for a in frames}
    sims: dict[str, Sim] = {}

    def hook_for(a: str):
        def hook(sim: Sim, i: int, side: int, wk, r: float):
            if cap is None:
                return r
            eq_a = sim.cash * capital[a]            # flat all'ingresso: equity = liquidità
            tot, risk_o = eq_a, 0.0
            for b, sb in sims.items():
                if b != a and sb._last_i is not None:
                    tot += sb.equity_now() * capital[b]
                    risk_o += sb.risk_now() * capital[b]
            room = cap * tot - risk_o
            return min(r, room / eq_a) if eq_a > 0 else None
        return hook

    for a, f in frames.items():
        extra = dict(kw.get(f"kw_{a}", {}))
        common = {k: v for k, v in kw.items() if not k.startswith("kw_")}
        sims[a] = Sim(f, start=start, end=end, capital=capital[a], R=R[a], size_hook=hook_for(a), **(common | extra))
    days = sorted(set().union(*[set(s.idx[s.t0:]) for s in sims.values()]))
    pos = {a: {d: j for j, d in enumerate(s.idx)} for a, s in sims.items()}
    for d in days:
        live = [(a, pos[a].get(d)) for a in sims]
        for a, j in live:                       # aperture di tutti gli asset prima delle sessioni
            if j is not None and j >= sims[a].t0:
                sims[a].step_open(j)
        for a, j in live:
            if j is not None and j >= sims[a].t0:
                sims[a].step_rest(j)
                sims[a]._last_i = j
    res = {a: s.result() for a, s in sims.items()}
    eq = sum(r["equity"].reindex(pd.DatetimeIndex(days)).ffill().fillna(capital[a]) for a, r in res.items())
    return {"assets": res, "equity": eq}
