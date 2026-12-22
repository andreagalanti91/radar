import types, unittest
import numpy as np, pandas as pd
import tn as N


class Rot(unittest.TestCase):
    def setUp(s): s.ix = pd.date_range("2020-01-01", "2020-12-31")

    def test_quota_dal_venerdi_e_liquidita(s):
        P = pd.DataFrame({"btc": 100.0, "oro": 100.0}, s.ix); P.loc["2020-06-03":, "btc"] = 200.0  # sale di mercoledì 03/06
        q = N.quote_rot(P, (8,)); s.assertEqual(q.loc["2020-06-04", "btc"], 1.0); s.assertEqual(q.loc["2020-05-28"].sum(), 0.0)
        e, _, _ = N.conto_rot(P, q, "2020-03-01", "2020-12-31"); s.assertLess(e.iloc[-1], 1.0); s.assertGreater(e.iloc[-1], 0.99)  # il salto è già passato: paga solo i costi

    def test_niente_futuro(s):
        rg = np.random.default_rng(1); P = pd.DataFrame(np.exp(np.cumsum(rg.normal(0, .02, (len(s.ix), 2)), 0)), s.ix, ["btc", "oro"]); Z = P.copy(); Z.loc["2020-09-03":] *= 3
        a, b = (N.quote_rot(x, (4, 8, 12), 0.4)[:"2020-09-03"] for x in (P, Z)); pd.testing.assert_frame_equal(a, b)

    def test_tetto(s):
        P = pd.DataFrame({"btc": 100 * 1.02 ** np.arange(366) * (1 + .1 * (np.arange(366) // 7 % 2)), "oro": 100.0}, s.ix); s.assertLess(N.quote_rot(P, (8,), 0.2).btc.iloc[-1], 0.5)


class Opz(unittest.TestCase):
    P = dict(tipo="P", k1=90.0, k2=80.0, largo=10.0, netto=2.0, g=pd.Timestamp("2024-01-01"), sc=pd.Timestamp("2024-01-05"))

    def _p(s, fin):
        sup = types.SimpleNamespace(prezzo=lambda *a, **k: (float("nan"), "")); ix = pd.date_range("2024-01-01", "2024-01-05"); return N.percorso([s.P], pd.Series(100.0, ix), pd.Series(fin, ix), sup)

    def test_esiti(s):
        s.assertAlmostEqual(s._p(100.0)["esito"], 2 / 8); s.assertAlmostEqual(s._p(50.0)["esito"], (2 - 10 - 0.0002 * 50 * 2) / 8)
        e, r = N.conto_opz([s._p(50.0), s._p(100.0)], pd.date_range("2024-01-01", "2024-01-10")); s.assertEqual(len(r), 1); s.assertAlmostEqual(e.iloc[-1], 1 - .1 * 1.0025, 4)


class Sbl(unittest.TestCase):
    def setUp(s):
        ix = pd.date_range("2024-01-01", periods=90); s.ix = ix; c = pd.DataFrame({"AUSDT": np.linspace(100, 50, 90), "BUSDT": 100.0}, ix)
        s.M = dict(open=c, high=c.copy(), close=c, f=c * 0, vm=c * 0 + 20e6); s.b = pd.DataFrame({"open": 100.0, "close": 100.0, "funding": 0.0}, ix); s.ev = pd.DataFrame({"serie": ["AUSDT"], "data": [ix[50]], "q": [.1]})

    def test_short_guadagna(s):
        e, es = N.short_sblocchi(s.ev, s.M, s.b, "2024-01-01", "2024-03-30"); a = s.M["open"].AUSDT; px = a.iloc[50] / a.iloc[20]; att = .25 * (1 - px - .0015 * (1 + px))
        s.assertEqual((es[0]["entra"], es[0]["esce"]), (s.ix[20], s.ix[50])); s.assertAlmostEqual(e.iloc[-1] - 1, att, 9); s.assertAlmostEqual(es[0]["peso"], att, 9)

    def test_stop_e_volume(s):
        s.M["high"].iloc[30, 0] = 1000.0; e, es = N.short_sblocchi(s.ev, s.M, s.b, "2024-01-01", "2024-03-30"); s.assertEqual(es[0]["motivo"], "stop"); s.assertAlmostEqual(e.iloc[-1] - 1, -.25 * (.3 + .0015 * 2.3), 9)
        s.M["vm"][:] = 1e6; s.assertEqual(N.short_sblocchi(s.ev, s.M, s.b, "2024-01-01", "2024-03-30")[1], [])

    def test_copertura(s):
        s.b[["open", "close"]] = s.M["open"][["AUSDT"]].to_numpy().repeat(2, 1); e, _ = N.short_sblocchi(s.ev, s.M, s.b, "2024-01-01", "2024-03-30", coperta=True); s.assertLess(abs(e.iloc[-1] - 1), .0015)

    def test_soglia(s):
        sb = pd.DataFrame({"progetto": ["a"] * 3, "data": ["2024-01-01"] * 3, "categoria": ["insiders", "privateSale", "noncirculating"], "token": [3.0, 3.0, 90.0], "circolante": [100.0] * 3})
        x = N.eventi(sb, pd.DataFrame({"progetto": ["a"], "serie": ["AUSDT"]})); s.assertAlmostEqual(x.q.iloc[0], .06)


if __name__ == "__main__": unittest.main()
