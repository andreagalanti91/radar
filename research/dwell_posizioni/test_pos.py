import unittest, numpy as np, pos as P
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.z = P.carica(P.h.Mon("BTC")); c.F = P.r.forti(c.z)
    def test_livelli_uguali_al_tool(s):
        L = P.livelli(P.profili(s.z.D.d)); a = s.z.D.liv; s.assertEqual(len(L), len(a)); [np.testing.assert_allclose(L[g], a[g]) for g in range(11, len(a))]
    def test_posizioni_solo_passato(s):
        z, F = s.z, s.F; k = np.nonzero(z.anno[F["e"]] == 2023)[0][5]; a = P.condizioni(z, F)[k]; i = P.indice(z, F["e"][k]); old = z.oi, z.ls, z.pr; z.oi, z.ls, z.pr = (x.copy() for x in old); z.oi[i + 1:] *= 3; z.ls[i + 1:] *= 3; z.pr[i + 1:] += 1; b = P.condizioni(z, F)[k]; z.oi, z.ls, z.pr = old; np.testing.assert_array_equal(a, b); t = i * 5 + P.T0; s.assertLessEqual(t, F["e"][k] + z.t0 + P.T0 - P.RIT)
    def test_condizioni_a_mano(s):
        z, F = s.z, s.F; c = P.condizioni(z, F); k = np.nonzero(z.anno[F["e"]] >= 2022)[0][::9]
        for n in k:
            i = (F["e"][n] + z.t0 - 10) // 5; s.assertEqual(c[n, 0], float(z.oi[i] < z.oi[i - 288]))
            s.assertEqual(c[n, 1], float(z.pr[i] > z.pm[i]) if F["d"][n] < 0 else float(z.pr[i] < z.pm[i]))
        s.assertTrue(np.isnan(c[z.anno[F["e"]] == 2018]).all())
    def test_livelli_posizioni(s):
        """Peso solo dove si aprono posizioni; il giorno g usa i 10 giorni prima."""
        d = s.z.D.d.iloc[:96 * 14]; w = np.zeros(len(d)); w[96 * 3 + 7] = 5.; L = P.livelli(P.profili(d, w), solo=True); r = d.iloc[96 * 3 + 7]
        s.assertEqual([len(x) > 0 for x in L], [False] * 10 + [True] * 4); s.assertTrue(all(r.low * .998 <= x <= r.high * 1.002 for x in L[11]))
        w[96 * 13] = 99.; M = P.livelli(P.profili(d, w), solo=True); np.testing.assert_allclose(M[13], L[13])
    def test_aperture_minuto_giusto(s):
        z = s.z; a = P.aperture(z); n = 96 * 1500 + 13; i = (n * 15 + z.t0) // 5; s.assertAlmostEqual(a[n], max(0, z.oi[i + 3] - z.oi[i]))
    def test_guida_su_se_stessa(s):
        """La stessa moneta come guida: il livello toccato risulta quasi sempre vicino (non quando il minuto del tocco salta più dello 0,3%)."""
        g = P.guida(s.z, s.F, s.z); s.assertGreater(np.nanmean(g), .8)
    def test_con_ripristina(s):
        a = s.z.D.liv
        with P.Con(s.z, [np.array([])] * len(a)): s.assertEqual(len(P.r.forti(s.z)["e"]), 0)
        s.assertIs(s.z.D.liv, a); np.testing.assert_array_equal(P.r.forti(s.z)["e"], s.F["e"])
    def test_largo_regole(s):
        z = s.z; L = P.livelli(P.profili(z.D.d), 30, .015, .03)
        s.assertTrue(all(np.diff(np.log(x)).min(initial=9) >= .029 for x in L))
        with P.Con(z, L): t = P.larghi(z, (30, 3, .05))
        s.assertTrue((t["e"][1:] > t["x"][:-1]).all()); s.assertTrue((t["r"] <= .151).all()); s.assertTrue((np.abs(t["per"] - .0499 - .0009) < .0015).all()); s.assertTrue(((t["x"] - t["e"]) <= 43200).all())
if __name__ == "__main__": unittest.main()
