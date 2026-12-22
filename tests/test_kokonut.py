"""Sistema di componenti k- (03/12/2026, linguaggio visivo ispirato a KokonutUI, ricreato in HTML/CSS/SVG puro; documentazione in
stato/ux-varianti/kokonut/COMPONENTI.md) e Oggi come dashboard: componenti presenti nel CSS e nel JS, scheda unica "Pre-analisi ·
prossima decisione" (uscite + pre-analisi), popup "Dettagli" accessibile (aria-modal, focus, Tab che resta dentro, Esc, tocco fuori,
focus restituito), riga di 6 luci del mercato con un popup per luce. Prova nel browser sulla pagina vera, a 360/400/1280 px."""
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
STYLE = T[T.index("<style>"):T.index("\n</style>")]
CSS_K = STYLE[STYLE.index("=====\n   SISTEMA DI COMPONENTI k-"):]
DOC = ROOT / "stato" / "ux-varianti" / "kokonut" / "COMPONENTI.md"


def oggi() -> str:
    i = T.index('<div class="view" id="v-oggi">')
    return T[i:T.index('<div class="view"', i + 10)]


class Componenti(unittest.TestCase):
    def test_classi_nel_css(self):
        for c in (".k-card{", ".k-stat{", ".k-stats{", ".k-pill{", ".k-light{", ".k-lights{", ".k-spark{", ".k-bar{", ".k-ring{",
                  ".k-pbar{", ".k-list{", ".k-row{", ".k-more{", ".k-det{", ".k-sec{", ".k-x{", ".k-legend{"):
            self.assertIn(c, CSS_K, c)
        # selettore a schede unico (03/12/2026): .seg al posto di .k-seg, che non esiste più
        self.assertNotIn(".k-seg", STYLE)
        self.assertIn('class="seg" role="radiogroup"', T[T.index("const kSeg = window.kSeg"):][:300])
        # semaforo: colore + simbolo, verde/rosso mai usati per i semafori
        self.assertNotRegex(re.search(r"\.k-light\.fav\{[^}]*\}[^\n]*", CSS_K).group(0), r"--green|--red")
        # tocchi ≥ 44 px e testi ≥ 13 px nel blocco
        for sel in (".k-more{", ".k-x{"):
            blk = CSS_K[CSS_K.index(sel):CSS_K.index("}", CSS_K.index(sel))]
            self.assertRegex(blk, r"min-height:44px|height:44px", sel)
        for px in re.findall(r"font:[^;]*?([\d.]+)rem", CSS_K) + re.findall(r"font-size:([\d.]+)rem", CSS_K):
            self.assertGreaterEqual(float(px) * 16, 13, px)

    def test_funzioni_js(self):
        for f in ("const kLight = window.kLight", "const kPill = window.kPill", "const kStat = window.kStat", "const kSpark = window.kSpark",
                  "const kBar = window.kBar", "const kRing = window.kRing", "const kPbar = window.kPbar", "const kSeg = window.kSeg",
                  "const kSegBind = window.kSegBind", "const kRow = window.kRow", "window.kSheet = (title, html, onClose) => openSheet(title, html, onClose);"):
            self.assertIn(f, T, f)

    def test_documentazione(self):
        d = DOC.read_text()
        for c in ("k-card", "k-stat", "k-pill", "k-light", "k-spark", "k-bar", "k-ring", ".seg", "k-list", "kSheet"):
            self.assertIn(c, d, c)
        self.assertIn("Dettagli", d)


