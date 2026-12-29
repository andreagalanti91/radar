"""Registro dei segnali dello scanner, solo in % (radar/scanner_segnali.py, richiesta dell'utente del 14/12/2026: «Toglierei tutti i
capitali, andrei solo a %. Fai un registro con tutti i segnali che mi hai dato»). Coperti: registro dal vivo ricostruito da una
storia finta di scanner.json (posizioni già aperte, ingressi, uscite col prezzo del motore o stimate, dati mancanti), rendimenti del
paniere a pesi uguali per settimana, mese e anno con casi fatti a mano, BTC di confronto, storico ricostruito separato e marcato,
uscita provvisoria del trade precedente non mostrata sulla posizione nuova (ATOM, 14/12), nessun $ di capitale nella pagina."""
import copy
import functools
import http.server
import json
import re
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from radar import dashboard
from radar import scanner_segnali as SG

UTC = timezone.utc


def riga(t, lato, ult, **kw):
    return dict({"t": t, "lato": lato, "ult": ult}, **kw)


def sett(dom, righe, btc, **kw):
    return dict({"settimana": dom, "calcolato": dom + "T00:06+00:00", "provvisorio": False,
                 "righe": [riga("BTC", "flat", btc)] + righe}, **kw)


# storia finta: 3 settimane dal 29/11
#  A long già aperta (ingresso 02/11 a 80), chiusa all'apertura del lunedì 14/12 per EMA 21 (prezzo stimato = chiusura del 13/12)
#  B short nuova il 29/11 (ingresso 30/11 a 50, apertura vera), aperta
#  C long nuova il 29/11 senza apertura (stimata con la chiusura 20), corretta a 21 la settimana dopo; stop in settimana il 10/12 a 18
#  D short già aperta, senza dati il 06/12 (resta aperta, prezzo fermo), dati di nuovo il 13/12
STORIA = [
    sett("2026-11-29", [riga("A", "long", 100, ing="2026-11-02", px_in=80, trail=90),
                        riga("B", "short", 50, evento="ingresso", sig="2026-11-29", px_in=50, px_fonte="apertura lunedì", trail=60),
                        riga("C", "long", 20, evento="ingresso", sig="2026-11-29"),
                        riga("D", "short", 10, ing="2026-10-05", px_in=12, trail=11)], 50000),
    sett("2026-12-06", [riga("A", "long", 110, ing="2026-11-02", px_in=80, trail=95),
                        riga("B", "short", 45, ing="2026-11-30", px_in=50, trail=55),
                        riga("C", "long", 22, ing="2026-11-30", px_in=21, trail=18),
                        {"t": "D", "lato": None}], 55000),
    sett("2026-12-13", [riga("A", "flat", 99, ing="2026-11-02", px_in=80, evento="uscita", da="long", motivo="oltre la EMA 21"),
                        riga("B", "short", 40, ing="2026-11-30", px_in=50, trail=48),
                        riga("C", "flat", 17, ing="2026-11-30", px_in=21, evento="uscita", da="long", uscita="2026-12-10", px_out=18, motivo="trailing"),
                        riga("D", "short", 9, ing="2026-10-05", px_in=12, trail=10)], 49500),
]


def ist(storia=STORIA):
    doc = SG.vuoto()
    for s in storia:
        SG.registra(doc, s)
    return doc


