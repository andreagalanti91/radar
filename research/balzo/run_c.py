"""Blocco C: si vede prima? Ogni 15 minuti, a prezzo ancora fermo (|z| < 2), accensione nei 60 minuti dopo. BTC, ETH, SOL, ZEC insieme, dati relativi a ciascuna moneta."""
import warnings, numpy as np, pandas as pd, bal as B
from concurrent.futures import ProcessPoolExecutor as PP
from sklearn.ensemble import HistGradientBoostingClassifier as HG
from sklearn.linear_model import LogisticRegression as LR
from sklearn.metrics import roc_auc_score as AUC
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
warnings.filterwarnings("ignore"); MM = ["BTC", "ETH", "SOL", "ZEC"]


def tab(m):
    D = B.carica(m); g = B.griglia(D, m); lc = np.log(g.c); r5 = lc.diff(); x = pd.DataFrame(index=g.index); md = lambda v: v / v.rolling(2016, min_periods=1000).median().shift(1)
    for k, n in ((1, "5m"), (3, "15m"), (12, "1h"), (48, "4h")):
        v = g.usd.rolling(k).sum(); s = g.su.rolling(k).sum(); x[f"vol_{n}"] = np.log(md(v).clip(lower=.01)); x[f"tk_{n}"] = g.tb.rolling(k).sum() / v - .5; x[f"tks_{n}"] = g.sb.rolling(k).sum() / s.where(s > 0) - .5; x[f"z_{n}"] = lc.diff(k) / (g.sig * k ** .5); x[f"doi_{n}"] = g.oi.pct_change(k, fill_method=None)
    x["diff_tk"] = x.tks_1h - x.tk_1h; x["doi_24h"] = g.oi.pct_change(288, fill_method=None); x["quota_spot"] = md(g.su.rolling(12).sum() / g.usd.rolling(12).sum()); x["compr_1h"] = np.log((r5.rolling(12).std() / g.sig).clip(lower=.01)); x["compr_24h"] = np.log((r5.rolling(288).std() / g.sig).clip(lower=.01))
    sd = g.sig * 288 ** .5; x["da_max"] = (lc - np.log(g.h.rolling(288).max())) / sd; x["da_min"] = (lc - np.log(g.l.rolling(288).min())) / sd; h = g.index.hour + g.index.minute / 60; x["ora_s"], x["ora_c"] = np.sin(h * np.pi / 12), np.cos(h * np.pi / 12)
    ft, fv = B.fund(m); j = np.searchsorted(ft, g.index.to_numpy(), "right") - 1; x["funding"] = np.where(j >= 0, fv[np.maximum(j, 0)], np.nan) if len(fv) else np.nan
    b = B._file("book", m); b = b[~b.index.duplicated()]; b.index = b.index.floor("5min") + pd.Timedelta("5min"); b = b[~b.index.duplicated(keep="last")].reindex(g.index)
    for p in (1, 3, 5): u, w = b[f"-{p}"], b[f"{p}"]; x[f"bk_sq{p}"] = (u - w) / (u + w); x[f"bk_su{p}"], x[f"bk_giu{p}"] = np.log(md(w)), np.log(md(u))
    x["bk_dsq"] = x.bk_sq1 - x.bk_sq1.rolling(12).mean(); x["bk_dprof"] = np.log((b["1"] + b["-1"]) / (b["1"] + b["-1"]).rolling(12).mean())
    acc = lambda v: ((v * g.z >= 6) & (g.vx >= 5) & ((g.q >= .55) if v > 0 else (g.q <= .45))).astype(float); fut = lambda s: s[::-1].rolling(12).max()[::-1].shift(-1)
    x["su"], x["giu"] = fut(acc(1)), fut(acc(-1)); x["r1h"], x["r4h"] = lc.shift(-12) - lc, lc.shift(-48) - lc; x["m"] = m; x["fermo"] = g.z.abs() < 2; x = x[(x.index.minute % 15 == 0) & x.fermo & x.su.notna() & x.r4h.notna() & (x.index >= B.DA) & (x.index < B.FINE)]; return x.drop(columns="fermo").replace([np.inf, -np.inf], np.nan)


def giro(a):
    X, cols, y, anno, da, nome = a; te = X[X.index.year == anno]; tr = X[(X.index >= da) & (X.index < pd.Timestamp(f"{anno}-01-01") - pd.Timedelta("1D"))]; o = []
    for mod, f in (("logistica", make_pipeline(SimpleImputer(), StandardScaler(), LR(C=.05, max_iter=500))), ("alberi", HG(max_iter=150, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=300, l2_regularization=5, random_state=1))):
        f.fit(tr[cols], tr[y]); p = f.predict_proba(te[cols])[:, 1]; T = te.assign(p=p); top = T[T.p >= T.groupby("m").p.transform(lambda q: q.quantile(.99))]; d = 1 if y == "su" else -1; c = 2 * top.m.map(B.COSTO); w = lambda k: 100 * (d * top[k] - c).mean(); wk = (d * top.r4h - c).groupby(top.index.to_period("W")).agg(["sum", "count"]).to_numpy(); r = np.random.default_rng(2); bb = wk[r.integers(0, len(wk), (2000, len(wk)))].sum(1)
        o.append(dict(verso=y, dati=nome, modello=mod, anno=anno, base=round(100 * te[y].mean(), 2), auc=round(AUC(te[y], p), 3), auc_vol=round(AUC(te[y], te.compr_1h.fillna(0)), 3), top1=round(100 * top[y].mean(), 2), volte=round(top[y].mean() / te[y].mean(), 1), altro_verso=round(100 * top["giu" if y == "su" else "su"].mean(), 2), netto1h=round(w("r1h"), 3), netto4h=round(w("r4h"), 3), p4h=round(float((bb[:, 0] / bb[:, 1] <= 0).mean()), 3)))
    return o


if __name__ == "__main__":
    pd.set_option("display.width", 230)
    with PP(4) as ex: X = pd.concat(ex.map(tab, MM)).sort_index()
    X.to_pickle(B.RAW + "/tab_c.pkl"); base = [c for c in X if c not in ("su", "giu", "r1h", "r4h", "m") and not c.startswith("bk_")]; bk = [c for c in X if c.startswith("bk_")]; print("righe", len(X), "accensioni su entro 1 h %", round(100 * X.su.mean(), 3), "giù", round(100 * X.giu.mean(), 3))
    J = [(X, base, y, a, B.DA, "senza book, dal 2021") for y in ("su", "giu") for a in range(2022, 2027)] + [(X, c, y, a, pd.Timestamp("2023-01-08"), n) for y in ("su", "giu") for a in range(2024, 2027) for c, n in ((base, "senza book, dal 2023"), (base + bk, "con book, dal 2023"), (bk, "solo book, dal 2023"))]
    O = pd.DataFrame([x for j in J for x in giro(j)]); print(O.to_string(index=False)); O.to_csv("previsione.csv", index=False); print("\nmedia\n", O.groupby(["verso", "dati", "modello"], sort=False)[["auc", "auc_vol", "volte", "top1", "altro_verso", "netto1h", "netto4h"]].mean().round(3).to_string())
