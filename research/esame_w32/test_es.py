"""Test di esame_w32 (unittest, solo dati sintetici tranne il conteggio delle fonti). Uso: python3 -I research/esame_w32/test_es.py"""
from __future__ import annotations

import math
import os
import subprocess
import sys
import tempfile
import unittest
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import es_conteggio as EC  # noqa: E402
import es_dati as ED  # noqa: E402
import es_motore as M  # noqa: E402
import es_run as R  # noqa: E402
import es_sintetico as SY  # noqa: E402
import es_stat as S  # noqa: E402

W = ED.W
warnings.filterwarnings("ignore")


def frame(seme=1, trend=1.0, info=0.5, k="BTC21"):
    return SY.universo(seme, 0, trend, info)[k]


class Motore(unittest.TestCase):
    def test_uguale_a_radar_weekly(self):
        for s in range(8):
            for k in ("BTC18", "BTC21", "ETH21"):
                f = frame(s, k=k)
                o = W.simulate(f, start=ED.START[k])
                r = M.w32(M.contesto(f, ED.START[k]))
                self.assertLess(np.abs(r["eq"] * 1e4 - o["equity"].to_numpy()).max(), 0.005)
                self.assertEqual([t["reason"] for t in r["trades"] if t["reason"] != "aperta"], [t["reason"] for t in o["trades"]])

    def test_uguale_con_domeniche_mancanti(self):
        f = frame(3)
        f = f.drop(f.index[[900, 1300, 1301, 1700]])
        for a in range(20, 60):                                # toglie anche una domenica
            if f.index[a * 30].dayofweek == 6:
                f = f.drop(f.index[a * 30])
                break
        o = W.simulate(f, start="2021-01-01")
        self.assertLess(np.abs(M.w32(M.contesto(f, "2021-01-01"))["eq"] * 1e4 - o["equity"].to_numpy()).max(), 0.005)

    def test_griglia_contiene_w32(self):
        cx = M.contesto(frame(2), "2021-01-01")
        X, K, iw = M.pannello(cx)
        r = M.w32(cx, stato=True)
        np.testing.assert_allclose(X[iw], M.esposizione(cx, r))
        self.assertEqual(len(X), len(M.griglia_w()) + len(M.griglia_semplici()))
        c = cx["Cn"][cx["t0"]:] / cx["Cn"][cx["t0"] - 1:-1] - 1
        ap = np.cumprod(1 + X[iw] * c - np.minimum(X[iw], 0) * cx["FUn"][cx["t0"]:] - K[iw])
        self.assertGreater(np.corrcoef(S.rend(ap), S.rend(r["eq"]))[0, 1], 0.97)      # formula approssimata ≈ motore


class SenzaFuturo(unittest.TestCase):
    def test_sette_giorni(self):
        """Cambiare TUTTI i dati dal giorno T in poi non cambia nulla prima di T, per ogni giorno di decisione."""
        f = frame(4)
        T = pd.Timestamp("2023-06-14")
        g = f.copy()
        m = g.index >= T
        rng = np.random.default_rng(0)
        g.loc[m, ["open", "high", "low", "close"]] *= rng.uniform(0.5, 2.0)
        g.loc[m, "pf14z"] = rng.normal(0, 2, m.sum())
        g.loc[m, "funding"] = rng.normal(0, 0.002, m.sum())
        for d in range(7):
            a, b = (M.corsa_giorno(x, "2021-01-01", d) for x in (f, g))
            k = a["equity"].index < T
            np.testing.assert_allclose(a["equity"].to_numpy()[k], b["equity"].to_numpy()[k])
            self.assertEqual([t["entry"] for t in a["trades"] if t["entry"] <= "2023-06-14"], [t["entry"] for t in b["trades"] if t["entry"] <= "2023-06-14"])

    def test_giorno_di_decisione(self):
        """L'ingresso cade il giorno dopo quello di decisione e usa il flusso fino al giorno PRIMA della decisione."""
        f = frame(5)
        for d in range(7):
            r = M.corsa_giorno(f, "2021-01-01", d)
            self.assertTrue(r["trades"])
            for t in r["trades"]:
                self.assertEqual(pd.Timestamp(t["signal"]).dayofweek, d)
                self.assertEqual((pd.Timestamp(t["entry"]) - pd.Timestamp(t["signal"])).days, 1)
            t = pd.Timestamp(r["trades"][0]["signal"])
            g = f.copy()
            g.loc[g.index >= t, "pf14z"] *= -50                # il flusso del giorno di decisione non è noto: non deve contare
            self.assertEqual(M.corsa_giorno(g, "2021-01-01", d)["trades"][0]["entry"], r["trades"][0]["entry"])
            g = f.copy()
            g.loc[(g.index >= t - pd.Timedelta(days=3)) & (g.index < t), "pf14z"] *= -50   # quello dei 3 giorni prima sì
            x = M.corsa_giorno(g, "2021-01-01", d)["trades"]
            self.assertTrue(not x or x[0]["entry"] != r["trades"][0]["entry"])

    def test_domenica_uguale(self):
        f = frame(6)
        np.testing.assert_allclose(M.corsa_giorno(f, "2021-01-01", 6)["equity"].to_numpy(), W.simulate(f)["equity"].to_numpy())

    def test_fasce_note_alla_data(self):
        cal = pd.date_range("2021-01-01", "2022-12-31")
        rng = np.random.default_rng(1)
        v = pd.DataFrame(np.exp(rng.normal(0, 1, (len(cal), 9)).cumsum(axis=0) * 0.1), index=cal, columns=list("abcdefghi"))
        at = pd.DataFrame(True, index=cal, columns=v.columns)
        a = ED.fasce(v, at)
        w = v.copy()
        w.loc["2022-03-01":] = rng.random((len(w.loc["2022-03-01":]), 9)) * 1e6
        b = ED.fasce(w, at)
        self.assertTrue((a.loc[:"2022-03-31"] == b.loc[:"2022-03-31"]).all().all())     # marzo si decide coi dati fino al 28/02
        self.assertFalse((a.loc["2022-04-01":] == b.loc["2022-04-01":]).all().all())