class Oggi(unittest.TestCase):
    def test_riepilogo_e_schede(self):
        o = oggi()
        self.assertIn('<div class="k-stats" id="kSum" aria-label="Riepilogo"></div>', o)
        js = T[T.index("(function renderSum() {"):T.index("// Oggi: riassunto coerente")]
        for x in ('kStat("Prezzo BTC"', 'kStat("Risultato"', 'kStat("Prossima decisione"', 'kStat("Mercato · contesto"'):
            self.assertIn(x, js)

    def test_scheda_unita_uscite_e_pre_analisi(self):
        o = oggi()
        self.assertIn('<h2 class="k-h qH" id="qPreH">Pre-analisi · prossima decisione</h2>', T)   # in Posizioni dal 22/12/2026
        self.assertNotIn('id="qPreH"', o)
        self.assertNotIn("Quando escono?", o)
        self.assertNotIn("Cosa dice la pre-analisi?", o)
        card = T[T.index("const qPreHtml = px => {"):T.index("function qPreSheet() {")]
        for x in ('kPill(`<svg aria-hidden="true"><use href="#i-cal"/></svg>${sun ? "domenica " + sun', "qPreAns(px, null, band)",
                  "qExitBar(tag, X", "qPreLights(px)", "kLight(st, t)"):
            self.assertIn(x, card)
        self.assertIn("return L.slice(0, 3);", T)                        # 2–3 voci a semaforo

    def test_mercato_luci_con_popup(self):
        js = T[T.index("(function renderMercato()"):T.index("// Oggi · riga-riepilogo")]
        self.assertIn('<div class="mpT" id="kMpL">', js)
        self.assertIn('$("kMpL").addEventListener("click"', js)
        for k in ("onchain", "dollaro", "opex", "vix", "fed", "flusso"):
            self.assertRegex(js, rf"\n    {k}: \(\) => \{{", k)          # un grafico (o indicatore sulle soglie) per ogni luce
        self.assertGreaterEqual(js.count("kLine({"), 4)                 # ciclo, dollaro, VIX e futures: grafico con le soglie (22/12/2026)
        self.assertIn("nessuna serie storica nel report", js)           # senza serie: valore di oggi rispetto alle soglie


