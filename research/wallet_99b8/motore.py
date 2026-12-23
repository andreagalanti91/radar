"""Media al ribasso come il wallet 0x99b8: motore orario (PREREG.md)."""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]
FEE, FUND = .001, .0001 / 8


def dati(a):
    d = pd.read_pickle(R / f"popeye/cache/{a}.pkl")
    return d[~d.index.duplicated()].sort_index()


def segnale(d, giu=.04):
    """True alla candela i se si può entrare all'apertura di i: la chiusura i−1 è almeno `giu` sotto il massimo delle 24 ore."""
    return (d.close <= d.high.rolling(24).max() * (1 - giu)).shift(1, fill_value=False).to_numpy()


def una(o, h, l, c, i, passo=.025, tp=.01, sl=.10, n=4, fine=None):
    """Un'operazione che entra all'apertura di i. Ritorna (indice d'uscita, utile su posizione piena, acquisti, motivo, minimo aperto)."""
    fine = fine or len(o) - 1; q = 1 / n; P = [o[i]]; oneri = q * FEE; peggio = 0.; k = i
    while True:
        medio = len(P) / sum(1 / p for p in P); nuovo = False
        while len(P) < n and l[k] <= P[-1] * (1 - passo):
            P.append(min(o[k], P[-1] * (1 - passo)) if k > i else P[-1] * (1 - passo)); oneri += q * FEE; nuovo = True
        medio = len(P) / sum(1 / p for p in P); Q = len(P) * q
        if sl and l[k] <= medio * (1 - sl):
            px = medio * (1 - sl) if nuovo or k == i else min(o[k], medio * (1 - sl)); return k, Q * (px / medio - 1) - oneri - Q * FEE, len(P), "stop", min(peggio, Q * (px / medio - 1))
        peggio = min(peggio, Q * (l[k] / medio - 1))
        if not nuovo and k > i and h[k] >= medio * (1 + tp):
            px = max(o[k], medio * (1 + tp)); return k, Q * (px / medio - 1) - oneri - Q * FEE, len(P), "utile", peggio
        if k >= fine: return k, Q * (c[k] / medio - 1) - oneri - Q * FEE, len(P), "aperta", peggio
        oneri += Q * FUND; k += 1


def opera(d, S, ammessa=None, **k):
    """Tutte le operazioni, una per volta. S = candele con segnale; ammessa = filtro sulla stessa candela."""
    o, h, l, c = (d[x].to_numpy(float) for x in ("open", "high", "low", "close")); I = np.flatnonzero(S if ammessa is None else S & ammessa); lib = -1; out = []
    for i in I:
        if i <= lib: continue
        u, r, n, m, p = una(o, h, l, c, i, **k); lib = u + (24 if m == "stop" else 0); out.append((d.index[i], d.index[u], r, n, m, p, i, u))
    return pd.DataFrame(out, columns=["entra", "esce", "r", "acquisti", "motivo", "peggio", "i", "u"])


def curva(d, T, passo=.025, tp=.01, sl=.10, n=4):
    """Rendimento orario su posizione piena = 1, a valore di mercato (chiusure): somma per operazione uguale a T.r."""
    c, o, l = (d[x].to_numpy(float) for x in ("close", "open", "low")); v = np.zeros(len(c)); e = np.zeros(len(c)); q = 1 / n
    for t in T.itertuples():
        P = [o[t.i]]; on = q * FEE; prec = 0.
        for k in range(t.i, t.u + 1):
            while len(P) < n and l[k] <= P[-1] * (1 - passo): P.append(min(o[k], P[-1] * (1 - passo)) if k > t.i else P[-1] * (1 - passo)); on += q * FEE
            Q = len(P) * q; m = len(P) / sum(1 / p for p in P); x = t.r if k == t.u else Q * (c[k] / m - 1) - on; v[k] += x - prec; prec = x; e[k] = Q; on += Q * FUND
    return pd.Series(v, d.index), pd.Series(e, d.index)


def misura(x):
    """(rendimento %/anno, calo massimo %, rapporto) di una curva, dal suo primo valore."""
    x = x.dropna(); x = x / x.iloc[0]; a = (x.index[-1] - x.index[0]).total_seconds() / 86400 / 365.25; r = max(x.iloc[-1], 0) ** (1 / a) - 1; k = (x / x.cummax() - 1).min()
    return 100 * r, 100 * k, r / -k if k else np.nan


def conto(cv, leva=1.):
    """Conto unico orario: ogni operazione usa `leva` diviso il numero di monete, sul conto **al suo ingresso**. cv = [(utile, esposizione)]."""
    ix = cv[0][0].index
    for v, _ in cv[1:]: ix = ix.union(v.index)
    v = np.array([a.reindex(ix).fillna(0) for a, _ in cv]); e = np.array([b.reindex(ix).fillna(0) for _, b in cv]); q = leva / len(cv); eq = 1.; S = [0.] * len(cv); out = np.empty(len(ix)); at = e > 0
    for k in range(len(ix)):
        g = 0.
        for j in range(len(cv)):
            if at[j, k]:
                if not k or not at[j, k - 1] or e[j, k] < e[j, k - 1]: S[j] = q * eq
                g += S[j] * v[j, k]
        eq += g; out[k] = eq
    return pd.Series(out, ix)


def come_lui(ds, avvio, leva, giu=.04, passo=.025, tp=.01, n=4, mant=.0125):
    """Leva sul conto all'ingresso, nessuno stop: (data dell'azzeramento o None, conto finale). ds = {moneta: candele} stesso indice."""
    ix = next(iter(ds.values())).index; i0 = ix.searchsorted(avvio); A = [([d[x].to_numpy(float) for x in ("open", "high", "low", "close")], segnale(d, giu)) for d in ds.values()]; cassa = 1.; st = [None] * len(A)
    for k in range(i0, len(ix)):
        val = lambda j: sum(b / p for p, b in st[j]) if st[j] else 0.  # noqa: E731
        eq = cassa + sum(val(j) * A[j][0][0][k] - sum(b for _, b in st[j]) for j in range(len(A)) if st[j]); nuovo = [False] * len(A)
        for j, ((o, h, l, c), s) in enumerate(A):
            if st[j] is None and s[k]: b = eq * leva / len(A) / n; st[j] = [(o[k], b)]; cassa -= b * FEE; nuovo[j] = True
            while st[j] and len(st[j]) < n and l[k] <= st[j][-1][0] * (1 - passo): p = min(o[k], st[j][-1][0] * (1 - passo)); b = st[j][0][1]; st[j].append((p, b)); cassa -= b * FEE; nuovo[j] = True
        ap = [j for j in range(len(A)) if st[j]]; ex = sum(val(j) * A[j][0][2][k] for j in ap); basso = cassa + ex - sum(b for j in ap for _, b in st[j])
        if ap and basso <= mant * ex: return ix[k], 0.
        for j in ap:
            q, sp = val(j), sum(b for _, b in st[j]); t = sp / q * (1 + tp); cassa -= sp * FUND
            if not nuovo[j] and A[j][0][1][k] >= t: x = q * max(A[j][0][0][k], t); cassa += x - sp - x * FEE; st[j] = None
    return None, cassa + sum(val(j) * A[j][0][3][-1] - sum(b for _, b in st[j]) for j in range(len(A)) if st[j])