class TestRegistroVivo(unittest.TestCase):
    def test_operazioni_dalla_storia(self):
        ops = {o["t"]: o for o in SG.registro_vivo(ist()["vivo"]["istantanee"])}
        self.assertEqual(set(ops), {"A", "B", "C", "D"})                       # BTC flat: nessuna operazione
        a, b, c, d = ops["A"], ops["B"], ops["C"], ops["D"]
        self.assertTrue(a["pre"] and d["pre"])                                 # già aperte al primo scanner, prezzo originale
        self.assertEqual((a["px_in"], a["ing"]), (80, "2026-11-02"))
        self.assertEqual((a["usc"], a["px_out"], a["stimato"], a["motivo"]), ("2026-12-14", 99, True, "oltre la EMA 21"))
        self.assertEqual((b["ing"], b["px_in"], b.get("px_in_stimato")), ("2026-11-30", 50, None))
        self.assertNotIn("usc", b)
        self.assertEqual((c["px_in"], c.get("px_in_stimato")), (21, None))    # stimato 20, corretto con px_in della riga
        self.assertEqual((c["usc"], c["px_out"], c["stimato"], c["motivo"]), ("2026-12-10", 18, False, "trailing"))  # prezzo del motore
        self.assertEqual(d["marks"], {"2026-11-29": 10, "2026-12-13": 9})      # 06/12 senza dati: prezzo fermo
        self.assertNotIn("usc", d)

    def test_istantanee_idempotenti_e_sostituite(self):
        doc = ist()
        self.assertFalse(SG.registra(doc, STORIA[-1]))                        # stessa settimana, stesso risultato: niente
        self.assertFalse(SG.registra(doc, STORIA[0]))                         # settimana vecchia: niente
        self.assertFalse(SG.registra(doc, sett("2026-11-22", [], 1)))         # prima del registro dal vivo
        self.assertFalse(SG.registra(doc, dict(STORIA[-1], dati={"ritardo": True})))
        nuova = copy.deepcopy(STORIA[-1])
        nuova["provvisorio"] = True
        self.assertTrue(SG.registra(doc, nuova))                              # provvisorio -> definitivo (o viceversa): sostituita
        self.assertEqual(len(doc["vivo"]["istantanee"]), 3)

    def test_uscita_del_motore_sostituisce_la_stima(self):
        V = ist()["vivo"]
        ops = {o["t"]: o for o in SG.registro_vivo(V["istantanee"], {"A|long|2026-11-02": {"usc": "2026-12-14", "px_out": 98.9, "motivo": "oltre la EMA 21"}})}
        self.assertEqual((ops["A"]["px_out"], ops["A"]["stimato"]), (98.9, False))

    def test_stop_non_riportato_stimato_al_livello_dello_stop(self):
        # short con stop a 0,0695; la domenica dopo la moneta ha un segnale long nuovo e chiude a 0,0750: lo stop è scattato
        st = [sett("2026-11-29", [riga("S", "short", 0.03, ing="2026-11-09", px_in=0.037, trail=0.0695)], 1),
              sett("2026-12-06", [riga("S", "long", 0.075, evento="ingresso", sig="2026-12-06")], 1)]
        o = next(o for o in SG.registro_vivo(ist(st)["vivo"]["istantanee"]) if o["lato"] == "short")
        self.assertEqual((o["px_out"], o["stimato"], o["motivo"]), (0.0695, True, "stop mobile (stimato)"))


