import unittest, numpy as np, pandas as pd, e as E
def finto(n=60000, seme=1):
    r = np.random.default_rng(seme); C = 100 * np.exp(np.cumsum(r.normal(0, .0004, n))); O = np.r_[100, C[:-1]]; w = np.abs(r.normal(0, .0002, (2, n))) * C; x = np.c_[O, np.maximum(O, C) + w[0], np.minimum(O, C) - w[1], C]; t = 25_000_000 + np.arange(n); return t, x, (t - 25_000_000) // 1440, t % 1440, np.full(n, 2026)
class T(unittest.TestCase):
    def test_niente_futuro(self):
        a = finto(); z = E.Mer("x", *a); o = z.corri(2026, 2026); f = 40000; k = z.corri(2026, 2026); q = E.Mer("x", *(v[:f] for v in a)).corri(2026, 2026); m = o[o.u < f - 2]; pd.testing.assert_frame_equal(m, q[q.e.isin(m.e)].reset_index(drop=True).set_index(m.index)); self.assertGreater(len(m), 20)
    def test_media_lenta(self):
        a = finto(9000); z = E.Mer("x", *a); i = 7777; b = a[0] // 5; ul = [z.C[np.nonzero(b == j)[0][-1]] for j in np.unique(b[:i + 1]) if (j + 1) * 5 - 1 <= a[0][i]]; v = ul[0]
        for c in ul[1:]: v += (c - v) * 2 / 201
        self.assertAlmostEqual(z.ema[2][i], v, 9)
    def test_regole(self):
        a = finto(seme=4); z = E.Mer("x", *a); o = z.corri(2026, 2026); self.assertLessEqual(o.groupby("g").size().max(), 2)
        for g, x in o.groupby("g"): self.assertFalse((x.netto.values[:-1] > 0).any())
        for x in o.itertuples():
            i = x.e - 1; e1 = z.ema[0]; d = x.d; self.assertTrue(all((z.C[i] - v[i]) * d > 0 for v in z.ema)); self.assertTrue(.5 * x.r <= x.T <= x.r + 1e-12)
            s = z.L[i - 14:i + 1].min() if d > 0 else z.H[i - 14:i + 1].max(); self.assertAlmostEqual(x.p * (1 - d * x.r), s * (1 - d * 3e-5), 6); S, B = x.p * (1 - d * x.r), x.p * (1 + d * x.T); m = 0
            for j in range(x.e, z.fine[np.searchsorted(z.fine, x.e)] + 1):
                if (z.L[j] <= S) if d > 0 else (z.H[j] >= S): m = 1; break
                if (z.H[j] >= B) if d > 0 else (z.L[j] <= B): m = 2; break
            self.assertEqual((x.u, x.mot), (j, m or 4))
    def test_costi_del_post(self): z = E.Mer("x", *finto(5000), costo="nq"); ci, ct, cs = z.costi(28177.25); self.assertAlmostEqual((20 / 28177.25 - ci + .25 / 28177.25 - ct) * 28177.25 * 2 * 15, 581.70, 2)      # senza lo scivolamento è il conto del post
if __name__ == "__main__": unittest.main()
