"""Controlli dopo la verifica (non cambiano il verdetto)."""
import sys, numpy as np, q; from concurrent.futures import ProcessPoolExecutor
V = [(), (3,), (3, 12)]; PER = ((2018, 2022), (2023, 2026), (2018, 2026)); clip = np.clip
def costi(t): return dict(t, r=t["r"] - np.where(t["mot"] == 2, .0004, .0009))
def uno(a):
    z = q.Mon(a); R = {(v, p): z.opera(v, *p) for v in V for p in PER}; vic = {}
    for k in (.35, .5, .65, .8, 1.0):
        o = z.sg.copy(); z.sg = o * k / .5; t = z.opera((3,), 2018, 2026); vic[k] = [dict(t, **{c: t[c][m] for c in ("e", "s", "p", "r", "x", "peg", "mot", "S", "T", "anno", "w")}) for m in (t["anno"] < 2023, t["anno"] >= 2023)]; z.sg = o
    P = {v: [] for v in V}
    if len(sys.argv) > 1:
        for k in range(int(sys.argv[1])):
            for v in V: t = z.opera(v, 2023, 2026, 50000 + k); P[v].append(((t["r"] / (t["S"] + .0009)).sum(), len(t["r"])))
            z.tt.clear(); z.D.lista.clear()
    return a, R, vic, P
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: O = {a: (R, w, P) for a, R, w, P in ex.map(uno, q.MON)}
    for v in V:
        for p in PER:
            L = [O[a][0][(v, p)] for a in q.MON]; u, d = q.insieme(L), q.insieme([costi(t) for t in L]); n = p[1] - p[0] + 1; C = [q.conto(t, n) for t in L]
            print(f"{q.nome(v):28s} {p[0]}-{p[1]} media {u[0]:+.3f} t {u[1]:+.2f} op {u[3]} | costi doppi {d[0]:+.3f} |", " ".join(f"{c['fine']:6.0f}" for c in C), "| calo", " ".join(f"{c['dd']*100:4.1f}" for c in C), "| BTC PF", round(C[0]["pf"], 2), "vinte", round(C[0]["wr"] * 100), "op", C[0]["n"])
    print("DIFFERENZA settimanale con la base (R per settimana, sei monete)")
    for v in V[1:]:
        for p in PER:
            g = lambda v: sum(np.bincount(O[a][0][(v, p)]["w"], O[a][0][(v, p)]["r"] / (O[a][0][(v, p)]["S"] + .0009), 3400) for a in q.MON); A, B = g(v), g(()); k = (A != 0) | (B != 0); d = (A - B)[k]; print(f"  {q.nome(v):28s} {p} {d.mean():+.3f} t {d.mean() / d.std(ddof=1) * len(d) ** .5:+.2f}")
    print("STOP relativo, valori vicini (frazione della volatilita'): media 2018-22 / 2023-26, BTC")
    for k in (.35, .5, .65, .8, 1.0): print(f"  {k:.2f}", *(f"{q.insieme([O[a][1][k][j] for a in q.MON])[0]:+.3f}" for j in (0, 1)), *(round(q.conto(O["BTC"][1][k][j], 5)["fine"]) for j in (0, 1)))
    if len(sys.argv) > 1:
        for v in V: c = sum(np.array(O[a][2][v]) for a in q.MON); c = c[:, 0] / c[:, 1]; u = q.insieme([O[a][0][(v, PER[1])] for a in q.MON])[0]; print(q.nome(v), "p", round((1 + (c >= u).sum()) / (len(c) + 1), 4), "su", len(c))
    t = O["BTC"][0][((3,), PER[2])]; print("BTC stop relativo per anno", [(int(y), int((t["anno"] == y).sum()), round((np.prod(1 + np.minimum(1, .005 / (t["S"] + .0009))[t["anno"] == y] * t["r"][t["anno"] == y]) - 1) * 100, 1)) for y in range(2018, 2027)], "stop mediano", np.median(t["S"]).round(4), t["S"][t["anno"] == 2026].mean().round(4))
