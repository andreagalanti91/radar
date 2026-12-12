"""Test dello studio previsione_breve (python3 -I test_pb.py). Solo dati finti in memoria: nessun file reale, nessuna rete."""
import json
import math
import os
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pb_core as C  # noqa: E402
import pb_data as D  # noqa: E402

T0 = C._m(2023, 1, 1)


def small_hourly(n_days=80, seed=0, t0=T0):
    hb = C.synthetic_hourly(seed=seed, t0=t0, t_end=t0 + n_days * 1440)
    return hb


class Ingressi(unittest.TestCase):
    def test_sigma_come_radar_breve(self):
        hb = small_hourly(45, seed=1)
        F = C.features(hb)
        idx = pd.to_datetime(hb["t"], unit="m")
        i = len(hb["t"]) - 5
        t = idx[i]
        lr = np.log(pd.Series(hb["c"], index=idx)).diff()
        D0 = t.normalize()
        w = lr[(lr.index >= D0 - pd.Timedelta(days=30)) & (lr.index < D0)].dropna()
        self.assertGreaterEqual(len(w), 600)
        self.assertAlmostEqual(F["sig"][i], float(w.std(ddof=1)), places=12)

    def test_sigma_richiede_600_ore(self):
        hb = small_hourly(26, seed=2)            # al più 25 giorni pieni prima: < 600 ore
        F = C.features(hb)
        self.assertTrue(np.all(np.isnan(F["sig"][: 25 * 24])))

    def test_nessun_dato_futuro_negli_ingressi(self):
        hb = small_hourly(60, seed=3)
        F1 = C.features(hb)
        k = 40 * 24 + 7
        hb2 = {key: (v.copy() if isinstance(v, np.ndarray) else v) for key, v in hb.items()}
        for key in ("o", "h", "l", "c", "qv", "tbq", "oi", "fund"):
            hb2[key][k + 1:] = hb2[key][k + 1:] * 1.7
        F2 = C.features(hb2)
        a, b = F1["X"][: k + 1], F2["X"][: k + 1]
        self.assertTrue(np.array_equal(np.isnan(a), np.isnan(b)))
        self.assertTrue(np.allclose(np.nan_to_num(a), np.nan_to_num(b)))
        self.assertTrue(np.allclose(np.nan_to_num(F1["rho"][: k + 1]), np.nan_to_num(F2["rho"][: k + 1])))
        for H in C.HORIZONS_B:
            self.assertTrue(np.allclose(np.nan_to_num(F1["atr"][H][: k + 1]), np.nan_to_num(F2["atr"][H][: k + 1])))

    def test_definizioni_degli_ingressi(self):
        hb = small_hourly(40, seed=4)
        F = C.features(hb)
        i = 35 * 24 + 3
        c, s = hb["c"], F["sig"][i]
        self.assertAlmostEqual(F["X"][i, 0], math.log(c[i] / c[i - 1]) / s)
        self.assertAlmostEqual(F["X"][i, 1], math.log(c[i] / c[i - 4]) / (2 * s))
        self.assertAlmostEqual(F["X"][i, 2], math.log(c[i] / c[i - 24]) / (math.sqrt(24) * s))
        hh, ll = hb["h"][i - 23:i + 1].max(), hb["l"][i - 23:i + 1].min()
        self.assertAlmostEqual(F["X"][i, 3], (c[i] - ll) / (hh - ll))
        q, tb = hb["qv"][i - 3:i + 1].sum(), hb["tbq"][i - 3:i + 1].sum()
        self.assertAlmostEqual(F["X"][i, 4], (2 * tb - q) / q)
        self.assertAlmostEqual(F["X"][i, 5], math.log(hb["oi"][i] / hb["oi"][i - 4]))
        self.assertAlmostEqual(F["X"][i, 6], hb["fund"][i] * 1e4)
        lr = np.diff(np.log(c))[i - 24:i]
        self.assertAlmostEqual(F["rho"][i], math.sqrt(np.mean(lr ** 2)) / s)

    def test_atr_h_candele_da_H_ore(self):
        hb = small_hourly(40, seed=5)
        F = C.features(hb)
        i, H = 30 * 24, 4
        trs = []
        for k in range(14):
            j = i - k * H
            hh, ll, pc = hb["h"][j - H + 1:j + 1].max(), hb["l"][j - H + 1:j + 1].min(), hb["c"][j - H]
            trs.append(max(hh - ll, abs(hh - pc), abs(ll - pc)))
        self.assertAlmostEqual(F["atr"][H][i], float(np.mean(trs)))

    def test_ingressi_facoltativi_mancanti_non_tolgono_la_decisione(self):
        hb = small_hourly(40, seed=6)
        hb["oi"][:] = np.nan
        hb["fund"][:] = np.nan
        F = C.features(hb)
        self.assertGreater(F["core"].sum(), 0)
        self.assertTrue(np.all(np.isnan(F["X"][:, 5])))

    def test_griglia_incompleta_rifiutata(self):
        hb = small_hourly(5, seed=7)
        bad = {k: (np.delete(v, 10) if isinstance(v, np.ndarray) else v) for k, v in hb.items()}
        with self.assertRaises(ValueError):
            C.features(bad)


