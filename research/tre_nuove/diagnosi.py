"""tre_nuove · controlli DOPO i risultati (descrittivi, non cambiano il giudizio): C2 e A4. → diagnosi.txt"""
import numpy as np, pandas as pd, sys
from multiprocessing import Pool
import run as R, tn as N
from run import DA, A1, QUI, EQ, RR, W32, f, p, FF


def dati():
    a = pd.read_csv(QUI.parent / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); a = a[~a.serie.str.contains("#|SETTLED|BTCUSDT|USDCUSDT")]; cal = pd.date_range(a.data.min(), A1)
    M = {k: a.pivot(index="data", columns="serie", values=v).reindex(cal) for k, v in (("open", "open"), ("high", "high"), ("close", "close"), ("f", "f"), ("vm", "quote_volume"))}; M["vm"] = M["vm"].rolling(30, min_periods=20).mean().shift(1)
    b = FF["BTC"][["open", "close", "funding"]].reindex(cal); b["funding"] = b.funding.fillna(0); return M, b


def stesse(s):
    """Stesse monete, giorno diverso: evento spostato a caso di 45–180 giorni, lontano da altri sblocchi grandi della moneta."""
    rg = np.random.default_rng(s); r = []
    for m, g in EV.groupby("serie"):
        dd = pd.to_datetime(g.data).to_numpy()
        for d, q in zip(dd, g.q):
            for _ in range(20):
                x = d + np.timedelta64(int(rg.integers(45, 181) * rg.choice([-1, 1])), "D")
                if np.abs((dd - x) / np.timedelta64(1, "D")).min() >= 31: r.append((m, x, q)); break
    x, es = N.short_sblocchi(pd.DataFrame(r, columns=["serie", "data", "q"]), M, B, DA, A1, coperta=True); return x.iloc[-1], np.mean([e["rend"] for e in es]), len(es)


