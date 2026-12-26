"""Controlli a posteriori sulla regola «scarica» (PREREG, aggiunta 1)."""
import json, sys, numpy as np, pos as P, esegui as E; r = P.r
def dif(z, F, ore=24, rit=10):
    i = (F["e"] + z.t0 - rit) // 5; n = ore * 12; ok = i >= n; j = np.where(ok, i, n); return np.where(ok, z.oi[j] / z.oi[j - n] - 1, np.nan)
def corri(Z, F, K): return {a: r.corri(Z[a], P.sub(F[a], K[a]), "1,5%", "a") for a in Z}
if __name__ == "__main__":
    Z = {a: E.mon(a) for a in P.MON}; F = {a: r.forti(z) for a, z in Z.items()}; f = lambda T: "sei n %4d R %+.3f t %+.2f" % tuple(E.riga(T.values())[k] for k in ("n", "R", "t")); b = lambda T: "BTC n %3d %6.0f$ calo %4.1f%% R %+.3f" % ((lambda c: (c["n"], c["fine"], c["dd"] * 100, c["R"]))(r.conto(T["BTC"]))); cop = lambda n, v: print(f"{n:26s} si {f(v[0])} {b(v[0])} | no {f(v[1])} {b(v[1])}", flush=True)
    def cp(o, q): D = {a: dif(Z[a], F[a], o, q) for a in Z}; return [corri(Z, F, {a: D[a] < 0 for a in Z}), corri(Z, F, {a: D[a] >= 0 for a in Z})]
    for q in (5, 10, 15, 30, 60): cop(f"ritardo {q} minuti", cp(24, q))
    for o in (4, 12, 24, 48): cop(f"finestra {o} ore", cp(o, 10))
    D = {a: dif(Z[a], F[a]) for a in Z}; X = np.concatenate([D[a] for a in Z]); R = np.concatenate([E.soli(Z[a], F[a]) for a in Z]); W = np.concatenate([F[a]["w"] for a in Z]); k = np.isfinite(X); X, R, W = X[k], R[k], W[k]; q = np.quantile(X, np.arange(1, 5) / 5); g = np.digitize(X, q); print("quinti", " | ".join(f"fino a {100*(q[j] if j<4 else X.max()):+.1f}%: {R[g==j].mean():+.3f}" for j in range(5)))
    kb = np.isfinite(D["BTC"]); xb, rb = D["BTC"][kb], E.soli(Z["BTC"], F["BTC"])[kb]; q = np.quantile(xb, (1/3, 2/3)); g = np.digitize(xb, q); print("terzi BTC", " | ".join(f"{(-np.inf,*q)[j]*100:+.1f}%..: {rb[g==j].mean():+.3f} ({(g==j).sum()})" for j in range(3)))
    V = corri(Z, F, {a: D[a] < 0 for a in Z}); N = corri(Z, F, {a: D[a] >= 0 for a in Z}); RR = np.concatenate([t["R"] for t in V.values()]); ww = np.concatenate([t["w"] for t in V.values()]); dd = np.concatenate([t["d"] for t in V.values()]); print("long/short sei", [(round(RR[dd == s].mean(), 3), int((dd == s).sum())) for s in (1, -1)], "BTC", [(round(V["BTC"]["R"][V["BTC"]["d"] == s].mean(), 3), int((V["BTC"]["d"] == s).sum())) for s in (1, -1)], "BTC senza", [(round(N["BTC"]["R"][N["BTC"]["d"] == s].mean(), 3), int((N["BTC"]["d"] == s).sum())) for s in (1, -1)])
    print("costi doppi sei", round((RR - .0009 / .0149).mean(), 3), "BTC", round((V["BTC"]["R"] - .0009 / .0149).mean(), 3)); o = np.sort(V["BTC"]["R"])[:-5]; print("BTC senza le 5 migliori R", round(o.mean(), 3), "t BTC", round(P.tw(V["BTC"]["R"], V["BTC"]["w"]), 2))
    yb = np.concatenate([t["y"] for t in V.values()]); print("anni sei", {int(y): (round(RR[yb == y].mean(), 3), int((yb == y).sum())) for y in np.unique(yb)}); [print("anni BTC", n, {int(y): (round(t["R"][t["y"] == y].mean(), 2), int((t["y"] == y).sum())) for y in np.unique(t["y"])}) for n, t in (("si", V["BTC"]), ("no", N["BTC"]))]
    s = []
    for seme in range(40):
        G = {a: r.forti(Z[a], 3000 + seme) for a in Z}; A = {a: dif(Z[a], G[a]) for a in Z}; s.append((E.riga(corri(Z, G, {a: A[a] < 0 for a in Z}).values())["R"], E.riga(corri(Z, G, {a: A[a] >= 0 for a in Z}).values())["R"], E.riga([corri({"BTC": Z["BTC"]}, G, {"BTC": A["BTC"] < 0})["BTC"]])["R"]))
    s = np.array(s); print("livelli spostati: si %+.3f no %+.3f | BTC si %+.3f, sopra il vero sei %.2f BTC %.2f" % (*s.mean(0), (s[:, 0] >= RR.mean()).mean(), (s[:, 2] >= V["BTC"]["R"].mean()).mean()))
