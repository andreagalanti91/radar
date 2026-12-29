"""Descrittivo, a posteriori: soli tocchi forti con +100 $ e stop; costi annui; esito medio con le regole originali."""
import pickle, json, numpy as np, giorno as Z, u as U
B = Z.B
b, R, E = pickle.load(open(U.K / "Q.pkl", "rb")); import sys; sys.path.insert(0, str(U.R_ / "dwell_predittore")); import pr; t = pickle.load(open(pr.K / "TB.pkl", "rb"))["BTC"]; e, d = b.tocchi(t["A"].astype(int) - b.t0 + 1, t["x"][:, 1], t["grado"] == 2); r, M = b.esiti(e, d); A = (b.y >= 2018) & (b.y <= 2022); B = (b.y >= 2023) & (b.d < "2026-12-25"); O = {}
for i, N in enumerate(Z.N_):
    for j, X in enumerate(Z.PE): x, y = (Z.riga(b, r[:, i, j], M[:, i, j], k) for k in (A, B)); O[f"{N:.0f}/{X:.0f}"] = (x, y); print(f"forti {N/1e3:.0f}k -{X:.0f}: 2018-22 op {x['op']} {x['al_giorno']:+.2f} $/g t {x['t']:+.1f} calo {x['calo']:.0f} | 2023-26 op {y['op']} vinti {100*y['vinti']:.0f}% a +100 {100*y['centrati']:.0f}% {y['al_giorno']:+.2f} $/g t {y['t']:+.1f} calo {y['calo']:.0f}")
json.dump(O, open(U.Q / "giornaliera_forti.json", "w"), indent=1)
F = pickle.load(open(U.K / "F.pkl", "rb"))
for a in ("swing 4h", "swing 1h", "Infraday"): o = F[a]["orig"]; k = U.anno(o["e"], b.t0) >= 2023; g = 67 * o["r"][k] / o["S"][k]; print(a, "a 67 $ di rischio: vincita media", round(g[g > 0].mean()), "perdita media", round(g[g <= 0].mean()), "ore mediane", round(float(np.median((o["x"] - o["e"])[k])) / 60, 1))
print("costi annui di una operazione al giorno:", {f"{N:.0f}": round(N * .0014 * 365) for N in Z.N_}); x = np.load(U.R_ / "dwell_strategia2/cache/BTCUSDT_1m.npz"); print("minuti", b.n * 1440, b.d[0], b.d[-1], "mancanti", int(np.isnan(x["x"][:, 3]).sum()))
