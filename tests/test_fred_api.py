"""FRED con la chiave (21/12/2026): dal runner fredgraph.csv risponde 403; con FRED_API_KEY i moduli usano l'API ufficiale."""
import os
import unittest
from unittest import mock

import pandas as pd


class R:
    def __init__(self, obs): self.obs = obs
    def raise_for_status(self): pass
    def json(self): return {"observations": self.obs}


def falso_get(visti):
    def get(url, params=None, headers=None, timeout=None):
        visti.append((url, params))
        if "api.stlouisfed.org" not in url:
            raise AssertionError("usato fredgraph invece dell'API")
        sid = params["series_id"]
        giorni = pd.date_range("2025-01-01", periods=300, freq="D")
        return R([{"date": str(d.date()), "value": "." if i == 5 else str(100 + i * 0.1)} for i, d in enumerate(giorni)])
    return get


class ConChiave(unittest.TestCase):
    def test_csv_stesso_formato(self):
        from radar import fred
        v = []
        t = fred.osservazioni_csv("VIXCLS", "2025-01-01", "k", get=falso_get(v))
        self.assertTrue(t.startswith("observation_date,VIXCLS\n"))
        self.assertIn(",.\n", t)   # valore mancante come in fredgraph
        self.assertNotIn("Mozilla", fred.UA["User-Agent"])

    def test_macro_context_vix_usano_api(self):
        from radar import context, macro, vix
        v = []
        with mock.patch.dict(os.environ, {"FRED_API_KEY": "k"}), mock.patch("requests.get", falso_get(v)):
            self.assertGreater(len(macro._fred("DGS10")), 100)
            self.assertGreater(len(context.fetch_fred("WALCL", pd.Timestamp("2026-01-01"))), 100)
            self.assertEqual(vix._fred()["source"], "FRED VIXCLS")
        self.assertTrue(all("api.stlouisfed.org" in u for u, _ in v))
        self.assertTrue(all(p["api_key"] == "k" for _, p in v))

    def test_senza_chiave_resta_il_grafico(self):
        from radar import fred
        with mock.patch.dict(os.environ, {"FRED_API_KEY": ""}):
            self.assertEqual(fred.csv_o_api("X", "2025-01-01", lambda: "grafico"), "grafico")


if __name__ == "__main__":
    unittest.main()
