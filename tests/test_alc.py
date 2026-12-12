"""ALC Ultimate nel radar (radar/alc.py): motore deterministico, fasce aggiunte e liquidate, formula di liquidazione per
exchange, migliorie sui dati accendibili/spegnibili, test di onestà su passeggiata aleatoria, giro senza rete e con rete finta."""
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from radar import alc

T0 = 1_789_999_200_000   # ms, inizio di un'ora UTC
Q = alc.TF_MS


def passeggiata(n, seed, oi=False, taker=False):
    """Candele 15m da una passeggiata aleatoria geometrica: [(t, o, h, l, c, v, tb)] e OI (anch'esso casuale)."""
    g = random.Random(seed)
    p, o_i, out, ois = 40000.0, 1e5, [], []
    for i in range(n):
        o, st = p, [p]
        for _ in range(4):
            p *= math.exp(g.gauss(0, 0.0015))
            st.append(p)
        h = max(st) * (1 + abs(g.gauss(0, 0.0004)))
        lo = min(st) * (1 - abs(g.gauss(0, 0.0004)))
        v = g.lognormvariate(5, 0.6)
        out.append((T0 + i * Q, o, h, lo, p, v, v * g.uniform(0.3, 0.7) if taker else None))
        o_i *= math.exp(g.gauss(0, 0.004))
        ois.append(o_i)
    return out, (ois if oi else None)


class Risposta:
    def __init__(self, js, status=200):
        self.js, self.status_code = js, status

    def json(self):
        return self.js

    def raise_for_status(self):
        if self.status_code >= 400:
            raise ConnectionError(f"HTTP {self.status_code}")


class Rete:
    """Rete finta: OKX (candele swap, OI 15m solo sugli ultimi giorni, OI 1H), Binance spot e, se `fapi`, Binance perp."""

    def __init__(self, kl, fapi=False, oi15_giorni=15):
        self.kl, self.fapi, self.calls = kl, fapi, []
        self.oi = {k[0] + Q: 1e5 + 50 * math.sin(j / 7) + j for j, k in enumerate(kl)}   # OI a fine candela
        self.t15 = kl[-1][0] - oi15_giorni * 96 * Q

    def __call__(self, url, params=None, timeout=None):
        p = params or {}
        self.calls.append(url)
        if "fapi.binance.com/fapi/v1/klines" in url:
            if not self.fapi:
                return Risposta({"code": 0, "msg": "restricted"}, 451)
            rows = [k for k in self.kl if k[0] <= p["endTime"]][-p["limit"]:]
            return Risposta([[k[0], str(k[1]), str(k[2]), str(k[3]), str(k[4]), str(k[5]), k[0] + Q - 1, "0", 1, str(k[6]), "0", "0"]
                             for k in rows])
        if "openInterestHist" in url:
            if not self.fapi:
                return Risposta({"code": 0, "msg": "restricted"}, 451)
            rows = sorted(t for t in self.oi if t <= p["endTime"])[-p["limit"]:]
            return Risposta([{"timestamp": t, "sumOpenInterest": str(self.oi[t])} for t in rows])
        if "history-candles" in url:
            rows = [k for k in self.kl if k[0] < p["after"]][-p["limit"]:][::-1]
            return Risposta({"code": "0", "data": [[str(k[0]), str(k[1]), str(k[2]), str(k[3]), str(k[4]), "0", str(k[5]), "0", "1"]
                                                   for k in rows]})
        if "open-interest-history" in url:
            if p["period"] == "15m":
                ts = sorted(t for t in self.oi if self.t15 <= t <= p["end"])[-p["limit"]:][::-1]
            else:
                ts = sorted(t for t in self.oi if t % 3600_000 == 0 and t <= p["end"])[-p["limit"]:][::-1]
            return Risposta({"code": "0", "data": [[str(t), "0", str(self.oi[t]), "0"] for t in ts]})
        if "data-api.binance.vision" in url:
            rows = [k for k in self.kl if k[0] <= p["endTime"]][-p["limit"]:]
            return Risposta([[k[0], "0", "0", "0", "0", str(k[5]), 0, "0", 1, str(k[5] * 0.6), "0", "0"] for k in rows])
        raise ConnectionError(url)


def senza_rete(url, params=None, timeout=None):
    raise ConnectionError("rete assente")


