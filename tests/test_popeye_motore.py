"""Motore della Strategia Popeye (radar/popeye_motore.py): regole su prezzi costruiti a mano, niente futuro, specchio long/short, stop prima dell'obiettivo."""
import unittest
import numpy as np
import pandas as pd
from radar import popeye_motore as M

BASE = pd.Timestamp("2025-01-01")


def candele(punti, vol=None):
    """15 minuti che passano per i punti (indice, prezzo), con stoppini piccoli."""
    x, y = zip(*punti); n = x[-1] + 1; c = np.interp(np.arange(n), x, y); o = np.r_[c[0], c[:-1]]
    d = pd.DataFrame(dict(open=o, high=np.maximum(o, c) + .02, low=np.minimum(o, c) - .02, close=c, q=1.0), index=pd.date_range(BASE, periods=n, freq="15min"))
    if vol: d.iloc[vol[0]:vol[1], 4] = vol[2]
    return d


def scenario(coda):
    """Range 100–110 sulle 4 ore (16 candele l'una) con quattro giri completi, poi la coda (indici relativi)."""
    p = [(0, 105)]; i = 0
    for _ in range(5): p += [(i + 160, 110), (i + 320, 100)]; i += 320
    return p + [(i + a, b) for a, b in coda], i


# risalita fino a 111,5 sopra il range, rientro con un rimbalzo sui 15 minuti che crea la struttura, retest e discesa al lato opposto
CODA = [(150, 109.8), (170, 111.5), (178, 110.6), (184, 111.0), (200, 108.6), (212, 110.3), (300, 104.0), (420, 99.0), (480, 99.5)]


def short(d, ore=4): return M.Serie(M.griglia(d), -1, ore)


