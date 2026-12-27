"""Predittore dei setup Dwell (radar/predittore.py): tocchi ed esiti come gli altri motori, niente futuro, giro quotidiano intero o niente, previsione dal vivo."""
import gzip, json, re, shutil, subprocess, tempfile, unittest
from pathlib import Path
from unittest import mock
import numpy as np
from radar import dwell_oi as OI, predittore as P, setup_dwell as S, voto_dwell as W
ROOT = Path(__file__).resolve().parents[1]; G, M, GG = P.G, P.M, 20_810


def prezzo(m, k=0): m = np.asarray(m, float); return (100 + 40 * k) * np.exp(.012 * np.sin(m / 170 + k) + .045 * np.sin(m / 800 + 2 * k) + .02 * np.sin(m / 5300) + .002 * np.sin(m * 1.7) + .0015 * np.sin(m * .37 + k))
class Rete:
    """Candele finte, sempre le stesse per ogni istante. rotta: simbolo che non risponde."""
    def __init__(s, rotta=None): s.rotta, s.n = rotta, 0
    def __call__(s, url, params, timeout):
        s.n += 1; sy = params["symbol"][:-4]
        if sy == s.rotta: raise OSError
        n = {"1m": 1, "15m": 15, "1d": 1440}[params["interval"]]; k = P.MONETE.index(sy); a = -(-params["startTime"] // (n * M)) * n; t = np.arange(a, params["endTime"] // M + 1, n)[:params["limit"]]; passo = np.linspace(0, n, 2 if n == 1 else 16); x = prezzo(t[:, None] + passo[None, :], k); r = mock.Mock(); r.raise_for_status = lambda: None
        r.json = lambda: [[int(q) * M, f"{y[0]:.8f}", f"{y.max():.8f}", f"{y.min():.8f}", f"{y[-1]:.8f}", "1", 0, f"{1e5 * n * (1 + .5 * np.sin(q / 300)):.3f}", 1, "1", f"{5e4 * n:.3f}", "0"] for q, y in zip(t, x)]; return r


def alberi(v=.1): return [dict(d=[2], s=[0.], a=[-1], b=[-2], v=[-v, v])]
def cartella(d, g=GG, V=None):
    c = Path(d) / P.DIR; c.mkdir(); st = {"giorno": g, "tocchi": 0, "monete": {a: {"g": [], "m": [], "aperti": []} for a in P.MONETE}}; (c / "stato.json").write_text(json.dumps(st)); [(c / f"modello-{P._giorno(h)}.json.gz").write_bytes(gzip.compress(json.dumps({"alberi": alberi()}).encode())) for h in range(g - 7, g + 1)]; return c


class Tocchi(unittest.TestCase):
    def test_stesso_motore_del_registro(self):
        """Tocchi forti, piano ed esito identici a radar/dwell_oi.py, scritto a parte e già confrontato con lo studio."""
        n = 0
        for a in ("BTC", "SOL", "LTC"):
            st, oi = {"g": [], "m": [], "aperti": []}, OI.vuoto("2020-01-01"); oi["tocchi"] = []; F = []
            for g in range(GG, GG + 14):
                R = Rete(); da, al = g * G - 1441 * M, (g + 1) * G; K = P.continui(P.scarica(R, a, "1m", da, al), da, al); c = P.scarica(R, a, "15m", (g - 71) * G, al)[:, [0, 2, 3, 4, 5, 6]]; gg = P.scarica(R, a, "1d", (g - 260) * G, g * G)[:, 4]; F += P.giornata(st, K, c, gg, g); OI.giornata(oi, K, P.livelli(c, g)[0], {})
            f = [x for x in F if x["grado"] == 2]; self.assertEqual([(x["t"], x["d"], x["l"], x["px"], x["sl"], x["tp"], x["r"], x.get("uscita")) for x in f], [(x["t"], x["d"], x["livello"], x["px"], x["sl"], x["tp"], x["r"], x["uscita"]) for x in oi["casi"]]); n += len(f)
        self.assertGreater(n, 10)

    def test_niente_futuro(self):
        g = GG + 3; R = Rete(); da, al = g * G - 1441 * M, (g + 1) * G; K = P.continui(P.scarica(R, "BTC", "1m", da, al), da, al); c = P.scarica(R, "BTC", "15m", (g - 71) * G, al)[:, [0, 2, 3, 4, 5, 6]]; gg = P.scarica(R, "BTC", "1d", (g - 260) * G, g * G)[:, 4]; nuovo = lambda K, c: P.giornata({"g": [], "m": [], "aperti": []}, K, c, gg, g); A = nuovo(K, c); self.assertGreater(len(A), 1); t = A[0]["t"]
        K2, c2 = K.copy(), c.copy(); K2[K2[:, 0] > t, 1:] *= 1.05; c2[c2[:, 0] >= t // W.Q * W.Q, 1:] *= 1.3; B = nuovo(K2, c2)[0]; self.assertEqual([A[0][k] for k in ("t", "d", "l", "px", "sl", "tp", "grado", "x")], [B[k] for k in ("t", "d", "l", "px", "sl", "tp", "grado", "x")]); self.assertEqual(len(B["x"]), 69)

    def test_memoria_di_60_giorni(self):
        c = P.scarica(Rete(), "ETH", "15m", (GG - 71) * G, GG * G)[:, [0, 2, 3, 4, 5, 6]]; o, m = P.livelli(c, GG); self.assertTrue(set(o) <= set(m)); self.assertEqual(m, sorted(m)); self.assertTrue(all(b / a - 1 >= .0059 for a, b in zip(m, m[1:])))

    def test_buchi(self):
        K = P.scarica(Rete(), "BTC", "1m", GG * G, GG * G + 100 * M); q = P.continui(np.delete(K, [40, 41], 0), GG * G, GG * G + 100 * M); self.assertEqual(len(q), 100); self.assertTrue((q[40:42, 1:] == K[39, 4]).all())
        with self.assertRaises(ValueError): P.continui(K[:60], GG * G, GG * G + 100 * M)


class Modello(unittest.TestCase):
    def test_previsione_degli_alberi(self):
        a = [dict(d=[0, 1], s=[.5, 2.], a=[-1, -2], b=[1, -3], v=[1., 10., 100.]), dict(d=[], s=[], a=[], b=[], v=[.5])]; self.assertEqual(P.prevedi(a, [[.5, 9], [.6, 2], [.6, 2.1]]).tolist(), [1.5, 10.5, 100.5])

    def test_memoria_degli_errori(self):
        """Solo esiti chiusi prima della mezzanotte."""
        n = 30; A = np.arange(n) * 100 + 1440 * 10; p = {"A": A, "fine": A + 50, "R": np.arange(n, dtype=float), "grado": np.zeros(n, int), "l": np.full(n, 100.)}; o = P.memorie(p, (p["fine"], p["R"]), [1440 * 11 + 700], [0], [100.2])[0]; k = p["fine"] < 1440 * 11; self.assertEqual(o.tolist(), [p["R"][k][-5:].mean(), 0, 0, p["R"][k][-1]])
        o = P.memorie(p, (p["fine"], p["R"]), [1440 * 13] * 2, [0, 1], [100.2, 101.])[:]; self.assertEqual(o.tolist(), [[27., 19.5, 19.5, 29.], [0, 0, 19.5, 0]])

    def test_correzione(self):
        g = np.random.default_rng(0); n = 3000; V = g.normal(0, .1, n); mon = np.arange(n) % 6; R = .1 + .5 * V + (mon == 0) * .2 + g.normal(0, .01, n); fine = np.arange(n); a, b, s = P.correzione(V, R, fine, mon, 0, 2400); self.assertAlmostEqual(b, .5, 1); q = 400; self.assertAlmostEqual(a + s, .1 + .2 / 6 + (.2 * 5 / 6) * q / (q + 200), 1)
        R2 = np.where(fine >= 2400, 9., R); self.assertEqual(P.correzione(V, R2, fine, mon, 0, 2400), (a, b, s)); self.assertIsNone(P.correzione(V, R, fine, mon, 0, 400)); self.assertEqual(P.correzione(V, -R, fine, mon, 0, 2400)[1], 0)      # previsione al contrario: peso zero


class Giro(unittest.TestCase):
    def test_un_giorno_alla_volta(self):
        with tempfile.TemporaryDirectory() as d:
            c = cartella(d); visti = []; imp = lambda X, R, s: visti.append((X.shape, len(R), s)) or alberi(.2); self.assertTrue(P.serve(c, (GG + 2) * G + 5)); st = P.giro(d, (GG + 2) * G + 3_600_000, Rete(), imp, log=lambda *_: None); self.assertEqual(st["giorno"], GG + 2); self.assertFalse(P.serve(c, (GG + 2) * G + 5)); self.assertEqual(st, json.loads((c / "stato.json").read_text()))
            r = [json.loads(x) for x in (c / "tocchi.jsonl").read_text().splitlines()]; self.assertGreater(len(r), 5); self.assertTrue(all(len(x["X"]) == 73 and GG * 1440 <= x["A"] <= x["fine"] < (GG + 2) * 1440 and x["V"] is not None and x["C"] is not None for x in r)); n0 = int((np.load(P.BASE)["fine"] < GG * 1440).sum())
            self.assertEqual([v[0][1] for v in visti], [73, 73]); self.assertEqual(visti[1][1], st["tocchi"]); self.assertEqual(st["tocchi"], int((P.archivio(c)["fine"] < (GG + 2) * 1440).sum())); self.assertGreaterEqual(st["tocchi"], n0 + len(r)); self.assertEqual(sorted(P.modelli(c, GG + 2)), list(range(GG - 5, GG + 3))); self.assertEqual(len(list(c.glob("modello-*"))), 9)
            prima = {f.name: f.read_bytes() for f in c.iterdir()}; q = Rete(); P.giro(d, (GG + 2) * G + 7_200_000, q, imp, log=lambda *_: None); self.assertEqual(q.n, 0); self.assertEqual(prima, {f.name: f.read_bytes() for f in c.iterdir()})      # stesso giorno: niente da fare
            with self.assertRaises(OSError): P.giro(d, (GG + 3) * G + 5, Rete("LTC"), imp)
            self.assertEqual(prima, {f.name: f.read_bytes() for f in c.iterdir()})                                                                                                                  # fonte ferma sull'ultima moneta: tutto come prima

    def test_previsione_dal_vivo(self):
        with tempfile.TemporaryDirectory() as d:
            c = cartella(d); P.giro(d, (GG + 1) * G + 5, Rete(), lambda *_: alberi(.3), log=lambda *_: None); st = json.loads((c / "stato.json").read_text()); ora = (GG + 1) * G + 9 * 900_000; k = P.scarica(Rete(), "BTC", "15m", ora - 33 * G, ora)[:, [0, 2, 3, 4, 5, 6]]; gg = P.scarica(Rete(), "BTC", "1d", ora - 260 * G, (GG + 1) * G)[:, 4]; px = k[-1, 3]
            L = [{"prezzo": px * 1.04, "giorno": True, "lato": "sotto"}, {"prezzo": px * .97, "giorno": False, "lato": "sopra"}, {"prezzo": px * 1.5, "giorno": True, "lato": "sotto"}]; o = P.voti(L, k, gg, px, ora, d); self.assertEqual((o["giorno"], o["tocchi"]), (GG + 1, st["tocchi"])); self.assertEqual(["voto" in x for x in L], [True, True, False])
            a, b, s = st["corr"]; x = W.dati(k, gg, px * 1.04, -1, True, 0, 0); self.assertGreater(x[2], .0); D = P.archivio(c); p, tu = P.divisi(D, 0); q = 0 if x[2] < .03 else 2; me = P.memorie(p, tu, [ora // M], [q], [px * 1.04])[0]; m = (7 * .1 + .3) / 8; self.assertAlmostEqual(L[0]["voto"], a + b * m + s, 3); np.testing.assert_allclose([*st["gradi"][q], st["tutte"]], me[:3], atol=2e-5)
            self.assertIsNone(P.carica(d, (GG + 5) * G)); self.assertIsNotNone(P.carica(d, (GG + 4) * G)); (c / f"modello-{P._giorno(GG)}.json.gz").unlink(); self.assertIsNone(P.voti(L, k, gg, px, ora, d)); self.assertIsNone(P.carica(Path(d) / "vuota", ora))

    def test_stesso_livello(self):
        x = np.zeros(69); x[2] = .05; st = {"livelli": [[100., -1.], [100.2, 2.], [105., 9.]], "gradi": [[0, 0]] * 3, "tutte": 0., "corr": [0., 1., 0.]}; t = [dict(d=[72], s=[1.9], a=[-1], b=[-2], v=[0., 7.])]; self.assertEqual([P.previsione((st, [t]), x, l, True) for l in (100.1, 99.8, 103.)], [7., 0., 0.])      # conta l'ultimo tocco entro lo 0,3%

    def test_dal_vivo(self):      # contano solo i tocchi forti di BTC nati dopo la pubblicazione, non i giorni rigiocati
        k = P.DAL * 1440; o = lambda m=0, g=2, C=.1, R=1., A=k: dict(mon=m, grado=g, C=C, R=R, A=A); self.assertEqual(P.dal_vivo([o(), o(R=-1.), o(C=-.1, R=-1.), o(m=1), o(g=1), o(C=None), o(A=k - 1)]), {"si": [2, 1, 0.], "no": [1, 0, -1.]})


class Pubblicato(unittest.TestCase):
    def test_archivio_e_modelli(self):
        z = np.load(P.BASE); n = len(z["R"]); self.assertGreater(n, 54_000); self.assertEqual(z["X"].shape, (n, 73)); self.assertTrue(np.isfinite(z["X"]).all() and (z["fine"] >= z["A"]).all()); self.assertEqual(set(z["mon"].tolist()), set(range(6))); c = ROOT / "data" / P.DIR; st = json.loads((c / "stato.json").read_text()); self.assertEqual(len(P.modelli(c, st["giorno"])), 8); self.assertEqual(set(st["monete"]), set(P.MONETE)); self.assertLess(P.BASE.stat().st_size, 12e6)

    def test_passo_del_giro(self):
        s = (ROOT / ".github/workflows/daily.yml").read_text(encoding="utf-8"); i = s.index("- name: Predittore dei setup Dwell"); p = s[i:s.index("- name:", i + 10)]; [self.assertIn(x, p) for x in ("continue-on-error: true", "python -m radar.predittore serve", "pip install -q lightgbm==", "steps.gate.outputs.skip != 'true'")]; self.assertNotIn("TELEGRAM", p); self.assertLess(s.index("run: python -m radar.cli daily"), i); self.assertLess(i, s.index("name: Salva cache dati e stato")); self.assertNotIn("lightgbm", (ROOT / "requirements.txt").read_text())

    def test_primo_livello_in_pagina(self):
        L = [{"prezzo": p} for p in (52000., 50100., 50000., 47000.)]; f = S.primo(L, 50050.); self.assertEqual((f["su"], f["giu"]), (52000., 47000.)); self.assertAlmostEqual(f["p"], (1 - 47000 / 50050) / (52000 / 50050 - 47000 / 50050)); self.assertIsNone(S.primo(L, 53000.))
        if not shutil.which("node"): self.skipTest("node non installato")
        T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8"); js = T[T.index("// <setupDw>"):T.index("// </setupDw>")]; o = json.loads(subprocess.run(["node", "-e", js + ";const L=JSON.parse(process.argv[1]);console.log(JSON.stringify([SDW.primo(L,50050),SDW.primo(L,53000)]))", json.dumps(L)], capture_output=True, text=True, check=True).stdout); self.assertAlmostEqual(o[0]["p"], f["p"], 12); self.assertIsNone(o[1])


if __name__ == "__main__": unittest.main()
