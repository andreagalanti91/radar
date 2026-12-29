"""EMA 200 a 1-15 minuti: segnali ed esiti (PREREG.md). Uso: e.py dati | corri 2026 | corri 2018"""
import sys, json, pickle; from pathlib import Path; from multiprocessing import Pool; import numpy as np, pandas as pd
Q = Path(__file__).resolve().parent; K = Q / "cache"; S = Path("/tmp/claude-0/s/531790966300/scratchpad"); TF = (1, 2, 5, 7, 10, 15); SC = 41.47      # punti dell'indice per 1 $ di QQQ (28.158 / 678,98)
VAR = {"regola": {}, "senza fermarsi": dict(ferma=False), "obiettivo swing": dict(ob="swing"), "obiettivo 1R": dict(ob="1R"), "solo 18-20 NY": dict(ore=(0, 120)), "solo 9:30-11:30 NY": dict(ore=(930, 1050))}
def salva(n, t, x, costo):
    """t: minuti Unix; x: O H L C. costo: 'nq' (punti), 'qqq' (punti riscalati) o 'cripto'."""
    d = pd.DatetimeIndex(pd.to_datetime(np.asarray(t, "int64") * 60, unit="s", utc=True)).tz_convert("America/New_York"); l = d.tz_localize(None) + pd.Timedelta(hours=6); g = (l.normalize() - pd.Timestamp("2017-01-01")).days.values; m = (l.hour * 60 + l.minute).values
    np.savez(K / f"{n}.npz", t=np.asarray(t, "int64"), x=np.asarray(x, float), g=g, m=m, y=l.year.values, costo=costo); print(n, len(t), d[0], d[-1])
