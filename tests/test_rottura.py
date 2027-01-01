"""Rottura dei livelli Dwell, in prova (radar/rottura.py, 01/01/2027). Tutto senza rete; il confronto con le 259 operazioni dello studio sta in research/dwell_2026/parita_online.py (ramo di ricerca)."""
import json, re, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
import numpy as np
from radar import infraday as I, rottura as R, sentinella as S
ROOT = Path(__file__).resolve().parents[1]; T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8"); M, G = I.M, I.G
T0 = int(datetime(2027, 1, 2, tzinfo=timezone.utc).timestamp() * 1000); LV = [47000.0, 48000.0, 50000.0, 52000.0]; TANTI, POCHI = (lambda t: (200.0, 100.0)), (lambda t: (90.0, 100.0))


def candele(c, t0=T0 - 2000 * M):
    c = np.array(c, float); o = np.r_[c[0], c[:-1]]; return np.c_[t0 + np.arange(len(c)) * M, o, np.maximum(o, c), np.minimum(o, c), c]


def tocco(poi=(), da=48900.0):
    """Fermo, 180 minuti di salita (+2,1%) fino a toccare 50.000 al minuto 180 del giorno, poi `poi`."""
    return candele([da] * 2000 + list(np.linspace(da, 49930, 180)) + [49960.0] + list(poi))


def stato(): s = R.vuoto(); s["visto"] = T0 - M; s["avvio"] = T0; return s


SU = [50200.0] * 58 + [50300.0] * 2      # un'ora dopo il tocco il prezzo è lo 0,6% oltre il livello


class Regola(unittest.TestCase):
    def test_segue_la_rottura_con_tanti_scambi(self):
        s = stato(); k = tocco(SU + [50300.0]); ev = R.avanza(s, k, lambda g: LV, TANTI); o = s["aperta"]; self.assertEqual([e["tipo"] for e in ev], ["ingresso"])
        self.assertEqual((o["d"], o["entrata"], o["px"], o["livello"], o["scambi"]), (1, T0 + 240 * M, 50300.0, 50000.0, 2.0)); self.assertAlmostEqual(o["ob"], 52000 / 50300 - 1 - .001); self.assertAlmostEqual(o["quota"], .005 / .0264); self.assertEqual(s["attesa"], [])

    def test_pochi_scambi_una_sola_occasione(self):
        s = stato(); self.assertEqual(R.avanza(s, tocco(SU + [50300.0] * 120), lambda g: LV, POCHI), []); self.assertIsNone(s["aperta"]); self.assertEqual(s["attesa"], [])

    def test_senza_corsa_o_fuori_fascia(self):
        s = stato(); R.avanza(s, tocco(SU + [50300.0], da=49300.0), lambda g: LV, TANTI); self.assertEqual((s["attesa"], s["aperta"]), ([], None))
        for p in (50100.0, 50900.0):      # 0,2% e 1,8% oltre: si aspetta l'ora dopo, fino a 12 ore
            s = stato(); R.avanza(s, tocco([p] * 200), lambda g: LV, TANTI); self.assertIsNone(s["aperta"]); self.assertEqual(len(s["attesa"]), 1)
            s = stato(); R.avanza(s, tocco([p] * 725), lambda g: LV, TANTI); self.assertEqual((s["attesa"], s["aperta"]), ([], None))

    def test_stop_obiettivo_e_conto(self):
        s = stato(); e = R.avanza(s, tocco(SU + list(np.linspace(50300, 49000, 60))), lambda g: LV, TANTI)[-1]; self.assertEqual(e["perche"], "stop"); self.assertAlmostEqual(e["r"], -.025 - .0014, 4); self.assertAlmostEqual(s["conto"], 60000 * .995, delta=1)
        s = stato(); e = R.avanza(s, tocco(SU + list(np.linspace(50300, 52050, 60))), lambda g: LV, TANTI)[-1]; self.assertEqual(e["perche"], "obiettivo"); self.assertAlmostEqual(e["r"], 52000 / 50300 - 1 - .001 - .0009, 4); self.assertAlmostEqual(s["conto"], 60000 * (1 + .005 / .0264 * e["r"]))

    def test_obiettivo(self):
        self.assertAlmostEqual(R.obiettivo(48000, -1, 49700), 1 - 48000 / 49700 - .001); self.assertEqual((R.obiettivo(0, 1, 50300), R.obiettivo(50500, 1, 50300), R.obiettivo(54000, 1, 50300)), (.02, .02, .02))

    def test_a_pezzi_come_intero(self):
        k = tocco(SU + list(np.linspace(50300, 49000, 90)) + [49000.0] * 300); a = stato(); R.avanza(a, k, lambda g: LV, TANTI); b = stato()
        for n in range(2050, len(k) + 1, 47): R.avanza(b, k[:n], lambda g: LV, TANTI); b = json.loads(json.dumps(b))
        R.avanza(b, k, lambda g: LV, TANTI); self.assertEqual(json.loads(json.dumps(a)), b); self.assertEqual(len(a["chiuse"]), 1)

    def test_infraday_non_cambia(self):      # lo stesso tocco: Infraday vuole il 3% di corsa e mette short, qui basta il 2%
        s = I.vuoto(); s["visto"] = T0 - M; s["avvio"] = T0; self.assertEqual(I.avanza(s, tocco(SU), lambda g: LV), []); self.assertNotIn("attesa", s); self.assertEqual((I.STOP, I.CORSA), (.015, .03))


