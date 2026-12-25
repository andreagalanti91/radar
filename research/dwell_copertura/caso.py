"""La regola scelta DOPO aver visto i numeri (tocco dopo corsa 3%, stop 1,5%, obiettivo 2%): quanto viene dal livello e quanto dalla corsa? Livelli spostati a caso."""
import sys, numpy as np, h, m
from multiprocessing import Pool
V = (0, 1, 1, 0, 1, 2)
def f(a):
    X = m.Min(a[0]); return [(lambda t: (t["r"].mean(), h.conto(t, 9, 2)["fine"], len(t["r"])))(h.opera(X, V, seme=s)) for s in a[1]]
if __name__ == "__main__":
    for sy in ("BTC", "ETH"):
        t = h.opera(m.Min(sy), V); r = t["r"]; Z = np.array(sum(Pool(3).map(f, [(sy, range(5000 + i, 5120, 3)) for i in range(3)]), [])); print(sy, m.st(h.conto(t, 9, 2)), f"media {r.mean()*1e4:.1f} pb; a caso {Z[:,0].mean()*1e4:.1f} pb, conto mediano a caso {np.median(Z[:,1]):.0f}, a caso in utile {np.mean(Z[:,1]>1e4)*100:.0f}%, p {(1+(Z[:,0]>=r.mean()).sum())/(len(Z)+1):.3f}")
        for y in range(2018, 2027): M = t["anno"] == y; q = .01 / .0159; print("   ", y, M.sum(), f"vinte {np.mean(r[M]>0)*100:.0f}% {100*(np.prod(1+q*r[M])-1):+.1f}%", end=";")
        print(); print("   costo doppio:", round(1e4 * np.prod(1 + .01 / .0159 * (r - .0007))))
