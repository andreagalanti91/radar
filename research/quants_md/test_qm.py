"""Prove del motore: python -m unittest test_qm (dalla cartella)."""
import unittest
import numpy as np, pandas as pd
import qm as Q


class T(unittest.TestCase):
    def test_sharpe_corretto_esempio_della_scheda(self):
        """Scheda: Sharpe 2,1, 756 giorni, asimmetria −0,6, curtosi 7,5, 150 prove → circa 0,82."""
        s = 2.1 / 252 ** .5; se = np.sqrt((1 + .6 * s + 6.5 / 4 * s * s) / 755); self.assertAlmostEqual(Q.ND.cdf((s - Q.z_n(150) / 755 ** .5) / se), .82, 2)

    def test_pbo(self):
        g = np.random.default_rng; self.assertAlmostEqual(np.mean([Q.pbo(g(s).normal(0, 1, (240, 20)), 6) for s in range(600)]), .5, delta=.05); x = g(1).normal(0, 1, (800, 20)); x[:, 3] += .4; self.assertEqual(Q.pbo(x, 8), 0)

    def test_freno(self):
        ix = pd.date_range("2021-01-01", periods=6); e = pd.Series([1, .8, .8, .8, 1.6, 1.6], ix); f = pd.Series(1., ix)
        c, k = Q.freno({"A": e, "B": f}, {"A": [ix[0], ix[4]], "B": []}); self.assertEqual(k, [1., .25]); self.assertAlmostEqual(c.iloc[3], .9); self.assertAlmostEqual(c.iloc[-1], .9 + .4 * .25)
        self.assertAlmostEqual(Q.freno({"A": e, "B": f}, {"A": [ix[0], ix[4]], "B": []}, forza=[1, 1])[0].iloc[-1], 1.3)

    def test_spurgo(self):
        n = 60; p = np.full(n, 100.); p[40:43] = 95; p[43:] = 101; oi = np.full(n, 1000.); oi[40:] = 900; d = pd.DataFrame(dict(open=p, high=p + 1, low=p - 1, close=p, oi=oi))
        s = Q.spurghi(d, ore=5); self.assertEqual(len(s), 1); self.assertEqual(s[0][0], 44); self.assertAlmostEqual(s[0][1], 94 / 101 - 1)


if __name__ == "__main__": unittest.main()
