"""Wallet seguiti in tempo reale (20/12/2026): l'utente chiedeva «check real time per vedere movimenti»; la pagina si aggiornava una volta
all'ora (radar/seguiti.py nel workflow). Ora, con la vista #seguiti aperta e la scheda visibile, radar/pages/seguiti.js interroga l'API
pubblica di Hyperliquid dal browser (clearinghouseState e frontendOpenOrders ogni 20 s, userFillsByTime ogni 60 s), aggiorna posizioni e
ordini con le etichette di azione e mostra i «Movimenti» (esecuzioni, cambi di posizione, ordini nuovi o cancellati).

Due parti: funzioni pure con node (traduzione di `dir`, movimenti, azioni degli ordini uguali a radar/seguiti.py su molti casi) e pagina
vera in Chromium con l'API simulata (risposte che cambiano fra un giro e l'altro, intervalli ridotti con window.__sgLiveTest)."""
import json
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from radar import seguiti as S

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "radar" / "pages" / "seguiti.js").read_text()
NODE = shutil.which("node")
A1, A2, A3 = "0x2fcb6898d5a0623de19c3691904927685014c4d8", "0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f", "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"
PORTE_OCCUPATE = {8127, 8471, 8555, 8613, 8765, 8766, 9123} | set(range(8790, 8991))


def pure() -> str:
    i, j = JS.index("// ---- tempo reale: funzioni pure"), JS.index("// ---- fine funzioni pure del tempo reale")
    return JS[i:j]


