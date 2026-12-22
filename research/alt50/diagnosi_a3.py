"""Descrittivo DOPO l'esito: trend della singola moneta. Giorno della settimana, finestra, numero di monete, anni, verso, soglia, BTC. Nessun criterio cambia."""
import sys, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import a50 as A  # noqa: E402
import pr_run as P, pr_stat as T  # noqa: E402
from wu import E, K  # noqa: E402
G = [(g, 28) for g in range(7)] + [(6, n) for n in (14, 21, 42, 56, 84)]


def una(s):
    f = FR[s]; off = CAL.get_loc(f.index[0]); at = A.atr_sett(f).to_numpy(); r = []
    for g, n in G:
        d = f.index.dayofweek.to_numpy() == g; x = (f["close"] / f["close"].shift(n) - 1).to_numpy(); u, v = d & (x > 0), d & (x < 0); r += [((g, n), s, a + off, z + off, w, q) for a, z, w, q in A.operazioni(f, (u, v, v, u, 0), at)]
    return r


pn, _S, _b = P.carica_ls(); M = E.matrici(pn); CAL = pn["open"].index; ser = list(M["serie"]); k_ = {s: j for j, s in enumerate(ser)}; pf = E.L.pf14z(pn); i0 = CAL.get_loc(pd.Timestamp("2021-01-01"))
with np.errstate(invalid="ignore"): amm = (M["eta"] >= 120) & (M["vol"] > 0) & (M["fok"] >= 6) & np.isfinite(M["liq"])
rk = np.full(amm.shape, 9999)
for i in range(i0 - 1, len(CAL)): ok = np.flatnonzero(amm[i]); o = ok[np.argsort(-M["liq"][i, ok], kind="stable")]; rk[i, o] = np.arange(len(o))
FR = {}
for s in ser:
    if rk[:, k_[s]].min() < 50:
        f = pd.DataFrame({k: pn[k][s] for k in ("open", "high", "low", "close")} | {"funding": pn["f"][s], "pf14z": pf[s]}); f = f[f["close"].first_valid_index():f["close"].last_valid_index()]
        if len(f) >= 160: f[["open", "high", "low", "close"]] = f[["open", "high", "low", "close"]].ffill(); FR[s] = f
with Pool(4) as p: R = [y for x in p.map(una, list(FR), chunksize=8) for y in x]
D = {}
for c, s, a, z, v, q in R:
    if a >= i0: l = M["liq"][a - 1, k_[s]]; D.setdefault(c, []).append(dict(s=s, a=a, z=z, v=v, p=q, extra=0.002 if not l >= 100e6 else 0.0, costo=.003, rk=rk[a - 1, k_[s]]))
dC = pn["close"].pct_change(fill_method=None) - pn["f"].fillna(0); al = dC.where(pd.DataFrame(np.r_[rk[:1] < 0, rk[:-1] < 50], CAL, ser)).mean(axis=1)
b = pd.read_csv(HERE.parent / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); b = b[b["serie"] == "BTCUSDT"].set_index("data").reindex(CAL); bt = b["close"].pct_change() - b["f"].fillna(0); st = lambda x: np.expm1(np.log1p(x.fillna(0)).resample("W-SUN").sum())  # noqa: E731
F = pd.concat([st(bt), st(al)], axis=1); out = []


def r(nome, L, posti):
    e = pd.Series(A.portafoglio(L, len(CAL), posti), CAL)["2021":]; y = T.alfa(st(e.pct_change()), F, 8.0); m = K.num(e); u = np.array([A.esito(t) for t in L]); w = e.groupby(e.index.year).last(); an = (100 * (w / w.shift(1).fillna(1) - 1)).round().astype(int).tolist()
    x = f"{nome:<34} {m['finale']:>7} $ calo {m['dd']:>6}% Sharpe {m['sharpe']:>5} alfa {y['alfa']:+6.1f} ± {y['es']:.1f} (p {y['p']:.3f}) op/anno {len(L) / 5.9:.0f} vinte {100 * (u > 0).mean():.0f}% anni {an}"; print(x); out.append(x)


t50 = lambda c, n=50: [t for t in D[c] if t["rk"] < n]  # noqa: E731
for g in range(7): r("giorno " + "LMMGVSD"[g] + f" ({g})", t50((g, 28)), 50)
for n in (14, 21, 42, 56, 84): r(f"finestra {n} giorni", t50((6, n)), 50)
B = t50((6, 28))
for n in (10, 20, 30): r(f"solo prime {n} per volume", t50((6, 28), n), n)
r("solo long", [t for t in B if t["v"] > 0], 50); r("solo short", [t for t in B if t["v"] < 0], 50)
(HERE / "diagnosi_a3.txt").write_text("\n".join(out) + "\n")
