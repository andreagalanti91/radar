"""Palestra · prove del PREREG. Uso: python run.py <cache>. Scrive risultati.txt, conti.csv, regole.csv, curve.csv, operazioni.csv"""
import json, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
import pal as P
GIU = {"crypto": ("2022-01-01", "2026-12-21", "cry"), "tradfi": ("2013-01-01", "2026-11-20", "tf"), "insieme": ("2022-01-01", "2026-11-20", "cry tf")}; N = 500; G = {}


def prepara(cache):
    w, eq = P.versi_w32(); X, vix = P.carica(cache); X = P.indicatori(X, vix, w); G.update(X=X, eq=eq, idx={a: {g: i for i, g in enumerate(x.index)} for a, x in X.items()}, T={})


def tab(sl=P.SL_ATR, te=P.TEMPO):
    if (sl, te) not in G["T"]: G["T"][sl, te] = P.tabella(G["X"], sl, te)
    return G["T"][sl, te]


def prova(u, modo, sl=P.SL_ATR, te=P.TEMPO, rischio=.01, **k):
    da, al, cl = GIU[u]; T, E = tab(sl, te); T = T[T.cl.isin(cl.split())].reset_index(drop=True); ok, prev = P.scegli(T, modo, **k); s = T[ok & (T.g >= da) & (T.g <= al)].assign(prev=prev[ok & (T.g >= da) & (T.g <= al)])
    s = s.sort_values(["g", "prev"], ascending=[True, False], kind="stable"); cal = pd.DatetimeIndex(sorted({g for a, x in G["X"].items() if x.cl.iloc[0] in cl for g in x.index if pd.Timestamp(da) <= g <= pd.Timestamp(al)}))
    c, f = P.conto(list(zip(s.g, s.a, s.d, s.i)), cal, G["idx"], E, rischio); f = pd.DataFrame(f, columns=["g", "fine", "a", "d", "utile", "res", "noz"]); return c, f, E, cal


def riga(c, f):
    m = P.misure(c); h = len(c) // 2; v, p = f.utile[f.utile > 0].sum(), -f.utile[f.utile < 0].sum()
    return m | dict(n=len(f), vinte=round(100 * (f.res > 0).mean()) if len(f) else 0, media_vinta=round(100 * f.res[f.res > 0].mean(), 1), media_persa=round(100 * f.res[f.res <= 0].mean(), 1), media=round(100 * f.res.mean(), 2), pf=round(v / p, 2) if p else np.nan, meta1=round(100 * (c.iloc[h] / c.iloc[0] - 1), 1), meta2=round(100 * (c.iloc[-1] / c.iloc[h] - 1), 1))


def caso(arg):
    u, f, E, cal, seme = arg; da, al, _ = GIU[u]; r = np.random.default_rng(seme); L = {a: np.flatnonzero((x.index >= da) & (x.index <= al) & x.ok & x.atr.notna() & x.s100.notna())[:-1] for a, x in G["X"].items() if a in set(f.a)}; out = []
    for _ in range(N // 4):
        ops = [(G["X"][a].index[i], a, d, i) for a, d in zip(f.a, f.d) for i in [r.choice(L[a])]]; ops.sort(key=lambda o: o[0]); out.append(P.conto(ops, cal, G["idx"], E)[0].iloc[-1])
    return out


def ridotto(e, da, al):
    r = e[da:al].pct_change().fillna(0); f = lambda k: float((lambda c: (c / c.cummax() - 1).min())((1 + k * r).cumprod())); lo, hi = 0, 3
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) > -.10 else (lo, m)
    return (1 + lo * r).cumprod(), lo


def holm(p): o = np.argsort(p); m = len(p); v = np.empty(m); v[o] = np.minimum(1, np.maximum.accumulate(np.array(p)[o] * (m - np.arange(m)))); return v


