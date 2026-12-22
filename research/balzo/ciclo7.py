"""Ciclo 7 (PREREG-2.md): che cosa dice l'order book da solo, e da che parte va un volume insolito a prezzo fermo."""
import numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP
DA = pd.Timestamp("2023-01-15")


def uno(m):
    P = C.dati(m); lc, sg, i = P["lc"], P["sg"], P["i"]; G = B.griglia(B.carica(m), m); b = B._file("book", m); b = b[~b.index.duplicated()]; b.index = b.index.floor("5min") + pd.Timedelta("5min"); b = b[~b.index.duplicated(keep="last")]; b = b[b.index >= DA - pd.Timedelta("8D")]
    su, gi = b["1"], b["-1"]; nm = lambda s: s / s.rolling(2016, min_periods=1000).median().shift(1); a, v, t = nm(su), nm(gi), nm(su + gi); sq = (gi - su) / (gi + su); lim = sq[(sq.index >= DA) & (sq.index < B.TAGLIO)].sub(0).abs().quantile(.99)
    E = {"svuotato": (t <= .5, None), "vendite sottili": ((a <= .5) & (v >= .8), 1), "acquisti sottili": ((v <= .5) & (a >= .8), -1), "muro in acquisto": ((v >= 2) & (a <= 1.2), 1), "muro in vendita": ((a >= 2) & (v <= 1.2), -1), "squilibrio acquisti": (sq >= lim, 1), "squilibrio vendite": (sq <= -lim, -1)}
    vr = pd.Series(np.abs(np.r_[0, np.diff(lc)])).rolling(1440).mean().to_numpy() / sg; J = i.get_indexer(b.index[(b.index >= DA) & (b.index < B.FINE - pd.Timedelta("1D"))]); J = J[J >= 0]; q = np.nanquantile(vr[J], np.linspace(.1, .9, 9)); dec = np.digitize(vr[J], q); r = np.random.default_rng(5); out, W = [], []; mv = lambda j: np.max(np.abs(lc[j + 1:j + 241] - lc[j])) >= 1.5 * sg[j]
    for n, (ok, d) in E.items():
        k = i.get_indexer(ok.index[ok.to_numpy() & (ok.index >= DA) & (ok.index < B.FINE - pd.Timedelta("1D"))]); k = C.primi(k[k >= 0])
        for per, x, y in (("sviluppo", 0, P["t"]), ("prova", P["t"], 10 ** 9)):
            e = k[(k >= x) & (k < y)]; de = np.digitize(vr[e], q); z = J[(J >= x) & (J < y)]; dz = dec[(J >= x) & (J < y)]; ab = np.concatenate([r.choice(z[dz == u], 20 * int((de == u).sum())) for u in range(10) if (de == u).any()]) if len(e) else e; mesi = 17.5 if per == "sviluppo" else 29.7
            out.append(dict(m=m, evento=n, periodo=per, n=len(e), mese=len(e) / mesi, balzo=100 * np.mean([mv(j) for j in e]) if len(e) else np.nan, pari=100 * np.mean([mv(j) for j in ab]) if len(e) else np.nan))
            if d: W += [dict(m=m, tipo=n.split()[0] if "sottili" not in n else "lato sottile", t=i[j], per=per, r=d * (lc[j + 240] - lc[j])) for j in e]
    v15, z15, _ = P["X"][15]; k = np.arange(i.get_indexer([DA])[0], P["f"]); F = C.primi(k[(v15[k] >= 8) & (np.abs(z15[k]) < 1)]); fd = B.fund(m); H = []
    for j in F:
        g = i[j].floor("5min"); w = G.loc[g]; n = np.searchsorted(fd[0], g.to_datetime64()) - 1; r1 = lc[j] - lc[j - 60]
        H.append(dict(m=m, t=i[j], per="sviluppo" if j < P["t"] else "prova", r=lc[j + 240] - lc[j], perp=w.q - .5, spot=w.qs - .5, book=sq.get(g, np.nan), oi=np.sign(r1) * w.doi, funding=-fd[1][n]))
    return out, W, H


def pset(t, r, seme=4):
    w = pd.Series(np.asarray(r), pd.DatetimeIndex(t)); w = w.groupby(w.index.to_period("W")).agg(["sum", "count"]).to_numpy(); g = np.random.default_rng(seme); x = w[g.integers(0, len(w), (4000, len(w)))].sum(1); return float((x[:, 0] / x[:, 1] <= 0).mean())


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    with PP(4) as ex: R = list(ex.map(uno, C.MM))
    T = pd.DataFrame([x for r in R for x in r[0]]); print("7a · balzo entro 4 ore dopo un evento del book, contro pari volatilità (%)"); q = T.assign(b=T.balzo * T.n, p=T.pari * T.n).groupby(["evento", "periodo"], sort=False).agg(n=("n", "sum"), mese=("mese", "mean"), b=("b", "sum"), p=("p", "sum")); q["balzo"], q["pari"] = q.b / q.n, q.p / q.n; q["volte"] = q.balzo / q.pari; print(q[["n", "mese", "balzo", "pari", "volte"]].round(2).to_string()); print("\nprova, per moneta: volte\n", T[T.periodo == "prova"].assign(volte=lambda x: x.balzo / x.pari).pivot(index="evento", columns="m", values="volte").round(1).to_string())
    W = pd.DataFrame([x for r in R for x in r[1]]); print("\n7a · verso atteso, rendimento a 4 ore (%)"); ps = []
    for n in ("lato sottile", "muro", "squilibrio"): s, p = W[(W.tipo == n) & (W.per == "sviluppo")], W[(W.tipo == n) & (W.per == "prova")]; ps.append(pset(p.t, p.r)); print(f"{n:14} sviluppo {100*s.r.mean():+.3f} (n {len(s)}) prova {100*p.r.mean():+.3f} (n {len(p)}), giusto {100*(p.r>0).mean():.0f}%, p {ps[-1]:.3f}")
    H = pd.DataFrame([x for r in R for x in r[2]]); print("\n7b · volume insolito a prezzo fermo: chi indovina il verso delle 4 ore dopo"); ph = []
    for c in ("perp", "spot", "book", "oi", "funding"):
        o = []
        for per in ("sviluppo", "prova"): h = H[(H.per == per) & H[c].notna() & (H[c] != 0)]; x = np.sign(h[c]) * h.r; f = h[c].abs() >= h[c].abs().quantile(.67); o.append(f"{per} {100*(x>0).mean():.0f}% {100*x.mean():+.3f} (terzo più netto {100*(x[f]>0).mean():.0f}% {100*x[f].mean():+.3f}, n {len(h)})")
        ph.append(pset(h.t, x)); print(f"{c:8}", " | ".join(o), f"p {ph[-1]:.3f}")
    print("Holm 7a", B.holm(ps).round(3), "7b", B.holm(ph).round(3)); T.to_csv("ciclo7.csv", index=False, float_format="%.4g")
