import unittest, numpy as np, borsa as B
class T(unittest.TestCase):
    def P(s, *r): return np.array(r, float)
    def test_stop_e_obiettivo(s):
        P = s.P((101, 102, 100.5, 101), (101, 101, 99.9, 100), (100, 100.5, 99, 100), (100, 103, 99.5, 102)); r = B.opera(P, 1, 0, 4, 100, 98.5, 102); s.assertEqual(r[:3], (1, 3, 2)); s.assertAlmostEqual(r[3], .02 - .0004 - .0003 * 3 / 1440)
        P[2, 2] = 98; r = B.opera(P, 1, 0, 4, 100, 98.5, 102); s.assertEqual(r[:3], (1, 2, 1)); s.assertAlmostEqual(r[3], -.015 - .0009 - .0003 * 2 / 1440)
    def test_non_preso_e_short(s):
        P = s.P((101, 102, 100.5, 101), (101, 101, 100.1, 100.2)); s.assertEqual(B.opera(P, 1, 0, 2, 100, 98.5, 102)[0], -1); s.assertEqual(B.opera(P, -1, 0, 2, 101.5, 103, 100.2)[:3], (0, 1, 2))
    def test_salto_e_mark(s):
        P = s.P((100, 100, 100, 100), (97, 98, 96, 97.5)); s.assertAlmostEqual(B.opera(P, 1, 0, 2, 100, 98.5, 102)[3], -.03 - .0009 - .0003 * 2 / 1440)
        P = s.P((100, 100, 100, 100), (100, 100, 98, 99), (99, 103, 99, 103)); s.assertEqual(B.opera(P, 1, 0, 3, 100, 98.5, 102)[2], 1); s.assertEqual(B.opera(P, 1, 0, 3, 100, 98.5, 102, mark=lambda e, n, d: np.array([100, 99, 99.]))[2], 2)
    def test_come_lo_studio(s):
        """Su Binance, col minuto d'ingresso dello studio, l'esito è quello del simulatore in C."""
        z = B.h.Mon("BTC"); P = np.c_[z.O, z.H, z.L, z.C]; V, o = B.setup(z, 700 * 1440); d = [abs(B.opera(P, v[1], 0, 0, v[3], v[4], v[5], preso=v[0])[3] - w[0]) for v, w in zip(V, o)]; s.assertGreater(len(V), 300); s.assertLess(max(d), 1e-4)
if __name__ == "__main__": unittest.main()
