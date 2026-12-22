"""python3 research/alt50/test_a50.py"""
import sys, unittest
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import a50 as A


def quadro(c, sp=0.0):
    ix = pd.date_range("2023-01-02", periods=len(c)); c = np.asarray(c, float); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + sp, low=np.minimum(o, c) - sp, close=c, funding=0.0, pf14z=0.0), ix)


class T(unittest.TestCase):
    def seg(s, n, l=(), sh=(), xl=(), xs=(), mx=0): z = [np.zeros(n, bool) for _ in range(4)]; [z[k].__setitem__(list(v), True) for k, v in enumerate((l, sh, xl, xs)) if v]; return (*z, mx)

    def test_long_short_e_apertura(self):
        c = np.r_[np.full(10, 100.), 110, 121, 121, 100, 90, 90]; f = quadro(c); a = np.full(len(c), 1e-3 * 100)
        o = A.operazioni(f, self.seg(len(c), l=[9], xl=[11], sh=[12], xs=[14]), a, inizio=2)
        self.assertEqual([x[:3] for x in o], [(10, 12, 1), (13, 15, -1)]); self.assertAlmostEqual(o[0][3][-1], .21 - .0015 * (1 + 1.21)); self.assertAlmostEqual(o[1][3][-1], 31 / 121 - .0015 * (1 + 90 / 121))

    def test_stop_e_rischio(self):
        c = np.r_[np.full(10, 100.), 100, 50, 50, 50]; f = quadro(c); a = np.full(len(c), 20.)       # stop a 50, esposizione 0,5
        o = A.operazioni(f, self.seg(len(c), l=range(9, 14)), a, inizio=2); self.assertEqual(len(o), 1); self.assertAlmostEqual(o[0][3][-1], -.25 - .5 * .0015 * 1.5)

    def test_niente_futuro(self):
        rng = np.random.default_rng(0); c = 100 * np.exp(np.cumsum(rng.normal(0, .05, 500))); f = quadro(c, 1); f["pf14z"] = rng.normal(0, 1, 500); b = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, .03, 500))), f.index); n = 400
        x, y = A.segnali(f, b), A.segnali(f.iloc[:n], b.iloc[:n]); at, ay = A.atr_sett(f).to_numpy(), A.atr_sett(f.iloc[:n]).to_numpy(); np.testing.assert_allclose(at[:n], ay)
        for k in x:
            for u, v in zip(x[k][:4], y[k][:4]): np.testing.assert_array_equal(u[:n], v)
            p, q = A.operazioni(f, x[k], at), A.operazioni(f.iloc[:n], y[k], ay); self.assertGreater(len(q), 0, k)
            for r, s in zip(p, q[:-1]): self.assertEqual(r[:3], s[:3]); self.assertAlmostEqual(r[3][-1], s[3][-1])

    def test_portafoglio(self):
        t = dict(a=1, z=3, p=np.array([.1, .2, .3]), extra=0.0, costo=.003); np.testing.assert_allclose(A.portafoglio([t], 6, 2), [1, 1.05, 1.10, 1.15, 1.15, 1.15]); self.assertAlmostEqual(A.portafoglio([t], 6, 2, 1.0)[-1], 1.15 - .0015)

    def test_impara_solo_passato(self):
        mk = lambda s, st, z, u: dict(s=s, st=st, a=z - 1, z=z, p=np.array([u]), extra=0.0, costo=0.0)  # noqa: E731
        tr = [mk("X", "A3", 10 + k, .1 + k / 100) for k in range(5)] + [mk("X", "A4", 10 + k, .1 * (-1) ** k + .03) for k in range(5)] + [mk("Y", "A3", 200 + k, 9.) for k in range(9)] + [mk("Z", "A3", 10 + k, -.1 - k / 50) for k in range(5)]
        s, c = A.impara(tr, {"X", "Y", "Z"}, dict(X=400, Y=400, Z=400), 100); self.assertEqual(s, [("X", "A3")]); self.assertEqual(len(c), 3)


if __name__ == "__main__":
    unittest.main()
