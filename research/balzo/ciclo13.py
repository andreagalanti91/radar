"""Ciclo 13 (PREREG-4.md): confluenze anomale e scanner delle prime 50. Uso: python ciclo13.py"""
import json, os, pickle, sys, numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP
L50 = "BTC ETH BNB XRP SOL TRX HYPE ZEC DOGE LINK ADA XLM BCH LTC CC NEAR UNI AVAX SUI GRAM HBAR TAO SHIB CRO OKB ENA PEPE VVV AAVE PIEVERSE MORPHO SKY ASTER ALGO WLD DOT PUMP ICP BTW ETC ONDO ARB JUP NIGHT PI POL RENDER ATOM INJ".split()
EX = "XTZ XMR SAND MANA RUNE AXS CRV SNX COMP FIL".split(); VECCHIE = B.M; T0, TAG = pd.Timestamp("2022-12-01"), B.TAGLIO; MESE = 43776
TMP = os.environ.get("BALZO_TMP", os.path.dirname(B.RAW) + "/c13"); NOMI = ["prezzo", "volume 5m", "volume 1h", "volume spot", "flusso spot", "posizioni", "rottura 24h", "compagnia", "affollamento"]


def dati(m):
    k = pd.read_pickle(f"{B.RAW}/kl_{m}.pkl"); k = k[k.index >= T0]
    if len(k) < 60 * 1440: return None
    i = pd.date_range(k.index[0], k.index[-1], freq="1min"); k = k.reindex(i); c = k.c.ffill().astype(float); h, l = k.h.fillna(c), k.l.fillna(c); u = k.usd.fillna(0).astype(float); t = i + B.MIN
    lc = pd.Series(np.log(c.to_numpy()), t); g = lc[lc.index.hour * 60 + lc.index.minute == 0].diff().rolling(30, min_periods=20).std().reindex(t, method="ffill").to_numpy()
    def vol(x, w): v = pd.Series(x, t).rolling(w).sum(); med = v[::w].rolling(10080 // w, min_periods=7000 // w).median(); return (v / med.where(med > 0).reindex(t, method="ffill").shift(w)).to_numpy()
    def ren(w): return np.r_[np.full(w, np.nan), lc.to_numpy()[w:] - lc.to_numpy()[:-w]]
    f32 = lambda a: np.nan_to_num(np.asarray(a, float), nan=0., posinf=0., neginf=0.).astype(np.float32); u = u.to_numpy(); X = {"z5": f32(ren(5) / (g * (5 / 1440) ** .5)), "z15": f32(ren(15) / (g * (15 / 1440) ** .5)), "z60": f32(ren(60) / (g * (60 / 1440) ** .5)), "V5": f32(vol(u, 5)), "V60": f32(vol(u, 60))}
    s = B._file("spot", m); X["spot"] = s is not None
    if s is not None: s = s.reindex(i)[["usd", "tb"]].fillna(0).astype(float); X["Vs"] = f32(vol(s.usd.to_numpy(), 5)); q = (s.tb.rolling(5).sum() / s.usd.rolling(5).sum().where(lambda x: x > 0)).to_numpy(); X["fl"] = f32((2 * q - 1) * np.sqrt(X["Vs"]))
    else: X["Vs"] = X["fl"] = np.zeros(len(i), np.float32)
    o = B._file("met", m)
    if o is not None: o = o.oi.where(o.oi > 0); o.index = o.index.floor("5min"); o = o[~o.index.duplicated(keep="last")].reindex(pd.date_range(o.index[0], o.index[-1], freq="5min")); d = o / o.shift(3) - 1; d = d / d.rolling(2016, min_periods=1000).std().shift(3); X["oi"] = f32(d.shift(1).reindex(t, method="ffill", limit=10))
    else: X["oi"] = np.zeros(len(i), np.float32)
    hh = pd.Series(np.log(h.to_numpy(float)), t); ll = pd.Series(np.log(l.to_numpy(float)), t); X["su24"] = (lc > hh.rolling(1435, min_periods=1400).max().shift(5)).to_numpy(); X["giu24"] = (lc < ll.rolling(1435, min_periods=1400).min().shift(5)).to_numpy()
    f = B._file("fund", m); X["fu"] = f32(f.f[~f.index.duplicated()].reindex(t, method="ffill")) if f is not None else np.zeros(len(i), np.float32)
    v = pd.Series(np.r_[0, np.diff(lc.to_numpy())]); X["s1h"] = f32(v.rolling(60).std() * 1440 ** .5 / g); X["s24"] = f32(v.rolling(1440).std() * 1440 ** .5 / g)
    ok = np.flatnonzero(np.isfinite(g) & (X["V5"] > 0)); a = int(ok[0]) + 1440; tg = int(np.clip(t.searchsorted(TAG), 0, len(t) - 1)); return dict(m=m, i=t, lc=lc.to_numpy(), h=hh.to_numpy(), l=ll.to_numpy(), sg=g, X=X, a=max(a, 10080 + 1440), t=tg, f=len(t) - 1500)


def P5(P, d): z, v = d * P["X"]["z5"], P["X"]["V5"]; return np.where((z >= 1.5) & (v >= 2), z * np.sqrt(np.maximum(v, 0)), 0)


def passo1(m):
    P = dati(m)
    if P is None or P["f"] - P["a"] < 1440: return m, None
    pickle.dump(P, open(f"{TMP}/{m}.pkl", "wb"), 4); q = {}; e = slice(P["a"], P["t"], 7); X = P["X"]
    if m in VECCHIE:
        for n in ("z5", "fl"): q[n] = np.r_[X[n][e], -X[n][e]]
        for n in ("V5", "V60", "Vs"): q[n] = X[n][e]
        q["oi"] = abs(X["oi"][e]); q["fu"] = X["fu"][e]
    cand = {}
    for d in (1, -1): s = P5(P, d); k = np.flatnonzero(s >= 15); k = k[(k >= P["a"]) & (k < P["f"])]; cand[d] = (P["i"][k].to_numpy(), s[k].astype(np.float32))
    return m, dict(q=q, cand=cand, da=P["i"][P["a"]], a=P["i"][P["f"]], spot=X["spot"])


def tara(G, mesi, tetto):
    """G = [(indici dei minuti, punteggio)] per moneta e verso. Soglia che dà `tetto` episodi al mese in media."""
    lo, hi = 0., max(float(s.max()) for _, s in G if len(s)) + 1
    for _ in range(40):
        y = (lo + hi) / 2; n = sum(len(C.primi(k[s >= y])) for k, s in G)
        if n / mesi > tetto: lo = y
        else: hi = y
    return hi


def anomalie(P, d, S, comp):
    X = P["X"]; r = X["su24"] if d > 0 else X["giu24"]; fu = X["fu"] <= S["fu_giu"] if d > 0 else X["fu"] >= S["fu_su"]
    return np.stack([d * X["z5"] >= S["z5"], X["V5"] >= S["V5"], X["V60"] >= S["V60"], X["Vs"] >= S["Vs"], d * X["fl"] >= S["fl"], abs(X["oi"]) >= S["oi"], r, comp, fu & (X["fu"] != 0)])


def compagnia(P, m, d, gialli):
    """Quante altre monete con un giallo nello stesso verso negli ultimi 30 minuti."""
    n = np.zeros(len(P["i"]), np.int16); t0 = P["i"][0].to_datetime64()
    for b, g in gialli.items():
        if b == m: continue
        k = ((g[d] - t0) / np.timedelta64(1, "m")).astype(int); k = k[(k > -30) & (k < len(n))]
        if not len(k): continue
        x = np.zeros(len(n) + 31, np.int32); np.add.at(x, np.maximum(k, 0), 1); np.add.at(x, k + 30, -1); n += np.cumsum(x)[:len(n)] > 0
    return n >= 3


def passo2(q):
    m, S, gialli = q; P = pickle.load(open(f"{TMP}/{m}.pkl", "rb")); o = {}
    for d in (1, -1):
        A = anomalie(P, d, S, compagnia(P, m, d, gialli)); p = P5(P, d); n = A.sum(0); k = np.flatnonzero(p > 0); k = k[(k >= P["a"]) & (k < P["f"])]; o[d] = dict(k=k, p=p[k].astype(np.float32), n=n[k].astype(np.int8), A=np.packbits(A[:, k], axis=0)); o[d]["A9"] = A[:, k].astype(bool)
    pickle.dump(o, open(f"{TMP}/{m}_n.pkl", "wb"), 4); return m, {d: (o[d]["k"], o[d]["p"], o[d]["n"]) for d in o}, P["a"], P["t"], P["f"]


def comp(n, p): return n + p / (p + 200)


def passo3(q):
    m, Y, S, gialli = q; P = pickle.load(open(f"{TMP}/{m}.pkl", "rb")); O = pickle.load(open(f"{TMP}/{m}_n.pkl", "rb")); ev, ri = [], []; a = max(P["t"], P["a"]); f = P["f"]
    for d in (1, -1):
        o = O[d]; bz = C.balzi(P, d, a, f); w = o["k"] >= a; k, p, n, A = o["k"][w], o["p"][w], o["n"][w], o["A9"][:, w]
        for (nome, te), y in Y.items():
            z = (p if nome == "P" else comp(n, p)) >= y; K = k[z]; E = C.primi(K); e = C.esito(P, E, d); j = np.searchsorted(k, E); ri.append(dict(m=m, d=d, nome=nome, tetto=te, mesi=(f - a) / MESE, n=len(E), balzi=len(bz), visti=C.copertura(K, bz) * len(bz) if bz else 0))
            for x, q_, jj in zip(E, e, j): ev.append((m, d, nome, te, P["i"][x], any(i0 - 5 <= x <= fi for i0, _, fi in bz), int(q_), d * (P["lc"][x + 240] - P["lc"][x]) / P["sg"][x], 100 * d * (P["lc"][x + 240] - P["lc"][x]), int(n[jj]), float(p[jj]), "".join("01"[int(v)] for v in A[:, jj])))
    # 13b: prezzo fermo
    X, lc = P["X"], P["lc"]; s = pd.Series(lc); mx = s[::-1].rolling(240).max()[::-1].shift(-1).to_numpy(); mn = s[::-1].rolling(240).min()[::-1].shift(-1).to_numpy(); b = np.maximum(mx - lc, lc - mn) >= 1.5 * P["sg"]
    calmo = (abs(X["z15"]) < 1) & (abs(X["z60"]) < 1); N = (X["V5"] >= S["V5"]).astype(int) + (X["V60"] >= S["V60"]) + (X["Vs"] >= S["Vs"]) + (abs(X["fl"]) >= S["fl"]) + (abs(X["oi"]) >= S["oi"]) + (((X["fu"] <= S["fu_giu"]) | (X["fu"] >= S["fu_su"])) & (X["fu"] != 0)); pre = []
    u = np.arange(a, f); c1 = np.searchsorted(np.quantile(X["s1h"][u], np.arange(.05, 1, .05)), X["s1h"][u]); c2 = np.searchsorted(np.quantile(X["s24"][u], np.arange(.1, 1, .1)), X["s24"][u]); cel = c1 * 10 + c2; media = np.bincount(cel, b[u], 200) / np.maximum(np.bincount(cel, minlength=200), 1)
    for kk in (2, 3, 4):
        E = C.primi(np.flatnonzero(calmo & (N >= kk))); E = E[(E >= a) & (E < f)]; pre += [(m, kk, P["i"][x], bool(b[x]), float(media[cel[x - a]])) for x in E]
    return ev, ri, pre


if __name__ == "__main__":
    pd.set_option("display.width", 220); os.makedirs(TMP, exist_ok=True); tutte = [m for m in dict.fromkeys(L50 + EX + VECCHIE) if os.path.exists(f"{B.RAW}/kl_{m}.pkl")]
    with PP(4) as ex:
        R = {m: r for m, r in ex.map(passo1, tutte) if r}; Q = {n: np.concatenate([R[m]["q"][n] for m in VECCHIE]) for n in ("z5", "fl", "V5", "V60", "Vs", "oi", "fu")}; S = {n: float(np.quantile(Q[n][Q[n] != 0] if n in ("oi", "Vs") else Q[n], .995)) for n in ("z5", "fl", "V5", "V60", "Vs", "oi")}; S["fu_giu"], S["fu_su"] = (float(x) for x in np.quantile(Q["fu"], (.05, .95)))
        mesi = lambda D: sum(2 * (min(TAG, R[m]["a"]) - R[m]["da"]).total_seconds() / 60 / MESE for m in D); minuti = lambda t: (t.astype("M8[m]").astype("int64")); G = [(minuti(R[m]["cand"][d][0][R[m]["cand"][d][0] < TAG.to_datetime64()]), R[m]["cand"][d][1][R[m]["cand"][d][0] < TAG.to_datetime64()]) for m in VECCHIE for d in (1, -1)]; S["giallo"] = tara(G, mesi(VECCHIE), 8)
        gialli = {m: {d: R[m]["cand"][d][0][R[m]["cand"][d][1] >= S["giallo"]] for d in (1, -1)} for m in R}; print("soglie", {k: round(v, 5) for k, v in S.items()})
        Z = {r[0]: r[1:] for r in ex.map(passo2, [(m, S, gialli) for m in R])}; Y = {}
        for te in (2, 1, .5):
            for nome in "PN": Y[nome, te] = tara([(k[k < t], (p if nome == "P" else comp(n, p))[k < t]) for m in VECCHIE for o, a, t, f in [Z[m]] for k, p, n in o.values()], mesi(VECCHIE), te)
        print("tarature", {f"{a}{b}": round(v, 3) for (a, b), v in Y.items()}); U = list(ex.map(passo3, [(m, Y, S, gialli) for m in R]))
    json.dump({"S": S, "Y": {f"{a}{b}": v for (a, b), v in Y.items()}}, open("ciclo13_soglie.json", "w"), indent=1); E = pd.DataFrame([x for u in U for x in u[0]], columns="m d nome tetto t vero e r4 r4pc N p A".split()); I = pd.DataFrame([x for u in U for x in u[1]]); F = pd.DataFrame([x for u in U for x in u[2]], columns="m k t balzo atteso".split())
    lunga = {m for m in R if (TAG - R[m]["da"]).days >= 180 and (R[m]["a"] - TAG).days >= 180}; gr = lambda m: "vecchie" if m in VECCHIE else "nuove" if m in lunga else "recenti"
    for x in (E, I, F): x["g"] = x.m.map(gr)
    E.to_csv("ciclo13_avvisi.csv", index=False, float_format="%.4g"); I.to_csv("ciclo13_monete.csv", index=False, float_format="%.4g"); F.to_csv("ciclo13_preavvisi.csv", index=False, float_format="%.4g"); print({g: sorted(m for m in R if gr(m) == g) for g in ("vecchie", "nuove", "recenti")}, "senza spot:", [m for m in R if not R[m]["spot"]], "assenti:", [m for m in L50 if m not in R])
    import ciclo13_esiti; ciclo13_esiti.stampa(E, I, F)
