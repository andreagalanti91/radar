"""Ciclo 9 (PREREG-2.md): l'allarme finale su 28 monete mai usate per tararlo."""
import os, sys, numpy as np, pandas as pd, bal as B, ciclo2 as C, ciclo6 as C6, ciclo4
from concurrent.futures import ProcessPoolExecutor as PP
ALTRE = [m for m in B.M if m not in C.MM]; TUTTE = ALTRE + ciclo4.NUOVE


def carica(m, raw=B.RAW):
    k = pd.read_pickle(f"{raw}/kl_{m}.pkl"); i = pd.date_range(max(k.index[0], B.DA - pd.Timedelta("30D")), k.index[-1], freq="1min"); k = k.reindex(i); c = k.c.ffill(); v = k[["usd", "tb"]].fillna(0); n = np.zeros(len(i)); return dict(i=i, o=k.o.fillna(c).to_numpy(float), h=k.h.fillna(c).to_numpy(float), l=k.l.fillna(c).to_numpy(float), c=c.to_numpy(float), usd=v.usd.to_numpy(float), tb=v.tb.to_numpy(float), su=n, sb=n)


def uno(m):
    B.carica = carica; C.W = (5,); P = C.dati(m); a, t, f = P["a"], P["t"], P["f"]; o, ev = [], []; rg = np.random.default_rng(0)
    if (t - a) / 43776 < 6 or (f - t) / 43776 < 6: return [], []
    for d in (1, -1):
        S = C6.punti(P, 5, .5, 30, d); bz = C.balzi(P, d, t, f)
        for liv, te in (("giallo", 8), ("rosso", 2)):
            y = C6.tara(S, a, t, te); c, r, K = C6.misura(P, S, y, d, t, f); E = C.primi(K); e = C.esito(P, E, d); veri = np.mean([any(i0 - 5 <= x <= fi for i0, _, fi in bz) for x in E]); pl = np.mean([C.copertura(np.sort((K - t + s) % (f - t) + t), bz) for s in rg.integers(10080, f - t - 10080, 20)]); g = [d * (P["lc"][x + 240] - P["lc"][x]) / P["sg"][x] for x in E]
            o.append(dict(m=m, gr="8 rimaste" if m in ALTRE else "20 nuove", verso="su" if d > 0 else "giù", liv=liv, soglia=y, mese=len(E) / ((f - t) / 43776), balzi=len(bz), copertura=c, a_caso=100 * pl, resta=r, veri=100 * veri, prosegue=100 * (e > 0).mean(), torna=100 * (e < 0).mean(), n=len(E))); ev += [(m, d, liv, P["i"][x], int(q), z) for x, q, z in zip(E, e, g)]
    return o, ev


if __name__ == "__main__":
    with PP(4) as ex: R = list(ex.map(uno, TUTTE))
    T = pd.DataFrame([x for r in R for x in r[0]]); T.to_csv("ciclo9.csv", index=False, float_format="%.4g"); V = pd.DataFrame([x for r in R for x in r[1]], columns=["m", "d", "liv", "t", "e", "r4"]); q = ["mese", "copertura", "a_caso", "resta", "veri", "prosegue", "torna"]
    print("monete", T.m.nunique(), "escluse", sorted(set(TUTTE) - set(T.m))); print(T.groupby("liv")[q].mean().round(1).to_string()); print(T.groupby(["liv", "gr", "verso"])[q].mean().round(1).to_string()); print("copertura giallo per moneta: min, mediana, max", T[T.liv == "giallo"].groupby("m").copertura.mean().quantile([0, .5, 1]).round(0).tolist())
    rg = np.random.default_rng(1); V["me"] = V.t.dt.strftime("%Y-%m")
    for liv in ("giallo", "rosso"):
        for d in (1, -1):
            v = V[(V.liv == liv) & (V.d == d)]; G = v.groupby("me").agg(s=("e", "sum"), r=("r4", "sum"), n=("e", "size")).to_numpy(float); k = rg.integers(0, len(G), (5000, len(G))); b = G[k].sum(1); print(f"{liv} {'su' if d > 0 else 'giù'}: n {len(v)}, prosegue meno torna {100*v.e.mean():+.1f} punti [{', '.join(f'{x:+.1f}' for x in np.percentile(100*b[:,0]/b[:,2], [2.5, 97.5]))}], dopo 4 ore {v.r4.mean():+.3f} σ [{', '.join(f'{x:+.3f}' for x in np.percentile(b[:,1]/b[:,2], [2.5, 97.5]))}]")
