"""Test di Dwell Levels (unittest: python3 -I test_dl.py). Solo dati costruiti a mano o sintetici."""
from __future__ import annotations

import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dl_engine as E  # noqa: E402
import dl_levels as dlv  # noqa: E402

D0 = 18262                                    # 01/01/2020


def mercato_barre(closes, highs=None, lows=None, days=None, funding=0.0, sym="T"):
    """Mercato con barre 15m date: in ogni barra il minuto 0 apre alla chiusura precedente, il minuto 5 tocca il
    massimo, il minuto 10 il minimo, l'ultimo chiude. Le barre mancanti fino a fine giornata restano piatte."""
    closes = np.asarray(closes, float)
    nb = len(closes)
    days = days or int(math.ceil(nb / E.BPD)) + 1
    tot = days * E.BPD
    C = np.r_[closes, np.full(tot - nb, closes[-1])]
    Hh = np.r_[np.asarray(highs, float) if highs is not None else closes, np.full(tot - nb, closes[-1])]
    Ll = np.r_[np.asarray(lows, float) if lows is not None else closes, np.full(tot - nb, closes[-1])]
    n = tot * E.BAR
    o, h, l, c = (np.empty(n) for _ in range(4))
    prev = C[0]
    for b in range(tot):
        s = b * E.BAR
        seg = np.full(E.BAR, prev)
        seg[5:] = C[b]
        o[s:s + E.BAR] = np.r_[prev, seg[:-1]]
        c[s:s + E.BAR] = seg
        h[s:s + E.BAR] = np.maximum(o[s:s + E.BAR], c[s:s + E.BAR])
        l[s:s + E.BAR] = np.minimum(o[s:s + E.BAR], c[s:s + E.BAR])
        h[s + 5] = max(h[s + 5], Hh[b])
        l[s + 10] = min(l[s + 10], Ll[b])
        prev = C[b]
    t = D0 * E.DAY + np.arange(n)
    ft = np.arange(D0 * E.DAY, D0 * E.DAY + n, 480)
    return E.Market(sym, t, o, h, l, c, np.ones(n), ft, np.full(len(ft), funding))


