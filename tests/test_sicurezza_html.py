"""Testi esterni nella pagina (09/12/2026, revisione esterna).

1. Il report entra in index.html dentro <script>: un titolo RSS con "</script>" chiudeva il blocco ed eseguiva codice (XSS, con la
   sessione Supabase del Wallet nella stessa origine). Ora ogni JSON incollato nell'HTML passa da dashboard.json_in_script.
2. news._clean toglieva i tag prima dell'unescape: "&lt;script&gt;" tornava markup dopo la pulizia.
3. Nel template i testi delle notizie passano da esc() e i link solo se http(s) (safeHref)."""
import http.server
import json
import re
import tempfile
import threading
import unittest
from functools import partial
from pathlib import Path

from radar import news
from radar.dashboard import json_in_script, render

from tests.test_pagina_leggera import report as base_report

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()

CATTIVI = [
    "</script><script>window.__x=1</script>",
    "</SCRIPT ><script>window.__x=2</script>",
    "<!--<script>window.__x=3</script>",
    "<img src=x onerror=\"window.__y=1\">",
    "Titolo con \u2028 separatore \u2029 e & commerciale",
    "/*__SUPABASE__*/null <!--__PAGES__--> /*__BUILD__*/null",   # segnaposto del template dentro un testo: resta testo
]


def report_pulito() -> dict:
    r = base_report()
    for k in ("weekly", "weekly_eth"):   # campi che la pagina vera si aspetta e il report sintetico non ha
        r[k] = dict(r[k], market="perp", expo=1.0)
    return r


def report_cattivo() -> dict:
    r = report_pulito()
    extra = [{"title": t, "summary": t, "source": t, "date": "2026-11-26T07:00:00Z", "group": "noi", "theme": "mercato",
              "assets": ["BTC"], "level": "alto", "link": "javascript:window.__z=1", "why": [t]} for t in CATTIVI]
    r["news"] = extra + r["news"]
    r["calendar"] = [{"name": CATTIVI[3], "title": CATTIVI[0], "date": "2099-11-27T13:30:00Z", "impact": "alto",
                      "country": CATTIVI[3], "forecast": CATTIVI[3], "previous": "1.0%", "note": CATTIVI[0]}]
    return r


def blocco_dati(html: str) -> str:
    i = html.index("const R = ")
    return html[i:html.index("\n", i)]


class JsonInScript(unittest.TestCase):
    def test_nessun_carattere_pericoloso_e_stesso_valore(self):
        o = {"t": CATTIVI, "n": 1.5, "u": "àé€ \u2028\u2029"}
        s = json_in_script(o)
        for bad in ("<", ">", "&", "\u2028", "\u2029"):
            self.assertNotIn(bad, s)
        self.assertEqual(json.loads(s), o)

    def test_render_senza_chiusura_dello_script_nei_dati(self):
        with tempfile.TemporaryDirectory() as t:
            html = render(report_cattivo(), Path(t) / "index.html").read_text()
        riga = blocco_dati(html)
        for bad in ("</script", "<script", "<!--"):
            self.assertFalse(bad in riga.lower(), bad)   # assertFalse: niente pagina intera nel messaggio
        self.assertFalse("window.__x=1</script>" in html)
        # i dati restano identici una volta letti
        r = json.loads(riga[len("const R = "):].rstrip().rstrip(";"))
        self.assertEqual(r["news"][0]["title"], CATTIVI[0])

    def test_ogni_segnaposto_usa_la_funzione_sicura(self):
        src = (ROOT / "radar" / "dashboard.py").read_text()
        for seg in ("/*__DATA__*/null", "/*__SUPABASE__*/null", "/*__BUILD__*/null"):
            for line in (l for l in src.splitlines() if f'"{seg}"' in l and ".replace(" in l):
                self.assertNotRegex(line, r"json\.dumps\(", line)


