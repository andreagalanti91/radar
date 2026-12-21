"""Test di research/tradfi_strategie (unittest: python3 -I research/tradfi_strategie/test_ts.py). Solo dati sintetici o
costruiti a mano: nessun rendimento di variante sui dati reali."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TF = os.path.join(os.path.dirname(HERE), "tradfi")
for p in (ROOT, TF, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import scarica_chiavi as SC  # noqa: E402
import tf_engine as E  # noqa: E402
import tf_sintetico as TFS  # noqa: E402
import tf_varianti as TV  # noqa: E402
import ts_motore as M  # noqa: E402
import ts_regole as R  # noqa: E402
import ts_run as RUN  # noqa: E402
import ts_sintetico as T  # noqa: E402
import ts_stat as S  # noqa: E402
import ts_varianti as V  # noqa: E402

RF0 = pd.Series(1.0, index=pd.bdate_range("1980-01-01", "2027-12-31"))


def _rf(annuo: float, idx) -> pd.Series:
    r = pd.Series(annuo / 252, index=idx)
    return M.indice_rf(r, str(idx[-1].date()))


class TestRiproduzione(unittest.TestCase):
    """Il motore a pesi coincide con tf_engine.simulate (studio 153) per T40 e compra-e-tieni (convenzione chiusura)."""

    def test_t40_bh_identici(self):
        for seme in (1, 2, 3):
            f = TFS.mercato(seme, effetto=(seme != 2))
            c = f["close"]
            for div in (0.0, 0.019):
                for st in ("2000-01-01", "2018-01-01"):
                    for reg in ("T40", "BH"):
                        a = E.simulate(f, TV.cfg_classe(TV.varianti()[reg], "indice", div), start=st)
                        tg = R.t40(c).to_frame("X") if reg == "T40" else None
                        b = M.simula(c.to_frame("X"), tg, {"X": V.STRUMENTI["indice"]}, RF0, st,
                                     iniziale={"X": 1.0} if reg == "BH" else None,
                                     rend=pd.DataFrame({"X": div}, index=c.index), spread=0.0)
                        self.assertLess(float(np.max(np.abs(a["equity"].to_numpy() / b["equity"].to_numpy() - 1))), 1e-12)
                        self.assertAlmostEqual(a["equity_close"].iloc[-1], b["equity_close"].iloc[-1], places=6)
                        ta = [(x["entry"], x["exit"]) for x in a["trades"]]
                        tb = [(str(x["entry"].date()), str(x["exit"].date())) for x in b["episodi"]]
                        self.assertEqual(ta, tb)


class TestContabilita(unittest.TestCase):
    """Casi costruiti a mano: liquidità remunerata, strumenti non finanziati, short con prestito e dividendo, leva."""

    def setUp(self):
        self.idx = pd.bdate_range("2020-01-01", periods=300)
        self.rf = _rf(0.0252, self.idx)            # 0,01% per seduta

    def _sim(self, prezzi, w, fin=True, prestito=0.0, div=0.0, spread=M.SPREAD, fee=0.0, slip=0.0):
        C = pd.Series(prezzi, self.idx).to_frame("X")
        tg = pd.DataFrame({"X": [w]}, index=[self.idx[0]])
        st = M.Strumento(finanziato=fin, fee=fee, slip=slip, prestito=prestito)
        return M.simula(C, tg, {"X": st}, self.rf, str(self.idx[0].date()), rend=pd.DataFrame({"X": div}, index=self.idx),
                        ribilancia=False, spread=spread)

    def test_flat_rende_rf(self):
        r = self._sim(np.full(300, 100.0), 0.0)
        self.assertAlmostEqual(r["equity"].iloc[-1], 10000 * 1.0001 ** 299, places=6)

    def test_long_finanziato_meta(self):
        p = np.r_[np.full(10, 100.0), np.full(290, 110.0)]       # +10% alla riga 10, dopo l'ingresso (riga 1)
        r = self._sim(p, 0.5)
        e = r["equity"].to_numpy()
        # riga 1: compra 0,5 del capitale; la liquidità restante (metà) rende RF; alla riga 10 la metà investita fa +10%
        atteso_10 = 10000 * 1.0001 * (0.5 * 1.1 + 0.5 * 1.0001 ** 9)
        self.assertAlmostEqual(e[10], atteso_10, places=6)

    def test_non_finanziato_tutta_liquidita(self):
        p = np.r_[np.full(10, 100.0), np.full(290, 110.0)]
        r = self._sim(p, 1.0, fin=False)
        e = r["equity"].to_numpy()
        self.assertAlmostEqual(e[10], 10000 * (1.0001 ** 10 + 0.1 * 1.0001), places=6)

    def test_short_prestito_e_dividendo(self):
        r = self._sim(np.full(300, 100.0), -1.0, prestito=0.01, div=0.02)
        e = r["equity"].to_numpy()
        # prezzo fermo: lo short paga prestito 1% e dividendo 2% annui per giorni di calendario; il capitale rende RF
        gg = (self.idx[2] - self.idx[1]).days
        self.assertLess(e[-1], 10000 * 1.0001 ** 299)
        self.assertAlmostEqual(e[2], 10000 * 1.0001 ** 2 - 10000 * 1.0001 * 0.03 * gg / 365, delta=0.02)

    def test_leva_paga_rf_piu_spread(self):
        r = self._sim(np.full(300, 100.0), 1.5)
        e = r["equity"].to_numpy()
        gg = (self.idx[2] - self.idx[1]).days
        self.assertAlmostEqual(e[2] - e[1], -5000 * (0.0001 + M.SPREAD * gg / 365) * 1.0001, delta=0.01)

    def test_costi_per_lato(self):
        r = self._sim(np.full(300, 100.0), 1.0, fee=0.0005, slip=0.0005, spread=0.0)
        e = r["equity"].to_numpy()
        self.assertAlmostEqual(e[1], 10000 * 1.0001 * (1 - 0.0005 - 0.0005 / 1.0005), places=4)


class TestSenzaLookAhead(unittest.TestCase):
    """Per ogni famiglia: i pesi decisi fino al giorno t non cambiano se si alterano o tolgono i dati dopo t; l'equity fino a
    t non cambia."""

    @classmethod
    def setUpClass(cls):
        cls.D = T.dati(effetto=True, seme=5)
        cls.t = pd.Timestamp("2014-06-13")

    def _altera(self, s: pd.Series, seme=0) -> pd.Series:
        s = s.copy()
        dopo = s.index > self.t
        rng = np.random.default_rng(seme)
        s[dopo] = s[dopo] * np.exp(np.cumsum(rng.normal(0, 0.05, dopo.sum())))
        return s

    def _uguali(self, a, b):
        a = a if isinstance(a, pd.DataFrame) else a.to_frame()
        b = b if isinstance(b, pd.DataFrame) else b.to_frame()
        a, b = a[a.index <= self.t], b[b.index <= self.t]
        pd.testing.assert_frame_equal(a, b, check_freq=False)

    def test_regole_su_un_asset(self):
        c = self.D.serie["SPX"]
        rf = self.D.rf_idx
        regole = [lambda x: R.t40(x), lambda x: R.f1(x, rf, True), lambda x: R.f1(x, None, False, tipo="sma10"),
                  lambda x: R.f3(x), lambda x: R.f3_f1(x, rf)[0], lambda x: R.f4(x), lambda x: R.f4(x, "cali", 10, 3, "rialzo"),
                  lambda x: R.f5_tom(x), lambda x: R.f5_prefestivi(x, -1, 1)]
        for k, f in enumerate(regole):
            with self.subTest(regola=k):
                self._uguali(f(c), f(self._altera(c)))
                tronca = c[c.index <= self.t + pd.Timedelta(days=10)]   # calendario noto: bastano poche sedute dopo
                self._uguali(f(c)[f(c).index <= self.t - pd.Timedelta(days=10)],
                             f(tronca)[f(tronca).index <= self.t - pd.Timedelta(days=10)])

    def test_regole_di_portafoglio(self):
        D = self.D
        sett = pd.DataFrame({a: D.serie[a] for a in V.SETTORI})
        sett2 = sett.apply(self._altera)
        self._uguali(R.f2(sett, D.serie["KF_MKT"], filtro=True), R.f2(sett2, self._altera(D.serie["KF_MKT"]), filtro=True))
        ser = {a: D.serie[a] for a in V.UNIVERSI["multi"]}
        a1 = pd.DataFrame(R.f1_vt(ser, D.rf_idx, {"SPX"}))
        a2 = pd.DataFrame(R.f1_vt({k: self._altera(v) for k, v in ser.items()}, D.rf_idx, {"SPX"}))
        self._uguali(a1, a2)
        fx = pd.DataFrame({a: D.serie[a] for a in V.VALUTE_USD})
        tassi2 = D.tassi.copy()
        tassi2[tassi2.index > self.t - pd.DateOffset(months=1)] += 3.0   # tassi futuri cambiati (ritardo 2 mesi)
        self._uguali(R.f7(fx, D.tassi), R.f7(fx.apply(self._altera), tassi2))
        cal = D.serie["SPX"].index
        az2 = {k: self._altera(v) for k, v in D.azioni.items()}
        a1, _ = R.f6(D.eventi, D.azioni, cal, "uscita")
        a2, _ = R.f6(D.eventi, az2, cal, "uscita")
        self._uguali(a1.fillna(-9), a2.fillna(-9))

    def test_equity_fino_a_t(self):
        c = self.D.serie["SPX"]
        for f in (lambda x: R.f4(x), lambda x: R.f3(x)):
            r1 = M.simula(c.to_frame("SPX"), f(c).to_frame("SPX"), {"SPX": V.STRUMENTI["indice"]}, self.D.rf_idx,
                          "2005-01-01", ribilancia=True)
            c2 = self._altera(c)
            r2 = M.simula(c2.to_frame("SPX"), f(c2).to_frame("SPX"), {"SPX": V.STRUMENTI["indice"]}, self.D.rf_idx,
                          "2005-01-01", ribilancia=True)
            a, b = r1["equity"], r2["equity"]
            pd.testing.assert_series_equal(a[a.index <= self.t], b[b.index <= self.t])

    def test_tassi_con_ritardo(self):
        t = pd.DataFrame({"USD": [1.0, 2.0, 3.0, 4.0]}, index=pd.date_range("2020-01-01", periods=4, freq="MS"))
        d = pd.DatetimeIndex(["2020-04-30"])
        self.assertEqual(float(R.tassi_decisione(t, d, 2)["USD"].iloc[0]), 2.0)     # febbraio per una decisione di aprile


class TestCalendario(unittest.TestCase):
    def test_tom_e_prefestivi(self):
        cal = pd.bdate_range("2019-01-01", "2019-12-31")
        cal = cal.difference(pd.DatetimeIndex(["2019-07-04", "2019-12-25"]))
        c = pd.Series(np.linspace(100, 120, len(cal)), cal)
        C = c.to_frame("X")
        p = S.Piano(C, R.f5_tom(c).to_frame("X"), {"X": V.STRUMENTI["indice"]}, None, _rf(0.0, cal), "2019-01-01",
                    "2019-12-31")
        H = p.pesi()[:, 0]
        m = cal.get_indexer([pd.Timestamp("2019-05-31")])[0]       # ultima seduta di maggio
        self.assertEqual(list(H[m - 1:m + 5]), [0, 1, 1, 1, 1, 0])  # rendimenti delle sedute −1, +1, +2, +3
        p2 = S.Piano(C, R.f5_prefestivi(c).to_frame("X"), {"X": V.STRUMENTI["indice"]}, None, _rf(0.0, cal), "2019-01-01",
                     "2019-12-31")
        H2 = p2.pesi()[:, 0]
        k = cal.get_indexer([pd.Timestamp("2019-07-03")])[0]       # prefestivo del 4 luglio
        self.assertEqual(list(H2[k - 1:k + 2]), [0, 1, 0])
        self.assertIn(pd.Timestamp("2019-07-04"), R.festivi(cal))
        self.assertNotIn(pd.Timestamp("2001-09-11"), R.festivi(pd.bdate_range("2001-09-01", "2001-09-30").difference(
            pd.DatetimeIndex(["2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14"]))))

    def test_fine_mese_ultima_riga(self):
        cal = pd.bdate_range("2026-10-01", "2026-10-30")
        self.assertEqual(R.fine_mese(cal)[-1], pd.Timestamp("2026-10-30"))
        cal2 = pd.bdate_range("2026-12-01", "2026-12-18")
        self.assertEqual(len(R.fine_mese(cal2)), 0)


class TestEventi(unittest.TestCase):
    def test_cambio_di_nome_escluso(self):
        idx = pd.bdate_range("2020-01-01", periods=100)
        az = {"OLD": pd.Series(np.linspace(10, 20, 50), idx[:50]), "NEW": pd.Series(np.r_[np.linspace(10, 20, 50), np.linspace(20, 25, 50)], idx),
              "ADD": pd.Series(np.linspace(5, 6, 100), idx)}
        ev = pd.DataFrame([dict(data=idx[50], ticker="NEW", tipo="ingresso"), dict(data=idx[50], ticker="OLD", tipo="uscita"),
                           dict(data=idx[50], ticker="ADD", tipo="ingresso")])
        f = R.filtra_eventi(ev, az, idx)
        self.assertEqual(list(f.escluso), ["cambio di nome", "cambio di nome", ""])

    def test_tetto_eventi_aperti(self):
        idx = pd.bdate_range("2020-01-01", periods=200)
        ev = pd.DataFrame([dict(data=idx[10], ticker=f"T{k:02d}", tipo="uscita", escluso="") for k in range(12)])
        T_, usati = R.f6(ev, {}, idx, "uscita")
        self.assertEqual(len(usati), 10)
        self.assertAlmostEqual(float(T_["SPX"].dropna().iloc[0]), -1.0)


class TestStatistica(unittest.TestCase):
    def test_holm_m18(self):
        ph = RUN.holm18({"F4-RSI2·SPX": 0.001})
        self.assertEqual(len(ph), 18)
        self.assertAlmostEqual(ph["F4-RSI2·SPX"], 0.018)
        self.assertEqual(V.M_HOLM, 18)
        self.assertEqual(sum(t.fase == "2b" for t in V.TEST), 4)

    def test_vicini_min(self):
        for t in V.TEST:
            self.assertEqual(t.vicini_min, -(-2 * len(t.vicini) // 3))

    def test_holm_provvisorio_e_limite_superiore(self):
        rng = np.random.default_rng(0)
        ids = [t.id for t in V.TEST]
        for _ in range(200):
            p = {k: float(rng.uniform(0, 0.02)) for k in ids}
            prov = RUN.holm18({k: v for k, v in p.items() if not k.startswith(("F6", "F7"))})
            fin = RUN.holm18(p)
            for k in ids:
                if not k.startswith(("F6", "F7")):
                    self.assertLessEqual(fin[k], prov[k] + 1e-12)

    def test_percorso_semplificato_vicino_al_motore(self):
        D = T.dati(effetto={"F1"}, seme=2)
        mo = RUN.Motore(D)
        r = mo.esegui(V.TEST[0].variante, "indici", V.PROVA)
        x = M.eccesso(r["eq"], D.rf_idx).pct_change().dropna()
        p = r["piani"][0]
        y = pd.Series(np.diff(np.r_[1.0, p.percorso(p.pesi())]) / np.r_[1.0, p.percorso(p.pesi())][:-1], p.idx)
        sim = M.eccesso(r["sims"][0]["equity_close"], D.rf_idx).pct_change().dropna()
        corr = np.corrcoef(sim.reindex(y.index).fillna(0), y)[0, 1]
        self.assertGreater(corr, 0.98)

    def test_senza_tutti_gli_episodi_resta_liquidita(self):
        D = T.dati(effetto=False, seme=4)
        mo = RUN.Motore(D)
        r = mo.esegui(V.TEST[10].variante, "spx", V.PROVA)          # F4-RSI2
        e = mo.senza(r, k=10 ** 6)
        rfi = D.rf_idx.reindex(D.rf_idx.index.union(e.index)).ffill().reindex(e.index)
        atteso = e.iloc[0] * rfi / rfi.iloc[1]
        self.assertLess(float(np.abs(e.iloc[1:] / atteso.iloc[1:] - 1).max()), 2e-3)

    def test_placebo_p_valido(self):
        D = T.dati(effetto=False, seme=6)
        mo = RUN.Motore(D)
        for t in (V.TEST[0], V.TEST[6], V.TEST[8], V.TEST[12]):
            r = mo.esegui(t.variante, t.universo, V.PROVA)
            if t.placebo == "shift":
                S.prepara_shift(r["piani"])
            pl = S.placebo(t.placebo, r["piani"], B=40)
            self.assertTrue(0 < pl["p"] <= 1)

    def test_placebo_mensile_non_misura_i_costi(self):
        """ADDENDUM 2: il p del placebo mensile non deve cambiare con il livello dei costi (il placebo ruota di più)."""
        D = T.dati(effetto=False, seme=6)
        t = next(x for x in V.TEST if x.placebo == "mensile")
        piani = RUN.Motore(D).esegui(t.variante, t.universo, V.PROVA)["piani"]
        base = S.placebo("mensile", piani, B=60)["p"]
        for p in piani:
            p.cost = p.cost * 10
        self.assertEqual(S.placebo("mensile", piani, B=60)["p"], base)


class TestPipelineSintetica(unittest.TestCase):
    """Senza effetto nessun test passa; con l'effetto della sola F5 il placebo lo vede (B ridotti)."""

    def test_senza_effetto_nessuno(self):
        D = T.dati(effetto=False, seme=21)
        res = RUN.pipeline(D, {"2a"}, B_boot=200, B_plac=60, log=lambda s: None,
                           solo=["F1-MH-LF·indici", "F4-RSI2·SPX", "F5-TOM·SPX", "F3-VT20·indici"])
        v = RUN.applica_holm(res["verdetti"])
        self.assertEqual(int(v["passa"].sum()), 0)

    def test_con_effetto_f5_il_placebo_lo_vede(self):
        """Con l'effetto vero il placebo lo separa dal caso; senza effetto no (stesso seme). K1 contro il compra-e-tieni
        resta poco potente anche con l'effetto (anche il compra-e-tieni lo incassa): misurato in sintetico.txt."""
        out = {}
        for eff in ({"F5"}, False):
            res = RUN.pipeline(T.dati(effetto=eff, seme=21), {"2a"}, B_boot=200, B_plac=60, log=lambda s: None,
                               solo=["F5-TOM·SPX"])
            out[bool(eff)] = res["verdetti"].iloc[0]
        self.assertLessEqual(float(out[True]["plac_p_P"]), 0.05)
        self.assertLessEqual(float(out[True]["plac_p_S"]), 0.05)
        self.assertGreater(float(out[False]["plac_p_P"]), 0.05)


