"""p di ogni regola contro 40 serie di livelli finti con la stessa procedura; Holm su 8."""
import json, numpy as np, v
W = dict((tuple(k), o) for k, o in np.load(v.Q / "cache/ops.npy", allow_pickle=True)); C = [json.loads(l) for j in range(4) for l in open(v.Q / f"cache/caso_{j}.txt")]; R = []
for x in v.VAR:
    u = W[x][:, 5].mean() * 1e4; c = np.array([z[str(x)] for z in C]); R.append((x, u, c, (1 + (c[:, 0] >= u).sum()) / (1 + len(C))))
o = np.argsort([z[3] for z in R]); h = np.maximum.accumulate([min(1, R[i][3] * (8 - k)) for k, i in enumerate(o)]); H = dict(zip(o, h)); out = {}
for i, (x, u, c, p) in enumerate(R): print(f"{v.nome(x):42s} media {u:+5.1f} | a caso {c[:,0].mean():+5.1f} (max {c[:,0].max():+.1f}) p {p:.3f} Holm {H[i]:.2f} | conto a caso mediano {np.median(c[:,1]):.0f}, in utile {(c[:,1]>1e4).mean()*100:.0f}%"); out[str(x)] = dict(p=p, holm=float(H[i]), caso=float(c[:, 0].mean()), utili=float((c[:, 1] > 1e4).mean()))
best = [max(float(z[str(x)][1]) for x in v.VAR) for z in C]; print("migliore delle 8 a caso ≥ 13.581 $:", np.mean(np.array(best) >= 13581)); json.dump(out, open(v.Q / "cache/p.json", "w"))
