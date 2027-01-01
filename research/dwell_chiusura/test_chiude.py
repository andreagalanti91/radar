import unittest, numpy as np, chiude as C
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.z = C.carica(); c.E = C.M.eventi(c.z)
    def test_base_uguale_al_motore(s):
        """V0 dà le stesse operazioni Infraday del motore in C con le uscite degli avvisi."""
        import sys; sys.path.insert(0, str(C.Q.parent / "dwell_cavalca")); import studio as S; z = s.z; a = C.parteB(z, s.E, 0, 0); a = a[a[:, 5] == 0]; E = s.E["rimbalzo"]; St, T = S.dist(E); k = (E[:, 8] > 0) & (E[:, 5] >= .03); x = np.c_[E[:, :3], St, T][k]; o = np.zeros((len(x), 4)); x = np.ascontiguousarray(x)
        S.Z(S.Ld(z.n), *(S.pt(v) for v in (z.O, z.H, z.L, z.C)), S.pt(np.zeros(z.n // 1440 + 2)), S.pt(x), len(x), 0, S.Dd(0), S.Dd(1.), S.Ld(14400), S.pt(o)); i = C.M.scelti(x, o, np.ones(len(x), bool)); s.assertEqual(len(i), len(a)); np.testing.assert_allclose(o[i, 0], a[:, 2], atol=1e-9)
    def test_volumi_allineati(s):
        """Volume Binance spot dell'ora uguale alla somma dei minuti dell'archivio."""
        z = s.z; b = np.arange(1500, z.n // 60 - 24, 997) * 60; np.testing.assert_allclose(np.nanmedian(z.V[0, b // 60 - 1 + z.dh] / (z.v[b] - z.v[b - 60])), 1, rtol=1e-3)
    def test_niente_futuro(s):
        z = s.z; E = s.E["rimbalzo"]; A = C.parteA(z, E); t = z.n - 300 * 1440; V, cl, oi = z.su.copy(), z.C, z.oi.copy(); z.su[:, t // 60 + z.dh:] ^= True; z.oi = np.r_[z.oi[:C.pos.indice(z, t) + 1], z.oi[C.pos.indice(z, t) + 1:] * 2]; B = C.parteA(z, E); z.su, z.oi = V, oi; k = A["anno"] < 2026; np.testing.assert_array_equal(A["v"][k], B["v"][k]); np.testing.assert_allclose(A["o"][k], B["o"][k])
if __name__ == "__main__": unittest.main()