class TestPaniere(unittest.TestCase):
    def test_settimane_a_mano(self):
        V = SG.riepilogo_vivo(ist()["vivo"]["istantanee"])
        S = {w["p"]: w for w in V["settimane"]}
        # settimana al 06/12: A 100->110 (+10), B short 50->45 (+10), C 21->22 (+4,7619), D senza dati (0) -> media 6,1905
        w1 = (10 + 10 + (22 / 21 - 1) * 100 + 0) / 4
        self.assertAlmostEqual(S["2026-12-06"]["b"], round(w1, 2))
        self.assertEqual(S["2026-12-06"]["n"], 4)
        # settimana al 13/12: A 110->99 (−10, uscita del lunedì nella domenica che la decide), B 45->40 (+11,11),
        # C 22->18 (−18,18, stop in settimana), D short 10->9 (+10) -> media
        w2 = (-10 + (1 - 40 / 45) * 100 + (18 / 22 - 1) * 100 + 10) / 4
        self.assertAlmostEqual(S["2026-12-13"]["b"], round(w2, 2))
        # solo chiuse al 13/12: A dal 29/11 (già aperta: 100->99 = −1) e C dall'ingresso (21->18 = −14,29)
        self.assertAlmostEqual(S["2026-12-13"]["a"], round((-1 + (18 / 21 - 1) * 100) / 2, 2))
        self.assertEqual(S["2026-12-13"]["na"], 2)
        self.assertIsNone(S["2026-12-06"]["a"])
        # BTC buy & hold sulle stesse settimane
        self.assertAlmostEqual(S["2026-12-06"]["btc"], 10.0)
        self.assertAlmostEqual(S["2026-12-13"]["btc"], -10.0)
        # mese e dall'inizio: settimane composte; BTC +10% poi −10% = −1%
        M = V["mesi"][0]
        self.assertEqual((M["p"], M["sett"]), ("2026-12", 2))
        self.assertAlmostEqual(M["b"], round(((1 + w1 / 100) * (1 + w2 / 100) - 1) * 100, 2))
        self.assertAlmostEqual(M["btc"], -1.0)
        self.assertEqual(V["anni"][0]["p"], "2026")
        self.assertAlmostEqual(V["totale"]["b"], M["b"])
        self.assertAlmostEqual(V["totale"]["btc"], -1.0)
        self.assertAlmostEqual(V["totale"]["btc_dd"], -10.0)
        self.assertEqual(V["curva"][0], {"s": "2026-11-29", "b": 100.0, "btc": 100.0})
        # risultati delle operazioni dal prezzo d'ingresso originale; la già aperta anche dal 29/11
        ops = {o["t"]: o for o in V["operazioni"]}
        self.assertAlmostEqual(ops["A"]["rend"], round((99 / 80 - 1) * 100, 2))
        self.assertAlmostEqual(ops["A"]["rend_dal"], -1.0)
        self.assertAlmostEqual(ops["B"]["rend"], 20.0)                         # short 50 -> 40

    def test_mesi_e_anni_a_cavallo(self):
        # una posizione long a 100: chiusure +10% a fine dicembre, poi −50% nella prima settimana di gennaio
        ops = [{"t": "X", "lato": "long", "ing": "2025-12-15", "px_in": 100, "marks": {"2025-12-21": 100, "2025-12-28": 110, "2026-01-04": 55}}]
        P = SG.paniere(ops, ["2025-12-21", "2025-12-28", "2026-01-04", "2026-01-11"], {"2025-12-21": 1, "2025-12-28": 2, "2026-01-04": 2, "2026-01-11": 1})
        self.assertEqual([m["p"] for m in P["mesi"]], ["2025-12", "2026-01"])
        self.assertAlmostEqual(P["mesi"][0]["b"], 10.0)
        self.assertAlmostEqual(P["mesi"][1]["b"], -50.0)                     # −50% poi 0% (prezzo fermo)
        self.assertEqual([a["p"] for a in P["anni"]], ["2025", "2026"])
        self.assertAlmostEqual(P["totale"]["b"], -45.0)
        self.assertAlmostEqual(P["totale"]["dd"], -50.0)
        self.assertAlmostEqual(P["anni"][0]["btc"], 100.0)
        self.assertAlmostEqual(P["anni"][1]["btc"], -50.0)
        # settimana senza posizioni = 0%
        P = SG.paniere([], ["2026-01-04", "2026-01-11"], {})
        self.assertEqual((P["settimane"][0]["b"], P["settimane"][0]["n"]), (0.0, 0))