class Esiti(unittest.TestCase):
    def test_esito_e_filtro_atr_alla_decisione(self):
        hb = small_hourly(40, seed=8)
        F = C.features(hb)
        O = C.outcome(F, 4)
        i = 35 * 24
        r = math.log(hb["c"][i + 4] / hb["c"][i])
        self.assertAlmostEqual(O["ret"][i], r)
        self.assertEqual(O["y"][i], 1.0 if r > 0 else 0.0)
        self.assertEqual(bool(O["big"][i]), abs(hb["c"][i + 4] - hb["c"][i]) >= 0.25 * F["atr"][4][i])
        self.assertAlmostEqual(O["z"][i], r / (F["sig"][i] * 2))
        self.assertTrue(np.all(np.isnan(O["y"][-4:])))

    def test_pari_escluso(self):
        hb = small_hourly(40, seed=9)
        hb["c"][900] = hb["c"][899]
        F = C.features(hb)
        O = C.outcome(F, 1)
        self.assertTrue(np.isnan(O["y"][899]))
        self.assertFalse(O["big"][899])


class Logistica(unittest.TestCase):
    def test_recupera_i_coefficienti(self):
        rng = np.random.default_rng(0)
        X = rng.normal(0, 1, (60000, 3))
        b = np.array([0.2, 0.5, -0.3, 0.0])
        p = 1 / (1 + np.exp(-(b[0] + X @ b[1:])))
        y = (rng.random(60000) < p).astype(float)
        est = C.logit_fit(X, y, alpha=0.0)
        self.assertTrue(np.allclose(est, b, atol=0.04), est)

    def test_standardizzazione_clip_e_mancanti(self):
        X = np.array([[0.0, 1.0], [2.0, np.nan], [4.0, 3.0], [100.0, 5.0]])
        mu, sd = C.standardize_fit(X)
        Z = C.standardize_apply(X, mu, sd)
        self.assertEqual(Z[1, 1], 0.0)
        self.assertTrue(np.all(np.abs(Z) <= C.CLIP))
        mu2, sd2 = C.standardize_fit(np.full((5, 1), np.nan))
        self.assertEqual((mu2[0], sd2[0]), (0.0, 1.0))

    def test_ristima_senza_dati_futuri(self):
        hb = C.synthetic_hourly(seed=11, t0=C._m(2020, 6, 1), t_end=C._m(2021, 4, 1))
        F = C.features(hb)
        O = C.outcome(F, 4)
        T = C._m(2021, 2, 5)
        m1 = C.fit_until(F, O, T)
        hb2 = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in hb.items()}
        late = hb2["t"] + 60 > T                       # ore che chiudono dopo T
        for k in ("o", "h", "l", "c"):
            hb2[k][late] *= np.exp(np.random.default_rng(1).normal(0, 0.05, late.sum()))
        F2 = C.features(hb2)
        m2 = C.fit_until(F2, C.outcome(F2, 4), T)
        self.assertTrue(np.allclose(m1["b"], m2["b"]))
        self.assertEqual(m1["n"], m2["n"])
        # l'ultima riga di addestramento ha esito che chiude entro T
        tr = F["core"] & np.isfinite(O["y"]) & (F["tdec"] + 240 <= T)
        self.assertLessEqual(F["tdec"][tr].max() + 240, T)

    def test_walk_forward_previsioni_solo_dal_modello_della_settimana(self):
        hb = C.synthetic_hourly(seed=12, t0=C._m(2020, 6, 1), t_end=C._m(2021, 3, 1))
        F = C.features(hb)
        O = C.outcome(F, 1)
        wf = C.walk_forward_logit(F, O, t_from=C._m(2021, 1, 1), t_to=C._m(2021, 3, 1))
        T = C._m(2021, 1, 15)
        m = C.fit_until(F, O, T)
        rows = F["core"] & (F["tdec"] >= T) & (F["tdec"] < T + 7 * 1440)
        self.assertTrue(np.allclose(wf["p"][rows], C.predict_model(m, F["X"][rows])))
        self.assertTrue(np.all(np.isnan(wf["p"][F["tdec"] < C._m(2021, 1, 1)])))

    def test_direzioni(self):
        hb = C.synthetic_hourly(seed=13, t0=C._m(2020, 6, 1), t_end=C._m(2021, 3, 1))
        F = C.features(hb)
        O = C.outcome(F, 1)
        w1 = C.walk_forward_logit(F, O, t_from=C._m(2021, 1, 1), t_to=C._m(2021, 3, 1))
        w2 = C.walk_forward_logit(F, O, 365, t_from=C._m(2021, 1, 1), t_to=C._m(2021, 3, 1))
        d = C.directions(F, O, w1, w2)
        self.assertTrue(np.array_equal(d["C"], -d["MOM"]))
        m3 = d["M3"] != 0
        self.assertTrue(np.array_equal(d["M3"][m3], d["M1"][m3]))
        share = m3.sum() / (d["M1"] != 0).sum()
        self.assertTrue(0.2 < share < 0.4, share)


