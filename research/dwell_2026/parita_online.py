"""Il motore del sito (radar/rottura.py) contro lo studio, minuto per minuto. Uso: parita_online.py <cartella del sito> <anno da> <anno a>"""
import sys, numpy as np; sito, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
import motore as M, unica as U
M.estendi(); z = M.h.Mon("BTC"); E = M.eventi(z); S = U.segnali(z, E); F = U.sola(z, S, 1); off, lv, _ = z.D.fonte(False)
for k in [k for k in sys.modules if k == "radar" or k.startswith("radar.")]: del sys.modules[k]
sys.path.insert(0, sito); from radar import rottura as R; MM = 60_000; g0 = int(z.g0.value // 86_400_000_000_000)
i0, i1 = np.flatnonzero(z.anno == A)[0] - 1441 - 12 * 1440, np.flatnonzero(z.anno == B)[-1] + 1; t = (g0 * 1440 + np.arange(i0, i1)) * MM; K = np.c_[t, z.O[i0:i1], z.H[i0:i1], z.L[i0:i1], z.C[i0:i1]]
st = R.vuoto(); st["avvio"] = int(t[0]); st["visto"] = int(t[1440]); x = lambda m: int(m // MM) - g0 * 1440; V = lambda b: z.v[b] - z.v[b - 60]
ev = R.avanza(st, K, lambda g: lv[off[g - g0]:off[g - g0 + 1]].tolist(), lambda m: (V(x(m)), np.mean([V(x(m) - 1440 * i) for i in range(1, 8)])))
on = {(x(c["entrata"]), c["d"]): (c["r"], x(c["uscita"])) for c in st["chiuse"]}; y = z.anno[F[:, 0].astype(int)]; off_ = {(int(f[0]), int(f[1])): (f[7], int(f[8])) for f in F[(y >= A) & (y <= B)]}; on = {k: v for k, v in on.items() if A <= z.anno[k[0]] <= B}
print(A, B, "studio", len(off_), "sito", len(on), "uguali", len(set(on) & set(off_)), "scarto massimo", max((abs(on[k][0] - off_[k][0]) for k in set(on) & set(off_)), default=None), "uscite diverse", sum(on[k][1] != off_[k][1] for k in set(on) & set(off_)), "solo sito", sorted(set(on) - set(off_))[:3], "solo studio", sorted(set(off_) - set(on))[:3])
