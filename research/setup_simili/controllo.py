"""Operazioni a caso rifatte senza il motore C: vicini, forza ed esito calcolati in numpy e con un ciclo sui minuti."""
import numpy as np, s
A = s.Archivio(); O = next(v for k, v in np.load(s.Q / "cache/ops.npy", allow_pickle=True) if k[0] == "ampio" and float(k[1]) == 2.5); S, T, g = s.SET["ampio"]; r = np.random.default_rng(5); mem = {}; ok = 0
def esito(j, m, la):
    if (j, m, la) in mem: return mem[(j, m, la)]
    x = A.x[j]; i = int(m - A.t0[j]); p = x[i, 0]; n = -.0007; f = i + g * 1440; h = x[i:f, 1] / p - 1; l = x[i:f, 2] / p - 1; con, fav = (l, h) if la > 0 else (-h, -l); a = np.flatnonzero(con <= -S); b = np.flatnonzero(fav >= T); a = a[0] if len(a) else 10 ** 9; b = b[0] if len(b) else 10 ** 9; k = min(a, b, len(h) - 1); fu = .0003 / 1440 * (k + 1) * (la > 0)
    if a <= b and a < 10 ** 9: q = (x[i + k, 0] / p - 1) * la; e = (q if k and q < -S else -S) - .0007
    elif b < 10 ** 9: e = T - .0002
    else: e = (x[i + k, 3] / p - 1) * la - .0007
    mem[(j, m, la)] = (n + e - fu, i + k + A.t0[j]); return mem[(j, m, la)]
for z in O[r.choice(len(O), 6, replace=False)]:
    i = int(z[8]); rif = A.X[A.anno < A.anno[i]]; m, d = rif.mean(0), rif.std(0) + 1e-9; P = np.clip((A.X - m) / d, -3, 3); D = ((P - P[i]) ** 2).sum(1); sc = []; V = [[], []]
    for j in np.argsort(D):
        if A.t[j] >= A.t[i] or any(A.m[k] == A.m[j] and abs(A.t[k] - A.t[j]) < 1440 for k in sc): continue
        a, b = esito(A.m[j], A.t[j], 1), esito(A.m[j], A.t[j], -1)
        if max(a[1], b[1]) >= A.t[i]: continue
        sc.append(j); V[0].append(a[0]); V[1].append(b[0])
        if len(sc) == 100: break
    mu = [np.mean(v) for v in V]; la = 1 if mu[0] >= mu[1] else -1; v = V[0 if la > 0 else 1]; t = np.mean(v) / np.std(v) * 10; e = esito(int(z[2]), int(z[1]), la); u = la == z[3] and t >= 2.499 and abs(e[0] - z[4]) < 1e-6 and e[1] == z[0]; ok += u
    print(("BTC", "ETH")[int(z[2])], np.datetime64(int(z[1]), "m"), la, f"forza {t:.2f} risultato {e[0]*100:+.3f}% motore {z[4]*100:+.3f}%", "uguale" if u else "DIVERSO")
print(ok, "su 6")
