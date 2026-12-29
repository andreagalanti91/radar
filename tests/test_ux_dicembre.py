"""Riordino del 22/12/2026 (richiesta dell'utente: menu nuovo, Oggi a cruscotto, funding comprensibile, Scanner con entrata/SL/TP e lista
dei movimenti, Notizie in schede): dati dei grafici, comportamento nel browser dei vecchi e nuovi indirizzi. Niente rete."""
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from radar import funding_ctx as F
from radar import mercato as M
from tests.test_scanner_ux import NelBrowser as _Base

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()


class Dati(unittest.TestCase):
    def test_storia_del_funding(self):
        idx = pd.date_range("2026-08-01", "2026-12-22")
        fu = pd.Series(0.0001, index=idx)
        fl = pd.Series(0.5, index=idx[:-10])                     # flusso mancante negli ultimi giorni: None, non zero
        s = F.storia(fu, fl, pd.Timestamp("2026-12-22"))
        self.assertEqual((len(s["d"]), len(s["fund7"]), len(s["flusso"])), (F.STORIA_GIORNI,) * 3)
        self.assertEqual(s["d"][-1], "2026-12-21")                # solo giorni chiusi, oggi escluso
        self.assertAlmostEqual(s["fund7"][-1], 0.0001)            # media 7 giorni, la stessa della regola
        self.assertEqual((s["flusso"][0], s["flusso"][-1]), (0.5, None))
        json.dumps(s, allow_nan=False)

    def test_serie_del_vix(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self.assertIsNone(M.vix_serie(d))                      # file mancante: nessun grafico, nessun errore
            righe = [f"2026-12-{g:02d},vix,{10 + g}" for g in (3, 1, 2)] + ["2026-12-03,dxy,99"]
            (d / "macro.csv").write_text("date,key,close\n" + "\n".join(righe) + "\n")
            self.assertEqual(M.vix_serie(d), {"d": ["2026-12-01", "2026-12-02", "2026-12-03"], "v": [11.0, 12.0, 13.0]})
            self.assertEqual(M.vix_serie(d, 2)["v"], [12.0, 13.0])


class Testi(unittest.TestCase):
    def test_funding_in_parole_semplici(self):
        for w in ("Sui futures sono in troppi dalla nostra parte?", "Chi paga chi? (funding)", "Chi spinge il prezzo? (flussi)", "I long pagano gli short",
                  "Gli short pagano i long", "Con 10.000 $ in", "Si esce solo se domenica sono accese tutte e due"):
            self.assertIn(w, T)

    def test_seconda_serie_dei_grafici(self):
        self.assertIn(':root{--serB:#c96a00}[data-theme="dark"]{--serB:#d9822b}', T)


class NelBrowser(_Base):
    """Riusa il sito di prova di test_scanner_ux."""
    for _n in [n for n in dir(_Base) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def apri(self, h, w=360, tema=None):
        pg = self.b.new_context(viewport={"width": w, "height": 800}).new_page()
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1{h}", wait_until="networkidle")
        if tema:
            pg.evaluate("t => { document.documentElement.dataset.theme = t; }", tema)
        return pg

    def test_scanner_entrata_stop_e_obiettivo(self):
        pg = self.pagina(400)
        n = pg.locator("#scEntB .mvR").count()
        self.assertGreater(n, 0)
        for i in range(n):
            t = pg.locator("#scEntB .mvR").nth(i).inner_text()
            for w in ("Entrata", "SL (stop)", "TP", "nessuno"):
                self.assertIn(w, t)
        pg.click("#scEnt details summary")                              # spiegazione e lista dei movimenti: chiuse, un tocco (29/12/2026)
        self.assertIn("W3.2 non ha un prezzo d'obiettivo", pg.inner_text("#scEnt"))
        pg.click("#scMov summary")
        self.assertTrue(pg.is_visible("#scMovB"))
        self.assertEqual(self.errs, [])
        pg.close()

    def test_menu_altro(self):
        pg = self.apri("#altro", 400)
        self.assertEqual(pg.evaluate("[...document.querySelectorAll('#v-altro a')].map(a => a.getAttribute('href'))"), ["#notizie", "#opzioni", "#wallet", "#seguiti", "#simulatore", "#palestra", "#confronto", "#popeye"])
        self.assertTrue(pg.evaluate("[...document.querySelectorAll('.tabbar a')].every(a => { const r = a.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.height >= 44; })"))
        pg.evaluate("location.hash = '#simulatore'")
        pg.wait_for_function("!document.getElementById('v-simulatore').hidden")
        self.assertEqual(pg.evaluate("document.querySelector('.tabbar a[aria-current=page]').dataset.v"), "altro")
        self.assertEqual(self.errs, [])
        pg.close()

    def test_notizie_in_schede(self):
        pg = self.apri("#notizie")
        attiva = lambda: pg.evaluate("document.querySelector('#nwTabs [aria-selected=true]').dataset.tab")  # noqa: E731
        vis = lambda: pg.evaluate("[...document.querySelectorAll('.nwPanel')].filter(p => !p.hidden).map(p => p.id)")  # noqa: E731
        self.assertEqual((attiva(), vis()), ("eventi", ["nwP-eventi"]))
        for k in ("dati", "azioni", "crypto", "posizioni"):
            pg.click(f"#nwTb-{k}")
            self.assertEqual((attiva(), vis(), pg.evaluate("location.hash")), (k, [f"nwP-{k}"], f"#notizie/{k}"))
            sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            self.assertLessEqual(sw, cw, k)
        pg.focus("#nwTb-posizioni")
        pg.keyboard.press("ArrowRight")                          # frecce: dall'ultima torna alla prima
        self.assertEqual(attiva(), "eventi")
        pg.evaluate("location.hash = '#notizie/azioni'")         # link diretto
        pg.wait_for_function("!document.getElementById('nwP-azioni').hidden")
        self.assertEqual(self.errs, [])
        pg.close()

    def test_nessun_errore_e_niente_scorrimento(self):
        for w, tema in ((360, "dark"), (1280, "light")):
            for h in ("#oggi", "#posizioni", "#opzioni", "#scanner/mercato", "#notizie/dati", "#altro"):
                pg = self.apri(h, w, tema)
                sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                self.assertLessEqual(sw, cw, (w, h))
                self.assertEqual(self.errs, [], (w, h))
                self.assertNotIn("undefined", pg.inner_text("main") if pg.query_selector("main") else pg.inner_text("body"))
                pg.close()


if __name__ == "__main__":
    unittest.main()