class Motore(unittest.TestCase):
    def setUp(self):
        self.p, self.i0 = scenario(CODA); self.d = candele(self.p)

    def test_range_e_rientro(self):
        z = short(self.d).deviazioni()
        self.assertEqual(len(z), 1); z = z[0]
        self.assertAlmostEqual(z["alto"], 110.02, delta=.05); self.assertAlmostEqual(z["basso"], 99.98, delta=.05); self.assertAlmostEqual(z["estremo"], 111.52, delta=.05)

    def test_un_tocco_solo_non_e_un_range(self):
        d = candele([(0, 105), (160, 110), (900, 100), (1000, 104), (1100, 111), (1200, 105)])
        self.assertEqual(short(d).deviazioni(), [])

    def test_rottura_vera_senza_rientro(self):
        p, _ = scenario([(150, 109.8), (170, 111.5), (500, 113.5), (700, 114)])
        self.assertEqual(short(candele(p)).deviazioni(), [])

    def test_ordine_con_retest_e_livelli(self):
        o = short(self.d).ordini("V2"); self.assertEqual(len(o), 1); o = o[0]
        self.assertEqual(o["tipo"], "limite"); self.assertLessEqual(o["entra"], o["alto"]); self.assertGreater(o["stop"], o["estremo"])
        self.assertGreaterEqual(o["rr"], M.RR_MIN); self.assertGreaterEqual(o["t"], o["rientro"])

    def test_niente_futuro(self):
        S = short(self.d)
        for v in M.VARIANTI:
            for o in S.ordini(v):
                taglio = self.d[self.d.index < o["t"]]                 # solo candele chiuse all'istante del segnale
                y = [x for x in short(taglio).ordini(v) if x["t"] == o["t"]]
                self.assertEqual(len(y), 1, v)
                for k in ("entra", "stop", "alto", "basso"): self.assertAlmostEqual(y[0][k], o[k])

    def test_rottura_vista_prima_della_chiusura_grande(self):
        """29/12/2026: i 15 minuti tagliati all'ultima candela da 4 ore ritardavano dal vivo la rottura di struttura fino a 4 ore."""
        d = self.d.iloc[:self.i0 + 188]; self.assertNotEqual(len(d) % 16, 0); S = short(d)
        self.assertEqual((len(S.c), len(S.C)), (len(d), len(d) // 16)); self.assertEqual(len(S.vwap), len(S.C))
        z = dict(esce=(self.i0 + 160) // 16, rientra=(self.i0 + 176) // 16, estremo=111.6); i, _ = S.msb(z)
        self.assertGreaterEqual(i, len(S.C) * 16)

    def test_specchio(self):
        m = self.d.copy(); K = 300.0                                    # specchio dei prezzi: 300 − p
        m["open"], m["close"], m["high"], m["low"] = K - self.d.open, K - self.d.close, K - self.d.low, K - self.d.high
        a, b = short(self.d).ordini("V2")[0], M.Serie(M.griglia(m), 1, 4).ordini("V2")[0]
        self.assertAlmostEqual(-b["entra"], K - a["entra"], places=6); self.assertAlmostEqual(-b["stop"], K - a["stop"], places=6); self.assertEqual(a["t"], b["t"])

    def test_volume_sulla_uscita(self):
        self.assertEqual(short(self.d).ordini("V4"), [])
        d = candele(self.p, (self.i0 + 150, self.i0 + 175, 5.0)); self.assertEqual(len(short(d).ordini("V4")), 1)

    def test_trend_serve_storia(self):
        self.assertEqual(short(self.d).ordini("V3"), [])                # meno di 200 giorni: nessun trend, nessun ordine

    def test_operazione_completa(self):
        S = [short(self.d), M.Serie(M.griglia(self.d), 1, 4)]; x = [y for y in M.simula(S, "V2") if y["stato"] == "chiusa"]
        self.assertEqual(len(x), 1); x = x[0]; self.assertEqual(x["motivo"], "obiettivo"); self.assertGreaterEqual(x["ingresso"], x["attiva"])
        self.assertAlmostEqual(x["r_lordo"], (.5 * (x["entra"] - x["meta"]) + .5 * (x["entra"] - x["basso"])) / (x["stop0"] - x["entra"]), places=9); self.assertLess(x["r"], x["r_lordo"])


class Passo(unittest.TestCase):
    def ordine(self, **k):
        o = dict(var="V2", alto=110.0, basso=100.0, meta=105.0, estremo=111.0, t=BASE + pd.Timedelta(hours=1), tipo="limite", entra=109.0, stop=111.0, parziale=True); o.update(k)
        return M.nuovo(o)

    def t(self, h, m=0): return BASE + pd.Timedelta(hours=h, minutes=m)

    def test_attivazione_dopo_il_giro(self):
        self.assertEqual(M.attivo(self.t(1)), self.t(1, 15)); self.assertEqual(M.attivo(self.t(1, 15)), self.t(2, 15))
        o = self.ordine(); self.assertFalse(M.passo(o, self.t(1), 109, 109.5, 108, 108, 4)); self.assertEqual(o["stato"], "attesa")

    def test_stop_prima_dell_obiettivo(self):
        o = self.ordine(); M.passo(o, self.t(1, 15), 108, 109.5, 107, 108, 4); self.assertEqual(o["stato"], "aperta")
        self.assertTrue(M.passo(o, self.t(1, 30), 108, 111.5, 99, 100, 4)); self.assertEqual(o["motivo"], "stop"); self.assertAlmostEqual(o["r_lordo"], -1); self.assertLess(o["r"], -1)

    def test_ingresso_e_stop_nella_stessa_candela(self):
        o = self.ordine(); self.assertTrue(M.passo(o, self.t(1, 15), 108, 111.5, 99, 100, 4)); self.assertAlmostEqual(o["r_lordo"], -1)

    def test_meta_poi_pari(self):
        o = self.ordine(); M.passo(o, self.t(1, 15), 108, 109.5, 107, 108, 4); M.passo(o, self.t(1, 30), 107, 107.5, 104.5, 106, 4)
        self.assertEqual((o["quota"], o["stop"]), (.5, 109.0)); self.assertTrue(M.passo(o, self.t(2, 0), 108, 109.2, 107, 109, 4)); self.assertEqual(o["motivo"], "stop in pari"); self.assertAlmostEqual(o["r_lordo"], 1.0)

    def test_retest_mancato_e_scadenza(self):
        o = self.ordine(); self.assertTrue(M.passo(o, self.t(1, 15), 108, 108.5, 104.9, 105, 4)); self.assertEqual(o["motivo"], "retest mancato")
        o = self.ordine(); self.assertTrue(M.passo(o, self.t(25), 108, 108.5, 107, 108, 4)); self.assertEqual(o["motivo"], "scaduto")

    def test_chiusura_fuori_invalida(self):
        o = self.ordine(); M.passo(o, self.t(1, 15), 108, 109.5, 107, 108, 4)
        self.assertFalse(M.passo(o, self.t(2, 45), 109, 110.6, 109, 110.5, 4)); self.assertTrue(M.passo(o, self.t(3, 45), 110, 110.7, 109.5, 110.5, 4)); self.assertEqual(o["motivo"], "chiusura fuori dal range"); self.assertAlmostEqual(o["r_lordo"], -.75)

    def test_prezzo_oltre_lo_stop_prima_di_attivarsi(self):
        o = self.ordine(); self.assertTrue(M.passo(o, self.t(1, 15), 111.2, 111.5, 110, 111, 4)); self.assertEqual(o["stato"], "annullata")

    def test_funding_solo_sui_long(self):
        a = self.ordine(); M.passo(a, self.t(1, 15), 108, 109.5, 107, 108, 4); M.passo(a, self.t(49), 110.5, 111.5, 110.5, 111, 4)
        b = self.ordine(alto=-100.0, basso=-110.0, meta=-105.0, entra=-101.0, stop=-99.0); M.passo(b, self.t(1, 15), -102, -100.5, -103, -102, 4); M.passo(b, self.t(49), -99.5, -98.5, -99.5, -99, 4)
        self.assertAlmostEqual(a["costi"], M.COSTO * 220, places=9); self.assertAlmostEqual(b["costi"], M.COSTO * 200 + M.FUND * 101 * (47.75 / 24), places=9)


if __name__ == "__main__":
    unittest.main()
