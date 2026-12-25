import sys, json, itertools, numpy as np, q; from concurrent.futures import ProcessPoolExecutor
def uno(a):
    z = q.Mon(a); V = [()] + [(i,) for i in q.MOD]; return a, {v: z.opera(v, 2018, 2022) for v in V}
if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex: R = dict(ex.map(uno, q.MON))
    print("SCELTA 2018-22, media in R (rischio = 1), t per settimana, bp, operazioni | conto da 10.000 per moneta", " ".join(q.MON)); X = {}
    for v in R["BTC"]:
        L = [R[a][v] for a in q.MON]; u = q.insieme(L); X[v] = u; print(f"{q.nome(v):28s} {u[0]:+.3f} t {u[1]:+.2f} {u[2]:+6.1f} pb {u[3]:5d} |", " ".join(f"{q.conto(t,5)['fine']:6.0f}" for t in L), f"| BTC calo {q.conto(L[0],5)['dd']*100:.1f}%")
    b = X[()]; F = sorted((v for v in X if v and X[v][0] > max(0, b[0])), key=lambda v: -X[v][1])[:3]; F = F + [tuple(sorted(x + y)) for x, y in itertools.combinations(F, 2)] + ([tuple(sorted(F[0] + F[1] + F[2]))] if len(F) == 3 else [])
    json.dump(F, open(q.Q / "finaliste.json", "w")); print("finaliste:", [q.nome(v) for v in F])