class PuliziaNotizie(unittest.TestCase):
    def test_clean_entita_doppie_non_tornano_markup(self):
        for raw in ("&lt;script&gt;alert(1)&lt;/script&gt; BTC sale", "&amp;lt;img src=x onerror=alert(1)&amp;gt; BTC",
                    "<b>BTC</b> &amp;lt;b&amp;gt;", "BTC <script>alert(1)</script> sale"):
            out = news._clean(raw)
            self.assertNotIn("<", out, raw)
            self.assertNotIn(">", out, raw)
            self.assertIn("BTC", out)

    def test_clean_testo_normale_invariato(self):
        self.assertEqual(news._clean("Bitcoin &amp; Ether: +5% oggi"), "Bitcoin & Ether: +5% oggi")
        self.assertEqual(news._clean("<p>Fed  taglia</p>"), "Fed taglia")
        self.assertEqual(news._clean("BTC &lt; 100k, ETH > 3k"), "BTC ＜ 100k, ETH ＞ 3k")   # confronti: il testo resta

    def test_link_solo_http(self):
        self.assertEqual(news._safe_link("javascript:alert(1)"), "")
        self.assertEqual(news._safe_link(" JaVaScRiPt:alert(1)"), "")
        self.assertEqual(news._safe_link("data:text/html,x"), "")
        self.assertEqual(news._safe_link("https://x.org/a?b=1"), "https://x.org/a?b=1")


class Template(unittest.TestCase):
    def test_link_delle_notizie_filtrati(self):
        self.assertTrue("const safeHref" in T)
        self.assertFalse('href="${esc(n.link)}"' in T)
        self.assertFalse('href="${esc(top.link)}"' in T)

    def test_campi_esterni_del_calendario_con_esc(self):
        self.assertFalse("<small>${e.country}</small>" in T)
        self.assertFalse('<span class="imp ${e.impact}">${e.impact}</span>' in T)


class NelBrowser(unittest.TestCase):
    """Pagina vera servita in http (i file a parte arrivano con fetch). Il report sintetico di test_pagina_leggera non ha tutte le
    chiavi di quello vero: la pagina "funziona" se gli errori JS sono gli stessi del report pulito (nessun errore in più)."""

    def giro(self, rep: dict, b) -> tuple[list[str], object, str]:
        t = tempfile.mkdtemp()
        render(rep, Path(t) / "index.html")
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), partial(_Quiet, directory=t))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        errs, pg = [], b.new_page(viewport={"width": 400, "height": 800})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        url = f"http://127.0.0.1:{srv.server_address[1]}/index.html?demo=1"   # demo: niente schermata di accesso (solo in locale)
        pg.goto(url); pg.wait_for_timeout(800)
        return errs, pg, url

    def test_nessun_codice_eseguito_e_pagina_funzionante(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright non installato")
        try:
            p = sync_playwright().start()
            b = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"chromium non disponibile: {e}")
        try:
            base, pg0, url0 = self.giro(report_pulito(), b)
            pg0.goto(url0 + "#notizie"); pg0.wait_for_timeout(1200)
            errs, pg, url = self.giro(report_cattivo(), b)
            self.assertEqual(pg.evaluate("typeof R"), "object")
            self.assertEqual(pg.evaluate("R.news.slice(0, %d).map(n => n.title)" % len(CATTIVI)), CATTIVI)
            pg.goto(url + "#notizie"); pg.wait_for_timeout(1200)
            for k in ("__x", "__y", "__z"):
                self.assertIsNone(pg.evaluate(f"window.{k} === undefined ? null : window.{k}"), k)
            self.assertIn(CATTIVI[0], pg.evaluate("document.getElementById('nwGroups').textContent"))          # il titolo si legge come testo
            hrefs = pg.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))")
            self.assertFalse([h for h in hrefs if re.match(r"\s*javascript:", h, re.I)], hrefs)
            self.assertEqual(errs, base)
        finally:
            b.close(); p.stop()


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == "__main__":
    unittest.main()
