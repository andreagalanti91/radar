"""Grafico · altre famiglie di livelli (report["livelli_famiglie"], studio research/dwell_time, lezione 140).
Nessuna famiglia ha passato i criteri: il selettore le presenta come MAPPA INFORMATIVA (nota fissa sopra il selettore), ognuna con la
sua frase di affidabilità; tutte spente per default, scelta ricordata in localStorage (try/catch). L1 (struttura) coincide con
resistenze e supporti di report["livelli"], già disegnati: nessun pulsante, solo la sua affidabilità. Famiglia con nota o senza
livelli: pulsante disabilitato con la nota; livelli_famiglie assente o di un altro asset: messaggio, nessun pulsante.
Mai le percentuali delle rotture che proseguono (movimento già avvenuto, non previsione): solo la frase o tenute/caso/test."""
import copy
import functools
import http.server
import json
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar/dashboard_template.html").read_text()
NODE = shutil.which("node")
ESEMPIO = ROOT / "tests/dati_livelli_famiglie/esempio_report.json"
NOTA = "Livelli informativi: nessuna famiglia ha mostrato un vantaggio sui livelli casuali dal 2018 (studio dwell time)"


def _fr(t, c, n):
    return {"frase": f"Tiene nel {round(t)}% dei {n} test (incluse false rotture) contro il {round(c)}% di livelli casuali: nessun vantaggio dimostrato.",
            "tenute_pct": t, "caso_pct": c, "test": n}


def _lv(p, et, px=48000.0):
    return {"prezzo": p, "etichetta": et, "lato": "sopra" if p > px else "sotto", "dist_pct": round((p / px - 1) * 100, 2)}


# fixture sintetica con tutte le famiglie utilizzabili (BTC ~48.000): serve a provare il caso più affollato del grafico
FULL = {"asset": "BTC", "prezzo": 48000.0, "calcolato_al": "2026-12-07 08:00 UTC", "fonte_affidabilita": "research/dwell_time (lezione 140)",
        "famiglie": [
            {"id": "L1", "nome": "Struttura", "descrizione": "Supporti e resistenze di struttura (la mappa del tool).", "affidabilita": _fr(39.7, 43.2, 302),
             "livelli": [_lv(49000.0, "Swing"), _lv(45821.0, "Swing")], "nota": None},
            {"id": "L2", "nome": "Massimi e minimi 20/55 g", "descrizione": "Massimo e minimo degli ultimi 20 e 55 giorni.", "affidabilita": _fr(42.7, 40.1, 429),
             "livelli": [_lv(58950.0, "Max 55 g"), _lv(51200.0, "Max 20 g"), _lv(41980.0, "Min 20 g"), _lv(40832.87, "Min 55 g")], "nota": None},
            {"id": "L3", "nome": "EMA 21 settimane", "descrizione": "La stessa media di W3.2.", "affidabilita": _fr(46.3, 34.9, 67),
             "livelli": [_lv(62000.0, "EMA21w")], "nota": None},
            {"id": "L4", "nome": "Numeri tondi", "descrizione": "Multipli di 5.000 $ vicini al prezzo.", "affidabilita": _fr(45.5, 43.3, 339),
             "livelli": [_lv(55000.0, "55.000"), _lv(50000.0, "50.000"), _lv(45000.0, "45.000")], "nota": None},
            {"id": "L5", "nome": "Profilo di volume 30 g", "descrizione": "POC e area del 70% del volume.", "affidabilita": _fr(42.0, 40.4, 422),
             "livelli": [_lv(50662.44, "VAH"), _lv(47310.0, "POC"), _lv(44120.0, "VAL")], "nota": None},
            {"id": "L6", "nome": "Tempo al prezzo 30 g", "descrizione": "Fino a 3 prezzi dove il mercato è rimasto più ore.", "affidabilita": _fr(40.4, 41.2, 334),
             "livelli": [_lv(49800.0, "TPO 1"), _lv(46900.0, "TPO 2"), _lv(43500.0, "TPO 3")], "nota": None}]}


def esempio() -> dict:
    """Il file del backend (radar/livelli_famiglie.py) se c'è, altrimenti la fixture sintetica."""
    return json.loads(ESEMPIO.read_text()) if ESEMPIO.exists() else copy.deepcopy(FULL)


def block(start: str, end: str) -> str:
    i = T.index(start)
    return T[i:T.index(end, i)]


GF = (ROOT / "radar/pages/grafico_famiglie.js").read_text()
J = block("// ---- Grafico (solo BTC)", "// Contesto (report.context")


