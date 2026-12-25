import unittest, numpy as np, pandas as pd, pr
D = pr.prezzi(); G = pr.G; g0 = pd.Timestamp("2022-05-02")
class T(unittest.TestCase):
    def test_rsi(self): self.assertAlmostEqual(pr.rsi(pd.Series([44.34,44.09,44.15,43.61,44.33,44.83,45.10,45.42,45.84,46.08,45.89,46.03,45.61,46.28,46.28,46.0,46.03,46.41,46.22,45.64]*6)).iloc[-1], 45, delta=12); self.assertTrue(pr.rsi(D.c).dropna().between(0, 100).all())
    def test_segnale_dal_giorno_prima(self):
        s = pr.segnali(D); g = pd.Timestamp("2022-05-10"); self.assertEqual(s.rosso[g], D.c[g - G] < D.o[g - G]); d2 = D.copy(); d2.loc[g:, ["o", "c"]] = 1.0; pd.testing.assert_series_equal(pr.segnali(d2).loc[g], s.loc[g])
    def test_ingresso_senza_futuro(self):
        a = pr.put(g0, D); d2 = D.copy(); d2.loc[g0 + G:, ["p8", "p12"]] = 1000.0; b = pr.put(g0, d2); self.assertEqual((a["k"], a["premio"], a["sc"]), (b["k"], b["premio"], b["sc"])); self.assertLess(b["r"], -.8)
    def test_crollo_maggio_2022(self):
        a = pr.put(g0, D); self.assertEqual(a["perche"], "scadenza"); self.assertAlmostEqual(a["r"], a["cr"] - (a["k"] - D.p8[a["sc"]] + .0002 * D.p8[a["sc"]]) / a["k"], 9); self.assertLess(a["r"], -.1); s = pr.put(g0, D, prot=.1); self.assertGreater(s["r"], -.13); self.assertLess(s["cr"], a["cr"])
    def test_mezzo_premio(self):
        x = [pr.put(g, D) for g in pd.date_range("2023-01-02", periods=20)]; m = [o for o in x if o["perche"] == "metà premio"]; self.assertTrue(m)
        for o in m: self.assertGreaterEqual(o["r"], .5 * o["cr"] - 1e-9); self.assertLess(o["V"][-2][1], .5 * o["cr"]); self.assertLessEqual(o["k"], o["S"])
    def test_conto(self):
        ix = pd.date_range("2022-01-01", periods=10); T = {ix[9]: dict(g=ix[9], fine=ix[9], r=0, V=[(ix[9], 0)]), ix[0]: dict(g=ix[0], fine=ix[2], r=.1, V=[(ix[0], 0), (ix[1], -.5), (ix[2], .1)]), ix[1]: dict(g=ix[1], fine=ix[3], r=9, V=[]), ix[2]: dict(g=ix[2], fine=ix[4], r=-.1, V=[(ix[2], 0), (ix[4], -.1)])}
        e, op = pr.conto(T, set(ix), ix, 1, 100); self.assertEqual(len(op), 2); self.assertAlmostEqual(e.iloc[-1], 99); self.assertAlmostEqual(e.iloc[1], 50); self.assertAlmostEqual(pr.misure(e, op, 100)["dd"], .5)
    def test_spot(self): o = pr.spot(pd.Timestamp("2022-06-08"), D); self.assertLess(o["r"], -.2); self.assertEqual((o["fine"] - o["g"]).days, 30)
if __name__ == "__main__": unittest.main()
