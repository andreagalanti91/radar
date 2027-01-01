"""Il futuro non entra: tagliando i dati, segnali e livelli già noti restano uguali."""
import unittest, numpy as np, metodo_video as M
class T(unittest.TestCase):
    def test_perni_senza_futuro(self):
        h, l = M.barre(60); k = 20000; A = M.perni(h, l); B = M.perni(h[:k], l[:k]); self.assertEqual([a for a in A if a[0] < k - 3], B); self.assertGreater(len(B), 1000)
    def test_livelli_senza_futuro(self):
        g = next(g for g in range(2000, 2007) if (g + M.LUN) % 7 == 0); v = {t: M.livelli(t, g) for t in M.LIV}; a, b, c, d = (x.copy() for x in (M.H15, M.L15, M.H4, M.L4)); M.H15[g * 96:] = M.L15[g * 96:] = 1e6; M.H4[g * 6:] = M.L4[g * 6:] = 1e5; M.H15[g * 96:] = M.L15[g * 96:] = 1e5; M._S.clear()
        for t in M.LIV: np.testing.assert_allclose(M.livelli(t, g), v[t]); self.assertGreater(len(v[t]), 1)
        M.H15[:], M.L15[:], M.H4[:], M.L4[:] = a, b, c, d; M._S.clear()
    def test_regola(self):
        t = 50 * 60; PE = [(100, -1, 100.), (105, 1, 104.), (110, -1, 101.)]; K = [np.array([100.5, 108.])] * (M.n // 1440 + 1); o, c = M.O.copy(), M.Cf.copy(); M.O[:] = 102.; M.Cf[:] = 103.
        F = M.segnali(PE, K, 60); self.assertEqual(len(F), 1); self.assertEqual((F[0][0], F[0][1], F[0][5]), (114 * 60, 1, 0)); self.assertAlmostEqual(F[0][3], 1 - 99.9 / 102); self.assertAlmostEqual(F[0][4], 108 / 102 - 1.001)
        F = M.segnali([(100, -1, 100.), (105, 1, 104.), (110, -1, 99.)], K, 60); self.assertEqual((F[0][1], F[0][5]), (-1, 1)); self.assertAlmostEqual(F[0][3], 104 * 1.001 / 102 - 1); M.O[:], M.Cf[:] = o, c
if __name__ == "__main__": unittest.main()
