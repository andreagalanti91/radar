"""Scanner · "Monete in posizione" (#scPos, variante 1 a righe scelta dall'utente il 27/11/2026; anteprima in
stato/ux-varianti/scanner): riepilogo long/short con risultato medio dall'ingresso, righe espandibili con il perché del verso
(semafori), avviso "segnale non verificato" per le monete senza storia sufficiente, filtro e ordinamento. Lo scanner pubblica in
cond anche fund7 e dist (stesse formule di weekly_bars) così il semaforo Funding/distribuzione non resta grigio."""
import functools
import http.server
import json
import tempfile
import threading
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

from radar import scanner as SC
from radar import weekly as W

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()


def cond(regime, flow=0.5, fund7=0.0001, dist=None, px=1, ema=1):
    c = {"px_sma": px, "ema20": px, "sma_dn": px < 0, "ema21": ema, "flow": flow, "f1": True, "macd": False, "eta": 3,
         "regime": regime, "c_long": False, "c_short": False, "dsma": 12.0 * px}
    if fund7 is not None:
        c["fund7"] = fund7
        c["dist"] = dist or {"long": False, "short": False}
    return c


def riga(t, lato, rk, mv=None, cl="valutabile", **kw):
    r = {"t": t, "n": t.title(), "cl": cl, "rk": rk, "bg": True, "ok": True, "q": None, "lato": lato, "evento": None,
         "btc": "stesso", "ult": 2.0}
    if mv is not None:
        r.update(ing="2026-11-02", sig="2026-11-01", sett=3, px_in=1.8, trail=1.5 if lato == "long" else 2.6, mv=mv,
                 du=25.0 if lato == "long" else 30.0)
    r.update(kw)
    return r


RIGHE = [
    riga("BTC", "short", 1, mv=6.0, btc=None, cond=cond("short", flow=-0.4, px=-1, ema=-1)),
    riga("AAA", "long", 10, mv=10.0, cond=cond("long"), lev_max=6.2, d_stop_in=16.7, btc_sig="opposto", top100=True),
    riga("BBB", "long", 20, mv=20.0, cl="breve", cond=cond("long", flow=-0.3, fund7=None), lev_max=1.5, d_stop_in=58.0, top100=False),
    riga("CCC", "short", 5, mv=-5.0, btc="opposto", cond=cond("short", flow=-0.2, fund7=-0.0005, px=-1, ema=-1), lev_max=3.4,
         d_stop_in=26.4, btc_sig="stesso", top100=False),
    riga("NEW", "short", 30, evento="ingresso", sig="2026-11-22", sett=0, cond=cond("short", flow=-0.6, px=-1, ema=-1)),
    riga("FLT", "flat", 3, cond=cond("neutro")),
]
REPORT = {"date": "2026-11-25", "price": 1.0,
          "scanner": {"settimana": "2026-11-22", "calcolato": "2026-11-24T06:00", "n": len(RIGHE), "righe": RIGHE,
                      "conteggi": {"long": 2, "short": 3, "flat": 1, "nd": 0}, "nuovi": ["NEW"], "uscite": [], "btc": "short",
                      "finestra_giorni": 1000, "dati": {}}}


class Markup(unittest.TestCase):
    def test_blocco_e_codice(self):
        v = T[T.index('<div class="view" id="v-scanner"'):T.index("<!-- ============ GRAFICO")]
        self.assertIn('id="scPosB"', v)
        self.assertLess(v.index('id="scMov"'), v.index('id="scPos"'))
        self.assertLess(v.index('id="scPos"'), v.index('id="scReg"'))
        js = T[T.index("function renderScanner()"):T.index("// ---- Scommesse sulla carta")]
        self.assertNotIn("VAR", js)                       # solo la variante 1: niente ramo delle tessere
        for vecchio in ("pzGrid", "pzRow", "pzTiles", "pzOpen", "pzHd"):
            self.assertNotIn(vecchio, T)                   # vecchia lista a righe espandibili: tolta (dettaglio nel popup)
        for w in ("Non verificati", "non un segnale provato sulle altcoin", "Leva massima compatibile con lo stop",
                  "a 2x la liquidazione arriva prima dello stop", "5x non compatibile", "studio research/emergenti: a 5x il budget si azzera",
                  "Long su moneta emergente: nello studio i long hanno vinto il 29% (lezione 131)", "alla data del segnale",
                  "segnale non verificato: storia insufficiente", "Funding medio 7 giorni", "Mostra tutte", "long emergente (29%)", "leva max ",
                  "Dati tecnici", "Dove è"):
            self.assertIn(w, js)


