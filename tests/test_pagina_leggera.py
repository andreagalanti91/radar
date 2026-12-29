"""Pagina leggera (26/11/2026, C1) e legenda del Grafico su telefono (C2).

index.html porta solo i dati di Oggi e Posizioni; i dati pesanti delle pagine secondarie (Grafico, Scanner, Movimenti, Notizie)
sono file JSON accanto a index.html scaricati alla prima apertura (window.lazyData / lazyView), ciò che la pagina non usa va in
resto.json. Unendo i file alla pagina si ritrova il report completo: nessun dato perso."""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

from radar.dashboard import LAZY_FILES, render, split, supabase_config

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
PAGES = "".join(f.read_text() for f in sorted((ROOT / "radar" / "pages").glob("*.html")))
SOGLIA_INDEX = 480_000   # byte; misura col report pubblicato del 26/11/2026: 1.463.028 prima, 652.781 dopo (template e pagine ~510 KB); 27/11: +~30 KB di codice (accesso al tool e pagina Profilo), nessun dato in più; 27/11 sera: +~35 KB di codice del Wallet (Apri posizione a passi, Aumenta/Riduci, tasse), nessun dato in più; 03/12: +~1 KB dopo l'unione di Oggi a dashboard e Simulatore ; 03/12: pulizia di Posizioni e Opzioni (CSS e JS morti tolti) → 843.695, soglia di nuovo 850 KB; 07/12/2026: codice di Wallet, Profilo, Scanner e Grafico e libreria dei grafici in file a parte → 409.239 (report pubblicato: 796.568 → 535.886), soglia abbassata a 480 KB: ~70 KB di margine per le aggiunte, una crescita oltre si vede subito


def report() -> dict:
    """Report sintetico con le stesse chiavi pesanti del report vero (dimensioni simili)."""
    n = 2600
    dates = [f"2019-{1 + i // 300:02d}-{1 + i % 28:02d}" for i in range(n)]
    hist = {"start": "2021-01-01", "trades": [{"entry": "2021-03-08", "exit": "2021-05-17", "side": "long", "pnl_pct": 74.5, "reason": "dist"}],
            "m1": {"n": 1, "years": {"2021": 74.5}}, "eq_dates": dates[:2155], "eq1": [1 + i / 1000 for i in range(2155)], "eq2": [1 + i / 500 for i in range(2155)],
            "final_10k_1x": 84100.0}
    chart = {k: [60000.0 + i for i in range(316)] for k in ("o", "h", "l", "c", "ema21", "sma40", "macd", "sig")}
    chart["d"] = dates[:316]
    wk = {"status": "aperto", "side": "short", "entry_px": 65285.7, "history": hist, "chart": chart, "sma40": 70000.0}
    news = [{"title": f"n{i}", "date": "2026-11-26T06:00:00Z", "group": "noi" if i % 2 else "altro", "level": "medio", "link": "x"} for i in range(80)]
    return {
        "date": "2026-11-25", "price": 60514.0,
        "equity": {"1x": [[d, 1.0] for d in dates], "btc": [[d, 2.0] for d in dates]},
        "trades": {"futures": [{"t": d, "px": 60000.0, "q": 0.1} for d in dates[:900]]},
        "series": {"date": dates, "close": [60000.0] * n, "sma200": [50000.0] * n},
        "scout": {"watch": [{"w": "0x" + "a" * 40, "n": i} for i in range(300)]},
        "orderbook": {"bids": [[60000 - i, 1.0] for i in range(300)]},
        "weekly": wk, "weekly_eth": dict(wk, entry_px=3000.0),
        "livelli": {"data": "2026-11-25", "prezzo": 60514.0, "livelli": [{"tipo": "supporto", "prezzo": 57800.0, "cosa": "minimo", "prob": 66}],
                    "serie": {"t0": "2019-09-01", "n": n, **{k: [10000 + i for i in range(n)] for k in ("o", "h", "l", "c", "v")}}},
        "scanner": {"settimana": "2026-11-22", "righe": [{"t": f"C{i}", "n": f"Coin {i}", "q": {"q1": {"wr": 50.0}}} for i in range(144)]},
        "trx_carta": {"nota": "sulla carta: nessun capitale, nessun ordine"}, "scommesse": {"righe": []},
        "news": news, "calendar": [{"name": "CPI", "date": "2026-11-27T13:30:00Z", "impact": "alto"}], "banks": [{"title": "FOMC", "date": "2026-12-09", "time": "20:00"}],
        "opzioni_mercato": {"BTC": {"prezzo": 60000.0, "costo": {"stato": "care"}, "scadenze": [{"strike": [[i, 1, 1, 1, 1] for i in range(400)]}]}},
        "cone": {"i80": [52874.0, 75533.0]}, "context": {"rows": [{"label": "Mercato", "text": "ribasso"}]},
    }


