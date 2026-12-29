"""Motore della «Strategia Popeye» (29/12/2026): range deviation di @SailorManCrypto tradotta in regole meccaniche. Lo stesso codice serve al test
storico (research/popeye/) e al vivo sulla carta (radar/popeye.py). Regole e varianti: research/popeye/PREREG.md. Funzioni pure, nessuna rete.

Si lavora sempre dal lato SHORT: il long è lo specchio esatto dei prezzi (segno −1). Base: candele da 15 minuti chiuse, orari UTC.
Range → uscita (sweep) → chiusura di nuovo dentro (reclaim) → rottura di struttura sui 15 minuti (MSB) → limite sul retest → stop oltre l'estremo
→ metà a metà range e stop in pari → lato opposto; fuori se una candela del timeframe del range richiude fuori."""
from __future__ import annotations
import math
import numpy as np
import pandas as pd

Q15 = pd.Timedelta(minutes=15)
FINESTRE = (180, 120, 90, 60, 40)      # candele del timeframe: vale la più lunga che forma un range
TOCCO, SEPARA, DURATA = .5, 5, 20      # tolleranza del tocco in ATR; candele fra due tocchi dello stesso lato; candele dal primo all'ultimo tocco
LARGO_ATR, LARGO_MAX = 3.0, .35        # ampiezza minima in ATR e massima in quota del prezzo
FUORI_MAX, PROF_MAX = 12, .5           # candele fuori prima di dirla rottura vera; profondità massima dell'uscita in quota del range
STOP_ATR, RR_MIN = .1, 3.0
MSB_ORE, RETEST_ORE, MAX_BARRE = 24, 24, 120
VOL_X, MID_BARRE = 1.5, 30
COSTO, FUND = .0007, .0003             # per lato, commissione e slippage; funding al giorno solo sui long
VARIANTI = {                           # ltf: attende MSB e retest; trend: SMA200 giornaliera a favore; vol: volume sull'uscita
    "V1": dict(ltf=False, trend=False, vol=False),
    "V2": dict(ltf=True, trend=False, vol=False),
    "V3": dict(ltf=True, trend=True, vol=False),
    "V4": dict(ltf=True, trend=False, vol=True),
    "V5": dict(ltf=True, trend=True, vol=True),
    "V6": dict(mid=True),              # versione nostra: dopo il rientro si aspetta la chiusura oltre la metà del range
}


def griglia(d):
    """15 minuti continui da mezzanotte: una candela mancante vale il prezzo precedente, senza volume."""
    d = d.reindex(pd.date_range(d.index[0].normalize() if d.index[0] == d.index[0].normalize() else d.index[0].normalize() + pd.Timedelta(days=1), d.index[-1], freq=Q15))
    d["close"] = d.close.ffill()
    for k in ("open", "high", "low"): d[k] = d[k].fillna(d.close)
    return d.fillna({"q": 0.0})


def attivo(t):
    """Istante in cui un ordine può esistere: il giro orario vede il segnale a hh:05 e l'ordine vale dalla candela delle hh:15."""
    return pd.Timestamp(t).ceil("h") + Q15


def pivot(H, k=2):
    """Massimi di swing: H[i] > dei k prima, ≥ dei k dopo. Noti solo alla chiusura di i+k."""
    n = len(H); p = np.zeros(n, bool)
    if n > 2 * k:
        c = H[k:n - k]; ok = np.ones(n - 2 * k, bool)
        for j in range(1, k + 1): ok &= (c > H[k - j:n - k - j]) & (c >= H[k + j:n - k + j])
        p[k:n - k] = ok
    return p