class Statistiche(unittest.TestCase):
    def test_holm(self):
        adj = C.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(adj["a"], 0.03)
        self.assertAlmostEqual(adj["c"], 0.06)
        self.assertAlmostEqual(adj["b"], 0.06)

    def test_wilson(self):
        lo, hi = C.wilson_p(0.5, 100)
        self.assertAlmostEqual(lo, 0.4038, places=3)
        self.assertAlmostEqual(hi, 0.5962, places=3)

    def test_n_indipendenti_e_placebo(self):
        hb = C.synthetic_hourly(seed=14, t0=C._m(2020, 6, 1), t_end=C._m(2022, 1, 1))
        F = C.features(hb)
        O = C.outcome(F, 4)
        mask = C.in_sample(F, O, C._m(2021, 1, 1), C._m(2022, 1, 1))
        rng = np.random.default_rng(3)
        d_rand = np.where(rng.random(len(F["c"])) < 0.5, 1.0, -1.0)
        st = C.precision_cell(d_rand, O, F, mask)
        self.assertAlmostEqual(st["n_ind"], st["n"] / 4)
        self.assertLess(abs(st["prec"] - 0.5), 0.03)
        self.assertGreater(st["placebo_p"], 0.01)
        oracle = np.where(O["y"] == 1, 1.0, -1.0)            # conosce il futuro: placebo deve essere minimo
        st2 = C.precision_cell(oracle, O, F, mask)
        self.assertEqual(st2["prec"], 1.0)
        self.assertLess(st2["placebo_p"], 0.01)
        self.assertLess(st2["p"], 0.001)

    def test_senza_settimane_migliori(self):
        vals = np.array([1, 1, 1, 1, 0, 0, 1, 0], float)
        weeks = np.array([0, 0, 1, 1, 2, 2, 3, 3])
        self.assertAlmostEqual(C.without_top_weeks(vals, weeks, 0.5, k=2), 0.25)

    def test_tolleranza_delle_fasce(self):
        self.assertAlmostEqual(C.band_tolerance(10000), 0.03)
        self.assertAlmostEqual(C.band_tolerance(100), 3.0 * 0.05)
        br = {"bss": 0.001, "fasce": [{"n_ind": 5000, "prevista": 0.55, "osservata": 0.50},
                                      {"n_ind": 50, "prevista": 0.70, "osservata": 0.40}]}
        self.assertFalse(C.calibration_ok(br))
        br["fasce"][0]["osservata"] = 0.53
        self.assertTrue(C.calibration_ok(br))
        br["bss"] = -0.0001
        self.assertFalse(C.calibration_ok(br))

    def test_criterio_assoluto(self):
        st = {"n_ind": 400, "prec": 0.54, "senza3": 0.535, "placebo_p": 0.01}
        self.assertTrue(C.direction_pass(st, 0.01))
        self.assertFalse(C.direction_pass(dict(st, n_ind=299), 0.01))
        self.assertFalse(C.direction_pass(dict(st, senza3=0.52), 0.01))
        self.assertFalse(C.direction_pass(dict(st, placebo_p=0.2), 0.01))
        self.assertFalse(C.direction_pass(st, 0.06))


