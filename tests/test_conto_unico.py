"""Conto unico sulla carta (radar/conto_unico.py, research/conto_unico/REGOLE.md): avvio, somma delle parti, opzione, passato mai riscritto,
dati mancanti, e la scheda in Posizioni."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import conto_unico as C

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
NOW = datetime(2026, 12, 23, 0, 5, tzinfo=timezone.utc)


def sim(rend, trades=(), aperta=None, da="2026-12-20"):
    ix = pd.date_range(da, periods=len(rend) + 1)
    e = [10000.0]
    for r in rend:
        e.append(e[-1] * (1 + r))
    return {"equity": pd.Series(e, ix), "trades": list(trades), "open": aperta, "pending": None}


SHORT = {"side": "short", "entry": "2026-11-16", "entry_px": 65285.7}


def trx(fino, cap=10064.0, ops=()):
    return {"dati_fino": fino, "capitale_ora": cap, "operazioni": list(ops), "stato": {"lato": "short"}}


def opz(**k):
    return {"chiave": "2026-12-27|long", "entra": "2026-12-28", "stato": "aperta", "tipo": "call", "strike": 50000.0, "capitale": 30000.0, "quota": 0.05,
            "spesa": 1500.0, "scadenza": "2027-01-29", **k}


VECCHIA = {"chiave": "2026-11-15|short", "entra": "2026-11-16", "stato": "scaduta", "tipo": "put", "strike": 65000.0, "capitale": 30000.0, "quota": 0.05,
           "spesa": 1480.94, "incasso": 9819.56, "chiusa": "2026-12-11", "scadenza": "2026-12-11"}


class Conto(unittest.TestCase):
    def test_avvio_diecimila(self):
        r = C._vuoto()
        self.assertAlmostEqual(C._totale(r), 10000.0)
        self.assertAlmostEqual(sum(C.PESI.values()), 1.0)

    def test_un_giorno_a_mano(self):
        r = C._vuoto()
        self.assertTrue(C.avanza(r, sim([.5, .02], aperta=SHORT), sim([.5, -.01], aperta=SHORT), trx("2026-12-22", 10064 * 1.03), [VECCHIA], None))
        att = 10000 * (5 / 12 * (.95 * 1.02 + .05) + 5 / 12 * .99 + 1 / 6 * 1.03)   # il +50% del 21/12 è prima dell'avvio: non conta
        self.assertAlmostEqual(C._totale(r), att, 6)
        self.assertEqual(r["righe"][-1], ["2026-12-22", round(att, 2), round(5000 * 1.02 + 5000 * .99, 2)])
        self.assertEqual((r["opz_viste"], r["movimenti"]), ([], []))                 # opzione dell'11/12 finita prima dell'avvio

    def test_stesso_giorno_nessuna_riga(self):
        r = C._vuoto(); a = (sim([0, .02]), sim([0, 0]), trx("2026-12-22"), [], None)
        self.assertTrue(C.avanza(r, *a)); prima = copy.deepcopy(r)
        self.assertFalse(C.avanza(r, *a))
        self.assertEqual(r, prima)

    def test_passato_mai_riscritto(self):
        r = C._vuoto()
        C.avanza(r, sim([0, .02]), sim([0, 0]), trx("2026-12-22"), [], None); riga = list(r["righe"][1])
        C.avanza(r, sim([0, -.30, .01]), sim([0, 0, 0]), trx("2026-12-23"), [], None)   # dati del 22 riscritti dopo
        self.assertEqual(r["righe"][1], riga)
        self.assertAlmostEqual(r["w32_btc"], 5000 * 1.02 * 1.01, 6)

    def test_dato_mancante_conto_fermo(self):
        r = C._vuoto()
        self.assertFalse(C.avanza(r, sim([0, .02]), sim([0, .02]), trx("2026-12-21"), [], None))
        self.assertTrue(C.avanza(r, sim([0, .02, .01]), sim([0, 0, 0]), trx("2026-12-23"), [], None))    # il giorno saltato rientra
        self.assertEqual([x[0] for x in r["righe"]], ["2026-12-21", "2026-12-23"])
        self.assertAlmostEqual(r["w32_btc"], 5000 * 1.02 * 1.01, 6)

    def test_opzione_ciclo_completo(self):
        """Ingresso il 28/12: premio 5% del conto BTC, valore dal registro, incasso alla scadenza, W3.2 con quota ferma fino all'ingresso dopo."""
        r = C._vuoto(); lungo = {"side": "long", "entry": "2026-12-28", "entry_px": 48000.0}
        q = 10000 * 5 / 12; rd = [0] * 9                                              # 20/12 → 29/12, prezzi fermi
        C.avanza(r, sim(rd[:7]), sim(rd[:7]), trx("2026-12-27"), [VECCHIA], None)
        C.avanza(r, sim(rd[:8], aperta=lungo), sim(rd[:8]), trx("2026-12-28"), [VECCHIA, opz()], {"chiave": "2026-12-27|long", "valore": 3000.0})
        self.assertAlmostEqual(r["opzione"]["spesa"], q * .05, 6)
        self.assertAlmostEqual(C._totale(r), 10000 + q * .05, 6)                      # premio raddoppiato
        self.assertAlmostEqual(r["btc_w3"], q * .95, 6)
        C.avanza(r, sim(rd, aperta=lungo), sim(rd), trx("2026-12-29"), [VECCHIA, opz(stato="scaduta", chiusa="2026-12-29", incasso=6000.0)], None)
        self.assertIsNone(r["opzione"])
        self.assertAlmostEqual(r["opz_utile"], q * .05 * 3, 6)
        self.assertAlmostEqual(r["btc_w3"], q * .95, 6)                               # l'utile resta fermo fino al prossimo ingresso
        self.assertAlmostEqual(C._totale(r), 10000 + q * .15, 6)
        self.assertEqual([m["t"] for m in r["movimenti"]], ["compra Call $50.000", "apre long", "scade Call $50.000"])

    def test_inversione_opzione_vecchia_e_nuova_lo_stesso_giorno(self):
        """W3.2 esce e rientra lunedì: l'opzione vecchia si vende, la nuova si compra sul conto aggiornato, nulla si perde."""
        r = C._vuoto(); q = 10000 * 5 / 12; rd = [0] * 15
        a, b = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}, {"side": "short", "entry": "2027-01-04", "entry_px": 1.0}
        C.avanza(r, sim(rd[:8], aperta=a), sim(rd[:8]), trx("2026-12-28"), [opz()], None)
        o1 = opz(stato="venduta", chiusa="2027-01-04", incasso=750.0); o2 = opz(chiave="2027-01-03|short", entra="2027-01-04", tipo="put")
        C.avanza(r, sim(rd, [dict(a, exit="2027-01-04", exit_px=1.0, pnl=0.0)], b), sim(rd), trx("2027-01-04"), [o1, o2], None)
        tot = q - q * .05 / 2
        self.assertAlmostEqual(C._btc(r), tot, 6)
        self.assertAlmostEqual(r["btc_w3"], tot * .95, 6)
        self.assertAlmostEqual(r["opzione"]["spesa"], tot * .05, 6)
        self.assertEqual(r["opzione"]["chiave"], "2027-01-03|short")

    def test_mai_due_opzioni_insieme(self):
        """Vendita della vecchia non ancora registrata (OKX fermo): la nuova aspetta e il valore della vecchia non si perde."""
        r = C._vuoto(); rd = [0] * 16; a, b = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}, {"side": "short", "entry": "2027-01-04", "entry_px": 1.0}
        o2 = opz(chiave="2027-01-03|short", entra="2027-01-04", tipo="put"); ch = [dict(a, exit="2027-01-04", exit_px=1.0, pnl=0.0)]
        C.avanza(r, sim(rd[:8], aperta=a), sim(rd[:8]), trx("2026-12-28"), [opz()], None)
        C.avanza(r, sim(rd[:15], ch, b), sim(rd[:15]), trx("2027-01-04"), [opz(), o2], None)
        self.assertEqual(r["opzione"]["chiave"], "2026-12-27|long"); self.assertAlmostEqual(C._totale(r), 10000.0, 6)
        C.avanza(r, sim(rd, ch, b), sim(rd), trx("2027-01-05"), [opz(stato="venduta", chiusa="2027-01-05", incasso=1500.0), o2], None)
        self.assertEqual(r["opzione"]["chiave"], "2027-01-03|short"); self.assertAlmostEqual(C._totale(r), 10000.0, 6)

    def test_opzione_registrata_in_ritardo(self):
        r = C._vuoto(); lungo = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}; rd = [0] * 9
        C.avanza(r, sim(rd[:8], aperta=lungo), sim(rd[:8]), trx("2026-12-28"), [], None)
        self.assertIsNone(r["opzione"])
        C.avanza(r, sim(rd, aperta=lungo), sim(rd), trx("2026-12-29"), [opz()], None)
        self.assertAlmostEqual(C._totale(r), 10000.0, 6)
        self.assertAlmostEqual(r["opzione"]["spesa"], 10000 * 5 / 12 * .05, 6)

    def test_come_lo_studio(self):
        """Stesso conto BTC di research/w32_unita/wu.conto_opzioni, giorno per giorno."""
        r = C._vuoto(); q = 10000 * 5 / 12; rd = [0, .01, -.02, .03, 0, .01, .02, .04, -.05, .02, .01, .03]
        t1 = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}
        for n in range(2, len(rd) + 1):
            d = str((pd.Timestamp("2026-12-20") + pd.Timedelta(days=n)).date())
            reg = [] if d < "2026-12-28" else [opz()] if d < "2026-12-30" else [opz(stato="scaduta", chiusa="2026-12-30", incasso=4500.0)]
            C.avanza(r, sim(rd[:n], aperta=t1 if d >= "2026-12-28" else None), sim([0] * n), trx(d), reg, None)
        w, fermo = .95, .05
        for i, x in enumerate(rd[1:], 1):
            if i == 7: s = w + fermo; w, fermo = .95 * s, 0.05 * s * 3                 # 28/12: ingresso; premio che rende 3 volte
            w *= 1 + x
        self.assertAlmostEqual(C._btc(r), q * (w + fermo), 6)

    def test_sezione(self):
        r = C._vuoto(); sb, se, t = sim([0, .02], aperta=SHORT), sim([0, .02], aperta=SHORT), trx("2026-12-22")
        C.avanza(r, sb, se, t, [VECCHIA], None); b = C.build(r, NOW)
        self.assertEqual([p["n"] for p in b["parti"]], ["BTC", "Opzioni su BTC", "ETH", "TRX"])
        self.assertAlmostEqual(sum(p["ris"] for p in b["parti"]), b["ris"], 1)
        self.assertEqual((b["parti"][0]["verso"], b["parti"][3]["verso"], b["ritardo"], b["rivedere"]), ("short", "short", False, False))
        self.assertEqual(b["valutazioni"][0]["data"], "2027-05-31")
        self.assertEqual({"finale", "calo", "w32_finale", "w32_calo"} - set(b["rif"]), set())


