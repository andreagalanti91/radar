import sys, json, numpy as np, q; from concurrent.futures import ProcessPoolExecutor
F = [()] + [tuple(v) for v in json.load(open(q.Q / "finaliste.json"))]; NS = 200
def uno(j):
    a, n0 = j; z = q.Mon(a); R = {v: z.opera(v, 2023, 2026) for v in F} if n0 == 0 else None; P = {v: [] for v in F}
    for k in range(n0, n0 + NS // 2):
        for v in F: t = z.opera(v, 2023, 2026, 9000 + k); P[v].append(((t["r"] / (t["S"] + .0009)).sum(), len(t["r"])))
        z.tt.clear(); z.D.lista.clear()
    return a, n0, R, P
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: O = list(ex.map(uno, [(a, n) for a in q.MON for n in (0, NS // 2)]))
    R = {a: r for a, n, r, _ in O if r is not None}; X = {}
    for v in F:
        L = [R[a][v] for a in q.MON]; u = q.insieme(L); c = np.zeros((NS, 2))
        for a, n, _, P in O: c[n:n + NS // 2] += np.array(P[v])
        c = c[:, 0] / c[:, 1]; X[v] = (u, (1 + (c >= u[0]).sum()) / (NS + 1), c.mean(), [q.conto(t, 4) for t in L])
    o = sorted(F[1:], key=lambda v: X[v][1]); H = {}; mx = 0
    for i, v in enumerate(o): mx = max(mx, min(1, X[v][1] * (len(o) - i))); H[v] = mx
    print("VERIFICA 2023-26", " ".join(q.MON))
    for v in F:
        u, p, c, L = X[v]; ok = v and u[0] > max(0, X[()][0][0]) and H[v] < .05 and sum(x["fine"] > 1e4 for x in L) >= 4 and L[0]["fine"] > 1e4 and L[0]["dd"] <= .1
        print(f"{q.nome(v):52s} {u[0]:+.3f} t {u[1]:+.2f} {u[2]:+6.1f} pb {u[3]:4d} caso {c:+.3f} p {p:.3f} Holm {H.get(v, 1):.3f} |", " ".join(f"{x['fine']:6.0f}" for x in L), f"| BTC calo {L[0]['dd']*100:.1f}% op {L[0]['n']} {'PROMOSSA' if ok else ''}")
