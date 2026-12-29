"""Prossimi tocchi Dwell (radar/arrivo_dwell.py): stessi dati dello studio, niente futuro, giro quotidiano, stessa lettura nella pagina, nessuna rete vera."""
import gzip, json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import numpy as np
from radar import arrivo_dwell as A, predittore as P, setup_dwell as S
from radar.infraday import G, M
ROOT = Path(__file__).resolve().parents[1]; T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8")


def prezzi(n, seme=0, vol=.0006): r = np.random.default_rng(seme); C = 50_000 * np.exp(np.cumsum(r.normal(0, vol, n))); O = np.r_[C[0], C[:-1]]; return C, np.maximum(O, C) * 1.0002, np.minimum(O, C) * .9998
FOGLIA = [{"d": [0], "s": [.02], "a": [-1], "b": [-2], "v": [1., -1.]}]      # vicino: probabile; lontano: no


class Dati(unittest.TestCase):
    def test_niente_futuro(self):
        C, H, L = prezzi(12 * 1440); e = 8 * 1440 + 60; lv = C[e - 1] * np.array([.8, .97, .99, .999, 1.01, 1.02, 1.03, 1.04, 1.2]); a = A.dati(C, H, L, e, .03, lv, [False] * 9, e); C2, H2, L2 = C.copy(), H.copy(), L.copy()
        for v in (C2, H2, L2): v[e:] *= 1.3
        self.assertEqual(a, A.dati(C2, H2, L2, e, .03, lv, [False] * 9, e)); self.assertEqual(a[1], [(4, 1), (5, 1), (6, 1), (2, -1), (1, -1)])      # tre per lato, dal più vicino, fra 0,3 e 12%
        x = a[0][0]; self.assertEqual(len(x), 21); self.assertAlmostEqual(x[0], .01); self.assertAlmostEqual(x[1], .01 / .03); self.assertAlmostEqual(x[17], .01)      # distanza, distanza in volatilità, primo livello dal lato opposto

    def test_giorno_della_settimana(self): self.assertEqual(A.dati(*prezzi(9 * 1440), 8 * 1440, .03, [51_000., 49_000.], [0, 0], 20_816 * 1440)[0][0][20], 1)      # 29/12/2026 = martedì

    def test_esito(self):
        n = 9 * 1440 + A.F72; C = np.full(n, 100.); C[8 * 1440 + 2000:] = 104.; H, L = C + .01, C - .01; e = 8 * 1440; og = {e + h * 1440: [103.] for h in range(4)}
        self.assertEqual(A.esito(C, H, L, e, 103., 1, og), [0, 1, 0]); self.assertEqual(A.esito(C, H, L, e, 97., -1, og), [0, 0, 0])      # il salto arriva in un minuto: la corsa prima del tocco non c'è ancora
        C[e + 1000:e + 2000] = 103.4 - .5; H, L = C + .01, C - .01; C[e + 999] = 100.; self.assertEqual(A.esito(C, H, L, e, 103.2, 1, {k: [103.2] for k in og}), [0, 1, 0]); self.assertEqual(A.esito(C, H, L, e, 102.95, 1, {k: [102.95] for k in og}), [1, 1, 0])
        C = np.full(n, 100.); C[e + 500:] = 103.1; H, L = C + .01, C - .01; H[e + 600:] = 103.6; self.assertEqual(A.esito(C, H, L, e, 103.5, 1, {k: [103.5] for k in og}), [1, 1, 1]); self.assertEqual(A.esito(C, H, L, e, 103.5, 1, {k: [110.] for k in og}), [1, 1, 0])      # forte solo con un livello del giorno


