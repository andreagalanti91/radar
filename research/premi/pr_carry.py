"""premi · MOTORE P1: cash and carry (long spot, short perp della stessa quantità) su candele orarie. Funzioni pure.

Conto: capitale C. In posizione: (1 − m)·C in spot, m·C di margine in dollari sul perp (m = 0,25 → perp a 3x sul margine);
la quantità short è uguale alla quantità spot. Fuori: tutto in liquidità al tasso `rf`. Il margine non rende nulla.
Decisione settimanale alla mezzanotte fra domenica e lunedì (dati fino a quell'istante); esecuzione all'apertura delle 01:00 di
lunedì su entrambe le gambe. Controllo del margine ogni giorno alle 00:00, esecuzione alle 01:00. Liquidazione controllata ogni
ora sul massimo del prezzo di riferimento (mark, quello usato da Binance): se il margine residuo scende sotto MMR si perde tutto il margine; lo spot resta scoperto fino al
controllo successivo, che ricostruisce la posizione.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class P:
    finestra: int = 30        # giorni di funding medio
    soglia_in: float = 0.015  # punti sopra la liquidità richiesti per entrare (costi 0,5% su 0,75 di capitale, su 90 giorni)
    m: float = 0.25           # quota di capitale a margine
    comm_spot: float = 0.001
    comm_perp: float = 0.0005
    slip: float = 0.0005      # per gamba, per lato
    mmr: float = 0.01
    giu: float = 0.15         # ricarica se margine/nozionale scende sotto
    su: float = 0.60          # riduzione del margine in eccesso se sale sopra
    sempre: bool = False      # versione sempre attiva (riferimento)


def segnale(f_ora: pd.Series, rf: pd.Series, lun: pd.DatetimeIndex, p: P) -> np.ndarray:
    """Stato (1 attivo, 0 liquidità) deciso a ogni lunedì 00:00: funding dei `finestra` giorni chiusi, annualizzato e riportato al
    capitale, contro il tasso della liquidità noto. Isteresi: entra a rf + soglia_in, esce sotto rf."""
    if p.sempre:
        return np.ones(len(lun), int)
    f = f_ora.dropna()
    c = f.cumsum()
    def somma(t):          # pagamenti in (t − finestra, t]: quello delle 00:00 è già avvenuto alla decisione
        a = c[c.index <= t]; b = c[c.index <= t - pd.Timedelta(days=p.finestra)]
        return (a.iloc[-1] if len(a) else 0.0) - (b.iloc[-1] if len(b) else 0.0)
    out, st = [], 0
    for t in lun:
        carry = (1 - p.m) * somma(t) / p.finestra * 365
        r = float(rf.loc[t])
        if st == 0 and carry >= r + p.soglia_in:
            st = 1
        elif st == 1 and carry < r:
            st = 0
        out.append(st)
    return np.array(out)


def simula(h: pd.DataFrame, rf: pd.Series, stato: np.ndarray, lun: pd.DatetimeIndex, p: P, cap: float = 1.0) -> dict:
    """h: candele orarie (so, sc, po, ph, pc, mh, f). rf: tasso annuo noto ogni giorno. stato[k] vale dalla settimana lun[k].
    Ritorna l'equity a ogni 00:00 (prima degli ordini del giorno), la liquidità di confronto e i contatori."""
    i0 = h.index.get_loc(lun[0])
    so, po, ph, f = (h[c].to_numpy(float) for c in ("so", "po", "mh", "f"))
    f = np.nan_to_num(f)
    ngiorni = (len(h) - i0) // 24
    liq, q, mar, ent = cap, 0.0, 0.0, 0.0   # liquidità, quantità (spot = perp), margine depositato + realizzato, prezzo medio perp
    qs = 0.0                                 # quantità spot (diversa da q solo dopo una liquidazione)
    eq = np.empty(ngiorni + 1); conf = np.empty(ngiorni + 1); rif = cap
    cs, cp = p.comm_spot + p.slip, p.comm_perp + p.slip
    n = dict(cicli=0, ricariche=0, riduzioni=0, liquidazioni=0, costi=0.0, funding=0.0, giorni_attivi=0, margine_min=np.inf)
    dl = {t: s for t, s in zip(lun, stato)}
    want = 0
    rfv = rf.reindex(h.index[i0::24][:ngiorni]).to_numpy(float)
    for d in range(ngiorni):
        i = i0 + 24 * d
        t = h.index[i]
        eq[d] = liq + qs * so[i] + mar + q * (ent - po[i])
        conf[d] = rif
        want = dl.get(t, want)
        # --- esecuzione alle 01:00 (indice i + 1); il pagamento delle 00:00 è già stato accreditato ieri
        j = i + 1
        ps, pp = so[j], po[j]
        att = q > 0 or qs > 0
        if want == 0 and att:
            c = qs * ps * cs + q * pp * cp
            liq += qs * ps + mar + q * (ent - pp) - c
            n["costi"] += c; q = qs = mar = ent = 0.0
        elif want == 1:
            tot = liq + qs * ps + mar + q * (ent - pp)
            g = (mar + q * (ent - pp)) / (q * pp) if q > 0 else np.nan
            rifare = not att or q == 0 or g < p.giu or g > p.su
            if rifare and tot > 0:
                qn = (1 - p.m) * tot / ps
                c = abs(qn - qs) * ps * cs + abs(qn - q) * pp * cp
                qn = (1 - p.m) * (tot - c) / ps
                if not att: n["cicli"] += 1
                elif q == 0: pass
                elif g < p.giu: n["ricariche"] += 1
                else: n["riduzioni"] += 1
                q = qs = qn; ent = pp; mar = tot - c - qn * ps; liq = 0.0
                n["costi"] += c
        # --- resto del giorno: liquidazione sul massimo orario e funding dal pagamento successivo all'esecuzione
        if q > 0:
            n["giorni_attivi"] += 1
            for k in range(j, i + 24):
                hi = ph[k]
                res = mar + q * (ent - hi)
                r = res / (q * hi)
                if r < n["margine_min"]: n["margine_min"] = r
                if r <= p.mmr:
                    mar = 0.0; q = 0.0; ent = 0.0; n["liquidazioni"] += 1
                    break
                nx = k + 1
                if nx < len(f) and f[nx] != 0.0:
                    x = q * po[nx] * f[nx]
                    mar += x; n["funding"] += x
        liq *= 1 + rfv[d] / 365
        rif *= 1 + rfv[d] / 365
    # ultimo punto: 00:00 del giorno dopo l'ultimo completo, sull'ultima chiusura
    e = i0 + 24 * ngiorni - 1
    eq[ngiorni] = liq + qs * h["sc"].iloc[e] + mar + q * (ent - h["pc"].iloc[e])
    conf[ngiorni] = rif
    ix = pd.date_range(h.index[i0], periods=ngiorni + 1, freq="D")
    return dict(eq=pd.Series(eq, ix), conf=pd.Series(conf, ix), **n)


