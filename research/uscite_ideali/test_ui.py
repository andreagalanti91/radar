"""Test di uscite_ideali (unittest: python3 -I research/uscite_ideali/test_ui.py). Solo dati sintetici (ui_sintetico) o costruiti
a mano: nessun dato reale, nessun rendimento reale. Il confronto con i motori precedenti (research/uscite/regole.py e
research/tp_capitolazione/tp_cap_engine.py) usa gli stessi mercati sintetici."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_engine as E  # noqa: E402
import ui_run as RUN  # noqa: E402
import ui_sintetico as SY  # noqa: E402
import ui_stat as S  # noqa: E402
import ui_varianti as V  # noqa: E402

W = E.W
SEMI = (3, 11, 29)


def ctx_sint(seme: int, effetto: bool = False, start: str = "2018-01-01"):
    f, dv = SY.mercato(seme, effetto=effetto)
    return E.contesto(f, start, None, f"S{seme}", dvol=dv), f, dv


DEGENERI = [E.Regola(tp=((9.0, 0.5),)), E.Regola(tp_r=((999.0, 0.5),)), E.Regola(scal=(9.0, 0.1, 0.1)),
            E.Regola(tetto=(((9.0, 0.5),), 1.0)), E.Regola(tetto_s=(9.0, 0.5)), E.Regola(cal=(9.0, 30, 0.5)),
            E.Regola(tempo=(13, 9.0, 0.5)), E.Regola(ecc=("LS", 99.0, 99.0, 0.5)), E.Regola(veloce=("ema", 10, 9.0, 1.0), rientro="C"),
            E.Regola(veloce=("macd", (12, 26, 9), 9.0, 1.0), rientro="C"), E.Regola(trail2=(9.0, 1.5, "w", 1.0)),
            E.Regola(trail2=(9.0, 3.0, "d", 1.0)), E.Regola(sar=(9.0, 0.2, 1.5)), E.Regola(volx=(9.0, 2.0, 90, 1.5)),
            E.Regola(opz=(9.0, 30, ("otm", 0.1))), E.Regola(dati=("FUND", 9.0, 0.5, (("q", 0.9),))),
            E.Regola(dati=("FLOW", 9.0, 0.5, (("n", 14),))), E.Regola(sl=0.999), E.Regola(rientro="N")]


class TestMotoreW32(unittest.TestCase):
    def test_vuoto_uguale_a_radar_weekly(self):
        for s in SEMI:
            cx, f, _ = ctx_sint(s)
            ref = W.simulate(f, start="2018-01-01")
            mio = E.simula(cx)
            self.assertEqual(float((ref["equity"] - mio["equity"]).abs().max()), 0.0)
            self.assertEqual(len(ref["trades"]) + bool(ref["open"]), len(E.tutte(mio)))
            self.assertGreater(len(ref["trades"]), 5)

    def test_regole_degeneri_non_cambiano_nulla(self):
        for s in SEMI[:2]:
            cx, f, _ = ctx_sint(s)
            base = E.simula(cx)["equity"]
            fin = E.finestre(E.simula(cx))
            for r in DEGENERI:
                e = E.simula(cx, r, finestre=fin)["equity"]
                self.assertLess(float((base - e).abs().max()), 1e-9, r)

    def test_r_rischio_ripristinato(self):
        cx, _, _ = ctx_sint(3)
        E.simula(cx, r_rischio=0.10)
        self.assertEqual((W.R_LONG, W.R_SHORT), (0.25, 0.25))


class TestMotoriPrecedenti(unittest.TestCase):
    """Stesse definizioni dei motori già usati (research/uscite, research/tp_capitolazione) sugli stessi mercati sintetici."""

    @staticmethod
    def cx_regole(cx):
        return dict(idx=cx["idx"], O=cx["O"], H=cx["H"], Lo=cx["Lo"], C=cx["C"], FU=cx["FU"], t0=cx["t0"], asset="SINT", lungo=False,
                    dom={d: cx["w"].loc[d] for d in cx["w"].index})

    def test_regole_simula(self):
        import regole as R
        for s in SEMI:
            cx, _, _ = ctx_sint(s)
            rc = self.cx_regole(cx)
            coppie = [(R.F1("G1", sl=None), E.Regola(tp=((0.10, 1 / 3), (0.20, 1 / 3)))),
                      (R.F1("G2"), E.Regola(sl=0.20, tp=((0.10, 0.25), (0.15, 0.25), (0.20, 0.25), (0.30, 0.25)))),
                      (R.F2(0.30, 0.10, sl=None), E.Regola(scal=(0.30, 0.10, 0.10))),
                      (R.F2(0.20, 0.15), E.Regola(sl=0.20, scal=(0.20, 0.15, 0.10))),
                      (R.F3(0.50, 0.5), V.PRIMARIE["A07"]["regola"]),
                      (R.F3(0.33, 1.0), E.Regola(sl=0.20, tetto=(((0.15, 0.67),), 1.0))),
                      (R.F0(), E.Regola(sl=0.20))]
            for rr, mine in coppie:
                x = R.simula(rc, rr)["equity"]
                y = E.simula(cx, mine)["equity"]
                self.assertLess(float((x - y).abs().max()), 1e-6, (s, rr.nome))

    def test_regole_simula_dati_con_segnale(self):
        """F4 con un segnale dato (stessi giorni): uscita della metà all'apertura dopo il segnale, una volta."""
        import regole as R
        cx, _, _ = ctx_sint(11)
        rng = np.random.default_rng(5)
        sig = rng.random(len(cx["idx"])) < 0.05
        rc = self.cx_regole(cx)
        x = R.simula(rc, R.F4("FLOW", sl=None), sig=(sig, sig))["equity"]
        cx["_sig"][("FLOW", (("n", 14),))] = (sig, sig)
        y = E.simula(cx, E.Regola(dati=("FLOW", 0.15, 0.5, (("n", 14),))))["equity"]
        self.assertLess(float((x - y).abs().max()), 1e-6)

    def test_tp_capitolazione(self):
        sys.path.insert(0, os.path.join(RUN.D.ROOT, "research", "tp_capitolazione"))
        import tp_cap_engine as TC
        for s in SEMI:
            cx, f, _ = ctx_sint(s)
            for ev, mine in ((("A", 1.5), E.Regola(ecc=("LS", 1.5, 99.0, 0.5))), (("B", 3.0), E.Regola(ecc=("LS", 99.0, 3.0, 0.5)))):
                x = TC.simulate(f, start="2018-01-01", rule={"ev": ev, "act": ("sell", 0.5)})["equity"]
                y = E.simula(cx, mine)["equity"]
                self.assertLess(float((x - y).abs().max()), 1e-6, (s, ev))


