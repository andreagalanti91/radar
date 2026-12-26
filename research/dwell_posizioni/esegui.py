"""Regole 1-8. Uso: esegui.py filtri | posizioni N K | largo N K | dati MONETA"""
import json, pickle, sys, numpy as np, pos as P; from math import erfc; r, K = P.r, P.K; PE = ((2018, 2023), (2024, 2026)); REG = ["scarica", "premio", "folla", "voto", "doppio livello", "due monete"]
def mon(a): return P.carica(P.h.Mon(a))
def liv_pos(z):
    f = K / f"LP_{z.a}.pkl"
    if not f.exists(): pickle.dump(P.livelli(P.profili(z.D.d, P.aperture(z)), solo=True), open(f, "wb"))
    return pickle.load(open(f, "rb"))
def liv_lar(z, g):
    f = K / f"LL_{z.a}_{g}.pkl"
    if not f.exists(): pickle.dump(P.livelli(P.profili(z.D.d), g, .015, .03), open(f, "wb"))
    return pickle.load(open(f, "rb"))
def riga(L, da=2018, a=2026):
    R, w, y = (np.concatenate([t[c] for t in L]) for c in "Rwy"); k = (y >= da) & (y <= a); return dict(n=int(k.sum()), R=float(R[k].mean()) if k.any() else 0., t=float(P.tw(R[k], w[k])) if k.sum() > 2 else 0., vinte=float((R[k] > 0).mean()) if k.any() else 0.)
def soli(z, F): S, T, ok, per = r.piano(F, "1,5%", "a"); return r.esiti(z, F, S, T)[:, 0] / per
def filtri():
    Z = {a: mon(a) for a in P.MON}; F, C, R = {}, {}, {}
    for a, z in Z.items():
        f = F[a] = r.forti(z); c = P.condizioni(z, f); v = np.where(np.isnan(c).any(1), np.nan, (np.nansum(c, 1) >= 2).astype(float)); C[a] = np.c_[c, v, P.vicino(f, liv_pos(z)), P.guida(z, f, Z["ETH" if a != "ETH" else "BTC"])]; R[a] = soli(z, f)
    pickle.dump((F, C, R), open(K / "tocchi.pkl", "wb")); out = {}; rg = np.random.default_rng(1)
    for j, n in enumerate(REG):
        D = []
        for i, a in enumerate(P.MON): k = np.isfinite(C[a][:, j]); D.append(np.c_[np.full(k.sum(), i), F[a]["y"][k], F[a]["w"][k], C[a][k, j], R[a][k]])
        D = np.concatenate(D); g = D[:, 0] * 10000 + D[:, 1]; o = np.argsort(g, kind="stable"); D, g = D[o], g[o]; s = D[:, 3] > 0; v = D[s, 4].mean(); _, u = np.unique(g, return_inverse=True); x = 0
        for _ in range(10000): q = np.argsort(u + rg.random(len(u)) * .999); x += D[q, 4][s].mean() >= v          # rimescola i risultati dentro moneta e anno
        a, b = D[s], D[~s]; w, iw = np.unique(D[:, 2], return_inverse=True); inf = np.where(s, (D[:, 4] - v) / s.sum(), -(D[:, 4] - b[:, 4].mean()) / (~s).sum()); t = (v - b[:, 4].mean()) / np.sqrt((np.bincount(iw, inf) ** 2).sum())
        T = {c: {m: r.corri(Z[m], P.sub(F[m], C[m][:, j] == val), "1,5%", "a") for m in P.MON} for c, val in (("si", 1), ("no", 0))}; B = r.corri(Z["BTC"], P.sub(F["BTC"], np.isfinite(C["BTC"][:, j])), "1,5%", "a")
        out[n] = dict(p_caso=(x + 1) / 10001, t_diff=float(t), p_t=.5 * erfc(t / 2 ** .5), tocchi=[int(s.sum()), int((~s).sum())], R_soli=[float(v), float(b[:, 4].mean())], tutto=riga(T["si"].values()), contrario=riga(T["no"].values()), periodi=[riga(T["si"].values(), *p) for p in PE], contrario_periodi=[riga(T["no"].values(), *p) for p in PE], monete={m: riga([T["si"][m]]) for m in P.MON}, btc=r.conto(T["si"]["BTC"]), btc_contrario=r.conto(T["no"]["BTC"]), btc_base=r.conto(B))
    out["base"] = dict(tutto=riga([r.corri(Z[m], F[m], "1,5%", "a") for m in P.MON]), btc=r.conto(r.corri(Z["BTC"], F["BTC"], "1,5%", "a"))); json.dump(out, open("filtri.json", "w"), indent=1, default=float)
def posizioni(n, k):
    Z = {a: mon(a) for a in P.MON}; o = {}
    def serie(seme):
        L = {}
        for a, z in Z.items():
            with P.Con(z, liv_pos(z)): L[a] = r.corri(z, r.forti(z, seme), "1,5%", "a")
        return L
    if n == 0:
        V = serie(None); da = {a: int(t["y"].min()) for a, t in V.items()}; g0 = {a: int(np.argmax([len(x) > 0 for x in liv_pos(Z[a])])) * 1440 for a in P.MON}
        B = {}
        for a, z in Z.items(): f = r.forti(z); B[a] = r.corri(z, P.sub(f, f["e"] >= g0[a]), "1,5%", "a")
        o["vera"] = dict(da=da, tutto=riga(V.values()), periodi=[riga(V.values(), *p) for p in PE], monete={a: riga([t]) for a, t in V.items()}, btc=r.conto(V["BTC"]), btc_base=r.conto(B["BTC"]), base=riga(B.values()), base_periodi=[riga(B.values(), *p) for p in PE])
    o["caso"] = [riga(serie(1000 + s).values())["R"] for s in range(n, 200, k)]; json.dump(o, open(K / f"posizioni_{n}.json", "w"), default=float)
def largo(n, k):
    Z = {a: mon(a) for a in ("BTC", "ETH")}; o = {}
    def prova(seme, tutte=False):
        def fa(a, v):
            with P.Con(Z[a], liv_lar(Z[a], v[0])): return P.larghi(Z[a], v, seme)
        T = {v: fa("BTC", v) for v in P.LARGHE}; S = {v: riga([t], 2018, 2022) for v, t in T.items()}; v = max((v for v in T if S[v]["n"] >= 40), key=lambda v: S[v]["t"]); E = fa("ETH", v); x = riga([T[v], E], 2023, 2026)
        if not tutte: return x["R"]
        return dict(scelta=v, scelta_dati=S[v], prova=x, btc=riga([T[v]], 2023, 2026), eth=riga([E], 2023, 2026), eth_tutto=riga([E]), conto_btc=r.conto(T[v]), conto_prova=r.conto(T[v], 2023), varianti=[dict(v=w, scelta=S[w], prova=riga([t], 2023, 2026), conto=r.conto(t)) for w, t in T.items()])
    if n == 0: o["vera"] = prova(None, True)
    o["caso"] = [prova(2000 + s) for s in range(n, 100, k)]; json.dump(o, open(K / f"largo_{n}.json", "w"), default=float)
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "dati": z = mon(a[1]); L = liv_pos(z); print(a[1], "livelli delle posizioni al giorno", np.mean([len(x) for x in L if len(x)]).round(1), "| Dwell", np.mean([len(x) for x in z.D.liv[11:]]).round(1)); [liv_lar(z, g) for g in (30, 90) if a[1] in ("BTC", "ETH")]
    elif a[0] == "filtri": filtri()
    else: globals()[a[0]](int(a[1]), int(a[2]))
