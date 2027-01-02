"""Diario delle operazioni Dwell (radar/diario_dwell.py, 01/01/2027). Tutto senza rete."""
import json, re, tempfile, unittest
from pathlib import Path
from radar import diario_dwell as D, infraday as I, rottura as Ro
ROOT = Path(__file__).resolve().parents[1]; T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8"); H = 3_600_000; T0 = 1798848000000
op = lambda a, b, r, q=.25, d=1, px=50000.4, p="obiettivo": {"entrata": T0 + a * H, "uscita": T0 + b * H, "r": r, "quota": q, "d": d, "px": px, "perche": p}


def registri(d, inf=(), rot=(), aperta=None):
    for f, m, c, o in ((D.F_INF, I, inf, None), (D.F_ROT, Ro, rot, aperta)): (Path(d) / f).write_text(json.dumps({**m.vuoto(), "chiuse": list(c), "aperta": o}))


class Conto(unittest.TestCase):
    def test_posizione_sul_conto_all_entrata(self):      # la seconda entra prima che la prima si chiuda: niente interessi sulla prima
        c, k = D.conto([op(0, 10, .04), op(5, 20, .04, .2)]); self.assertAlmostEqual(c, 60000 + 600 + 480); self.assertEqual(k, 0)
        c, k = D.conto([op(0, 10, -.02), op(10, 20, .02)]); self.assertAlmostEqual(c, 59700 * 1.005); self.assertAlmostEqual(k, .005); self.assertEqual(D.conto([]), (60000, 0))

    def test_il_2026_torna_con_lo_studio(self):
        S = json.loads(D.STORICO.read_text()); f = lambda X: D.sunto([{"entrata": x[0], "uscita": x[1], "r": x[5] / 100, "quota": .5 / x[6]} for x in X])
        for X, k in ((S, "insieme26"), ([x for x in S if x[2] == 0], "infraday26"), ([x for x in S if x[2] == 1], "sola26")): n, v, c, calo = f(X); r = D.RIF[k]; self.assertEqual((n, round(100 * v / n)), tuple(r[:2])); self.assertLess(abs(c - r[2]), 40, k); self.assertLessEqual(calo, r[3] + .1)
        self.assertTrue(all(x[1] > x[0] and x[7] in "ost" for x in S)); self.assertEqual([x[1] for x in S], sorted(x[1] for x in S))


class Giro(unittest.TestCase):
    def test_registri_veri_e_ordine(self):
        with tempfile.TemporaryDirectory() as d:
            registri(d); b = D.giro(d); self.assertEqual((b["chiuse"], b["aperte"], b["vivo"]["insieme"]), ([], [], [0, 0, 60000, 0.0])); self.assertEqual(len(b["storico"]), 49)
            registri(d, [op(0, 10, .02)], [op(2, 30, -.0264, .19, -1, 51000, "stop")], {**op(40, 0, 0, d=-1), "ob": .02, "stop": .025}); b = D.giro(d); self.assertEqual(b["aperte"][0][5:], [49000, 51250, T0 + 280 * H]); self.assertIsNone(b["prezzo"]); self.assertEqual([x[2] for x in b["chiuse"]], [1, 0]); self.assertEqual(b["chiuse"][0][3:], [-1, 51000, -2.64, "s"]); self.assertEqual(b["aperte"][0][:5], [T0 + 40 * H, None, 1, -1, 50000]); self.assertEqual(b["vivo"]["insieme"][:2], [2, 1]); self.assertEqual(b["vivo"]["infraday"][2], 60300)
            (Path(d) / D.F_ROT).unlink()
            with self.assertRaises(FileNotFoundError): D.giro(d)      # mai un diario a metà

    def test_legge_cio_che_scrivono_i_motori(self):
        st = I.vuoto(); st["aperta"] = {**op(0, 0, 0), "ob": .02, "cassa": -I.CM, "peggio": -I.CM}; st["aperta"].pop("uscita"); I._chiudi(st, st["aperta"], T0 + H, .02, I.CM, "obiettivo"); self.assertEqual(D.riga(st["chiuse"][0], 0), [T0, T0 + H, 0, 1, 50000, 1.96, "o"]); self.assertAlmostEqual(D.conto(st["chiuse"])[0], st["conto"])

    def test_stop_e_obiettivo_uguali_all_avviso(self):
        from radar import setup_dwell as SD
        st = I.vuoto() | {"versione": 1, "livelli": {"20819": [47245.8, 48683.9, 49419.3]}, "aperta": {"d": 1, "entrata": 20819 * I.G + 52440000, "px": 48732.5839, "livello": 48683.9, "ob": .01409, "cassa": 0, "peggio": 0, "quota": .3}}; I.migra(st); P = SD.piano({"prezzo": 48683.9, "giorno": True}, 1, [{"prezzo": x, "giorno": True} for x in st["livelli"]["20819"]], False)
        self.assertEqual(D.aperta(st["aperta"], 0)[3:7], [1, 48733, round(P["tp"]), round(P["sl"])])

    def test_agganci(self):
        c = (ROOT / "radar/cli.py").read_text(encoding="utf-8"); self.assertLess(c.index('mod("rottura").giro'), c.index('mod("diario_dwell").giro(DATA_DIR)')); self.assertIn('"diario_dwell", "mappa_dwell"', c); self.assertNotIn("write_text", (ROOT / "radar/diario_dwell.py").read_text(encoding="utf-8")); self.assertLess(T.index("function renderRottura"), T.index("function renderDiario"))


