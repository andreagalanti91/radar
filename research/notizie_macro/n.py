"""Shock di notizie su W3.2 e tocchi Dwell forti (PREREG.md)."""
import json, pickle; from pathlib import Path; import numpy as np, pandas as pd; Q = Path(__file__).resolve().parent; R = Q.parent
def serie():
    g = pd.date_range("2016-10-01", "2026-12-29"); f = lambda n, c: pd.to_numeric(pd.read_csv(Q / f"cache/{n}", parse_dates=[0], index_col=0)[c], errors="coerce"); G = f("gpr.csv", "GPRD"); V, W, E = (f(x, x).dropna() for x in ("VIXCLS", "DCOILWTICO", "USEPUINDXD")); alto = lambda s: s > s.shift(1).rolling(90, min_periods=60).mean() + 3 * s.shift(1).rolling(90, min_periods=60).std()
    s = {"geo": alto(G), "VIX": V.pct_change() >= .2, "petrolio": (W.diff() / W.shift(1).abs()).abs() >= .07, "politica": alto(E)}; return {k: v.reindex(g, fill_value=False).astype(bool) for k, v in s.items()}, G.reindex(g), g
def dopo(s, n):
    """Vero nei giorni 1..n dopo uno shock."""
    c = np.r_[0, np.cumsum(s.values.astype(int))]; i = np.arange(len(s)); return pd.Series(c[i] - c[np.maximum(i - n, 0)] > 0, s.index)
