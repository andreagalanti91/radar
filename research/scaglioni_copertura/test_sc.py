"""Casi calcolati a mano. Uso: python -m unittest test_sc   (dalla cartella dello studio)"""
import math
import warnings
import unittest

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
import sc_motore as M
import sc_stat as S

s, fs, fp = 0.001, 0.001, 0.0005


def mondo(prezzi, side=1, atr=10.0, uscita=None, fund=0.0, entra2=None, alti=None, bassi=None):
    """Domenica 03/01/2021 chiude a 100 e dà il segnale; prezzi = chiusure dal lunedì 04/01. Apertura = chiusura precedente.
    atr 10 → stop iniziale a 25 punti, quota min(1, 0,25/0,25) = 1. uscita = indice (da lunedì) della domenica con uscita EMA."""
    idx = pd.date_range("2021-01-03", periods=len(prezzi) + 1)
    c = np.r_[100.0, prezzi]
    o = np.r_[100.0, c[:-1]]
    h, l = np.maximum(o, c), np.minimum(o, c)
    for k, v in (alti or {}).items(): h[k + 1] = v
    for k, v in (bassi or {}).items(): l[k + 1] = v
    f = pd.DataFrame(dict(open=o, high=h, low=l, close=c, funding=fund), idx)
    dom = idx[idx.dayofweek == 6]
    w = pd.DataFrame(dict(close=f.close[dom], atr=atr, ema21=f.close[dom] * (1 - .5 * side), long=False, short=False, dist_long=False, dist_short=False), dom)
    w.loc[dom[0], "long" if side > 0 else "short"] = True
    if uscita is not None:
        w.loc[idx[uscita + 1], "ema21"] = f.close[idx[uscita + 1]] * (1 + .5 * side)
    if entra2 is not None:
        w.loc[idx[entra2 + 1], "long"] = True
    return f, w


def gira(cfg, *a, dv=None, **k):
    f, w = mondo(*a, **k)
    return M.conto(f, cfg, "2021-01-03", 1.0, w, None if dv is None else np.full(len(f), float(dv)))


class Entrate(unittest.TestCase):
    def test_tre_parti(self):
        r = gira(dict(tempo=(0, 2, 4)), [110, 100, 90, 95, 100, 100])
        q = (1 / 3) / 1.001 * (1 / 100 + 1 / 100 + 1 / 95)          # aperture: lun 100, mer 100, ven 95
        self.assertAlmostEqual(r["e"][-1], 1 + q * 100 - 1 - 1 * fs, 12)
        self.assertEqual(r["open"]["n_in"], 3)

    def test_annullata_dallo_stop(self):
        r = gira(dict(tempo=(0, 2, 4)), [100, 70, 70, 70, 70, 70])     # martedì stop a 75: una sola parte
        t = r["trades"][0]
        px, out = 100.1, 75 * .999
        self.assertEqual(t["n_in"], 1)
        self.assertAlmostEqual(r["e"][-1], 1 + (1 / 3) * (out / px - 1) - (1 / 3) * fs * (1 + out / px), 12)

    def test_limite(self):
        r = gira(dict(limite=(.5, 14, False)), [100, 96, 97, 98], bassi={1: 94})     # limite a 100,1 − 5 = 95,1
        q = .5 / 100.1 + .5 / (95.1 * 1.001)
        self.assertAlmostEqual(r["e"][-1], q * 98 - fs, 12)

    def test_limite_mai_e_mercato(self):
        pr = [101.0] * 13 + [103.0, 104.0, 105.0]
        a, b = (gira(dict(limite=(.5, 14, m)), pr) for m in (False, True))
        self.assertAlmostEqual(a["e"][-1], 1 + .5 * (105 / 100.1 - 1) - .5 * fs, 12)
        # giorni 0–13 limite attivo; apertura del giorno 14 = chiusura del giorno 13 = 103
        self.assertAlmostEqual(b["e"][-1], 1 + .5 * (105 / 100.1 - 1) + .5 * (105 / 103.103 - 1) - fs, 12)

    def test_limite_e_stop_stesso_giorno(self):
        r = gira(dict(limite=(.5, 14, False)), [100, 60], bassi={1: 60})
        out = 75 * .999                                                 # entra anche la seconda metà a 95,1, poi stop a 75
        q = .5 / 100.1 + .5 / (95.1 * 1.001)
        self.assertAlmostEqual(r["e"][-1], q * out - fs - q * out * fs, 12)

    def test_a_favore(self):
        r = gira(dict(favore=((.5, 1.0), None)), [104, 106, 108, 120, 121])   # soglie 105,1 e 110,1 → aperture a 106 e a 120
        q = (1 / 3) * (1 / 100.1 + 1 / 106.106 + 1 / 120.12)
        self.assertAlmostEqual(r["e"][-1], q * 121 - fs, 12)

    def test_short(self):
        r = gira(dict(tempo=(0, 2)), [90, 100, 80], side=-1, fund=.01)
        q1, q2 = .5 / 99.9, .5 / (100 * .999)
        e = 1 + q1 * (99.9 - 80) + q2 * (99.9 - 80) - fp + .01 * (q1 * (90 + 100 + 80) + q2 * 80)
        self.assertAlmostEqual(r["e"][-1], e, 12)