class Pagina(unittest.TestCase):
    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        t = (ROOT / "tests/test_setup_dwell.py").read_text(encoding="utf-8"); i = t.index('aiuti = """') + 11; aiuti = t[i:t.index('"""', i)].replace("\\\\", "\\"); stile = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", T, re.S)); js = T[T.index("(function renderDiario"):T.index('// ---- Infraday · "Livelli Dwell"')]
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            registri(d); vuoto = D.giro(d); registri(d, [op(0, 10, .02)], [op(2, 30, -.0264, .19, -1, 51000, "stop")], {**op(40, 0, 0, d=-1), "ob": .02, "stop": .025}); pieno = D.giro(d) | {"prezzo": 49750.0}; f = Path(d) / "p.html"; br = pw.chromium.launch()
            for w, b in ((320, pieno), (400, vuoto), (400, pieno), (1280, pieno)):
                f.write_text(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><style>{stile}</style><body><div class=view id=v-palestra><div class=sdW id=sdW></div></div><script>{aiuti};const R={{diario_dwell:{json.dumps(b)}}};{js}</script>", encoding="utf-8")
                p = br.new_page(viewport={"width": w, "height": 900}); er = []; p.on("pageerror", lambda x: er.append(str(x))); p.goto(f"file://{f}"); x = p.inner_text("#diCard"); self.assertIn("$60.254", x); self.assertIn("nessuna operazione chiusa" if b is vuoto else "1 in utile su 2", x)
                if b is pieno: [self.assertIn(a, x) for a in ("aperta", "+0,5%", "Obiettivo $49.000 (+2,0%)", "Stop $51.250 (−2,5%)", "Scade: ", "$51.000", "−2,6%", "stop", "+2,0%", "Infraday")]
                if b is pieno:      # il risultato segue il prezzo dal vivo; oltre obiettivo o stop lo dice
                    for px, a in ((49500, "+1,0%\naperta"), (48990, "obiettivo toccato"), (51300, "stop toccato")): p.evaluate(f"REF.live = true; REF.px = {px}; agg()"); self.assertIn(a, p.inner_text("#diCard [data-dia]"))
                p.click("#diM"); z = p.evaluate("F"); self.assertEqual(len(re.findall("<details", z)), 10); self.assertEqual(z.count("k-side"), 49 + (3 if b is pieno else 0)); self.assertIn("$89.820", z); self.assertEqual(er, []); self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), w); p.close()
            br.close()


if __name__ == "__main__": unittest.main()
