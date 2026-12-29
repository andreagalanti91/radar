"""Le 15 regole di giornata solo su BTC (Addendum 1): scelta 2018-21, prova 2022-26."""
import json, numpy as np, g as G; from statistics import NormalDist
z = G.M("BTC"); D = {v: z.serie(*v) for v in G.VAR}; a, b = z.y <= 2021, z.y >= 2022; O = {}
for v in G.VAR: s, q = G.stat(z, D[v], a), G.stat(z, D[v], b); O[f"{v[0]} {v[1]}"] = (s, q); print(f"{v[0]+' '+str(v[1]):24s} 2017-21 op {s['op']:5d} lordo {1e4*s['lordo']:+6.1f} netto {1e4*s['netto']:+6.1f} pb t {s['t']:+.2f} | 2022-26 op {q['op']:5d} vinti {100*q['vinti']:.0f}% lordo {1e4*q['lordo']:+6.1f} netto {1e4*q['netto']:+6.1f} t {q['t']:+.2f}")
fam = dict.fromkeys(v[0] for v in G.VAR); fin = [max((v for v in G.VAR if v[0] == f), key=lambda v: O[f"{v[0]} {v[1]}"][0]["t"]) for f in fam]; fin = [v for v in fin if O[f"{v[0]} {v[1]}"][0]["t"] > 1]; print("finaliste", fin); json.dump(dict(tab=O, finaliste=fin), open(G.Q / "giornata_btc.json", "w"), indent=1)
