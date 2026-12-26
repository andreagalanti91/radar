import pickle, unittest, numpy as np, r, h
z = h.Mon("BTC"); F = r.forti(z)
class T(unittest.TestCase):
    def test_come_lo_studio(self):       # stessa base di dwell_scaletta e dwell_schemi: 524 operazioni, 81.514 $
        t = pickle.load(open(r.Q.parent / "dwell_schemi/cache/T.pkl", "rb"))["BTC"]; k = h.forte(t); S, T_, ok, per = r.piano(F); o = r.esiti(z, F, S, T_); self.assertEqual(len(o), k.sum()); np.testing.assert_allclose(o[:, 0], t["o"][k, 0], atol=1e-9); c = r.conto(r.corri(z, F)); self.assertEqual(c["n"], 524); self.assertLess(abs(c["fine"] - 81514), 30); self.assertAlmostEqual(c["dd"], .087, 2)
    def test_coerenza(self):
        for st in ("1,5%", "misura"):
            for c in ("", "a", "b", "c", "d", "e", "f", "g", "abd"):
                S, T_, ok, per = r.piano(F, st, c); d = F["d"]; self.assertTrue(((F["p"] - S) * d > 0).all()); self.assertTrue(((T_ - F["p"]) * d > 0).all()); gp = ((T_ - F["p"]) * d / F["p"] - r.CT) / per
                if "b" in c: self.assertGreaterEqual(gp.min(), 1 - 1e-9)
                if c == "c": self.assertGreaterEqual(gp.min(), 1.5 - 1e-9)
                if c == "g": self.assertTrue((d[ok] > 0).all())
    def test_specchio(self):             # long e short con le stesse regole: prezzi riflessi, stesso stop e stesso obiettivo in percentuale
        i = 5; G = {k: (v if isinstance(v, list) else v.copy()) for k, v in F.items()}; l = F["l"][i]; G["d"] = -F["d"]; G["p"] = l * 2 - F["p"]; G["lv"] = [2 * a - v for a, v in zip(F["l"], F["lv"])]; G["dopo"] = np.where(F["dopo"] > 0, 2 * F["l"] - F["dopo"], 0); G["p"] = 2 * F["l"] - F["p"]
        A, B = r.piano(F, cor="abd"), r.piano(G, cor="abd"); np.testing.assert_allclose((A[0] / F["l"] - 1), -(B[0] / F["l"] - 1), atol=1e-9)
if __name__ == "__main__": unittest.main()
