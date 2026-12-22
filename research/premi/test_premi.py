"""premi · test sintetici (unittest). python3 -I research/premi/test_premi.py"""
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1]))
import pr_carry as K  # noqa: E402
import pr_dca as D  # noqa: E402
import pr_ls as L  # noqa: E402
import pr_pannelli as PP  # noqa: E402
import pr_run as R  # noqa: E402
import pr_sintetico as SI  # noqa: E402
import pr_stat as T  # noqa: E402

SENZA = dict(comm_spot=0.0, comm_perp=0.0, slip=0.0)


def ore_piatte(giorni=70, f=0.0001, prezzo=None):
    idx = pd.date_range("2020-02-03", periods=24 * giorni, freq="h"); p = np.full(len(idx), 100.0) if prezzo is None else prezzo
    F = np.full(len(idx), np.nan); F[::8] = f
    return pd.DataFrame(dict(so=p, sc=p, po=p, ph=p, pc=p, mh=p, f=F), idx)


def lun(h): return h.index[(h.index.day_of_week == 0) & (h.index.hour == 0)]


RF0 = pd.Series(0.0, pd.date_range("2019-12-01", "2027-01-01"))


class Carry(unittest.TestCase):
    def corri(self, h, p, rf=RF0, st=None):
        l = lun(h); return K.simula(h, rf, np.ones(len(l), int) if st is None else st, l, p)

    def test_funding_incassato(self):
        h = ore_piatte(14); r = self.corri(h, replace(K.P(), **SENZA))
        n = 14 * 3 - 1                                       # il pagamento delle 00:00 del primo giorno è prima dell'ingresso
        self.assertAlmostEqual(r["eq"].iloc[-1], 1 + 0.75 * n * 0.0001, places=9)

    def test_funding_negativo_si_paga(self):
        self.assertLess(self.corri(ore_piatte(14, -0.0001), replace(K.P(), **SENZA))["eq"].iloc[-1], 1)

    def test_costi_ingresso_uscita(self):
        h = ore_piatte(21, 0.0); st = np.array([1, 0, 0]); r = self.corri(h, K.P(), st=st)
        self.assertAlmostEqual(1 - r["eq"].iloc[-1], 0.75 * 2 * (0.0015 + 0.001), places=5)

    def test_liquidita_se_fermo(self):
        rf = RF0 + 0.05; h = ore_piatte(21); r = self.corri(h, K.P(), rf, np.zeros(3, int))
        self.assertAlmostEqual(r["eq"].iloc[-1], r["conf"].iloc[-1], places=12); self.assertAlmostEqual(r["eq"].iloc[-1], (1 + .05 / 365) ** 21, places=9)

    def test_neutrale_al_prezzo_con_ricariche(self):
        n = 24 * 140
        for fin in (4.0, 0.25):
            p = 100 * np.exp(np.linspace(0, np.log(fin), n)); r = self.corri(ore_piatte(140, 0.0, p), replace(K.P(), **SENZA))
            self.assertAlmostEqual(r["eq"].iloc[-1], 1.0, places=6); self.assertEqual(r["liquidazioni"], 0)
            self.assertGreater(r["ricariche"] if fin > 1 else r["riduzioni"], 2)

    def test_liquidazione_su_salto(self):
        p = np.full(24 * 14, 100.0); p[24 * 3 + 5:] = 150.0
        r = self.corri(ore_piatte(14, 0.0, p), replace(K.P(), **SENZA))
        self.assertEqual(r["liquidazioni"], 1)
        self.assertAlmostEqual(r["eq"].iloc[-1], 0.75 * 1.5, places=6)   # margine perso, spot guadagnato

    def test_base_conta(self):
        h = ore_piatte(14, 0.0); h.loc[h.index[24 * 10:], ["po", "ph", "pc", "mh"]] = 102.0
        self.assertAlmostEqual(self.corri(h, replace(K.P(), **SENZA))["eq"].iloc[-1], 1 - 0.75 * 0.02, places=6)

    def test_nessuno_sguardo_al_futuro(self):
        h = SI.ore(3, 0.08, a="2021-06-30"); l = h.index[(h.index.day_of_week == 0) & (h.index.hour == 0) & (h.index >= "2020-02-03")]
        rf = RF0 + 0.03; T0 = l[40]; g = h.copy(); g.loc[g.index > T0, "f"] = 0.01; g.loc[g.index > T0, ["so", "sc", "po", "ph", "pc", "mh"]] *= 3
        a, b = K.segnale(h["f"], rf, l, K.P()), K.segnale(g["f"], rf, l, K.P())
        np.testing.assert_array_equal(a[:41], b[:41]); self.assertTrue((a[41:] != b[41:]).any())
        x, y = (K.simula(q, rf, s, l, K.P())["eq"] for q, s in ((h, a), (g, b)))
        pd.testing.assert_series_equal(x[:T0], y[:T0])

    def test_isteresi(self):
        h = ore_piatte(140, 0.0001); l = lun(h)[5:]
        self.assertTrue((K.segnale(h["f"], RF0, l, K.P())[:] == 1).all())
        self.assertTrue((K.segnale(h["f"], RF0 + 0.075, l, K.P()) == 0).all())     # 0,75·10,95% = 8,2% < 7,5% + 1,5

    def test_placebo_stessi_giri(self):
        g = np.random.default_rng(0); st = np.r_[np.ones(10), np.zeros(20), np.ones(5), np.zeros(15)].astype(int); x = np.where(st == 1, .01, -.01)
        oss, pl = K.placebo_cicli(x, 0.0, st, 500, g); self.assertAlmostEqual(oss, .15 / 50); self.assertLess((pl >= oss).mean(), .05)


