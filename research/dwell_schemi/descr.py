"""Descrittivi: gradi, anni, verso, monete, stabilità delle condizioni, voto dentro i tocchi forti (a posteriori)."""
import pickle, numpy as np, h, s
T = pickle.load(open("cache/T.pkl", "rb")); S, V, note = pickle.load(open("cache/S.pkl", "rb")); t = T["BTC"]; R, w, y = t["R"], t["w"], t["y"]; fo = h.forte(t); co = t["X"][:, 2] >= .03; GR = {"forte": fo, "medio": co & ~fo, "debole": ~co}
d = lambda k, t=t: f"n {k.sum():5d} vinte {100*(t['o'][k,0]>0).mean():3.0f}% media {t['R'][k].mean():+.3f}R t {h.tsett(t['R'][k], t['w'][k]):+.1f}"
print("== gradi"); [print(f"{n:7s}", d(k)) for n, k in GR.items()]; print("tutti", d(y > 0))
print("== verso"); [print(n, a, d(k & (t["x"][:, 1] == v))) for n, k in GR.items() for a, v in (("long", 1), ("short", -1))]
print("== forte per anno"); [print(a, d(fo & (y == a))) for a in range(2018, 2027)]
print("== forte nelle monete"); [print(a, d(h.forte(x), x)) for a, x in T.items()]
print("== stabilità delle condizioni: media R 2018-21 contro 2022-26")
X = np.concatenate([x["X"] for x in T.values()]); RR = np.concatenate([x["R"] for x in T.values()]); Y = np.concatenate([x["y"] for x in T.values()]); wa = np.concatenate([x["w"] for x in T.values()])
for nome, (x, r, yy, ww) in {"BTC": (t["X"], R, y, w), "sei monete": (X, RR, Y, wa)}.items():
    B = h.fasce(x, x); c = [(j, k) for j in range(x.shape[1]) for k in np.unique(B[:, j])]; M = np.stack([B[:, j] == k for j, k in c], 1); a, b = yy <= 2021, yy >= 2022; P, q = [], []
    for i in range(len(c)):
        for j in range(i, len(c)):
            if i != j and c[i][0] == c[j][0]: continue
            k = M[:, i] & M[:, j]
            if (k & a).sum() >= 100 and (k & b).sum() >= 100: P.append((r[k & a].mean(), r[k & b].mean())); q.append((c[i], c[j], (k).sum(), h.tsett(r[k], ww[k])))
    P = np.array(P); o = np.argsort(-P[:, 0]); n = len(P) // 20; print(f"{nome}: {len(P)} condizioni, correlazione {np.corrcoef(P.T)[0,1]:.2f}; positive prima {100*(P[:,0]>0).mean():.0f}%, dopo {100*(P[:,1]>0).mean():.0f}%, in entrambi {100*((P>0).all(1)).mean():.0f}%; il 5% migliore prima {P[o[:n],0].mean():+.3f}R -> dopo {P[o[:n],1].mean():+.3f}R (tutte {P[:,1].mean():+.3f})")
    for i in sorted(range(len(P)), key=lambda i: -P[i].min())[:8]: a_, b_, k, tt = q[i]; f = ("bassa", "media", "alta"); print("    ", h.CTX[a_[0]], f[a_[1]], "+", h.CTX[b_[0]], f[b_[1]], f"n {k} {P[i,0]:+.3f} / {P[i,1]:+.3f} t {tt:.1f}")
print("== voto degli alberi 2021-26, a posteriori"); v = V[:, 0]; ok = ~np.isnan(v)
for n, k in GR.items(): k = k & ok; m = np.median(v[k]); print(n, "voto alto", d(k & (v > m)), "| basso", d(k & (v <= m)))
qq = np.quantile(v[ok], np.linspace(0, 1, 6)); [print(f"quinto {i+1}", d(ok & (v >= qq[i]) & (v <= qq[i+1]))) for i in range(5)]
k = fo & ok & (v > 0); f, c = h.conto(t, k); print("forte con voto > 0:", {a: round(float(b), 3) for a, b in c.items()}, [round(h.conto(t, k, a, a)[1]["fine"] - 6e4) for a in h.ANNI])
print("== giorni di dicembre 2026"); z = h.Mon("BTC"); import pandas as pd
i = np.nonzero(t["x"][:, 0] >= (pd.Timestamp("2026-12-01") - z.g0.tz_localize(None) if z.g0.tzinfo else pd.Timestamp("2026-12-01") - z.g0) / pd.Timedelta(minutes=1))[0]
for j in i: x, o = t["x"][j], t["o"][j]; print((z.g0 + pd.Timedelta(minutes=int(x[0]))).strftime("%d/%m %H:%M"), "long " if x[1] > 0 else "short", round(x[2]), "giorno" if x[6] else "memoria", f"corsa {100*t['X'][j,2]:+.1f}%", {1: "stop", 2: "obiettivo", 4: "tempo"}[int(o[3])], f"{100*o[0]:+.2f}%")