class Rimescolamento(unittest.TestCase):
    def setUp(self):
        self.ctx = R.sintetici(11, 6, 1.0, 0.5)

    def test_stessa_distribuzione_e_blocchi(self):
        c = self.ctx["cx"]["BTC21"]
        rng = np.random.default_rng(3)
        x = M.rimescola(c["flow"], c["sett"], c["vivi"], 8, *M.ordine_blocchi(700, 8, rng))
        v = c["vivi"]
        np.testing.assert_allclose(np.sort(x[v]), np.sort(c["flow"][v]))
        np.testing.assert_array_equal(x[~v], c["flow"][~v])                             # fuori dal periodo di prova nulla cambia
        self.assertGreater(np.mean(x[v] != c["flow"][v]), 0.7)
        pos = {a: i for i, a in enumerate(c["flow"][v])}
        salti = np.diff([pos[a] for a in x[v]]) != 1
        self.assertLessEqual(salti.sum(), v.sum() // 8 + 2)                             # dentro i blocchi l'ordine resta

    def test_tocca_solo_il_flusso(self):
        """Il rimescolamento non cambia prezzi, medie, ATR, funding né date; con flusso vero ridà W3.2."""
        c = self.ctx["cx"]["ETH21"]
        cd = M.condizioni(c)
        for k in cd:
            np.testing.assert_array_equal(cd[k], c["cd"][k])
        for m in R.MODI:
            a, b = R._flussi_modo(c["flow"], c["flow"], m)
            np.testing.assert_allclose(M.corsa(c, cd, M.segnali(cd, a, b))["eq"], c["base"]["eq"])
        fin = np.full_like(c["flow"], 7.0)
        a, b = R._flussi_modo(c["flow"], fin, "ingresso")
        self.assertTrue(a is fin and b is c["flow"])
        a, b = R._flussi_modo(c["flow"], fin, "uscita")
        self.assertTrue(b is fin and a is c["flow"])

    def test_chiavi_comuni_fra_monete(self):
        """Due monete con lo stesso flusso e lo stesso calendario ricevono lo stesso rimescolamento (la correlazione resta)."""
        c = self.ctx["cx"]["BTC21"]
        sc, ch = M.ordine_blocchi(700, 8, np.random.default_rng(5))
        a = M.rimescola(c["flow"], c["sett"], c["vivi"], 8, sc, ch)
        b = M.rimescola(2 * c["flow"], c["sett"], c["vivi"], 8, sc, ch)
        np.testing.assert_allclose(b, 2 * a)

    def test_riproducibile(self):
        a = R.estrazioni(self.ctx, 6, 8, proc=1)
        b = R.estrazioni(self.ctx, 6, 8, proc=2)
        for m in R.MODI:
            for k in a[m]:
                np.testing.assert_allclose(a[m][k], b[m][k])


class Statistica(unittest.TestCase):
    def test_massimo_atteso(self):
        rng = np.random.default_rng(0)
        for N in (10, 150, 1000):
            self.assertAlmostEqual(S.max_atteso(N, 1.0), rng.normal(size=(3000, N)).max(axis=1).mean(), delta=0.06)
        self.assertEqual(S.max_atteso(1, 1.0), 0.0)

    def test_psr(self):
        rng = np.random.default_rng(1)
        r = rng.normal(0, 1, (4000, 300)) * 0.05
        p = np.array([S.psr(x, 0.0, 52.18) for x in r])
        self.assertAlmostEqual((p > 0.95).mean(), 0.05, delta=0.012)

    def test_spostamento_diretto(self):
        """La versione via FFT coincide con il calcolo diretto."""
        rng = np.random.default_rng(2)
        T = 1400
        X, K = rng.normal(0, 0.5, (5, T)), rng.random((5, T)) * 1e-3
        r, fu = rng.normal(0.001, 0.03, T), rng.normal(0, 0.001, T)
        z = S.max_spostamento(X, K, r, fu, 2)
        mx = []
        for s in range(420, T - 419, 7):
            P, C = np.roll(X, s, axis=1), np.roll(K, s, axis=1)
            q = P * r - np.minimum(P, 0) * fu - C
            mx.append((q.mean(axis=1) / q.std(axis=1, ddof=1)).max() * math.sqrt(365))
        self.assertAlmostEqual(z["max_med"], float(np.median(mx)), places=9)
        q = X * r - np.minimum(X, 0) * fu - K
        np.testing.assert_allclose(z["sr_conf"], q.mean(axis=1) / q.std(axis=1, ddof=1) * math.sqrt(365))

    def test_holm(self):
        h = S.holm({"a": 0.004, "b": 0.02, "c": 0.5}, 7)
        self.assertAlmostEqual(h["a"]["p_holm"], 0.028)
        self.assertAlmostEqual(h["b"]["p_holm"], 0.12)
        self.assertTrue(h["a"]["passa"] and not h["b"]["passa"])
        self.assertEqual(R.M_TEST, 5)

    def test_episodi_e_taglio(self):
        c = R.sintetici(12, 0, 1.0, 0.5)["cx"]["BTC21"]
        r = S.rend(c["base"]["eq"])
        ep = S.episodi(r, c["base"]["trades"], c["t0"])
        np.testing.assert_allclose(np.concatenate(ep), r)
        i = int(np.argmax([t["pnl"] for t in c["base"]["trades"]]))
        e1 = np.prod(1 + np.concatenate(S.episodi(r, c["base"]["trades"], c["t0"], 1)))
        self.assertAlmostEqual(e1 * (1 + c["base"]["trades"][i]["pnl"]), c["base"]["eq"][-1], delta=0.01 * c["base"]["eq"][-1])
        a = c["base"]["Q"][c["t0"]:] != 0
        self.assertAlmostEqual(S.sharpe(S.taglia_sharpe(r, a, 0.3)), S.sharpe(r) - 0.3, delta=0.02)
        self.assertTrue((S.taglia_sharpe(r, a, 0.3)[~a] == r[~a]).all())

    def test_pari_calo(self):
        rng = np.random.default_rng(4)
        a, b = rng.normal(0.001, 0.02, (2, 1500))
        z = S.confronto_pari_dd(a, b, 50, 91.0, rng)
        self.assertAlmostEqual(S.dd(np.cumprod(1 + z["w"] * b)), S.dd(np.cumprod(1 + a)), delta=0.002)
        z = S.confronto_pari_dd(a, a, 50, 91.0, rng)
        self.assertAlmostEqual(z["delta"], 0.0, delta=0.002)

    def test_bootstrap(self):
        """Media e varianza del log-capitale ricampionato coerenti con la serie."""
        rng = np.random.default_rng(5)
        r = rng.normal(0.0008, 0.02, 2000)
        z = S.boot_blocchi([r], 365, 4000, 91.0, rng)
        self.assertAlmostEqual(math.log(z["cap_p50"] / 1e4), np.log1p(r).mean() * 365, delta=0.05)
        self.assertTrue(z["cap_p5"] < z["cap_p50"] < z["cap_p95"] and z["p_dd50"] <= z["p_dd40"] <= z["p_dd25"])


class DentroLaGiornata(unittest.TestCase):
    def test_calo_minuti(self):
        """Il calo dentro la giornata non è mai migliore di quello sulle chiusure; candele orarie coerenti = estremi giornalieri
        a parità di ordine; nel giorno dello stop l'equity non scende sotto quella realizzata."""
        for s in range(4):
            c = R.sintetici(20 + s, 0, 1.0, 0.5)
            cx = c["cx"]["BTC21"]
            r = cx["base"]
            m = c["minuti"]("BTC", "spot")
            z = R.calo_dentro(cx, r, m["g"], m["o"], m["h"], m["l"], m["c"])
            self.assertLessEqual(z["dd_su_chiusure"], S.dd(r["eq"]) + 1e-9)
            self.assertLessEqual(z["dd_assoluto"], z["dd_su_chiusure"] + 1e-9)
            for t in r["trades"]:
                if t["reason"] in ("stop", "trail"):
                    k = z["i"] == t["i1"]
                    self.assertGreaterEqual(z["lo"][k].min(), min(r["eq"][t["i1"] - cx["t0"]], z["lo"][k][0]) - 1e-9)
                    self.assertAlmostEqual(z["fi"][k][-1], r["eq"][t["i1"] - cx["t0"]])
            fine = np.r_[z["i"][1:] != z["i"][:-1], True]                                   # a fine giornata = equity del motore (prima del funding)
            e = r["eq"][z["i"][fine] - cx["t0"]]
            pieni = np.bincount(z["i"])[z["i"][fine]] == 24                                 # solo i giorni senza buchi
            self.assertGreater(pieni.mean(), 0.98)
            self.assertLess(np.abs(z["fi"][fine] / e - 1)[pieni].max(), 0.004)

    def test_scarto_dello_stop(self):
        n = 200
        t = np.arange(n) * 60000
        c = np.full(n, 100.0)
        c[50:] = 90.0
        c[100:] = 80.0
        m = dict(t=t, c=c, l=c - 1, h=c + 1)
        z = R._slitta(m, 50, 95.0, 1)
        self.assertAlmostEqual(z["chiusura_1m"], (95 - 90) / 95 * 100)
        self.assertAlmostEqual(z["peggiore_5m"], (95 - 89) / 95 * 100)
        self.assertAlmostEqual(z["60m"], (95 - 80) / 95 * 100)
        self.assertAlmostEqual(z["avviso_orario"], (95 - 90) / 95 * 100)                  # giro delle 60 + 10 minuti = minuto 70
        self.assertAlmostEqual(R._slitta(m, 50, 85.0, -1)["chiusura_1m"], (90 - 85) / 85 * 100)


class Semplici(unittest.TestCase):
    def test_regole_semplici(self):
        f = frame(7)
        cx = M.contesto(f, "2021-01-01")
        z = R.rend_semplici(cx)
        cst = W.FEE_SPOT + W.SLIP
        c = cx["Cn"]
        self.assertAlmostEqual(np.prod(1 + z["compra e tieni"]), c[-1] / cx["O"][cx["t0"]] * (1 - cst), places=9)
        g = f.copy()                                                                      # nessuno sguardo al futuro
        T = pd.Timestamp("2023-05-10")
        g.loc[g.index >= T, ["open", "high", "low", "close"]] *= 3
        k = cx["idx"][cx["t0"]:] < T
        np.testing.assert_allclose(z["tendenza SMA40"][k], R.rend_semplici(M.contesto(g, "2021-01-01"))["tendenza SMA40"][k])


class Regole(unittest.TestCase):
    def test_fonti_del_conteggio(self):
        rows = EC.leggi()
        self.assertEqual([r["id"] for r in rows if not r["trovato"]], [])
        t = EC.totali(rows)
        self.assertTrue(t["basso"] < t["centrale"] < t["alto"])
        self.assertTrue(all(r["n_min"] <= r["n_max"] for r in rows))

    def test_rifiuto_fase2(self):
        with tempfile.TemporaryDirectory() as d:
            g = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.name=x", "-c", "user.email=x@x", "-c", "commit.gpgsign=false", *a], capture_output=True, check=True)  # noqa: E731
            g("init", "-q")
            p = os.path.join(d, "PREREG.md")
            open(p, "w").write("a")
            self.assertIn("non è committato", R.controlla([p], d))
            g("add", "PREREG.md"); g("commit", "-qm", "x")
            self.assertIsNone(R.controlla([p], d))
            open(p, "a").write("b")
            self.assertIn("modifiche", R.controlla([p], d))
            g("commit", "-qam", "y")
            open(os.path.join(d, "decisioni.csv"), "w").write("x")
            self.assertIn("esiste già", R.controlla([p], d))

    def test_pipeline_rapida(self):
        with tempfile.TemporaryDirectory() as d:
            par = dict(B_flusso=20, blocchi=(8,), B_flusso_sens=5, B_boot=200, B_ep=50, B_pari=40, L=91.0)
            r = R.studio(R.sintetici(31, 7, 1.0, 0.7), d, par, log=lambda s: None)
            self.assertEqual(len(r["dec"]), R.M_TEST)
            self.assertEqual({x["campione"] for x in r["att"]}, {"BTC21", "ETH21", "BTC+ETH"})
            self.assertTrue(os.path.exists(os.path.join(d, "risultati.txt")))
            for x in r["att"]:
                self.assertLessEqual(x["cagr_atteso"], x["cagr_7quote"])


if __name__ == "__main__":
    unittest.main(verbosity=1, warnings="ignore")
