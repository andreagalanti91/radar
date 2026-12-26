"""Finaliste: stop scelto sul 2018-22 (media sei monete), verifica 2023-26, livelli a caso."""
import pickle, sys, time, numpy as np, r, h; from concurrent.futures import ProcessPoolExecutor; from scelta_dw import media, ST
FIN = ("f", "afg", "a")
def uno(a):
    z = h.Mon(a); F = r.forti(z); return a, {(s, c): r.corri(z, F, s, c) for s in ST for c in ("", *FIN, "af", "ag")}
def caso(k):
    a, semi, K = k; z = h.Mon(a); o = []
    for s in semi:
        F = r.forti(z, s); z.tt.clear(); u = []
        for kk in K:
            t = r.corri(z, F, *kk); q = t["y"] >= 2023; u += [t["R"][q].sum(), q.sum(), t["R"][~q].sum(), (~q).sum()]
        o.append([s, *u])
    return a, o
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: D = dict(ex.map(uno, r.MON))
    pickle.dump(D, open("cache/V.pkl", "wb")); K = []
    for c in FIN: s = max(ST, key=lambda s: media(D, (s, c), r.MON, 2018, 2022)[0]); K.append((s, c))
    print("finaliste:", K); n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; t0 = time.time(); J = [(a, range(1 + i, n + 1, 4), K) for a in r.MON for i in range(4)]
    f = r.Q / "cache/caso.pkl"
    if not f.exists() or n != 200:
        Z = {}
        with ProcessPoolExecutor(4) as ex:
            for a, o in ex.map(caso, J): Z.setdefault(a, []).extend(o)
        Z = {a: np.array(sorted(o)) for a, o in Z.items()}; print("secondi", round(time.time() - t0)); n == 200 and pickle.dump(Z, open(f, "wb"))
    else: Z = pickle.load(open(f, "rb"))
    p = []
    for j, k in enumerate(K):
        base = media(D, (k[0], ""), r.MON, 2023, 2026)[0]; x, t, m = media(D, k, r.MON, 2023, 2026); c = sum(Z[a][:, 1 + 4 * j] for a in r.MON) / sum(Z[a][:, 2 + 4 * j] for a in r.MON); C = {a: r.conto(D[a][k], 2023) for a in r.MON}; p.append((1 + (c >= x).sum()) / (len(c) + 1)); cb = Z["BTC"][:, 1 + 4 * j] / Z["BTC"][:, 2 + 4 * j]; xb = media(D, k, ["BTC"], 2023, 2026)[0]
        print(k, f"2023-26 sei monete {x:+.3f}R t {t:+.1f} n {m} | base stesso stop {base:+.3f} | a caso {c.mean():+.3f} p {p[-1]:.3f} | BTC {xb:+.3f} a caso {cb.mean():+.3f} p {(1 + (cb >= xb).sum()) / (len(cb) + 1):.3f}"); print("    conti 2023-26", {a: (v["n"], round(v["fine"]), f"{100*v['dd']:.1f}%") for a, v in C.items()}, "in utile", sum(v["fine"] > 6e4 for v in C.values()))
    o = np.argsort(p); q = 0
    for i, j in enumerate(o): q = max(q, min(1, p[j] * (len(p) - i))); print("Holm", K[j], round(q, 3))
    for s in ST:
        for c in ("", "a", "f", "af", "ag", "afg"): z = r.conto(D["BTC"][s, c]); print(f"BTC 2018-26 {s:7s}{c or 'base':5s}", z["n"], f"{100*z['vinte']:.0f}% {z['fine']:.0f} calo {100*z['dd']:.1f}% PF {z['pf']:.2f} R {z['R']:+.3f}", [round(r.conto(D["BTC"][s, c], y, y)["fine"] - 6e4) for y in range(2018, 2027)])
