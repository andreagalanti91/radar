"""Grafico della vista Breve senza ALC (14/12/2026, lezione 147): radar/grafico_breve.py (candele perp 15m e 1h, liquidazioni reali
Hyperliquid), il giro che non chiama più radar/alc.py, grafico_breve.json a caricamento separato e la pagina senza fasce, cluster,
sweep, bias, percorso, cono a mano né previsioni ALC."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from radar import grafico_breve as gb

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
H = 3600_000
Q = 900_000
END = 1_797_231_600_000            # 07:00 UTC, chiusura di un'ora


class Risposta:
    def __init__(self, js, status=200):
        self.js, self.status_code = js, status

    def json(self):
        return self.js

    def raise_for_status(self):
        if self.status_code >= 400:
            raise ConnectionError(f"HTTP {self.status_code}")


class Rete:
    """Rete finta: Binance fapi (se `fapi`) e OKX history-candles, candele piatte a 40.000 per intervallo; registra gli URL."""

    def __init__(self, fapi=True):
        self.fapi, self.calls = fapi, []

    @staticmethod
    def _righe(iv_ms, fino, n):
        t1 = (fino // iv_ms) * iv_ms
        return [t1 - i * iv_ms for i in range(n)][::-1]

    def __call__(self, url, params=None, timeout=None):
        p = params or {}
        self.calls.append((url, dict(p)))
        if "fapi.binance.com/fapi/v1/klines" in url:
            if not self.fapi:
                return Risposta({"code": 0, "msg": "restricted"}, 451)
            iv = {"15m": Q, "1h": H}[p["interval"]]
            ts = self._righe(iv, p["endTime"], p["limit"])
            return Risposta([[t, "40000", "40100", "39900", "40050", "10", t + iv - 1, "0", 1, "5", "0", "0"] for t in ts])
        if "history-candles" in url:
            iv = {"15m": Q, "1H": H}[p["bar"]]
            ts = self._righe(iv, p["after"] - 1, p["limit"])[::-1]
            return Risposta({"code": "0", "data": [[str(t), "40000", "40100", "39900", "40050", "0", "10", "0", "1"] for t in ts]})
        raise ConnectionError(url)


def senza_rete(url, params=None, timeout=None):
    raise ConnectionError("rete assente")


class TestModulo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dd = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_binance_perp_15m_e_1h(self):
        rete = Rete()
        r = gb.giro(now=END / 1000, get=rete, data_dir=self.dd)
        self.assertEqual(set(r["asset"]), {"BTC", "ETH"})
        a = r["asset"]["BTC"]
        self.assertTrue(a["ok"], a["note"])
        self.assertEqual((a["exchange"], len(a["candele"]), len(a["candele_1h"])), ("Binance", gb.N_15M, gb.N_1H))
        self.assertEqual(a["candele"][-1][0], (END - Q) // 1000)                 # solo candele chiuse
        self.assertEqual(a["candele_1h"][-1][0], (END - H) // 1000)
        self.assertEqual(a["t"], (END - Q) // 1000)
        self.assertEqual(len(a["candele"][0]), 5)                               # [t, o, h, l, c]: niente volume
        self.assertFalse(any("openInterest" in u or "open-interest" in u or "data-api" in u or "okx" in u for u, _ in rete.calls))
        self.assertEqual(len(rete.calls), 4)                                     # 2 richieste per asset: leggero
        self.assertLess(len(json.dumps(r, separators=(",", ":"))), 90_000)

    def test_riserva_okx(self):
        r = gb.giro(now=END / 1000, get=Rete(fapi=False), data_dir=self.dd, assets=("ETH",))
        a = r["asset"]["ETH"]
        self.assertEqual((a["ok"], a["exchange"], len(a["candele"]), len(a["candele_1h"])), (True, "OKX", gb.N_15M, gb.N_1H))
        self.assertTrue(any("Binance" in x for x in a["note"]))

    def test_senza_rete(self):
        r = gb.giro(now=END / 1000, get=senza_rete, data_dir=self.dd)
        for a in r["asset"].values():
            self.assertFalse(a["ok"])
            self.assertTrue(any("non lette" in x for x in a["note"]))
        json.dumps(r)

    def test_liquidazioni_reali_hyperliquid(self):
        px = 40050.0
        st = {"acc": {f"0x{i}": {"t": END / 1000 - 60, "p": [{"ex": "hl", "acct": f"0x{i}", "side": "long", "btc": 100.0,
                                                               "liq": px * 0.95, "entry": px, "ts": END / 1000 - 60}]} for i in range(3)},
              "last_hour": "x"}
        (self.dd / "liqsnap").mkdir()
        (self.dd / "liqsnap" / "hl_state.json").write_text(json.dumps(st))
        a = gb.giro(now=END / 1000, get=Rete(), data_dir=self.dd, assets=("BTC",))["asset"]["BTC"]
        self.assertIsNotNone(a["hl"], a["note"])
        self.assertEqual(a["hl"]["livelli"][0]["lato"], "long")


class TestGiro(unittest.TestCase):
    """Il giro orario (radar/cli.py) non chiama più l'ALC: candele da grafico_breve, registro solo con le fonti attive."""
    CLI = (ROOT / "radar" / "cli.py").read_text()

    def test_giro_non_chiama_alc(self):
        self.assertFalse('mod("alc")' in self.CLI, 'radar/cli.py chiama ancora mod("alc")')
        self.assertFalse('report["alc"]' in self.CLI, 'radar/cli.py scrive ancora report["alc"]')
        self.assertTrue('mod("grafico_breve").giro(now)' in self.CLI, "radar/cli.py non scarica le candele del grafico breve")
        a, b = self.CLI.index('report["grafico_breve"] = _soft('), self.CLI.index('report["previsioni_breve"] = _soft(')
        self.assertLess(a, b)                                                    # il registro usa le candele del grafico

    def test_registro_senza_fonte_alc(self):
        from radar import previsioni_breve as pb
        self.assertNotIn("alc", pb.FONTI)