def mini(T_=230, N=30, seme=0):
    pn, b = SI.universo(seme, N=N, da="2020-01-01", a=str((pd.Timestamp("2020-01-01") + pd.Timedelta(days=T_ - 1)).date()))
    return pn, b


class LongShort(unittest.TestCase):
    def setUp(self):
        self.pn, self.b = SI.universo(1, N=80, a="2021-12-31"); self.S = L.settimane(self.pn); self.u = L.U(); self.amm = L.ammesse(self.S, self.u)
        self.seg = L.segnali(self.pn)

    def W(self, s="P2"): return L.matrice_pesi(self.seg[s].reindex(self.S["sab"]).to_numpy(float), self.S, self.amm, self.u)

    def test_pesi(self):
        g = np.random.default_rng(0); w = L.pesi(np.arange(40.0), np.ones(40, bool), g.uniform(.01, .2, 40), self.u)
        self.assertAlmostEqual(w[w > 0].sum(), .5); self.assertAlmostEqual(w[w < 0].sum(), -.5); self.assertEqual((w > 0).sum(), 8)
        self.assertTrue((np.flatnonzero(w > 0) >= 32).all()); self.assertTrue((np.flatnonzero(w < 0) < 8).all()); self.assertLessEqual(np.abs(w).max(), .5 * 2 / 8 + 1e-9)
        self.assertEqual(np.abs(L.pesi(np.arange(40.0), np.arange(40) < 19, np.ones(40), self.u)).sum(), 0)

    def test_segno_P2_P3(self):
        W = self.W("P2"); f7 = self.pn["f"].rolling(7).mean().reindex(self.S["sab"]).to_numpy(); k = np.flatnonzero(np.abs(W).sum(1))[5]
        self.assertLess(f7[k][W[k] > 0].max(), f7[k][W[k] < 0].min())
        W = self.W("P3"); z = L.pf14z(self.pn).rolling(3, min_periods=2).mean().reindex(self.S["sab"]).to_numpy(); k = np.flatnonzero(np.abs(W).sum(1))[5]
        self.assertGreater(z[k][W[k] > 0].min(), z[k][W[k] < 0].max())

    def test_nessuno_sguardo_al_futuro(self):
        k = 80; t = self.S["lun"][k]; g = np.random.default_rng(5); pn2 = {}
        for c, x in self.pn.items():
            y = x.copy(); m = y.index >= t - pd.Timedelta(days=1)                        # da domenica in poi cambia tutto
            y[m] = y[m] * g.uniform(.5, 1.5, y[m].shape); pn2[c] = y
        S2 = L.settimane(pn2); seg2 = L.segnali(pn2); a2 = L.ammesse(S2, self.u)
        for s in ("P2", "P3", "MOM14"):
            W2 = L.matrice_pesi(seg2[s].reindex(S2["sab"]).to_numpy(float), S2, a2, self.u); W = self.W(s)
            np.testing.assert_allclose(W2[:k + 1], W[:k + 1]); self.assertFalse(np.allclose(W2[k + 1:k + 4], W[k + 1:k + 4]))

    def test_delisting(self):
        pn = {c: x.copy() for c, x in self.pn.items()}; k = 60; t = self.S["lun"][k]; col = self.S["serie"][3]
        for c in pn: pn[c].loc[t + pd.Timedelta(days=3):, col] = np.nan
        for c in ("open", "close"): pn[c].loc[t:t + pd.Timedelta(days=2), col] = 10.0
        pn["close"].loc[t + pd.Timedelta(days=2), col] = 1.0
        S = L.settimane(pn); self.assertAlmostEqual(S["R"][k, 3], -0.9); self.assertTrue(S["DEL"][k, 3]); self.assertTrue(np.isnan(S["R"][k + 1, 3]))
        W = np.zeros_like(S["R"]); W[k, 3] = -.1; r = L.corri(W, S)
        self.assertAlmostEqual(r["prezzo"].iloc[k], .09); self.assertAlmostEqual(r["rot"].iloc[k + 1], 0.0)
        self.assertGreater(r["costi"].iloc[k], .1 * .0005 + .01 * .01)

    def test_moneta_sparita_domenica_non_si_compra(self):
        pn = {c: x.copy() for c, x in self.pn.items()}; k = 60; t = self.S["lun"][k]; W = self.W("P3"); j = int(np.flatnonzero(W[k])[0])
        for c in pn: pn[c].iloc[pn[c].index >= t, j] = np.nan
        S = L.settimane(pn); W2 = L.matrice_pesi(L.segnali(pn)["P3"].reindex(S["sab"]).to_numpy(float), S, L.ammesse(S, self.u), self.u)
        self.assertEqual(W2[k, j], 0); a = np.arange(W.shape[1]) != j; np.testing.assert_allclose(W2[k, a], W[k, a])

    def test_funding_long_paga(self):
        S = dict(self.S); W = np.zeros_like(S["R"]); k = 50; j = int(np.flatnonzero(np.isfinite(S["R"][k]))[0]); W[k, j] = .5; S["FU"] = np.zeros_like(S["FU"]); S["FU"][k, j] = .01
        self.assertAlmostEqual(L.corri(W, S)["funding"].iloc[k], -.005)

    def test_costi_e_deriva(self):
        S = dict(self.S); n = S["R"].shape; S["R"] = np.zeros(n); S["FU"] = np.zeros(n); S["DEL"] = np.zeros(n, bool); S["liq"] = np.full(n, 5e7); S["R"][0, 0] = .1
        W = np.zeros(n); W[:, 0] = .5; W[:, 1] = -.5; r = L.corri(W, S)
        self.assertAlmostEqual(r["costi"].iloc[0], .0015); v = 1 + .05 - .0015
        self.assertAlmostEqual(r["rot"].iloc[1], abs(.5 - .55 / v) + abs(-.5 + .5 / v)); self.assertAlmostEqual(L.corri(W, S, 2)["costi"].iloc[0], .003)

    def test_equity_giornaliera_coerente(self):
        W = self.W("P2"); sel = L.attive(W); r = L.corri(W, self.S); e, mn = L.giornaliera(W[sel], R._taglia(self.S, sel), self.pn, r["costi"][sel])
        # stesse quantità, stesso funding: dall'ultima chiusura della settimana all'apertura dopo cambia solo il prezzo (qui uguali)
        self.assertAlmostEqual(float(e.iloc[-1] / (1 + r["netto"][sel]).prod()), 1, places=3); self.assertTrue((mn.to_numpy() <= e.to_numpy() + .02).all())

    def test_placebo_pari_rotazione(self):
        W = self.W("P3"); sel = L.attive(W); rot = L.corri(W, self.S)["rot"][sel].mean(); rho = L.tara_rho(rot, self.S, self.amm, self.u, sel)
        x = [L.corri(L.matrice_pesi(L.punteggi_casuali(*W.shape, rho, np.random.default_rng(50 + z)), self.S, self.amm, self.u), self.S)["rot"][sel].mean() for z in range(5)]
        self.assertLess(abs(np.mean(x) / rot - 1), .06)

    def test_fasce(self):
        np.testing.assert_allclose(L.slip(np.array([2e8, 5e7, 6e6, np.nan])), [.0005, .001, .002, .002])

    def test_flusso_come_radar(self):
        from radar.features import _z
        p = pd.read_csv(HERE.parents[1] / "data" / "perp.csv", index_col=0, parse_dates=True); p = p[p["source"] == "binance"].dropna()
        d = 2 * p["taker_buy_volume"] - p["volume"]; v = _z(d.rolling(14).sum() / p["volume"].rolling(14).sum(), 180)
        pn = dict(quote_volume=p[["quote_volume"]].set_axis(["x"], axis=1), tbs=(p["taker_buy_volume"] / p["volume"]).to_frame("x"))
        q = pd.concat([v, L.pf14z(pn)["x"]], axis=1).dropna(); self.assertGreater(q.corr().iloc[0, 1], .998)


