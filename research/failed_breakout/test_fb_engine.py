"""Test del motore failed_breakout su dati sintetici (unittest; python3 -I test_fb_engine.py)."""
import math
import os
import sys
import unittest
from dataclasses import replace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb_engine as E  # noqa: E402


def example_bars(side=-1, mirror=False):
    """Esempio dell'autore: massimo 51.002, sweep 51.650/50.600/minimo 50.300, conferma 49.820, ATR 1.560,
    floor 44.809. Ritorna (Bars, ATR costante)."""
    n = 40
    O = np.full(n, 49500.0); H = np.full(n, 50000.0); L = np.full(n, 49000.0); C = np.full(n, 49500.0)
    H[20] = 51002.0                       # massimo di swing
    L[15] = 44809.0                       # minimo di swing (floor)
    O[35], H[35], L[35], C[35] = 50800.0, 51650.0, 50300.0, 50600.0    # sweep
    O[36], H[36], L[36], C[36] = 50600.0, 50500.0, 49700.0, 49820.0    # conferma (volt candle)
    O[37], H[37], L[37], C[37] = 49820.0, 49900.0, 49500.0, 49600.0    # ingresso
    if mirror:                            # riflesso attorno a 50.000: un failed breakdown
        X = 100000.0
        O, H, L, C = X - O, X - L, X - H, X - C
    atr = np.full(n, 1560.0)
    valid = np.ones(n, bool)
    day = np.arange(n) // 6
    return E.Bars(O, H, L, C, valid, atr, day, side)


def flat_market(days=3, price=100.0, start_day=20000, fund_rate=0.0):
    n = days * E.DAY
    t = start_day * E.DAY + np.arange(n)
    o = np.full(n, price); h = np.full(n, price * 1.0001); l = np.full(n, price * 0.9999); c = np.full(n, price)
    ft = start_day * E.DAY + np.arange(0, n, 480)
    return E.Market("SYN", t, o, h, l, c, ft, np.full(len(ft), fund_rate))