class Serie:
    """Prezzi di un asset visti da un lato: s = −1 short (prezzi veri), s = +1 long (specchio). ore = timeframe del range."""

    def __init__(self, d, s, ore=4, giorni_c=None):
        self.s, self.ore, self.f = s, ore, 4 * ore; f = self.f; n = len(d) // f * f; self.t15 = d.index   # i 15 minuti restano interi: la rottura di struttura si vede prima che chiuda la candela grande
        o, h, l, c = (d[k].values for k in ("open", "high", "low", "close"))
        if s > 0: o, h, l, c = -o, -l, -h, -c
        self.o, self.h, self.l, self.c = o, h, l, c; q = d.q.values
        r = lambda x: x[:n].reshape(-1, f)
        self.H, self.L, self.C, self.V, self.T = r(h).max(1), r(l).min(1), r(c)[:, -1], r(q).sum(1), d.index[:n:f]
        pc = np.r_[np.nan, self.C[:-1]]; tr = np.where(np.isnan(pc), self.H - self.L, np.fmax(self.H, pc) - np.fmin(self.L, pc)); a = tr.copy()
        for i in range(1, len(a)): a[i] = (a[i - 1] * 13 + tr[i]) / 14
        self.atr = a; self.pH = np.flatnonzero(pivot(self.H)); self.pL = np.flatnonzero(pivot(-self.L)); self.pl15 = np.flatnonzero(pivot(-l))
        g = giorni_c if giorni_c is not None else d.close.resample("1D").last()
        self.trend = np.sign(g - g.rolling(200).mean()).dropna()            # giorno di chiusura → +1 sopra, −1 sotto
        tp = (d.high + d.low + d.close) / 3; m = d.index.year * 12 + d.index.month
        vw = ((tp * d.q).groupby(m).cumsum() / d.q.groupby(m).cumsum().replace(0, np.nan)).ffill().values[f - 1:n:f]; self.vwap = -vw if s > 0 else vw

    def fine(self, i): return self.T[i] + pd.Timedelta(hours=self.ore)

    def a_favore(self, t):
        """Trend di fondo dalla parte del lato, con l'ultima chiusura giornaliera già nota."""
        return self.trend.get(pd.Timestamp(t).normalize() - pd.Timedelta(days=1), 0) == self.s

    def range(self, t):
        """Range noto prima della candela t: (alto, basso) o None. Alto e basso = pivot estremi con almeno due tocchi per lato."""
        a = self.atr[t - 1]
        for N in FINESTRE:
            if t - N < 1: continue
            i, j = np.searchsorted(self.pH, (t - N, t - 2)); ph = self.pH[i:j]; i, j = np.searchsorted(self.pL, (t - N, t - 2)); pl = self.pL[i:j]
            if len(ph) < 2 or len(pl) < 2: continue
            hi, lo = self.H[ph].max(), self.L[pl].min()
            if not LARGO_ATR * a <= hi - lo <= LARGO_MAX * abs(self.C[t - 1]): continue
            if self.H[t - N:t].max() > hi or self.L[t - N:t].min() < lo: continue
            th, tl = ph[self.H[ph] >= hi - TOCCO * a], pl[self.L[pl] <= lo + TOCCO * a]
            if _tocchi(th) < 2 or _tocchi(tl) < 2 or max(th[-1], tl[-1]) - min(th[0], tl[0]) < DURATA: continue
            return float(hi), float(lo)
        return None

    def deviazioni(self, da=1):
        """Uscite sopra il range finite con una chiusura di nuovo dentro: range congelato prima dell'uscita, estremo, candela del rientro."""
        out = []; t = max(da, 41); n = len(self.C)
        while t < n:
            if self.H[t] <= self.H[max(0, t - 40):t].max(): t += 1; continue    # non può superare il massimo di un range di 40 candele
            r = self.range(t)
            if r is None or self.H[t] <= r[0]: t += 1; continue
            hi, lo = r; est = -math.inf; j = t; rientro = None
            while j < n and j - t < FUORI_MAX:
                est = max(est, self.H[j])
                if est > hi + PROF_MAX * (hi - lo): break
                if self.C[j] < hi: rientro = j; break
                j += 1
            if rientro is not None:
                m = self.V[t - 20:t].mean()
                out.append(dict(alto=hi, basso=lo, esce=t, rientra=rientro, estremo=float(est), atr=float(self.atr[rientro]), volume=bool(m > 0 and self.V[t:rientro + 1].max() > VOL_X * m)))
            t = j + 1
        return out

    def msb(self, z):
        """Rottura di struttura sui 15 minuti dopo l'estremo: chiusura sotto l'ultimo minimo di swing confermato. (indice della candela, livello) o None."""
        f = self.f; a, b = z["esce"] * f, (z["rientra"] + 1) * f; e = a + int(self.h[a:b].argmax()); fine = min(len(self.c), b + MSB_ORE * 4)
        for i in range(e + 1, fine):
            if self.h[i] > z["estremo"]: return None
            k = np.searchsorted(self.pl15, i - 2, side="right") - 1          # minimo già confermato (2 candele dopo) alla chiusura di i
            if k >= 0 and self.c[i] < self.l[self.pl15[k]]: return i, float(self.l[self.pl15[k]])
        return None

    def ordini(self, var, da=1):
        """Ordini della variante, nell'ordine in cui il segnale diventa noto (campo t = istante del segnale, prima dell'attivazione)."""
        v = VARIANTI[var]; out = []
        for z in self.deviazioni(da):
            hi, lo, r = z["alto"], z["basso"], z["rientra"]; mid = (hi + lo) / 2; sig = self.fine(r)
            o = dict(var=var, alto=hi, basso=lo, meta=mid, estremo=z["estremo"], rientro=sig, volume=z["volume"])
            if v.get("mid"):
                x = next((j for j in range(r, min(len(self.C), r + MID_BARRE)) if self.C[j] < mid or self.H[j] > z["estremo"]), None)
                if x is None or self.H[x] > z["estremo"] and x > r or self.C[x] >= mid or not self.C[x] < self.vwap[x]: continue
                stop = self.H[max(0, x - 4):x + 1].max() + self.atr[x] / 4; rif = self.C[x]; risk = stop - rif
                if not .005 <= risk / abs(rif) <= .10 or rif - lo < .007 * abs(rif): continue
                o.update(t=self.fine(x), tipo="mercato", entra=float(rif), stop=float(stop), parziale=False)
            else:
                if v["vol"] and not z["volume"]: continue
                stop = z["estremo"] + STOP_ATR * z["atr"]
                if v["ltf"]:
                    m = self.msb(z)
                    if m is None: continue
                    t = max(self.t15[m[0]] + Q15, sig); entra = min(m[1], hi)
                    o.update(t=t, tipo="limite")
                else: entra = float(self.C[r]); o.update(t=sig, tipo="mercato")
                if v["trend"] and not self.a_favore(o["t"]): continue
                if (entra - lo) < RR_MIN * (stop - entra) or stop - entra < .002 * abs(entra): continue
                o.update(entra=float(entra), stop=float(stop), parziale=True)
            o["rr"] = round((o["entra"] - lo) / (o["stop"] - o["entra"]), 2); out.append(o)
        return sorted(out, key=lambda x: x["t"])


