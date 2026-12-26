"""Conferma congelata di «scarica» su sei monete nuove (PREREG, aggiunta 1). Una sola prova."""
import json, numpy as np, pos as P, esegui as E; from math import erfc; r = P.r; NUOVE = "ADA DOGE LINK BCH TRX AVAX".split()
D, T, B = [], {1: {}, 0: {}}, {}
for i, a in enumerate(NUOVE):
    z = E.mon(a); ult = z.D.d.close.values[-96 * 300::7]; np.testing.assert_allclose(z.C[14::15][-96 * 300::7], ult, rtol=1e-6)      # candele a 1 e 15 minuti allineate
    F = r.forti(z); c = P.condizioni(z, F)[:, 0]; k = np.isfinite(c); R = E.soli(z, F); D.append(np.c_[np.full(k.sum(), i), F["y"][k], F["w"][k], c[k], R[k]])
    for v in (1, 0): T[v][a] = r.corri(z, P.sub(F, c == v), "1,5%", "a")
    B[a] = r.corri(z, P.sub(F, k), "1,5%", "a")
D = np.concatenate(D); s = D[:, 3] > 0; v, n = D[s, 4].mean(), D[~s, 4].mean(); _, u = np.unique(D[:, 0] * 1e4 + D[:, 1], return_inverse=True); o = np.argsort(u, kind="stable"); D, u, s = D[o], u[o], s[o]; g = np.random.default_rng(1); x = sum(D[np.argsort(u + g.random(len(u)) * .999), 4][s].mean() >= v for _ in range(10000))
_, w = np.unique(D[:, 2], return_inverse=True); inf = np.where(s, (D[:, 4] - v) / s.sum(), -(D[:, 4] - n) / (~s).sum()); t = (v - n) / np.sqrt((np.bincount(w, inf) ** 2).sum())
O = dict(p_caso=(x + 1) / 10001, t=t, p_t=.5 * erfc(t / 2 ** .5), tocchi=[int(s.sum()), int((~s).sum())], R_soli=[v, n], si=E.riga(T[1].values()), no=E.riga(T[0].values()), base=E.riga(B.values()), si_periodi=[E.riga(T[1].values(), *p) for p in E.PE], no_periodi=[E.riga(T[0].values(), *p) for p in E.PE], monete={a: dict(si=E.riga([T[1][a]]), no=E.riga([T[0][a]]), conto=r.conto(T[1][a])) for a in NUOVE}); json.dump(O, open("conferma.json", "w"), indent=1, default=float)
f = lambda q: f"n {q['n']} R {q['R']:+.3f} t {q['t']:+.2f} v {q['vinte']*100:.0f}%"
print(f"p caso {O['p_caso']:.4f} | t diff {t:+.2f} p {O['p_t']:.4f} | tocchi {O['tocchi']} R {v:+.3f}/{n:+.3f}\nsi {f(O['si'])} {[f(q) for q in O['si_periodi']]}\nno {f(O['no'])} {[f(q) for q in O['no_periodi']]}\nbase {f(O['base'])}"); [print(a, "si", f(m["si"]), "| no", f(m["no"]), f"| conto {m['conto']['fine']:.0f} calo {m['conto']['dd']*100:.1f}%") for a, m in O["monete"].items()]
