"""tre_nuove · motori puri: rotazione BTC-oro, opzioni vendute a rischio fisso, short sugli sblocchi. Regole in PREREG.md."""
from __future__ import annotations

import math, sys
from pathlib import Path

import numpy as np
import pandas as pd

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI.parents[1]), str(QUI.parent / "opzioni_studio")]
G = pd.Timedelta(days=1)


def num(e: pd.Series) -> dict:
    e = e.dropna(); a = (e.index[-1] - e.index[0]).days / 365.25; r = e.pct_change().dropna(); c = (e.iloc[-1] / e.iloc[0]) ** (1 / a) - 1; d = (e / e.cummax() - 1).min()
    return dict(finale=round(1e4 * e.iloc[-1] / e.iloc[0]), cagr=round(100 * c, 1), dd=round(100 * d, 1), sharpe=round(r.mean() / r.std() * 365 ** .5, 2) if r.std() else 0.0, mar=round(c / -d, 2) if d < 0 else 0.0)


# ---------------------------------------------------------------- A
def quote_rot(P: pd.DataFrame, sett=(8,), tetto: float | None = None) -> pd.DataFrame:
    """Quote BTC/oro in vigore DALLA chiusura del giovedì (indice = giovedì), decise col mercoledì. P: chiusure giornaliere btc, oro (giorni di calendario)."""
    w = P[P.index.dayofweek == 2]; q = pd.DataFrame(0.0, w.index, ["btc", "oro"]); val = pd.Series(True, w.index)
    for n in sett:
        m = w / w.shift(n) - 1; val &= m.notna().all(axis=1); b = (m.btc >= m.oro) & (m.btc > 0); o = (m.oro > m.btc) & (m.oro > 0)
        q["btc"] += b / len(sett); q["oro"] += o / len(sett)
    if tetto:
        r = w.pct_change(); v = pd.Series(np.nan, w.index)
        for i in range(12, len(w)): v.iloc[i] = (r.iloc[i - 11:i + 1] * q.iloc[i]).sum(axis=1).std() * 52 ** .5
        q = q.mul((tetto / v.where(v > 0)).clip(upper=1).fillna(1), axis=0)
    q = q[val]; q.index = q.index + G; return q


def conto_rot(P: pd.DataFrame, q: pd.DataFrame, da: str, a: str, costi=(0.0010, 0.0005)) -> tuple[pd.Series, pd.Series, float]:
    """Conto giornaliero, rendimento per periodo di possesso invariato, operazioni l'anno. Quote ferme fra un giovedì e l'altro."""
    r = P.pct_change().fillna(0.0)[da:a]; Q = q.reindex(P.index).ffill().shift(1)[da:a].fillna(0.0)  # la quota del giovedì rende da venerdì
    giro = (Q - Q.shift(1).fillna(0)).abs(); net = (Q * r).sum(axis=1) - giro.btc * costi[0] - giro.oro * costi[1]
    camb = (giro.sum(axis=1) > 0.02); per = (1 + net).groupby(camb.cumsum()).prod() - 1
    return (1 + net).cumprod(), per, camb.sum() / ((r.index[-1] - r.index[0]).days / 365.25)


# ---------------------------------------------------------------- B
def spread_lunedi(g, S, tipo, sup, eng, delta=0.20, largo=0.10, F=None):
    """Spread a credito di `tipo` (P/C) venduto il lunedì g, per 1 BTC: dict con credito netto, larghezza, scadenza; None se mancano i prezzi."""
    cand = [s for s in sup.scadenze(g) if s.weekday() == 4 and 20 <= (s - g.date()).days <= 50]
    if not cand: return None
    sc = min(cand, key=lambda s: (abs((s - g.date()).days - 30), s)); T = sup._T(g, sc); pas = eng.griglia_default(S); sg = 1 if tipo == "C" else -1; best = None
    for j in range(1, 200):
        k = round(S / pas) * pas + sg * j * pas
        if k <= 0 or abs(k / S - 1) > 0.8: break
        v, _ = sup.iv(g, sc, k, tipo, F=S)
        if not v == v: continue
        d1 = (math.log(S / k) + v * v * T / 2) / (v * math.sqrt(T)); d = abs(sup._N(d1) - (0 if tipo == "C" else 1))
        if best is None or abs(d - delta) < abs(best[1] - delta): best = (k, d)
        if d < delta / 3: break
    if best is None: return None
    k1 = best[0]; k2 = round((k1 + sg * largo * S) / pas) * pas
    if k2 <= 0 or k2 == k1: return None
    p1, _ = sup.prezzo(g, sc, k1, tipo, F=S); p2, _ = sup.prezzo(g, sc, k2, tipo, F=S)
    if not (p1 == p1 and p2 == p2): return None
    fee = sum(min(0.0003 * S, 0.125 * p) for p in (p1, p2)); return dict(g=g, sc=pd.Timestamp(sc), tipo=tipo, k1=k1, k2=k2, netto=p1 * 0.95 - p2 * 1.05 - fee, largo=abs(k2 - k1))