if __name__ == "__main__":
    M, B = dati(); EV = N.eventi(pd.read_csv(QUI / "dati/sblocchi.csv.gz"), pd.read_csv(QUI / "dati/mappa.csv")); K = dict(prima=30, dopo=0, coperta=True)
    e, es = N.short_sblocchi(EV, M, B, DA, A1, **K); t = pd.DataFrame(es); p("C2", f(N.num(e)), len(t), "op.")
    p("per anno", {k: (len(g), round(100 * g.peso.sum(), 1)) for k, g in t.groupby(t.entra.dt.year)}); g = t.groupby("serie").peso.sum().sort_values(); p("monete", len(g), "| migliori", (100 * g.tail(6)).round(1).to_dict(), "| peggiori", (100 * g.head(6)).round(1).to_dict())
    p("motivi", t.groupby("motivo").rend.agg(["size", "mean"]).round(3).to_dict()); p("senza le 5 monete migliori", f(N.num(N.short_sblocchi(EV[~EV.serie.isin(g.tail(5).index)], M, B, DA, A1, **K)[0])))
    for n, kw, ev in (("costo doppio", dict(K, costo=.003), EV), ("entra 1 giorno dopo", dict(K, prima=29), EV), ("entra 3 giorni dopo", dict(K, prima=27), EV), ("stop 20%", dict(K, stop=.2), EV), ("stop 50%", dict(K, stop=.5), EV), ("volume ≥30 M$", dict(K, vol=30e6), EV), ("8 posti", dict(K, posti=8), EV), ("primo sblocco della moneta", K, EV.sort_values("data").drop_duplicates("serie"))):
        z, y = N.short_sblocchi(ev, M, B, DA, A1, **kw); p(f"  {n:<28}", f(N.num(z)), len(y), "op. | con W3.2", f(N.num(N.insieme(W32, z, "sopra"))))
    M0 = dict(M, f=M["f"] * 0); p("  senza funding               ", f(N.num(N.short_sblocchi(EV, M0, B, DA, A1, **K)[0])))
    with Pool(4) as po: c = np.array(po.map(stesse, range(300), chunksize=10))
    p(f"stesse monete, date lontane dagli sblocchi: mediana {1e4 * np.median(c[:, 0]):.0f} $, media per op. {100 * c[:, 1].mean():.2f}% contro {100 * t.rend.mean():.2f}%; p {(1 + (c[:, 0] >= e.iloc[-1]).sum()) / 301:.3f}; op. {c[:, 2].mean():.0f}")
    # riscontro indipendente: rendimento di ogni operazione rifatto dai prezzi grezzi
    err = []
    for x in t[t.motivo == "data"].itertuples(): a, b = M["open"][x.serie][x.entra], M["open"][x.serie][x.esce]; q, w = B.open[x.entra], B.open[x.esce]; fu = (M["f"][x.serie] * M["close"][x.serie] / a)[x.entra:x.esce - N.G].sum() - (B.funding * B.close / q)[x.entra:x.esce - N.G].sum(); err.append(abs(-(b / a - 1) + w / q - 1 + fu - .0015 * (1 + b / a) - .0007 * (1 + w / q) - x.rend))
    p("riscontro operazione per operazione: scarto massimo", f"{max(err):.1e}"); m = (e / e.cummax() - 1); p("calo peggiore il", m.idxmin().date()); p("correlazione settimanale con W3.2", round(e.pct_change().resample("W").sum().corr(W32.pct_change().resample("W").sum()), 2))
    for d in ("2021-01-01", "2023-01-01", "2024-01-01", "2025-01-01"): w = W32[d:]; p(f"  dal {d[:4]}: W3.2", f(N.num(w)), "| con metà C2", f(N.num(N.insieme(w, e[d:], "sopra"))))
    p("anno per anno: W3.2, C2, insieme", {y: tuple(round(100 * ((1 + s.pct_change().fillna(0))[str(y)].prod() - 1), 1) for s in (W32, e, N.insieme(W32, e, "sopra"))) for y in range(2021, 2027)})
    # A4
    g = pd.read_csv(QUI / "dati/gld.csv", index_col=0, parse_dates=True).iloc[:, 0]; P = g.reindex(pd.date_range(g.index[0], A1), method="ffill"); mer = P[P.index.dayofweek == 2]; r = P.pct_change().fillna(0)
    def filt(n): s = (mer > mer.shift(n)).astype(float); s.index += N.G; return s.reindex(P.index).ffill().shift(1).fillna(0)
    p("oro da solo: sempre / solo sopra 12 settimane"); s = filt(12); c = s.diff().abs().fillna(0) * .001
    for a, b in (("2005", "2011"), ("2012", "2018"), ("2019", "2022"), ("2023", "2026")): p(f"  {a}–{b}", f(N.num((1 + r[a:b]).cumprod())), "|", f(N.num((1 + s * r - c)[a:b].cumprod())))
    ix = W32.index; fer = {}
    for a, x in RR.items():
        z = pd.Series(1.0, ix)
        for q in x["trades"] + ([x["open"]] if x["open"] else []): z[pd.Timestamp(q["entry"]):pd.Timestamp(q.get("exit") or ix[-1])] = max(0.0, 1 - q["expo"])
        fer[a] = z
    def a4(costo, annuo=0.0, ora=0):
        out = 0
        for a in EQ: q = (s.reindex(ix) * fer[a]).shift(ora).fillna(0); out = out + (1 + EQ[a].pct_change().fillna(0) + q * (r.reindex(ix) - annuo / 365) - (q - q.shift(1).fillna(0)).abs() * costo).cumprod() / 2
        return out
    for n, k in (("base", (.0005,)), ("oro tokenizzato 0,15% per lato", (.0015,)), ("perpetuo: 0,07% e funding 8% annuo", (.0007, .08)), ("perpetuo, funding 15%", (.0007, .15)), ("vende/compra 1 giorno dopo", (.0015, 0, 1))): p(f"  A4 {n:<36}", f(N.num(a4(*k))))
    e4 = a4(.0015); p("  A4 anno per anno (W3.2, con oro)", {y: tuple(round(100 * ((1 + z.pct_change().fillna(0))[str(y)].prod() - 1), 1) for z in (W32, e4)) for y in range(2021, 2027)})
    z = pd.read_csv(QUI / "dati/sblocchi.csv.gz"); z = N.eventi(z, pd.read_csv(QUI / "dati/mappa.csv")); z = z[(z.data >= "2026-12-22") & (z.data <= "2027-03-31")]; z["vm"] = z.serie.map(M["vm"].iloc[-1]) / 1e6; p("prossimi sblocchi ≥5% (volume al 30/11, M$)\n" + z[z.vm >= 10].sort_values("data").round(3).to_string(index=False))
    (QUI / "diagnosi.txt").write_text("\n".join(R.out) + "\n")
