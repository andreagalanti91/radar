"""Motore: put BTC vendute su segnale RSI. Una riga per giorno d'ingresso possibile, poi conto con una posizione per volta."""
import json, math, sys, time, urllib.request
from pathlib import Path
import numpy as np, pandas as pd
Q = Path(__file__).resolve().parent; sys.path.insert(0, str(Q.parent / "opzioni_studio")); import superficie as SU, op_engine as E
G = pd.Timedelta(days=1); FINE = pd.Timestamp("2026-12-24")
def prezzi():
    f = Q / "dati" / "prezzi.csv"
    if not f.exists():
        R = []
        for iv, passo in (("1d", 86400000), ("1h", 3600000)):
            t = int(pd.Timestamp("2017-08-17").value // 10**6); o = []
            while t < int((FINE + G).value // 10**6):
                k = json.loads(urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={iv}&startTime={t}&limit=1000", timeout=20).read())
                if not k: break
                o += [(x[0], float(x[1]), float(x[4]), float(x[2]), float(x[3])) for x in k]; t = k[-1][0] + passo
            R.append(pd.DataFrame(o, columns=["t", "o", "c", "h", "l"]).assign(t=lambda x: pd.to_datetime(x.t, unit="ms")).set_index("t"))
        d, h = R; ix = pd.date_range(d.index[0], FINE); d = d.reindex(ix); a = h.o.reindex(pd.date_range(d.index[0], FINE + G, freq="h")).interpolate("time")
        # massimi delle 24 ore dopo mezzogiorno, per la prova L
        hh = h.h.reindex(a.index); d["p8"] = a.reindex(ix + pd.Timedelta(hours=8)).values; d["p12"] = a.reindex(ix + pd.Timedelta(hours=12)).values; d["max24"] = [hh[x + pd.Timedelta(hours=12):x + pd.Timedelta(hours=35)].max() for x in ix]; d.round(2).to_csv(f, index_label="t")
    return pd.read_csv(f, index_col=0, parse_dates=True)
def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean(); g = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean(); return 100 - 100 / (1 + u / g)
def segnali(d):
    """Valori della candela del giorno PRIMA: noti alle 12:00 del giorno d'ingresso."""
    s = pd.DataFrame({"rosso": d.c < d.o, "rsi": rsi(d.c), "sopra": d.c > d.c.rolling(200).mean(), "sma": d.c.rolling(200).mean()}).shift(1); s["rosso"] = s.rosso == True; s["sopra"] = s.sopra == True; return s
def superficie():
    if SU._dati is None:
        SU._carica(); v = SU._dati; f, SU.FILE, SU._dati = SU.FILE, str(Q / "dati" / "ultimo_mese.csv.gz"), None; n = SU._carica(); SU.FILE = f; SU._dati = {**v, **{k: x for k, x in n.items() if k not in v or k.isoformat() >= "2026-11-23"}}
    return SU
fee = lambda S, p: min(.0003 * S, .125 * p)
def put(g, d, ob=.05, prot=None, uscita=.5, stop=None, giorni=None, cs=.05, cf=1.0):
    """Esito della put venduta il giorno g alle 12:00, per 1 $ di garanzia (prezzo d'esercizio). None se mancano i prezzi."""
    s = superficie(); S = float(d.p12[g]); C = [x for x in s.scadenze(g) if x.weekday() == 4 and 20 <= (x - g.date()).days <= 50]
    if not C: return None
    sc = min(C, key=lambda x: (abs((x - g.date()).days - 30), x)); pas = E.griglia_default(S); best = None
    for j in range(0, 80):
        k = math.floor(S / pas) * pas - j * pas
        if k <= 0 or k < .4 * S: break
        p, _ = s.prezzo(g, sc, k, "P", F=S)
        if p == p and (best is None or abs(p / k - ob) < abs(best[1] / best[0] - ob)): best = (k, p)
        elif best and p == p and p / k < ob / 2: break
    if best is None: return None
    k1, p1 = best; k2 = round((k1 - prot * S) / pas) * pas if prot else None; p2 = s.prezzo(g, sc, k2, "P", F=S)[0] if k2 else 0.0
    if p2 != p2: return None
    cr = p1 * (1 - cs) - cf * fee(S, p1) - (p2 * (1 + cs) + cf * fee(S, p2) if k2 else 0)
    if cr <= 0: return None
    sc = pd.Timestamp(sc); V, x = [(g, 0.0)], None
    for t in pd.date_range(g + G, sc - G):
        if t > FINE: break
        F = float(d.p12[t]); a, _ = s.prezzo(t, sc, k1, "P", F=F); b = s.prezzo(t, sc, k2, "P", F=F)[0] if k2 else 0.0
        if a != a or b != b: V.append((t, V[-1][1])); continue
        co = a * (1 + cs) + cf * fee(F, a) - (b * (1 - cs) - cf * fee(F, b) if k2 else 0); co = max(co, 0.0); V.append((t, (cr - co) / k1))
        if uscita and co <= (1 - uscita) * cr: x = (t, "metà premio"); break
        if stop and co >= stop * cr: x = (t, "stop"); break
        if giorni and (t - g).days >= giorni: x = (t, "tempo"); break
    if x is None:
        if sc > FINE: x = (V[-1][0], "aperta")
        else: F = float(d.p8[sc]); va = max(k1 - F, 0) + cf * .0002 * F * (F < k1) - (max(k2 - F, 0) - cf * .0002 * F * (F < k2) if k2 else 0); V.append((sc, (cr - va) / k1)); x = (sc, "scadenza")
    return dict(g=g, S=S, sc=sc, k=k1, k2=k2, premio=p1 / k1, cr=cr / k1, fine=x[0], perche=x[1], r=V[-1][1], V=V)
def spot(g, d, tp=.05, giorni=30, costo=.001):
    S = float(d.p12[g]); V = [(g, 0.0)]
    for t in pd.date_range(g, g + (giorni - 1) * G):
        if t + G > FINE: return dict(g=g, S=S, fine=V[-1][0], perche="aperta", r=V[-1][1], V=V)
        if d.max24[t] >= S * (1 + tp): V.append((t + G, (1 + tp) * (1 - costo) / (1 + costo) - 1)); return dict(g=g, S=S, fine=t + G, perche="+5%", r=V[-1][1], V=V)
        V.append((t + G, d.p12[t + G] / S * (1 - costo) / (1 + costo) - 1))
    return dict(g=g, S=S, fine=V[-1][0], perche="30 giorni", r=V[-1][1], V=V)
def conto(T, si, ix, quota=1.0, cap=60000.0):
    """T: {giorno: esito}; si: giorni in cui si può entrare. Una per volta; rientro possibile dal giorno dell'uscita."""
    e, L, u = np.full(len(ix), np.nan), cap, ix[0]; P = {t: i for i, t in enumerate(ix)}; op = []
    for g in ix:
        if g < u or g >= ix[-1] or g not in si or T.get(g) is None: continue      # l'ultimo giorno non si apre: l'esito non esiste
        o = T[g]
        for t, v in o["V"]:
            if t in P: e[P[t]] = L * (1 + quota * v)
        op.append(dict(o, prima=L, utile=L * quota * o["r"])); L *= 1 + quota * o["r"]; u = max(o["fine"], g + G)
    e[0] = e[0] if e[0] == e[0] else cap; e = pd.Series(e, ix).ffill(); return e, op
def misure(e, op, cap=60000.0):
    w = [o["r"] for o in op]; an = (e.index[-1] - e.index[0]).days / 365.25; dd = float((1 - e / e.cummax()).max()); y = (float(e.iloc[-1]) / cap) ** (1 / an) - 1 if e.iloc[-1] > 0 else -1
    return dict(n=len(op), vinte=float(np.mean([x > 0 for x in w])) if w else 0, fine=float(e.iloc[-1]), anno=y, dd=dd, med=float(np.mean(w)) if w else 0, mv=float(np.mean([x for x in w if x > 0] or [0])), mp=float(np.mean([x for x in w if x <= 0] or [0])), peggio=min(w or [0]), gg=float(np.median([(o["fine"] - o["g"]).days for o in op])) if op else 0)