class Statistica(unittest.TestCase):
    def test_t(self):
        self.assertAlmostEqual(T.t_sf(2.228, 10), .025, places=4); self.assertAlmostEqual(T.t_ppf(.95, 30), 1.6973, places=3); self.assertAlmostEqual(T.t_sf(-1, 5) + T.t_sf(1, 5), 1)

    def test_holm(self):
        c, k = T.holm(dict(a=.01, b=.02, c=.03, d=.5)); self.assertAlmostEqual(c["a"], .04); self.assertAlmostEqual(c["b"], .06); self.assertAlmostEqual(c["c"], .06); self.assertTrue(k["a"] and not k["b"])

    def test_alfa(self):
        g = np.random.default_rng(1); ix = pd.date_range("2020-01-06", periods=400, freq="W-MON"); F = pd.DataFrame({"m": g.normal(0, .05, 400)}, ix)
        y = .002 + .5 * F["m"] + g.normal(0, .01, 400); r = T.alfa(y, F, 8); self.assertAlmostEqual(r["beta"][0], .5, places=1)
        self.assertLess(abs(r["alfa"] - .2 * T.ANNO), 3 * r["es"]); self.assertLess(r["p"], .01); self.assertLess(abs(r["es"] / (100 * T.ANNO * .01 / 20) - 1), .35)

    def test_senza_mesi(self):
        y = pd.Series(0.0, pd.date_range("2020-01-06", periods=60, freq="W-MON")); y["2020-05"] = 1.0; self.assertEqual(T.senza_mesi_migliori(y, 1).sum(), 0)


