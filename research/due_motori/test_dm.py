"""python3 research/due_motori/test_dm.py — con le scelte di P3 il motore ridà P3; niente futuro; isteresi e conti a mano."""
import sys, unittest
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dm as E, pr_ls as L, pr_run as P


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pn, cls.S, _ = P.carica_ls(); cls.M = E.matrici(cls.pn)

    def test_ridà_P3(self):
        W, r, amm, at = P.portafoglio(L.segnali(self.pn)["P3"], self.S, L.U())
        b = E.libro(self.M, 0, E.D(liq_min=5e6, n=None, fascia=0.0))["eo"].reindex(self.S["lun"])
        mio = (b.shift(-1) / b - 1).iloc[:-1]; suo = r["netto"].iloc[:-1]
        self.assertGreater(np.corrcoef(mio, suo)[0, 1], 0.999); self.assertLess(abs((mio - suo).sum()), 0.02)

    def test_niente_futuro(self):
        n = len(self.M["cal"]) - 300
        pt = {k: v.iloc[:n] for k, v in self.pn.items()}
        a, b = E.libro(self.M, 2)["eq"].to_numpy()[:n], E.libro(E.matrici(pt), 2)["eq"].to_numpy()
        np.testing.assert_allclose(a, b, rtol=1e-9)

    def test_isteresi(self):
        d = E.D(n=2, tieni=0.4, n_min=4); s = np.arange(10.0); am = np.ones(10, bool); pr = np.zeros(10)
        np.testing.assert_array_equal(np.flatnonzero(E.scegli(s, am, pr, d) > 0), [8, 9])
        pr[6] = 1; pr[5] = 1                                                      # 6 è nel miglior 40% e resta, 5 no
        np.testing.assert_array_equal(np.flatnonzero(E.scegli(s, am, pr, d) > 0), [6, 9])
        am[6] = False
        np.testing.assert_array_equal(np.flatnonzero(E.scegli(s, am, pr, d) > 0), [8, 9])

    def test_contributi_e_neutralità(self):
        r = E.libro(self.M, 0); self.assertAlmostEqual(r["contr"].sum(), r["eq"].iloc[-1] - 1, 9)

    def test_registro(self):
        """Un long non perde più del 100% (più costi e funding); chiuse + aperte = guadagno del libro; nessuna sovrapposizione per moneta."""
        r = E.libro(self.M, 0); g = r["reg"]
        self.assertGreater(g[g["lato"] > 0]["pnl"].min(), -1.2)
        chiuse = g.groupby("serie")["usd"].sum(); aperte = (r["contr"] - chiuse.reindex(r["contr"].index).fillna(0)).abs() > 1e-9
        self.assertLessEqual(aperte.sum(), 16)
        for _, x in g.groupby("serie"): self.assertTrue((x["dal"].iloc[1:].to_numpy() >= x["al"].iloc[:-1].to_numpy()).all())


if __name__ == "__main__":
    unittest.main()