class NelBrowser(unittest.TestCase):
    """Pagina vera (radar.dashboard.render) con un report sintetico: posizioni BTC/ETH short, Mercato power, livelli; ?demo=1."""

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import test_mercato as TM
        import test_oggi_schede as TO
        from radar import mercato as M
        from radar.dashboard import render
        import test_pagina_leggera as TL
        W0 = {k: v for k, v in TL.report()["weekly"].items() if k not in ("status", "side", "entry_px")}   # storico e grafico sintetici
        for t in W0["history"]["trades"]:
            t.update(market="perp", expo=1.0, entry_px=50000.0, exit_px=87000.0)
        rep = TM.report()
        rep["mercato"] = M.build(rep, now=datetime(2026, 11, 26, 12, tzinfo=timezone.utc))
        rep.update(date="2026-11-25", price=60458.0, weekly=dict(W0, **TO.pos(TO.BTC), market="perp", expo=0.972, flow=-1.01), weekly_eth=dict(W0, **TO.pos(TO.ETH, entry="2026-11-09"), market="perp", expo=0.813),
                   livelli={"data": "2026-11-25", "prezzo": 60458.0, "orizzonte": 30, "i80": [52874.0, 75533.0], "i50": [56000.0, 66000.0],
                            "livelli": [{"tipo": "supporto", "prezzo": 57800.0, "cosa": "minimo", "prob": 66},
                                        {"tipo": "resistenza", "prezzo": 63000.0, "cosa": "massimo", "prob": 55}]})
        cls.tmp = tempfile.TemporaryDirectory()
        out = render(rep, Path(cls.tmp.name) / "index.html")
        cls.url = out.as_uri() + "?demo=1#oggi"
        try:
            cls.pw = sync_playwright().start()
            cls.b = cls.pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            cls.tmp.cleanup()
            raise unittest.SkipTest(f"chromium non disponibile: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.pw.stop()
        cls.tmp.cleanup()

    def page(self, w):
        pg = self.b.new_page(viewport={"width": w, "height": 860})
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(self.url)
        pg.wait_for_timeout(300)
        return pg, errs

    def test_dashboard_e_popup(self):
        for w in (360, 400, 1280):
            pg, errs = self.page(w)
            self.assertEqual(pg.evaluate("document.querySelectorAll('#kSum .k-stat').length"), 4)
            self.assertEqual(pg.evaluate("document.querySelectorAll('#kMpL button').length"), 6)
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            small = pg.evaluate("""[...document.querySelectorAll('#v-oggi button, #v-oggi a')].filter(e => e.offsetParent)
                .map(e => e.getBoundingClientRect()).filter(r => r.height < 43.5 || r.width < 43.5).length""")
            self.assertEqual(small, 0)                                                                  # tocchi ≥ 44 px
            # popup della pre-analisi: aria-modal, focus sulla X, switcher BTC | ETH, Tab resta dentro, Esc chiude, focus restituito
            pg.evaluate("location.hash = '#posizioni'")                                                 # la pre-analisi sta in Posizioni
            pg.wait_for_function("!document.getElementById('v-posizioni').hidden")
            self.assertEqual(pg.evaluate("document.querySelectorAll('#pvQ .kX').length"), 2)            # barre BTC ed ETH
            self.assertEqual(pg.evaluate("document.querySelectorAll('#pvQ .kPL .k-row').length"), 2)    # voci a semaforo (senza storico)
            pg.click("#kPreM")
            pg.wait_for_timeout(150)
            self.assertTrue(pg.evaluate("$('sheet').open"))
            self.assertEqual(pg.evaluate("$('sheet').getAttribute('aria-modal')"), "true")
            self.assertEqual(pg.evaluate("document.activeElement.id"), "sheetX")
            self.assertEqual(pg.evaluate("$('sheetX').getAttribute('aria-label')"), "Chiudi")
            self.assertIn("Stop mobile", pg.inner_text("#sheetB"))
            self.assertEqual(pg.evaluate("[...document.querySelectorAll('#sheetB .kExP')].filter(p => !p.hidden).map(p => p.dataset.a)"), ["BTC"])
            pg.click("#sheetB .seg button[data-k=ETH]")
            self.assertEqual(pg.evaluate("[...document.querySelectorAll('#sheetB .kExP')].filter(p => !p.hidden).map(p => p.dataset.a)"), ["ETH"])
            self.assertEqual(pg.evaluate("document.querySelector('#sheetB .seg button[data-k=ETH]').getAttribute('aria-checked')"), "true")
            pg.focus("#sheetX")
            pg.keyboard.press("Shift+Tab")                                                              # dal primo all'ultimo
            self.assertTrue(pg.evaluate("$('sheet').contains(document.activeElement)"))
            for _ in range(30):
                pg.keyboard.press("Tab")
                self.assertTrue(pg.evaluate("$('sheet').contains(document.activeElement)"))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(100)
            self.assertFalse(pg.evaluate("$('sheet').open"))
            self.assertEqual(pg.evaluate("document.activeElement.id"), "kPreM")
            # una luce del mercato: popup con stato, frase e regola; tocco fuori chiude
            pg.evaluate("location.hash = '#oggi'")
            pg.wait_for_function("!document.getElementById('v-oggi').hidden")
            pg.click("#kMpL button[data-k=onchain]")
            pg.wait_for_timeout(150)
            self.assertTrue(pg.evaluate("$('sheet').open"))
            self.assertEqual(pg.inner_text("#sheetT"), "Ciclo on-chain")
            self.assertTrue(pg.evaluate("!!document.querySelector('#sheetB .kLH .k-light')"))
            self.assertIn("Regola", pg.inner_text("#sheetB"))
            self.assertLessEqual(pg.evaluate("$('sheet').scrollWidth"), pg.evaluate("$('sheet').clientWidth"))
            pg.mouse.click(3, 3)
            pg.wait_for_timeout(100)
            self.assertFalse(pg.evaluate("$('sheet').open"))
            pg.click("#kMpL button[data-k=flusso]")
            pg.wait_for_timeout(100)
            self.assertTrue(pg.evaluate("!!document.querySelector('#sheetB .kCh .k-bar')"))
            pg.click("#sheetX")
            self.assertFalse(pg.evaluate("$('sheet').open"))
            self.assertEqual(errs, [])
            pg.close()


if __name__ == "__main__":
    unittest.main()
