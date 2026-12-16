"""Grafico · intervalli intraday 15m e 1h accanto a 4h, 1D, 1W, 1M (richiesta del 16/12/2026: «Imposta anche grafico a 1h e altri
timeframe utili»). Stesso caricamento del 4h generalizzato per intervallo: Binance api/v3/klines, poi data-api.binance.vision, poi Coinbase
(15m e 1h con granularità nativa 900/3600, 4h aggregate dalle orarie); cache per intervallo; errore con «Riprova» per l'intervallo scelto.
Nel browser le richieste sono instradate verso candele finte ricavate da quelle 4h salvate del 07/12/2026."""
import functools
import http.server
import json
import re
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from tests.test_grafico_famiglie import EtichetteReali, klines_finte

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar/dashboard_template.html").read_text()
K4 = json.loads((ROOT / "tests/dati_livelli_famiglie/klines_4h_20261207.json").read_text())


K1 = klines_finte(K4, 4)[-500:]                  # 1 ora: 500 candele
K15 = klines_finte(K1, 4)[-480:]                 # 15 minuti: 480 candele (5 giorni)
FAKE = {"1h": K1, "15m": K15, "4h": K4}


def _cb(u):
    """Coinbase finto: candele [time s, low, high, open, close, volume] della granularità chiesta fra start ed end, dalla più recente."""
    q = parse_qs(urlparse(u).query)
    g = int(q["granularity"][0])
    src = {900: K15, 3600: K1}[g]
    last = src[-1][0] // 1000
    rows = [[k[0] // 1000, float(k[3]), float(k[2]), float(k[1]), float(k[4]), float(k[5])] for k in src]
    # la finestra chiesta è relativa ad adesso: si spostano le candele finte in modo che l'ultima cada nell'ultima finestra
    from datetime import datetime
    end = int(datetime.fromisoformat(q["end"][0].replace("Z", "+00:00")).timestamp())
    start = int(datetime.fromisoformat(q["start"][0].replace("Z", "+00:00")).timestamp())
    now = (int(datetime.now().timestamp()) // g) * g
    sh = now - last
    rows = [[r[0] + sh, *r[1:]] for r in rows if start <= r[0] + sh < end]
    return sorted(rows, key=lambda r: -r[0])


class Intervalli(unittest.TestCase):
    J = T[T.index("// ---- Grafico (solo BTC)"):T.index("// Contesto (report.context")]

    def test_pulsanti_nell_ordine(self):
        m = re.search(r'<div class="seg" id="gxTf"[^>]*>(.*?)</div>', T).group(1)
        self.assertEqual(re.findall(r'data-v="(\w+)"', m), ["15m", "1h", "4h", "1d", "1w", "1m"])
        self.assertIn('<button data-v="1d" aria-checked="true">1D</button>', m)          # default resta 1D

    def test_fonti_per_intervallo(self):
        self.assertIn("interval=${v}&limit=${IV[v].n}", self.J)
        self.assertIn('"15m": { s: 900, n: 480, g: 900', self.J)
        self.assertIn('"1h": { s: 3600, n: 500, g: 3600', self.J)
        self.assertIn('"4h": { s: 14400, n: 500, g: 3600', self.J)
        self.assertIn("candles?granularity=${g}", self.J)
        self.assertIn("timeVisible: !!IV[tf]", self.J)
        self.assertRegex(self.J, r'"15m": \[\], "1h": \[\], "4h": \[\]')                  # nessuna media sugli intraday
        self.assertIn('if (!(tf === "1d" || tf === "1w")) { cs.setMarkers([])', self.J)   # trade W3.2 solo su 1D e 1W


class IntervalliBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from radar.dashboard import render
        cls.tmp = tempfile.TemporaryDirectory()
        rep = json.loads(EtichetteReali.REALE.read_text())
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

    def apri(self, w=400, blocca=(), tf="1d"):
        """blocca: host da far fallire ('api.binance.com', 'data-api.binance.vision', 'coinbase')."""
        pg = self.b.new_page(viewport={"width": w, "height": 900})
        self.err, self.req = [], []
        pg.on("pageerror", lambda e: self.err.append(str(e)))
        port = self.srv.server_address[1]
        self.blocca = set(blocca)

        def rotta(r):
            u = r.request.url
            if u.startswith(f"http://127.0.0.1:{port}/") or "lightweight-charts" in u:
                return r.continue_()
            h = urlparse(u).hostname or ""
            if "/api/v3/klines" in u or "coinbase.com" in u:
                self.req.append(u)
                if any(b in h for b in self.blocca):
                    return r.fulfill(status=451, body="{}")
                if "coinbase.com" in u:
                    body = json.dumps(_cb(u))
                else:
                    body = json.dumps(FAKE[parse_qs(urlparse(u).query)["interval"][0]])
                return r.fulfill(status=200, content_type="application/json", body=body, headers={"Access-Control-Allow-Origin": "*"})
            return r.abort()
        pg.route("**/*", rotta)
        pg.add_init_script(f"localStorage.setItem('radarDwell','1');localStorage.setItem('radarGrafico', JSON.stringify({{sw: {{}}, tf: '{tf}'}}));")
        pg.goto(f"http://127.0.0.1:{port}/index.html?demo=1#grafico")
        try:
            pg.wait_for_selector("#gxChart canvas", timeout=30000)
        except Exception:  # noqa: BLE001
            pg.close()
            self.skipTest("libreria del grafico non raggiungibile (CDN)")
        return pg

    def scegli(self, pg, v, fonte="Binance"):
        pg.click(f'#gxTf button[data-v="{v}"]')
        pg.wait_for_function(f"document.getElementById('gxSub').textContent.includes('{fonte}')", timeout=15000)
        pg.wait_for_timeout(400)

    def ultima(self, k):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        d = datetime.fromtimestamp(k[-1][0] / 1000, ZoneInfo("Europe/Rome"))
        return f"{d:%H:%M}"

    def test_15m_e_1h_da_binance(self):
        pg = self.apri()
        for v, lab, n in (("15m", "15 minuti", 480), ("1h", "1 ora", 500)):
            with self.subTest(intervallo=v):
                self.scegli(pg, v)
                self.assertEqual(pg.text_content("#gxSub"), f"{lab} · Binance BTC/USDT")
                self.assertTrue(any(f"api.binance.com/api/v3/klines?symbol=BTCUSDT&interval={v}&limit={n}" in u for u in self.req))
                self.assertEqual(pg.get_attribute(f'#gxTf button[data-v="{v}"]', "aria-checked"), "true")
                # ultima candela dell'intervallo giusto nel riquadro dati, con l'ora (15m: minuti diversi da :00)
                self.assertIn(self.ultima(FAKE[v]), pg.text_content("#gxData .dt"))
                self.assertGreater(pg.evaluate("document.querySelectorAll('#gxLabs span').length"), 3)
        self.assertTrue(self.ultima(K15).endswith(":45"))                                  # candela da 15 minuti, non oraria
        self.assertEqual(pg.evaluate("JSON.parse(localStorage.getItem('radarGrafico')).tf"), "1h")   # scelta ricordata
        self.assertEqual(self.err, [])
        pg.close()

    def test_scelta_ricordata_all_avvio(self):
        pg = self.apri(tf="15m")
        pg.wait_for_function("document.getElementById('gxSub').textContent.includes('Binance')", timeout=15000)
        self.assertEqual(pg.text_content("#gxSub"), "15 minuti · Binance BTC/USDT")
        self.assertEqual(self.err, [])
        pg.close()

    def test_ripiego_vision_e_coinbase(self):
        pg = self.apri(blocca=("api.binance.com",))
        self.scegli(pg, "1h")
        self.assertTrue(any("data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h" in u for u in self.req))
        self.assertEqual(pg.text_content("#gxSub"), "1 ora · Binance BTC/USDT")
        pg.close()
        pg = self.apri(blocca=("binance",))
        self.scegli(pg, "15m", "Coinbase")
        self.assertEqual(pg.text_content("#gxSub"), "15 minuti · Coinbase BTC/USD")
        cb = [u for u in self.req if "coinbase.com" in u]
        self.assertEqual(len(cb), 2)                                                        # 2 × 300 candele native da 15 minuti
        self.assertTrue(all("granularity=900" in u for u in cb))
        self.assertRegex(pg.text_content("#gxData .dt"), r"\d{2}:\d{2}")
        self.assertEqual(self.err, [])
        pg.close()

    def test_fonti_giu_riprova_sull_intervallo_scelto(self):
        pg = self.apri(blocca=("binance", "coinbase"))
        pg.click('#gxTf button[data-v="1h"]')
        pg.wait_for_selector("#gxMsg.err:not([hidden])", timeout=20000)
        self.assertIn("Candele a 1 ora non disponibili", pg.text_content("#gxMsg"))
        self.assertEqual(pg.text_content("#gxSub"), "1 ora · non disponibile")
        self.blocca.clear()
        pg.click('#gxMsg button[data-a="retry"]')
        pg.wait_for_function("document.getElementById('gxSub').textContent.includes('Binance')", timeout=15000)
        self.assertTrue(pg.is_hidden("#gxMsg"))
        self.assertEqual(pg.text_content("#gxSub"), "1 ora · Binance BTC/USDT")
        self.assertEqual(self.err, [])
        pg.close()

    def test_telefono_una_riga_senza_scorrimento_ed_etichette_separate(self):
        for w in (360, 400, 1280):
            with self.subTest(larghezza=w):
                pg = self.apri(w=w)
                for v in ("15m", "1h"):
                    self.scegli(pg, v)
                    r = pg.evaluate(EtichetteReali.SOVRAPPOSTE)
                    self.assertEqual(r["o"], [])
                self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
                g = pg.evaluate("""(() => { const g = document.getElementById('gxTf'), b = [...g.querySelectorAll('button')].map(x => x.getBoundingClientRect()),
                  l = document.getElementById('gxLast').getBoundingClientRect(), c = document.getElementById('gxCard').getBoundingClientRect();
                  return { over: g.scrollWidth - g.clientWidth, righe: new Set(b.map(x => Math.round(x.top))).size, dentro: l.right <= c.right,
                    stessa: Math.abs(b[0].top - l.top) < 8 }; })()""")
                self.assertEqual(g, {"over": 0, "righe": 1, "dentro": True, "stessa": True})
                self.assertEqual(self.err, [])
                pg.close()


if __name__ == "__main__":
    unittest.main()
