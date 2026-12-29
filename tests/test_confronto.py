"""Confronto strategie (voce del menu «Altro», 23/12/2026): dati, pubblicazione, comportamento nel browser. Niente rete."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from radar import dashboard as D
from tests.test_scanner_ux import NelBrowser as _Base

ROOT = Path(__file__).resolve().parents[1]
DATI = ROOT / "radar" / "confronto"
J = json.loads((DATI / "confronto.json").read_text())
T = (ROOT / "radar" / "dashboard_template.html").read_text()
S = {s["id"]: s for s in J["S"]}


class Dati(unittest.TestCase):
    def test_strategie_e_operazioni(self):
        self.assertEqual(len(S), 101)
        for s in J["S"]:
            self.assertEqual(len(s["c"]), len(J["G"]), s["id"])
            f = DATI / "ops" / f"{s['id']}.json"
            self.assertEqual(f.exists(), "o" in s, s["id"])
            if "o" in s:
                o = json.loads(f.read_text())
                self.assertEqual((len(o["r"]), s["P"]["tutto"][6]), (s["o"], s["o"]), s["id"])

    def test_somma_delle_operazioni_uguale_al_profitto(self):
        for s in J["S"]:
            if "o" not in s:
                continue
            g = sum(r[7] for r in json.loads((DATI / "ops" / f"{s['id']}.json").read_text())["r"]) + s.get("x", 0)   # x: costi fuori dalle operazioni (due motori)
            u = s["P"]["tutto"][2] - 1e4
            self.assertLess(abs(g - u), max(12, abs(u) * 0.002), s["id"])

    def test_w32_e_stessa_finestra(self):
        w = S["w32"]["P"]["tutto"]
        self.assertEqual((w[2], w[6]), (72236, 29))
        self.assertAlmostEqual(w[10], w[3], places=2)       # contro sé stessa: identica
        self.assertAlmostEqual(S["due_7"]["P"]["tutto"][10], 36.3, places=1)   # finisce il 30/11: W3.2 contata fino a quel giorno
        self.assertIsNone(S["pal_tradfi_A0"]["P"]["tutto"][10])                # dal 2013: W3.2 non copre il periodo

    def test_strategia_in_uso(self):
        """23/12/2026: l'utente opera con W3.2 + opzioni BTC; ogni strategia ha 60.000 $ suoi e si legge in percentuale."""
        self.assertEqual({s["id"] for s in J["S"] if s["g"] == "In uso"}, {"w32", "w32_opzioni"})
        js = (ROOT / "radar" / "pages" / "confronto.js").read_text()
        self.assertIn("CAP = 6e4", js); self.assertNotIn("$10.000", js); self.assertNotIn("$10.000", json.dumps(J))

    def test_periodi_solo_se_coperti(self):
        self.assertIsNotNone(S["R3"]["P"]["2022"])
        for s in J["S"]:
            for k, m in s["P"].items():
                if m and k != "tutto":
                    self.assertEqual(m[0], f"{k}-01-01", s["id"])


class Pubblicazione(unittest.TestCase):
    def test_file_a_parte_e_assenza(self):
        with tempfile.TemporaryDirectory() as t:
            js, d = D.pubblica_confronto(Path(t))
            self.assertRegex(js, r"^confronto\.js\?v=\w{10}$")
            self.assertEqual(len(d["v"]), 10)
            self.assertTrue((Path(t) / "confronto" / "confronto.json").exists())
            with mock.patch.object(D, "CONFRONTO_DATI", Path(t) / "assente"):
                self.assertIsNone(D.pubblica_confronto(Path(t)))   # dati assenti: voce assente, il sito si pubblica lo stesso

    def test_note_di_sviluppo_fuori_dalla_pagina(self):
        h = D.NOTE_HTML.sub("", T)
        self.assertGreater(len(T.encode()) - len(h.encode()), 3000)
        self.assertIn("<!--__PAGES__-->", h)
        for x in ("<details", "<section", "<div", "<script", "<symbol"):
            self.assertEqual(h.count(x), T.count(x) - sum(m.count(x) for m in D.NOTE_HTML.findall(T)), x)

    def test_menu_altro_chiuso_con_la_voce(self):
        n = T[T.index('<details id="navA">'):T.index("</details>", T.index('<details id="navA">'))]   # senza «open»: chiuso
        self.assertRegex(n, r'<summary>.*Altro.*</summary>')
        self.assertIn('<a href="#confronto" data-v="confronto">', n)
        self.assertIn('<div class="view" id="v-confronto" hidden>', T)
        self.assertNotIn("function punti", T)                      # il codice della pagina resta nel file a parte



