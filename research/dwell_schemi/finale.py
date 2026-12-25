"""Numeri finali: media di 10 modelli con candele a 15 minuti (come dal vivo)."""
import pickle, numpy as np, h
T, D, P = (pickle.load(open(f"cache/{k}.pkl", "rb")) for k in "TDP"); g = np.random.default_rng(1); V = {}
for a, (f, _) in D.items(): V[a] = np.full(len(T[a]["y"]), np.nan); V[a][f] = P[a][1].mean(0)
pickle.dump(V, open("cache/VV.pkl", "wb"))
def rim(mon, N=10000):
    ve, m, n = 0, np.zeros(N), 0
    for a in mon:
        t = T[a]
        for y in h.ANNI:
            i = D[a][0][t["y"][D[a][0]] == y]; k = V[a][i] > 0; R = t["R"][i]; ve += R[k].sum(); n += k.sum()
            if k.any(): m += np.array([R[g.permutation(len(R))[:k.sum()]].sum() for _ in range(N)])
    return ve / n, m.mean() / n, (1 + (m >= ve).sum()) / (N + 1)
if __name__ == "__main__":
    for nn, mon in (("BTC", ["BTC"]), ("altre cinque", list(T)[1:]), ("tutte", list(T))): print(nn, "confermati %+.3fR, a caso fra i forti %+.3fR, p %.4f" % rim(mon, 3000))
    ca = np.loadtxt("cache/caso.txt"); 
    for nn, x in (("un modello, seme 0", .381), ("media 10 modelli al minuto", .226), ("media 10 modelli 15 minuti", .151)): print("livelli a caso", len(ca), nn, x, "p", round((1 + (ca[:, 2] >= x).sum()) / (len(ca) + 1), 3))
    print("a caso: confermati", ca[:, 2].mean().round(3), "forti", ca[:, 4].mean().round(3), "massimo", ca[:, 2].max().round(3), "| vero forte", .13, "p forte", round((1 + (ca[:, 4] >= T["BTC"]["R"][D["BTC"][0]].mean()).sum()) / (len(ca) + 1), 3))
    x = np.concatenate([V[a][D[a][0]] for a in T]); R = np.concatenate([T[a]["R"][D[a][0]] for a in T]); q = np.quantile(x, np.linspace(0, 1, 6)); print("quinti di voto, sei monete:", [round(R[(x >= q[i]) & (x <= q[i + 1])].mean(), 3) for i in range(5)])
