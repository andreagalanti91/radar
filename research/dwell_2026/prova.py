"""Scelta sul 2018-25, prova sul 2026, su 11 monete e contro livelli a caso (PREREG.md) -> esiti.json"""
import json, sys, numpy as np, motore as M, cerca as C; from multiprocessing import Pool
ALT = "ETH XRP BNB LTC ADA TRX LINK DOGE SOL BCH AVAX".split(); BASE = (0, M.USC.index((1, 0, 1, 0)), M.FIL.index((2, 0, 0, 1)))
def scelta(X):
    n, c1, d1, t = X[..., 0], X[..., 1], X[..., 2], X[..., 3]; ap = (X[..., 10:18] > 0).sum(-1); ok = (n >= 80) & (n <= 480) & (d1 <= .10) & (ap >= 6) & (X[..., 33] > 6e4) & (X[..., 34] > 6e4) & (c1 > 6e4)
    out = []
    for f in range(3):
        q = np.where(ok[f], t[f], -9); k = np.unravel_index(q.argmax(), q.shape)
        if q[k] > 0: out.append((f, int(k[0]), int(k[1])))
    return out, ok
def righe(z, E, c):
    f, j, a = c; Ef = E[M.FAM[f]]; o, R = M.uscita(z, Ef, M.USC[j]); i = M.scelti(Ef, o, M.maschera(Ef, M.FIL[a])); e = Ef[i, 0].astype(int); return dict(e=e, d=Ef[i, 1], px=Ef[i, 2], r=o[i, 0], fine=o[i, 1].astype(int), peg=o[i, 2], mot=o[i, 3].astype(int), R=R[i], y=z.anno[e], w=z.sett[e // 1440])
def sunto(t, a=2018, b=2026):
    k = (t["y"] >= a) & (t["y"] <= b); r = t["r"][k]; c, d = M.conto(r, t["peg"][k], t["R"][k]); return dict(n=int(k.sum()), vinte=round(100 * float((r > 0).mean()), 1) if k.any() else 0, somma=round(100 * float(r.sum()), 1), fine=round(float(c)), calo=round(100 * float(d), 1), R=round(float((r / t["R"][k]).mean()), 3) if k.any() else 0)
def moneta(a): z = M.h.Mon(a); E = M.eventi(z); return a, [righe(z, E, c) for c in G["F"]]
def caso(s): E = M.eventi(G["z"], s); return [M.h.tsett(t["r"][k] / t["R"][k], t["w"][k]) for t in (righe(G["z"], E, c) for c in G["F"]) for k in [t["y"] <= 2025]]
G = {}
if __name__ == "__main__":
    X = np.load(M.Q / "cache/griglia.npz")["X"]; F, ok = scelta(X); n26, c26 = X[..., 5], X[..., 6]; val = (X[..., 0] >= 80) & (n26 >= 5); R1, R2 = X[..., 4][val], X[..., 8][val]; rk = lambda v: np.argsort(np.argsort(v)); J = dict(ammesse=int(ok.sum()), valide=int(val.sum()), utile_1825=round(100 * float((X[..., 1][val] > 6e4).mean()), 1), utile_26=round(100 * float((c26[val] > 6e4).mean()), 1), utile_26_ammesse=round(100 * float((c26[ok] > 6e4).mean()), 1) if ok.any() else None, correlazione=round(float(np.corrcoef(rk(R1), rk(R2))[0, 1]), 3), famiglie={M.FAM[f]: [round(100 * float((X[f, ..., 1][val[f]] > 6e4).mean()), 1), round(100 * float((c26[f][val[f]] > 6e4).mean()), 1)] for f in range(3)})
    V = lambda f, j, a: dict(nome=M.nome(f, M.FIL[a], M.USC[j]), n1825=int(X[f, j, a, 0]), fine1825=round(X[f, j, a, 1]), calo1825=round(100 * X[f, j, a, 2], 1), R1825=round(X[f, j, a, 4], 3), n26=int(X[f, j, a, 5]), vinte26=round(100 * X[f, j, a, 9]), fine26=round(X[f, j, a, 6]), calo26=round(100 * X[f, j, a, 7], 1))
    o = np.argsort(-np.where(val, c26, 0).ravel())[:10]; J["migliori_2026_senno_di_poi"] = [V(*map(int, np.unravel_index(i, c26.shape))) for i in o]; J["anno_per_anno"] = {}
    for q, A in enumerate(range(2022, 2027)):
        na = X[..., 24:24 + 9][..., :A - 2018].sum(-1) / (A - 2018); t = np.where((na >= 10) & (na <= 60), X[..., 19 + q], -9); k = np.unravel_index(t.argmax(), t.shape); J["anno_per_anno"][A] = dict(nome=M.nome(k[0], M.FIL[k[2]], M.USC[k[1]]), n=int(X[k][24 + A - 2018]), R_tot=round(float(X[k][10 + A - 2018]), 2))
    G["F"] = F + [BASE]; 
    with Pool(4) as p: Q = dict(p.imap_unordered(moneta, ALT, chunksize=1))
    M.estendi(); z = G["z"] = M.h.Mon("BTC"); E = M.eventi(z); B = [righe(z, E, c) for c in G["F"]]
    with Pool(4) as p: K = np.array(p.map(caso, range(60), chunksize=3))
    J["finaliste"] = []
    for i, c in enumerate(G["F"]):
        t = B[i]; k = t["y"] <= 2025; tv = float(M.h.tsett(t["r"][k] / t["R"][k], t["w"][k])); r = np.concatenate([Q[a][i]["r"] / Q[a][i]["R"] for a in ALT]); w = np.concatenate([Q[a][i]["w"] for a in ALT]); J["finaliste"].append(dict(nome=("" if i < len(F) else "INFRADAY (com'è) ") + M.nome(c[0], M.FIL[c[2]], M.USC[c[1]]), t=round(tv, 2), p_caso=round((1 + float((K[:, i] >= tv).sum())) / 61, 3), anni={int(A): [int((t["y"] == A).sum()), round(100 * float(t["r"][t["y"] == A].sum()), 1)] for A in range(2018, 2027)}, **{f"{a}-{b}": sunto(t, a, b) for a, b in ((2018, 2026), (2018, 2025), (2025, 2026), (2026, 2026))}, altre=dict(R=round(float(r.mean()), 3), t=round(float(M.h.tsett(r, w)), 2), R26=round(float(np.concatenate([(Q[a][i]["r"] / Q[a][i]["R"])[Q[a][i]["y"] == 2026] for a in ALT]).mean()), 3), utili=sum(sunto(Q[a][i])["fine"] > 6e4 for a in ALT))))
    np.save(M.Q / "cache/righe.npy", np.array([B, int(z.g0.value // 60_000_000_000)], dtype=object), allow_pickle=True); json.dump(J, open(M.Q / "esiti.json", "w"), indent=1, ensure_ascii=False)
    for a, b in J.items(): print(a, *(b if isinstance(b, list) else [b]), sep="\n   ")
