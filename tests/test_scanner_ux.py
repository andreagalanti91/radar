"""Scanner a schede (21/12/2026, richiesta dell'utente: «la sezione scanner va ri-organizzata con pattern UX/UI»). Prima la pagina era
una colonna di ~12 card allo stesso livello; ora: testata unica (titolo, settimana, «?», avviso in una riga), barra di schede fissa
(role=tablist, frecce da tastiera, scheda ricordata in localStorage, link diretto #scanner/<scheda>) e quattro schede:
Settimana (riepilogo, entrate e uscite, cosa è cambiato, esposizione) · Monete (lista unica con ricerca, filtri e ordine) ·
Risultati (registro dal vivo, storico a posteriori, registri sulla carta) · Guida (come funziona, legenda, apprendimento, fonti)."""
import functools
import http.server
import re
import tempfile
import threading
import unittest
from pathlib import Path

from tests.test_scanner_posizioni import REPORT

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
V = T[T.index('<div class="view" id="v-scanner"'):T.index("<!-- ============ GRAFICO")]
SCHEDE = {"movimenti": ("scEnt", "scUsc", "scMov"), "monete": ("scPos",), "mercato": ("scQua", "scSum", "scFlu", "scEsp"),   # 29/12/2026: etichette «Mercati» e «Quadro»
          "risultati": ("scSeg", "scRic", "scReg", "scVot"), "guida": ("scHow", "scLegC", "scApp", "scFon")}


def pannello(k: str) -> str:
    a = V.index(f'id="scP-{k}"')
    nxt = [V.index(f'id="scP-{x}"') for x in SCHEDE if V.index(f'id="scP-{x}"') > a]
    return V[a:min(nxt) if nxt else len(V)]