if __name__ == "__main__":
    prepara(sys.argv[1]); tab(); X = G["X"]; R, CU, F = [], {}, []; VIC = dict(A1=[dict(sl=1.), dict(sl=2.), dict(te=10), dict(te=30), dict(prud=10), dict(prud=100), dict(pmin=.8)], A2=[dict(sl=1.), dict(sl=2.), dict(te=10), dict(te=30), dict(pen=60), dict(pen=600), dict(soglia=.2)])
    w = (G["eq"]["BTC"] + G["eq"]["ETH"]) / 2; spy = X["SPY"].close
    for k in VIC["A1"][:4]: tab(k.get("sl", P.SL_ATR), k.get("te", P.TEMPO))
    with Pool(4) as pool:
        for u, (da, al, _) in GIU.items():
            b, m = ridotto(spy if u == "tradfi" else w, da, al); CU[f"{u} confronto"] = b; R.append(dict(universo=u, modo="SPY ridotto" if u == "tradfi" else "W3.2 ridotta", **P.misure(b), quota=round(m, 2)))
            for modo in ("A0", "A1", "A2"):
                c, f, E, cal = prova(u, modo); CU[f"{u} {modo}"] = c; F.append(f.assign(universo=u, modo=modo)); q = dict(universo=u, modo=modo, **riga(c, f)); cs = pool.map(caso, [(u, f, {k: E[k] for k in set(f.a)}, cal, s) for s in range(4)]) if len(f) else [[9]]
                cs = np.concatenate(cs); q["p"] = round((1 + (cs >= c.iloc[-1]).sum()) / (1 + len(cs)), 3); q["caso"] = round(1e4 * np.median(cs))
                if modo != "A0": q["vicini"] = " ".join(f"{P.misure(prova(u, modo, **k)[0])['cagr']:+.1f}" for k in VIC[modo])
                R.append(q)
    R = pd.DataFrame(R); i = R.modo.isin(["A1", "A2"]); R.loc[i, "holm"] = holm(R[i].p.to_numpy()); R.to_csv("conti.csv", index=False); pd.set_option("display.width", 250); print(R.drop(columns="vicini").to_string(index=False)); print(R[i][["universo", "modo", "vicini"]].to_string(index=False))
    pd.DataFrame(CU).resample("W-SUN").last().round(4).to_csv("curve.csv"); pd.concat(F).round(5).to_csv("operazioni.csv", index=False)
    # singole regole: risultato medio per operazione (unità di rischio) contro date a sorte
    T, E = tab(); r = np.random.default_rng(1); Q = []
    for cl, u in (("cry", "crypto"), ("tf", "tradfi")):
        da, al, _ = GIU[u]
        for n, s in T[(T.cl == cl) & (T.g >= da) & (T.g <= al) & ~T.aperta].groupby("regola"):
            pr = np.zeros(2000)
            for (a, d), y in s.groupby(["a", "d"]):
                x = X[a]; e = E[a][d]; v = (e["res"] / e["sl"])[(x.index >= da) & (x.index <= al) & x.ok]; v = v[np.isfinite(v)]; pr += r.choice(v, (2000, len(y))).sum(1)
            t = pd.Timestamp(da) + (pd.Timestamp(al) - pd.Timestamp(da)) / 2; Q.append(dict(classe=cl, regola=n, n=len(s), long=int((s.d > 0).sum()), vinte=round(100 * (s.res > 0).mean()), R=round(s.R.mean(), 3), R1=round(s.R[s.g < t].mean(), 3), R2=round(s.R[s.g >= t].mean(), 3), caso=round(pr.mean() / len(s), 3), p=round((1 + (pr / len(s) >= s.R.mean()).sum()) / 2001, 4)))
    Q = pd.DataFrame(Q); Q["holm"] = holm(Q.p.to_numpy()); Q.to_csv("regole.csv", index=False); print(Q.to_string(index=False))
    print("ingressi a caso, quota che tocca il TP / lo SL / a tempo, risultato medio in unità di rischio:")
    for cl, u in (("cry", "crypto"), ("tf", "tradfi")):
        for d in (1, -1):
            v = [(E[a][d]["res"][m], E[a][d]["sl"][m], E[a][d]["tp"][m]) for a, x in X.items() if x.cl.iloc[0] == cl for m in [np.isfinite(E[a][d]["res"]) & (x.index >= GIU[u][0]) & x.ok.to_numpy()]]; a_, b_, c_ = (np.concatenate(q) for q in zip(*v))
            print(f"  {u} {'long' if d > 0 else 'short'}: TP {100 * (a_ > c_ * .85).mean():.0f}%, SL {100 * (a_ < -b_).mean():.0f}%, media {np.mean(a_ / b_):+.3f} · SL medio {100 * b_.mean():.1f}%, TP medio {100 * c_.mean():.1f}%")
