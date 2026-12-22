import unittest
import numpy as np, pandas as pd
import ml as M

rg = np.random.default_rng(3); R = rg.normal(0, .02, (300, 6)); C = np.sign(rg.normal(size=(300, 2))); T = {"l1": M.l1, "l2": M.l2, "l3": M.l3, "l4": lambda r: M.l4(r, C[:len(r)])}


class Prova(unittest.TestCase):
    def test_niente_futuro(s):
        Z = R.copy(); Z[200:] = rg.normal(.1, .3, (100, 6))
        for n, f in T.items():
            with s.subTest(n): np.testing.assert_allclose(f(R)[:200], f(Z)[:200]); s.assertGreater(np.abs(f(R)[210:] - f(Z)[210:]).max(), .01)

    def test_pesi(s):
        for n, f in T.items():
            W = f(R); s.assertTrue((W >= 0).all() and (W.sum(1) <= 1 + 1e-9).all(), n); s.assertEqual(W[:M.MINIMO - 1].sum(), 0)
        np.testing.assert_allclose(M._tetto(np.array([9., 1, 1, -2])), [.4, .3, .3, 0]); np.testing.assert_allclose(M._tetto(np.array([1., 0, 0])), [.4, 0, 0])

    def test_impara(s):
        Z = R.copy(); Z[:, 2] += .01
        for n in ("l1", "l3"): s.assertEqual(T[n](Z)[-1].argmax(), 2, n)
        s.assertGreater(M.l2(Z)[-1, 2], 0)
        s.assertGreater(T["l4"](Z)[150:, 2].mean(), 1 / 6)

    def test_conto(s):
        r = np.array([[.1, 0], [.1, 0], [0., .2]]); W = np.array([[1., 0], [1, 0], [0, 0]]); np.testing.assert_allclose(M.conto(r, W, .01), [0, .1 - .01, 0])
        s.assertEqual(M.num(pd.Series([.1, -.1]))["dd"], -10.0)


if __name__ == "__main__": unittest.main()
