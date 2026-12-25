"""La regola congelata, addestrata su BTC ed ETH, sulle altre quattro monete."""
import numpy as np, v, m
v.PASSO.update(BNB=10., SOL=10., XRP=.1, LTC=10.); T = {s: v.tocchi(m.Min(s), s) for s in ("BTC", "ETH")}; tot = []
for s in ("BNB", "SOL", "XRP", "LTC"):
    t = v.tocchi(m.Min(s), s); fuori = {**t, "yx": {1: np.full(len(t["e"]), 9999)}}   # mai nell'addestramento
    I = v.impara({**T, s: fuori}, 0, 1); O = v.opera({s: t}, {s: I[s]}, 1, 1); tot.append(O); L = O[:, 3] > 0
    print(s, m.st(v.conto(O)), f"| media {O[:,5].mean()*1e4:+.1f} pb | long {O[L,5].mean()*1e4:+.1f} ({L.sum()}) short {O[~L,5].mean()*1e4:+.1f} ({(~L).sum()})", flush=True)
import json; json.dump([(s, len(O), float((O[:,5]>0).mean()), float(v.conto(O)["fine"])) for s, O in zip(("BNB","SOL","XRP","LTC"), tot)], open(v.Q / "cache/altre.json", "w"))
A = np.concatenate(tot); L = A[:, 3] > 0; print("insieme", len(A), f"media {A[:,5].mean()*1e4:+.1f} pb long {A[L,5].mean()*1e4:+.1f} short {A[~L,5].mean()*1e4:+.1f}")