def run_node(js: str):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "x.js"
        p.write_text(js)
        out = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class Markup(unittest.TestCase):
    def test_file_a_parte_e_agganci(self):
        # il selettore non pesa su index.html: radar/pages/grafico_famiglie.js, scaricato da renderChart (R._gxf)
        self.assertIn('if (R._gxf) { const s = document.createElement("script"); s.src = R._gxf;', J)
        self.assertIn("window.gxRe = () => { if (cs) { drawLevels(); legend(); } };", J)
        for h in ("if (window.GXF) GXF.draw(cs, lines);", "if (window.GXF) GXF.leg(it);", "window.GXF && GXF.hov(e);"):
            self.assertIn(h, J)
        self.assertNotIn("grafico_famiglie", "".join(f.read_text() for f in (ROOT / "radar/pages").glob("*.html")))

    def test_selettore_nella_legenda(self):
        self.assertIn('box.id = "gxFam"', GF)
        self.assertIn("leg.parentNode.insertBefore(box, leg.nextSibling)", GF)            # sotto la legenda da 701 px
        self.assertIn('sheetNodes("Legenda del grafico", [$("gxLeg"), box])', GF)       # nel pannello "Legenda" sul telefono
        self.assertIn(f'const NOTA = "{NOTA}"', GF)
        self.assertIn('role="group" aria-label="Famiglie di livelli informativi"', GF)

    def test_default_spento_e_memoria(self):
        self.assertIn('aria-pressed="${f.usabile && st[f.id] === true}"', GF)
        self.assertIn('let st = {}; try { const j = JSON.parse(localStorage.getItem(KEY)', GF)
        self.assertIn("try { localStorage.setItem(KEY", GF)
        self.assertIn('KEY = "radarGraficoFam"', GF)

    def test_w32_e_livelli_esistenti_invariati(self):
        self.assertIn("const DEF = { res: 1, sup: 1, lls: 1, llo: 1, lss: 1, lso: 1, med: 1, fib: 0, sto: 0, trl: 1, zon: 1 };", J)
        self.assertIn('"fibonacci", "fam"]', J)                       # le famiglie hanno l'ultima priorità per le etichette

    def test_niente_rotture_che_proseguono(self):
        self.assertNotRegex(GF, r"(?i)prosegu(?!ono \(movimento)|ATR")
        for f in FULL["famiglie"]:
            self.assertNotRegex(f["affidabilita"]["frase"], r"(?i)prosegu|ATR")

    def test_dati_e_codice_fuori_dalla_pagina(self):
        from radar.dashboard import split
        r, files = split({"livelli_famiglie": FULL, "livelli": {"prezzo": 1.0, "livelli": [], "serie": {"c": []}}})
        self.assertNotIn("livelli_famiglie", r)
        self.assertEqual(json.loads(files["grafico.json"])["livelli_famiglie"], FULL)
        self.assertEqual(files["grafico_famiglie.js"], GF)
        self.assertRegex(r["_gxf"], r"^grafico_famiglie\.js\?v=[0-9a-f]{10}$")


@unittest.skipUnless(NODE, "node non disponibile")
class Parser(unittest.TestCase):
    def parse(self, F):
        js = f"const {{ parse }} = require({json.dumps(str(ROOT / 'radar/pages/grafico_famiglie.js'))});\nconsole.log(JSON.stringify(parse({json.dumps(F)})));"
        return run_node(js)

    def test_schema_pieno(self):
        o = self.parse(FULL)
        self.assertEqual([f["id"] for f in o["fam"]], ["L1", "L2", "L3", "L4", "L5", "L6"])
        u = {f["id"]: f for f in o["fam"]}
        self.assertFalse(u["L1"]["usabile"])                       # L1 = struttura già disegnata: nessun doppione
        for k in ("L2", "L3", "L4", "L5", "L6"):
            self.assertTrue(u[k]["usabile"], k)
            self.assertEqual(u[k]["col"], "--f" + k[1])
        self.assertEqual([x["prezzo"] for x in u["L5"]["livelli"]], [50662.44, 47310.0, 44120.0])
        self.assertIn("43% di livelli casuali", u["L1"]["frase"])
        self.assertEqual(o["calcolato"], "2026-12-07 08:00 UTC")

    def test_esempio_del_backend(self):
        F = esempio()
        o = self.parse(F)
        self.assertEqual(len(o["fam"]), len(F["famiglie"]))
        for f, g in zip(sorted(F["famiglie"], key=lambda x: x["id"]), o["fam"]):
            if f.get("nota"):
                self.assertFalse(g["usabile"])
                self.assertEqual(g["nota"], f["nota"])
            self.assertEqual(g["frase"], f["affidabilita"]["frase"])

    def test_assenza_e_formati_sbagliati(self):
        for F in (None, {}, {"famiglie": "x"}, dict(FULL, asset="ETH"), []):
            self.assertIsNone(self.parse(F), F)

    def test_nota_e_famiglia_vuota(self):
        F = copy.deepcopy(FULL)
        F["famiglie"][1]["nota"] = "Dati orari non disponibili."
        F["famiglie"][2]["livelli"] = []
        F["famiglie"][3]["affidabilita"] = {"frase": None, "tenute_pct": 45.5, "caso_pct": 43.3, "test": 339}
        F["famiglie"].append({"id": "L9", "nome": "x"})
        F["famiglie"].append({"id": "L4", "nome": "doppione", "livelli": [_lv(1.0, "x")]})
        u = {f["id"]: f for f in self.parse(F)["fam"]}
        self.assertEqual(sorted(u), ["L1", "L2", "L3", "L4", "L5", "L6"])
        self.assertFalse(u["L2"]["usabile"])
        self.assertEqual(u["L2"]["nota"], "Dati orari non disponibili.")
        self.assertFalse(u["L3"]["usabile"])
        self.assertIn("Nessun livello", u["L3"]["nota"])
        self.assertEqual(u["L4"]["frase"], "Tiene nel 46% dei 339 test (incluse false rotture) contro il 43% di livelli casuali: nessun vantaggio dimostrato.")
        self.assertEqual(u["L4"]["nome"], "Numeri tondi")


