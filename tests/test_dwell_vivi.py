"""Livelli Dwell vivi e avviso «BTC vicino a un livello» (radar/dwell_vivi.py, 25/12/2026)."""
import json, tempfile, time, unittest
from pathlib import Path
from unittest import mock
import numpy as np
from radar import dwell_vivi as V, sentinella as S
Q, G = V.Q, V.G
T0 = 20_000 * G


def serie(tratti):
    """tratti: [(giorni, prezzo)]: prezzo fermo attorno al valore, volume uguale."""
    r, t = np.random.default_rng(7), T0; out = []
    for g, p in tratti:
        for _ in range(int(g * 96)):
            a, b = p * (1 + .0008 * r.normal(size=2)); out.append([t, max(a, b) * 1.0004, min(a, b) * .9996, b, 1e6]); t += Q
    return np.array(out)


class Livelli(unittest.TestCase):
    def test_nuovo_attivo_memoria_e_dell_utente(self):
        c = serie([(12, 50000), (12, 45000), (.9, 47500)]); L = V.calcola(c, [52000.0]); vic = lambda p: [x for x in L if abs(x["prezzo"] / p - 1) < .006]
        self.assertEqual([vic(p)[0]["tipo"] for p in (52000, 50000, 47500, 45000)], ["tuo", "memoria", "nuovo", "attivo"])
        self.assertEqual([x["prezzo"] for x in L], sorted((x["prezzo"] for x in L), reverse=True))
        self.assertTrue(all(abs(a["prezzo"] / b["prezzo"] - 1) >= V.UNISCI for i, a in enumerate(L) for b in L[:i]))

    def test_livello_nasce_solo_dalle_candele_gia_viste(self):
        c = serie([(12, 50000), (12, 45000), (2, 47500)]); prima = V.calcola(c[:24 * 96]); self.assertFalse([x for x in prima if abs(x["prezzo"] / 47500 - 1) < .006])
        self.assertTrue([x for x in V.calcola(c) if abs(x["prezzo"] / 47500 - 1) < .006])

    def test_ultimo_tocco(self):
        c = np.array([[T0 + i * Q, x + .5, x - .5, x, 1] for i, x in enumerate((98, 100, 99, 97, 95))], float); self.assertEqual(V.ultimo_tocco(c, 100.0, 0), T0 + Q); self.assertIsNone(V.ultimo_tocco(c, 100.0, T0 + 2 * Q))

    def test_candele_solo_chiuse(self):
        ora = T0 + 80 * G + 7 * 60_000; chieste = []
        def get(u, params, timeout):
            chieste.append(u); k = range(params["startTime"], min(params["endTime"] + 1, params["startTime"] + 1000 * Q), Q)
            return mock.Mock(json=lambda: [[t, "1", "2", "0.5", "1.5", "9", 0, "100"] for t in k], raise_for_status=lambda: None)
        c = V.candele(ora, get); k = len(chieste); d = V.candele(ora + 3 * Q, get, prima=c); self.assertEqual(len(chieste), k + 1); np.testing.assert_array_equal(d, V.candele(ora + 3 * Q, get))     # dopo la prima volta solo le nuove
        self.assertEqual(c[-1, 0], T0 + 80 * G - Q); self.assertTrue((np.diff(c[:, 0]) == Q).all()); self.assertTrue(all("binance.vision" in u for u in chieste))


def liv(p, tipo="attivo", tocco=T0, lato="sotto", gia=False): return {"prezzo": p, "tipo": tipo, "visto": T0, "tocco": tocco, "lato": lato, "gia": gia}


