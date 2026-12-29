import unittest, numpy as np, u as U
class T(unittest.TestCase):
    def test_esiti_come_a_mano(self):
        r = np.random.default_rng(0); n = 60000; C = 100 * np.exp(np.cumsum(r.normal(0, .0006, n))); O = np.r_[100, C[:-1]]; H = np.maximum(O, C) * 1.0004; L = np.minimum(O, C) * .9996; e = np.arange(50, 20000, 1500); d = np.where(np.arange(len(e)) % 2, 1., -1.); R, X = U.esiti((0, O, H, L, C), e, d, U.GG); n_ = 0
        for i in range(len(e)):
            for j, t, pa, g in ((0, 0, 0, 0), (1, 1, 1, 1), (2, 0, 1, 2), (0, 4, 1, 2), (3, 3, 0, 2)):
                a, s, p = e[i], d[i], O[e[i]]; S, Tt = U.SL[j], U.TP[t]; sl = -S; su = False; res = None
                for k in range(U.GG[g] * 1440):
                    hi, lo = ((H if s > 0 else L)[a + k] / p - 1) * s, ((L if s > 0 else H)[a + k] / p - 1) * s
                    if lo <= sl: res = (min(sl, (O[a + k] / p - 1) * s) if k else sl, k); break
                    if hi >= Tt: res = (Tt, k); break
                    if pa and hi >= S: sl = U.CO
                if res is None: k = U.GG[g] * 1440; res = ((O[a + k] / p - 1) * s, k)
                self.assertAlmostEqual(R[i, j, t, pa, g], res[0] - U.CO - U.FU * (s > 0) * res[1] / 1440, places=9); self.assertEqual(X[i, j, t, pa, g], a + res[1]); n_ += 1
        self.assertGreater(n_, 50)
    def test_una_alla_volta(self): self.assertEqual(list(U.fila(np.array([1, 3, 5, 9]), np.array([5, 9, 8, 10]), np.ones(4, bool))), [0, 2, 3])
if __name__ == "__main__": unittest.main()
