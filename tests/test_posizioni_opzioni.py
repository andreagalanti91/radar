"""Posizioni e Opzioni pulite (03/12/2026, componenti k-; piano in stato/ux-varianti/kokonut/PIANO-pagine.md §1 e §3).

Posizioni: card di BTC ed ETH con lo stesso componente (pillole di stato visibili anche su telefono, risultato grande, traccia stop ·
ingresso · ora, due righe-semaforo sulle uscite), una sola card "Il contesto aiuta la posizione?" con tre semafori che aprono i pannelli,
popup #wkDlg in 4 sezioni, rimando di una riga alla pre-analisi in Oggi. Opzioni: 5 blocchi (cosa fare · opzione · scadenza · analisi ·
registro) con le avvertenze sempre in vista. Prova nel browser sulla pagina vera (radar.dashboard.render, ?demo=1) a 360/400/1280 px."""
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()


def view(name: str) -> str:
    i = T.index(f'<div class="view" id="v-{name}"')
    return T[i:T.index('<div class="view"', i + 10)]


def cut(a: str, b: str) -> str:
    return T[T.index(a):T.index(b)]


PUT = {"chiave": "2026-11-15|short", "verso": "short", "segnale": "2026-11-15", "entra": "2026-11-16", "capitale": 30000.0, "quota": 0.05,
       "stato": "aperta", "id": "BTC-USD_UM-261211-65000-P", "tipo": "put", "strike": 65000.0, "scadenza": "2026-12-11", "prezzo_in": 2774.64,
       "contratti": 53, "btc": 0.53, "spesa": 1480.94, "giorni": 8.0, "prezzo_ora": 8770.0, "prezzo_indicativo": False, "valore": 4648.1,
       "risultato": 3167.16, "risultato_pct": 10.56}
OPZ = {"aggiornato": "2026-12-03T08:03+00:00", "capitale": 30000, "quota_pct": 5.0, "budget": 1500, "azione": "tieni",
       "titolo": "Opzione aperta: tenere (8 giorni alla scadenza)", "testo": "Si vende quando W3.2 esce.", "posizione": PUT,
       "registro": [dict(PUT)], "regole": ["Segnale di W3.2, senza modifiche", "Long: call · short: put"],
       "storico": [{"n": 1, "verso": "long", "entra": "2018-01-08", "esce": "2018-01-16", "contratto": "BTC-26JAN18-16000-C", "giorni": 18,
                    "vol_pct": 142, "w32_pct": -25.1, "opzione_pct": -5.0}],
       "dati": {"fonte": "OKX", "aggiornati": "2026-12-03T08:03+00:00", "ritardo": False, "nota": None}}