class Cono(unittest.TestCase):
    def test_quantili_per_regime(self):
        rng = np.random.default_rng(0)
        rho = rng.uniform(0, 3, 30000)
        z = rng.normal(0, 1, 30000) * (0.5 + rho / 2)
        m = C.cone_fit(z, rho)
        self.assertTrue(np.allclose(m["cuts"], [1, 2], atol=0.05))
        q, reg = C.cone_apply(m, np.array([0.5, 1.5, 2.5]))
        self.assertEqual(reg.tolist(), [0, 1, 2])
        self.assertLess(q[0, 2], q[1, 2])
        self.assertLess(q[1, 2], q[2, 2])
        m1 = C.cone_fit(z, None)
        q1, reg1 = C.cone_apply(m1, np.array([0.5, 2.5]))
        self.assertTrue(np.array_equal(q1[0], q1[1]))

    def test_criterio_del_cono(self):
        cc = {"n_ind": 400, "dentro": 0.80, "sotto10": 0.10, "sopra90": 0.10,
              "regimi": [{"n_ind": 150, "dentro": 0.80}, {"n_ind": 150, "dentro": 0.73}, {"n_ind": 50, "dentro": 0.5}]}
        self.assertTrue(C.cone_ok(cc, False))
        self.assertFalse(C.cone_ok(cc, True))
        self.assertFalse(C.cone_ok(dict(cc, sotto10=0.14, sopra90=0.06), False))
        self.assertFalse(C.cone_ok(dict(cc, n_ind=299), False))


