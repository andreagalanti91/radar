"""Test di research/tradfi (unittest: python3 -I research/tradfi/test_tf.py). Dati sintetici o costruiti a mano; l'unico dato
reale è BTC di data/ per lo scarto con radar.weekly.simulate (nessun rendimento di variante calcolato sui dati TradFi)."""
from __future__ import annotations

import os
import sys
import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)
import tf_engine as E  # noqa: E402
import tf_run as RUN  # noqa: E402
import tf_sintetico as T  # noqa: E402
import tf_stat as S  # noqa: E402
import tf_varianti as V  # noqa: E402
from radar import weekly as W  # noqa: E402


def _senza_indici(ts):
    return [{k: v for k, v in t.items() if k not in ("i_entry", "i_exit")} for t in ts]


def btc_sintetico(seme: int) -> pd.DataFrame:
    """Mercato giornaliero 7 giorni su 7 con OHLC, pf14z e funding (le colonne che usa radar.weekly.simulate)."""
    rng = np.random.default_rng(seme)
    idx = pd.date_range("2016-01-01", "2026-11-30", freq="D")
    n = len(idx)
    mu = np.repeat(rng.choice([0.003, -0.003, 0.0], n // 120 + 1), 120)[:n]
    c = 100 * np.exp(np.cumsum(mu + rng.standard_t(4, n) * 0.025))
    o = np.r_[c[0], c[:-1]]
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.01, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.01, n)))
    pf = pd.Series(np.log(c)).diff(14).fillna(0).to_numpy() * 8 + rng.normal(0, 0.7, n)
    fu = 0.0002 + 0.0008 * np.tanh(pd.Series(np.log(c)).diff(20).fillna(0).to_numpy() * 4) + rng.normal(0, 0.0002, n)
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, pf14z=pf, funding=fu), index=idx)


class TestRiproduzione(unittest.TestCase):
    def test_sintetico_identico_a_weekly(self):
        for seme in (1, 2, 3, 4):
            f = btc_sintetico(seme)
            for st in ("2018-01-01", "2021-01-01"):
                a, b = W.simulate(f, start=st), E.simulate(f, start=st)
                self.assertGreater(len(a["trades"]), 3)
                self.assertEqual(a["trades"], _senza_indici(b["trades"]))
                self.assertEqual(float(np.nanmax(np.abs(a["equity"].to_numpy() - b["equity"].to_numpy()))), 0.0)
                self.assertEqual(a["pending"], b["pending"])
                pd.testing.assert_frame_equal(W.weekly_bars(f)[["sma", "ema21", "atr", "flow", "long", "short", "dist_long"]],
                                              E.barre(f, E.BTC)[["sma", "ema21", "atr", "flow", "long", "short", "dist_long"]])

    @unittest.skipUnless(os.path.exists(os.path.join(ROOT, "data", "spot.csv")), "dati BTC di data/ assenti")
    def test_btc_dati_reali_scarto_zero(self):
        f = RUN._btc_frame()
        for st in ("2021-01-01", "2020-03-01", "2022-06-01"):
            a, b = W.simulate(f, start=st), E.simulate(f, start=st)
            self.assertEqual(a["trades"], _senza_indici(b["trades"]))
            self.assertEqual(float(np.nanmax(np.abs(a["equity"].to_numpy() - b["equity"].to_numpy()))), 0.0)
            self.assertEqual((a["open"] or {}).get("pnl_close"), (b["open"] or {}).get("pnl_close"))


