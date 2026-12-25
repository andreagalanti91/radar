import pickle, sys, numpy as np, d, o; from math import erf, sqrt; from concurrent.futures import ProcessPoolExecutor
PERIODI = ((2018, 2020), (2021, 2026), (2018, 2026)); fra = lambda t, a, b: o.taglia(t, (t["anno"] >= a) & (t["anno"] <= b))
def uno(a): return a, d.una(d.Mon(a))
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex: X = dict(ex.map(uno, ("BTC", "ETH")))
    pickle.dump(X, open(d.Q / "cache/ops.pkl", "wb")); O = d.insieme(X["BTC"], X["ETH"]); R = o.impara(O)
    print("TUTTE le varianti, 2018-26, conto unico BTC+ETH 60.000 $, rischio 0,5%"); C = {k: o.conto(fra(t, 2018, 2026)) for k, t in O.items()}
    for f in d.GRI:
        q = [C[f, v] for v in d.GRI[f]]; b = max(d.GRI[f], key=lambda v: C[f, v]["fine"]); x = O[f, b]
        print(f"{f} {d.NOMI[f]:22s} varianti in utile {sum(c['fine'] > 6e4 for c in q)}/{len(q)} | conto mediano {np.median([c['fine'] for c in q]):6.0f} | migliore {b} {C[f,b]['fine']:6.0f} op {C[f,b]['n']} vinte {C[f,b]['wr']*100:.0f}% calo {C[f,b]['dd']*100:.1f}% PF {C[f,b]['pf']:.2f} | BTC {o.conto(fra(X['BTC'][f,b],2018,2026))['fine']:.0f} ETH {o.conto(fra(X['ETH'][f,b],2018,2026))['fine']:.0f} | 2018-20 {o.conto(fra(x,2018,2020))['fine']:.0f} 2021-26 {o.conto(fra(x,2021,2026))['fine']:.0f}")
    print("\nIMPARATO DAL SOLO PASSATO, 2021-26"); L = {d.NOMI[f]: t for f, (t, _) in R.items()}; L["insieme"] = o.unisci([t for t in L.values() if len(t["e"])]); S = {n: o.stat(t) for n, t in L.items()}; p = {n: (1 - .5 * (1 + erf(s[1] / sqrt(2)))) if s[2] >= 5 else 1. for n, s in S.items()}; mx = 0; H = {}
    for i, n in enumerate(sorted(p, key=p.get)): mx = max(mx, min(1, p[n] * (9 - i))); H[n] = mx
    for n, t in L.items():
        c = o.conto(t); u = S[n]; y = c["anni"]; ok = c["fine"] > 6e4 and H[n] < .05 and c["dd"] <= .1 and sum(z > 0 for z in y.values()) >= 4
        print(f"{n:22s} {c['fine']:6.0f} op {c['n']:4d} vinte {c['wr']*100:3.0f}% calo {c['dd']*100:4.1f}% PF {c['pf']:.2f} media {u[0]:+.3f} t {u[1]:+.2f} p {p[n]:.3f} Holm {H[n]:.3f} anni", " ".join(f"{a}:{100*z:+.1f}" for a, z in y.items()), "AMMESSA (manca il caso)" if ok else "")
    for f, (_, c) in R.items(): print(f, d.NOMI[f], [(y, v, round(float(t), 1)) for y, v, t in c])