class Finta:
    """Binance finta: candele al minuto e da 15 minuti costruite dallo stesso prezzo."""
    def __init__(self, k, cade=False): self.k, self.cade, self.n = k, cade, 0
    def __call__(self, url, params=None, timeout=None):
        if self.cade: raise OSError("rete giù")
        self.n += 1; a, lim, p = params["startTime"], params.get("limit", 1000), self.k; q = p[(p[:, 0] >= a) & (p[:, 0] <= params.get("endTime", 9e15))][:lim]
        class X:
            raise_for_status = staticmethod(lambda: None); json = staticmethod(lambda: [[int(r[0]), *map(str, r[1:5]), "1", 0, str(200 if r[0] >= T0 else 100), 1, "1", "1"] for r in q])
        return X()


class Giro(unittest.TestCase):
    def prova(self, d, k, ora, cade=False):
        s = json.loads((d / R.FILE).read_text()) if (d / R.FILE).exists() else stato(); s["livelli"] = {str(T0 // G + i): LV for i in (-1, 0, 1)}; (d / R.FILE).write_text(json.dumps(s)); return R.giro(d, datetime.fromtimestamp(ora / 1000, timezone.utc), Finta(k, cade))

    def test_giro_attesa_apertura_e_rete_ferma(self):
        k = tocco(SU + [50300.0] * 30); k = np.vstack([candele([48900.0] * 9000, T0 - 11000 * M), k])
        with tempfile.TemporaryDirectory() as t:
            d = Path(t); b = self.prova(d, k, T0 + 200 * M); self.assertIsNone(b["aperta"]); a = b["attesa"][0]; self.assertEqual((a["d"], a["prossima"]), (1, T0 + 240 * M)); self.assertAlmostEqual(a["da"], 50150.0)
            b = self.prova(d, k, T0 + 250 * M); self.assertEqual((b["aperta"]["d"], b["aperta"]["px"], b["aperta"]["scambi"], b["attesa"]), (1, 50300.0, 2.0, [])); self.assertAlmostEqual(b["aperta"]["sl"], 50300 * .975)
            prima = (d / R.FILE).read_text(); b = self.prova(d, k, T0 + 260 * M, cade=True); self.assertTrue(b["ritardo"]); self.assertEqual(json.loads((d / R.FILE).read_text()), json.loads(prima)); self.assertEqual(b["aperta"]["d"], 1)

    def test_scambi_incompleti(self):
        with self.assertRaises(ValueError): R.scambi(T0, Finta(candele([1.0] * 100, T0 - 100 * M)))

    def test_agganci(self):
        c = (ROOT / "radar/cli.py").read_text(encoding="utf-8"); self.assertIn('mod("rottura").giro(DATA_DIR, now)', c); self.assertIn('"infraday", "rottura"', c); self.assertIn("RADAR_ROTTURA_AVVISI: ${{ vars.RADAR_ROTTURA_AVVISI || '1' }}", (ROOT / ".github/workflows/liqsnap.yml").read_text(encoding="utf-8"))
        i = T.index("function renderRottura"); self.assertLess(T.index("function renderSetup"), i); self.assertGreater(T.index("/*@fine:brevi*/"), i); self.assertEqual((R.RIF["insieme"][2], R.RIF["sola26"]), (101925, [23, 61, 60267, 2.5]))


class Avviso(unittest.TestCase):
    """01/01/2027, «Avvisami su Telegram»: un solo messaggio per operazione, all'entrata, dalla sentinella."""
    K = np.vstack([candele([48900.0] * 9000, T0 - 11000 * M), tocco(SU + [50300.0] * 20 + list(np.linspace(50300, 49000, 60)) + [49000.0] * 60)]); ENTRA = T0 + 240 * M

    def vivo(self, ok=True, dati=None, k=None):
        m = []; s = stato(); s["livelli"] = {str(T0 // G + i): LV for i in (-1, 0, 1)}; rete = Finta(self.K if k is None else k); a = R.Avvisi(lambda u, **q: rete(u, **q), lambda t: m.append(t) or (ok.pop(0) if isinstance(ok, list) else ok), dati, log=lambda *_: None)
        return a, {"rottura": {"s": s, "fatta": 0, "prove": 0}}, m, rete

    def gira(self, a, st, rete, da, al, passo=20_000):
        for t in range(da, al, passo): rete.k = self.K[self.K[:, 0] <= t]; a.passo(st, t); st = json.loads(json.dumps(st))
        return st

    def test_un_messaggio_per_operazione_e_stesso_conto_della_pagina(self):
        a, st, m, rete = self.vivo(); st = self.gira(a, st, rete, T0 + M, self.ENTRA + M); self.assertEqual(m, [])
        st = self.gira(a, st, rete, self.ENTRA + M, self.ENTRA + 2 * M); self.assertEqual(len(m), 1)                                    # entro un minuto dalla chiusura della candela d'ingresso
        st = self.gira(a, st, rete, self.ENTRA + 2 * M, self.ENTRA + 120 * M); self.assertEqual(len(m), 1); x = m[0]; self.assertEqual(x.split("\n")[0], "🟢 <b>BTC · VAI LONG adesso · Rottura, in prova</b>")
        for y in ("$49.042", "$51.950", "$50.000", "2,0 volte", "05:30", "$60.267", "decidi tu"): self.assertIn(y, x)
        with tempfile.TemporaryDirectory() as d:
            s = stato(); s["livelli"] = {str(T0 // G + i): LV for i in (-1, 0, 1)}; (Path(d) / R.FILE).write_text(json.dumps(s)); b = R.giro(d, datetime.fromtimestamp((self.ENTRA + 119 * M) / 1000, timezone.utc), Finta(self.K)); z = json.loads((Path(d) / R.FILE).read_text()); z.pop("px")
        self.assertEqual(b["n"], 1); self.assertEqual(z["chiuse"], st["rottura"]["s"]["chiuse"]); self.assertEqual(z["conto"], st["rottura"]["s"]["conto"])

    def test_entrata_durante_il_riavvio(self):      # la sentinella era ferma e lo stato del giro orario contiene già l'operazione: l'avviso parte lo stesso, una volta
        for dopo, quanti in ((10, 1), (29, 1), (45, 0)):
            with tempfile.TemporaryDirectory() as d:
                self.K = type(self).K if dopo < 45 else np.vstack([candele([48900.0] * 9000, T0 - 11000 * M), tocco(SU + [50300.0] * 90)])
                s = stato(); s["livelli"] = {str(T0 // G + i): LV for i in (-1, 0, 1)}; (Path(d) / R.FILE).write_text(json.dumps(s)); R.giro(d, datetime.fromtimestamp((self.ENTRA + 3 * M) / 1000, timezone.utc), Finta(self.K)); self.assertIsNotNone(json.loads((Path(d) / R.FILE).read_text())["aperta"])
                a, st, m, rete = self.vivo(dati=d); st = {}; st = self.gira(a, st, rete, self.ENTRA + dopo * M, self.ENTRA + (dopo + 3) * M); self.assertEqual(len(m), quanti, dopo); self.assertIsNotNone(st["rottura"]["s"]["aperta"])
                if quanti: self.assertIn(f"Il segnale è di {dopo} minuti fa, da $50.300", m[0])

    def test_invio_non_riuscito_una_ripetizione(self):
        for ok, n in (([False, True], 2), ([False, False], 2), ([True], 1)): a, st, m, rete = self.vivo(ok); self.gira(a, st, rete, T0 + 230 * M, self.ENTRA + 20 * M); self.assertEqual(len(m), n)

    def test_rete_ferma_spento_e_prima_della_partenza(self):
        a, st, m, rete = self.vivo(); prima = json.dumps(st); rete.cade = True; self.assertFalse(a.passo(st, self.ENTRA + 2 * M)); self.assertEqual(json.dumps(st), prima)
        rete.cade = False; st = self.gira(a, st, rete, self.ENTRA + 4 * M, self.ENTRA + 6 * M); self.assertEqual(len(m), 1)                # torna la rete: l'avviso non si perde
        with mock.patch.dict("os.environ", RADAR_ROTTURA_AVVISI="0"): a, st, m, rete = self.vivo(); self.gira(a, st, rete, T0 + 230 * M, self.ENTRA + 5 * M); self.assertEqual((m, rete.n), ([], 0))
        a, _, m, rete = self.vivo(); a.passo({}, R.vuoto()["avvio"] - M); self.assertEqual((m, rete.n), ([], 0))

    def test_testo(self):
        o = {"d": -1, "entrata": self.ENTRA, "px": 49700.0, "livello": 50000.0, "ob": .0332, "scambi": 1.83}; x = R.avviso(o, 49650.0, self.ENTRA + M, {"d": 1, "px": 50050.0}); self.assertIn("🔴 <b>BTC · VAI SHORT", x); self.assertIn("Infraday è ancora LONG da $50.050", x); self.assertNotIn("minuti fa", x)
        self.assertNotIn("Infraday è ancora", R.avviso(o, 49650.0, self.ENTRA + M, {"d": -1, "px": 50050.0})); self.assertIsNone(R.avviso(o, 51000.0, self.ENTRA + M)); self.assertIsNone(R.avviso(o, 48000.0, self.ENTRA + M))      # già oltre stop o obiettivo: niente avviso

    def test_sentinella_la_chiama(self):
        f = mock.Mock(); ore = iter(range(0, 10_000, 20))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(S, "Sentinella") as X, mock.patch("builtins.print"):
            x = X.return_value; x.k, x.eventi, x.err, x.sg = {}, [], {}, {"monete": []}; x.esiti.return_value = []; x._prova.side_effect = lambda n, g, *a: f.chiamata(n)
            self.assertEqual(S.ciclo(2, Path(d), rete=mock.Mock(), dorme=lambda *_: None, adesso=lambda: next(ore), rottura=f), 0)
        self.assertIn(mock.call("Rottura"), f.chiamata.mock_calls)


class Pagina(unittest.TestCase):
    def test_nel_browser(self):
        try: from playwright.sync_api import sync_playwright
        except ImportError: self.skipTest("playwright non installato")
        t = (ROOT / "tests/test_setup_dwell.py").read_text(encoding="utf-8"); i = t.index('aiuti = """') + 11; aiuti = t[i:t.index('"""', i)].replace("\\\\", "\\"); stile = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", T, re.S)); js = T[T.index("(function renderRottura"):T.index("/*@fine:brevi*/")]
        s = stato(); R.avanza(s, tocco(SU[:30]), lambda g: LV, TANTI); att = R.build(s, 50200.0, s["visto"]); s = stato(); R.avanza(s, tocco(SU + [50300.0]), lambda g: LV, TANTI); ap = R.build(s, 50400.0, s["visto"]); s = stato(); R.avanza(s, tocco(SU + list(np.linspace(50300, 49000, 60))), lambda g: LV, TANTI); ch = R.build(s, 49000.0, s["visto"])
        casi = {"attesa": (att, ["ASPETTA", "Diventa LONG", "$50.150", "$50.750"]), "aperta": (ap, ["LONG da $50.300", "$49.043", "$51.950", "guadagna"]), "chiusa": (ch, ["ASPETTA", "Nessun livello sta cedendo", "0 in utile su 1"]), "ferma": ({**ap, "ritardo": True}, ["ASPETTA", "non sono aggiornati"])}
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            f = Path(d) / "p.html"; br = pw.chromium.launch()
            for n, (b, attesi) in casi.items():
                for w in (320, 400, 1280):
                    f.write_text(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><style>{stile}</style><body><div class=view id=v-palestra><div class=sdW id=sdW></div></div><script>Date.now=()=>{b['aggiornato'] + 9e5};{aiuti};const R={{rottura:{json.dumps(b)}}};{js}</script>", encoding="utf-8")
                    p = br.new_page(viewport={"width": w, "height": 900}); er = []; p.on("pageerror", lambda x: er.append(str(x))); p.goto(f"file://{f}"); x = p.inner_text("#roCard"); self.assertEqual(er, []); [self.assertIn(a, x, n) for a in attesi + ["In prova", "$60.267", "Telegram"]]; self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), w)
                    if n == "ferma": self.assertNotIn("LONG da", x)
                    p.click("#roM"); z = p.evaluate("F"); [self.assertIn(a, z) for a in ("101.925", "85.532", "60.254", "5 volte su 24")]; p.close()
            br.close()


if __name__ == "__main__": unittest.main()
