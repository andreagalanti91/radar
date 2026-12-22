"""CopyTrading (Wallet 3) in tempo reale (20/12/2026, solo Wallet 3 dal 22/12/2026): con la vista #seguiti aperta e la scheda visibile
radar/pages/seguiti.js interroga l'API pubblica di Hyperliquid dal browser (clearinghouseState e frontendOpenOrders ogni 20 s,
userFillsByTime ogni 60 s o quando una posizione cambia) e unisce le esecuzioni nuove alle operazioni del file orario, senza doppioni.

Due parti: funzioni pure con node (`unisci`: apre, aumenta, riduce, chiude, inversione, stesse operazioni di radar/seguiti.py su molti
casi; `movimenti`: le righe della lista; azioni degli ordini uguali a Python) e pagina vera in Chromium con l'API simulata (risposte che
cambiano fra un giro e l'altro, intervalli ridotti con window.__sgLiveTest)."""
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
A3 = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"
T0 = 1_797_000_000_000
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


def fill(tid, t, coin, side, sz, start, px, dir_, pnl=0, fee=0, oid=None):
    return {"tid": tid, "oid": oid or tid, "time": t, "coin": coin, "px": str(px), "sz": str(sz), "side": side, "dir": dir_, "startPosition": str(start),
            "closedPnl": str(pnl), "fee": str(fee), "feeToken": "USDC"}


