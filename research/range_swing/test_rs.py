"""Prove del motore su serie casuali: nessuno sguardo al futuro, esiti uguali a una riscrittura indipendente, specchio long/short."""
import unittest, numpy as np, pandas as pd, rs
def finta(n=96 * 420, seme=1):
    g = np.random.default_rng(seme); c = 10000 * np.exp(np.cumsum(g.normal(0, .004, n))); o = np.r_[10000, c[:-1]]
    h = np.maximum(o, c) * (1 + abs(g.normal(0, .002, n))); l = np.minimum(o, c) * (1 - abs(g.normal(0, .002, n))); q = g.gamma(2, 1e6, n)
    return pd.DataFrame(dict(open=o, high=h, low=l, close=c, q=q, tbq=q * g.uniform(.3, .7, n)), index=pd.date_range("2018-01-01", periods=n, freq="15min"))
class T(unittest.TestCase):
    def test_nessun_futuro(self):
        a = finta(); b = a.copy(); k = 96 * 300; b.iloc[k:, :4] *= 3; b.iloc[k:, 4:] *= 9; A, B = rs.Dati(a), rs.Dati(b); lim = a.index[k]
        for tf in rs.TF:
            for r in range(6):
                for s in range(5):
                    x, y = (D.una(tf, r, (s, 0, 5, 0, 2), "2018-01-01", lim, 1) for D in (A, B)); pd.testing.assert_frame_equal(x, y)
    def test_livelli(self):
        a = finta(); D = rs.Dati(a); rh, rl, poc, lat, vm, vd, tr = D.livelli("4h", 1); i = 700; w = a.iloc[(i - 50) * 16:i * 16]
        self.assertAlmostEqual(rh[i], w.high.max()); self.assertAlmostEqual(rl[i], w.low.min()); tp = (w.high + w.low + w.close) / 3
        v, b = np.histogram(tp, 60, (rl[i], rh[i]), weights=w.q); self.assertAlmostEqual(poc[i], (b[v.argmax()] + b[v.argmax() + 1]) / 2, 6)
        fine = a.iloc[:(i + 1) * 16]; m = fine[fine.index.month == fine.index[-1].month]; m = m[m.index.year == fine.index[-1].year]
        self.assertAlmostEqual(vm[i], ((m.high + m.low + m.close) / 3 * m.q).sum() / m.q.sum(), 4)
        rh, rl, *_ = D.livelli("4h", 3); t = a.index[i * 16]; lun = t.normalize() - pd.Timedelta(days=t.weekday()); w = a[(a.index >= lun - pd.Timedelta(days=7)) & (a.index < lun)]
        self.assertAlmostEqual(rh[i], w.high.max()); self.assertAlmostEqual(rl[i], w.low.min())
    def test_rientro_e_esito(self):
        a = finta(seme=4); D = rs.Dati(a); f = 16; b = a.resample("4h").agg(dict(open="first", high="max", low="min", close="last")); rh, rl, *_ = D.livelli("4h", 0)
        tr = pd.concat([b.high, b.close.shift()], axis=1).max(axis=1) - pd.concat([b.low, b.close.shift()], axis=1).min(axis=1); at = [tr.iloc[0]]
        for v in tr.iloc[1:]: at.append((at[-1] * 13 + v) / 14)
        atteso = []
        for i in range(30, len(b) - 1):
            R = rl[i - 2]
            if np.isnan(R): continue
            mn = b.low.iloc[i - 2:i + 1].min(); c = b.close.values
            if not (mn < R and c[i] > R and (b.low.iloc[i] < R or c[i - 1] <= R)): continue
            e = (i + 1) * f; p = a.open.iloc[e]; sl = mn - .25 * at[i]; r = max((p - sl) / p, .005)
            if p <= sl or r > .1 or 2 * r < .007: continue
            st, tp = p * (1 - r), p * (1 + 2 * r); g = a.iloc[e:e + 2880]; res = g.close.iloc[-1] / p - 1
            for o, h, l in zip(g.open, g.high, g.low):
                if l <= st: res = min(o, st) / p - 1; break
                if h >= tp: res = tp / p - 1; break
            atteso.append((e, res - .0014))
        t = D.una("4h", 0, (0, 0, 5, 0, 0), a.index[0], a.index[-1], 1); fu = D.cl[t.x] - D.cl[t.e]; m = min(len(t), len(atteso)); self.assertGreater(m, 30)
        x = pd.DataFrame(atteso, columns=["e", "r"]); x = x[x.e < D.n - 2880]; y = t[t.e < D.n - 2880]
        self.assertEqual(x.e.tolist(), y.e.tolist()); np.testing.assert_allclose(x.r, (t.r + fu)[y.index], atol=1e-9)
    def test_ricerca_uguale_elenco(self):
        a = finta(seme=7); D = rs.Dati(a); da, z = "2018-02-01", "2019-02-01"; o = D.cerca("4h", 1, da, z); g = np.random.default_rng(0)
        for _ in range(60):
            c = tuple(int(g.integers(k)) for k in (5, 17, 12, 2, 3)); t = D.una("4h", 1, c, da, z); k = rs.conto(t); v = o[c]
            self.assertEqual(len(t), v[0]); self.assertAlmostEqual(k["fine"] / 1e4, v[2], 9); self.assertAlmostEqual(k["dd"], v[3], 9)
if __name__ == "__main__": unittest.main()
