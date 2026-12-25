"""Rigioca il 2018-26 con radar/infraday.py e confronta con il motore dello studio. Uso: rigioca.py CARTELLA_DEL_TOOL ANNO"""
import sys, json, pickle; sys.path[:0] = [sys.argv[1], *(str(__import__("pathlib").Path(__file__).resolve().parents[1] / x) for x in ("dwell_copertura", "dwell_strategia2"))]
import numpy as np, h, m
from radar import infraday as I
a = int(sys.argv[2]); B = m.Min("BTC"); g0 = int(B.g0.value // 10**6); K = np.c_[g0 + np.arange(B.n) * 60000., B.O, B.H, B.L, B.C]; o = h.opera(B, (0, 1, 2, 0, 1, 2)); y = B.anno[o["e"]]
i0 = int(np.flatnonzero(B.anno == a)[0]); i1 = int(np.flatnonzero(B.anno == a)[-1]) + 1; lv = lambda g: B.D.liv[int(g - g0 // I.G)]
st = I.vuoto(); st.update(avvio=int(K[i0, 0]), visto=int(K[max(i0 - 1440, 1441), 0]))      # un giorno prima: riposo dei livelli
prec = o["x"][o["e"] < i0]; st["libera"] = int(K[prec.max(), 0]) if len(prec) else 0
ev, pr, ult = [], [], {}; passo = 1
for z in range(max(i0 - 1440, 1441) + 1, i1 + 14401):          # minuto per minuto, come dal vivo: prima l'avviso sul prezzo di chiusura, poi la candela nuova
    if z >= B.n: break
    c = K[z - 1, 4]; g = int(K[z, 0] // I.G); L = lv(g)
    if not st["aperta"] and len(L) and abs(c / B.C[z - 1441] - 1) >= .03 and np.abs(L / c - 1).min() < .006:
        p = I.pronto(st, K[z - 1441:z], c, list(L), int(K[z, 0]))
        if p and z - ult.get(round(p["livello"]), -9999) >= 1440: ult[round(p["livello"])] = z; pr.append((z, p["livello"], p["d"]))
    if st["aperta"] or (len(L) and ((B.H[z] >= L * .9985) & (B.L[z] <= L * 1.0015)).any()): st["visto"] = int(K[z - 1, 0]); ev += I.avanza(st, K[z - 1441:z + 1], lv)
R = [(int((x["entrata"] - g0) // 60000), x["d"], x["px"], x["r"], int((x["uscita"] - g0) // 60000)) for x in st["chiuse"]]; R = [x for x in R if i0 <= x[0] < i1]
S = [(int(e), int(s), float(p), float(r), int(x)) for e, s, p, r, x, q in zip(o["e"], o["s"], o["p"], o["r"], o["x"], y) if q == a]; S.sort()
ug = len(R) == len(S) and all(u[:2] == w[:2] and u[4] == w[4] and abs(u[2] / w[2] - 1) < 1e-9 and abs(u[3] - w[3]) < 1e-9 for u, w in zip(R, S)); pr = [x for x in pr if i0 <= x[0] < i1]
print(a, "tool", len(R), "studio", len(S), "UGUALI" if ug else "DIVERSI", "avvisi", len(pr), flush=True)
if not ug: print([u for u in R if u[0] not in {w[0] for w in S}][:4], [w for w in S if w[0] not in {u[0] for u in R}][:4], [(u, w) for u, w in zip(R, S) if u != w][:2])
pickle.dump((R, pr), open(__import__("pathlib").Path(__file__).resolve().parent / f"cache/{a}.pkl", "wb"))
