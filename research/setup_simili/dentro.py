"""Anni, calo dimezzando il rischio, costi doppi per le regole in utile; p con Holm su 6."""
import json, numpy as np, s
B = dict((tuple(k), v) for k, v in np.load(s.Q / "cache/ops.npy", allow_pickle=True)); T = json.load(open(s.Q / "cache/ris.json")); ps = sorted((v["p"], k) for k, v in T.items()); h = 0
for i, (p, k) in enumerate(ps): h = max(h, min(1, p * (6 - i))); T[k]["holm"] = h; print(k, "p", round(p, 3), "Holm", round(h, 3))
json.dump(T, open(s.Q / "cache/ris.json", "w"))
for (no, x), O in B.items():
    x = float(x); S = s.SET[no][0]; c = s.conto(O, S)
    if c["fine"] <= 1e4: continue
    an = " ".join(f"{int(y)}:{(s.conto(O[O[:,6]==y],S)['fine']/1e4-1)*100:+.0f}%" for y in np.unique(O[:, 6])); d = O.copy(); d[:, 4] -= np.where(O[:, 7] == 2, .0009, .0014); r5 = s.conto(O, S, .005); dd = s.conto(d, S); print(no, x, an, f"| rischio 0,5%: {r5['fine']:.0f} calo {r5['dd']*100:.1f}% | costi doppi {dd['fine']:.0f} PF {dd['pf']:.2f}")
