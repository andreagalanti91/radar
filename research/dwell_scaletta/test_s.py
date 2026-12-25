import unittest, numpy as np, s, q
Z = q.Mon("BTC"); X = s.tocchi(Z)
class T(unittest.TestCase):
    def test_ingresso_unico_uguale_a_infraday(self):
        """Stop 1,5% dal livello invece che dal prezzo: stesse operazioni, stesso esito tranne lo 0,1% di distanza."""
        a, b = s.opera(Z, X, ("unico", .015, 0, 0)), Z.opera(); self.assertLess(abs(len(a["e"]) - len(b["e"])), 12); c = np.intersect1d(a["e"], b["e"]); self.assertGreater(len(c), 500)
        ia, ib = np.searchsorted(a["e"], c), np.searchsorted(b["e"], c); k = (a["mot"][ia] == 2) & (b["mot"][ib] == 2); self.assertGreater(k.sum(), 200); self.assertLess(np.median(abs(a["r"][ia][k] - b["r"][ib][k])), 1e-6)
    def test_a_mano(self):
        """Rifatta in Python su 60 operazioni, piano con scaletta e metà in uscita."""
        for piano in (("3 ordini fino a 0,8%", .02, 0, 1), ("3 ordini crescenti fino a 0,8%", .025, .02, 2), ("2 ordini fino a 0,8%", .015, .03, 0)):
            t = s.opera(Z, X, piano); of, pe = s.ING[piano[0]]; D = {int(x[0]): x for x in X}
            for i in np.linspace(0, len(t["e"]) - 1, 20).astype(int):
                e = int(t["e"][i]); _, d, l, p0, tl = D[e]; px = [p0] + [l * (1 - d * o) for o in of[1:]]; aperti = [e]; F = [0]; q_, cas, mezza = pe[0], -pe[0] * .0002, False; av = p0
                def ob(av): u = (tl / av - 1) * d; return av * (1 + d * piano[2]) if piano[2] else tl if tl > 0 and .008 <= u <= .06 else av * (1 + d * .02)
                TT = ob(av); q0 = q_; y = e
                while True:
                    nuovo = y == e
                    if not mezza:
                        for j in range(1, len(px)):
                            if j not in F and (Z.L[y] <= px[j] * .9998 if d > 0 else Z.H[y] >= px[j] * 1.0002): av = (av * q_ + px[j] * pe[j]) / (q_ + pe[j]); q_ += pe[j]; cas -= pe[j] * .0002; F.append(j); nuovo = True; TT = ob(av); q0 = q_
                    if d > 0: cas -= q_ * .0003 / 1440
                    st = av if mezza else l * (1 - d * piano[1]); con, fav = (Z.L[y], Z.H[y]) if d > 0 else (Z.H[y], Z.L[y])
                    if (con - st) * d <= 0: xx = Z.O[y] if y > e and not nuovo and (Z.O[y] - st) * d < 0 else st; cas += q_ * ((xx / av - 1) * d - .0007); break
                    if not nuovo:
                        g = av * (1 + d * .01) if piano[3] == 1 else av + (TT - av) * .5
                        if piano[3] and not mezza and (fav - g) * d >= 0 and (TT - g) * d > 0:
                            cas += q0 / 2 * ((g / av - 1) * d - .0002); q_ -= q0 / 2; mezza = True
                            if (Z.C[y] - av) * d <= 0: cas += q_ * ((Z.C[y] / av - 1) * d - .0007); break
                        elif (fav - TT) * d >= 0: cas += q_ * ((TT / av - 1) * d - .0002); break
                    y += 1
                    if y >= e + s.FINO: cas += q_ * ((Z.C[y] / av - 1) * d - .0007); break
                self.assertAlmostEqual(cas, t["r"][i], 9); self.assertEqual(y, t["x"][i]); self.assertEqual(len(F), t["np"][i])
    def test_rischio_massimo(self):
        for p in s.PIANI[::17]: t = s.opera(Z, X, p); k = (t["mot"] == 1) & (t["np"] == len(s.ING[p[0]][0])); self.assertLess(np.median(-t["r"][k] / t["R"][k]), 1.03); self.assertGreater(np.median(-t["r"][k] / t["R"][k]), .97)
unittest.main()
