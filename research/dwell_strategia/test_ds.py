"""Test di Dwell strategia (unittest: python3 -I research/dwell_strategia/test_ds.py). Solo dati costruiti a mano o sintetici
(eccezione dichiarata: il confronto della tendenza con radar/weekly.py usa una serie sintetica, non i dati del repo)."""
from __future__ import annotations

import math
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import ds_engine as D  # noqa: E402
import ds_levels as Z  # noqa: E402
import ds_run as RUN  # noqa: E402

E = D.E
D0 = 18262                                    # 01/01/2020 (mercoledì)


def mercato_minuti(close, high=None, low=None, funding=0.0, day0=D0):
    """Mercato a minuti: apertura = chiusura precedente, massimo/minimo dati o dagli estremi apertura/chiusura."""
    c = np.asarray(close, float)
    n = len(c)
    assert n % E.DAY == 0
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) if high is None else np.maximum(np.asarray(high, float), np.maximum(o, c))
    lo = np.minimum(o, c) if low is None else np.minimum(np.asarray(low, float), np.minimum(o, c))
    t = day0 * E.DAY + np.arange(n)
    ft = np.arange(day0 * E.DAY, day0 * E.DAY + n, 480)
    m = E.Market("T", t, o, h, lo, c, np.ones(n), ft, np.full(len(ft), funding))
    D.prepara_flusso(m)
    m.regime = {}
    return m


def oscilla(n, a=101.0, b=101.1):
    x = np.full(n, a)
    x[1::2] = b
    return x


def giorno_ordine():
    """Giorno 0 di riscaldamento (ATR15 = 0,1), giorno 1 con livelli 100 e 102 e prezzo dentro la cella."""
    c = np.r_[oscilla(E.DAY), oscilla(E.DAY)]
    return c, c.copy(), c.copy()


class TestZone(unittest.TestCase):
    def test_conteggio_soglia_mediana_e_unione(self):
        lv = {}
        for d in range(10):
            lv[D0 + d] = np.array([100.0 + 0.1 * (d % 3), 130.0])          # fascia di 100 ogni giorno, 130 ogni giorno
        lv[D0 + 3] = np.array([100.1, 101.3, 130.0])                        # 101,3: fascia vicina, un solo giorno
        z, cand = Z.zone_giornaliere(lv, [D0 + 10], Z.ZoneCfg(soglia=5, distanza=0.01), con_candidati=True)
        self.assertEqual(len(cand[D0 + 10]), 2)
        pz = dict((round(n), p) for p, n in cand[D0 + 10])
        self.assertIn(10, pz)
        # mediana pesata: prezzi 100,0 ×4, 100,1 ×3, 100,2 ×3 → 5° su 10 = 100,1
        self.assertAlmostEqual(min(p for p, n in cand[D0 + 10]), 100.1)
        np.testing.assert_allclose(z[D0 + 10], [100.1, 130.0])
        # soglia più alta di 10: nessuna zona
        self.assertEqual(len(Z.zone_giornaliere(lv, [D0 + 10], Z.ZoneCfg(soglia=11))[D0 + 10]), 0)
        # unione: due zone a meno dell'1% → resta quella con più giorni
        np.testing.assert_allclose(Z.unisci([100.0, 100.8, 103.0], [5, 9, 1], 0.01), [100.8, 103.0])

    def test_zone_causali(self):
        rng = np.random.default_rng(1)
        lv = {D0 + d: np.sort(np.exp(rng.uniform(np.log(90), np.log(110), 4))) for d in range(120)}
        z1 = Z.zone_giornaliere(lv, range(D0, D0 + 120), Z.ZoneCfg(soglia=20))
        lv2 = dict(lv)
        for d in range(60, 120):
            lv2[D0 + d] = lv[D0 + d] * 1.03
        z2 = Z.zone_giornaliere(lv2, range(D0, D0 + 120), Z.ZoneCfg(soglia=20))
        for d in range(D0, D0 + 61):                                          # il giorno 60 usa solo i giorni < 60
            np.testing.assert_array_equal(z1[d], z2[d])
        self.assertTrue(any(not np.array_equal(z1[d], z2[d]) for d in range(D0 + 61, D0 + 120)))

    def test_zone_come_grafico(self):
        sys.path.insert(0, ROOT)
        from radar import dwell_levels as RDL
        rng = np.random.default_rng(2)
        lv = {D0 + d: np.sort(np.exp(rng.uniform(np.log(9000), np.log(11000), 5))) for d in range(200)}
        dd = D0 + 200
        _, cand = Z.zone_giornaliere(lv, [dd], Z.ZoneCfg(soglia=20), con_candidati=True)
        seg = [[float(p), d, d] for d in lv for p in lv[d]]
        g = RDL.zone_storiche(seg, dd - 1, 0.01, 20)
        self.assertEqual(sorted(o["giorni"] for o in g), sorted(n for _, n in cand[dd]))
        for o in g:
            self.assertTrue(any(n == o["giorni"] and abs(p - o["prezzo"]) <= 0.051 for p, n in cand[dd]))


