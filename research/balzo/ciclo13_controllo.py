"""Controllo aggiunto al 13b: vicini più prossimi per volatilità, stesso prezzo fermo."""
import json, pickle, numpy as np, pandas as pd, ciclo13 as K, ciclo13_esiti as Z
from concurrent.futures import ProcessPoolExecutor as PP
F = pd.read_csv("ciclo13_preavvisi.csv", parse_dates=["t"]); F = F[F.k == 4]


def uno(m):
    P = pickle.load(open(f"{K.TMP}/{m}.pkl", "rb")); X, lc = P["X"], P["lc"]; s = pd.Series(lc); mx = s[::-1].rolling(240).max()[::-1].shift(-1).to_numpy(); mn = s[::-1].rolling(240).min()[::-1].shift(-1).to_numpy(); amp = np.maximum(mx - lc, lc - mn) / P["sg"]; a, f = max(P["t"], P["a"]), P["f"]
    c = np.flatnonzero((abs(X["z15"][a:f]) < 1) & (abs(X["z60"][a:f]) < 1) & (X["s1h"][a:f] > 0) & (X["s24"][a:f] > 0)) + a; l1, l2 = np.log(X["s1h"][c]), np.log(X["s24"][c]); o = []
    for r in F[F.m == m].itertuples():
        j = P["i"].get_loc(r.t); d = abs(l1 - np.log(X["s1h"][j])) + abs(l2 - np.log(X["s24"][j])); d[abs(c - j) < 1440] = 9e9; k = np.argpartition(d, 100)[:100]; o.append((m, r.g, r.t, r.balzo, float((amp[c[k]] >= 1.5).mean()), float(amp[j]), float(amp[c[k]].mean()), float(np.exp(np.median(l1[k])) / X["s1h"][j]), lc[j + 240] - lc[j] > 0))
    return o


if __name__ == "__main__":
    with PP(4) as ex: T = pd.DataFrame([x for r in ex.map(uno, sorted(F.m.unique())) for x in r], columns="m g t balzo atteso amp amp_att vol su".split())
    T.to_csv("ciclo13_controllo.csv", index=False, float_format="%.4g"); T["w"] = T.t.dt.to_period("W")
    for g, x in [*T.groupby("g"), ("nuove+recenti", T[T.g != "vecchie"])]:
        w = x.groupby("w").agg(b=("balzo", "sum"), a=("atteso", "sum")); i = Z.ic(w, lambda s: s[:, 0] / s[:, 1]); print(f"{g}: {len(x)} casi in {x.w.nunique()} settimane, balzo {100*x.balzo.mean():.1f}% contro {100*x.atteso.mean():.1f}% = {x.balzo.sum()/x.atteso.sum():.2f} volte [{i[0]:.2f}, {i[1]:.2f}]; ampiezza massima {x.amp.mean():.2f} σ contro {x.amp_att.mean():.2f}; volatilità dei vicini/evento {x.vol.median():.2f}; su dopo 4 ore {100*x.su.mean():.0f}%")
    print(T[T.g != "vecchie"].groupby(T.t.dt.to_period("Q")).agg(n=("balzo", "size"), balzo=("balzo", "mean"), atteso=("atteso", "mean")).round(3).to_string()); print(T[T.g != "vecchie"].groupby("m").balzo.agg(["size", "mean"]).sort_values("size", ascending=False).head(12).round(2).to_string())