def node(codice: str):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "x.js"
        p.write_text(pure() + "\n" + codice)
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(NODE, "node non disponibile")
class FunzioniPure(unittest.TestCase):
    def test_traduzione_di_dir(self):
        casi = [("Open Long", "0", "1", "B", "apre_long"), ("Open Long", "2.5", "1", "B", "aumenta_long"),
                ("Open Short", "0.0", "3", "A", "apre_short"), ("Open Short", "-3", "3", "A", "aumenta_short"),
                ("Close Long", "5", "2", "A", "riduce_long"), ("Close Long", "5", "5", "A", "chiude_long"),
                ("Close Short", "-4", "1", "B", "riduce_short"), ("Close Short", "-4", "4", "B", "chiude_short"),
                ("Long > Short", "2", "5", "A", "chiude_long_apre_short"), ("Short > Long", "-2", "5", "B", "chiude_short_apre_long"),
                ("Buy", "0", "10", "B", "compra_spot"), ("Sell", "10", "10", "A", "vende_spot"),
                ("Auto-Deleveraging", "3", "3", "A", "chiude_long"), ("Settlement", "-2", "1", "B", "riduce_short")]
        out = node(f"console.log(JSON.stringify({json.dumps(casi)}.map(c => dirAz(c[0], c[1], c[2], c[3]))));")
        self.assertEqual(out, [c[4] for c in casi])
        for c in casi:   # ogni azione ha l'etichetta in italiano
            self.assertRegex(JS, rf"\b{c[4]}: \[\"")

    def test_azioni_ordini_uguali_a_python(self):
        rnd = random.Random(20261220)
        casi = []
        for _ in range(400):
            monete = ["BTC", "ETH", "xyz:GOLD"][: rnd.randint(1, 3)]
            pos = [{"moneta": m, "monete": rnd.choice([0, 10, -10, 4, -0.5, 123.25])} for m in monete if rnd.random() < .8]
            ords = []
            for k in range(rnd.randint(1, 7)):
                ords.append({"moneta": rnd.choice(monete), "lato": rnd.choice(["compra", "vende"]), "quantita": rnd.choice([0, 1, 4, 10, 12.5, 0.25]),
                             "distanza_pct": rnd.choice([None, -12.5, -3, -0.4, 0, 2, 2, 7.25, 30]), "tipo": rnd.choice(["limite", "stop", "presa di profitto"]),
                             "riduce_solo": rnd.random() < .35, "oid": k})
                if rnd.random() < .1:
                    ords[-1]["su_tutta_la_posizione"] = True
            casi.append((pos, ords))
        js = node(f"console.log(JSON.stringify({json.dumps(casi)}.map(([p, o]) => azOrdini(o, p))));")
        chiavi = ("azione", "posizione_dopo", "quota_posizione_pct", "ruolo")
        for (pos, ords), j in zip(casi, js):
            py = S.azioni_ordini(json.loads(json.dumps(ords)), pos)
            for a, b in zip(py, j):
                self.assertEqual({k: a.get(k) for k in chiavi}, {k: b.get(k) for k in chiavi}, (pos, ords))

    def test_ordini_e_posizioni_come_python(self):
        raw_o = [{"coin": "BTC", "side": "A", "limitPx": "110000", "sz": "2", "oid": 1, "timestamp": 1, "orderType": "Limit", "reduceOnly": False, "isTrigger": False},
                 {"coin": "BTC", "side": "A", "limitPx": "89000", "triggerPx": "90000", "sz": "0", "origSz": "0", "oid": 2, "orderType": "Stop Market",
                  "reduceOnly": True, "isTrigger": True, "isPositionTpsl": True},
                 {"coin": "xyz:GOLD", "side": "B", "limitPx": "4000", "triggerPx": "4100", "sz": "1.5", "oid": 3, "orderType": "Take Profit Limit", "isTrigger": True}]
        raw_p = [{"coin": "BTC", "szi": "-1.25", "positionValue": "125000.5", "entryPx": "98000", "liquidationPx": "150000", "unrealizedPnl": "-3125.255",
                  "leverage": {"type": "cross", "value": 10}, "marginUsed": "12500"}]
        j = node(f"console.log(JSON.stringify({{o: {json.dumps(raw_o)}.map(hlOrd), p: {json.dumps(raw_p)}.map(hlPos)}}));")
        for a, b in zip([S.ordine(o) for o in raw_o], j["o"]):
            for k in ("moneta", "dex", "lato", "tipo", "prezzo", "quantita", "valore", "riduce_solo", "oid", "su_tutta_la_posizione"):
                self.assertEqual(a.get(k), b.get(k), k)
        a, b = S.posizione(raw_p[0]), j["p"][0]
        for k in ("moneta", "lato", "monete", "valore", "ingresso", "prezzo_liq", "non_realizzato", "leva", "margine_usato"):
            self.assertEqual(a[k], b[k], k)

    def test_esecuzioni_unite_e_ordine_cancellato_che_era_eseguito(self):
        f = lambda tid, t, sz, start, oid=7, d="Open Long": {"tid": tid, "time": t, "coin": "BTC", "px": "100", "sz": sz, "side": "B", "dir": d,
                                                            "startPosition": start, "oid": oid, "closedPnl": "0", "fee": "0.1"}
        out = node(f"""const mov = [{{ k: "ord-", a: "x", oids: [9, 5], n: 2 }}], visti = new Set();
const n1 = addFills(mov, {json.dumps([f(1, 1000, "1", "0"), f(2, 2000, "2", "1")])}, "x", 0, visti);
const n2 = addFills(mov, {json.dumps([f(2, 2000, "2", "1"), f(3, 9e5, "1", "3", 9, "Close Long")])}, "x", 5e5, visti);
console.log(JSON.stringify({{ n1, n2, mov }}));""")
        self.assertEqual((out["n1"], out["n2"]), (2, 1))                     # la ripetuta (tid 2) non conta
        fills = [m for m in out["mov"] if m["k"] == "fill"]
        self.assertEqual([(m["az"], m["q"], m["arr"]) for m in fills], [("apre_long", 3, 0), ("riduce_long", 1, 5e5)])
        self.assertEqual([m["oids"] for m in out["mov"] if m["k"] == "ord-"], [[5]])   # l'oid 9 è stato eseguito: non era cancellato

    def test_movimenti_di_posizione_e_ordini(self):
        out = node("""const P0 = { BTC: { monete: 10, valore: 1e6 }, ETH: { monete: -5, valore: 15000 }, SOL: { monete: 100, valore: 15000 }, DOGE: { monete: 1000, valore: 100 } };
const P1 = { BTC: { monete: 12, valore: 1.2e6 }, ETH: { monete: 3, valore: 9000 }, SOL: { monete: 103, valore: 15400 }, AVAX: { monete: -2, valore: 60 } };
const o = (oid, m, az) => ({ oid, moneta: m, azione: az, lato: "vende", tipo: "limite", prezzo: 100 + oid, quantita: 1, valore: 10, distanza_pct: 2 });
const O0 = new Map([[1, o(1, "BTC", "riduce_long")], [2, o(2, "BTC", "riduce_long")], [3, o(3, "ETH", "aumenta_short")]]);
const O1 = new Map([[1, o(1, "BTC", "riduce_long")]].concat([10, 11, 12, 13].map(k => [k, o(k, "APE", "apre_short")]), [[20, o(20, "ETH", "chiude_long")]]));
console.log(JSON.stringify({ p: posMov(P0, P1, "x", 1), o: ordMov(O0, O1, "x", 1, new Set([3])) }));""")
        p = {m["moneta"]: (m["az"], m["pct"] and round(m["pct"])) for m in out["p"]}
        self.assertEqual(p, {"BTC": ("aumenta_long", 20), "ETH": ("chiude_short_apre_long", None), "DOGE": ("chiude_long", None), "AVAX": ("apre_short", None)})
        o = sorted((m["k"], m["moneta"], m["n"], m["az"]) for m in out["o"])
        self.assertEqual(o, [("ord+", "APE", 4, "apre_short"), ("ord+", "ETH", 1, "chiude_long"), ("ord-", "BTC", 1, "riduce_long")])   # oid 3 eseguito