class TestLivelli(unittest.TestCase):
    def test_griglia_e_profili(self):
        b = dlv.griglia(0.001)
        self.assertAlmostEqual(b, math.log(1.001))
        k = int(dlv.fascia(100.0, b))
        self.assertTrue(math.exp(k * b) <= 100.0 < math.exp((k + 1) * b))
        lo = np.array([100.0, 100.0, 100.5])
        hi = np.array([100.35, 100.0, 100.5])
        vol = np.array([3.0, 2.0, 5.0])
        kk, tpo, vp = dlv.profili(lo, hi, vol, b)
        self.assertAlmostEqual(vp.sum(), 10.0)
        # la candela piatta a 100 conta 1 nella sua fascia; quella 100–100.35 tocca 4 fasce
        self.assertEqual(tpo[0], 2.0)
        self.assertEqual(int(tpo.sum()), 4 + 1 + 1)
        self.assertEqual(kk[0], dlv.fascia(100.0, b))

    def test_picchi_distanza_e_percentile(self):
        P = np.full(60, 0.1)
        P[10], P[14], P[30], P[50] = 5.0, 4.0, 3.0, 0.15
        idx = dlv.picchi(P, r=2, d=10, percentile=70)
        self.assertEqual(idx, [10, 30, 50])                  # 14 troppo vicino a 10; 50 è sopra il 70° percentile (0,1)
        P[50] = 0.1
        self.assertEqual(dlv.picchi(P, r=2, d=10, percentile=97), [10])
        # a parità di altezza vince la fascia più bassa
        Q = np.zeros(30)
        Q[5] = Q[9] = 1.0
        self.assertEqual(dlv.picchi(Q, r=1, d=10, percentile=0), [5])

    def test_esempio_chento_livelli_e_geometria(self):
        """Finestra in cui il prezzo staziona a 44.282, 46.362, 47.832, 49.568, 51.682 e passa veloce fra i livelli."""
        rng = np.random.default_rng(0)
        piani = [44282, 46362, 47832, 49568, 51682]
        lo, hi = [], []
        for _ in range(4):
            for i, p in enumerate(piani):
                for _ in range(40):                          # sosta: candele strette attorno al livello
                    c = p * (1 + rng.uniform(-0.0006, 0.0006))
                    lo.append(c * 0.9997)
                    hi.append(c * 1.0003)
                if i + 1 < len(piani):                       # transizione in una candela verso il livello successivo
                    lo.append(p)
                    hi.append(piani[i + 1])
            lo.append(piani[0])                              # ritorno in basso in una candela
            hi.append(piani[-1])
        lv = dlv.dwell_levels(np.array(lo), np.array(hi), np.ones(len(lo)) * 1e6)
        self.assertEqual(len(lv), 5)
        for p, x in zip(piani, lv):
            self.assertLess(abs(x / p - 1), 0.0011)
        # geometria dell'esempio: livello 47.840,8, stop oltre 49.568, target 46.362 e 44.275. Chento entra a 47.860 (sopra
        # il livello, ordine al livello); la regola meccanica entra dopo una chiusura sotto 47.840,8 * (1 - 0,1%) = 47.793
        Ls = np.array([44274.8, 46361.8, 47840.8, 49568.2, 51673.8])
        g = E.geometria(Ls, 47840.8, -1, 47780.0, 100.0, 0.1)
        self.assertAlmostEqual(g["stop"], 49568.2 + 10.0)
        self.assertEqual((g["t1"], g["t2"]), (46361.8, 44274.8))
        self.assertAlmostEqual(g["rr1"], (47780 - 46361.8) / (49578.2 - 47780), places=9)
        self.assertLess(g["rr1"], 1.5)                       # 0,79R: escluso dal filtro su L1 (V1–V4, V6 no filtro)
        self.assertGreater(g["rr2"], 1.5)                    # 1,95R: ammesso dal filtro su L2 (V5)
        # con il prezzo d'ingresso di Chento (47.860, stop 49.568 senza margine): 0,88R e 2,10R
        self.assertAlmostEqual(round((47860 - 46361.8) / (49568.2 - 47860), 2), 0.88)
        self.assertAlmostEqual(round((47860 - 44274.8) / (49568.2 - 47860), 2), 2.10)

    def test_finestra_causale(self):
        """I livelli del giorno d non cambiano se si alterano le candele con apertura >= mezzanotte di d."""
        m = E.synthetic_market(days=25, seed=3, rho=0.99, sticky=0.4)
        cfg = dlv.LevelCfg()
        d = m.day0 + 15
        a = E.livelli_mercato(m, cfg, giorni=[d])[d]
        j = (d - m.day0) * E.DAY
        m.H[j:] *= 1.07
        m.L[j:] *= 0.95
        m.C[j:] *= 1.02
        m.V[j:] *= 10
        m.refresh()
        b = E.livelli_mercato(m, cfg, giorni=[d])[d]
        np.testing.assert_allclose(a, b)
        # copertura insufficiente: nessun livello
        self.assertNotIn(m.day0 + 5, E.livelli_mercato(m, cfg, giorni=[m.day0 + 5]))

    def test_livelli_sintetici_sui_livelli_nascosti(self):
        m = E.synthetic_market(days=40, seed=5, rho=0.99, sticky=0.3)
        lv = E.livelli_mercato(m, dlv.LevelCfg())
        dist = [min(abs(np.log(x / m.hidden))) for d in lv for x in lv[d]]
        self.assertGreater(np.mean(np.array(dist) < 0.004), 0.6)


