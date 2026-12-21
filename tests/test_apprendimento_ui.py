"""Scanner · scheda «Cosa ha imparato il radar» (#scApp, report.apprendimento di radar/apprendimento.py, 09/12/2026): tabella degli
strumenti in avanti (segnali, chiusi/aperti, risultato, stato rispetto ai limiti del backtest), allarmi di deriva e controlli solo se
presenti (altrimenti «Nessun allarme.»), ipotesi in osservazione con fonte e avanzamento, proposte con la frase «decide l'utente»,
nota in fondo. Senza report.apprendimento: messaggio «non disponibili», nessun errore. Sta nella vista Scanner, dopo i registri sulla carta."""
import functools
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

from tests.test_scanner_posizioni import REPORT

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
NOTA = "Misura in avanti: solo dati arrivati dopo l'avvio di ogni registro. Nessuna regola cambia da sola."

# forma di radar.apprendimento.compatto() (estratto del report pubblicato del 09/12/2026)
AP = {"versione": 1, "aggiornato": "2026-12-09T19:26Z",
      "strumenti": {
          "w32_btc": {"nome": "W3.2 BTC", "stato": "ok", "avvio": "2026-10-31", "n_segnali": 1, "chiusi": 0, "aperti": 1,
                      "unita": "% sul capitale dell'asset (modello, 1x)", "aperti_pnl_pct": [26.89],
                      "limiti": {"stato": "dentro", "dato": "Dentro i limiti storici · calo −4,8% (limite −21,1%)"},
                      "diario": {"n": 0, "stato": "nessuna operazione vera registrata"}},
          "diario": {"nome": "Diario reale (W3.2)", "stato": "vuoto", "motivo": "nessuna operazione vera registrata", "n_segnali": 0,
                     "chiusi": 0, "aperti": 0, "limiti": {"stato": "vedi W3.2 (limiti.real_check)"}},
          "scanner": {"nome": "Scanner sulla carta", "stato": "ok", "avvio": "2026-12-06", "n_segnali": 9, "chiusi": 0, "aperti": 9,
                      "cumulato_pct": 0.0, "limiti": {"stato": "non dichiarato", "dato": "nessun backtest dichiarato"}}},
      "allarmi": [], "controlli": [],
      "revisione": {"settimana": "2026-12-06", "eseguita": "2026-12-09T19:26Z", "candidati": [
          {"id": "eccesso_short", "descrizione": "Short di W3.2: vendere metà all'evento di eccesso",
           "fonte": "PREREG 6a775ca (research/w33_verifica); lezioni 139, 141 e 142", "esito": "in raccolta",
           "motivazione": "0/3 eventi fuori campione", "settimane": 0, "settimane_minime": 0, "eventi": 0, "eventi_minimi": 3,
           "numeri": {"eventi_fuori_campione": 0, "chiusi": 0}},
          {"id": "emergenti_v3", "descrizione": "V3: short di W3.2 sulle monete 101–200", "fonte": "PREREG-AVANTI-V3 9abda83; lezione 131",
           "esito": "in raccolta", "motivazione": "0/26 settimane, 0/20 eventi fuori campione", "settimane": 0, "settimane_minime": 26,
           "eventi": 0, "eventi_minimi": 20, "numeri": {"chiuse": 0}}]},
      "proposte": [], "nota": "Solo dati."}


def _con_allarmi() -> dict:
    a = json.loads(json.dumps(AP))
    a["strumenti"]["scanner"]["limiti"] = {"stato": "fuori dai limiti", "dato": "calo −30%"}
    a["allarmi"] = [{"strumento": "scanner", "nome": "Scanner sulla carta", "stato": "fuori dai limiti", "dato": "calo −30%"}]
    a["controlli"] = ["W3.2 BTC: il diario punta al segnale del 2026-11-02 (fonti incoerenti)"]
    a["strumenti"]["w32_btc"]["diario"] = {"n": 2, "chiusi": 1, "slip_ingresso_pct": 0.12, "slip_uscita_pct": -0.05,
                                           "ritardo_ingresso_h": 3.2, "ritardo_uscita_h": 1.0}
    c = a["revisione"]["candidati"][0]
    c.update(esito="proposta", motivazione="3/3 eventi chiusi con Δlog > 0 (soglia: almeno 2/3)", eventi=3, decisa_il="2026-12-06",
             numeri={"eventi_fuori_campione": 3, "chiusi": 3, "positivi": 3, "dlog_medio": 0.0412})
    a["proposte"] = [{"id": c["id"], "motivazione": c["motivazione"], "numeri": c["numeri"]}]
    return a


