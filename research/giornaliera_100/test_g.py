import unittest, numpy as np, pandas as pd, g as G
def finto(gg=60, seme=2):
    r = np.random.default_rng(seme); C = 100 * np.exp(np.cumsum(r.normal(0, .0006, gg * G.N))).reshape(gg, G.N); O = np.c_[np.r_[100, C[:-1, -1]] * (1 + r.normal(0, .003, gg)), C[:, :-1]]; H = np.maximum(O, C) * 1.0003; L = np.minimum(O, C) * .9997; return dict(A=np.array([O, H, L, C, r.uniform(1, 2, C.shape)]), d=pd.DatetimeIndex(pd.bdate_range("2020-03-24", periods=gg)), fin=np.full(gg, G.N - 1), rot=np.zeros(gg, bool), costo="cripto")
class T(unittest.TestCase):
    def test_niente_futuro(self):
        """Cambiando i prezzi da un minuto in poi, ingressi e uscite precedenti non cambiano."""
        D = finto(); z = G.M("x", D); r = np.random.default_rng(1); n = 0
        for g in range(20, 60, 3):
            for t in (45, 130, 250):
                B = dict(D, A=D["A"].copy()); B["A"][:4, g, t:] *= 1 + r.normal(0, .02); B["A"][:4, g + 1:] *= 1.1; q = G.M("x", B)
                for v in G.VAR:
                    a, b = z.giorno(g, *v), q.giorno(g, *v); k = lambda L: [(e, p, s) for e, p, u, x, s in L if e < t] + [(u, x) for e, p, u, x, s in L if u < t]; self.assertEqual(k(a), k(b), (v, g, t)); n += len(k(a))
        self.assertGreater(n, 300)
    def test_stop_e_obiettivo(self):
        z = G.M("x", finto()); O = z.O[5]; e, p, u, x, s = z.tieni(5, 10, 1, O[10] * .997, O[10] * 1.004); m = next((j for j in range(10, 390) if z.L[5, j] <= O[10] * .997 or z.H[5, j] >= O[10] * 1.004), 389); self.assertEqual((e, u), (10, m))
    def test_conto(self): z = G.M("x", finto()); r, l, T = z.serie("prima candela", 15); i = next(i for i, t in enumerate(T) if t); e, p, u, x, s = T[i][0]; self.assertAlmostEqual(r[i], (x / p - 1) * s - .0014); self.assertEqual(e, 15)
if __name__ == "__main__": unittest.main()
