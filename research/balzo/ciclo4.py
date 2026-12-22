"""Ciclo 4 (PREREG-3.md): comprare il crollo di 15 minuti con volume estremo."""
import itertools, sys, numpy as np, pandas as pd, bal as B
from concurrent.futures import ProcessPoolExecutor as PP
NUOVE = "TRX DOT BCH ATOM UNI FIL NEAR AAVE ETC XLM XTZ ALGO XMR SAND MANA RUNE AXS CRV SNX COMP".split(); VECCHIE = "BTC ETH BNB LTC XRP ADA TRX LINK".split()
VAR = list(itertools.product((1, 2, 3), (1, 2, None), (4, 24, 72)))


def dati(a):
    m, g = a
    if g == "12": return B.carica(m), B.fund(m), B.DA, B.FINE
    k = pd.read_pickle(f"{B.RAW}/{'old' if g == 'C' else 'kl'}_{m}.pkl"); i = pd.date_range(k.index[0], k.index[-1], freq="1min"); k = k.reindex(i); c = k.c.ffill(); v = k[["usd", "tb"]].fillna(0)
    D = dict(i=i, o=k.o.fillna(c).to_numpy(float), h=k.h.fillna(c).to_numpy(float), l=k.l.fillna(c).to_numpy(float), c=c.to_numpy(float), usd=v.usd.to_numpy(float), tb=v.tb.to_numpy(float)); D["su"], D["sb"] = D["usd"], D["tb"]
    return D, (B.fund(m) if g == "B" else (np.array([], "M8[ns]"), np.array([]))), (pd.Timestamp("2018-01-01") if g == "C" else B.DA), (pd.Timestamp("2021-01-01") if g == "C" else B.FINE)


def uno(a):
    (m, g), var, segn = a; D, F, da, fine = dati((m, g)); B.COSTO.setdefault(m, .0012); G = B.griglia(D); out = []
    for t in B.accensioni(G, verso=-1, **segn):
        if not da <= t < fine: continue
        s = B.spinta(G.r15[t])
        for nome, (ks, kt, ore, rit, cx) in var.items():
            sl = min(ks * s, .10); q = B.opera(D, F, m, t, 1, sl, min(kt * s, .15) if kt else .15, ore, ritardo=rit, cx=cx)
            if q: out.append({**q, "v": nome, "gr": g, "s": s})
    return out


def corri(G, var, segn=None):
    L = [(x, var, segn or {}) for x in G]
    with PP(4) as ex: return pd.DataFrame([q for r in ex.map(uno, L) for q in r]).sort_values(["entra", "m"]).reset_index(drop=True)


def tsett(T): w = T.groupby(T.g.dt.to_period("W")).R.agg(["sum", "count"]); m = T.R.mean(); e = (w["sum"] - m * w["count"]); return m / ((e ** 2).sum() ** .5 / len(T))


def riga(T, nome):
    d = B.misure(T); an = max(.5, (T.g.max() - T.g.min()).days / 365.25); return dict(gruppo=nome, n=d["n"], anno_n=round(len(T) / an), vinte=d["vinte"], netto=d["pct"], R=d["R"], PF=d["PF"], p=round(B.p_settimane(T), 4), calo=d["calo"], finale=d["finale"], settimane=T.g.dt.to_period("W").nunique())


if __name__ == "__main__":
    pd.set_option("display.width", 220); T = corri([(m, "12") for m in B.M], {v: (*v, 1, 1.) for v in VAR}); S = T[T.g < B.TAGLIO - pd.Timedelta("3D")]; r = pd.DataFrame([dict(stop=v[0], ob=v[1], ore=v[2], n=len(q), R=q.R.mean(), netto=100 * q.net.mean(), t=tsett(q)) for v, q in S.groupby("v")]).sort_values("t", ascending=False); print("SVILUPPO, 27 varianti: positive", (r.R > 0).sum(), "\n", r.head(8).round(3).to_string(index=False)); w = r.iloc[0]; v = (int(w.stop), None if pd.isna(w.ob) else int(w.ob), int(w.ore)); print("congelata:", v)
    var = {"base": (*v, 1, 1.), "costi doppi": (*v, 1, 2.), "ritardo 5 min": (*v, 5, 1.)}; G = [(m, "12") for m in B.M] + [(m, "B") for m in NUOVE] + [(m, "C") for m in VECCHIE]; T = corri(G, var); T.to_csv("crollo_operazioni.csv", index=False, float_format="%.6g"); H = {}
    U = ["BTC", "ETH", "SOL", "ZEC"]; f12 = T.gr == "12"; sv, pr = T.g < B.TAGLIO, T.g >= B.TAGLIO; P = {"sviluppo 12": f12 & sv, "A prova 12": f12 & pr, "B 20 nuove": T.gr == "B", "C spot 2018-20": T.gr == "C", "BTC ETH SOL ZEC sviluppo": f12 & T.m.isin(U) & sv, "BTC ETH SOL ZEC prova": f12 & T.m.isin(U) & pr, "BTC tutto": f12 & (T.m == "BTC"), "BTC ETH spot 2018-20": (T.gr == "C") & T.m.isin(["BTC", "ETH"])}
    for x in var: print("\n" + x); q = T[T.v == x]; o = [riga(q[k.loc[q.index]], n) for n, k in P.items()]; print(pd.DataFrame(o).to_string(index=False)); H[x] = o
    p = [o["p"] for o in H["base"][2:4]]; print("\nHolm su B e C:", B.holm(p).round(4)); q = T[T.v == "base"]; print("\nper anno\n", q.groupby(["gr", q.g.dt.year]).R.agg(["mean", "size"]).round(3).unstack(0).to_string()); print("\nper moneta\n", q.groupby(["gr", "m"]).R.agg(["mean", "size"]).round(2).T.to_string())
    w = q[q.gr != "C"].groupby(q.g.dt.to_period("W")).agg(R=("R", "sum"), n=("R", "size")).sort_values("R"); print("\nsettimane peggiori e migliori (somma R)\n", pd.concat([w.head(4), w.tail(4)]).round(1).to_string())
