"""esame_w32 · MOTORE veloce di W3.2 e ricostruzione delle regole provate (PREREG.md §4). Non modifica radar/.

`corsa` rifà il ciclo di radar.weekly.simulate a partire da condizioni settimanali già calcolate, così il flusso può essere
rimescolato migliaia di volte senza rifare medie e ATR. Con i parametri di W3.2 coincide al centesimo con radar.weekly.simulate
(test_es.py su dati sintetici, es_run.py --verifica sui frame reali). Costanti di costo, rischio e soglie sono IMPORTATE da
radar.weekly. I giorni di decisione diversi dalla domenica usano radar.weekly.simulate stesso su un calendario traslato."""
from __future__ import annotations

import numpy as np
import pandas as pd

import es_dati as ED

W = ED.W


# ================================================================================================ contesto
def contesto(f: pd.DataFrame, start: str) -> dict:
    """Array giornalieri, giorni di decisione (domeniche complete), flusso e funding settimanali del frame."""
    f = f[f["close"].notna()]
    idx = f.index
    w = W.weekly_bars(f)
    pos = idx.get_indexer(w.index)
    ok = pos >= 0                            # domeniche presenti nei dati: solo lì radar.weekly.simulate decide
    pos = pos[ok]
    fu = f["funding"].fillna(0).to_numpy(float)
    return dict(f=f, idx=idx, t0=int(idx.searchsorted(pd.Timestamp(start))), n=len(idx), w=w, ok=ok, dj=pos,
                O=f["open"].to_numpy(float).tolist(), H=f["high"].to_numpy(float).tolist(), L=f["low"].to_numpy(float).tolist(),
                C=f["close"].to_numpy(float).tolist(), FU=fu.tolist(), Cn=f["close"].to_numpy(float), FUn=fu,
                flow=w["flow"].to_numpy(float)[ok], fund7=w["fund7"].to_numpy(float)[ok])


def condizioni(cx: dict, sma: int | None = None, ema: int | None = None, f1: bool = True) -> dict:
    """Condizioni di PREZZO alla chiusura della settimana (niente flusso). sma/ema None = W3.2 (40, 20 e uscita 21)."""
    w = cx["w"]
    c = w["close"]
    if sma is None and ema is None:
        s, e20, e21 = w["sma"], w["ema20"], w["ema21"]
    else:
        sma, ema = sma or W.SMA, ema or W.EMA_T
        s, e20 = c.rolling(sma).mean(), c.ewm(span=ema, adjust=False).mean()
        e21 = c.ewm(span=ema + W.EMA_X - W.EMA_T, adjust=False).mean()
    up = (c > s) & (e20 > e20.shift(1))
    dn = (c < s) & (s < s.shift(4)) & (e20 < e20.shift(1))
    if f1:
        above = (c > s).astype(int)
        eta = above.groupby((above == 0).cumsum()).cumsum()
        ok = (eta < W.OLD_TREND) | ((w["macd"] > w["macd_sig"]) & (w["macd"] > 0))
    else:
        ok = pd.Series(True, index=c.index)
    m = cx["ok"]
    return dict(pl=(up & (c > e21) & ok).fillna(False).to_numpy(bool)[m], ps=(dn & (c < e21)).fillna(False).to_numpy(bool)[m],
                e21=e21.to_numpy(float)[m], close=c.to_numpy(float)[m], atr=w["atr"].to_numpy(float)[m],
                hot=(cx["fund7"] > W.FUND_HOT), cold=(cx["fund7"] < W.FUND_COLD))


INGRESSO, USCITA = ("vero", "nessuno"), ("vero", "nessuna", "solo_funding")


def segnali(cd: dict, flow_in: np.ndarray | None, flow_out: np.ndarray | None, uscita: str = "vero") -> tuple:
    """(long, short, dist_long, dist_short). flow_in None = nessun filtro di flusso all'ingresso; uscita: "vero" = funding e
    flusso (W3.2), "solo_funding" = basta il funding, "nessuna" = niente uscita per distribuzione. NaN nel flusso = falso."""
    with np.errstate(invalid="ignore"):
        lo = cd["pl"] if flow_in is None else cd["pl"] & (flow_in > 0)
        sh = cd["ps"] if flow_in is None else cd["ps"] & (flow_in < 0)
        if uscita == "nessuna":
            z = np.zeros(len(lo), bool)
            return lo, sh, z, z
        if uscita == "solo_funding":
            return lo, sh, cd["hot"], cd["cold"]
        return lo, sh, cd["hot"] & (flow_out < 0), cd["cold"] & (flow_out > 0)


