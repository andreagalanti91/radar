import unittest, numpy as np, h, s
z = h.Mon("BTC"); T = h.archivio(z, scala=True)
class P(unittest.TestCase):
    def test_archivio_uguale_agli_studi(self): f, c = h.conto(T, h.forte(T), 2018); self.assertEqual((c["n"], round(c["fine"])), (524, 81514)); f, c = h.conto(T, h.forte(T), 2018, o="o3", R=s.rischio(h.SCA[0], .015)); self.assertEqual(round(c["fine"]), 73568)
    def test_niente_futuro(self):
        i = 5000; x = T["x"][i:i + 1]; e = int(x[0, 0]); k = {n: getattr(z, n).copy() for n in "OHLC"}; v, tk = z.v.copy(), z.tk.copy()
        for n in "OHLC": w = k[n].copy(); w[e:] *= 3; setattr(z, n, w)
        z.v[e + 1:] *= 5; z.tk[e + 1:] *= 5; X, F = h.dati(z, x); [setattr(z, n, k[n]) for n in "OHLC"]; z.v[:], z.tk[:] = v, tk; np.testing.assert_allclose(X[0], T["X"][i]); np.testing.assert_allclose(F[0], T["F"][i])
    def test_passato(self): P = h.passato({"BTC": T}, 2022); self.assertEqual(len(P[2]), (T["yx"] < 2022).sum()); self.assertLess(P[3].max(), 2022)
    def test_metodi_trovano_uno_schema_vero(self):
        r = np.random.default_rng(0); n = 6000; X = r.normal(size=(n, 25)); F = r.normal(size=(n, 44)); y = 2015 + np.arange(n) // 1000; w = np.arange(n) // 20; b = (X[:, 3] > .5) & (X[:, 7] > .5); R = np.where(r.random(n) < np.where(b, .75, .4), 1., -1.); a = slice(0, 5000); N = (X[5000:], F[5000:]); si, ok = h.regole((X[a], F[a], R[a], y[a], w[a]), N); self.assertTrue(any({i[0], j[0]} == {3, 7} for i, j in ok)); c, d, u, _ = h.voti((X[a], F[a], R[a], y[a]) + (w[a],), N); self.assertGreater(b[5000:][c].mean(), .8)
    def test_caso_non_inventa_regole(self): r = np.random.default_rng(1); n = 6000; X = r.normal(size=(n, 25)); R = r.choice([-1., .9], n); self.assertLess(len(h.regole((X, X, R, 2015 + np.arange(n) // 1000, np.arange(n) // 20), (X[:9], X[:9]))[1]), 12)
if __name__ == "__main__": unittest.main()
