import pickle, numpy as np, b as B, pr as p
D = pickle.load(open(B.K / "D.pkl", "rb")); t = D["BTC"]; q = t["O"]["1.5", "liv"]; rng = np.random.default_rng(1)
def ic(R, w):
    u, i = np.unique(w, return_inverse=True); s = np.bincount(i, R); n = np.bincount(i); k = rng.integers(0, len(u), (4000, len(u))); m = s[k].sum(1) / n[k].sum(1); return np.quantile(m, (.05, .95)), (m <= 0).mean()
for n, k in (("2018-25", t["y"] < 2026), ("2018-22", t["y"] < 2023), ("2023-26", t["y"] >= 2023), ("2024-26", t["y"] >= 2024), ("2025-26", t["y"] >= 2025), ("2026", t["y"] == 2026), ("tutto", t["y"] > 0)):
    R = q["R"][k]; i, pp = ic(R, t["w"][k]); print(f"{n:8s} casi {len(R):4d} media {R.mean():+.3f} IC90 [{i[0]:+.2f} {i[1]:+.2f}] P(<=0) {pp:.2f}")
T = pickle.load(open(p.K / "TB.pkl", "rb"))["BTC"]
for g, s in ((2, "forti"), (1, "medi"), (0, "deboli")):
    u = p.opera(T, T["grado"] == g); print(s, [(int(y), int((u["y"] == y).sum()), round((u["r"][u["y"] == y] > 0).mean() * 100), round(u["r"][u["y"] == y].sum() * 100, 1), round(p.r.conto(u, y, y)["fine"])) for y in range(2018, 2027)], round(p.r.conto(u)["fine"]))
u = p.opera(T, T["grado"] >= 0); k = u["y"] == 2026; print("tutti insieme, una alla volta", k.sum(), (u["r"][k] > 0).mean(), u["r"][k].sum() * 100, p.r.conto(u, 2026, 2026))
