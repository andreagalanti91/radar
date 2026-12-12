"""Test dello studio research/alc (unittest: pytest non è installato).

    python3 -I research/alc/test_alc.py -v
"""
from __future__ import annotations

import gzip
import io
import os
import sys
import tempfile
import unittest
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alc_data as D  # noqa: E402
import alc_engine as A  # noqa: E402
import alc_run as RUN  # noqa: E402

BARS = A.synthetic_bars(4000, 5, 7)


def _run_orig(bars, use_oi=False, **kw):
    e = A.Engine(mmr=0.005, use_oi=use_oi, **kw)
    for i in range(len(bars["t"])):
        oi = float(bars["oi"][i]) if use_oi else None
        e.step(int(bars["t"][i]) * 60000, float(bars["o"][i]), float(bars["h"][i]), float(bars["l"][i]),
               float(bars["c"][i]), float(bars["v"][i]), oi)
    return e


def _run_x(bars, use_oi=False, dlt=False, **kw):
    e = A.EngineX(mmr=0.005, use_oi=use_oi, **kw)
    for i in range(len(bars["t"])):
        oi = float(bars["oi"][i]) if use_oi else None
        d = float(bars["dlt"][i]) if dlt else None
        e.step(int(bars["t"][i]) * 60000, float(bars["o"][i]), float(bars["h"][i]), float(bars["l"][i]),
               float(bars["c"][i]), float(bars["v"][i]), oi, d)
    return e


def _strip(d):
    return {k: v for k, v in d.items()}


class TestEngineCopy(unittest.TestCase):
    """EngineX con gli interruttori spenti deve essere identico all'originale, candela per candela."""

    def _same(self, a, b):
        self.assertEqual(a.h_pup, b.h_pup)
        self.assertEqual(a.h_mag, b.h_mag)
        self.assertEqual(a.delta, b.delta)
        self.assertEqual(a.levels, b.levels)
        self.assertEqual([_strip(q) for q in a.all_projs], [_strip(q) for q in b.all_projs])
        self.assertEqual(a.paths, b.paths)
        self.assertEqual(a.events, b.events)
        self.assertEqual((a.acc_n, a.acc_ok, a.lw, a.lb), (b.acc_n, b.acc_ok, b.lw, b.lb))

    def test_proxy(self):
        self._same(_run_x(BARS), _run_orig(BARS))

    def test_oi(self):
        self._same(_run_x(BARS, use_oi=True), _run_orig(BARS, use_oi=True))

    def test_fixed_weights_and_other_mmr(self):
        self._same(_run_x(BARS, auto_learn=False), _run_orig(BARS, auto_learn=False))

    def test_all_events_superset(self):
        e = _run_x(BARS)
        self.assertGreater(len(e.all_events), len(e.events))
        self.assertEqual(e.events, e.all_events[-len(e.events):])


class TestVariants(unittest.TestCase):
    def test_ablations_touch_only_bias(self):
        base = _run_x(BARS)
        for flag, hist in (("abl_magnet", "h_mag"), ("abl_flow", "h_flow"), ("abl_sweep", "h_sw")):
            e = _run_x(BARS, **{flag: True})
            self.assertTrue(all(x == 0.0 for x in getattr(e, hist)), flag)
            self.assertEqual(e.levels, base.levels)
            self.assertEqual(e.all_events, base.all_events)
            if flag != "abl_flow":                                    # il percorso usa p_up solo nel flow_opp
                self.assertEqual([p["born"] for p in e.paths], [p["born"] for p in base.paths])
        self.assertNotEqual(_run_x(BARS, abl_magnet=True).h_pup, base.h_pup)

    def test_real_delta(self):
        e = _run_x(BARS, dlt=True)
        self.assertEqual(e.delta, [float(x) for x in BARS["dlt"]])
        self.assertEqual(e.levels, _run_x(BARS).levels)               # il delta non tocca i livelli

    def test_no_sweep_path(self):
        e = A.make_engine("A4")
        for i in range(len(BARS["t"])):
            e.step(int(BARS["t"][i]) * 60000, *(float(BARS[k][i]) for k in "ohlcv"), None)
        self.assertTrue(all(p["sweep"] is None for p in e.paths))
        self.assertTrue(len(e.paths) > 100)

    def test_variant_defaults(self):
        self.assertEqual(A.make_engine("V0").mmr, 0.005)
        self.assertFalse(A.make_engine("V0").use_oi)
        self.assertTrue(A.make_engine("D1").use_oi)
        self.assertEqual(A.make_engine("D3").mmr, 0.004)
        self.assertEqual(len(A.VARIANTS), 8)


