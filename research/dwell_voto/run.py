import sys, json, numpy as np, v, m
def giro(M, seme=None):
    T = {s: v.tocchi(B, s, seme) for s, B in M.items()}; R = {}
    for mo in range(2):
        for u in v.USC:
            I = v.impara(T, mo, u)
            for k in range(2): R[(mo, u, k)] = v.opera(T, I, u, k)
    return T, R
if __name__ == "__main__":
    M = {s: m.Min(s) for s in ("BTC", "ETH")}
    if sys.argv[1] == "vero":
        T, R = giro(M); np.save(v.Q / "cache/ops.npy", np.array([(k, o) for k, o in R.items()], dtype=object), allow_pickle=True); print("tocchi", {s: len(t["e"]) for s, t in T.items()})
        for x in v.VAR:
            O = R[x]; print(f"{v.nome(x):42s}", m.st(v.conto(O)), "| BTC", round(v.conto(O, 0)["fine"]), "ETH", round(v.conto(O, 1)["fine"]), f"| media {O[:,5].mean()*1e4:+.1f} pb" if len(O) else "")
        for sy, B in M.items():
            t = B.opera((0, 0, m.CTX.index((5,)), 2, 1, "entrambi"), 2021, 2026); print("regola fissa corsa 3%", sy, m.st(m.conto(t, 6)))
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3])
        for z in range(a, b): _, R = giro(M, 1000 + z); print(json.dumps({"seme": z, **{str(k): [float(o[:, 5].mean() * 1e4) if len(o) else 0., float(v.conto(o)["fine"]), len(o)] for k, o in R.items()}}), flush=True)
