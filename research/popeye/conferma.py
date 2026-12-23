"""Addendum 1: P5 a 4 ore su dieci monete mai usate, e descrittivi su BTC ed ETH."""
import json, sys, warnings
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); import dati as D, pop as P, run as R  # noqa: E401,E402
MON = ("SOL", "XRP", "BNB", "ADA", "DOGE", "LINK", "LTC", "AVAX", "TRX", "DOT")
def scarica(s):  # noqa: E302
    f = R.H / f"cache/{s}.pkl"
    if f.exists(): return
    with ThreadPoolExecutor(6) as X: r = [z for p in X.map(D.pagina, [(s, a) for a in range(int(pd.Timestamp("2020-09-01", tz="UTC").timestamp() * 1000), D.FINE, 1000 * 3600000)]) for z in p]
    pd.DataFrame([[pd.Timestamp(z[0], unit="ms")] + [float(q) for q in z[1:6]] for z in r], columns=["t", "open", "high", "low", "close", "vol"]).drop_duplicates("t").set_index("t").to_pickle(f)
def una(a):  # noqa: E302
    scarica(a); d, t = R.dati(a, 4); T = R.opera(d, P.segnali(d, P.zone(d), "P5", trend=t), 4); T = T[T.entra >= "2021"]; return a, T, R.caso(d, T, 4, 1000, 11)
if __name__ == "__main__":
    out = []; dici = lambda *x: (print(*x), out.append(" ".join(map(str, x))))  # noqa: E731
    with ProcessPoolExecutor(4) as E: ris = list(E.map(una, MON))
    for a, T, c in ris: dici(f"{a:5s} {len(T):3d} op · R medio {T.R.mean():+.2f} · vinte {100 * (T.R > 0).mean():.0f}% · a caso {c.mean() / len(T):+.2f}")
    A = pd.concat([T for _, T, _ in ris]); cs = sum(c for *_, c in ris) / len(A); p = (1 + (cs >= A.R.mean()).sum()) / 1001; pos = sum(T.R.mean() > 0 for _, T, _ in ris)
    dici(f"INSIEME {len(A)} op · R medio {A.R.mean():+.3f} (lordo {(A.R + .002 / A.sl).mean():+.3f}) · a caso {cs.mean():+.3f} · p {p:.3f} · monete positive {pos}/10 → {'CONFERMATA' if A.R.mean() > 0 and p <= .05 and pos >= 7 else 'NON CONFERMATA'} · 21–23 {A[A.entra < '2024'].R.mean():+.2f} · 24–26 {A[A.entra >= '2024'].R.mean():+.2f}")
    dici("\nDescrittivi P5 4h su BTC ed ETH"); X = []; X1 = []
    for a in ("BTC", "ETH"):
        d, t = R.dati(a, 4); S = P.segnali(d, P.zone(d), "P5", trend=t); X.append(R.opera(d, S, 4).assign(a=a)); X1.append(R.opera(d, [(i + 1, l, s, t1, t2, None) for i, l, s, t1, t2, _ in S if i + 2 < len(d) and l * (d.open.iloc[i + 1] - s) > 0 and l * (t1 - d.open.iloc[i + 1]) > 0], 4))
    X = pd.concat(X).sort_values("entra"); X1 = pd.concat(X1); Y = X[X.entra >= "2021"]; X.to_csv(R.H / "p5_4h.csv", index=False, float_format="%.5f"); dici("per anno (operazioni, R totali):", {int(y): (len(g), round(g.R.sum(), 1)) for y, g in X.groupby(X.entra.dt.year)})
    dici(f"prime 3 su R totali {Y.R.nlargest(3).sum() / Y.R.sum():.0%} · senza le 3 migliori {Y.sort_values('R').R[:-3].mean():+.2f} · una candela dopo {X1[X1.entra >= '2021'].R.mean():+.2f} · costi doppi {(Y.R - .002 / Y.sl).mean():+.2f} · long {Y[Y.lato > 0].R.mean():+.2f} ({(Y.lato > 0).sum()}) · short {Y[Y.lato < 0].R.mean():+.2f} ({(Y.lato < 0).sum()}) · durata mediana {(Y.esce - Y.entra).median()}")
    for q in (.01, .02): dici(f"conto a rischio {q:.0%}: {R.conto(X, q)[0]:+.1f}%/anno, calo {R.conto(X, q)[1]:.1f}%")
    c = pd.read_csv(R.H.parent / "versione_unica/curve.csv", index_col=0, parse_dates=True)["R2 W3.2 + opzioni BTC"]; g = (np.minimum(.01 / Y.sl, .5) * Y.pl).groupby(Y.esce.dt.normalize()).sum().reindex(c.index).fillna(0); r = c.pct_change().fillna(0); me = lambda x: (1 + x).resample("ME").prod() - 1  # noqa: E731
    for n, x in (("W3.2 + opzioni BTC", r), ("con P5 accanto (rischio 1%)", r + g)): e = (1 + x).cumprod(); dici(f"{n}: {100 * (e.iloc[-1] ** (365.25 / len(e)) - 1):.1f}%/anno, calo {100 * (e / e.cummax() - 1).min():.1f}%")
    dici(f"correlazione mensile {me(r).corr(me(g)):+.2f}"); (R.H / "conferma.txt").write_text("\n".join(out) + "\n")
