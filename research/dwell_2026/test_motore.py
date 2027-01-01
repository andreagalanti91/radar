import unittest, numpy as np, motore as M
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): M.estendi(); c.z = M.h.Mon("BTC"); c.E = M.eventi(c.z)
    def test_infraday(s):
        """Rimbalzo, corsa 3%, del giorno, stop 1,5% sull'ingresso: stesse operazioni del conto pubblicato (528 fino al 24/12), numero vicino."""
        E = s.E["rimbalzo"]; o, R = M.uscita(s.z, E, (1, 0, 1, 0)); i = M.scelti(E, o, M.maschera(E, (2, 0, 0, 1))); s.assertLess(abs(len(i) - 528), 20); s.assertGreater(M.conto(o[i, 0], o[i, 2], R[i])[0], 78000)
    def test_coda(s):
        """Nella parte comune i prezzi aggiunti coincidono con l'archivio."""
        c = np.load(M.Q / "cache/btc_coda.npy"); i = (c[:, 0] - s.z.g0.value // 60_000_000_000).astype(int); np.testing.assert_allclose(s.z.C[i], c[:, 4]); s.assertEqual(i[-1], s.z.n - 1)
    def test_niente_futuro(s):
        """Con i prezzi tagliati dopo un certo minuto gli eventi precedenti non cambiano."""
        z = s.z; t = z.n - 400 * 1440; C, O, v = z.C, z.O, z.v; z.C, z.O, z.v = C.copy(), O.copy(), v.copy(); z.C[t:] *= 1.07; z.O[t + 1:] *= 1.07; z.v[t + 1:] *= 1.3; N = M.eventi(z); z.C, z.O, z.v = C, O, v
        for f in M.FAM: a, b = (x[x[:, 0] < t] for x in (s.E[f], N[f])); np.testing.assert_allclose(a, b)
if __name__ == "__main__": unittest.main()
