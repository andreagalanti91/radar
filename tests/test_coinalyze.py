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
        # funzione a gradini come Coinalyze: ore 0-7 = pagamento delle 00, 8-15 = delle 08, 16-23 = delle 16
        hist = [{"t": T0 + h * 3600, "o": 0, "h": 0, "l": 0, "c": (0.01, 0.02, 0.03)[h // 8]} for h in range(24)]
        out = [{"symbol": sym, "history": hist}]
        if "ETHUSDT_PERP.A" in (params or {}).get("symbols", ""):
            out.append({"symbol": "ETHUSDT_PERP.A", "history": [{**x, "c": x["c"] * 2} for x in hist]})
        return _resp(out)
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
        self.assertAlmostEqual(r["funding"], 0.0006)              # 0,01 + 0,02 + 0,03 % → frazione
        self.assertAlmostEqual(r["liq_long_usd"], 2e7)
        # pagamenti: ora del pagamento = candela che inizia alle 00/08/16 (tasso già pagato), BTC ed ETH
        pay = f1h.set_index("time")
        self.assertEqual([t.hour for t in pay.index], [0, 8, 16])
        self.assertAlmostEqual(pay.loc[pd.Timestamp("2026-11-28 08:00"), "BTC"], 0.0002)
        self.assertAlmostEqual(pay.loc[pd.Timestamp("2026-11-28 16:00"), "ETH"], 0.0006)

    def test_update_scrive_e_riassume(self):
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.dict(os.environ, {"COINALYZE_API_KEY": "k"}), mock.patch.object(C.requests, "get", side_effect=fake_get):
            s = C.update(tmp)
        self.assertTrue((tmp / "cz_daily.csv").exists() and (tmp / "cz_funding_8h.csv").exists())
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


class FunzionePrioritaTest(unittest.TestCase):
    """Fonti del funding dei giorni non archiviati: Coinalyze (esatto) > premio > dal vivo > OKX; source = la peggiore."""
    days = [pd.Timestamp("2026-11-28")]
    P = [pd.Timestamp("2026-11-28") + pd.Timedelta(hours=h) for h in (0, 8, 16)]

    def ser(self, vals):
        return pd.Series(vals, index=self.P)

    def test_coinalyze_vince_sul_premio(self):
        from radar import data
        out = data.provisional_funding(self.ser([1e-4, 1e-4, 1e-4]), pd.Series(dtype=float), self.days,
                                       None, self.ser([2e-4, 2e-4, 2e-4]))
        self.assertAlmostEqual(out["funding"].iloc[0], 6e-4)
        self.assertEqual(out["source"].iloc[0], "coinalyze")

    def test_pagamento_mancante_coperto_dal_premio(self):
        from radar import data
        ex = self.ser([2e-4, 2e-4, None]).dropna()
        out = data.provisional_funding(self.ser([1e-4, 1e-4, 1e-4]), pd.Series(dtype=float), self.days, None, ex)
        self.assertAlmostEqual(out["funding"].iloc[0], 5e-4)
        self.assertEqual(out["source"].iloc[0], "premio")

    def test_nessuna_fonte_nessuna_riga(self):
        from radar import data
        out = data.provisional_funding(pd.Series(dtype=float), pd.Series(dtype=float), self.days, None,
                                       self.ser([2e-4, None, 2e-4]).dropna())
        self.assertEqual(len(out), 0)

    def test_lettura_file_esatto(self):
        from radar import data
        tmp = Path(tempfile.mkdtemp()) / "cz.csv"
        pd.DataFrame({"time": self.P, "BTC": [1e-4, 2e-4, 3e-4], "ETH": [1e-5, 2e-5, 3e-5]}).to_csv(tmp, index=False)
        self.assertAlmostEqual(data.exact_funding_8h("ETH", tmp)[self.P[1]], 2e-5)
        self.assertTrue(data.exact_funding_8h("SOL", tmp).empty)
