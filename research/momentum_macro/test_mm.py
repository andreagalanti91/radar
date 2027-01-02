"""Test a mano: ritardi, segni, voci mancanti, futuro non visto, prezzi, prove. python test_mm.py [-v]"""
from __future__ import annotations

import sys
import unittest

import numpy as np
import pandas as pd

import mm_dati as M
import mm_prove as P

T = pd.Timestamp


def finti(t: str = "2020-06-30") -> dict:
    """Serie sintetiche: giornaliere e settimanali che crescono di 1 per dato, mensili con un solo vintage in t."""
    g = pd.date_range("2018-01-01", "2020-12-31")
    w = pd.date_range("2018-01-03", "2020-12-31", freq="7D")
    r = {s: pd.Series(np.arange(len(g), dtype=float) + 1, g) for s in ("RRPONTSYD", "BAA10Y", "DGS2", "DTWEXBGS")}
    r |= {s: pd.Series(1e6 * (np.arange(len(w), dtype=float) + 1), w) for s in ("WALCL", "WTREGEN", "ICNSA")}
    r["WTREGEN"] *= 0
    r["RRPONTSYD"] *= 0
    m = pd.date_range("2018-04-01", T(t) - pd.offsets.MonthBegin(2), freq="MS")
    for s in M.EPOCA:
        r[s] = pd.DataFrame(dict(vintage=T(t), date=m, value=100.0 + np.arange(len(m))))
    r["CPI_oggi"] = pd.Series(100.0, pd.date_range("2018-01-01", "2020-12-01", freq="MS"))
    return r


class Ritardi(unittest.TestCase):
    def test_giornaliera_piu_uno(self):
        s = pd.Series([1.0, 2.0], [T("2020-06-29"), T("2020-06-30")])
        self.assertEqual(M.nota(s, 1, T("2020-06-30"))[0], 1.0)          # il dato del 30 si usa dal 1° luglio
        self.assertEqual(M.nota(s, 1, T("2020-07-01"))[0], 2.0)

    def test_settimanale_piu_otto(self):
        s = pd.Series([1.0, 2.0], [T("2020-06-17"), T("2020-06-24")])
        self.assertEqual(M.nota(s, 8, T("2020-07-01"))[0], 1.0)
        self.assertEqual(M.nota(s, 8, T("2020-07-02"))[0], 2.0)

    def test_dato_vecchio_assente(self):
        s = pd.Series([1.0], [T("2020-01-01")])
        self.assertTrue(np.isnan(M.nota(s, 1, T("2020-06-30"))[0]))

    def test_unita_liquidita(self):
        r = finti(); r["WALCL"][:] = 7_000_000; r["WTREGEN"][:] = 800_000; r["RRPONTSYD"][:] = 200.0
        self.assertAlmostEqual(M.liquidita(r, T("2020-06-30"))[0], 6_000_000)   # milioni: 7.000 − 800 − 200 miliardi

    def test_cpi_prima_dell_archivio(self):
        r = finti(); r["CPIAUCNS"] = r["CPIAUCNS"].iloc[:0]
        self.assertEqual(M.mensile(r, "CPIAUCNS", T("2020-06-30")).index[-1], T("2020-05-01"))


