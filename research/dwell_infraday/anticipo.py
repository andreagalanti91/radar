"""Quanto prima avvisare: distanza dell'avviso contro ingressi coperti e avvisi a vuoto. Uso: anticipo.py TOOL DISTANZA"""
import sys, pickle; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [sys.argv[1], *(str(Q.parent / x) for x in ("dwell_copertura", "dwell_strategia2"))]
import numpy as np, m; from radar import infraday as I
D = float(sys.argv[2]); B = m.Min("BTC"); g0 = int(B.g0.value // 10**6); E = B.eventi(0, 0); T = B.ev[("t", 0, None)]; R = [x for a in range(2018, 2027) for x in pickle.load(open(Q / f"cache/{a}.pkl", "rb"))[0]]
n = B.n; C = B.C; dentro = np.zeros(n + 1, bool)
for x in R: dentro[x[0]:x[4] + 1] = True
P = []; tt = T[:, 0].astype(int); i0 = int(np.flatnonzero(B.anno == 2018)[0]); r24 = np.r_[np.zeros(1441), C[1440:-1] / C[:-1441]]      # C[z-1]/C[z-1441]
st = I.vuoto(); ult = []
for g in range(i0 // 1440, B.D.ng):
    L = B.D.liv[g]; z = np.arange(g * 1440, (g + 1) * 1440); c = C[z - 1]; vicini = (np.abs(c[:, None] / L[None] - 1).min(1) < D + .002) & (np.abs(r24[z] - 1) > .03 - D - .002) & ~dentro[z]
    for i in z[vicini]:
        st["tocchi"] = [[int(g0 + tt[k] * 60000), T[k, 3]] for k in range(np.searchsorted(tt, i - 1440, "right"), np.searchsorted(tt, i))]
        p = I.pronto(st, np.c_[g0 + np.arange(i - 1441, i) * 60000., C[i - 1441:i], C[i - 1441:i], C[i - 1441:i], C[i - 1441:i]], c[i - g * 1440], list(L), int(g0 + i * 60000), D)
        if p:
            ult = [u for u in ult if i - u[0] < 1440]
            if not any(abs(p["livello"] / u[1] - 1) < .005 for u in ult): ult.append((i, p["livello"])); P.append((i, p["px"], p["d"]))
a = np.array([max([x[0] - q[0] for q in P if q[2] == x[1] and 0 <= x[0] - q[0] < 1440 and abs(q[1] / x[2] - 1) < 1e-4] or [-1]) for x in R]); seg = np.mean([any(x[1] == q[2] and 0 <= x[0] - q[0] < 1440 and abs(q[1] / x[2] - 1) < 1e-4 for x in R) for q in P])
print(f"distanza {D*100:.1f}%: avvisi {len(P)} ({len(P)/9:.0f}/anno, ultimi 12 mesi {sum(q[0] > n - 525600 for q in P)}), ingressi coperti {(a>=0).mean()*100:.0f}%, almeno 2 min {(a>=2).mean()*100:.0f}%, 5 min {(a>=5).mean()*100:.0f}%, anticipo mediano {np.median(a[a>=0]):.0f} min, avvisi con ingresso {seg*100:.0f}%", flush=True)
