"""Operazioni di breve termine nel diario Telegram (radar/journal.py, parola chiave «breve»): parsing in ogni posizione,
separazione da W3.2 (compare, averages, real_vs_model), attese di conferma non chiuse (radar/conferme.py), uscite con un
W3.2 e una breve aperte sullo stesso asset, /uscito ambiguo, R con e senza stop, /registro breve, breve_registro.
Nessuna rete né file: solo journal.handle sul registro in memoria."""
import copy
import unittest
from unittest import mock

from radar import conferme, journal

ST = {"weekly": {"status": "aperto", "side": "short", "signal_date": "2026-12-06"}}
CAP = 30000.0


def _j():
    return {"exchange": "bybit", "trades": [],
            "ref": {"w2": {"signal_date": "2026-12-06", "entry": 89210.0, "entry_time": "2026-12-07 00:00:00"}}}


class _Base(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(journal, "capital_of", lambda a: CAP)
        p.start()
        self.addCleanup(p.stop)
        self.j = _j()

    def h(self, text, when="2026-12-09 10:00:00", st=ST):
        return journal.handle(text, when, self.j, st)


class TestParsing(unittest.TestCase):
    def test_parola_in_ogni_posizione(self):
        for txt in ("/entrato breve 50549 0,1 btc long", "/entrato 50549 breve 0,1 btc long",
                    "/entrato 50549 0,1 breve btc long", "/entrato 50549 0,1 btc long breve", "/entrato 50549 0,1 btc BREVE long"):
            cmd, a = journal.parse(txt)
            self.assertEqual((cmd, a["price"], a["qty"], a["asset"], a["side"], a["strategy"], a.get("breve")),
                             ("entrato", 50549, 0.1, "BTC", "long", "breve", True), txt)
            self.assertEqual(a["words"], [], txt)
        self.assertTrue(journal.parse("/registro breve")[1].get("breve"))
        self.assertTrue(journal.parse("/uscito 51200 btc breve")[1].get("breve"))

    def test_stop_solo_con_breve(self):
        a = journal.parse("/entrato 50549 0,1 btc long breve stop 49.500 comm 2")[1]
        self.assertEqual((a["stop"], a["fee"], a["qty"]), (49500, 2.0, 0.1))
        a = journal.parse("/entrato stop 49500 breve 50549 long")[1]
        self.assertEqual((a["stop"], a["price"]), (49500, 50549))
        # senza «breve» tutto come prima: «stop» resta il motivo dell'uscita, nessuna chiave nuova
        cmd, a = journal.parse("/uscito 59800 0,2 btc comm 6 stop")
        self.assertEqual((a["price"], a["qty"], a["words"], a["strategy"]), (59800, 0.2, ["stop"], None))
        self.assertNotIn("stop", a)
        self.assertNotIn("breve", a)
        # con «breve», in /uscito «stop» resta il motivo
        a = journal.parse("/uscito 49500 btc breve stop")[1]
        self.assertEqual((a["words"], a.get("stop")), (["stop"], None))


class TestSeparazioneW32(_Base):
    def test_compare_averages_rvm_invariati(self):
        self.h("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00")
        before = (copy.deepcopy(journal.averages(self.j)), copy.deepcopy(journal.real_vs_model(self.j)),
                  copy.deepcopy(self.j["trades"][0]), copy.deepcopy(self.j["ref"]))
        self.h("/entrato 50549 0,1 btc long breve stop 49500 comm 2")
        self.h("/uscito 51200 btc breve comm 3")
        self.h("/entrato 2100 0,5 eth short breve")
        t = self.j["trades"][1]
        self.assertEqual((t["strategy"], t["signal"], t["signal_date"]), ("breve", {}, None))
        self.assertNotIn("compare", t)
        self.assertEqual(journal.averages(self.j), before[0])
        self.assertEqual(journal.real_vs_model(self.j), before[1])
        self.assertEqual(self.j["trades"][0], before[2])   # il W3.2 aperto non è toccato
        self.assertEqual(self.j["ref"], before[3])

    def test_registro_w32_non_elenca_le_brevi(self):
        self.h("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00")
        self.h("/entrato 50549 0,1 btc long breve")
        r = self.h("/registro")
        self.assertIn("W3.2 BTC SHORT", r)
        self.assertNotIn("2026-12-09-", r.split("Breve termine")[0])
        self.assertIn("Medie su 1 operazione (0 chiuse)", r)
        self.assertIn("Breve termine: 1 operazione · /registro breve", r)

    def test_registro_senza_brevi_identico(self):
        self.h("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00")
        self.assertNotIn("Breve", self.h("/registro"))
        self.assertNotIn("Breve", journal.summary({"trades": []}))


class TestConferme(_Base):
    def test_breve_non_chiude_le_attese(self):
        ing = {"asset": "BTC", "kind": "ingresso", "signal_date": "2026-12-06", "side": "long", "rif": "2026-12-06"}
        usc = {"asset": "BTC", "kind": "uscita", "signal_date": "2026-11-15", "side": "long", "rif": "2026-12-06"}
        self.h("/entrato 50549 0,1 btc long breve", "2026-12-07 09:00:00")
        self.h("/uscito 51200 btc breve", "2026-12-07 12:00:00")
        self.assertIsNone(conferme.confermata(ing, self.j))
        self.assertIsNone(conferme.confermata(usc, self.j))
        self.h("/entrato 50600 btc long", "2026-12-07 13:00:00")   # la stessa cosa senza «breve»: chiude
        self.assertEqual(conferme.confermata(ing, self.j), "/entrato")


class TestUscite(_Base):
    def test_entrambe_aperte_sullo_stesso_asset(self):
        self.h("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00")
        self.h("/entrato 88000 0,1 btc long breve stop 87000")
        w, b = self.j["trades"]
        r = self.h("/uscito 88500 btc breve", "2026-12-09 12:00:00")
        self.assertIn("BTC · Breve termine · Uscita dal LONG registrata a $88.500", r)
        self.assertIsNone(w["exit"])
        self.assertEqual(b["exit"]["price"], 88500)
        self.h("/entrato 88200 0,1 btc long breve", "2026-12-09 13:00:00")
        r = self.h("/uscito 87000 btc", "2026-12-10 09:00:00")   # senza «breve»: W3.2
        self.assertIn("BTC · Uscita dallo SHORT registrata a $87.000", r)
        self.assertIn("W3.2 · id", r)
        self.assertEqual(w["exit"]["price"], 87000)
        self.assertIsNone(self.j["trades"][2]["exit"])

    def test_chiude_l_ultima_breve_dell_asset(self):
        self.h("/entrato 88000 0,1 btc long breve", "2026-12-09 09:00:00")
        self.h("/entrato 2100 0,5 eth short breve", "2026-12-09 09:30:00")
        self.h("/entrato 88400 0,1 btc short breve", "2026-12-09 10:00:00")
        self.h("/uscito 88100 breve", "2026-12-09 11:00:00")   # asset dal prezzo: BTC
        b1, e, b2 = self.j["trades"]
        self.assertIsNone(b1["exit"])
        self.assertIsNone(e["exit"])
        self.assertEqual(b2["exit"]["price"], 88100)

    def test_uscito_ambiguo_chiede_breve(self):
        self.h("/entrato 50549 0,1 btc long breve")
        r = self.h("/uscito 51200 btc", "2026-12-09 12:00:00")
        self.assertTrue(r.startswith("❔ <b>Operazione di breve termine aperta: aggiungi «breve»</b>"), r)
        self.assertIn("/uscito 51200 btc breve", r)
        self.assertIsNone(self.j["trades"][0]["exit"])
        r = self.h("/aggiungi 50400 0,05", "2026-12-09 12:00:00")
        self.assertIn("aggiungi «breve»", r)
        self.assertEqual(len(self.j["trades"][0]["entries"]), 1)

    def test_breve_senza_aperte(self):
        self.h("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00")
        r = self.h("/uscito 88000 btc breve")
        self.assertIn("Nessuna operazione di breve termine BTC aperta", r)
        self.assertIsNone(self.j["trades"][0]["exit"])

    def test_parziale_breve(self):
        self.h("/entrato 50000 0,2 btc long breve stop 49000")
        r = self.h("/uscito 51000 0,1 btc breve", "2026-12-09 11:00:00")
        self.assertIn("Breve termine · Uscita parziale dal LONG", r)
        self.assertIn("/uscito &lt;prezzo&gt; 0,1 btc breve", r)
        self.assertIsNone(self.j["trades"][0]["exit"])


class TestRischioR(_Base):
    def test_con_stop(self):
        r = self.h("/entrato 50000 0,1 btc long breve stop 49500 comm 2")
        self.assertTrue(r.startswith("✅ <b>BTC · Breve termine · Ingresso LONG registrato a $50.000</b>\n"), r)
        self.assertIn("Stop: $49.500 (−1,00% dal medio) · rischio $50 (0,17% del capitale BTC)", r)
        self.assertIn("Breve termine · id 2026-12-09-1", r)
        r = self.h("/uscito 51000 btc breve comm 3", "2026-12-09 12:00:00")
        t = self.j["trades"][0]
        self.assertAlmostEqual(t["pnl_usd"], 0.1 * 1000 - 5, places=2)
        self.assertAlmostEqual(t["r"], 95 / 50, places=2)
        self.assertIn("Risultato: +$95 (+1,90% sull'importo · +0,32% sul capitale BTC) · +1,90 R", r)
        self.assertIn("Commissioni: $5,00 · bybit", r)

    def test_short_in_perdita(self):
        self.h("/entrato 2000 1 eth short breve stop 2050")
        self.h("/uscito 2050 eth breve stop", "2026-12-09 12:00:00")
        t = self.j["trades"][0]
        self.assertAlmostEqual(t["r"], -1.0, places=2)
        self.assertEqual(t["exit"]["reason"], "stop")

    def test_rischio_senza_capitale(self):
        with mock.patch.object(journal, "capital_of", lambda a: 0):
            r = self.h("/entrato 50000 0,1 btc long breve stop 49500")
        self.assertIn("rischio $50\n", r + "\n")
        self.assertNotIn("del capitale", r)

    def test_senza_stop_niente_r(self):
        r = self.h("/entrato 50000 0,1 btc long breve")
        self.assertIn("Stop: non indicato", r)
        r = self.h("/uscito 50500 btc breve", "2026-12-09 12:00:00")
        self.assertIsNone(self.j["trades"][0]["r"])
        self.assertIn("Risultato: +$50", r)
        self.assertIn("Senza stop: niente R.", r)
        self.assertNotIn(" R\n", r)

    def test_stop_dal_lato_sbagliato_e_lato_mancante(self):
        self.assertIn("Stop dal lato sbagliato", self.h("/entrato 50000 btc long breve stop 50500"))
        self.assertIn("specifica il lato", self.h("/entrato 50000 btc breve"))
        self.assertEqual(self.j["trades"], [])

    def test_aggiungi_ricalcola_il_rischio(self):
        self.h("/entrato 50000 0,1 btc long breve stop 49500")
        r = self.h("/aggiungi 49800 0,1 breve", "2026-12-09 10:30:00")
        t = self.j["trades"][0]
        self.assertAlmostEqual(t["risk_usd"], 0.2 * (49900 - 49500), places=2)
        self.assertIn("Breve termine · Pezzo aggiunto all'ingresso LONG a $49.800", r)


class TestRegistroBreve(_Base):
    def test_registro_e_riepilogo(self):
        self.h("/entrato 50000 0,1 btc long breve stop 49500 comm 2", "2026-12-08 09:00:00")
        self.h("/uscito 51000 btc breve comm 3", "2026-12-08 12:00:00")          # +95 $, +1,9 R
        self.h("/entrato 2000 1 eth short breve stop 2050", "2026-12-09 09:00:00")
        self.h("/uscito 2050 eth breve", "2026-12-09 10:00:00")                 # −50 $, −1 R
        self.h("/entrato 50500 0,1 btc long breve", "2026-12-09 11:00:00")      # aperta
        self.h("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00")      # W3.2: fuori
        b = journal.breve_registro(self.j)
        s = b["riepilogo"]
        self.assertEqual((s["n"], s["chiuse"], s["aperte"], s["vinte"], s["wr_pct"]), (3, 2, 1, 1, 50.0))
        self.assertAlmostEqual(s["pnl_usd"], 45.0, places=2)
        self.assertAlmostEqual(s["r_medio"], (1.9 - 1.0) / 2, places=2)
        self.assertEqual([r["id"] for r in b["rows"]], ["2026-12-09-2", "2026-12-09-1", "2026-12-08-1"])
        self.assertTrue(all(r["asset"] in ("BTC", "ETH") for r in b["rows"]))
        r = self.h("/registro breve", "2026-12-09 12:00:00")
        self.assertTrue(r.startswith("📒 <b>Breve termine · diario delle operazioni</b>\n"), r)
        self.assertIn("2026-12-08-1 · BTC LONG · medio $50.000 · uscita $51.000 · +2,00% · +$95 · +1,90 R", r)
        self.assertIn("2026-12-09-2 · BTC LONG · medio $50.500 · aperta", r)
        self.assertIn("Riepilogo: 3 operazioni (2 chiuse) · vinte 1 su 2 (WR 50%) · risultato +$45 · "
                      "R medio +0,45 R (su 2 chiuse con stop)", r)
        self.assertNotIn("W3.2 BTC", r)
        self.assertNotIn("registro", b["rows"][0])   # righe semplici per la pagina

    def test_registro_vuoto_e_html(self):
        from test_telegram_formato import check_html
        r = self.h("/registro breve")
        self.assertIn("Breve termine: nessuna operazione", r)
        self.assertEqual(journal.breve_registro({"trades": []})["riepilogo"]["wr_pct"], None)
        self.assertEqual(journal.breve_registro({})["rows"], [])
        out = [r, journal.HELP]
        out.append(self.h("/entrato 50000 0,1 btc long breve stop 49500"))
        out.append(self.h("/uscito 51200 btc", "2026-12-09 11:00:00"))
        out.append(self.h("/uscito 51000 0,05 btc breve", "2026-12-09 11:00:00"))
        out.append(self.h("/uscito 51000 btc breve", "2026-12-09 12:00:00"))
        out.append(self.h("/registro breve"))
        for txt in out:
            self.assertEqual(check_html(txt)[0], [], txt)

    def test_aiuto_cita_il_breve(self):
        h = self.h("/aiuto")
        self.assertIn("breve", h)
        self.assertIn("/registro breve", h)
        self.assertTrue(h.startswith("📒 <b>"))


if __name__ == "__main__":
    unittest.main()


class TestRegistroNelReportBreve(unittest.TestCase):
    def test_breve_giro_espone_il_registro(self):
        import json as _json
        import tempfile as _tf
        from pathlib import Path as _P
        from radar import breve
        with _tf.TemporaryDirectory() as td:
            j = {"exchange": "bybit", "trades": [{"id": "2026-12-09-1", "asset": "BTC", "side": "long", "strategy": "breve",
                                                   "entries": [{"price": 50549.0, "qty": 0.1, "time": "2026-12-09 20:00:00"}]}]}
            (_P(td) / "journal.json").write_text(_json.dumps(j))
            def no_net(*a, **k):
                raise ConnectionError("niente rete")
            out = breve.giro(now="2026-12-09 21:00", data_dir=_P(td), get=no_net)
        self.assertIsNotNone(out.get("registro"))
        self.assertEqual(out["registro"]["riepilogo"]["n"], 1)