class Condizioni(unittest.TestCase):
    def test_fund7_e_dist_come_weekly_bars(self):
        from tests.test_scanner import serie
        df = serie(drift=-1.0, seed=3, p0=50.0)                       # flusso perp negativo
        f = SC.feats(df, df, pd.DataFrame({"funding": 0.002}, index=df.index))   # funding caldo: distribuzione dei long
        w = W.weekly_bars(f)
        c = SC.condizioni(w)
        self.assertEqual(c["fund7"], round(float(w["fund7"].iloc[-1]), 6))
        self.assertEqual(c["dist"], {"long": bool(w["dist_long"].iloc[-1]), "short": bool(w["dist_short"].iloc[-1])})
        self.assertTrue(c["dist"]["long"])
        self.assertFalse(c["dist"]["short"])
        json.dumps(c)                                                 # tipi pubblicabili (niente numpy.bool_)
        st = SC.stato_moneta(f, date(2026, 11, 22))
        self.assertIn("fund7", st["cond"])
        self.assertIn("dist", st["cond"])

    def test_fund7_assente(self):
        from tests.test_scanner import serie
        df = serie(seed=2)
        w = W.weekly_bars(SC.feats(df, df, pd.DataFrame({"funding": 0.0001}, index=df.index)))
        w.loc[w.index[-1], "fund7"] = float("nan")
        c = SC.condizioni(w)
        self.assertIsNone(c["fund7"])
        self.assertEqual(c["dist"], {"long": False, "short": False})


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        from radar.dashboard import render
        cls.tmp = tempfile.TemporaryDirectory()
        render(REPORT, Path(cls.tmp.name) / "index.html")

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

    def pagina(self, w):
        pg = self.b.new_page(viewport={"width": w, "height": 900})
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1#scanner/monete", wait_until="networkidle")   # scheda Monete (21/12/2026)
        pg.wait_for_selector("#scPosB .scRowB", timeout=5000)
        return pg

    def righe(self, pg):
        return pg.eval_on_selector_all("#scPosB .scRowB", "els => els.map(e => e.dataset.t)")

    def apri(self, pg, t):   # dettaglio della moneta nel popup unico (#sheet)
        pg.click(f"#scPosB .scRowB[data-t={t}]")
        pg.wait_for_selector("#sheet[open] .scCoin", timeout=3000)
        return pg.inner_text("#sheetB")

    def chiudi(self, pg):
        pg.keyboard.press("Escape")
        pg.wait_for_function("!document.querySelector('#sheet[open]')", timeout=3000)

    def test_riepilogo_semafori_avviso(self):
        pg = self.pagina(400)
        pg.click("#scTb-mercato")                                     # riepilogo nella scheda Mercato (22/12/2026)
        s = " ".join(pg.inner_text("#scSum").split())
        self.assertIn("Long 2", s)
        self.assertIn("+15,0%", s)                                    # media dei long aperti (10 e 20)
        self.assertIn("Short 3", s)                                 # BTC e CCC aperti, NEW nuovo
        self.assertIn("+1 nuovo", s)
        self.assertIn("+0,5%", s)                                     # media degli short aperti (6 e −5)
        self.assertIn("Flat 1", s)
        self.assertIn("Con BTC 3/5", s)                               # AAA opposto al segnale; CCC stesso al segnale; BBB, NEW stesso oggi
        self.assertIn("Non verificati 1", s)
        self.assertEqual(pg.eval_on_selector_all("#scSum .scStack i", "els => els.length"), 3)   # long, short, flat (nessun dato insufficiente)
        self.assertIn("Long e short si equivalgono: 2 e 3.", s)          # la risposta in una frase (prevale un verso da 1,5 volte)
        self.assertIn("Entrate · uscite 1 · 0", s)
        pg.evaluate("location.hash = '#scanner/monete'"); pg.wait_for_selector("#scPosB .scRowB")
        self.assertEqual(self.righe(pg)[-1], "FLT")                     # lista unica: anche le monete senza posizione, in fondo
        self.assertIn("nessuna posizione", pg.inner_text("#scPosB .scRowB[data-t=FLT]"))
        # avvertenze sempre in vista
        self.assertIn("non è un segnale per mettere capitale", pg.inner_text("#scWarn"))
        self.assertIn("non un segnale provato sulle altcoin", pg.inner_text("#scPosB .pzOnesta"))
        self.assertIn("Solo carta · nessun ordine", pg.inner_text("#scReg"))
        # moneta con storia breve: "!" e avvisi nella riga chiusa, dettaglio nel popup
        self.assertEqual(pg.eval_on_selector_all("#scPosB .scRowB .pzDot", "els => els.map(e => e.closest('.scRowB').dataset.t)"), ["BBB"])
        row = pg.inner_text("#scPosB .scRowB[data-t=BBB]")
        for w in ("non verificato", "long emergente (29%)", "leva max 1,5x"):
            self.assertIn(w, row)
        self.assertEqual(pg.eval_on_selector_all("#scPosB .scRowB.lev", "els => els.map(e => e.dataset.t)"), ["BBB"])   # badge leva solo se lev_max < 2
        bbb = self.apri(pg, "BBB")
        self.assertEqual(pg.inner_text("#sheetT"), "BBB · long")
        self.assertIn("segnale non verificato: storia insufficiente", bbb)
        sem = pg.eval_on_selector_all("#sheetB .pzSem li", "els => els.map(e => e.className)")
        self.assertEqual(sem, ["ok", "ok", "wa", "nd", "ok"])         # flusso contrario = neutro, funding assente = dato assente
        self.chiudi(pg)
        self.assertNotIn("non verificato", self.apri(pg, "AAA"))
        self.chiudi(pg)
        self.apri(pg, "CCC")                                          # funding presente: semaforo acceso, testo del funding medio
        sem = pg.eval_on_selector_all("#sheetB .pzSem li", "els => els.map(e => e.className)")
        self.assertEqual(sem[3], "ok")
        self.assertIn("Funding medio 7 giorni −0,050% al giorno", pg.text_content("#sheetB .pzSem"))
        self.chiudi(pg)
        self.assertEqual(self.errs, [])
        sw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertEqual(sw[0], sw[1])
        pg.close()

    def test_leva_emergente_btc_al_segnale(self):
        pg = self.pagina(400)
        txt = {}
        for t in ("BBB", "AAA", "CCC", "BTC"):
            txt[t] = self.apri(pg, t)
            if t == "BBB":
                self.assertEqual(pg.eval_on_selector_all("#sheetB .pzLev .pzWarn", "els => els.length"), 1)
                first = pg.eval_on_selector("#sheetB .scCoin", "e => [...e.children].map(c => c.className)")
                self.assertLess(first.index("pzLev w"), first.index("k-sec"))   # leva massima compatibile in testa, prima di "Dove è"
            self.chiudi(pg)
        bbb, aaa, ccc, btc = txt["BBB"], txt["AAA"], txt["CCC"], txt["BTC"]
        # BBB: long fuori top 100, leva 1,5x → avviso emergente, avviso arancio 2x, 5x non compatibile
        self.assertIn("Long su moneta emergente: nello studio i long hanno vinto il 29% (lezione 131)", bbb)
        self.assertIn("Leva massima compatibile con lo stop: 1,5x (stop a 58% dall'ingresso)", bbb)   # ricontrollo R2 · L4: 1,5x = 1/(0,58 + 0,05); con lo stop al 38% a 2x la liquidazione non arriva prima
        self.assertIn("a 2x la liquidazione arriva prima dello stop", bbb)
        self.assertIn("5x non compatibile", bbb)
        # AAA: in top 100, leva 6,2x → nessun avviso, solo la nota dello studio
        self.assertNotIn("moneta emergente", aaa)
        self.assertIn("6,2x", aaa)
        self.assertNotIn("liquidazione", aaa)
        self.assertNotIn("5x non compatibile", aaa)
        self.assertIn("studio research/emergenti: a 5x il budget si azzera", aaa)
        # CCC: short fuori top 100 → niente avviso dei long; leva 3,4x → 5x non compatibile senza avviso arancio
        self.assertNotIn("moneta emergente", ccc)
        self.assertIn("5x non compatibile", ccc)
        self.assertNotIn("liquidazione", ccc)
        # rispetto a BTC: verso al segnale (btc_sig) se c'è, altrimenti quello di oggi
        def kv(t):
            self.apri(pg, t)
            v = pg.text_content("#sheetB .pzKv div:nth-child(4) dd")
            self.chiudi(pg)
            return v
        self.assertEqual(kv("AAA"), "contro BTCalla data del segnale")     # oggi "stesso", al segnale "opposto"
        self.assertEqual(kv("CCC"), "con BTC ✓alla data del segnale")      # oggi "opposto", al segnale "stesso"
        self.assertEqual(kv("NEW"), "con BTC ✓oggi")                        # btc_sig assente: ripiego sul campo btc
        self.assertNotIn("Leva massima", btc)                               # lev_max assente: nessuna sezione
        self.assertEqual(self.errs, [])
        pg.close()

    def test_distribuzione_rossa(self):
        rep = json.loads(json.dumps(REPORT))
        rep["scanner"]["righe"][1]["cond"]["dist"] = {"long": True, "short": False}
        from radar.dashboard import render
        with tempfile.TemporaryDirectory() as t:
            html = render(rep, Path(t) / "i.html").read_text()
            sc = json.loads((Path(t) / "scanner.json").read_text())
        self.assertIn('"scanner": "scanner.json?v=', html)
        self.assertEqual(sc["scanner"]["righe"][1]["cond"]["dist"], {"long": True, "short": False})
        js = T[T.index("function renderScanner()"):T.index("// ---- Scommesse sulla carta")]
        self.assertIn('const dist = c.dist ? !!c.dist[r.lato]', js)   # usa il campo dello scanner quando c'è
        self.assertIn('c: dist ? "no" : "ok"', js)

    def test_filtro_e_ordinamento(self):
        pg = self.pagina(1280)
        self.assertEqual(self.righe(pg), ["BTC", "BBB", "AAA", "CCC", "NEW", "FLT"])   # BTC in cima, poi risultato decrescente; nuovi e flat in fondo
        pg.click("#pzF button[data-v=long]")
        self.assertEqual(self.righe(pg), ["BBB", "AAA"])
        pg.click("#pzF button[data-v=short]")
        self.assertEqual(self.righe(pg), ["BTC", "CCC", "NEW"])
        pg.select_option("#pzO", "cap")
        self.assertEqual(self.righe(pg), ["BTC", "CCC", "NEW"])
        pg.click("#pzF button[data-v=tutte]")
        self.assertEqual(self.righe(pg), ["BTC", "FLT", "CCC", "AAA", "BBB", "NEW"])   # per capitalizzazione
        self.assertEqual(pg.eval_on_selector("#pzO", "e => e.value"), "cap")
        pg.click("#pzF button[data-v=flat]")
        self.assertEqual(self.righe(pg), ["FLT"])
        pg.click("#pzF button[data-v=btc]")
        self.assertEqual(self.righe(pg), ["CCC", "BBB", "NEW"])                 # verso di BTC al segnale (AAA opposto), BTC escluso
        self.assertEqual(pg.inner_text("#pzF button[data-v=btc] small"), "3")    # conteggio sulla pillola
        pg.click("#pzF button[data-v=tutte]")
        pg.select_option("#pzO", "stop")
        self.assertEqual(self.righe(pg), ["BTC", "AAA", "BBB", "CCC", "NEW", "FLT"])   # uscita più vicina: stop al 25% prima del 30%
        pg.fill("#scQ", "fl")
        self.assertEqual(self.righe(pg), ["FLT"])                               # ricerca per sigla o nome
        pg.fill("#scQ", "zzz")
        self.assertEqual(self.righe(pg), [])
        self.assertIn("Nessuna moneta per «zzz»", pg.inner_text("#scPosB"))
        pg.click("#scPosB [data-reset]")
        self.assertEqual(len(self.righe(pg)), 6)
        self.assertEqual(self.errs, [])
        pg.close()

    def test_preferite_in_cima(self):
        pg = self.pagina(400)
        pg.evaluate("localStorage.removeItem('radar.scanner.preferite')")
        self.assertEqual(self.righe(pg)[:2], ["BTC", "BBB"])
        self.apri(pg, "AAA")
        pg.click("#sheetB .star[data-star=AAA]")                       # stella dentro il popup della moneta
        self.assertEqual(pg.get_attribute("#sheetB .star[data-star=AAA]", "aria-pressed"), "true")
        self.assertEqual(self.righe(pg)[:2], ["BTC", "AAA"])            # lista ridisegnata: la preferita sale in cima
        self.assertIn("in cima: btc, eth e preferite", pg.inner_text("#scPosB").lower())
        self.assertIn("★", pg.inner_text("#scPosB .scRowB[data-t=AAA]"))
        pg.click("#sheetB .star[data-star=AAA]")                       # tolta dalle preferite
        self.chiudi(pg)
        self.assertEqual(self.righe(pg)[:2], ["BTC", "BBB"])
        pg.click("#pzF button[data-v=pref]")
        self.assertEqual(self.righe(pg), [])
        self.assertIn("Nessuna moneta con questo filtro", pg.inner_text("#scPosB"))
        sw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertEqual(sw[0], sw[1])
        self.assertEqual(self.errs, [])
        pg.close()


if __name__ == "__main__":
    unittest.main()
