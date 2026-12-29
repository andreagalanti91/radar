"""Il futuro non entra nell'autotaratura né nel freno; i filtri fanno quello che dicono."""
import pickle, unittest, copy, numpy as np, b as B
D = pickle.load(open(B.K / "D.pkl", "rb"))
class T(unittest.TestCase):
    def test_autotaratura_senza_futuro(self):
        t = copy.deepcopy(D["BTC"]); a = B.auto(t); M = "2023-06"; m0 = int(np.datetime64(M, "M").astype("datetime64[m]").astype(int)) - t["t0"][0]
        for q in t["O"].values(): q["R"][q["o"][:, 1] >= m0] = 9 * np.random.default_rng(0).normal(size=int((q["o"][:, 1] >= m0).sum()))
        c = B.auto(t); self.assertEqual({k: v for k, v in a[4].items() if k <= M}, {k: v for k, v in c[4].items() if k <= M}); self.assertNotEqual(a[4], c[4])
    def test_freno(self):
        t = D["ETH"]; q = t["O"]["1.5", "liv"]
        for i in range(100, len(t["e"]), 97):
            k = np.nonzero(q["o"][:, 1] < t["e"][i])[0]; k = k[np.argsort(q["o"][k, 1], kind="stable")][-20:]; self.assertEqual(bool(t["f4"][i]), bool(q["R"][k].mean() >= 0))
    def test_filtri(self):
        t = D["BTC"]; g = (np.array(t["A"], "datetime64[m]").astype("datetime64[D]").astype(int) + 3) % 7; np.testing.assert_array_equal(t["f5"], g < 5); self.assertTrue((t["corsa"] >= .0299).all()); np.testing.assert_array_equal(t["f1"], t["corsa"] >= t["vo"])
    def test_conto_base(self): c = B.conto(D["BTC"], (), 2018, 2026); self.assertEqual((c["n"], round(c["fine"])), (528, 85532))
if __name__ == "__main__": unittest.main()
