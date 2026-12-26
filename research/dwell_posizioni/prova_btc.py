"""Aggiunta 2: «scarica» su BTC, 2018 - agosto 2020, posizioni a margine Bitfinex. Una sola prova."""
import json, sys, numpy as np, pandas as pd, pos as P, esegui as E; from math import erfc; r = P.r
def confronto(c, R, w, y):
    k = np.isfinite(c); c, R, w, y = c[k] > 0, R[k], w[k], y[k]; v, n = R[c].mean(), R[~c].mean(); _, iw = np.unique(w, return_inverse=True); inf = np.where(c, (R - v) / c.sum(), -(R - n) / (~c).sum()); t = (v - n) / np.sqrt((np.bincount(iw, inf) ** 2).sum()); _, u = np.unique(y, return_inverse=True); o = np.argsort(u, kind="stable"); Rr, u, s = R[o], u[o], c[o]; g = np.random.default_rng(1)
    return dict(n=[int(c.sum()), int((~c).sum())], R=[float(v), float(n)], t=float(t), p_t=.5 * erfc(t / 2 ** .5), p_caso=(1 + sum(Rr[np.argsort(u + g.random(len(u)) * .999)][s].mean() >= v for _ in range(10000))) / 10001)
def bfx(z, F):
    q = np.load(P.K / "bfx.npz"); x = pd.DataFrame(q["x"]).ffill(limit=180).sum(axis=1, min_count=2).values; i = F["e"] + int(z.g0.value // 60_000_000_000) - int(q["t0"]) - P.RIT; ok = (i >= 1440) & (i < len(x)); j = np.where(ok, i, 1440); v = x[j] / x[j - 1440] - 1; return np.where(ok & np.isfinite(v), (v < 0).astype(float), np.nan)
if __name__ == "__main__":
    z = E.mon("BTC"); F = r.forti(z); c = bfx(z, F); prima = F["e"] < int((pd.Timestamp("2020-09-01") - z.g0).total_seconds() // 60); R = E.soli(z, F)
    if sys.argv[1:] == ["copertura"]: print("tocchi", prima.sum(), "con dato", np.isfinite(c[prima]).sum()); sys.exit()
    assert np.isfinite(c[prima]).mean() >= .95, "dati Bitfinex incompleti: prova non eseguita"
    O = dict(bfx_2018_20=confronto(np.where(prima, c, np.nan), R, F["w"], F["y"])); b = P.condizioni(z, F)[:, 0]; O["binance_btc_2020_26"] = confronto(b, R, F["w"], F["y"]); k = np.isfinite(b) & np.isfinite(c); O["accordo_fonti"] = [float((b[k] == c[k]).mean()), int(k.sum())]
    O["bfx_dopo"] = confronto(np.where(prima, np.nan, c), R, F["w"], F["y"]) if k.sum() > 40 else None
    for n, v in (("si", 1), ("no", 0)): t = r.corri(z, P.sub(F, prima & (c == v)), "1,5%", "a"); O["conto_" + n] = r.conto(t)
    json.dump(O, open("prova_btc.json", "w"), indent=1, default=float); [print(k, v) for k, v in O.items()]
