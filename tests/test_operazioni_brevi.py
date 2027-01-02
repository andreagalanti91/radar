"""Vista Breve tolta (14/12/2026, richiesta dell'utente): nessuna voce di menu «Breve», nessuna vista #v-breve né parti breve /
grafico_breve; #breve porta a Posizioni, dove ora stanno il registro e diario delle operazioni brevi (parola «breve» del bot,
journal.breve_registro, P/L dal vivo) e il calcolatore di rischio in richiudibili. Più l'interruttore Dwell Levels nel Grafico (pagina
vera con Playwright: acceso, spento, ricordato)."""
from __future__ import annotations

import copy
import functools
import http.server
import re
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
PARTE = re.search(r"/\*@parte:brevi\*/(.*?)/\*@fine:brevi\*/", T, re.S).group(1)


class Struttura(unittest.TestCase):
    def test_breve_non_ce_piu(self):
        self.assertNotIn('id="v-breve"', T)
        self.assertNotIn("/*@parte:breve*/", T)
        self.assertNotIn("/*@parte:grafico_breve*/", T)
        self.assertNotIn("BREVE_ON", T)
        self.assertNotIn('"Breve"', T)
        self.assertNotIn('id="i-brv"', T)
        self.assertNotIn("grafico_breve", T)
        self.assertNotIn("lezione 144", T)
        self.assertNotIn("R.breve", T)
        self.assertNotRegex(T, r'href="#breve"')
        alias = re.search(r"const ALIAS = \{([^}]*)\}", T).group(1)
        self.assertIn('breve: "posizioni"', alias)                       # indirizzo vecchio → Posizioni

    def test_registro_e_calcolatore_in_posizioni(self):
        v = T[T.index('<div class="view" id="v-posizioni" hidden>'):T.index('<div class="view" id="v-opzioni"')]
        for d in ("brReg", "brCalc"):
            self.assertRegex(v, rf'<details class="k-det brDet" id="{d}">')
        self.assertNotRegex(v, r"<details[^>]* open")                     # richiudibili chiusi (il registro si apre da solo con un'aperta)
        self.assertLess(v.index('id="brReg"'), v.index('id="brCalc"'))
        self.assertIn('<span class="k-pill brRegP" id="brRegP" hidden></span>', v)
        self.assertIn('id="lzBrevi"', v)
        self.assertIn('if (ok === "posizioni") { if (window.brShow) window.brShow(); else lazyView("brevi", "lzBrevi"', T)
        self.assertIn("else if (window.brHide) window.brHide();", T)

    def test_parte_brevi(self):
        self.assertIn("// @regjs", PARTE)
        self.assertIn('t.strategy === "breve"', PARTE)
        self.assertIn("R.journal ? breveRegistro(R.journal, 1e6)", PARTE)   # senza report["breve"]: il diario del report
        self.assertIn("aggiungi <b>breve</b> ai comandi del bot", PARTE)
        self.assertNotIn("const cmd = `/entrato", PARTE)
        for w in ("entra ora", "Entra ora", "compra ora", "vendi ora"):
            self.assertNotIn(w, PARTE)
        self.assertIn("non un suggerimento d'ingresso", PARTE)
        self.assertIn("st.calcOpen = D.open; save();", PARTE)
        self.assertIn("try { localStorage.setItem(KEY", PARTE)

    def test_file_a_parte(self):
        from radar.dashboard import parti_a_parte
        _, files = parti_a_parte(T)
        self.assertIn("brevi", files)
        self.assertNotIn("breve", files)
        self.assertNotIn("grafico_breve", files)


# livelli Dwell nel report del test (le etichette sul grafico: tests/test_grafico_famiglie.py, EtichetteDwell)
DW_F = (1.02, 1.005, 0.99, 0.986, 0.982, 0.97)


