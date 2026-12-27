"""Parti A, B, C. Uso: esegui.py archivio | modelli | giudizio | passato | prossimo"""
import json, pickle, sys, time; from math import erfc; from multiprocessing import Pool
import numpy as np, pandas as pd, pr as p; r = p.r; K = p.K; pv = lambda t: .5 * erfc(t / 2 ** .5); ALTRE = p.MON[1:]
MOD = {"prezzo": (False, 1), "tutto": (True, 1), "segui": (True, -1)}
def _f(a): n, i = a; return n, i, p.fetta(_T, i, *MOD[n])
def modelli(T=None, nome="V.pkl", mod=MOD):
    global _T
    _T = T or pickle.load(open(K / "T.pkl", "rb")); V = {n: {a: np.full(len(t["R"]), np.nan) for a, t in _T.items()} for n in mod}
    with Pool(4) as q:
        for n, i, o in q.imap_unordered(_f, [(n, i) for i in range(len(p.TRIM) - 1)[::-1] for n in mod]):
            for a, (k, v) in o.items(): V[n][a][k] = v
    pickle.dump(V, open(K / nome, "wb")); return V
def scelte(T, V):
    """Maschere delle quattro regole per ogni moneta."""
    c, g = p.correggi(T, V["tutto"]), p.correggi(T, V["segui"], -1); O = {}
    for a, t in T.items(): x, y = np.nan_to_num(c[a], nan=-9), np.nan_to_num(g[a], nan=-9); O[a] = {"base": (t["grado"] == 2, None), "voto completo": (x > .05, None), "due versi": (np.maximum(x, y) > .05, np.where(y > x, -1, 1)), "forte filtrato": ((t["grado"] == 2) & (x > 0), None), "tabella adattiva": (p.adattiva(t) > .02, None)}
    return O, c, g
def conto(o, a=2021, b=2026): return r.conto(dict(r=o["r"], per=o["per"], peg=o["peg"], R=o["R"], y=o["y"]), a, b)
def sett(o, W): k = o["y"] >= 2021; return pd.Series(np.minimum(1, .005 / o["per"][k]) * o["r"][k]).groupby(o["w"][k]).sum().reindex(W, fill_value=0.).values
def giudizio(T=None, V=None, stampa=True):
    T = T or pickle.load(open(K / "T.pkl", "rb")); V = V or pickle.load(open(K / "V.pkl", "rb")); S, c, g = scelte(T, V); t = T["BTC"]; W = np.arange(t["w"][t["y"] >= 2021].min(), t["w"].max() + 1); B = {n: p.opera(t, *S["BTC"][n]) for n in S["BTC"]}; b = sett(B["base"], W); out = {}
    for n, o in B.items():
        d = sett(o, W) - b; te = d.mean() / (d.std(ddof=1) / len(d) ** .5) if n != "base" else 0; A = [p.opera(T[a], *S[a][n]) for a in ALTRE]; R = np.concatenate([x["R"][x["y"] >= 2021] for x in A]); w = np.concatenate([x["w"][x["y"] >= 2021] for x in A]); out[n] = dict(tutto=conto(o), prima=conto(o, 2021, 2023), dopo=conto(o, 2024, 2026), t=te, p=pv(te), long=int((o["d"][o["y"] >= 2021] > 0).sum()), altre=dict(n=len(R), R=R.mean(), t=p.h.tsett(R, w)), tR=p.h.tsett(o["R"][o["y"] >= 2021], o["w"][o["y"] >= 2021]), anni={int(y): [int((o["y"] == y).sum()), float(o["R"][o["y"] == y].mean()) if (o["y"] == y).any() else 0., conto(o, y, y)["fine"] - 6e4] for y in range(2021, 2027)})
    q = {}
    for n, v, R in (("prezzo", V["prezzo"], "R"), ("tutto", V["tutto"], "R"), ("tutto corretto", c, "R"), ("segui corretto", g, "Rc")):
        for gr, mo in (("BTC", ["BTC"]), ("altre", ALTRE)):
            x, y, w = (np.concatenate([z[a][T[a]["y"] >= 2021] for a in mo]) for z in (v, {a: T[a][R] for a in T}, {a: T[a]["w"] for a in T})); u = np.digitize(x, np.quantile(x, np.arange(1, 5) / 5)); q[f"{n} {gr}"] = dict(quinti=[y[u == j].mean() for j in range(5)], corr=np.corrcoef(x, y)[0, 1], t=p.h.tsett((x - x.mean()) * (y - y.mean()), w))
    out["_quinti"] = q
    if stampa:
        json.dump(out, open("giudizio.json", "w"), indent=1, default=float); f = lambda c: f"n {c['n']:3d} v {c['vinte']*100:.0f}% {c['fine']:6.0f}$ calo {c['dd']*100:4.1f}% PF {c['pf']:.2f} R {c['R']:+.3f}"
        for n, o in out.items():
            if n[0] != "_": print(f"{n:17s} {f(o['tutto'])} | 21-23 {o['prima']['fine']:.0f} | 24-26 {o['dopo']['fine']:.0f} | diff t {o['t']:+.2f} p {o['p']:.3f} | altre 5 n {o['altre']['n']} R {o['altre']['R']:+.3f} t {o['altre']['t']:+.2f} | long {o['long']}")
        for n, x in q.items(): print(f"  {n:22s} quinti {' '.join(f'{v:+.3f}' for v in x['quinti'])} corr {x['corr']:+.4f} t {x['t']:+.2f}")
    return out
