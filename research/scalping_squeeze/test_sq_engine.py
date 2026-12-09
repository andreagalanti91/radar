"""Test del motore su dati SINTETICI (unittest). Uso: python3 -I test_sq_engine.py"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sq_engine as E  # noqa: E402

DAY = E.DAY
D0 = 18262  # 2020-01-01


def flat_asset(days=40, price=100.0, fund_rate=0.0001, oi_step=None):
    """Prezzo costante con un piccolo rumore deterministico (sigma > 0); minuti completi."""
    n = days * DAY
    rng = np.random.default_rng(1)
    c = price * np.exp(np.cumsum(rng.normal(0, 0.0005, n)))
    c = c / c[-1] * price
    o = np.concatenate([[c[0]], c[:-1]])
    h, l = np.maximum(o, c), np.minimum(o, c)
    t = D0 * DAY + np.arange(n)
    ft = D0 * DAY + np.arange(0, n, 480)
    fr = np.full(len(ft), fund_rate)
    oit = D0 * DAY + np.arange(0, n, 5)
    oi = np.full(len(oit), 1000.0)
    return t, o, h, l, c, ft, fr, oit, oi


class TestEngine(unittest.TestCase):
    def test_trigger_squeeze_day_and_no_lookahead(self):
        a = E.synthetic_asset(days=60, seed=3, squeeze_days=(45,))
        cfg = E.Cfg()
        tr = E.triggers(a, cfg, [D0 + 45])
        self.assertIn(45, tr)
        t = tr[45]
        # alterare tutto ciò che viene DOPO la decisione non cambia il trigger
        i = t - a.m0
        b = E.synthetic_asset(days=60, seed=3, squeeze_days=(45,))
        b.C[i:] *= 0.5
        b.O[i:] *= 0.5
        b.H[i:] *= 0.5
        b.L[i:] *= 0.5
        b.last_valid = a.last_valid
        b.oi[b.oi_t > t - 5] *= 0.1
        b.fund_r[b.fund_t > t - 1] = 1.0
        self.assertEqual(E.triggers(b, cfg, [D0 + 45]).get(45), t)

    def test_funding_condition_uses_settled_rate(self):
        a = E.synthetic_asset(days=60, seed=3, squeeze_days=(45,))
        last, _ = a.fund_at(np.array([a.m0 + 45 * DAY + 480]))      # alle 08:00 esatte vale ancora quello delle 00:00
        self.assertAlmostEqual(float(last[0]), float(a.fund_r[(45 * DAY) // 480]))

    def test_sigma_uses_only_previous_days(self):
        a = E.synthetic_asset(days=40, seed=5)
        s = a.sig1h[35]
        a.C[35 * DAY:] *= 2.0
        a._daily_prep()
        self.assertAlmostEqual(a.sig1h[35], s)

    def test_eod_exit_costs_and_delay(self):
        t, o, h, l, c, ft, fr, oit, oi = flat_asset()
        a = E.Asset("X", t, o, h, l, c, ft, fr, oit, oi)
        d = 35
        tdec = a.m0 + d * DAY + 600
        cfg = E.Cfg(side=1, delay=5, stop_mult=50.0)   # stop irraggiungibile -> uscita alle 23:55
        r = E.simulate(a, tdec, cfg)
        self.assertEqual(r["reason"], "eod")
        self.assertEqual(r["t_in"], tdec + 5)
        self.assertAlmostEqual(r["entry"], a.O[tdec + 5 - a.m0] * 1.0002)
        self.assertAlmostEqual(r["exit"], a.O[d * DAY + 1435] * (1 - 0.0002))
        q = r["notional"] / r["entry"]
        self.assertAlmostEqual(r["fees"], 0.0005 * q * (r["entry"] + r["exit"]))
        # long fra le 10:00 e le 23:55 attraversa il settlement delle 16:00 con tasso +0,01%: paga
        self.assertAlmostEqual(r["funding"], -0.0001 * q * a.O[d * DAY + 960], places=12)

    def test_stop_fill_and_gap(self):
        t, o, h, l, c, ft, fr, oit, oi = flat_asset(fund_rate=-0.0002)
        a = E.Asset("X", t, o, h, l, c, ft, fr, oit, oi)
        d = 35
        tdec = a.m0 + d * DAY + 300
        cfg = E.Cfg(side=-1, delay=0, slip=0.0)
        s4 = a.sig1h[d] * 2
        fill = a.O[tdec - a.m0]
        stop = fill * math.exp(1.5 * s4)
        # gap: dalle 06:00 il prezzo apre il 5% sopra lo stop
        j = d * DAY + 360
        a.O[j:j + 60] = stop * 1.05
        a.H[j:j + 60] = stop * 1.06
        r = E.simulate(a, tdec, cfg)
        self.assertEqual(r["reason"], "stop")
        self.assertAlmostEqual(r["exit"], stop * 1.05)
        self.assertEqual(r["t_out"], a.m0 + j + 1)
        # senza gap la perdita lorda allo stop e' esattamente l'1%
        t, o, h, l, c, ft, fr, oit, oi = flat_asset(fund_rate=-0.0002)
        b = E.Asset("X", t, o, h, l, c, ft, fr, oit, oi)
        b.H[j] = stop * 1.001
        r2 = E.simulate(b, tdec, cfg)
        self.assertEqual(r2["reason"], "stop")
        self.assertAlmostEqual(r2["gross"], -0.01, places=10)
        self.assertEqual(r2["funding"], 0.0)               # 05:00 -> 06:01: nessun settlement

    def test_short_pays_negative_funding(self):
        t, o, h, l, c, ft, fr, oit, oi = flat_asset(fund_rate=-0.0003)
        a = E.Asset("X", t, o, h, l, c, ft, fr, oit, oi)
        r = E.simulate(a, a.m0 + 35 * DAY + 300, E.Cfg(side=-1, stop_mult=50.0))
        self.assertLess(r["funding"], 0)                    # 08:00 e 16:00, short paga funding negativo
        q = r["notional"] / r["entry"]
        exp = -(-1) * (-0.0003) * q * (a.O[35 * DAY + 480] + a.O[35 * DAY + 960])
        self.assertAlmostEqual(r["funding"], exp, places=12)

    def test_leverage_cap(self):
        t, o, h, l, c, ft, fr, oit, oi = flat_asset()
        a = E.Asset("X", t, o, h, l, c, ft, fr, oit, oi)
        r = E.simulate(a, a.m0 + 35 * DAY + 300, E.Cfg(side=1, stop_mult=0.01))
        self.assertTrue(r["capped"])
        self.assertAlmostEqual(r["notional"], 3.0)

    def test_replay_compounding_and_dd(self):
        tr = [dict(day=D0 + 1, t_in=(D0 + 1) * DAY + 300, t_out=(D0 + 1) * DAY + 1435, r_eq=-0.01, R=-1.0,
                   capped=False, reason="stop", funding=0.0, fees=0.0, risk=0.01),
              dict(day=D0 + 2, t_in=(D0 + 2) * DAY + 300, t_out=(D0 + 2) * DAY + 1435, r_eq=0.02, R=2.0,
                   capped=False, reason="eod", funding=0.0, fees=0.0, risk=0.01)]
        m = E.metrics(tr, D0, D0 + 3)
        self.assertAlmostEqual(m["final"], 10000 * 0.99 + 0.02 * 9900)
        self.assertAlmostEqual(m["dd"], -0.01)
        self.assertEqual(m["n"], 2)
        wb, top = E.without_best(tr, D0, D0 + 3, k=1)
        self.assertAlmostEqual(wb["final"], 9900)

    def test_holm(self):
        h = E.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(h["a"], 0.03)
        self.assertAlmostEqual(h["c"], 0.06)
        self.assertAlmostEqual(h["b"], 0.06)

    def test_one_trade_per_day_and_window(self):
        a = E.synthetic_asset(days=60, seed=3, squeeze_days=(45, 50))
        tr = E.run_trades(a, E.Cfg(use_oi=False, use_fund=False), E.eligible(a, D0, D0 + 59))
        days = [t["day"] for t in tr]
        self.assertEqual(len(days), len(set(days)))
        for t in tr:
            self.assertTrue(240 <= t["tod"] < 1200)
            self.assertLessEqual(t["t_out"], t["day"] * DAY + 1435)


if __name__ == "__main__":
    unittest.main()
