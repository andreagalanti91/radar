import unittest, numpy as np, pandas as pd, o
B, Z = o.Mon("BTC"), o.Mon("ETH")
for z in (B, Z): z.O, z.H, z.L, z.C = (x.copy() for x in (z.O, z.H, z.L, z.C))
class T(unittest.TestCase):
    def test_orario_di_new_york(self):
        g = lambda d: (pd.Timestamp(d) - B.g0).days; a = B.ny(9, 30); self.assertEqual(a[g("2024-01-10")] % 1440, 14 * 60 + 30); self.assertEqual(a[g("2024-07-10")] % 1440, 13 * 60 + 30)
    def test_niente_futuro(self):
        """Prezzi cambiati dal minuto dopo un ingresso in poi: ingressi, versi, prezzi e stop fino a lì restano uguali."""
        for f in "ABCDEGH":
            v = o.GRI[f][-1]; F = (lambda: o.fG(Z, v, B)) if f == "G" else (lambda: o.FU[f](Z, v)); a = F(); j = int(len(a["e"]) * .6); e = int(a["e"][j]) + 1; giorno = e // 1440; sal = [(z, [x.copy() for x in (z.O, z.H, z.L, z.C, z.hi, z.lo, z.cl)]) for z in (B, Z)]
            for z in (B, Z):
                for x in (z.O, z.H, z.L, z.C): x[e:] *= 1.3
                z.hi, z.lo, z.cl = z.H.reshape(-1, 1440).max(1), z.L.reshape(-1, 1440).min(1), z.C[1439::1440].copy()
            b = F(); [self.assertTrue(np.allclose(a[k][:j + 1], b[k][:j + 1]), (f, k)) for k in ("e", "s", "p", "S")]
            for z, s in sal: z.O, z.H, z.L, z.C, z.hi, z.lo, z.cl = s
    def test_operazione_rifatta_a_mano(self):
        for f in "ACE":
            t = o.esiti(Z, o.FU[f](Z, o.GRI[f][0])); E = o.FU[f](Z, o.GRI[f][0]); D = {int(e): int(d) for e, d in zip(E["e"], E["dur"])}
            for i in np.linspace(5, len(t["e"]) - 2, 12).astype(int):
                e, s, p, S = int(t["e"][i]), t["s"][i], t["p"][i], t["S"][i]; k = np.arange(e, min(e + D[e], Z.n)); con = (Z.L[k] if s > 0 else Z.H[k]) / p * s - s; h = np.flatnonzero(con <= -S)
                if len(h): y = k[h[0]]; op = (Z.O[y] / p - 1) * s; r = min(-S, op) if h[0] else -S; g = h[0] + 1
                else: y = min(k[-1] + 1, Z.n - 1); r = (Z.C[y] / p - 1) * s; g = len(k)
                self.assertAlmostEqual(t["r"][i], r - .0014 - (.0003 / 1440 * g if s > 0 else 0), 9); self.assertEqual(t["x"][i], y)
    def test_impara_solo_dal_passato(self):
        O = {(f, v): dict(e=np.arange(600), s=np.ones(600), p=np.ones(600), r=np.where(np.arange(600) < 400, .001 * (1 if v == V[0] else -1), .001 * (-1 if v == V[0] else 1)) + np.tile([.0005, -.0005], 300), x=np.arange(600), peg=np.zeros(600), mot=np.ones(600), S=np.full(600, .02), anno=np.repeat([2019, 2020, 2021, 2022, 2023, 2024], 100), w=np.arange(600), a=np.full(600, "BTC")) for f, V in o.GRI.items() for v in V}
        t, c = o.impara(O, range(2021, 2025))["A"]; self.assertEqual([x[1] for x in c][:3], [o.GRI["A"][0]] * 3); self.assertGreater(t["r"][:200].mean(), 0); self.assertLess(t["r"][200:].mean(), 0)
unittest.main()
