"""Balzi improvvisi · motore (PREREG.md). Tempo: indice = apertura della candela; al segnale g si usano solo candele aperte prima di g."""
import os
import numpy as np, pandas as pd
RAW = os.environ.get("BALZO_RAW", "/tmp/claude-0/s/531790966300/scratchpad/balzo/raw")
M = ["BTC", "ETH", "SOL", "ZEC", "XRP", "DOGE", "BNB", "LINK", "LTC", "ADA", "AVAX", "DASH"]
COSTO = {m: .0008 if m in ("BTC", "ETH", "SOL", "BNB", "XRP") else .0012 for m in M}
DA, TAGLIO, FINE = pd.Timestamp("2021-01-01"), pd.Timestamp("2024-07-01"), pd.Timestamp("2026-12-22")
MIN = pd.Timedelta("1min")


def carica(m, raw=RAW):
    k = pd.read_pickle(f"{raw}/kl_{m}.pkl"); s = pd.read_pickle(f"{raw}/spot_{m}.pkl"); i = pd.date_range(max(k.index[0], DA - pd.Timedelta("30D")), k.index[-1], freq="1min")
    k = k.reindex(i); c = k.c.ffill(); v = k[["usd", "tb"]].fillna(0); s = s.reindex(i)[["usd", "tb"]].fillna(0)
    return dict(i=i, o=k.o.fillna(c).to_numpy(float), h=k.h.fillna(c).to_numpy(float), l=k.l.fillna(c).to_numpy(float), c=c.to_numpy(float), usd=v.usd.to_numpy(float), tb=v.tb.to_numpy(float), su=s.usd.to_numpy(float), sb=s.tb.to_numpy(float))


def _file(n, m, raw=RAW):
    p = f"{raw}/{n}_{m}.pkl"; return pd.read_pickle(p) if os.path.exists(p) else None


def griglia(D, m=None, raw=RAW):
    """Tabella a 5 minuti: riga g = ciò che si sa all'istante g."""
    x = pd.DataFrame({k: D[k] for k in ("c", "h", "l", "usd", "tb", "su", "sb")}, index=D["i"]); r = x.resample("5min"); g = pd.DataFrame(dict(c=r.c.last(), h=r.h.max(), l=r.l.min(), usd=r.usd.sum(), tb=r.tb.sum(), su=r.su.sum(), sb=r.sb.sum()))
    g.index += pd.Timedelta("5min"); lc = np.log(g.c); r5 = lc.diff(); s = r5.rolling(2016, min_periods=1500).std().shift(3)
    g["sig"] = s; g["r15"] = lc.diff(3); g["z"] = g.r15 / (s * 3 ** .5); v = g.usd.rolling(3).sum(); g["vx"] = v / v.rolling(2016, min_periods=1500).median().shift(3); g["q"] = g.tb.rolling(3).sum() / v; sv = g.su.rolling(3).sum(); g["qs"] = g.sb.rolling(3).sum() / sv.where(sv > 0)
    o = _file("met", m, raw) if m else None
    if o is not None: oi = o.oi.where(o.oi > 0); oi = oi[~oi.index.duplicated()].sort_index(); oi.index = oi.index.floor("5min"); g["oi"] = oi[~oi.index.duplicated(keep="last")].reindex(g.index - pd.Timedelta("5min")).to_numpy()
    else: g["oi"] = np.nan
    g["doi"] = g.oi / g.oi.shift(3) - 1
    return g


def accensioni(g, z=6., vx=5., q=.55, verso=1):
    ok = (verso * g.z >= z) & (g.vx >= vx) & ((g.q >= q) if verso > 0 else (g.q <= 1 - q)); out, ult = [], pd.Timestamp("1970")
    for t in g.index[ok.to_numpy()]:
        if t - ult >= pd.Timedelta("24h"): out.append(t); ult = t
    return out


def fund(m, raw=RAW):
    f = _file("fund", m, raw); return (f.index.to_numpy(), f.f.to_numpy()) if f is not None else (np.array([], "M8[ns]"), np.array([]))


def opera(D, F, m, g, d, sl, tp, ore=24, ritardo=1, limite=None, validita=240, cx=1.):
    """Una operazione. limite = prezzo dell'ordine in attesa (None = a mercato al minuto g+ritardo). Ritorna dict o None."""
    j = int((g - D["i"][0]) / MIN) + ritardo - 1; n = len(D["c"])
    if j >= n - 2: return None
    if limite is None: px = D["c"][j]
    else:
        q = slice(j + 1, min(j + 1 + validita, n)); k = np.flatnonzero(D["l"][q] <= limite if d > 0 else D["h"][q] >= limite)
        if not len(k): return None
        j = j + 1 + int(k[0]); px = limite
        if (D["l"][j] <= limite * (1 - sl)) if d > 0 else (D["h"][j] >= limite * (1 + sl)): return _esito(D, F, m, g, d, px, j, j, -sl, sl, "stop", cx)
    e = min(j + 1 + ore * 60, n); a = slice(j + 1, e); o, av, fa = (D["o"][a], D["l"][a], D["h"][a]) if d > 0 else (D["o"][a], D["h"][a], D["l"][a])
    s = np.flatnonzero(d * (av / px - 1) <= -sl); t = np.flatnonzero(d * (fa / px - 1) >= tp); s = s[0] if len(s) else 10 ** 9; t = t[0] if len(t) else 10 ** 9
    if s <= t and s < 10 ** 9: return _esito(D, F, m, g, d, px, j, j + 1 + int(s), min(-sl, d * (o[s] / px - 1)), sl, "stop", cx)
    if t < 10 ** 9: return _esito(D, F, m, g, d, px, j, j + 1 + int(t), tp, sl, "obiettivo", cx)
    return _esito(D, F, m, g, d, px, j, e - 1, d * (D["c"][e - 1] / px - 1), sl, "tempo", cx)


