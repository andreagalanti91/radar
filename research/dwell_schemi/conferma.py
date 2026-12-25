"""Aggiunta 1: prove su «forte confermato»."""
import pickle, sys, numpy as np, h, q; from concurrent.futures import ProcessPoolExecutor
def falso(k):
    T = {a: h.archivio(h.Mon(a), seme=5000 + k) for a in q.MON}; t = T["BTC"]; v = h.voto(T); f = h.forte(t) & (t["y"] >= 2021); c = f & (v > 0); return k, c.sum(), t["R"][c].mean() if c.any() else 0, h.conto(t, c)[1]["fine"], t["R"][f].mean()
if __name__ == "__main__":
    if sys.argv[1:] == ["caso"]:
        with ProcessPoolExecutor(4) as ex:
            with open("cache/caso.txt", "w") as o:
                for r in ex.map(falso, range(40)): print(*r, file=o, flush=True)
        sys.exit()
    T = pickle.load(open("cache/T.pkl", "rb")); V = {}
    with ProcessPoolExecutor(4) as ex: W = {a: ex.submit(h.voto, T, a) for a in q.MON}; SE = [ex.submit(h.voto, T, "BTC", h.ANNI, z) for z in range(1, 11)]; SB = ex.submit(h.voto, T, "BTC", h.ANNI, 0, ("BTC",)); V = {a: f.result() for a, f in W.items()}; SE = [f.result() for f in SE]; SB = SB.result()
    pickle.dump(V, open("cache/V.pkl", "wb")); t = T["BTC"]; f = h.forte(t) & (t["y"] >= 2021); c = f & (V["BTC"] > 0); r = lambda k, t=t: f"n {k.sum()} vinte {100*(t['o'][k,0]>0).mean():.0f}% media {t['R'][k].mean():+.3f}R t {h.tsett(t['R'][k], t['w'][k]):+.1f}"; print("BTC confermati", r(c), "| non confermati", r(f & ~c))
    g = np.random.default_rng(0); m = np.zeros(10000)
    for y in h.ANNI:
        i = np.nonzero(f & (t["y"] == y))[0]; n = (c[i]).sum()
        for j in range(10000): m[j] += t["R"][g.permutation(i)[:n]].sum()
    m /= c.sum(); print("1. voti rimescolati p", (1 + (m >= t["R"][c].mean()).sum()) / 10001)
    print("3. altre monete"); A, B = [], []
    for a in q.MON[1:]: x = T[a]; fa = h.forte(x) & (x["y"] >= 2021); ca = fa & (V[a] > 0); A.append(x["R"][ca]); B.append(x["R"][fa & ~ca]); print("  ", a, "confermati", r(ca, x), "| no", r(fa & ~ca, x), "| conto", round(h.conto(x, ca)[1]["fine"]), f"calo {100*h.conto(x, ca)[1]['dd']:.1f}%")
    print("   insieme", np.concatenate(A).mean().round(3), "contro", np.concatenate(B).mean().round(3)); u = lambda k: (lambda c: f"{c['fine']:.0f} calo {100*c['dd']:.1f}% n {c['n']} vinte {100*c['vinte']:.0f}% PF {c['pf']:.2f}")(h.conto(t, k)[1])
    print("4. semi", [round(h.conto(t, f & (v > 0))[1]["fine"]) for v in SE], [int((f & (v > 0)).sum()) for v in SE]); print("   senza BTC", u(f & (SB > 0))); d = dict(t); d["o"] = t["o"].copy(); d["o"][:, 0] -= .0002 + np.where(t["o"][:, 3] == 2, .0002, .0007); print("   costi doppi", h.conto(d, c)[1]); print("anni", [(y, round(h.conto(t, c, y, y)[1]["fine"] - 6e4), h.conto(t, c, y, y)[1]["n"]) for y in h.ANNI], "long/short", r(c & (t["x"][:, 1] > 0)), "|", r(c & (t["x"][:, 1] < 0)))
