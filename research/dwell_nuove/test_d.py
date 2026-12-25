import unittest, numpy as np, d, o
Z = d.Mon("ETH")
for k in ("O", "H", "L", "C"): setattr(Z, k, getattr(Z, k).copy())
class T(unittest.TestCase):
    def test_livelli_e_profilo_solo_passati(self):
        g = 2000; a = Z.profilo(5)[g].copy(); s = Z.h15.copy(), Z.l15.copy(); Z.h15[g * 96:] *= 1.2; Z.l15[g * 96:] *= 1.2; Z.pro.clear(); np.testing.assert_allclose(a, Z.profilo(5)[g]); Z.h15, Z.l15 = s; Z.pro.clear(); np.testing.assert_allclose(Z.lv[g], Z.D.liv[g])
    def test_niente_futuro(self):
        for f in d.GRI:
            v = d.GRI[f][0]; a = d.FU[f](Z, v); self.assertGreater(len(a["e"]), 20, f); j = int(len(a["e"]) * .6); e = int(a["e"][j]) + 1; sal = {k: getattr(Z, k).copy() for k in ("O", "H", "L", "C", "c15", "h15", "l15", "cl")}
            for k in ("O", "H", "L", "C"): getattr(Z, k)[e:] *= 1.15
            Z.c15 = Z.C[14::15].copy(); Z.h15, Z.l15 = Z.H.reshape(-1, 15).max(1), Z.L.reshape(-1, 15).min(1); Z.cl = Z.C[1439::1440].copy(); Z.pro.clear(); Z.tt.clear(); b = d.FU[f](Z, v)
            for k in ("e", "s", "p", "S"): self.assertTrue(np.allclose(a[k][:j + 1], b[k][:j + 1]), (f, k))
            for k, x in sal.items(): setattr(Z, k, x)
            Z.pro.clear(); Z.tt.clear()
    def test_geometria(self):
        for f in d.GRI:
            for v in d.GRI[f]: a = d.FU[f](Z, v); self.assertTrue((np.diff(a["e"]) >= 0).all() and (a["S"] >= .004).all() and (a["S"] <= .1).all() and (a["T"] > 0).all() and (a["dur"] > 0).all(), (f, v))
unittest.main()
