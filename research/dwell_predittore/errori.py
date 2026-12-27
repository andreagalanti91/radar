"""Che cosa hanno in comune le entrate sbagliate (descrittivo): R medio e % giuste per condizione, 2018-22 contro 2023-26, BTC e le altre cinque monete."""
import json, pickle, numpy as np, pr as p; from pr import h
T = pickle.load(open(p.K / "T.pkl", "rb")); N = h.CTX + [f"forma {i}" for i in range(44)] + p.NOMI; q = {}
def riga(n, f):
    o = [n]
    for mo in (["BTC"], p.MON[1:]):
        for a, b in ((2018, 2022), (2023, 2026)):
            R, G, W = [], [], []
            for m in mo: t = T[m]; k = f(m, t) & (t["y"] >= a) & (t["y"] <= b); R.append(t["R"][k]); W.append(t["w"][k])
            R, W = np.concatenate(R), np.concatenate(W); o += [len(R), float((R > 0).mean()) if len(R) else 0., float(R.mean()) if len(R) else 0., h.tsett(R, W)]
    return o
X = lambda t, n: p.matrice(t, True)[:, N.index(n)]
C = [("tutte le entrate", lambda m, t: t["grado"] >= 0), ("forte", lambda m, t: t["grado"] == 2), ("medio", lambda m, t: t["grado"] == 1), ("debole", lambda m, t: t["grado"] == 0), ("forte long", lambda m, t: (t["grado"] == 2) & (t["x"][:, 1] > 0)), ("forte short", lambda m, t: (t["grado"] == 2) & (t["x"][:, 1] < 0)), ("debole short", lambda m, t: (t["grado"] == 0) & (t["x"][:, 1] < 0)), ("debole long", lambda m, t: (t["grado"] == 0) & (t["x"][:, 1] > 0)),
     ("senza corsa: prezzo fermo o contrario", lambda m, t: X(t, "corsa 24h") < 0), ("corsa 0-3%", lambda m, t: (X(t, "corsa 24h") >= 0) & (X(t, "corsa 24h") < .03)), ("corsa 3-6%", lambda m, t: (X(t, "corsa 24h") >= .03) & (X(t, "corsa 24h") < .06)), ("corsa oltre 6%", lambda m, t: X(t, "corsa 24h") >= .06),
     ("forte, posizioni in calo 24h", lambda m, t: (t["grado"] == 2) & (X(t, "oi 24h") < 0)), ("forte, posizioni in aumento 24h", lambda m, t: (t["grado"] == 2) & (X(t, "oi 24h") >= 0)), ("forte, ultimi 5 forti in perdita", lambda m, t: (t["grado"] == 2) & (X(t, "errori 5 grado") < 0)), ("forte, ultimi 5 forti in utile", lambda m, t: (t["grado"] == 2) & (X(t, "errori 5 grado") >= 0)), ("ultimo tocco dello stesso livello in stop", lambda m, t: X(t, "errore stesso livello") < 0), ("ultimo tocco dello stesso livello giusto", lambda m, t: X(t, "errore stesso livello") > 0)]
o = [riga(n, f) for n, f in C]
for x in o: print(f"{x[0]:44s}" + " | ".join(f"n {x[i]:5d} {100*x[i+1]:2.0f}% {x[i+2]:+.3f} t{x[i+3]:+.1f}" for i in (1, 5, 9, 13)))
# ogni dato: terzo alto meno terzo basso, prima e dopo
def diff(mo, a, b, gr):
    M, R = [], []
    for m in mo: t = T[m]; k = (t["y"] >= a) & (t["y"] <= b) & (t["grado"] >= gr); M.append(p.matrice(t, True)[k]); R.append(t["R"][k])
    M, R = np.concatenate(M), np.concatenate(R); d = np.full(len(N), np.nan)
    for j in range(len(N)):
        v = M[:, j]; f = np.isfinite(v)
        if f.sum() > 200: u, w = np.quantile(v[f], (1 / 3, 2 / 3)); A, B = R[f & (v > w)], R[f & (v <= u)]; d[j] = A.mean() - B.mean() if len(A) > 50 and len(B) > 50 else np.nan
    return d
for gr, n in ((0, "tutti i gradi"), (1, "con corsa")):
    a, b = diff(["BTC"], 2018, 2022, gr), diff(["BTC"], 2023, 2026, gr); c, d = diff(p.MON[1:], 2018, 2022, gr), diff(p.MON[1:], 2023, 2026, gr); f = np.isfinite(a) & np.isfinite(b) & np.isfinite(c) & np.isfinite(d); q[n] = dict(btc=np.corrcoef(a[f], b[f])[0, 1], altre=np.corrcoef(c[f], d[f])[0, 1]); s = f & (np.sign(a) == np.sign(b)) & (np.sign(b) == np.sign(c)) & (np.sign(c) == np.sign(d)); z = np.min(np.abs([a, b, c, d]), 0); j = [i for i in np.argsort(-z) if s[i]][:12]
    print(n, {k: round(v, 2) for k, v in q[n].items()}, "stesso segno ovunque", int(s.sum()), "su", int(f.sum()), "(a caso 1 su 8)"); q[n]["concordi"] = int(s.sum()); q[n]["su"] = int(f.sum()); q[n]["migliori"] = [[N[i], a[i], b[i], c[i], d[i]] for i in j]
    for i in j: print(f"   {N[i]:24s} BTC {a[i]:+.3f} {b[i]:+.3f} | altre {c[i]:+.3f} {d[i]:+.3f}")
json.dump(dict(righe=o, dati=q), open("errori.json", "w"), indent=1, default=float)