def _esito(D, F, m, g, d, px, j, u, r, sl, perche, cx):
    a, b = D["i"][j] + MIN, D["i"][u] + MIN; f = d * F[1][(F[0] > a.to_datetime64()) & (F[0] <= b.to_datetime64())].sum(); net = r - f - 2 * COSTO[m] * cx
    return dict(m=m, g=g, d=d, entra=a, esce=b, px=px, sl=sl, lordo=r, net=net, R=net / sl, perche=perche)


def spinta(r): return float(np.clip(abs(np.expm1(r)), .005, .10))


def regola(k, X, G, Fu, EV, **o):
    """Operazioni della regola k. EV[m] = accensioni su. o: ore, ritardo, cx."""
    T = []; ore = o.get("ore"); kw = dict(ritardo=o.get("ritardo", 1), cx=o.get("cx", 1.))
    if k in ("B1", "B2", "B3", "B4", "B7", "GIU"):
        for m in X:
            for g in EV[m]:
                w = G[m].loc[g]
                if k == "B2" and not w.qs >= w.q: continue
                if k == "B3" and not w.doi < 0: continue
                s = spinta(w.r15); d = -1 if k in ("B7", "GIU") else 1
                if k == "B4":
                    inizio = w.c / np.exp(w.r15); lim = (w.c + inizio) / 2; fondo = inizio - .25 * (w.c - inizio); s = float(np.clip(1 - fondo / lim, .005, .10)); q = opera(X[m], Fu[m], m, g, 1, s, min(3 * s, .15), ore or 24, limite=lim, **kw)
                else: q = opera(X[m], Fu[m], m, g, d, s, min(3 * s, .15), ore or 24, **kw)
                if q: T.append(q)
    else:
        L = sorted((g, m) for m in EV for g in EV[m] if not (k == "B5" and m == "BTC")); ult = pd.Timestamp("1970")
        for i, (g, m) in enumerate(L):
            if g - ult < pd.Timedelta("24h") or g not in G["BTC"].index: continue
            if k == "B5" and not abs(G["BTC"].z.get(g, 9)) < 2: continue
            if k == "B6" and len({b for a, b in L[:i + 1] if g - a <= pd.Timedelta("30min")} | {b for a, b in L[i:] if a == g}) < 3: continue
            s, t, h = (.015, .045, 8) if k == "B5" else (.02, .06, 24); q = opera(X["BTC"], Fu["BTC"], "BTC", g, 1, s, t, ore or h, **kw); ult = g
            if q: T.append({**q, "da": m})
    T = pd.DataFrame(T); return T[(T.g >= DA) & (T.g < FINE)].sort_values(["entra", "m"]).reset_index(drop=True) if len(T) else T


def conto(T, rischio=.01, massimo=3, cap=10000.):
    """Un solo conto: rischio 1% con freno morbido, al massimo 3 posizioni; utile segnato all'uscita."""
    v = p = cap; ap, S, presi = [], [], 0
    for r in T.itertuples():
        for x in sorted(ap):
            if x[0] <= r.entra: v += x[1]; p = max(p, v); S.append((x[0], v))
        ap = [x for x in ap if x[0] > r.entra]
        if len(ap) >= massimo: continue
        ap.append((r.esce, v * rischio * max(.25, 1 - (1 - v / p) / .10) * r.R)); presi += 1
    for x in sorted(ap): v += x[1]; S.append((x[0], v))
    s = pd.Series([a[1] for a in S], index=[a[0] for a in S]); return s, presi


def misure(T):
    if len(T) < 5: return dict(n=len(T))
    s, n = conto(T); a = (FINE - DA).days / 365.25; u = T.R[T.R > 0].sum(); q = -T.R[T.R <= 0].sum(); return dict(n=len(T), vinte=round(100 * (T.R > 0).mean()), pct=round(100 * T.net.mean(), 3), R=round(T.R.mean(), 3), PF=round(u / q, 2) if q else 9.9, finale=round(s.iloc[-1]), anno=round(100 * ((s.iloc[-1] / 10000) ** (1 / a) - 1), 1), calo=round(100 * float((s / s.cummax().clip(lower=10000) - 1).min()), 1))


def p_settimane(T, n=5000, seme=3):
    """Probabilità che la media in R sia ≤ 0, ricampionando le settimane."""
    w = T.groupby(T.g.dt.to_period("W")).R.agg(["sum", "count"]).to_numpy(); r = np.random.default_rng(seme); x = w[r.integers(0, len(w), (n, len(w)))].sum(1); return float(((x[:, 0] / x[:, 1]) <= 0).mean())


def holm(p):
    o = np.argsort(p); h = np.zeros(len(p)); m = 0.
    for i, j in enumerate(o): m = max(m, min(1., (len(p) - i) * p[j])); h[j] = m
    return h
