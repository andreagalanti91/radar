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
        self.assertRegex(t, r"Dati aggiornati il 4 dicembre 2026 alle (ore )?15:27 · chiusura giornaliera del 3 dicembre 2026")   # 14:27 UTC in Italia
        self.assertNotIn("12:00", t)
        self.chiudi()
        pg = self.pagina("?demo=1", vista="profilo", cartella="giro/", fuso="America/New_York")
        pg.wait_for_selector("#prDatiB .row")
        self.assertRegex(pulito(pg.inner_text("#prDatiB")), r"Dati aggiornati il 4 dicembre 2026 alle (ore )?09:27 ")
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
            self.assertEqual(pg.locator("#sheet [data-pick]").count(), 0)                            # nessun prezzo a mano da togliere, nessuna scelta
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
        # soglia dichiarata: oltre −90% o oltre +900% dal prezzo medio (rapporto sotto 0,1 o sopra 10)
        for px, lontano in ((61.0, False), (59.0, True), (5990.0, False), (6010.0, True)):
            bg = {"symbol": "XMRUSDT", "lastPr": str(px), "ts": str(ORA - 2000), "baseVolume": "100", "open24h": str(px)}
            pg = self.pagina(pos=[posizione("XMR", prezzo=600.0, quantita=1.0, margine=600.0, mercato="spot", leva=1)], rete={"bitget.com/api/v2/spot": BG(bg)})
            pg.wait_for_function("document.querySelector('.waPos').innerText.includes('Bitget spot')", timeout=5000)
            self.assertEqual("molto lontano dal tuo prezzo medio" in pg.inner_text(".waPos"), lontano, px)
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
        pg = self.pagina(pos=[posizione("XMR", prezzo=300.0, quantita=1.0, margine=60.0)], rete={"binance": BN_XMR, "instId=XMR-USDT-SWAP": OKX(okx)}, ora=ORA + 2 * 3600e3)
        pg.wait_for_function("window.__n = (window.__n || 0) + 1, document.querySelector('.waPos') && window.__n > 30", timeout=5000)
        t = pulito(pg.inner_text(".waPos"))
        self.assertRegex(t, r"prezzo attuale \$329,10 OKX perp · ore 15:33 · fonte unica")
        self.assertNotIn("non aggiornato", t)
        self.chiudi()

    def test_5_eta_rispetto_alla_quotazione_piu_recente(self):
        pg = self.pagina("?demo=1")
        r = pg.evaluate("""([bgX, okC, bnX, now]) => { const C = window.WalletCalc, bg = { code: "00000", data: [bgX] }, ok = { code: "0", data: [okC] }, H = 3600e3;
          const q = C.pxRead("OKX spot", ok), tq = q.t;
          return { grezza: [q.px, C.pxRead("Binance spot", bnX).px],                                         // senza riferimento: solo lettura
            recente: !!C.pxRead("OKX spot", ok, tq, now + 2 * H),                                            // la più recente del giro, orologio avanti di 2 ore
            vecchia: C.pxRead("OKX spot", ok, tq + 1.01 * H, now),                                           // un'altra quotazione è più nuova di oltre un'ora
            limite: !!C.pxRead("OKX spot", ok, tq + 0.99 * H, now),
            sola: [C.pxRead("Binance spot", bnX, +bnX.closeTime, now), !!C.pxRead("OKX spot", ok, tq, tq + 23 * H), C.pxRead("OKX spot", ok, tq, tq + 25 * H)],
            senzaOra: C.pxRead("OKX spot", { code: "0", data: [Object.assign({}, okC, { ts: "" })] }, tq, now) }; }""", [BG_XMR, OKX_CAT_SPOT, BN_XMR, ORA])
        self.assertEqual(r["grezza"], [0.000001279, 118.7])
        self.assertTrue(r["recente"])
        self.assertIsNone(r["vecchia"])
        self.assertTrue(r["limite"])
        self.assertEqual(r["sola"], [None, True, None])       # unica quotazione ricevuta: vale l'orologio del dispositivo, con la soglia larga di 24 ore
        self.assertIsNone(r["senzaOra"])
        self.chiudi()

    def test_5_e_6_testi(self):
        pg = self.pagina(pos=[posizione("ETH", lato="long", prezzo=2000.0, quantita=0.5, margine=200.0, strategia="W3.2")])
        pg.evaluate("m => { Object.assign(R, m); window.PAGES.wallet.show(); }", MODELLO)           # W3.2 su ETH è short: posizione nel verso opposto
        pg.wait_for_function("document.querySelector('.waPos').innerText.includes('verso opposto')", timeout=5000)
        self.assertIn("W3.2 su ETH è short: la posizione è nel verso opposto al segnale.", pulito(pg.inner_text(".waPos")))
        piede = pulito(pg.inner_text("#waFoot"))
        self.assertIn("per Bitget vale il volume a zero nelle 24 ore", piede)                        # non si promette ciò che non si controlla
        self.assertIn("rispetto alla quotazione più recente", piede)
        self.assertIn("di un altro exchange", piede)
        self.chiudi()


if __name__ == "__main__":
    unittest.main()