# ================================================================================================ simulazione
def corsa(cx: dict, cd: dict, seg: tuple, k: float | None = None, short_ok: bool = True, r_long: float | None = None,
          stato: bool = False) -> dict:
    """W3.2 con condizioni date. Ritorna equity (np, da 1,0, dal giorno t0), operazioni; con stato=True anche le serie giornaliere
    di quantità, cassa, costo e livello dello stop del giorno (per esposizione e calo dentro la giornata)."""
    O, H, L, C, FU, n, t0, dj = cx["O"], cx["H"], cx["L"], cx["C"], cx["FU"], cx["n"], cx["t0"], cx["dj"]
    k = W.TRAIL_K if k is None else k
    rl, rs, SL = (W.R_LONG if r_long is None else r_long), W.R_SHORT, W.SLIP
    lon, sho, dl, ds = (np.asarray(x).tolist() for x in seg)
    wc, wa, we = cd["close"].tolist(), cd["atr"].tolist(), cd["e21"].tolist()
    dd = dj.tolist()
    m = len(dd)
    eq = np.empty(n)
    Q = np.zeros(n); CASH = np.empty(n); COST = np.zeros(n); PXU = np.full(n, np.nan); STOP = np.full(n, np.nan)
    trades = []
    cash = 1.0
    i = t0                                   # primo giorno non ancora simulato
    j = int(np.searchsorted(dj, t0))         # prima settimana di decisione
    while True:
        # ------------------------------------------------ flat: cerca il prossimo ingresso
        side = 0
        while j < m:
            if lon[j]:
                side = 1
                break
            if sho[j] and short_ok:
                side = -1
                break
            j += 1
        if side == 0 or dd[j] + 1 >= n:
            eq[i:] = cash
            CASH[i:] = cash
            break
        e = dd[j] + 1                        # ingresso all'apertura del giorno dopo la domenica
        eq[i:e] = cash
        CASH[i:e] = cash
        cl, at = wc[j], wa[j]
        lt = min(1.0, (rl if side > 0 else rs) / (k * at / cl))
        fs = 1.0 if side > 0 else 0.0
        fr, fp = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP, 1 - fs
        px0 = O[e] * (1 + SL * side)
        eq0 = cash
        q = side * lt * cash / px0
        cost = q * px0
        cash -= abs(q) * px0 * fr
        stop = cl - side * k * at
        stop0, best = stop, O[e]
        j += 1
        nd = dd[j] if j < m else n + 9       # prossima domenica di decisione
        esc = None                           # motivo dell'uscita all'apertura
        d = e
        uscita = None
        while d < n:
            if esc is not None:
                px = O[d] * (1 - SL * side)
                cash += q * px - cost - abs(q) * px * fr
                uscita = (d, px, esc, True)
                break
            Q[d], CASH[d], COST[d] = q, cash, cost
            tl = best - side * k * at
            if side > 0:
                if tl > stop:
                    stop = tl
                tocco = L[d] <= stop
            else:
                if tl < stop:
                    stop = tl
                tocco = H[d] >= stop
            STOP[d] = stop
            if tocco:
                px = (min(O[d], stop) if side > 0 else max(O[d], stop)) * (1 - SL * side)
                cash += q * px - cost - abs(q) * px * fr
                eq[d] = cash
                PXU[d] = px
                uscita = (d, px, "stop" if stop == stop0 else "trail", False)
                break
            c = C[d]
            cash -= fp * q * c * FU[d]
            if side > 0:
                if c > best:
                    best = c
            elif c < best:
                best = c
            eq[d] = cash + q * c - cost
            if d == nd:
                at = wa[j]
                if (wc[j] < we[j]) if side > 0 else (wc[j] > we[j]):
                    esc = "ema"
                elif dl[j] if side > 0 else ds[j]:
                    esc = "dist"
                j += 1
                nd = dd[j] if j < m else n + 9
            d += 1
        if uscita is None:                   # posizione aperta alla fine dei dati
            trades.append(dict(i0=e, i1=n - 1, side=side, expo=lt, reason="aperta", px0=px0, px1=C[-1], stop0=stop0, stop=stop,
                               pnl=eq[n - 1] / eq0 - 1))
            break
        ie, px, mot, apertura = uscita
        trades.append(dict(i0=e, i1=ie, side=side, expo=lt, reason=mot, px0=px0, px1=px, stop0=stop0, stop=stop, pnl=cash / eq0 - 1))
        if apertura:                         # uscita all'apertura: nel resto del giorno si è fuori (decisione possibile la stessa domenica)
            eq[ie] = cash
            CASH[ie] = cash
        i = ie + 1
        while j < m and dd[j] < ie:
            j += 1
        if i >= n:
            break
    r = dict(eq=eq[t0:], trades=trades)
    if stato:
        r.update(Q=Q, CASH=CASH, COST=COST, PXU=PXU, STOP=STOP)
    return r