class TestNessunLookAhead(unittest.TestCase):
    """Cambiare i dati dal giorno T in poi non cambia nulla prima di T; cambiare massimo, minimo e chiusura del giorno T non
    cambia gli ordini eseguiti all'apertura di T (decisi su dati chiusi)."""
    APERTURA = {"dati", "cal", "tempo", "ecc", "veloce", "tetto_s", "plac"}

    def altera(self, f, dv, T, solo_giorno=False):
        g = f.copy()
        rng = np.random.default_rng(T)
        sl = slice(T, T + 1) if solo_giorno else slice(T, None)
        k = np.exp(np.cumsum(rng.normal(0, 0.05, len(g) - T)))[: (1 if solo_giorno else None)]
        for c in (["high", "low", "close"] if solo_giorno else ["open", "high", "low", "close"]):
            g.iloc[sl, g.columns.get_loc(c)] = g[c].to_numpy()[sl] * k
        if solo_giorno:
            o, c_ = g["open"].to_numpy()[T], g["close"].to_numpy()[T]
            g.iloc[T, g.columns.get_loc("high")] = max(g["high"].iloc[T], o, c_)
            g.iloc[T, g.columns.get_loc("low")] = min(g["low"].iloc[T], o, c_)
        else:
            g.iloc[sl, g.columns.get_loc("pf14z")] = rng.normal(0, 2, len(g) - T)
            g.iloc[sl, g.columns.get_loc("funding")] = rng.normal(0, 0.002, len(g) - T)
        d2 = dv.copy()
        d2[sl] = d2[sl] * 3 if not solo_giorno else d2[sl] * 3
        return g, d2

    def regole(self):
        rr = [v["regola"] for v in V.PRIMARIE.values()]
        for v in V.PRIMARIE.values():
            rr += v["vicini"]
        return rr

    def test_futuro_non_cambia_il_passato(self):
        f, dv = SY.mercato(29)
        cx = E.contesto(f, "2018-01-01", None, "S", dvol=dv)
        for T in (1900, 2600, 3300):
            g, d2 = self.altera(f, dv, T)
            cy = E.contesto(g, "2018-01-01", None, "S", dvol=d2)
            for r in self.regole():
                a, b = E.simula(cx, r)["equity"], E.simula(cy, r)["equity"]
                cut = f.index[T - 1]
                self.assertLess(float((a[a.index <= cut] - b[b.index <= cut]).abs().max()), 1e-9, (T, r.nome))

    def test_ordini_di_apertura_su_dati_chiusi(self):
        f, dv = SY.mercato(3, effetto=True)
        cx = E.contesto(f, "2018-01-01", None, "S", dvol=dv)
        for r in self.regole():
            res = E.simula(cx, r)
            giorni = sorted({u[0] for t in E.tutte(res) for u in t["uscite"] if u[3] in self.APERTURA})[:6]
            for T in giorni:
                g, d2 = self.altera(f, dv, T, solo_giorno=True)
                cy = E.contesto(g, "2018-01-01", None, "S", dvol=d2)
                r2 = E.simula(cy, r)
                a = [(u[0], u[3], round(u[2], 9)) for t in E.tutte(res) for u in t["uscite"] if u[0] == T and u[3] in self.APERTURA]
                b = [(u[0], u[3], round(u[2], 9)) for t in E.tutte(r2) for u in t["uscite"] if u[0] == T and u[3] in self.APERTURA]
                self.assertEqual(a, b, (r.nome, T))

    def test_opzione_prezzata_con_dvol_noto(self):
        f, dv = SY.mercato(11, effetto=True)
        cx = E.contesto(f, "2018-01-01", None, "S", dvol=dv)
        r = V.PRIMARIE["B13"]["regola"]
        res = E.simula(cx, r)
        acq = [o for t in E.tutte(res) for o in t["opz"] if o[1] == "acquisto"]
        self.assertGreater(len(acq), 0)
        for o in acq[:5]:
            i = o[0]
            d2 = dv.copy(); d2[i:] = d2[i:] * 2          # DVOL del giorno d'acquisto (e dopo) diverso: il premio non cambia
            r2 = E.simula(E.contesto(f, "2018-01-01", None, "S", dvol=d2), r)
            p2 = [q for t in E.tutte(r2) for q in t["opz"] if q[1] == "acquisto" and q[0] == i]
            self.assertEqual(p2[0][2], o[2])