def mis(r): c = np.r_[1, np.cumprod(1 + r)]; dd = (1 - c / np.maximum.accumulate(c)).max(); an = len(r) / 365.25; ra = c[-1] ** (1 / an) - 1; return dict(conto=float(6e4 * c[-1]), annuo=float(ra), calo=float(dd), mar=float(ra / dd) if dd > 0 else 0.)
def tsett(v, w): _, i = np.unique(w, return_inverse=True); m = v.mean(); return m / max(np.sqrt((np.bincount(i, v - m) ** 2).sum()) / len(v), 1e-12)
if __name__ == "__main__":
    from math import erfc; pv = lambda t: float(.5 * erfc(t / 2 ** .5)); S, G, gg = serie(); o = {}; print({k: int(v["2018":].sum()) for k, v in S.items()})
    e = pd.read_csv(R / "w32_ufficiale/equity_dal2018.csv", parse_dates=["date"]).set_index("date").w32_dal2018; r = e.pct_change().fillna(0); T = pd.read_csv(R / "w32_ufficiale/tab_operazioni_2018.csv"); st = pd.Series(0, e.index)
    for x in T.itertuples(): st[x.entrata:(e.index[-1] if x.uscita == "aperta" else x.uscita)] = 1 if x.verso == "long" else -1
    def applica(m, az): q = np.where(m & ((st.values > 0) | (az == "ferma")), .5 if az == "meta" else 0., 1.); c = np.abs(np.diff(np.r_[1, q])) * .001 * (st.values != 0); return r.values * q - c
    A, B = np.asarray(e.index.year <= 2022), np.asarray(e.index.year >= 2023); base = {n: mis(r.values[k]) for n, k in (("2018-22", A), ("2023-26", B), ("tutto", A | B))}; o["base"] = base; print("W3.2", {k: {a: round(b, 3) for a, b in v.items()} for k, v in base.items()}); ps = []; o["w32"] = {}; rng = np.random.default_rng(0)
    for k, s in S.items():
        V = {(az, n): applica(dopo(s, n).reindex(e.index).values, az) for az in ("meta", "niente long", "ferma") for n in (3, 7, 14)}; b = max(V, key=lambda v: mis(V[v][A])["mar"]); x = {n: mis(V[b][j]) for n, j in (("2018-22", A), ("2023-26", B), ("tutto", A | B))}; m = dopo(s, b[1]).reindex(e.index).values; z = np.array([mis(applica(np.roll(m, int(q)), b[0])[B])["mar"] for q in rng.integers(30, len(m) - 30, 1000)]); p = float((1 + (z >= x["2023-26"]["mar"]).sum()) / 1001); o["w32"][k] = dict(regola=[b[0], b[1]], giorni=float(m.mean()), **x, p=p, tutte={f"{a} {n}": {j: mis(v[q]) for j, q in (("2018-22", A), ("2023-26", B), ("tutto", A | B))} for (a, n), v in V.items()}); ps.append((p, k))
    mx = 0
    for i, (p, k) in enumerate(sorted(ps)): mx = max(mx, min(1, p * (4 - i))); w = o["w32"][k]; w["holm"] = mx; w["passa"] = bool(mx <= .05 and w["2023-26"]["mar"] > base["2023-26"]["mar"] and all(w[j]["conto"] >= base[j]["conto"] for j in ("2018-22", "2023-26")))
    for k, w in o["w32"].items(): print(k, w["regola"], f"giorni {100*w['giorni']:.0f}%", *(f"| {j} {w[j]['conto']:.0f} $ calo {100*w[j]['calo']:.1f}% r/c {w[j]['mar']:.2f}" for j in ("2018-22", "2023-26", "tutto")), "p", round(w["p"], 3), "Holm", round(w["holm"], 3), w["passa"], "| varianti che battono l'originale su tutto:", sum(v["tutto"]["mar"] > base["tutto"]["mar"] for v in w["tutte"].values()), "/9")
    C = pickle.load(open(R / "dwell_predittore2/cache/C.pkl", "rb")); o["dwell"] = {}; ps = []
    for k, s in S.items():
        m = dopo(s, 3); f = lambda ms, fi: [np.concatenate(v) for v in zip(*[(t["Rp"][q], t["w"][q], m.reindex(pd.to_datetime(t["A"][q] // 1440, unit="D")).values.astype(bool), t["d"][q], t["y"][q]) for t in (C[a] for a in ms) for q in [(t["grado"] == 2) & fi(t)]])]
        def conf(ms, fi):
            v, w, h, d, y = f(ms, fi); 
            if h.sum() < 5: return dict(dopo=int(h.sum()), altri=int((~h).sum()), t=0., diff=0.)
            u = np.where(h, (v - v[h].mean()) / h.sum(), -(v - v[~h].mean()) / (~h).sum()); _, i = np.unique(w, return_inverse=True); g = lambda j: float(v[j].mean()) if j.any() else None; return dict(dopo=int(h.sum()), altri=int((~h).sum()), R_dopo=g(h), R_altri=g(~h), diff=float(v[h].mean() - v[~h].mean()), t=float((v[h].mean() - v[~h].mean()) / np.sqrt((np.bincount(i, u) ** 2).sum())), long_dopo=g(h & (d > 0)), short_dopo=g(h & (d < 0)))
        x = dict(dodici=conf(list(C), lambda t: t["y"] > 0), BTC=conf(["BTC"], lambda t: t["y"] > 0), d1=conf(list(C), lambda t: t["y"] <= 2022), d2=conf(list(C), lambda t: t["y"] >= 2023)); o["dwell"][k] = x; ps.append((pv(-x["dodici"]["t"]), k))
    mx = 0
    for i, (p, k) in enumerate(sorted(ps)): mx = max(mx, min(1, p * (4 - i))); x = o["dwell"][k]; x["holm"] = mx; x["passa"] = bool(mx <= .05 and all(x[j]["diff"] < 0 for j in ("BTC", "d1", "d2"))); print("Dwell forti", k, {j: ({a: round(b, 3) if isinstance(b, float) else b for a, b in v.items()} if isinstance(v, dict) else v) for j, v in x.items()})
    P = np.load(R / "dwell_strategia2/cache/BTCUSDT_1m.npz"); c = pd.Series(P["x"][:, 3]).ffill().values[1439::1440]; c = pd.Series(c, pd.date_range("2017-10-01", periods=len(c))); ev = [d for d in S["geo"]["2018":].index[S["geo"]["2018":]]]; un = []
    for d in ev:
        if not un or (d - un[-1]).days >= 7: un.append(d)
    lr = np.log(c).diff(); o["eventi"] = {}; un = [d for d in un if d + pd.Timedelta(days=30) <= c.index[-1]]
    for h in (1, 3, 7, 14, 30):
        f = c.shift(-h) / c - 1; v = f.reindex([d for d in un]).values; z = f["2018":].dropna().values; cas = np.array([z[(np.array([(d - pd.Timestamp("2018-01-01")).days for d in un]) + q) % len(z)].mean() for q in rng.integers(1, len(z), 2000)]); o["eventi"][h] = dict(n=len(v), media=float(v.mean()), mediana=float(np.median(v)), su=float((v > 0).mean()), sempre=float(z.mean()), p_sotto=float((cas <= v.mean()).mean())); print("BTC dopo shock geo", h, "giorni", {a: round(b, 4) for a, b in o["eventi"][h].items()})
    pr, po = np.mean([lr[d - pd.Timedelta(days=7):d - pd.Timedelta(days=1)].std() for d in un]), np.mean([lr[d + pd.Timedelta(days=1):d + pd.Timedelta(days=7)].std() for d in un]); o["vol"] = [float(pr), float(po)]; print("volatilità giornaliera 7 giorni prima/dopo", round(pr, 4), round(po, 4)); top = sorted(un, key=lambda d: -G[d])[:14]; o["maggiori"] = [[str(d.date()), float(G[d]), float(c[d + pd.Timedelta(days=1)] / c[d] - 1), float(c[d + pd.Timedelta(days=7)] / c[d] - 1), float(c[d + pd.Timedelta(days=30)] / c[d] - 1), int(st.get(d, 0))] for d in top]; [print("  ", x[0], round(x[1]), *(f"{100*y:+.1f}%" for y in x[2:5]), {1: "W3.2 long", -1: "W3.2 short", 0: "W3.2 ferma"}[x[5]]) for x in o["maggiori"]]
    print("indice geo ultimi giorni", G.dropna().tail(4).round(0).to_dict()); json.dump(o, open(Q / "esiti.json", "w"), indent=1)
