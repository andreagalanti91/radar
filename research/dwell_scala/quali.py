"""Esplorativo, dopo la prova: quali livelli respingono di più? Quota respinta 2% prima di rompere 2%, prima/dopo il 2023, 12 monete."""
import numpy as np, pandas as pd, run, ds
from multiprocessing import Pool
def uno(s):
    D = ds.Dati(s); r = D.reazione("ritorno3", max("2018-01-01", str(D.g0 + pd.Timedelta(days=80))[:10])); off, lv, eta = D.fonte(True); b = r[:, 0].astype(int); v = r[:, 1]; C, H, L = D.C, D.H, D.L; q = D.d.q.values; t = D.d.tbq.values; Q = np.r_[0, np.cumsum(q)]; T = np.r_[0, np.cumsum(t)]; o = []
    for i, x in enumerate(b):
        g = x // 96; k = np.arange(off[g], off[g + 1]); p = C[x - 1]; z = k[(lv[k] > p) if v[i] > 0 else (lv[k] < p)]; z = z[(H[x] >= lv[z] * .999) if v[i] > 0 else (L[x] <= lv[z] * 1.001)]; z = z[eta[z] >= 200] if len(z) else z
        if not len(z): continue
        z = z[0] if v[i] > 0 else z[-1]; l = lv[z]; a = max(0, x - 5760); ore = ((L[a:x] <= l * 1.001) & (H[a:x] >= l * .999)).sum() / 4; o.append((s, x, v[i], r[i, 3], r[i, 4], eta[z] / 96, ore, (C[x - 1] / C[x - 97] - 1) * v[i], (C[x - 1] / C[x - 17] - 1) * v[i], (Q[x] - Q[x - 96]) / ((Q[x] - Q[x - 1920]) / 20), (2 * (T[x] - T[x - 16]) / max(1, Q[x] - Q[x - 16]) - 1) * v[i], -D.tr[g] * v[i], (D.g0 + pd.Timedelta(minutes=15 * x)).year))
    return pd.DataFrame(o, columns="s b v r1 r2 eta ore corsa24 corsa4 vol delta tend anno".split())
if __name__ == "__main__":
    d = pd.concat(Pool(4).map(uno, ["BTC", *ds.ALTRE])); d = d[d.r2 != 0]; d["su"] = d.r2 > 0; d["p"] = np.where(d.anno < 2023, "18-22", "23-26"); print("tocchi", len(d), "respinti 2%:", round(d.su.mean() * 100, 1), "| BTC", round(d[d.s == "BTC"].su.mean() * 100, 1), "su", (d.s == "BTC").sum())
    TG = dict(eta=[3, 5, 7, 14, 30, 61], ore=[-1, 5, 10, 20, 40, 999], corsa24=[-9, .01, .03, .06, .1, 9], corsa4=[-9, .005, .015, .03, .06, 9], vol=[0, .6, .9, 1.3, 2, 99], delta=[-2, -.1, 0, .05, .1, 2], tend=[-2, -.5, .5, 2], v=[-2, 0, 2])
    for c, e in TG.items():
        d["f"] = pd.cut(d[c], e); g = d.groupby(["f", "p"], observed=True).su.agg(["mean", "size"]).unstack(); bt = d[d.s == "BTC"].groupby("f", observed=True).su.agg(["mean", "size"]); print(c); print("   ", " | ".join(f"{k}: {g.loc[k][('mean','18-22')]*100:.0f}/{g.loc[k][('mean','23-26')]*100:.0f}% (n {int(g.loc[k]['size'].sum())}, BTC {bt['mean'].get(k, np.nan)*100:.0f}% di {bt['size'].get(k, 0)})" for k in g.index))