class Voci(unittest.TestCase):
    def test_segni(self):
        v = M.voci(finti(), T("2020-06-30"))
        self.assertEqual({k: v[k][0] for k in ("liquidita", "credito", "tassi", "dollaro", "produzione", "disoccupazione")},
                         dict(liquidita=1, credito=-1, tassi=-1, dollaro=-1, produzione=1, disoccupazione=-1))

    def test_disoccupazione_uguale_vale_piu_uno(self):
        r = finti(); r["UNRATE"]["value"] = 4.1
        self.assertEqual(M.voci(r, T("2020-06-30"))["disoccupazione"][0], 1.0)

    def test_invariata_vale_zero(self):
        r = finti(); r["DGS2"][:] = 2.5; r["CPIAUCNS"]["value"] = 250.0
        v = M.voci(r, T("2020-06-30"))
        self.assertEqual((v["tassi"][0], v["inflazione"][0]), (0.0, 0.0))

    def test_inflazione_piu_bassa_migliora(self):
        r = finti(); d = r["CPIAUCNS"]; n = len(d)
        d["value"] = 100.0
        d.loc[d.index[-6:-3], "value"] = 105.0                              # tre mesi prima +5% annuo, oggi 0%
        x = M.voci(r, T("2020-06-30"))["inflazione"]
        self.assertEqual((n, x[:3]), (26, (1.0, 0.0, 5.0)))

    def test_sussidi(self):
        w = pd.date_range("2018-01-06", "2020-06-27", freq="7D")
        s = pd.Series(100.0, w); s.iloc[-10:] = 80.0
        r = finti(); r["ICNSA"] = s
        x = M.voci(r, T("2020-06-30"))["sussidi"]
        self.assertEqual((x[0], x[3]), (1.0, T("2020-06-20")))              # il 27/06 esce dopo fine mese
        self.assertAlmostEqual(x[1], -20.0); self.assertAlmostEqual(x[2], 0.0)

    def test_mese_mancante(self):
        r = finti(); d = r["INDPRO"]; r["INDPRO"] = d[d["date"] != "2020-02-01"]
        self.assertTrue(np.isnan(M.voci(r, T("2020-06-30"))["produzione"][0]))          # manca il confronto: voce assente
        d = r["UNRATE"]; r["UNRATE"] = d[d["date"] != "2020-04-01"]
        self.assertTrue(np.isfinite(M.voci(r, T("2020-06-30"))["disoccupazione"][0]))   # 2 mesi su 3 bastano

    def test_minimo_quattro_e_media(self):
        S = pd.DataFrame([[1, 1, -1, np.nan, 1] + [np.nan] * 4, [1, 1, 1] + [np.nan] * 6], columns=M.VOCI, dtype=float)
        p = M.punteggio(S)
        self.assertEqual(p[0], 0.5); self.assertTrue(np.isnan(p[1]))
        self.assertTrue(np.isnan(M.punteggio(S, ("moneta",))[0]))


class Futuro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = M.leggi()

    def test_troncare_non_cambia_il_passato(self):
        for T_ in ("1987-10-31", "1996-01-31", "2003-08-31", "2009-03-31", "2013-10-31", "2020-04-30", "2025-11-30", "2026-06-30"):
            m = M.MESI[M.MESI <= T_][-15:]
            a, b = M.tabella(self.r, m), M.tabella(M.tronca(self.r, T(T_)), m)
            pd.testing.assert_frame_equal(a, b)

    def test_il_test_vede_davvero_il_futuro(self):
        """Controprova: con i ritardi azzerati nel calcolo, il troncamento deve accorgersene."""
        old = dict(M.LAG); r = M.tronca(self.r, T("2020-04-30"))
        try:
            M.LAG.update({k: 0 for k in M.LAG})
            a, b = M.voci(self.r, T("2020-04-30")), M.voci(r, T("2020-04-30"))
        finally:
            M.LAG.update(old)
        self.assertNotEqual([x[1] for x in a.values()], [x[1] for x in b.values()])

    def test_chiusura_governo_1996(self):
        v = M.voci(self.r, T("1996-01-31"))
        self.assertEqual(v["inflazione"][3], T("1995-11-01"))                # il CPI di dicembre uscì il 1° febbraio

    def test_valori_dell_epoca(self):
        v = self.r["INDPRO"]; x = v[v["date"] == "2008-09-01"].groupby("vintage")["value"].first()
        self.assertGreater(x.nunique(), 1)                                   # la produzione è stata rivista


