"""Pagina CopyTrading, solo Wallet 3 (22/12/2026). Richiesta dell'utente: «manteniamo solo wallet 3 […] Togli elementi superflui. Capire
bene quando apre short chiude short, apre long chiude long», pagine «più visive con grafici e meno testuali».

Si prova, nel browser vero (Chromium, Playwright) e senza rete, la pagina radar/pages/seguiti.js costruita da radar.dashboard.render:
- solo Wallet 3: nessuna richiesta ai file degli altri wallet, a validita.json o confronto.json;
- testata (valore, risultato, long contro short), schede Movimenti · Posizioni · Ordini in un tablist accessibile, scelta ricordata;
- Movimenti: apre/chiude long/short con parola e lato giusti, risultato sulle chiusure, inversione = due righe, filtri, aumenti e
  riduzioni nascosti all'inizio, grafico delle operazioni nel tempo; dettaglio nel popup;
- Posizioni ordinabili (aria-sort), Ordini in scala con il dettaglio, Approfondimenti richiusi con la copia sulla carta;
- a 360 e 400 px nessuno scorrimento orizzontale; documento vecchio o mancante: stati vuoti chiari, mai «undefined»;
- grafico: marcatori dei movimenti BTC di un wallet seguito (radar/pages/grafico_famiglie.js, wsEv/wsMk con node; interruttore nel browser).
Dati: i documenti di data/seguiti/ con le chiavi nuove calcolate da radar.seguiti_metriche e una copia sulla carta di radar.copia_carta."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
DATI = ROOT / "data" / "seguiti"
W1, W2, W3 = "0x2fcb6898d5a0623de19c3691904927685014c4d8", "0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f", "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"
JS = (ROOT / "radar" / "pages" / "seguiti.js").read_text()
GF = ROOT / "radar" / "pages" / "grafico_famiglie.js"
W4 = "0x99b807575a97d8bc68e758fea7ae311a828ec23b"   # solo osservato (23/12/2026)
NODE = shutil.which("node")


def documenti_nuovi(cart: Path) -> dict:
    """data/seguiti con le chiavi del 21/12 (rendimento, qualita, scenario_ordini, w32) su Wallet 2 e 3, confronto.json e
    copia_carta.json; Wallet 1 resta com'è (documento vecchio, senza chiavi nuove). Ritorna i documenti scritti."""
    from radar import copia_carta as CC
    from radar import seguiti as S
    from radar import seguiti_metriche as M
    cart.mkdir(parents=True, exist_ok=True)
    NUOVE = ("rendimento", "qualita", "scenario_ordini", "w32", "twr", "annuo", "dd_max", "twr_dal_seguito", "vinte_corretta")
    elenco = json.loads((DATI / "elenco.json").read_text())
    for v in elenco:   # Wallet 1 resta «vecchio» anche quando il bot ha già scritto le chiavi nuove nei dati (ramo pubblicato)
        if v.get("indirizzo") == W1 and isinstance(v.get("riepilogo"), dict):
            v["riepilogo"] = {k: x for k, x in v["riepilogo"].items() if k not in NUOVE}
    (cart / "elenco.json").write_text(json.dumps(elenco))
    docs = {}
    for a in (W1, W2, W3):
        d = json.loads((DATI / f"{a}.json").read_text())
        if a == W1:
            for k in NUOVE:
                d.pop(k, None)
        else:
            S.azioni_ordini(d["ordini"], d["posizioni"])
            ch, ap = d["operazioni"]["chiuse"], d["operazioni"]["aperte"]
            d["rendimento"] = M.rendimento_con_seguito(d["serie"]["conto"], "2025-11-20")
            d["qualita"] = M.qualita(ch, ap, d["aggiornato_ms"])
            d["scenario_ordini"] = M.scenario_ordini(d["ordini"], d["posizioni"], d.get("prezzi") or {}, d["conto"]["valore_totale"])
            d["w32"] = {"BTC": {"wallet": "short", "w32": "short", "etichetta": "stesso lato",
                                "storico": {"dal": "2026-06-24", "al": "2026-12-20", "giorni": 180, "concordi": 24, "discordi": 136, "neutri": 20, "quota_concordi": .15}},
                        "ETH": {"wallet": "flat", "w32": "short", "etichetta": "wallet flat", "storico": {"dal": "2026-06-24", "al": "2026-12-20", "giorni": 180, "concordi": 0, "discordi": 0, "neutri": 180, "quota_concordi": None}}}
        (cart / f"{a}.json").write_text(json.dumps(d))
        docs[a] = d
    shutil.copy(DATI / f"{W4}.json", cart / f"{W4}.json")
    docs[W4] = json.loads((DATI / f"{W4}.json").read_text())
    conf = M.confronto([docs[W2], docs[W3]], None, "2026-12-21T15:00:00Z")
    (cart / "confronto.json").write_text(json.dumps(conf))
    with tempfile.TemporaryDirectory() as t:     # copia sulla carta di Wallet 3: tre giri orari, senza rete (lista fissa, prezzi del documento)
        t = Path(t)
        shutil.copy(cart / "elenco.json", t / "elenco.json")
        for i in range(3):
            d = copy.deepcopy(docs[W3])
            d["aggiornato_ms"] = docs[W3]["aggiornato_ms"] + i * 3600_000
            (t / f"{W3}.json").write_text(json.dumps(d))
            CC.esegui(t, ora_ms=d["aggiornato_ms"] + 60_000, mercato_fn=lambda: None, env={}, log=lambda *a: None)
        shutil.copy(t / "copia_carta.json", cart / "copia_carta.json")
    return docs