def _tocchi(i):
    """Tocchi distinti: due pivot più vicini di SEPARA candele contano uno."""
    n, u = 0, -10 ** 9
    for x in i:
        if x - u >= SEPARA: n += 1; u = x
    return n


def nuovo(o):
    """Stato iniziale di un ordine: attesa → aperta → chiusa (o annullata)."""
    a = attivo(o["t"])
    return dict(o, stato="attesa", attiva=a, scade=a + pd.Timedelta(hours=RETEST_ORE), stop0=o["stop"], quota=1.0, lordo=0.0, costi=0.0, eventi=[])


def passo(o, t, op, hi, lo, cl, ore):
    """Avanza l'ordine di UNA candela da 15 minuti chiusa (prezzi dal lato short). Ritorna True se è finito. Prudente: nella stessa candela lo stop viene
    prima dell'obiettivo; nella candela d'ingresso si controlla solo lo stop."""
    if o["stato"] == "attesa":
        if t < o["attiva"]: return False
        if op >= o["stop"]: return _fine(o, t, "annullato: prezzo già oltre i livelli")
        if o["tipo"] == "mercato": prezzo = op
        elif hi > o["entra"]: prezzo = o["entra"]
        elif lo <= o["meta"]: return _fine(o, t, "retest mancato")
        elif t + Q15 >= o["scade"]: return _fine(o, t, "scaduto")
        elif _chiude(t, ore) and cl > o["alto"]: return _fine(o, t, "annullato: chiusura fuori dal range")
        else: return False
        if prezzo >= o["stop"] or prezzo <= o["basso"]: return _fine(o, t, "annullato: prezzo già oltre i livelli")
        o.update(stato="aperta", prezzo=prezzo, ingresso=t, rischio=o["stop"] - prezzo); o["costi"] += COSTO * abs(prezzo); o["eventi"].append(("aperta", t))
        if hi >= o["stop"]: return _esci(o, t, o["stop"], "stop")
        return _esci(o, t + Q15, cl, "chiusura fuori dal range") if _chiude(t, ore) and cl > o["alto"] else False
    if hi >= o["stop"]: return _esci(o, t, max(op, o["stop"]), "stop in pari" if o["quota"] < 1 else "stop")
    if o["parziale"] and o["quota"] == 1.0 and lo < o["meta"] < o["prezzo"]:
        o["lordo"] += .5 * (o["prezzo"] - o["meta"]); o["costi"] += .5 * COSTO * abs(o["meta"]); o["quota"] = .5; o["stop"] = o["prezzo"]; o["eventi"].append(("meta", t))
    if lo < o["basso"]: return _esci(o, t, o["basso"], "obiettivo")
    if _chiude(t, ore) and cl > o["alto"]: return _esci(o, t + Q15, cl, "chiusura fuori dal range")
    if t + Q15 - o["ingresso"] >= MAX_BARRE * pd.Timedelta(hours=ore): return _esci(o, t + Q15, cl, "tempo")
    return False


