"""revisione_gen27 · parti comuni: frame, motore giornaliero con varianti di uscita (G) e motore orario per i ritardi (H).
Costi, rischio, soglie e decisioni sono letti da radar.weekly AL MOMENTO della chiamata (così `cambia` vale anche qui). radar/ non si tocca.
G con le opzioni predefinite coincide con radar.weekly.simulate (controllo in prove.py, sezione 0)."""
from __future__ import annotations

import contextlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import radar.data as D  # noqa: E402
from radar import weekly as W  # noqa: E402
from radar.features import build_features  # noqa: E402

CACHE = Path(os.environ.get("ES_CACHE", "/tmp/claude-0/s/465421424736/scratchpad/min/build"))
DAY = pd.Timedelta(days=1)
righe: list[str] = []


def p(*a) -> None:
    s = " ".join(str(x) for x in a); righe.append(s); print(s, flush=True)


@contextlib.contextmanager
def cambia(**k):
    old = {a: getattr(W, a) for a in k}
    for a, v in k.items(): setattr(W, a, v)
    try: yield
    finally:
        for a, v in old.items(): setattr(W, a, v)


SENZA_DIST = dict(FUND_HOT=9.0, FUND_COLD=-9.0)     # nessuna uscita per distribuzione, né sui long né sugli short


def frames() -> dict:
    """Stessa costruzione di research/revisione_dic22/revisione.py: BTC18 = archivio lungo + dati del tool, BTC21 = tool, ETH21 = tool."""
    ft = build_features(D.load_all()); ft = ft[ft["close"].notna()]
    old = pd.read_csv(ROOT / "research/w32_ufficiale/f_lungo.csv.gz", index_col=0, parse_dates=True)
    fl = pd.concat([old[old.index < ft.index[0]], ft[[c for c in old if c in ft]]]).sort_index()
    for c in ("pf14z", "funding"):
        fl[c] = ft[c].reindex(fl.index).fillna(old[c].reindex(fl.index))
    fe = build_features(D.load_asset("ETH")); fe = fe[fe["close"].notna()]
    return {"BTC18": (fl, "2018-01-01"), "BTC21": (ft, "2021-01-01"), "ETH21": (fe, "2021-01-01")}


def num(e: pd.Series) -> dict:
    e = e / e.iloc[0]; y = (e.index[-1] - e.index[0]).days / 365.25
    c = float(e.iloc[-1]) ** (1 / y) - 1; dd = float((e / e.cummax() - 1).min())
    return dict(fin=10000 * float(e.iloc[-1]), cagr=100 * c, dd=100 * dd, mar=c / abs(dd) if dd else np.nan)


def tutte(r: dict) -> list:
    """Operazioni chiuse + aperta (pnl della aperta = alla chiusura dell'ultimo giorno, commissione d'uscita esclusa)."""
    return r["trades"] + ([dict(r["open"], reason="aperta", exit=None)] if r["open"] else [])