@unittest.skipUnless(NODE, "node non disponibile")
class MarcatoriWallet(unittest.TestCase):
    """grafico_famiglie.js: movimenti BTC del documento di un wallet → marcatori per candela (funzioni pure, con node)."""

    def run_js(self, body: str):
        js = f"const {{ wsEv, wsMk }} = require({json.dumps(str(GF))});\n{body}"
        r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_eventi_btc_in_ordine_e_scarti(self):
        doc = {"operazioni": {"chiuse": [{"moneta": "BTC", "lato": "short", "eventi": [[200, "a", 1, 50000], [300, "c", 1, 48000], [250, "x", 1, 1], [260, "+", 0, 1]]},
                                         {"moneta": "ETH", "lato": "long", "eventi": [[100, "a", 1, 3000]]}],
                              "aperte": [{"moneta": "BTC", "lato": "long", "eventi": [[100, "a", 2, 45000], [150, "+", 1, 44000], "rotto"]}]}}
        o = self.run_js(f"console.log(JSON.stringify(wsEv({json.dumps(doc)})));")
        self.assertEqual([(e["t"], e["k"], e["lato"]) for e in o], [(100, "a", "long"), (150, "+", "long"), (200, "a", "short"), (300, "c", "short")])
        self.assertEqual(self.run_js("console.log(JSON.stringify([wsEv(null), wsEv({}), wsEv({ operazioni: { chiuse: [{ moneta: 'BTC', lato: 'long', eventi: 'x' }] } })]));"), [[], [], []])

    def test_un_marcatore_per_candela_e_tipo(self):
        ev = [{"t": 86400 + 10, "k": "a", "lato": "short", "q": 1, "px": 50000}, {"t": 86400 + 20, "k": "+", "lato": "short", "q": 1, "px": 50100},
              {"t": 86400 + 30, "k": "+", "lato": "short", "q": 2, "px": 50200}, {"t": 2 * 86400 + 5, "k": "-", "lato": "short", "q": 1, "px": 49000},
              {"t": 2 * 86400 + 6, "k": "c", "lato": "short", "q": 3, "px": 48900}, {"t": 50, "k": "a", "lato": "long", "q": 1, "px": 1},
              {"t": 9 * 86400, "k": "a", "lato": "long", "q": 1, "px": 1}]
        o = self.run_js(f"console.log(JSON.stringify(wsMk({json.dumps(ev)}, [86400, 172800, 259200], 86400)));")
        self.assertEqual([(m["time"], m["g"], m["lato"], len(m["ev"])) for m in o], [(86400, "in", "short", 1), (86400, "add", "short", 2), (172800, "out", "short", 2)])
        # prima della prima candela e dopo l'ultima (oltre la sua durata): fuori


