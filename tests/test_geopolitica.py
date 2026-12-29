"""Notizie che pesano (radar/geopolitica.py, radar/news.py): tema guerre, indice settimanale, riquadro. Nessuna rete vera."""
import json, re, tempfile, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from radar import geopolitica as Z, news as N, setup_dwell as S
from tests import test_setup_dwell as TS
ORA = int(datetime(2026, 12, 29, 12, tzinfo=timezone.utc).timestamp() * 1000)
def it(t, ore=1, fonte="Cointelegraph", testo=""): return {"source": fonte, "title": t, "link": "https://x/" + t[:9].replace(" ", ""), "summary": testo, "date": (datetime.fromtimestamp(ORA / 1000, timezone.utc) - timedelta(hours=ore)).isoformat()}


class Tema(unittest.TestCase):
    def test_guerre(self):      # riproduce il problema: l'attacco a Cuba finiva sotto «mercato»
        for t in ("Bitcoin holds near $48.5K as US strikes on Cuba weigh on stocks", "Cuba strike clouds $50K BTC price outlook: Three things to know in Bitcoin this week", "US launches airstrikes in Havana", "Iran war fears send oil higher"): x = N.classify(it(t)); self.assertEqual((x["theme"], x["group"]), ("geo", "noi"), t)
    def test_usi_figurati(self):
        for t in ("Bitcoin options strike price at $50K", "Stablecoin wars heat up", "China strikes trade deal with US", "Trump's war on crypto is over", "Bank price war hits fees", "North Korean hackers attack exchange", "Trade war fears grow"): self.assertNotEqual(N.classify(it(t))["theme"], "geo", t)
        self.assertNotEqual(N.classify(it("Bitcoin rises", testo="after the war in Iran"))["theme"], "geo")      # solo nel titolo
    def test_non_si_perde_fra_i_doppioni(self):      # caso vero del 28/12/2026: il titolo sui chip cinesi prendeva il tema della notizia su Cuba
        x = N.dedupe([N.classify(it("Bitcoin dips to $48.4k as China chip curbs weigh on risk appetite", 1)), N.classify(it("Bitcoin dips to $48.4k as Cuba strike weighs on risk appetite", 5))]); self.assertEqual([n["theme"] == "geo" for n in x], [False, True])


class Indice(unittest.TestCase):
    def test_soglia(self): self.assertAlmostEqual(Z.soglia([100, 110] * 60), 105 + 3 * (25 * 90 / 89) ** .5)
    def test_una_volta_a_settimana(self):
        R = [((datetime(2026, 9, 1) + timedelta(days=i)).date().isoformat(), 100. + i % 2) for i in range(118)] + [("2026-12-28", 300.)]; get = mock.Mock(return_value=mock.Mock(content=b"x"))
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"):
            self.assertTrue(Z.serve(d, ORA)); s = Z.giro(d, ORA, get, lambda b: R); self.assertEqual((s["data"], s["indice"]), ("2026-12-28", 300.)); self.assertLess(s["soglia"], 103); self.assertFalse(Z.serve(d, ORA + 5 * Z.G)); self.assertTrue(Z.serve(d, ORA + 7 * Z.G))
            v = ORA + 7 * Z.G; Z.giro(d, v, mock.Mock(side_effect=OSError)); q = json.loads((Path(d) / Z.FILE).read_text()); self.assertEqual(q["indice"], 300.); self.assertFalse(Z.serve(d, v + 3_600_000)); self.assertTrue(Z.serve(d, v + Z.G))      # fonte ferma: resta il dato, si riprova domani
    def test_riquadro(self):
        L = [N.classify(x) for x in (it("Cuba strike: markets shrug", 80), it("US strikes on Cuba", 5), it("Bitcoin falls after Iran war news", 6), it("Bitcoin rises", 1))]
        with tempfile.TemporaryDirectory() as d:
            p = Z.pesano(L, {"assets": [{"key": "vix", "close": 14.82, "date": "2026-12-24"}]}, d, ORA); self.assertEqual([n["title"] for n in p["notizie"]], ["Bitcoin falls after Iran war news", "US strikes on Cuba"]); self.assertEqual((p["indice"], p["vix"]["valore"], p["feed"]), (None, 14.82, True)); self.assertEqual(Z.pesano(None, None, d, ORA), {"notizie": [], "feed": False, "indice": None, "vix": None})
    def test_nessuna_decisione_le_legge(self):
        for f in (Path(Z.__file__).parent).glob("*.py"):
            if f.name not in ("cli.py", "geopolitica.py"): self.assertNotRegex(f.read_text(encoding="utf-8"), r"import[^\n]*geopolitica|geopolitica\.(json|py)", f.name)