class TestGuardia(unittest.TestCase):
    def test_rifiuta_risultati_esistenti(self):
        vecchio = RUN.RIS
        with tempfile.TemporaryDirectory() as d:
            RUN.RIS = Path(d)
            (Path(d) / "fase2a").mkdir()
            (Path(d) / "fase2a" / "verdetti.csv").write_text("x")
            try:
                err = RUN.guardia("2a", accetta_impronte=True)
            finally:
                RUN.RIS = vecchio
        self.assertTrue(any("esistono già" in e for e in err))

    def test_fase2b_senza_2a(self):
        vecchio = RUN.RIS
        with tempfile.TemporaryDirectory() as d:
            RUN.RIS = Path(d)
            try:
                err = RUN.guardia("2b", accetta_impronte=True)
            finally:
                RUN.RIS = vecchio
        self.assertTrue(any("manca la fase 2a" in e for e in err))


class TestScaricaChiavi(unittest.TestCase):
    def test_ticker_tiingo(self):
        self.assertEqual(SC.ticker_tiingo("BRK.B"), "brk-b")
        self.assertEqual(SC.ticker_tiingo("AGN-201503"), "agn")
        self.assertEqual(SC.ticker_tiingo("BF.B"), "bf-b")

    def test_mappa_e_piano(self):
        ev = pd.DataFrame([dict(data=pd.Timestamp("2019-03-01"), ticker="AAA", tipo="uscita"),
                           dict(data=pd.Timestamp("2005-03-01"), ticker="BBB.B", tipo="ingresso")])
        el = pd.DataFrame(dict(ticker=["aaa", "bbb-b", "bbb-b"], exchange=["NYSE"] * 3, assetType=["Stock"] * 3,
                               startDate=["2000-01-03", "1990-01-01", "2010-01-01"],
                               endDate=["2019-03-05", "2008-01-01", "2026-01-01"]))
        m = SC.mappa(ev, el)
        self.assertEqual(list(m.fja), ["AAA", "BBB.B"])            # prima il campione di prova
        self.assertEqual(list(m.esito), ["ok", "ok"])
        self.assertIn("3 lotti", SC.piano(pd.DataFrame(dict(prova=[True] * 1034)), 450, 75))

    def test_chiavi_solo_da_ambiente(self):
        vecchie = {k: os.environ.pop(k, None) for k in ("FRED_API_KEY", "TIINGO_API_KEY")}
        try:
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(SystemExit):
                    SC.scarica_fred(Path(d))
                with self.assertRaises(SystemExit):
                    SC.scarica_tiingo(Path(d), 1, 0.0, 0.1)
        finally:
            for k, v in vecchie.items():
                if v is not None:
                    os.environ[k] = v


if __name__ == "__main__":
    unittest.main(verbosity=1)
