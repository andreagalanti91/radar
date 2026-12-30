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


def klines_finte(k4, n):
    """Candele intraday finte (16/12/2026, 15m e 1h): ogni candela [t ms, o, h, l, c, v] divisa in n consecutive, prezzo lineare da o a c,
    massimo nella seconda parte e minimo nell'ultima."""
    out = []
    dt = (k4[1][0] - k4[0][0]) // n
    for t, o, h, l, c, v, *_ in k4:
        o, h, l, c, v = map(float, (o, h, l, c, v))
        for i in range(n):
            a, b = o + (c - o) * i / n, o + (c - o) * (i + 1) / n
            hi, lo = (h if i == 1 else max(a, b)), (l if i == n - 1 else min(a, b))
            out.append([t + i * dt, f"{a:.2f}", f"{max(hi, a, b):.2f}", f"{min(lo, a, b):.2f}", f"{b:.2f}", f"{v / n:.5f}"])
    return out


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


class EtichetteReali(unittest.TestCase):
    """Report pubblicato il 07/12/2026 (tests/dati_livelli_famiglie/report_grafico_20261207.json) con tutte le famiglie accese: in zona
    68–71k le etichette si toccavano di 4–8 px («200g 70.763» contro «VAH 70.412» a 400 px, «200s 68.475» contro «VAH 70.412» a 1280)
    perché la larghezza era stimata dai caratteri. Ora è misurata nel browser: nessuna coppia di etichette si sovrappone."""
    REALE = ROOT / "tests/dati_livelli_famiglie/report_grafico_20261207.json"
    SOVRAPPOSTE = """() => { const S = [...document.querySelectorAll('#gxLabs span')].map(e => ({ t: e.textContent, r: e.getBoundingClientRect() })), o = [];
      for (let i = 0; i < S.length; i++) for (let j = i + 1; j < S.length; j++) { const a = S[i].r, c = S[j].r;
        const dx = Math.min(a.right, c.right) - Math.max(a.left, c.left), dy = Math.min(a.bottom, c.bottom) - Math.max(a.top, c.top);
        if (dx > 0.5 && dy > 0.5) o.push(S[i].t + ' × ' + S[j].t + ': ' + dx.toFixed(1) + ' px'); }
      return { n: S.length, fam: S.filter(s => /^(L\\d|VAH|VAL|POC|TPO|Max|Min|EMA)/.test(s.t)).length, o }; }"""

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from radar.dashboard import render
        cls.tmp = tempfile.TemporaryDirectory()
        rep = json.loads(cls.REALE.read_text())
        rep.pop("_nota", None)
        render(rep, Path(cls.tmp.name) / "index.html")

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

    K4 = ROOT / "tests/dati_livelli_famiglie/klines_4h_20261207.json"   # candele 4h Binance del 07/12/2026 (open time, o, h, l, c, v)

    def misura(self, w, tf="1d"):
        pg = self.b.new_page(viewport={"width": w, "height": 900})
        err = []
        pg.on("pageerror", lambda e: err.append(str(e)))
        port = self.srv.server_address[1]
        k4 = self.K4.read_text()
        k1 = klines_finte(json.loads(k4), 4)[-500:]
        kl = {"4h": k4, "1h": json.dumps(k1), "15m": json.dumps(klines_finte(k1, 4)[-480:])}

        def rotta(r):
            u = r.request.url
            iv = next((v for v in kl if f"interval={v}&" in u), None)
            if "/api/v3/klines" in u and iv:   # intraday: candele 4h salvate (15m e 1h ricavate da queste) al posto di Binance
                return r.fulfill(status=200, content_type="application/json", body=kl[iv], headers={"Access-Control-Allow-Origin": "*"})
            return r.continue_() if u.startswith(f"http://127.0.0.1:{port}/") or "lightweight-charts" in u else r.abort()
        pg.route("**/*", rotta)
        pg.add_init_script("localStorage.setItem('radarGraficoFam', JSON.stringify({L2: true, L3: true, L4: true, L5: true, L6: true}));")
        pg.goto(f"http://127.0.0.1:{port}/index.html?demo=1#grafico")
        try:
            pg.wait_for_selector("#gxLabs span", timeout=30000)
        except Exception:  # noqa: BLE001
            pg.close()
            self.skipTest("libreria del grafico non raggiungibile (CDN)")
        if tf != "1d":
            pg.click(f'#gxTf button[data-v="{tf}"]')
            if tf in ("15m", "1h", "4h"):
                pg.wait_for_function("document.getElementById('gxSub').textContent.includes('Binance')", timeout=15000)
        pg.wait_for_timeout(800)
        r = pg.evaluate(self.SOVRAPPOSTE)
        pg.close()
        self.assertEqual(err, [])
        return r

    def test_nessuna_etichetta_sovrapposta(self):
        for w in (360, 400, 1280):
            with self.subTest(larghezza=w):
                r = self.misura(w)
                self.assertGreaterEqual(r["n"], 15)          # caso affollato: livelli, medie e famiglie insieme
                self.assertGreaterEqual(r["fam"], 4)
                self.assertEqual(r["o"], [])

    def test_riquadro_fuori_scala_non_tocca_le_etichette(self):
        """07/12/2026, vista 4h a 400 px: il riquadro «▲ 200s 68.475 · altri 3» (alto 16 px: riga 14 + bordo) toccava di 1 px
        «R 64.854» e «TPO 2 64.849» spinte al limite alto, calcolato per un riquadro di 14 px. Ora il limite usa l'altezza misurata."""
        for tf in ("15m", "1h", "4h", "1d", "1w", "1m"):
            for w in (360, 400, 1280):
                with self.subTest(intervallo=tf, larghezza=w):
                    r = self.misura(w, tf)
                    self.assertEqual(r["o"], [])

    def test_larghezza_misurata_non_stimata(self):
        J2 = block("  const place = (tags, lo, hi, maxX = Infinity) =>", "  const relabel = () =>")
        self.assertIn("w = t.w || tw(t.s)", J2)
        self.assertIn("place(twM(tags), tLo, tHi, ", T)
        self.assertIn("getBoundingClientRect().width", block("  const twM = tags =>", "  let rq = 0; const reL"))


