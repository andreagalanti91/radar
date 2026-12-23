"""W3.2 + opzioni BTC (radar/conto_opzioni.py): la strategia in uso, conto suo da 60.000 $ letto in percentuale. Il motore è di conto_unico (test là)."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import conto_opzioni as O
from radar import conto_unico as C
from tests.test_conto_unico import SHORT, VECCHIA, opz, sim

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
NOW = datetime(2026, 12, 23, 0, 5, tzinfo=timezone.utc)


class Conto(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); self.addCleanup(self.t.cleanup)
        (self.d / "opzioni_carta.json").write_text(json.dumps([VECCHIA]))

    def giro(self, rb, re_, aperta=SHORT, eth="e", pos=None):
        with mock.patch.object(O.W, "simulate", side_effect=[sim(rb, aperta=aperta), sim(re_)]): return O.giro("b", eth, self.d, NOW, pos)

    def test_parte_dall_ultimo_giorno_chiuso(self):
        b = self.giro([.5, .02], [.5, .01])                       # ciò che è successo prima non entra nel conto
        self.assertEqual((b["avvio"], b["capitale"], b["valore"], b["pct"], b["giorni"]), ("2026-12-22", 60000.0, 60000.0, 0.0, 0))
        self.assertEqual([p["n"] for p in b["parti"]], ["BTC", "Opzioni su BTC", "ETH"])

    def test_un_giorno_a_mano_in_percentuale(self):
        self.giro([.5, .02], [.5, .01]); b = self.giro([.5, .02, .10], [.5, .01, -.04])
        self.assertAlmostEqual(b["pct"], 100 * (.5 * (.95 * .10) + .5 * -.04), 2)
        self.assertAlmostEqual(b["w32_pct"], 3.0, 2); self.assertAlmostEqual(sum(p["pct"] for p in b["parti"]), b["pct"], 1)
        self.assertFalse(b["oltre"])
        c = self.giro([.5, .02, .10, -.30], [.5, .01, -.04, 0]); self.assertTrue(c["oltre"]); self.assertEqual(c["righe"][1], b["righe"][1])

    def test_opzione_al_cinque_per_cento_della_meta_btc(self):
        rd = [0] * 8; lungo = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}
        self.giro(rd[:2], rd[:2]); (self.d / "opzioni_carta.json").write_text(json.dumps([VECCHIA, opz()]))
        b = self.giro(rd, rd, lungo, pos={"chiave": "2026-12-27|long", "valore": 3000.0})
        m = next(x for x in b["movimenti"] if x["c"] == "Opzione"); self.assertEqual((m["usd"], m["pct_spesa"]), (-1500.0, 2.5))
        self.assertAlmostEqual(b["pct"], 2.5, 2)                  # premio raddoppiato

    def test_vecchia_opzione_e_dati_mancanti(self):
        self.assertIsNone(self.giro([0], [0], eth=None)); a = self.giro([0, 0], [0, 0]); prima = (self.d / O.FILE).read_bytes()
        self.assertEqual(a["movimenti"], []); self.assertEqual(self.giro([0, 0], [0, 0], eth=None)["valore"], 60000.0); self.giro([0, 0], [0, 0])
        self.assertEqual((self.d / O.FILE).read_bytes(), prima)
        (self.d / O.FILE).write_text("{rotto")
        with self.assertRaises(ValueError): self.giro([0, 0], [0, 0])

    def test_riferimento_uguale_al_confronto(self):
        S = {s["id"]: s for s in json.loads((ROOT / "radar/confronto/confronto.json").read_text())["S"]}
        for k, r in (("w32_opzioni", O.RIF["righe"][0]), ("w32", O.RIF["righe"][1])):
            m = S[k]["P"]["tutto"]; self.assertEqual((r["tot"], r["anno"], r["calo"]), (round(m[2] / 100 - 100, 1), round(m[3], 1), round(m[4], 1))); self.assertEqual(r["anni"], list(S[k]["y"].values()))


class Pagina(unittest.TestCase):
    def test_scheda_e_aggancio(self):
        v = T[T.index('<div class="view" id="v-posizioni"'):T.index('<div class="view" id="v-opzioni"')]; self.assertIn('id="cuCard"', v)
        self.assertNotIn("R.conto_unico", T); s = (ROOT / "radar" / "cli.py").read_text(); self.assertGreater(s.index('report["conto_opzioni"]'), s.index('report["opzioni"]'))


def esempio():
    """Conto dopo 40 giorni con un'opzione aperta e una chiusa: importi inventati, solo per la pagina."""
    r = O._vuoto("2026-12-22") | {"versi": {"btc": "long", "eth": None}}
    r["righe"] += [[str((pd.Timestamp("2026-12-22") + pd.Timedelta(days=i)).date()), 60000 + 111.6 * i * (1 if i < 20 else .8), 60000 + 54.0 * i] for i in range(1, 41)]
    r["righe"][-1][1] = 63569.0
    r.update(fino="2027-01-31", btc_w3=30200.0, btc_cassa=1920.0, eth=29862.6, opz_utile=1860.0,
             opzione={"chiave": "x", "nome": "Call $50.000", "scala": 1, "spesa": 1500.0, "valore": 1586.4, "scadenza": "2027-02-26"},
             movimenti=[{"d": "2026-12-28", "c": "BTC", "t": "chiude short", "px": 47000.0, "pct": 21.3}, {"d": "2026-12-28", "c": "Opzione", "t": "compra Call $50.000", "usd": -1500.0},
                        {"d": "2027-01-29", "c": "Opzione", "t": "scade Put $48.000", "ris": 1860.0}])
    return O.build(r, datetime(2027, 2, 1, 0, 5, tzinfo=timezone.utc))


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        import functools, http.server, threading
        from radar.dashboard import render
        from tests.test_scanner_posizioni import REPORT
        cls.tmp = tempfile.TemporaryDirectory(); d = Path(cls.tmp.name)
        zero = O.build(O._vuoto("2026-12-22") | {"versi": {"btc": "short", "eth": "short"}}, NOW)
        for nome, x in (("pieno", esempio()), ("zero", zero), ("assente", None)):
            rep = json.loads(json.dumps(REPORT))
            if x: rep["conto_opzioni"] = x
            (d / nome).mkdir(); render(rep, d / nome / "index.html")

        class Q(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=cls.tmp.name))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.p = sync_playwright().start(); cls.b = cls.p.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.b.close(); cls.p.stop(); cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def apri(self, nome, w):
        pg = self.b.new_page(viewport={"width": w, "height": 900}); er = []; pg.on("pageerror", lambda e: er.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/{nome}/index.html?demo=1#posizioni", wait_until="networkidle")
        if nome != "assente": pg.wait_for_selector("#cuCard:not([hidden])", timeout=5000)
        return pg, er

    def test_pieno_e_popup(self):
        for w in (400, 1280):
            pg, er = self.apri("pieno", w); t = pg.inner_text("#cuCard")
            for x in ("+5,9%", "$63.569 su $60.000", "Solo W3.2", "Call $50.000, scadenza 26/02", "fuori dal mercato", "Nessun ordine viene inviato"): self.assertIn(x, t)
            self.assertEqual(pg.locator("#cuCard .kLn").count(), 1); self.assertNotIn("+6,0%", t)   # stesso numero nel titolo e nel grafico
            self.assertEqual(*pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]"))
            pg.click("#cuM"); pg.wait_for_selector("#sheetB .opRules"); t = pg.inner_text("#sheetB")
            for x in ("chiude short", "+21,3%", "+58,9%", "−21,7%", "+1.486", "26% dei giorni", "30/06/2027"): self.assertIn(x, t)
            self.assertEqual(er, []); pg.close()

    def test_giorno_zero_e_assente(self):
        pg, er = self.apri("zero", 400); t = pg.inner_text("#cuCard")
        self.assertIn("parte il 22/12/2026 con $60.000", t); self.assertIn("nessuna aperta", t); self.assertEqual(pg.locator("#cuCard .kLn").count(), 0); pg.close()
        pg, er2 = self.apri("assente", 400); self.assertFalse(pg.is_visible("#cuCard")); self.assertEqual(er + er2, []); pg.close()


if __name__ == "__main__":
    unittest.main()