def op_aperta(moneta, lato, q, px, t, realizzato=0.0, commissioni=0.0, funding=0.0):
    """Operazione aperta come la scrive radar/seguiti.py (una sola esecuzione d'apertura)."""
    return {"id": f"{moneta}|{t}", "moneta": moneta, "dex": "", "lato": lato, "stato": "aperta", "inizio_visibile": True, "aperta_il": S._iso(t), "chiusa_il": None,
            "durata_ore": None, "n_aggiunte": 0, "n_riduzioni": 0, "max_usd": q * px, "prezzo_ingresso": px, "prezzo_uscita": None, "realizzato": realizzato,
            "commissioni": commissioni, "funding": funding, "netto": realizzato - commissioni + funding, "netto_pct": 0.0, "residuo": q if lato == "long" else -q,
            "eventi": [[t // 1000, "a", q, px]]}


@unittest.skipUnless(NODE, "node non disponibile")
class FunzioniPure(unittest.TestCase):
    def test_apre_aumenta_riduce_chiude(self):
        casi = [("Open Long", "0", "1", "B", ["apre_long"]), ("Open Long", "2.5", "1", "B", ["aumenta_long"]),
                ("Open Short", "0.0", "3", "A", ["apre_short"]), ("Open Short", "-3", "3", "A", ["aumenta_short"]),
                ("Close Long", "5", "2", "A", ["riduce_long"]), ("Close Long", "5", "5", "A", ["chiude_long"]),
                ("Close Short", "-4", "1", "B", ["riduce_short"]), ("Close Short", "-4", "4", "B", ["chiude_short"]),
                ("Long > Short", "2", "5", "A", ["apre_short", "chiude_long"]), ("Short > Long", "-2", "5", "B", ["apre_long", "chiude_short"]),
                ("Buy", "0", "10", "B", []), ("Sell", "10", "10", "A", []),                                  # a pronti: non sono long né short
                ("Auto-Deleveraging", "3", "3", "A", ["chiude_long"]), ("Settlement", "-2", "1", "B", ["riduce_short"])]
        F = [[{"tid": 1, "oid": 1, "time": T0, "coin": "BTC", "px": "100", "sz": q, "side": s, "dir": d, "startPosition": p}] for d, p, q, s, _ in casi]
        out = node(f"console.log(JSON.stringify({json.dumps(F)}.map(f => movimenti(unisci([], f, 0)).map(m => m.az))));")
        self.assertEqual(out, [c[4] for c in casi])
        for a in {a for c in casi for a in c[4]}:   # ogni azione ha l'etichetta in italiano
            self.assertRegex(JS, rf"\b{a}: \[\"")

    def test_inversione_due_righe_e_risultato(self):
        base = [op_aperta("BTC", "long", 10, 100.0, T0 - 5 * 3600_000, realizzato=50.0, commissioni=5.0, funding=-15.0)]   # netto 30
        f = [fill(1, T0, "BTC", "A", 12, 10, 110, "Long > Short", pnl=100, fee=12)]
        out = node(f"const o = unisci({json.dumps(base)}, {json.dumps(f)}, {T0 - 1});\nconsole.log(JSON.stringify(movimenti(o).map(m => [m.az, m.q, m.v, m.res ?? null, !!m.inv, m.t])));")
        self.assertEqual(out[0], ["apre_short", 2, 220, None, True, T0])
        self.assertEqual(out[1], ["chiude_long", 10, 1100, 30 + 100 - 10, True, T0])    # risultato di tutta l'operazione, commissione in proporzione
        self.assertEqual([m[0] for m in out[2:]], ["apre_long"])

    def test_storia_e_dal_vivo_senza_doppioni(self):
        base = [op_aperta("BTC", "long", 1, 100.0, T0 - 3600_000)]
        nuovi = [fill(2, T0 + 5000, "BTC", "B", 1, 1, 101, "Open Long", oid=7), fill(3, T0 + 6000, "BTC", "B", 2, 2, 104, "Open Long", oid=7)]
        F = [fill(1, T0 - 3600_000, "BTC", "B", 1, 0, 100, "Open Long")] + nuovi + nuovi     # la prima è già nel file, le altre arrivano due volte
        out = node(f"""const b = {json.dumps(base)}, o = unisci(b, {json.dumps(F)}, {T0});
console.log(JSON.stringify({{ m: movimenti(o).map(m => [m.az, m.vivo, m.su || 0, m.v]), n: o.length, ev: o[0].eventi.length, base: b[0].eventi.length, agg: o[0].n_aggiunte, res: o[0].residuo, max: o[0].max_usd }}));""")
        self.assertEqual(out, {"m": [["aumenta_long", True, 1, 309], ["apre_long", False, 0, 100]], "n": 1, "ev": 2, "base": 1, "agg": 1, "res": 4, "max": 416})

    def test_stesse_operazioni_di_python(self):
        """Tratto di esecuzioni a caso (aumenti, riduzioni, chiusure, inversioni): il file fermo a metà + `unisci` = ricostruzione completa."""
        rnd = random.Random(20261222)
        chiavi = ("id", "moneta", "lato", "stato", "aperta_il", "chiusa_il", "n_aggiunte", "n_riduzioni", "inizio_visibile")
        casi, attesi = [], []
        for _ in range(60):
            F, pos = [], {"BTC": 0, "xyz:GOLD": 0}
            for k in range(rnd.randint(4, 40)):
                c = rnd.choice(list(pos))
                d = rnd.choice([-5, -3, -2, 2, 3, 5, -pos[c] or 4])
                F.append(fill(k + 1, T0 + k * 61_000, c, "B" if d > 0 else "A", abs(d), pos[c], 100 + rnd.randint(-9, 9), "x", pnl=rnd.randint(-50, 50), fee=1))
                pos[c] += d
            py = lambda L: json.loads(json.dumps(S.ricostruisci([S.normalizza(x) for x in L])))
            m = len(F) // 2
            casi.append([py(F[:m]), F, F[m - 1]["time"]])
            attesi.append(py(F))
        js = node(f"console.log(JSON.stringify({json.dumps(casi)}.map(([b, f, t]) => unisci(b, f, t))));")
        for a, b in zip(attesi, js):
            a, b = [sorted(L, key=lambda o: (o["aperta_il"], o["id"])) for L in (a, b)]
            self.assertEqual([[o[k] for k in chiavi] for o in a], [[o[k] for k in chiavi] for o in b])
            for x, y in zip(a, b):
                for k in ("netto", "max_usd", "residuo", "prezzo_ingresso", "prezzo_uscita"):
                    self.assertAlmostEqual(x[k] or 0, y[k] or 0, delta=.02, msg=(x["id"], k))

    def test_righe_minori_raggruppate_e_polvere_fuori(self):
        o = op_aperta("ETH", "short", 1, 3000.0, T0)
        o["eventi"] += [[T0 // 1000 + 60 * i, k, 1, 3000.0] for i, k in enumerate("++-+", 1)]
        p = dict(op_aperta("SOL", "long", 1, 10.0, T0), polvere=True)
        out = node(f"console.log(JSON.stringify(movimenti({json.dumps([o, p])}).map(m => [m.az, !!m.minore, m.su || 0, m.giu || 0, m.vsu || 0])));")
        self.assertEqual(out, [["aumenta_short", True, 3, 1, 9000], ["apre_short", False, 0, 0, 0]])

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


class MockHL:
    """API di Hyperliquid simulata: `fase` 0 = stato iniziale, 1 = inversione su BTC (long da 10 → short da 2), ordine 101 sparito, ordine
    104 nuovo; `err` = codice HTTP di ogni risposta (es. 500 o 429)."""

    def __init__(self):
        self.fase, self.err, self.calls, self.t0 = 0, None, [], int(time.time() * 1000)

    def risposta(self, b: dict):
        t, d = b["type"], b.get("dex", "")
        if t == "perpDexs":
            return [None, {"name": "xyz"}]
        if t == "allMids":
            return {"BTC": "100000", "ETH": "3000", "SOL": "150", "xyz:GOLD": "4000"} if not d else {"xyz:GOLD": "4000"}
        if t == "clearinghouseState":
            if d:
                return {"marginSummary": {"accountValue": "0"}, "assetPositions": []}
            P = [("BTC", -2 if self.fase else 10, 99000), ("ETH", -50, 3100)]
            return {"marginSummary": {"accountValue": "1000000"}, "assetPositions": [{"position": {
                "coin": c, "szi": str(q), "entryPx": str(e), "positionValue": str(abs(q) * {"BTC": 100000, "ETH": 3000}[c]),
                "unrealizedPnl": str(q * ({"BTC": 100000, "ETH": 3000}[c] - e)), "liquidationPx": None,
                "leverage": {"type": "cross", "value": 5}, "marginUsed": "1000"}} for c, q, e in P]}
        if t == "frontendOpenOrders":
            if d:
                return []
            o = lambda oid, c, s, px, sz, **k: dict({"coin": c, "side": s, "limitPx": str(px), "sz": str(sz), "origSz": str(sz), "oid": oid,
                                                     "timestamp": self.t0, "orderType": "Limit", "reduceOnly": False, "isTrigger": False}, **k)
            L = [o(101, "BTC", "A", 110000, 2), o(102, "BTC", "A", 89000, 10, triggerPx="90000", orderType="Stop Market", isTrigger=True, reduceOnly=True),
                 o(103, "ETH", "B", 2800, 50, reduceOnly=True)]
            if self.fase:
                L = L[1:] + [o(104, "ETH", "A", 3500, 10)]
            return L
        if t == "userFillsByTime":
            F = [fill(1, self.t0 - 2 * 3600_000, "ETH", "A", 50, 0, 3100, "Open Short", fee=1),           # dopo il file orario: solo dal vivo
                 fill(2, self.t0 - 73 * 3600_000, "BTC", "B", 10, 0, 99000, "Open Long", fee=2)]          # già nel file: l'API la ripete comunque
            if self.fase:
                F.append(fill(900, self.t_fill, "BTC", "A", 12, 10, 100500, "Long > Short", pnl=15000, fee=12, oid=77))
            return F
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


def documento(ora: int) -> dict:
    """Documento di Wallet 3 scritto un'ora fa: un long BTC aperto da tre giorni e un long ETH chiuso in guadagno, nient'altro."""
    t = ora - 72 * 3600_000
    ch = dict(op_aperta("ETH", "long", 10, 3000.0, t - 48 * 3600_000), stato="chiusa", chiusa_il=S._iso(t - 24 * 3600_000), durata_ore=24.0, residuo=0.0, netto=1000.0,
              netto_pct=3.33, prezzo_uscita=3100.0)
    ch["eventi"].append([(t - 24 * 3600_000) // 1000, "c", 10, 3100.0])
    ap = dict(op_aperta("BTC", "long", 10, 99000.0, t, commissioni=2.0, funding=-98.0), netto_con_aperto=9900.0)
    P = {"moneta": "BTC", "dex": "", "lato": "long", "monete": 10.0, "valore": 1e6, "ingresso": 99000.0, "prezzo_liq": None, "non_realizzato": 10000.0, "leva": 5}
    return {"indirizzo": A3, "nome": "Wallet 3", "aggiornato_ms": ora - 3600_000, "aggiornato_il": S._iso(ora - 3600_000), "copertura_dal": ch["aperta_il"], "copertura_al": S._iso(t),
            "conto": {"valore_totale": 2e6, "esposizione": 1e6, "non_realizzato": 10000.0, "per_dex": [{"dex": ""}]}, "posizioni": [P], "ordini": [], "prezzi": {"BTC": 100000.0},
            "operazioni": {"chiuse": [ch], "aperte": [ap]}, "serie": {"conto": [["2026-12-01", 1.9e6, 0], ["2026-12-02", 2e6, 1e5]]}, "quadratura": {}}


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
        dati = Path(cls.tmp.name) / "dati"
        dati.mkdir()
        (dati / f"{A3}.json").write_text(json.dumps(documento(int(time.time() * 1000))))
        (Path(cls.tmp.name) / "sito").mkdir()
        sito(Path(cls.tmp.name) / "sito", dati_pub=dati)
        cls.httpd = server(Path(cls.tmp.name) / "sito")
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

    def righe(self, pg):
        return pg.eval_on_selector_all("#sgMov .sg-mv", "R => R.map(r => [r.dataset.az, r.innerText.replace(/\\s+/g, ' '), r.classList.contains('nw')])")

    def test_movimenti_dal_vivo(self):
        pg, mock, errs, ctx = self.apri()
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        self.assertRegex(pg.inner_text("#sgLive"), r"In tempo reale · aggiornato \d\d:\d\d:\d\d")
        # storia + tempo reale: lo short ETH arriva dal vivo, il long BTC è già nel file e l'API lo ripete: una riga sola
        r = self.righe(pg)
        self.assertEqual([x[0] for x in r], ["apre_short", "apre_long", "chiude_long", "apre_long"])
        self.assertIn("dal vivo", r[0][1])
        self.assertFalse(any(x[2] for x in r))                          # niente lampeggia al primo caricamento
        self.assertRegex(r[2][1], r"Chiude long ETH .*\+\$1\.000 guadagno")
        self.assertIn("stima dal vivo", pg.inner_text("#sgHead"))
        pg.click("#sgTab_pos")
        self.assertIn("2 posizioni", pg.inner_text("#sgPos"))
        self.assertIn("dal vivo", pg.inner_text("#sgPos"))
        pg.click("#sgTab_ord")                                           # ordini con la stessa sequenza di radar/seguiti.py
        self.assertIn("3 ordini", pg.inner_text("#sgOrd"))
        sh = ""
        for m in ("BTC", "ETH"):
            pg.click(f"#sgOrd [data-xo='{m}']")
            sh += pg.inner_text("#sgOrd")
        for t in ("Riduce long", "Chiude long", "Stop loss", "Chiude short", "Se sale", "Se scende", "dal vivo"):
            self.assertIn(t, sh)
        self.assertIn("110.000", sh)
        pg.click("#sgTab_mov")
        mock.avanti()                                                    # inversione: due righe nuove, evidenziate
        pg.wait_for_function("document.querySelectorAll('#sgMov .sg-mv').length === 6", timeout=10000)
        r = self.righe(pg)
        self.assertEqual([x[0] for x in r], ["apre_short", "chiude_long", "apre_short", "apre_long", "chiude_long", "apre_long"])
        self.assertTrue(r[0][2] and r[1][2] and not r[2][2], r[:3])
        self.assertRegex(r[0][1], r"Apre short BTC .*\$201\.000 valore")
        self.assertRegex(r[1][1], r"Chiude long BTC .*\+\$14\.890 guadagno")   # −100 fino al file + 15.000 − 10 di commissione
        self.assertIn("inversione", r[0][1])
        self.assertIn("inversione", r[1][1])
        self.assertIn("Ultima mossa: apre uno short su BTC, oggi", pg.inner_text("#sgMov"))
        pg.click("#sgTab_ord")
        # ordine 101 sparito, 104 nuovo: gli ordini sono una lettura a parte, possono allinearsi un giro dopo le esecuzioni
        pg.wait_for_function("!document.getElementById('sgOrd').innerText.includes('110.000')", timeout=10000)
        self.assertEqual({c[2] for c in mock.calls if c[2]}, {A3})        # nessun altro indirizzo interrogato
        self.assertEqual(errs, [])
        ctx.close()

    def test_il_fuoco_resta_durante_gli_aggiornamenti(self):
        pg, mock, errs, ctx = self.apri()
        pg.wait_for_function("document.getElementById('v-seguiti').dataset.live === 'on'", timeout=10000)
        pg.focus("#sgMov [data-tutti]")
        mock.avanti()
        pg.wait_for_function("document.querySelectorAll('#sgMov .sg-mv').length === 6", timeout=10000)
        self.assertEqual(pg.evaluate("document.activeElement.dataset.f"), "tutti")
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
        self.assertRegex(pg.inner_text("#sgLive"), r"Dati del \d\d/\d\d/\d\d alle \d\d:\d\d, aggiornati ogni ora")
        self.assertEqual([x[0] for x in self.righe(pg)], ["apre_long", "chiude_long", "apre_long"])   # la storia resta, la riga dal vivo no
        self.assertIn("aggiornato il", pg.inner_text("#sgHead"))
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
        self.assertEqual(tipi.count("userFillsByTime"), 1)
        self.assertEqual(tipi.count("perpDexs"), 1)
        self.assertEqual(tipi.count("frontendOpenOrders"), 1)             # ordini solo sui dex attivi: qui il principale
        self.assertEqual(tipi.count("clearinghouseState"), 2)              # scoperta: principale e xyz
        n = len(mock.calls)
        pg.wait_for_timeout(3000)
        self.assertEqual(len(mock.calls), n)                              # nessun giro prima dei 20 s
        self.assertEqual(errs, [])
        ctx.close()


if __name__ == "__main__":
    unittest.main()
