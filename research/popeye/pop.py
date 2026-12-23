"""Popeye (@SailorManCrypto) · range, uscita dal range («deviation»), divergenza RSI e Fibonacci, tradotti in regole. Funzioni pure; regole nel PREREG."""
import numpy as np, pandas as pd


def rsi(c, n=14):
    d = c.diff(); g, p = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + g / p)


def perni(x, k, alto):
    """Posizioni dei massimi (alto) o minimi locali con k candele per lato. Si conoscono solo k candele dopo."""
    s = pd.Series(x if alto else -np.asarray(x)); return np.flatnonzero((s == s.rolling(2 * k + 1, center=True).max()).to_numpy() & (s > s.shift(1)).to_numpy())


def divergenze(o, c, r, alto, ob=70., os=30., conf=3, mi=5, ma=40):
    """Regola pubblica del suo indicatore: perni sui corpi, 5–40 candele fra i due, RSI in zona estrema su uno dei due, confermata 3 candele dopo.
    → {posizione di conferma: posizione del secondo perno}"""
    b = np.maximum(o, c) if alto else np.minimum(o, c); p = perni(b, conf, alto); out = {}; ult = -99
    for j, q in enumerate(p):
        for a in p[:j][::-1]:
            if q - a > ma: break
            if q - a < mi: continue
            if (b[q] > b[a] and r[q] < r[a] and max(r[a], r[q]) >= ob) if alto else (b[q] < b[a] and r[q] > r[a] and min(r[a], r[q]) <= os):
                if q - ult >= 20: out[q + conf] = q; ult = q
                break
    return out


def zone(d, k=12, wmin=.025, wmax=.20, vita=720, fuori_max=48, coppie=3):
    """Range senza guardare avanti, anche uno dentro l'altro. Quando si conferma un perno lo si accoppia con gli ultimi 3 perni opposti: larghezza 2,5–20%; i 7 giorni
    prima del primo perno contengono una spinta larga almeno quanto il range (vi si arriva «dopo un movimento forte»); fra i due perni nessuna chiusura oltre metà larghezza fuori.
    Finisce con una chiusura oltre metà larghezza fuori, 48 candele di fila fuori, o dopo 720 candele.
    → lista di dict: da, a (prima e ultima candela valida), H, L, sa, sb (estremi della spinta e del range fino alla conferma)."""
    h, l, c = (d[x].to_numpy(float) for x in ("high", "low", "close")); n = len(d); out = []
    ev = sorted([(q + k, q, True) for q in perni(h, k, True)] + [(q + k, q, False) for q in perni(l, k, False)]); visti = {True: [], False: []}
    for i, q, alto in ev:
        for p in visti[not alto][-coppie:]:
            if p >= q or i >= n: continue
            H, L = (h[q], l[p]) if alto else (h[p], l[q]); w = H - L; a = max(p - 168, 0)
            if w <= 0 or not wmin <= w / L <= wmax: continue
            if (h[a:p + 1].max() - l[p] if alto else h[p] - l[a:p + 1].min()) < w: continue
            z = c[p:i + 1]
            if z.max() > H + .5 * w or z.min() < L - .5 * w: continue
            e = i + 1; fu = 0
            while e < min(n, i + vita):
                fu = 0 if L <= c[e] <= H else fu + 1
                if c[e] > H + .5 * w or c[e] < L - .5 * w or fu > fuori_max: break
                e += 1
            if e > i + 1: out.append(dict(da=i + 1, a=e - 1, H=H, L=L, sa=h[a:i + 1].max(), sb=l[a:i + 1].min()))
        visti[alto].append(q)
    return out


def esito(o, h, l, c, i, lato, stop, t1, t2, ore, lim=None, costo=.002, fin=.0001 / 8, passo=1):
    """Ingresso a o[i]; metà al primo obiettivo, metà al secondo; stop fermo; nella stessa candela vale prima lo stop. → R, uscita, rendimento %."""
    e = lim if lim is not None else o[i]; q = 1.; pl = 0.; f = min(i + ore, len(c) - 1)
    for u in range(i, f + 1):
        if (l[u] <= stop) if lato > 0 else (h[u] >= stop): x = min(stop, o[u]) if lato > 0 else max(stop, o[u]); pl += q * lato * (x / e - 1); q = 0; break
        if q == 1. and (lim is None or u > i) and ((h[u] >= t1) if lato > 0 else (l[u] <= t1)): pl += .5 * lato * (t1 / e - 1); q = .5
        if q and ((h[u] >= t2) if lato > 0 else (l[u] <= t2)): pl += q * lato * (t2 / e - 1); q = 0; break
    if q: pl += q * lato * (c[u] / e - 1)
    pl -= costo + fin * passo * (u - i) * (lato > 0); return pl / abs(e - stop) * e, u, pl


def segnali(d, Z, quale, est=.25, trend=None):
    """quale: P1 limite un quarto oltre il bordo, uno per range e per lato · P2 rientro nel range · P3 divergenza RSI fuori dal range · P4 le tre insieme (un quarto, Fibonacci 0,60–0,80, divergenza) ·
    P5 P2 solo a favore della tendenza. → lista ordinata (candela d'ingresso, lato, stop, obiettivo metà range, bordo opposto, prezzo limite o None)."""
    o, h, l, c = (d[x].to_numpy(float) for x in ("open", "high", "low", "close")); R = rsi(d["close"]).to_numpy(); DV = {1: divergenze(o, c, R, True), -1: divergenze(o, c, R, False)} if quale in ("P3", "P4") else None; n = len(d); out = {}
    for z in Z:
        H, L, w = z["H"], z["L"], z["H"] - z["L"]; mid = (H + L) / 2; ext = {1: None, -1: None}; mx, mn = z["sa"], z["sb"]; usato = set()
        for i in range(z["da"], min(z["a"], n - 2) + 1):
            for s in (1, -1):                                                        # 1 = uscita sopra, si vende; −1 = uscita sotto, si compra
                B, X, t2 = (H, h[i], L) if s > 0 else (L, l[i], H); lato = -s; ing = st = lim = None
                if s * (X - B) > 0 and (ext[s] is None or s * (X - ext[s]) > 0): ext[s] = X
                if ext[s] is None: continue
                x = ext[s]; prof = s * (x - B) / w
                if quale == "P1":
                    if prof >= est and s not in usato: ing, lim, st = i, B + s * est * w, B + s * .5 * w; usato.add(s)
                elif quale in ("P2", "P5"):
                    if s * (c[i] - B) < 0 and s * (c[i - 1] - B) > 0 and prof >= .05: ing, st = i + 1, x * (1 + s * .001); ext[s] = None
                elif i in DV[s] and prof >= .05 and s * ((h if s > 0 else l)[DV[s][i]] - B) > 0:
                    f = (x - mn) / (z["sa"] - mn) if s > 0 else (mx - x) / (mx - z["sb"])
                    if quale == "P3" or (prof >= est * .8 and .60 <= f <= .80): ing, st = i + 1, x * (1 + s * .001)
                if ing is None or (quale == "P5" and trend[i] != lato): continue
                e = lim if lim is not None else o[ing]
                if s * (e - mid) > 0 and .002 <= s * (st - e) / e <= .10: out.setdefault((ing, lato), (ing, lato, st, mid, t2, lim))
            mx, mn = max(mx, h[i]), min(mn, l[i])
    return [out[k] for k in sorted(out)]