def eccesso_settimanale(r: dict) -> pd.Series:
    """Rendimento settimanale (da lunedì 00:00 a lunedì 00:00) meno quello della liquidità; indice = lunedì d'inizio."""
    e = r["eq"][r["eq"].index.day_of_week == 0]; c = r["conf"][r["conf"].index.day_of_week == 0]
    x = e.pct_change().shift(-1) - c.pct_change().shift(-1)
    return x.dropna()


def placebo_cicli(ecc_attivo: np.ndarray, costo_giro: float, stato: np.ndarray, n: int, rng) -> tuple[float, np.ndarray]:
    """Stessi periodi attivi e fermi (stesse durate, quindi stessi giri e stessi costi) in ordine casuale. ecc_attivo = eccesso
    settimanale lordo dei giri della versione sempre attiva. Ritorna (media settimanale della regola, distribuzione placebo)."""
    def spezza(s):
        b = np.flatnonzero(np.diff(s)) + 1
        return [len(x) for x in np.split(s, b)], int(s[0])
    lung, primo = spezza(stato)
    att = [l for k, l in enumerate(lung) if (k % 2 == 0) == (primo == 1)]
    fer = [l for k, l in enumerate(lung) if (k % 2 == 0) != (primo == 1)]
    def val(m):
        giri = int((np.diff(np.r_[0, m, 0]) == 1).sum())
        return (ecc_attivo * m).sum() / len(m) - giri * costo_giro / len(m)
    oss = val(stato)
    out = np.empty(n)
    for z in range(n):
        a = list(rng.permutation(att)); b = list(rng.permutation(fer)); seq = []
        # stesso alternarsi; chi inizia si sorteggia solo se il numero di periodi è uguale
        chi = primo if len(att) != len(fer) else int(rng.integers(0, 2))
        while a or b:
            if chi == 1 and a: seq += [1] * int(a.pop())
            elif chi == 0 and b: seq += [0] * int(b.pop())
            chi = 1 - chi
        m = np.roll(np.array(seq[:len(stato)]), int(rng.integers(0, len(stato))))
        out[z] = val(m)
    return oss, out
