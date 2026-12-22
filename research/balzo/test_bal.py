import unittest, numpy as np, pandas as pd, bal as B
i = pd.date_range("2022-01-01", periods=30000, freq="1min"); NF = (np.array([], "M8[ns]"), np.array([]))
def mondo(seme=1):
    r = np.random.default_rng(seme); c = 100 * np.exp(np.cumsum(r.normal(0, .0002, len(i)))); u = r.uniform(90, 110, len(i)); return dict(i=i, o=np.r_[c[0], c[:-1]], h=c * 1.0001, l=c * .9999, c=c, usd=u, tb=u / 2, su=u, sb=u / 2)
def salto(D, k, amp=.03, n=10):
    f = np.ones(len(i)); f[k:k + n] = np.exp(np.linspace(amp / n, amp, n)); f[k + n:] = np.exp(amp)
    for a in "ohlc": D[a] = D[a] * f
    D["usd"][k:k + n] *= 30; D["tb"][k:k + n] = D["usd"][k:k + n] * .7; return D
class T(unittest.TestCase):
    def test_vede_il_salto_e_non_il_futuro(self):
        D = salto(mondo(), 20000); g = B.griglia(D); e = B.accensioni(g); self.assertEqual(len(e), 1); self.assertTrue(i[20000] < e[0] <= i[20015])
        c = {k: (v[:20005] if k != "i" else i[:20005]) for k, v in D.items()}; h = B.griglia(c); t = h.index[-1]; pd.testing.assert_series_equal(g.loc[t, ["z", "vx", "q", "c"]], h.loc[t, ["z", "vx", "q", "c"]]); self.assertEqual(B.accensioni(B.griglia(mondo())), [])
    def test_esiti(self):
        D = mondo(); g = i[10000]; k = 10000; px = D["c"][k]
        D["h"][k + 5] = px * 1.05; q = B.opera(D, NF, "BTC", g, 1, .02, .04); self.assertEqual((q["perche"], q["entra"]), ("obiettivo", i[k + 1])); self.assertAlmostEqual(q["net"], .04 - .0016)
        D["l"][k + 5] = px * .97; q = B.opera(D, NF, "BTC", g, 1, .02, .04); self.assertEqual(q["perche"], "stop"); self.assertAlmostEqual(q["R"], (-.02 - .0016) / .02)      # stessa candela = stop
        q = B.opera(D, NF, "BTC", g, -1, .02, .5); self.assertEqual(q["perche"], "stop")
        D = mondo(); D["o"][k + 5] = D["l"][k + 5] = px * .9; self.assertLess(B.opera(D, NF, "BTC", g, 1, .02, .04)["lordo"], -.09)                                           # salto oltre lo stop
        q = B.opera(mondo(), NF, "BTC", g, 1, .5, .9, ore=2); self.assertEqual((q["perche"], q["esce"] - q["entra"]), ("tempo", pd.Timedelta("2h")))
    def test_funding_e_costi(self):
        D = mondo(); F = (np.array([i[10060].to_datetime64()]), np.array([.001])); a, b = (B.opera(D, f, "ZEC", i[10000], 1, .5, .9, ore=3) for f in (NF, F)); self.assertAlmostEqual(a["net"] - b["net"], .001); self.assertAlmostEqual(a["lordo"] - a["net"], .0024)
    def test_limite(self):
        D = mondo(); k = 10000; px = D["c"][k]; self.assertIsNone(B.opera(D, NF, "BTC", i[k], 1, .02, .06, limite=px * .9)); D["l"][k + 7] = px * .985; q = B.opera(D, NF, "BTC", i[k], 1, .02, .06, limite=px * .99); self.assertAlmostEqual(q["px"], px * .99); self.assertEqual(q["entra"], i[k + 8])
    def test_conto(self):
        e = pd.Timestamp("2022-01-01"); h = pd.Timedelta("1h"); T = pd.DataFrame([dict(entra=e + h * n, esce=e + h * (n + 10), R=1.) for n in range(5)]); s, n = B.conto(T); self.assertEqual(n, 3); self.assertAlmostEqual(s.iloc[-1], 10300)
    def test_holm(self): np.testing.assert_allclose(B.holm([.01, .04, .03]), [.03, .06, .06])
unittest.main()
