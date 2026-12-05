"""Blocco B del controllo del 04/12/2026 (stato/controllo/C6.md, CORREZIONI-PAGINA.md) su Wallet e Profilo, più A19 e B4.

B1 prezzo "attuale" da una sola fonte preso alla lettera: risposte REALI salvate dal controllore (Binance XMR fermo al 19/11 a 118,70 $
   contro 328,67 $ sul perp Bitget; CAT omonima su OKX spot; BB omonima su OKX perp), servite alla pagina con chiamate finte.
B2 numeri con il punto letti come migliaia ("2.805" → 2805): lettura unica, conferma quando è ambigua, blocco dei valori fuori scala.
B3 aliquota, commissione e margine non validi accettati in silenzio.
Lievi: liquidazione stimata già superata, ora sul prezzo a mano, stesso importo arrotondato in un modo solo, anno fiscale e giorno del
   cambio nello stesso fuso. A19: ora dell'ultimo giro nel Profilo. B4: prezzi sotto 0,01 $ con cifre significative.
Niente rete esterna: Supabase è un finto client in memoria, le API dei prezzi sono risposte fisse."""
import functools
import http.server
import json
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from radar import dashboard

ROOT = Path(__file__).resolve().parents[1]
ORA = 1796394860000   # 04/12/2026 14:34:20 UTC: un minuto dopo le risposte salvate dal controllore
WEEKLY = {"price": 60000.0, "status": "aperto", "side": "short", "signal_date": "2026-11-15", "entry": "2026-11-16", "entry_px": 65000.0,
          "trail": 75000.0, "history": {"start": "2021-01-01", "trades": [
              {"signal": "2026-11-15", "entry": "2026-11-16", "side": "short", "entry_px": 65000.0, "exit": None, "exit_px": None, "reason": "open"}]}}
REPORT = {"date": "2026-12-03", "price": 60000.0, "updated_4h": "2026-12-04 12:00:00",   # report minimo; W3.2 si aggiunge a R nel browser (MODELLO)
          # riga dello Scanner di una moneta da frazioni di centesimo (B4): stop 0,00000543017 $
          "scanner": {"settimana": "2026-11-29", "righe": [{"t": "SHIB", "n": "Shiba Inu", "lato": "short", "sig": "2026-11-29", "ing": "2026-11-30",
                                                             "px_in": 4.83516e-06, "trail": 5.43017e-06, "lev_max": 3, "top100": True, "rk": 20}]}}
MODELLO = {"weekly": WEEKLY, "weekly_eth": dict(WEEKLY, price=1700.0, signal_date="2026-11-08", entry="2026-11-09", entry_px=2125.0, trail=2310.0)}
FINTO = {"url": "https://finto.supabase.co", "anon": "sb_publishable_finto"}

# ---- risposte reali salvate dal controllore il 04/12/2026 alle 14:33 UTC (scratchpad controllo/C6: bn24_XMR.json, bg.json, okx_*.json)
BN_XMR = {"symbol": "XMRUSDT", "lastPrice": "118.70000000", "openPrice": "118.70000000", "volume": "0.41000000", "quoteVolume": "48.66700000",
          "openTime": 1794979726253, "closeTime": 1795066126253, "count": 1}                       # coppia sospesa: ultimo scambio il 19/11
BN_BEAM = {"symbol": "BEAMUSDT", "lastPrice": "0.06520000", "openPrice": "0.06520000", "volume": "182.00000000", "openTime": 1794980169179,
           "closeTime": 1795066569179, "count": 1}
BG_XMR = {"symbol": "XMRUSDT", "lastPr": "328.67", "ts": "1796394797923", "baseVolume": "10119.39", "open24h": "345.96"}
BG_CAT = {"symbol": "CATUSDT", "lastPr": "583.28", "ts": "1796394797924", "baseVolume": "42.03", "open24h": "591"}
OKX_CAT_SPOT = {"instType": "SPOT", "instId": "CAT-USDT", "last": "0.000001279", "open24h": "0.000001299", "vol24h": "13462333939", "ts": "1796394796268"}
BG_BB = {"symbol": "BBUSDT", "lastPr": "0.004449", "ts": "1796394797923", "baseVolume": "70598702", "open24h": "0.004755"}
OKX_BB_SWAP = {"instType": "SWAP", "instId": "BB-USDT-SWAP", "last": "10.84", "open24h": "11.078", "vol24h": "17459", "ts": "1796394797047"}
BG = lambda d: {"code": "00000", "msg": "success", "data": [d]}                                    # noqa: E731
OKX = lambda d: {"code": "0", "msg": "", "data": [d]}                                              # noqa: E731

# finto supabase-js con le due tabelle del Wallet in memoria e una sessione già aperta (window.__db, window.__meta)
STUB = """window.supabase = { createClient: () => { const subs = [], user = { email: "prova@example.org", user_metadata: window.__meta };
  const sess = { user };
  const auth = { onAuthStateChange(f) { subs.push(f); return { data: { subscription: { unsubscribe() {} } } }; },
    async getSession() { return { data: { session: sess } }; }, async signOut() { return { error: null }; },
    async updateUser(x) { Object.assign(user.user_metadata, x.data || {}); return { data: { user }, error: null }; } };
  let n = 0;
  const from = t => { const T = window.__db[t]; return {
    select() { return { order: async () => ({ data: T.map(r => Object.assign({}, r)), error: null }) }; },
    insert(r) { r = Object.assign({ id: "n" + (++n), created_at: new Date().toISOString() }, r); T.push(r);
      const res = { data: r, error: null }, p = Promise.resolve(res); p.select = () => ({ single: async () => res }); return p; },
    update(patch) { return { eq: async (k, v) => { T.filter(r => r[k] === v).forEach(r => Object.assign(r, patch)); return { error: null }; } }; },
    delete() { return { eq: async (k, v) => { for (let i = T.length - 1; i >= 0; i--) if (T[i][k] === v) T.splice(i, 1); return { error: null }; } }; } }; };
  return { auth, from }; } };"""


def posizione(asset, lato="long", leva=5, prezzo=100.0, quantita=1.0, margine=20.0, exchange="Bitget", mercato="perp", strategia="fuori segnale", i=1):
    p = {"id": f"p{i}", "asset": asset, "lato": lato, "mercato": mercato, "leva": leva, "exchange": exchange, "strategia": strategia,
         "segnale_data": None, "stato": "aperta", "note": None, "created_at": "2026-12-01T09:00:00Z"}
    m = {"id": f"m{i}", "posizione_id": f"p{i}", "tipo": "ingresso", "data": "2026-12-01T09:00:00Z", "prezzo": prezzo, "quantita": quantita,
         "margine": margine, "commissioni": 0, "funding": 0, "note": None}
    return p, m


def pulito(t):
    return re.sub(r"\s+", " ", (t or "").replace("⁠", "").replace(" ", " ")).strip()


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        cls.tmp = tempfile.TemporaryDirectory()
        with mock.patch.object(dashboard, "supabase_config", return_value=FINTO):
            dashboard.render(json.loads(json.dumps(REPORT)), Path(cls.tmp.name) / "index.html")
            dashboard.render(dict(json.loads(json.dumps(REPORT)), giro="2026-12-04T14:27:05Z"), Path(cls.tmp.name) / "giro" / "index.html")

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

    def pagina(self, q="", vista="wallet", w=400, pos=None, rete=None, meta=None, init="", fuso=None, cartella="", ora=ORA):
        """q="?demo=1": conto demo; altrimenti finto Supabase con le posizioni `pos` e le risposte `rete` {pezzo di URL: JSON}."""
        self.ctx = self.b.new_context(viewport={"width": w, "height": 860}, timezone_id=fuso or "Europe/Rome", locale="it-IT")
        if not q:
            P, M = [list(x) for x in zip(*pos)] if pos else ([], [])
            self.ctx.add_init_script(f"window.__db = {{ wallet_posizioni: {json.dumps(P)}, wallet_movimenti: {json.dumps(M)} }};"
                                     f"window.__meta = {json.dumps(meta or {'capitale': 10000})};" + STUB)
        if init:
            self.ctx.add_init_script(init)
        pg = self.ctx.new_page()
        pg.clock.set_fixed_time(ora / 1000)                                                     # orologio del dispositivo
        self.errs, self.chieste = [], []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))

        def via(r):
            u = r.request.url
            if "127.0.0.1" in u:
                return r.continue_()
            self.chieste.append(u)
            for k, body in (rete or {}).items():
                if k in u:
                    return r.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps(body))
            return r.abort()
        pg.route("**/*", via)
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/{cartella}index.html{q}#{vista}")
        if q and vista == "wallet":
            pg.wait_for_selector("#waLogin", timeout=5000)
            pg.evaluate("m => Object.assign(R, m)", MODELLO)
            pg.fill("#waLogin input[name=email]", "demo@radar.local")
            pg.click("#waLogin button[type=submit]")
        if vista == "wallet":
            pg.wait_for_selector("#waApp:not([hidden]) #waHero .wkFacts", timeout=5000)
        return pg

    def chiudi(self):
        self.assertEqual(self.errs, [])
        self.ctx.close()


