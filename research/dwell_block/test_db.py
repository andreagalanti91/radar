"""python3 research/dwell_block/test_db.py"""
import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import db as X


def dati(seme=0, n=6000):
    r = np.random.default_rng(seme); v = np.where((np.arange(n) // 700) % 2 == 0, .004, .0008); C = 100 * np.exp(np.cumsum(r.normal(0, v))); O = np.r_[C[0], C[:-1]]; H, L = np.maximum(O, C) * 1.0005, np.minimum(O, C) * .9995
    return dict(O=O, H=H, L=L, C=C, F=np.zeros(n), aS=X.atr(H, L, C, 480), aD=X.atr(H, L, C, 480) * 8, d=np.cumsum(r.normal(0, 1, n)), w=np.ones(n))


class T(unittest.TestCase):
    def test_blocco_compresso(self):
        D = dati(); b = X.blocchi(D["H"], D["L"], D["C"]); self.assertGreater(len(b), 3)
        for i, lo, hi in b: self.assertTrue(lo <= D["C"][i] <= hi); self.assertGreaterEqual(np.mean((D["C"][i - 47:i + 1] >= lo) & (D["C"][i - 47:i + 1] <= hi)), .7)

    def test_niente_futuro(self):
        D = dati(1); m = 4000; b = X.blocchi(D["H"], D["L"], D["C"]); c = X.blocchi(D["H"][:m], D["L"][:m], D["C"][:m]); np.testing.assert_allclose([x[1] for x in b if x[0] < m], [x[1] for x in c])
        E = {k: v[:m] for k, v in D.items()}
        for v in X.VAR:
            a, z = [x for x in X.operazioni(D, b, v) if x[1] < m - 1], [x for x in X.operazioni(E, c, v) if x[1] < m - 1]; self.assertEqual([x[:3] for x in a], [x[:3] for x in z], v)

    def test_esito(self):
        O = np.array([100., 100, 101, 104, 104]); H = np.array([100., 101, 104, 105, 104]); L = np.array([100., 99.5, 100, 103, 104]); C = np.array([100., 101, 104, 104, 104]); F = np.zeros(5)
        u, r, k = X.esegui(O, H, L, C, F, 1, 1, 98.); self.assertEqual(u, 2); self.assertAlmostEqual(r, 2 - .001 * 204 / 2); self.assertAlmostEqual(k, .02)
        u, r, k = X.esegui(O, H, L, C, F, 1, 1, 99.6); self.assertEqual(u, 1); self.assertAlmostEqual(r, -1 - .001 * 199.6 / .4)        # stop prima dell'obiettivo
        self.assertIsNone(X.esegui(O, H, L, C, F, 1, 1, 100.5))


if __name__ == "__main__":
    unittest.main()
