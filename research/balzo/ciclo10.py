"""Ciclo 10 (PREREG-2.md): compra lo strappo in salita, tieni 4 ore."""
import numpy as np, pandas as pd, bal as B, ciclo2 as C, ciclo6 as C6, ciclo9 as C9
from concurrent.futures import ProcessPoolExecutor as PP


def uno(m):
    B.carica = C9.carica; C.W = (5,); P = C.dati(m); a, t, f = P["a"], P["t"], P["f"]; S = C6.punti(P, 5, .5, 30, 1); y = C6.tara(S, a, t, 2); o = []
    for p, x0, x1 in (("fino al 2023", a, t), ("dal 2024", t, f)):
        for x in C.primi(np.flatnonzero(S[x0:x1] >= y) + x0): o.append((m, p, P["i"][x], np.exp(P["lc"][x + 241] - P["lc"][x + 1]) - 1))
    return o


if __name__ == "__main__":
    with PP(4) as ex: V = pd.DataFrame([x for r in ex.map(uno, C9.TUTTE + C.MM) for x in r], columns=["m", "p", "t", "r"])
    V["me"] = V.t.dt.strftime("%Y-%m"); q = V.m.isin(C.MM); rg = np.random.default_rng(2)
    for n, k in (("A 28 monete fino al 2023", ~q & (V.p == "fino al 2023")), ("B BTC ETH SOL ZEC, tutto", q), ("  di cui fino al 2023", q & (V.p == "fino al 2023")), ("  di cui dal 2024", q & (V.p == "dal 2024")), ("  solo BTC", V.m == "BTC"), ("28 monete dal 2024 (origine, non prova)", ~q & (V.p == "dal 2024"))):
        v = V[k]; G = v.groupby("me").r.agg(["sum", "size"]).to_numpy(float); b = G[rg.integers(0, len(G), (10000, len(G)))].sum(1); b = b[:, 0] / b[:, 1]; print(f"{n}: {len(v)} operazioni, lordo {100*v.r.mean():+.2f}%, netto {100*v.r.mean()-.15:+.2f}%, costi doppi {100*v.r.mean()-.3:+.2f}%, mediana lorda {100*v.r.median():+.2f}%, in utile {100*(v.r>.0015).mean():.0f}%, p {(b <= .0015).mean():.3f}")