class Prezzi(unittest.TestCase):
    def test_partenza_dopo_il_punteggio(self):
        d = pd.date_range("2020-01-01", "2020-12-31"); p = pd.Series(np.arange(len(d)) + 100.0, d)
        c = pd.Series(1.0, pd.date_range("2019-01-01", "2021-12-31"))
        y = M.futuro(p, c, pd.DatetimeIndex(["2020-01-31", "2020-10-31"]), 3)
        self.assertAlmostEqual(y.iloc[0], np.log(p["2020-05-01"] / p["2020-02-01"]))
        self.assertTrue(np.isnan(y.iloc[1]))

    def test_media_10_mesi(self):
        d = pd.date_range("2020-01-01", "2020-12-31"); p = pd.Series(np.arange(len(d)) + 100.0, d)
        s = M.sopra_media(p, pd.date_range("2020-09-30", periods=2, freq="ME"))
        self.assertTrue(np.isnan(s.iloc[0])); self.assertEqual(s.iloc[1], 1.0)


class Prove(unittest.TestCase):
    def test_pendenza_e_spostamento(self):
        rng = np.random.default_rng(1); x = np.sign(rng.normal(size=200)); y = 0.3 * x + rng.normal(size=200) * 0.1
        r = P.prova(x, y); self.assertAlmostEqual(r["b"], np.polyfit(x, y, 1)[0]); self.assertEqual(r["n_sp"], 200 - 23)
        self.assertAlmostEqual(r["p"], 1 / 178); self.assertGreater(P.prova(-x, y)["p"], 0.99)

    def test_parziale(self):
        rng = np.random.default_rng(2); x, z, e = rng.normal(size=(3, 150)); y = 2 * x - z + 0.1 * e
        b = np.linalg.lstsq(np.c_[np.ones(150), x, z], y, rcond=None)[0][1]
        self.assertAlmostEqual(P.prova(x, y, z)["b"], b)

    def test_sotto_ipotesi_nulla(self):
        rng = np.random.default_rng(3)
        ps = [P.prova(np.repeat(rng.normal(size=40), 6), np.convolve(rng.normal(size=245), np.ones(6), "valid"))["p"] for _ in range(300)]
        self.assertLess(abs(np.mean(np.array(ps) <= 0.1) - 0.1), 0.06)


class FiltroW32(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import mm_w32 as F
        cls.F, cls.cx = F, F.EM.contesto(M.btc_frame(), F.INIZIO)
        cls.base = F.variante(cls.cx, None, "W3.2")

    def corri(self, v: float, nome: str) -> list:
        return self.F.variante(self.cx, pd.Series(v, M.MESI), nome)["trades"]

    def test_contrario(self):
        s = np.array([-0.6, -0.5, -0.1, 0.0, 0.1, 0.6, np.nan])
        self.assertEqual(self.F.contrario(s, 1).tolist(), [True, True, True, False, False, False, False])
        self.assertEqual(self.F.contrario(s, -1).tolist(), [False, False, False, False, True, True, False])
        self.assertEqual(self.F.contrario(s, 1, 0.5).tolist(), [True] + [False] * 6)

    def test_punteggi_estremi(self):
        for n in ("M13", "M14"):
            self.assertEqual({t["side"] for t in self.corri(-1.0, n)}, {-1}); self.assertEqual({t["side"] for t in self.corri(1.0, n)}, {1})
        a, b = self.corri(-1.0, "M12"), self.base["trades"]
        self.assertEqual([t["i0"] for t in a], [t["i0"] for t in b])
        for x, y in zip(a, b):
            self.assertAlmostEqual(x["expo"], y["expo"] * (0.5 if y["side"] > 0 else 1.0))

    def test_neutro_uguale_a_w32(self):
        for n in ("M12", "M13", "M14"):
            np.testing.assert_array_equal(self.F.variante(self.cx, pd.Series(0.0, M.MESI), n)["eq"], self.base["eq"])

    def test_punteggio_noto_la_domenica(self):
        s = pd.Series([1.0, 2.0], pd.to_datetime(["2026-05-31", "2026-06-30"]))            # il 31/05/2026 è domenica
        self.assertEqual(self.F.alla_domenica(s, pd.DatetimeIndex(["2026-05-31", "2026-06-28", "2026-07-05"])).tolist(), [1.0, 1.0, 2.0])

    def test_conti_identici_non_passano(self):
        r = self.F.ES.rend(self.base["eq"])
        self.assertEqual(self.F.confronto(r, r, 200)["p"], 1.0)


if __name__ == "__main__":
    unittest.main()
