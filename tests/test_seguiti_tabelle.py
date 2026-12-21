"""Wallet seguiti a schede-tabella (21/12/2026). Richiesta dell'utente, con lo screenshot di un terminale Hyperliquid: «In formato tabella
è più capibile. Ho bisogno che sia ancora più chiaro di così. Operazioni attuali, operazioni future, e altro.»

Si prova, nel browser vero (Chromium, Playwright) e senza rete, la pagina radar/pages/seguiti.js costruita da radar.dashboard.render:
- elenco: tabella di confronto (confronto.json) e matrice di correlazione;
- dettaglio: testata (rendimento ponderato, calo massimo, da quando lo seguiamo, leva ora → se tutti gli ordini, lato rispetto a W3.2) e
  schede-tabella Posizioni · Ordini · Chiuse · Esecuzioni · Capitale · Rendimento · Copia sulla carta · Metodo in un tablist accessibile,
  scheda ricordata in localStorage; tabelle ordinabili (aria-sort), righe espandibili, filtro per moneta, pagine;
- a 400 px ogni riga diventa una riga-scheda (intestazione nascosta, menu «Ordina per») e la pagina non scorre in orizzontale;
- documenti vecchi senza le chiavi nuove: la scheda si disegna lo stesso;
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

    def apri(self, q="&sgw=3&w=1", w=1280, ctx=None, hash_="#seguiti", pagina="index.html"):
        ctx = ctx or self.b.new_context(viewport={"width": w, "height": 900})
        ctx.add_init_script("try { if (!sessionStorage.getItem('x')) { localStorage.setItem('radarSg.live', '0'); sessionStorage.setItem('x', '1'); } } catch (_) {}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        port = self.httpd.server_address[1]
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(f"http://127.0.0.1:{port}/") else r.abort())
        pg.goto(self.url.replace("index.html", pagina) + q + hash_)
        if hash_ == "#seguiti":
            pg.wait_for_function("document.getElementById('v-seguiti').dataset.ready === '1'", timeout=20000)
        return pg, errs, ctx

    def tab(self, pg, k):
        pg.click(f"#sgTabs [data-tab='{k}']")
        pg.wait_for_function(f"document.querySelector('#sgTab_{k}').getAttribute('aria-selected') === 'true'", timeout=5000)

    def test_testata(self):
        pg, errs, ctx = self.apri()
        h = pg.inner_text("#sgHead")
        R = self.docs[W3]["rendimento"]
        for t in ("Rendimento ponderato", "Calo massimo", "Da quando lo seguiamo", "Leva", "Rispetto a W3.2", "Stesso lato di W3.2", "aggiornato il"):
            self.assertIn(t, h)
        self.assertIn(f"{R['twr'] * 100:+.1f}%".replace(".", ",").replace("-", "−"), h)
        self.assertIn("→", pg.inner_text("#sgHead .sg-st .k-stat:last-child"))          # leva ora → se tutti gli ordini
        tip = pg.get_attribute("#sgHead .sg-w32 .i", "title")
        self.assertIn("stesso lato 24 giorni", tip)
        self.assertIn("lato opposto 136", tip)
        self.assertEqual(errs, [])
        ctx.close()

    def test_schede_tablist_e_scelta_ricordata(self):
        pg, errs, ctx = self.apri()
        tabs = pg.eval_on_selector_all("#sgTabs [role=tab]", "B => B.map(b => [b.dataset.tab, b.getAttribute('aria-selected'), b.getAttribute('aria-controls')])")
        self.assertEqual([t[0] for t in tabs], ["pos", "ord", "chiuse", "ese", "cap", "rend", "copia", "met"])
        self.assertEqual(tabs[0][1:], ["true", "sgTabP"])
        self.assertEqual(pg.get_attribute("#sgTabP", "role"), "tabpanel")
        attesi = {"pos": "#sgPos", "ord": "#sgOrd", "chiuse": "#sgChi", "ese": "#sgEse", "cap": "#sgFlu", "rend": "#sgRend", "copia": "#sgCopia", "met": "#sgMet"}
        for k, sel in attesi.items():
            self.tab(pg, k)
            self.assertEqual(pg.locator(f"#sgTabP {sel}").count(), 1, k)
            self.assertEqual(pg.get_attribute("#sgTabP", "aria-labelledby"), f"sgTab_{k}")
            self.assertEqual(pg.evaluate("localStorage.getItem('radarSg.tab')"), k)
        self.tab(pg, "chiuse")
        pg.reload()
        pg.wait_for_function("document.getElementById('sgTabP')", timeout=20000)
        self.assertEqual(pg.get_attribute("#sgTab_chiuse", "aria-selected"), "true")       # ricordata
        pg.focus("#sgTab_chiuse")
        pg.keyboard.press("ArrowRight")                                                     # frecce del tablist
        self.assertEqual(pg.get_attribute("#sgTab_ese", "aria-selected"), "true")
        self.assertEqual(errs, [])
        ctx.close()

    def test_posizioni_ordinabili_ed_espandibili(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "pos")
        P = self.docs[W3]["posizioni"]
        self.assertEqual(pg.locator("#sgPos tbody tr").count(), len(P))
        self.assertIn("Totale", pg.inner_text("#sgPos tfoot"))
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
        b = pg.locator("#sgPos .sg-xb").first
        b.click()
        self.assertEqual(pg.locator("#sgPos .sg-subR").count(), 1)
        self.assertIn("Ingresso medio", pg.inner_text("#sgPos .sg-subR"))
        self.assertEqual(pg.evaluate("document.activeElement.getAttribute('aria-expanded')"), "true")   # il fuoco resta sul pulsante
        self.assertEqual(errs, [])
        ctx.close()

    def test_ordini_in_scale_con_effetto(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "ord")
        d = self.docs[W3]
        scale = {(o["moneta"], o["distanza_pct"] >= 0) for o in d["ordini"]}
        self.assertEqual(pg.locator("#sgOrd tbody tr").count(), len(scale))
        txt = pg.inner_text("#sgOrd")
        self.assertIn(f"{len(d['ordini'])} ordini", txt)
        self.assertIn("dopo:", txt)
        gira = [m for m, s in d["scenario_ordini"]["monete"].items() for k in ("se_scende", "se_sale") if (s.get(k) or {}).get("gira")]
        if gira:
            self.assertIn("gira a", txt)
        k0 = pg.eval_on_selector("#sgOrd [data-xp='ord']", "b => b.dataset.xk")
        m0, v0 = k0.split("|")
        n = sum(1 for o in d["ordini"] if o["moneta"] == m0 and (o["distanza_pct"] >= 0) == (v0 == "su"))
        pg.click("#sgOrd [data-xp='ord']")
        self.assertEqual(pg.locator("#sgOrd .sg-subR .sg-oR").count(), n)                   # gli ordini uno per uno, con l'azione
        self.assertGreater(pg.locator("#sgOrd .sg-subR .sg-az").count(), 0)
        self.assertEqual(errs, [])
        ctx.close()

    def test_chiuse_filtro_e_pagine(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "chiuse")
        ch = [o for o in self.docs[W3]["operazioni"]["chiuse"] if not o.get("polvere")]
        self.assertIn(f"1–20 di {len(ch)}", pg.inner_text("#sgChi .sg-pgr"))
        pg.click("#sgChi [data-pg='chiuse']:not([disabled])")
        self.assertIn(f"21–40 di {len(ch)}", pg.inner_text("#sgChi .sg-pgr"))
        m = max({o["moneta"] for o in ch}, key=lambda c: sum(o["moneta"] == c for o in ch))
        pg.select_option("#sgChi select[data-fm='chiuse']", m)
        n = sum(o["moneta"] == m for o in ch)
        self.assertEqual(pg.locator("#sgChi tbody tr").count(), min(20, n))
        self.assertIn(f"{n} {'operazione chiusa' if n == 1 else 'operazioni chiuse'}", pg.inner_text("#sgChi .k-ans"))
        self.assertEqual(errs, [])
        ctx.close()

    def test_esecuzioni_dagli_eventi(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "ese")
        ops = [o for o in self.docs[W3]["operazioni"]["chiuse"] + self.docs[W3]["operazioni"]["aperte"] if not o.get("polvere")]
        n = sum(len(o.get("eventi") or []) for o in ops)
        self.assertIn(f"{n} movimenti", pg.inner_text("#sgEse .k-ans"))
        self.assertEqual(pg.locator("#sgEse tbody tr").count(), 25)                          # pagine da 25
        ult = max(e[0] for o in ops for e in o.get("eventi") or [])
        from datetime import datetime, timezone
        self.assertIn(datetime.fromtimestamp(ult, timezone.utc).strftime("%d/%m/%y %H:%M"), pg.inner_text("#sgEse tbody tr:first-child"))
        for t in ("Posizione prima", "Prezzo", "Valore", "PnL"):
            self.assertIn(t, pg.inner_text("#sgEse thead"))
        self.assertEqual(errs, [])
        ctx.close()

    def test_rendimento_capitale_metodo(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "rend")
        t = pg.inner_text("#sgTabP")
        for x in ("Indice del rendimento", "Mese per mese", "Qualità delle operazioni", "contando le perdenti ancora aperte", "Profit factor", "Come va il conto"):
            self.assertIn(x, t)
        self.tab(pg, "cap")
        self.assertGreater(pg.locator("#sgFlu tbody tr").count(), 0)
        self.tab(pg, "met")
        self.assertIn("Il suo metodo in breve", pg.inner_text("#sgTabP"))
        self.assertEqual(errs, [])
        ctx.close()

    def test_copia_solo_carta_e_solo_per_i_wallet_copiati(self):
        pg, errs, ctx = self.apri()
        self.tab(pg, "copia")
        t = pg.inner_text("#sgCopia")
        for x in ("Solo sulla carta.", "Equity della copia", "Scarto dal wallet", "Copertura", "Criteri per pensare al reale", "Durata", "In corso"):
            self.assertIn(x, t)
        ctx.close()
        pg, errs2, ctx = self.apri("&sgw=2&w=1")
        self.assertEqual(pg.locator("#sgTab_copia").count(), 0)                              # Wallet 2 non è copiato
        self.assertEqual(errs + errs2, [])
        ctx.close()

    def test_elenco_con_confronto_e_correlazione(self):
        pg, errs, ctx = self.apri("&vista=elenco")
        self.assertEqual(pg.locator("#sgCmpC tbody tr").count(), 2)                          # confronto.json: Wallet 2 e 3
        self.assertEqual(pg.locator("#sgCmpC .sg-cor [role=cell]").count(), 4)               # 2 wallet (BTC solo con le chiusure)
        pg.click("#sgCmpC th button[data-sk='dd']")
        self.assertIn(pg.get_attribute("#sgCmpC th:has(button[data-sk='dd'])", "aria-sort"), ("ascending", "descending"))
        pg.click(f"#sgCmpC [data-w='{W3}']")
        pg.wait_for_function("document.getElementById('sgHead')", timeout=10000)
        self.assertIn("Wallet 3", pg.inner_text("#sgHead"))
        self.assertEqual(errs, [])
        ctx.close()

    def test_documento_vecchio_senza_chiavi_nuove(self):
        pg, errs, ctx = self.apri("&sgw=1&w=1")
        h = pg.inner_text("#sgHead")
        self.assertIn("Risultato visibile", h)                                               # testata di ripiego
        self.assertNotIn("Rispetto a W3.2", h)
        for k in ("ord", "rend"):
            self.tab(pg, k)
        self.assertIn("non ancora calcolato", pg.inner_text("#sgTabP"))
        self.assertEqual(errs, [])
        ctx.close()

    def test_telefono_righe_scheda_senza_scorrimento(self):
        ctx = self.b.new_context(viewport={"width": 400, "height": 860})
        pg, errs, ctx = self.apri(w=400, ctx=ctx)
        for k in ("pos", "ord", "chiuse", "ese", "cap", "rend", "copia", "met"):
            self.tab(pg, k)
            sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            self.assertLessEqual(sw, cw, k)
            if pg.locator("#sgTabP .sg-tab").count():
                self.assertEqual(pg.eval_on_selector("#sgTabP .sg-tab thead", "e => getComputedStyle(e).display"), "none", k)
                self.assertEqual(pg.eval_on_selector("#sgTabP .sg-tab tbody tr", "e => getComputedStyle(e).display"), "flex", k)
                if pg.locator("#sgTabP .sg-tab tbody td.p-m").count():
                    self.assertEqual(pg.eval_on_selector("#sgTabP .sg-tab tbody td.p-m", "e => getComputedStyle(e).display"), "block", k)
        self.tab(pg, "ord")
        pg.click("#sgOrd [data-xp='ord']")                                                   # riga aperta: gli ordini vanno a capo
        sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertLessEqual(sw, cw)
        self.tab(pg, "chiuse")
        self.assertTrue(pg.is_visible("#sgChi select[data-sosel='chiuse']"))                 # ordine dal menu
        pg.select_option("#sgChi select[data-sosel='chiuse']", "pnl|desc")
        v = pg.eval_on_selector_all("#sgChi tbody tr .p-key b", "B => B.map(b => b.textContent)")
        self.assertTrue(v[0].startswith("+"), v[:3])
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
