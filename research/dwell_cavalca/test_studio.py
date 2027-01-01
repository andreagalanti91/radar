import unittest, numpy as np, studio as S
class Z: pass
def mondo(pr):
    z = Z(); z.C = np.array(pr, float); z.O = np.r_[z.C[0], z.C[:-1]]; z.H = np.maximum(z.O, z.C); z.L = np.minimum(z.O, z.C); z.n = len(pr); return z
class T(unittest.TestCase):
    def e(s, pr, re, d=-1, T=.02, td=None): z = mondo(pr); return S.corri(z, np.full(9, float(d)) if td is None else td, np.array([[0, d, 100., .015, T]]), re)[0]
    def test_stop(s): r = s.e([100, 101, 102], "doppio"); s.assertAlmostEqual(r[0], -.0002 - .015 - .0007); s.assertEqual(r[3], 1)
    def test_metà_e_pari(s): r = s.e([100, 99, 97.9, 99, 100.5], "doppio"); s.assertAlmostEqual(r[0], -.0002 + .5 * (.02 - .0002) - .5 * .0007); s.assertEqual(r[3], 3)
    def test_doppio(s): r = s.e([100, 97.9, 95.9], "doppio"); s.assertAlmostEqual(r[0], -.0002 + .5 * (.02 - .0002) + .5 * (.04 - .0002))
    def test_insegue(s): r = s.e([100, 97.9, 90, 91, 93], "insegue 3%"); s.assertAlmostEqual(r[0], -.0002 + .5 * (.0198) + .5 * (1 - .9 * 1.03 - .0007)); s.assertEqual(r[3], 3)
    def test_tetto_15(s): r = s.e([100, 97.9, 84], "tendenza"); s.assertAlmostEqual(r[0], -.0002 + .5 * .0198 + .5 * (.15 - .0002))
    def test_gira(s): td = np.r_[-1., 1., 1., 1.]; r = s.e([100] + [97.9] * 1500, "tendenza", td=td); s.assertEqual((r[1], r[3]), (1440, 5))
    def test_long(s): r = s.e([100, 102.1, 110, 106], "insegue 3%", 1); s.assertAlmostEqual(r[0], -.0002 + .5 * .0198 + .5 * (1.1 * .97 - 1 - .0007) - 2 * .0003 / 1440 - .5 * 2 * .0003 / 1440, 5)
if __name__ == "__main__": unittest.main()
