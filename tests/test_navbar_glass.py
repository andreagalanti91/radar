"""Barra del telefono «Liquid Glass» (02/01/2027): lente sotto la voce attiva, trascinamento, riduzione allo scorrimento, tocco sulla voce già aperta,
preferenze di accessibilità e contrasto. Niente rete."""
import re
import unittest
from pathlib import Path

from tests.test_scanner_ux import NelBrowser as _Base

T = (Path(__file__).resolve().parents[1] / "radar" / "dashboard_template.html").read_text()
LENTE = """() => { const r = e => { const b = document.querySelector(e).getBoundingClientRect(); return [b.x, b.width, b.height]; };
  return { l: r('.tabbar .lens'), a: r('.tabbar a[aria-current="page"]'), v: document.querySelector('.tabbar a[aria-current="page"]').dataset.v,
    c: document.querySelector('.tabbar').className, h: location.hash, sw: document.documentElement.scrollWidth - innerWidth }; }"""


def _lum(c):
    v = [x / 255 for x in c]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def _contrasto(a, b):
    a, b = sorted((_lum(a), _lum(b)), reverse=True)
    return (a + .05) / (b + .05)


def _sopra(c, alfa, sotto):
    return [c[i] * alfa + sotto[i] * (1 - alfa) for i in range(3)]


class Stile(unittest.TestCase):
    def test_vetro_con_ripieghi(self):
        self.assertRegex(T, r"\.tabbar\{[^}]*-webkit-backdrop-filter:blur\(20px\) saturate\(190%\);backdrop-filter:blur")
        for w in ("@supports not ((backdrop-filter", "@media (prefers-contrast:more){.tabbar", "@media (prefers-reduced-transparency:reduce){.tabbar",
                  "@media (forced-colors:active){.tabbar"):
            self.assertIn(w, T)

    def test_contrasto_sul_vetro(self):
        """Etichette ≥ 4,5:1 e voce attiva ≥ 4,5:1 sul vetro sopra lo sfondo della pagina; sopra un blocco di testo sfocato etichette
        ≥ 4,5:1 e voce attiva ≥ 3:1 (ha anche la lente a distinguerla)."""
        for gl, alfa, sfondi, label, tint, ln, la in (
                ((255, 255, 255), .72, ((255, 255, 255), (243, 244, 247), (200, 203, 210)), (20, 23, 30), (47, 76, 240), (47, 76, 240), .11),
                ((28, 31, 40), .70, ((10, 11, 14), (21, 23, 28), (70, 74, 84)), (241, 243, 247), (157, 172, 255), (140, 158, 255), .20)):
            self.assertIn(f"--gl:rgba({gl[0]},{gl[1]},{gl[2]},{f'{alfa:g}'[1:]})", T)
            for s in sfondi:
                vetro = _sopra(gl, alfa, s)
                self.assertGreaterEqual(_contrasto(_sopra(label, .84, vetro), vetro), 4.5, s)
                lente = _sopra(ln, la, vetro)
                self.assertGreaterEqual(_contrasto(tint, lente), 3.0 if s == sfondi[-1] else 4.5, s)