class TestCasuali(unittest.TestCase):
    def test_numero_intervallo_distanza(self):
        rng = np.random.default_rng(3)
        for _ in range(200):
            x = Z.livelli_casuali(rng, 100.0, 120.0, 6, 0.01)
            self.assertEqual(len(x), 6)
            self.assertTrue(x[0] >= 100.0 and x[-1] <= 120.0)
            self.assertTrue((np.diff(np.log(x)) >= math.log1p(0.01) - 1e-12).all())
        self.assertEqual(len(Z.livelli_casuali(rng, 100.0, 101.5, 6, 0.01)), 2)   # intervallo troppo stretto

    def test_uniforme_in_log_e_riproducibile(self):
        rng = np.random.default_rng(4)
        u = np.array([(math.log(Z.livelli_casuali(rng, 100.0, 200.0, 1, 0.01)[0]) - math.log(100)) / math.log(2)
                      for _ in range(4000)])
        self.assertAlmostEqual(u.mean(), 0.5, delta=0.02)
        self.assertAlmostEqual(np.mean(u < 0.25), 0.25, delta=0.03)
        a = Z.livelli_casuali(np.random.default_rng(9), 100, 200, 4, 0.01)
        b = Z.livelli_casuali(np.random.default_rng(9), 100, 200, 4, 0.01)
        np.testing.assert_array_equal(a, b)

    def test_placebo_livelli_stesso_numero(self):
        lv = {D0: np.array([100.0, 105.0, 111.0]), D0 + 1: np.array([]), D0 + 2: np.array([99.0, 120.0])}
        it = {D0: (95.0, 115.0), D0 + 2: (90.0, 125.0)}
        p = Z.placebo_livelli(lv, it, np.random.default_rng(5), 0.01)
        self.assertEqual([len(p[d]) for d in sorted(p)], [3, 0, 2])
        self.assertTrue(95.0 <= p[D0].min() and p[D0].max() <= 115.0)

    def test_intervalli_causali(self):
        m = mercato_minuti(np.r_[np.full(E.DAY, 100.0), np.full(E.DAY, 110.0), np.full(E.DAY, 90.0)])
        it10 = Z.intervalli_finestra(m.day0, m.Lb, m.Hb, m.giorni(), E.BPD, 10)
        itS = Z.intervalli_finestra(m.day0, m.Lb, m.Hb, m.giorni(), E.BPD, None)
        self.assertNotIn(D0, it10)                                            # nessuna barra prima del giorno 0
        self.assertEqual(it10[D0 + 2], (100.0, 110.0))                        # il giorno 2 (prezzo 90) non conta
        self.assertEqual(itS[D0 + 2], (100.0, 110.0))
        it1 = Z.intervalli_finestra(m.day0, m.Lb, m.Hb, m.giorni(), E.BPD, 1)
        self.assertEqual(it1[D0 + 2][0], 100.0)                               # finestra di 1 giorno: solo il giorno 1


