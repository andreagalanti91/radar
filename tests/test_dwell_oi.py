"""Registro silenzioso dell'open interest ai tocchi forti (radar/dwell_oi.py, 27/12/2026). Tutto senza rete."""
import json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from radar import dwell_oi as D, infraday as I
from test_infraday import LV, candele
ROOT = Path(__file__).resolve().parents[1]; M, G = D.M, D.G; T0 = int(datetime(2026, 12, 28, tzinfo=timezone.utc).timestamp() * 1000); P5 = 5 * M


def salita(poi=(), da=48300.0): return candele([da] * 1441 + list(np.linspace(da, 49930, 180)) + [49960.0] + list(poi), T0 - 1441 * M)
def oi(prima=100.0, dopo=90.0): return {t: (prima if t < T0 - 12 * 3_600_000 else dopo) for t in range(T0 - 2 * G, T0 + G, P5)}
def corri(K, o=None, lv=LV, avvio="2026-12-27"): s = D.vuoto(avvio); D.giornata(s, K, lv, o or oi()); return s


class Regola(unittest.TestCase):
    def test_caso_con_piano_della_pagina(self):
        c = corri(salita())["casi"][0]; self.assertEqual((c["d"], c["livello"], c["t"]), (-1, 50000.0, T0 + 180 * M)); self.assertAlmostEqual(c["px"], 49950); self.assertAlmostEqual(c["sl"], 50750); self.assertAlmostEqual(c["tp"], 48048); self.assertAlmostEqual(c["oi24"], -.1); self.assertIsNone(c["r"])

    def test_senza_corsa_nessun_caso(self): s = corri(salita(da=49000.0)); self.assertEqual((len(s["casi"]), len(s["tocchi"])), (0, 1))

    def test_esiti(self):
        c = corri(salita(list(np.linspace(49900, 48000, 60))))["casi"][0]; self.assertEqual(c["perche"], "obiettivo"); self.assertAlmostEqual(c["r"], 1 - 48048 / 49950 - .0004)
        c = corri(salita([50300, 50800]))["casi"][0]; self.assertEqual(c["perche"], "stop"); self.assertAlmostEqual(c["r"], -(50750 / 49950 - 1) - .0009)
        k = salita([50300, 51500]); k[-1, 1] = 51400; self.assertAlmostEqual(corri(k)["casi"][0]["r"], -(51400 / 49950 - 1) - .0009)
        k = salita([49900]); k[-1, 2:4] = 51000, 47000; self.assertEqual(corri(k)["casi"][0]["perche"], "stop")

    def test_stessi_tocchi_di_infraday(self):
        """Il primo tocco è lo stesso, allo stesso minuto e prezzo, della prova su carta."""
        K = salita([49900]); s = I.vuoto(); s["visto"] = T0 - M; e = I.avanza(s, K, lambda g: LV)[0]; c = corri(K)["casi"][0]; self.assertEqual((e["entrata"], e["px"], e["d"]), (c["t"], c["px"], c["d"]))

    def test_ogni_tocco_e_un_caso(self):
        """Un secondo tocco conta anche con il primo ancora aperto."""
        s = corri(salita([49960.0] * 100 + [50300.0, 50480.0]), lv=[48000.0, 50000.0, 50500.0]); self.assertEqual([c["livello"] for c in s["casi"]], [50000.0, 50500.0]); self.assertEqual([c["r"] for c in s["casi"]], [None, None])

    def test_prima_dell_avvio_non_conta(self): s = corri(salita(), avvio="2026-12-29"); self.assertEqual((s["casi"], len(s["tocchi"])), ([], 1))


