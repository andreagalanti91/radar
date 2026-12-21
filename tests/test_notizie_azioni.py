"""Notizie · Azioni seguite (R.eventi_azioni da radar/eventi_azioni.py, 21/12/2026) e nome RadarSignal nella testata.

Con il blocco: card «Prossimi eventi sulle azioni seguite» (oggi evidenziato, perché lo seguiamo, «Più avanti» chiuso), card «Notizie
sulle azioni» con filtri per titolo e impatto e «Mostra tutte», riga chiusa con fonti e controlli, riga compatta in «Cosa succede oggi?».
Senza il blocco: sezione nascosta, nessun errore. A 400 px nessuno scorrimento orizzontale. Pagina vera servita in locale, rete esterna
bloccata, orologio del browser fermo al 21/12/2026 (il blocco di prova è del giro finto di tests/test_eventi_azioni.py)."""
from __future__ import annotations

import contextlib
import functools
import http.server
import io
import json
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path

from radar import eventi_azioni as ea
from radar.dashboard import render
from tests.test_eventi_azioni import NOW, Rete, cartella_dati
from tests.test_pagina_leggera import report

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
ORA = datetime(2026, 12, 21, 17, 0, tzinfo=timezone.utc)   # 18:00 a Roma, un'ora dopo il giro di prova


def blocco() -> dict:
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):   # i controlli del giro vanno nel log: qui muti
        return ea.giro(cartella_dati(t), now=NOW, get=Rete(), env={"ALPHAVANTAGE_API_KEY": "chiave"})