class Markup(unittest.TestCase):
    def test_scheda_nella_vista_scanner_dopo_i_registri(self):
        v = T[T.index('<div class="view" id="v-scanner"'):T.index('<!-- ============ GRAFICO')]
        self.assertIn('id="scApp"', v)
        self.assertLess(v.index('id="scReg"'), v.index('id="scApp"'))          # dopo «Registri sulla carta», che riassume
        self.assertLess(v.index('id="scP-guida"'), v.index('id="scApp"'))      # nella scheda Guida (Scanner a schede, 21/12/2026)
        self.assertIn(">Cosa ha imparato il radar</h2>", v)
        self.assertRegex(v, r'<div id="scAppB" data-sk="[^"]+"></div>')         # skeleton come le altre schede
        self.assertIn('"app app"', T)                                            # da 900 px a tutta larghezza in fondo
        self.assertIn("#scApp{grid-area:app}", T)
        self.assertNotIn('href="#apprendimento"', T)                             # nessuna tab nuova

    def test_codice_nella_parte_scanner_legge_R_apprendimento(self):
        sc = T[T.index("/*@parte:scanner*/"):T.index("/*@fine:scanner*/")]
        js = sc[sc.index("// ---- Cosa ha imparato il radar"):sc.index("const trxHtml")]
        self.assertIn("R.apprendimento", js)
        for w in ("Dati dell'apprendimento non disponibili", NOTA, "Nessun allarme.", "Proposta: non si applica da sola, decide l'utente.",
                  "Ipotesi in osservazione", "Allarmi di deriva e controlli", "non dichiarato", "non applicabile", "slittamento medio", "ritardo medio"):
            self.assertIn(w, js)
        self.assertIn("try { drawApp(); } catch", sc)                            # un dato strano non ferma il resto dello Scanner
        self.assertLess(sc.index("try { drawApp(); }"), sc.rindex("if (!S || !RW.length)"))   # disegnata anche senza scanner


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from radar.dashboard import render
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        for nome, ap in (("reale", AP), ("allarmi", _con_allarmi()), ("assente", None), ("vuoto", {})):
            rep = json.loads(json.dumps(REPORT))
            if ap is not None:
                rep["apprendimento"] = ap
            (d / nome).mkdir()
            render(rep, d / nome / "index.html")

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

    def apri(self, nome, w=400):
        pg = self.b.new_page(viewport={"width": w, "height": 900})
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/{nome}/index.html?demo=1#scanner/guida", wait_until="networkidle")
        pg.wait_for_function("() => { const b = document.getElementById('scAppB'); return b && !b.querySelector('.sk') && b.textContent.length > 0; }", timeout=5000)
        return pg

    def fine(self, pg):
        self.assertEqual(self.errs, [])
        sw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertEqual(sw[0], sw[1])
        pg.close()

    def test_dati_reali(self):
        for w in (360, 1280):
            pg = self.apri("reale", w)
            t = pg.inner_text("#scApp")
            for s in ("W3.2 BTC", "Diario reale (W3.2)", "Scanner sulla carta", "aperta +26,9%", "dentro", "non dichiarato",
                      "Nessun allarme.", "Eccesso short", "Emergenti V3", "0/3 eventi", "0/26 settimane", "0/20 eventi", "in raccolta",
                      "PREREG 6a775ca", "revisione del 06/12/2026", NOTA):
                self.assertIn(s, t)
            self.assertNotIn("Proposta:", t)
            self.assertEqual(pg.eval_on_selector_all("#scApp .apAl", "els => els.length"), 0)
            self.assertEqual(pg.eval_on_selector_all("#scApp table.apT tbody tr", "els => els.length"), 3)
            self.assertNotIn("Previsioni esterne", t)                    # registro dei trader eliminato il 15/12/2026
            self.fine(pg)

    def test_allarmi_e_proposta(self):
        pg = self.apri("allarmi")
        t = pg.inner_text("#scApp")
        self.assertNotIn("Nessun allarme.", t)
        self.assertEqual(pg.eval_on_selector_all("#scApp .apAl", "els => els.length"), 2)   # deriva (rossa) e controlli (arancio)
        self.assertIn("fuori dai limiti del backtest: calo −30%", t)
        self.assertIn("fonti incoerenti", t)
        self.assertIn("fuori", pg.inner_text("#scApp tbody tr:nth-child(3) td.l"))
        self.assertIn("slittamento medio ingresso +0,12%, uscita −0,05%", t)
        self.assertIn("ritardo medio ingresso 3,2 h, uscita 1,0 h", t)
        self.assertIn("proposta", t)
        self.assertIn("Motivazione: 3/3 eventi chiusi con Δlog > 0", t)
        self.assertIn("dlog medio: 0,0412", t)
        self.assertIn("Proposta: non si applica da sola, decide l'utente.", t)
        self.fine(pg)

    def test_senza_dati(self):
        for nome in ("assente", "vuoto"):
            pg = self.apri(nome)
            t = pg.inner_text("#scApp")
            self.assertIn("Dati dell'apprendimento non disponibili in questo aggiornamento.", t)
            self.assertIn(NOTA, t)
            self.assertEqual(pg.inner_text("#scAppP"), "non disponibile")
            self.assertTrue(pg.evaluate("document.getElementById('scRegB').childElementCount > 0"))   # il resto dello Scanner resta
            self.fine(pg)


if __name__ == "__main__":
    unittest.main()