class NelBrowser(_Base):
    for _n in [n for n in dir(_Base) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def apri(self, h="#oggi", w=390, **k):
        pg = self.b.new_context(viewport={"width": w, "height": 800}, **k).new_page()
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1{h}", wait_until="networkidle")
        return pg

    def ferma(self, pg, v):
        """Aspetta che la lente sia ferma sulla voce v e lo verifica."""
        pg.wait_for_function("""v => { const l = document.querySelector('.tabbar .lens').getBoundingClientRect(), a = document.querySelector('.tabbar a[aria-current="page"]'),
          b = a.getBoundingClientRect(); return a.dataset.v === v && Math.abs(l.x - b.x) < 1 && Math.abs(l.width - b.width) < 1; }""", arg=v, timeout=5000)
        return pg.evaluate(LENTE)

    def centro(self, pg, v):
        b = pg.locator(f".tabbar a[data-v={v}]").bounding_box()
        return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2

    def test_la_lente_segue_la_voce_a_ogni_larghezza(self):
        for w in (320, 390, 820):
            pg = self.apri(w=w)
            self.ferma(pg, "oggi")
            pg.click(".tabbar a[data-v=scanner]")
            r = self.ferma(pg, "scanner")
            self.assertLessEqual(r["sw"], 0)
            pg.evaluate("location.hash = '#notizie'")                        # sezione di «Altro»
            self.ferma(pg, "altro")
            self.assertEqual(self.errs, [])
            pg.close()

    def test_trascinamento_apre_la_voce_al_rilascio(self):
        pg = self.apri()
        x, y = self.centro(pg, "oggi")
        x2, _ = self.centro(pg, "grafico")
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.mouse.move(x + 30, y, steps=3)
        pg.mouse.move(x2, y, steps=6)
        r = pg.evaluate(LENTE)
        self.assertIn("grab", r["c"])
        self.assertEqual(r["h"], "#oggi")                                    # si apre solo al rilascio
        self.assertEqual(pg.get_attribute(".tabbar a.near", "data-v"), "grafico")
        pg.mouse.up()
        self.ferma(pg, "grafico")
        self.assertEqual(pg.evaluate("location.hash"), "#grafico")
        self.assertNotIn("grab", pg.evaluate(LENTE)["c"])
        pg.close()

    def test_trascinamento_tornato_indietro_non_cambia_pagina(self):
        pg = self.apri("#posizioni")
        x, y = self.centro(pg, "posizioni")
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.mouse.move(x + 90, y, steps=5)
        pg.mouse.move(x, y, steps=5)
        pg.mouse.up()
        self.ferma(pg, "posizioni")
        self.assertEqual(pg.evaluate("location.hash"), "#posizioni")
        pg.close()

    def test_si_riduce_scorrendo_e_torna_risalendo(self):
        pg = self.apri()
        pg.evaluate("window.scrollTo(0, 300)")
        pg.wait_for_function("document.querySelector('.tabbar').classList.contains('mini')")
        pg.wait_for_timeout(500)
        r = self.ferma(pg, "oggi")
        self.assertGreaterEqual(r["a"][2], 44)                                # bersaglio comodo anche ridotta
        self.assertEqual([t.strip() for t in pg.locator(".tabbar a").all_text_contents()], ["Oggi", "Posizioni", "Scanner", "Grafico", "Altro"])   # nomi ancora letti
        pg.evaluate("window.scrollTo(0, 230)")
        pg.wait_for_function("!document.querySelector('.tabbar').classList.contains('mini')")
        pg.close()

    def test_tocco_sulla_voce_aperta_torna_in_cima(self):
        pg = self.apri()
        pg.evaluate("window.scrollTo(0, 300)")
        pg.wait_for_function("document.querySelector('.tabbar').classList.contains('mini')")
        pg.wait_for_timeout(500)
        pg.click(".tabbar a[data-v=oggi]")
        pg.wait_for_function("window.scrollY === 0")
        self.assertEqual(pg.evaluate("location.hash"), "#oggi")
        pg.close()

    def test_riduci_movimento(self):
        pg = self.apri(reduced_motion="reduce")
        pg.click(".tabbar a[data-v=grafico]")
        r = pg.evaluate(LENTE)
        self.assertEqual(r["v"], "grafico")
        self.assertAlmostEqual(r["l"][0], r["a"][0], delta=1)                 # subito al suo posto
        pg.evaluate("location.hash = '#oggi'; window.scrollTo(0, 300)")
        pg.wait_for_timeout(200)
        self.assertNotIn("mini", pg.evaluate(LENTE)["c"])
        pg.close()

    def test_sul_desktop_non_c_e(self):
        pg = self.apri(w=1280)
        self.assertFalse(pg.is_visible(".tabbar"))
        self.assertEqual(self.errs, [])
        pg.close()


if __name__ == "__main__":
    unittest.main()
