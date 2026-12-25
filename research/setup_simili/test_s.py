import unittest, numpy as np, s
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.t0, c.x = s.minuti("BTC")
    def test_foto_non_guarda_avanti(c):
        e = np.array([700 * 1440 + 480, 1500 * 1440 + 960]); a = s.foto(c.t0, c.x, e)
        for k, i in enumerate(e): y = c.x.copy(); y[i:] *= 1.7; np.testing.assert_allclose(s.foto(c.t0, y, e)[k], a[k])
    def test_esito_a_mano(c):
        x = np.full((3000, 5), 100.); x[10, 1] = 103.; x[20, 2] = 98.; e = np.array([5, 15]); o = s.esiti(x, e, 1, .015, .03, 1); c.assertEqual(o[:, 2].tolist(), [2, 1]); c.assertAlmostEqual(o[0, 0], .03 - .0009 - 6 * .0003 / 1440, 9); c.assertEqual(o[:, 1].tolist(), [10, 20])
        c.assertEqual(s.esiti(x, np.array([100]), -1, .015, .03, 1)[0, 2], 3); c.assertEqual(s.esiti(x, np.array([2500]), 1, .015, .03, 1)[0, 2], 0)      # non ancora concluso
        c.assertEqual(s.primo(x, e, .02, .03, 1).tolist(), [2, 1])
    def test_simili_solo_chiusi_e_distanziati(c):
        r = np.random.default_rng(0); P = r.normal(size=(3000, 4)).astype(np.float32); t = np.arange(3000) * 240; ch = t + 5000; o = s.simili(P[2000:2010], t[2000:2010], P, t, ch, np.zeros(3000, int), 20)
        for k, v in enumerate(o): c.assertTrue((ch[v] < t[2000 + k]).all()); w = np.sort(t[v]); c.assertGreaterEqual(np.diff(w).min(), 1440); 
        d = ((P[2000] - P[:1979]) ** 2).sum(1); c.assertEqual(o[0][0], d.argmin())
if __name__ == "__main__": unittest.main()
