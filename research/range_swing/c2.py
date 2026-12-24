import sys, numpy as np, pandas as pd, rs, run, ctypes as ct
from concurrent.futures import ThreadPoolExecutor
V = {"F1": ("1h", 3, (1, 3, 2, 1, 2)), "V4": ("4h", 3, (1, 3, 2, 0, 2)), "V5": ("1h", 3, (1, 15, 5, 0, 2)), "V12": ("12h", 0, (4, 14, 1, 0, 2)), "V1D": ("1D", 3, (3, 4, 0, 1, 2))}
PER = (("2018-01-01", "2023-01-01"), ("2023-01-01", "2026-12-24"))
def b(t): c = rs.conto(t); return f"{c['n']:3d}op {c['wr']*100:3.0f}% {c['fine']:6.0f} calo{c['dd']*100:3.0f}%"
def settimane():
    d = rs.carica(); D = rs.Dati(d)
    for k, (tf, r, c) in V.items():
        B = [D.una(tf, r, c, *p) for p in PER]; t = pd.concat(B); q = rs.conto(t); v = pd.Series(q["espos"] * t.r.values, t.index); an = {int(y): round((np.prod(1 + (np.minimum(1, .02 / g.sd) * g.r).values) - 1) * 100, 1) for y, g in t.groupby(t.ingresso.dt.year)}
        print("==", k, rs.nome(tf, r, c)); print("   base", b(B[0]), "|", b(B[1]), "| tutto", b(t), "PF", round(q["pf"], 2), "anni", an, "durata mediana h", ((t.x - t.e + 1) / 4).median(), "stop", round(t.sd.mean() * 100, 1), "obiettivo", round(t.tp.mean() * 100, 1))
        print("   costi x2", " | ".join(b(x.assign(r=x.r - .0014, mae=x.mae - .0014)) for x in B), " senza le 5 migliori", " | ".join(b(x.drop(x.r.nlargest(5).index)) for x in (z.reset_index(drop=True) for z in B)), "| rischio 3%/5%", [(round(rs.conto(t, z)["fine"]), round(rs.conto(t, z)["dd"] * 100, 1)) for z in (.03, .05)])
        if r == 3 and tf != "x":
            for g in range(1, 7):
                E = rs.Dati(d); E.wk = ((E.idx - pd.Timestamp("2017-09-25") - pd.Timedelta(days=g)).days.values // 7).astype(np.int32); print("   settimana +", g, " | ".join(b(E.una(tf, r, c, *p)) for p in PER))
def famiglia():
    d = rs.carica(); D = rs.Dati(d)
    with ThreadPoolExecutor(4) as ex: X, Y = (run.tutto(D, *p, ex) for p in PER)
    n = (X[..., 0] >= 20) & (Y[..., 0] >= 20)
    for s in range(5):
        for r in range(6):
            a = n[:, r, s]; x, y = X[:, r, s][..., 2] > 1, Y[:, r, s][..., 2] > 1; print(f"{rs.SETUP[s]:22s} {rs.RANGE[r]:16s} n={a.sum():5d} utile 18-22 {x[a].mean():.2f} utile 23-26 {y[a].mean():.2f} entrambi {(x&y)[a].mean():.2f}")
def caso_pieno(k0, k1):
    d = rs.carica()
    with ThreadPoolExecutor(2) as ex:
        for s in [None] * (k0 == 0) + list(range(k0, k1)):
            D = rs.Dati(d if s is None else run.mescola(d, 100 + s)); X, Y, T = (run.tutto(D, a, c, ex) for a, c in (*PER, ("2018-01-01", "2026-12-24"))); ok = (X[..., 2] > 1) & (Y[..., 2] > 1) & (T[..., 0] >= 60) & (T[..., 1] >= .55) & (T[..., 3] <= .15); m = np.where(ok, (np.maximum(T[..., 2], 1e-9) ** (1 / 8.98) - 1) / np.maximum(T[..., 3], .01), 0)
            print("VERO" if s is None else s, "ammesse", ok.sum(), "miglior rend/calo", round(m.max(), 2), "9 anni su 9", (ok & (T[..., 5] >= 9)).sum(), "conto max", round((T[..., 2] * ok).max() * 1e4), flush=True)
def monete():
    for s in "ETH BNB SOL XRP ADA DOGE LTC LINK BCH TRX AVAX".split():
        if not (rs.Q / f"{s}USDT_15m.csv.gz").exists(): print(s, "manca"); continue
        d = rs.carica(s + "USDT"); d = d[d.close.notna()]; d = d[d.index[0].normalize() + pd.Timedelta(days=1):]; D = rs.Dati(d, "ETHUSDT" if s == "ETH" else "BTCUSDT"); n = len(D.C)
        if s != "ETH": D.cl, D.cs = np.arange(n) * .0003 / 96, np.zeros(n)
        print(s, d.index[0].date(), {k: b(D.una(tf, r, c, max(pd.Timestamp("2018-01-01"), d.index[0]), "2026-12-24")) for k, (tf, r, c) in V.items()}, flush=True)
if __name__ == "__main__": f = sys.argv[1]; caso_pieno(int(sys.argv[2]), int(sys.argv[3])) if f == "caso" else dict(settimane=settimane, famiglia=famiglia, monete=monete)[f]()
