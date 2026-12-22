"""Palestra · prove del motore su dati finti (nessun risultato vero). Uso: python test_pal.py"""
import unittest
import numpy as np, pandas as pd
import pal as P


def finta(n=900, seme=0, cl="cry", dr=0.0, vol=.03):
    r = np.random.default_rng(seme); c = 100 * np.exp(np.cumsum(r.normal(dr, vol, n))); o = np.r_[100, c[:-1]]; h = np.maximum(o, c) * (1 + abs(r.normal(0, vol / 3, n))); l = np.minimum(o, c) * (1 - abs(r.normal(0, vol / 3, n))); v = r.lognormal(5, .5, n)
    return pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=v, tbv=v * r.uniform(.4, .6, n), funding=r.normal(1e-4, 1e-4, n), oi=1e5 * np.exp(np.cumsum(r.normal(0, .02, n))), cl=cl, ok=True), pd.date_range("2020-01-01", periods=n))


def mondo(n=900, **k): X = {a: finta(n, i, **k) for i, a in enumerate(P.CRY)}; return P.indicatori(X, pd.Series(18 + np.random.default_rng(9).normal(0, 2, 2000), pd.date_range("2019-06-01", periods=2000)))


class T(unittest.TestCase):
    def test_esito_a_mano(self):
        ix = pd.date_range("2024-01-01", periods=6); x = pd.DataFrame(dict(open=[100., 100, 101, 104, 104, 90], high=[100., 102, 103, 110, 105, 91], low=[100., 99, 97, 103, 80, 80], close=[100., 101, 102, 104, 90, 85], funding=0., cl="cry", ok=True, atr=.04), ix); e = P.esiti(x)
        self.assertAlmostEqual(e[1]["sl"][0], .06); self.assertAlmostEqual(e[1]["tp"][0], .09); self.assertAlmostEqual(e[1]["res"][0], .09 - .003); self.assertEqual(e[1]["dur"][0], 3)     # TP al terzo giorno
        self.assertAlmostEqual(e[1]["res"][2], -.06 - .003)                                             # entra a 104, minimo 80: SL
        self.assertAlmostEqual(e[1]["res"][3], 90 / 104 - 1 - .003) if False else self.assertAlmostEqual(e[1]["res"][3], -.06 - .003)
        self.assertAlmostEqual(e[-1]["res"][0], -.06 - .003)                                            # short: massimo 110 = SL
        self.assertTrue(np.isnan(e[1]["res"][5]) and e[1]["dur"][5] == 0)

    def test_tutti_e_due_vale_lo_stop(self):
        ix = pd.date_range("2024-01-01", periods=3); x = pd.DataFrame(dict(open=100., high=[100., 120, 100], low=[100., 80, 100], close=100., funding=0., cl="cry", ok=True, atr=.04), ix); e = P.esiti(x)
        self.assertAlmostEqual(e[1]["res"][0], -.063); self.assertAlmostEqual(e[-1]["res"][0], -.063)

    def test_limiti_tp_sl(self):
        for v in (.005, .03, .15):
            e = P.esiti(mondo(300, vol=v)["BTC"]); s, t = (e[1][k][np.isfinite(e[1][k])] for k in ("sl", "tp")); self.assertTrue((s >= .03).all() and (s <= .10 + 1e-12).all() and (t >= .05 - 1e-12).all() and (t <= .15 + 1e-12).all())

    def test_niente_futuro(self):
        """Tagliando i dati a un giorno, segnali, caratteristiche e previsioni fino a quel giorno non cambiano."""
        vx = pd.Series(18 + np.random.default_rng(9).normal(0, 2, 2000), pd.date_range("2019-06-01", periods=2000)); g = pd.Timestamp("2021-12-01"); A = P.tabella(P.indicatori({a: finta(900, i) for i, a in enumerate(P.CRY)}, vx))[0]; B = P.tabella(P.indicatori({a: finta(900, i)[:g] for i, a in enumerate(P.CRY)}, vx[:g]))[0]
        for m in ("A1", "A2"): A["prev"], B["prev"] = P.impara(A, m)[0], P.impara(B, m)[0]; a = A[A.g < g]; b = B[B.g < g]; k = ["g", "a", "regola", "d", "prev"] + P.FEAT; pd.testing.assert_frame_equal(a[k].reset_index(drop=True), b[k].reset_index(drop=True), check_exact=False, rtol=1e-9); self.assertGreater(len(a), 200)

    def test_pavimento(self):
        """Solo operazioni perse: il conto non scende oltre il 10% dal massimo (salvo aperture oltre lo SL)."""
        X = mondo(900, dr=-.01, vol=.02); idx = {a: {g: i for i, g in enumerate(x.index)} for a, x in X.items()}; E = {a: P.esiti(x) for a, x in X.items()}; ops = [(x.index[i], a, 1, i) for i in range(120, 890) for a, x in X.items()]
        c, f = P.conto(ops, X["BTC"].index, idx, E); self.assertLess(c.iloc[-1], .95); self.assertGreater((c / c.cummax() - 1).min(), -.10); self.assertGreater(len(f), 50)

    def test_conto_somma(self):
        X = mondo(400); idx = {a: {g: i for i, g in enumerate(x.index)} for a, x in X.items()}; E = {a: P.esiti(x) for a, x in X.items()}; i = 150; c, f = P.conto([(X["BTC"].index[i], "BTC", 1, i)], X["BTC"].index, idx, E); e = E["BTC"][1]
        self.assertEqual(len(f), 1); self.assertAlmostEqual(c.iloc[-1], 1 + .01 * e["res"][i] / e["sl"][i], 6); self.assertEqual(c.iloc[i], 1.0)

    def test_impara_una_regola_vera(self):
        """Regola che rende +0,3 fra regole nulle: dopo un anno e mezzo i due modelli la prendono almeno il doppio delle altre."""
        q = {m: ([], []) for m in ("A1", "A2")}
        for seme in range(8):
            r = np.random.default_rng(seme); n = 3000; g = pd.to_datetime("2020-01-01") + pd.to_timedelta(np.sort(r.integers(0, 1500, n)), "D"); t = pd.DataFrame(dict(g=g, fine=g + pd.to_timedelta(8, "D"), a="BTC", cl="cry", regola=r.choice(["R1", "R2", "R3", "R4"], n), d=1, i=0, sl=.05, tp=.075, aperta=False))
            t["R"] = r.choice([-1, 1.5], n, p=[.6, .4]) - .06 + .3 * (t.regola == "R3"); t["res"] = t.R * .05; d = t.g > "2021-07-01"
            for k in P.FEAT: t[k] = r.normal(size=n)
            for m in q: ok = pd.Series(P.scegli(t, m)[0]); q[m][0].append(ok[d & (t.regola == "R3")].mean()); q[m][1].append(ok[d & (t.regola != "R3")].mean())
        for m, (si, no) in q.items(): print(f"{m}: regola vera presa {100 * np.mean(si):.0f}%, regole nulle {100 * np.mean(no):.0f}%"); self.assertGreater(np.mean(si), 2 * np.mean(no), m); self.assertLess(np.mean(no), .35, m)


if __name__ == "__main__": unittest.main()