class TestRules(unittest.TestCase):
    def test_author_example(self):
        B = example_bars()
        cfg = E.Cfg(side=-1)
        s = E.setup_at(B, 35, cfg)
        self.assertIsNotNone(s)
        self.assertAlmostEqual(s["level"], 51002.0)
        self.assertAlmostEqual(s["trig"], 50300.0)
        self.assertAlmostEqual(s["stop"], 51806.0)
        self.assertEqual((s["c"], s["e"]), (36, 37))
        self.assertAlmostEqual(s["floor"], 44809.0)
        self.assertAlmostEqual(s["room_R"], (49820 - 44809) / (51806 - 49820))
        self.assertTrue(s["filt_ok"])
        # target 2R dall'ingresso 49.820
        self.assertAlmostEqual(49820 - 2 * (s["stop"] - 49820), 45848.0)
        # filtro a 3R: escluso
        self.assertFalse(E.setup_at(B, 35, replace(cfg, floor_R=3.0))["filt_ok"])
        # un solo setup in tutta la serie
        self.assertEqual([x["t"] for x in E.find_setups(B, cfg)], [35])

    def test_mirror_long(self):
        Bm = example_bars(side=+1, mirror=True)
        s = E.setup_at(Bm, 35, E.Cfg(side=+1))
        self.assertIsNotNone(s)
        self.assertEqual(s["side"], 1)
        self.assertAlmostEqual(s["level"], 100000 - 51002.0)
        self.assertAlmostEqual(s["stop"], 100000 - 51806.0)
        self.assertAlmostEqual(s["ref"], 100000 - 49820.0)
        self.assertAlmostEqual(s["floor"], 100000 - 44809.0)
        # il verso short sulla serie riflessa non trova nulla
        self.assertEqual(E.find_setups(example_bars(side=-1, mirror=True), E.Cfg(side=-1)), [])

    def test_confirmation_and_cancel(self):
        B = example_bars()
        B.C[36] = 50300.0; B.refresh()                     # chiude sul minimo, non sotto: niente conferma
        self.assertIsNone(E.setup_at(B, 35, E.Cfg()))
        B.C[37] = 50000.0                      # conferma alla seconda candela: solo con confirm=2
        s2 = E.setup_at(B, 35, E.Cfg(confirm=2))
        self.assertEqual((s2["c"], s2["e"]), (37, 38))
        B = example_bars()
        B.H[36] = 51900.0; B.refresh()                     # supera lo stop prima della chiusura di conferma: annullato
        self.assertIsNone(E.setup_at(B, 35, E.Cfg()))

    def test_level_needs_intact_and_close_back(self):
        B = example_bars()
        B.H[30] = 51100.0; B.refresh()         # nuovo massimo di swing più alto (j=30, dentro la finestra)
        s = E.setup_at(B, 35, E.Cfg())
        self.assertAlmostEqual(s["level"], 51100.0)
        B = example_bars()
        B.H[34] = 51200.0; B.refresh()         # t-1 supera il livello (fuori finestra dei pivot): livello già rotto
        self.assertIsNone(E.setup_at(B, 35, E.Cfg()))
        B = example_bars()
        B.C[35] = 51050.0                      # chiude sopra il livello: nessuno sweep fallito
        self.assertIsNone(E.setup_at(B, 35, E.Cfg()))
        B = example_bars()
        B.H[20] = 50000.0; B.refresh()         # nessun pivot nella finestra: nessun livello
        self.assertIsNone(E.setup_at(B, 35, E.Cfg()))

    def test_no_lookahead(self):
        rng = np.random.default_rng(1)
        m = E.synthetic_market(days=400, seed=3)
        O4, H4, L4, C4, v4 = m.bars
        for side in (-1, 1):
            cfg = E.Cfg(side=side, confirm=2)
            S = E.find_setups(m.B(side), cfg)
            self.assertGreater(len(S), 0)
            for s in S[:15]:
                c = s["c"]
                f = lambda x: np.r_[x[:c + 1], x[c + 1:] * rng.uniform(0.8, 1.2, len(x) - c - 1)]
                H2 = f(H4); L2 = np.minimum(f(L4), H2); O2 = f(O4); C2 = f(C4)
                atr2 = np.r_[m.atr[:c + 1], m.atr[c + 1:] * 3]
                B2 = E.Bars(O2, H2, L2, C2, v4, atr2, m.bar_day, side)
                s2 = E.setup_at(B2, s["t"], cfg)
                self.assertIsNotNone(s2)
                for k in ("level", "stop", "trig", "ref", "floor", "room_R", "e"):
                    self.assertEqual(s[k], s2[k], k)

    def test_atr_and_bars(self):
        m = E.synthetic_market(days=10, seed=5)
        O4, H4, L4, C4, v4 = m.bars
        b = 7
        sl = slice(b * 240, (b + 1) * 240)
        self.assertEqual(O4[b], m.O[sl][0]); self.assertEqual(C4[b], m.C[sl][-1])
        self.assertEqual(H4[b], m.H[sl].max()); self.assertEqual(L4[b], m.L[sl].min())
        tr = np.fmax(H4 - L4, np.fmax(abs(H4 - np.r_[np.nan, C4[:-1]]), abs(L4 - np.r_[np.nan, C4[:-1]])))
        a = tr[:14].mean()
        self.assertAlmostEqual(m.atr[13], a)
        self.assertAlmostEqual(m.atr[14], (a * 13 + tr[14]) / 14)
        self.assertTrue(np.isnan(m.atr[12]))


