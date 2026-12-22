"""w32_unita · motore: nucleo W3.2, opzioni sul segnale BTC, conto altcoin a posti limitati. Funzioni pure."""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE.parent / "due_motori"), str(HERE.parent / "premi"), str(HERE.parent / "coro")]
import coro as K  # noqa: E402
import dm as E  # noqa: E402

A0, A1 = "2021-01-01", "2026-11-30"
LIQ, POSTI, QUOTA = 50e6, 3, 0.20


# ---------------------------------------------------------------- opzioni
def bs(tipo: str, s: float, k: float, t: float, v: float) -> float:
    if t <= 0: return max(s - k, 0.0) if tipo == "C" else max(k - s, 0.0)
    d = (math.log(s / k) + v * v * t / 2) / (v * math.sqrt(t)); n = lambda x: (1 + math.erf(x / math.sqrt(2))) / 2  # noqa: E731
    c = s * n(d) - k * n(d - v * math.sqrt(t))
    return c if tipo == "C" else c - s + k


def operazioni_opzioni() -> list[dict]:
    """Operazioni dal 2021: contratto, date, volatilità d'ingresso e moltiplicatore netto del premio (prezzi veri)."""
    import json
    d = pd.read_csv(HERE.parent / "opzioni_import/storico_prezzi_veri.csv"); out = []
    for r in d[(d["entra"] >= A0) & (d["esce"] != "aperta")].itertuples():
        _, sc, k, t = r.contratto.split("-"); sc = pd.to_datetime(sc, format="%d%b%y")
        out.append(dict(n=r.n, entra=pd.Timestamp(r.entra), fine=min(sc, pd.Timestamp(r.esce)), scad=sc, k=float(k), tipo=t, iv=r.iv_vera, mult=r.mult))
    x = json.loads((ROOT / "data/opzioni_carta.json").read_text())[0]
    out.append(dict(n=23, entra=pd.Timestamp(x["entra"]), fine=pd.Timestamp(x["chiusa"]), scad=pd.Timestamp(x["scadenza"]), k=x["strike"], tipo="P", iv=0.3987, mult=x["incasso"] / x["spesa"]))
    return out


def conto_opzioni(rw: pd.Series, close: pd.Series, ops: list[dict], quota: float = 0.05, ingressi=()) -> tuple[pd.Series, list[dict]]:
    """Conto BTC: W3.2 sul (1 − quota) del conto più un'opzione a ogni segnale, premio = quota del conto all'ingresso.
    DEVIAZIONE 1: il capitale di W3.2 si fissa agli `ingressi` di W3.2 e poi segue solo i propri rendimenti; utili e perdite
    dell'opzione entrano nella posizione di W3.2 soltanto all'ingresso successivo."""
    ix = rw.index; b = np.ones(len(ix)); viva, esiti = None, []; da = {o["entra"]: o for o in ops}; ing = set(pd.to_datetime(list(ingressi)))
    prima, w = 1.0, 1.0 - quota; fermo = quota                                # conto = w (W3.2) + fermo (liquidità) + opzione
    for i, g in enumerate(ix):
        if g in ing: val = prima - w - fermo; w = (1 - quota) * prima; fermo = prima - w - val
        w *= 1 + rw.iloc[i]
        if g in da:
            o = da[g]; viva = dict(o, premio=quota * prima, v0=bs(o["tipo"], close.shift(1).get(g, close[g]), o["k"], (o["scad"] - g).days / 365, o["iv"])); fermo -= viva["premio"]
        val = 0.0
        if viva:
            if g >= viva["fine"]:
                fermo += viva["premio"] * viva["mult"]; esiti.append(dict(n=viva["n"], entra=viva["entra"], fine=g, premio=viva["premio"], utile=viva["premio"] * (viva["mult"] - 1))); viva = None
            else: val = viva["premio"] * bs(viva["tipo"], close[g], viva["k"], (viva["scad"] - g).days / 365, viva["iv"]) / viva["v0"]
        prima = b[i] = w + fermo + val
    return pd.Series(b, ix), esiti


# ---------------------------------------------------------------- altcoin
def verso(trades: list[dict], ix: pd.DatetimeIndex) -> pd.Series:
    """Verso di W3.2 all'apertura di ogni giorno. DEVIAZIONE 2: se esce all'apertura (ema, dist) quel giorno è già fuori."""
    v = pd.Series(0, ix)
    for t in trades:
        g = pd.Timestamp(t.get("exit") or ix[-1])
        if t.get("reason") in ("ema", "dist"): g -= pd.Timedelta(days=1)
        v[pd.Timestamp(t["entry"]):g] = 1 if t["side"] == "long" else -1
    return v