class TestEsecuzione(unittest.TestCase):
    def test_prese_a_limite_e_stop(self):
        for s in SEMI:
            cx, _, _ = ctx_sint(s)
            O, H, Lo = cx["O"], cx["H"], cx["Lo"]
            res = E.simula(cx, E.Regola(tp=((0.15, 0.5),), tetto=(((0.30, 0.5),), 1.0)))
            n_tp = n_st = 0
            for t in E.tutte(res):
                sd = 1 if t["side"] == "long" else -1
                for i, px, q, m in t["uscite"]:
                    lordo = px / (1 - W.SLIP * sd)
                    if m == "tp":
                        lvl = t["px0"] * (1 + 0.15 * sd)
                        atteso = max(O[i], lvl) if sd > 0 else min(O[i], lvl)
                        self.assertAlmostEqual(lordo / atteso, 1.0, places=9)
                        self.assertTrue(H[i] >= lvl if sd > 0 else Lo[i] <= lvl)
                        n_tp += 1
                    if m == "tetto":
                        self.assertTrue(lordo <= O[i] + 1e-9 if sd > 0 else lordo >= O[i] - 1e-9)
                        n_st += 1
            self.assertGreater(n_tp, 0)

    def test_quote_sommano_a_uno(self):
        for k in ("A01", "A03", "B03", "B15", "C05", "C06", "C07"):
            cx, _, _ = ctx_sint(11)
            res = E.simula(cx, V.PRIMARIE[k]["regola"])
            for t in res["trades"]:
                self.assertAlmostEqual(sum(u[2] for u in t["uscite"]), 1.0, places=9, msg=k)
                self.assertLessEqual(len([u for u in t["uscite"] if u[3] == "tp"]), len(V.PRIMARIE[k]["regola"].tp))

    def test_rientro_C(self):
        for s in SEMI:
            f, dv = SY.mercato(s, effetto=True)
            cx = E.contesto(f, "2018-01-01", None, "S", dvol=dv)
            for k in ("B05", "B07"):
                r = V.PRIMARIE[k]["regola"]
                res = E.simula(cx, r)
                tt = E.tutte(res)
                for j, t in enumerate(tt):
                    if t["reason"] != "veloce":
                        continue
                    sd = 1 if t["side"] == "long" else -1
                    dopo = [u for u in tt[j + 1:] if u["side"] == t["side"]]
                    if not dopo:
                        continue
                    nx = dopo[0]
                    dom = [d for d in cx["w"].index if pd.Timestamp(t["exit"]) <= d <= pd.Timestamp(nx["signal"])]
                    self.assertTrue(any(E._inversione(r.veloce, cx["dom"][d], sd) for d in dom), (k, t["exit"]))

    def test_rientro_N_blocca_fino_a_fine_finestra(self):
        cx, _, _ = ctx_sint(3)
        base = E.simula(cx)
        fin = E.finestre(base)
        r = E.simula(cx, E.Regola(tp=((0.15, 1.0),), rientro="N"), finestre=fin)
        for t in E.tutte(r):
            for a, b in fin:
                if a < t["i_entry"] <= b:
                    self.assertEqual(t["i_entry"], a)

    def test_placebo_con_gli_stessi_giorni_riproduce_la_variante(self):
        for k in ("A08", "B05", "C07", "C01"):
            f, dv = SY.mercato(3, effetto=True)
            cx = E.contesto(f, "2018-01-01", None, "S", dvol=dv)
            r = V.PRIMARIE[k]["regola"]
            res = E.simula(cx, r)
            fz = np.zeros(len(cx["idx"]))
            for i, q, m in E.uscite_aggiunte(res):
                fz[i] = q
            self.assertGreater(fz.sum(), 0, k)
            pl = E.simula(cx, V.regola_placebo(k), forz=fz)
            self.assertLess(float((res["equity"] - pl["equity"]).abs().max()), 1e-6, k)

    def test_placebo_opzioni_stessi_giorni(self):
        f, dv = SY.mercato(11, effetto=True)
        cx = E.contesto(f, "2018-01-01", None, "S", dvol=dv)
        res = E.simula(cx, V.PRIMARIE["B14"]["regola"])
        fo = np.zeros(len(cx["idx"]), bool)
        for t in E.tutte(res):
            a = [o[0] for o in t["opz"] if o[1] == "acquisto"]
            if a:
                fo[a[0]] = True
        pl = E.simula(cx, V.regola_placebo("B14"), forz_opz=fo)
        self.assertLess(float((res["equity"] - pl["equity"]).abs().max()), 1e-6)