def valore(s, S, g=None, sup=None):
    """Costo per chiudere lo spread (≥0): a scadenza (g None) o a metà strada con la superficie; None se il prezzo manca."""
    if g is None:
        f = (lambda k: max(S - k, 0.0)) if s["tipo"] == "C" else (lambda k: max(k - S, 0.0))
        return f(s["k1"]) - f(s["k2"]) + 0.0002 * S * ((f(s["k1"]) > 0) + (f(s["k2"]) > 0))
    a, _ = sup.prezzo(g, s["sc"], s["k1"], s["tipo"], F=S); b, _ = sup.prezzo(g, s["sc"], s["k2"], s["tipo"], F=S)
    return min(max(a - b, 0.0), s["largo"]) if a == a and b == b else None


def percorso(gambe: list[dict], px12: pd.Series, px8: pd.Series, sup) -> dict | None:
    """Utile giornaliero per 1 $ di perdita massima: {giorno: utile cumulato}. Il condor perde al massimo da un lato."""
    cr = sum(s["netto"] for s in gambe); mx = max(s["largo"] for s in gambe) - cr
    if cr <= 0 or mx <= 0: return None
    g, sc = gambe[0]["g"], gambe[0]["sc"]; out = {}; ult = 0.0
    for d in pd.date_range(g, sc - G):
        if d in px12.index:
            v = [valore(s, float(px12[d]), d, sup) for s in gambe]
            if None not in v: ult = (cr - sum(v)) / mx
        out[d] = ult
    if sc not in px8.index: return None
    out[sc] = (cr - sum(valore(s, float(px8[sc])) for s in gambe)) / mx
    return dict(g=g, sc=sc, lato="".join(s["tipo"] for s in gambe), p=pd.Series(out), esito=out[sc])


def conto_opz(scelte: list[dict], ix: pd.DatetimeIndex, rischio: float = 0.10) -> tuple[pd.Series, np.ndarray]:
    """Una posizione per volta: `scelte` in ordine di data, quelle che si sovrappongono si saltano."""
    e = pd.Series(np.nan, ix); base, libero, es = 1.0, ix[0], []
    for o in scelte:
        if o["g"] < libero or o["sc"] > ix[-1]: continue
        x = base * (1 + rischio * o["p"]); e.loc[x.index.intersection(ix)] = x; base = float(x.iloc[-1]); libero = o["sc"] + G; es.append(rischio * o["esito"])
    e.iloc[0] = 1.0 if e.iloc[0] != e.iloc[0] else e.iloc[0]; return e.ffill(), np.array(es)


# ---------------------------------------------------------------- C
def eventi(sb: pd.DataFrame, mappa: pd.DataFrame, soglia: float = 0.05) -> pd.DataFrame:
    x = sb[~sb.categoria.isin(["noncirculating", "burned"]) & (sb.circolante > 0)].merge(mappa[["progetto", "serie"]], on="progetto")
    x = x.groupby(["serie", "data"]).agg(token=("token", "sum"), circ=("circolante", "max")).reset_index(); x["q"] = x.token / x.circ
    return x[x.q >= soglia][["serie", "data", "q"]]