class Uscite(unittest.TestCase):
    def test_tp_al_livello_e_resto(self):
        r = gira(dict(tp=(("pct", .10), ("pct", .20)), fraz=1 / 3), [105, 115, 130, 125])
        q = 1 / 100.1
        v1, v2 = 110.11 * .999, 120.12 * .999
        self.assertAlmostEqual(r["e"][-1], q / 3 * (v1 + v2) * (1 - fs) + q / 3 * 125 - fs, 12)

    def test_tp_in_gap(self):
        f, w = mondo([105, 115, 116]); f.iloc[2, 0] = 113; f.iloc[2, 2] = 113          # apre oltre il livello
        r = M.conto(f, dict(tp=(("pct", .10),), fraz=.5), "2021-01-03", 1.0, w)
        q = 1 / 100.1
        self.assertAlmostEqual(r["e"][-1], q / 2 * 113 * .999 * (1 - fs) + q / 2 * 116 - fs, 12)

    def test_stop_prevale_sul_tp(self):
        r = gira(dict(tp=(("pct", .10),), fraz=.5), [100, 90], alti={1: 120}, bassi={1: 74})
        self.assertEqual((r["trades"][0]["n_out"], r["trades"][0]["reason"]), (1, "stop"))
        self.assertAlmostEqual(r["e"][-1], 75 * .999 / 100.1 * (1 - fs) - fs, 12)

    def test_r(self):
        r = gira(dict(tp=(("R", 1),), fraz=.5), [100, 126, 126], side=1)              # +1R = 100,1 + 25 = 125,1
        q = 1 / 100.1
        self.assertAlmostEqual(r["e"][-1], q / 2 * 125.1 * .999 * (1 - fs) + q / 2 * 126 - fs, 12)

    def test_tre_uscite(self):
        r = gira(dict(scala_uscita=(0, 2, 4)), [100] * 7 + [110, 120, 130, 140, 150], uscita=6)   # domenica → aperture 100, 120, 140
        self.assertAlmostEqual(r["e"][-1], (1 / 3) / 100.1 * (100 + 120 + 140) * .999 * (1 - fs) - fs, 12)
        self.assertEqual(len(r["trades"]), 1)

    def test_resto_con_stop_e_nuovo_ingresso(self):
        r = gira(dict(resto=True), [100] * 7 + [110] * 7 + [120] * 3, uscita=6, entra2=13)
        a = .5 * 100 * .999 / 100.1 * (1 - fs) + .5 * 110 * .999 / 100.1 * (1 - fs) - fs   # metà a 100, metà a 110 quando rientra
        px = 110 * 1.001
        lt = min(1, .25 / (25 / 110))
        self.assertAlmostEqual(r["e"][-1], a * (1 + lt * (120 / px - 1) - lt * fs), 12)
        r = gira(dict(resto=True), [100] * 7 + [110, 120, 90], uscita=6)                  # miglior chiusura 120 → stop 95
        self.assertAlmostEqual(r["e"][-1], .5 / 100.1 * (100 + 95) * .999 * (1 - fs) - fs, 12)


class Copertura(unittest.TestCase):
    def test_perp_e_funding(self):
        r = gira(dict(perp20=(.20, .5)), [125, 130, 140], fund=.001)      # 125 in chiusura → martedì a 125 short di mezza posizione
        q = 1 / 100.1
        h = q / 2
        e = q * 140 - fs + h * (125 * .999 - 140) - h * 125 * .999 * fp + .001 * h * (130 + 140)
        self.assertAlmostEqual(r["e"][-1], e, 12)

    def test_hedge_classico(self):
        r = gira(dict(hedge=.05), [100, 90, 92, 103, 104])                  # apre a 95,095, chiude a 100,1
        q = 1 / 100.1
        a, b = 95.095 * .999, 100.1 * 1.001
        self.assertAlmostEqual(r["e"][-1], q * 104 - fs + q * (a - b) - q * (a + b) * fp, 12)

    def test_hedge_poi_stop(self):
        r = gira(dict(hedge=.05), [100, 90, 70])
        q = 1 / 100.1
        a, out = 95.095 * .999, 75.0
        self.assertAlmostEqual(r["e"][-1], q * out * .999 * (1 - fs) - fs + q * (a - out * 1.001) - q * (a + out * 1.001) * fp, 12)

    def test_black(self):
        self.assertAlmostEqual(M.black("C", 100, 100, 1, .2), 7.9656, 3)     # valore di manuale
        self.assertAlmostEqual(M.black("P", 100, 90, .25, .6) - M.black("C", 100, 90, .25, .6), -10, 10)   # parità put-call
        self.assertEqual(M.black("P", 80, 90, 0, .6), 10)

    def test_opzione_scadenza_e_premio(self):
        pr = [100.0] * 28 + [90.0, 80.0, 80.0]                             # scade all'apertura del giorno 30 (prezzo 80), d'esercizio 90
        r = gira(dict(opz=(.10, 5, 30, None)), pr, dv=50, atr=20.0)        # quota 0,5: il contante paga il premio
        q = .5 / 100.1
        p = M.black("P", 100, 90, 30 / 365, .55)
        cash = .5 - .5 * fs - q * (p * 1.04 + .03) + q * (10 - .0003 * 80)
        p2 = M.black("P", 80, 72, 30 / 365, .55)
        cash -= q * (p2 * 1.04 + .0003 * 80)
        self.assertAlmostEqual(r["e"][-1], cash + q * 80 + q * M.black("P", 80, 72, 29 / 365, .55), 12)

    def test_premio_senza_debiti(self):
        r = gira(dict(opz=(.10, 5, 30, None)), [100.0], dv=50)
        u = M.black("P", 100, 90, 30 / 365, .55) * 1.04 + .03
        q = 1 / 100.1
        d = q * u / (99.9 * .999 + u)
        self.assertAlmostEqual(r["e"][-1], (q - d) * 100 - fs + (q - d) * M.black("P", 100, 90, 29 / 365, .55), 12)