class Rete:
    """Binance finta: candele coerenti da un'unica serie al minuto."""
    def __init__(s, da, giorni): s.da = da; s.C, s.H, s.L = prezzi(giorni * 1440, 3)
    def __call__(s, url, params, timeout):
        p = {"1m": 1, "15m": 15, "1d": 1440}[params["interval"]] * M; t = -(-params["startTime"] // p) * p; out = []
        while t <= params["endTime"] and len(out) < params["limit"]:
            i, j = (t - s.da) // M, (t + p - s.da) // M
            if i >= 0 and j <= len(s.C): out.append([t, s.C[max(i - 1, 0)], s.H[i:j].max(), s.L[i:j].min(), s.C[j - 1], 0, 0, 1e6 * p / M, 0, 0, 5e5 * p / M])
            t += p
        return mock.Mock(json=lambda: out, raise_for_status=lambda: None)


class Giro(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.g = A.primo_giorno(); cls.rete = Rete((cls.g - 80) * G, 90)

    def test_un_giorno_e_riprova(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(P, "MONETE", ("BTC", "ETH")):
            ora = (self.g + 4) * G + 5 * M; c = Path(d) / P.DIR; visto = []; impara = lambda X, Y: visto.append(X.shape) or [FOGLIA] * 3; self.assertTrue(A.serve(c, ora)); self.assertFalse(A.serve(c, ora - G))      # si aspetta l'esito a 72 ore
            st = A.giro(d, ora, self.rete, impara, lambda *_: 0); self.assertEqual(st["giorno"], self.g); R = [json.loads(r) for r in (c / "arrivo.jsonl").read_text().splitlines()]; self.assertTrue(R); self.assertEqual({r[1] for r in R}, {0, 1}); self.assertEqual(len({r[0] for r in R if r[1] == 0}), 6); self.assertEqual({r[0] // 1440 for r in R}, {self.g})
            self.assertFalse(A.serve(c, ora)); self.assertIsNone(A.giro(d, ora, self.rete, impara)); (c / "arrivo.json.gz").unlink(); A.giro(d, ora, self.rete, impara, lambda *_: 0); self.assertEqual(len((c / "arrivo.jsonl").read_text().splitlines()), len(R)); self.assertEqual(visto[0], visto[1])      # interrotto a metà: niente doppioni

    def test_rete_ferma(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError): A.giro(d, (self.g + 4) * G, mock.Mock(side_effect=OSError))
            self.assertFalse((Path(d) / P.DIR).exists())

    def test_previsioni(self):
        ora = (self.g + 5) * G + 7 * M; px = self.rete.C[(ora - self.rete.da) // M - 1]; L = [{"prezzo": px * k, "giorno": True} for k in (1.03, 1.01, .99, .96)]
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(A.previsioni(L, ora, self.rete, d)); c = Path(d) / P.DIR; c.mkdir(); salva = lambda g: (c / "arrivo.json.gz").write_bytes(gzip.compress(json.dumps({"giorno": g, "righe": 9, "alberi": [FOGLIA] * 3}).encode())); salva(self.g); t = A.previsioni(L, ora, self.rete, d)
            self.assertAlmostEqual(t["prezzo"], px); self.assertEqual(set(t["righe"][10]), {"0", "1", "2", "3"}); self.assertGreater(t["righe"][10]["1"][0], .7); self.assertLess(t["righe"][10]["0"][0], .3); [self.assertTrue(a <= b and f <= b) for r in t["righe"] for a, b, f in r.values()]
            salva(self.g - 40); self.assertIsNone(A.previsioni(L, ora, self.rete, d))


class Pubblicato(unittest.TestCase):
    def test_archivio_e_modello(self):
        z = np.load(A.BASE); self.assertGreater(len(z["X"]), 300_000); self.assertEqual(z["X"].shape[1], 21); self.assertTrue((z["Y"][:, 0] <= z["Y"][:, 1]).all() and (z["Y"][:, 2] <= z["Y"][:, 1]).all()); st = A._stato(ROOT / "data" / P.DIR); self.assertEqual([len(a) for a in st["alberi"]], [100] * 3); p = A.probabilita(st["alberi"], z["X"][-3000:]); self.assertTrue(((p > 0) & (p < 1)).all())
        y = z["Y"][-3000:]; self.assertLess(abs(p[:, 0].mean() - y[:, 0].mean()), .08); self.assertGreater(np.corrcoef(p[:, 0], y[:, 0])[0, 1], .4)

    def test_passo_del_giro(self):
        y = (ROOT / ".github" / "workflows" / "daily.yml").read_text(encoding="utf-8"); [self.assertIn(x, y) for x in ("python -m radar.arrivo_dwell serve", "python -m radar.geopolitica serve", "xlrd==2.0.1")]; self.assertLess(y.index("radar.arrivo_dwell serve"), y.index("name: Salva cache dati e stato"))

    def test_pagina_senza_modello(self):      # rete o modello mancanti: il pannello resta, con la tabella di prima
        c = np.c_[np.arange(300) * S.Q, np.full(300, 101.), np.full(300, 99.), np.full(300, 100.), np.ones(300)]
        with mock.patch("radar.dwell_vivi.candele", return_value=c), mock.patch("radar.dwell_vivi.calcola", return_value=[{"prezzo": 101., "giorno": True, "tipo": "nuovo", "lato": "sotto", "tocco": None}]), mock.patch.object(S, "passati", return_value=[]), mock.patch("builtins.print"): b = S.giro("2026-12-29", mock.Mock(side_effect=OSError))
        self.assertIsNone(b["tocchi"]); self.assertEqual(len(b["livelli"]), 1)

    def test_lettura_in_pagina(self):
        if not shutil.which("node"): self.skipTest("node non installato")
        js = T[T.index("// <setupDw>"):T.index("// </setupDw>")]; C = {"livelli": [{"prezzo": 101.0}, {"prezzo": 90.0}], "tocchi": {"prezzo": 100.0, "griglia": [0, .005, .01, .015], "righe": [{"0": [.4, .6, 0]}, {"0": [.8, .8, .2]}, {}, {"0": [.1, .2, .3]}]}}
        o = json.loads(subprocess.run(["node", "-e", js + ";const C=JSON.parse(process.argv[1]);console.log(JSON.stringify([100,100.25,100.9,101.4,107].map(p=>SDW.previsto(C,0,p)).concat([SDW.previsto(C,1,100),SDW.previsto({livelli:C.livelli},0,100)])))", json.dumps(C)], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(o[0], [.4, .6, 0]); [self.assertAlmostEqual(a, b) for a, b in zip(o[1], (.6, .7, .1))]; self.assertEqual(o[2], [.8, .8, .2]); self.assertEqual(o[3], [.1, .2, .3]); self.assertEqual(o[4:], [None] * 3)      # mai un valore dell'altro lato del livello


if __name__ == "__main__": unittest.main()
