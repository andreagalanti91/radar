import unittest, numpy as np, v, m
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.B = m.Min("BTC"); c.t = v.tocchi(c.B, "BTC")
    def test_nessun_dato_futuro(s):
        """Alterando i minuti dal tocco in poi le caratteristiche non cambiano."""
        B = s.B; vec = B.C, B.H, B.L; i = len(s.t["e"]) * 2 // 3; e = s.t["e"][i]
        try: B.C, B.H, B.L = (np.r_[a[:e], a[e:] * 3] for a in vec); x = v.tocchi(B, "BTC")["X"][i]
        finally: B.C, B.H, B.L = vec
        np.testing.assert_allclose(x, s.t["X"][i])
    def test_addestra_solo_sul_passato(s):
        """Cambiando gli esiti dal 2024 in poi i voti fino al 2024 compreso non cambiano; quelli del 2025 sì."""
        T = {"BTC": s.t}; a = v.impara(T, 0, 1, (2023, 2024, 2025))["BTC"]; u = {**s.t, "esi": {1: s.t["esi"][1].copy()}}; u["esi"][1][s.t["y"] >= 2024, 0] = -.02; b = v.impara({"BTC": u}, 0, 1, (2023, 2024, 2025))["BTC"]
        for j in (0, 1): np.testing.assert_allclose(a[j][1], b[j][1]); np.testing.assert_allclose(a[j][2], b[j][2])
        s.assertGreater(abs(a[2][1] - b[2][1]).max(), 1e-6)
    def test_una_posizione_per_moneta(s):
        I = v.impara({"BTC": s.t}, 0, 1); O = v.opera({"BTC": s.t}, I, 1, 1); s.assertTrue((O[1:, 1] > O[:-1, 0]).all()); s.assertGreaterEqual(O[:, 8].min(), 2021)
    def test_ritrova_un_vantaggio_messo_apposta(s):
        r = np.random.default_rng(0); X = r.normal(size=(4000, 5)); y = .002 * X[:, 1] + r.normal(0, .015, 4000)
        for mo in (0, 1): s.assertGreater(np.corrcoef(v.voti(mo, X, y, X), X[:, 1])[0, 1], .8)
if __name__ == "__main__": unittest.main()
