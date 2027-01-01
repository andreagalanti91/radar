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
        z = V.h.Mon("BTC"); P = V.prepara(z); M = P["su"] & P["calo"]; i = np.flatnonzero(M.any(1))[3000]; t = P["t"][i, np.argmax(M[i])]
        C, v = z.C.copy(), z.v.copy(); z.C[t:] *= 1.1; z.v[t + 1:] += 1e6; j = int(np.argmax(M[i])); k = P["e"][i]; l, d = P["l"][i], P["d"][i]; ol = (z.C[t - 1] / l - 1) * -d; s.assertTrue(.003 <= ol <= .015); v1 = [z.v[k + 60 * q] - z.v[k + 60 * (q - 1)] for q in range(1, j + 2)]; s.assertLessEqual(v1[-1], .5 * max(v1)); z.C[:] = C; z.v[:] = v
if __name__ == "__main__": unittest.main()