# ======================================================================================= G: giornaliero, varianti di uscita
def G(f: pd.DataFrame, start: str, iniziale: bool = True, trailing: str = "si", fisso: float | None = None, long_perp: bool = False,
      blocca: set | None = None, w: pd.DataFrame | None = None) -> dict:
    """W3.2 con stop diversi. iniziale=False: niente stop fisso all'ingresso. trailing: "si" (W3.2), "no", "utile" (conta solo quando il suo
    livello è già dalla parte del guadagno rispetto all'ingresso). fisso = perdita in frazione della QUOTA (capitale del conto all'ingresso)
    alla quale si esce, misurata sul prezzo prima dei costi d'uscita; vale il livello più protettivo fra quelli attivi. La dimensione della
    posizione resta quella di W3.2. blocca = domeniche in cui l'ingresso è vietato. Dopo uno stop si rientra, come W3.2, alla prima domenica
    con le condizioni vere."""
    f = f[f["close"].notna()]; w = W.weekly_bars(f) if w is None else w
    idx = f.index; O, H, L, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close")); FU = f["funding"].fillna(0).to_numpy(float)
    dom = {d: w.loc[d] for d in w.index if d in f.index}
    cash, q, cost, side, pend, tr = 1.0, 0.0, 0.0, 0, None, None
    trades, t0 = [], idx.searchsorted(pd.Timestamp(start)); eq = np.full(len(idx), np.nan); liv = np.full(len(idx), np.nan)

    def chiudi(px, i, mot):
        nonlocal cash, q, cost, side, tr
        cash += q * px - cost - abs(q) * px * fr
        tr.update(exit=str(idx[i].date()), i1=i, exit_px=px, reason=mot, pnl=cash / tr["eq0"] - 1, move=(px / tr["entry_px"] - 1) * side)
        trades.append(tr); tr, q, cost, side = None, 0.0, 0.0, 0

    for i in range(t0, len(idx)):
        g = idx[i]
        if pend is not None:
            if pend[0] == "exit" and side: chiudi(O[i] * (1 - W.SLIP * side), i, pend[1])
            elif pend[0] == "enter" and not side:
                side, wk = pend[1], pend[2]
                lt = W.exposure(side, wk["close"], wk["atr"]); perp = side < 0 or long_perp
                fr, fp = (W.FEE_PERP, 1.0) if perp else (W.FEE_SPOT, 0.0)
                px = O[i] * (1 + W.SLIP * side); q = side * lt * cash / px; cost = q * px; eq0 = cash; cash -= abs(q) * px * fr
                s0 = float(wk["close"] - side * W.STOP_K * wk["atr"])
                fx = None if fisso is None else px * (1 - side * fisso / lt)
                tr = dict(signal=str(pend[3].date()), entry=str(g.date()), i0=i, side="long" if side > 0 else "short", entry_px=px, expo=lt, eq0=eq0,
                          stop0=s0, sig_close=float(wk["close"]), atr=float(wk["atr"]), best=O[i], curatr=float(wk["atr"]), best0=O[i], fund=0.0)
                s = s0 if iniziale else None; tr["stop"] = s
            pend = None
        if side:
            tl = tr["best"] - side * W.TRAIL_K * tr["curatr"]
            piu = max if side > 0 else min
            if trailing == "si" or (trailing == "utile" and side * (tl - tr["entry_px"]) > 0):
                tr["stop"] = tl if tr["stop"] is None else piu(tr["stop"], tl)
            lv = tr["stop"]
            if fx is not None: lv = fx if lv is None else piu(lv, fx)
            liv[i] = np.nan if lv is None else lv
            if lv is not None and ((side > 0 and L[i] <= lv) or (side < 0 and H[i] >= lv)):
                px = (min(O[i], lv) if side > 0 else max(O[i], lv)) * (1 - W.SLIP * side)
                chiudi(px, i, "fisso" if lv == fx else "stop" if lv == tr["stop0"] else "trail")
            else:
                pag = fp * q * C[i] * FU[i]; cash -= pag; tr["fund"] += -pag / tr["eq0"]
                tr["best"] = piu(tr["best"], C[i])
        eq[i] = cash + (q * C[i] - cost if side else 0.0)
        if g.dayofweek == 6 and g in dom:
            wk = dom[g]
            if side: tr["curatr"] = float(wk["atr"])
            d = W._decide(wk, side)
            if d and d[0] == "enter" and blocca and str(g.date()) in blocca: d = None
            pend = d + (wk, g) if d else None
    op = None
    if side:
        i = len(idx) - 1; op = dict(tr, i1=i, last=C[i], pnl=eq[i] / tr["eq0"] - 1, move=(C[i] / tr["entry_px"] - 1) * side)
    return dict(trades=trades, open=op, equity=pd.Series(eq[t0:], idx[t0:]), weekly=w, liv=pd.Series(liv[t0:], idx[t0:]), t0=t0)


# ======================================================================================= H: orario, ritardi di esecuzione
def orarie(asset: str, mercato: str = "spot") -> pd.DataFrame:
    z = np.load(CACHE / {("BTC", "spot"): "BTCUSDT_abs_spot.npz", ("ETH", "spot"): "ETHUSDT_abs_spot.npz", ("BTC", "perp"): "BTCUSDT_1m.npz",
                         ("ETH", "perp"): "ETHUSDT_1m.npz"}[(asset, mercato)])
    h = z["t"].astype(np.int64) // 60
    i0 = np.r_[0, np.flatnonzero(np.diff(h)) + 1]; i1 = np.r_[i0[1:], len(h)] - 1
    d = pd.DataFrame(dict(o=z["o"][i0], h=np.maximum.reduceat(z["h"], i0), l=np.minimum.reduceat(z["l"], i0), c=z["c"][i1]),
                     index=pd.to_datetime(h[i0] * 3600, unit="s")).astype(float)
    full = pd.date_range(d.index[0], d.index[-1], freq="h"); buchi = len(full) - len(d)
    d = d.reindex(full); d["c"] = d["c"].ffill()
    for k in "ohl": d[k] = d[k].fillna(d["c"])
    d.attrs["buchi"] = buchi
    return d


