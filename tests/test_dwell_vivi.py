"""Livelli Dwell vivi e avviso «BTC vicino a un livello» (radar/dwell_vivi.py, 25/12/2026)."""
import json, tempfile, unittest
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
        c = V.candele(ora, get); self.assertEqual(c[-1, 0], T0 + 80 * G - Q); self.assertTrue((np.diff(c[:, 0]) == Q).all()); self.assertTrue(all("binance.vision" in u for u in chieste))


def liv(p, tipo="attivo", tocco=T0): return {"prezzo": p, "tipo": tipo, "visto": T0, "tocco": tocco}


class Avvisi(unittest.TestCase):
    L = [liv(51000.0, "memoria"), liv(50000.0), liv(48000.0)]
    def test_una_volta_finche_non_si_allontana(self):
        st, h = {}, 3_600_000; f = lambda px, ore: V.vicino(st, self.L, px, T0 + int(ore * h))
        self.assertIsNone(f(49500, 0)); self.assertEqual(f(49900, 1)["prezzo"], 50000.0); self.assertIsNone(f(49950, 1.1)); self.assertIsNone(f(49800, 30))     # mai allontanato dell'1%
        self.assertIsNone(f(49400, 31)); self.assertEqual(f(49900, 32)["prezzo"], 50000.0); self.assertIsNone(f(49400, 33)); self.assertIsNone(f(49900, 34))     # allontanato, ma non sono passate 24 ore
        self.assertEqual(f(50950, 35)["prezzo"], 51000.0)

    def test_livello_spostato_di_poco_non_riavvisa(self):
        st = {}; self.assertTrue(V.vicino(st, [liv(50000.0)], 49900, T0)); self.assertIsNone(V.vicino(st, [liv(50080.0)], 49950, T0 + Q)); json.dumps(st)

    def test_messaggio(self):
        t = V.messaggio(liv(50000.0, "memoria", T0 - 16 * G), self.L, 49900, T0)
        for x in ("$50.000", "sopra (+0,2%)", "in memoria", "16 giorni fa", "SHORT, il prezzo arriva da sotto", "sopra $51.000", "sotto $48.000", "non un ingresso"): self.assertIn(x, t)
        self.assertIn("LONG, il prezzo arriva da sopra", V.messaggio(liv(50000.0), self.L, 50100, T0))
        self.assertEqual(V._eta(T0 - 4_300_000, T0), "un'ora fa")
        self.assertTrue(V.sonoro(liv(1, "tuo"), T0)); self.assertTrue(V.sonoro(liv(1, tocco=T0 - 4 * G), T0)); self.assertFalse(V.sonoro(liv(1), T0))

    def test_passo_ricalcola_ogni_15_minuti_e_regge_la_rete_ferma(self):
        n, inv = [], []; v = V.Vivi(None, lambda t, **k: inv.append(t) or True, log=lambda *_: None); ora = T0
        with mock.patch.object(V, "candele", side_effect=lambda o, g: n.append(o)), mock.patch.object(V, "calcola", return_value=self.L):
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
        js = """const g=require(process.argv[1]);const d={asset:'BTC',livelli:[{prezzo:1}],vivi:{calcolato:5,livelli:[{prezzo:90,tipo:'attivo',tocco:3},{prezzo:100,tipo:'tuo',tocco:null},{prezzo:90,tipo:'memoria'},{prezzo:-1,tipo:'tuo'},{prezzo:80,tipo:'altro'}]}};
        const v=g.parseDw(d).vivi;console.log(JSON.stringify([v,g.parseDw({...d,vivi:null}).vivi,g.parseDw({...d,vivi:{livelli:[]}}).vivi,g.etaDw(null,0),g.etaDw(0,18e5),g.etaDw(0,36e5*1.2),g.etaDw(0,36e5*30),g.etaDw(0,864e5*21)]))"""
        r = json.loads(subprocess.run(["node", "-e", js, str(Path(V.__file__).parent / "pages" / "grafico_famiglie.js")], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(r[0], {"calcolato": 5, "livelli": [{"prezzo": 100, "tipo": "tuo", "tocco": None}, {"prezzo": 90, "tipo": "attivo", "tocco": 3}]})
        self.assertEqual(r[1:], [None, None, "oltre 60 giorni", "adesso", "un'ora fa", "30 ore fa", "21 giorni fa"])

    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        import functools, http.server, threading, time
        from radar.dashboard import render
        rep = json.loads((Path(__file__).parent / "dati_livelli_famiglie" / "report_grafico_20261207.json").read_text()); rep.pop("_nota", None); px = float(rep["livelli"]["prezzo"]); ora = int(time.time() * 1000)
        L = [liv(round(px * (1 + i * .013 + .004), 1), ("memoria", "attivo", "tuo", "nuovo")[i % 4], ora - abs(i) * G) for i in range(20, -13, -1)]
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
                    q.goto(f"http://127.0.0.1:{srv.server_address[1]}/?demo=1#grafico"); q.wait_for_selector("#gxDwN table", timeout=30000); r = q.evaluate("""() => { const n = document.querySelector('#gxDwN'), T = [...n.querySelectorAll('tbody tr')].map(t => [...t.cells].map(c => c.textContent));
                      return { T, n: document.querySelector('#gxDwSw small').textContent, largo: n.scrollWidth > n.clientWidth, pag: document.documentElement.scrollWidth, alte: [...n.querySelectorAll('tbody tr')].map(t => t.getBoundingClientRect().height) } }""")
                    self.assertEqual(len(r["T"]), 11); self.assertEqual([x[2] for x in r["T"] if len(x) == 5], ["short"] * 5 + ["long"] * 5); self.assertEqual(r["T"][5][1], "prezzo di adesso")
                    self.assertEqual(r["n"], str(len(L))); self.assertFalse(r["largo"]); self.assertLessEqual(r["pag"], w); self.assertLess(max(r["alte"]), 34, "una riga della tabella va a capo"); self.assertEqual(er, []); q.close()
            b.close(); srv.shutdown()


if __name__ == "__main__": unittest.main()