def passato():
    """Parte A."""
    T = pickle.load(open(K / "T.pkl", "rb")); t = T["BTC"]; z = p.h.Mon("BTC"); x, d = t["x"], t["x"][:, 1]; tre = p.h.grezzi(z, x, p.h.SCA); RT = p.s.rischio("3 ordini fino a 0,8%", .015); G = ("debole", "medio", "forte"); out = []
    for g in (2, 1, 0, None):
        for v in (0, 1, -1):
            k = (np.ones(len(d), bool) if g is None else t["grado"] == g) & ((d == v) if v else True); o = p.opera(t, k); y = dict(o, r=tre[:, 0], per=np.full(len(d), RT), peg=tre[:, 2]); f, lib = [], -1
            for j in np.nonzero(k)[0]:
                if x[j, 0] > lib: f.append(j); lib = tre[j, 1]
            f = np.array(f); u = dict(r=tre[f, 0], per=np.full(len(f), RT), peg=tre[f, 2], R=tre[f, 0] / RT, y=t["y"][f]); out.append(dict(grado="tutti" if g is None else G[g], verso={0: "tutti", 1: "long", -1: "short"}[v], casi=int(k.sum()), uno=r.conto(dict(r=o["r"], per=o["per"], peg=o["peg"], R=o["R"], y=o["y"])), uno_22=r.conto(dict(r=o["r"], per=o["per"], peg=o["peg"], R=o["R"], y=o["y"]), 2018, 2022), uno_26=r.conto(dict(r=o["r"], per=o["per"], peg=o["peg"], R=o["R"], y=o["y"]), 2023, 2026), tre=r.conto(u)))
    tardi = {}
    for nome in ("oltre lo 0,5%, stesso verso", "ritorno al livello, verso opposto"):
        for g in (2, 1, 0):
            E = []
            for j in np.nonzero(t["grado"] == g)[0]:
                e, s, l = int(x[j, 0]), d[j], x[j, 2]; f = min(e + 1440, z.n - 1); ol = np.nonzero((z.H[e:f] >= l * 1.005) if s < 0 else (z.L[e:f] <= l * .995))[0]
                if not len(ol): continue
                a = e + ol[0]; fatto = (z.L[e + 1:a + 1] <= x[j, 4]).any() if s < 0 and x[j, 4] > 0 else (z.H[e + 1:a + 1] >= x[j, 4]).any() if x[j, 4] > 0 else False
                if fatto: continue
                if nome[0] == "o": E.append([a + 1, s, l * (1 - s * .005), l * (1 - s * .015), x[j, 4], s])
                else:
                    ri = np.nonzero((z.L[a + 1:f] <= l * 1.001) if s < 0 else (z.H[a + 1:f] >= l * .999))[0]
                    if len(ri): E.append([a + 1 + ri[0], -s, l * (1 - s * .001), l * (1 + s * .015), x[j, 5], -s])
            E = np.array(E); E = E[np.argsort(E[:, 0], kind="stable")]; e, s, px, S, L = E[:, 0].astype(int), E[:, 1], E[:, 2], E[:, 3], E[:, 4]; mk = .0005 if nome[0] == "o" else 0.; D = np.where(L > 0, (L * (1 - s * .001) / px - 1) * s, 0); D = np.where((D >= .007) & (D <= .065), D, .02); o = r.esiti(z, dict(e=e, d=s, p=px), S, px * (1 + s * D)); per = (px - S) * s / px + r.CO + mk; o[:, 0] -= mk; o[:, 2] -= mk; f, lib = [], -1
            for j in range(len(e)):
                if e[j] > lib: f.append(j); lib = o[j, 1]
            tardi[f"{nome} | {G[g]}"] = dict(casi=len(e), R_casi=float((o[:, 0] / per).mean()), conto=r.conto(dict(r=o[f, 0], per=per[f], peg=o[f, 2], R=o[f, 0] / per[f], y=z.anno[e[f]])))
    json.dump(dict(gradi=out, tardi=tardi), open("passato.json", "w"), indent=1, default=float); f = lambda c: f"n {c['n']:4d} v {c['vinte']*100:.0f}% {c['fine']:6.0f}$ calo {c['dd']*100:4.1f}% R {c['R']:+.3f}"
    for o in out: print(f"{o['grado']:7s}{o['verso']:6s} casi {o['casi']:4d} | 1 ordine {f(o['uno'])} | 18-22 R {o['uno_22']['R']:+.3f} 23-26 R {o['uno_26']['R']:+.3f} | 3 ordini {f(o['tre'])}")
    for n, o in tardi.items(): print(f"{n:48s} casi {o['casi']} R {o['R_casi']:+.3f} | {f(o['conto'])}")