class TestGiroERicostruito(unittest.TestCase):
    def test_file_e_riepilogo_separati(self):
        rc = {"regole": 3, "dal": "2025-11-30", "al": "2026-11-29", "n_monete": 2, "n_universo": 3, "avviso": SG.AVVISO_RICOSTRUITO.format(n=2),
              "settimane": [{"p": "2025-12-07", "b": 5.0, "btc": -1.0}], "totale": {"b": 5.0}, "operazioni": [], "mesi": [], "anni": []}
        with tempfile.TemporaryDirectory() as d:
            doc = ist()
            doc["ricostruito"] = rc
            (Path(d) / SG.FILE).write_text(json.dumps(doc))
            out = SG.giro(None, Path(d), calcola=False)
            self.assertEqual(json.loads((Path(d) / SG.FILE).read_text())["ricostruito"], rc)   # senza calcolo non si rigenera
        self.assertEqual(set(out) >= {"vivo", "ricostruito", "metodo"}, True)
        self.assertEqual(out["vivo"]["inizio"], "2026-11-29")
        self.assertNotIn("settimane", out["ricostruito"])
        self.assertEqual(out["ricostruito"]["curva"][-1], {"s": "2025-12-07", "b": 105.0, "btc": 99.0})
        self.assertIn("bias di sopravvivenza", out["ricostruito"]["avviso"])
        self.assertIn("Lezione 123", out["ricostruito"]["avviso"])
        self.assertIn("107", SG.AVVISO_RICOSTRUITO.format(n=107))
        self.assertIn("media dei rendimenti", out["metodo"])

    def test_si_rigenera_solo_se_manca_o_cambia_regole(self):
        from radar import scanner as SC
        with tempfile.TemporaryDirectory() as d, mock.patch.object(SG, "ricostruisci", return_value={"regole": SC.REGOLE, "n_monete": 1, "totale": {}}) as m:
            SG.giro(STORIA[0], Path(d), datetime(2026, 11, 30, 1, tzinfo=UTC), cache=Path(d), seed_dir=None, universo=[])
            SG.giro(STORIA[1], Path(d), datetime(2026, 12, 7, 1, tzinfo=UTC), cache=Path(d), seed_dir=None, universo=[])
            self.assertEqual(m.call_count, 1)
            doc = json.loads((Path(d) / SG.FILE).read_text())
            doc["ricostruito"]["regole"] = SC.REGOLE - 1
            (Path(d) / SG.FILE).write_text(json.dumps(doc))
            SG.giro(None, Path(d), cache=Path(d), seed_dir=None, universo=[])
            self.assertEqual(m.call_count, 2)
            self.assertEqual(len(json.loads((Path(d) / SG.FILE).read_text())["vivo"]["istantanee"]), 2)

    def test_file_reale_dal_29_11(self):
        p = Path(__file__).resolve().parents[1] / "data" / SG.FILE
        if not p.exists():
            self.skipTest("data/scanner_segnali.json assente")
        doc = json.loads(p.read_text())
        self.assertEqual(doc["vivo"]["istantanee"][0]["settimana"], "2026-11-29")
        R = SG.riepilogo(doc)
        self.assertTrue(any(o.get("pre") for o in R["vivo"]["operazioni"]))
        if R["ricostruito"]:
            self.assertEqual(R["ricostruito"]["al"], SG.INIZIO_VIVO)          # l'anno ricostruito finisce dove inizia il dal vivo


# ---------------------------------------------------------------- pagina
CAPITALE = re.compile(r"\d[\d.,]*\s?\$(?!\w)|\bunità\b|importo per posizione|Su \$10\.000|capitale \$")


