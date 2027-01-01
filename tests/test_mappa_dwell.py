"""Mappa dei livelli Dwell (radar/mappa_dwell.py, 01/01/2027). Tutto senza rete."""
import json, re, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from radar import mappa_dwell as D
ROOT = Path(__file__).resolve().parents[1]; T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8"); G = D.G
ORA = int(datetime(2027, 1, 1, 12, tzinfo=timezone.utc).timestamp() * 1000); FINE = ORA // G * G


def storia(soste=((42000, 300), (47700, 400), (51500, 400)), ultimi=49300.0, seme=0):
    """Giornaliere finte: soste a prezzi noti negli anni, poi 90 giorni attorno a `ultimi` (la visita in corso)."""
    r = np.random.default_rng(seme); n = D.GIORNI - D.SALTA; c = np.concatenate([p * np.exp(r.normal(0, .004, k)) for p, k in soste] + [np.full(n - sum(k for _, k in soste), 60000.) * np.exp(r.normal(0, .01, n - sum(k for _, k in soste)))]); c = np.r_[c, ultimi * np.exp(r.normal(0, .003, D.SALTA))]
    o = np.r_[c[0], c[:-1]]; o = np.where(abs(o / c - 1) > .03, c, o); h, l = np.maximum(o, c) * 1.004, np.minimum(o, c) * .996; return np.c_[FINE - (D.GIORNI - np.arange(D.GIORNI)) * G, o, h, l, c]


class Finta:
    def __init__(self, c, cade=False): self.c, self.cade, self.n = c, cade, 0
    def __call__(self, url, params=None, timeout=None):
        if self.cade: raise OSError("rete giù")
        self.n += 1; q = self.c[(self.c[:, 0] >= params["startTime"]) & (self.c[:, 0] <= params["endTime"])][:params["limit"]]
        class X: raise_for_status = staticmethod(lambda: None); json = staticmethod(lambda: [[int(r[0]), *map(str, r[1:])] for r in q])
        return X()


class Formula(unittest.TestCase):
    def test_trova_le_soste(self):
        b = D.build(storia(), 49300.0, ORA, [47800, 99999]); forti = [x["p"] for x in b["livelli"] if x["f"] == 3]
        for p in (42000, 47700, 51500): self.assertLess(min(abs(x / p - 1) for x in forti), .004, p)
        self.assertEqual(len(b["tue"]), 1); self.assertLess(abs(b["tue"][0]["p"] / 47700 - 1), .004); self.assertEqual([x["p"] for x in b["livelli"]], sorted(x["p"] for x in b["livelli"])); self.assertTrue(all(np.diff(np.log([x["p"] for x in b["livelli"]])) > D.DIST - .001))

    def test_la_visita_in_corso_non_conta(self):      # gli ultimi 90 giorni possono essere ovunque: stessi livelli
        a, b = (D.build(storia(ultimi=u), 49300.0, ORA)["livelli"] for u in (49300.0, 46000.0)); self.assertEqual(a, b)

    def test_spostare_il_centro_non_sposta_i_livelli(self):
        c = storia(); a, b = ({x["p"] for x in D.build(c, p, ORA)["livelli"] if 43000 < x["p"] < 53000} for p in (48000.0, 50111.0)); self.assertEqual(a, b)

    def test_profilo_allineato_ai_livelli(self):
        b = D.build(storia(), 49300.0, ORA); p = np.exp(b["k0"] + np.arange(len(b["profilo"])) * b["passo"]); x = max(b["livelli"], key=lambda y: b["profilo"][int(np.argmin(abs(p - y["p"])))]); i = int(np.argmin(abs(p - x["p"]))); self.assertGreaterEqual(b["profilo"][i], max(b["profilo"][max(0, i - 3):i + 4]) * .97); self.assertAlmostEqual(p[0] / 49300, 1 - D.AMPIO, 2); self.assertAlmostEqual(p[-1] / 49300, 1 + D.AMPIO, 2); self.assertLess(len(json.dumps(b)), 6000)

    def test_soggiorno(self):
        c = storia(); k = D.soggiorno(c[:-90], 47700.0); self.assertGreater(k["giorni"], 200); self.assertLess(k["da"], k["a"]); self.assertEqual(D.soggiorno(c, 10.0), {"giorni": 0, "da": None, "a": None})