class MockHL:
    """API di Hyperliquid simulata: `fase` 0 = stato iniziale, 1 = esecuzione nuova (BTC Open Long, startPosition 10), long BTC da 10 a
    12 monete, ordine 101 sparito, ordine 104 nuovo; `err` = codice HTTP di ogni risposta (es. 500 o 429)."""

    def __init__(self):
        self.fase, self.err, self.calls, self.t0 = 0, None, [], int(time.time() * 1000)

    def risposta(self, b: dict):
        u, t, d = b.get("user"), b["type"], b.get("dex", "")
        if t == "perpDexs":
            return [None, {"name": "xyz"}]
        if t == "allMids":
            return {"BTC": "100000", "ETH": "3000", "SOL": "150", "xyz:GOLD": "4000"} if not d else {"xyz:GOLD": "4000"}
        if t == "clearinghouseState":
            if d:
                return {"marginSummary": {"accountValue": "0"}, "assetPositions": []}
            P = ([("BTC", 12 if self.fase else 10, 99000), ("ETH", -50, 3100)] if u == A1 else [("SOL", 100, 140)])
            return {"marginSummary": {"accountValue": "1000000"}, "assetPositions": [{"position": {
                "coin": c, "szi": str(q), "entryPx": str(e), "positionValue": str(abs(q) * {"BTC": 100000, "ETH": 3000, "SOL": 150}[c]),
                "unrealizedPnl": str(q * ({"BTC": 100000, "ETH": 3000, "SOL": 150}[c] - e)), "liquidationPx": None,
                "leverage": {"type": "cross", "value": 5}, "marginUsed": "1000"}} for c, q, e in P]}
        if t == "frontendOpenOrders":
            if d or u != A1:
                return []
            o = lambda oid, c, s, px, sz, **k: dict({"coin": c, "side": s, "limitPx": str(px), "sz": str(sz), "origSz": str(sz), "oid": oid,
                                                     "timestamp": self.t0, "orderType": "Limit", "reduceOnly": False, "isTrigger": False}, **k)
            L = [o(101, "BTC", "A", 110000, 2), o(102, "BTC", "A", 89000, 10, triggerPx="90000", orderType="Stop Market", isTrigger=True, reduceOnly=True),
                 o(103, "ETH", "B", 2800, 50, reduceOnly=True)]
            if self.fase:
                L = L[1:] + [o(104, "ETH", "A", 3500, 10)]
            return L
        if t == "userFillsByTime":
            if u != A1:
                return []
            F = [{"tid": 1, "time": self.t0 - 2 * 3600e3, "coin": "ETH", "px": "3100", "sz": "50", "side": "A", "dir": "Open Short",
                  "startPosition": "0", "oid": 50, "closedPnl": "0", "fee": "1"}]
            if self.fase:
                F.append({"tid": 900, "time": self.t_fill, "coin": "BTC", "px": "100500", "sz": "2", "side": "B", "dir": "Open Long",
                          "startPosition": "10", "oid": 77, "closedPnl": "0", "fee": "2"})
            return [f for f in F if f["time"] >= b.get("startTime", 0)]
        return {}

    def __call__(self, route):
        req = route.request
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers={"access-control-allow-origin": "*", "access-control-allow-headers": "content-type"})
        b = json.loads(req.post_data or "{}")
        self.calls.append((time.time(), b.get("type"), b.get("user")))
        h = {"access-control-allow-origin": "*", "content-type": "application/json"}
        if self.err:
            return route.fulfill(status=self.err, headers=h, body="{}")
        route.fulfill(status=200, headers=h, body=json.dumps(self.risposta(b)))

    def avanti(self):
        self.t_fill = int(time.time() * 1000)
        self.fase = 1