def merge(a, b):   # stessa regola di lzMerge nel template
    for k, x in b.items():
        if isinstance(x, dict) and isinstance(a.get(k), dict):
            merge(a[k], x)
        else:
            a[k] = x
    return a


class FileSecondari(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = report()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "index.html"
        render(json.loads(json.dumps(cls.rep)), cls.out, standalone=True)
        cls.html = cls.out.read_text()
        cls.R = json.JSONDecoder().raw_decode(cls.html, cls.html.index("const R = ") + len("const R = "))[0]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def f(self, name):
        return json.loads((self.out.parent / name).read_text())

    def test_file_scritti(self):
        for name in list(LAZY_FILES.values()) + ["resto.json"]:
            self.assertTrue((self.out.parent / name).exists(), name)
        self.assertEqual(self.f("grafico.json")["livelli"]["serie"], self.rep["livelli"]["serie"])
        self.assertEqual(set(self.f("scanner.json")), {"scanner", "trx_carta", "scommesse"})
        self.assertEqual(set(self.f("movimenti.json")["weekly"]["history"]), {"eq_dates", "eq1"})
        n = self.f("news.json")
        self.assertEqual(len(n["news"]), 80)                       # news.json resta completo (la pagina lo ricarica ogni 10 minuti)
        self.assertEqual(set(n), {"news", "calendar", "banks"})

    def test_versione_nel_nome(self):   # impronta del contenuto: niente file vecchi in cache uniti a una pagina nuova
        for k, name in LAZY_FILES.items():
            body = (self.out.parent / name).read_bytes()
            self.assertEqual(self.R["_lazy"][k], f"{name}?v={hashlib.sha1(body).hexdigest()[:10]}")

    def test_pagina_senza_dati_pesanti(self):
        for k in ("equity", "trades", "series", "scout", "orderbook", "scanner", "trx_carta", "scommesse"):
            self.assertNotIn(k, self.R, k)
        self.assertNotIn("serie", self.R["livelli"])
        for key in ("weekly", "weekly_eth"):
            self.assertFalse({"eq_dates", "eq1", "eq2"} & set(self.R[key]["history"]))
            self.assertTrue(all(len(v) <= (60 if k in ("c", "d") else 5) for k, v in self.R[key]["chart"].items()))   # c e d: grafico della posizione (22/12/2026)
        self.assertLess(self.out.stat().st_size, SOGLIA_INDEX)
        self.assertLess(len(json.dumps(self.R)), 40_000)               # i dati rimasti nella pagina sono pochi

    def test_nessun_dato_perso(self):
        full = json.loads(json.dumps(self.R))
        for name in ["resto.json"] + list(LAZY_FILES.values()):
            merge(full, self.f(name))
        full.pop("_lazy"), full.pop("series_start")
        rep = json.loads(json.dumps(self.rep))
        self.assertEqual({k: full[k] for k in rep}, rep)   # render aggiunge solo le sue chiavi calcolate (limiti, journal)

    def test_letture_della_pagina_invariate(self):
        R, rep = self.R, self.rep
        self.assertEqual(R["series_start"], rep["series"]["date"][0])
        for key in ("weekly", "weekly_eth"):   # condsHtml: ultima chiusura e SMA 40 di 4 settimane fa
            c0, c1 = rep[key]["chart"], R[key]["chart"]
            self.assertEqual(c1["c"][-1], c0["c"][-1])
            self.assertEqual(c1["sma40"][len(c1["sma40"]) - 5], c0["sma40"][len(c0["sma40"]) - 5])
        self.assertEqual(R["news"], [n for n in rep["news"] if n["group"] == "noi"])   # Oggi usa solo le notizie "per noi"
        self.assertEqual((R["calendar"], R["banks"]), (rep["calendar"], rep["banks"]))
        self.assertEqual(R["livelli"]["livelli"], rep["livelli"]["livelli"])

    def test_report_senza_parti_secondarie(self):
        with tempfile.TemporaryDirectory() as t:
            html = render({"date": "2026-11-25", "price": 1.0}, Path(t) / "index.html").read_text()
            self.assertEqual(json.loads((Path(t) / "news.json").read_text())["news"], [])
        self.assertIn('"_lazy": {}', html)

    def test_split_non_modifica_il_report(self):
        rep = report()
        before = json.dumps(rep)
        split(rep)
        self.assertEqual(json.dumps(rep), before)


class CaricamentoPigro(unittest.TestCase):
    def test_caricatore(self):
        self.assertIn("window.lazyData = k =>", T)
        self.assertIn("fetch(R._lazy[k]", T)
        self.assertIn("window.lazyView = (k, boxIds, what, ready, onErr) =>", T)
        self.assertIn("non sono arrivati", T)        # messaggio chiaro con Riprova se il file non arriva
        self.assertIn("Riprova", T)
        self.assertIn("Caricamento ${what}…", T)

    def test_pagine_avviate_dal_router(self):
        r = T[T.index("function route() {"):T.index("window.addEventListener(\"hashchange\"")]
        for x in ('lazyView("grafico", "lzGraf"', 'lazyView("scanner", "lzScan"', "movData()", "newsData()"):
            self.assertIn(x, r)
        self.assertNotIn("(function renderChart()", T)     # non più eseguite al caricamento
        self.assertNotIn("(function renderScanner()", T)
        for box in ("lzGraf", "lzScan", "lzNews", "lzSim", "lzDet"):
            self.assertIn(f'id="{box}"', T)

    def test_simulatore_senza_numeri_di_riserva(self):
        sim = T[T.index("function simulate() {"):T.index("function goal(")]
        self.assertIn('if (lazyPending("movimenti")) return;', sim)

    def test_oggi_senza_file_secondari(self):
        """Oggi (riga posizioni, forbice dei livelli, contesto, notizie del giorno) legge solo dati incorporati."""
        blocchi = [T[T.index("(function renderPosLine()"):T.index("// ---- Opzioni (pagina a sé)")],
                   T[T.index("(function renderCone()"):T.index("// ---- Grafico (solo BTC)")],
                   T[T.index("(function renderContext()"):T.index("renderNews();\n")]]
        for b in blocchi:
            for x in ("lazyData", "lazyView", "R.scanner", "eq_dates", "trx_carta"):
                self.assertNotIn(x, b)
            self.assertNotRegex(b, r"\.serie\b")   # candele del Grafico (livelli.serie, file secondario); onchain.series e dollaro.series sono nella pagina
        self.assertIn("NEWS.filter(isNoi", T[T.index("function renderToday()"):])

    def test_workflow_pubblica_la_cartella(self):   # i file nuovi stanno in site/ accanto a index.html: upload-pages-artifact li pubblica
        wf = (ROOT / ".github" / "workflows" / "daily.yml").read_text()
        up = wf[wf.index("actions/upload-pages-artifact@"):]
        self.assertRegex(up[:200], r"with:\s*\n\s*path: site\n")


class CodiceAParte(unittest.TestCase):
    """Prima apertura leggera (07/12/2026): in index.html restano Oggi e il codice comune; il codice di Scanner e Grafico (parti
    /*@parte:k*/ del template) e le pagine Wallet e Profilo sono file .js accanto a index.html con l'impronta nel nome (R._js, R._pg),
    scaricati alla prima apertura con il loro riquadro di stato e Riprova; la libreria dei grafici arriva solo con Grafico e Simulatore."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        cls.html = render(json.loads(json.dumps(report())), cls.d / "index.html").read_text()
        cls.R = json.JSONDecoder().raw_decode(cls.html, cls.html.index("const R = ") + len("const R = "))[0]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def js(self, name):
        return (self.d / name).read_text(encoding="utf-8")

    def test_file_con_impronta(self):
        self.assertEqual(set(self.R["_js"]), {"scanner", "grafico", "brevi", "opzioni"})   # vista Breve tolta il 14/12/2026: registro e calcolatore delle operazioni brevi in Posizioni (brevi.js)
        self.assertEqual(set(self.R["_pg"]), {"wallet", "profilo"})
        for k, src in list(self.R["_js"].items()) + list(self.R["_pg"].items()):
            body = (self.d / f"{k}.js").read_bytes()
            self.assertEqual(src, f"{k}.js?v={hashlib.sha1(body).hexdigest()[:10]}")
        self.assertEqual(self.R["_pgDep"], {"wallet": [], "profilo": ["wallet"]})     # il Profilo usa window.WalletAPI

    def test_codice_fuori_da_index(self):
        h = self.html
        for x in ("function renderScanner()", "const scPref", "function renderChart()", "window.PAGES.wallet = {", "window.PAGES.profilo = {",
                  "window.WalletAPI = {", "lightweight-charts.standalone.production.js\"></script>", "@parte:", "@fine:"):
            self.assertNotIn(x, h, x)
        self.assertIn("function renderScanner()", self.js("scanner.js"))
        self.assertIn("const scPref", self.js("scanner.js"))
        self.assertIn("function renderChart()", self.js("grafico.js"))
        w, pr = self.js("wallet.js"), self.js("profilo.js")
        self.assertIn("window.PAGES.wallet = {", w)
        self.assertIn("window.WalletAPI = {", w)
        self.assertIn("window.PAGES.profilo = {", pr)
        self.assertNotIn("/*__SUPABASE__*/", w)                                       # configurazione dell'accesso sostituita come in index
        self.assertIn("const CFG = " + json.dumps(supabase_config()).replace("</", "<\\/"), w)
        for f, v in ((w, "v-wallet"), (pr, "v-profilo")):                                # markup e stile della pagina nel file
            self.assertIn(f'getElementById("{v}")', f)
            self.assertIn("document.body.appendChild(s)", f)
        # Oggi resta tutta nella pagina: le sue funzioni non stanno nei file a parte
        for x in ("function renderToday()", "(function renderCone()", "(function renderMercato()", "(function renderPreview()"):
            self.assertIn(x, h)
            for k in ("scanner", "grafico", "wallet", "profilo"):
                self.assertNotIn(x, self.js(f"{k}.js"))

    def test_parti_marcate_nel_template(self):
        from radar.dashboard import parti_a_parte
        out, files = parti_a_parte(T)
        self.assertEqual(set(files), {"scanner", "grafico", "brevi", "opzioni"})
        self.assertEqual(T.count("/*@parte:"), T.count("/*@fine:"))
        self.assertNotIn("/*@parte:", out)
        tpl = "<style>\n.a{}\n/*@parte:x*/.b{color:red}/*@fine:x*/\n</style>\n<script>\n/*@parte:x*/function f(){}/*@fine:x*/\n</script>"
        o, f = parti_a_parte(tpl)
        self.assertEqual(o.count("@x: file a parte"), 2)
        self.assertIn('s.textContent=".b{color:red}"', f["x"])                            # CSS iniettato con uno <style>
        self.assertTrue(f["x"].rstrip().endswith("function f(){}"))

    def test_caricatori_nel_template(self):
        self.assertIn("window.lazyScript = src =>", T)
        self.assertIn("if (R._js && R._js[k]) P.push(lazyScript(R._js[k])", T)
        self.assertIn("if (LZLC[k]) P.push(needLC());", T)
        self.assertNotIn('<script src="https://unpkg.com/lightweight-charts', T)
        r = T[T.index("function route() {"):T.index("window.addEventListener(\"hashchange\"")]
        self.assertIn("if (pk && !PG && R._pg && R._pg[pk]) pgView(pk, ok);", r)
        self.assertIn('lazyView("scanner", "lzScan", "dello Scanner", scReady)', r); self.assertIn("const scReady = () => renderScanner();", T)   # renderScanner arriva con scanner.js
        pv = T[T.index("function pgView(pk, v) {"):T.index("function grReady()")]
        for x in ("Caricamento ${what}…", "non riuscito.", "Riprova", "R._pgDep"):
            self.assertIn(x, pv)


class CodiceAParteNelBrowser(unittest.TestCase):
    """Pagina vera servita in locale: Oggi non scarica nessun file a parte; Scanner, Wallet e Profilo arrivano all'apertura; file
    che non arriva → messaggio e Riprova che funziona. Rete esterna bloccata (anche la libreria dei grafici)."""
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        import functools
        import http.server
        import threading
        cls.tmp = tempfile.TemporaryDirectory()
        rep = json.loads(json.dumps(report()))
        for k in ("weekly", "weekly_eth"):   # campi della card di Posizioni che il report sintetico non ha (mercato ed esposizione)
            rep[k].update(market="perp", expo=1.0)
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

    def apri(self, vista, blocca=(), init=""):
        pg = self.b.new_page(viewport={"width": 400, "height": 860})
        if init:
            pg.add_init_script(init)
        self.err, self.req, self.bloccati = [], [], set(blocca)
        pg.on("pageerror", lambda e: self.err.append(str(e)))
        port = self.srv.server_address[1]
        base = f"http://127.0.0.1:{port}/"

        def rotta(r):
            u = r.request.url
            if not u.startswith(base) or u[len(base):].split("?")[0] in self.bloccati:
                return r.abort()
            self.req.append(u[len(base):].split("?")[0])
            r.continue_()
        pg.route("**/*", rotta)
        pg.goto(f"{base}index.html?demo=1#{vista}")
        return pg

    def test_oggi_senza_file_a_parte(self):
        """Fino al load Oggi non scarica nessun file a parte; a pagina ferma precarica libreria dei grafici, grafico.js e grafico.json
        (in quest'ordine) senza disegnare il Grafico; Scanner, Wallet e Profilo restano da scaricare."""
        # elenco delle risorse preso dentro la pagina all'evento load (ascoltatore registrato prima di quelli della pagina): nessuna gara
        pg = self.apri("oggi", init="addEventListener('load', () => { window.__alLoad = performance.getEntriesByType('resource').map(e => e.name.split('/').pop().split('?')[0]); });")
        pg.wait_for_function("window.__alLoad", timeout=15000)
        al_load = pg.evaluate("window.__alLoad")
        self.assertFalse({"scanner.js", "grafico.js", "wallet.js", "profilo.js", "scanner.json", "grafico.json", "lightweight-charts.standalone.production.js"} & set(al_load), al_load)
        pg.wait_for_function("!window.lazyPending('grafico')", timeout=15000)                  # precaricato a pagina ferma
        g = [x for x in self.req if x in ("grafico.js", "grafico.json")]
        self.assertEqual(sorted(g), ["grafico.js", "grafico.json"])
        self.assertFalse({"scanner.js", "wallet.js", "profilo.js", "scanner.json"} & set(self.req), self.req)
        self.assertTrue(pg.evaluate("typeof renderChart === 'function' && !!R.livelli.serie && document.getElementById('grSec').hidden"))   # niente render
        self.assertTrue(pg.is_visible("#qPos"))
        pg.evaluate("location.hash = '#grafico'")                                               # il tocco non scarica più nulla
        pg.wait_for_function("!document.getElementById('grSec').hidden", timeout=10000)
        self.assertEqual(self.req.count("grafico.json"), 1)
        self.assertEqual(self.err, [])
        pg.close()

    def test_niente_precaricamento_con_risparmio_dati(self):
        pg = self.b.new_page(viewport={"width": 400, "height": 860})
        pg.add_init_script("Object.defineProperty(navigator, 'connection', { value: { saveData: true, effectiveType: '4g' } });")
        req = []
        port = self.srv.server_address[1]
        pg.route("**/*", lambda r: (req.append(r.request.url), r.continue_() if f"127.0.0.1:{port}" in r.request.url else r.abort()))
        pg.goto(f"http://127.0.0.1:{port}/index.html?demo=1#oggi")
        pg.wait_for_load_state("load")
        pg.wait_for_timeout(2500)
        self.assertFalse([u for u in req if "grafico.j" in u or "lightweight" in u], req)
        pg.close()

    def test_precaricamento_nel_template(self):
        self.assertIn('needLC().then(() => lazyData("grafico"))', T)
        self.assertIn("c.saveData", T)
        self.assertRegex(T, r'window\.addEventListener\("load", \(\) => \{ const go = \(\) => preGrafico\(\); if \(window\.requestIdleCallback\)')

    def test_scanner_e_profilo_alla_prima_apertura(self):
        pg = self.apri("scanner")
        pg.wait_for_function("typeof renderScanner === 'function' && document.getElementById('lzScan').hidden", timeout=15000)
        self.assertIn("scanner.js", self.req)
        self.assertNotIn("wallet.js", self.req)
        pg.evaluate("location.hash = '#profilo'")
        pg.wait_for_function("window.PAGES && window.PAGES.profilo && window.PAGES.profilo._done", timeout=15000)
        self.assertLess(self.req.index("wallet.js"), self.req.index("profilo.js"))   # prima la dipendenza
        self.assertTrue(pg.evaluate("!!window.WalletAPI && !document.getElementById('v-profilo').hidden && !document.getElementById('lzPg_profilo')"))
        pg.evaluate("location.hash = '#wallet'")
        pg.wait_for_function("window.PAGES.wallet._done && !document.getElementById('v-wallet').hidden", timeout=15000)
        self.assertEqual(self.req.count("wallet.js"), 1)                                  # già scaricato: nessun secondo download
        self.assertEqual(self.err, [])
        pg.close()

    def test_file_che_non_arriva_e_riprova(self):
        for vista, file, box in (("wallet", "wallet.js", "#lzPg_wallet"), ("scanner", "scanner.js", "#lzScan")):
            with self.subTest(vista=vista):
                pg = self.apri(vista, blocca=[file])
                pg.wait_for_selector(f"{box}.err button", timeout=15000)
                self.assertIn("Riprova", pg.inner_text(box))
                self.assertIn("il resto del sito funziona", pg.inner_text(box))
                self.bloccati.clear()
                pg.click(f"{box} button")
                if vista == "wallet":
                    pg.wait_for_function("window.PAGES && window.PAGES.wallet && window.PAGES.wallet._done", timeout=15000)
                else:
                    pg.wait_for_function("document.getElementById('lzScan').hidden", timeout=15000)
                self.assertEqual(self.err, [])
                pg.close()


    # ---- skeleton (07/12/2026): mentre il file della vista arriva, segnaposto con la forma del contenuto, aria-busy e testo per gli
    # screen reader; spariscono all'arrivo dei dati o dell'errore (che tiene il Riprova)
    def apri_trattenuto(self, vista, file):
        """Pagina aperta su `vista` con `file` trattenuti (nessuna risposta finché non si chiama il rilascio restituito)."""
        pg = self.b.new_page(viewport={"width": 400, "height": 860})
        self.err, held, stato = [], [], {"hold": True}
        pg.on("pageerror", lambda e: self.err.append(str(e)))
        base = f"http://127.0.0.1:{self.srv.server_address[1]}/"

        def rotta(r):
            u = r.request.url
            if not u.startswith(base):
                return r.abort()
            if stato["hold"] and u[len(base):].split("?")[0] in file:
                return held.append(r)
            r.continue_()
        pg.route("**/*", rotta)
        pg.goto(f"{base}index.html?demo=1#{vista}", wait_until="domcontentloaded")

        def rilascia():
            stato["hold"] = False
            for r in held:
                r.continue_()
        return pg, rilascia

    SK = "[...document.querySelectorAll('#v-%s .sk')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().height)"

    def test_skeleton_grafico(self):
        pg, rilascia = self.apri_trattenuto("grafico", ("grafico.json", "grafico.js"))
        pg.wait_for_selector("#lzGraf.lzSk .sk", timeout=15000)
        self.assertEqual(pg.get_attribute("#v-grafico", "aria-busy"), "true")
        self.assertIn("Caricamento del grafico", pg.text_content("#lzGraf .k-sr"))
        self.assertGreaterEqual(pg.evaluate("document.querySelector('#lzGraf .skC').getBoundingClientRect().height"), 359)   # area del grafico, altezza vera
        h_sk = pg.evaluate("document.getElementById('lzGraf').getBoundingClientRect().height")
        rilascia()
        pg.wait_for_function("!document.getElementById('grSec').hidden", timeout=15000)
        h_fin = pg.evaluate("document.getElementById('gxCard').getBoundingClientRect().height")
        self.assertLess(abs(h_sk - h_fin) / h_fin, 0.2, (h_sk, h_fin))                          # stessa forma: niente salto
        self.assertEqual(pg.evaluate(self.SK % "grafico"), [])
        self.assertIsNone(pg.get_attribute("#v-grafico", "aria-busy"))
        self.assertTrue(pg.evaluate("document.getElementById('lzGraf').hidden"))
        self.assertEqual(self.err, [])
        pg.close()

    def test_skeleton_scanner(self):
        pg, rilascia = self.apri_trattenuto("scanner", ("scanner.json", "scanner.js"))
        pg.wait_for_selector("#scEntB .sk", timeout=15000)
        self.assertEqual(pg.get_attribute("#v-scanner", "aria-busy"), "true")
        self.assertIn("Caricamento dello Scanner", pg.text_content("#lzScan"))
        corpi = ("scEntB", "scPosB")                                                           # scheda Segnali, quella in vista
        h_sk = pg.evaluate("ids => ids.map(i => document.getElementById(i).getBoundingClientRect().height)", corpi)
        self.assertTrue(all(h > 100 for h in h_sk), h_sk)                                       # ogni card ha già la sua forma
        warn = pg.evaluate("document.getElementById('scWarn').getBoundingClientRect().top")
        rilascia()
        pg.wait_for_function("document.getElementById('lzScan').hidden && document.getElementById('scSumB').childElementCount > 0", timeout=15000)
        self.assertEqual(pg.evaluate(self.SK % "scanner"), [])
        self.assertIsNone(pg.get_attribute("#v-scanner", "aria-busy"))
        self.assertLess(abs(pg.evaluate("document.getElementById('scWarn').getBoundingClientRect().top") - warn), 40)   # testata stabile
        self.assertEqual(self.err, [])
        pg.close()

    def test_skeleton_sparisce_con_errore_e_resta_riprova(self):
        for vista, file, box in (("grafico", "grafico.json", "#lzGraf"), ("scanner", "scanner.json", "#lzScan")):
            with self.subTest(vista=vista):
                pg = self.apri(vista, blocca=[file])
                pg.wait_for_selector(f"{box}.err button", timeout=15000)
                self.assertIn("Riprova", pg.inner_text(box))
                self.assertEqual(pg.evaluate(self.SK % vista), [])
                self.assertIsNone(pg.get_attribute(f"#v-{vista}", "aria-busy"))
                self.assertTrue(pg.is_visible(box))
                self.bloccati.clear()
                pg.click(f"{box} button")
                pg.wait_for_function(f"document.querySelector('{box}').hidden", timeout=15000)
                self.assertEqual(self.err, [])
                pg.close()

    def test_oggi_skeleton_mentre_la_pagina_arriva(self):
        """Classe boot fino al DOMContentLoaded: segnaposto in Oggi (scritti durante il parsing), poi solo il contenuto."""
        self.assertIn('<div class="skO"><script>if (window.skH) { document.write(skH("k4"));', T)
        pg = self.apri("oggi")
        pg.wait_for_load_state("load")
        self.assertFalse(pg.evaluate("document.documentElement.classList.contains('boot')"))
        self.assertEqual(pg.evaluate(self.SK % "oggi"), [])
        self.assertIsNone(pg.get_attribute("#v-oggi", "aria-busy"))
        self.assertTrue(pg.is_visible("#qPos"))
        self.assertEqual(self.err, [])
        pg.close()


class LegendaGrafico(unittest.TestCase):
    def test_pulsante_su_telefono(self):
        g = T[T.index("<!-- ============ GRAFICO"):T.index("<!-- ============ SIMULATORE")]
        self.assertIn('class="lvLeg gxLeg mHide" id="gxLeg"', g)                       # da 701 px in su resta visibile
        self.assertRegex(g, r'<button type="button" class="gxLegBtn mOnly" id="gxLegBtn"[^>]*>.*Legenda</button>')
        self.assertIn('$("gxLegBtn").onclick = () => sheetNodes("Legenda del grafico", [$("gxLeg")]);', T)
        self.assertIn(".gxLeg.inSheet", T)


class SezioniSpente(unittest.TestCase):
    """E1 (05/12/2026): le pagine spente (Book, Liquidazioni, Hyperliquid: circa 225 KB) restano nel repository ma non entrano in
    index.html; rientrano cambiando il loro interruttore nel template (`const BOOK_ON = true`, `const LIQ_ON = true`, `const HL_ON = true`)."""
    SPENTE = {"book.html": ('id="v-book"', "BOOK_ON"), "liquidazioni.html": ('id="v-liquidazioni"', "LIQ_ON"), "hyperliquid.html": ('id="v-hyperliquid"', "HL_ON")}

    def html(self, tpl=None):
        from unittest import mock
        from radar import dashboard
        with tempfile.TemporaryDirectory() as d:
            if tpl is None:
                return render(json.loads(json.dumps(report())), Path(d) / "index.html").read_text()
            f = Path(d) / "tpl.html"
            f.write_text(tpl)
            with mock.patch.object(dashboard, "TEMPLATE", f):
                return render(json.loads(json.dumps(report())), Path(d) / "index.html").read_text()

    def test_pagine_spente_fuori_da_index(self):
        h = self.html()
        for nome, (segno, _) in self.SPENTE.items():
            self.assertIn(segno, (ROOT / "radar" / "pages" / nome).read_text(), nome)      # il file resta nel repository
            self.assertNotIn(segno, h, nome)
        for v in ("wallet", "profilo"):                                                     # le pagine accese restano (in un file a parte)
            self.assertIn(f'id="v-{v}"', h)
            self.assertIn(f'id="lzPg_{v}"', h)
        self.assertNotIn("<!--__PAGES__-->", h)
        self.assertLess(len(h.encode()), SOGLIA_INDEX)                                      # era 848.420 con le tre pagine; 637.342 prima del 07/12

    def test_interruttore_acceso_la_pagina_rientra(self):
        for nome, (segno, sw) in self.SPENTE.items():
            with self.subTest(nome=nome):
                tpl = T.replace(f"const {sw} = false;", f"const {sw} = true;") if f"const {sw} = false;" in T else T.replace("const LIQ_ON = false;", f"const LIQ_ON = false;\nconst {sw} = true;")
                h = self.html(tpl)
                self.assertIn(segno, h)
                for altro, (s2, _) in self.SPENTE.items():
                    if altro != nome:
                        self.assertNotIn(s2, h)

    def test_niente_riferimenti_rotti_senza_le_pagine_spente(self):
        """Ciò che la pagina accesa usa (template, Wallet, Profilo) non è definito solo nelle pagine spente."""
        from radar.dashboard import pagine_accese
        accese = [f.name for f in pagine_accese(T)]
        self.assertEqual(accese, ["profilo.html", "wallet.html"])
        on = T + "".join((ROOT / "radar" / "pages" / n).read_text() for n in accese)
        for g in ("openSheet", "isMobile", "nfIT", "RadarAuth", "lazyData"):
            self.assertRegex(on, rf"window\.{g}\s*=")
        for v in re.findall(r'"(\w+)"', T[T.index("const VIEWS = ["):T.index("].concat(", T.index("const VIEWS = ["))]):
            self.assertIn(f'id="v-{v}"', on, v)                                             # ogni voce del menu ha la sua sezione


if __name__ == "__main__":
    unittest.main()