class TestNoLookahead(unittest.TestCase):
    def test_future_bars_do_not_change_past(self):
        """Lo stato alla candela k non dipende dalle candele successive (si cambiano le candele dopo k)."""
        k = 2500
        alt = {key: v.copy() for key, v in BARS.items()}
        rng = np.random.default_rng(0)
        alt["c"][k:] *= 1 + rng.normal(0, 0.01, len(alt["c"]) - k)
        alt["h"][k:] = np.maximum(alt["h"][k:], alt["c"][k:]) * 1.002
        alt["l"][k:] = np.minimum(alt["l"][k:], alt["c"][k:]) * 0.998
        alt["v"][k:] *= 3
        a, b = A.run_engine(BARS, "V0", 5), A.run_engine(alt, "V0", 5)
        np.testing.assert_array_equal(a["pup"][:k], b["pup"][:k])
        pa, pb = a["projs"], b["projs"]
        ma, mb = pa[:, 4] < k, pb[:, 4] < k
        np.testing.assert_array_equal(pa[ma][:, [0, 1, 2, 3, 4, 7]], pb[mb][:, [0, 1, 2, 3, 4, 7]])
        np.testing.assert_array_equal(a["paths"][a["paths"][:, 4] < k][:, :6], b["paths"][b["paths"][:, 4] < k][:, :6])

    def test_precision_grid(self):
        res = A.run_engine(BARS, "V0", 5)
        p = A.precision_nonoverlap(res, 100, 4000)
        self.assertTrue(np.all(p["idx"] % 12 == 0))
        self.assertTrue(np.all(np.diff(p["idx"]) >= 12))
        # oracolo: con P↑ uguale al segno futuro la precisione deve essere 1
        orc = dict(res)
        c = res["c"]
        fut = np.r_[np.sign(c[12:] - c[:-12]), np.zeros(12)]
        orc["pup"] = np.where(fut > 0, 0.9, 0.1)
        self.assertEqual(A.precision_nonoverlap(orc, 100, 4000)["prec"], 1.0)


class TestMeasures(unittest.TestCase):
    def _res(self, o, h, l, c, projs):
        n = len(c)
        return {"o": np.array(o, float), "h": np.array(h, float), "l": np.array(l, float), "c": np.array(c, float),
                "t": np.arange(n) * 5, "projs": np.array(projs, float).reshape(-1, 8), "proj_max_bars": 3}

    def test_projection_r_target_invalid_expiry_gap(self):
        # dir, entry, target, invalid, born, result, closed, score
        projs = [[1, 100, 104, 98, 0, 1, 2, 50],      # target: +2R lordo
                 [1, 100, 104, 98, 0, 2, 1, 50],      # invalidazione: −1R
                 [-1, 100, 96, 102, 0, 3, 3, 50],     # scaduta alla chiusura 99: +0,5R
                 [1, 100, 104, 98, 0, 2, 4, 50]]      # gap: apre a 97 sotto l'invalidazione → −1,5R
        r = self._res([100, 100, 100, 100, 97], [100, 101, 105, 101, 98], [100, 97, 99, 98, 96], [100, 100, 101, 99, 97], projs)
        rr = A.projection_r(r, 0, 5, fee=0.0)
        np.testing.assert_allclose(rr["Rg"], [2.0, -1.0, 0.5, -1.5])
        rr = A.projection_r(r, 0, 5, fee=0.0005)
        self.assertAlmostEqual(rr["R"][0], 2.0 - 0.0005 * 204 / 2)

    def test_mirror(self):
        # lungo 100 → 104 / 98; lo speculare è short 100 → 96 / 102; il prezzo sale a 102.5 alla candela 1
        r = self._res([100, 100, 102], [100, 102.5, 103], [100, 99.5, 101], [100, 102, 102], [[1, 100, 104, 98, 0, 3, 3, 0]])
        r["proj_max_bars"] = 2
        rr = {"n": 1, "born": np.array([0]), "dir": np.array([1.0]), "entry": np.array([100.0]),
              "target": np.array([104.0]), "invalid": np.array([98.0])}
        self.assertAlmostEqual(A.mirror_r(r, rr, fee=0.0)[0], -1.0)

    def test_bounce_outcome_matches_engine(self):
        res = A.run_engine(BARS, "V0", 5)
        E = res["events"]
        got = [A.bounce_outcome(res["c"], E[q, 0], E[q, 1], E[q, 2], int(E[q, 3]), 5, 0.5) for q in range(len(E))]
        np.testing.assert_array_equal(np.array(got), E[:, 5].astype(int))

    def test_bounce_base_exists(self):
        res = A.run_engine(BARS, "V0", 5)
        b = A.bounce_stats(res, 500, 4000)
        self.assertGreater(b["n"], 100)
        self.assertTrue(0.3 < b["base"] < 0.9)

    def test_path_stats_matches_original_summary(self):
        res = A.run_engine(BARS, "V0", 5)
        ps = A.path_stats(res, 0, 4000)
        e = _run_x(BARS)
        done = [r for r in e.paths if len(e.c) - 1 > r["deadline"]]
        self.assertEqual(ps["n"], len(done))
        self.assertAlmostEqual(ps["hit"], sum(r["tgt_hit"] for r in done) / len(done))
        self.assertAlmostEqual(ps["mir"], sum(r["mir_hit"] for r in done) / len(done))


