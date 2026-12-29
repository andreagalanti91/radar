import unittest, numpy as np, giorno as Z, u as U
def finto(gg=80):
    r = np.random.default_rng(3); n = gg * 1440; C = 100 * np.exp(np.cumsum(r.normal(0, .0007, n))); O = np.r_[100, C[:-1]]; return (25113600, O, np.maximum(O, C) * 1.0002, np.minimum(O, C) * .9998, C)
class T(unittest.TestCase):
    def test_a_mano(self):
        b = Z.B(finto()); r = np.random.default_rng(0); e = r.integers(0, 1300, b.n); d = r.choice((-1., 1.), b.n); R, M = b.esiti(e, d); visti = set()
        for g in range(b.n):
            for i, j in ((0, 0), (1, 1), (2, 2), (3, 0), (3, 3)):
                N, X = Z.N_[i], Z.PE[j]; p = b.O[g, e[g]]; s = d[g]; fu = .0003 * (s > 0) * (1440 - e[g]) / 1440; res = None
                for k in range(e[g], 1440):
                    c, f = ((b.L if s > 0 else b.H)[g, k] / p - 1) * s, ((b.H if s > 0 else b.L)[g, k] / p - 1) * s
                    if N * (c - .0014) <= -X + 1e-9: ap = N * ((b.O[g, k] / p - 1) * s - .0014); res = (min(-X, ap) if k > e[g] else -X, 1); break
                    if N * (f - .0014 - fu) >= 100 - 1e-9: res = (100., 2); break
                if res is None: res = (N * ((b.C[g, -1] / p - 1) * s - .0014 - fu), 3)
                self.assertAlmostEqual(R[g, i, j], res[0], places=6); self.assertEqual(M[g, i, j], res[1]); visti.add(res[1])
        self.assertEqual(visti, {1, 2, 3})
    def test_niente_futuro(self):
        P = finto(); a = Z.B(P); g, k = 50, 700; Q = (P[0], *(np.r_[x[:g * 1440 + k], x[g * 1440 + k:] * 1.05] for x in P[1:])); c = Z.B(Q)
        for b in (a, c): b.contesto(np.ones(80 * 1440), np.full((80, 1440), 100.))
        for n in ("rottura ieri", "rifiuto ieri", "rottura con W3.2", "ritracciamento W3.2"):
            (e, d), (f, h) = a.evento(n), c.evento(n); q = (np.arange(80) < g) | ((np.arange(80) == g) & (((e < k) & (d != 0)) | ((f < k) & (h != 0)))); self.assertTrue((e[q] == f[q]).all() and (d[q] == h[q]).all(), n)
if __name__ == "__main__": unittest.main()
