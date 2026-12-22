"""Ciclo 3 (PREREG-2.md): versione candidata, compromesso fra allarmi e copertura, chi prosegue, volume insolito a prezzo fermo."""
import json, numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP
MM = C.MM; GI, RO = (30, 2), (3, 5)


def uno(m):
    P = C.dati(m); a, t, f = P["a"], P["t"], P["f"]; lc, i, sg = P["lc"], P["i"], P["sg"]; mesi = (f - t) / 43776; tab, sogl, ev, K0 = [], {}, [], {}
    for d in (1, -1):
        v = "su" if d > 0 else "giù"; bz = C.balzi(P, d, t, f); zg, zr = C.tara(P, *GI, 0, d, 8), C.tara(P, *RO, 0, d, 2); sogl[v] = {"giallo": zg, "rosso": zr}
        for k in (1, 2, 4, 8, 16):
            z1, z2 = C.tara(P, *GI, 0, d, k), C.tara(P, *RO, 0, d, max(.5, k / 4)); g, r = C.sel(P, *GI, 0, d, z1, t, f), C.sel(P, *RO, 0, d, z2, t, f); K = np.union1d(g, r); E = C.primi(K); e = C.esito(P, E, d); q = [d * lc[j] - (d * lc[j - 60:j + 1]).min() for j in E]
            tab.append(dict(m=m, verso=v, tetto=k, mese=len(E) / mesi, copertura=100 * C.copertura(K, bz), solo_giallo=100 * C.copertura(g, bz), solo_rosso=100 * C.copertura(r, bz), prosegue=100 * (e > 0).mean(), torna=100 * (e < 0).mean(), gia_fatto=100 * np.median(q), n=len(E)))
        b0 = max(a, i.get_indexer([pd.Timestamp("2023-01-08")], method="bfill")[0]); K = np.union1d(C.sel(P, *GI, 0, d, zg, b0, f), C.sel(P, *RO, 0, d, zr, b0, f)); E = C.primi(K); K0[d] = i[E]; G = B.griglia(B.carica(m), m) if d > 0 else G; bk = B._file("book", m) if d > 0 else bk; F = B.fund(m)
        if d > 0: bk = bk[~bk.index.duplicated()]; bk.index = bk.index.floor("5min") + pd.Timedelta("5min"); bk = bk[~bk.index.duplicated(keep="last")]; nb = bk / bk.rolling(2016, min_periods=1000).median().shift(1); doi1 = G.oi.pct_change(12, fill_method=None); mx, mn = np.log(G.h.rolling(288).max()), np.log(G.l.rolling(288).min())
        for j, e in zip(E, C.esito(P, E, d)):
            g = i[j].floor("5min"); w = G.loc[g] if g in G.index else None
            if w is None: continue
            fr, di = ("1", "-1") if d > 0 else ("-1", "1"); h = g in bk.index; n = np.searchsorted(F[0], g.to_datetime64()) - 1; s = 1 if d > 0 else -1
            ev.append(dict(m=m, d=d, t=i[j], e=int(e), sg=sg[j], V=np.log(P["X"][30][0][j]), z=d * P["X"][30][1][j], z3=d * P["X"][3][1][j], q=s * (P["X"][30][2][j] - .5), qs=s * (w.qs - .5), doi=w.doi, doi1=doi1.get(g), fund=s * F[1][n], dav=np.log(nb.at[g, fr]) if h else np.nan, die=np.log(nb.at[g, di]) if h else np.nan, sq=s * (bk.at[g, "-1"] - bk.at[g, "1"]) / (bk.at[g, "-1"] + bk.at[g, "1"]) if h else np.nan, est=(mx[g] - lc[j] if d > 0 else lc[j] - mn[g]) / sg[j]))
    # 3b: volume insolito a prezzo fermo
    v15, z15, q15 = P["X"][15]; k = np.arange(a, f); vr = pd.Series(np.abs(np.r_[0, np.diff(lc)])).rolling(1440).mean().to_numpy() / sg; ok = (v15[k] >= 8) & (np.abs(z15[k]) < 1); E = C.primi(k[ok]); dec = np.digitize(vr[k], np.nanquantile(vr[k], np.linspace(.1, .9, 9))); r = np.random.default_rng(6); mv = lambda J, d: np.array([np.max(d * (lc[j + 1:j + 241] - lc[j])) >= 1.5 * sg[j] for j in J])
    dE = dec[E - a]; ab = np.concatenate([r.choice(k[dec == x], 40 * int((dE == x).sum())) for x in range(10) if (dE == x).any()]) if len(E) else E; ab = ab[(v15[ab] < 8) & (np.abs(z15[ab]) < 1)]; hi = q15[E] >= .5
    fermo = dict(m=m, n=len(E), mese=round(len(E) / ((f - a) / 43776), 1), su=100 * mv(E, 1).mean(), giu=100 * mv(E, -1).mean(), su_pari=100 * mv(ab, 1).mean(), giu_pari=100 * mv(ab, -1).mean(), su_se_comprano=100 * mv(E[hi], 1).mean(), giu_se_vendono=100 * mv(E[~hi], -1).mean())
    return tab, sogl, ev, fermo, {d: list(K0[d]) for d in K0}, pd.Series(lc, i)[::5] if m == "BTC" else None