class TestStats(unittest.TestCase):
    def test_holm(self):
        out = RUN.holm_m({"a": 0.01, "b": 0.04, "c": 0.03}, 3)
        self.assertAlmostEqual(out["a"], 0.03)
        self.assertAlmostEqual(out["c"], 0.06)
        self.assertAlmostEqual(out["b"], 0.06)
        self.assertAlmostEqual(RUN.holm_m({"a": 0.01}, 8)["a"], 0.08)

    def test_wilson_binom(self):
        lo, hi = A.wilson(50, 100)
        self.assertTrue(lo < 0.5 < hi)
        self.assertAlmostEqual(A.binom_p_greater(0, 10), 1.0)
        self.assertAlmostEqual(A.binom_p_greater(10, 10), 0.5 ** 10)
        self.assertTrue(abs(A.binom_p_greater(5300, 10000) - 1.0e-9) < 1e-3)

    def test_without_top_weeks(self):
        v = np.array([1.0] * 3 + [0.0] * 3)
        w = np.array([1, 2, 3, 4, 5, 6])
        self.assertEqual(RUN.without_top_weeks(v, w, null=0.5), 0.0)

    def test_honesty_quick(self):
        bars = A.synthetic_bars(40000, 5, 99)
        res = A.run_engine(bars, "V0", 5)
        p = A.precision_nonoverlap(res, 5000, 40000)
        self.assertLess(abs(p["prec"] - 0.5), 0.04)


class TestLift(unittest.TestCase):
    def test_cover(self):
        cov = A.zone_cover([(-0.0050, -0.0025)], -4, -1)
        np.testing.assert_allclose(cov, [0, 0, 1, 0])
        cov = A.zone_cover([(-0.01, 0.0)], -4, -1)
        np.testing.assert_allclose(cov, [1, 1, 1, 1])

    def test_lift_hour(self):
        snap = {"c": 100.0, "atr": 0.25 / 0.30 * 2 / 2, "levels": [(99.375, 1, 1)]}   # zona = 1 fascia (−0,75%…−0,5%)
        bins = {-3: (10.0, 0.0), -1: (10.0, 0.0)}
        cap, exp_ = A.lift_hour(snap, bins, 1, 0.01)
        self.assertAlmostEqual(cap, 10.0)
        self.assertAlmostEqual(exp_, 20.0 * 0.25)                       # lift 2: metà del nozionale su 1/4 dello spazio

    def test_vectorized_equals_lift_hour(self):
        rng = np.random.default_rng(3)
        snap = {"c": 30000.0, "atr": 40.0,
                "levels": [(30000 * (1 + rng.uniform(-0.09, 0.09)), int(rng.integers(1, 4)), 1 if rng.random() < 0.5 else -1)
                           for _ in range(60)]}
        snap["levels"] = [(p, t, 1 if p < 30000 else -1) for p, t, _ in snap["levels"]]
        bins = {k: (float(rng.exponential(1e6)) if k < 0 else 0.0, float(rng.exponential(1e6)) if k >= 0 else 0.0)
                for k in range(-60, 60) if rng.random() < 0.5}
        cov, nott = A.snap_arrays(snap, bins)
        for X in (0.03, 0.05, 0.10):
            for side, si in ((1, 0), (-1, 1)):
                for g, tier in enumerate((None, 1, 2, 3)):
                    a = A.lift_hour(snap, bins, side, X, tier=tier)
                    b = A.lift_parts(cov, nott, X, (si,), g)
                    self.assertAlmostEqual(a[0], b[0], places=3)
                    self.assertAlmostEqual(a[1], b[1], places=3)

    def test_aggregate(self):
        r = A.lift_aggregate(np.array([10.0, 10.0]), np.array([5.0, 5.0]), np.array([1, 2]), B=50)
        self.assertAlmostEqual(r["lift"], 2.0)


