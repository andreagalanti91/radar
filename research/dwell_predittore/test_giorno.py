import unittest, numpy as np, pickle, pr as p, ogni_giorno as O
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.T = pickle.load(open(p.K / "T.pkl", "rb"))
    def test_correzione_come_a_mano(s):
        """Stessa retta e stesso scarto calcolati a mano sui soli tocchi chiusi prima di mezzanotte."""
        T = {a: s.T[a] for a in ("BTC", "ETH")}; g = np.random.default_rng(0); V = {a: np.where(t["A"] >= p.TRIM[0], g.normal(0, .1, len(t["R"])) + .05 * t["R"], np.nan) for a, t in T.items()}; o = O.correggi(T, V)
        for i in np.nonzero(T["BTC"]["A"] >= p.TRIM[9])[0][::700]:
            m = T["BTC"]["A"][i] // 1440 * 1440; k = {a: np.isfinite(V[a]) & (T[a]["fine"] < m) for a in T}; x, y = np.concatenate([V[a][k[a]] for a in T]), np.concatenate([T[a]["R"][k[a]] for a in T]); B, A = np.polyfit(x, y, 1); r = T["BTC"]["R"][k["BTC"]] - A - B * V["BTC"][k["BTC"]]; s.assertAlmostEqual(o["BTC"][i], A + B * V["BTC"][i] + r.sum() / (len(r) + 200), places=8)
    def test_modello_solo_passato(s):
        """Cambiando gli esiti non ancora chiusi a mezzanotte il modello del giorno non cambia."""
        g = p.TRIM[8] // 1440 + 3; O._D = O.prepara({"BTC": s.T["BTC"]}); a = O.un_giorno((g, 1)); f = O._D["fine"] >= g * 1440; O._D["R"] = np.where(f, 4., O._D["R"]); b = O.un_giorno((g, 1)); np.testing.assert_array_equal(a[2], b[2]); s.assertTrue((O._D["A"][a[1]] >= g * 1440).all())
if __name__ == "__main__": unittest.main()