def w32(cx: dict, stato: bool = False) -> dict:
    cd = condizioni(cx)
    return corsa(cx, cd, segnali(cd, cx["flow"], cx["flow"]), stato=stato)


def esposizione(cx: dict, r: dict) -> np.ndarray:
    """Esposizione con segno tenuta nel giorno (quantità × prezzo di riferimento / equity precedente), 0 da flat; dal giorno t0."""
    t0, n = cx["t0"], cx["n"]
    q = r["Q"]
    prec = np.r_[np.nan, cx["Cn"][:-1]]
    e = np.r_[1.0, r["eq"][:-1]]
    return np.nan_to_num(q[t0:n] * prec[t0:n] / e)


# ================================================================================================ giorni di decisione (Q3)
GIORNI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]


def corsa_giorno(f: pd.DataFrame, start: str, dow: int) -> dict:
    """W3.2 con decisione alla chiusura del giorno `dow` (0 = lunedì … 6 = domenica), eseguita all'apertura del giorno dopo.
    Si trasla il calendario di 6 − dow giorni e si chiama radar.weekly.simulate senza toccarlo: candele da 7 giorni che
    finiscono in quel giorno, flusso = media dei 3 giorni che finiscono il giorno prima, funding dei 7 giorni fino a quel giorno."""
    g = f.copy()
    s = pd.Timedelta(days=6 - dow)
    g.index = g.index + s
    r = W.simulate(g, start=str((pd.Timestamp(start) + s).date()))
    r["equity"].index = r["equity"].index - s
    for t in r["trades"] + ([r["open"]] if r["open"] else []):
        for c in ("signal", "entry", "exit"):
            if t.get(c):
                t[c] = str((pd.Timestamp(t[c]) - s).date())
    return r