class TestPlaceboBlocchi(unittest.TestCase):
    def test_giorni_distinti_e_condivisi(self):
        g = np.arange(100, 130)
        u = {"a": 0.5, "b": 0.5, "c": 0.99}
        x = RUN._giorni_blocchi(g, ["a", "b", "c"], u)
        self.assertEqual(len(set(x)), 3)
        self.assertTrue(np.all(np.diff(x) > 0) and x.min() >= 100 and x.max() <= 129)
        y = RUN._giorni_blocchi(np.arange(5, 40), ["a"], u)
        self.assertEqual(int(y[0]), 5 + int(0.5 * 35))                # stessa posizione relativa nella propria finestra
        z = RUN._giorni_blocchi(np.arange(0, 3), ["c", "c", "c"], u)
        self.assertEqual(list(z), [0, 1, 2])


class TestOpzioni(unittest.TestCase):
    def test_black_scholes(self):
        for S_, K, sg, tau in ((100, 90, 0.6, 30 / 365), (100, 110, 0.8, 45 / 365), (50, 50, 0.3, 0.5)):
            c, p = E.bs(S_, K, sg, tau, True), E.bs(S_, K, sg, tau, False)
            self.assertAlmostEqual(c - p, S_ - K, places=9)                       # parità put-call con tasso 0
            self.assertGreater(E.bs(S_, K, sg * 1.2, tau, False), p)
            self.assertGreaterEqual(p, max(K - S_, 0))
        self.assertEqual(E.bs(100, 90, 0.5, 0.0, False), 0.0)
        self.assertEqual(E.bs(80, 90, 0.5, 0.0, False), 10.0)
        self.assertAlmostEqual(E.bs(100, 100, 0.5, 30 / 365, True), 100 * 0.5 * np.sqrt(30 / 365) * 0.3989, delta=0.05)

    def test_costo_e_niente_dvol(self):
        f, dv = SY.mercato(11, effetto=True)
        r = V.PRIMARIE["B13"]["regola"]
        senza = E.simula(E.contesto(f, "2018-01-01", None, "S", dvol=np.full(len(f), np.nan)), r)
        self.assertEqual(senza["n_opz"], 0)                 # senza DVOL nessun acquisto (alt): uguale a W3.2
        base = E.simula(E.contesto(f, "2018-01-01", None, "S", dvol=dv))
        self.assertLess(float((senza["equity"] - base["equity"]).abs().max()), 1e-9)


