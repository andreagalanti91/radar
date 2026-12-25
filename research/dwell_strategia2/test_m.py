import unittest, numpy as np, m
B = m.Min("BTC")
class T(unittest.TestCase):
    def test_allineati_ai_15_minuti(self): D = B.D; k = len(D.C); x = np.abs(B.H.reshape(-1, 15).max(1)[:k] / D.H - 1); self.assertLess((x > 1e-3).mean(), .002)   # manutenzioni di Binance: poche candele diverse
    def test_tocco(self):
        for f in (0, 1):
            t = B.opera((0, f, 0, 1, 0, "short")); self.assertGreater(len(t["e"]), 100)
            for e, p in zip(t["e"][::9], t["p"][::9]): self.assertTrue((B.C[e - 60:e] < p).all()); self.assertGreaterEqual(B.H[e], p * 1.0002)
    def test_esiti_in_python(self):
        for v in ((0, 0, 0, 1, 0, "entrambi"), (0, 0, 0, 2, 5, "entrambi"), (1, 0, 0, 0, 4, "entrambi"), (2, 1, 0, 3, 6, "entrambi")):
            t = B.opera(v); E = B.eventi(v[0], v[1]); u = v[4]
            for i in range(0, len(t["e"]), max(1, len(t["e"]) // 40)):
                e, s, P, S = int(t["e"][i]), t["s"][i], t["p"][i], t["S"][i]; TL = E["T"][(E["e"] == e) & (E["p"] == P)][0]; q, r, stp, fase, best, peg = 1.0, -E["ce"], -S, 0, 0, 0
                for y in range(e, min(e + 7200, B.n)):
                    f = ((B.H[y] if s > 0 else B.L[y]) / P - 1) * s; c = ((B.L[y] if s > 0 else B.H[y]) / P - 1) * s
                    if s > 0: r -= q * .0003 / 1440
                    if c <= stp: g = (B.O[y] / P - 1) * s; r += q * ((g if y > e and g < stp else stp) - .0007); q = 0; break
                    if y == e: continue
                    if fase == 0 and f >= .01:
                        a = {0: 1, 4: .5, 5: .5, 6: 1 / 3}[u]; r += a * (.01 - .0002); q -= a; fase = 1; stp = 0; best = .01
                        if q < 1e-9: break
                        if u == 4 and TL <= .01 + 1e-9: r += q * (.01 - .0002); q = 0; break
                        z = (B.C[y] / P - 1) * s
                        if z <= 0: r += q * (z - .0007); q = 0; break
                        continue
                    if fase:
                        if u == 4 and f >= TL: r += q * (TL - .0002); q = 0; break
                        if u == 6 and fase == 1 and f >= .02: r += (.02 - .0002) / 3; q -= 1 / 3; fase = 2
                        best = max(best, f); tr = {5: .015, 6: .02}.get(u, 0)
                        if tr: stp = max(stp, ((1 + s * best) * (1 - s * tr) - 1) * s)
                if q > 1e-9: y = min(e + 7200, B.n - 1); r += q * ((B.C[y] / P - 1) * s - .0007)
                self.assertEqual(y, t["x"][i]); self.assertAlmostEqual(r, t["r"][i], places=9)
    def test_filtri_senza_futuro(self):
        E = B.eventi(0, 0); i = len(E["e"]) // 2; e = E["e"][i]; g = e // 1440; a = B.g0 + np.timedelta64(int(e), "m"); w = int((a.normalize() - m.pd.Timedelta(days=a.weekday()) - B.g0).days); self.assertAlmostEqual(B.wh[g], B.H[(w - 7) * 1440:w * 1440].max()); j = int((a.normalize().replace(day=1) - B.g0).days) * 1440; self.assertTrue(B.L[j:e].min() < B.vm[e - 1] < B.H[j:e].max())
if __name__ == "__main__": unittest.main()
