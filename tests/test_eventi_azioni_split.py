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


class EstrattoOggi(unittest.TestCase):
    def test_solo_alto_impatto_fino_a_domani(self):
        ev = {"aggiornato_il": "2026-12-20T19:00:00+00:00",
              "titoli": [{"ticker": "ANT", "perche": ["Wallet 3: posizione short"], "nome": "Anthropic"},
                         {"ticker": "GOOGL", "perche": ["lista fissa"]}],
              "prossimi": [{"data": "2026-12-21", "impatto": "alto", "tickers": ["ANT"], "titolo": "ANT entra nel Nasdaq-100"},
                           {"data": "2026-12-21", "impatto": "medio", "tickers": ["SPX"], "titolo": "ribilanciamento"},
                           {"data": "2026-12-24", "impatto": "alto", "tickers": ["GOOGL"], "titolo": "lontano"}]}
        pagina, files = split({"news": [], "eventi_azioni": ev})
        e = pagina["eventi_azioni"]
        self.assertTrue(e["estratto"])
        self.assertEqual([x["titolo"] for x in e["prossimi"]], ["ANT entra nel Nasdaq-100"])
        self.assertEqual(e["titoli"], [{"ticker": "ANT", "perche": ["Wallet 3: posizione short"]}])
        self.assertEqual(len(json.loads(files["news.json"])["eventi_azioni"]["prossimi"]), 3)   # intero nelle Notizie

    def test_niente_estratto_senza_eventi_vicini(self):
        pagina, _ = split({"news": [], "eventi_azioni": {"aggiornato_il": "2026-12-20", "prossimi": []}})
        self.assertNotIn("eventi_azioni", pagina)


if __name__ == "__main__":
    unittest.main()