class TestFileSeparato(unittest.TestCase):
    def test_split(self):
        from radar.dashboard import split
        r, files = split({"alc": {"asset": {"BTC": {"fasce": [1]}}}, "grafico_breve": {"asset": {}}, "previsioni_breve": {"cono_b2": {}}})
        self.assertNotIn("alc", r)                                               # report vecchio: l'ALC non va in pagina
        self.assertNotIn("alc.json", files)
        self.assertNotIn("grafico_breve", r)
        self.assertNotIn("previsioni_breve", r)
        j = json.loads(files["grafico_breve.json"])
        self.assertEqual(set(j), {"grafico_breve", "previsioni_breve"})
        self.assertTrue(r["_lazy"]["grafico_breve"].startswith("grafico_breve.json?v="))


def _senza_commenti(js: str) -> str:
    return "\n".join(r for r in js.splitlines() if not r.lstrip().startswith("//"))


class TestPaginaSenzaALC(unittest.TestCase):
    VISTA = T[T.index('<div class="view" id="v-breve" hidden>'):T.index('<!-- ============ GRAFICO')]
    BREVE = re.search(r"/\*@parte:breve\*/(.*?)/\*@fine:breve\*/", T, re.S).group(1)
    GB = re.search(r"/\*@parte:grafico_breve\*/(.*?)/\*@fine:grafico_breve\*/", T, re.S).group(1)

    def test_nessuna_parte_alc(self):
        self.assertNotIn("/*@parte:alc*/", T)
        self.assertNotIn("R.alc", T)
        self.assertNotIn("alc.json", T)
        self.assertNotIn('lazyData("alc")', T)
        self.assertNotRegex(T, r'id="alc[A-Z]')
        self.assertNotRegex(T, r"\.alc[A-Z]\w*\{")                               # niente CSS della scheda ALC

    def test_niente_fasce_bias_percorso(self):
        codice = _senza_commenti(self.GB) + _senza_commenti(self.BREVE) + self.VISTA
        for w in ("fasce", "Fasce", "bias", "Bias", "percorso", "Percorso", "sweep", "Sweep", "pallini", "X.liquidate",
                  "Path hit", "Target ALC", "Cluster ALC", "Previsioni ALC", "stima a mano", "alcPrev", "previsione a 3 ore",
                  "previsioni_breve.grafico", "nearest_below", "pannello"):
            self.assertFalse(w in codice, w)
        for w in ("▲", "▼", "◆", "↑", "↓"):
            self.assertFalse(w in codice, w)

    def test_resta_il_grafico_utile(self):
        self.assertIn('<section class="k-card gb" id="gbCard"', self.VISTA)
        self.assertIn('id="gbTf"', self.VISTA)                                   # 15m | 1h
        for x in ("X.candele_1h", "X.hl && X.hl.livelli", "coPaint(bk, x, y);", "Cono calibrato: dentro <b>", "HL reali "):
            self.assertIn(x, self.GB, x)
        self.assertIn("LZLC = { grafico: 1, movimenti: 1, grafico_breve: 1 }", T)
        self.assertIn('lazyData("grafico_breve")', self.BREVE)

    def test_riga_nel_come_funziona(self):
        self.assertIn("L'indicatore ALC è stato tolto il 14/12/2026: verificato senza vantaggio (lezione 147, direzione ~48%).", self.GB)

    def test_livelli_chiave(self):
        self.assertIn('const PRI = l => l.tipo === "liq_hl" ? 0 : l.tipo === "trailing" ? 1 : l.tipo === "cono" ? 2 : l.tipo === "giorno" ? 3 : 9;', self.BREVE)
        f = self.BREVE[self.BREVE.index("function coneLv("):self.BREVE.index("const PRI = ")]
        self.assertIn('X.oriz["4h"]', f)
        self.assertIn("o.p90", f)
        self.assertIn("o.p10", f)
        self.assertIn("X.t0_s * 1e3 + 4 * H1 < Date.now()", f)                   # scaduto: niente bordi del cono


if __name__ == "__main__":
    unittest.main()