class Giro(unittest.TestCase):
    def test_una_volta_al_giorno_e_rete_ferma(self):
        q = lambda ms: datetime.fromtimestamp(ms / 1000, timezone.utc)
        with tempfile.TemporaryDirectory() as d:
            g = Finta(storia()); a = D.giro(d, q(ORA), 49300.0, g); self.assertEqual(g.n, 2); b = D.giro(d, q(ORA + 3_600_000), 49500.0, g); self.assertEqual((g.n, b["prezzo"], b["livelli"]), (2, 49500.0, a["livelli"]))
            b = D.giro(d, q(ORA + G), 49000.0, Finta(None, True)); self.assertEqual((b["livelli"], b["prezzo"], b["giorno"]), (a["livelli"], 49000.0, a["giorno"])); (Path(d) / D.FILE).write_text("{rotto"); self.assertEqual(D.giro(d, q(ORA), 49300.0, g)["livelli"], a["livelli"])
        with tempfile.TemporaryDirectory() as d, self.assertRaises(OSError): D.giro(d, q(ORA), None, Finta(None, True))

    def test_giorni_mancanti(self):
        with self.assertRaises(ValueError): D.giornaliere(ORA, Finta(np.delete(storia(), 700, 0)))

    def test_agganci(self):
        c = (ROOT / "radar/cli.py").read_text(encoding="utf-8"); self.assertIn('mod("mappa_dwell").giro(DATA_DIR, now', c); self.assertIn('"mappa_dwell", "palestra"', c); self.assertLess(c.index('mod("rottura").giro'), c.index('mod("mappa_dwell").giro'))
        for f in ("infraday", "rottura", "setup_dwell", "sentinella", "dwell_vivi"): self.assertNotIn("mappa_dwell", (ROOT / f"radar/{f}.py").read_text(encoding="utf-8"), f)      # mappa: nessun segnale la legge
        self.assertLess(T.index("function renderRottura"), T.index("function renderMappa")); self.assertLess(D.RIF["mappa26"][2], 60000); self.assertLess(D.RIF["mappa"][2], 60000)


class Pagina(unittest.TestCase):
    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        t = (ROOT / "tests/test_setup_dwell.py").read_text(encoding="utf-8"); i = t.index('aiuti = """') + 11; aiuti = t[i:t.index('"""', i)].replace("\\\\", "\\"); stile = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", T, re.S)); js = T[T.index("(function renderMappa"):T.index("/*@fine:brevi*/")]; b = D.build(storia(), 49300.0, ORA, [47800]); usd = lambda v: f"${v:,}".replace(",", "."); forte = min(b["livelli"], key=lambda x: abs(x["p"] - 47700))["p"]
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            f = Path(d) / "p.html"; br = pw.chromium.launch()
            for w in (320, 400, 1280):
                f.write_text(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><style>{stile}</style><body><div class=view id=v-palestra><div class=sdW id=sdW></div></div><script>{aiuti};const R={{mappa_dwell:{json.dumps(b)}}};{js}</script>", encoding="utf-8")
                p = br.new_page(viewport={"width": w, "height": 900}); er = []; p.on("pageerror", lambda x: er.append(str(x))); p.goto(f"file://{f}"); p.wait_for_selector(".mdSvg"); x = p.inner_text("#mdCard"); [self.assertIn(a, x) for a in ("Mappa", "Prossimo sopra", "Prossimo sotto", "non un segnale")]; self.assertEqual(er, []); self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), w); self.assertNotRegex(x, r"LONG|SHORT|VAI")
                bi = p.evaluate("[...document.querySelectorAll('.mdSvg .tg rect')].map(e=>{const r=e.getBoundingClientRect();return [r.top,r.bottom]}).sort((a,b)=>a[0]-b[0])"); self.assertTrue(all(y[0] >= a[1] - .6 for a, y in zip(bi, bi[1:])))
                for s, a in ((f"{forte}", "Sì, è su un livello forte"), (usd(forte), "Sì, è su un livello forte"), ("49.300", "è in mezzo" if min(abs(y["p"] / 49300 - 1) for y in b["livelli"]) > .005 else "Sì"), ("12.000", "La mappa va da"), ("ciao", "Scrivi un prezzo")): p.fill("#mdP", s); self.assertIn(a, p.inner_text("#mdR"), s)
                p.fill("#mdP", ""); self.assertEqual(p.inner_text("#mdR"), ""); p.click("#mdM"); z = p.evaluate("F"); [self.assertIn(a, z) for a in ("54.704", "33.476", "59.977", usd(forte), "$47.800", "8 delle 8")]; self.assertEqual(er, []); p.close()
            br.close()