if __name__ == "__main__":
    from sklearn.linear_model import LogisticRegression as LR
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.impute import SimpleImputer
    from sklearn.metrics import roc_auc_score as AUC
    pd.set_option("display.width", 230)
    with PP(4) as ex: R = list(ex.map(uno, MM))
    T = pd.DataFrame([x for r in R for x in r[0]]); print("COMPROMESSO in prova, media di 4 monete e 2 versi\n", T.groupby("tetto").mean(numeric_only=True).round(1).to_string()); print("\ntetto 8 (giallo) e 2 (rosso), per moneta\n", T[T.tetto == 8].round(1).to_string(index=False)); json.dump({m: r[1] for m, r in zip(MM, R)}, open("ciclo3_z.json", "w"), ensure_ascii=False); T.to_csv("ciclo3_compromesso.csv", index=False, float_format="%.4g")
    E = pd.DataFrame([x for r in R for x in r[2]]); al = {m: r[4] for m, r in zip(MM, R)}; btc = R[0][5]
    E["altre"] = [float(any(pd.Timedelta(0) < x.t - u <= pd.Timedelta("2h") for o in MM if o != x.m for u in al[o][x.d])) for x in E.itertuples()]; E["btc4h"] = [x.d * (btc.asof(x.t) - btc.asof(x.t - pd.Timedelta("4h"))) for x in E.itertuples()]
    E.to_csv("ciclo3_allarmi.csv", index=False, float_format="%.5g"); c = ["V", "z", "z3", "q", "qs", "doi", "doi1", "fund", "dav", "die", "sq", "est", "altre", "btc4h", "d"]; X = E[E.e != 0]; tr, te = X[X.t < B.TAGLIO - pd.Timedelta("1D")], X[X.t >= B.TAGLIO]; f = make_pipeline(SimpleImputer(), StandardScaler(), LR(C=.05)).fit(tr[c], tr.e > 0); p = f.predict_proba(te[c])[:, 1]; g = np.random.default_rng(3); wk = te.t.dt.to_period("W").to_numpy(); S = {u: np.flatnonzero(wk == u) for u in np.unique(wk)}; ks = list(S); bs = []
    for _ in range(1500): j = np.concatenate([S[ks[x]] for x in g.integers(0, len(ks), len(ks))]); bs.append(AUC(te.e.to_numpy()[j] > 0, p[j]))
    print(f"\n3a · chi prosegue: addestramento {len(tr)}, prova {len(te)}, AUC {AUC(te.e > 0, p):.3f} (90%: {np.quantile(bs, .05):.3f}–{np.quantile(bs, .95):.3f}), p {np.mean(np.array(bs) <= .5):.3f}"); print("pesi", dict(zip(c, f[-1].coef_[0].round(2))))
    Y = E[E.t >= B.TAGLIO].copy(); Y["p"] = f.predict_proba(Y[c])[:, 1]; cost = 2 * Y.m.map(B.COSTO); Y["seg"] = Y.e * .5 * Y.sg - cost; Y["con"] = -Y.e * .5 * Y.sg - cost; Y["terzo"] = pd.qcut(Y.p, 3, labels=["basso", "medio", "alto"]); print(Y.groupby("terzo", observed=True).agg(n=("e", "size"), prosegue=("e", lambda e: 100 * (e > 0).mean()), torna=("e", lambda e: 100 * (e < 0).mean()), netto_seguendo=("seg", lambda s: 100 * s.mean()), netto_contro=("con", lambda s: 100 * s.mean())).round(2).to_string())
    print("\nuna variabile alla volta, in prova: prosegue / (prosegue + torna) nel terzo basso, medio, alto")
    for v in c[:-1]:
        q = te[v]; u = pd.qcut(q.rank(method="first"), 3, labels=False) if v != "altre" else (q * 2); print(f"{v:6}", " ".join(f"{100*(te.e[u==k]>0).mean():.0f}%" if (u == k).any() else "–" for k in (0, 1, 2)), "| sviluppo", " ".join(f"{100*(tr.e[(pd.qcut(tr[v].rank(method='first'),3,labels=False) if v!='altre' else tr[v]*2)==k]>0).mean():.0f}%" for k in (0, 1, 2)))
    print("\n3b · volume insolito a prezzo fermo: quota con un balzo entro 4 ore, contro minuti di pari volatilità\n", pd.DataFrame([r[3] for r in R]).round(1).to_string(index=False))