class NelBrowser(_Base):
    """Riusa il sito di prova di test_scanner_ux."""
    for _n in [n for n in dir(_Base) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def apri(self, h="#confronto", w=400, apre=True):
        pg = self.b.new_context(viewport={"width": w, "height": 860}).new_page()
        self.errs, self.rete = [], []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.on("request", lambda r: self.rete.append(r.url))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1{h}", wait_until="load")
        if apre:
            pg.wait_for_selector("#cfTb [data-id]")
        return pg

    def nomi(self, pg):
        return pg.evaluate("[...document.querySelectorAll('#cfTb [data-id]')].map(b => b.dataset.id)")

    def test_menu_altro_richiudibile(self):
        pg = self.apri("#oggi", 1280, apre=False)
        voce = '#navA a[href="#confronto"]'
        self.assertFalse(pg.is_visible(voce))                     # chiuso all'arrivo
        pg.click("#navA > summary")
        self.assertEqual(pg.locator("#navA a:visible").count(), 8)   # otto voci dal nuovo menu (29/12/2026)
        self.assertEqual(pg.evaluate("location.hash"), "#oggi")   # aprire il menu non cambia pagina
        self.assertFalse([u for u in self.rete if "confronto" in u])
        pg.click(voce)
        pg.wait_for_selector("#cfTb [data-id]")
        self.assertEqual(pg.get_attribute(voce, "aria-current"), "page")
        pg.click("#navA > summary")
        self.assertFalse(pg.is_visible(voce))
        self.assertEqual(self.errs, [])
        pg.close()

    def test_telefono_dalla_pagina_altro(self):
        pg = self.apri("#altro", 400, apre=False)
        pg.click('#v-altro a[href="#confronto"]')
        pg.wait_for_selector("#cfTb [data-id]")
        self.assertEqual(pg.get_attribute('.tabbar a[data-v="altro"]', "aria-current"), "page")
        self.assertEqual(self.errs, [])
        pg.close()

    def test_ordinamento_da_ogni_colonna(self):
        pg = self.apri(w=1280)
        for k, i in (("calo", 4), ("anno", 3), ("fin", 2)):
            if k != "fin":
                pg.click(f'[data-ord="{k}"]')
            else:
                pg.click('[data-ord="fin"]')
            v = [S[x]["P"]["tutto"][i] for x in self.nomi(pg)]
            self.assertEqual(v, sorted(v, reverse=True), k)
            pg.click(f'[data-ord="{k}"]')
            v = [S[x]["P"]["tutto"][i] for x in self.nomi(pg)]
            self.assertEqual(v, sorted(v), k)
            self.assertEqual(pg.get_attribute(f'#cfTb th:has([data-ord="{k}"])', "aria-sort"), "ascending")
        pg.click('[data-ord="n"]')                                # senza operazioni: sempre in fondo, mai come zero
        pg.click('[data-ord="n"]')
        pg.click("#cfPiu")
        v = [S[x]["P"]["tutto"][6] for x in self.nomi(pg)]
        self.assertEqual(v[-16:], [None] * 16)
        self.assertEqual(self.errs, [])
        pg.close()

    def test_filtri_e_periodo(self):
        pg = self.apri()
        pg.click("#cfFb")                                         # telefono: filtri chiusi finché non servono
        for f in ("utile", "calo", "poche"):
            pg.click(f'[data-fi="{f}"]')
        att = {k for k, s in S.items() if (m := s["P"]["tutto"])[2] > 1e4 and m[4] >= -10.05 and m[7] is not None and m[7] <= 50}
        self.assertEqual(set(self.nomi(pg)), att)
        pg.click("#cfZero")
        pg.fill("#cfQ", "nessunacosì")
        self.assertIn("Nessuna strategia con questi filtri", pg.inner_text("#cfTb"))
        pg.click("#cfZero")
        pg.select_option("#cfPer", "2024")
        self.assertEqual(pg.inner_text("#cfN"), f"{sum(1 for s in S.values() if s['P']['2024'])} strategie")
        self.assertEqual(self.errs, [])
        pg.close()

    def test_confronto_fino_a_quattro(self):
        pg = self.apri(w=1280)
        self.assertFalse(pg.is_visible("#cfFb"))                  # sul desktop i filtri sono già aperti
        self.assertGreater(pg.locator("#cfQ").bounding_box()["width"], 200)
        pg.click('[data-sel="due_7"]')
        self.assertEqual(pg.inner_text('[data-tab="cfr"] small'), "4")
        pg.click('[data-sel="due_lun"]')                          # la quinta non entra
        self.assertTrue(pg.is_visible("#cfAv"))
        self.assertFalse(pg.is_checked('[data-sel="due_lun"]'))
        pg.click("#cfV")
        pg.wait_for_selector("#cfLn .cfL.no")                     # qui niente rete: senza libreria dei grafici restano i numeri
        self.assertEqual(pg.locator(".cfCm thead th").count(), 5)
        self.assertIn("+1.486%", pg.inner_text(".cfCm"))                 # percentuali, capitale 60.000 $ per strategia
        self.assertIn("+$891.864", pg.inner_text(".cfCm"))
        for _ in range(4):
            pg.locator("[data-via]").first.click()
        self.assertIn("Scegli le strategie da confrontare", pg.inner_text("#cfCf"))
        self.assertEqual(self.errs, [])
        pg.close()

    def test_scheda_con_operazioni_ordinabili(self):
        pg = self.apri()
        pg.click('[data-id="w32_opzioni"]')
        pg.wait_for_selector("#cfOp table")
        self.assertIn("Operazioni (43)", pg.inner_text("#sheetB"))
        pg.click('#cfOp [data-k="8"]')
        self.assertIn("+$151.6", pg.locator("#cfOp tbody tr").first.inner_text())
        with pg.expect_download() as dl:
            pg.click("#cfOc")
        self.assertEqual(len(Path(dl.value.path()).read_text(encoding="utf-8-sig").splitlines()), 44)
        self.assertEqual(self.errs, [])
        pg.close()

    def test_tabella_della_scheda_scorre_di_lato(self):
        """23/12/2026: la tabella allargava la scheda e veniva tagliata dalla finestra: niente da scorrere."""
        for w in (360, 400, 820):
            pg = self.apri(w=w)
            pg.click('[data-id="conto_unico"]')
            pg.wait_for_selector("#cfOp table")
            r = pg.evaluate("""() => { const c = document.querySelector('#cfOp .cfW'), d = document.querySelector('#sheet'), t = c.querySelector('tbody td');
              const x = t.getBoundingClientRect().left; c.scrollLeft = 300;
              return { corsa: c.scrollWidth - c.clientWidth, a: c.scrollLeft, sforo: d.scrollWidth - d.clientWidth, ferma: Math.abs(t.getBoundingClientRect().left - x) } }""")
            self.assertGreater(r["corsa"], 300, w)
            self.assertEqual((r["a"], r["sforo"]), (300, 0), w)
            self.assertLessEqual(r["ferma"], 1, w)
            if w < 700:                                           # la colonna fissa non copre lo schermo
                self.assertLess(pg.locator("#cfOp tbody td").first.bounding_box()["width"], w * .36, w)

    def test_dati_non_arrivati(self):
        pg = self.b.new_context(viewport={"width": 400, "height": 860}).new_page()
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url and "confronto.json" not in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1#confronto", wait_until="load")
        pg.wait_for_selector("#cfB button")
        self.assertIn("Riprova", pg.inner_text("#cfB"))
        pg.close()

    def test_nessuno_sforo(self):
        for w in (360, 400, 1280):
            pg = self.apri(w=w)
            for k in ("cla", "cfr", "map"):
                pg.click(f'[data-tab="{k}"]')
                self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w, (w, k))
            self.assertEqual(self.errs, [])
            pg.close()


if __name__ == "__main__":
    unittest.main()
