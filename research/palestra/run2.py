"""Palestra · secondo giro (PREREG-2.md): conferma di R3 fuori dai dati che l'hanno scelta. Uso: python run2.py <cache>"""
import sys
import numpy as np, pandas as pd
import pal as P, run as R
RIS = {}


def r3(x, q=.2, fin=120, k=2.):
    c = x.close; m, s = c.rolling(20).mean(), c.rolling(20).std(); sq = (4 * s / m).rolling(fin).rank(pct=True).shift() <= q; ok = x.ok & x.atr.notna() & m.notna(); return (sq & (c > m + k * s) & ok).to_numpy(bool), (sq & (c < m - k * s) & ok).to_numpy(bool)


def atr(x): x["atr"] = pd.concat([x.high - x.low, (x.high - x.close.shift()).abs(), (x.low - x.close.shift()).abs()], axis=1).max(axis=1).rolling(14).mean() / x.close; return x


def ops(X, da, al, sl=P.SL_ATR, te=P.TEMPO, rit=False, **k):
    out, E = [], {}
    for a, x in X.items():
        y = x
        e = P.esiti(y, sl, te) if not rit else ritardo(x, sl, te); E[a] = e
        for d, m in zip((1, -1), r3(x, **k)):
            lib = 0
            for i in np.flatnonzero(m):
                if i < lib or i + 1 >= len(x) or not np.isfinite(e[d]["res"][i]): continue
                lib = i + e[d]["dur"][i]
                if pd.Timestamp(da) <= x.index[i] <= pd.Timestamp(al): out.append((x.index[i], a, d, i, e[d]["res"][i], e[d]["res"][i] / e[d]["sl"][i]))
    return pd.DataFrame(out, columns=["g", "a", "d", "i", "res", "R"]), E


def ritardo(x, sl, te):
    y = x.copy(); n = len(x); e = P.esiti(y, sl, te); fee = P.FEE["cry"]; O, Hh, L, C = (x[k].to_numpy(float) for k in ("open", "high", "low", "close")); s = e[1]["sl"]; t = e[1]["tp"]; out = {}
    for d in (1, -1):
        res, dur = np.full(n, np.nan), np.zeros(n, int)
        for i in np.flatnonzero(np.isfinite(s)):
            if i + 1 >= n: continue
            p = C[i + 1]
            for j in range(2, te + 2):
                if i + j >= n: break
                o, h, l, c = (d * (v[i + j] / p - 1) for v in (O, Hh if d > 0 else L, L if d > 0 else Hh, C)); v = o if o <= -s[i] else -s[i] if l <= -s[i] else t[i] if h >= t[i] else c if j == te + 1 else None
                if v is not None: res[i] = v - 2 * fee; dur[i] = j; break
        out[d] = dict(res=res, dur=dur, sl=s, tp=t)
    return out


def due_p(T, X, E, da, al, seme=0, n=4000):
    r = np.random.default_rng(seme); pr = np.zeros(n)
    for (a, d), y in T.groupby(["a", "d"]):
        x = X[a]; e = E[a][d]; v = (e["res"] / e["sl"])[np.asarray((x.index >= da) & (x.index <= al) & x.ok)]; v = v[np.isfinite(v)]; pr += r.choice(v, (n, len(y))).sum(1)
    m = T.groupby(T.g.dt.to_period("M")).R.agg(["sum", "size"]).to_numpy(float); k = r.integers(0, len(m), (n, len(m))); b = m[k].sum(1); b = b[:, 0] / b[:, 1]
    return round((1 + (pr / len(T) >= T.R.mean()).sum()) / (n + 1), 4), round((1 + (b <= 0).sum()) / (n + 1), 4), round(pr.mean() / len(T), 3), np.quantile(b, [.05, .95]).round(3)


def s(T): return f"n {len(T)}, vinte {100 * (T.res > 0).mean():.0f}%, media {100 * T.res.mean():+.2f}% = {T.R.mean():+.3f} R"


def conto(T, E, X, r, minimo=.25):
    """Come pal.conto con il freno morbido."""
    cal = X["BTC"].index[(X["BTC"].index >= "2022-01-01")]; idx = {a: {g: i for i, g in enumerate(x.index)} for a, x in X.items()}; pg = {g: list(zip(y.a, y.d, y.i)) for g, y in T.groupby("g")}; eq = pk = 1.; ap = {}; c = []
    for g in cal:
        for a in list(ap):
            i, e, noz, old = ap[a]; j = idx[a].get(g)
            if j is None or j <= i: continue
            v = e["per"][i][j - i - 1] * noz; eq += v - old; ap[a][3] = v
            if j - i >= e["dur"][i]: del ap[a]
        pk = max(pk, eq); c.append(eq); cu = max(minimo, 1 + (eq / pk - 1) / .10)
        for a, d, i in pg.get(g, ()):
            if a not in ap: ap[a] = [i, E[a][d], r * cu * eq / E[a][d]["sl"][i], 0.]
    return pd.Series(c, cal)


