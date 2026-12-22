"""python3 -m unittest research/coro/test_coro.py — il motore riproduce W.simulate; il conto è esatto su casi a mano; nessuno sguardo al futuro."""
import sys, unittest
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import coro as K
from radar.data import load_all, load_asset
from radar.features import build_features


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = {"BTC": build_features(load_all()), "ETH": build_features(load_asset("ETH"))}
        cls.f = {a: x[x["close"].notna()] for a, x in cls.f.items()}

    def test_stesse_operazioni_del_tool(self):
        """Membro base con stop al tocco: stesse date e prezzi (senza slippage) di radar/weekly.py, per BTC ed ETH e per 3 giorni di chiusura."""
        for a, f in self.f.items():
            for g in (6, 2, 4):
                r = K.fase(g).simulate(f, "2021-01-01")
                _, ev = K.voti(f, [(g, 40, 2.5, 1.0)], "2021-01-01", tocco=True)
                ing = [str(f.index[i].date()) for i, _, t, _ in ev if t == "enter"]
                usc = [(str(f.index[i].date()), p) for i, _, t, p in ev if t != "enter"]
                tr = r["trades"] + ([r["open"]] if r["open"] else [])
                self.assertEqual(ing, [t["entry"] for t in tr], (a, g))
                self.assertEqual([u[0] for u in usc], [t["exit"] for t in r["trades"]], (a, g))
                for (_, p), t in zip(usc, r["trades"]):
                    s = 1 if t["side"] == "long" else -1
                    self.assertAlmostEqual(p * (1 - K.W.SLIP * s) / t["exit_px"], 1, 5)

    def test_niente_futuro(self):
        f = self.f["BTC"]; m = K.FAMIGLIA[::7]
        a, _ = K.voti(f, m); n = len(f) - 400
        b, _ = K.voti(f.iloc[:n], m)
        np.testing.assert_allclose(a[:n], b)

    def test_famiglia(self):
        self.assertEqual(len(set(K.FAMIGLIA)), 189); self.assertIn((6, 40, 2.5, 1.0), K.FAMIGLIA)

    def _p(self, o, c, fu=0.0):
        ix = pd.date_range("2024-01-01", periods=len(o)); return ix, pd.DataFrame({"open": o, "close": c, "funding": fu}, index=ix, dtype=float)

    def test_conto_a_mano(self):
        ix, p = self._p([100, 100, 120, 120], [100, 110, 120, 120])
        t = pd.DataFrame({"A": [1.0, 1.0, 0.0, 0.0]}, index=ix)
        r = K.conto(t, {"A": p}, True, costi=0)
        np.testing.assert_allclose(r["eq"], [1, 1.1, 1.2, 1.2]); self.assertEqual(r["ordini"], 2)
        r = K.conto(t, {"A": p}, True)
        self.assertAlmostEqual(r["eq"].iloc[-1], 1 - K.C_LONG + 0.2 - 1.2 * K.C_LONG * 1, 9)
        ix, p = self._p([100, 100, 90], [100, 100, 90], 0.001)                    # short: incassa il funding positivo
        r = K.conto(pd.DataFrame({"A": [-0.5, -0.5, -0.5]}, index=ix), {"A": p}, True, costi=0)
        self.assertAlmostEqual(r["eq"].iloc[-1], 1 + 0.0005 + 0.05 + 0.00045, 9)

    def test_condiviso_e_separato(self):
        ix, p = self._p([100, 100, 200, 200], [100, 200, 200, 200]); _, z = self._p([100] * 4, [100] * 4)
        t = pd.DataFrame({"A": [1.0] * 4, "B": [0.0] * 4}, index=ix); f = {"A": p, "B": z}
        self.assertAlmostEqual(K.conto(t, f, True, costi=0)["eq"].iloc[-1], 2.0)   # il capitale fermo di B lavora su A
        self.assertAlmostEqual(K.conto(t, f, False, costi=0)["eq"].iloc[-1], 1.5)
        t["B"] = [0, 0, -1.0, -1.0]
        self.assertLessEqual(K.conto(t, f, True, costi=0)["lordo"].max(), 1 + 1e-9)

    def test_deriva_ridà_il_tool(self):
        """Con quantità ferme il conto rifà l'equity di W3.2 dalle sue operazioni (BTC ed ETH, conti separati)."""
        import run
        K.DERIVA = True
        try:
            fine = min(x.index[-1] for x in self.f.values()); f = {a: x[:fine] for a, x in self.f.items()}
            t, z = run.da_operazioni(f, "2021-01-01"); e = K.conto(t, f, False, banda=0.01, forzate=z)["eq"]
            self.assertLess(abs(e.iloc[-1] / run.rif(6, f, "2021-01-01").iloc[-1] - 1), 0.01)
        finally: K.DERIVA = False

    def test_stop_forzato(self):
        ix, p = self._p([100, 100, 100], [100, 80, 80])
        t = pd.DataFrame({"A": [1.0, 0.0, 0.0]}, index=ix)
        self.assertAlmostEqual(K.conto(t, {"A": p}, True, costi=0, forzate={("A", ix[1]): 95.0})["eq"].iloc[-1], 0.95)


if __name__ == "__main__":
    unittest.main()
