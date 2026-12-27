import unittest, numpy as np, pr as p
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.T = p.archivio(monete=["BTC"]); c.t = c.T["BTC"]; c.z = p.P.carica(p.h.Mon("BTC"))
    def test_forti_come_online(s):
        """Regola attuale: stesso conto dello studio pubblicato (85.532 $)."""
        t = s.t; o = p.opera(t, t["grado"] == 2); c = p.r.conto(dict(r=o["r"], per=o["per"], peg=o["peg"], R=o["R"], y=o["y"])); s.assertEqual(c["n"], 528); s.assertAlmostEqual(c["fine"], 85532, delta=1)
    def test_solo_passato(s):
        """Cambiando il futuro i dati del tocco non cambiano."""
        z, x = s.z, s.t["x"]; k = np.nonzero(z.anno[x[:, 0].astype(int)] == 2023)[0][40]; e = int(x[k, 0]); y = x[k:k + 1]; a = p.fonti(z, y, (z, z)); X, F = p.h.dati(z, y); i = p.P.indice(z, e); old = {c: getattr(z, c) for c in ("C", "H", "L", "oi", "ls", "pr", "pm", "lm")}
        for c, v in old.items(): v = v.copy(); v[(e if c in "CHL" else i + 1):] *= 1.7; setattr(z, c, v)
        b = p.fonti(z, y, (z, z)); X2, F2 = p.h.dati(z, y); [setattr(z, c, v) for c, v in old.items()]; np.testing.assert_array_equal(a, b); np.testing.assert_array_equal(X, X2); np.testing.assert_array_equal(F, F2); s.assertTrue(np.isfinite(a).all())
    def test_giornalieri_del_giorno_prima(s):
        import pandas as pd; d = pd.read_csv(p.K / "fng.csv"); g = p.giorno(d.date); s.assertEqual(p.serie("fng", "fng")[g[500] + 1], d.fng[500])
    def test_memoria_errori(s):
        t = s.t; M = t["M"]; A, f, R, g = t["A"], t["fine"], t["R"], t["grado"]
        for i in range(500, 7000, 811):
            k = np.nonzero((g == g[i]) & (f < A[i]))[0]; k = k[np.argsort(f[k], kind="stable")]; s.assertAlmostEqual(M[i, 0], R[k[-5:]].mean()); k = np.nonzero(f < A[i])[0]; k = k[np.argsort(f[k], kind="stable")]; s.assertAlmostEqual(M[i, 2], R[k[-20:]].mean(), places=6)
    def test_adattiva(s):
        t = s.t; v = p.adattiva(t); c = t["grado"] * 2 + (t["x"][:, 1] > 0)
        for i in range(900, 7000, 907): k = (c == c[i]) & (t["fine"] < t["A"][i]) & (t["fine"] >= t["A"][i] - int(3 * 365.25 * 1440)); s.assertAlmostEqual(v[i], t["R"][k].sum() / (k.sum() + 50))
    def test_correzione_impara(s):
        """Previsioni gonfiate due volte e spostate: la correzione riporta la scala e usa solo tocchi chiusi."""
        t = dict(s.t); g = np.random.default_rng(0); v = g.normal(0, .5, len(t["R"])); v[t["A"] < p.TRIM[0]] = np.nan; t["R"] = np.nan_to_num(.5 * v) + g.normal(0, .3, len(v)); o = p.correggi({"BTC": t}, {"BTC": v})["BTC"]; k = np.isfinite(o); s.assertAlmostEqual(np.polyfit(v[k], o[k], 1)[0], .5, delta=.05); s.assertTrue(np.isnan(o[t["A"] < p.TRIM[4]]).all())
        t2 = dict(t); t2["R"] = np.where(t["fine"] >= p.TRIM[12], 9., t["R"]); q = p.correggi({"BTC": t2}, {"BTC": v})["BTC"]; k = t["A"] < p.TRIM[13]; np.testing.assert_array_equal(o[k], q[k])
    def test_verso_opposto(s):
        """Chi segue la corsa ha lo stop dalla parte opposta e paga l'ingresso a mercato."""
        t = s.t; st = t["oc"][:, 3] == 1; s.assertLess(np.median(t["oc"][st, 0] / t["perc"][st]) + 1, .03); s.assertTrue((t["perc"] > .0129).all() and (t["perc"] < .0181).all())
if __name__ == "__main__": unittest.main()
