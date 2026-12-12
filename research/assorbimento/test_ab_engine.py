"""Test del motore assorbimento su dati SINTETICI (python3 -I test_ab_engine.py). Nessun dato reale."""
import dataclasses
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_engine as E  # noqa: E402

D0 = 18262                       # 2020-01-01
DAY, HOUR = E.DAY, E.HOUR


def calm(days=3, price=100.0, fund=None):
    """Mercato fermo: ogni minuto O = C = price, H = price + 0.5, L = price - 0.5 -> ATR14 1h = 1,0."""
    n = days * DAY
    t = D0 * DAY + np.arange(n)
    o = np.full(n, price)
    ft, fr = (np.array([], np.int64), np.array([])) if fund is None else fund
    return E.Market("T", t, o, o + 0.5, o - 0.5, o.copy(), np.zeros(n), ft, fr, t, np.zeros(n))


def ev_at(i, side=1, level=102.0, ext=98.0, atr=1.0):
    return dict(i=i, side=side, level=level, ext=ext, atr=atr, z=-4.0, r=-0.001, rhat=-0.01, clv=0.5)


def setbar(m, i, o=None, h=None, l=None, c=None):
    if o is not None:
        m.O[i] = o
    if h is not None:
        m.H[i] = h
    if l is not None:
        m.L[i] = l
    if c is not None:
        m.C[i] = c


I0 = DAY + 600                   # istante di decisione usato nei test a mano (multiplo di 15)