class TestSegnali(unittest.TestCase):
    def _base(self, n=500, px=99.0):
        return np.full(n, px)

    def test_rifiuto_short_una_candela(self):
        C = self._base()
        H, L = C.copy(), C.copy()
        b = E.BPD * 1 + 30                                   # giorno 1, barra 30
        H[b], C[b] = 100.95, 100.5                           # tocca 101 entro 0,1% e chiude sotto
        m = mercato_barre(C, H, L)
        lv = {D0 + 1: np.array([97.0, 101.0, 104.0])}
        c = E.scan(m, lv, E.SigCfg())
        self.assertEqual(len(c), 1)
        self.assertEqual((c[0]["b_dec"], c[0]["side"], c[0]["level"]), (b, -1, 101.0))
        self.assertAlmostEqual(c[0]["reach"], 100.95)
        # fuori tolleranza: nessun segnale
        H[b] = 100.85
        self.assertEqual(E.scan(mercato_barre(C, H, L), lv, E.SigCfg()), [])

    def test_chiusura_oltre_e_due_candele(self):
        C = self._base()
        H, L = C.copy(), C.copy()
        b = E.BPD + 30
        H[b], C[b] = 101.3, 101.2                            # chiude oltre il livello
        H[b + 1], C[b + 1] = 101.25, 100.7                   # la successiva rientra
        m = mercato_barre(C, H, L)
        lv = {D0 + 1: np.array([97.0, 101.0, 104.0])}
        self.assertEqual(E.scan(m, lv, E.SigCfg()), [])
        c = E.scan(m, lv, E.SigCfg(candele_rifiuto=2))
        self.assertEqual(len(c), 1)
        self.assertEqual((c[0]["b_dec"], c[0]["b_touch"], c[0]["side"]), (b + 1, b, -1))
        self.assertAlmostEqual(c[0]["reach"], 101.3)

    def test_serve_avvicinamento(self):
        C = self._base()
        H, L = C.copy(), C.copy()
        b = E.BPD + 30
        C[b - 2] = 100.95                                    # una chiusura recente già dentro la tolleranza
        H[b], C[b] = 100.95, 100.5
        lv = {D0 + 1: np.array([97.0, 101.0, 104.0])}
        self.assertEqual(E.scan(mercato_barre(C, H, L), lv, E.SigCfg()), [])
        self.assertEqual(len(E.scan(mercato_barre(C, H, L), lv, E.SigCfg(avvicinamento=1))), 1)

    def test_specchio_long(self):
        C = np.full(500, 103.0)
        H, L = C.copy(), C.copy()
        b = E.BPD + 30
        L[b], C[b] = 101.05, 101.5
        lv = {D0 + 1: np.array([97.0, 101.0, 104.0])}
        c = E.scan(mercato_barre(C, H, L), lv, E.SigCfg())
        self.assertEqual(len(c), 1)
        self.assertEqual((c[0]["side"], c[0]["level"]), (1, 101.0))
        self.assertAlmostEqual(c[0]["reach"], 101.05)
        g = E.geometria(lv[D0 + 1], 101.0, 1, 101.5, 1.0, 0.1)
        self.assertAlmostEqual(g["stop"], 97.0 - 0.1)
        self.assertEqual(g["t1"], 104.0)
        self.assertTrue(math.isnan(g["t2"]))

    def test_livello_piu_lontano_e_ambiguo(self):
        C = self._base()
        H, L = C.copy(), C.copy()
        b = E.BPD + 30
        H[b], C[b] = 102.05, 99.5                            # tocca 100 e 102, chiude sotto entrambi
        lv = {D0 + 1: np.array([95.0, 100.0, 102.0, 106.0])}
        c = E.scan(mercato_barre(C, H, L), lv, E.SigCfg())
        self.assertEqual(c[0]["level"], 102.0)
        # stessa barra: rifiuto short a 100 e long a 98 → ambiguo
        C = np.full(500, 99.0)
        H, L = C.copy(), C.copy()
        H[b], L[b], C[b] = 100.0, 97.95, 99.0
        lv = {D0 + 1: np.array([94.0, 98.0, 100.0, 104.0])}
        c = E.scan(mercato_barre(C, H, L), lv, E.SigCfg())
        self.assertEqual(len(c), 2)
        self.assertTrue(all(x["ambiguo"] for x in c))
        m = mercato_barre(C, H, L)
        m.atr15[:] = 0.5
        tr, cnt = E.run_variant(m, lv, c, E.TradeCfg(rr_su=None))
        self.assertEqual(tr, [])
        self.assertEqual(cnt.get("ambiguo"), 2)

    def test_nessun_look_ahead(self):
        """Segnale, stop e target non cambiano se si alterano i prezzi dopo la chiusura della barra di decisione."""
        m = E.synthetic_market(days=40, seed=7, rho=0.99, sticky=0.4)
        lv = E.livelli_mercato(m, dlv.LevelCfg())
        c = E.scan(m, lv, E.SigCfg())
        self.assertGreater(len(c), 20)
        fin = [z for z in c if np.isfinite(E.geometria(lv[z["day"]], z["level"], z["side"], float(m.Cb[z["b_dec"]]),
                                                         float(m.atr15[z["b_dec"]]), 0.1)["rr2"])]
        self.assertGreater(len(fin), 3)
        x = fin[len(fin) // 2]
        cut = (x["b_dec"] + 1) * E.BAR
        g0 = E.geometria(lv[x["day"]], x["level"], x["side"], float(m.Cb[x["b_dec"]]), float(m.atr15[x["b_dec"]]), 0.1)
        m.H[cut:] *= 1.05
        m.L[cut:] *= 0.9
        m.C[cut:] *= 0.97
        m.O[cut:] *= 0.97
        m.refresh()
        c2 = E.scan(m, lv, E.SigCfg())
        y = [z for z in c2 if z["b_dec"] == x["b_dec"] and z["side"] == x["side"]]
        self.assertEqual(len(y), 1)
        self.assertEqual(y[0]["level"], x["level"])
        g1 = E.geometria(lv[x["day"]], x["level"], x["side"], float(m.Cb[x["b_dec"]]), float(m.atr15[x["b_dec"]]), 0.1)
        self.assertEqual(g0, g1)
        before = [z for z in c if z["b_dec"] <= x["b_dec"]]
        after = [z for z in c2 if z["b_dec"] <= x["b_dec"]]
        self.assertEqual(before, after)


class TestTrade(unittest.TestCase):
    def _m(self, closes, highs=None, lows=None, funding=0.0):
        m = mercato_barre(closes, highs, lows, funding=funding)
        m.atr15[:] = 1.0
        return m

    def test_trade_short_target_e_costi(self):
        C = np.full(700, 99.0)
        H, L = C.copy(), C.copy()
        b = E.BPD + 30
        H[b], C[b] = 100.95, 100.5
        C[b + 3:] = 95.0                                     # scende verso il target 96
        m = self._m(C, H, L)
        lv = {D0 + 1: np.array([92.0, 95.0, 101.0, 104.0])}
        c = E.scan(m, lv, E.SigCfg())
        tc = E.TradeCfg(delay=1)
        tr, cnt = E.run_variant(m, lv, c, tc)
        self.assertEqual(len(tr), 1)
        t = tr[0]
        i_e = (b + 1) * E.BAR + 1
        self.assertEqual(t["t_in"], m.m0 + i_e)
        self.assertAlmostEqual(t["raw"], m.O[i_e])
        self.assertAlmostEqual(t["entry"], m.O[i_e] * (1 - tc.slip))
        self.assertAlmostEqual(t["stop"], 104.1)
        self.assertEqual(t["reason"], "target")
        dist = t["stop"] - t["entry"]
        qty = 0.01 / dist
        ex = 95.0 * (1 + tc.slip)
        self.assertAlmostEqual(t["r_eq"], qty * (t["entry"] - ex) - tc.fee * qty * (t["entry"] + ex), places=12)
        self.assertAlmostEqual(t["R_lordo"], qty * (t["raw"] - 95.0) / 0.01, places=9)
        self.assertAlmostEqual(t["rr1"], (100.5 - 95.0) / (104.1 - 100.5))

    def test_filtro_rr_e_stop_mancante(self):
        C = np.full(700, 99.0)
        H, L = C.copy(), C.copy()
        b = E.BPD + 30
        H[b], C[b] = 100.95, 100.5
        m = self._m(C, H, L)
        lv = {D0 + 1: np.array([99.5, 101.0, 104.0])}         # target vicino: RR < 1,5
        c = E.scan(m, lv, E.SigCfg())
        tr, cnt = E.run_variant(m, lv, c, E.TradeCfg())
        self.assertEqual((tr, cnt.get("rr_basso")), ([], 1))
        tr, cnt = E.run_variant(m, lv, c, E.TradeCfg(rr_su=None))
        self.assertEqual(len(tr), 1)
        lv2 = {D0 + 1: np.array([96.0, 101.0])}               # nessun livello sopra: nessuno stop
        tr, cnt = E.run_variant(m, lv2, E.scan(m, lv2, E.SigCfg()), E.TradeCfg(rr_su=None))
        self.assertEqual((tr, cnt.get("senza_stop")), ([], 1))
        # rifiuto (qui costruito a mano) il cui massimo arriva oltre lo stop 104 + 0,1 ATR
        lv3 = {D0 + 1: np.array([96.0, 101.0, 104.0])}
        c3 = [dict(b_dec=b, b_touch=b, side=-1, level=101.0, reach=104.2, day=D0 + 1, ambiguo=False)]
        tr, cnt = E.run_variant(m, lv3, c3, E.TradeCfg(rr_su=None))
        self.assertEqual((tr, cnt.get("oltre_stop_rifiuto")), ([], 1))

    def test_stop_prima_del_target_e_gap(self):
        m = self._m(np.full(400, 100.0))
        tc = E.TradeCfg(slip=0.0, fee=0.0)
        i = 200
        m.H[i + 10], m.L[i + 10] = 103.0, 95.0                 # stesso minuto: stop e target
        t = E.simula_trade(m, i, 100.0, 102.0, [(1.0, 96.0)], -1, tc)
        self.assertEqual(t["reason"], "stop")
        self.assertAlmostEqual(t["R"], -1.0)
        m = self._m(np.full(400, 100.0))
        m.O[i + 10] = m.H[i + 10] = 104.0                       # apre oltre lo stop
        t = E.simula_trade(m, i, 100.0, 102.0, [(1.0, 96.0)], -1, tc)
        self.assertAlmostEqual(t["R"], -2.0)

    def test_uscita_a_tempo_e_scalini(self):
        m = self._m(np.full(800, 100.0))
        tc = E.TradeCfg(slip=0.0, fee=0.0, K=4)
        t = E.simula_trade(m, 100, 100.0, 98.0, [(1.0, 103.0)], 1, tc)
        self.assertEqual(t["reason"], "tempo")
        self.assertEqual(t["t_out"] - t["t_in"], 4 * E.BAR)
        m.H[110] = 103.5                                       # tocca il primo target, non il secondo
        t = E.simula_trade(m, 100, 100.0, 98.0, [(0.5, 103.0), (0.5, 106.0)], 1, tc)
        self.assertEqual(t["reason"], "target/tempo")
        self.assertAlmostEqual(t["R"], 0.5 * 1.5 + 0.5 * 0.0)
        self.assertTrue(t["hit_t1"])
        self.assertIsNone(E.simula_trade(m, 100, 100.0, 101.0, [(1.0, 103.0)], 1, tc))   # già oltre lo stop

    def test_funding_segno(self):
        m = self._m(np.full(800, 100.0), funding=0.0001)
        tc = E.TradeCfg(slip=0.0, fee=0.0, K=96)
        s = E.simula_trade(m, 100, 100.0, 102.0, [(1.0, 90.0)], -1, tc)
        lg = E.simula_trade(m, 100, 100.0, 98.0, [(1.0, 110.0)], 1, tc)
        self.assertGreater(s["funding"], 0)                    # lo short incassa il funding positivo
        self.assertAlmostEqual(s["funding"], -lg["funding"])
        self.assertEqual(round(s["funding"] / (0.0001 * 0.005 * 100)), 3)   # 3 settlement in 24 ore

    def test_occupato_e_cooldown(self):
        C = np.full(1200, 99.0)
        H, L = C.copy(), C.copy()
        b = E.BPD + 30
        for k in (0, 8, 200):                                  # tre rifiuti dello stesso livello
            H[b + k], C[b + k] = 100.95, 100.5
        m = self._m(C, H, L)
        lv = {d: np.array([92.0, 96.0, 101.0, 104.0]) for d in range(D0, D0 + 14)}
        c = E.scan(m, lv, E.SigCfg())
        self.assertEqual(len(c), 3)
        tr, cnt = E.run_variant(m, lv, c, E.TradeCfg(K=4, rr_su=None))    # esce a tempo dopo 1 ora
        self.assertEqual(len(tr), 2)                           # il secondo (dopo 2 ore) cade nel cooldown di 24 ore
        self.assertEqual(cnt.get("cooldown"), 1)
        tr, cnt = E.run_variant(m, lv, c, E.TradeCfg(K=192, rr_su=None))  # aperto 48 ore: gli altri «occupato»
        self.assertEqual(len(tr), 2)                           # il terzo (dopo 50 ore) entra: chiuso il primo
        self.assertEqual(cnt.get("occupato"), 1)


class TestConto(unittest.TestCase):
    def test_replay_e_dd(self):
        tr = [dict(day=D0, t_in=D0 * 1440 + 10, t_out=D0 * 1440 + 3000, r_eq=0.02, R=2.0, R_lordo=2.0, marks=[(D0, -0.01)],
                   hit_t1=True, reason="target", capped=False, funding=0.0, fees=0.0, dist_pct=0.02),
              dict(day=D0 + 3, t_in=(D0 + 3) * 1440, t_out=(D0 + 3) * 1440 + 50, r_eq=-0.01, R=-1.0, R_lordo=-1.0,
                   marks=[], hit_t1=False, reason="stop", capped=False, funding=0.0, fees=0.0, dist_pct=0.02)]
        bal, pnl = E.replay(tr, D0, D0 + 5)
        self.assertAlmostEqual(bal[0], 9900.0)
        self.assertAlmostEqual(bal[2], 10200.0)
        self.assertAlmostEqual(pnl[1][1], -102.0)
        x = E.metrics(tr, D0, D0 + 5)
        self.assertAlmostEqual(x["final"], 10098.0)
        self.assertAlmostEqual(x["dd"], -0.01)
        self.assertAlmostEqual(x["pf"], 200 / 102)

    def test_holm_e_anno(self):
        h = E.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": float("nan")})
        self.assertAlmostEqual(h["a"], 0.04)
        self.assertAlmostEqual(h["c"], 0.09)
        self.assertAlmostEqual(h["b"], 0.09)
        self.assertEqual(h["d"], 1.0)
        yt = {2020: dict(ret=0.5), 2021: dict(ret=-0.1), 2022: dict(ret=0.1)}
        self.assertAlmostEqual(E.senza_anno_migliore(yt), 0.9 * 1.1 - 1)
        self.assertAlmostEqual(E.p_placebo(0.5, np.array([0.1, 0.6, np.nan, 0.2])), 3 / 5)


class TestPlacebo(unittest.TestCase):
    def test_sposta_livelli_conserva_le_distanze(self):
        rng = np.random.default_rng(1)
        lv = {D0 + i: np.array([90.0, 95.0, 101.0, 104.0]) * (1 + 0.001 * i) for i in range(25)}
        sp = E.sposta_livelli(lv, rng, 10)
        z = []
        for d in lv:
            np.testing.assert_allclose(np.diff(np.log(sp[d])), np.diff(np.log(lv[d])))
            G = np.median(np.diff(np.log(lv[d])))
            z.append(float(np.log(sp[d][0] / lv[d][0]) / G))
        self.assertTrue(all(0.2 <= abs(x) <= 0.5 for x in z))
        blocchi = {}
        for d, x in zip(lv, z):
            blocchi.setdefault(d // 10, set()).add(round(x, 12))
        self.assertTrue(all(len(s) == 1 for s in blocchi.values()))

    def test_placebo_ingressi_stessa_geometria(self):
        m = E.synthetic_market("A", days=30, seed=2)
        tc = E.TradeCfg()
        i_e = 20 * E.DAY + E.BAR + 1
        raw = float(m.O[i_e])
        tr = E.simula_trade(m, i_e, raw, raw * 1.02, [(0.5, raw * 0.97), (0.5, raw * 0.95)], -1, tc,
                            extra=dict(atr_pct=0.002))
        cand = {"A": E.entry_candidates(m, m.day0 + 15, m.day0 + 28)}
        obs, p, st = E.placebo_ingressi({"A": m}, [tr], cand, tc, B=30, seed=4)
        self.assertAlmostEqual(obs, tr["R"])
        self.assertTrue(0 < p <= 1)
        self.assertEqual(len(st), 30)


class TestBarre(unittest.TestCase):
    def test_barre_15m_e_validita(self):
        m = mercato_barre(np.arange(100, 300, dtype=float))
        self.assertEqual(m.Cb[5], 105.0)
        self.assertEqual(m.Ob[5], 104.0)
        n = m.n
        t = np.arange(n)
        keep = ~((t >= 15 * 7) & (t < 15 * 7 + 2))             # due minuti mancanti nella barra 7: non valida
        m2 = E.Market("X", (D0 * E.DAY + t)[keep], m.O[keep], m.H[keep], m.L[keep], m.C[keep], m.V[keep], m.fund_t,
                      m.fund_r)
        self.assertTrue(np.isnan(m2.Cb[7]))
        self.assertFalse(np.isnan(m2.Cb[8]))


if __name__ == "__main__":
    unittest.main(verbosity=1)