class Testo(unittest.TestCase):
    def test_nome_radarsignal(self):
        self.assertTrue(T.startswith("<title>RadarSignal</title>"))
        self.assertNotIn("Radar Signal", T)
        self.assertEqual(T.count("<small>crypto · mercati</small>"), 2)        # logo della sidebar e della barra in alto
        self.assertNotIn("BTC · W3.2</small>", T)
        self.assertIn('Bitcoin · <span id="pairTag">BTC/USDT</span>', T)       # BTC come asset resta

    def test_sezione_e_collegamenti(self):
        self.assertIn('<div class="section" id="eaSec" hidden>', T)
        v = T[T.index('<div class="view" id="v-notizie"'):T.index('<div class="section" id="agSec">')]
        self.assertIn('id="eaSec"', v)                                            # in testa alla pagina Notizie
        self.assertIn("renderAzioni(); renderToday();", T)                       # ridisegnata con le notizie
        self.assertIn("R.eventi_azioni = j.eventi_azioni;", T)                   # e al ricaricamento di news.json ogni 10 minuti
        self.assertIn("+ eaToday() +", T[T.index("function renderToday()"):])


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ea = blocco()
        for nome, con in (("con", True), ("senza", False)):
            rep = json.loads(json.dumps(report()))
            for k in ("weekly", "weekly_eth"):   # campi della card di Posizioni che il report sintetico non ha (come test_pagina_leggera)
                rep[k].update(market="perp", expo=1.0)
            if con:
                rep["eventi_azioni"] = cls.ea
            render(rep, Path(cls.tmp.name) / nome / "index.html")

        class Q(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=cls.tmp.name))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        try:
            cls.p = sync_playwright().start()
            cls.b = cls.p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            cls.srv.shutdown()
            cls.srv.server_close()
            raise unittest.SkipTest(f"chromium non disponibile: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.p.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def apri(self, sito, vista="notizie", w=400):
        pg = self.b.new_page(viewport={"width": w, "height": 860})
        pg.clock.set_fixed_time(ORA)   # Date.now fermo, i timer della pagina girano
        self.err = []
        pg.on("pageerror", lambda e: self.err.append(str(e)))
        base = f"http://127.0.0.1:{self.srv.server_address[1]}/{sito}/"
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        pg.goto(f"{base}index.html?demo=1#{vista}")
        pg.wait_for_function("!window.lazyPending('notizie')", timeout=15000)
        pg.wait_for_timeout(200)
        return pg

    def test_card_con_i_dati(self):
        pg = self.apri("con")
        self.assertTrue(pg.is_visible("#eaSec"))
        self.assertTrue(pg.is_visible("#eaEv") and pg.is_visible("#eaNw"))
        self.assertEqual(pg.inner_text("#eaEv .eaDay.hot").strip(), "Oggi · lun 21 dic")
        ant = pg.inner_text("#eaEvL > a.eaEv")                                    # primo evento: ANT nel Nasdaq-100, alto, perché
        for x in ("ANT entra nel Nasdaq-100", "Ingresso in un indice", "alto", "Perché lo seguiamo: Wallet 2: posizione short"):
            self.assertIn(x, ant)
        self.assertTrue(pg.get_attribute("#eaEvL > a.eaEv", "href").startswith("https://"))
        self.assertEqual(pg.get_attribute("#eaEvL > a.eaEv", "target"), "_blank")
        piu = pg.query_selector("#eaEvL details.eaMore")                          # «Più avanti» chiuso, con lockup e trimestrali
        self.assertIsNotNone(piu)
        self.assertFalse(piu.evaluate("d => d.open"))
        self.assertIn(f"Più avanti: {len(self.ea['piu_avanti'])} eventi", piu.inner_text())
        self.assertIn("ANT: scadenza del lockup", piu.text_content())
        self.assertEqual(pg.eval_on_selector_all(".eaNl a", "a => a.length"), 6)  # le prime 6, poi «Mostra tutte»
        self.assertIn(f"Mostra tutte ({len(self.ea['notizie'])})", pg.inner_text("#eaAll"))
        src = pg.inner_text("#eaSrcS")
        self.assertRegex(src, r"Fonti: \d+ attive · \d+ escluse · \d+ controlli")
        self.assertFalse(pg.evaluate("document.getElementById('eaSrc').open"))
        self.assertIn("SEC EDGAR", pg.text_content("#eaSrcL"))
        self.assertIn("esclusa", pg.text_content("#eaSrcL"))
        self.assertEqual(self.err, [])
        pg.close()

    def test_filtri(self):
        pg = self.apri("con")
        N = self.ea["notizie"]
        n_hood = sum("HOOD" in n["tickers"] for n in N)
        self.assertIn(f"HOOD{n_hood}", pg.inner_text("#eaFt").replace("\n", ""))
        pg.click("#eaFt button[data-k='HOOD']")
        pg.click("#eaAll") if pg.query_selector("#eaAll") else None
        righe = pg.eval_on_selector_all(".eaNl a", "a => a.map(x => x.innerText)")
        self.assertEqual(len(righe), n_hood)
        self.assertTrue(all("HOOD" in r for r in righe))
        pg.click("#eaFt button[data-k='']")
        pg.click("#eaFi button[data-k='alto']")                                   # filtro d'impatto: solo «alto»
        n_alto = sum(n["impatto"] == "alto" for n in N)
        self.assertEqual(pg.eval_on_selector_all(".eaNl a", "a => a.length"), min(n_alto, 6))
        self.assertTrue(all(" alto" in r or "\nalto" in r or "alto\n" in r for r in pg.eval_on_selector_all(".eaNl a", "a => a.map(x => x.innerText)")))
        self.assertEqual(pg.get_attribute("#eaFi button[data-k='alto']", "aria-checked"), "true")
        pg.click("#eaFi button[data-k='']")
        pg.click("#eaAll")
        self.assertEqual(pg.eval_on_selector_all(".eaNl a", "a => a.length"), len(N))
        self.assertIsNone(pg.query_selector("#eaAll"))
        self.assertEqual(self.err, [])
        pg.close()

    def test_senza_dati_niente_sezione(self):
        pg = self.apri("senza")
        self.assertTrue(pg.evaluate("document.getElementById('eaSec').hidden"))
        self.assertFalse(pg.is_visible("#eaSec"))
        self.assertTrue(pg.is_visible("#agSec"))
        pg.evaluate("location.hash = '#oggi'")
        pg.wait_for_timeout(200)
        self.assertNotIn("azioni", pg.inner_text("#todayN"))
        self.assertEqual(self.err, [])
        pg.close()

    def test_riga_in_oggi(self):
        pg = self.apri("con")                                                     # news.json scaricato aprendo Notizie
        pg.evaluate("location.hash = '#oggi'")
        pg.wait_for_timeout(200)
        r = pg.query_selector("#todayN a.k-row[href='#notizie']")
        self.assertIsNotNone(r)
        self.assertIn("ANT entra nel Nasdaq-100", r.inner_text())
        self.assertIn("Wallet 2: posizione short", r.inner_text())
        self.assertEqual(self.err, [])
        pg.close()

    def test_telefono_senza_scorrimento_orizzontale(self):
        for w in (360, 400):
            pg = self.apri("con", w=w)
            pg.evaluate("document.querySelector('.eaMore').open = true; document.getElementById('eaSrc').open = true")
            pg.click("#eaAll")
            sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            self.assertLessEqual(sw, cw, w)
            fuori = pg.evaluate("""() => [...document.querySelectorAll('#eaSec *')].filter(e => { const r = e.getBoundingClientRect();
                return r.width && r.right > innerWidth + 1 && !e.closest('.seg.scroll'); }).map(e => e.className || e.tagName)""")
            self.assertEqual(fuori, [], w)
            self.assertEqual(self.err, [])
            pg.close()


if __name__ == "__main__":
    unittest.main()