class Evento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = E.synthetic_market("S", days=260, seed=3, start_day=D0, n_abs=30, n_prop=30, effect=0.0)
        cls.cfg = E.SigCfg()
        cls.sc = E.scan(cls.m, cls.cfg)

    def test_rileva_gli_episodi_piantati_e_li_classifica(self):
        ab = {e["i"] for e in E.events(self.m, self.cfg)}
        non = {e["i"] for e in E.events(self.m, dataclasses.replace(self.cfg, absorbed=False))}
        pa = [i for k, i in self.m.planted if k == "abs"]
        pp = [i for k, i in self.m.planted if k == "prop"]
        self.assertGreaterEqual(len(pa), 20)
        self.assertEqual(sum(i in ab for i in pa), len(pa))        # tutti gli assorbimenti piantati
        self.assertEqual(sum(i in non for i in pp), len(pp))       # tutti gli sweep proporzionali
        self.assertFalse(ab & non)

    def test_mercato_senza_episodi_assorbimenti_rari(self):
        """Passeggiata casuale senza episodi piantati: gli assorbimenti sono rari (meno di uno ogni 20 giorni)."""
        m = E.synthetic_market("N", days=200, seed=4, start_day=D0)
        self.assertLessEqual(len(E.episodes(E.events(m, self.cfg), 60)), 10)

    def test_condizioni_ricalcolate_a_mano(self):
        """z-score, regressione, sweep e livelli ricalcolati con numpy puro sulle sole finestre precedenti."""
        m, sc, cfg = self.m, self.sc, self.cfg
        self.assertGreater(len(sc["i"]), 20)
        for j in np.linspace(0, len(sc["i"]) - 1, 12).astype(int):
            i = int(sc["i"][j])
            ends = i - cfg.W - 15 * np.arange(2880)                 # finestre della storia: finiscono <= i - W
            ends = ends[ends - cfg.W >= 0]
            Dh = np.array([m.D[e - 60:e].sum() for e in ends]) / 1e6
            rh = np.array([math.log(m.C[e - 1] / m.O[e - 60]) for e in ends])
            Dw = m.D[i - 60:i].sum() / 1e6
            z = (Dw - Dh.mean()) / Dh.std(ddof=1)
            b, a = np.polyfit(Dh, rh, 1)
            r = math.log(m.C[i - 1] / m.O[i - 60])
            self.assertAlmostEqual(sc["z"][j], z, places=6)
            self.assertAlmostEqual(sc["rhat"][j], a + b * Dw, places=8)
            self.assertAlmostEqual(sc["r"][j], r, places=10)
            self.assertLessEqual(z, -cfg.k)
            lowW, lowP = m.L[i - 60:i].min(), m.L[i - 60 - 1440:i - 60].min()
            self.assertLess(lowW, lowP)                              # nuovo minimo rispetto alle 24 ore prima
            self.assertEqual(sc["ext"][j], lowW)
            self.assertEqual(sc["level"][j], m.H[i - 60:i].max())
            self.assertEqual(sc["atr"][j], m.atr1h[i // 60 - 1])
            self.assertEqual(sc["absorbed"][j], int(r >= cfg.frac * (a + b * Dw)))

    def test_nessun_look_ahead(self):
        """Stravolgere prezzi, delta e spot da un certo minuto in poi non cambia nessun evento precedente."""
        m = E.synthetic_market("S", days=260, seed=3, start_day=D0, n_abs=30, n_prop=30, effect=0.0)
        cut = int(self.sc["i"][len(self.sc["i"]) // 2])
        rng = np.random.default_rng(0)
        for x in (m.O, m.H, m.L, m.C):
            x[cut:] *= 1.7
        m.D[cut:] = rng.normal(0, 1e9, m.n - cut)
        m.SD[cut:] = 1e9
        m.refresh()
        s2 = E.scan(m, self.cfg)
        k1, k2 = self.sc["i"] <= cut, s2["i"] <= cut
        self.assertGreater(k1.sum(), 5)
        for key in ("i", "z", "r", "rhat", "clv", "absorbed", "level", "ext", "atr"):
            self.assertTrue(np.array_equal(self.sc[key][k1], s2[key][k2]), key)

    def test_minuto_mancante_nella_finestra_nessun_evento(self):
        m = E.synthetic_market("S", days=260, seed=3, start_day=D0, n_abs=30, n_prop=30, effect=0.0)
        i = int(self.sc["i"][10])
        m.D[i - 30] = np.nan
        m.refresh()
        self.assertNotIn(i, set(E.scan(m, self.cfg)["i"].tolist()))

    def test_misura_alternativa_meta_alta_del_range(self):
        cfg = dataclasses.replace(self.cfg, measure="clv")
        sc = E.scan(self.m, cfg)
        for j in range(0, len(sc["i"]), 7):
            i = int(sc["i"][j])
            lo, hi = self.m.L[i - 60:i].min(), self.m.H[i - 60:i].max()
            self.assertEqual(sc["absorbed"][j], int((self.m.C[i - 1] - lo) / (hi - lo) >= 0.5))

    def test_speculare_short(self):
        """Mercato riflesso (prezzi K/P, delta cambiato di segno): gli eventi short coincidono con quelli long."""
        m = self.m
        K = 1e9
        t = m.m0 + np.arange(m.n)
        mm = E.Market("R", t, K / m.O, K / m.L, K / m.H, K / m.C, -m.D, m.fund_t, m.fund_r, t, -m.SD)
        a = E.scan(m, self.cfg)
        b = E.scan(mm, dataclasses.replace(self.cfg, side=-1))
        self.assertTrue(np.array_equal(a["i"], b["i"]))
        self.assertTrue(np.array_equal(a["absorbed"], b["absorbed"]))
        self.assertTrue(np.allclose(a["z"], b["z"]))
        self.assertTrue(np.allclose(b["ext"], K / a["ext"]))          # estremo: massimo della finestra riflessa
        self.assertTrue(np.allclose(b["level"], K / a["level"]))      # livello: minimo della finestra riflessa

    def test_chiave_della_cache_con_tutti_i_parametri(self):
        m = E.synthetic_market("S", days=120, seed=5, start_day=D0, n_abs=12, n_prop=12)
        base = E.SigCfg()
        E.events(m, base)
        alt = dict(side=-1, W=30, grid=5, k=2.0, sweep_h=12, measure="clv", frac=0.9, clv_min=0.8, look_days=20,
                   min_hist=0.5, min_sweep=0.5, absorbed=False)
        self.assertEqual(set(alt), {f.name for f in dataclasses.fields(E.SigCfg)})   # nessun campo dimenticato
        for name, val in alt.items():
            cfg = dataclasses.replace(base, **{name: val})
            self.assertNotEqual(cfg, base, name)
            n0 = len(m._ev)
            got = E.events(m, cfg)
            self.assertEqual(len(m._ev), n0 + 1, name)                # voce nuova: nessun riuso di una cache vecchia
            fresh = E.synthetic_market("S", days=120, seed=5, start_day=D0, n_abs=12, n_prop=12)
            self.assertEqual(got, E.events(fresh, cfg), name)         # uguale al calcolo da zero
        self.assertIs(E.events(m, E.SigCfg()), E.events(m, base))     # stessa chiave: stessa voce

    def test_episodi(self):
        evs = [dict(i=x) for x in (100, 115, 130, 200, 260, 275)]
        self.assertEqual([e["i"] for e in E.episodes(evs, 60)], [100, 200, 260])


class Ingresso(unittest.TestCase):
    def test_A_rottura_del_massimo(self):
        m = calm()
        setbar(m, I0 + 3, h=102.4)
        a = E.attempt_entry(m, ev_at(I0), E.TradeCfg(entry="A", delay=1))
        self.assertEqual(a["stato"], "ingresso")
        self.assertEqual(a["i_e"], I0 + 3)
        self.assertAlmostEqual(a["stop"], 98.0 - 0.1)                 # minimo della finestra - 0,1 ATR
        self.assertAlmostEqual(a["fill"], 102.0 * 1.0002)             # eseguito al livello, peggiorato dello slippage
        self.assertFalse(a["full_bar"])

    def test_A_ritardo_ignora_la_rottura_prima_dell_ordine(self):
        m = calm()
        setbar(m, I0 + 3, h=102.4)
        setbar(m, I0 + 10, h=102.2)
        a = E.attempt_entry(m, ev_at(I0), E.TradeCfg(entry="A", delay=5))
        self.assertEqual((a["stato"], a["i_e"]), ("ingresso", I0 + 10))
        a0 = E.attempt_entry(m, ev_at(I0), E.TradeCfg(entry="A", delay=0))
        self.assertEqual(a0["i_e"], I0 + 3)

    def test_A_apertura_oltre_il_livello_eseguito_all_apertura(self):
        m = calm()
        setbar(m, I0 + 3, o=102.6, h=103.0, l=102.5, c=102.8)
        a = E.attempt_entry(m, ev_at(I0), E.TradeCfg(entry="A"))
        self.assertAlmostEqual(a["fill"], 102.6 * 1.0002)
        self.assertTrue(a["full_bar"])

    def test_A_annullato_se_lo_stop_e_toccato_prima(self):
        m = calm()
        setbar(m, I0 + 2, l=97.8)
        setbar(m, I0 + 3, h=102.4)
        a = E.attempt_entry(m, ev_at(I0), E.TradeCfg(entry="A"))
        self.assertEqual((a["stato"], a["libero"]), ("annullato", I0 + 3))
        m2 = calm()                                                    # anche fra la decisione e l'ordine
        setbar(m2, I0, l=97.0)
        self.assertEqual(E.attempt_entry(m2, ev_at(I0), E.TradeCfg(entry="B", delay=1))["stato"], "annullato")

    def test_A_scaduto_dopo_M_ore(self):
        m = calm()
        setbar(m, I0 + 240, h=103.0)                                  # un minuto dopo la scadenza
        a = E.attempt_entry(m, ev_at(I0), E.TradeCfg(entry="A", M_h=4))
        self.assertEqual((a["stato"], a["libero"]), ("scaduto", I0 + 240))
        setbar(m, I0 + 239, h=103.0)
        self.assertEqual(E.attempt_entry(m, ev_at(I0), E.TradeCfg(entry="A", M_h=4))["i_e"], I0 + 239)

    def test_A_rottura_e_stop_nello_stesso_minuto_e_una_perdita(self):
        m = calm()
        setbar(m, I0 + 3, h=102.5, l=97.0)
        tc = E.TradeCfg(entry="A")
        a = E.attempt_entry(m, ev_at(I0), tc)
        self.assertEqual(a["stato"], "ingresso")
        r = E.simulate(m, a["i_e"], a["fill"], a["stop"], 1, tc, a["full_bar"])
        self.assertEqual(r["reason"], "stop")
        self.assertAlmostEqual(r["exit"], 97.9 * (1 - 0.0002))
        self.assertLess(r["R"], -1.0)

    def test_B_subito_e_distanza_minima(self):
        m = calm()
        tc = E.TradeCfg(entry="B", delay=1)
        a = E.attempt_entry(m, ev_at(I0), tc)
        self.assertEqual((a["stato"], a["i_e"]), ("ingresso", I0 + 1))
        self.assertAlmostEqual(a["fill"], 100.0 * 1.0002)
        setbar(m, I0, l=99.9)
        setbar(m, I0 + 1, l=99.9)
        near = E.attempt_entry(m, ev_at(I0, ext=99.7), tc)             # stop 99,6: distanza 0,42 < 0,5 ATR
        self.assertEqual(near["stato"], "stretto")
        setbar(m, I0, o=101.0, h=101.2, l=100.6, c=100.7)
        setbar(m, I0 + 1, o=100.3, h=100.5, l=100.2, c=100.3)
        over = E.attempt_entry(m, ev_at(I0, ext=100.4, atr=0.0), tc)   # apre già sotto lo stop (100,4)
        self.assertEqual(over["stato"], "oltre_stop")

    def test_conferma_spot(self):
        m = calm()
        ev = ev_at(I0)
        pos, neg = E.TradeCfg(entry="B", spot="pos", S=15), E.TradeCfg(entry="B", spot="neg", S=15)
        m.SD[I0:I0 + 15] = 10.0
        m.SD[I0 + 15:I0 + 60] = -1e9                                   # dopo la finestra di conferma: non conta
        m.SD[I0 - 60:I0] = -1e9                                        # prima: non conta
        a = E.attempt_entry(m, ev, pos)
        self.assertEqual((a["stato"], a["i_e"]), ("ingresso", I0 + 15 + 1))
        self.assertEqual(E.attempt_entry(m, ev, neg)["stato"], "spot_no")
        m.SD[I0:I0 + 15] = -10.0
        self.assertEqual(E.attempt_entry(m, ev, pos)["stato"], "spot_no")
        self.assertEqual(E.attempt_entry(m, ev, neg)["stato"], "ingresso")
        m.SD[I0 + 7] = np.nan                                          # minuto spot mancante: né conferma né controllo
        self.assertEqual(E.attempt_entry(m, ev, pos)["stato"], "spot_mancante")
        self.assertEqual(E.attempt_entry(m, ev, neg)["stato"], "spot_mancante")
        # short: la conferma è un delta spot negativo
        m.SD[I0:I0 + 15] = -10.0
        evs = ev_at(I0, side=-1, level=98.0, ext=102.0)
        self.assertEqual(E.attempt_entry(m, evs, pos)["stato"], "ingresso")

    def test_short_speculare(self):
        m = calm()
        setbar(m, I0 + 3, l=97.5)
        tc = E.TradeCfg(entry="A")
        a = E.attempt_entry(m, ev_at(I0, side=-1, level=98.0, ext=102.0), tc)
        self.assertEqual(a["stato"], "ingresso")
        self.assertAlmostEqual(a["stop"], 102.1)
        self.assertAlmostEqual(a["fill"], 98.0 * (1 - 0.0002))
        setbar(m, I0 + 9, l=89.0)                                      # target = fill - 2 * (stop - fill)
        r = E.simulate(m, a["i_e"], a["fill"], a["stop"], -1, tc, a["full_bar"])
        self.assertEqual(r["reason"], "target")
        self.assertAlmostEqual(r["target"], a["fill"] - 2 * (102.1 - a["fill"]))
        self.assertGreater(r["R"], 1.8)


class Uscite(unittest.TestCase):
    def setUp(self):
        self.m = calm()
        self.tc = E.TradeCfg(entry="B", slip=0.0, fee=0.0)
        self.i = I0 + 1

    def sim(self, tc=None, full=True, fill=100.0, stop=98.0, side=1):
        return E.simulate(self.m, self.i, fill, stop, side, tc or self.tc, full)

    def test_target_2R(self):
        setbar(self.m, self.i + 50, h=104.2)
        r = self.sim()
        self.assertEqual((r["reason"], r["t_out"]), ("target", self.m.m0 + self.i + 51))
        self.assertAlmostEqual(r["R"], 2.0)

    def test_stop_prima_del_target_nello_stesso_minuto(self):
        setbar(self.m, self.i + 50, h=104.5, l=97.5)
        r = self.sim()
        self.assertEqual(r["reason"], "stop")
        self.assertAlmostEqual(r["R"], -1.0)

    def test_apertura_oltre_lo_stop_esce_all_apertura(self):
        setbar(self.m, self.i + 50, o=96.0, h=96.5, l=95.5, c=96.0)
        r = self.sim()
        self.assertAlmostEqual(r["exit"], 96.0)
        self.assertAlmostEqual(r["R"], -2.0)

    def test_uscita_per_tempo_a_24_ore(self):
        setbar(self.m, self.i + 1440, o=101.0, h=101.5, l=100.5, c=101.0)
        r = self.sim()
        self.assertEqual((r["reason"], r["t_out"] - r["t_in"]), ("tempo", 1440))
        self.assertAlmostEqual(r["R"], 0.5)
        r12 = self.sim(dataclasses.replace(self.tc, T_h=12))
        self.assertEqual(r12["t_out"] - r12["t_in"], 720)

    def test_ingresso_a_meta_candela_il_target_non_vale_nel_minuto_d_ingresso(self):
        setbar(self.m, self.i, h=104.5)
        self.assertEqual(self.sim(full=True)["reason"], "target")
        self.assertEqual(self.sim(full=False)["reason"], "tempo")

    def test_commissioni_e_slippage(self):
        tc = E.TradeCfg(entry="B")                                     # 0,05% + 0,02% per lato
        setbar(self.m, self.i + 50, h=104.2)
        fill = 100.0 * 1.0002
        r = E.simulate(self.m, self.i, fill, 98.0, 1, tc, True)
        qty = 0.01 / (fill - 98.0)
        tgt = fill + 2 * (fill - 98.0)
        ex = tgt * (1 - 0.0002)
        self.assertAlmostEqual(r["fees"], 0.0005 * qty * (fill + ex))
        self.assertAlmostEqual(r["r_eq"], qty * (ex - fill) - r["fees"])
        self.assertLess(r["R"], 2.0)

    def test_funding_reale_e_segno(self):
        ft = np.array([D0 * DAY + DAY + 960, D0 * DAY + 2 * DAY])       # 16:00 e 00:00 UTC dopo l'ingresso (10:01)
        self.m = calm(fund=(ft, np.array([0.001, -0.002])))
        rl = self.sim()
        qty = 0.01 / 2.0
        self.assertAlmostEqual(rl["funding"], -(0.001 - 0.002) * qty * 100.0)   # il long paga il tasso positivo
        rs = self.sim(fill=100.0, stop=102.0, side=-1)
        self.assertAlmostEqual(rs["funding"], +(0.001 - 0.002) * qty * 100.0)
        setbar(self.m, self.i + 100, l=97.0)                             # uscito prima delle 16:00: nessun funding
        self.assertEqual(self.sim()["funding"], 0.0)

    def test_tetto_di_leva(self):
        r = self.sim(stop=99.9)                                          # rischio 1% con stop a 0,1%: 10x -> tetto 3x
        self.assertTrue(r["capped"])
        self.assertAlmostEqual(r["notional"], 3.0)
        self.assertFalse(self.sim()["capped"])

    def test_valutazione_di_fine_giornata(self):
        self.m.C[2 * DAY - 1] = 99.0                                     # chiusura delle 23:59 del giorno d'ingresso
        r = self.sim()
        self.assertEqual(len(r["marks"]), 1)
        self.assertEqual(r["marks"][0][0], D0 + 1)
        self.assertAlmostEqual(r["marks"][0][1], 0.005 * (99.0 - 100.0))


class Conto(unittest.TestCase):
    def test_una_posizione_per_asset(self):
        m = calm(days=5)
        sc, tc = E.SigCfg(), E.TradeCfg(entry="B")
        m._ev[sc] = [ev_at(I0), ev_at(I0 + 300), ev_at(I0 + 1500)]      # il secondo cade a trade aperto (24 ore)
        tr, cnt = E.run_variant(m, sc, tc)
        self.assertEqual([t["t_ev"] - m.m0 for t in tr], [I0, I0 + 1500])
        self.assertEqual(cnt, {"ingresso": 2, "occupato": 1})

    def test_ordine_in_attesa_blocca_i_nuovi_eventi(self):
        m = calm(days=5)
        sc, tc = E.SigCfg(), E.TradeCfg(entry="A", M_h=4)
        m._ev[sc] = [ev_at(I0), ev_at(I0 + 120), ev_at(I0 + 240)]       # il primo scade a I0 + 240
        setbar(m, I0 + 250, h=102.5)
        tr, cnt = E.run_variant(m, sc, tc)
        self.assertEqual(cnt, {"scaduto": 1, "occupato": 1, "ingresso": 1})
        self.assertEqual(tr[0]["t_ev"] - m.m0, I0 + 240)
        self.assertAlmostEqual(tr[0]["d_atr"], (102.0 - 97.9) / 1.0)
        self.assertAlmostEqual(tr[0]["atr_pct"], 1.0 / 102.0)

    def _t(self, day, r_eq, dur=1):
        return dict(t_in=day * DAY + 10, t_out=(day + dur - 1) * DAY + 700, day=day, r_eq=r_eq, R=r_eq / 0.01,
                    marks=[], reason="stop", capped=False, funding=0.0, fees=0.0, dist_pct=0.01, asset="T")

    def test_conto_composto_drawdown_e_senza_i_migliori(self):
        tr = [self._t(D0, 0.02), self._t(D0 + 1, -0.01), self._t(D0 + 2, -0.01), self._t(D0 + 3, 0.02)]
        me = E.metrics(tr, D0, D0 + 5)
        self.assertAlmostEqual(me["final"], 10000 * 1.02 * 0.99 * 0.99 * 1.02)
        self.assertAlmostEqual(me["dd"], 0.99 * 0.99 - 1)
        self.assertAlmostEqual(me["wr"], 0.5)
        self.assertAlmostEqual(me["pf"], (200 + 0.02 * 10000 * 1.02 * 0.99 * 0.99) / (102 + 100.98), places=6)
        wb, top = E.without_best(tr, D0, D0 + 5, k=2)
        self.assertEqual(wb["n"], 2)
        self.assertLess(wb["ret"], 0)

    def test_holm(self):
        h = E.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": float("nan")})
        self.assertAlmostEqual(h["a"], 0.04)
        self.assertAlmostEqual(h["c"], 0.09)
        self.assertAlmostEqual(h["b"], 0.09)
        self.assertEqual(h["d"], 1.0)


class Placebo(unittest.TestCase):
    def test_etichette(self):
        a = [dict(R=1.0 + 0.01 * i) for i in range(30)]
        b = [dict(R=-0.5 + 0.01 * i) for i in range(30)]
        d, p, _ = E.placebo_labels(a, b, B=500)
        self.assertGreater(d, 1.0)
        self.assertLess(p, 0.01)
        _, p2, _ = E.placebo_labels(b, a, B=500)
        self.assertGreater(p2, 0.95)
        self.assertTrue(math.isnan(E.placebo_labels([], b, B=10)[1]))

    def test_ingressi_casuali_riconoscono_l_effetto_piantato_e_non_il_rumore(self):
        tc = E.TradeCfg(entry="B")
        out = {}
        for eff in (0.012, 0.0):
            m = E.synthetic_market("S", days=500, seed=7, start_day=D0, n_abs=70, n_prop=0, effect=eff)
            tr, _ = E.run_variant(m, E.SigCfg(), tc)
            cand = {"S": E.entry_candidates(m, D0 + 31, D0 + 499, 15, tc.delay)}
            self.assertTrue(np.all(np.diff(cand["S"]["vol"]) >= 0))
            out[eff] = E.placebo_random_entries({"S": m}, tr, cand, tc, B=200, seed=1)
            self.assertGreater(len(tr), 30)
        self.assertLess(out[0.012][1], 0.02)
        self.assertGreater(out[0.0][1], 0.05)

    def test_pari_volatilita(self):
        """Con match=True gli istanti estratti hanno volatilità vicina a quella del trade."""
        m = E.synthetic_market("S", days=120, seed=8, start_day=D0)
        tc = E.TradeCfg(entry="B")
        cand = {"S": E.entry_candidates(m, D0 + 5, D0 + 119, 15, tc.delay)}
        v = cand["S"]["vol"]
        hi = float(np.quantile(v, 0.995))
        seen = []
        orig = E.simulate

        def spy(mm, i_e, fill, stop, side, tcc, full_bar=True, extra=None):
            seen.append(mm.atr_at(i_e - tcc.delay) / mm.O[i_e])
            return orig(mm, i_e, fill, stop, side, tcc, full_bar, extra)

        E.simulate = spy
        try:
            t = dict(asset="S", side=1, d_atr=2.0, atr_pct=hi, R=0.0)
            E.placebo_random_entries({"S": m}, [t], cand, tc, B=300, seed=2, match=True)
            matched = np.array(seen)
            seen.clear()
            E.placebo_random_entries({"S": m}, [t], cand, tc, B=300, seed=2, match=False)
            free = np.array(seen)
        finally:
            E.simulate = orig
        self.assertGreaterEqual(matched.min(), float(np.quantile(v, 0.97)))
        self.assertLess(np.median(free), float(np.quantile(v, 0.75)))


if __name__ == "__main__":
    unittest.main(verbosity=1)