class Avvisi(unittest.TestCase):
    def setUp(self): self.L = [liv(51000.0, "memoria"), {**liv(50000.0, tocco=None), "giorno": True}, liv(48000.0)]; self.c = np.array([[T0 - i * Q, 48000.0, 48000.0, 48000.0, 1e6] for i in range(200)][::-1])      # ieri a 48.000: 50.000 è un tocco buono

    def test_una_volta_finche_non_si_allontana(self):
        st, h = {}, 3_600_000; f = lambda px, ore: V.vicino(st, self.L, px, T0 + int(ore * h))
        self.assertIsNone(f(49500, 0)); self.assertEqual(f(49900, 1)["prezzo"], 50000.0); self.assertIsNone(f(49950, 1.1)); self.assertIsNone(f(49800, 30))     # mai allontanato dell'1%
        self.assertIsNone(f(49400, 31)); self.assertEqual(f(49900, 32)["prezzo"], 50000.0); self.assertIsNone(f(49400, 33)); self.assertEqual(f(49900, 34)["prezzo"], 50000.0)     # secondo tocco due ore dopo: è un nuovo setup
        self.assertEqual(f(50950, 35)["prezzo"], 51000.0)

    def test_livello_spostato_di_poco_non_riavvisa(self):
        st = {}; self.assertTrue(V.vicino(st, [liv(50000.0)], 49900, T0)); self.assertIsNone(V.vicino(st, [liv(50080.0)], 49950, T0 + Q)); json.dumps(st)

    def test_verso_dal_lato_di_arrivo(self):
        x = [liv(50000.0, lato=None, gia=True)]; st = {}
        self.assertIsNone(V.vicino(st, x, 50100, T0)); self.assertIsNone(V.vicino(st, x, 50600, T0 + Q)); y = V.vicino(st, x, 49990, T0 + 2 * Q)     # scende dall'1,2% sopra e lo attraversa di poco
        self.assertEqual(y["lato"], "sopra")

    def test_livello_nato_dove_il_prezzo_e_fermo_non_avvisa(self):
        c = serie([(12, 50000), (3, 45000)]); x = [y for y in V.calcola(c) if abs(y["prezzo"] / 45000 - 1) < .006][0]
        self.assertTrue(x["gia"]); self.assertIsNone(V.vicino({}, [x], x["prezzo"], T0)); y = [y for y in V.calcola(c) if abs(y["prezzo"] / 50000 - 1) < .006][0]; self.assertEqual((y["lato"], y["gia"]), ("sotto", False))

    def test_arrivo_durante_un_riavvio_non_si_perde(self):
        z = [48000] * 50 + [49900] * 2; c = np.array([[T0 + i * Q, p, p, p, 1] for i, p in enumerate(z)], float); self.assertEqual(V.arrivo(c, 50000.0), ("sotto", False))
        z += [49900] * 6; c = np.array([[T0 + i * Q, p, p, p, 1] for i, p in enumerate(z)], float); self.assertEqual(V.arrivo(c, 50000.0), ("sotto", True)); self.assertEqual(V.arrivo(c[50:], 50000.0), (None, True))


    def test_invio_non_confermato_una_sola_ripetizione(self):
        n = []; v = V.Vivi(None, lambda t, **k: n.append(t) and False, log=lambda *_: None); st = {}; quando = []
        with mock.patch.object(V, "candele", return_value=self.c), mock.patch.object(V, "calcola", return_value=self.L):
            for i in range(20):
                if v.passo(st, 49900, T0 + i * 20_000): quando.append(i * 20)
        self.assertEqual((len(n), quando), (2, [0, 60]))

    def test_allontanamento_visto_solo_dal_massimo(self):
        """Revisione del 25/12: il prezzo si allontana dell'1% senza chiudere lì; il ricalcolo non deve cancellare l'arrivo dopo."""
        z = [(48000, 48000)] * 40 + [(49900, 49900)] * 8 + [(49600, 49400)] + [(49650, 49600)] * 6
        c = np.array([[T0 + i * Q, a, b, a, 1] for i, (a, b) in enumerate(z)], float); self.assertEqual(V.arrivo(c, 50000.0), ("sotto", False))

    def test_livello_attraversato_fra_due_letture(self):
        self.assertIsNone(V.vicino({}, self.L, 50200, T0)); x = V.vicino({}, self.L, 50200, T0, 49800); self.assertEqual((x["prezzo"], x["lato"]), (50000.0, "sotto"))

    def test_livello_spostato_dello_0_4_e_lo_stesso_livello(self):
        st = {}; self.assertTrue(V.vicino(st, [liv(44585.0)], 44500, T0)); self.assertIsNone(V.vicino(st, [liv(44780.0)], 44700, T0 + 6 * Q)); V.vicino(st, [liv(44780.0)], 44100, T0 + 7 * Q); self.assertTrue(V.vicino(st, [liv(44780.0)], 44700, T0 + 8 * Q))

    def test_comando_a_mano(self):
        import contextlib, io, runpy, requests
        c = serie([(66, 50000), (6, 45000)]); fine = int(time.time() * 1000) // Q * Q; c[:, 0] += fine - Q - c[-1, 0]; o = io.StringIO()
        def get(u, params, timeout): return mock.Mock(raise_for_status=lambda: None, json=lambda: [[k[0], 0, k[1], k[2], k[3], 0, 0, k[4]] for k in c if params["startTime"] <= k[0] <= params["endTime"]][:1000])
        with mock.patch.object(requests, "get", get), contextlib.redirect_stdout(o): runpy.run_module("radar.dwell_vivi", run_name="__main__")
        self.assertIn("dal lato", o.getvalue())


    def test_ogni_avviso_ha_il_suono(self):
        k = []; v = V.Vivi(None, lambda t, **o: k.append(o) or True, log=lambda *_: None)
        with mock.patch.object(V, "candele", return_value=self.c), mock.patch.object(V, "calcola", return_value=self.L): v.passo({}, 49900, T0)
        self.assertEqual(k, [{}])

    def test_passo_ricalcola_ogni_15_minuti_e_regge_la_rete_ferma(self):
        n, inv = [], []; v = V.Vivi(None, lambda t, **k: inv.append(t) or True, log=lambda *_: None); ora = T0
        with mock.patch.object(V, "candele", side_effect=lambda o, g, prima=None: n.append(o) or self.c), mock.patch.object(V, "calcola", return_value=self.L):
            for i in range(90): v.passo({}, 49000, ora + i * 20_000)
        self.assertEqual(len(n), 2)
        with mock.patch.object(V, "candele", side_effect=OSError): v.passo({}, 49900, ora + 40 * 60_000); v.passo({}, 49900, ora + V.SCADUTI_MS + G)
        self.assertEqual(len(inv), 1)                                                       # con i livelli di prima sì, con quelli scaduti no
        with mock.patch.dict("os.environ", RADAR_DWELL_AVVISI="0"): self.assertIsNone(V.Vivi(None, inv.append).passo({}, 49900, ora))

    def test_la_sentinella_lo_chiama_col_prezzo_fresco(self):
        class Rete:
            def candele(s, a, prima=None): return [[int(ora[0] * 1000) // 60000 * 60000 - i * 60000, 49900.0, 1e6] for i in range(300)] if prima is None else []
            def __getattr__(s, n): raise OSError
        ora = [T0 / 1000]; visti = []; liv_ = mock.Mock(passo=lambda st, px, o: visti.append(px))
        def dorme(s): ora[0] += max(s, 1)
        with tempfile.TemporaryDirectory() as d: S.ciclo(1, Path(d), True, Rete(), dorme, lambda: ora[0], livelli=liv_)
        self.assertTrue(visti); self.assertEqual(set(visti), {49900.0})

    def test_livelli_dell_utente(self): self.assertEqual(V.miei(), [46362, 47860, 50647, 52411])


class Pagina(unittest.TestCase):
    """radar/pages/grafico_famiglie.js: lettura dei livelli vivi e, nel browser, linee, tabella e nessuna etichetta sovrapposta."""
    def test_parse(self):
        import shutil, subprocess
        if not shutil.which("node"): self.skipTest("node non installato")
        js = """const g=require(process.argv[1]);const d={asset:'BTC',livelli:[{prezzo:1}],vivi:{calcolato:5,livelli:[{prezzo:90,tipo:'attivo',tocco:3},{prezzo:100,tipo:'tuo',tocco:null,lato:'sotto'},{prezzo:90,tipo:'memoria'},{prezzo:-1,tipo:'tuo'},{prezzo:80,tipo:'altro'}]}};
        const v=g.parseDw(d).vivi;console.log(JSON.stringify([v,g.parseDw({...d,vivi:null}).vivi,g.parseDw({...d,vivi:{livelli:[]}}).vivi,g.etaDw(null,0),g.etaDw(0,18e5),g.etaDw(0,36e5*1.2),g.etaDw(0,36e5*30),g.etaDw(0,864e5*21),[[100,99.9,'sopra'],[100,100.1,'sotto'],[100,95,'sopra'],[100,105,null]].map(([a,b,l])=>g.versoDw({prezzo:a,lato:l},b))]))"""
        r = json.loads(subprocess.run(["node", "-e", js, str(Path(V.__file__).parent / "pages" / "grafico_famiglie.js")], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(r[0], {"calcolato": 5, "livelli": [{"prezzo": 100, "tipo": "tuo", "tocco": None, "lato": "sotto"}, {"prezzo": 90, "tipo": "attivo", "tocco": 3, "lato": None}]})
        self.assertEqual(r[1:], [None, None, "oltre 60 giorni", "adesso", "un'ora fa", "30 ore fa", "21 giorni fa", ["long", "short", "short", "long"]])

    def test_livelli_che_contano(self):
        """30/12/2026, «troppe linee orizzontali»: i livelli dell'utente più il primo degli ultimi 10 giorni sopra e sotto, mai doppioni né memoria."""
        import shutil, subprocess
        if not shutil.which("node"): self.skipTest("node non installato")
        js = """const g=require(process.argv[1]),o=(p,t)=>({prezzo:p,tipo:t}),A=[o(120,'attivo'),o(110,'tuo'),o(104,'nuovo'),o(102,'memoria'),o(100.1,'memoria'),o(97,'attivo'),o(95.1,'attivo'),o(95,'tuo'),o(90,'attivo')],f=(L,p)=>g.dwImp(L,p).map(x=>x.prezzo);
        console.log(JSON.stringify([f(A,100),f(A,96),f(A,0),f(A.filter(x=>x.tipo!=='tuo'),100),f([],100)]))"""
        r = json.loads(subprocess.run(["node", "-e", js, str(Path(V.__file__).parent / "pages" / "grafico_famiglie.js")], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(r, [[110, 104, 97, 95], [110, 97, 95, 90], [110, 95], [120, 104, 97, 95.1], []])   # 95,1 doppia il 95 dell'utente

    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        import functools, http.server, threading
        from radar.dashboard import render
        rep = json.loads((Path(__file__).parent / "dati_livelli_famiglie" / "report_grafico_20261207.json").read_text()); rep.pop("_nota", None); px = float(rep["livelli"]["prezzo"]); ora = int(time.time() * 1000)
        L = [liv(round(px * (1 + i * .013 + .004), 1), ("memoria", "attivo", "tuo", "nuovo")[i % 4], ora - abs(i) * G, lato=None) for i in range(20, -13, -1)]
        rep["dwell_levels"] = {"asset": "BTC", "livelli": [{"prezzo": round(px * 1.01, 1)}], "vivi": {"calcolato": ora, "prezzo": px, "livelli": L}}
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        with tempfile.TemporaryDirectory() as d, sync_playwright() as p:
            render(rep, Path(d) / "index.html"); srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=d)); threading.Thread(target=srv.serve_forever, daemon=True).start()
            try: b = p.chromium.launch()
            except Exception as e: srv.shutdown(); self.skipTest(f"chromium non disponibile: {e}")
            for w in (400, 1280):
                with self.subTest(w=w):
                    q = b.new_page(viewport={"width": w, "height": 900}); er = []; q.on("pageerror", lambda e: er.append(str(e))); q.add_init_script("localStorage.setItem('radarDwell','1')")
                    q.goto(f"http://127.0.0.1:{srv.server_address[1]}/?demo=1#grafico"); q.wait_for_selector("#gxDwN table", timeout=30000)
                    n = len([x for x in L if x["tipo"] == "tuo"]) + 2; self.assertEqual(q.locator("#gxDwN tbody tr").count(), n + 1); self.assertEqual(q.inner_text("#gxDwSw small"), str(n))   # accesi: solo quelli che contano
                    self.assertEqual(q.locator("svg.gxDwH line").count(), 0); q.click("[data-dwall]"); self.assertEqual(q.evaluate("[localStorage.radarDwell, document.activeElement.hasAttribute('data-dwall')]"), ["2", True])
                    r = q.evaluate("""() => { const n = document.querySelector('#gxDwN'), T = [...n.querySelectorAll('tbody tr')].map(t => [...t.cells].map(c => c.textContent));
                      return { T, n: document.querySelector('#gxDwSw small').textContent, largo: n.scrollWidth > n.clientWidth, pag: document.documentElement.scrollWidth, alte: [...n.querySelectorAll('tbody tr')].map(t => t.getBoundingClientRect().height) } }""")
                    self.assertEqual(len(r["T"]), 11); self.assertEqual([x[2] for x in r["T"] if len(x) == 5], ["short"] * 5 + ["long"] * 5); self.assertIn("chiusura", r["T"][5][1])                # senza prezzo in diretta lo dice
                    self.assertEqual(r["n"], str(len(L))); self.assertFalse(r["largo"]); self.assertLessEqual(r["pag"], w); self.assertLess(max(r["alte"]), 34, "una riga della tabella va a capo"); self.assertEqual(er, []); q.close()
            b.close(); srv.shutdown()


if __name__ == "__main__": unittest.main()
