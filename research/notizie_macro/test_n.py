import unittest, numpy as np, pandas as pd, n as N
class T(unittest.TestCase):
    def test_dopo(self): s = pd.Series([0, 1, 0, 0, 0, 0, 1, 1, 0], pd.date_range("2020-01-01", periods=9)).astype(bool); self.assertEqual(list(N.dopo(s, 3).astype(int)), [0, 0, 1, 1, 1, 0, 0, 1, 1])
    def test_misura(self): m = N.mis(np.array([.1, -.5, .2])); self.assertAlmostEqual(m["conto"], 6e4 * 1.1 * .5 * 1.2); self.assertAlmostEqual(m["calo"], .5)
if __name__ == "__main__": unittest.main()