class Accumulo(unittest.TestCase):
    def w(self, p):
        ix = pd.date_range("2020-01-06", periods=len(p), freq="W-MON"); return pd.DataFrame(dict(open=p, dom=p, s40=100.0, s200=100.0), ix)

    def test_prezzo_fermo(self):
        for n in D.PIANI:
            r = D.piano(self.w(np.full(105, 100.0)), RF0, n); s = D.sintesi(r); self.assertEqual(s["versato"], 10400)
            self.assertAlmostEqual(s["multiplo"], 1 - .0015 * (.75 if n == "doppio200" else 1), places=3)

    def test_stesso_denaro(self):
        g = np.random.default_rng(2); p = 100 * np.exp(np.cumsum(g.normal(0, .08, 200))); v = [D.piano(self.w(p), RF0, n) for n in D.PIANI]
        for x in v[1:]: np.testing.assert_allclose(x["ver"], v[0]["ver"])
        self.assertGreaterEqual(min(x["cassa"] for x in v), -1e-9)

    def test_fermo_sotto_media(self):
        self.assertEqual(D.piano(self.w(np.full(50, 90.0)), RF0, "fermo40")["btc"], 0)

    def test_tir(self):
        k = np.arange(156, 0, -1); self.assertAlmostEqual(D.irr(156, float((100 * 1.1 ** (k * 7 / 365.25)).sum())), .1, places=6)