class Possesso(unittest.TestCase):
    def test_short_coperto(self):
        f, w = mondo([90.0, 80.0, 80.0, 80, 80, 80, 80, 100.0], side=-1, fund=.001, uscita=6)
        b = M.conto(f, {}, "2021-01-03", 1.0, w)
        r = M.possesso(f, b, dict(short=(1.0, "short")), "2021-01-03")
        g = .01 * (99.9 - 80.08) - .01 * (99.9 + 80.08) * fp + .001 * .01 * (90 + 80 * 6)   # 0,01 BTC; short da 100 a 80
        n = .01 + g / (80 * 1.002)
        self.assertAlmostEqual(r["e"][-1], n * 100, 12)
        r = M.possesso(f, b, dict(short=(.5, "short")), "2021-01-03", contanti=True)
        self.assertAlmostEqual(r["e"][-1], 1 + g / 2, 12)

    def test_non_long(self):
        f, w = mondo([110.0, 120.0], side=1)
        b = M.conto(f, {}, "2021-01-03", 1.0, w)
        r = M.possesso(f, b, dict(short=(1.0, "non_long")), "2021-01-03")
        g = .01 * (99.9 - 100.1) - .01 * (99.9 + 100.1) * fp                     # short domenica a 100, chiuso lunedì a 100
        self.assertAlmostEqual(r["e"][-1], (.01 + g / (100 * .998)) * 120, 12)

    def test_put_e_collar(self):
        f, _ = mondo([100.0] * 89 + [50.0, 50.0], side=1)
        b = dict(trades=[], open=None, capital=1.0)
        dv = np.full(len(f), 50.0)
        r = M.possesso(f, b, M.VARIANTI["A4"][2], "2021-01-04", dv)
        u = M.black("P", 100, 80, 91 / 365, .58) * 1.04 + .03
        m = .01 * 99.8 / (99.8 + u)
        self.assertAlmostEqual(r["e"][0], m * (100 + M.black("P", 100, 80, 90 / 365, .58)), 12)
        self.assertAlmostEqual(r["e"][90], m * (50 + 30), 12)                   # alla scadenza la put vale 30
        r = M.possesso(f, b, M.VARIANTI["A6"][2], "2021-01-04", dv)
        u += .03 - M.black("C", 100, 130, 91 / 365, .50) * .96
        cs = .998 if u > 0 else 1.002
        self.assertAlmostEqual(r["e"][90], .01 * 100 * cs / (100 * cs + u) * 80, 12)


class Statistica(unittest.TestCase):
    def test_dca(self):
        O = C = np.r_[np.full(7, 100.0), np.full(7, 50.0)]
        k = 1.001 * 1.001
        self.assertAlmostEqual(M.dca(O, C, 0, 14, 2)[-1], .5 / 100 / k * 50 + .5 / 50 / k * 50, 12)
        self.assertAlmostEqual(M.dca(O, C, 0, 7, 2)[-1], .5 + .5 / k, 12)

    def test_pari_calo(self):
        a, b = np.array([.1, -.2, .3]), np.array([.1, -.4, .5])
        d, wa, wb = S.pari_calo(a[None], b[None])
        self.assertAlmostEqual(wa[0], 1); self.assertAlmostEqual(wb[0], .5, 4)       # b dimezzato ha calo 20%
        y = 3 / 365.25
        self.assertAlmostEqual(d[0] / ((1.1 * .8 * 1.3) ** (1 / y) - (1.05 * .8 * 1.25) ** (1 / y)), 1, 2)
        self.assertAlmostEqual(S.pari_calo(b[None], a[None])[0][0], -d[0], 6)


if __name__ == "__main__":
    unittest.main()