def moneta(f: pd.DataFrame, g: int) -> tuple[list[dict], pd.Series] | None:
    """W3.2 con chiusura nel giorno g su una serie (colonne open, high, low, close, funding, pf14z): operazioni ed equity del conto."""
    f = f[f["close"].notna()]
    if len(f) < 320: return None
    r = K.fase(g).simulate(f, max(pd.Timestamp(A0), f.index[300]).strftime("%Y-%m-%d"))
    tr = [dict(t, fine=t["exit"], aperta=False) for t in r["trades"]]
    if r["open"]: tr.append(dict(r["open"], fine=str(f.index[-1].date()), aperta=True))
    return tr, r["equity"].dropna()


def scegli(cand: dict[str, tuple], M: dict, btc: pd.Series, var: str, posti: int = POSTI) -> list[dict]:
    """Operazioni prese, in ordine di data. cand: serie → (operazioni, equity); btc: verso di W3.2 su BTC giorno per giorno."""
    cal = M["cal"]; col = {s: k for k, s in enumerate(M["serie"])}; per = {}; d = E.D(liq_min=LIQ)
    for s, (tr, eq) in cand.items():
        for t in tr: per.setdefault(pd.Timestamp(t["entry"]), []).append((s, t, eq))
    aperte, prese = [], []
    for g in sorted(per):
        aperte = [x for x in aperte if x["fine"] > g]                       # chi esce oggi libera il posto
        i = cal.get_loc(g) - 2; amm = E.ammesse(M, i, d); ok = np.flatnonzero(amm)
        if not len(ok): continue
        rango = ((pd.Series(M["S"][i, ok]).rank() - 1) / max(len(ok) - 1, 1)).to_numpy(); rk = dict(zip(ok, rango)); c = []
        for s, t, eq in per[g]:
            k = col[s]; v = 1 if t["side"] == "long" else -1
            if k not in rk or any(x["serie"] == s for x in aperte): continue
            forza = rk[k] if v > 0 else 1 - rk[k]
            if var in ("S2", "S3", "S4") and btc.get(g, 0) != v: continue
            if var in ("S3", "S4") and forza < 1 - QUOTA: continue
            if var == "S4" and v > 0: continue
            c.append((-forza, s, t, eq, v, M["liq"][i, k]))
        for _, s, t, eq, v, liq in sorted(c, key=lambda z: z[:2])[:max(posti - len(aperte), 0)]:
            x = dict(serie=s, lato=v, entra=g, fine=pd.Timestamp(t["fine"]), expo=t["expo"], aperta=t["aperta"], extra=(0.002 if liq < 100e6 else 0.0) * t["expo"], eq=eq, i=i)
            e0 = eq[eq.index < g]; e0 = float(e0.iloc[-1]) if len(e0) else 1.0
            x["e0"] = e0; x["pnl"] = float(eq[x["fine"]]) / e0 - 1 - x["extra"]; aperte.append(x); prese.append(x)
    return prese


def conto_alt(prese: list[dict], ix: pd.DatetimeIndex, posti: int = POSTI) -> pd.Series:
    """Ogni posizione riceve 1/posti del conto all'ingresso; valore giornaliero dall'equity di W3.2 sulla moneta."""
    pl = np.zeros(len(ix)); eq = np.ones(len(ix)); inizio = {}
    for x in prese: inizio.setdefault(x["entra"], []).append(x)
    att, chiuso, prima = [], 0.0, 1.0
    for i, g in enumerate(ix):
        for x in inizio.get(g, []): att.append((x, prima / posti))
        v = 0.0
        for x, q in list(att):
            r = float(x["eq"].asof(g)) / x["e0"] - 1 - x["extra"] if g < x["fine"] else x["pnl"]
            if g >= x["fine"]: chiuso += q * r; att.remove((x, q))
            else: v += q * r
        prima = eq[i] = 1 + chiuso + v
    return pd.Series(eq, ix)


def caso(prese: list[dict], M: dict, n: int, seme: int = 1) -> np.ndarray:
    """Media per operazione con monete a caso fra le ammesse, stesse date, verso ed esposizione (prezzo, costi; senza stop né funding)."""
    rng = np.random.default_rng(seme); cal, O, C = M["cal"], M["O"], M["C"]; tot = np.zeros(n); d = E.D(liq_min=LIQ)
    for x in prese:
        a, z = cal.get_loc(x["entra"]), cal.get_loc(x["fine"]); ok = np.flatnonzero(E.ammesse(M, x["i"], d) & np.isfinite(O[a])); fin = pd.DataFrame(C[a:z + 1, ok]).ffill().iloc[-1].to_numpy()
        r = x["expo"] * (x["lato"] * (fin / O[a, ok] - 1) - 0.004) - x["extra"]; tot += r[rng.integers(0, len(ok), n)]
    return tot / len(prese)


def spoglia(s: str) -> str: return re.sub(r"USDT.*", "", s)