class Giro(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); self.addCleanup(self.t.cleanup)
        (self.d / "trx_carta.json").write_text(json.dumps(trx("2026-12-22"))); (self.d / "opzioni_carta.json").write_text(json.dumps([VECCHIA]))

    def giro(self, *a):
        with mock.patch.object(C.W, "simulate", side_effect=[sim([0, .02]), sim([0, .01])]): return C.giro("b", *(a or ("e",)), self.d, NOW)

    def test_scrive_e_rilegge(self):
        a = self.giro(); prima = (self.d / C.FILE).read_bytes(); b = self.giro()
        self.assertEqual(a["valore"], b["valore"]); self.assertEqual((self.d / C.FILE).read_bytes(), prima)

    def test_eth_mancante_resta_l_ultimo_stato(self):
        self.assertIsNone(C.giro("b", None, self.d, NOW)); self.assertFalse((self.d / C.FILE).exists())
        a = self.giro(); prima = (self.d / C.FILE).read_bytes()
        self.assertEqual(C.giro("b", None, self.d, NOW), json.loads(json.dumps(a))); self.assertEqual((self.d / C.FILE).read_bytes(), prima)

    def test_file_rotto_non_riparte(self):
        (self.d / C.FILE).write_text("{rotto")
        with self.assertRaises(ValueError): self.giro()
        self.assertEqual((self.d / C.FILE).read_text(), "{rotto")

    def test_agganciato_dopo_opzioni_e_trx(self):
        s = (ROOT / "radar" / "cli.py").read_text(); i = s.index('report["conto_unico"]')
        self.assertGreater(i, s.index('report["trx_carta"]')); self.assertGreater(i, s.index('report["opzioni"]'))


