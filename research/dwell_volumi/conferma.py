"""Conferma su 11 monete e prova del magnete (PREREG2.md) -> conferma.json"""
import json, numpy as np, vol as V; from multiprocessing import Pool; h = V.h
ALT = "ETH XRP BNB LTC ADA TRX LINK DOGE SOL BCH AVAX".split(); FA = (.005, .01, .015, .02, .03, .04)
def segue(z, P, M):
    o = []
    for i in np.flatnonzero(M.any(1)):
        t = int(P["t"][i, np.argmax(M[i])]); d = -P["d"][i]; p = z.O[t]; l = P["l"][i]; di = np.clip((1 - l * (1 - d * .003) / p) * d, .01, .03); r, u, pg = V.esci(z, t, d, p, p * (1 - d * di), V.obiettivo(p, d, P["x"][i, 5]), False, V.CT); o.append((t, r, u, pg, di + 2 * V.CT, i))
    o = np.array(o); return o[np.argsort(o[:, 0], kind="stable")]
def magnete(z):
    B = np.arange(12, z.n // 1440 - 1); B = B[z.anno[B * 1440] >= 2018]
    def tocca(seme):
        off, lv, _ = z.D.fonte(False, seme); N = np.zeros((2, 5)); K = N.copy()
        for g in B:
            c = z.C[g * 1440 - 1]; q = lv[off[g]:off[g + 1]] / c - 1
            for s, (u, es) in enumerate(((q[q > 0], HI[g] / c - 1), (-q[q < 0], 1 - LO[g] / c))):
                if len(u) and .005 <= (m := u.min()) < .04: f = np.searchsorted(FA, m, "right") - 1; N[s, f] += 1; K[s, f] += es >= m
        return N, K
    HI, LO = z.H[:z.n // 1440 * 1440].reshape(-1, 1440).max(1), z.L[:z.n // 1440 * 1440].reshape(-1, 1440).min(1); N, K = tocca(None); ca = []
    for s in range(60): n, k = tocca(s); ca.append(k / np.maximum(n, 1))
    ca = np.array(ca); ve = K / N; w = N / N.sum(); tot = (ve * w).sum(); ct = (ca * w).sum((1, 2)); return dict(casi=int(N.sum()), vero=round(100 * tot, 1), caso=round(100 * ct.mean(), 1), p=round(float((ct >= tot).mean()), 3), fasce=[dict(f=f"{100*FA[i]:g}-{100*FA[i+1]:g}%", n=int(N[:, i].sum()), vero=round(100 * K[:, i].sum() / N[:, i].sum(), 1), caso=round(float(100 * (ca[:, :, i] * N[:, i]).sum(1).mean() / N[:, i].sum()), 1)) for i in range(5)])
def sim(a):
    z = h.Mon(a); P = V.prepara(z); S = P["su"] & (P["cor"] >= .03)[:, None]; k = np.argmax(S, 1); pr = np.zeros_like(S); i = np.flatnonzero(S.any(1)); pr[i, k[i]] = True; R = {}
    for n, o in (("sep", V.entra(z, P, S, 0)), ("C2", V.entra(z, P, pr & P["poco"], 0)), ("C3", segue(z, P, pr & ~P["poco"]))):
        e = o[:, 0].astype(int); j = o[:, 5].astype(int); R[n] = np.c_[np.clip(o[:, 1] / o[:, 4], -2, 6), z.anno[e], e // 10080, P["poco"][j, k[j]]]; R[n + "c"] = {f"{x}-{y}": V.conto(z, o, x, y) for x, y in V.PER if len(o)}
    return a, R, magnete(z) if a == "BTC" else None
if __name__ == "__main__":
    with Pool(4) as p: Q = {a: (r, m) for a, r, m in p.imap_unordered(sim, ["BTC"] + ALT, chunksize=1)}
    E = dict(magnete=Q["BTC"][1]); rg = np.random.default_rng(0); X = np.concatenate([np.c_[Q[a][0]["sep"], np.full(len(Q[a][0]["sep"]), i)] for i, a in enumerate(ALT)]); r, y, m, c = X[:, 0], X[:, 1], X[:, 3] > 0, X[:, 4]; df = lambda m, k=slice(None): float(r[k][m[k]].mean() - r[k][~m[k]].mean()); G = [np.flatnonzero((c == i) & (y == u)) for i in range(11) for u in np.unique(y)]; ca = []
    for _ in range(2000):
        q = m.copy()
        for j in G: q[j] = m[rg.permutation(j)]
        ca.append(df(q))
    E["C1"] = dict(pochi=[int(m.sum()), round(float(r[m].mean()), 3)], tanti=[int((~m).sum()), round(float(r[~m].mean()), 3)], diff=round(df(m), 3), p=round((sum(v >= df(m) for v in ca) + 1) / 2001, 4), periodi=[round(df(m, y <= 2022), 3), round(df(m, y >= 2023), 3)], monete={a: round(df(m, c == i), 3) for i, a in enumerate(ALT)})
    for n in ("C2", "C3"): W = np.concatenate([Q[a][0][n] for a in ALT]); E[n] = dict(casi=len(W), R=round(float(W[:, 0].mean()), 3), t=round(float(h.tsett(W[:, 0], W[:, 2])), 2), BTC=Q["BTC"][0][n + "c"], monete={a: [Q[a][0][n + "c"]["2018-2026"][k] for k in ("n", "vinte", "fine", "calo")] for a in ALT})
    for k, v in E.items(): print(k, v)
    json.dump(E, open(V.Q / "conferma.json", "w"), indent=0, ensure_ascii=False)
