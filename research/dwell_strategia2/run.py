"""Uso: run.py ricerca | caso | prova | tutte"""
import sys, json, numpy as np, m
from multiprocessing import Pool
from collections import Counter
def scegli(B, seme=None, stampa=False):
    R = []
    for v in m.VAR:
        t = B.opera(v, 2018, 2022, seme)
        if len(t["r"]) < 100: continue
        c = m.conto(t, 5)
        if c["pf"] >= 1.10 and c["anni"] >= 4 and c["dd"] <= .25: R.append((v, c))
    R.sort(key=lambda x: -x[1]["cagr"] / x[1]["dd"]); S, k = [], Counter()
    for v, c in R:
        if k[v[0]] < 2 and len(S) < 6: S.append((v, c)); k[v[0]] += 1
    return R, S
def ricerca():
    B = m.Min("BTC"); R, S = scegli(B); print("varianti", len(m.VAR), "ammesse", len(R), "per ingresso", Counter(m.ING[v[0]] for v, _ in R))
    for v, c in S: print(m.nome(v), "\n    ", m.st(c))
    json.dump([v for v, _ in S], open("finaliste.json", "w"))
def _c(s):
    B = m.Min("BTC"); R, S = scegli(B, s); return s, len(R), [round(c["cagr"] / c["dd"], 2) for _, c in S], [round(m.conto(B.opera(v, 2023, 2026, s), 4)["fine"]) for v, _ in S]
def caso():
    for x in Pool(3).imap(_c, range(10)): print(*x, flush=True)
def _p(a):
    B = m.Min("BTC"); return [[(lambda g: g.mean() if len(g) else 0)(m.conto(B.opera(v, 2023, 2026, s), 4)["g"]) for v in a[1]] for s in a[0]]
def prova():
    S = [tuple(x) for x in json.load(open("finaliste.json"))]; B = m.Min("BTC"); E = m.Min("ETH"); P = np.vstack(Pool(3).map(_p, [(list(range(1000 + i, 1300, 6)), S) for i in range(6)])); ps = []
    for i, v in enumerate(S): c = m.conto(B.opera(v, 2023, 2026), 4); ps.append((1 + (P[:, i] >= c["g"].mean()).sum()) / 301); print(m.nome(v), "\n   2023-26", m.st(c), "p", round(ps[-1], 3), "\n   2018-26", m.st(m.conto(B.opera(v), 9)), "\n   ETH    ", m.st(m.conto(E.opera(v), 9)))
    h = 0
    for r, i in enumerate(np.argsort(ps)): h = max(h, min(1, ps[i] * (len(ps) - r))); print("Holm", m.nome(S[i]), round(h, 3))
def tutte():
    B = m.Min("BTC"); E = m.Min("ETH"); R = []
    for v in m.VAR:
        t = B.opera(v)
        if len(t["r"]) < 150: continue
        c = m.conto(t, 9); a = m.conto(B.opera(v, 2018, 2022), 5); b = m.conto(B.opera(v, 2023, 2026), 4); R.append((v, c, a["fine"], b["fine"]))
    u = [x for x in R if x[1]["fine"] > 1e4]; d = [x for x in u if x[2] > 1e4 and x[3] > 1e4]; print("con almeno 150 op", len(R), "in utile 2018-26", len(u), "in entrambi i periodi", len(d))
    for j, L in ((0, m.ING), (1, m.FON), (2, None), (3, m.STOP), (4, m.USC), (5, None)):
        for k in sorted({x[0][j] for x in R}, key=str): z = [x for x in R if x[0][j] == k]; print("  ", (L[k] if L else (" + ".join(m.FIL[i] for i in m.CTX[k]) or "nessun filtro") if j == 2 else k), len(z), "in utile", f"{np.mean([x[1]['fine']>1e4 for x in z])*100:.0f}%", "nei due", f"{np.mean([x[2]>1e4 and x[3]>1e4 for x in z])*100:.0f}%", "conto mediano", round(np.median([x[1]["fine"] for x in z])))
    for v, c, a, b in sorted(d, key=lambda x: -x[1]["cagr"] / x[1]["dd"])[:20]: print(m.nome(v), "\n    ", m.st(c), "|", round(a), "/", round(b), "| ETH", m.st(m.conto(E.opera(v), 9)))
if __name__ == "__main__": globals()[sys.argv[1]]()