class Struttura(unittest.TestCase):
    def test_posizioni(self):
        p = view("posizioni")
        self.assertLess(p.index('id="wkHero"'), p.index('id="ethCard"'))
        # 22/12/2026 (utente): funding e flussi, poi pre-analisi e 30 giorni; via il contesto (sta in Oggi) e il rimando
        ids = ['id="ethCard"', 'id="fsCard"', 'id="qPre"', 'id="qCone"', 'id="brSec"']
        self.assertEqual([p.index(i) for i in ids], sorted(p.index(i) for i in ids))
        for x in ('id="ctxCard"', 'id="pvCard"'):
            self.assertNotIn(x, p)
        self.assertIn('<div class="psGrid">', p)
        for x in ('id="ocSec"', 'id="dxSec"', 'id="oxSec"', 'id="wkKv"'):
            self.assertNotIn(x, p)
        # popup snellito in 4 sezioni
        d = p[p.index('<dialog class="dlg" id="wkDlg"'):p.index("</dialog>", p.index('id="wkDlg"'))]
        self.assertEqual(re.findall(r'<section class="k-sec"><h3[^>]*>([^<]+)</h3>', d), ["Perché è aperta", "Quando esce", "Condizioni d'ingresso long", "Storico"])
        self.assertIn("window.wkDlgOpen = (X, tag, live) =>", T)                   # usato anche da Oggi: nome invariato
        js = cut("(function renderPosizioni()", "// ---- Opzioni (pagina a sé)")
        for x in ('"uscita lunedì"', "del capitale`", "kLine(", "Basta una delle tre", "Stop automatico", "Futures affollati", "controllato ogni ora",
                  "media a 21 settimane", "window.onRef(r =>", "prezzo: ${pct(m, 1)} dall'ingresso", "B = v && capBig(v)", "window.wkCondN"):
            self.assertIn(x.replace('"uscita lunedì"', "uscita lunedì"), js)
        for w in ("trailing", "Trailing", "EMA"):                                   # niente gergo in vista
            self.assertNotIn(w, js)

    def test_opzioni(self):
        v = view("opzioni")
        for x in ('id="opSec"', 'id="opPos"', 'id="opKpi"', 'id="sxSec"', 'id="oiSec"', 'id="calX"', 'id="opReg"'):
            self.assertIn(x, v)
        self.assertIn("Sulla carta · nessun ordine viene inviato", v)              # avvertenze sempre in vista
        self.assertIn("Sulla carta · solo contesto · non è consulenza.", v)
        for x in ("Le opzioni prevedono BTC?", "renderAnalisi", 'id="anSec"'):    # tolta il 22/12/2026 su richiesta dell'utente
            self.assertNotIn(x, T)
        js = cut("(function renderOpzioni() {", "(function renderScadenze() {")
        self.assertIn("Puoi perdere tutto il premio", js)
        self.assertIn('<p class="opLate">', js)                                    # prezzi non aggiornati: riga rossa in vista
        self.assertIn('kStat("Perdita massima", px(am(P.spesa, P))', js)
        self.assertIn('kStat("Spesa = perdita massima"', js)
        for x in ("table", "opRules"):                                            # tabelle e regole solo nei popup
            self.assertNotIn(x, v)
        self.assertIn('$("opLine")', js)                                           # riga in Oggi invariata


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import test_mercato as TM
        import test_oggi_schede as TO
        import test_pagina_leggera as TL
        from radar import mercato as M
        from radar.dashboard import render
        W0 = {k: v for k, v in TL.report()["weekly"].items() if k not in ("status", "side", "entry_px")}
        for t in W0["history"]["trades"]:
            t.update(market="perp", expo=1.0, entry_px=50000.0, exit_px=87000.0)
        rep = TM.report()
        rep["mercato"] = M.build(rep, now=datetime(2026, 11, 26, 12, tzinfo=timezone.utc))
        wb = dict(W0, **TO.pos(TO.BTC))
        wb.update(date="2026-11-25", market="perp", expo=0.972, flow=-1.01, notional=29160.0, stop0=82163.3, btc=0.4467, ema21=74273.45, move_pct=7.4, regime="short")
        we = dict(W0, **TO.pos(TO.ETH, entry="2026-11-09"))
        we.update(date="2026-11-25", market="perp", expo=0.813, notional=24390.0, stop0=2781.4, qty=11.47, ema21=2209.08, move_pct=20.4, regime="short")
        rep.update(date="2026-11-25", price=60458.0, opzioni=OPZ, weekly=wb, weekly_eth=we)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = render(rep, Path(cls.tmp.name) / "index.html")
        try:
            cls.pw = sync_playwright().start()
            cls.b = cls.pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            cls.tmp.cleanup()
            raise unittest.SkipTest(f"chromium non disponibile: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.pw.stop()
        cls.tmp.cleanup()

    def page(self, w, h):
        pg = self.b.new_page(viewport={"width": w, "height": 860})
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(self.out.as_uri() + "?demo=1#" + h)
        pg.wait_for_timeout(300)
        return pg, errs

    def small(self, pg, v):
        return pg.evaluate(f"""[...document.querySelectorAll('#v-{v} button, #v-{v} a, #v-{v} summary')].filter(e => e.offsetParent)
            .map(e => e.getBoundingClientRect()).filter(r => r.height < 43.5 || r.width < 43.5).length""")

    def test_posizioni(self):
        for w in (360, 400, 1280):
            pg, errs = self.page(w, "posizioni")
            for c in ("#wkHero", "#ethCard"):                                       # stesso componente per BTC ed ETH
                self.assertEqual(pg.evaluate(f"document.querySelectorAll('{c} .k-stat.xl').length"), 1, c)
                self.assertEqual(pg.evaluate(f"document.querySelectorAll('{c} .kLp svg').length") >= 1, True, c)   # grafico del prezzo dall'ingresso
                self.assertEqual(pg.evaluate(f"document.querySelectorAll('{c} .psExit .r').length"), 3, c)       # stop, domenica, futures affollati
                self.assertTrue(pg.evaluate(f"document.querySelector('{c} .k-pills').offsetHeight > 0"), c)   # pillole visibili anche su telefono
            self.assertIn("del capitale", pg.inner_text("#wkHero .k-pills"))         # esposizione parziale in vista
            self.assertNotIn("capitale ETH", pg.inner_text("#ethCard .k-pills"))   # 03/12: in Posizioni solo la posizione della strategia, niente capitale
            self.assertIn("Dall'ingresso a", pg.inner_text("#ethCard"))
            # report sintetico senza serie on-chain/dollaro/OPEX: niente semafori e card del contesto nascosta (i semafori: test_onchain,
            # test_dollaro, test_opex)
            self.assertFalse(pg.is_visible("#ctxL"))
            self.assertEqual(pg.evaluate("document.querySelectorAll('#qPre, #qCone').length"), 2)
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            self.assertEqual(self.small(pg, "posizioni"), 0)
            # etichette della traccia senza sovrapposizioni
            ov = pg.evaluate("""[...document.querySelectorAll('.wkHero .kLp')].some(b => { const L = [...b.querySelectorAll('.kLb')].map(l => l.getBoundingClientRect());
                return L.some((a, i) => L.some((c, j) => j > i && a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1)); })""")
            self.assertFalse(ov)
            pg.click("#wkMore")
            self.assertTrue(pg.evaluate("document.getElementById('wkDlg').open"))
            self.assertEqual(pg.evaluate("document.querySelectorAll('#wkDlg .k-sec').length"), 4)
            self.assertIn("In perdita se…", pg.inner_text("#wkDlg"))
            pg.click("#wkDlgX")
            self.assertFalse(pg.evaluate("document.getElementById('wkDlg').open"))
            self.assertEqual(errs, [])
            pg.close()

    def test_prezzo_live_ridisegna_btc(self):
        pg, errs = self.page(1280, "posizioni")
        pg.evaluate("window.REF.px = 50123")
        pg.set_viewport_size({"width": 400, "height": 860})                      # passaggio desktop → telefono: ridisegno dei sottoscrittori
        pg.wait_for_timeout(200)
        self.assertIn("50.123", pg.inner_text("#wkPos"))
        self.assertEqual(errs, [])
        pg.close()

    def test_opzioni(self):
        for w in (360, 400, 1280):
            pg, errs = self.page(w, "opzioni")
            for s in ("#opSec", "#opPos", "#sxSec", "#oiSec", "#calX", "#opReg"):
                self.assertTrue(pg.evaluate(f"!document.querySelector('{s}').hidden"), s)
            top = pg.evaluate("Object.fromEntries(['opSec', 'opPos', 'sxSec', 'opReg'].map(i => { const r = $(i).getBoundingClientRect(); return [i, [r.top, r.bottom]]; }))")
            if w < 900:                                                          # telefono: una sotto l'altra
                self.assertTrue(top["opSec"][1] <= top["opPos"][0] <= top["sxSec"][0] <= top["opReg"][0], top)
            self.assertIn("TIENI", pg.inner_text("#opNow"))
            self.assertIn("Sulla carta · nessun ordine viene inviato", pg.inner_text("#opSec"))
            self.assertIn("Puoi perdere tutto il premio", pg.inner_text("#opPos"))
            self.assertIn("+$3.167", pg.inner_text("#opPos"))
            self.assertIn("Perdita massima", pg.inner_text("#opPos"))
            # report senza OPEX: stati vuoti dichiarati, niente numeri inventati (22/12/2026)
            for s in ("#sxList", "#oiB", "#calXB"):
                self.assertEqual(pg.evaluate(f"document.querySelectorAll('{s} .kEm').length"), 1, s)
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            self.assertEqual(self.small(pg, "opzioni"), 0)
            pg.click("#opNowM")
            self.assertIn("Operatività sulla carta: nessun ordine viene inviato.", pg.inner_text("#sheetB"))
            self.assertIn("si può perdere tutto il premio", pg.inner_text("#sheetB"))
            pg.keyboard.press("Escape")
            pg.click("#opRegM")
            self.assertIn("Storico dal 2018 con i prezzi veri", pg.inner_text("#sheetB"))
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            pg.keyboard.press("Escape")
            pg.click("#opPosM")
            self.assertIn("BTC-USD_UM-261211-65000-P", pg.inner_text("#sheetB"))
            pg.keyboard.press("Escape")
            self.assertEqual(errs, [])
            pg.close()


if __name__ == "__main__":
    unittest.main()