class TestOrdine(unittest.TestCase):
    def _m(self, c, h, lo):
        return mercato_minuti(c, h, lo)

    def test_eseguito_al_livello_con_maker(self):
        c, h, lo = giorno_ordine()
        i = E.DAY + 100
        lo[i] = 99.9                                                          # tocca 100 dall'alto (stoppino)
        c[i + 200:] = 102.5                                                   # poi sale oltre il target 102
        m = self._m(c, h, lo)
        lv = {D0 + 1: np.array([100.0, 102.0])}
        cfg = D.DsCfg(ingresso="ord", slip=0.0)
        cands = D.candidati(m, lv, cfg)
        longs = [x for x in cands if x["side"] == 1]
        self.assertEqual(longs[0]["j"], i)
        tr, cnt = D.run(m, lv, cands, cfg)
        t = tr[0]
        self.assertEqual(t["side"], 1)
        self.assertAlmostEqual(t["entry"], 100.0)                             # eseguito AL livello, non all'apertura
        atr = float(m.atr15[i // E.BAR - 1])
        self.assertAlmostEqual(t["stop"], 100.0 - 3.0 * atr)
        self.assertEqual(t["reason"], "target")
        qty = min(0.01 / (100.0 - t["stop"]), 3.0 / 100.0)                   # nozionale massimo 3x
        self.assertEqual(t["capped"], 0.01 / (100.0 - t["stop"]) > 0.03)
        self.assertAlmostEqual(t["fees"], 0.0002 * qty * 100.0 + 0.0005 * qty * 102.0)
        self.assertAlmostEqual(t["R_lordo"], qty * 2.0 / 0.01)

    def test_serve_armamento_dall_altra_parte(self):
        c = np.r_[oscilla(E.DAY), np.full(E.DAY, 100.05)]                     # giorno 1 sempre entro lo 0,1% da 100
        lo = c.copy()
        lo[E.DAY + 300] = 99.9
        m = self._m(c, c.copy(), lo)
        lv = {D0 + 1: np.array([100.0, 102.0])}
        self.assertEqual([x for x in D.candidati(m, lv, D.DsCfg()) if x["side"] == 1], [])
        c[E.DAY + 100] = 100.2                                                # una chiusura oltre lo 0,1%: si arma
        m = self._m(c, c.copy(), lo)
        self.assertEqual([x["j"] for x in D.candidati(m, lv, D.DsCfg()) if x["side"] == 1], [E.DAY + 300])

    def test_ritardo_e_cancellazione_sul_target(self):
        c, h, lo = giorno_ordine()
        c[E.DAY:] = 100.05                                                    # entro lo 0,1%: non armato
        a = E.DAY + 50
        c[a] = 100.5                                                          # unico armamento
        lo[a + 1] = 99.95                                                     # tocca il livello nel minuto dopo
        m = self._m(c, h, lo)
        lv = {D0 + 1: np.array([100.0, 102.0])}
        j0 = [x["j"] for x in D.candidati(m, lv, D.DsCfg(delay=0)) if x["side"] == 1]
        self.assertEqual(j0, [a + 1])                                         # ritardo 0: attivo da a + 1
        self.assertEqual([x for x in D.candidati(m, lv, D.DsCfg(delay=1)) if x["side"] == 1], [])   # attivo da a + 2
        # target toccato e discesa nel minuto subito dopo: con ritardo 1 l'ordine non è ancora rimesso
        c, h, lo = giorno_ordine()
        c[E.DAY:] = 101.0
        w = E.DAY + 400
        h[w] = 102.1                                                          # tocca il target: cancella
        lo[w + 1] = 99.9
        m = self._m(c, h, lo)
        js = [x["j"] for x in D.candidati(m, lv, D.DsCfg(delay=1)) if x["side"] == 1]
        self.assertNotIn(w + 1, js)
        js0 = [x["j"] for x in D.candidati(m, lv, D.DsCfg(delay=0)) if x["side"] == 1]
        self.assertIn(w + 1, js0)                                             # ritardo 0: riarmato alla chiusura di w

    def test_cancellato_a_fine_giorno(self):
        c = np.r_[oscilla(E.DAY), oscilla(E.DAY), oscilla(E.DAY)]
        lo = c.copy()
        lo[2 * E.DAY] = 99.9                                                  # primo minuto del giorno 2
        m = self._m(c, c.copy(), lo)
        lv = {D0 + 1: np.array([100.0, 102.0])}                               # livelli solo nel giorno 1
        self.assertEqual([x for x in D.candidati(m, lv, D.DsCfg(delay=0)) if x["side"] == 1], [])

    def test_stop_nel_minuto_di_esecuzione(self):
        c, h, lo = giorno_ordine()
        i = E.DAY + 100
        lo[i] = 99.0                                                          # esegue a 100 e scende oltre lo stop
        h[i] = 102.0                                                          # nello stesso minuto anche il target: non conta
        m = self._m(c, h, lo)
        lv = {D0 + 1: np.array([100.0, 102.0])}
        cfg = D.DsCfg(slip=0.0, fee=0.0, fee_maker=0.0)
        tr = D.run(m, lv, D.candidati(m, lv, cfg), cfg)[0]
        t = [x for x in tr if x["side"] == 1][0]
        self.assertEqual(t["reason"], "stop")
        dist = 100.0 - t["stop"]
        self.assertAlmostEqual(t["R"], -min(0.01 / dist, 0.03) * dist / 0.01)   # -1R (meno se il nozionale è al tetto)

    def test_penetrazione_stress(self):
        c, h, lo = giorno_ordine()
        lo[E.DAY + 100] = 99.97                                               # passa il livello dello 0,03%
        m = self._m(c, h, lo)
        lv = {D0 + 1: np.array([100.0, 102.0])}
        self.assertTrue([x for x in D.candidati(m, lv, D.DsCfg()) if x["side"] == 1])
        self.assertFalse([x for x in D.candidati(m, lv, D.DsCfg(penetrazione=0.0005)) if x["side"] == 1])

    def test_short_speculare(self):
        c, h, lo = giorno_ordine()
        i = E.DAY + 100
        h[i] = 102.1
        m = self._m(c, h, lo)
        lv = {D0 + 1: np.array([100.0, 102.0])}
        s = [x for x in D.candidati(m, lv, D.DsCfg()) if x["side"] == -1]
        self.assertEqual((s[0]["j"], s[0]["level"], s[0]["target"]), (i, 102.0, 100.0))


class TestSimulazione(unittest.TestCase):
    def test_stop_prima_del_target_stesso_minuto(self):
        m = mercato_minuti(np.full(E.DAY, 100.0))
        cfg = D.DsCfg(slip=0.0, fee=0.0)
        m.H[210], m.L[210] = 103.0, 97.0
        t = D.simula(m, 200, 100.0, 100.0, 98.0, 102.0, 1, cfg, 0.0, 192 * 15)
        self.assertEqual(t["reason"], "stop")
        self.assertAlmostEqual(t["R"], -1.0)
        m.L[210] = 99.0                                                       # solo target
        t = D.simula(m, 200, 100.0, 100.0, 98.0, 102.0, 1, cfg, 0.0, 192 * 15)
        self.assertEqual(t["reason"], "target")
        self.assertAlmostEqual(t["R"], 1.0)

    def test_rientro_prima_dello_stop_e_tempo(self):
        c = np.full(E.DAY, 101.0)
        m = mercato_minuti(c)
        cfg = D.DsCfg(slip=0.0, fee=0.0, delay=1)
        b = 20
        m.C[(b + 1) * E.BAR - 1] = 99.5                                       # la barra 20 chiude sotto il livello 100
        m.refresh()
        t = D.simula(m, 15 * 15, 101.0, 101.0, 98.0, 104.0, 1, cfg, 0.0, 192 * 15, rientro=(100.0, 15))
        self.assertEqual(t["reason"], "rientro")
        self.assertEqual(t["t_out"] - m.m0, (b + 1) * E.BAR + 1)
        m2 = mercato_minuti(c)
        t = D.simula(m2, 100, 101.0, 101.0, 98.0, 104.0, 1, replace(cfg, K=4), 0.0, 4 * 15, rientro=(100.0, 7))
        self.assertEqual(t["reason"], "tempo")

    def test_funding_segno(self):
        m = mercato_minuti(np.full(2 * E.DAY, 100.0), funding=0.0001)
        cfg = D.DsCfg(slip=0.0, fee=0.0)
        t = D.simula(m, 10, 100.0, 100.0, 102.0, 95.0, -1, cfg, 0.0, 600)   # short attraversa il settlement delle 08:00
        self.assertGreater(t["funding"], 0)
        t = D.simula(m, 10, 100.0, 100.0, 98.0, 105.0, 1, cfg, 0.0, 600)
        self.assertLess(t["funding"], 0)


class TestRottura(unittest.TestCase):
    def test_rottura_long_e_geometria(self):
        c = np.r_[oscilla(E.DAY, 100.5, 100.6), oscilla(E.DAY, 100.5, 100.6)]
        b = E.BPD + 40
        c[(b + 1) * E.BAR - 1] = 101.4                                         # chiude oltre 101 + 1 ATR (0,1)
        c[(b + 1) * E.BAR:] = 101.4
        m = mercato_minuti(c)
        lv = {D0 + 1: np.array([99.0, 101.0, 103.0])}
        cs = D.candidati(m, lv, D.DsCfg(ingresso="rott"))
        self.assertEqual([(x["b_dec"], x["side"], x["level"]) for x in cs], [(b, 1, 101.0)])
        g = D.geometria_rottura(lv[D0 + 1], 101.0, 1, 101.4, 0.1, 0.1)
        self.assertAlmostEqual(g["t1"], 103.0)
        self.assertAlmostEqual(g["stop"], 99.0 - 0.01)
        tr = D.run(m, lv, cs, D.DsCfg(ingresso="rott"))[0]
        self.assertEqual(tr[0]["t_in"] - m.m0, (b + 1) * E.BAR + 1)
        # soglia non raggiunta: nessuna rottura
        c2 = c.copy()
        c2[(b + 1) * E.BAR - 1:] = 101.05
        self.assertEqual(D.candidati(mercato_minuti(c2), lv, D.DsCfg(ingresso="rott")), [])


class TestCausalita(unittest.TestCase):
    def test_nessun_look_ahead(self):
        E.WICK, w0 = 0.0, E.WICK
        try:
            m = D.mercato_sintetico("S", 40, seed=5)
            lv = E.livelli_mercato(m, D.dlv.LevelCfg())
            for ing in ("ord", "conf", "rott"):
                cfg = D.DsCfg(ingresso=ing)
                c1 = [x for x in D.candidati(m, lv, cfg) if not x["ambiguo"]]
                self.assertTrue(c1, ing)
                k = len(c1) // 2
                tcut = c1[k]["j"] + 1 if ing == "ord" else (c1[k]["b_dec"] + 1) * E.BAR
                m2 = D.mercato_sintetico("S", 40, seed=5)
                rng = np.random.default_rng(6)
                f = np.exp(rng.normal(0, 0.01, m2.n - tcut))
                for arr in (m2.O, m2.H, m2.L, m2.C):
                    arr[tcut:] = arr[tcut:] * f
                m2.refresh()
                c2 = [x for x in D.candidati(m2, lv, cfg) if not x["ambiguo"]]
                key = (lambda x: (x["j"], x["side"], x["level"], x["a"])) if ing == "ord" else \
                    (lambda x: (x["b_dec"], x["side"], x["level"]))
                self.assertEqual([key(x) for x in c1[:k + 1]], [key(x) for x in c2[:k + 1]], ing)
            # livelli L10 e zone: il giorno d non dipende dai prezzi dalla sua mezzanotte
            d = m.day0 + 25
            m3 = D.mercato_sintetico("S", 40, seed=5)
            for arr in (m3.O, m3.H, m3.L, m3.C):
                arr[(d - m3.day0) * E.DAY:] *= 1.05
            m3.refresh()
            lv3 = E.livelli_mercato(m3, D.dlv.LevelCfg())
            np.testing.assert_array_equal(lv[d], lv3[d])
            z1 = Z.zone_giornaliere(lv, [d], Z.ZoneCfg(soglia=3))
            z3 = Z.zone_giornaliere(lv3, [d], Z.ZoneCfg(soglia=3))
            np.testing.assert_array_equal(z1[d], z3[d])
        finally:
            E.WICK = w0

    def test_conf_identico_a_V1(self):
        m = D.mercato_sintetico("S", 80, seed=7)
        lv = E.livelli_mercato(m, D.dlv.LevelCfg())
        cfg = D.DsCfg(ingresso="conf")
        a = D.run(m, lv, D.candidati(m, lv, cfg), cfg)[0]
        b = E.run_variant(m, lv, E.scan(m, lv, E.SigCfg()), E.TradeCfg())[0]
        self.assertTrue(len(a) > 0)
        self.assertEqual([(t["t_in"], t["R"]) for t in a], [(t["t_in"], t["R"]) for t in b])


class TestFiltri(unittest.TestCase):
    def test_regime_come_radar(self):
        import pandas as pd
        sys.path.insert(0, ROOT)
        from radar import weekly as W
        rng = np.random.default_rng(8)
        idx = pd.date_range("2019-09-01", "2022-06-30", freq="D")
        cl = 10000 * np.exp(np.cumsum(rng.normal(0.001, 0.03, len(idx))))
        f = pd.DataFrame({"open": cl, "high": cl * 1.01, "low": cl * 0.99, "close": cl, "pf14z": 0.0, "funding": 0.0},
                         index=idx)
        w = W.weekly_bars(f)
        up = (w["close"] > w["sma"]) & (w["ema20"] > w["ema20"].shift(1))
        dn = (w["close"] < w["sma"]) & (w["sma"] < w["sma"].shift(4)) & (w["ema20"] < w["ema20"].shift(1))
        reg = D.regime_settimanale(idx, cl)
        n_lr = 0
        for S, u, dd in zip(w.index, up, dn):
            g = int(np.datetime64(S.date(), "D").astype(int))
            exp = 1 if u else (-1 if dd else 0)
            self.assertEqual(reg[g + 1], exp)                                  # lunedì dopo la domenica S
            self.assertEqual(reg[g + 7], exp)                                  # domenica successiva: ancora S
            n_lr += exp != 0
        self.assertGreater(n_lr, 20)

    def test_folla(self):
        m = mercato_minuti(np.full(40 * E.DAY, 100.0))
        m.fund_r = np.full(len(m.fund_t), 0.0001)
        m.fund_r[-3:] = 0.0003                                                # ultimi 3 settlement più alti della media
        D.prepara_flusso(m)
        m.oi_t = np.arange(m.m0, m.m0 + m.n, 5, dtype=np.int64)
        m.oi_v = np.linspace(1.0, 2.0, len(m.oi_t))                           # OI in aumento
        D.prepara_flusso(m)
        t = int(m.fund_t[-1]) + 10
        self.assertEqual(D.folla(m, t)[0], 1.0)                               # long affollati
        self.assertTrue(D.filtro_ok(m, -1, t, "F", "ord"))                    # rimbalzo short contro la folla
        self.assertFalse(D.filtro_ok(m, 1, t, "F", "ord"))
        self.assertTrue(D.filtro_ok(m, 1, t, "F", "rott"))                    # rottura long con la folla
        self.assertEqual(D.folla(m, int(m.fund_t[-3]) - 1)[0], 0.0)           # prima dei 3 settlement alti: fdev = 0
        m.oi_v = m.oi_v[::-1].copy()                                          # OI in calo
        self.assertEqual(D.folla(m, t)[0], 0.0)
        # causalità dell'OI: un campione a t - 4 minuti non si usa
        m.oi_v = np.linspace(1.0, 2.0, len(m.oi_t))
        tt = int(m.oi_t[-100]) + 4
        v1 = D.folla(m, tt)[0]
        m.oi_v[-100] = 1e9
        self.assertEqual(D.folla(m, tt)[0], v1)
        # dato mancante: sconosciuto, nessun trade
        m.oi_t, m.oi_v = m.oi_t[:10], m.oi_v[:10]
        self.assertTrue(np.isnan(D.folla(m, t)[0]))
        self.assertFalse(D.filtro_ok(m, 1, t, "F", "rott"))

    def test_filtro_T_nei_trade_e_nel_placebo(self):
        m = D.mercato_sintetico("S", 60, seed=9)
        m.regime = {d: -1 for d in m.giorni()}
        lv = E.livelli_mercato(m, D.dlv.LevelCfg())
        for ing in ("ord", "conf", "rott"):
            cfg = D.DsCfg(ingresso=ing, filtro="T")
            tr = D.run(m, lv, D.candidati(m, lv, cfg), cfg)[0]
            self.assertTrue(all(t["side"] == -1 for t in tr), ing)
        pool = D.bacini(m, m.day0 + 11, m.day0 + 59, 1, "T", "ord")
        self.assertEqual(len(pool["b"]), 0)
        self.assertGreater(len(D.bacini(m, m.day0 + 11, m.day0 + 59, -1, "T", "ord")["b"]), 1000)


class TestPlacebo(unittest.TestCase):
    def test_placebo_b_stessa_geometria(self):
        m = D.mercato_sintetico("S", 60, seed=10)
        lv = E.livelli_mercato(m, D.dlv.LevelCfg())
        for ing in ("ord", "conf", "rott"):
            cfg = D.DsCfg(ingresso=ing)
            tr = D.run(m, lv, D.candidati(m, lv, cfg), cfg)[0][:5]
            pools = {("S", s): D.bacini(m, m.day0 + 11, m.day0 + 59, s, None, ing) for s in (1, -1)}
            obs, p, st = D.placebo_ingressi({"S": m}, tr, pools, cfg, B=30, seed=1)
            self.assertAlmostEqual(obs, np.mean([t["R"] for t in tr]))
            self.assertTrue(0 < p <= 1 and np.isfinite(st).sum() > 20, ing)

    def test_placebo_a_livelli_casuali_pipeline(self):
        m = D.mercato_sintetico("S", 60, seed=11)
        lv = E.livelli_mercato(m, D.dlv.LevelCfg())
        it = Z.intervalli_finestra(m.day0, m.Lb, m.Hb, m.giorni(), E.BPD, 10)
        p = Z.placebo_livelli(lv, it, np.random.default_rng(1), 0.01)
        self.assertEqual({d: len(v) for d, v in lv.items()}, {d: len(v) for d, v in p.items()})
        for d in p:
            if len(p[d]):
                self.assertTrue(it[d][0] <= p[d].min() and p[d].max() <= it[d][1])


class TestConti(unittest.TestCase):
    def test_metriche_errore_standard(self):
        tr = []
        for k, R in enumerate([1.0, -1.0, 2.0, -1.0]):
            tr.append(dict(day=D0 + k, t_in=(D0 + k) * E.DAY, t_out=(D0 + k) * E.DAY + 60, r_eq=R * 0.01, R=R,
                           R_lordo=R, marks=[], hit_t1=R > 0, reason="x", capped=False, funding=0.0, fees=0.0,
                           dist_pct=0.01))
        x = D.metrics(tr, D0, D0 + 10)
        self.assertAlmostEqual(x["meanR"], 0.25)
        self.assertAlmostEqual(x["seR"], np.std([1, -1, 2, -1], ddof=1) / 2)
        self.assertAlmostEqual(x["dur_h"], 1.0)
        w = D.without_best(tr, D0, D0 + 10, k=1)
        self.assertEqual(w["n"], 3)

    def test_varianti_e_holm(self):
        self.assertEqual(len(RUN.VARIANTI), 18)
        h = E.holm({f"v{i}": (0.002 if i == 0 else 0.5) for i in range(18)})
        self.assertAlmostEqual(h["v0"], 0.036)

    def test_criteri_verdetto(self):
        def mm(ret=0.1, pf=1.3, n=80, se=0.05):
            return dict(ret=ret, pf=pf, n=n, seR=se)
        r = dict(m={(d, "base", c): mm() for d in RUN.DELAYS for c in ("sviluppo", "prova")})
        r["m"][(1, "stress", "prova")] = mm()
        r["holm"] = {(pl, c): 0.01 for pl in ("a", "b") for c in ("sviluppo", "prova")}
        r["wb3"] = {c: mm() for c in ("sviluppo", "prova")}
        r["senza_anno"] = 0.05
        r["asset"] = {(a, c): mm() for a in RUN.SYMS for c in ("sviluppo", "prova")}
        r["vicini_ok"] = 0.8
        self.assertEqual(RUN.criteri(r)["verdetto"], "passa")
        r["holm"][("b", "prova")] = 0.2
        self.assertEqual(RUN.criteri(r)["verdetto"], "resta ipotesi")
        r["m"][(5, "base", "prova")] = mm(ret=-0.01)
        self.assertEqual(RUN.criteri(r)["verdetto"], "respinta")


class TestGit(unittest.TestCase):
    def test_fase2_rifiutata_se_non_committato(self):
        with tempfile.TemporaryDirectory() as d:
            run = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, check=True)  # noqa: E731
            run("init", "-q")
            run("config", "user.email", "t@t")
            run("config", "user.name", "t")
            f = os.path.join(d, "PREREG.md")
            with open(f, "w") as h:
                h.write("a\n")
            with self.assertRaises(SystemExit):
                RUN.controlla_commit([f])                                     # non tracciato
            run("add", "PREREG.md")
            run("commit", "-qm", "x")
            RUN.controlla_commit([f])                                         # committato: nessun errore
            with open(f, "a") as h:
                h.write("b\n")
            with self.assertRaises(SystemExit):
                RUN.controlla_commit([f])                                     # modificato


if __name__ == "__main__":
    unittest.main(verbosity=1)
