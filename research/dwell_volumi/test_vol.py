import types, unittest, numpy as np, vol as V
def Z(*r): a = np.array(r, float); return types.SimpleNamespace(O=a[:, 0], H=a[:, 1], L=a[:, 2], C=a[:, 3], n=len(a))
class T(unittest.TestCase):
    def test_tutto(s):
        z = Z((100, 100, 100, 100), (100, 100.5, 99.5, 100), (100, 100, 97.5, 98)); r, u, _ = V.esci(z, 0, -1, 100, 101, 98, False, V.CT); s.assertEqual(u, 2); s.assertAlmostEqual(r, .02 - .0009)
        z = Z((100, 100, 100, 100), (102, 103, 101.5, 102)); s.assertAlmostEqual(V.esci(z, 0, -1, 100, 101, 98, False, V.CT)[0], -.02 - .0014)
    def test_meta(s):
        z = Z((100, 100, 100, 100), (100, 100, 98.9, 99), (99, 100.1, 98.5, 100)); r, u, _ = V.esci(z, 0, -1, 100, 101, 97, True, V.CT); s.assertEqual(u, 2); s.assertAlmostEqual(r, .5 * (.01 - .0002) - .0007 - .5 * .0007)
        z = Z((100, 100, 100, 100), (100, 100, 98.9, 99), (99, 99, 96.5, 97)); s.assertAlmostEqual(V.esci(z, 0, -1, 100, 101, 97, True, V.CT)[0], .5 * .0098 + .5 * .0298 - .0007)
    def test_niente_futuro(s):
        """Cambiare i prezzi dopo l'ingresso non cambia né i segnali né i prezzi d'ingresso."""
        z = V.h.Mon("BTC"); P = V.prepara(z); M = P["su"] & P["poco"]; i = np.flatnonzero(M.any(1))[1500]; j = int(np.argmax(M[i])); t = int(P["t"][i, j])
        C, v = z.C.copy(), z.v.copy(); C[t:] *= 1.1; v[t + 1:] += 1e6; z.C, z.v = C, v; N = V.prepara(z); s.assertEqual(int(np.argmax((N["su"] & N["poco"])[i])), j); np.testing.assert_array_equal(N["su"][i, :j + 1], P["su"][i, :j + 1]); np.testing.assert_array_equal(N["calo"][i, :j + 1], P["calo"][i, :j + 1])
if __name__ == "__main__": unittest.main()