def _chiude(t, ore):
    x = t + Q15
    return x.minute == 0 and x.hour % ore == 0


def _fine(o, t, m): o.update(stato="annullata", uscita=t, motivo=m); o["eventi"].append(("annullata", t)); return True


def _esci(o, t, p, m):
    o["lordo"] += o["quota"] * (o["prezzo"] - p); o["costi"] += o["quota"] * COSTO * abs(p)
    if o["prezzo"] < 0: o["costi"] += FUND * abs(o["prezzo"]) * (t - o["ingresso"]).total_seconds() / 86400   # prezzi specchiati = long
    o.update(stato="chiusa", uscita=t, prezzo_uscita=p, motivo=m, r_lordo=o["lordo"] / o["rischio"], r=(o["lordo"] - o["costi"]) / o["rischio"]); o["eventi"].append(("chiusa", t)); return True


def simula(serie, var):
    """Tutte le operazioni della variante sui due lati (serie = [short, long]); una alla volta per asset, i segnali arrivati nel frattempo si ignorano."""
    L = sorted(((o["t"], k, o) for k, S in enumerate(serie) for o in S.ordini(var)), key=lambda x: (x[0], x[1])); out = []; libero = pd.Timestamp.min
    for t, k, o in L:
        S = serie[k]
        if attivo(t) < libero: continue
        x = nuovo(o); x["lato"] = S.s; i = S.t15.searchsorted(x["attiva"]); fin = False
        while i < len(S.t15) and not fin: fin = passo(x, S.t15[i], S.o[i], S.h[i], S.l[i], S.c[i], S.ore); i += 1
        if not fin: break
        libero = x["uscita"]; out.append(x)
    return out