class EtichetteDwell(EtichetteReali):
    """14/12/2026: con i Dwell Levels accesi l'etichetta di 44.808 (fra «S 45.821» e «S 42.000») non trovava posto e il livello restava
    senza prezzo (4 etichette su 5). Stesso report reale del 07/12 con i 5 livelli del 14/12 alle stesse distanze dal prezzo: ogni livello
    ha la sua etichetta «DW …» e nessuna etichetta si sovrappone."""
    DIST = (6.73, -0.08, -1.77, -5.81, -7.58)          # % dal prezzo, livelli calcolati il 14/12/2026
    G = 20794                                           # 07/12/2026 in giorni UTC dall'epoca (data del report)

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from radar.dashboard import render
        cls.tmp = tempfile.TemporaryDirectory()
        rep = json.loads(cls.REALE.read_text())
        rep.pop("_nota", None)
        px = float(rep["livelli"]["prezzo"])
        rep["dwell_levels"] = {"asset": "BTC", "calcolato_al": "2026-12-07 08:00 UTC", "fonte": "Binance perp", "nota_dati": None,
                               "livelli": [{"prezzo": round(px * (1 + d / 100), 1), "lato": "sopra" if d > 0 else "sotto"} for d in cls.DIST],
                               # livelli passati (15/12/2026): due segmenti nel tratto visibile, uno del 2010 fuori dal grafico
                               "storico": [[round(px * 0.95, 1), cls.G - 40, cls.G - 20], [round(px * 1.05, 1), cls.G - 10, cls.G - 2], [9000.0, 14610, 14620]],
                               # zone storiche (16/12/2026): tre nell'intervallo visibile (una per classe), due fuori (1.000 e 5 volte il prezzo)
                               "zone": [{"prezzo": round(px * f, 1), "giorni": g, "volte": 3, "ultimo": cls.G - 30}
                                        for f, g in ((0.9, 25), (0.97, 90), (1.03, 50), (0.02, 40), (5.0, 30))]}
        render(rep, Path(cls.tmp.name) / "index.html")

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

    def misura(self, w, tf="1d"):
        orig = self.b.new_page
        def np_(**kw):
            pg = orig(**kw)
            pg.add_init_script("localStorage.setItem('radarDwell', '2'); localStorage.setItem('radarGrafico', JSON.stringify({sw: {}, tf: '1d', pre: {}}));")
            return pg
        self.b.new_page = np_
        try:
            return super().misura(w, tf)
        finally:
            self.b.new_page = orig

    test_riquadro_fuori_scala_non_tocca_le_etichette = None      # già coperti da EtichetteReali
    test_larghezza_misurata_non_stimata = None
    SOVRAPPOSTE = EtichetteReali.SOVRAPPOSTE.replace("return { n: S.length,", "const ax = document.querySelector('#gxChart').getBoundingClientRect().right - 56; "
                                                     "return { dw: S.filter(s => /^DW /.test(s.t)).length, passati: document.querySelectorAll('svg.gxDwH line:not(.z)').length, "
                                                     "zone: [...document.querySelectorAll('svg.gxDwH line.z')].map(l => +l.dataset.p), "
                                                     "pLo: +document.querySelector('svg.gxDwH').dataset.pLo, pHi: +document.querySelector('svg.gxDwH').dataset.pHi, "
                                                     "fuori: S.filter(s => s.r.right > ax).map(s => s.t), n: S.length,")

    def test_nessuna_etichetta_sovrapposta(self):
        for w in (400, 1280):
            with self.subTest(w=w):
                r = self.misura(w)
                self.assertEqual(r["dw"], len(self.DIST), r)
                self.assertEqual(r["o"], [], r)
                self.assertEqual(r["fuori"], [], r)                      # nessuna etichetta sotto l'asse dei prezzi
                self.assertEqual(r["passati"], 2, r)                     # segmenti dei giorni passati nel tratto visibile
                self.assertEqual(sorted(r["zone"]), sorted(self.zone_visibili(r["pLo"], r["pHi"])), r)

    def test_intraday_dwell(self):
        """16/12/2026: 15m e 1h con Dwell acceso. Linee di oggi con etichetta «DW» (quelle fuori scala nel riquadro ▲▼), tratti dei giorni
        passati sulle candele intraday (la ricerca della candela per giorno usa i tempi delle barre), zone storiche visibili; nessuna sovrapposizione."""
        for tf in ("15m", "1h"):
            for w in (400, 1280):
                with self.subTest(intervallo=tf, w=w):
                    r = self.misura(w, tf)
                    self.assertGreaterEqual(r["dw"], 1, r)
                    self.assertEqual(r["o"], [], r)
                    self.assertEqual(r["fuori"], [], r)
                    # nel tratto visibile cade solo il segmento dei giorni G-10…G-2 a +5% (fine del giorno G-2 = circa 40 ore prima dell'ultima candela),
                    # se il prezzo è in scala: 1h sempre (110-180 ore visibili); 15m solo a 1280 px (180 candele = 45 ore; a 400 px 110 = 27 ore)
                    p5 = round(float(json.loads(self.REALE.read_text())["livelli"]["prezzo"]) * 1.05, 1)
                    self.assertEqual(r["passati"], 1 if (tf == "1h" or w == 1280) and r["pLo"] <= p5 <= r["pHi"] else 0, r)
                    self.assertEqual(sorted(r["zone"]), sorted(self.zone_visibili(r["pLo"], r["pHi"])), r)

    def zone_visibili(self, lo, hi):
        rep = json.loads(self.REALE.read_text())
        px = float(rep["livelli"]["prezzo"])
        return [round(px * f, 1) for f in (0.9, 0.97, 1.03, 0.02, 5.0) if lo <= round(px * f, 1) <= hi]

    def test_zone_storiche_con_il_selettore(self):
        """Richiesta dell'utente del 16/12/2026: «nel grafico all'attivazione del selettore, apparire tutti i livelli dwell». Con Dwell
        acceso compaiono le zone storiche dell'intervallo visibile (una linea ciascuna, su tutta l'area delle candele, classe per giorni);
        quelle fuori scala no; il mirino sulla zona la descrive; spento: nessuna linea."""
        pg = self.b.new_page(viewport={"width": 400, "height": 900})
        err = []
        pg.on("pageerror", lambda e: err.append(str(e)))
        port = self.srv.server_address[1]
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(f"http://127.0.0.1:{port}/") or "lightweight-charts" in r.request.url else r.abort())
        pg.add_init_script("localStorage.setItem('radarDwell', '2'); localStorage.setItem('radarGrafico', JSON.stringify({sw: {}, tf: '1d', pre: {}}));")
        pg.goto(f"http://127.0.0.1:{port}/index.html?demo=1#grafico")
        try:
            pg.wait_for_selector("#gxLabs span", timeout=30000)
        except Exception:  # noqa: BLE001
            pg.close()
            self.skipTest("libreria del grafico non raggiungibile (CDN)")
        pg.wait_for_function("document.querySelectorAll('svg.gxDwH line.z').length > 0", timeout=5000)
        r = pg.evaluate("""() => { const h = document.querySelector('svg.gxDwH'), W = document.querySelector('#gxChart').getBoundingClientRect();
          const L = [...h.querySelectorAll('line.z')];
          return { p: L.map(l => +l.dataset.p), cls: L.map(l => l.getAttribute('class')), x1: L.map(l => +l.getAttribute('x1')),
                   x2: L.map(l => +l.getAttribute('x2')), y: L.map(l => +l.getAttribute('y1')), lo: +h.dataset.pLo, hi: +h.dataset.pHi, w: W.width }; }""")
        vis = self.zone_visibili(r["lo"], r["hi"])
        self.assertEqual(len(vis), 3, r)                                  # le tre vicine al prezzo, non 1.000 e 5 volte il prezzo
        self.assertEqual(sorted(r["p"]), sorted(vis))
        self.assertEqual(set(r["x1"]), {0.0})
        self.assertTrue(all(r["w"] - 80 < x <= r["w"] for x in r["x2"]), r)   # fino all'asse dei prezzi
        rep = json.loads(self.REALE.read_text())
        px = float(rep["livelli"]["prezzo"])
        cls = dict(zip(r["p"], r["cls"]))
        self.assertEqual(cls[round(px * 0.9, 1)], "z")                     # 25 giorni
        self.assertEqual(cls[round(px * 1.03, 1)], "z z2")                 # 50 giorni
        self.assertEqual(cls[round(px * 0.97, 1)], "z z3")                 # 90 giorni
        i = r["p"].index(round(px * 0.9, 1))
        box = pg.locator("#gxChart").bounding_box()
        pg.mouse.move(box["x"] + box["width"] * 0.3, box["y"] + r["y"][i])
        pg.wait_for_timeout(300)
        t = pg.inner_text(".gxHov")
        self.assertIn("Dwell storico", t)
        self.assertIn("25 giorni in lista", t)
        self.assertRegex(t, r"ultima volta \d\d/\d{4}")
        # a 400 px il riquadro va a capo invece di tagliare con «…» (verifica sul sito del 16/12/2026)
        self.assertTrue(pg.evaluate("(() => { const e = document.querySelector('.gxHov'); return e.scrollWidth <= e.clientWidth + 1 && e.getBoundingClientRect().left >= 0; })()"))
        self.assertIn("almeno 20 giorni dal 2020", pg.inner_text("#gxDwN"))
        pg.click("#gxDwSw")
        pg.wait_for_function("document.querySelectorAll('svg.gxDwH line').length === 0", timeout=5000)
        pg.close()
        self.assertEqual(err, [])

    def test_passati_spariscono_spegnendo(self):
        pg = self.b.new_page(viewport={"width": 1280, "height": 900})
        port = self.srv.server_address[1]
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(f"http://127.0.0.1:{port}/") or "lightweight-charts" in r.request.url else r.abort())
        pg.add_init_script("localStorage.setItem('radarDwell', '2'); localStorage.setItem('radarGrafico', JSON.stringify({sw: {}, tf: '1d', pre: {}}));")
        pg.goto(f"http://127.0.0.1:{port}/index.html?demo=1#grafico")
        try:
            pg.wait_for_selector("#gxLabs span", timeout=30000)
        except Exception:  # noqa: BLE001
            pg.close()
            self.skipTest("libreria del grafico non raggiungibile (CDN)")
        pg.wait_for_function("document.querySelectorAll('svg.gxDwH line:not(.z)').length === 2", timeout=5000)
        self.assertIn("giorni passati", pg.inner_text("#gxDwN"))
        pg.click("#gxDwSw")
        pg.wait_for_function("document.querySelectorAll('svg.gxDwH line').length === 0", timeout=5000)
        pg.close()


if __name__ == "__main__":
    unittest.main()