class Pagina(unittest.TestCase):
    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        T = TS.T; stile = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", T, re.S)); aiuti = re.search(r'aiuti = """(.*?)"""', Path(TS.__file__).read_text(encoding="utf-8"), re.S).group(1).replace("\\\\", "\\"); js = T[T.index("// <setupDw>"):T.index("/*@fine:brevi*/")]; c = TS.candele(48000, 49500)
        L = [TS.liv(float(p), g, g == "attivo") for p, g in ((55000, "memoria"), (52500, "memoria"), (51000, "attivo"), (50000, "attivo"), (49450, "memoria"), (49000, "attivo"), (48000, "memoria"), (47000, "memoria"), (44000, "memoria"))]; b = S.build(c, L, TS.ORA); V = {"2": [.11, .33, .07], "1": [.05, .22, .01], "3": [.41, .62, .13], "5": [.39, .61, .02], "6": [.12, .31, .004], "7": [.06, .21, .001]}
        b["tocchi"] = {"prezzo": 49500.0, "griglia": [-.005, 0, .005], "righe": [V] * 3, "fino": 20812, "casi": 340874}; b["pesano"] = {"notizie": [{"title": "US strikes on <Cuba>", "link": "javascript:alert(1)", "source": "Cointelegraph", "date": "2026-12-28T16:43:29+00:00"}], "feed": True, "indice": {"data": "2026-12-28", "indice": 175.7, "soglia": 268.2}, "vix": {"data": "2026-12-24", "valore": 14.82}}
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            br = pw.chromium.launch(); f = Path(d) / "p.html"
            for blocco, w in ((b, 400), (b, 1280), ({**b, "tocchi": None, "pesano": None}, 400)):
                f.write_text(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><style>{stile}</style><body><div class=view id=v-palestra><div class=sdW id=sdW></div></div><script>{aiuti};const R={{setup_dwell:{json.dumps(blocco)}}};{js.replace('const e = escS, F = C.dati', 'const e = s=>String(s).replace(/</g,`&lt;`), F = C.dati')}</script>", encoding="utf-8")
                p = br.new_page(viewport={"width": w, "height": 900}); er = []; p.on("pageerror", lambda x: er.append(str(x))); p.goto(f"file://{f}"); p.wait_for_selector(".sdSvg"); self.assertEqual(er, []); self.assertNotIn("Notizie che pesano", p.inner_text("#sdW"))      # dal 29/12 sta in «Storico e dati»
                p.click("#sdM"); p.evaluate("document.querySelector('#sdW').insertAdjacentHTML('beforeend','<div>'+F+'</div>')"); self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), w); t = p.inner_text("#sdW")
                if not blocco["tocchi"]: self.assertIn("Dove può andare il prezzo", t); self.assertNotIn("Notizie che pesano", t); self.assertEqual(p.locator("#sdV details").count(), 0); continue
                self.assertIn("Tutti i livelli", t); q = p.locator("table.sdVT.q"); self.assertEqual(q.locator("tr").count(), 1 + 3 + 1 + 1 + 3); self.assertIn("41", q.inner_text()); self.assertIn("13", q.inner_text()); self.assertLessEqual(p.evaluate("(()=>{const t=document.querySelector('.sdVT.q');return t.scrollWidth-t.parentNode.clientWidth})()"), 0)
                self.assertIn("Altri 2 livelli", t); [self.assertIn(x, t) for x in ("Notizie che pesano", "US strikes on <Cuba>", "176", "268", "14,8", "Un avviso, non una regola")]; self.assertEqual(p.get_attribute(".sdN", "href"), "#"); self.assertEqual(er, [])
            br.close()


if __name__ == "__main__": unittest.main()
