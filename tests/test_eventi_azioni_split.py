"""Eventi sulle azioni (21/12/2026): stanno in news.json (pagina Notizie), non nella pagina principale."""
import json
import unittest

from radar.dashboard import split


class Split(unittest.TestCase):
    def test_eventi_in_news_json(self):
        rep = {"news": [{"title": "x", "level": "alto"}], "calendar": [], "banks": [],
               "eventi_azioni": {"prossimi": [{"titolo": "ANT entra nel Nasdaq-100"}]}}
        pagina, files = split(rep)
        self.assertNotIn("eventi_azioni", pagina)
        nj = json.loads(files["news.json"])
        self.assertEqual(nj["eventi_azioni"]["prossimi"][0]["titolo"], "ANT entra nel Nasdaq-100")

    def test_eventi_anche_senza_notizie(self):
        pagina, files = split({"eventi_azioni": {"prossimi": []}})
        self.assertNotIn("eventi_azioni", pagina)
        self.assertIn("eventi_azioni", json.loads(files["news.json"]))


if __name__ == "__main__":
    unittest.main()
