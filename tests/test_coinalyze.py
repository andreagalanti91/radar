import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import coinalyze as C


def _resp(payload, code=200):
    r = mock.Mock(); r.status_code = code; r.json.return_value = payload; r.headers = {}
    r.raise_for_status = mock.Mock()
    return r


T0 = int(pd.Timestamp("2026-11-28").timestamp())


def fake_get(url, params=None, headers=None, timeout=None):
    assert headers == {"api_key": "k"}
    ep = url.rsplit("/", 1)[-1]
    sym = "BTCUSDT_PERP.A"
    if ep == "ohlcv-history":
        return _resp([{"symbol": sym, "history": [{"t": T0, "o": 1, "h": 1, "l": 1, "c": 1, "v": 100.0, "bv": 60.0}]}])
    if ep == "open-interest-history":
        return _resp([{"symbol": sym, "history": [{"t": T0, "o": 1, "h": 1, "l": 1, "c": 6e9}]}])
    if ep == "liquidation-history":
        return _resp([{"symbol": sym, "history": [{"t": T0, "l": 2e7, "s": 3e6}]}])
    if ep == "funding-rate-history":
        hist = [{"t": T0 + h * 3600, "o": 0, "h": 0, "l": 0, "c": 0.01} for h in range(24)]
        return _resp([{"symbol": sym, "history": hist}])
    return _resp([])


class CoinalyzeTest(unittest.TestCase):
    def test_senza_chiave_nulla(self):
        with mock.patch.dict(os.environ, {"COINALYZE_API_KEY": ""}):
            self.assertIsNone(C.update(Path(tempfile.mkdtemp())))

    def test_parsing_e_unita(self):
        with mock.patch.object(C.requests, "get", side_effect=fake_get):
            daily, f1h = C.fetch("k", now=pd.Timestamp("2026-11-29 12:00"))
        r = daily[daily["exchange"] == "binance"].iloc[0]
        self.assertAlmostEqual(r["flow"], 0.2)                    # (2·60 − 100)/100
        self.assertAlmostEqual(r["funding"], 3 * 0.0001)          # 3 pagamenti da 0,01% → frazione
        self.assertAlmostEqual(r["liq_long_usd"], 2e7)
        self.assertAlmostEqual(f1h["binance"].iloc[0], 0.0001)

    def test_update_scrive_e_riassume(self):
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.dict(os.environ, {"COINALYZE_API_KEY": "k"}), mock.patch.object(C.requests, "get", side_effect=fake_get):
            s = C.update(tmp)
        self.assertTrue((tmp / "cz_daily.csv").exists() and (tmp / "cz_funding_1h.csv").exists())
        self.assertAlmostEqual(s["by_exchange"]["binance"]["oi_usd"], 6e9)


if __name__ == "__main__":
    unittest.main()


class PreanalisiFlussiTest(unittest.TestCase):
    def test_riga_flussi_nella_preanalisi(self):
        from radar import preview
        dv = {"date": "2026-11-29", "source": "Coinalyze (Binance, Bybit, OKX)", "flow_total": -0.013,
              "liq_long_usd": 2.1e7, "liq_short_usd": 4e6, "oi_usd": 1e10,
              "by_exchange": {"binance": {"flow": -0.0130, "funding": 0.000171}, "bybit": {"flow": 0.004, "funding": None}}}
        f = pd.DataFrame({"close": [1.0]}, index=[pd.Timestamp("2026-11-29")])
        w = pd.DataFrame({"sma": [None], "ema21": [None]})
        it = {i["key"]: i for i in preview.today(f, w, {"derivati": dv}, 90000.0)["items"]}
        self.assertIn("flussi_cz", it)
        self.assertEqual(it["flussi_cz"]["value"], "−1,3%")
        self.assertIn("venditori a mercato", it["flussi_cz"]["read"])
        self.assertIn("Binance −1,3%", it["flussi_cz"]["read"])