def report_sintetico() -> dict:
    """Report sintetico che la pagina sa disegnare (come tests/test_kokonut.py): posizioni BTC/ETH, Mercato, livelli."""
    from datetime import datetime, timezone
    sys.path.insert(0, str(ROOT / "tests"))
    import test_mercato as TM
    import test_oggi_schede as TO
    import test_pagina_leggera as TL
    from radar import mercato as M
    W0 = {k: v for k, v in TL.report()["weekly"].items() if k not in ("status", "side", "entry_px")}
    for t in W0["history"]["trades"]:
        t.update(market="perp", expo=1.0, entry_px=50000.0, exit_px=87000.0)
    rep = TM.report()
    rep["mercato"] = M.build(rep, now=datetime(2026, 11, 26, 12, tzinfo=timezone.utc))
    rep.update(date="2026-11-25", price=60458.0, weekly=dict(W0, **TO.pos(TO.BTC), market="perp", expo=0.972, flow=-1.01),
               weekly_eth=dict(W0, **TO.pos(TO.ETH, entry="2026-11-09"), market="perp", expo=0.813))
    return rep


def sito(cart: Path, report: dict | None = None, dati_pub: Path | None = None) -> Path:
    """index.html (radar.dashboard.render) + seguiti.js e seguiti/*.json; `dati_pub`: file pubblicati da mettere al posto di quelli locali."""
    from radar.dashboard import render
    if report is None:
        report = report_sintetico()
    out = render(json.loads(json.dumps(report)), cart / "index.html")
    if dati_pub:
        for f in dati_pub.glob("*.json"):
            shutil.copy(f, out.parent / "seguiti" / f.name)
    return out