class TestSguardoAlFuturo(unittest.TestCase):
    """Cambiare i dati dopo il giorno T non cambia nulla fino a T (decisioni, trade chiusi, equity)."""

    def _controlla(self, f, cfg, rif=None, ammesso=None):
        T_ = f.index[int(len(f) * 0.7)]
        g = f.copy()
        dopo = g.index > T_
        rng = np.random.default_rng(9)
        k = np.exp(np.cumsum(rng.normal(0, 0.05, dopo.sum())))
        for c in ("open", "high", "low", "close"):
            g.loc[dopo, c] = g.loc[dopo, c] * k
        if "volume" in g:
            g.loc[dopo, "volume"] = g.loc[dopo, "volume"] * rng.uniform(0.1, 10, dopo.sum())
            g = RUN.prepara(g[["open", "high", "low", "close", "volume"]])
        rif2 = None
        if rif is not None:
            rif2 = rif.copy()
            rif2[rif2.index > T_] *= 3.0
        a = E.simulate(f, cfg, start="2000-01-01", rif=rif, ammesso=ammesso)
        b = E.simulate(g, cfg, start="2000-01-01", rif=rif2, ammesso=ammesso)
        ea, eb = a["equity"][a["equity"].index <= T_], b["equity"][b["equity"].index <= T_]
        self.assertTrue(np.allclose(ea.to_numpy(), eb.to_numpy(), rtol=0, atol=1e-9))
        ta = [t for t in a["trades"] if pd.Timestamp(t["exit"]) <= T_]
        tb = [t for t in b["trades"] if pd.Timestamp(t["exit"]) <= T_]
        self.assertEqual(_senza_indici(ta), _senza_indici(tb))
        wa, wb = a["weekly"], b["weekly"]
        cut = wa.index[wa.index <= T_ - pd.Timedelta(days=7)]
        pd.testing.assert_series_equal(wa.loc[cut, "long"], wb.loc[cut, "long"])
        pd.testing.assert_series_equal(wa.loc[cut, "short"], wb.loc[cut, "short"])

    def test_varianti(self):
        f = RUN.prepara(T.mercato(5, effetto=True, ohlc=True))
        rif = T.mercato(6, effetto=True)["close"]
        VAR = V.varianti()
        for n in ("P", "RS", "V", "P_k20", "RS_52", "V_28", "T40"):
            cfg = V.cfg_classe(VAR[n], "azione", 0.0)
            self._controlla(f, cfg, rif=rif if cfg.rs_sett else None)

    def test_chiusura_e_ammesso(self):
        f = T.mercato(8, effetto=True)
        am = pd.Series(np.arange(len(f)) % 700 < 500, index=f.index)
        self._controlla(f, V.cfg_classe(V.varianti()["P"], "indice", 0.02), ammesso=am)


class TestConvenzioni(unittest.TestCase):
    def test_decisione_giovedi_se_venerdi_chiuso(self):
        f = T.mercato(11, effetto=True)
        ven = f.index[(f.index.dayofweek == 4)][300]
        g = f.drop(index=ven)
        r = E.simulate(g, V.cfg_classe(V.BASE, "indice"), start="2000-01-01")
        w = r["weekly"]
        self.assertIn(ven, w.index)                       # etichetta della settimana = venerdì anche se chiuso
        self.assertEqual(float(w.loc[ven, "close"]), float(g.loc[ven - pd.Timedelta(days=1), "close"]))
        # nessun ingresso il venerdì festivo: le esecuzioni cadono sempre in giorni di dati
        for t in r["trades"]:
            self.assertIn(pd.Timestamp(t["entry"]), g.index)

    def test_esecuzione_alla_chiusura_del_lunedi(self):
        f = T.mercato(12, effetto=True)                   # O = H = L = C
        cfg = replace(V.cfg_classe(V.BASE, "indice"), slip=0.0)
        r = E.simulate(f, cfg, start="2000-01-01")
        self.assertGreater(len(r["trades"]), 5)
        for t in r["trades"]:
            d = pd.Timestamp(t["entry"])
            self.assertAlmostEqual(t["entry_px"], round(float(f.loc[d, "close"]), 2), places=6)
            self.assertGreater(d, pd.Timestamp(t["signal"]))
            if t["reason"] in ("stop", "trail"):
                self.assertAlmostEqual(t["exit_px"], round(float(f.loc[pd.Timestamp(t["exit"]), "close"]), 2), places=6)

    def test_compra_e_tieni(self):
        f = T.mercato(13)
        cfg = replace(V.cfg_classe(V.varianti()["BH"], "valuta"), slip=0.0, fee_long=0.0)
        r = E.simulate(f, cfg, start="2005-01-03")
        e = r["equity_close"]
        self.assertAlmostEqual(float(e.iloc[-1] / 10000), float(f["close"].iloc[-1] / f.loc["2005-01-03", "close"]), places=9)

    def test_dividendo_e_prestito(self):
        idx = pd.bdate_range("2000-01-03", "2001-12-31")
        f = pd.DataFrame({k: 100.0 for k in ("open", "high", "low", "close")}, index=idx)
        bh = replace(V.varianti()["BH"], fee_long=0.0, slip=0.0, dividendo=0.02)
        e = E.simulate(f, bh, start="2000-01-03")["equity_close"]
        anni = (idx[-1] - idx[0]).days / 365
        self.assertAlmostEqual(float(e.iloc[-1] / 10000 - 1), 0.02 * anni, places=4)

    def test_rs_filtra(self):
        f = T.mercato(14, effetto=True)
        rif = f["close"] * 1.0                             # stesso prezzo: forza relativa sempre 0 → nessun ingresso
        r = E.simulate(f, V.cfg_classe(V.varianti()["RS"], "indice"), start="2000-01-01", rif=rif)
        self.assertEqual(len(r["trades"]), 0)
        self.assertIsNone(r["open"])
        with self.assertRaises(ValueError):
            E.simulate(f, V.cfg_classe(V.varianti()["RS"], "indice"), start="2000-01-01")

    def test_pressione_volume(self):
        idx = pd.bdate_range("2000-01-03", periods=400)
        c = 100 + np.arange(400) * 0.1
        c[::3] -= 0.5                                      # qualche seduta in calo: z-score finito
        f = pd.DataFrame(dict(close=c, volume=np.linspace(1000.0, 3000.0, 400)), index=idx)
        vp = E.pressione_volume(f)
        self.assertTrue(np.isfinite(vp.iloc[-1]))
        self.assertTrue(vp.iloc[:13].isna().all())