class OpenInterest(unittest.TestCase):
    def test_dieci_minuti_prima_e_niente_futuro(self):
        t = T0 + 183 * M; o = oi(); i = T0 + 170 * M; self.assertAlmostEqual(D.variazione(o, t), -.1); self.assertAlmostEqual(D.variazione({**o, i: 80.0}, t), -.2)
        self.assertAlmostEqual(D.variazione({k: (v if k <= i else 1e9) for k, v in o.items()}, t), -.1)

    def test_buchi(self):
        t = T0 + 183 * M; i = T0 + 170 * M; o = oi(); f = lambda ore: {k: v for k, v in o.items() if not i - ore * 3_600_000 < k <= i}; self.assertAlmostEqual(D.variazione(f(3), t), -.1); self.assertIsNone(D.variazione(f(3.2), t)); self.assertIsNone(D.variazione({}, t))

    def test_riepilogo(self):
        s = corri(salita([50300, 50800])); self.assertEqual(D.riepilogo(s)["in_calo"], {"n": 1, "R": -1.0}); s = corri(salita([50300, 50800]), oi(90, 100)); r = D.riepilogo(s); self.assertEqual((r["altri"]["n"], r["in_calo"]["n"]), (1, 0))
        s["casi"][0]["oi24"] = None; r = D.riepilogo(s); self.assertEqual((r["altri"]["n"], r["senza_dato"]), (0, 1))


class Rete:
    """Binance finto: prezzo a dente di sega fra 47.000 e 50.000 $, candele a 1 e 15 minuti coerenti."""
    def __init__(s): s.n = 0
    def px(s, t): x = (t // M % 4000) / 4000; return 47000 + 3000 * (2 * x if x < .5 else 2 - 2 * x)
    def __call__(s, url, params, timeout):
        s.n += 1; q = M if params["interval"] == "1m" else 15 * M; t = -(-params["startTime"] // q) * q; fine = params.get("endTime", t + 1000 * q); r = []
        while t <= fine and len(r) < 1000: v = [s.px(t + j * M) for j in range(q // M + 1)]; r.append([t, v[0], max(v), min(v), v[-1], 1, t + q - 1, 1000.0]); t += q
        class R:
            raise_for_status = staticmethod(lambda: None); json = staticmethod(lambda: r)
        return R


class Giro(unittest.TestCase):
    def test_un_giorno_per_volta_e_solo_dati_pubblicati(self):
        with tempfile.TemporaryDirectory() as d:
            m = lambda g: {t: 100.0 - (t - T0) / G for t in range(g * G, (g + 1) * G, P5)} if g * G < T0 else None; ora = datetime(2026, 12, 29, 9, tzinfo=timezone.utc)
            s = D.giro(d, ora, Rete(), m); self.assertEqual(s["giorno"], T0 // G); z = json.loads((Path(d) / D.FILE).read_text()); self.assertEqual(z, s); self.assertEqual(sorted(z["riepilogo"]), ["altri", "aperti", "giudizio_a", "in_calo", "senza_dato"])
            r = Rete(); self.assertEqual(D.giro(d, ora, r, m), s); self.assertEqual(r.n, 0)                      # niente di nuovo: nessuna richiesta di candele

    def test_fonte_ferma_non_tocca_il_registro(self):
        with tempfile.TemporaryDirectory() as d:
            def giu(*a, **k): raise OSError("rete")
            m = lambda g: {t: 100.0 for t in range(g * G, (g + 1) * G, P5)}
            with self.assertRaises(OSError): D.giro(d, datetime(2026, 12, 28, 9, tzinfo=timezone.utc), giu, m)
            self.assertFalse((Path(d) / D.FILE).exists())

    def test_silenzioso(self):
        """Nessun messaggio, niente nella pagina, un errore non ferma il giro."""
        x = (ROOT / "radar/dwell_oi.py").read_text(encoding="utf-8"); self.assertNotIn("telegram", x.lower()); self.assertNotIn("dwell_oi", (ROOT / "radar/dashboard_template.html").read_text(encoding="utf-8"))
        c = (ROOT / "radar/cli.py").read_text(encoding="utf-8"); self.assertIn('    _soft("registro open interest dei tocchi Dwell", lambda: mod("dwell_oi").giro(DATA_DIR, now))', c); self.assertNotIn('report["dwell_oi"]', c)


if __name__ == "__main__": unittest.main()