def dati():
    import requests; sys.path.insert(0, str(Q.parent / "dwell_schemi")); import h; from q import m as mm
    for a in ("BTC", "ETH"):
        k = np.load(mm.K / f"{a}USDT_1m.npz"); t = int(k["t0"]) + np.arange(len(k["x"])); x = k["x"][:, :4]; R = []; da = int(t[-1] + 1) * 60000; fine = pd.Timestamp("2026-12-29").value // 10**6
        while da < fine:
            j = requests.get("https://data-api.binance.vision/api/v3/klines", params=dict(symbol=a + "USDT", interval="1m", startTime=da, limit=1000), timeout=30).json(); R += [r for r in j if r[0] < fine]; da = j[-1][0] + 60000
        t = np.r_[t, [r[0] // 60000 for r in R]]; x = np.r_[x, np.array([r[1:5] for r in R], float)]; o = np.isfinite(x).all(1); salva(a, t[o], x[o], "cripto")
    d = pd.read_pickle(S / "nq_raw.pkl").drop_duplicates("timestamp"); d = d[d.timestamp >= "2017-10-01"]; salva("NQ", d.timestamp.values.astype("datetime64[m]").astype("int64"), d[["open", "high", "low", "close"]].values, "nq")
    d = pd.read_pickle(S / "qqq.pkl"); salva("QQQ", d.t.values // 60000, d[list("ohlc")].values, "qqq")
class Mer:
    def __init__(z, n, t=None, x=None, g=None, m=None, y=None, costo="cripto"):
        if t is None: d = np.load(K / f"{n}.npz"); t, x, g, m, y, costo = (d[k] for k in ("t", "x", "g", "m", "y", "costo"))
        z.n, z.t, z.g, z.m, z.y, z.k = n, t, g, m, y, str(costo); z.O, z.H, z.L, z.C = x.T; z.ema = [z.media(k) for k in TF]; s = pd.Series; e = z.ema[0]; am = s(z.H - z.L).rolling(60).mean().values
        ro = lambda a, w, f: getattr(s(a).rolling(w), f)().values; z.min15, z.max15 = ro(z.L, 15, "min"), ro(z.H, 15, "max"); su = np.all([z.C > v for v in z.ema], 0); giu = np.all([z.C < v for v in z.ema], 0); z.tend = su * 1 - giu * 1
        h3, l3 = s(z.H).shift(1).rolling(3).max().values, s(z.L).shift(1).rolling(3).min().values; c = np.arange(len(t)) > 15 * 200 * 3
        z.lon = c & su & (ro(z.H - e, 60, "max") >= 3 * am) & (ro(z.L - e, 15, "min") <= am) & (z.C > z.O) & (z.C > h3); z.sho = c & giu & (ro(e - z.L, 60, "max") >= 3 * am) & (ro(e - z.H, 15, "min") <= am) & (z.C < z.O) & (z.C < l3)
        mx, mn = s(z.H).rolling(11, center=True).max().values, s(z.L).rolling(11, center=True).min().values; z.ph, z.pl = np.nonzero(z.H == mx)[0], np.nonzero(z.L == mn)[0]; z.fine = np.r_[np.nonzero(np.diff(g))[0], len(t) - 1]
    def media(z, k):
        b = z.t // k; u = np.r_[np.nonzero(np.diff(b))[0], len(b) - 1]; v = pd.Series(z.C[u]).ewm(span=200, adjust=False).mean().values; j = np.searchsorted(b[u], b); j = np.where((z.t + 1) % k == 0, j, j - 1); return np.where(j >= 0, v[np.maximum(j, 0)], np.nan)
    def costi(z, p):
        """(ingresso, obiettivo, stop o fine giornata) in quota del prezzo."""
        if z.k == "cripto": return .0007, .0002, .0007
        q = p * (SC if z.k == "qqq" else 1); return (.61 + .25) / q, 0., .25 / q
    def piano(z, i, d, ob="min"):
        """Ingresso all'apertura di i+1 con dati fino a i. None se non ammesso."""
        p = z.O[i + 1]; S_ = z.min15[i] * (1 - 3e-5) if d > 0 else z.max15[i] * (1 + 3e-5); r = (p - S_) * d / p
        if not .0003 <= r <= .01: return None
        a, P, w = (z.ph, z.H, 1) if d > 0 else (z.pl, z.L, -1); q = a[np.searchsorted(a, i - 240):np.searchsorted(a, i - 5, "right")]; v = (P[q] / p - 1) * w; v = v[v > 0]; sw = v.min() if len(v) else np.inf
        if ob == "1R": T = r
        elif ob == "swing": T = min(sw, 3 * r)
        else: T = min(sw, r)
        return None if T < .5 * r else (p, r, T)
    def esito(z, e, d, r, T):
        """Uscita da e in avanti entro la giornata: (lordo, uscita, motivo 1 stop 2 obiettivo 4 fine giornata)."""
        p = z.O[e]; f = z.fine[np.searchsorted(z.fine, e)] + 1; S_, B = p * (1 - d * r), p * (1 + d * T); w = 60; a = e
        while a < f:
            b = min(a + w, f); con, fav = (z.L[a:b], z.H[a:b]) if d > 0 else (z.H[a:b], z.L[a:b]); ks, kt = (con - S_) * d <= 0, (fav - B) * d >= 0; k = np.nonzero(ks | kt)[0]
            if len(k):
                j = a + k[0]
                if ks[k[0]]: x = z.O[j] if j > e and (z.O[j] - S_) * d < 0 else S_; return (x / p - 1) * d, j, 1
                return T, j, 2
            a, w = b, w * 4
        return (z.C[f - 1] / p - 1) * d, f - 1, 4
    def corri(z, da, a, ob="min", ferma=True, ore=None, massimo=2):
        c = np.nonzero((z.lon | z.sho) & (z.y >= da) & (z.y <= a) & (z.m < 1350))[0]; out = []; lib, G, n, basta = -1, -1, 0, False
        if ore: c = c[(z.m[c] + 1 >= ore[0]) & (z.m[c] + 1 < ore[1])]
        for i in c:
            if i + 1 >= len(z.t) or z.g[i + 1] != z.g[i] or i < lib: continue
            if z.g[i] != G: G, n, basta = z.g[i], 0, False
            if basta or (ferma and n >= massimo): continue
            d = 1 if z.lon[i] else -1; q = z.piano(i, d, ob)
            if q is None: continue
            p, r, T = q; l, u, mo = z.esito(i + 1, d, r, T); ci, ct, cs = z.costi(p); netto = l - ci - (ct if mo == 2 else cs); per = r + ci + cs; lib = u; n += 1; basta = ferma and netto > 0
            out.append((i + 1, d, p, r, T, l, netto, per, u, mo, G, z.y[i]))
        return pd.DataFrame(out, columns="e d p r T lordo netto per u mot g y".split())
def tsett(v, g):
    w = np.asarray(g) // 7; _, i = np.unique(w, return_inverse=True); v = np.asarray(v); m = v.mean(); return m / max(np.sqrt((np.bincount(i, v - m) ** 2).sum()) / len(v), 1e-12)
def riass(o, ris=.005, cap=6e4, leva=10):
    if not len(o): return dict(n=0)
    from statistics import NormalDist
    R, RL = o.netto / o.per, o.lordo / o.r; q = np.minimum(leva, ris / o.per); e = np.r_[1, np.cumprod(1 + q * o.netto)]; dd = (1 - e / np.maximum.accumulate(e)).max(); gg = o.groupby("g").netto.sum(); att = (o.r / (o.r + o["T"])).mean(); t = tsett(R, o.g)
    return dict(n=len(o), giorni=len(gg), vinte=float((o.netto > 0).mean()), vinte_lordo=float((o.lordo > 0).mean()), caso=float(att), giorni_verdi=float((gg > 0).mean()), R=float(R.mean()), R_lordo=float(RL.mean()), t=float(t), p=float(1 - NormalDist().cdf(t)), t_lordo=float(tsett(RL, o.g)), somma=float(o.netto.sum()), somma_lorda=float(o.lordo.sum()), conto=float(cap * e[-1]), calo=float(dd), stop=float(o.r.median()), leva=float(q.median()), minuti=float((o.u - o.e).median()))
def caso(z, o, seme):
    """Ingressi a caso: stessa tendenza, stesse distanze, entro 20 giorni dall'operazione vera."""
    rng = np.random.default_rng(seme); R = np.empty(len(o))
    for k, x in enumerate(o.itertuples()):
        for _ in range(200):
            j = int(rng.integers(max(9100, x.e - 27600), min(len(z.t) - 2, x.e + 27600)))
            if z.tend[j] == x.d and z.m[j] < 1350 and z.g[j + 1] == z.g[j]: break
        l, u, mo = z.esito(j + 1, x.d, x.r, x.T); ci, ct, cs = z.costi(z.O[j + 1]); R[k] = (l - ci - (ct if mo == 2 else cs)) / x.per
    return R.mean()
def uno(a):
    n, da, fi = a; z = Mer(n); o = {v: z.corri(da, fi, **k) for v, k in VAR.items()}; ns = 200 if len(o["regola"]) < 600 else 60; cs = [caso(z, o["regola"], s) for s in range(ns)]; r = {v: riass(x) for v, x in o.items()}; v = r["regola"]["R"]; r["regola"].update(caso_R=float(np.mean(cs)), p_caso=float((1 + sum(c >= v for c in cs)) / (ns + 1)))
    x = o["regola"]; x["ora"] = pd.to_datetime(z.t[x.e] * 60, unit="s"); x["ora_u"] = pd.to_datetime(z.t[x.u] * 60, unit="s"); return n, r, o
def corri(q):
    L = [("QQQ", 2026, 2026), ("BTC", 2026, 2026), ("ETH", 2026, 2026)] if q == "2026" else [("NQ", 2018, 2025), ("BTC", 2018, 2025), ("ETH", 2018, 2025)]
    with Pool(3) as p: D = p.map(uno, L)
    pickle.dump({n: o for n, _, o in D}, open(K / f"op_{q}.pkl", "wb")); json.dump({n: r for n, r, _ in D}, open(Q / f"esiti_{q}.json", "w"), indent=1)
    for n, r, o in D:
        for v, x in r.items(): print(f"{n:4s}{v:20s} op {x['n']:5d} vinte {100*x['vinte']:.0f}% (caso {100*x['caso']:.0f}%) giorni verdi {100*x['giorni_verdi']:.0f}% | R lordo {x['R_lordo']:+.3f} (t {x['t_lordo']:+.1f}) netto {x['R']:+.3f} (t {x['t']:+.1f}) | somma {100*x['somma']:+.1f}% lorda {100*x['somma_lorda']:+.1f}% | conto {x['conto']:.0f} calo {100*x['calo']:.0f}% | stop {100*x['stop']:.2f}% leva {x['leva']:.1f} min {x['minuti']:.0f}" + (f" | a caso {x['caso_R']:+.3f} p {x['p_caso']:.3f}" if "caso_R" in x else ""))
if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
