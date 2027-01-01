import types, unittest, numpy as np, motore as M, unica as U
def riga(e, d, p, tipo, r, x, mot, S=.025, c=.0002): return [e, d, p, c, S, .02, tipo, r, x, -.01, mot]
class T(unittest.TestCase):
    def z(s, C): C = np.array(C, float); return types.SimpleNamespace(O=C, H=C, L=C, C=C, n=len(C), anno=np.full(len(C), 2026))
    def test_gira(s):
        z = s.z([100] * 5 + [101] * 10); F = U.unica(z, np.array([riga(1, -1, 100, 0, -.017, 12, 1), riga(6, 1, 101, 1, .02, 10, 2, c=.0007)])); s.assertEqual(len(F), 2); s.assertEqual((F[0, 8], F[0, 10]), (6, 5)); s.assertAlmostEqual(F[0, 7], -.01 - .0002 - .0007)
    def test_resta(s):
        z = s.z([100] * 15); F = U.unica(z, np.array([riga(1, 1, 100, 0, .01, 12, 2), riga(6, 1, 100, 1, .02, 10, 2), riga(7, -1, 100, 0, .02, 9, 2)])); s.assertEqual(len(F), 1)
    def test_conto(s):
        z = s.z([100, 100, 99, 101, 102]); c = U.conto(z, [np.array([riga(1, 1, 100, 0, .0196, 4, 2, S=.0241, c=0.0002)])]); s.assertEqual(c["fine"], round(6e4 * (1 + .005 / .025 * .0196))); s.assertAlmostEqual(c["calo"], round(100 * .2 * (.01 + .0002), 1))
    def test_infraday(s):
        M.estendi(); z = M.h.Mon("BTC"); S = U.segnali(z, M.eventi(z)); c = U.conto(z, [U.sola(z, S, 0)]); s.assertEqual((c["n"], c["fine"]), (528, 85532))
if __name__ == "__main__": unittest.main()
