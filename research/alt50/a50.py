"""alt50 · motore: segnali, operazioni per moneta, portafoglio a posti fissi, selezione annuale. Funzioni pure."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w32_unita"))
import wu as U  # noqa: E402
from radar import weekly as W  # noqa: E402

NOMI = {"A1": "W3.2", "A2": "W3.2 + BTC", "A3": "Trend 28 giorni", "A4": "Donchian 50/25", "A5": "EMA 20/100", "A6": "MACD settimanale", "A7": "Bollinger 20/2", "A8": "RSI contrario",
        "A9": "Flusso perp", "A10": "Flusso + trend + BTC", "A11": "Accumulo/distribuzione", "A12": "Funding estremo", "A13": "Forza su BTC"}
COSTO, SOTTILE, RISCHIO, K = 0.0015, 0.001, 0.25, 2.5


def ema(s, n): return s.ewm(span=n, adjust=False, min_periods=n).mean()


def rsi(c, n=14):
    d = c.diff(); a, b = (x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() for x in (d.clip(lower=0), -d.clip(upper=0)))
    return 100 - 100 / (1 + a / b)


def segnali(f: pd.DataFrame, btc: pd.Series) -> dict[str, tuple]:
    """Per strategia: (entra long, entra short, esci long, esci short, giorni massimi). Valori noti alla chiusura del giorno."""
    c = f["close"]; b = btc.reindex(f.index); fl = W.live_flow(f); dom = pd.Series(f.index.dayofweek == 6, f.index)
    e50, r14, r28 = ema(c, 50), c / c.shift(14) - 1, c / c.shift(28) - 1; bs, bg = b > ema(btc, 50).reindex(f.index), b < ema(btc, 50).reindex(f.index)
    m20, s20 = c.rolling(20).mean(), c.rolling(20).std(); r = rsi(c); rb = c / b; er = ema(rb, 50); f7 = f["funding"].fillna(0).rolling(7).mean()
    d = ema(c, 20) - ema(c, 100); w = c.resample("W-SUN").last(); w = w[w.index <= f.index[-1]]; mc = ema(w, 12) - ema(w, 26); ms = mc.ewm(span=9, adjust=False, min_periods=9).mean()
    g = lambda x: x.reindex(f.index).fillna(False).astype(bool)  # noqa: E731
    hi, lo = (lambda n: c.shift(1).rolling(n).max()), (lambda n: c.shift(1).rolling(n).min())
    s = {"A3": (dom & (r28 > 0), dom & (r28 < 0), dom & (r28 < 0), dom & (r28 > 0), 0), "A4": (c > hi(50), c < lo(50), c < lo(25), c > hi(25), 0), "A5": (d > 0, d < 0, d < 0, d > 0, 0),
         "A6": (g((mc > ms) & (mc > 0)), g((mc < ms) & (mc < 0)), g(mc < ms), g(mc > ms), 0), "A7": (c > m20 + 2 * s20, c < m20 - 2 * s20, c < m20, c > m20, 0), "A8": (r < 30, r > 70, r > 50, r < 50, 0),
         "A9": (fl > 1, fl < -1, fl < 0, fl > 0, 0), "A10": ((c > e50) & (fl > 0) & bs, (c < e50) & (fl < 0) & bg, c < e50, c > e50, 0), "A11": ((fl < -1) & (r14 > 0), (fl > 1) & (r14 < 0), c < 0, c < 0, 14),
         "A12": ((f7 <= 0) & (c > e50), (f7 > 0.0005) & (c < e50), c < e50, c > e50, 0), "A13": ((rb > er) & (c > e50) & bs, (rb < er) & (c < e50) & bg, rb < er, rb > er, 0)}
    return {k: tuple(x.to_numpy(bool) if hasattr(x, "to_numpy") else x for x in v) for k, v in s.items()}


def atr_sett(f: pd.DataFrame) -> pd.Series:
    w = f[["open", "high", "low", "close"]].resample("W-SUN").agg({"open": "first", "high": "max", "low": "min", "close": "last"}); w = w[w.index <= f.index[-1]]; c = w["close"]
    tr = pd.concat([w["high"] - w["low"], (w["high"] - c.shift()).abs(), (w["low"] - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / W.ATR_N, adjust=False, min_periods=W.ATR_N).mean().reindex(f.index).ffill()


def operazioni(f: pd.DataFrame, seg: tuple, atr: np.ndarray, rit: int = 0, inizio: int = 120) -> list[tuple]:
    """(ingresso, uscita, verso, percorso): percorso = utile cumulato sul capitale assegnato a ogni chiusura, senza costi extra; indici di riga."""
    O, H, L, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close")); F = f["funding"].fillna(0).to_numpy(float); eL, eS, xL, xS, mx = seg; n = len(C); out = []
    v = 0; blocco = 0; i = inizio
    for i in range(inizio, n):
        j = i - 1 - rit                                                                       # segnale della chiusura precedente
        if v:
            fuori = (xL[j] if v > 0 else xS[j]) and j >= i0 or (mx and i - i0 >= mx)
            if fuori:
                p[-1] = p[-1] + v * q * (O[i] - C[i - 1]) - q * O[i] * COSTO; out.append((i0, i, v, np.array(p + [p[-1]]))); v = 0
        if not v:
            if blocco > 0 and not eL[j] or blocco < 0 and not eS[j]: blocco = 0
            s = 1 if eL[j] and blocco <= 0 else -1 if eS[j] and blocco >= 0 else 0
            if s and np.isfinite(atr[j]) and atr[j] > 0:
                x = min(1.0, RISCHIO / (K * atr[j] / C[j])); v, i0, q = s, i, x / O[i]; stop = C[j] - s * K * atr[j]; p = [-x * COSTO]; base = O[i]
            else: continue
            nuovo = True
        else: nuovo = False
        a = base if nuovo else C[i - 1]
        if v > 0 and L[i] <= stop or v < 0 and H[i] >= stop:
            px = min(O[i], stop) if v > 0 else max(O[i], stop); u = p[-1] + v * q * (px - a) - q * px * COSTO
            if nuovo: p = [u]
            else: p.append(u)
            out.append((i0, i, v, np.array(p))); blocco = v; v = 0; continue
        u = p[-1] + v * q * (C[i] - a) - v * q * C[i] * F[i]
        if nuovo: p = [u]
        else: p.append(u)
    if v: out.append((i0, n - 1, v, np.array(p)))
    return out


def di_w32(f: pd.DataFrame) -> list[tuple]:
    """Operazioni di W3.2 (motore invariato) nello stesso formato, con il funding anche sui long."""
    r = U.moneta(f, 6)
    if not r: return []
    out, ix = [], f.index
    for t in r[0]:
        a, z = ix.get_loc(pd.Timestamp(t["entry"])), ix.get_loc(pd.Timestamp(t["fine"])); e = r[1]; e0 = e[e.index < ix[a]]; e0 = float(e0.iloc[-1]) if len(e0) else 1.0
        p = e.reindex(ix[a:z + 1]).to_numpy(float) / e0 - 1; v = 1 if t["side"] == "long" else -1
        if v > 0: p = p - t["expo"] * np.cumsum((f["close"] * f["funding"].fillna(0)).to_numpy(float)[a:z + 1]) / f["open"].iloc[a]
        out.append((a, z, v, p))
    return out


def portafoglio(tr: list[dict], T: int, posti: int, mult: float = 0.0) -> np.ndarray:
    """Equity giornaliera. Ogni operazione riceve equity/posti all'ingresso, quantità ferma. mult = costi in più, in volte quelli base."""
    ev = [[] for _ in range(T)]
    for t in tr:
        q = np.diff(t["p"], prepend=0.0); q[0] -= t["extra"] / 2 + mult * t["costo"] / 2; q[-1] -= t["extra"] / 2 + mult * t["costo"] / 2; ev[t["a"]].append(q)
    e = np.ones(T); viva = []; E = 1.0
    for i in range(T):
        w = E / posti; viva += [(q, i, w) for q in ev[i]]; E += sum(w_ * q[i - a] for q, a, w_ in viva); e[i] = E; viva = [x for x in viva if i - x[1] + 1 < len(x[0])]
    return e


def esito(t: dict, mult: float = 0.0) -> float: return float(t["p"][-1] - t["extra"] - mult * t["costo"])


def impara(tr: list[dict], prime: set, eta: dict, g0: int, n: int = 10, minimo: int = 5) -> tuple[list, list]:
    """Coppie (serie, strategia) scelte con le sole operazioni chiuse prima di g0; ritorna (scelte, candidate)."""
    d = {}
    for t in tr:
        if t["z"] < g0 and t["s"] in prime and eta[t["s"]] >= 365: d.setdefault((t["s"], t["st"]), []).append(esito(t))
    cand = {k: np.mean(x) / (np.std(x, ddof=1) / np.sqrt(len(x)) + 1e-9) for k, x in d.items() if len(x) >= minimo}
    out, viste = [], set()
    for k in sorted(cand, key=lambda k: (-cand[k], k)):
        if cand[k] <= 0 or len(out) >= n: break
        if k[0] not in viste: out.append(k); viste.add(k[0])
    return out, sorted(cand)
