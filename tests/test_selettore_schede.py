"""Selettore a schede unico (03/12/2026, proposta A di stato/ux-varianti/tab/: segmented control con binario e voce attiva sollevata).

Un solo componente .seg per tutti i selettori "uno fra N" del sito (Simulatore, Grafico, filtri dello Scanner, popup, Wallet, Profilo):
vecchi .seg.flat, .k-seg e .scPills tolti; stato in aria-checked (radiogroup/radio) o aria-selected (tablist/tab), mai aria-pressed;
script comune con un solo tab stop, frecce/Home/Fine anche quando il gruppo viene ridisegnato, .seg.scroll che scorre dentro il binario
con sfumatura solo dove c'è altro. Prova nel browser a 400 px: tocco ≥ 44 px, nessuno scorrimento orizzontale della pagina."""
import re
import tempfile
import unittest
from pathlib import Path

from radar.dashboard import render

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
STYLE = T[T.index("<style>"):T.index("\n</style>")]
PAGES = {f.name: f.read_text() for f in sorted((ROOT / "radar" / "pages").glob("*.html"))}


class Codice(unittest.TestCase):
    def test_css_unico(self):
        seg = re.search(r"\n\.seg\{[^}]*\}", STYLE).group(0)
        for w in ("background:var(--fill)", "box-shadow:inset 0 0 0 1px var(--line)", "border-radius:14px", "padding:3px"):
            self.assertIn(w, seg)
        self.assertIn('.seg>[aria-checked="true"],.seg>[aria-selected="true"]{background:var(--card);color:var(--label);box-shadow:var(--lift)}', STYLE)
        self.assertRegex(STYLE, r"\.seg>button\{[^}]*min-height:44px;min-width:56px")
        self.assertIn(".seg>button:focus-visible{outline:2px solid var(--tint)", STYLE)
        for t in ("--lift:", "--hover:"):
            self.assertEqual(STYLE.count(t), 2, t)                                  # chiaro e scuro
        for old in (".seg.flat", ".k-seg", ".scPills", 'class="k-seg', "seg flat", 'class="scPills'):
            self.assertNotIn(old, T, old)

    def test_nessun_aria_pressed_nei_selettori(self):
        for name, src in [("template", T)] + list(PAGES.items()):
            for m in re.finditer(r'<div class="seg[^"]*"[^>]*>', src):
                self.assertNotIn('role="group"', m.group(0), (name, m.group(0)))
                tail = src[m.end():m.end() + 400]
                self.assertNotIn("aria-pressed", tail[:tail.find("</div>") if "</div>" in tail else 400], (name, m.group(0)))
        # le eccezioni restano interruttori o scelte a colori: livelli del Grafico, Long/Short e monete del Wallet
        self.assertIn('.gxSw button[aria-pressed="false"]', T)
        self.assertIn('.waSide button[data-side="long"][aria-pressed="true"]', PAGES["wallet.html"])

    def test_script_comune(self):
        js = T[T.index("// comportamento comune di ogni .seg"):]
        js = js[:js.index("})();") + 5]
        for w in ('g.setAttribute("role", "radiogroup")', 'b.setAttribute("role", "radio")', "b.tabIndex = b === a ? 0 : -1",
                  "Arrow(Right|Down)", "Arrow(Left|Up)", '"Home"', '"End"', "x.isConnected", 'classList.toggle("fl"', 'classList.toggle("fr"',
                  'attributeFilter: ["aria-checked", "aria-selected"]'):
            self.assertIn(w, js, w)


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.url = render({"date": "2026-11-26", "price": 60000.0}, Path(cls.tmp.name) / "index.html").as_uri()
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

    def test_tastiera_ruoli_scorrimento(self):
        pg = self.b.new_page(viewport={"width": 400, "height": 860})
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(self.url + "?demo=1#simulatore")
        pg.wait_for_timeout(300)
        pg.evaluate("R.weekly_eth = {}; $('simSw').hidden = false")
        pg.wait_for_timeout(50)
        self.assertEqual(pg.get_attribute("#simAsset", "role"), "radiogroup")
        self.assertEqual(pg.evaluate("[...document.querySelectorAll('#simAsset button')].map(b => [b.getAttribute('role'), b.tabIndex])"),
                         [["radio", 0], ["radio", -1]])                                     # un solo tab stop: la voce attiva
        pg.focus('#simAsset button[data-a="btc"]')
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(50)
        self.assertEqual(pg.get_attribute("#v-simulatore", "data-a"), "eth")
        self.assertEqual(pg.evaluate("document.activeElement.dataset.a"), "eth")
        self.assertEqual(pg.evaluate("[...document.querySelectorAll('#simAsset button')].map(b => b.tabIndex)"), [-1, 0])
        pg.keyboard.press("Home")
        self.assertEqual(pg.get_attribute("#v-simulatore", "data-a"), "btc")
        h = pg.evaluate("[...document.querySelectorAll('#simAsset button')].map(b => b.getBoundingClientRect().height)")
        self.assertTrue(all(x >= 44 for x in h), h)
        # gruppo a 6 voci che scorre e viene ridisegnato a ogni scelta (come i filtri dello Scanner)
        pg.evaluate("""(() => { const box = document.createElement('div'); box.id = 'prova'; box.style.minWidth = '0'; document.querySelector('#v-simulatore').prepend(box);
          const F = ['Tutte', 'Long', 'Short', 'Nuovi', 'Uscite', 'Preferite'], st = { f: 0 };
          const draw = () => { box.innerHTML = `<div class="seg scroll" id="pv">${F.map((t, i) => `<button data-i="${i}" aria-checked="${i === st.f}">${t}<small>${10 + i}</small></button>`).join('')}</div>`;
            box.querySelector('#pv').onclick = e => { const b = e.target.closest('button'); if (b) { st.f = +b.dataset.i; draw(); } }; };
          draw(); })()""")
        pg.wait_for_timeout(100)
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 400)       # nessuno scorrimento della pagina
        self.assertTrue(pg.evaluate("$('pv').scrollWidth > $('pv').clientWidth"))             # scorre dentro il binario
        self.assertEqual(pg.evaluate("[$('pv').classList.contains('fl'), $('pv').classList.contains('fr')]"), [False, True])
        pg.focus("#pv button[data-i='0']")
        pg.keyboard.press("End")
        pg.wait_for_timeout(100)
        self.assertEqual(pg.evaluate("document.activeElement.dataset.i"), "5")                 # focus ritrovato dopo il ridisegno
        self.assertEqual(pg.get_attribute("#pv button[data-i='5']", "aria-checked"), "true")
        self.assertEqual(pg.evaluate("[$('pv').classList.contains('fl'), $('pv').classList.contains('fr')]"), [True, False])
        pg.keyboard.press("ArrowRight")                                                        # dall'ultima torna alla prima
        pg.wait_for_timeout(100)
        self.assertEqual(pg.evaluate("document.activeElement.dataset.i"), "0")
        self.assertEqual(errs, [])
        pg.close()


if __name__ == "__main__":
    unittest.main()
