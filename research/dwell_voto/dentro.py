"""Dentro la regola «lineare | obiettivo 2% | migliore 10%»: anni, lati, pesi, costi doppi, rischio per stare nel calo 10%."""
import numpy as np, v, m
W = dict((tuple(k), o) for k, o in np.load(v.Q / "cache/ops.npy", allow_pickle=True)); M = {s: m.Min(s) for s in ("BTC", "ETH")}; T = {s: v.tocchi(B, s) for s, B in M.items()}
O = W[(0, 1, 1)]; g = lambda q: f"{len(q):3d} op vinte {(q[:,5]>0).mean()*100:3.0f}% media {q[:,5].mean()*1e4:+6.1f} pb"
for a in range(2021, 2027): q = O[O[:, 8] == a]; print(a, g(q), "conto", round((v.conto(q)["fine"] / 1e4 - 1) * 100, 1), "%")
for no, z in (("short", O[:, 3] < 0), ("long", O[:, 3] > 0), ("BTC", O[:, 2] == 0), ("ETH", O[:, 2] == 1)): print(no, g(O[z]))
d = O.copy(); d[:, 5] -= np.where(d[:, 5] > .015, .0004, .0009); print("costi doppi", m.st(v.conto(d)))
for r in (.005, .0075, .01, .0125): print("rischio", r, m.st(v.conto(O, rischio=r)))
r = O[:, 5]; b = np.random.default_rng(1); k = [r[(b.integers(0, len(r), len(r) // 10 + 1)[:, None] + np.arange(10)).ravel() % len(r)][:len(r)].mean() for _ in range(5000)]; print("media", r.mean() * 1e4, "intervallo 90%", np.percentile(k, [5, 95]) * 1e4)
X, y = (np.concatenate([t[c] for t in T.values()]) for c in ("X", "y")); R = np.concatenate([t["esi"][1][:, 0] for t in T.values()])
for A in (2021, 2024, 2027):
    z = (y >= 2018) & (y < A); lo, hi = np.percentile(X[z], [1, 99], axis=0); x = np.clip(X[z], lo, hi); f = v.Ridge(alpha=100.).fit((x - x.mean(0)) / x.std(0), np.clip(R[z], -.03, .06)); print(A, " ".join(f"{n} {c*1e4:+.1f};" for n, c in sorted(zip(v.NOMI, f.coef_), key=lambda q: -abs(q[1]))[:9]))
