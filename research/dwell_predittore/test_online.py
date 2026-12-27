import pickle, unittest, numpy as np, online as L; R, K = L.R, L.K
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.B = pickle.load(open(K / "TB.pkl", "rb"))
    def test_correzione_uguale_al_sito(s):
        g = np.random.default_rng(1); B = {a: s.B[a] for a in ("BTC", "ETH", "ADA")}; V = {a: np.where(t["A"] > 25_800_000, .05 * t["R"] + g.normal(0, .1, len(t["R"])), np.nan) for a, t in B.items()}; sei = ["BTC", "ETH"]; c = lambda n: np.concatenate([V[a] if n == "V" else B[a][n] for a in sei]); mon = np.concatenate([np.full(len(B[a]["R"]), i) for i, a in enumerate(sei)]); z = L.correggi(B, V, "BTC", sei)
        for i in np.nonzero(np.isfinite(z))[0][::900]: a, b, sc = R.correzione(c("V"), c("R"), c("fine"), mon, 0, B["BTC"]["A"][i] // 1440 * 1440); s.assertAlmostEqual(z[i], a + b * V["BTC"][i] + sc, places=9)
    def test_alberi_uguali_a_lightgbm(s):
        import lightgbm as lgb; t = s.B["BTC"]; X, Y = t["X"].astype(float), t["R"]; a = lgb.train({**R.PAR, "seed": 5}, lgb.Dataset(X, Y), 200).predict(X[:500]); np.testing.assert_allclose(R.prevedi(R.addestra(X, Y, 5), X[:500]), a, atol=2e-5)
    def test_memoria_solo_chiusi(s):
        """Esiti non ancora chiusi a mezzanotte cambiati: la memoria resta uguale."""
        t = s.B["BTC"]; i = 5000; m = t["A"][i] // 1440 * 1440; p = {c: t[c].copy() for c in ("A", "fine", "R", "grado", "l")}; F, Y = (np.concatenate([s.B[a][c] for a in L.SEI]) for c in ("fine", "R")); o = np.argsort(F, kind="stable"); f = lambda: R.memorie(p, (F[o], Y[o]), t["A"][i:i + 1], t["grado"][i:i + 1], t["l"][i:i + 1]); a = f(); p["R"] = np.where(p["fine"] >= m, 9., p["R"]); Y = np.where(F >= m, 9., Y); np.testing.assert_array_equal(a, f()); s.assertTrue(np.any(a != 0)); np.testing.assert_allclose(a[0], t["X"][i, 69:], atol=1e-3)
if __name__ == "__main__": unittest.main()
