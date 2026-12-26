import pickle, sys, numpy as np, r, h; from concurrent.futures import ProcessPoolExecutor
ST = ("1,5%", "misura"); COR = "abcdefg"
def carica(a): return a, r.forti(h.Mon(a))
def vai(a):
    z = h.Mon(a); F = r.forti(z); return a, {(s, c): r.corri(z, F, s, c) for s in ST for c in ("", *COR)}, F
def media(D, k, mon, da, a): x = [(t["R"][q], t["w"][q]) for t in (D[m][k] for m in mon) for q in [(t["y"] >= da) & (t["y"] <= a)]]; R = np.concatenate([u for u, _ in x]); return R.mean(), h.tsett(R, np.concatenate([w for _, w in x])), len(R)
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: O = list(ex.map(vai, r.MON))
    D = {a: d for a, d, _ in O}; pickle.dump({a: (d, F) for a, d, F in O}, open("cache/D.pkl", "wb"))
    print("A. Tocchi forti, piano online, operazioni una per volta")
    for nome, mon in (("BTC", ["BTC"]), ("sei monete", r.MON)):
        t = {k: np.concatenate([D[m]["1,5%", ""][k] for m in mon]) for k in ("R", "r", "d", "gp", "y")}; f = lambda q: f"{q.sum():4d} op {100*(t['r'][q] > 0).mean():3.0f}% vinte {t['R'][q].mean():+.3f}R"
        print(nome, "| tutti", f(t["R"] > -9), "| long", f(t["d"] > 0), "| short", f(t["d"] < 0))
        for a, b in ((0, .75), (.75, 1), (1, 1.5), (1.5, 2.5), (2.5, 9)): q = (t["gp"] >= a) & (t["gp"] < b); print(f"   G/P {a}-{b}: {f(q)} | serve {100/(1+t['gp'][q].mean()):.0f}%")
        F = [o[2] for o in O if o[0] in mon]; de = np.concatenate([[(((v / l - 1) * -d > 1e-6) & ((v / l - 1) * -d <= .015)).sum() for v, l, d in zip(x["lv"], x["l"], x["d"])] for x in F]); ii = []; b = 0
        for x, m in zip(F, mon): ii.append(D[m]["1,5%", ""]["i"] + b); b += len(x["e"])
        q = de[np.concatenate(ii)] > 0; print("   altri livelli dentro lo stop:", f(q), "| nessuno:", f(~q)); vo = np.concatenate([x["vo"] for x in F])[np.concatenate(ii)]
        for a, b in ((0, .025), (.025, .035), (.035, .05), (.05, 1)): q = (vo >= a) & (vo < b); print(f"   volatilità {100*a:.1f}-{100*b:.1f}%: {f(q)}")
    print("\nB. Scelta 2018-22 (media R sei monete, t; BTC)"); B = {s: (media(D, (s, ""), r.MON, 2018, 2022)[0], media(D, (s, ""), ["BTC"], 2018, 2022)[0]) for s in ST}; te = []; TT = {}
    for c in ("", *COR):
        g = []
        for s in ST: x, tt, n = media(D, (s, c), r.MON, 2018, 2022); b, _, nb = media(D, (s, c), ["BTC"], 2018, 2022); g.append(x > B[s][0] and b > B[s][1]); TT[s, c] = tt; print(f"  {s:7s} {c or 'base':4s} {x:+.3f} t {tt:+.1f} n {n} | BTC {b:+.3f} n {nb}", end="")
        print("  tenuta" if c and all(g) else ""); te += [c] if c and all(g) else []
    print("tenute:", te); pickle.dump((te, TT), open("cache/scelta.pkl", "wb"))
