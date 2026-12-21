"""Regola del progetto: nessun User-Agent da browser verso siti terzi (21/12/2026); dollaro via API FRED con la chiave."""
import os
import re
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class NienteBrowser(unittest.TestCase):
    def test_nessun_mozilla_nel_codice_del_tool(self):
        colpevoli = [p.name for p in (ROOT / "radar").glob("*.py") if re.search(r"Mozilla/\d", p.read_text(encoding="utf-8"))]
        self.assertEqual(colpevoli, [])


class FredApi(unittest.TestCase):
    def test_con_chiave_usa_api_ufficiale(self):
        from radar import dollaro
        visti = {}

        class R:
            def raise_for_status(self): pass
            def json(self):
                return {"observations": [{"date": f"2025-{1 + i // 28:02d}-{1 + i % 28:02d}", "value": str(120 + i * 0.01)}
                                         for i in range(200)]}

        def get(url, params=None, headers=None, timeout=None):
            visti.update(url=url, params=params, headers=headers)
            return R()

        with mock.patch.dict(os.environ, {"FRED_API_KEY": "chiave-finta"}), mock.patch("requests.get", get):
            s = dollaro.fetch_fred()
        self.assertEqual(visti["url"], dollaro.FRED_API)
        self.assertEqual(visti["params"]["series_id"], "DTWEXBGS")
        self.assertNotIn("Mozilla", visti["headers"]["User-Agent"])
        self.assertEqual(len(s), 200)

    def test_senza_chiave_resta_il_csv(self):
        from radar import dollaro
        csv = "observation_date,DTWEXBGS\n" + "\n".join(f"2025-{1 + i // 28:02d}-{1 + i % 28:02d},{120 + i * 0.01}" for i in range(150))
        with mock.patch.dict(os.environ, {"FRED_API_KEY": ""}):
            s = dollaro.fetch_fred(http=lambda url, params: csv)
        self.assertEqual(len(s), 150)


if __name__ == "__main__":
    unittest.main()