class Dati(unittest.TestCase):
    def test_tratti(self):
        v = pd.Series(1.0, pd.date_range("2020-01-01", periods=20)); v.iloc[5] = 0; self.assertEqual(PP.tratti(v).max(), 0); v.iloc[10:13] = 0; self.assertEqual(PP.tratti(v).max(), 1)

    def test_escluse_leggibile(self):
        e = R.escluse(); self.assertTrue({"BTCUSDT", "ETHUSDT", "USDCUSDT", "TSLAUSDT", "XAUUSDT", "BTCDOMUSDT"} <= e); self.assertFalse({"SOLUSDT", "TRXUSDT", "LUNAUSDT", "FTTUSDT"} & e)


class Cancello(unittest.TestCase):
    def test_rifiuti(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); g = lambda *a: subprocess.run(["git", "-C", str(t), "-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)
            g("init"); (t / "cache").mkdir()
            for f in R.FILE_FASE1: (t / f).write_text("x" if f != "MANIFEST.txt" else "")
            with self.assertRaisesRegex(SystemExit, "non è committato"): R.controlla(t)
            g("add", "-A"); g("commit", "-m", "x"); self.assertEqual(len(R.controlla(t)), 40)
            (t / "pr_ls.py").write_text("y")
            with self.assertRaisesRegex(SystemExit, "modificato"): R.controlla(t)
            g("checkout", "pr_ls.py"); (t / "risultati.txt").write_text("")
            with self.assertRaisesRegex(SystemExit, "esiste già"): R.controlla(t)
            (t / "risultati.txt").unlink(); (t / "MANIFEST.txt").write_text("0" * 64 + "  cache/alt_1d.csv.gz  1\n"); g("commit", "-am", "y")
            with self.assertRaisesRegex(SystemExit, "non corrisponde"): R.controlla(t)


class Verdetti(unittest.TestCase):
    def p1(self, S, P, ult, ok, liq=0):
        g = lambda t, s, c, k="alfa": {"S 2020–23": S, "P 2024–26": P, "ultime 104": ult, "tutto": (S + P) / 2}[c]
        a = pd.DataFrame([dict(test="P1a", serie="regola", **{y: 4 + P for y in ("2024", "2025", "2026")}), dict(test="P1a", serie="liquidità", **{y: 4 for y in ("2024", "2025", "2026")})])
        v = pd.DataFrame({"P 2024–26": [P] * 6}); return R.giudica("P1a", "regola", g, ok, dict(liquidazioni=liq), v, a)["verdetto"]

    def test_p1(self):
        self.assertEqual(self.p1(10, 3, 2, True), "passa"); self.assertIn("ipotesi", self.p1(10, 3, 2, False)); self.assertIn("ipotesi", self.p1(10, 3, 2, True, 1))
        self.assertIn("esaurito", self.p1(10, .5, 1, True)); self.assertIn("esaurito", self.p1(10, 2, -1, False)); self.assertEqual(self.p1(0, -1, -1, False), "respinta")


class Catena(unittest.TestCase):
    def test_effetto_forte_si_vede(self):
        pn, b = SI.universo(11, 0.0, 60.0); S = L.settimane(pn); _, r, amm, sel = R.portafoglio(L.segnali(pn)["P3"], S, L.U())
        x = T.alfa(r["lordo"][sel], L.fattori(S, amm, SI.btc_sett(b, S["lun"])), 8.0, B=400); self.assertLess(x["p"], .001); self.assertGreater(x["alfa"], 30)

    def test_esiti_su_dati_finti(self):
        with tempfile.TemporaryDirectory() as t:
            r = R.esiti(Path(t), SI.dati_finti(), n_placebo=20, B=200)
            self.assertEqual(set(r["verdetti"]), {"P1a", "P1b", "P2", "P3"})
            for f in R.RISULTATI[1:]: self.assertTrue((Path(t) / f).exists(), f)


if __name__ == "__main__":
    unittest.main(verbosity=1)