class TestMotore(unittest.TestCase):
    def test_deterministico(self):
        kl, oi = passeggiata(1500, 7, oi=True, taker=True)
        a = json.dumps(alc.uscita(alc.calcola(kl, oi)), sort_keys=True)
        b = json.dumps(alc.uscita(alc.calcola(kl, oi)), sort_keys=True)
        self.assertEqual(a, b)

    def test_fasce_aggiunte_e_liquidate(self):
        # 60 candele piatte, poi un picco di volume: un'ancora → 3 leve × 2 lati con la formula isolata; poi un crollo che tocca
        # la fascia long 100x: grigia (swept, morta in quella candela), tolta dalle attive, evento PENDING e pallino.
        mmr = 0.004
        kl = [(T0 + i * Q, 100.0, 100.5, 99.5, 100.0, 100.0, None) for i in range(60)]
        kl.append((T0 + 60 * Q, 100.0, 100.5, 99.5, 100.0, 1000.0, None))
        eng = alc.calcola(kl, mmr=mmr)
        self.assertEqual(eng.panel()["tiers"], [0, 2, 2, 2])
        entry = (100.5 + 99.5 + 100.0) / 3
        for t, lev in ((1, 25.0), (2, 50.0), (3, 100.0)):
            pl = [L["price"] for L in eng.levels if L["tier"] == t and L["side"] == 1][0]
            ps = [L["price"] for L in eng.levels if L["tier"] == t and L["side"] == -1][0]
            self.assertAlmostEqual(pl, entry * (1 - 1 / lev) / (1 - mmr))
            self.assertAlmostEqual(ps, entry * (1 + 1 / lev) / (1 + mmr))
        p100 = [L["price"] for L in eng.levels if L["tier"] == 3 and L["side"] == 1][0]
        eng.step(T0 + 61 * Q, 100.0, 100.0, p100 - 0.01, 99.3, 100.0, None)
        self.assertEqual(eng.panel()["tiers"], [0, 2, 2, 1])
        self.assertEqual(len(eng.swept), 1)
        self.assertEqual((eng.swept[0]["tier"], eng.swept[0]["side"], eng.swept[0]["died"]), (3, 1, 61))
        self.assertEqual((eng.events[-1]["side"], eng.events[-1]["count"], eng.events[-1]["result"]), (1, 1, 0))
        self.assertEqual(eng.dots[-1][:2], (61, p100))
        u = alc.uscita(eng)
        self.assertEqual(u["liquidate"][0][5], (T0 + 61 * Q) // 1000)   # candela dello sweep
        self.assertEqual(u["sweep"][-1]["esito"], "PENDING")

    def test_formula_per_exchange(self):
        self.assertEqual(alc.MMR_EXCHANGE["Binance"]["BTC"], 0.004)
        self.assertTrue(all(0.004 <= v <= 0.005 for ex in alc.MMR_EXCHANGE.values() for v in ex.values()))
        for mmr in (0.004, 0.005):
            e = alc.Engine(mmr=mmr)
            e._add_anchor(50000.0, 2.0, 0.5, 0, 0)
            got = sorted(L["price"] for L in e.levels if L["tier"] == 3)
            self.assertAlmostEqual(got[0], 50000 * 0.99 / (1 - mmr))
            self.assertAlmostEqual(got[1], 50000 * 1.01 / (1 + mmr))

    def test_delta_taker_usato(self):
        kl, _ = passeggiata(300, 3, taker=True)
        d, n = alc.serie_delta(kl, {})
        self.assertEqual(n, {"perp": 300, "spot": 0, "stima": 0})
        eng = alc.calcola(kl, delta=d)
        self.assertEqual(eng.delta, d)
        kl2 = [k[:6] + (None,) for k in kl]
        d2, n2 = alc.serie_delta(kl2, {kl2[0][0]: (10.0, 7.0)})
        self.assertEqual(n2, {"perp": 0, "spot": 1, "stima": 299})
        self.assertAlmostEqual(d2[0], kl2[0][5] * 0.4)
        self.assertIsNone(d2[1])
        e2 = alc.calcola(kl2, delta=d2)   # None = stima dell'originale (volume × CLV)
        k = kl2[1]
        self.assertAlmostEqual(e2.delta[1], k[5] * ((k[4] - k[3]) - (k[2] - k[4])) / (k[2] - k[3]))

    def test_oi_orario_interpolato(self):
        kl = [(T0 + i * Q, 1, 1, 1, 1, 1, None) for i in range(8)]
        m1h = {T0: 100.0, T0 + 3600_000: 200.0, T0 + 7200_000: 300.0}
        v, n = alc.serie_oi(kl, {T0 + 8 * Q: 999.0}, m1h)
        self.assertEqual(v[0], 125.0)            # fine della prima candela: un quarto d'ora dopo T0
        self.assertEqual(v[7], 999.0)            # dato a 15 minuti presente: vince
        self.assertEqual(n, {"15m": 1, "1h_interpolato": 7, "assente": 0})


class TestOnesta(unittest.TestCase):
    """Sezione 3 del file originale: su dati casuali la precisione del bias resta circa 50% e il percorso è circa uguale
    allo scenario opposto. Se non è così il motore guarda nel futuro."""

    def test_passeggiata_aleatoria(self):
        ok = n = 0
        hit = mir = m = 0
        for seed in (11, 12):
            for usa_oi in (False, True):
                kl, oi = passeggiata(8000, seed, oi=usa_oi, taker=True)
                d, _ = alc.serie_delta(kl, {})
                eng = alc.calcola(kl, oi, d)
                ok, n = ok + eng.acc_ok, n + eng.acc_n
                last = len(eng.c) - 1
                done = [r for r in eng.paths if last > r["deadline"]]
                hit, mir, m = hit + sum(r["tgt_hit"] for r in done), mir + sum(r["mir_hit"] for r in done), m + len(done)
        self.assertGreater(n, 5000)
        self.assertGreater(m, 3000)
        self.assertLess(abs(ok / n - 0.5), 0.03, f"precisione {ok / n:.3f} su {n}")
        self.assertLess(abs(hit - mir) / m, 0.05, f"percorso {hit / m:.3f} contro opposto {mir / m:.3f}")


class TestGiro(unittest.TestCase):
    def setUp(self):
        self._s = alc._sleep
        alc._sleep = lambda s: None
        self.tmp = tempfile.TemporaryDirectory()
        self.dd = Path(self.tmp.name)

    def tearDown(self):
        alc._sleep = self._s
        self.tmp.cleanup()

    def test_senza_rete(self):
        r = alc.giro(now=T0 / 1000, get=senza_rete, data_dir=self.dd)
        self.assertEqual(set(r["asset"]), {"BTC", "ETH"})
        for a in r["asset"].values():
            self.assertFalse(a["ok"])
            self.assertTrue(any("non lette" in x for x in a["note"]))
        self.assertIn("non liquidazioni reali", r["nota"])
        json.dumps(r)

    def test_okx_con_migliorie(self):
        kl, _ = passeggiata(2100, 5)
        rete = Rete(kl)
        end = kl[-1][0] + Q
        r = alc.giro(now=end / 1000, get=rete, data_dir=self.dd, assets=("BTC",))
        a = r["asset"]["BTC"]
        self.assertTrue(a["ok"], a.get("note"))
        self.assertEqual(a["exchange"], "OKX")
        self.assertEqual(a["n_calc"], alc.N_CALC)
        self.assertEqual(a["mmr"], 0.004)
        self.assertEqual(a["fonti"]["delta"], {"perp": 0, "spot": 2000, "stima": 0})
        oi = a["fonti"]["oi"]
        self.assertEqual(oi["fonte"], "OKX")
        self.assertGreater(oi["15m"], 1000)
        self.assertGreater(oi["1h_interpolato"], 400)
        self.assertEqual(a["pannello"]["data"], "OI")
        self.assertEqual(len(a["candele"]), alc.N_OUT)
        self.assertEqual(a["candele"][-1][0], kl[-1][0] // 1000)
        for k in ("fasce", "liquidate", "pallini", "sweep", "cluster", "pannello", "bias", "percorso"):
            self.assertIn(k, a)
        self.assertTrue(all(len(f) == 5 for f in a["fasce"]))
        self.assertLess(len(json.dumps(r, separators=(",", ":"))), 75_000)   # due asset entro ~150 KB
        if a["percorso"]:
            p = a["percorso"]
            self.assertEqual(p["punti"][0][1], a["close"])
            self.assertEqual(p["punti"][-1][1], p["target"])

    def test_migliorie_spente_come_originale(self):
        kl, _ = passeggiata(2100, 5)
        end = kl[-1][0] + Q
        r = alc.giro(now=end / 1000, get=Rete(kl), data_dir=self.dd, assets=("BTC",),
                     migliorie={"oi_reale": False, "delta_taker": False, "mmr_exchange": False})
        a = r["asset"]["BTC"]
        self.assertEqual((a["pannello"]["data"], a["mmr"], a["fonti"]["oi"], a["fonti"]["delta"]), ("PROXY", 0.005, None, None))
        # stesso risultato del motore originale sulle stesse candele (nessun dato aggiunto)
        e = alc.Engine()
        for k in kl[-alc.N_CALC:]:
            e.step(*k[:6], None)
        self.assertEqual(a["pannello"]["active"], e.panel()["active"])
        self.assertAlmostEqual(a["bias"]["score"], round(e.score, 2))

    def test_binance_perp(self):
        kl, _ = passeggiata(2100, 6, taker=True)
        end = kl[-1][0] + Q
        rete = Rete(kl, fapi=True)
        a = alc.giro(now=end / 1000, get=rete, data_dir=self.dd, assets=("ETH",))["asset"]["ETH"]
        self.assertEqual((a["exchange"], a["mmr"]), ("Binance", 0.005))
        self.assertEqual(a["fonti"]["delta"]["perp"], alc.N_CALC)
        self.assertEqual(a["fonti"]["oi"]["fonte"], "Binance")
        self.assertFalse(any("data-api" in u or "okx" in u for u in rete.calls))   # niente fonti di riserva

    def test_liquidazioni_reali_hyperliquid(self):
        kl, _ = passeggiata(2100, 5)
        end = kl[-1][0] + Q
        px = kl[-1][4]
        st = {"acc": {f"0x{i}": {"t": end / 1000 - 60, "p": [{"ex": "hl", "acct": f"0x{i}", "side": "long", "btc": 100.0,
                                                               "liq": px * 0.95, "entry": px, "ts": end / 1000 - 60}]} for i in range(3)},
              "last_hour": "x"}
        (self.dd / "liqsnap").mkdir()
        (self.dd / "liqsnap" / "hl_state.json").write_text(json.dumps(st))
        a = alc.giro(now=end / 1000, get=Rete(kl), data_dir=self.dd, assets=("BTC",))["asset"]["BTC"]
        self.assertIsNotNone(a["hl"], a["note"])
        self.assertEqual(a["hl"]["livelli"][0]["lato"], "long")
        self.assertLess(abs(a["hl"]["livelli"][0]["prezzo"] / (px * 0.95) - 1), 0.005)


if __name__ == "__main__":
    unittest.main()


class TestPaginaALC(unittest.TestCase):
    """Scheda ALC della vista Breve: nota corta sempre visibile, testo lungo nel «Come funziona», 4 numeri senza frecce;
    le frecce del pannello originale (▲ ▼ ◆ P↑) solo nel «Pannello completo» richiudibile."""
    T = (Path(__file__).resolve().parent.parent / "radar" / "dashboard_template.html").read_text()

    def test_nota_e_frecce(self):
        import re
        T = self.T
        self.assertIn("Stime, non liquidazioni reali · precisione verificata circa 48% · non è un segnale.", T)
        self.assertIn("circa il 48% delle volte", T)
        self.assertNotIn("verifica sui nostri dati è in corso", T)
        parte = re.search(r"/\*@parte:alc\*/(.*?)/\*@fine:alc\*/", T, re.S).group(1)
        a, b = parte.index("function alcPanel("), parte.index("function alcKey(")
        fuori = parte[:a] + parte[b:]
        fuori = "\n".join(r for r in fuori.splitlines() if not r.lstrip().startswith("//"))
        for w in ("▲", "▼", "◆", "↑", "↓"):
            self.assertNotIn(w, fuori)
        self.assertIn('id="alcFull"><summary>Pannello completo ALC', T)
        self.assertIn('<div class="alcPan" id="alcPan">', T[T.index('id="alcFull"'):])

