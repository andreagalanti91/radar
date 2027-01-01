import sys, json, ctypes, subprocess, itertools; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path.insert(0, str(Q.parent / "dwell_2026"))
import numpy as np, motore as M; m, h = M.m, M.h
so = Q / "c.so"; subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "c.c")], check=True); Z = ctypes.CDLL(str(so)).corri
Ld, Dd = ctypes.c_long, ctypes.c_double; pt = lambda a: a.ctypes.data_as(ctypes.POINTER(Dd))
RE = {"doppio": (0, 0), "insegue 3%": (1, .03), "insegue 5%": (1, .05), "tendenza": (2, 0)}; NN = (20, 50, 200); CO = (0, .03); VAR = list(itertools.product(NN, CO, RE))
def prepara():
    M.estendi(); z = h.Mon("BTC"); g = z.n // 1440; cl = z.C[1439::1440][:g]; td = {}
    for n in NN:
        s = np.full(g + 2, 0.); cs = np.r_[0, np.cumsum(cl)]
        for i in range(n, g + 1): s[i] = np.sign(cl[i - 1] - (cs[i] - cs[i - n]) / n)      # giorno i: solo chiusure fino a ieri
        td[n] = s
    return z, td, M.eventi(z)["rimbalzo"]
def dist(E):
    d, p = E[:, 1], E[:, 2]; l = p / (1 + d * .001); S = -(l * (1 - d * .015) / p - 1) * d; T = np.where(E[:, 4] > 0, (E[:, 4] * (1 - d * .001) / p - 1) * d, .02); return S, np.where((T < .007) | (T > .06), .02, T)
def corri(z, td, x, re, q1=.5):
    x = np.ascontiguousarray(x.astype(float)); o = np.zeros((len(x), 4)); mo, tr = RE[re]; Z(Ld(z.n), pt(z.O), pt(z.H), pt(z.L), pt(z.C), pt(td), pt(x), len(x), mo, Dd(tr), Dd(q1), Ld(30 * 1440), pt(o)); return o
def una(z, td, E, S, T, n, co, re):
    k = (E[:, 8] > 0) & (td[n][E[:, 0].astype(int) // 1440] == E[:, 1]) & ((E[:, 5] >= co) if co else True); x = np.c_[E[:, 0], E[:, 1], E[:, 2], S, T][k]; o = corri(z, td[n], x, re); i = M.scelti(x, o, np.ones(len(x), bool)); return x[i], o[i]
def sunto(z, x, o, a=2018, b=2026, R=None):
    R = x[:, 3] + m.CM + m.CT if R is None else R; e = x[:, 0].astype(int); k = (z.anno[e] >= a) & (z.anno[e] <= b); r = o[k, 0]; c, d = M.conto(r, o[k, 2], R[k]); return dict(n=int(k.sum()), vinte=round(100 * float((r > 0).mean())) if k.any() else 0, fine=round(c), calo=round(100 * float(d), 1), t=round(float(h.tsett(r / R[k], z.sett[e[k] // 1440])), 2), giorni=round(float((o[k, 1] - e[k]).mean() / 1440), 1) if k.any() else 0)
def caso(z, td, n, re, tipi, quanti, rng):
    """Ingressi a minuti a caso nel verso della tendenza, distanze di stop e obiettivo pescate da quelle vere."""
    e = np.sort(rng.choice(np.arange(z.da, z.n - 2), quanti, False)); d = td[n][e // 1440]; k = d != 0; e, d = e[k], d[k]; t = tipi[rng.integers(0, len(tipi), len(e))]; x = np.c_[e, d, z.O[e], t]; o = corri(z, td[n], x, re); i = M.scelti(x, o, np.ones(len(x), bool)); return x[i], o[i]
def infraday(z, E):
    o, R = M.uscita(z, E, (1, 0, 1, 0)); i = M.scelti(E, o, M.maschera(E, (2, 0, 0, 1))); return E[i], o[i], R[i]
if __name__ == "__main__":
    z, td, E = prepara(); z.da = int(np.flatnonzero(z.anno >= 2018)[0]); S, T = dist(E); PE = ((2018, 2022), (2023, 2026), (2025, 2026), (2026, 2026), (2018, 2026)); J = {"varianti": {}}
    Ei, oi, Ri = infraday(z, E); J["infraday"] = [sunto(z, Ei, oi, a, b, Ri) for a, b in PE]; print("INFRADAY", J["infraday"])
    X = {}
    for v in VAR: X[v] = una(z, td, E, S, T, *v); J["varianti"][str(v)] = s = [sunto(z, *X[v], a, b) for a, b in PE]; print(v, *[(q["n"], q["vinte"], q["fine"], q["calo"], q["t"]) for q in s], s[4]["giorni"])
    A = J["varianti"]; J["in_utile"] = [round(100 * np.mean([s[i]["fine"] > 6e4 for s in A.values()])) for i in range(5)]; print("in utile %", J["in_utile"])
    ok = [v for v in VAR if A[str(v)][0]["n"] >= 60 and A[str(v)][0]["fine"] > 6e4 and A[str(v)][0]["calo"] <= 10]; print("ammesse", len(ok))
    best = max(ok or VAR, key=lambda v: A[str(v)][0]["t"]); J["scelta"] = str(best); x, o = X[best]; print("SCELTA", best, A[str(best)]); rng = np.random.default_rng(7); q = len(x); B = []
    for _ in range(200):
        xs, os_ = caso(z, td, best[0], best[2], x[:, 3:5], int(q * 1.25), rng); B.append([sunto(z, xs, os_, a, b)["fine"] for a, b in PE])
    B = np.array(B); J["caso"] = dict(mediana=np.median(B, 0).tolist(), batte=[round(100 * float((A[str(best)][i]["fine"] > B[:, i]).mean())) for i in range(5)]); print(J["caso"])
    J["anni"] = {a: sunto(z, x, o, a, a) for a in range(2018, 2027)}; print({a: (s["n"], s["fine"]) for a, s in J["anni"].items()}); json.dump(J, open(Q / "esiti.json", "w"), indent=1, default=str)