def istanti(z, seme=None):
    """Parte C: ogni 4 ore, livelli più vicini sopra e sotto (almeno 0,3%), quale si tocca prima entro 10 giorni, minuti di attesa."""
    off, lv, _ = z.D.fonte(True, seme); o = []
    for e in range(60 * 1440, z.n - 1, 240):
        g = e // 1440; v = lv[off[g]:off[g + 1]]; c = z.C[e - 1]; su, gi = v[v >= c * 1.003], v[v <= c * .997]
        if not len(su) or not len(gi) or z.anno[e] < 2018: continue
        U, L = su.min(), gi.max(); f = min(e + 14400, z.n); a = e; es = None
        while a < f and es is None:
            b = min(a + 720, f); h_, l_ = z.H[a:b] >= U * .999, z.L[a:b] <= L * 1.001; k = np.nonzero(h_ | l_)[0]
            if len(k): es = (1 if h_[k[0]] and not l_[k[0]] else 0 if l_[k[0]] and not h_[k[0]] else -1, a + k[0] - e)
            a = b
        if es and es[0] >= 0: o.append([e, U / c - 1, 1 - L / c, es[0], es[1], U, L])
    return np.array(o)
def prossimo(seme=None, stampa=True):
    from sklearn.linear_model import LogisticRegression
    z = p.P.carica(p.h.Mon("BTC")); eth = p.h.Mon("ETH"); I = istanti(z, seme); e = I[:, 0].astype(int); y = I[:, 3]; b = np.log(I[:, 2] / I[:, 1]); pb = I[:, 2] / (I[:, 1] + I[:, 2]); x = np.zeros((len(e), 7)); x[:, 0] = e; x[:, 1] = -1; x[:, 2] = z.C[e - 1]; x[:, 3] = x[:, 2]; X, _ = p.h.dati(z, x); X = np.delete(X, [14, 15, 20, 21, 24], 1); F = p.fonti(z, x, (z, eth)); X = np.c_[X, F]; an = z.anno[e]; fin = e + I[:, 4]; q = np.full(len(e), np.nan); co = {}
    for a in range(2021, 2027):
        i0 = np.nonzero(an == a)[0][0]; tr = fin < e[i0]; te = an == a; mu, sd = np.nanmean(X[tr], 0), np.nanstd(X[tr], 0) + 1e-9; n = lambda M: np.nan_to_num(np.clip((M - mu) / sd, -4, 4)); l = LogisticRegression(C=.01, max_iter=2000).fit(np.c_[b[tr] * 3, n(X[tr])], y[tr]); q[te] = l.predict_proba(np.c_[b[te] * 3, n(X[te])])[:, 1]; co[a] = l.coef_[0]
    k = an >= 2021; w = z.sett[e // 1440]; pd_ = (pb - y) ** 2 - (q - y) ** 2; o = dict(casi=int(k.sum()), brier_distanza=((pb - y) ** 2)[k].mean(), brier_modello=((q - y) ** 2)[k].mean(), t=p.h.tsett(pd_[k], w[k]), periodi=[pd_[(an >= c) & (an <= d)].mean() for c, d in ((2021, 2023), (2024, 2026))], giuste_distanza=((pb > .5) == y)[k].mean(), giuste_modello=((q > .5) == y)[k].mean(), attesa_ore=[np.quantile(I[k, 4], v) / 60 for v in (.25, .5, .75)]); o["p"] = pv(o["t"])
    o["fasce"] = [[c, d, int(j.sum()), float(pb[j].mean()), float(y[j].mean())] for c, d in ((0, .2), (.2, .35), (.35, .5), (.5, .65), (.65, .8), (.8, 1.01)) for j in [k & (pb >= c) & (pb < d)]]
    if stampa: json.dump(o, open("prossimo.json", "w"), indent=1, default=float); [print(a, v) for a, v in o.items()]
    return o
if __name__ == "__main__":
    a = sys.argv[1]; t0 = time.time()
    if a == "archivio": T = p.archivio(); pickle.dump(T, open(K / "T.pkl", "wb")); print({m_: (len(t["R"]), round(100 * np.isfinite(t["E"]).mean())) for m_, t in T.items()})
    else: globals()[a]()
    print(a, round(time.time() - t0), "secondi")