class Markup(unittest.TestCase):
    def test_tablist_con_cinque_schede(self):
        self.assertEqual(V.count('role="tablist"'), 1)
        tabs = re.findall(r'<button type="button" role="tab" id="scTb-(\w+)" data-tab="(\w+)" aria-controls="scP-(\w+)" aria-selected="(true|false)"', V)
        self.assertEqual([t[0] for t in tabs], list(SCHEDE))
        self.assertTrue(all(a == b == c for a, b, c, _ in tabs))
        self.assertEqual([t[3] for t in tabs], ["true"] + ["false"] * 4)                    # Movimenti predefinita
        for k in SCHEDE:
            self.assertRegex(V, rf'role="tabpanel" id="scP-{k}" aria-labelledby="scTb-{k}" tabindex="0"')
        self.assertIn('class="seg scTabs"', V)                                             # frecce, Home e Fine dal componente .seg
        self.assertIn(".scTabsW{position:sticky", T)                                        # barra fissa in alto

    def test_ogni_sezione_in_una_scheda(self):
        for k, ids in SCHEDE.items():
            P = pannello(k)
            for i in ids:
                self.assertIn(f'id="{i}"', P, (k, i))
        for vecchio in ('id="scEvid"', 'id="scAll"', '<template id="scLeg">'):
            self.assertNotIn(vecchio, T)                                                    # fuse nella lista unica / nella Guida
        testata = V[:V.index('id="scP-movimenti"')]
        for x in ('id="scTit"', 'id="scSub"', 'id="scInfoB"', 'id="scWarn"', "Solo informativa"):
            self.assertIn(x, testata)                                                       # sempre in vista, fuori dalle schede
        self.assertIn('aria-label="Come leggere lo Scanner"', testata)

    def test_router_passa_la_scheda(self):
        self.assertIn('v0 = h0.split("/")[0], sub = h0.slice(v0.length + 1)', T)
        self.assertIn('if (ok === "scanner" && window.scTab) window.scTab(sub);', T)
        sc = T[T.index("/*@parte:scanner*/"):T.index("/*@fine:scanner*/")]
        self.assertIn('try { s = localStorage.getItem(SC_TAB_KEY); } catch (_) {}', sc)
        self.assertIn('try { localStorage.setItem(SC_TAB_KEY, k); } catch (_) {}', sc)
        self.assertIn('history.replaceState(null, "", u)', sc)              # niente hashchange: niente salto in cima


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from radar.dashboard import render
        cls.tmp = tempfile.TemporaryDirectory()
        render(REPORT, Path(cls.tmp.name) / "index.html")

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

    def pagina(self, w=360, h="#scanner", ctx=None):
        ctx = ctx or self.b.new_context(viewport={"width": w, "height": 800})
        pg = ctx.new_page()
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1{h}", wait_until="networkidle")
        pg.wait_for_function("document.getElementById('lzScan').hidden && document.getElementById('scSumB').childElementCount > 0", timeout=8000)
        return pg

    def attiva(self, pg):
        return pg.evaluate("""[...document.querySelectorAll('#scTabs [role=tab]')].filter(b => b.getAttribute('aria-selected') === 'true').map(b => b.dataset.tab)""")

    def visibili(self, pg):
        return pg.evaluate("""[...document.querySelectorAll('#v-scanner [role=tabpanel]')].filter(p => !p.hidden).map(p => p.id)""")

    def test_schede_tastiera_memoria_e_link(self):
        ctx = self.b.new_context(viewport={"width": 360, "height": 800})
        pg = self.pagina(ctx=ctx)
        self.assertEqual(self.attiva(pg), ["movimenti"])
        self.assertEqual(self.visibili(pg), ["scP-movimenti"])
        self.assertEqual(pg.evaluate("location.hash"), "#scanner/movimenti")
        pg.focus("#scTb-movimenti")
        pg.keyboard.press("ArrowRight")                                                  # frecce: scheda dopo, fuoco compreso
        self.assertEqual(self.attiva(pg), ["monete"])
        self.assertEqual(pg.evaluate("document.activeElement.id"), "scTb-monete")
        self.assertEqual(pg.evaluate("[...document.querySelectorAll('#scTabs [role=tab]')].map(b => b.tabIndex)"), [-1, 0, -1, -1, -1])
        pg.keyboard.press("End")
        self.assertEqual(self.attiva(pg), ["guida"])
        self.assertEqual(self.visibili(pg), ["scP-guida"])
        self.assertEqual(pg.evaluate("location.hash"), "#scanner/guida")
        pg.keyboard.press("ArrowRight")                                                  # dall'ultima torna alla prima
        self.assertEqual(self.attiva(pg), ["movimenti"])
        pg.click("#scTb-risultati")
        self.assertEqual(pg.evaluate("localStorage.getItem('radar.scanner.scheda')"), "risultati")
        pg.close()
        pg = self.pagina(ctx=ctx)                                                        # stessa scheda alla visita dopo
        self.assertEqual(self.attiva(pg), ["risultati"])
        pg.evaluate("location.hash = '#scanner/monete'")                                 # link diretto a pagina aperta
        pg.wait_for_function("document.getElementById('scP-monete').hidden === false")
        pg.evaluate("location.hash = '#oggi'")
        pg.evaluate("location.hash = '#scanner'")                                        # voce del menu: torna alla scheda in uso
        pg.wait_for_function("!document.getElementById('v-scanner').hidden")
        self.assertEqual(self.attiva(pg), ["monete"])
        pg.close()
        ctx2 = self.b.new_context(viewport={"width": 360, "height": 800})
        pg = self.pagina(ctx=ctx2, h="#scanner/settimana")                               # vecchio indirizzo: porta a Movimenti
        self.assertEqual(self.attiva(pg), ["movimenti"])
        self.assertEqual(pg.evaluate("location.hash"), "#scanner/movimenti")
        ctx2.close()
        pg = self.pagina(ctx=ctx, h="#scanner/guida")                                    # link diretto a pagina nuova
        self.assertEqual(self.attiva(pg), ["guida"])
        pg.evaluate("location.hash = '#scanner/sconosciuta'")                            # scheda inesistente: resta quella in uso
        pg.wait_for_timeout(100)
        self.assertEqual(self.attiva(pg), ["guida"])
        self.assertFalse(pg.locator("#v-scanner").is_hidden())
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_barra_fissa_e_avviso_sempre_in_vista(self):
        pg = self.pagina(400)
        pg.evaluate("window.scrollTo(0, 1500)")
        top = pg.evaluate("document.querySelector('.scTabsW').getBoundingClientRect().top")
        self.assertLessEqual(abs(top), 1)                                                # barra di schede incollata in alto
        pg.click("#scTb-monete")                                                         # cambio scheda: si riparte dall'inizio della scheda
        self.assertLess(pg.evaluate("document.getElementById('scP-monete').getBoundingClientRect().top"), 200)
        self.assertGreater(pg.evaluate("document.getElementById('scP-monete').getBoundingClientRect().top"), 0)
        for k in SCHEDE:
            pg.click(f"#scTb-{k}")
            self.assertTrue(pg.is_visible("#scWarn"))
            self.assertTrue(pg.is_visible("#scInfoB"))
        self.assertEqual(self.errs, [])

    def test_nessuno_scorrimento_e_tocchi_da_44(self):
        for w in (360, 1280):
            pg = self.pagina(w)
            for k in SCHEDE:
                pg.click(f"#scTb-{k}")
                sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                self.assertLessEqual(sw, cw, (w, k))
            hs = pg.evaluate("[...document.querySelectorAll('#scTabs [role=tab], #scInfoB')].map(b => b.getBoundingClientRect().height)")
            self.assertTrue(all(h >= 44 for h in hs), hs)
            pg.close()
        self.assertEqual(self.errs, [])

    def test_lista_monete_filtri_e_popup(self):
        pg = self.pagina(400, "#scanner/monete")
        righe = lambda: pg.eval_on_selector_all("#scPosB .scRowB", "els => els.map(e => e.dataset.t)")
        conta = pg.evaluate("[...document.querySelectorAll('#pzF button')].map(b => [b.dataset.v, b.querySelector('small').textContent])")
        self.assertEqual(conta, [["tutte", "6"], ["long", "2"], ["short", "3"], ["flat", "1"], ["btc", "3"], ["pref", "0"]])
        self.assertEqual(pg.get_attribute("#scQ", "type"), "search")
        self.assertEqual(pg.inner_text("#pzN"), "6 monete")
        pg.click("#pzF button[data-v=short]")
        self.assertEqual(righe(), ["BTC", "CCC", "NEW"])
        self.assertEqual(pg.inner_text("#pzN"), "3 monete")
        pg.click("#pzF button[data-v=tutte]")
        pg.click('#scPosB .scRowB[data-t="FLT"]')                                       # anche una moneta flat ha il suo dettaglio
        pg.wait_for_selector('#sheet[open] .scCoin[data-t="FLT"]')
        self.assertEqual(self.errs, [])

    def test_guida_e_popup_della_legenda(self):
        pg = self.pagina(360, "#scanner/guida")
        self.assertIn("Domenica, 01:00 in Italia", pg.inner_text("#scHow"))
        self.assertIn("Settimane in posizione", pg.inner_text("#scLegC"))
        self.assertIn("Universo: prime 200 di CoinGecko", pg.inner_text("#scFonB"))
        pg.click("#scInfoB")                                                             # «?»: la stessa legenda in un popup
        pg.wait_for_selector("#sheet[open] .scLeg")
        self.assertEqual(pg.inner_text("#sheetT"), "Come leggere lo Scanner")
        self.assertEqual(pg.evaluate("document.querySelectorAll('#scLeg').length"), 1)    # nessun id doppio
        self.assertEqual(self.errs, [])


if __name__ == "__main__":
    unittest.main()