def HH(f: pd.DataFrame, h: pd.DataFrame, start: str, d_in: int = 0, d_out: int = 0, ordine: bool = True, L: int = 0,
       hp: pd.DataFrame | None = None, w: pd.DataFrame | None = None) -> dict:
    """Modello = W3.2 (livelli, decisioni) sulle ore spot; utente = chi lo segue in ritardo.
    d_in / d_out: ore di ritardo su ingresso e uscita programmati del lunedì 00:00 UTC. ordine=True: stop-market sull'exchange; il trailing
    nuovo della mezzanotte si sposta L ore dopo. ordine=False: nessun ordine, si esce a mercato all'apertura dell'ora t+1+L dopo il tocco nell'ora t.
    Con ordine=True e L>0, se il livello nuovo è toccato prima dello spostamento, si esce come con l'avviso (o sul vecchio ordine, se arriva prima).
    Ingresso in ritardo annullato se nel frattempo il modello è uscito. hp = ore del perpetuo: gli short dell'utente (prezzi e ordine) stanno lì."""
    f = f[f["close"].notna()]; f = f[f.index <= h.index[-1].normalize()]; w = W.weekly_bars(f) if w is None else w
    idx = f.index; C = f["close"].to_numpy(float); FU = f["funding"].fillna(0).to_numpy(float); t0 = idx.searchsorted(pd.Timestamp(start))
    a = h.reindex(pd.date_range(idx[t0], idx[-1] + pd.Timedelta(hours=23), freq="h")); S = [a[k].to_numpy() for k in "ohlc"]
    Pp = [hp.reindex(a.index)[k].to_numpy() for k in "ohlc"] if hp is not None else S
    dom = {d: w.loc[d] for d in w.index if d in f.index}
    cash, q, cost, us, u, trades, eq, ann = 1.0, 0.0, 0.0, 0, None, [], np.full(len(idx), np.nan), 0
    ms, m, pend = 0, None, None                       # modello: lato, stato, decisione
    tin = tout = None                                 # (ora d'ingresso, lato, settimana) e (ora d'uscita, motivo) dell'utente

    def fuori(px, i, mot):
        nonlocal cash, q, cost, us, u, tout
        px *= 1 - W.SLIP * us; cash += q * px - cost - abs(q) * px * fr
        u.update(exit=str(idx[i].date()), reason=mot, pnl=cash / u["eq0"] - 1); trades.append(u); q = cost = 0.0; us, u, tout = 0, None, None

    for i in range(t0, len(idx)):
        b = (i - t0) * 24
        if pend is not None:                          # lunedì 00:00: il modello esegue
            if pend[0] == "exit":
                ms, m = 0, None
                if us: tout = tout or (b + d_out, pend[1])
                if tin: tin = None; ann += 1
            else:
                ms, wk = pend[1], pend[2]; O = S[0][b]
                m = dict(best=O, atr=float(wk["atr"]), stop=float(wk["close"] - ms * W.STOP_K * wk["atr"]), nasce=b, st=[])
                tin = (b + d_in, ms, wk, pend[3])
            pend = None
        if ms:
            tl = m["best"] - ms * W.TRAIL_K * m["atr"]; m["stop"] = max(m["stop"], tl) if ms > 0 else min(m["stop"], tl)
            m["st"].append((b, m["stop"]))
        for t in range(b, b + 24):
            if us and tout and t >= tout[0]:
                fuori((Pp if us < 0 else S)[0][t], i, tout[1])
            if tin and not us and t >= tin[0]:
                us, wk = tin[1], tin[2]; B = Pp if us < 0 else S
                lt = W.exposure(us, wk["close"], wk["atr"]); fr, fp = (W.FEE_SPOT, 0.0) if us > 0 else (W.FEE_PERP, 1.0)
                px = B[0][t] * (1 + W.SLIP * us); eq0 = cash; q = us * lt * cash / px; cost = q * px; cash -= abs(q) * px * fr
                u = dict(signal=str(tin[3].date()), entry=str(idx[i].date()), side="long" if us > 0 else "short", entry_px=px, eq0=eq0, expo=lt,
                         st=m["st"], t=t); tin = None
            if us:                                    # ordine sull'exchange dell'utente
                lv = None
                if ordine:
                    st = [s for (x, s) in u["st"] if x + L <= t or x <= u["t"]]; lv = st[-1]
                B = Pp if us < 0 else S
                if lv is not None and ((us > 0 and B[2][t] <= lv) or (us < 0 and B[1][t] >= lv)):
                    fuori(min(B[0][t], lv) if us > 0 else max(B[0][t], lv), i, "stop")
            if ms and ((ms > 0 and S[2][t] <= m["stop"]) or (ms < 0 and S[1][t] >= m["stop"])):   # il modello esce al tocco
                ms, m = 0, None
                if tin: tin = None; ann += 1
                if us: tout = min(tout, (t + 1 + L, "avviso")) if tout else (t + 1 + L, "avviso")
        if us: cash -= fp * q * C[i] * FU[i]
        if ms: m["best"] = max(m["best"], C[i]) if ms > 0 else min(m["best"], C[i])
        eq[i] = cash + (q * C[i] - cost if us else 0.0)
        g = idx[i]
        if g.dayofweek == 6 and g in dom:
            wk = dom[g]
            if ms: m["atr"] = float(wk["atr"])
            d = W._decide(wk, ms); pend = d + (wk, g) if d else None
    op = dict(u, pnl=eq[-1] / u["eq0"] - 1) if us else None
    return dict(trades=trades, open=op, equity=pd.Series(eq[t0:], idx[t0:]), annullati=ann)
