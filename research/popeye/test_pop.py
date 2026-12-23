"""Prove del motore: python -m unittest test_pop (dalla cartella)."""
import unittest
import numpy as np, pandas as pd
import pop as P
import run as R


class T(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.d = pd.read_pickle(R.H / "cache/BTC.pkl"); c.u = c.d["2026-10-01":]

    def test_esempio_del_post(self):
        o, k, r = self.u.open.to_numpy(), self.u.close.to_numpy(), P.rsi(self.u.close).to_numpy(); t = self.u.index
        self.assertIn(pd.Timestamp("2026-12-19 07:00"), [t[v] for v in P.divergenze(o, k, r, True).values()]); self.assertIn(pd.Timestamp("2026-12-16 18:00"), [t[v] for v in P.divergenze(o, k, r, False).values()])
        self.assertIn((pd.Timestamp("2026-12-19 11:00"), -1), [(t[s[0]], s[1]) for s in P.segnali(self.u, P.zone(self.u), "P4")])

    def test_niente_futuro(self):
        """Tagliando i dati al giorno X, i segnali prima di X restano identici."""
        q, t = R.dati("BTC", 4); q, t = q["2023-01-01":"2025-06-30"], t[-len(R.dati("BTC", 4)[0]["2023-01-01":]):][:len(q["2023-01-01":"2025-06-30"])]
        for regola in ("P1", "P2", "P3", "P5"):
            S = P.segnali(q, P.zone(q), regola, trend=t)
            for n in (1500, 2600, 4001):
                x = q.iloc[:n]; self.assertEqual([s for s in P.segnali(x, P.zone(x), regola, trend=t[:n]) if s[0] < n - 1], [s for s in S if s[0] < n - 1], (regola, n))

    def test_esito(self):
        o = np.array([100., 100, 100, 100]); h = np.array([101., 106, 111, 100]); l = np.array([99., 99, 99, 94]); c = o
        r, u, pl = P.esito(o, h, l, c, 0, 1, 95., 105., 110., 10, costo=0, fin=0); self.assertAlmostEqual(pl, .5 * .05 + .5 * .10); self.assertAlmostEqual(r, pl / .05); self.assertEqual(u, 2)
        self.assertAlmostEqual(P.esito(o, h, l, c, 3, 1, 95., 105., 110., 10, costo=0, fin=0)[0], -1.)


if __name__ == "__main__": unittest.main()