def server(cart: Path):
    for _ in range(20):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Quiet, directory=str(cart)))
        if httpd.server_address[1] not in PORTE_OCCUPATE:
            break
        httpd.server_close()
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def instrada(pg, mock):
    pg.route("**/*", lambda r: mock(r) if r.request.url.startswith("https://api.hyperliquid.xyz/info")
             else r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        cls.tmp = tempfile.TemporaryDirectory()
        sito(Path(cls.tmp.name))
        cls.httpd = server(Path(cls.tmp.name))
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}/index.html?demo=1#seguiti"
        try:
            cls.pw = sync_playwright().start()
            cls.b = cls.pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            cls.httpd.shutdown()
            cls.tmp.cleanup()
            raise unittest.SkipTest(f"chromium non disponibile: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.pw.stop()
        cls.httpd.shutdown()
        cls.tmp.cleanup()

    def apri(self, w=1280, ctx=None, prove="{ stato: 400, fills: 800, max: 3200, budget: 1e6 }"):
        ctx = ctx or self.b.new_context(viewport={"width": w, "height": 900})
        mock = MockHL()
        pg = ctx.new_page()
        pg.add_init_script(f"window.__sgLiveTest = {prove};")
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        instrada(pg, mock)
        pg.goto(self.url)
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.ready === '1'", timeout=15000)
        return pg, mock, errs, ctx

    def live(self, pg):
        return pg.evaluate("document.getElementById('v-seguiti').dataset.live")

    def test_movimenti_dal_vivo(self):
        pg, mock, errs, ctx = self.apri()
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        self.assertRegex(pg.inner_text("#sgLive"), r"In tempo reale · aggiornato \d\d:\d\d:\d\d")
        mov = pg.inner_text("#sgMov")
        self.assertIn("Apre short", mov)                               # esecuzione delle ultime 24 ore (storia)
        self.assertEqual(pg.locator("#sgMov .sg-mv.nw").count(), 0)    # la storia non lampeggia
        # posizioni e ordini della scheda: dati dal vivo, etichette di azione con la stessa sequenza di radar/seguiti.py
        pg.wait_for_function("document.querySelector('#sgHead') && document.querySelector('#sgHead').innerText.includes('stima dal vivo')", timeout=10000)
        self.assertIn("2 posizioni", pg.inner_text("#sgPos"))
        # scheda Ordini (21/12/2026: schede-tabella al posto del popup): ogni scala si apre sugli ordini uno per uno
        pg.click("#sgTabs [data-tab='ord']")
        ordH = pg.inner_text("#sgOrd")
        self.assertIn("3 ordini", ordH)
        sh = ordH
        for k in pg.eval_on_selector_all("#sgOrd [data-xp='ord']", "B => B.map(b => b.dataset.xk)"):
            pg.click(f"#sgOrd [data-xp='ord'][data-xk='{k}']")
            sh += pg.inner_text("#sgOrd")
        for t in ("Riduce long", "Chiude long", "Stop loss", "Chiude short", "dal vivo"):
            self.assertIn(t, sh)
        pg.click("#sgTabs [data-tab='pos']")
        mock.avanti()
        pg.wait_for_function("document.querySelector('#sgMov').innerText.includes('Aumenta long') && document.querySelector('#sgMov').innerText.includes('ordine cancellato')"
                             " && document.querySelector('#sgMov').innerText.includes('eseguito')", timeout=10000)
        righe = pg.eval_on_selector_all("#sgMov .sg-mv", "R => R.map(r => [r.dataset.k, r.innerText.replace(/\\s+/g, ' '), r.classList.contains('nw')])")
        k = {}
        for kind, txt, nw in righe:
            k.setdefault(kind, []).append((txt, nw))
        self.assertTrue(any("BTC" in t and "Aumenta long" in t and "acquisto 2 a 100.500" in t and nw for t, nw in k["fill"]), k["fill"])
        self.assertTrue(any("BTC" in t and "da 10 a 12" in t and "+20%" in t for t, _ in k["pos"]), k.get("pos"))
        self.assertTrue(any("BTC" in t and "110.000" in t and "Riduce long" in t for t, _ in k["ord-"]), k.get("ord-"))
        self.assertTrue(any("ETH" in t and "Aumenta short" in t for t, _ in k["ord+"]), k.get("ord+"))
        pg.wait_for_function("document.querySelector('#sgPos').innerText.includes('$1,20 M')", timeout=5000)   # valore dal vivo del long da 12
        self.assertEqual(errs, [])
        ctx.close()

    def test_errore_pausa_con_backoff_e_ripresa(self):
        pg, mock, errs, ctx = self.apri()
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        mock.err = 429
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'err'", timeout=5000)
        self.assertRegex(pg.inner_text("#sgLive"), r"Tempo reale in pausa, riprovo alle \d\d:\d\d")
        n0 = len(mock.calls)
        pg.wait_for_timeout(7000)
        t = sorted({round(c[0], 1) for c in mock.calls[n0:] if c[1] == "clearinghouseState"})
        giri = [t[0]] + [b for a, b in zip(t, t[1:]) if b - a > .3]    # un giro = richieste ravvicinate
        gap = [b - a for a, b in zip(giri, giri[1:])]
        self.assertGreaterEqual(len(gap), 1, giri)
        self.assertGreater(gap[0], 1.2)                                  # 0,8 s → 1,6 s → 3,2 s (tetto): mai al passo normale di 0,4 s
        if len(gap) > 1:
            self.assertGreater(gap[1], gap[0] * 1.4)
        mock.err = None
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=8000)
        self.assertEqual(errs, [])
        ctx.close()

    def test_scheda_nascosta_e_altra_vista_niente_richieste(self):
        pg, mock, errs, ctx = self.apri()
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        pg.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange'))")
        pg.wait_for_timeout(1000)                                         # un giro già partito può finire
        n0 = len(mock.calls)
        pg.wait_for_timeout(2000)
        self.assertEqual(len(mock.calls), n0)
        pg.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); document.dispatchEvent(new Event('visibilitychange'))")
        pg.wait_for_timeout(1200)
        self.assertGreater(len(mock.calls), n0)
        pg.evaluate("location.hash = '#oggi'")
        pg.wait_for_timeout(1000)
        n1 = len(mock.calls)
        pg.wait_for_timeout(2000)
        self.assertEqual(len(mock.calls), n1)
        pg.evaluate("location.hash = '#seguiti'")
        pg.wait_for_timeout(1200)
        self.assertGreater(len(mock.calls), n1)
        self.assertEqual(errs, [])
        ctx.close()

    def test_niente_richieste_dietro_la_schermata_di_accesso(self):
        """Verifica sul sito del 20/12/2026: con «Accedi a RadarSignal» a schermo (#authGate visibile: non autenticati o sessione
        scaduta) la pagina interrogava Hyperliquid (54 richieste in 30 s). Ora si ferma e riparte quando l'accesso si chiude."""
        pg, mock, errs, ctx = self.apri()
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        pg.evaluate("document.getElementById('authGate').hidden = false")
        pg.wait_for_timeout(1000)                                         # un giro già partito può finire
        n0 = len(mock.calls)
        pg.wait_for_timeout(2000)
        self.assertEqual(len(mock.calls), n0)
        pg.evaluate("document.getElementById('authGate').hidden = true")
        pg.wait_for_timeout(1200)
        self.assertGreater(len(mock.calls), n0)
        self.assertEqual(errs, [])
        ctx.close()

    def test_interruttore_spegne_e_ricorda(self):
        ctx = self.b.new_context(viewport={"width": 400, "height": 860})
        pg, mock, errs, _ = self.apri(ctx=ctx)
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        sw = pg.locator("#sgLive [role=switch]")
        self.assertEqual(sw.get_attribute("aria-checked"), "true")
        sw.click()
        self.assertEqual(self.live(pg), "off")
        self.assertEqual(sw.get_attribute("aria-checked"), "false")
        self.assertRegex(pg.inner_text("#sgLive"), r"Dati dell'ultimo giro orario delle \d\d:\d\d")
        self.assertIn("Tempo reale spento", pg.inner_text("#sgMov"))
        pg.wait_for_timeout(800)
        n0 = len(mock.calls)
        pg.wait_for_timeout(1500)
        self.assertEqual(len(mock.calls), n0)
        pg.close()
        pg2, mock2, errs2, _ = self.apri(ctx=ctx)                       # stesso browser: la scelta resta
        pg2.wait_for_timeout(1500)
        self.assertEqual(self.live(pg2), "off")
        self.assertEqual(mock2.calls, [])
        pg2.locator("#sgLive [role=switch]").click()
        pg2.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        w = pg2.evaluate("document.documentElement.scrollWidth")
        self.assertLessEqual(w, 400)                                     # niente scorrimento orizzontale a 400 px
        self.assertEqual(errs + errs2, [])
        ctx.close()

    def test_peso_per_minuto_con_gli_intervalli_veri(self):
        # intervalli veri (20 s / 60 s): il primo giro (scoperta dei dex + esecuzioni delle 24 ore) resta sotto il tetto della pagina
        pg, mock, errs, ctx = self.apri(prove="{}")
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=15000)
        peso = int(pg.evaluate("document.getElementById('v-seguiti').dataset.sgPeso"))
        tipi = [c[1] for c in mock.calls]
        P = {"clearinghouseState": 2, "allMids": 2, "perpDexs": 20, "frontendOpenOrders": 20, "userFillsByTime": 20}
        self.assertEqual(peso, sum(P[t] for t in tipi))
        self.assertLess(peso, 600)
        self.assertEqual(tipi.count("userFillsByTime"), 3)
        self.assertEqual(tipi.count("perpDexs"), 1)
        # ordini solo sui dex attivi: il principale per tutti, più quelli dove il file orario del wallet aperto ha ordini (es. xyz)
        self.assertLessEqual(tipi.count("frontendOpenOrders"), 6)
        self.assertEqual(tipi.count("clearinghouseState"), 6)              # scoperta: 2 dex (principale e xyz) × 3 wallet
        n = len(mock.calls)
        pg.wait_for_timeout(3000)
        self.assertEqual(len(mock.calls), n)                              # nessun giro prima dei 20 s
        self.assertEqual(errs, [])
        ctx.close()


if __name__ == "__main__":
    unittest.main()
