import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import data as D


class FundingLiveTest(unittest.TestCase):
    def test_registra_e_stima_pagamenti(self):
        tmp = Path(tempfile.mkdtemp()) / "fl.csv"
        rows = [{"market": "Binance (Futures)", "symbol": "BTCUSDT", "funding_rate": 0.005},
                {"market": "Bybit (Futures)", "symbol": "BTCUSDT", "funding_rate": 0.007},
                {"market": "OKX (Futures)", "symbol": "BTC-USDT-SWAP", "funding_rate": 0.009}]
        resp = mock.Mock(); resp.json.return_value = rows
        times = [pd.Timestamp("2026-11-30 06:30"), pd.Timestamp("2026-11-30 07:30")]
        for t in times:
            with mock.patch.object(D, "_get", return_value=resp), mock.patch("pandas.Timestamp.utcnow", return_value=t.tz_localize("UTC")):
                r = D.record_live_funding("BTC", path=tmp)
        self.assertAlmostEqual(r["binance"], 0.00005)
        s = D.live_funding_8h("BTC", path=tmp)
        self.assertIn(pd.Timestamp("2026-11-30 08:00"), s.index)          # ultimo campione entro 2 h prima del pagamento
        self.assertAlmostEqual(s[pd.Timestamp("2026-11-30 08:00")], 0.00005)

    def test_priorita_premio_live_okx(self):
        d = pd.Timestamp("2026-11-30")
        prem = pd.Series({d: 1e-4, d + pd.Timedelta(hours=8): 1e-4})
        live = pd.Series({d + pd.Timedelta(hours=16): 2e-4})
        okx = pd.Series({d + pd.Timedelta(hours=h): 9e-4 for h in (0, 8, 16)})
        out = D.provisional_funding(prem, okx, [d.date()], live)
        self.assertAlmostEqual(out.loc[d, "funding"], 4e-4)
        self.assertEqual(out.loc[d, "source"], "live")
        out2 = D.provisional_funding(prem, okx, [d.date()])                 # senza registro: come prima
        self.assertEqual(out2.loc[d, "source"], "okx")

    def test_rete_assente(self):
        with mock.patch.object(D, "_get", side_effect=D.requests.RequestException("x")):
            self.assertIsNone(D.record_live_funding("BTC", path=Path(tempfile.mkdtemp()) / "x.csv"))


if __name__ == "__main__":
    unittest.main()
