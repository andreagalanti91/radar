"""Controlli sulla rottura (aggiunta al PREREG) -> controlli.json"""
import json, numpy as np, motore as M, prova as P; A = (1, 2, 0, 1); U = (2, 0, 1, 0); REG = (1, M.USC.index(U), M.FIL.index(A))
if __name__ == "__main__":
    M.estendi(); z = M.h.Mon("BTC"); E = M.eventi(z); J = {}; t = P.righe(z, E, REG); PE = ((2018, 2025), (2025, 2026), (2026, 2026)); S = lambda t: {f"{a}-{b}": P.sunto(t, a, b) for a, b in PE}; J["regola"] = S(t); vic = {}
    for i, n in enumerate((4, 3, 3, 2)):
        for v in range(n):
            if v != A[i]: a = list(A); a[i] = v; vic[f"filtro{i}={v}"] = S(P.righe(z, E, (1, REG[1], M.FIL.index(tuple(a)))))
    for i, n in enumerate((3, 3, 2, 2)):
        for v in range(n):
            if v != U[i]: u = list(U); u[i] = v; vic[f"uscita{i}={v}"] = S(P.righe(z, E, (1, M.USC.index(tuple(u)), REG[2])))
    J["vicine"] = vic; J["vicine_ok"] = {k: [sum(v[k]["fine"] > 6e4 for v in vic.values()), len(vic)] for k in J["regola"]}
    for r in (5, 15, 60): X = E["rottura"].copy(); X[:, 0] += r; X[:, 2] = z.O[np.minimum(X[:, 0].astype(int), z.n - 1)]; J[f"ritardo {r} min"] = S(P.righe(z, {**E, "rottura": X}, REG))
    X = E["rottura"].copy(); X[:, 3] += .0009; J["costi doppi"] = S(P.righe(z, {**E, "rottura": X}, REG))
    for n, d in (("long", 1), ("short", -1)): J[n] = S(P.righe(z, {**E, "rottura": E["rottura"][E["rottura"][:, 1] == d]}, REG))
    b = P.righe(z, E, P.BASE); I = {k: np.concatenate([t[k], b[k]]) for k in t}; o = np.argsort(I["fine"], kind="stable"); I = {k: v[o] for k, v in I.items()}; J["insieme a Infraday"] = {**S(I), "2018-2026": P.sunto(I)}; J["Infraday"] = {**S(b), "2018-2026": P.sunto(b)}; J["rottura 2018-26"] = P.sunto(t)
    me = (z.g0 + M.pd.to_timedelta(np.arange(0, z.n, 1440), unit="m")); mm = np.array(me.year * 12 + me.month); f = lambda t: np.bincount(mm[t["e"] // 1440] - mm[0], t["r"] / t["R"], minlength=mm[-1] - mm[0] + 1)[3:]; J["correlazione mensile"] = round(float(np.corrcoef(f(t), f(b))[0, 1]), 2)
    for k, v in J.items(): print(k, v if k != "vicine" else "\n   " + "\n   ".join(f"{a} " + " | ".join(f"{p} n{c['n']} {c['vinte']}% {c['fine']} calo {c['calo']}" for p, c in s.items()) for a, s in v.items()))
    json.dump(J, open(M.Q / "controlli.json", "w"), indent=1, ensure_ascii=False)
