"""Controllo: i due preavvisi valgono ancora a pari volatilità dell'ultima ora e delle 24 ore? E insieme? Quanto tempo prima arrivano?"""
import numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP
DA = pd.Timestamp("2023-01-15"); SOGL = {"BTC": 12, "ETH": 10, "SOL": 10, "ZEC": 10}


def uno(m):
    P = C.dati(m); lc, sg, i = P["lc"], P["sg"], P["i"]; b = B._file("book", m); b = b[~b.index.duplicated()]; b.index = b.index.floor("5min") + pd.Timedelta("5min"); t = (b["1"] + b["-1"])[~b.index.duplicated(keep="last")]; t = (t / t.rolling(2016, min_periods=1000).median().shift(1)).reindex(i, method="ffill", limit=5).to_numpy(); a = pd.Series(np.abs(np.r_[0, np.diff(lc)])); v24, v1 = a.rolling(1440).mean().to_numpy() / sg, a.rolling(60).mean().to_numpy() / sg; k = np.arange(i.get_indexer([DA])[0], P["f"]); v15, z15, _ = P["X"][15]; fermo = (v15 >= SOGL[m]) & (np.abs(z15) < 1); vuoto = t <= .5; q1, q2 = np.nanquantile(v1[k], [.2, .4, .6, .8, .9, .95, .98, .99, .995]), np.nanquantile(v24[k], [.33, .67, .9]); cel = np.digitize(v1, q1) * 10 + np.digitize(v24, q2); g = np.random.default_rng(3); out = []
    def bal(j): x = np.abs(lc[j + 1:j + 241] - lc[j]) >= 1.5 * sg[j]; return (int(np.argmax(x)) + 1) if x.any() else 0
    vicino = lambda x, n: pd.Series(x).rolling(n, min_periods=1).max().to_numpy() > 0
    for n, ok in {"book svuotato": vuoto, "book svuotato, ultima ora calma (z15 < 1)": vuoto & (np.abs(z15) < 1), "volume insolito fermo": fermo, "tutti e due entro 30 min": (fermo & vicino(vuoto, 30)) | (vuoto & vicino(fermo, 30))}.items():
        e = C.primi(k[ok[k]]); lib = k[~(fermo | vuoto)[k]][::3]
        for per, x, y in (("sviluppo", 0, P["t"]), ("prova", P["t"], 10 ** 9)):
            u = e[(e >= x) & (e < y)]; z = lib[(lib >= x) & (lib < y)]; cz = cel[z]; ab, senza = [], 0
            for j in u:
                w = np.flatnonzero(cz == cel[j])
                if len(w) >= 20: ab.append(g.choice(z[w], 15))
                else: senza += 1
            r = [bal(j) for j in u]; p = [bal(j) > 0 for j in np.concatenate(ab)] if ab else [np.nan]; out.append(dict(m=m, tipo=n, per=per, n=len(u), si=sum(x > 0 for x in r), pari=np.mean(p) * len(u), minuti=[x for x in r if x], senza=senza))
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    with PP(4) as ex: T = pd.DataFrame([x for r in ex.map(uno, C.MM) for x in r])
    q = T.groupby(["tipo", "per"], sort=False).agg(n=("n", "sum"), si=("si", "sum"), pari=("pari", "sum"), senza=("senza", "sum"), minuti=("minuti", "sum")); q["balzo %"], q["pari vol. 1h %"] = 100 * q.si / q.n, 100 * q.pari / q.n; q["volte"] = q.si / q.pari; q["minuti di anticipo (mediana)"] = [np.median(x) for x in q.minuti]; q["mese per moneta"] = q.n / 4 / [17.5 if p == "sviluppo" else 29.7 for _, p in q.index]; print(q.drop(columns=["minuti", "si", "pari"]).round(1).to_string()); s = T[T.per == "prova"].assign(v=lambda x: x.si / x.pari, b=lambda x: 100 * x.si / x.n); print("\nprova, per moneta\n", s.pivot(index="tipo", columns="m", values=["v", "b", "n"]).round(1).to_string())
