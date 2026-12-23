import unittest, pandas as pd, numpy as np, vu as V
ix = pd.date_range("2021-01-01", periods=60); piatto = pd.Series(100., ix); zero = pd.Series(0., ix); G = ix[10]
def c(rb, re=None, ib=(G,), ie=(), eb=1., ee=1., opz=None, **k):
    I = {"BTC": list(ib), "ETH": list(ie), "BTC_esce": [ix[40]] if ib else [], "ETH_esce": []}
    return V.conto({"BTC": rb, "ETH": zero if re is None else re}, I, {"BTC": {G: eb, ix[15]: eb}, "ETH": {ix[15]: ee, G: ee}}, {"BTC": piatto, "ETH": piatto}, opz or {}, **k)
class T(unittest.TestCase):
    def test_meta_conto_e_quantita_ferma(self):
        r = zero.copy(); r[G] = .1; r[ix[11]] = .1; self.assertAlmostEqual(c(r, q=0)[0].iloc[-1], 1 + .5 * .21)
    def test_dopo_uscita_fermo(self):
        r = zero.copy(); r[ix[45]] = .5; self.assertAlmostEqual(c(r)[0].iloc[-1], 1)
    def test_opzione_perde_solo_il_premio(self):
        o = dict(entra=G, fine=ix[30], scad=ix[30], k=100., tipo="C", iv=.6, mult=0.); e, es, _ = c(zero, opz={"BTC": [o]}); self.assertAlmostEqual(e.iloc[-1], 1 - .025); self.assertEqual(len(es), 1)
    def test_opzione_incassa_e_rincaro(self):
        o = dict(entra=G, fine=ix[30], scad=ix[30], k=100., tipo="C", iv=.6, mult=3.); self.assertAlmostEqual(c(zero, opz={"BTC": [o]})[0].iloc[-1], 1.05); self.assertAlmostEqual(c(zero, opz={"BTC": [o]}, rincaro=1.5)[0].iloc[-1], 1.025)
    def test_mai_leva(self):
        r = zero.copy(); r[ix[15]] = .1; e, _, n = c(r, r, ie=(ix[15],), base=1., q=0, costo=0); self.assertEqual(n, 1); self.assertAlmostEqual(e.iloc[-1], 1.1)
    def test_calo_dal_valore_iniziale(self): self.assertAlmostEqual(V.m(pd.Series([.9, 1.2], ix[:2]))["calo"], -10)
if __name__ == "__main__": unittest.main()