class TestStatistica(unittest.TestCase):
    def test_holm(self):
        h = S.holm({"a": 0.01, "b": 0.02, "c": 0.5})
        self.assertAlmostEqual(h["a"], 0.03)
        self.assertAlmostEqual(h["b"], 0.04)
        self.assertAlmostEqual(h["c"], 0.5)
        self.assertEqual(V.M_HOLM, 8)

    def test_bootstrap_uguali(self):
        e = T.mercato(20)["close"]
        b = S.bootstrap_delta(e, e, B=200)
        self.assertEqual(b["delta"], 0.0)
        self.assertGreater(b["p"], 0.9)

    def test_placebo_nullo(self):
        """Sui mercati senza effetto il p del placebo non si concentra sotto 0,05 (uniforme a meno del rumore)."""
        ps = []
        for k in range(12):
            dd = {f"a{j}": T.mercato(300 + 10 * k + j) for j in range(3)}
            rr = {a: E.simulate(f, V.cfg_classe(V.BASE, "valuta"), start="2010-01-01") for a, f in dd.items()}
            ps.append(S.placebo(rr, 0.001, B=200)["p"])
        self.assertLessEqual(sum(p <= 0.05 for p in ps), 3)

    def test_senza_migliori(self):
        f = T.mercato(21, effetto=True)
        r = E.simulate(f, V.cfg_classe(V.BASE, "valuta"), start="2000-01-01")
        tr = r["trades"]
        e0 = S.misure(S.paniere({"x": r["equity_close"]}))
        e1 = S.misure(S.senza_migliori({"x": r["equity_close"]}, {"x": tr}, 3))
        self.assertLess(e1["finale"], e0["finale"])


class TestPipeline(unittest.TestCase):
    def test_senza_effetto_tutto_respinto(self):
        for seme in (100, 500):
            dati, rif = T.dati(effetto=False, seme0=seme, n_per_classe={"indice": 4, "valuta": 4, "azione": 4})
            dati = {cl: {a: (RUN.prepara(f), d) for a, (f, d) in aa.items()} for cl, aa in dati.items()}
            out = RUN.pipeline(dati, rif, B_boot=200, B_plac=100, log=lambda s: None)
            v = out["verdetti"]
            self.assertEqual(int(v["passa"].sum()), 0)
            self.assertEqual(len(v), V.M_HOLM)
            self.assertFalse(bool(v.loc[v["test"] == "P·settore", "eseguito"].iloc[0]))   # classe assente: p = 1, nel conto

    def test_guardia(self):
        err = RUN.guardia()
        self.assertTrue(isinstance(err, list))
        if RUN.RIS.exists() and any(RUN.RIS.iterdir()):
            self.assertTrue(any("esistono già" in e for e in err))


if __name__ == "__main__":
    unittest.main(verbosity=1)