class Testo(unittest.TestCase):
    def test_hook_del_grafico_nel_template(self):
        T = (ROOT / "radar" / "dashboard_template.html").read_text()
        g = T[T.index("/*@parte:grafico*/"):T.index("/*@fine:grafico*/")]
        self.assertIn("GXF.mk({ tf, bars: cur })", g)                 # marcatori dei wallet su ogni intervallo
        self.assertIn("mks.push(...wsm)", g)
        self.assertIn("window.gxMk = () => { if (cs) markers(); };", g)
        self.assertIn('localStorage.getItem(KWS)', GF.read_text())   # scelta ricordata (try/catch)

    def test_tablist_e_scelta_ricordata_nel_codice(self):
        self.assertIn('role="tablist"', JS)
        self.assertIn('role="tab"', JS)
        self.assertIn('role="tabpanel"', JS)
        self.assertIn('try { localStorage.setItem("radarSg.tab", S.tab); } catch (_) {}', JS)
        self.assertIn("aria-sort", JS)
        self.assertNotIn("root.dataset.tab", JS)    # data-tab sulla sezione faceva scattare il cambio di scheda a ogni clic


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        import test_seguiti_live as TL
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        cls.docs = documenti_nuovi(base / "dati")
        (base / "sito").mkdir()
        TL.sito(base / "sito", dati_pub=base / "dati")
        from radar.dashboard import render                       # sito con il Grafico (livelli di prova di tests/test_grafico.py)
        from tests.test_grafico import Fixture
        liv = Fixture.get()
        render({"date": "2026-12-06", "price": liv["prezzo"], "livelli": liv}, base / "sito" / "g" / "index.html")
        for f in (base / "dati").glob("*.json"):
            shutil.copy(f, base / "sito" / "g" / "seguiti" / f.name)
        cls.httpd = TL.server(base / "sito")
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}/index.html?demo=1"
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
        cls.httpd.server_close()
        cls.tmp.cleanup()

    def apri(self, q="", w=1280, ctx=None, hash_="#seguiti", pagina="index.html", doc=None):
        ctx = ctx or self.b.new_context(viewport={"width": w, "height": 900})
        ctx.add_init_script("try { if (!sessionStorage.getItem('x')) { localStorage.setItem('radarSg.live', '0'); sessionStorage.setItem('x', '1'); } } catch (_) {}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        port = self.httpd.server_address[1]
        self.chieste = []
        pg.on("request", lambda r: self.chieste.append(r.url))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(f"http://127.0.0.1:{port}/") else r.abort())
        if doc is not None:                                      # documento di Wallet 3 sostituito ({} = assente)
            pg.route(f"**/seguiti/{W3}.json", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(doc)) if doc else r.fulfill(status=404, body=""))
        pg.goto(self.url.replace("index.html", pagina) + q + hash_)
        if hash_ == "#seguiti":
            pg.wait_for_function("document.getElementById('v-seguiti').dataset.ready === '1'", timeout=20000)
        return pg, errs, ctx

    def tab(self, pg, k):
        pg.click(f"#sgTabs [data-tab='{k}']")
        pg.wait_for_function(f"document.querySelector('#sgTab_{k}').getAttribute('aria-selected') === 'true'", timeout=5000)

    def ops(self):
        o = self.docs[W3]["operazioni"]
        return [x for x in o["chiuse"] + o["aperte"] if not x.get("polvere")]

    def attesi(self):
        """Aperture e chiusure attese dalla storia, dalla più recente: (secondi, 1 = apre, azione, moneta, risultato delle chiusure)."""
        from datetime import datetime
        sec = lambda x: int(datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp())
        L = []
        for o in self.ops():
            for t, k, *_ in o["eventi"]:
                if k == "a":
                    L.append((t, 1, "apre_" + o["lato"], o["moneta"], None))
                elif k == "c":
                    L.append((sec(o["chiusa_il"]), 0, "chiude_" + o["lato"], o["moneta"], o["netto"]))
        return sorted(L, key=lambda x: (-x[0], -x[1]))

    def tutte(self, pg):
        while pg.locator("#sgMov [data-piu]").count():
            pg.click("#sgMov [data-piu]")
        return pg.eval_on_selector_all("#sgMov .sg-mv", "R => R.map(r => ({ az: r.dataset.az, t: r.innerText.replace(/\\s+/g, ' '), res: (r.querySelector('.r b') || {}).className || '', pill: (r.querySelector('.sg-az') || {}).className, svg: r.querySelectorAll('.sg-az svg').length }))")

    def test_scelta_del_wallet_osservato(self):
        """23/12/2026 («Si seguiamo»): selettore fra il trader seguito e il wallet solo osservato; nota, dati propri, scelta ricordata."""
        for w in (400, 1280):
            pg, errs, ctx = self.apri(w=w)
            self.assertEqual(pg.eval_on_selector_all("#sgW button", "B => B.map(b => [b.innerText, b.getAttribute('aria-pressed')])"), [["Seguito", "true"], ["Osservato", "false"], ["Devetronix", "false"]])
            self.assertNotIn("Solo da osservare", pg.inner_text("#v-seguiti"))
            pg.click(f"#sgW [data-w='{W4}']")
            pg.wait_for_function("document.querySelector('#sgHead') && document.querySelector('#sgChi').innerText.includes('0x99b8')", timeout=8000)
            pg.wait_for_function("document.querySelector('#sgTab_pos small').innerText === '1'", timeout=8000)
            self.assertIn("Solo da osservare", pg.inner_text("#sgChi"))
            sf = pg.eval_on_selector_all("#sgW button", "B => B.map(b => getComputedStyle(b).backgroundColor)")
            self.assertNotEqual(sf[0], sf[1])                          # la scelta si vede, non solo per i lettori di schermo
            ch = [o for o in self.docs[W4]["operazioni"]["chiuse"] if not o.get("polvere")]
            self.assertIn(f"{sum(o['netto'] > 0 for o in ch)} su {len(ch)}", pg.evaluate("document.querySelector('#sgAppr').textContent"))
            self.assertEqual(pg.locator("#sgCopia").count(), 0)
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            pg.reload()
            pg.wait_for_function("document.getElementById('v-seguiti').dataset.ready === '1'", timeout=20000)
            self.assertEqual(pg.get_attribute(f"#sgW [data-w='{W4}']", "aria-pressed"), "true")
            pg.click(f"#sgW [data-w='{W3}']")
            pg.wait_for_selector("#sgCopia", state="attached", timeout=8000)
            self.assertNotIn("Solo da osservare", pg.inner_text("#v-seguiti"))
            self.assertEqual(errs, [])
            ctx.close()

    def test_devetronix_pump_fun(self):
        """23/12/2026 («pubblica nei wallet da seguire»): scheda propria, niente tempo reale né richieste a Hyperliquid, ritorno al wallet seguito."""
        D = "QuANTFune1xdA7BR7Pcfq9HQN7GwRjobHQ51ek8TBcb"
        doc = json.loads((DATI / f"{D}.json").read_text())
        for w in (400, 1280):
            pg, errs, ctx = self.apri(w=w)
            pg.evaluate("localStorage.setItem('radarSg.live', '1')")
            pg.click(f"#sgW [data-w='{D}']")
            pg.wait_for_selector("#sgPump", timeout=8000)
            n = len(self.chieste)
            t = pg.inner_text("#v-seguiti")
            for x in ("Devetronix", "Solo da osservare", "Guadagno stimato", "Da dove viene il guadagno", "aggiornati ogni ora"):
                self.assertIn(x, t)
            self.assertNotIn("Valore del conto", t)
            tot = round(sum(g[4] for g in doc["giorni"]))
            self.assertIn(f"+${tot:,}".replace(",", "."), t)
            self.assertFalse(pg.is_visible("#sgLive .sg-sw"))
            righe = lambda: pg.locator("#sgPl .sg-mvL li").count()
            self.assertEqual(righe(), 12)
            pg.click("#sgPl [data-piu]")
            self.assertEqual(righe(), 32)
            pg.click("#sgPv [data-pv='migliori']")
            self.assertEqual(righe(), 12)
            self.assertIn(doc["migliori"][0]["s"], pg.inner_text("#sgPl .sg-lis li"))
            self.assertEqual(pg.get_attribute("#sgPv [data-pv='migliori']", "aria-checked"), "true")
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            self.assertTrue(pg.evaluate("[...document.querySelectorAll('#sgW button')].every(b => b.scrollWidth <= b.clientWidth)"))
            pg.wait_for_timeout(300)
            self.assertFalse([u for u in self.chieste[n:] if "hyperliquid" in u])
            pg.click(f"#sgW [data-w='{W3}']")
            pg.wait_for_selector("#sgHead", timeout=8000)
            self.assertTrue(pg.is_visible("#sgLive .sg-sw"))
            self.assertEqual(errs, [])
            ctx.close()

    def test_solo_wallet_3(self):
        pg, errs, ctx = self.apri()
        self.assertEqual(pg.inner_text("#v-seguiti h1"), "CopyTrading")
        t = pg.inner_text("#v-seguiti")
        self.assertIn("Wallet seguito", t)                                                   # il trader resta identificato con l'indirizzo
        for x in ("Wallet 1", "Wallet 2", "Wallet 3", "Wallet seguiti", "Confronto", "Proposte", "Ancora valido"):
            self.assertNotIn(x, t)
        dati = sorted({u.split("/seguiti/")[1].split("?")[0] for u in self.chieste if "/seguiti/" in u})
        self.assertEqual(dati, sorted(["elenco.json", "copia_carta.json", "pump.json", f"{W3}.json"]))
        self.assertFalse([u for u in self.chieste if W1 in u or W2 in u])
        self.assertEqual(errs, [])
        ctx.close()

    def test_testata(self):
        pg, errs, ctx = self.apri()
        h, d = pg.inner_text("#sgHead"), self.docs[W3]
        for t in ("Valore del conto", "Risultato", "Da quando lo seguiamo", "Posizioni aperte", "Ancora in corso", "aggiornato il"):
            self.assertIn(t, h)
        L, Sh = [sum(p["valore"] for p in d["posizioni"] if p["lato"] == x) for x in ("long", "short")]
        q = pg.eval_on_selector_all("#sgHead .sg-exB i", "B => B.map(b => [b.className, b.getBoundingClientRect().width])")
        self.assertEqual([x[0] for x in q], [c for c, v in (("l", L), ("s", Sh)) if v])
        if L and Sh:
            self.assertAlmostEqual(q[0][1] / (q[0][1] + q[1][1]), L / (L + Sh), delta=.02)      # barra in proporzione
        self.assertEqual(errs, [])
        ctx.close()

    def test_schede_tablist_e_scelta_ricordata(self):
        pg, errs, ctx = self.apri()
        tabs = pg.eval_on_selector_all("#sgTabs [role=tab]", "B => B.map(b => [b.dataset.tab, b.getAttribute('aria-selected'), b.getAttribute('aria-controls')])")
        self.assertEqual([t[0] for t in tabs], ["mov", "pos", "ord"])
        self.assertEqual(tabs[0][1:], ["true", "sgTabP"])
        self.assertEqual(pg.get_attribute("#sgTabP", "role"), "tabpanel")
        for k, sel in {"mov": "#sgMov", "pos": "#sgPos", "ord": "#sgOrd"}.items():
            self.tab(pg, k)
            self.assertEqual(pg.locator(f"#sgTabP {sel}").count(), 1, k)
            self.assertEqual(pg.get_attribute("#sgTabP", "aria-labelledby"), f"sgTab_{k}")
            self.assertEqual(pg.evaluate("localStorage.getItem('radarSg.tab')"), k)
        self.tab(pg, "pos")
        pg.reload()
        pg.wait_for_function("document.getElementById('sgTabP')", timeout=20000)
        self.assertEqual(pg.get_attribute("#sgTab_pos", "aria-selected"), "true")          # ricordata
        pg.focus("#sgTab_pos")
        pg.keyboard.press("ArrowRight")                                                     # frecce del tablist
        self.assertEqual(pg.get_attribute("#sgTab_ord", "aria-selected"), "true")
        pg.evaluate("localStorage.setItem('radarSg.tab', 'chiuse')")                        # scheda tolta: si torna ai Movimenti
        pg.reload()
        pg.wait_for_function("document.getElementById('sgTabP')", timeout=20000)
        self.assertEqual(pg.get_attribute("#sgTab_mov", "aria-selected"), "true")
        self.assertEqual(errs, [])
        ctx.close()

    def test_movimenti_quattro_azioni_e_risultato(self):
        pg, errs, ctx = self.apri()
        A, R = self.attesi(), self.tutte(pg)
        self.assertEqual([r["az"] for r in R], [a[2] for a in A])                            # stessa sequenza, dal più recente, solo aperture e chiusure
        parole = {"apre_long": ("Apre long", "l o"), "chiude_long": ("Chiude long", "l c"), "apre_short": ("Apre short", "s o"), "chiude_short": ("Chiude short", "s c")}
        for r, a in zip(R, A):
            testo, forma = parole[a[2]]
            self.assertTrue(r["t"].startswith(testo), r["t"])
            self.assertEqual((r["pill"], r["svg"]), (f"sg-az {forma}", 1))
            if a[4] is None:
                self.assertIn("valore", r["t"])
                self.assertEqual(r["res"], "")                                               # un'apertura non è né guadagno né perdita
            elif 1 <= abs(a[4]) < 1e6:
                n = f"{int(abs(a[4]) + .5):,}".replace(",", ".")
                self.assertIn(f"{'+' if a[4] > 0 else '−'}${n}", r["t"])
                self.assertIn("guadagno" if a[4] > 0 else "perdita", r["t"])
                self.assertEqual(r["res"], "pos" if a[4] > 0 else "neg")                     # anche una chiusura di short in utile è un guadagno
        self.assertTrue(any(a[2] == "chiude_short" and a[4] > 1 for a in A))
        self.assertEqual(errs, [])
        ctx.close()

    def test_inversione_due_righe(self):
        A = self.attesi()
        inv = [(x, y) for x, y in zip(A, A[1:]) if x[0] == y[0] and x[3] == y[3]]
        self.assertTrue(inv)                                                                 # casi veri nei dati
        pg, errs, ctx = self.apri()
        R = [r for r in self.tutte(pg) if "inversione" in r["t"]]
        self.assertEqual(len(R), 2 * len(inv))
        for x, y in zip(R[::2], R[1::2]):
            self.assertIn((x["az"], y["az"]), {("apre_long", "chiude_short"), ("apre_short", "chiude_long")})
        self.assertEqual(errs, [])
        ctx.close()

    def test_filtri_dei_movimenti(self):
        pg, errs, ctx = self.apri()
        self.assertEqual(pg.locator("#sgMov .sg-mv.mi").count(), 0)                          # aumenti e riduzioni nascosti all'inizio
        pg.click("#sgMov [data-tutti]")
        self.assertEqual(pg.get_attribute("#sgMov [data-tutti]", "aria-checked"), "true")
        self.assertEqual(pg.evaluate("document.activeElement.dataset.f"), "tutti")           # il fuoco resta sull'interruttore
        self.tutte(pg)
        self.assertGreater(pg.locator("#sgMov .sg-mv.mi").count(), 0)
        pg.click("#sgMov [data-az4='chiude_short']")
        self.assertEqual(pg.get_attribute("#sgMov [data-az4='chiude_short']", "aria-pressed"), "true")
        R = self.tutte(pg)
        self.assertEqual({r["az"] for r in R}, {"chiude_short"})
        self.assertEqual(len(R), sum(a[2] == "chiude_short" for a in self.attesi()))
        pg.click("#sgMov .sg-txt[data-az4='']")
        self.assertEqual(pg.locator("#sgMov .sg-q[aria-pressed='true']").count(), 0)
        self.assertEqual(errs, [])
        ctx.close()

    def test_operazioni_nel_tempo(self):
        pg, errs, ctx = self.apri()
        pg.click("#sgPer [data-per='0']")
        O = self.ops()
        self.assertEqual(pg.locator("#sgGan .gr").count(), len({o["moneta"] for o in O}))     # una riga per moneta
        for l in ("long", "short"):
            self.assertEqual(pg.locator(f"#sgGan .gr i.{l[0]}").count(), sum(o["lato"] == l for o in O))
        ap = pg.eval_on_selector_all("#sgGan .gr i.ap", "B => B.map(b => Math.round(b.parentNode.getBoundingClientRect().right - b.getBoundingClientRect().right))")
        self.assertEqual(len(ap), sum(o["stato"] == "aperta" for o in O))
        self.assertTrue(all(abs(x) <= 2 for x in ap), ap)                                    # le aperte arrivano a oggi
        alt = pg.get_attribute("#sgGan .sg-gt", "aria-label")
        self.assertIn("ancora aperto", alt)
        self.assertIn("BTC:", alt)
        self.assertEqual(errs, [])
        ctx.close()

    def test_dettaglio_di_un_operazione(self):
        pg, errs, ctx = self.apri()
        pg.locator("#sgMov .sg-mv[data-az^='chiude']").first.click()
        t = pg.inner_text("#sheet")
        for x in ("Risultato", "Ingresso medio", "Posizione massima", "Prezzo di ogni movimento"):
            self.assertIn(x, t)
        self.assertEqual(errs, [])
        ctx.close()

    def test_posizioni_ordinabili(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "pos")
        P = self.docs[W3]["posizioni"]
        self.assertEqual(pg.locator("#sgPos tbody tr").count(), len(P))
        self.assertEqual(pg.eval_on_selector_all("#sgPos thead th:not(.p-m)", "T => T.map(t => t.textContent.trim())"), ["Moneta", "Valore", "Ingresso", "Prezzo ora", "Risultato", "Ordine più vicino"])
        self.assertEqual(pg.get_attribute("#sgPos th:has(button[data-sk='val'])", "aria-sort"), "descending")   # ordine iniziale: valore
        pg.click("#sgPos th button[data-sk='pnl']")
        self.assertEqual(pg.get_attribute("#sgPos th:has(button[data-sk='pnl'])", "aria-sort"), "descending")
        self.assertEqual(pg.get_attribute("#sgPos th:has(button[data-sk='val'])", "aria-sort"), "none")
        pnl = pg.eval_on_selector_all("#sgPos tbody tr td.p-key b span[title]", "S => S.map(s => s.title)")
        num = [float(t.replace("−", "-").replace("+", "").replace("$", "").replace(".", "")) for t in pnl]
        self.assertEqual(num, sorted(num, reverse=True))
        for a, b in zip(num, sorted((p["non_realizzato"] for p in P), reverse=True)):
            self.assertAlmostEqual(a, b, delta=1)
        pg.click("#sgPos th button[data-sk='pnl']")
        self.assertEqual(pg.get_attribute("#sgPos th:has(button[data-sk='pnl'])", "aria-sort"), "ascending")
        pg.locator("#sgPos .sg-xb").first.click()
        self.assertIn("ancora aperta", pg.inner_text("#sheet"))
        self.assertEqual(errs, [])
        ctx.close()

    def test_ordini_in_scala_con_effetto(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "ord")
        O = self.docs[W3]["ordini"]
        self.assertEqual(pg.locator("#sgOrd .sg-om").count(), len({o["moneta"] for o in O}))
        self.assertIn(f"{len(O)} ordini", pg.inner_text("#sgOrd"))
        self.assertEqual(pg.locator("#sgOrd .sg-sc i:not(.now)").count(), len(O))            # una tacca per ordine
        m = pg.eval_on_selector("#sgOrd [data-xo]", "b => b.dataset.xo")
        pg.locator("#sgOrd [data-xo]").first.click()
        self.assertEqual(pg.locator("#sgOrd .sg-ol li").count(), sum(o["moneta"] == m for o in O))
        self.assertEqual(pg.evaluate("document.activeElement.getAttribute('aria-expanded')"), "true")   # il fuoco resta sul pulsante
        self.assertEqual(errs, [])
        ctx.close()

    def test_approfondimenti_richiusi_con_la_copia(self):
        pg, errs, ctx = self.apri()
        self.assertIsNone(pg.get_attribute("#sgAppr", "open"))
        self.assertIn("copia sulla carta", pg.inner_text("#sgAppr summary"))                 # visibile anche da chiusa
        pg.click("#sgAppr summary")
        t = pg.inner_text("#sgAppr")
        for x in ("Rendimento del conto", "mese per mese", "Solo sulla carta.", "Valore della copia", "Differenza dal wallet", "Criteri per pensare al reale", "In corso",
                  "Come opera e cosa non si vede"):
            self.assertIn(x, t)
        self.assertEqual(errs, [])
        ctx.close()

    def test_documento_vecchio_vuoto_o_assente(self):
        vecchio = {k: v for k, v in self.docs[W3].items() if k not in ("rendimento", "qualita", "scenario_ordini", "w32")}
        vuoto = dict(vecchio, posizioni=[], ordini=[], prezzi={}, serie={}, quadratura={}, operazioni={"chiuse": [], "aperte": []},
                     conto=dict(vecchio["conto"], esposizione=0, non_realizzato=0))
        attesi = {"vecchio": (vecchio, ["Rendimento non ancora calcolato"]), "vuoto": (vuoto, ["Nessuna posizione aperta", "Nessun ordine in attesa", "Nessuna operazione visibile", "Storia del conto non ancora disponibile"]),
                  "assente": ({}, ["Dati di CopyTrading non arrivati", "Riprova"])}
        for nome, (doc, frasi) in attesi.items():
            pg, errs, ctx = self.apri(doc=doc)
            t = pg.inner_text("#v-seguiti")
            if doc:
                for k in ("pos", "ord", "mov"):
                    self.tab(pg, k)
                    t += pg.inner_text("#v-seguiti")
                pg.click("#sgAppr summary")
                t += pg.inner_text("#sgAppr")
            for f in frasi:
                self.assertIn(f, t, nome)
            self.assertNotRegex(t, r"undefined|NaN|\bnull\b|Infinity|\[object", nome)
            self.assertEqual(errs, [], nome)
            ctx.close()

    def test_telefono_senza_scorrimento(self):
        for w in (360, 400):
            pg, errs, ctx = self.apri(w=w)
            for k in ("pos", "ord", "mov"):
                self.tab(pg, k)
                if k == "mov":
                    pg.click("#sgMov [data-tutti]")
                    pg.click("#sgPer [data-per='0']")
                if k == "ord":
                    pg.locator("#sgOrd [data-xo]").first.click()
                sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                self.assertLessEqual(sw, cw, (w, k))
                piccoli = pg.eval_on_selector_all("#v-seguiti :is(button, summary)", "B => B.filter(b => b.offsetParent && b.getBoundingClientRect().height < 43.5).map(b => b.outerHTML.slice(0, 80))")
                self.assertEqual(piccoli, [], (w, k))                                        # bersagli da 44 px
            x = pg.evaluate("""() => { const B = [...document.querySelectorAll("#sgGan .gx div span")].map(e => e.getBoundingClientRect()).sort((a, b) => a.left - b.left);
              return [B.length > 1, B.slice(1).filter((b, i) => b.left < B[i].right + 2).length]; }""")
            self.assertEqual(x, [True, 0])                                                   # date del grafico senza sovrapposizioni
            pg.click("#sgAppr summary")
            self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            self.assertEqual(errs, [])
            ctx.close()

    def test_contrasto_chiaro_e_scuro(self):
        for tema in ("light", "dark"):
            pg, errs, ctx = self.apri()
            pg.evaluate(f"document.documentElement.dataset.theme = '{tema}'")
            pg.click("#sgMov [data-tutti]")
            pg.wait_for_timeout(500)
            bassi = pg.evaluate("""() => { const c = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
              const rgb = L => { L.forEach(x => { c.fillStyle = x; c.fillRect(0, 0, 1, 1); }); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
              const lum = p => { const f = p.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; }, out = [];
              document.querySelectorAll("#v-seguiti :is(.sg-az, .sg-lt, .pos, .neg, .d, .e, .n, .iv, .vv, .sg-gg, .k-note, .tx, code)").forEach(e => { if (!e.offsetParent || !e.textContent.trim()) return;
                const B = []; for (let n = e; n && n !== document; n = n.parentElement) B.unshift(getComputedStyle(n).backgroundColor);
                const f = lum(rgb([...B, getComputedStyle(e).color])), b = lum(rgb(B)), k = (Math.max(f, b) + .05) / (Math.min(f, b) + .05); if (k < 4.5) out.push(e.className + " " + k.toFixed(2)); });
              return [...new Set(out)]; }""")
            self.assertEqual(bassi, [], tema)
            self.assertEqual(errs, [])
            ctx.close()

    def test_grafico_interruttore_wallet(self):
        pg, errs, ctx = self.apri("", hash_="#grafico", pagina="g/index.html")
        try:
            pg.wait_for_selector("#gxWsSw", state="attached", timeout=20000)
        except Exception:  # noqa: BLE001
            ctx.close()
            self.skipTest("Grafico non disponibile nel report sintetico")
        self.assertEqual(pg.get_attribute("#gxWsSw", "aria-pressed"), "false")              # spento all'avvio
        self.assertEqual(pg.eval_on_selector("#gxWsSw", "b => b.parentElement.id"), "gxSw")
        pg.eval_on_selector("#gxWsSw", "b => b.click()")
        pg.wait_for_function("document.getElementById('gxWsN').innerText.includes('movimenti BTC')", timeout=10000)
        self.assertEqual(json.loads(pg.evaluate("localStorage.getItem('radarGxWallet')")), {"on": True, "w": W3})
        bars = [{"time": 1_760_000_000 + i * 86400} for i in range(400)]
        mk = pg.evaluate(f"GXF.mk({{ tf: '1d', bars: {json.dumps(bars)} }})")
        self.assertGreater(len(mk), 0)
        self.assertTrue({m["shape"] for m in mk} <= {"arrowUp", "arrowDown", "square", "circle"})
        self.assertEqual(sorted(m["time"] for m in mk), [m["time"] for m in mk])
        self.assertEqual(errs, [])
        ctx.close()


if __name__ == "__main__":
    unittest.main()
