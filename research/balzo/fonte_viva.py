"""Soglie finali sulla fonte che si usa dal vivo (minuti perp OKX, un anno): si guarda solo la frequenza dei primi 6 mesi; gli ultimi 6 misurano. PREREG-2.md, aggiunta delle 22:36."""
import json, ciclo6 as C6, numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP
META, DA, FV = pd.Timestamp("2026-07-01"), pd.Timestamp("2026-01-10"), (8, 10, 12, 15, 20, 30, 40)


def dati(m):
    k = pd.read_pickle(f"{B.RAW}/okx_{m}.pkl"); i = pd.date_range(k.index[0], k.index[-1], freq="1min"); c, u = k.c.reindex(i).ffill(), k.usd.reindex(i).fillna(0); buchi = int(len(i) - len(k)); D = B.carica(m); s = pd.Series(np.log(D["c"]), D["i"] + B.MIN); g = s[s.index.hour * 60 + s.index.minute == 0].diff().rolling(30, min_periods=20).std(); i = i + B.MIN; g = g.reindex(i, method="ffill").to_numpy(); lc = np.log(c.to_numpy(float)); X = {}; u.index = i
    for w in (5, 15):
        v = u.rolling(w).sum(); med = v[::w].rolling(10080 // w, min_periods=7000 // w).median().reindex(i, method="ffill").shift(w); r = np.r_[np.full(w, np.nan), lc[w:] - lc[:-w]]; X[w] = (np.nan_to_num((v / med).to_numpy()), np.nan_to_num(r / (g * (w / 1440) ** .5)), np.zeros(len(i)))
    j = pd.DatetimeIndex(D["i"] + B.MIN).get_indexer(i); h, l = np.where(j >= 0, np.log(D["h"])[j], lc), np.where(j >= 0, np.log(D["l"])[j], lc); return dict(m=m, i=i, lc=lc, h=h, l=l, sg=g, X=X, a=i.get_indexer([DA])[0], t=i.get_indexer([META])[0], f=len(i) - 300), buchi


def fermi(P, v, a, b): z = P["X"][15]; return C.primi(np.flatnonzero((z[0][a:b] >= v) & (np.abs(z[1][a:b]) < 1)) + a)


def uno(m):
    P, bu = dati(m); V = pd.read_csv("ciclo6.csv"); V = V[(V.m == m) & (V.w == 5) & (V.p == .5) & (V.sig == 30)].set_index(["d", "liv"]).y; S, T = {}, []; a, t, f = P["a"], P["t"], P["f"]; M1, M2 = (t - a) / 43776, (f - t) / 43776
    for d, v in ((1, "su"), (-1, "giù")):
        S[v] = {}; s = C6.punti(P, 5, .5, 30, d); bz = C.balzi(P, d, t, f)
        for liv, tetto in (("giallo", 8), ("rosso", 2)):
            y0 = y = float(V[d, liv]); nn = lambda y, x, z: len(C.primi(np.flatnonzero(s[x:z] >= y)))
            while nn(y, a, t) / M1 > tetto: y *= 1.03
            y = round(y, 1); S[v][liv] = y; c, r, K = C6.misura(P, s, y, d, t, f); E = C.primi(K); e = C.esito(P, E, d); T.append(dict(m=m, verso=v, liv=liv, S_storico=y0, S=y, mese1=nn(y, a, t) / M1, mese2=len(E) / M2, balzi=len(bz), copertura=c, resta=r, prosegue=100 * (e > 0).mean(), torna=100 * (e < 0).mean(), n=len(E)))
    S["fermo"] = next((v for v in FV if len(fermi(P, v, a, t)) / M1 <= 8), FV[-1]); mv = lambda J: 100 * np.mean([np.max(np.abs(P["lc"][j + 1:j + 241] - P["lc"][j])) >= 1.5 * P["sg"][j] for j in J]); E = fermi(P, S["fermo"], t, f); q = np.random.default_rng(1).integers(t, f, 4000); T2 = dict(m=m, V=S["fermo"], mese1=len(fermi(P, S["fermo"], a, t)) / M1, mese2=len(E) / M2, balzo_dopo=mv(E), di_solito=mv(q), buchi=bu); return S, T, T2


def fermo_storico(a):
    """La stessa soglia sullo storico lungo Binance: balzo entro 4 ore contro minuti di pari volatilità, sviluppo e prova."""
    m, v = a; P = C.dati(m); lc, sg = P["lc"], P["sg"]; k = np.arange(P["a"], P["f"]); vr = pd.Series(np.abs(np.r_[0, np.diff(lc)])).rolling(1440).mean().to_numpy() / sg; dec = np.digitize(vr[k], np.nanquantile(vr[k], np.linspace(.1, .9, 9))); z = P["X"][15]; r = np.random.default_rng(2); lib = (z[0][k] < v) & (np.abs(z[1][k]) < 1); o = []; mv = lambda J: [np.max(np.abs(lc[j + 1:j + 241] - lc[j])) >= 1.5 * sg[j] for j in J]
    for per, x, y in (("sviluppo", P["a"], P["t"]), ("prova", P["t"], P["f"])): E = fermi(P, v, x, y); dE = dec[E - P["a"]]; q = np.concatenate([r.choice(k[lib & (dec == u) & (k >= x) & (k < y)], 30 * int((dE == u).sum())) for u in range(10) if (dE == u).any()]); o.append(dict(m=m, V=v, periodo=per, n=len(E), balzo=100 * np.mean(mv(E)), pari_volatilita=100 * np.mean(mv(q))))
    return o


if __name__ == "__main__":
    import os
    MM = [m for m in C.MM if os.path.exists(f"{B.RAW}/okx_{m}.pkl")]
    with PP(4) as ex: R = list(ex.map(uno, MM)); H = [x for r in ex.map(fermo_storico, [(m, r[0]["fermo"]) for m, r in zip(MM, R)]) for x in r]
    pd.set_option("display.width", 200); T = pd.DataFrame([x for r in R for x in r[1]]); print(T.round(1).to_string(index=False)); print("\nmedia\n", T.groupby("liv")[["mese1", "mese2", "copertura", "prosegue", "torna"]].mean().round(1).to_string()); print("\nvolume a prezzo fermo, OKX\n", pd.DataFrame([r[2] for r in R]).round(1).to_string(index=False)); H = pd.DataFrame(H); print("\nstessa soglia sullo storico Binance\n", H.round(1).to_string(index=False)); print(H.groupby("periodo")[["balzo", "pari_volatilita"]].mean().round(1).to_string())
    # «fermo»: valori di ciclo7b_risultati.txt, prova, a pari volatilità dell'ultima ora e delle 24 ore
    g = pd.read_csv("ciclo6.csv"); g = g[(g.w == 5) & (g.p == .5) & (g.sig == 30)]; pesa = lambda q, c: round(float((q[c] * q.n).sum() / q.n.sum())); p = H[H.periodo == "prova"]; gm = pd.read_csv("compromesso.csv").groupby("tetto").veri.mean(); st = {l: {"grande": round(gm[8 if l == "giallo" else 2]), "prosegue": pesa(g[g.liv == l], "prosegue"), "torna": pesa(g[g.liv == l], "torna")} for l in ("giallo", "rosso")}; J = {"avvisa": ["BTC", "ZEC"], "monete": {m: r_[0] for m, r_ in zip(MM, R)}, "storia": {**st, "fermo": {"balzo": 11, "norma": 9}}}; json.dump(J, open("../../radar/sentinella_soglie.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(J, ensure_ascii=False))
