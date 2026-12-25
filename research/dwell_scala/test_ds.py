import unittest, numpy as np, pandas as pd, ds, dl_levels as dl
D = ds.Dati("BTC")
class T(unittest.TestCase):
    def test_livelli_uguali_alla_definizione(self):
        d = D.d; n = 0
        for g in (400, 1500, 2600, 3300):
            w = d.iloc[(g - 10) * 96:g * 96]; x = dl.dwell_levels(w.low.values, w.high.values, w.q.values); np.testing.assert_allclose(np.sort(np.asarray(x[0] if isinstance(x, tuple) else x, float)), D.liv[g], rtol=1e-9); n += len(D.liv[g])
        self.assertGreater(n, 10)
    def test_operazioni_rifatte_in_python(self):
        H, L, O, C = D.H, D.L, D.O, D.C
        for v in (("oggi", "uno", 1, "short", 0), ("ritorno3", "uno", 1, "entrambi", 0), ("ritorno7", "uno", 2, "long", 1)):
            t = D.opera(v); self.assertGreater(len(t), 30); self.assertTrue((t[1:, 0] > t[:-1, 1]).all())
            for r in t[:: max(1, len(t) // 60)]:
                e, x, s, P = int(r[0]), int(r[1]), -r[2], r[7]; ob = P * (1 - s * (.01 if v[2] == 1 else .02)); st = P * (1 + s * r[4]); self.assertTrue(H[e] >= P * 1.0005 if s > 0 else L[e] <= P * .9995); self.assertTrue(((P - C[e - 4:e]) * s > 0).all())
                for y in range(e, x + 1):
                    if (H[y] >= st * (1 - 1e-12)) if s > 0 else (L[y] <= st * (1 + 1e-12)): px = st if y == e or (O[y] - st) * s <= 0 else O[y]; m = 1; break
                    if y > e and ((L[y] <= ob) if s > 0 else (H[y] >= ob)): px = ob; m = 2; break
                else: px = C[x]; m = 0
                self.assertEqual((y, m), (x, int(r[8]))); f = (y - e + (0 if m else 0) + 1) * .0003 / 96 if s < 0 else 0; self.assertAlmostEqual(r[3], (P - px) * s / P - .0014 - f, places=8)
    def test_niente_futuro(self):
        v = ("ritorno3", "due", 0, "entrambi", 1); a = D.opera(v, a="2022-01-01"); b = D.opera(v); k = len(a) - 1; np.testing.assert_allclose(a[:k], b[:k])
    def test_primo_ritorno(self):
        off, lv, e = D.fonte(True); t = D.opera(("ritorno7", "uno", 1, "short", 0))
        for r in t[::15]:
            l = r[7] / .999; b = int(r[0]); self.assertFalse(((D.L[b - 672:b] <= l * 1.001) & (D.H[b - 672:b] >= l * .999)).any())
    def test_scala_prezzo_medio(self):
        t = D.opera(("oggi", "tre", 1, "short", 0)); self.assertEqual(set(t[:, 5]), {1, 2, 3}); s = t[(t[:, 8] == 1)]; self.assertTrue((s[:, 5] == 3).all()); np.testing.assert_allclose(-s[:, 3], s[:, 4] + .0014, atol=.03)
if __name__ == "__main__": unittest.main()
