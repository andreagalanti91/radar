import sys, unittest, numpy as np, q; sys.path.append(str(q.Q.parent / "dwell_copertura")); import h
B = q.Mon("BTC"); B.C = B.C.copy(); B.O, B.H, B.L = B.O.copy(), B.H.copy(), B.L.copy()
class T(unittest.TestCase):
    def test_base_uguale_alla_versione_online(self):
        a = B.opera(); b = h.opera(B, (0, 1, 2, 0, 1, 2)); i = np.argsort(b["e"]); self.assertEqual(len(a["e"]), 528); np.testing.assert_array_equal(a["e"], b["e"][i]); np.testing.assert_allclose(a["r"], b["r"][i], atol=1e-12); np.testing.assert_array_equal(a["x"], b["x"][i])
    def test_meta_e_pari_come_il_motore_precedente(self):
        a = B.opera((5,)); E = B.eventi(0, 0); r = B.esiti(E, 2, 4); d = {}; [d.setdefault((int(e), int(s)), x) for e, s, x in zip(E["e"], E["s"], r)]
        for e, s, x, y in zip(*(a[k][a["T"] >= .01] for k in ("e", "s", "r", "x"))):      # sotto l'1% il motore precedente aspettava comunque l'1%
            z = d[(int(e), int(s))]; self.assertAlmostEqual(x, z[0], 9); self.assertEqual(y, z[1])
    def test_niente_futuro(self):
        """Cambiando i prezzi dopo un ingresso, l'ingresso e i filtri non cambiano."""
        for v in ((2, 3), (1, 9, 10, 11), (6,)):
            a = B.opera(v); j = len(a["e"]) // 2; e = int(a["e"][j]) + 1; s = [x.copy() for x in (B.O, B.H, B.L, B.C)]; vv = B.v.copy(); B.O[e:] *= 1.1; B.H[e:] *= 1.1; B.L[e:] *= 1.1; B.C[e:] *= 1.1; B.v[e + 1:] += 1e12; B.tt.clear(); b = B.opera(v); B.O[:], B.H[:], B.L[:], B.C[:] = s; B.v[:] = vv; B.tt.clear()
            for k in ("e", "s", "p", "S", "T"): np.testing.assert_allclose(a[k][:j + 1], b[k][:j + 1])
    def test_pari_e_tempo(self):
        a = B.opera((4,)); self.assertGreater((a["mot"] == 3).sum(), 0); self.assertTrue((a["r"][a["mot"] == 3] <= 0).all()); a = B.opera((7,)); self.assertLessEqual((a["x"] - a["e"]).max(), 1440)
unittest.main()