class TestPagina(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from tests.test_capitale import FINTO, REPORT
        from tests.test_controllo_a import SC_COND, scanner, sc_riga
        righe = [sc_riga("BTC", 1, btc=None),
                 sc_riga("ATOM", 30, evento="ingresso", ing=None, sig="2026-12-13", px_in=0.976023, px_fonte="apertura lunedì", ult=0.976,
                         trail=1.631334, d_in=0.67141, d_stop_in=67.1, lev_max=0.8, mv=None, du=None, usc_provv=True, usc_dist="2026-12-07"),
                 sc_riga("DOT", 31, lato="flat", evento="uscita", da="short", motivo="distribuzione", ing="2026-11-09", px_in=0.862137,
                         ult=0.556, usc_provv=True, usc_dist="2026-12-14", mv=None, du=None, cond=dict(SC_COND))]
        S = scanner(righe, settimana="2026-12-13", nuovi=["ATOM"], uscite=["DOT"], importo=500.0)
        S["segnali"] = SG.riepilogo(dict(ist(), ricostruito={"regole": 3, "dal": "2025-11-30", "al": "2026-11-29", "n_monete": 2, "n_universo": 3,
                                                               "avviso": SG.AVVISO_RICOSTRUITO.format(n=2), "n": 0, "operazioni": [],
                                                               "settimane": [{"p": "2025-12-07", "b": 5.0, "btc": -1.0}],
                                                               "mesi": [{"p": "2025-12", "b": 5.0, "a": None, "na": 0, "btc": -1.0, "sett": 1}],
                                                               "anni": [{"p": "2025", "b": 5.0, "a": None, "na": 0, "btc": -1.0, "sett": 1}],
                                                               "totale": {"b": 5.0, "dd": 0.0, "btc": -1.0, "btc_dd": -1.0, "sett": 1}}))
        rep = copy.deepcopy(REPORT)
        rep["scanner"] = S
        cls.tmp = tempfile.TemporaryDirectory()
        with mock.patch.object(dashboard, "supabase_config", return_value=FINTO):
            dashboard.render(rep, Path(cls.tmp.name) / "index.html")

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

    def pagina(self, w=360, init=""):
        from tests.test_capitale import STUB
        ctx = self.b.new_context(viewport={"width": w, "height": 860})
        ctx.add_init_script(STUB)
        if init:
            ctx.add_init_script(init)
        pg = ctx.new_page()
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1#scanner")
        pg.wait_for_selector("#scSegB .scPer", state="attached")
        self.addCleanup(ctx.close)
        return pg

    def test_registro_solo_percentuali(self):
        pg = self.pagina()
        seg = pg.inner_text("#scSeg")
        self.assertIn("Registro dei segnali", seg)
        self.assertIn("già aperta al primo scanner", seg)
        self.assertIn("BTC buy & hold", seg)
        self.assertIn("Dall'inizio", seg)
        ric = pg.inner_text("#scRic")
        self.assertIn("Calcolato a posteriori con le stesse regole, non segnali dati.", ric)
        self.assertIn("bias di sopravvivenza", ric)
        self.assertIn("Lezione 123", ric)
        self.assertIn("Totale ricostruito", ric)
        for sel in ("#scEnt", "#scSeg", "#scRic", "#scReg", "#scEsp"):
            t = pg.inner_text(sel)
            self.assertIsNone(CAPITALE.search(t), (sel, CAPITALE.search(t)))
        ent = pg.inner_text("#scEnt")
        self.assertIn("−67,1%", ent)                                              # perdita allo stop in % del prezzo d'ingresso
        self.assertIn("a leva 1x lo short viene liquidato (+100%) prima dello stop", ent)
        sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertLessEqual(sw, cw)
        self.assertEqual(self.errs, [])

    def test_uscita_provvisoria_del_trade_precedente(self):
        pg = self.pagina(w=400)
        pg.evaluate("location.hash = '#scanner/monete'"); pg.wait_for_selector("#scPosB .scRowB")                                                  # lista unica delle monete
        pg.click('#scPosB .scRowB[data-t="ATOM"]')
        pg.wait_for_selector("#sheet[open]")
        self.assertNotIn("Uscita per distribuzione del 07/12", pg.inner_text("#sheetB"))   # 07/12 è prima dell'ingresso del 14/12
        pg.evaluate("closeSheet()")
        pg.click('#scPosB .scRowB[data-t="DOT"]')
        pg.wait_for_selector("#sheet[open]")
        self.assertIn("Uscita per distribuzione del 14/12 provvisoria", pg.inner_text("#sheetB"))  # riga senza posizione: resta
        self.assertEqual(self.errs, [])

    def test_come_funziona_nella_scheda_guida(self):
        pg = self.pagina()                                                        # Scanner a schede (21/12/2026): i passi nella Guida, dal pulsante «?»
        self.assertFalse(pg.is_visible("#scHow"))
        pg.click("#scInfoB")
        self.assertTrue(pg.is_visible("#scHow"))
        self.assertIn("2,5", pg.inner_text("#scHow"))
        self.assertTrue(pg.evaluate("location.hash") == "#scanner/guida")


if __name__ == "__main__":
    unittest.main()
