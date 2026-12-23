"""Scanner delle prime 50 (radar/confluenze.py): misure, confluenze, gruppi, elenco monete, fonti che mancano. Nessuna rete."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from radar import confluenze as C
from radar import sentinella as S

T0 = 1_790_000_040_000 // C.M5 * C.M5
CONF = json.loads(C.CONF_FILE.read_text())
MIN = S.MIN_MS


class Finta:
    """Mercato finto e calmo; `spinte` = {moneta: (inizio ms, rendimento in 5 minuti, volume × )}. Prezzo e volume dipendono dall'ora chiesta."""
    def __init__(self, monete="AAA BBB CCC DDD EEE".split(), spinte=None, rotte=()):
        self.m, self.sp, self.rotte, self.ora, self.chieste = monete, spinte or {}, set(rotte), T0, []

    def _v(self, *n):
        if self.rotte & set(n):
            raise ConnectionError("giù")

    def _px(self, a, t):
        if a not in self.sp:
            return 100.0
        da, r, _ = self.sp[a]
        return 100.0 * (1 + r * min(max((t + MIN - da) / (5 * MIN), 0), 1))

    def _vol(self, a, t):
        return 1e5 * (self.sp[a][2] if a in self.sp and self.sp[a][0] <= t < self.sp[a][0] + 5 * MIN else 1)

    def candele(self, a, bar="1m", prima=None, n=100):
        self._v("candele", a)
        self.chieste.append((a, bar, prima))
        q = MIN if bar == "1m" else C.M5
        f = (prima or self.ora // q * q + q) // q * q
        o = []
        for t in range(f - n * q, f, q):
            x = [self._px(a, t + i) for i in range(0, q, MIN)]
            o.append([t, x[-1], sum(self._vol(a, t + i) for i in range(0, q, MIN)), max(x) * 1.0005, min(x) * .9995])
        return o

    def sigma(self, a):
        self._v("sigma")
        return .04

    def tutte_oi(self):
        self._v("oi")
        return {a: 1000.0 for a in self.m}

    def storia_oi(self, a, ora):
        self._v("storia_oi")
        r = np.random.default_rng(1)
        return [[ora - i * C.M5, 1000.0 + float(r.normal(0, 1))] for i in range(1200, 0, -1)]

    def tutti_funding(self):
        self._v("funding")
        return {a: 1e-5 for a in self.m}

    def spot(self, a, ora):
        self._v("spot")
        return {"Vs": 40.0, "q": .7, "fl": 2.5}

    def book(self, a):
        self._v("book")
        return {"mid": 100, "bid": 2e6, "ask": 1e6}

    def universo(self):
        self._v("universo")
        return self.m


def scanner(rete, stato=None):
    msg = []
    s = C.Scanner({**CONF, "tace": ["ZZZ"]}, rete, stato, lambda t, **k: (msg.append((t, k["disable_notification"])), True)[1], lambda *a, **k: None)
    s.monete = rete.m
    return s, msg


def gira(s, rete, da, minuti):
    out = []
    for i in range(minuti):
        rete.ora = da + i * MIN + 50_000
        out += s.passo(rete.ora)
    return out


class Misure(unittest.TestCase):
    def test_base_e_misura(self):
        r = Finta(spinte={"AAA": (T0, .06, 60)})
        r.ora = T0 + 4 * MIN + 50_000
        k5 = np.array(sum((r.candele("AAA", "5m", T0 - i * 100 * C.M5) for i in range(21)), []))
        b = C.base(k5[np.argsort(k5[:, 0])], r.ora)
        self.assertAlmostEqual(b["m5"], 5e5)
        self.assertAlmostEqual(b["m60"], 6e6)
        m = C.misura(np.array(r.candele("AAA")), .04, b)
        self.assertAlmostEqual(m["V5"], 60)
        self.assertAlmostEqual(m["z5"], np.log(1.06) / (.04 * (5 / 1440) ** .5), places=6)
        self.assertTrue(m["su24"])
        self.assertFalse(m["giu24"])

    def test_storia_corta_o_buco(self):
        r = Finta()
        self.assertIsNone(C.base(np.array(r.candele("AAA", "5m", T0, 300)), T0))
        k = np.array(r.candele("AAA"))
        self.assertIsNone(C.misura(np.delete(k, -10, 0), .04, {"m5": 1, "m60": 1, "su": 1, "giù": 1}))

    def test_posizioni(self):
        h = Finta().storia_oi("AAA", T0)
        h.append([T0, 1050.0])
        d, z = C.oi_anomalo(h, T0)
        self.assertAlmostEqual(d, .05, places=2)
        self.assertGreater(z, 20)
        self.assertIsNone(C.oi_anomalo(h[-500:], T0)[1])               # storia corta: variazione sì, anomalia no
        self.assertEqual(C.oi_anomalo(h, T0 + 3_600_000), (None, None))  # posizioni vecchie

    def test_nove_anomalie_nel_verso(self):
        m = {"z5": -6, "V5": 20, "V60": 3, "su24": False, "giu24": True}
        A = C.accese(m, -1, CONF["soglie"], {"Vs": 30, "fl": -3}, 9, 4, .001)
        self.assertEqual([bool(x) for x in A], [True, True, False, True, True, True, True, True, True])
        A = C.accese(m, -1, CONF["soglie"], None, None, 0, None)
        self.assertEqual(sum(x is None for x in A), 4)


class Conteggio(unittest.TestCase):
    """Le confluenze contate per la sentinella, che ha solo le sue candele al minuto."""
    def _k(self, r):
        return np.array(sorted({x[0]: x[:3] for i in range(80) for x in r.candele("AAA", "1m", r.ora // MIN * MIN + MIN - i * 100 * MIN)}.values()), float)

    def test_conta(self):
        r = Finta(spinte={"AAA": (T0, .06, 60)})
        r.ora = T0 + 4 * MIN + 50_000
        k = self._k(r)
        A = C.Contatore(r)("AAA", 1, {"z5": 25, "V5": 60, "px": k[-1, 1]}, k, r.ora)
        self.assertEqual([None if x is None else bool(x) for x in A], [True, True, False, True, True, False, True, None, False])

    def test_fonti_mancanti(self):
        r = Finta(spinte={"AAA": (T0, .06, 60)})
        r.ora = T0 + 4 * MIN + 50_000
        k = self._k(r)
        r.rotte = {"candele", "spot", "storia_oi", "funding"}
        A = C.Contatore(r)("AAA", 1, {"z5": 25, "V5": 60, "px": k[-1, 1]}, k, r.ora)
        self.assertEqual(A, [True, True, False, None, None, None, None, None, None])


class Elenco(unittest.TestCase):
    def test_prezzo_diverso_stablecoin_e_doppioni(self):
        top = [{"symbol": s, "current_price": p} for s, p in (("btc", 100), ("usdc", 1), ("lit", 2), ("eth", 10), ("eth", 10), ("nova", 3))]
        self.assertEqual(C.scegli(top, {"BTC", "USDC", "LIT", "ETH"}, {"BTC": 101, "USDC": 1, "LIT": 5, "ETH": 10}), ["BTC", "ETH"])

    def test_elenco_non_disponibile(self):
        s, _ = scanner(Finta(rotte=("universo",)))
        s.scegli_monete()
        self.assertEqual(s.monete, CONF["monete"])
        self.assertEqual(len(CONF["monete"]), 50)
        s.st["monete"] = ["AAA"]
        s.scegli_monete()
        self.assertEqual(s.monete, ["AAA"])


class Giro(unittest.TestCase):
    def test_strappo_un_messaggio_con_le_confluenze(self):
        r = Finta(spinte={"AAA": (T0, .06, 60)})
        s, msg = scanner(r)
        ev = gira(s, r, T0 - 5 * MIN, 45)
        self.assertEqual([(e["a"], e["d"]) for e in ev], [("AAA", 1)])
        self.assertEqual(len(msg), 1)
        self.assertIn("AAA: strappo in salita", msg[0][0])
        self.assertIn("Confluenze: ", msg[0][0])
        self.assertIn("volume spot", msg[0][0])
        self.assertFalse(msg[0][1])

    def test_discesa(self):
        r = Finta(spinte={"AAA": (T0, -.06, 60)})
        s, msg = scanner(r)
        gira(s, r, T0 - 2 * MIN, 8)
        self.assertIn("🔴", msg[0][0])

    def test_mercato_calmo(self):
        r = Finta()
        s, msg = scanner(r)
        self.assertEqual(gira(s, r, T0, 5), [])
        self.assertEqual(msg, [])

    def test_monete_insieme_un_messaggio_e_un_aggiornamento(self):
        r = Finta(spinte={"AAA": (T0, .06, 60), "BBB": (T0, .06, 60), "CCC": (T0 + 10 * MIN, .06, 60), "DDD": (T0 + 20 * MIN, .06, 60)})
        s, msg = scanner(r)
        ev = gira(s, r, T0 - 5 * MIN, 75)
        self.assertEqual(len(ev), 4)
        self.assertEqual([x[1] for x in msg], [False, True])
        self.assertIn("2 monete in salita insieme", msg[0][0])
        self.assertIn("si sono aggiunte 2 monete", msg[1][0])
        self.assertIn("compagnia", C.NOMI[7])
        self.assertTrue(ev[-1]["A"][7])                                 # la quarta ha già tre compagne

    def test_chi_tace_non_avvisa_ma_fa_compagnia(self):
        r = Finta(spinte={a: (T0, .06, 60) for a in ("AAA", "BBB", "CCC")} | {"DDD": (T0 + 10 * MIN, .06, 60)})
        s, msg = scanner(r)
        s.tace = {"AAA", "BBB", "CCC"}
        ev = gira(s, r, T0 - MIN, 20)
        self.assertEqual([e["a"] for e in ev], ["DDD"])
        self.assertTrue(ev[0]["A"][7])

    def test_fonti_mancanti(self):
        for rotta in ("oi", "storia_oi", "funding", "spot", "book"):
            r = Finta(spinte={"AAA": (T0, .06, 60)}, rotte=(rotta,))
            s, msg = scanner(r)
            gira(s, r, T0 - 2 * MIN, 8)
            self.assertEqual(len(msg), 1, rotta)

    def test_moneta_cieca_si_dice_e_si_riprova(self):
        r = Finta(spinte={"AAA": (T0, .06, 60)}, rotte=("AAA",))
        s, msg = scanner(r)
        gira(s, r, T0 - 10 * MIN, 3)
        self.assertEqual(s.cieche, {"AAA": "storia"})
        r.rotte = set()
        gira(s, r, T0 - 5 * MIN, 12)
        self.assertEqual((s.cieche, len(msg)), ({}, 1))

    def test_storia_letta_una_volta_poi_solo_le_ultime(self):
        r = Finta()
        s, _ = scanner(r)
        gira(s, r, T0, 1)
        prime = sum(x[1] == "5m" for x in r.chieste)
        r.chieste = []
        gira(s, r, T0 + 61 * MIN, 1)
        self.assertGreaterEqual(prime, 7 * len(r.m))
        self.assertEqual(sum(x[1] == "5m" for x in r.chieste), len(r.m))

    def test_la_storia_delle_posizioni_non_ritarda_gli_avvisi(self):
        r = Finta(monete=[f"M{i}" for i in range(12)])
        s, _ = scanner(r)
        vera, chieste = r.storia_oi, []
        r.storia_oi = lambda a, ora: (chieste.append(a), vera(a, ora))[1]
        gira(s, r, T0, 1)
        self.assertLessEqual(len(chieste), 4)                           # poche per giro, non tutte prima del primo sguardo ai prezzi
        gira(s, r, T0 + MIN, 4)
        self.assertEqual(sorted(chieste), sorted(r.m))
        self.assertGreater(min(len(x) for x in s.st["oi"].values()), C.MIN_OI)

    def test_esito_dopo_quattro_ore(self):
        r = Finta(spinte={"AAA": (T0, .06, 60)})
        s, _ = scanner(r)
        gira(s, r, T0 - MIN, 8)
        self.assertEqual(s.esiti(r.ora), [])
        r.ora += 4 * C.ORA + 5 * MIN
        x = [e for e in s.esiti(r.ora) if e["liv"] == "strappo"]
        self.assertEqual(len(x), 1)
        self.assertIn("r4h", x[0])
        self.assertEqual(s.st["attesa"], [])

    def test_prezzo_fermo_si_registra_e_non_si_manda(self):
        r = Finta(spinte={"AAA": (T0, .0001, 900)})
        r.tutti_funding = lambda: {a: .002 for a in r.m}
        s, msg = scanner(r)
        self.assertEqual(gira(s, r, T0 - 2 * MIN, 9), [])
        self.assertEqual(msg, [])
        self.assertEqual([(e["a"], e["liv"]) for e in s.st["attesa"]], [("AAA", "fermo")])

    def test_messaggio_lungo_resta_leggibile(self):
        e = {"d": 1, "p": 200.0, "px": 1.2345, "r5": .05, "r60": .06, "V5": 40, "vol5": 1e6, "A": [True] * 9}
        t = C.messaggio([{**e, "a": f"M{i}"} for i in range(30)], CONF["storia"])
        self.assertLess(len(t), 2000)
        self.assertIn("e altre 22", t)

    def test_ciclo_salva_e_si_spegne(self):
        r = Finta(spinte={"AAA": (T0, .06, 60)})
        ora = [(T0 - 2 * MIN) / 1000]

        def dorme(x):
            ora[0] += 60
            r.ora = int(ora[0] * 1000)
        r.ora = int(ora[0] * 1000)
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"), mock.patch.object(C, "CONF_FILE", Path(d) / "c.json"):
            C.CONF_FILE.write_text(json.dumps({**CONF, "monete": r.m}))          # elenco troppo corto: si usa quello di riserva
            C.ciclo(8, Path(d) / "s", True, r, dorme, lambda: ora[0])
            st = json.loads((Path(d) / "s/stato.json").read_text())
            self.assertEqual([e["a"] for e in st["attesa"]], ["AAA"])
            with mock.patch.dict("os.environ", {"RADAR_CONFLUENZE": "0"}):
                C.ciclo(8, Path(d) / "x", True, r, dorme, lambda: ora[0])
            self.assertFalse((Path(d) / "x").exists())


if __name__ == "__main__":
    unittest.main()
