"""Parte C: Dwell su BTC accanto a W3.2 + opzioni sullo stesso capitale (60.000 $), dal 2021 al 21/12/2026. Il calo è sui valori di fine giornata; il Dwell entra a chiusura."""
import numpy as np, pandas as pd, pickle, r
w = pd.read_csv(r.Q.parent / "w32_unita/curve.csv", parse_dates=["date"]).set_index("date"); D = pickle.load(open(r.Q / "cache/V.pkl", "rb"))["BTC"]; g0 = pd.Timestamp(r.h.Mon("BTC").g0).tz_localize(None).normalize()
def giorni(t, ris):
    u = np.minimum(1, ris / t["per"]) * t["r"]; return pd.Series(u, g0 + pd.to_timedelta(t["x"] // 1440, "D")).groupby(level=0).sum().reindex(w.index, fill_value=0)
def dati(x): c = (1 + x).cumprod(); a = len(x) / 365.25; m = (1 + x).resample("ME").prod() - 1; return 6e4 * c.iloc[-1], 100 * (c.iloc[-1] ** (1 / a) - 1), 100 * (1 - c / c.cummax()).max(), 100 * m.median(), 100 * (m > 0).mean(), 100 * m.min()
W2, WO = (w[c].astype(float).pct_change().fillna(0) for c in ("w32", "w32_opzioni")); f = lambda n, x: print(f"{n:52s} {dati(x)[0]:9.0f} $ {dati(x)[1]:+6.1f}%/anno calo {dati(x)[2]:5.1f}% | mese mediano {dati(x)[3]:+.2f}% mesi in utile {dati(x)[4]:.0f}% peggiore {dati(x)[5]:+.1f}%")
f("W3.2 da sola", W2); f("W3.2 + opzioni", WO)
for n, k in (("base online", ("1,5%", "")), ("a: obiettivo 0,1% prima", ("1,5%", "a")), ("a+g: solo long", ("1,5%", "ag"))):
    for ris in (.005, .01):
        x = giorni(D[k], ris); f(f"Dwell {n}, rischio {100*ris:.1f}%", x); f(f"   W3.2 + opzioni + Dwell", WO + x); f(f"   metà W3.2+opzioni, Dwell intero", WO / 2 + x)
    c = [((1 + y).resample("ME").prod() - 1) for y in (WO, x)]; print("   correlazione mensile", round(np.corrcoef(*c)[0, 1], 2))
print("\nQuota di W3.2 + opzioni con Dwell (a, rischio 0,5%) e senza"); X = giorni(D["1,5%", "a"], .005); QU = {}
for q in (.3, .4, .5, 1.): QU[q] = (dati(WO * q), dati(WO * q + X)); f(f"{100*q:.0f}% W3.2+opzioni da sola", WO * q); f(f"{100*q:.0f}% W3.2+opzioni + Dwell", WO * q + X)
for q in (.4,): x = WO * q + X; print("anni", {y: f"{100*((1+v).prod()-1):+.1f}%" for y, v in x.groupby(x.index.year)}); print("senza i 5 giorni migliori di W3.2", round(dati(pd.Series(np.where(WO >= WO.nlargest(5).min(), 0, WO), WO.index) * q + X)[0]))
pickle.dump(dict(QU=QU, giorni=pd.DataFrame({"W": WO, "D": X})), open(r.Q / "cache/insieme.pkl", "wb"))
