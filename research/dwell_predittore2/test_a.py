"""I dati di un istante non cambiano se cambiano i prezzi dopo; l'esito è quello trovato a mano."""
import unittest, numpy as np, pandas as pd, a as A
class D:
    def __init__(s, ng): s.ng = ng
    def fonte(s, mem, _): n = 4 if not mem else 8; v = np.tile(100 * (1 + np.linspace(-.06, .06, n)), s.ng); return np.arange(s.ng + 1) * n, v, None
class Z:
    def __init__(s, C): s.C = C; s.O = np.r_[C[0], C[:-1]]; s.H, s.L = np.maximum(s.O, C) * 1.0003, np.minimum(s.O, C) * .9997; s.n = len(C); s.g0 = pd.Timestamp("2018-01-01"); s.anno = np.full(s.n, 2018); s.D = D(s.n // 1440)
class T(unittest.TestCase):
    def test(self):
        r = np.random.default_rng(0); C = 100 * np.exp(np.cumsum(r.normal(0, .0006, 75 * 1440)) * .5); a = A.istanti(Z(C), 240); e = int(np.median(a[:, 0])); C2 = C.copy(); C2[e:] *= 1 + r.normal(0, .01, len(C) - e); b = A.istanti(Z(C2), 240); m = a[:, 0] <= e; self.assertGreater(m.sum(), 50); np.testing.assert_allclose(a[m][:, :24], b[b[:, 0] <= e][:, :24]); z = Z(C)
        for q in a[:: max(1, len(a) // 60)]:
            i = int(q[0]); s, l = q[1], q[2]; t = next((k for k in range(4320) if (z.H[i + k] >= l * .999 if s > 0 else z.L[i + k] <= l * 1.001)), 9999); self.assertEqual((t < 1440, t < 4320), (bool(q[24]), bool(q[25]))); self.assertLessEqual(q[26], q[25])
if __name__ == "__main__": unittest.main()