class TestData(unittest.TestCase):
    def test_zip_with_and_without_header(self):
        rows = "1577836800000,1,2,0.5,1.5,10,1577836859999,15,3,4,6,0\n"
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("a.zip", rows), ("b.zip", "open_time,open,high,low,close,volume,close_time,quote_volume,"
                                                            "count,taker_buy_volume,taker_buy_quote_volume,ignore\n" + rows)):
                with zipfile.ZipFile(os.path.join(d, name), "w") as z:
                    z.writestr("x.csv", body)
            a = D.read_zip_by_position(os.path.join(d, "a.zip"), D.KL_COLS)
            b = D.read_zip_by_position(os.path.join(d, "b.zip"), D.KL_COLS)
        self.assertEqual(a.values.tolist(), b.values.tolist())
        self.assertEqual(a.iloc[0, 6], 15)                                  # quote_volume
        self.assertEqual(a.iloc[0, 8], 6)                                   # taker_buy_quote

    def test_aggregate_5m(self):
        k = pd.DataFrame({"t": np.arange(10), "o": np.arange(10.0), "h": np.arange(10.0) + 1, "l": np.arange(10.0) - 1,
                          "c": np.arange(10.0) + 0.5, "v": np.ones(10), "qv": np.ones(10) * 2, "tbv": np.ones(10) * 0.5,
                          "tbq": np.ones(10)})
        a = D.aggregate(k, 5)
        self.assertEqual(a["t"].tolist(), [0, 5])
        self.assertEqual(a["o"].tolist(), [0.0, 5.0])
        self.assertEqual(a["h"].tolist(), [5.0, 10.0])
        self.assertEqual(a["l"].tolist(), [-1.0, 4.0])
        self.assertEqual(a["c"].tolist(), [4.5, 9.5])
        self.assertEqual(a["v"].tolist(), [5.0, 5.0])

    def test_delta_taker(self):
        np.testing.assert_allclose(D.delta_taker(np.array([10.0, 10.0, 5.0]), np.array([100.0, 100.0, 0.0]),
                                                 np.array([75.0, 50.0, 0.0])), [5.0, 0.0, 0.0])

    def test_oi_for_bars(self):
        out = D.oi_for_bars(np.array([0, 5, 10]), 5, np.array([5, 10, 15]), np.array([1.0, 0.0, 3.0]))
        # candela 0: OI a 5 = 1; candela 5: OI a 10 = 0 → si usa quello d'inizio (5) = 1; candela 10: OI a 15 = 3
        np.testing.assert_array_equal(out, [1.0, 1.0, 3.0])
        out = D.oi_for_bars(np.array([20]), 5, np.array([20, 25]), np.array([0.0, -1.0]))
        self.assertTrue(np.isnan(out[0]))

    def test_liqsnap_multi_member(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "hl_2026-11.csv.gz")
            for body in ("ts,mid,k,long_usd,short_usd,n_long,n_short\n2026-11-11T14:04,100,-3,10,0,1,0\n",
                         "ts,mid,k,long_usd,short_usd,n_long,n_short\n2026-11-11T15:04,101,2,0,5,0,1\n"):
                with open(p, "ab") as f:
                    f.write(gzip.compress(body.encode()))
            with gzip.open(os.path.join(d, "hl_eth_2026-12.csv.gz"), "wt") as f:
                f.write("ts,mid,k,long_usd,short_usd,n_long,n_short\n2026-12-10T00:20,3000,1,0,9,0,1\n")
            old = D.LIQ_DIR
            D.LIQ_DIR = d
            try:
                s = D.load_liqsnap("hl")
                e = D.load_liqsnap("hl_eth")
            finally:
                D.LIQ_DIR = old
        self.assertEqual(len(s), 2)
        self.assertEqual(len(e), 1)
        first = s[min(s)]
        self.assertEqual(first["bins"], {-3: (10.0, 0.0)})


class TestEquity(unittest.TestCase):
    def test_single_trade(self):
        c = np.array([100.0, 101.0, 102.0, 103.0])
        res = {"c": c, "t": np.arange(4) * 1440}
        rr = {"born": np.array([0]), "closed": np.array([2]), "dir": np.array([1.0]), "entry": np.array([100.0]),
              "exit": np.array([102.0])}
        eq = A.equity_1x(res, rr, 0, fee=0.0)
        self.assertAlmostEqual(eq["final"], 10200.0)
        self.assertEqual(eq["trades"], 1)
        self.assertAlmostEqual(eq["bh_final"], 10300.0)


if __name__ == "__main__":
    unittest.main()
