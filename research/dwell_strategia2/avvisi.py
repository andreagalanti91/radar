"""Quanti avvisi «BTC vicino a un livello» al giorno, al minuto, 2025-2026. Livelli del giorno + memoria 60 giorni."""
import numpy as np, m
B = m.Min("BTC"); off, lv, eta = B.D.fonte(True); g0 = int((m.pd.Timestamp("2025-01-01") - B.g0).days)
for dist, ria, pausa in ((.003, .01, 12), (.003, .01, 24), (.004, .012, 24), (.003, .015, 24)):
    st = {}; n = []; son = []
    for g in range(g0, B.D.ng):
        L = lv[off[g]:off[g + 1]]; E = eta[off[g]:off[g + 1]]; c = B.C[g * 1440:(g + 1) * 1440]; k = s = 0
        for l, e in zip(L, E):
            q = round(np.log(l) / .004); d = np.abs(c / l - 1); vic = np.nonzero(d <= dist)[0]
            u, arm = st.get(q, (-10**9, True)); i = 0
            while True:
                if not arm:
                    far = np.nonzero(d[i:] >= ria)[0]
                    if not len(far): break
                    i += far[0]; arm = True
                v = vic[vic >= i]
                v = v[v + g * 1440 - u >= pausa * 60] if len(v) else v
                if not len(v): break
                i = v[0]; u = i + g * 1440; arm = False; k += 1; s += e >= 288
            st[q] = (u, arm)
        n.append(k); son.append(s)
    n, son = np.array(n), np.array(son); print(f"distanza {dist*100}% riarmo {ria*100}% pausa {pausa}h: al giorno media {n.mean():.1f}, mediana {np.median(n):.0f}, 90 su 100 sotto {np.percentile(n,90):.0f}, max {n.max()} | non toccati da 3 giorni: media {son.mean():.1f}, giorni con almeno uno {np.mean(son>0)*100:.0f}%")
t = {f: B.eventi(0, f) for f in (0, 1)}
for f in (0, 1):
    r = B.esiti(t[f], 1, 0); w = r[:, 3]; print(m.FON[f], "al minuto: 1% indietro prima di 1% oltre", round((w == 2).sum() / np.isin(w, (1, 2)).sum() * 100, 1), "su", len(w))
