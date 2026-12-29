"""Prossimi setup Dwell (radar/setup_dwell.py): grado del tocco, ordini, stop, obiettivo; avviso; stessi conti nella pagina."""
import json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import numpy as np
from radar import dwell_vivi as V, setup_dwell as S, voto_dwell as W
ROOT = Path(__file__).resolve().parents[1]; T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8"); Q, H = S.Q, 3_600_000; ORA = 20_000 * V.G + 7 * 60_000


def liv(p, tipo="attivo", giorno=True, tocco=None, lato="sotto"): return {"prezzo": p, "tipo": tipo, "giorno": giorno, "tocco": tocco, "lato": lato, "visto": ORA, "gia": False}
def candele(da, a, n=300): x = np.linspace(da, a, n); t = ORA // Q * Q - np.arange(n)[::-1] * Q - Q; return np.c_[t, x * 1.0005, x * .9995, x, np.full(n, 1e6)]
L = [liv(52000.0), liv(50600.0), liv(49900.0, "memoria", False), liv(48800.0), liv(47000.0, "tuo", False)]


class Regola(unittest.TestCase):
    def test_grado(self):
        g = lambda x, r: S.grado(x, r, ORA); self.assertEqual([g(L[1], .031), g(L[1], .029), g(L[2], .05), g(liv(1, tocco=ORA - 23 * H), .05), g(liv(1, tocco=ORA - 25 * H), .05), g(L[1], None)], ["forte", "debole", "medio", "medio", "forte", "debole"])

    def test_scaletta_dell_utente(self):
        p = S.piano(L[1], -1, L); self.assertEqual([round(o[0], 1) for o in p["ordini"]], [50549.4, 50802.4, 51004.8]); self.assertAlmostEqual(p["sl"], 51359.0); self.assertAlmostEqual(p["tp"], 48848.8); self.assertEqual((p["dopo"], p["livello"]), (48800.0, True))      # salta quello in memoria: un livello del giorno punta a un livello del giorno
        self.assertAlmostEqual(sum(o[1] for o in p["ordini"]), 1); self.assertAlmostEqual(p["perdita"], 51359 / p["medio"] - 1 + .0009, 6)

    def test_obiettivo(self):
        self.assertAlmostEqual(S.piano(L[4], 1, L)["tp"], 48751.2); p = S.piano(L[0], 1, L); self.assertFalse(p["livello"]); self.assertAlmostEqual(p["tp"], p["medio"] * 1.02)      # nessun livello sopra: 2%
        self.assertEqual(len(S.piano(L[1], -1, L, False)["ordini"]), 1); self.assertGreater(S.piano(L[1], 1, L)["ordini"][0][0], L[1]["prezzo"])

    def test_long_e_short_coerenti(self):      # l'obiettivo di uno short è l'entrata del long al livello dopo, e viceversa; stop e obiettivo sempre dalla parte giusta
        for scala in (True, False):
            a, b = S.piano(L[1], -1, L, scala), S.piano(L[3], 1, L, scala); self.assertAlmostEqual(a["tp"], b["ordini"][0][0]); self.assertAlmostEqual(b["tp"], a["ordini"][0][0])
            for x in L:
                for d in (-1, 1): p = S.piano(x, d, L, scala); self.assertGreater((p["tp"] - p["ordini"][0][0]) * d, 0); self.assertTrue(all((o[0] - p["sl"]) * d > 0 for o in p["ordini"]))

    def test_corsa(self):
        c = candele(48000, 48000); self.assertAlmostEqual(S.corsa24(c, 50400.0, -1, ORA), .05); self.assertAlmostEqual(S.corsa24(c, 45600.0, 1, ORA), .05); self.assertIsNone(S.corsa24(c[-20:], 50400.0, -1, ORA)); self.assertIsNone(S.corsa24(None, 1, 1, ORA)); self.assertIsNone(S.corsa24(c, 50400.0, -1, ORA + 80 * H))

    def test_nuovi_e_giorno(self):
        r = np.random.default_rng(3); n = 24 * 96; x = np.where(np.arange(n) < n // 2, 50000, 45000) * (1 + .0008 * r.normal(size=n)); t = ORA // Q * Q - np.arange(n)[::-1] * Q - Q; K = V.calcola(np.c_[t, x * 1.0004, x * .9996, x, np.full(n, 1e6)], [52000.0])
        self.assertEqual([y["giorno"] for y in K if abs(y["prezzo"] / 45000 - 1) < .006], [True]); self.assertFalse(any(y["giorno"] for y in K if y["prezzo"] > 49000))


class Avviso(unittest.TestCase):
    def test_messaggio(self):
        """29/12/2026, richiesta dell'utente: «un alert dicendo qua vai long, qua vai short». Un ordine, stop, obiettivo; mai le parole forte, medio o debole."""
        t = S.avviso(50600.0, -1, L, 50300, .054); R = t.split("\n"); p = S.piano(L[1], -1, L, False)
        self.assertEqual(R[:6], ["🔴 <b>BTC · VAI SHORT a $50.549</b>", "BTC è a $50.300, manca lo 0,5%: metti un ordine limite", "", "Stop: <b>$51.359</b> (−1,6%)", "Obiettivo: <b>$48.849</b> (+3,4%)", ""]); self.assertEqual((round(p["medio"]), round(p["sl"]), round(p["tp"])), (50549, 51359, 48849))
        [self.assertIn(x, t) for x in ("Livello Dwell $50.600, raggiunto dopo un movimento +5,4% in 24 ore", "50 su 100 in utile", "da $60.000 a $85.514", "Se dopo 12 ore", "Nessun ordine è stato inviato", "#palestra")]; self.assertNotRegex(t.lower(), r"forte|medio|debole|previsione")
        t = S.avviso(48800.0, 1, L, 49000, .04); self.assertTrue(t.startswith("🟢 <b>BTC · VAI LONG a $48.849</b>\nBTC è a $49.000, manca lo 0,3%: metti")); self.assertIn("Obiettivo: <b>$50.549</b> (+3,5%)", t); self.assertIn("movimento −4,0%", t)


    def test_prezzo_gia_oltre(self):
        t = S.avviso(50600.0, -1, L, 50850, .054); self.assertIn("BTC è a $50.850, già oltre dello 0,6%", t); self.assertIn("Il prezzo è già passato", t); [self.assertNotIn(x, t) for x in ("ordine limite", "non entri")]; self.assertIn("sul prezzo giusto adesso", S.avviso(50600.0, -1, L, 50549, .054)); self.assertEqual(S.DATI["predittore"]["tardi"]["forte"][1], 33)



def mercato(ora=ORA, seme=5, n=72 * 96):
    r = np.random.default_rng(seme); x = 50000 * np.exp(np.cumsum(r.normal(0, .0028, n)) * .6); t = ora // Q * Q - np.arange(n)[::-1] * Q - Q; return np.c_[t, x * 1.002, x * .998, x, r.uniform(.5, 2, n) * 1e6]


class Voto(unittest.TestCase):
    def test_niente_futuro_e_verso(self):
        c = mercato(); k = np.c_[c, c[:, 4] * .5]; g = c[95::96, 3]; g = np.r_[np.full(200, 50000.0), g]; a = W.dati(k, g, 51000.0, -1, True, 50000.0, 52000.0); self.assertEqual(len(a), 69); self.assertTrue(np.isfinite(a).all())
        self.assertGreater(a[2], 51000 / c[-97, 3] * .99 - 1); self.assertAlmostEqual(W.dati(k, g, 51000.0, 1, True, 0, 0)[2], -(51000 * 1.0015 / k[-97, 3] - 1), 9)      # corsa nel verso dell'operazione

    def test_voti_e_rete_ferma(self):
        c = mercato(); k = np.c_[c, c[:, 4] * .5]; g = np.r_[np.full(200, 50000.0), c[95::96, 3]]; px = c[-1, 3]; K = [liv(px * 1.03), liv(px * .97, lato="sopra"), liv(px * 1.3)]; visti = []; W.voti(K, k, g, px, .15, lambda x, l, giorno: visti.append((len(x), l, giorno, x[24])) or .1234); self.assertEqual([x.get("voto") for x in K], [.123, .123, None]); self.assertEqual(visti, [(69, px * 1.03, True, -1), (69, px * .97, True, 1)])
        def rotta(*a, **k): raise OSError
        with self.assertRaises(OSError): W.leggi(ORA, rotta)


    def test_avviso_parte_anche_con_la_rete_ferma(self):
        inviati = []; v = V.Vivi(mock.Mock(side_effect=OSError), lambda t: inviati.append(t) or True, log=lambda *_: None); v.acceso = True; v.L, v.t, v.prova, v.c = [liv(50600.0)], ORA, ORA, candele(48000, 48000); v.passo({}, 50590.0, ORA + 60_000); self.assertEqual(len(inviati), 1); self.assertIn("VAI SHORT a $50.549", inviati[0])

    def test_un_operazione_un_messaggio(self):
        """Se l'avviso in anticipo (radar/infraday.py) è già partito per quel livello, al tocco si tace; dopo un avviso al tocco tace quello in anticipo; dopo 24 ore si riparte."""
        for t, l, n in ((ORA, 50600.0, 0), (ORA, 50650.0, 0), (ORA, 52000.0, 1), (ORA - 25 * H, 50600.0, 1)):
            with self.subTest(t=t, l=l):
                k = []; v = V.Vivi(mock.Mock(side_effect=OSError), lambda t, **o: k.append(t) or True, log=lambda *_: None); v.acceso = True; v.L, v.t, v.prova, v.c = [liv(50600.0)], ORA, ORA, candele(48000, 48000)
                st = {"infraday": {"s": None, "pronti": [[t, l]]}}; v.passo(st, 50590.0, ORA + 60_000); self.assertEqual(len(k), n); self.assertEqual([ORA + 60_000, 50600.0] in st["infraday"]["pronti"], n == 1)

    def test_avvisa_solo_i_tocchi_forti(self):
        """29/12/2026, richiesta dell'utente: «togli le notifiche che non sono necessarie». I tocchi deboli e medi (in perdita nel passato) non mandano nulla, e nemmeno quelli di grado sconosciuto: «VAI» si dice solo se la regola è verificata."""
        def prova(x, c, no=False):
            k = []; v = V.Vivi(mock.Mock(side_effect=OSError), lambda t, **o: k.append((t, o)) or not no, log=lambda *_: None); v.acceso = True; v.L, v.t, v.prova, v.c = [x], ORA, ORA, c; st = {}
            for t in (60_000, 180_000, 240_000): v.passo(st, 50590.0, ORA + t)
            return k, st
        for x, c, g, n in ((liv(50600.0), candele(48000, 48000), "forte", 1), (liv(50600.0, giorno=False), candele(48000, 48000), "medio", 0), (liv(50600.0), candele(50400, 50400), "debole", 0)):
            with self.subTest(g):
                k, st = prova(x, c); self.assertEqual(len(k), n); self.assertFalse(st["dwell"]["50600.0"]["armato"])                       # visto comunque: non si rivaluta a ogni giro
                if n: self.assertIn("VAI SHORT", k[0][0]); self.assertEqual(k[0][1], {})
        k, _ = prova(liv(50600.0), None); self.assertEqual(k, [])      # senza candele il grado non si sa: nessun VAI
        self.assertEqual(len(prova(liv(50600.0), candele(48000, 48000), no=True)[0]), 2)                                                    # non confermato: una sola ripetizione
        self.assertEqual({g: S.DATI[g]["scala0"][2] > 60_000 for g in ("forte", "medio", "debole")}, {"forte": True, "medio": False, "debole": False})       # il motivo: solo i forti chiudono in utile

    def test_un_livello_debole_piu_vicino_non_nasconde_quello_forte(self):
        k = []; v = V.Vivi(mock.Mock(side_effect=OSError), lambda t, **o: k.append(t) or True, log=lambda *_: None); v.acceso = True
        v.L, v.t, v.prova, v.c = [liv(50600.0), liv(50930.0, giorno=False)], ORA, ORA, candele(48000, 48000); st = {}
        v.passo(st, 50400.0, ORA + 20_000); v.passo(st, 50900.0, ORA + 40_000)      # salita veloce: attraversa il forte e si ferma accanto al medio
        self.assertEqual(len(k), 1); self.assertIn("VAI SHORT a $50.549", k[0])


class Passati(unittest.TestCase):
    def test_ricostruzione(self):
        c = mercato(); P = S.passati(c); self.assertGreater(len(P), 5); self.assertEqual([p[0] for p in P], sorted((p[0] for p in P), reverse=True))
        for t, d, l, r, e, u, m in P:
            self.assertGreater(u, t); self.assertIn(m, (0, 1, 2, 4)); i = int(np.flatnonzero(c[:, 0] == t)[0]); self.assertGreater((c[i - 1, 3] / l - 1) * d, 0)      # long arrivando da sopra, short da sotto
            if m == 1: self.assertLess(e, -1.5)
            if m == 2: self.assertGreater(e, .7)
        k = c[c[:, 0] < P[len(P) // 2][0] + Q]; V2 = {tuple(p[:4]) for p in S.passati(k)}; self.assertLessEqual({tuple(p[:4]) for p in P if p[0] < k[-1, 0] and p[0] >= (k[-1, 0] // V.G - 28) * V.G}, V2)      # stessi ingressi senza sapere il dopo

    def test_arrivo(self):
        A = S.ARRIVO; [self.assertEqual((len(A[k]), A[k]), (len(A["x"]), sorted(A[k], reverse=True))) for k in ("su24", "giu24", "su72", "giu72")]; self.assertTrue(all(a < b for a, b in zip(A["su24"], A["su72"]))); self.assertIsNone(S.volatilita(candele(1, 2, 300))); self.assertTrue(.008 <= S.volatilita(mercato()) <= .15)


class Pagina(unittest.TestCase):
    def test_arrivo_in_pagina(self):
        if not shutil.which("node"): self.skipTest("node non installato")
        js = T[T.index("// <setupDw>"):T.index("// </setupDw>")]; o = json.loads(subprocess.run(["node", "-e", js + ";const C={vol:.03,arrivo:JSON.parse(process.argv[1])};console.log(JSON.stringify([.03,-.03,.0015,-.5,.0225].flatMap(d=>[SDW.arrivo(C,d,24),SDW.arrivo(C,d,72)]).concat(SDW.arrivo({},.1,24))))", json.dumps(S.ARRIVO)], capture_output=True, text=True, check=True).stdout)
        A = S.ARRIVO; g = lambda z, k: float(np.interp(z, [0, *A["x"]], [1, *A[k]])); [self.assertAlmostEqual(a, b, 6) for a, b in zip(o, [g(1, "su24"), g(1, "su72"), g(1, "giu24"), g(1, "giu72"), g(.05, "su24"), g(.05, "su72"), g(9, "giu24"), g(9, "giu72"), g(.75, "su24"), g(.75, "su72")])]; self.assertIsNone(o[-1])

    def test_stessi_conti_in_pagina(self):
        if not shutil.which("node"): self.skipTest("node non installato")
        c = candele(47000, 49500); b = S.build(c, L, ORA); js = T[T.index("// <setupDw>"):T.index("// </setupDw>")]
        o = subprocess.run(["node", "-e", js + ";const C=JSON.parse(process.argv[1]),O=+process.argv[2];console.log(JSON.stringify(C.livelli.flatMap(x=>[-1,1].flatMap(d=>[true,false].map(s=>{const r=SDW.corsa(C,x,d,O);return [r,SDW.grado(x,r,O),SDW.piano(x,d,C.livelli,s)]})))))", json.dumps(b), str(ORA)], capture_output=True, text=True, check=True).stdout; i = iter(json.loads(o))
        for x in L:
            for d in (-1, 1):
                for s in (True, False):
                    r, g, p = next(i); q, z = S.corsa24(c, x["prezzo"], d, ORA), S.piano(x, d, L, s); self.assertAlmostEqual(r, q, 4); self.assertEqual(g, S.grado(x, q, ORA)); self.assertEqual((p["livello"], p["dopo"]), (z["livello"], z["dopo"])); [self.assertAlmostEqual(p[k], z[k], 6) for k in ("medio", "sl", "tp", "perdita", "guadagno")]; np.testing.assert_allclose(p["ordini"], z["ordini"])

    def test_agganci(self):
        c = (ROOT / "radar" / "cli.py").read_text(encoding="utf-8"); self.assertIn('mod("setup_dwell").giro(now)', c); self.assertIn('"setup_dwell", "infraday"', c); i = T.index("function renderSetup"); self.assertLess(T.rindex("/*@parte:brevi*/", 0, i), i); self.assertGreater(T.index("/*@fine:brevi*/"), i); self.assertEqual(T.count('id="sdW"'), 1)

    def test_numeri_dello_studio(self):
        for g in ("forte", "medio", "debole"): self.assertEqual([S.DATI[g][k][2] > 60_000 for k in ("unico0", "unico1", "scala0", "scala1")], [g == "forte"] * 4); self.assertEqual([a > b for a, b in zip(S.DATI[g]["quote"], S.DATI["pari"])], [g == "forte"] * 4)

    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        stile = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", T, re.S)); aiuti = """window.$=id=>document.getElementById(id);const nfIT=(x,d=0)=>Math.abs(x).toFixed(d).replace(/^0?/,m=>m).replace('.',',').replace(/\\B(?=(\\d{3})+(?!\\d)(,|$))/g,'.').replace(/^/,x<0&&+x.toFixed(d)?'−':'');const usd=x=>(Math.round(x)<0?'−':'')+'$'+nfIT(Math.abs(Math.round(x)));const pct=(x,d=1)=>(x>0?'+':'')+nfIT(x,d)+'%';const escS=String;const kSide=(s,t)=>`<span class="k-side ${s}">${t||s}</span>`;const kStat=(l,v,d)=>`<div class="k-stat"><span class="l">${l}</span><b class="v">${v}</b><span class="d">${d||''}</span></div>`;const kRow=(i,t,s,r)=>`<div class="k-row"><div class="t"><b>${t}</b><small>${s||''}</small></div><div class="rv">${r}</div></div>`;const kNote=t=>`<p class="k-note">${t}</p>`;const kSec=(h,x)=>h+x;window.kSheet=(t,h)=>{window.F=h};const onRef=f=>{window.agg=f};const REF={live:false,px:0};"""
        c = candele(47500, 49500); js = T[T.index("// <setupDw>"):T.index("/*@fine:brevi*/")]
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            f = Path(d) / "p.html"; br = pw.chromium.launch()
            def apri(b, w=400, adesso=ORA):
                f.write_text(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><style>{stile}</style><body><div class=view id=v-palestra><div class=sdW id=sdW></div></div><script>Date.now=()=>{adesso};{aiuti};const R={{setup_dwell:{json.dumps(b)}}};{js}</script>", encoding="utf-8")
                p = br.new_page(viewport={"width": w, "height": 900}); p.er = []; p.on("pageerror", lambda x: p.er.append(str(x))); p.goto(f"file://{f}"); p.wait_for_selector(".sdSvg"); self.assertEqual(p.er, []); self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), w); return p
            b = S.build(c, L, ORA); vicino = {**b, "prezzo": 50200.0}      # 0,7% sotto l'ingresso short a 50.549, dopo una corsa di oltre il 3%
            for w in (320, 400, 1280):
                p = apri(vicino, w); t = p.inner_text("#sdTop"); self.assertIn("VAI SHORT a $50.549", t); self.assertIn("ordine limite", t); q = p.locator(".sdS"); self.assertEqual(q.count(), 2); t = q.nth(0).inner_text(); [self.assertIn(x, t) for x in ("SHORT", "VAI", "$50.549", "$51.359", "$48.849")]; t = q.nth(1).inner_text(); [self.assertIn(x, t) for x in ("LONG", "ASPETTA", "$48.849", "si salta")]
                self.assertNotRegex(p.inner_text("#sdW").lower(), r"forte|medio|debole|previsione"); r = p.evaluate("[...document.querySelectorAll('.sdS')].map(e=>{const r=e.getBoundingClientRect(),z=e.parentNode.getBoundingClientRect();return [r.left-z.left,z.right-r.right,r.width]})"); self.assertAlmostEqual(r[0][0], 0, 0); self.assertAlmostEqual(r[1][1], 0, 0); self.assertAlmostEqual(r[0][2], r[1][2], 0)      # schede allineate
                p.click("#sdQ summary"); t = p.inner_text("#sdPN"); [self.assertIn(x, t) for x in ("SHORT da $50.549", "BTC", "−$300")]; p.fill("#sdLeva", "80"); self.assertIn("liquidazione", p.inner_text("#sdPN")); p.fill("#sdLeva", "10"); q.nth(1).click(); self.assertIn("LONG da $48.849", p.inner_text("#sdPN")); self.assertIn("VAI SHORT", p.inner_text("#sdTop"))
                bi = p.evaluate("[...document.querySelectorAll('.tg rect')].map(e=>{const r=e.getBoundingClientRect();return [r.top,r.bottom]}).sort((a,b)=>a[0]-b[0])"); self.assertTrue(all(b_[0] >= a[1] - .6 for a, b_ in zip(bi, bi[1:])))      # etichette mai sovrapposte
                p.click("#sdM"); z = p.evaluate("F"); [self.assertIn(x, z) for x in ("Quando è VAI", "Quanto ha reso", "85.514", "25.203", "Prossimo sopra", "In 3 giorni", "$47.000")]; self.assertEqual(p.er, [])
            p = apri(b); t = p.inner_text("#sdTop"); self.assertIn("ASPETTA", t); self.assertNotIn("VAI", t)                       # 49.500: buono ma ancora lontano, si aspetta
            p = apri({**b, "prezzo": 50580.0}); self.assertIn("è già arrivato al prezzo", p.inner_text("#sdTop"))
            p = apri(vicino, adesso=ORA + 5 * H); t = p.inner_text("#sdTop"); self.assertIn("ASPETTA", t); self.assertIn("Livelli fermi", t); self.assertNotIn("VAI", t)      # dati vecchi: mai un VAI
            br.close()


if __name__ == "__main__": unittest.main()