class Pagina(unittest.TestCase):
    def test_scheda_in_posizioni(self):
        v = T[T.index('<div class="view" id="v-posizioni"'):T.index('<div class="view" id="v-opzioni"')]
        self.assertIn('id="cuCard"', v); self.assertIn("Sulla carta", T[T.index("function renderConto"):T.index("function renderConto") + 6000])


def esempio():
    """Conto dopo 40 giorni con un'opzione aperta e una chiusa: importi inventati, solo per la pagina."""
    r = C._vuoto() | {"versi": {"btc": "long", "eth": "short", "trx": None}}
    r["righe"] += [[str((pd.Timestamp("2026-12-21") + pd.Timedelta(days=i)).date()), 10000 + 18.6 * i * (1 if i < 20 else .8), 10000 + 9.0 * i] for i in range(1, 41)]
    r["righe"][-1][1] = 10594.9
    r.update(fino="2027-01-30", btc_w3=4300.0, btc_cassa=20.0, eth=4400.0, trx=1610.5, opz_utile=310.0,
             opzione={"chiave": "x", "nome": "Call $50.000", "scala": 1, "spesa": 208.0, "valore": 264.4, "scadenza": "2027-02-26"},
             movimenti=[{"d": "2026-12-28", "c": "BTC", "t": "chiude short", "px": 47000.0, "pct": 21.3}, {"d": "2026-12-28", "c": "Opzione", "t": "compra Call $50.000", "usd": -208.0},
                        {"d": "2027-01-11", "c": "TRX", "t": "chiude short", "px": 0.2911, "pct": -4.1}, {"d": "2027-01-29", "c": "Opzione", "t": "scade Put $48.000", "ris": 310.0}])
    return C.build(r, datetime(2027, 1, 31, 0, 5, tzinfo=timezone.utc))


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
        zero = C.build(C._vuoto() | {"versi": {"btc": "short", "eth": "short", "trx": "short"}}, NOW)
        for nome, x in (("pieno", esempio()), ("zero", zero), ("assente", None)):
            rep = json.loads(json.dumps(REPORT))
            if x: rep["conto_unico"] = x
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
            for x in ("$10.595", "Solo W3.2", "Call $50.000, scadenza 26/02", "fuori dal mercato", "nessun ordine viene inviato"): self.assertIn(x, t)
            self.assertEqual(pg.locator("#cuCard .kLn").count(), 1)
            self.assertEqual(*pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]"))
            pg.click("#cuM"); pg.wait_for_selector("#sheetB .opRules"); t = pg.inner_text("#sheetB")
            for x in ("chiude short", "+21,3%", "$146.015", "$72.236", "31/05/2027"): self.assertIn(x, t)
            self.assertEqual(er, []); pg.close()

    def test_giorno_zero_e_assente(self):
        pg, er = self.apri("zero", 400); t = pg.inner_text("#cuCard")
        self.assertIn("parte da $10.000", t); self.assertIn("nessuna aperta", t); self.assertEqual(pg.locator("#cuCard .kLn").count(), 0); pg.close()
        pg, er2 = self.apri("assente", 400); self.assertFalse(pg.is_visible("#cuCard")); self.assertEqual(er + er2, []); pg.close()


if __name__ == "__main__":
    unittest.main()
