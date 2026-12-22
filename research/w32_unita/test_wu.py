"""python3 research/w32_unita/test_wu.py"""
import sys, unittest
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wu as U


class T(unittest.TestCase):
    def test_bs(self):
        self.assertAlmostEqual(U.bs("C", 100, 100, 1, .2), 7.9656, 3); self.assertAlmostEqual(U.bs("C", 100, 90, .5, .5) - U.bs("P", 100, 90, .5, .5), 10, 9); self.assertEqual(U.bs("P", 80, 100, 0, .5), 20)

    def test_conto_opzioni(self):
        ix = pd.date_range("2024-01-01", periods=10); z = pd.Series(0.0, ix); c = pd.Series(100.0, ix)
        o = [dict(n=1, entra=ix[2], fine=ix[6], scad=ix[6], k=100.0, tipo="C", iv=.5, mult=3.0)]
        b, e = U.conto_opzioni(z, c, o, .05); self.assertAlmostEqual(b.iloc[-1], 1.10); self.assertAlmostEqual(b.iloc[1], 1.0); self.assertAlmostEqual(b.iloc[2], 1.0, 9); self.assertLess(b.iloc[5], 1.0); self.assertAlmostEqual(e[0]["utile"], .10)
        self.assertAlmostEqual(U.conto_opzioni(z + .01, c, [], 0.0)[0].iloc[-1], 1.01 ** 10)

    def test_quantita_ferma(self):
        ix = pd.date_range("2024-01-01", periods=10); z = pd.Series(0.0, ix); z.iloc[2:8] = .10; c = pd.Series(100.0, ix)
        o = [dict(n=1, entra=ix[2], fine=ix[4], scad=ix[4], k=100.0, tipo="C", iv=.5, mult=21.0)]       # l'opzione raddoppia il conto a metà operazione
        b, _ = U.conto_opzioni(z, c, o, .05, [ix[2]]); self.assertAlmostEqual(b.iloc[-1], .95 * 1.1 ** 6 + .05 * 21)   # W3.2 non si ingrandisce
        z.iloc[9] = .10; b2, _ = U.conto_opzioni(z, c, o, .05, [ix[2], ix[9]]); self.assertAlmostEqual(b2.iloc[-1], b.iloc[-1] * (1 + .95 * .10))

    def test_operazione_di_dicembre(self):
        o = U.operazioni_opzioni(); self.assertEqual([x["n"] for x in o], list(range(10, 24))); self.assertAlmostEqual(1480.94 * (o[-1]["mult"] - 1), 8338.62, 2)

    def test_conto_alt(self):
        ix = pd.date_range("2024-01-01", periods=8); eq = pd.Series([1, 1, 1.1, 1.2, 1.5, 1.5, 1.5, 1.5], ix)
        x = dict(serie="A", lato=1, entra=ix[2], fine=ix[4], expo=1, aperta=False, extra=0.0, eq=eq, e0=1.0, pnl=.5, i=0)
        c = U.conto_alt([x], ix); np.testing.assert_allclose(c, [1, 1, 1 + .1 / 3, 1 + .2 / 3, 1 + .5 / 3] + [1 + .5 / 3] * 3)

    def test_verso(self):
        ix = pd.date_range("2024-01-01", periods=10); d = lambda i: str(ix[i].date())  # noqa: E731
        v = U.verso([dict(entry=d(1), exit=d(3), side="long", reason="ema"), dict(entry=d(5), exit=d(7), side="short", reason="trail"), dict(entry=d(9), side="long")], ix)
        self.assertEqual(v.tolist(), [0, 1, 1, 0, 0, -1, -1, -1, 0, 1])

    def test_requisiti(self):
        n, k = 200, 25; cal = pd.date_range("2024-01-01", periods=n); s = [f"M{i:02d}USDT" for i in range(k)]; A = np.ones((n, k))
        M = dict(cal=cal, serie=pd.Index(s), O=100 * A, C=100 * A, F=0 * A, S=np.tile(np.arange(k, dtype=float), (n, 1)), liq=1e9 * A, vol=.05 * A, eta=300 * A, fok=7 * A); M["liq"][:, 24] = 1e6
        g = cal[150]; eq = pd.Series(1.0, cal); mk = lambda l: ([dict(entry=str(g.date()), side=l, fine=str(cal[180].date()), expo=1.0, aperta=False)], eq)  # noqa: E731
        c = {s[i]: mk("long") for i in (5, 20, 21, 22, 23, 24)} | {s[0]: mk("short")}; b = pd.Series(1, cal); nomi = lambda v, bt=b: [x["serie"][:3] for x in U.scegli(c, M, bt, v)]  # noqa: E731
        self.assertEqual(nomi("S1"), ["M00", "M23", "M22"]); self.assertEqual(nomi("S2"), ["M23", "M22", "M21"])          # M24 non è liquida
        self.assertEqual(nomi("S4"), []); self.assertEqual(nomi("S4", -b), ["M00"]); self.assertEqual(nomi("S3", 0 * b), [])


if __name__ == "__main__":
    unittest.main()