class Conto(unittest.TestCase):
    def test_commissioni_e_funding(self):
        n = 30
        t = C._m(2024, 1, 1) + 60 * np.arange(n)
        c = np.linspace(100, 129, n)
        F = {"tdec": t + 60, "c": c, "atr": {4: np.full(n, 2.0)}}
        O = {"H": 4, "ret": np.r_[np.log(c[4:] / c[:-4]), [np.nan] * 4]}
        d = np.ones(n)
        mask = np.zeros(n, bool)
        mask[7] = True                      # tdec = 8:00 (allineata a 4 h), uscita 12:00
        mask[3] = True                      # tdec = 4:00, uscita 8:00: paga il funding delle 8:00
        f_t = np.array([C._m(2024, 1, 1) + 480])
        f_r = np.array([0.001])
        tr = C.trades(d, F, O, mask, fee=0.0005, f_t=f_t, f_rate=f_r)
        self.assertEqual(tr["idx"].tolist(), [3, 7])
        e, x = c[3], c[7]
        self.assertAlmostEqual(tr["net"][0], (x / e - 1) - 0.0005 * (1 + x / e) - 0.001)
        e, x = c[7], c[11]
        self.assertAlmostEqual(tr["net"][1], (x / e - 1) - 0.0005 * (1 + x / e))
        self.assertAlmostEqual(tr["r_gross"][1], (x - e) / 2.0)
        tr_s = C.trades(-d, F, O, mask, fee=0.0, f_t=f_t, f_rate=f_r)
        self.assertAlmostEqual(tr_s["net"][0], -(c[7] / c[3] - 1) + 0.001)

    def test_equity_dd(self):
        tr = {"net": np.array([0.1, -0.5, 0.2]), "texit": C._m(2024, 1, 2) + 1440 * np.arange(3),
              "r_gross": np.zeros(3), "r_net": np.zeros(3)}
        t = C._m(2024, 1, 1) + 60 * np.arange(24 * 5)
        F = {"tdec": t + 60, "c": np.full(len(t), 100.0)}
        e = C.equity(tr, F, C._m(2024, 1, 1), C._m(2024, 1, 6))
        self.assertAlmostEqual(e["finale"], 10000 * 1.1 * 0.5 * 1.2)
        self.assertAlmostEqual(e["dd"], -0.5)
        self.assertEqual(e["trade"], 3)
        self.assertAlmostEqual(e["wr"], 2 / 3)


class Esportazione(unittest.TestCase):
    def test_json_e_uso_dal_vivo_riproducono_la_ricerca(self):
        hb = C.synthetic_hourly(seed=21, t0=C._m(2020, 6, 1), t_end=C._m(2021, 2, 1))
        F = C.features(hb)
        O = C.outcome(F, 1)
        m = C.fit_until(F, O, C._m(2021, 1, 1))
        Oz = C.outcome(F, 4)
        mc = C.cone_fit_until(F, Oz, C._m(2021, 1, 1), True)
        doc = json.loads(C.model_json({"BTC": {"1h": C.export_direction(m, "M3")}},
                                      {"BTC": {"4h": C.export_cone(mc, "B2")}}, {"studio": "x"}))
        spec = doc["direzione"]["BTC"]["1h"]
        self.assertEqual(doc["ingressi"], C.FEATURES)
        rows = np.flatnonzero(F["core"])[-200:]
        X = F["X"][rows].copy()
        X[::7, 5] = np.nan                                        # ingressi mancanti
        ref = C.predict_model(m, X)
        live = [C.apply_direction(spec, {f: (None if not np.isfinite(v) else float(v)) for f, v in zip(C.FEATURES, x)})
                for x in X]
        self.assertTrue(np.allclose(ref, live, atol=1e-12))
        self.assertAlmostEqual(spec["soglia_fiducia"], m["tau"])
        cs = doc["cono"]["BTC"]["4h"]
        i = rows[-1]
        q, reg = C.cone_apply(mc, F["rho"][[i]])
        out = C.apply_cone(cs, float(F["c"][i]), float(F["sig"][i]), float(F["rho"][i]), 4)
        self.assertEqual(out["regime"], int(reg[0]))
        self.assertAlmostEqual(out["p90"], F["c"][i] * math.exp(q[0, 2] * F["sig"][i] * 2))
        self.assertIsNone(C.apply_cone(cs, 100.0, 0.01, None, 4))

    def test_parti_respinte_sono_null(self):
        doc = json.loads(C.model_json({"BTC": {"1h": C.export_direction(None, None)}},
                                      {"BTC": {"1h": C.export_cone(None, None)}}, {}))
        self.assertIsNone(doc["direzione"]["BTC"]["1h"])
        self.assertIsNone(C.apply_direction(None, {}))
        self.assertEqual(C.export_direction(None, "C")["regola"], "contrarian")