class NelBrowser(unittest.TestCase):
    """Pagina vera (render) senza rete esterna: il file del selettore arriva dallo stesso sito, anche senza la libreria del grafico; nessun errore JS."""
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
        base = {"date": "2026-12-06", "price": liv["prezzo"], "livelli": liv}
        for nome, F in (("pieno", FULL), ("esempio", esempio()), ("assente", None)):
            rep = copy.deepcopy(base)
            if F is not None:
                rep["livelli_famiglie"] = F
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

    def apri(self, nome, w=1280, salvato=None):
        pg = self.b.new_page(viewport={"width": w, "height": 900})
        self.err = []
        pg.on("pageerror", lambda e: self.err.append(str(e)))
        port = self.srv.server_address[1]
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(f"http://127.0.0.1:{port}/") else r.abort())
        if salvato is not None:
            pg.add_init_script(f"localStorage.setItem('radarGraficoFam', {json.dumps(json.dumps(salvato))});")
        pg.goto(f"http://127.0.0.1:{port}/{nome}/index.html?demo=1#grafico")
        pg.wait_for_selector("#gxFam", state="attached", timeout=15000)
        return pg

    def test_default_spento_e_clic(self):
        pg = self.apri("pieno")
        b = pg.locator("#gxFam .gxFamL button")
        self.assertEqual(b.count(), 5)                                     # L2–L6; L1 solo come testo
        self.assertEqual(pg.eval_on_selector_all("#gxFam .gxFamL button", "a => a.map(x => x.getAttribute('aria-pressed'))"), ["false"] * 5)
        self.assertIn(NOTA, pg.inner_text("#gxFam"))
        self.assertIn("Resistenze e i Supporti già sul grafico", pg.inner_text("#gxFam"))
        pg.click('#gxFam button[data-f="L4"]')
        self.assertEqual(pg.get_attribute('#gxFam button[data-f="L4"]', "aria-pressed"), "true")
        self.assertEqual(json.loads(pg.evaluate("localStorage.getItem('radarGraficoFam')")), {"L4": True})
        self.assertEqual(self.err, [])
        pg.close()

    def test_scelta_ricordata(self):
        pg = self.apri("pieno", salvato={"L2": True, "L6": True})
        self.assertEqual(pg.eval_on_selector_all("#gxFam .gxFamL button[aria-pressed=true]", "a => a.map(x => x.dataset.f)"), ["L2", "L6"])
        pg.close()

    def test_nota_disabilita(self):
        F = esempio()
        pg = self.apri("esempio", salvato={f["id"]: True for f in F["famiglie"]})
        for f in F["famiglie"]:
            if f["id"] == "L1" or not f.get("nota"):
                continue
            sel = f'#gxFam button[data-f="{f["id"]}"]'
            self.assertTrue(pg.is_disabled(sel), f["id"])
            self.assertEqual(pg.get_attribute(sel, "aria-pressed"), "false")
            self.assertIn(f["nota"], pg.inner_text(sel))
        self.assertEqual(self.err, [])
        pg.close()

    def test_assente(self):
        pg = self.apri("assente")
        self.assertEqual(pg.locator("#gxFam button").count(), 0)
        self.assertIn("non disponibile in questo aggiornamento", pg.inner_text("#gxFam"))
        self.assertEqual(self.err, [])
        pg.close()

    def test_telefono_nel_pannello_senza_scorrimento(self):
        pg = self.apri("pieno", w=400)
        self.assertFalse(pg.is_visible("#gxFam"))                         # sul telefono la legenda sta nel pannello
        pg.click("#gxLegBtn")
        pg.wait_for_selector("dialog[open] #gxFam", timeout=5000)
        self.assertTrue(pg.is_visible("dialog[open] #gxFam .gxFamL button"))
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 400)
        self.assertLessEqual(pg.evaluate("(() => { const d = document.querySelector('dialog[open]'); return d.scrollWidth - d.clientWidth })()"), 0)
        self.assertEqual(self.err, [])
        pg.close()


if __name__ == "__main__":
    unittest.main()