class Grafico(unittest.TestCase):
    """01/01/2027, richiesta dell'utente: «i dwell level che determini inseriscili anche in grafico». Tasto «Dwell formula» (radar/pages/grafico_famiglie.js)."""
    FILE = ROOT / "radar/pages/grafico_famiglie.js"

    def test_scelta_dei_livelli(self):
        import shutil, subprocess
        if not shutil.which("node"): self.skipTest("node non installato")
        js = "const g=require(process.argv[1]),L=g.parseMd({livelli:[{p:88.5,f:1,giorni:2,a:5},{p:100,f:3,giorni:4},{p:111,f:2},{p:113,f:3},{p:0,f:1},{p:90,f:7},null]}),f=(D,p)=>g.mdVedi(L,D,p).map(o=>o.prezzo);console.log(JSON.stringify([L.length,L[0],f([],100),f([{prezzo:100.25}],100),f([{prezzo:100.4}],100),f([],0),g.parseMd(null),g.parseMd({livelli:[]}),g.mdImp([88,99,103,104,110].map((x,i)=>({prezzo:x,forza:[3,1,2,2,3][i]})),100).map(o=>o.prezzo)]))"
        r = json.loads(subprocess.run(["node", "-e", js, str(self.FILE)], capture_output=True, text=True, check=True).stdout); self.assertEqual(r, [4, {"prezzo": 88.5, "forza": 1, "giorni": 2, "ultima": 5}, [88.5, 100, 111], [88.5, 111], [88.5, 100, 111], [], None, None, [88, 99, 103, 110]])

    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        import functools, http.server, threading
        from radar.dashboard import render
        rep = json.loads((ROOT / "tests/dati_livelli_famiglie/report_grafico_20261207.json").read_text()); rep.pop("_nota", None); px = float(rep["livelli"]["prezzo"]); mio = round(px * 1.03, 1)
        rep["dwell_levels"] = {"asset": "BTC", "livelli": [{"prezzo": mio}], "vivi": {"calcolato": ORA, "prezzo": px, "livelli": [{"prezzo": mio, "tipo": "tuo", "tocco": ORA, "lato": None}]}}
        rep["mappa_dwell"] = {**D.build(storia(), 49300.0, ORA), "livelli": [{"p": round(px * (1 + x / 100)), "f": f, "giorni": 5, "da": ORA - 9 * G, "a": ORA - 8 * G} for x, f in ((-15, 3), (-8, 2), (-4.5, 3), (-1.5, 1), (1.4, 2), (3.1, 1), (5.5, 3), (9, 2))]}
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        LAB = "[...document.querySelectorAll('#gxLabs span:not(.off)')].map(e=>{const r=e.getBoundingClientRect();return [e.textContent,r.left,r.top,r.right,r.bottom]})"
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            render(rep, Path(d) / "index.html"); srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=d)); threading.Thread(target=srv.serve_forever, daemon=True).start(); b = pw.chromium.launch()
            def apri(w, **ls):
                q = b.new_page(viewport={"width": w, "height": 900}); q.er = []; q.on("pageerror", lambda e: q.er.append(str(e))); q.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;" + "".join(f"localStorage.setItem('{k}','{v}');" for k, v in ls.items()) + "}"); q.goto(f"http://127.0.0.1:{srv.server_address[1]}/?demo=1#grafico"); q.wait_for_selector("#gxMdSw", timeout=30000, state="attached"); q.wait_for_selector("#gxLabs span", state="attached"); q.wait_for_timeout(300); return q
            F = lambda q: [x for x in q.evaluate(LAB) if x[0].startswith("F ")]
            for w in (400, 1280):
                with self.subTest(w=w):
                    q = apri(w, radarDwell="1"); self.assertEqual(q.get_attribute("#gxMdSw", "aria-pressed"), "true"); pv = q.evaluate("LVX.px()"); V = [x for x in rep["mappa_dwell"]["livelli"] if abs(x["p"] / pv - 1) <= .12 and abs(mio / x["p"] - 1) > .003]; I = [x for x in V if x["f"] == 3 or x is min((y for y in V if y["p"] >= pv), key=lambda y: y["p"]) or x is max((y for y in V if y["p"] < pv), key=lambda y: y["p"])]; tx = q.inner_text("#gxMdN")
                    self.assertLess(len(I), len(V)); self.assertEqual(q.inner_text("#gxMdSw small"), str(len(I))); [self.assertEqual(f"{x['p']:,}".replace(",", ".") in tx, x in I, x) for x in V]; self.assertIn(f"Mostra tutti i {len(V)}", tx)
                    q.click("[data-mdall]"); self.assertEqual(q.evaluate("[localStorage.radarDwellFormula, document.activeElement.hasAttribute('data-mdall')]"), ["2", True]); self.assertEqual(q.inner_text("#gxMdSw small"), str(len(V))); E = q.evaluate(LAB); N = [x for x in E if x[0].startswith("F ")]
                    self.assertGreaterEqual(len(N), 2); self.assertNotIn(f"F {round(px * 1.031):,}".replace(",", "."), [x[0] for x in N])      # dove c'è la linea dell'utente resta la sua
                    self.assertEqual([(a[0], c[0]) for i, a in enumerate(E) for c in E[i + 1:] if a[1] < c[3] - 1 and c[1] < a[3] - 1 and a[2] < c[4] - 1 and c[2] < a[4] - 1], [])
                    self.assertIn("non un segnale", q.inner_text("#gxMdN")); self.assertLessEqual(q.evaluate("document.documentElement.scrollWidth"), w)
                    q.click("#gxMdSw"); self.assertEqual(F(q), []); self.assertTrue(q.locator("#gxMdN").is_hidden()); self.assertEqual(q.get_attribute("#gxDwSw", "aria-pressed"), "true"); q.reload(); q.wait_for_selector("#gxMdSw", state="attached"); self.assertEqual(q.get_attribute("#gxMdSw", "aria-pressed"), "false"); self.assertEqual(q.er, []); q.close()      # scelta ricordata
            q = apri(1280); self.assertEqual(q.get_attribute("#gxMdSw", "aria-pressed"), "false"); pri = q.evaluate("JSON.stringify([...document.querySelectorAll('#gxSw button[data-k]')].map(b=>b.ariaPressed))"); q.click("#gxMdSw"); self.assertGreaterEqual(len(F(q)), 2); q.click("#gxMdSw"); self.assertEqual(q.evaluate("JSON.stringify([...document.querySelectorAll('#gxSw button[data-k]')].map(b=>b.ariaPressed))"), pri); self.assertEqual(q.er, []); b.close(); srv.shutdown()      # spenta: le altre linee tornano com'erano


if __name__ == "__main__": unittest.main()
