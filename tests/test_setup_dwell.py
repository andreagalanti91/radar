"""Prossimi setup Dwell (radar/setup_dwell.py): grado del tocco, ordini, stop, obiettivo; avviso; stessi conti nella pagina."""
import json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from radar import dwell_vivi as V, setup_dwell as S
ROOT = Path(__file__).resolve().parents[1]; T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8"); Q, H = S.Q, 3_600_000; ORA = 20_000 * V.G + 7 * 60_000


def liv(p, tipo="attivo", giorno=True, tocco=None, lato="sotto"): return {"prezzo": p, "tipo": tipo, "giorno": giorno, "tocco": tocco, "lato": lato, "visto": ORA, "gia": False}
def candele(da, a, n=300): x = np.linspace(da, a, n); t = ORA // Q * Q - np.arange(n)[::-1] * Q - Q; return np.c_[t, x * 1.0005, x * .9995, x, np.full(n, 1e6)]
L = [liv(52000.0), liv(50600.0), liv(49900.0, "memoria", False), liv(48800.0), liv(47000.0, "tuo", False)]


class Regola(unittest.TestCase):
    def test_grado(self):
        g = lambda x, r: S.grado(x, r, ORA); self.assertEqual([g(L[1], .031), g(L[1], .029), g(L[2], .05), g(liv(1, tocco=ORA - 23 * H), .05), g(liv(1, tocco=ORA - 25 * H), .05), g(L[1], None)], ["forte", "debole", "medio", "medio", "forte", "debole"])

    def test_scaletta_dell_utente(self):
        p = S.piano(L[1], -1, L); self.assertEqual([round(o[0], 1) for o in p["ordini"]], [50549.4, 50802.4, 51004.8]); self.assertAlmostEqual(p["sl"], 51359.0); self.assertEqual((p["tp"], p["livello"]), (48800.0, True))      # salta quello in memoria: un livello del giorno punta a un livello del giorno
        self.assertAlmostEqual(sum(o[1] for o in p["ordini"]), 1); self.assertAlmostEqual(p["perdita"], 51359 / p["medio"] - 1 + .0009, 6)

    def test_obiettivo(self):
        self.assertEqual(S.piano(L[4], 1, L)["tp"], 48800.0); p = S.piano(L[0], 1, L); self.assertFalse(p["livello"]); self.assertAlmostEqual(p["tp"], p["medio"] * 1.02)      # nessun livello sopra: 2%
        self.assertEqual(len(S.piano(L[1], -1, L, False)["ordini"]), 1); self.assertGreater(S.piano(L[1], 1, L)["ordini"][0][0], L[1]["prezzo"])

    def test_corsa(self):
        c = candele(48000, 48000); self.assertAlmostEqual(S.corsa24(c, 50400.0, -1, ORA), .05); self.assertAlmostEqual(S.corsa24(c, 45600.0, 1, ORA), .05); self.assertIsNone(S.corsa24(c[-20:], 50400.0, -1, ORA)); self.assertIsNone(S.corsa24(None, 1, 1, ORA)); self.assertIsNone(S.corsa24(c, 50400.0, -1, ORA + 80 * H))

    def test_nuovi_e_giorno(self):
        r = np.random.default_rng(3); n = 24 * 96; x = np.where(np.arange(n) < n // 2, 50000, 45000) * (1 + .0008 * r.normal(size=n)); t = ORA // Q * Q - np.arange(n)[::-1] * Q - Q; K = V.calcola(np.c_[t, x * 1.0004, x * .9996, x, np.full(n, 1e6)], [52000.0])
        self.assertEqual([y["giorno"] for y in K if abs(y["prezzo"] / 45000 - 1) < .006], [True]); self.assertFalse(any(y["giorno"] for y in K if y["prezzo"] > 49000))


class Avviso(unittest.TestCase):
    def test_righe(self):
        t = V.messaggio(L[1], L, 50500, ORA, candele(48000, 48000)); [self.assertIn(x, t) for x in ("🟢 <b>Tocco forte</b>: corsa +5,4% in 24 ore", "da $60.000 a $73.568", "$50.549 · $50.802 · $51.005", "Stop $51.359 · obiettivo $48.800", "livello dopo", "SHORT")]
        t = V.messaggio(L[2], L, 49800, ORA, candele(48000, 48000)); self.assertIn("Tocco medio", t); self.assertIn("in perdita", t); self.assertIn("Tocco debole", V.messaggio(L[1], L, 50500, ORA, candele(50000, 50000))); self.assertNotIn("Tocco", V.messaggio(L[1], L, 50500, ORA))


class Pagina(unittest.TestCase):
    def test_stessi_conti_in_pagina(self):
        if not shutil.which("node"): self.skipTest("node non installato")
        c = candele(47000, 49500); b = S.build(c, L, ORA); js = T[T.index("// <setupDw>"):T.index("// </setupDw>")]
        o = subprocess.run(["node", "-e", js + ";const C=JSON.parse(process.argv[1]),O=+process.argv[2];console.log(JSON.stringify(C.livelli.flatMap(x=>[-1,1].flatMap(d=>[true,false].map(s=>{const r=SDW.corsa(C,x,d,O);return [r,SDW.grado(x,r,O),SDW.piano(x,d,C.livelli,s)]})))))", json.dumps(b), str(ORA)], capture_output=True, text=True, check=True).stdout; i = iter(json.loads(o))
        for x in L:
            for d in (-1, 1):
                for s in (True, False):
                    r, g, p = next(i); q, z = S.corsa24(c, x["prezzo"], d, ORA), S.piano(x, d, L, s); self.assertAlmostEqual(r, q, 4); self.assertEqual(g, S.grado(x, q, ORA)); self.assertEqual(p["livello"], z["livello"]); [self.assertAlmostEqual(p[k], z[k], 6) for k in ("medio", "sl", "tp", "perdita", "guadagno")]; np.testing.assert_allclose(p["ordini"], z["ordini"])

    def test_agganci(self):
        c = (ROOT / "radar" / "cli.py").read_text(encoding="utf-8"); self.assertIn('mod("setup_dwell").giro(now)', c); self.assertIn('"setup_dwell", "infraday"', c); i = T.index("function renderSetup"); self.assertLess(T.rindex("/*@parte:brevi*/", 0, i), i); self.assertGreater(T.index("/*@fine:brevi*/"), i); self.assertEqual(T.count('id="sdW"'), 1)

    def test_numeri_dello_studio(self):
        for g in ("forte", "medio", "debole"): self.assertEqual([S.DATI[g][k][2] > 60_000 for k in ("unico0", "unico1", "scala0", "scala1")], [g == "forte"] * 4); self.assertEqual([a > b for a, b in zip(S.DATI[g]["quote"], S.DATI["pari"])], [g == "forte"] * 4)

    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        stile = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", T, re.S)); aiuti = """window.$=id=>document.getElementById(id);const nfIT=(x,d=0)=>Math.abs(x).toFixed(d).replace(/^0?/,m=>m).replace('.',',').replace(/\\B(?=(\\d{3})+(?!\\d)(,|$))/g,'.').replace(/^/,x<0&&+x.toFixed(d)?'−':'');const usd=x=>(Math.round(x)<0?'−':'')+'$'+nfIT(Math.abs(Math.round(x)));const pct=(x,d=1)=>(x>0?'+':'')+nfIT(x,d)+'%';const escS=String;const kSide=(s,t)=>`<span class="k-side ${s}">${t||s}</span>`;const kStat=(l,v,d)=>`<div class="k-stat"><span class="l">${l}</span><b class="v">${v}</b><span class="d">${d||''}</span></div>`;const kRow=(i,t,s,r)=>`<div class="k-row"><div class="t"><b>${t}</b><small>${s||''}</small></div><div class="rv">${r}</div></div>`;const kNote=t=>`<p class="k-note">${t}</p>`;const kSec=(h,x)=>h+x;window.kSheet=(t,h)=>{window.F=h};const onRef=f=>{window.agg=f};const REF={live:false,px:0};"""
        c = candele(47500, 49500); b = S.build(c, L, ORA); js = T[T.index("// <setupDw>"):T.index('// ---- Altro · "Infraday" (report.infraday')]
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            f = Path(d) / "p.html"; f.write_text(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><style>{stile}</style><body><div class=view id=v-palestra><div class=sdW id=sdW><section class=k-card id=inCard></section></div></div><script>{aiuti};const R={{setup_dwell:{json.dumps(b)}}};{js}</script>", encoding="utf-8"); br = pw.chromium.launch()
            for w in (400, 1280):
                p = br.new_page(viewport={"width": w, "height": 900}); er = []; p.on("pageerror", lambda x: er.append(str(x))); p.goto(f"file://{f}"); p.wait_for_selector(".sdSvg"); self.assertEqual(er, []); self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), w)
                p.click('.sdL[data-p="50600"]'); t = p.inner_text("#sdPl"); [self.assertIn(x, t) for x in ("$50.549", "$51.005", "$51.359", "$48.800", "Forte", "73.568")]; p.click('#sdScala [data-v="0"]'); self.assertIn("81.514", p.inner_text("#sdPl")); p.click('#sdMeta [data-v="1"]'); self.assertIn("66.888", p.inner_text("#sdPl"))
                p.fill("#sdLeva", "80"); self.assertIn("liquidazione", p.inner_text("#sdPl")); p.fill("#sdPe", "50.600"); self.assertEqual(p.get_attribute("#sdPq", "placeholder"), "0,01"); p.fill("#sdPq", "0,02"); t = p.inner_text("#sdPos"); [self.assertIn(x, t) for x in ("Stop del piano", "$51.359", "$50.554", "obiettivo del piano")]; p.evaluate("agg()"); self.assertEqual(p.input_value("#sdPe"), "50.600"); p.click("#sdM"); self.assertIn("Forte", p.evaluate("F")); self.assertEqual(er, [])
                bi = p.evaluate("[...document.querySelectorAll('.tg rect')].map(e=>{const r=e.getBoundingClientRect();return [r.top,r.bottom]}).sort((a,b)=>a[0]-b[0])"); self.assertTrue(all(b[0] >= a[1] - .6 for a, b in zip(bi, bi[1:])))      # etichette mai sovrapposte
            br.close()


if __name__ == "__main__": unittest.main()
