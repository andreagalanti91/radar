"""Aggiunta 1, punti e) altre monete, h) confronto con W3.2; tabella per timeframe (descrittiva)."""
import sys, os, json
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).parents[2]; sys.path[:0] = [str(R), str(Path(__file__).parent)]
import rs, controlli as K
def monete():
    z = []
    for s in "BNB SOL XRP ADA DOGE LTC LINK BCH TRX AVAX ETH".split():
        if not (rs.Q / f"{s}USDT_15m.csv.gz").exists(): print(s, "manca"); continue
        d = rs.carica(s + "USDT"); d = d[d.close.notna()]; g = d.index[0].normalize() + pd.Timedelta(days=1); d = d[g:]; v = d[["open", "high", "low", "close"]].values
        D = rs.Dati(d, "ETHUSDT" if s == "ETH" else "BTCUSDT"); n = len(D.C)
        if s != "ETH": D.cl, D.cs = np.arange(n) * .0003 / 96, np.zeros(n)
        r = [];
        for a, b in (("2018-01-01", "2023-01-01"), ("2023-01-01", "2026-12-24")):
            t = D.una(K.TFn, K.RG, K.CF, max(pd.Timestamp(a), d.index[0]), b); r.append(t)
        t = pd.concat(r); c = rs.conto(t); z.append((s, c["fine"] > 1e4)); print(f"  {s:5s} dal {d.index[0].date()}", K.rias(t), "|| 2018-22", K.rias(r[0]) if len(r[0]) else "-", "|| 2023-26", K.rias(r[1]) if len(r[1]) else "-")
    a = [x for x in z if x[0] != "ETH"]; print("monete nuove in utile", sum(x[1] for x in a), "su", len(a))
def giorn(t, D, rischio=.02):
    """Conto giornaliero a prezzi di chiusura (operazioni aperte comprese)."""
    g = pd.date_range("2018-01-01", D.idx[-1].normalize()); f = np.ones(len(g)); q = np.minimum(1, rischio / t.sd.values)
    for a, x in zip(q, t.itertuples()):
        i0, i1 = (D.idx[x.e].normalize() - g[0]).days, (D.idx[min(x.x, D.n - 1)].normalize() - g[0]).days; prima = 1.0; p = D.O[x.e]
        for i in range(i0, i1 + 1):
            v = 1 + a * (x.r if i == i1 else (D.C[min((i + (g[0] - D.idx[0]).days) * 96 + 95, D.n - 1)] / p - 1) * x.lato - .0007); f[i] *= v / prima; prima = v
    return pd.Series(f.cumprod(), g)
def mis(e): a = (e.index[-1] - e.index[0]).days / 365.25; return f"10.000 -> {e.iloc[-1]/e.iloc[0]*1e4:,.0f} annuo {((e.iloc[-1]/e.iloc[0])**(1/a)-1)*100:.1f}% calo {(1-e/e.cummax()).max()*100:.1f}%"
def w32():
    from radar import weekly as W; from radar.data import load_all; from radar.features import build_features
    d = rs.carica(); D = rs.Dati(d); t = pd.concat([D.una(K.TFn, K.RG, K.CF, "2018-01-01", "2023-01-01"), D.una(K.TFn, K.RG, K.CF, "2023-01-01", "2026-12-24")], ignore_index=True); fb = build_features(load_all()); fb = fb[fb.close.notna()][:"2026-12-21"]
    import inspect; print(inspect.signature(W.simulate)); E = {"range 2%": giorn(t, D), "range 5%": giorn(t, D, .05), "BTC tenuto": pd.Series(D.C[95::96], D.idx[::96])}
    for st in ("2018-01-01", "2021-01-01"):
        r = W.simulate(fb, start=st); w = r["equity"].dropna(); print("dal", st, "| W3.2 BTC", mis(w), "op", len(r["trades"]))
        for k, e in E.items(): print("    ", k, mis(e[w.index[0]:w.index[-1]]))
        m = pd.DataFrame({"w": w.resample("ME").last().pct_change(), "r": E["range 2%"].resample("ME").last().pct_change()}).dropna(); print("     correlazione mesi", round(m.corr().iloc[0, 1], 2)); mm = (w.pct_change().fillna(0) + E["range 2%"].reindex(w.index).pct_change().fillna(0)) / 2; print("     meta e meta ribilanciato", mis((1 + mm).cumprod()))
    E["range 2%"].to_csv(Path(__file__).parent / "curva_2.csv")
if __name__ == "__main__": (monete if sys.argv[1] == "monete" else w32)()