class Dati(unittest.TestCase):
    def test_ore_da_5m(self):
        t0 = C._m(2024, 3, 1)
        t5 = t0 + 5 * np.arange(36)                               # 3 ore
        z = {"t": t5, "o": np.arange(36.0) + 100, "h": np.arange(36.0) + 101, "l": np.arange(36.0) + 99,
             "c": np.arange(36.0) + 100.5, "qv": np.ones(36), "tbq": np.full(36, 0.25), "oi": np.arange(36.0) + 1}
        z["oi"][23] = np.nan                                      # OI mancante alla fine della 2ª ora
        keep = np.ones(36, bool)
        keep[30] = False                                          # 3ª ora incompleta
        z = {k: v[keep] for k, v in z.items()}
        hb = D.hourly_from_5m(z, t0, t0 + 180)
        self.assertEqual(hb["t"].tolist(), [t0, t0 + 60, t0 + 120])
        self.assertEqual((hb["o"][0], hb["h"][0], hb["l"][0], hb["c"][0]), (100.0, 112.0, 99.0, 111.5))
        self.assertEqual(hb["qv"][0], 12.0)
        self.assertEqual(hb["tbq"][0], 3.0)
        self.assertEqual(hb["oi"][0], 12.0)
        self.assertTrue(np.isnan(hb["oi"][1]))
        self.assertTrue(np.isnan(hb["c"][2]) and np.isnan(hb["oi"][2]))
        self.assertEqual(hb["n5"].tolist(), [12, 12, 11])

    def test_funding_pagato_entro_la_fine_dell_ora(self):
        t = C._m(2024, 3, 1) + 60 * np.arange(10)                 # ore 00..09
        f_t = np.array([C._m(2024, 3, 1), C._m(2024, 3, 1) + 480])
        f_r = np.array([1e-4, 2e-4])
        fu = D.attach_funding({"t": t}, f_t, f_r)
        self.assertEqual(fu[0], 1e-4)                             # ora 00-01: pagamento delle 00
        self.assertEqual(fu[6], 1e-4)                             # ora 06-07
        self.assertEqual(fu[7], 2e-4)                             # ora 07-08: chiude alle 08, pagamento delle 08 noto
        fu2 = D.attach_funding({"t": t - 120}, f_t, f_r)
        self.assertTrue(np.isnan(fu2[0]))                         # ora 22-23 del giorno prima: nessun pagamento
        self.assertEqual(fu2[1], 1e-4)                            # ora 23-00: chiude alle 00, pagamento delle 00


class Integrazione(unittest.TestCase):
    """Una passeggiata aleatoria sull'intera griglia 2020 -> 11/2026 attraverso tutta la pipeline (circa 15 s)."""

    @classmethod
    def setUpClass(cls):
        import pb_run as R
        cls.R = R
        res = R.run_asset(C.synthetic_hourly(seed=31), placebo=False)
        cls.results = {"BTC": res, "ETH": res}

    def test_holm_m_28(self):
        adj = self.R.holm_family(self.results)
        self.assertEqual(adj["sviluppo"]["_m"], 28)
        self.assertEqual(adj["prova"]["_m"], 28)

    def test_rumore_non_passa_e_cono_calibrato(self):
        adj = self.R.holm_family(self.results)
        vr = self.R.verdicts(self.results, adj)
        scelte = [r["passa"] for r in vr if r["regola"] == "SCELTA"]
        self.assertEqual(scelte, ["nessuna"] * 4)
        coni = [r["passa"] for r in vr if r["regola"] == "CONO"]
        self.assertTrue(all(c in ("B1", "B2") for c in coni), coni)

    def test_conto_descrittivo(self):
        e = self.results["BTC"]["E"][4][("M1", "prova")]
        self.assertGreater(e["trade"], 3000)
        self.assertLess(e["r_netto"], e["r_lordo"])          # i costi tolgono sempre qualcosa
        self.assertLessEqual(e["dd"], 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