class TestStatistica(unittest.TestCase):
    def test_fetta_e_metriche(self):
        ix = pd.date_range("2021-01-01", periods=6, freq="D")
        e = pd.Series([10000, 11000, 9900, 12100, 12100, 13310.0], ix)
        m = S.met_eq(S.fetta(e, None, None))
        self.assertEqual(m["fin"], 13310)
        self.assertAlmostEqual(m["dd"], -10.0, places=6)
        x = S.fetta(e, "2021-01-03", "2021-01-05")
        self.assertAlmostEqual(float(x.iloc[0]), 10000.0)
        self.assertAlmostEqual(float(x.iloc[-1]), 10000 * 12100 / 11000)

    def test_restituzione_finestre(self):
        ew = np.array([np.nan, 10000, 12000, 14000, 11000, 11000.0])
        ev = np.array([np.nan, 10000, 12000, 13000, 13000, 13000.0])
        r = S.restituzione_finestre([(2, 4, 0.5, "2021-01-01")], ev, ew, t0=1)
        self.assertAlmostEqual(r[0]["rest_w"], 75.0)          # W3.2: +40% al picco, ne restituisce 30 punti su 40
        self.assertAlmostEqual(r[0]["rest_v"], 0.0)
        self.assertAlmostEqual(r[0]["punti_w"], 30.0)

    def test_indice(self):
        ix = pd.date_range("2021-01-01", periods=3, freq="D")
        a = pd.Series([10000, 11000, 12100.0], ix)
        b = pd.Series([10000, 9000.0], ix[1:])
        e = S.indice({"a": a, "b": b})
        self.assertAlmostEqual(float(e.iloc[-1]), 10000 * 1.10 * (1 + (0.10 - 0.10) / 2))

    def test_holm(self):
        ok = S.holm({"x": 0.001, "y": 0.02, "z": 0.04}, m=3)
        self.assertEqual(ok, {"x": True, "y": True, "z": True})
        ok = S.holm({"x": 0.001, "y": 0.03, "z": 0.04}, m=38)
        self.assertEqual(ok, {"x": True, "y": False, "z": False})

    def test_bootstrap(self):
        rng = np.random.default_rng(1)
        rw = rng.normal(0.001, 0.03, 1500)
        b0 = S.boot_stazionario(rw, rw, B=300)
        self.assertEqual(b0["dcd"], 0.0)
        self.assertGreater(b0["p_cd"], 0.9)                    # nessuna differenza → p ≈ 1
        b1 = S.boot_stazionario(rw + 0.002, rw, B=300)
        self.assertLess(b1["p_cd"], 0.01)
        self.assertEqual(S.boot_stazionario(rw + 0.002, rw, B=300)["p_cd"], b1["p_cd"])   # stesso seme, stesso esito
        c = S.boot_cluster(np.r_[np.ones(20), -np.ones(5)], np.r_[np.repeat(["a", "b"], 10), np.repeat("c", 5)], B=300)
        self.assertEqual(c["gruppi"], 3)

    def test_potenza(self):
        self.assertAlmostEqual(S.n_potenza(30, 10, 0.05), (1.6449 + 0.8416) ** 2 * 9, delta=0.2)


class TestVarianti(unittest.TestCase):
    def test_elenco(self):
        self.assertEqual(V.M_HOLM, 38)
        self.assertEqual(sum(v["fam"] == "A" for v in V.PRIMARIE.values()), 12)
        self.assertEqual(sum(v["fam"] == "B" for v in V.PRIMARIE.values()), 16)
        self.assertEqual(sum(v["fam"] == "C" for v in V.PRIMARIE.values()), 10)
        nomi = [v["nome"] for v in V.PRIMARIE.values()]
        self.assertEqual(len(set(nomi)), len(nomi))
        for k, v in V.PRIMARIE.items():
            self.assertEqual(len(v["vicini"]), 2, k)
            self.assertNotEqual(replace(v["regola"], nome="W3.2"), E.W32, k)
            for x in v["vicini"]:
                self.assertNotEqual(replace(x, nome=v["regola"].nome), v["regola"], k)
        self.assertEqual([k for k, v in V.PRIMARIE.items() if v["solo_principali"]], ["B13", "B14"])


class TestGit(unittest.TestCase):
    def test_rifiuta_file_non_committati(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            p = os.path.join(d, "PREREG.md")
            with open(p, "w") as fh:
                fh.write("x\n")
            with self.assertRaises(SystemExit):
                RUN.controlla_commit([p])
            subprocess.run(["git", "-C", d, "add", "PREREG.md"], check=True)
            subprocess.run(["git", "-C", d, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"], check=True)
            RUN.controlla_commit([p])                              # committato e invariato: nessun errore
            with open(p, "a") as fh:
                fh.write("y\n")
            with self.assertRaises(SystemExit):
                RUN.controlla_commit([p])


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", message=".*dayofweek.*")        # radar/weekly.py (non si tocca) usa Timestamp.dayofweek
    unittest.main(verbosity=1)