# ================================================================================================ rimescolamento del flusso (Q2)
def ordine_blocchi(n_set: int, blocco: int, rng: np.random.Generator) -> tuple[int, np.ndarray]:
    """(scarto iniziale, chiave casuale di ogni blocco di calendario). Le chiavi sono comuni a tutti gli asset della stessa
    estrazione, così la correlazione dei flussi fra monete resta."""
    return int(rng.integers(0, blocco)), rng.random(n_set // blocco + 2)


def rimescola(flow: np.ndarray, sett: np.ndarray, vivi: np.ndarray, blocco: int, scarto: int, chiavi: np.ndarray) -> np.ndarray:
    """Flusso settimanale con i blocchi di `blocco` settimane consecutive messi in ordine casuale. sett = numero di settimana di
    calendario (comune fra gli asset), vivi = settimane del periodo di prova con flusso valido (solo quelle si scambiano: stessa
    distribuzione, stessa memoria dentro il blocco, nessun legame con il prezzo). Le altre settimane restano com'erano."""
    out = flow.copy()
    i = np.flatnonzero(vivi)
    if not len(i):
        return out
    b = (sett[i] + scarto) // blocco
    ub, inv = np.unique(b, return_inverse=True)
    ordine = np.argsort(chiavi[ub], kind="stable")
    src = np.concatenate([i[inv == u] for u in ordine])
    out[i] = flow[src]
    return out


# ================================================================================================ regole provate (Q1)
def griglia_w() -> list:
    """Famiglia di W2/W3 (stesse leve provate nel progetto): SMA × EMA × trailing × F1 × flusso × distribuzione × short."""
    g = []
    for sma in (30, 40, 50):
        for ema in (15, 20, 26):
            for k in (2.0, 2.5, 3.0):
                for f1 in (True, False):
                    for fl in (0, 1, 3, 7):
                        for ds in (True, False):
                            for sh in (True, False):
                                g.append(dict(tipo="W", sma=sma, ema=ema, k=k, f1=f1, fl=fl, ds=ds, sh=sh))
    return g


def griglia_semplici() -> list:
    """Famiglie classiche settimanali (W1, TA1, MACD, mappe): solo long e long/short."""
    g = []
    for ls in (False, True):
        g += [dict(tipo="sma", a=a, ls=ls) for a in (10, 20, 30, 40, 50)]
        g += [dict(tipo="x", a=a, b=b, ls=ls) for a, b in ((10, 30), (13, 34), (10, 40), (20, 50))]
        g += [dict(tipo="mom", a=a, ls=ls) for a in (4, 8, 13, 26)]
        g += [dict(tipo="macd", a=a, b=b, c=c, ls=ls) for a, b, c in ((8, 21, 5), (12, 26, 9), (19, 39, 9), (6, 19, 4), (10, 24, 7))]
        g += [dict(tipo="don", a=a, b=b, ls=ls) for a, b in ((10, 5), (20, 10), (26, 13))]
        g += [dict(tipo="rsi", a=14, ls=ls)]
    return g


def flusso_n(cx: dict, n: int) -> np.ndarray:
    """Flusso settimanale con media a n giorni, sempre ritardato di un giorno (n = 3 è W3.2)."""
    if n == W.FLOW_N:
        return cx["flow"]
    s = cx["f"]["pf14z"].rolling(n, min_periods=max(1, min(n, 2))).mean().shift(1)
    return s.reindex(cx["w"].index).to_numpy(float)[cx["ok"]]


def _stato_semplice(c: pd.Series, p: dict) -> np.ndarray:
    t = p["tipo"]
    if t == "sma":
        x = np.sign(c - c.rolling(p["a"]).mean())
    elif t == "x":
        x = np.sign(c.rolling(p["a"]).mean() - c.rolling(p["b"]).mean())
    elif t == "mom":
        x = np.sign(c / c.shift(p["a"]) - 1)
    elif t == "macd":
        m = c.ewm(span=p["a"], adjust=False).mean() - c.ewm(span=p["b"], adjust=False).mean()
        x = np.sign(m - m.ewm(span=p["c"], adjust=False).mean())
    elif t == "rsi":
        d = c.diff()
        u, g = d.clip(lower=0).ewm(alpha=1 / p["a"], adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / p["a"], adjust=False).mean()
        x = np.sign(100 - 100 / (1 + u / g) - 50)
    else:
        hi, lo = c.rolling(p["a"]).max().shift(1), c.rolling(p["b"]).min().shift(1)
        v, s = [], 0.0
        for a_, h_, l_ in zip(c, hi, lo):
            s = 1.0 if a_ > h_ else (-1.0 if a_ < l_ else s)
            v.append(s)
        x = pd.Series(v, index=c.index)
    x = x.fillna(0).to_numpy(float)
    return x if p["ls"] else np.maximum(x, 0.0)


def pannello(cx: dict) -> tuple[np.ndarray, np.ndarray, int]:
    """(esposizioni configurazioni × giorni, costi configurazioni × giorni in frazione del capitale, riga di W3.2). Il rendimento
    approssimato del giorno è esposizione × variazione di chiusura − funding degli short − costi (stessa formula per tutte)."""
    t0, n = cx["t0"], cx["n"]
    righe, costi, iw = [], [], -1
    fl = {k: flusso_n(cx, k) for k in (1, 3, 7)}
    cds = {}
    for p in griglia_w():
        ch = (p["sma"], p["ema"], p["f1"])
        if ch not in cds:
            cds[ch] = condizioni(cx, p["sma"], p["ema"], p["f1"])
        cd = cds[ch]
        fi = fl[p["fl"]] if p["fl"] else None
        r = corsa(cx, cd, segnali(cd, fi, fl[p["fl"] or 3], "vero" if p["ds"] else "nessuna"), k=p["k"], short_ok=p["sh"], stato=True)
        x = esposizione(cx, r)
        k = np.zeros(n - t0)
        for t in r["trades"]:
            cst = (W.FEE_SPOT if t["side"] > 0 else W.FEE_PERP) + W.SLIP
            k[t["i0"] - t0] += t["expo"] * cst
            if t["reason"] != "aperta":
                k[t["i1"] - t0] += t["expo"] * cst
        if p == dict(tipo="W", sma=W.SMA, ema=W.EMA_T, k=W.TRAIL_K, f1=True, fl=W.FLOW_N, ds=True, sh=True):
            iw = len(righe)
        righe.append(x); costi.append(k)
    c = cx["w"]["close"]
    for p in griglia_semplici():
        s = _stato_semplice(c, p)[cx["ok"]]
        x = np.zeros(n)
        for a, d in enumerate(cx["dj"]):
            x[d + 1:] = s[a]
        x = x[t0:]
        dx = np.abs(np.diff(np.r_[0.0, x]))
        righe.append(x); costi.append(dx * (W.FEE_SPOT + W.SLIP))
    assert iw >= 0
    return np.array(righe), np.array(costi), iw
