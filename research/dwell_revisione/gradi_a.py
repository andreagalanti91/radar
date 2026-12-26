"""Correzione a (obiettivo 0,1% prima del livello) sul piano a uno e a tre ordini, per grado, BTC e sei monete; più coerenza lungo il percorso."""
import pickle, numpy as np, r, h; from concurrent.futures import ProcessPoolExecutor
def vai(a):
    z = h.Mon(a); t = pickle.load(open(r.Q.parent / "dwell_schemi/cache/T.pkl", "rb"))[a]; x = t["x"]; xa = x.copy(); xa[:, 4] = np.where(x[:, 4] > 0, x[:, 4] * (1 - x[:, 1] * .001), 0); fo = h.forte(t); me = ~fo & (t["X"][:, 2] >= .03); G = {"forte": fo, "medio": me, "debole": ~fo & ~me}; o = {}
    for sc, pi in (("1 ordine", h.UNI), ("3 ordini", h.SCA)):
        R = h.s.rischio(pi[0], pi[1])
        for n, y in (("online", x), ("a", xa)):
            t["q"] = h.grezzi(z, y, pi)
            for g, k in G.items(): f, c = h.conto(t, k, 2018, 2026, "q", R); yy = t["y"][f]; q = t["q"][f, 0] / R; o[sc, g, n] = (c["n"], c["vinte"], c["fine"], c["dd"], q[yy <= 2022], q[yy > 2022])
    return a, o
if __name__ == "__main__":
    with ProcessPoolExecutor(1) as ex: O = dict(ex.map(vai, r.MON))
    for k in O["BTC"]:
        b = O["BTC"][k]; s = [np.concatenate([O[a][k][i] for a in O]).mean() for i in (4, 5)]; print(f"{k[1]:7s}{k[0]:9s}{k[2]:7s} BTC {b[0]:5d} op {100*b[1]:3.0f}% vinte {b[2]:7.0f} calo {100*b[3]:4.1f}% | media R BTC {b[4].mean():+.3f}/{b[5].mean():+.3f} sei monete {s[0]:+.3f}/{s[1]:+.3f}")