class B1Prezzi(Base):
    def test_lettura_delle_risposte_reali(self):
        pg = self.pagina("?demo=1")
        r = pg.evaluate("""([bnX, bnB, bgX, okC, now]) => { const C = window.WalletCalc, bg = d => ({ code: "00000", data: [d] }), ok = d => ({ code: "0", data: [d] });
          const a = C.pxRead("Bitget perp", bg(bgX), now), b = C.pxRead("OKX spot", ok(okC), now);
          return { fermo: [C.pxRead("Binance spot", bnX, now), C.pxRead("Binance spot", bnB, now)], vivo: a, okx: b,
            senzaScambi: [C.pxRead("Bitget perp", bg(Object.assign({}, bgX, { baseVolume: "0" })), now), C.pxRead("Binance spot", Object.assign({}, bnX, { closeTime: now - 1000, count: 0 }), now)],
            vecchioOkx: C.pxRead("OKX spot", ok(okC), now + 2 * 3600e3), vuoto: [C.pxRead("OKX perp", { code: "51001", data: [] }, now), C.pxRead("Bitget spot", null, now)],
            ordine: [C.pxOrder("Bitget", "perp"), C.pxOrder("OKX", "spot"), C.pxOrder("altro", "perp"), C.pxOrder("altro", "spot")],
            scelta: [C.pxPick([]), C.pxPick([a]), C.pxPick([a, Object.assign({}, a, { px: a.px * 1.04, src: "OKX perp" })]), C.pxPick([a, Object.assign({}, a, { px: 118.7, src: "Binance spot" })])],
            soglie: [C.PX_OLD, C.PX_GAP] }; }""", [BN_XMR, BN_BEAM, BG_XMR, OKX_CAT_SPOT, ORA])
        self.assertEqual(r["fermo"], [None, None])                               # XMR 118,70 e BEAM 0,0652 fermi al 19/11: scartati
        self.assertEqual((r["vivo"]["px"], r["vivo"]["src"], r["vivo"]["t"], r["vivo"]["open"]), (328.67, "Bitget perp", 1796394797923, 345.96))
        self.assertEqual((r["okx"]["px"], r["okx"]["src"], r["okx"]["t"]), (0.000001279, "OKX spot", 1796394796268))
        self.assertEqual(r["senzaScambi"], [None, None])                         # nessuno scambio nelle 24 ore
        self.assertIsNone(r["vecchioOkx"])                                       # ora della quotazione più vecchia di un'ora
        self.assertEqual(r["vuoto"], [None, None])
        self.assertEqual(r["ordine"][0][:2], ["Bitget perp", "OKX perp"])        # prima l'exchange e il mercato della posizione, poi lo stesso mercato
        self.assertEqual(r["ordine"][1][:2], ["OKX spot", "Binance spot"])
        self.assertEqual(r["ordine"][2][:2], ["Bitget perp", "OKX perp"])
        self.assertEqual(r["ordine"][3][0], "Binance spot")
        self.assertEqual(sorted(r["ordine"][0]), ["Binance spot", "Bitget perp", "Bitget spot", "OKX perp", "OKX spot"])
        self.assertIsNone(r["scelta"][0])
        self.assertEqual((r["scelta"][1]["px"], r["scelta"][1].get("ok2")), (328.67, None))          # una sola fonte
        self.assertEqual((r["scelta"][2]["px"], r["scelta"][2]["ok2"]), (328.67, "OKX perp"))        # due fonti entro la soglia: la prima, confermata
        self.assertEqual([x["px"] for x in r["scelta"][3]["alt"]], [328.67, 118.7])                  # oltre la soglia: nessun prezzo, due candidati
        self.assertNotIn("px", r["scelta"][3])
        self.assertEqual(r["soglie"], [3600e3, 5])
        self.chiudi()

    def test_xmr_fermo_su_binance_non_e_il_prezzo(self):
        # posizione XMR perp su Bitget: Binance risponde 118,70 $ (fermo dal 19/11), il perp Bitget 328,67 $
        rete = {"binance": BN_XMR, "bitget.com/api/v2/mix": BG(BG_XMR), "okx.com": {"code": "51001", "data": [], "msg": ""}}
        pg = self.pagina(pos=[posizione("XMR", prezzo=300.0, quantita=1.0, margine=60.0)], rete=rete)
        pg.wait_for_function("document.querySelector('.waPos').innerText.includes('Bitget perp')", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertIn("$328,67", t)
        self.assertNotIn("118,7", t)
        self.assertRegex(t, r"prezzo attuale \$328,67 Bitget perp · ore 15:33 · fonte unica")       # fonte e ora (Europe/Rome) accanto al prezzo
        self.assertIn("+$29 +47,8% sul margine", t)                                                  # P/L sul prezzo giusto: (328,67 − 300) × 1
        self.assertTrue(any("api.bitget.com/api/v2/mix/market/ticker?productType=USDT-FUTURES&symbol=XMRUSDT" in u for u in self.chieste))
        self.assertTrue(all("example.org" not in u and "prova" not in u for u in self.chieste))      # nessun dato personale nelle richieste
        self.chiudi()

    def test_solo_binance_fermo_nessun_prezzo(self):
        # C6: "risposta BREAK finta → nessun prezzo, non 118,70"
        pg = self.pagina(pos=[posizione("XMR", prezzo=300.0, margine=60.0, exchange="altro", mercato="spot", leva=1)], rete={"binance": BN_XMR})
        pg.wait_for_function("window.__n = (window.__n || 0) + 1, document.querySelector('.waPos') && window.__n > 20", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertNotIn("118,7", t)
        self.assertRegex(t, r"prezzo attuale – inserisci")
        self.assertIn("1 senza prezzo", pulito(pg.inner_text("#waHero")))
        self.chiudi()

    def test_due_fonti_discordi_prezzo_da_verificare(self):
        # CAT: perp Bitget 583,28 $, su OKX spot un'altra moneta con la stessa sigla a 0,000001279 $
        rete = {"bitget.com/api/v2/mix": BG(BG_CAT), "instId=CAT-USDT-SWAP": {"code": "51001", "data": []}, "instId=CAT-USDT": OKX(OKX_CAT_SPOT)}
        for w in (400, 1280):
            pg = self.pagina(w=w, pos=[posizione("CAT", prezzo=600.0, quantita=0.1, margine=12.0)], rete=rete)
            pg.wait_for_function("document.querySelector('.waPos').innerText.includes('da verificare')", timeout=5000)
            t = pulito(pg.inner_text(".waPos"))
            self.assertRegex(t, r"Prezzo da verificare: Bitget perp \$583,28 \(ore 15:33\) e OKX spot \$0,000001279 \(ore 15:33\) differiscono di oltre il 5%")
            self.assertRegex(t, r"prezzo attuale – da verificare")
            self.assertNotIn("sul margine", t)                                                       # nessun P/L finché il prezzo non è scelto
            self.assertIn("1 senza prezzo", pulito(pg.inner_text("#waHero")))
            sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            self.assertLessEqual(sw, cw, f"{w}px")
            pg.click(".waPos [data-a=px]")
            pg.wait_for_selector("#sheet[open] [data-pick]")
            self.assertEqual(pg.locator("#sheet [data-pick]").count(), 2)
            for b in pg.locator("#sheet [data-pick]").all():
                self.assertGreaterEqual(b.bounding_box()["height"], 44)
            pg.click("#sheet [data-pick='Bitget perp']")
            pg.wait_for_function("!document.getElementById('sheet').open")
            t = pulito(pg.inner_text(".waPos"))
            self.assertRegex(t, r"prezzo attuale \$583,28 Bitget perp, scelto da te · ore 15:33")
            self.assertIn("−$1,67", t)                                                              # (583,28 − 600) × 0,1
            self.assertNotIn("senza prezzo", pulito(pg.inner_text("#waHero")))
            self.chiudi()

    def test_bb_omonima_su_okx_perp(self):
        # BB: perp Bitget 0,004449 $, perp OKX 10,84 $ (C6): la pagina non sceglie da sola; nel modulo il prezzo non viene precompilato
        rete = {"bitget.com/api/v2/mix": BG(BG_BB), "instId=BB-USDT-SWAP": OKX(OKX_BB_SWAP)}
        pg = self.pagina(pos=[posizione("BB", prezzo=0.0046, quantita=10000.0, margine=9.2)], rete=rete)
        pg.wait_for_function("document.querySelector('.waPos').innerText.includes('da verificare')", timeout=5000)
        self.assertIn("$10,84", pulito(pg.inner_text(".waPos")))
        pg.click(".waPos [data-a=red]")
        pg.wait_for_selector("#sheet[open] [data-src]")
        self.assertEqual(pg.input_value("#sheet input[name=prezzo]"), "")
        self.assertIn("da verificare", pulito(pg.inner_text("#sheet [data-src]")))
        self.assertEqual(pg.locator("#sheet [data-usepx]").count(), 0)
        self.chiudi()


class B2Numeri(Base):
    def test_lettura_unica(self):
        pg = self.pagina("?demo=1")
        r = pg.evaluate("""() => { const C = window.WalletCalc, S = ["2,80", "65.286,5", "65286.5", "0.125", "0,125", "1.234.567", "1,234,567", "10,000.00", "1,234.56", "1.234,567",
              "abc", "", "−3,5", "26%", "$ 1 000", "1.23.4", "1,2,3", "12345.678", ".5", "1e3", "2.805", "1.500", "66.100", "2,805", "100.000", "-1.500", "0.500", "1234.567"];
          return { v: S.map(s => C.readNum(s).v), alt: S.map(s => C.readNum(s).alt == null ? null : C.readNum(s).alt), n: [C.readNum(2.5).v, C.readNum(NaN).v], vecchia: typeof C.parseNum }; }""")
        self.assertEqual(r["v"], [2.8, 65286.5, 65286.5, 0.125, 0.125, 1234567, 1234567, 10000, 1234.56, 1234.567,
                                  None, None, -3.5, 26, 1000, None, None, 12345.678, 0.5, None, 2.805, 1.5, 66.1, 2.805, 100, -1.5, 0.5, 1234.567])
        self.assertEqual(r["alt"], [None] * 20 + [2805, 1500, 66100, 2805, 100000, -1500, None, None])     # un solo separatore + tre cifre: due letture
        self.assertEqual(r["n"], [2.5, None])
        self.assertEqual(r["vecchia"], "undefined")                                                     # la vecchia parseNum, che indovinava, non c'è più
        self.chiudi()

    def passo2(self, pg, asset, lato="long"):
        pg.click("#waNew")
        pg.wait_for_selector("#sheet[open] .waSteps")
        pg.fill("#sheet input[name=asset]", asset)
        pg.click(f"#sheet [data-side={lato}]")
        pg.click("#sheet [data-next]")
        pg.wait_for_selector("#sheet [data-step='2']:not([hidden])")

    def passo(self, pg):
        return pg.get_attribute("#sheet [aria-current=step]", "data-st")

    def test_prezzo_con_il_punto_chiede_conferma(self):
        for w in (400, 1280):
            pg = self.pagina("?demo=1", w=w)
            self.passo2(pg, "PIEVERSE")
            self.assertEqual(pg.input_value("#sheet input[name=prezzo]"), "3,69")
            pg.fill("#sheet input[name=prezzo]", "2.805")
            pg.fill("#sheet input[name=importo]", "100")
            pg.click("#sheet [data-lev='5']")
            hint = pg.locator("#sheet label:has(input[name=prezzo]) .waRd")
            self.assertRegex(pulito(hint.inner_text()), r"Come va letto\? 2,805 \(decimali\) 2805 \(migliaia\)")
            self.assertNotIn("0,1783", pg.inner_text("#sheet [data-calc]"))                          # nessun calcolo su una lettura indovinata
            pg.click("#sheet [data-next]")
            self.assertEqual(self.passo(pg), "2")
            self.assertIn("Conferma come va letto «2.805»", pg.inner_text("#sheet .err"))
            for b in hint.locator("button").all():
                self.assertGreaterEqual(b.bounding_box()["height"], 44)
            sw, cw = pg.evaluate("[document.getElementById('sheet').scrollWidth, document.getElementById('sheet').clientWidth]")
            self.assertLessEqual(sw, cw, f"{w}px")
            hint.locator("[data-rd=d]").click()
            self.assertEqual(pg.input_value("#sheet input[name=prezzo]"), "2,805")
            self.assertIn("178,25", pg.inner_text("#sheet [data-calc]"))                            # 100 × 5 / 2,805
            self.assertRegex(pulito(hint.inner_text()), r"^= 2,805$")
            pg.click("#sheet [data-next]")
            self.assertEqual(self.passo(pg), "3")
            self.assertIn("ingresso $2,81", pulito(pg.inner_text("#sheet [data-sum]")))
            pg.click("#sheet [data-back]")
            pg.fill("#sheet input[name=prezzo]", "2.805")                                           # riscritto: la conferma di prima non vale più
            pg.click("#sheet [data-next]")
            self.assertEqual(self.passo(pg), "2")
            hint.locator("[data-rd=m]").click()
            self.assertEqual(pg.input_value("#sheet input[name=prezzo]"), "2805")
            self.chiudi()

    def test_fuori_scala_blocco_con_conferma_ogni_volta(self):
        pg = self.pagina("?demo=1")
        self.passo2(pg, "PIEVERSE")
        pg.fill("#sheet input[name=prezzo]", "2805")                                                # prezzo dal vivo 3,69
        pg.fill("#sheet input[name=importo]", "100")
        ok = pg.locator("#sheet .waOk")
        self.assertTrue(ok.is_hidden())
        for _ in range(3):                                                                          # non un avviso che passa al secondo tocco
            pg.click("#sheet [data-next]")
            self.assertEqual(self.passo(pg), "2")
        self.assertTrue(ok.is_visible())
        self.assertRegex(pulito(ok.inner_text()), r"prezzo \$2\.805 lontano oltre il 50% da quello attuale \(\$3,69\)")
        self.assertGreaterEqual(ok.bounding_box()["height"], 44)
        pg.check("#sheet .waOk input")
        pg.click("#sheet [data-next]")
        self.assertEqual(self.passo(pg), "3")
        pg.click("#sheet [data-back]")
        pg.fill("#sheet input[name=prezzo]", "2806")                                                # valore cambiato: conferma da rifare
        self.assertFalse(pg.is_checked("#sheet .waOk input"))
        pg.click("#sheet [data-next]")
        self.assertEqual(self.passo(pg), "2")
        # peso sul capitale oltre il 100% (capitale demo 10.000 $): margine 15.000 $
        pg.fill("#sheet input[name=prezzo]", "3,69")
        pg.fill("#sheet input[name=importo]", "15000")
        pg.click("#sheet [data-next]")
        self.assertEqual(self.passo(pg), "2")
        self.assertRegex(pulito(ok.inner_text()), r"margine \$15\.000 pari al 150,0% del capitale")
        self.assertNotIn("lontano", pulito(ok.inner_text()))
        pg.check("#sheet .waOk input")
        pg.click("#sheet [data-next]")
        self.assertEqual(self.passo(pg), "3")
        self.chiudi()

    def test_quantita_e_capitale_ambigui(self):
        pg = self.pagina("?demo=1")
        self.passo2(pg, "ETH", "short")
        pg.click("#sheet [data-seg=by] [data-v=quantita]")
        pg.fill("#sheet input[name=importo]", "1.500")                                              # 1,5 ETH scritto all'inglese: prima diventava 1500 ETH
        hint = pg.locator("#sheet label:has(input[name=importo]) .waRd")
        self.assertRegex(pulito(hint.inner_text()), r"Come va letto\? 1,5 \(decimali\) 1500 \(migliaia\)")
        pg.click("#sheet [data-next]")
        self.assertEqual(self.passo(pg), "2")
        hint.locator("[data-rd=d]").click()
        self.assertIn("$2.550", pg.inner_text("#sheet [data-calc]"))                                # 1,5 × 1.700
        pg.evaluate("window.closeSheet()")
        pg.click("#waCap")                                                                           # capitale "10,000.00": prima diventava 10 $
        pg.wait_for_selector("#sheet[open] input[name=cap]")
        pg.fill("#sheet input[name=cap]", "10,000.00")
        self.assertRegex(pulito(pg.inner_text("#sheet .waRd")), r"^= 10\.000$")
        pg.fill("#sheet input[name=cap]", "12.000")
        pg.click("#sheet button[type=submit]")
        self.assertIn("Conferma come va letto «12.000»", pg.inner_text("#sheet .err"))
        pg.click("#sheet [data-rd=m]")
        pg.click("#sheet button[type=submit]")
        pg.wait_for_function("!document.getElementById('sheet').open")
        pg.wait_for_function("document.getElementById('waHero').innerText.includes('capitale di partenza $12.000')")
        self.chiudi()


class B3NonValidi(Base):
    def test_aliquota_non_valida_errore_e_valore_salvato_intatto(self):
        pg = self.pagina("?demo=1", vista="profilo")
        pg.wait_for_selector("#prAliqE", timeout=5000)

        def scrivi(v):
            pg.click("#prAliqE")
            pg.wait_for_selector("#sheet[open] input[name=al]")
            pg.fill("#sheet input[name=al]", v)
            pg.click("#sheet button[type=submit]")
        scrivi("20")
        pg.wait_for_function("!document.getElementById('sheet').open")
        self.assertEqual(pg.inner_text("#prAliqV"), "20%")
        for bad in ("abc", "26 per cento", "-5", "101"):
            scrivi(bad)
            pg.wait_for_timeout(150)
            self.assertTrue(pg.evaluate("document.getElementById('sheet').open"), bad)             # il pannello resta aperto
            self.assertTrue(pg.inner_text("#sheet .err").strip(), bad)                             # con un errore visibile
            pg.evaluate("window.closeSheet()")
            self.assertEqual(pg.inner_text("#prAliqV"), "20%", bad)                                # e il valore salvato non si tocca
            self.assertEqual(pg.evaluate("window.WalletAPI.aliquota().then(a => [a.value, a.custom])"), [20, True], bad)
        scrivi("26%")                                                                              # il segno % è accettato
        pg.wait_for_function("!document.getElementById('sheet').open")
        self.assertEqual(pg.inner_text("#prAliqV"), "26%")
        self.assertEqual(pg.evaluate("window.WalletAPI.setAliquota('abc').then(() => 'salvato', e => 'rifiutato')"), "rifiutato")
        self.assertEqual(pg.evaluate("window.WalletAPI.aliquota().then(a => a.value)"), 26)
        scrivi("")                                                                                 # vuoto: torna la predefinita, scelta esplicita
        pg.wait_for_function("!document.getElementById('sheet').open")
        self.assertIn("predefinita", pg.inner_text("#prCapB"))
        self.chiudi()

    def test_commissione_e_margine_non_validi(self):
        pg = self.pagina("?demo=1")
        pg.wait_for_selector(".waPos")
        pg.locator(".waPos [data-a=add]").first.click()                                             # Aumenta: commissione "abc" valeva 0
        pg.wait_for_selector("#sheet[open] input[name=importo]")
        pg.fill("#sheet input[name=importo]", "100")
        pg.fill("#sheet input[name=fee]", "abc")
        pg.click("#sheet button[type=submit]")
        pg.wait_for_timeout(200)
        self.assertTrue(pg.evaluate("document.getElementById('sheet').open"))
        self.assertIn("«abc» non è un numero", pg.inner_text("#sheet .err"))
        pg.evaluate("window.closeSheet()")
        self.assertIn("2 ingressi", pg.locator(".waPos").first.inner_text())                        # niente salvato
        pg.locator(".waPos [data-a=red]").first.click()                                             # Riduci: funding "abc" valeva 0
        pg.wait_for_selector("#sheet[open] [data-pct]")
        pg.click("#sheet [data-pct='50']")
        pg.fill("#sheet input[name=funding]", "abc")
        pg.click("#sheet button[type=submit]")
        pg.wait_for_timeout(200)
        self.assertIn("«abc» non è un numero", pg.inner_text("#sheet .err"))
        pg.evaluate("window.closeSheet()")
        pg.locator(".waPos [data-a=movs]").first.click()                                            # Storico → Modifica: margine "abc" era ignorato
        pg.wait_for_selector("#sheet[open] .waMov [data-e]")
        pg.locator("#sheet .waMov [data-e]").first.click()
        pg.wait_for_selector("#sheet[open] input[name=margine]")
        self.assertEqual(pg.input_value("#sheet input[name=margine]"), "3271")
        pg.fill("#sheet input[name=margine]", "abc")
        pg.click("#sheet button[type=submit]")
        pg.wait_for_timeout(200)
        self.assertTrue(pg.evaluate("document.getElementById('sheet').open"))
        self.assertIn("«abc» non è un numero", pg.inner_text("#sheet .err"))
        self.chiudi()


class Lievi(Base):
    def test_liquidazione_superata_e_ora_del_prezzo_a_mano(self):
        # short 5x da 2,80 con prezzo 3,80 (liquidazione stimata 3,34): prezzo inserito a mano tre ore prima, nessuna fonte pubblica
        mano = "localStorage.setItem('radarWalletPx.ZZZQ', JSON.stringify({ px: 3.8, t: %d }));" % (ORA - 3 * 3600e3)
        pg = self.pagina(pos=[posizione("ZZZQ", lato="short", prezzo=2.8, quantita=178.5714, margine=100.0)], init=mano)
        pg.wait_for_function("document.querySelector('.waPos') && document.querySelector('.waPos').innerText.includes('a mano')", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertRegex(t, r"prezzo attuale \$3,80 a mano · ore 12:34")                            # L2: l'ora accanto al prezzo a mano
        self.assertRegex(t, r"Prezzo non aggiornato da oltre un'ora \(a mano · ore 12:34\)")       # più vecchio di un'ora: dichiarato
        self.assertRegex(t, r"Prezzo oltre la liquidazione stimata \(\$3,34\)")                     # L1
        self.assertNotIn("Liquidazione vicina", t)
        self.chiudi()

    def test_stesso_importo_arrotondato_in_un_modo_solo(self):
        pg = self.pagina("?demo=1")                                                                # demo: realizzato −471,5 $ = calo massimo
        pg.wait_for_selector(".waPos")
        rea = pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(3) b"))
        dd = pulito(pg.inner_text("#waStats > div:nth-child(3) small"))
        self.assertEqual(rea, "−$472")
        self.assertTrue(dd.startswith("−$472 "), dd)
        self.chiudi()

    def test_anno_fiscale_e_cambio_nello_stesso_fuso(self):
        # chiusura alle 23:30 UTC del 31/12/2025 = 00:30 del 1° gennaio in Italia: anno 2026 e cambio del 1° gennaio su qualsiasi dispositivo
        for fuso in ("UTC", "America/New_York", "Europe/Rome", "Asia/Tokyo"):
            pg = self.pagina("?demo=1", fuso=fuso)
            r = pg.evaluate("""() => { const C = window.WalletCalc, t = "2025-12-31T23:30:00Z";
              return [C.taxYears([{ t, d: 100 }], null).map(y => [y.year, y.rate]), C.fxDay(t), C.fxDay("2026-07-15T21:59:00Z"), C.fxDay("2026-07-15T22:01:00Z"), C.fxDay("2026-11-28")]; }""")
            self.assertEqual(r, [[[2026, 33]], "2026-01-01", "2026-07-15", "2026-07-16", "2026-11-28"], fuso)
            self.assertIn("ora italiana", pg.inner_text("#waTaxN"))                                 # fuso dichiarato
            self.chiudi()


class A19Profilo(Base):
    def test_ora_dell_ultimo_giro_in_ora_locale(self):
        # prima: "Dati aggiornati al 4 dicembre 2026 alle ore 12:00", cioè updated_4h (chiusura UTC di una candela a 4 ore) letta come ora locale
        pg = self.pagina("?demo=1", vista="profilo", cartella="giro/")                               # report con R.giro = "2026-12-04T14:27:05Z"
        pg.wait_for_selector("#prDatiB .row")
        t = pulito(pg.inner_text("#prDatiB"))
        self.assertRegex(t, r"Dati aggiornati il 4 dicembre 2026 alle (ore )?15:27 \(ora italiana\) · chiusura giornaliera del 3 dicembre 2026")   # 14:27 UTC in Italia
        self.assertNotIn("12:00", t)
        self.chiudi()
        pg = self.pagina("?demo=1", vista="profilo", cartella="giro/", fuso="America/New_York")
        pg.wait_for_selector("#prDatiB .row")
        self.assertRegex(pulito(pg.inner_text("#prDatiB")), r"Dati aggiornati il 4 dicembre 2026 alle (ore )?15:27 \(ora italiana\)")   # R2 L1: non l'ora del dispositivo (09:27)
        self.chiudi()
        pg = self.pagina("?demo=1", vista="profilo")                                                 # report senza giro: nessuna ora inventata
        pg.wait_for_selector("#prDatiB .row")
        t = pulito(pg.inner_text("#prDatiB"))
        self.assertIn("Dati aggiornati alla chiusura giornaliera del 3 dicembre 2026", t)             # revisione, punto 6: prima "al chiusura"
        self.assertNotRegex(t, r"\d\d:\d\d")
        self.chiudi()


class B4PrezziPiccoli(Base):
    def test_moneta_da_frazioni_di_centesimo(self):
        # SHIB: ingresso 0,00000483516 $, stop dello Scanner 0,00000543017 $: con 6 decimali erano tutti e due "$0,000005"
        px = {"symbol": "SHIBUSDT", "lastPr": "0.000004901", "ts": str(ORA - 3000), "baseVolume": "1333936520000", "open24h": "0.000004850"}
        okx = {"instId": "SHIB-USDT-SWAP", "last": "0.000004899", "open24h": "0.000004850", "vol24h": "3665995.6", "ts": str(ORA - 4000)}
        rete = {"bitget.com/api/v2/mix": BG(px), "instId=SHIB-USDT-SWAP": OKX(okx)}
        pg = self.pagina(pos=[posizione("SHIB", lato="short", leva=2, prezzo=4.83516e-06, quantita=20_000_000.0, margine=48.35, strategia="scanner")], rete=rete)
        pg.wait_for_function("document.querySelector('.waPos') && document.querySelector('.waPos').innerText.includes('Bitget perp')", timeout=5000)
        pg.wait_for_function("document.querySelector('.waPos').innerText.includes('stop Scanner')", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertRegex(t, r"prezzo medio \$0,000004835 ")
        self.assertRegex(t, r"prezzo attuale \$0,000004901 ")
        self.assertRegex(t, r"stop Scanner \$0,000005430 \+10,8% dal prezzo")                       # 5,43017 / 4,901 − 1
        self.assertNotIn("$0,000005 ", t)
        self.chiudi()


class Revisione(Base):
    """Ritocchi chiesti dalla revisione indipendente del Blocco B (05/12/2026)."""

    CAT_ALTRO = dict(prezzo=600.0, quantita=0.1, margine=60.0, exchange="altro", mercato="spot", leva=1)
    # rispondono solo OKX spot e OKX perp, con la moneta omonima a 0,000001279 $
    RETE_CAT = {"instId=CAT-USDT-SWAP": OKX(dict(OKX_CAT_SPOT, instType="SWAP", instId="CAT-USDT-SWAP")), "instId=CAT-USDT": OKX(OKX_CAT_SPOT)}

    def test_1_prezzo_pubblico_sbagliato_si_corregge(self):
        for w in (400, 1280):
            pg = self.pagina(w=w, pos=[posizione("CAT", **self.CAT_ALTRO)], rete=self.RETE_CAT)
            pg.wait_for_function("document.querySelector('.waPos').innerText.includes('OKX spot')", timeout=5000)
            t = pulito(pg.inner_text(".waPos"))
            # (b) due mercati dello stesso exchange non sono una seconda fonte
            self.assertRegex(t, r"prezzo attuale \$0,000001279 OKX spot · ore 15:33 · fonte unica · cambia")
            # (c) prezzo oltre −90% dal prezzo medio: avviso con il pulsante
            self.assertIn("Prezzo molto lontano dal tuo prezzo medio ($600,00): controlla che sia la moneta giusta.", t)
            self.assertEqual(pg.locator(".waPos .waWarn [data-a=px]").count(), 1)
            sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            self.assertLessEqual(sw, cw, f"{w}px")
            # (a) "cambia" c'è anche su un prezzo pubblico; il prezzo a mano prevale
            pg.click(".waPos .waWarn [data-a=px]")
            pg.wait_for_selector("#sheet[open] input[name=px]")
            self.assertIn("OKX spot", pulito(pg.inner_text("#sheet")))                              # il modulo dice qual è il prezzo pubblico
            self.assertNotIn("Nessuna fonte", pg.inner_text("#sheet"))
            self.assertEqual(pg.locator("#sheet [data-pick]").count(), 1)                            # solo la conferma della fonte pubblica (R2 L3)
            self.assertEqual(pg.locator("#sheet [data-pick='OKX spot']").count(), 1)
            pg.fill("#sheet input[name=px]", "583,28")
            pg.click("#sheet button[type=submit]")
            pg.wait_for_function("!document.getElementById('sheet').open")
            for giro in range(2):
                t = pulito(pg.inner_text(".waPos"))
                self.assertRegex(t, r"prezzo attuale \$583,28 a mano · ore 15:34 · cambia", giro)
                self.assertIn("−$1,67", t)                                                           # (583,28 − 600) × 0,1
                self.assertNotIn("molto lontano", t)
                n = len(self.chieste)
                pg.evaluate("window.PAGES.wallet.show()")                                            # un altro giro di prezzi: quello a mano resta
                pg.wait_for_timeout(600)
            self.assertGreater(len(self.chieste), n)
            pg.click(".waPos [data-a=px]")
            pg.wait_for_selector("#sheet[open] [data-pick]")
            self.assertEqual(pg.input_value("#sheet input[name=px]"), "583,28")
            self.assertGreaterEqual(pg.locator("#sheet [data-pick]").bounding_box()["height"], 44)
            pg.click("#sheet [data-pick='']")                                                       # lo toglie l'utente: torna il prezzo pubblico
            pg.wait_for_function("!document.getElementById('sheet').open")
            self.assertRegex(pulito(pg.inner_text(".waPos")), r"prezzo attuale \$0,000001279 OKX spot")
            self.assertIsNone(pg.evaluate("localStorage.getItem('radarWalletPx.CAT')"))
            self.chiudi()

    def test_1_prezzo_a_mano_salvato_non_viene_scavalcato(self):
        # la prova del revisore: prezzo a mano di 583,28 $ già salvato, la scheda mostrava 0,000001279 $ e P/L −100%
        mano = "localStorage.setItem('radarWalletPx.CAT', JSON.stringify({ px: 583.28, t: %d }));" % (ORA - 60e3)
        pg = self.pagina(pos=[posizione("CAT", **self.CAT_ALTRO)], rete=self.RETE_CAT, init=mano)
        pg.wait_for_function("window.__n = (window.__n || 0) + 1, document.querySelector('.waPos') && window.__n > 30", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertRegex(t, r"prezzo attuale \$583,28 a mano · ore 15:33 · cambia")
        self.assertNotIn("0,000001279", t)
        self.assertNotIn("−100", t)
        self.chiudi()

    def test_1_conferma_solo_da_un_altro_exchange(self):
        pg = self.pagina("?demo=1")
        r = pg.evaluate("""() => { const C = window.WalletCalc, q = (src, px) => ({ px, open: px, src, t: 1 }), a = q("OKX spot", 100);
          const P = L => { const r = C.pxPick(L); return !r ? null : r.alt ? r.alt.map(x => x.src) : [r.src, r.ok2 || null, r === L[0]]; };
          return [P([a, q("OKX perp", 100)]), P([a, q("OKX perp", 300)]), P([a, q("OKX perp", 100), q("Bitget perp", 103)]), P([a, q("OKX perp", 100), q("Bitget perp", 300)]),
            P([q("Bitget perp", 100), q("Bitget spot", 100), q("Binance spot", 101)])]; }""")
        self.assertEqual(r[0], ["OKX spot", None, True])                                             # stesso exchange: resta fonte unica (lo stesso oggetto)
        self.assertEqual(r[1], ["OKX spot", None, True])                                             # e non vale neppure per metterla in dubbio
        self.assertEqual(r[2], ["OKX spot", "Bitget perp", False])
        self.assertEqual(r[3], ["OKX spot", "Bitget perp"])
        self.assertEqual(r[4], ["Bitget perp", "Binance spot", False])
        self.chiudi()

    def test_1_soglia_del_prezzo_lontano_dal_medio(self):
        # soglie dichiarate. Fonte unica: sotto un terzo o sopra il triplo del prezzo medio (R2 L8: a 5 volte non scattava).
        # Confermata da un altro exchange: sotto un decimo o sopra dieci volte
        q = lambda px: {"symbol": "XMRUSDT", "instId": "XMR-USDT", "lastPr": str(px), "last": str(px), "ts": str(ORA - 2000), "baseVolume": "100", "vol24h": "100", "open24h": str(px)}   # noqa: E731
        for due, casi in ((False, ((201.0, False), (199.0, True), (1799.0, False), (1801.0, True), (3000.0, True))),
                          (True, ((61.0, False), (59.0, True), (3000.0, False), (5990.0, False), (6010.0, True)))):
            for px, lontano in casi:
                rete = {"bitget.com/api/v2/spot": BG(q(px))}
                if due:
                    rete["instId=XMR-USDT&"] = rete["instId=XMR-USDT"] = OKX(q(px))
                    rete["instId=XMR-USDT-SWAP"] = {"code": "51001", "data": []}
                    rete = dict(sorted(rete.items(), key=lambda kv: -len(kv[0])))
                pg = self.pagina(pos=[posizione("XMR", prezzo=600.0, quantita=1.0, margine=600.0, mercato="spot", leva=1)], rete=rete)
                pg.wait_for_function("document.querySelector('.waPos').innerText.includes('Bitget spot')", timeout=5000)
                t = pg.inner_text(".waPos")
                self.assertEqual("fonte unica" in t, not due, (due, px))
                self.assertEqual("molto lontano dal tuo prezzo medio" in t, lontano, (due, px))
                self.chiudi()

    def test_2_conferma_fuori_scala_resiste_al_prezzo_che_si_muove(self):
        pg = self.pagina("?demo=1")
        B2Numeri.passo2(self, pg, "BTC", "short")
        pg.fill("#sheet input[name=prezzo]", "20000")                                               # prezzo dal vivo 60.000
        pg.fill("#sheet input[name=importo]", "100")
        pg.click("#sheet [data-next]")
        self.assertEqual(B2Numeri.passo(self, pg), "2")
        self.assertIn("da quello attuale ($60.000)", pulito(pg.inner_text("#sheet .waOk")))
        pg.check("#sheet .waOk input")
        pg.evaluate("window.REF.px = 60007")                                                        # il prezzo dal vivo si muove dopo la spunta
        pg.click("#sheet [data-next]")
        self.assertTrue(pg.is_checked("#sheet .waOk input"))                                        # la conferma vale per i valori scritti dall'utente
        self.assertEqual(B2Numeri.passo(self, pg), "3")
        pg.click("#sheet [data-back]")
        pg.fill("#sheet input[name=prezzo]", "20001")                                               # valore cambiato dall'utente: si riconferma
        pg.click("#sheet [data-next]")
        self.assertEqual(B2Numeri.passo(self, pg), "2")
        self.chiudi()

    def test_3_commissione_oltre_il_2_per_cento_e_importi_negativi(self):
        pg = self.pagina("?demo=1")
        B2Numeri.passo2(self, pg, "PIEVERSE")
        pg.fill("#sheet input[name=importo]", "100")
        for v, msg in (("5", "Commissione tra 0% e 2%."), ("-0,1", "Commissione tra 0% e 2%."), ("2,01", "Commissione tra 0% e 2%.")):
            pg.fill("#sheet input[name=fee]", v)
            pg.click("#sheet [data-next]")
            self.assertEqual(B2Numeri.passo(self, pg), "2", v)
            self.assertEqual(pg.inner_text("#sheet .err"), msg, v)
            self.assertTrue(pg.is_visible("#sheet .err"))
        pg.fill("#sheet input[name=fee]", "2")                                                      # il limite è compreso
        pg.click("#sheet [data-next]")
        self.assertEqual(B2Numeri.passo(self, pg), "3")
        pg.evaluate("window.closeSheet()")
        pg.locator(".waPos [data-a=red]").first.click()                                             # Riduci o chiudi: stesso limite
        pg.wait_for_selector("#sheet[open] [data-pct]")
        pg.click("#sheet [data-pct='50']")
        pg.fill("#sheet input[name=fee]", "5")
        pg.click("#sheet button[type=submit]")
        pg.wait_for_timeout(200)
        self.assertTrue(pg.evaluate("document.getElementById('sheet').open"))
        self.assertEqual(pg.inner_text("#sheet .err"), "Commissione tra 0% e 2%.")
        pg.evaluate("window.closeSheet()")
        self.assertIn("2 ingressi", pg.locator(".waPos").first.inner_text())                        # niente salvato
        pg.locator(".waPos [data-a=movs]").first.click()                                            # Storico → Modifica: margine e commissioni negativi
        pg.wait_for_selector("#sheet[open] .waMov [data-e]")
        pg.locator("#sheet .waMov [data-e]").first.click()
        pg.wait_for_selector("#sheet[open] input[name=margine]")
        for campo, vecchio in (("margine", "3271"), ("commissioni", None)):
            vecchio = vecchio or pg.input_value(f"#sheet input[name={campo}]")
            pg.fill(f"#sheet input[name={campo}]", "-5")
            pg.click("#sheet button[type=submit]")
            pg.wait_for_timeout(200)
            self.assertTrue(pg.evaluate("document.getElementById('sheet').open"), campo)
            self.assertEqual(pg.inner_text("#sheet .err"), "Margine e commissioni non possono essere negativi.", campo)
            self.assertTrue(pg.is_visible("#sheet .err"))
            pg.fill(f"#sheet input[name={campo}]", vecchio)
        self.chiudi()

    def test_3_modifica_di_un_movimento_salvato_senza_domanda(self):
        # 2,805 e 178,253 scritti dalla pagina hanno un separatore e tre cifre: sono valori salvati, non si chiede come leggerli
        pg = self.pagina(pos=[posizione("ZZZQ", lato="short", prezzo=2.805, quantita=178.253, margine=100.0)])
        pg.wait_for_selector(".waPos [data-a=movs]")
        pg.click(".waPos [data-a=movs]")
        pg.wait_for_selector("#sheet[open] .waMov [data-e]")
        pg.click("#sheet .waMov [data-e]")
        pg.wait_for_selector("#sheet[open] input[name=margine]")
        self.assertEqual([pg.input_value(f"#sheet input[name={n}]") for n in ("prezzo", "quantita", "margine")], ["2,805", "178,253", "100"])
        self.assertNotIn("Come va letto", pg.inner_text("#sheet"))
        self.assertEqual(pg.locator("#sheet [data-rd]").count(), 0)
        pg.fill("#sheet input[name=note]", "prova")
        pg.click("#sheet button[type=submit]")
        pg.wait_for_function("window.__db.wallet_movimenti[0].note === 'prova'", timeout=5000)      # salvato senza conferme
        m = pg.evaluate("window.__db.wallet_movimenti[0]")
        self.assertEqual((m["prezzo"], m["quantita"], m["margine"]), (2.805, 178.253, 100))
        # riscritto dall'utente torna ambiguo
        pg.wait_for_selector(".waPos [data-a=movs]")
        pg.click(".waPos [data-a=movs]")
        pg.wait_for_selector("#sheet[open] .waMov [data-e]")
        pg.click("#sheet .waMov [data-e]")
        pg.wait_for_selector("#sheet[open] input[name=margine]")
        pg.fill("#sheet input[name=prezzo]", "2,806")
        self.assertEqual(pg.locator("#sheet label:has(input[name=prezzo]) [data-rd]").count(), 2)
        self.chiudi()

    def test_4_eth_con_due_fonti_discordi_e_da_verificare(self):
        eth = lambda px: {"symbol": "ETHUSDT", "lastPr": px, "last": px, "ts": str(ORA - 3000), "baseVolume": "5000", "vol24h": "5000", "open24h": px}   # noqa: E731
        rete = {"bitget.com/api/v2/mix": BG(eth("1700")), "instId=ETH-USDT-SWAP": OKX(eth("3000"))}
        pg = self.pagina(pos=[posizione("ETH", lato="short", prezzo=2000.0, quantita=0.5, margine=200.0)], rete=rete)
        pg.evaluate("m => { Object.assign(R, m); window.PAGES.wallet.show(); }", MODELLO)           # W3.2 su ETH con la chiusura di ieri a 1.700
        pg.wait_for_timeout(700)                                                                    # un giro di prezzi con il modello presente
        t = pulito(pg.inner_text(".waPos"))
        self.assertIn("Prezzo da verificare: Bitget perp $1.700 (ore 15:34) e OKX perp $3.000 (ore 15:34)", t)
        self.assertNotIn("ultima chiusura", t)
        self.assertNotIn("sul margine", t)                                                          # P/L sospeso
        self.chiudi()
        pg = self.pagina(pos=[posizione("ETH", lato="short", prezzo=2000.0, quantita=0.5, margine=200.0)])   # nessuna fonte: resta la chiusura, dichiarata
        pg.evaluate("m => { Object.assign(R, m); window.PAGES.wallet.show(); }", MODELLO)
        pg.wait_for_function("document.querySelector('.waPos').innerText.includes('ultima chiusura')", timeout=5000)
        self.chiudi()

    XMR_RETE = {"binance": BN_XMR, "bitget.com/api/v2/mix": BG(BG_XMR), "okx.com": {"code": "51001", "data": [], "msg": ""}}

    def test_5_orologio_del_dispositivo_avanti_di_due_ore(self):
        # prima: età misurata con Date.now() → con l'orologio avanti di due ore tutte le fonti erano scartate
        pg = self.pagina(pos=[posizione("XMR", prezzo=300.0, quantita=1.0, margine=60.0)], rete=self.XMR_RETE, ora=ORA + 2 * 3600e3)
        pg.wait_for_function("window.__n = (window.__n || 0) + 1, document.querySelector('.waPos') && window.__n > 30", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertRegex(t, r"prezzo attuale \$328,67 Bitget perp · ore 15:33 · fonte unica")
        self.assertNotIn("non aggiornato", t)                                                       # né scartato né dichiarato fermo
        self.assertNotIn("118,7", t)
        self.chiudi()
        # solo OKX (ora dell'ultimo scambio) e Binance ferma dal 19/11: vale OKX, Binance resta scartata
        okx = {"instId": "XMR-USDT-SWAP", "last": "329.1", "open24h": "345", "vol24h": "900", "ts": str(ORA - 60e3)[:-2]}
        pg = self.pagina(pos=[posizione("XMR", prezzo=300.0, quantita=1.0, margine=60.0)], rete={"binance": BN_XMR, "instId=XMR-USDT-SWAP": OKX(okx), "okx.com/api/v5/public/time": OKX({"ts": str(ORA)})}, ora=ORA + 2 * 3600e3)
        pg.wait_for_function("window.__n = (window.__n || 0) + 1, document.querySelector('.waPos') && window.__n > 30", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertRegex(t, r"prezzo attuale \$329,10 OKX perp · ore 15:33 · fonte unica")
        self.assertNotIn("non aggiornato", t)
        self.chiudi()

    def test_5_e_6_testi(self):
        pg = self.pagina(pos=[posizione("ETH", lato="long", prezzo=2000.0, quantita=0.5, margine=200.0, strategia="W3.2")])
        pg.evaluate("m => { Object.assign(R, m); window.PAGES.wallet.show(); }", MODELLO)           # W3.2 su ETH è short: posizione nel verso opposto
        pg.wait_for_function("document.querySelector('.waPos').innerText.includes('verso opposto')", timeout=5000)
        self.assertIn("W3.2 su ETH è short: la posizione è nel verso opposto al segnale.", pulito(pg.inner_text(".waPos")))
        piede = pulito(pg.inner_text("#waFoot"))
        self.assertIn("per Bitget vale il volume a zero nelle 24 ore", piede)                        # non si promette ciò che non si controlla
        self.assertIn("secondo l'ora del server degli exchange", piede)                              # R2 M1: non più "la quotazione più recente"
        self.assertIn("di un altro exchange", piede)
        self.chiudi()


H = 3600e3


def bn(px, t):
    return {"symbol": "OLDUSDT", "lastPrice": str(px), "openPrice": str(px), "closeTime": int(t), "count": 500}


def okx(px, t, inst="OLD-USDT-SWAP"):
    return OKX({"instId": inst, "last": str(px), "open24h": str(px), "vol24h": "900", "ts": str(int(t))})


def bg(px, t):
    return BG({"lastPr": str(px), "open24h": str(px), "baseVolume": "900", "ts": str(int(t))})


class Ricontrollo2(Base):
    """Voci del ricontrollo indipendente R2 (stato/controllo/R2.md)."""

    OLD = dict(prezzo=10.0, quantita=10.0, margine=100.0, exchange="altro", mercato="spot", leva=1)

    def attesa(self, pg):
        pg.wait_for_selector(".waPos")
        pg.wait_for_timeout(700)
        return pulito(pg.inner_text(".waPos"))

    def test_m1_unica_quotazione_ferma_da_ore(self):
        # R2 M1 (S8): unica fonte Binance spot ferma da 5 ore: era mostrata come attuale ("ore 10:34"), senza avviso
        for ore, vale in ((5, False), (23, False), (30, False), (50 / 60, True)):
            pg = self.pagina(pos=[posizione("OLD", **self.OLD)], rete={"symbol=OLDUSDT": bn(12.0, ORA - ore * H)})
            t = self.attesa(pg)
            self.assertEqual("$12,00" in t, vale, ore)
            if not vale:
                self.assertRegex(t, r"prezzo attuale – inserisci", ore)
                self.assertNotIn("sul margine", t)                                                   # nessun risultato presentato come attuale
                self.assertIn("1 senza prezzo valido", pulito(pg.inner_text("#waHero")))
            self.chiudi()
        # S8c: unica fonte OKX perp ferma da 5 ore
        pg = self.pagina(pos=[posizione("OLD", prezzo=10.0, quantita=10.0, margine=50.0, exchange="OKX", leva=2)], rete={"instId=OLD-USDT-SWAP": okx(12.0, ORA - 5 * H)})
        self.assertNotIn("$12,00", self.attesa(pg))
        self.chiudi()

    def test_m1_ora_del_server_e_non_del_dispositivo(self):
        # il riferimento è l'ora del server di un exchange; l'orologio del dispositivo è solo l'ultimo ripiego
        tempo = {"bitget.com/api/v2/public/time": {"code": "00000", "requestTime": int(ORA), "data": {"serverTime": str(int(ORA))}}}
        tempo_okx = {"okx.com/api/v5/public/time": OKX({"ts": str(int(ORA))})}
        casi = [  # (orologio del dispositivo, rete, il prezzo vale?)
            (ORA - 6 * H, dict(tempo, **{"symbol=OLDUSDT": bn(12.0, ORA - 5 * H)}), False),          # dispositivo indietro: per lui la quotazione è nel futuro
            (ORA - 6 * H, dict(tempo_okx, **{"symbol=OLDUSDT": bn(12.0, ORA - 5 * H)}), False),      # Bitget non raggiungibile: l'ora la dà OKX
            (ORA + 3 * H, dict(tempo, **{"symbol=OLDUSDT": bn(12.0, ORA - 60e3)}), True),             # dispositivo avanti di 3 ore, quotazione fresca
            (ORA + 3 * H, dict(tempo_okx, **{"symbol=OLDUSDT": bn(12.0, ORA - 60e3)}), True),
            (ORA + 3 * H, {"symbol=OLDUSDT": bn(12.0, ORA - 60e3)}, False),                           # nessuna ora di rete: vale il dispositivo (ultimo ripiego)
        ]
        for i, (ora, rete, vale) in enumerate(casi):
            pg = self.pagina(pos=[posizione("OLD", **self.OLD)], rete=rete, ora=ora)
            t = self.attesa(pg)
            self.assertEqual("$12,00" in t, vale, i)
            self.assertNotIn("non aggiornato", t, i)
            self.chiudi()
        # S8e del controllore: orologio avanti di 3 ore, Bitget e OKX freschi, nessuna richiesta dell'ora: l'ora è nella risposta di Bitget
        rete = {"productType=USDT-FUTURES&symbol=XMRUSDT": bg(328.67, ORA - 60e3), "instId=XMR-USDT-SWAP": okx(327.9, ORA - 60e3, "XMR-USDT-SWAP")}
        pg = self.pagina(pos=[posizione("XMR", prezzo=300.0, quantita=1.0, margine=60.0)], rete=rete, ora=ORA + 3 * H)
        t = self.attesa(pg)
        self.assertRegex(t, r"prezzo attuale \$328,67 Bitget perp · ore 15:33 · cambia")           # confermato da OKX: nessun "fonte unica"
        self.assertNotIn("non aggiornato", t)
        self.assertNotIn("senza prezzo", pulito(pg.inner_text("#waHero")))
        self.chiudi()

    def test_m1_lettura_con_l_ora_di_riferimento(self):
        pg = self.pagina("?demo=1")
        r = pg.evaluate("""([okC]) => { const C = window.WalletCalc, ok = { code: "0", data: [okC] }, H = 3600e3, q = C.pxRead("OKX spot", ok), t = q.t;
          return [q.px, !!C.pxRead("OKX spot", ok, t + 0.99 * H), C.pxRead("OKX spot", ok, t + 1.01 * H), !!C.pxRead("OKX spot", ok, t - 5 * H),
            C.pxRead("OKX spot", { code: "0", data: [Object.assign({}, okC, { ts: "" })] }, t)]; }""", [OKX_CAT_SPOT])
        self.assertEqual(r, [0.000001279, True, None, True, None])      # senza ora: lettura grezza; oltre un'ora dal riferimento: scartata; senza l'ora della quotazione: scartata
        self.chiudi()

    def test_m1_prezzo_che_si_ferma_e_giorno_nell_etichetta(self):
        # quotazione fresca, poi la rete cade e passano due ore: avviso, e la scheda esce dal totale (R2 L3)
        rete = {"productType=USDT-FUTURES&symbol=XMRUSDT": bg(328.67, ORA - 60e3)}
        pg = self.pagina(pos=[posizione("XMR", prezzo=300.0, quantita=1.0, margine=60.0)], rete=rete)
        t = self.attesa(pg)
        self.assertIn("+$29", t)
        self.assertIn("+$29", pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(1)")))
        rete.clear()
        pg.clock.set_fixed_time((ORA + 2 * H) / 1000)
        pg.evaluate("window.PAGES.wallet.show()")
        t = self.attesa(pg)
        self.assertRegex(t, r"Prezzo non aggiornato da oltre un'ora \(Bitget perp · ore 15:33 · fonte unica\): P/L fermo a quel prezzo, fuori dal totale\.")
        tot = pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(1)"))
        self.assertIn("$0,00", tot)
        self.assertIn("parziale: 1 senza prezzo valido", tot)
        self.assertIn("(parziale)", pulito(pg.inner_text("#waHero .wkBig")))
        self.chiudi()
        # prezzo a mano di ieri (23 ore fa): l'etichetta porta il giorno, non solo "ore 16:34"
        mano = "localStorage.setItem('radarWalletPx.ZZZQ', JSON.stringify({ px: 3.8, t: %d }));" % (ORA - 23 * H)
        pg = self.pagina(pos=[posizione("ZZZQ", lato="short", prezzo=2.8, quantita=178.5714, margine=100.0)], init=mano)
        t = self.attesa(pg)
        self.assertRegex(t, r"prezzo attuale \$3,80 a mano · 3 dic 26, 16:34")
        self.assertNotIn("a mano · ore", t)
        self.chiudi()

    def test_m4_l1_profilo_chiusura_di_w32_e_ora_italiana(self):
        # R2 M4: "chiusura giornaliera del 3 dicembre" (R.date) mentre W3.2 è sulla chiusura del 4 (R.weekly.date)
        for extra, giorno in (({"weekly": {"date": "2026-12-04"}, "weekly_eth": {"date": "2026-12-02"}}, "4"), ({"weekly": {}, "weekly_eth": {"date": "2026-12-05"}}, "5"),
                              ({"weekly": None}, "3"), ({}, "3")):
            for cartella in ("", "giro/"):
                pg = self.pagina("?demo=1", vista="profilo", cartella=cartella, fuso="Asia/Tokyo")
                pg.wait_for_selector("#prDatiB .row")
                pg.evaluate("m => { Object.assign(R, m); window.PAGES.profilo.show(); }", extra)
                pg.wait_for_timeout(200)
                t = pulito(pg.inner_text("#prDatiB"))
                self.assertIn(f"chiusura giornaliera del {giorno} dicembre 2026", t, (extra, cartella))
                if cartella:
                    self.assertIn("Dati aggiornati il 4 dicembre 2026 alle ore 15:27 (ora italiana) · chiusura", t)   # R2 L1: 14:27 UTC, anche da Tokyo
                self.chiudi()

    def test_l2_senza_prezzi_niente_zeri_che_sembrano_veri(self):
        pg = self.pagina(pos=[posizione("OLD", **self.OLD)])                                        # nessuna fonte risponde
        self.attesa(pg)
        oggi = pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(2)"))
        self.assertIn("oggi (24 h)", oggi)
        self.assertIn("parziale: 1 senza prezzo valido", oggi)
        se = pulito(pg.inner_text("#waHero .waTax .waNote"))
        self.assertIn("Se chiudessi oggi", se)
        self.assertIn("Parziale: 1 senza prezzo valido.", se)
        self.chiudi()

    def test_l3_scheda_con_prezzo_dubbio_fuori_dal_totale(self):
        # XMR +$29 con prezzo buono; CAT a 0,000001279 $ contro 600 $ di media (−$60): il conto non somma in silenzio il −$60
        rete = dict(Revisione.RETE_CAT, **{"productType=USDT-FUTURES&symbol=XMRUSDT": bg(328.67, ORA - 60e3), "instId=XMR-USDT-SWAP": okx(328.5, ORA - 60e3, "XMR-USDT-SWAP")})
        rete = dict(sorted(rete.items(), key=lambda kv: -len(kv[0])))
        pos = [posizione("XMR", prezzo=300.0, quantita=1.0, margine=60.0, i=1), posizione("CAT", i=2, **Revisione.CAT_ALTRO)]
        pg = self.pagina(pos=pos, rete=rete)
        pg.wait_for_function("document.querySelectorAll('.waPos').length === 2 && document.getElementById('waOpen').innerText.includes('molto lontano')", timeout=5000)
        pg.wait_for_timeout(500)
        tot = pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(1)"))
        self.assertIn("+$29", tot)                                                                  # non −$31
        self.assertIn("parziale: 1 senza prezzo valido", tot)
        self.assertIn("$10.029", pulito(pg.inner_text("#waHero .wkBig")))
        self.assertIn("(parziale)", pulito(pg.inner_text("#waHero .wkBig")))
        self.assertIn("aperto +$29", pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(3)")))
        cat = pulito(pg.inner_text("#waP-p2"))
        self.assertIn("controlla che sia la moneta giusta. Fuori dal totale finché non lo confermi o lo cambi.", cat)
        # l'utente conferma che è la sua moneta: l'avviso sparisce e la scheda rientra nel totale
        pg.click("#waP-p2 .waWarn [data-a=px]")
        pg.wait_for_selector("#sheet[open] [data-pick='OKX spot']")
        self.assertGreaterEqual(pg.locator("#sheet [data-pick='OKX spot']").bounding_box()["height"], 44)
        pg.click("#sheet [data-pick='OKX spot']")
        pg.wait_for_function("!document.getElementById('sheet').open")
        cat = pulito(pg.inner_text("#waP-p2"))
        self.assertRegex(cat, r"prezzo attuale \$0,000001279 OKX spot, scelto da te · ore 15:33 · cambia")
        self.assertNotIn("molto lontano", cat)
        tot = pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(1)"))
        self.assertIn("−$31", tot)
        self.assertNotIn("parziale", tot)
        self.chiudi()

    def test_l4_liquidazione_prima_dello_stop_solo_quando_e_vero(self):
        # SHIB short con stop dello Scanner a 0,00000543017 (+12,2% dall'ingresso), leva massima 3
        px = {"symbol": "SHIBUSDT", "lastPr": "0.0000048", "ts": str(int(ORA - 3000)), "baseVolume": "1333936520000", "open24h": "0.0000048"}
        ok = {"instId": "SHIB-USDT-SWAP", "last": "0.0000048", "open24h": "0.0000048", "vol24h": "3665995.6", "ts": str(int(ORA - 4000))}
        rete = {"bitget.com/api/v2/mix": BG(px), "instId=SHIB-USDT-SWAP": OKX(ok)}
        for leva, margine, prima in ((5, 19.36, False), (10, 9.68, True)):                           # 5x: liquidazione a +19,4%, dopo lo stop; 10x: a +9,5%, prima
            pg = self.pagina(pos=[posizione("SHIB", lato="short", leva=leva, prezzo=4.84e-06, quantita=20_000_000.0, margine=margine, strategia="scanner")], rete=rete)
            pg.wait_for_function("document.querySelector('.waPos') && document.querySelector('.waPos').innerText.includes('stop Scanner')", timeout=5000)
            t = pulito(pg.inner_text(".waPos"))
            self.assertIn(f"Leva {leva}x oltre la massima compatibile con lo stop dello Scanner (3x): ", t)
            self.assertEqual("la liquidazione arriva prima dello stop." in t, prima, leva)
            self.assertEqual("(3x): margine di sicurezza non rispettato." in t, not prima, leva)
            self.chiudi()
        # stessa frase nel riepilogo di "Apri posizione"
        for leva, prima in ((6, False), (10, True)):                                                 # qui la leva massima viene dalla distanza dello stop: 5,5x
            pg = self.pagina(pos=[], rete=rete)
            B2Numeri.passo2(self, pg, "SHIB", "short")
            pg.wait_for_timeout(500)
            pg.fill("#sheet input[name=prezzo]", "0,00000484")
            pg.fill("#sheet input[name=importo]", "20")
            pg.fill("#sheet input[name=leva]", str(leva))
            pg.click("#sheet [data-next]")
            self.assertEqual(B2Numeri.passo(self, pg), "3")
            t = pulito(pg.inner_text("#sheet [data-step='3']"))
            self.assertIn(f"Leva {leva}x oltre la massima compatibile con lo stop (5,5x): ", t)
            self.assertEqual("la liquidazione arriverebbe prima dello stop." in t, prima, leva)
            self.assertEqual("margine di sicurezza non rispettato." in t, not prima, leva)
            self.chiudi()

    def test_l5_dollari_riconvertiti_al_cambio_di_oggi_dichiarati(self):
        # realizzato +$498 nel conto e "≈ +$497" nelle tasse: è l'importo in euro riportato in dollari al cambio di oggi, e va detto
        fx = {"amount": 1.0, "base": "USD", "rates": {"2026-12-01": {"EUR": 0.92}, "2026-12-02": {"EUR": 0.921}, "2026-12-03": {"EUR": 0.925}, "2026-12-04": {"EUR": 0.9258}}}
        p, m = posizione("XMR", prezzo=300.0, quantita=10.0, margine=600.0)
        p["stato"] = "chiusa"
        m2 = dict(m, id="m9", tipo="chiusura", data="2026-12-02T09:00:00Z", prezzo=350.0, margine=None, commissioni=2.0)
        pg = self.pagina(pos=[(p, m)], rete={"api.frankfurter.dev": fx}, init="window.__db.wallet_movimenti.push(%s);" % json.dumps(m2))
        pg.wait_for_function("document.getElementById('waHero').innerText.includes('€')", timeout=5000)
        self.assertIn("+$498", pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(3)")))        # (350 − 300) × 10 − 2
        lordo = pulito(pg.inner_text("#waHero .waTaxG > div:nth-child(1)"))
        self.assertIn("+458,66 €", lordo)                                                           # 498 × 0,921 (cambio del giorno della chiusura)
        self.assertIn("≈ +$495 al cambio di oggi", lordo)                                           # 458,66 / 0,9258
        self.chiudi()

    def test_9_apri_posizione_su_eth_prezzo_dell_exchange_e_data_della_chiusura(self):
        # nessuna posizione ETH: al passo 2 il prezzo era l'ultima chiusura (nessuna richiesta) con la data di R.date invece di quella di W3.2 su ETH
        eth = {"symbol": "ETHUSDT", "lastPr": "1650.5", "ts": str(int(ORA - 3000)), "baseVolume": "5000", "open24h": "1700"}
        for rete, prezzo, etichetta in (({"bitget.com/api/v2/mix": BG(eth)}, "1650,5", "Prezzo attuale $1.651 · Bitget perp · ore 15:34 · fonte unica"),
                                        ({}, "1700", "Prezzo attuale $1.700 · ultima chiusura · 3 dic 26, 01:00")):   # chiusura del 02/12 = 01:00 italiane del 3
            pg = self.pagina(pos=[], rete=rete)
            pg.evaluate("m => { Object.assign(R, m); R.weekly_eth.date = '2026-12-02'; }", MODELLO)
            B2Numeri.passo2(self, pg, "ETH", "short")
            pg.wait_for_timeout(600)
            self.assertEqual(pg.input_value("#sheet input[name=prezzo]"), prezzo)
            self.assertIn(etichetta, pulito(pg.inner_text("#sheet [data-src]")))
            self.assertEqual(any("symbol=ETHUSDT" in u for u in self.chieste), True)                # la richiesta all'exchange scelto parte
            self.chiudi()

    def test_9b_cambio_di_exchange_richiede_il_suo_prezzo(self):
        # verifica del sito 05/12 (D1): la seconda apertura su ETH con un altro exchange teneva il prezzo e l'etichetta del primo
        bg = {"symbol": "ETHUSDT", "lastPr": "1650.5", "ts": str(int(ORA - 3000)), "baseVolume": "5000", "open24h": "1700"}
        ok = {"instType": "SWAP", "instId": "ETH-USDT-SWAP", "last": "1640.2", "open24h": "1700", "vol24h": "5000", "ts": str(int(ORA - 3000))}
        pg = self.pagina(pos=[], rete={"bitget.com/api/v2/mix": BG(bg), "okx.com": OKX(ok)})
        pg.evaluate("m => Object.assign(R, m)", MODELLO)
        B2Numeri.passo2(self, pg, "ETH", "short")
        pg.wait_for_timeout(600)
        self.assertEqual(pg.input_value("#sheet input[name=prezzo]"), "1650,5")
        pg.click("#sheet [data-back]")
        pg.wait_for_selector("#sheet [data-step='1']:not([hidden])")
        pg.click('#sheet [data-seg="exchange"] [data-v="OKX"]')
        pg.click("#sheet [data-next]")
        pg.wait_for_selector("#sheet [data-step='2']:not([hidden])")
        pg.wait_for_timeout(600)
        self.assertEqual(pg.input_value("#sheet input[name=prezzo]"), "1640,2")
        self.assertIn("OKX perp", pulito(pg.inner_text("#sheet [data-src]")))
        self.chiudi()

    def test_10_modulo_del_capitale_testo_vero(self):
        pg = self.pagina("?demo=1", vista="profilo")
        pg.wait_for_selector("#prStrE")
        pg.click("#prStrE")
        pg.wait_for_selector("#sheet[open] input[name=cap]")
        t = pulito(pg.inner_text("#sheet .waNote"))
        self.assertNotIn("le percentuali non cambiano", t)
        self.assertIn("Le percentuali di ogni moneta restano uguali; il totale di Oggi dipende dalla quota BTC/ETH e le Opzioni dai contratti interi.", t)
        self.chiudi()

    def test_prezzo_a_mano_resta_nel_totale(self):
        # scelta dell'utente: il prezzo a mano vale finché non lo toglie, anche dopo un'ora; il totale lo dichiara
        mano = lambda a, px, ore: "localStorage.setItem('radarWalletPx.%s', JSON.stringify({ px: %s, t: %d }));" % (a, px, ORA - ore * H)   # noqa: E731
        z = posizione("ZZZQ", lato="short", prezzo=2.8, quantita=178.5714, margine=100.0, leva=1, i=1)   # a 3,80: −$179
        y = posizione("YYYQ", prezzo=10.0, quantita=10.0, margine=100.0, leva=1, i=2)                    # a 12: +$20
        pg = self.pagina(pos=[z], init=mano("ZZZQ", 3.8, 3))
        t = self.attesa(pg)
        self.assertRegex(t, r"prezzo attuale \$3,80 a mano · ore 12:34 · cambia")
        self.assertIn("Prezzo non aggiornato da oltre un'ora (a mano · ore 12:34): P/L fermo a quel prezzo.", t)   # avviso e ora di inserimento sulla scheda
        self.assertNotIn("fuori dal totale", t)
        tot = pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(1)"))
        self.assertIn("−$179", tot)
        self.assertIn("comprende 1 prezzo a mano (dal 4 dic)", tot)
        self.assertNotIn("parziale", tot)
        self.assertNotIn("(parziale)", pulito(pg.inner_text("#waHero .wkBig")))
        self.assertIn("$9.821", pulito(pg.inner_text("#waHero .wkBig")))
        self.assertIn("aperto −$179", pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(3)")))
        se = pulito(pg.inner_text("#waHero .waTax .waNote"))
        self.assertIn("−$179", se)                                                                  # anche in "Se chiudessi oggi"
        self.assertNotIn("Parziale", se)
        self.chiudi()
        # due prezzi a mano, il più vecchio di ieri; una terza moneta senza prezzo resta "parziale"
        pg = self.pagina(pos=[z, y, posizione("OLD", i=3, **self.OLD)], init=mano("ZZZQ", 3.8, 23) + mano("YYYQ", 12, 0.5))
        self.attesa(pg)
        tot = pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(1)"))
        self.assertIn("−$159", tot)                                                                 # −179 + 20
        self.assertIn("parziale: 1 senza prezzo valido · comprende 2 prezzi a mano (dal 3 dic)", tot)
        sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertLessEqual(sw, cw)
        self.chiudi()
        # un prezzo a mano fresco conta nella nota come gli altri; senza prezzi a mano nessuna nota
        pg = self.pagina(pos=[y], init=mano("YYYQ", 12, 0.5))
        self.attesa(pg)
        self.assertIn("comprende 1 prezzo a mano (dal 4 dic)", pulito(pg.inner_text("#waHero .wkFacts > div:nth-child(1)")))
        self.chiudi()
        pg = self.pagina("?demo=1")
        pg.wait_for_selector(".waPos")
        self.assertNotIn("a mano", pulito(pg.inner_text("#waHero")))
        self.chiudi()


if __name__ == "__main__":
    unittest.main()