class NelBrowser(unittest.TestCase):
    """Pagina vera senza rete esterna: menu senza Breve, #breve → Posizioni con il registro, interruttore Dwell formula che funziona."""
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from radar.dashboard import render
        from tests.test_grafico import Fixture
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        liv = Fixture.get()
        px = liv["prezzo"]
        rep = {"date": "2026-12-06", "price": px, "livelli": liv, "journal": {"trades": [], "avg": {}},
               "dwell_levels": {"asset": "BTC", "calcolato_al": "2026-12-06 08:00 UTC", "fonte": "Binance spot", "nota_dati": None,
                                "livelli": [{"prezzo": round(px * f), "fonte": "TPO e VP", "ore": 12, "lato": "sopra" if f > 1 else "sotto"}
                                            for f in DW_F]},
               "mappa_dwell": {"livelli": [{"p": round(px * f), "f": 1 + i % 3, "giorni": 4, "a": 1.7e12} for i, f in enumerate(DW_F)]}}
        render(copy.deepcopy(rep), d / "index.html")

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
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/index.html?demo=1"

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.p.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def page(self, w=400):
        ctx = self.b.new_context(viewport={"width": w, "height": 900})
        ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())   # niente rete esterna
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        return ctx, pg, errs

    def test_menu_e_registro(self):
        ctx, pg, errs = self.page()
        try:
            pg.goto(self.url + "#breve")
            pg.wait_for_selector("#brRegB .k-note", state="attached", timeout=15000)
            self.assertEqual(pg.evaluate("location.hash"), "#posizioni")
            menu = pg.evaluate("[...document.querySelectorAll('.side nav a, .tabbar a')].filter(a => !a.hidden).map(a => a.textContent.trim())")
            self.assertNotIn("Breve", menu)
            self.assertIn("Posizioni", menu)
            self.assertIn("Nessuna operazione breve registrata.", pg.text_content("#brRegB"))
            self.assertEqual(pg.text_content("#brRegS"), "nessuna operazione breve")
            self.assertTrue(pg.is_visible("#brCalc"))
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 400)
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    def test_interruttore_dwell(self):
        """01/01/2027: nel Grafico solo «Dwell formula», acceso all'avvio (anche per chi aveva usato i Dwell Levels)."""
        ctx, pg, errs = self.page(1280)
        try:
            pg.goto(self.url + "#grafico")
            pg.wait_for_selector("#gxMdSw", timeout=20000)
            self.assertEqual(pg.evaluate("document.getElementById('gxMdSw').parentElement.id"), "gxSw")   # insieme agli altri filtri
            self.assertEqual(pg.locator("#gxDwSw").count(), 0); self.assertNotIn("Dwell Levels", pg.inner_text("#gxCard"))
            ACC = "[...document.querySelectorAll('#gxSw button[data-k][aria-pressed=\"true\"]')].map(b => b.dataset.k)"
            self.assertEqual(pg.get_attribute("#gxMdSw", "aria-pressed"), "true"); self.assertTrue(pg.is_visible("#gxMdN"))
            # 30/12/2026 («troppe linee orizzontali»): con Dwell acceso resta solo il trailing di W3.2; un tasto riaccende la sua linea
            self.assertLessEqual(set(pg.evaluate(ACC)), {"trl"})
            pg.click('#gxSw button[data-k="sup"]'); self.assertIn("sup", pg.evaluate(ACC))
            pg.reload()
            pg.wait_for_selector("#gxMdSw", timeout=20000)
            self.assertLessEqual(set(pg.evaluate(ACC)), {"trl", "sup"}); self.assertIn("sup", pg.evaluate(ACC))
            pg.click("#gxMdSw")
            self.assertGreater(len(pg.evaluate(ACC)), 3)                        # spento: gli altri filtri tornano com'erano
            self.assertEqual(pg.get_attribute("#gxMdSw", "aria-pressed"), "false"); self.assertTrue(pg.is_hidden("#gxMdN"))
            pg.reload(); pg.wait_for_selector("#gxMdSw", timeout=20000)
            self.assertEqual(pg.get_attribute("#gxMdSw", "aria-pressed"), "false")   # ricordato
            self.assertEqual(errs, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