if __name__ == "__main__":
    R.prepara(sys.argv[1]); X4 = {a: x for a, x in R.G["X"].items() if a in P.CRY}
    # V1
    b = pd.read_csv(P.ROOT / "research/premi/cache/alt_1d.csv.gz", parse_dates=["data"]); NO = {"BTCUSDT", "ETHUSDT", "SOLUSDT", "TRXUSDT"} | {k + "USDT" for k in "USDC FDUSD TUSD BUSD DAI USDE USD1 XUSD EUR XAU XAG PAXG XAUT TSLA AMZN COIN HOOD INTC MSTR PLTR CRCL NVDA META GOOGL AAPL MSFT TSM AMD MU SPY QQQ EWY COPPER CL BZ NATGAS XPT XPD BTCDOM DEFI FOOTBALL BLUEBIRD USTC".split()}
    qv = next(c for c in ("volume_usd", "quote_volume", "qv", "vol_usd", "volume") if c in b); b = b[~b.serie.isin(NO)]; M = b.pivot_table(index="data", columns="serie", values=qv); med = M.rolling(30, min_periods=20).median(); eta = M.notna().cumsum(); S = (med.where(eta >= 120).rank(axis=1, ascending=False) <= 50) & (M > 0)
    XA, b_f = {}, b.pivot_table(index="data", columns="serie", values="f")
    for a, x in b.groupby("serie"):
        x = x.set_index("data").sort_index()[["open", "high", "low", "close"]].astype(float); x = x[x.index >= "2021-06-01"]
        if len(x) < 150 or not S[a].any(): continue
        x["ok"] = S[a].reindex(x.index).fillna(False).astype(bool); x["cl"] = "cry"; x["funding"] = b_f[a].reindex(x.index).fillna(0) if a in b_f else 0.; XA[a] = atr(x)
    P.FEE["cry"] = .0020; T1, E1 = ops(XA, "2022-01-01", "2026-11-30"); P.FEE["cry"] = .0015
    # V2
    X2 = {}
    for a in ("BTC", "ETH"): x = pd.read_csv(P.ROOT / f"research/w32_multi/data/{a}_spot_long.csv.gz", parse_dates=["date"], index_col="date"); x["ok"] = True; x["cl"] = "cry"; x["funding"] = 0.; X2[a] = atr(x)
    X2 |= {a: X4[a] for a in ("SOL", "TRX")}; T2, E2 = ops(X2, "2017-01-01", "2021-12-31"); pp = []
    for n, T, X, E, da, al in (("V1 altre altcoin 2022-26", T1, XA, E1, "2022-01-01", "2026-11-30"), ("V2 prima del 2022", T2, X2, E2, "2017-12-01", "2021-12-31")):
        a, c, k, q = due_p(T, X, E, da, al); pp.append(max(a, c)); print(f"{n}: {s(T)} | caso {k:+.3f} | p date {a}, p mesi {c}, intervallo 90% {q} | monete {T.a.nunique()}, mesi {T.g.dt.to_period('M').nunique()}, per anno {T.groupby(T.g.dt.year).R.agg(['size', 'mean']).round(2).to_dict('index')}")
    h = R.holm(np.array(pp)); print("Holm", h.round(4), "→", "CONFERMATA" if (h < .05).all() and T1.R.mean() > 0 and T2.R.mean() > 0 else "IN PARTE" if min(T1.R.mean(), T2.R.mean()) > 0 and (h < .05).any() else "SMENTITA")
    # robustezza
    T, E = ops(X4, "2022-01-01", "2026-12-21"); a, c, k, q = due_p(T, X4, E, "2022-01-01", "2026-12-21"); print(f"\nPrimo giro R3: {s(T)} | p date {a}, p mesi {c}, intervallo 90% {q}")
    for k in ("a", "d"): print({n: s(y) for n, y in T.groupby(k)})
    print({int(n): s(y) for n, y in T.groupby(T.g.dt.year)})
    for n, k in (("q10", dict(q=.1)), ("q30", dict(q=.3)), ("fin90", dict(fin=90)), ("fin180", dict(fin=180)), ("k1.5", dict(k=1.5)), ("k2.5", dict(k=2.5)), ("sl1", dict(sl=1.)), ("sl2", dict(sl=2.)), ("te10", dict(te=10)), ("te30", dict(te=30)), ("chiusura dopo", dict(rit=True))): print(" ", n, s(ops(X4, "2022-01-01", "2026-12-21", **k)[0]))
    P.FEE["cry"] = .003; print("  costi doppi", s(ops(X4, "2022-01-01", "2026-12-21")[0])); P.FEE["cry"] = .0015; print("  senza le 5 migliori", s(T.sort_values("R").iloc[:-5]))
    # conto
    w = (R.G["eq"]["BTC"] + R.G["eq"]["ETH"]) / 2; w = w["2022":]; wr, mw = R.ridotto(w, "2022-01-01", "2026-12-21"); print(f"\nW3.2 ridotta ({mw:.2f})", P.misure(wr)); cu = {"W3.2 ridotta": wr}
    for r in (.01, .015, .02, .03): cu[f"R3 {r:.1%}"] = conto(T, E, X4, r); print(f"R3 rischio {r:.1%}", P.misure(cu[f"R3 {r:.1%}"]))
    a = cu["R3 1.0%"].pct_change().fillna(0); lo = R.ridotto(cu["R3 1.0%"], "2022-01-01", "2026-12-21")[1]; z = w.pct_change().reindex(a.index).fillna(0); mm = (1 + .5 * mw * z + .5 * lo * a).cumprod(); mr, k = R.ridotto(mm, "2022-01-01", "2026-12-21"); print(f"metà e metà", P.misure(mm), f"| riportata a −10% (×{k:.2f})", P.misure(mr), "| correlazione mensile", round((1 + z).cumprod().resample("ME").last().pct_change().corr((1 + a).cumprod().resample("ME").last().pct_change()), 2))
    pd.DataFrame(cu | {"metà e metà": mm}).resample("W-SUN").last().round(4).to_csv("curve2.csv"); pd.concat([T.assign(prova="primo giro"), T2.assign(prova="V2"), T1.assign(prova="V1")]).round(4).to_csv("r3_operazioni.csv", index=False)
