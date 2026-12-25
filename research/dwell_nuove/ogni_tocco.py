"""La regola dell'utente: ogni tocco, da sotto short, da sopra long. BTC 2018-26, 60.000 $, rischio 0,5%, ordine al livello. Griglia descrittiva sull'intero periodo."""
import sys, itertools; sys.path.insert(0, "../infraday_migliora"); import numpy as np, q; from q import Z, W, m
def opera(z, mem, cor, stop, ob, ges, seme=None):
    t = z.tocchi(mem, seme); e = t[:, 0].astype(int); k = (e > 11 * 1440); k &= z.anno[np.maximum(e, 0)] >= 2018; t, e = t[k], e[k]; s, p = -t[:, 1], t[:, 2]; T = np.where(t[:, 5] > 0, (t[:, 5] / p - 1) * s, .02); T = np.where((T < .008) | (T > .06), .02, T) if ob == 0 else np.full(len(e), ob)
    M = (z.C[e - 1] / z.C[e - 1441] - 1) * -s >= cor if cor else np.ones(len(e), bool); e, s, p, T = e[M], s[M], p[M], T[M]; i = np.argsort(e, kind="stable"); e, s, p, T = e[i], s[i], p[i], T[i]; n = len(e); o = np.zeros((n, 4)); S = np.full(n, stop)
    x = np.ascontiguousarray(np.c_[e, s, p, np.full(n, .0002), S, T].astype(float)); Z.esci(m.N(z.n), m.p(z.O), m.p(z.H), m.p(z.L), m.p(z.C), m.p(x), n, W(.01 if ges == 2 else 0), W(.5 if ges == 1 else 0), W(.01), m.N(14400), m.p(o)); f, lib = [], -1
    for j in range(n):
        if e[j] > lib: f.append(j); lib = o[j, 1]
    f = np.array(f); return dict(e=e[f], s=s[f], p=p[f], r=o[f, 0], x=o[f, 1].astype(int), peg=o[f, 2], mot=o[f, 3], S=S[f], T=T[f], anno=z.anno[e[f]], w=z.sett[e[f] // 1440])
def fine(t, a, b): k = (t["anno"] >= a) & (t["anno"] <= b); return 6e4 * np.prod(1 + .005 / (t["S"][k] + .0009) * t["r"][k])
if __name__ == "__main__":
    z = q.Mon("BTC"); G = [(mem, c, s, o, g) for mem in (False, True) for c in (0, .01, .02, .03) for s in (.005, .01, .015, .02, .03) for o in (0, .01, .02, .03, .05) for g in (0, 1, 2)]; R = {k: opera(z, *k) for k in G}; C = {k: q.conto(t) for k, t in R.items()}
    b = R[False, .03, .015, 0, 0]; print("controllo Infraday", len(b["r"]), round(C[False, .03, .015, 0, 0]["fine"] * 6))
    for mem in (False, True):
        for c in (0, .01, .02, .03):
            K = [k for k in G if k[:2] == (mem, c)]; v = [C[k]["fine"] * 6 for k in K]; x = max(K, key=lambda k: C[k]["fine"]); t = R[x]; du = sum(fine(R[k], 2018, 2022) > 6e4 and fine(R[k], 2023, 2026) > 6e4 for k in K)
            print(("memoria" if mem else "giorno "), f"corsa>={c*100:.0f}% in utile {sum(y > 6e4 for y in v)}/{len(K)} (nei due periodi {du}) mediana {np.median(v):.0f} | migliore stop {x[2]*100}% ob {x[3] or 'livello dopo'} gest {x[4]}: {max(v):.0f} calo {C[x]['dd']*100:.0f}% op {len(t['r'])} vinte {(t['r']>0).mean()*100:.0f}% | 2018-22 {fine(t,2018,2022):.0f} 2023-26 {fine(t,2023,2026):.0f}")
    for k in ((False, 0, .015, 0, 0), (False, 0, .01, .01, 0), (False, 0, .01, .02, 1), (False, .03, .015, 0, 0)):
        t = R[k]; print(k, "op", len(t["r"]), f"vinte {(t['r']>0).mean()*100:.0f}% conto {C[k]['fine']*6:.0f} calo {C[k]['dd']*100:.0f}% media lorda {(t['r'].mean()+.0009)*100:+.3f}% netta {t['r'].mean()*100:+.3f}%", "anni", [round((fine(t, y, y) / 6e4 - 1) * 100, 1) for y in range(2018, 2027)])