def short_sblocchi(ev: pd.DataFrame, M: dict, btc: pd.DataFrame, da: str, a: str, prima=30, dopo=0, coperta=False, filtro=None, stop=0.30, posti=4, vol=10e6, costo=0.0015) -> tuple[pd.Series, list[dict]]:
    """M: matrici open/high/close/f/vm (volume medio 30 giorni noto il giorno prima), indice giorni, colonne serie. Decide all'apertura; esce all'apertura di data+dopo o allo stop."""
    ix = M["open"].index; col = {s: j for j, s in enumerate(M["open"].columns)}; O, H, C, F, V = (M[k].to_numpy() for k in ("open", "high", "close", "f", "vm")); bo, bc, bf = (btc[k].reindex(ix).to_numpy() for k in ("open", "close", "funding"))
    i0, i1 = ix.searchsorted(pd.Timestamp(da)), ix.searchsorted(pd.Timestamp(a), "right") - 1; per = {}
    for s, d, q in ev[["serie", "data", "q"]].itertuples(index=False):
        i = ix.searchsorted(pd.Timestamp(d)) - prima
        if s in col and i0 <= i <= i1 and ix[i] == pd.Timestamp(d) - prima * G: per.setdefault(i, []).append((q, s))
    cassa, pos, es, eq = 1.0, [], [], np.full(len(ix), np.nan)
    for i in range(i0, i1 + 1):
        def chiudi(p, px, mot):
            nonlocal cassa
            u = -p["n"] * (px / p["px"] - 1) - p["n"] * px / p["px"] * costo + p["fu"]
            if coperta: u += p["n"] * (p_btc / p["b"] - 1) - p["n"] * p_btc / p["b"] * 0.0007
            cassa += u; pos.remove(p); es.append(dict(serie=p["s"], entra=ix[p["i"]], esce=ix[i], q=p["q"], rend=(u - p["c0"]) / p["n"], peso=(u - p["c0"]) / p["cap"], motivo=mot))
        p_btc = bo[i]
        for p in [p for p in pos if i >= p["fine"] or not O[i, p["j"]] == O[i, p["j"]]]:
            chiudi(p, O[i, p["j"]] if O[i, p["j"]] == O[i, p["j"]] else C[i - 1, p["j"]], "data")
        if i in per and (filtro is None or filtro[i]):
            val = cassa + sum(p["m"] for p in pos)
            for q, s in sorted(per[i], reverse=True):
                j = col[s]
                if len(pos) >= posti or any(p["s"] == s for p in pos) or not O[i, j] == O[i, j] or not V[i, j] >= vol: continue
                n = val / posti; c0 = n * costo + (n * 0.0007 if coperta else 0); cassa -= c0
                pos.append(dict(s=s, j=j, i=i, n=n, px=O[i, j], b=bo[i], fine=i + prima + dopo, fu=0.0, m=0.0, q=q, c0=c0, cap=val))
        p_btc = bc[i]
        for p in list(pos):
            j, liv = p["j"], p["px"] * (1 + stop)
            if H[i, j] >= liv: chiudi(p, max(O[i, j], liv), "stop"); continue
            p["fu"] += p["n"] * C[i, j] / p["px"] * (F[i, j] if F[i, j] == F[i, j] else 0.0) - (p["n"] * bc[i] / p["b"] * bf[i] if coperta else 0.0)
            p["m"] = -p["n"] * (C[i, j] / p["px"] - 1) + p["fu"] + (p["n"] * (bc[i] / p["b"] - 1) if coperta else 0.0)
        eq[i] = cassa + sum(p["m"] for p in pos)
    return pd.Series(eq, ix)[da:a], es


def insieme(w: pd.Series, s: pd.Series, modo: str) -> pd.Series:
    """'70/30': riallineato ogni 1° gennaio; 'sopra': W3.2 intera più metà dei rendimenti della strategia."""
    rw, rs = w.pct_change().fillna(0), s.reindex(w.index).ffill().pct_change().fillna(0)
    if modo == "sopra": return (1 + rw + 0.5 * rs).cumprod()
    out, v = [], 1.0
    for _, x in pd.DataFrame({"w": rw, "s": rs}).groupby(w.index.year):
        e = v * (0.7 * (1 + x.w).cumprod() + 0.3 * (1 + x.s).cumprod()); out.append(e); v = float(e.iloc[-1])
    return pd.concat(out)