class TestSimulation(unittest.TestCase):
    def test_stop_first_same_minute_and_costs(self):
        m = flat_market()
        cfg = E.Cfg(side=-1, delay=0, slip=0.0, fee=0.0005, K=12)
        i = 6 * 240 + 30
        m.H[i], m.L[i] = 102.0, 97.0           # stop 101 e target 98 nello stesso minuto
        r = E.simulate(m, 6, 101.0, cfg, -1)
        self.assertEqual(r["reason"], "stop")
        self.assertAlmostEqual(r["exit"], 101.0)
        qty = 0.01 / 1.0
        self.assertAlmostEqual(r["fees"], 0.0005 * qty * (100 + 101))
        self.assertAlmostEqual(r["R"], (-qty * 1.0 - r["fees"]) / 0.01)

    def test_gap_and_target_and_time(self):
        m = flat_market()
        cfg = E.Cfg(side=-1, delay=0, slip=0.0, fee=0.0, K=12)
        i = 6 * 240 + 10
        m.O[i], m.H[i], m.L[i] = 103.0, 103.5, 102.5      # apre oltre lo stop: uscita all'apertura
        r = E.simulate(m, 6, 101.0, cfg, -1)
        self.assertEqual(r["reason"], "stop"); self.assertAlmostEqual(r["exit"], 103.0)
        m = flat_market()
        m.L[6 * 240 + 50] = 97.5                         # target 2R a 98
        r = E.simulate(m, 6, 101.0, cfg, -1)
        self.assertEqual(r["reason"], "target"); self.assertAlmostEqual(r["exit"], 98.0)
        self.assertAlmostEqual(r["R"], 2.0)
        m = flat_market(days=4)
        r = E.simulate(m, 6, 101.0, replace(cfg, delay=5, K=3), -1)
        self.assertEqual(r["reason"], "tempo")
        self.assertEqual(r["t_out"] - r["t_in"], 3 * 240)
        self.assertEqual(r["t_in"], m.m0 + 6 * 240 + 5)

    def test_slippage_and_skip(self):
        m = flat_market()
        cfg = E.Cfg(side=-1, delay=0, slip=0.0005, fee=0.0)
        r = E.simulate(m, 6, 101.0, cfg, -1)
        self.assertAlmostEqual(r["entry"], 100 * (1 - 0.0005))
        self.assertIn("skip", E.simulate(m, 6, 99.0, cfg, -1))   # ingresso già oltre lo stop

    def test_funding_sign_and_marks(self):
        m = flat_market(days=4, fund_rate=0.001)
        cfg = E.Cfg(side=-1, delay=0, slip=0.0, fee=0.0, K=12)        # 48 h: 6 settlement
        r = E.simulate(m, 6, 101.0, cfg, -1)
        self.assertGreater(r["funding"], 0)                         # short incassa funding positivo
        rl = E.simulate(m, 6, 99.0, replace(cfg, side=1), 1)
        self.assertLess(rl["funding"], 0)
        self.assertEqual(len(r["marks"]), 1)        # fine del giorno 1; alla fine del giorno 2 è già chiuso

    def test_lev_cap(self):
        m = flat_market()
        r = E.simulate(m, 6, 100.05, E.Cfg(side=-1, delay=0, slip=0.0, fee=0.0), -1)
        self.assertTrue(r["capped"]); self.assertAlmostEqual(r["notional"], 3.0)

    def test_replay_mtm_and_one_position(self):
        m = flat_market(days=5)
        # perdita latente a fine del primo giorno, poi target
        cfg = E.Cfg(side=-1, delay=0, slip=0.0, fee=0.0, K=12)
        e = 3                                                        # barra 3 = 12:00 del giorno 0
        j = 0 * E.DAY + 1439
        m.C[j] = 100.8                                               # chiusura di fine giornata vicino allo stop
        m.H[j] = 100.85
        m.L[2 * E.DAY + 100] = 97.0
        r = E.simulate(m, e, 101.0, cfg, -1)
        self.assertEqual(r["reason"], "target")
        d0 = r["day"]
        bal, _ = E.replay([r], d0, d0 + 4)
        self.assertAlmostEqual(bal[0], 10000 - 0.8 * 100)               # 0,8R latenti sull'1%
        self.assertAlmostEqual(bal[-1], 10000 + 200)
        met = E.metrics([r], d0, d0 + 4)
        self.assertAlmostEqual(met["dd"], -0.008)
        # una sola posizione per asset
        S = [dict(t=1, c=2, e=3, stop=101.0, filt_ok=True, level=0, room_R=9),
             dict(t=2, c=3, e=4, stop=101.0, filt_ok=True, level=0, room_R=9)]
        tr = E.run_trades(m, cfg, d0, d0 + 4, setups=S)
        self.assertEqual(len(tr), 1)

    def test_holm(self):
        h = E.holm({"a": 0.01, "b": 0.02, "c": 0.04, "d": 0.5})
        self.assertAlmostEqual(h["a"], 0.04); self.assertAlmostEqual(h["b"], 0.06)
        self.assertAlmostEqual(h["c"], 0.08); self.assertAlmostEqual(h["d"], 0.5)


if __name__ == "__main__":
    unittest.main(verbosity=1)
