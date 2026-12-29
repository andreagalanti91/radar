"""Flussi e deflussi spot nello Scanner (22/12/2026, radar/flussi.py): calcolo, scelta delle monete, una lettura al giorno, guasti, pagina."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from radar import flussi as F
from tests.test_scanner_posizioni import REPORT
from tests.test_scanner_ux import NelBrowser as _Base

ORA = datetime(2026, 12, 22, 6, 15, tzinfo=timezone.utc)
SC = {"righe": [{"t": "BTC"}, {"t": "NEAR"}, {"t": "LEO"}]}


def candele(acq=.4, vol=1000.0, giorni=9, fine=ORA):
    o = []
    for i in range(giorni - 1, -1, -1):
        d = (fine - timedelta(days=i)).replace(hour=0, minute=0)
        o.append([int(d.timestamp() * 1000), "10", "11", "9", "9.5", "1", 0, str(vol), 1, "1", str(vol * acq), "0"])
    return o


def rete(conta, rotte=()):
    def get(path, params=None):
        conta.append(path)
        if path == "/ticker/24hr":
            return [{"symbol": s + "USDT", "quoteVolume": v} for s, v in (("BTC", 9), ("NEAR", 5), ("USDC", 8), ("NVDAB", 7), ("SHIB", 6), ("ONDO", 4), ("MORTA", 0))
                    ] + [{"symbol": "XMRUSDT", "quoteVolume": 99, "closeTime": -10**9}, {"symbol": "RWUSDUSDT", "quoteVolume": 3}]
        if params["symbol"][:-4] in rotte:
            raise OSError("giù")
        return candele()
    return get


class Calcolo(unittest.TestCase):
    def test_netto_solo_giorni_chiusi(self):
        r = F.riga("NEAR", candele(acq=.4), "2026-12-21")
        self.assertEqual((r["n1"], r["v1"], r["n7"], r["v7"]), (-200, 1000, -1400, 7000))       # 40% acquisti → −20% del volume
        self.assertEqual(r["p1"], -5.0)
        k = candele(acq=.4)
        k[-1][10] = "1000000"                                                                  # la candela di oggi, aperta, non conta
        self.assertEqual(F.riga("NEAR", k, "2026-12-21"), r)

    def test_storia_corta_o_vecchia_scartata(self):
        self.assertIsNone(F.riga("X", candele(giorni=5), "2026-12-21"))
        self.assertIsNone(F.riga("X", candele(fine=ORA - timedelta(days=4)), "2026-12-21"))

    def test_scelta_senza_stablecoin_e_azioni(self):
        tk = rete([])("/ticker/24hr")
        self.assertEqual(F.scegli(["BTC", "NEAR", "LEO"], tk), ["BTC", "NEAR", "SHIB", "ONDO"])
        self.assertEqual(F.scegli(["BTC", "NEAR"], tk, 3), ["BTC", "NEAR", "SHIB"])


class Giro(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d, self.log = Path(self.t.name), []
        self.addCleanup(self.t.cleanup)

    def giro(self, now=ORA, rotte=()):
        c = []
        return F.giro(SC, self.d, now, rete(c, rotte), self.log.append), c

    def test_una_lettura_al_giorno(self):
        o, c = self.giro()
        self.assertEqual((o["giorno"], o["n"], o["attese"], o["tot"]["n1"], o["tot"]["fuori7"]), ("2026-12-21", 4, 4, -800, 4))
        self.assertEqual(len(c), 5)
        o2, c2 = self.giro(ORA + timedelta(hours=10))
        self.assertEqual((o2, c2), (o, []))                                                    # stesso giorno: nessuna richiesta
        self.assertEqual(self.giro(ORA + timedelta(days=1))[1][0], "/ticker/24hr")

    def test_guasto_tiene_ieri_e_aspetta(self):
        o, _ = self.giro()
        dom = ORA + timedelta(days=1)
        self.assertEqual(self.giro(dom, ("BTC", "NEAR", "SHIB"))[0], o)
        self.assertEqual(self.giro(dom + timedelta(hours=1))[1], [])                            # niente richieste a ogni ora
        self.assertTrue(self.giro(dom + timedelta(hours=4))[1])
        self.assertIn("non aggiornati", self.log[1])

    def test_primo_giro_fallito_o_senza_scanner(self):
        self.assertIsNone(self.giro(rotte=("BTC", "NEAR", "SHIB", "ONDO"))[0])
        self.assertIsNone(F.giro(None, self.d / "x", ORA, rete([]), print))


class Collegamenti(unittest.TestCase):
    def test_nel_file_dello_scanner(self):
        from radar.dashboard import split
        p, f = split({"scanner": {"righe": []}, "flussi": {"n": 1, "righe": []}})
        self.assertNotIn("flussi", p)
        self.assertEqual(json.loads(f["scanner.json"])["flussi"]["n"], 1)

    def test_nessuna_posizione_dichiarata_con_capitale(self):
        T = (Path(__file__).resolve().parents[1] / "radar" / "dashboard_template.html").read_text()
        self.assertNotIn("in uso, con capitale", T)                                            # l'utente non ha mai aperto gli short


def _riga(t, n1, n7):
    return {"t": t, "n1": n1, "v1": 1e7, "p1": -3.2, "n7": n7, "v7": 7e7, "p7": 4.1}


class Pagina(_Base):
    """Riusa il browser di test_scanner_ux con i flussi nel report; i test ereditati girano quindi anche con la scheda nuova."""
    @classmethod
    def setUpClass(cls):
        prima = REPORT.get("flussi")
        righe = [_riga("BTC", -97_400_000, 2e6), _riga("ONDO", 1_900_000, -5e5)] + [_riga(f"M{i}", -1000 * i, 1000 * i) for i in range(1, 12)]
        REPORT["flussi"] = F.componi(copy.deepcopy(righe), 14, "2026-12-21", ORA)
        try:
            super().setUpClass()
        finally:
            REPORT.pop("flussi") if prima is None else REPORT.update(flussi=prima)

    def test_scheda_flussi(self):
        for w in (360, 1280):
            pg = self.pagina(w=w, h="#scanner/mercato")   # vecchio link: scheda Mercati, flussi chiusi in fondo
            self.assertFalse(pg.is_visible("#scFluB")); pg.click("#scFlu summary")
            t = pg.inner_text("#scFlu")
            for x in ("Prevalgono le vendite", "−97,4 M$", "Più vendute", "Più comprate", "non segnale", "12 monete su 13"):
                self.assertIn(x, t)
            self.assertEqual(pg.locator("#scFlu .scFluR.out").count(), 5)
            pg.click("#scFlu [data-flututti]")
            self.assertEqual(pg.locator("#scFlu .scFluR.out").count(), 12)
            pg.click("#scFlu [data-fluk='7']")
            self.assertIn("Prevalgono gli acquisti", pg.inner_text("#scFlu"))
            self.assertEqual(pg.evaluate("document.activeElement.dataset.fluk"), "7")
            self.assertTrue(pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"))
            self.assertGreaterEqual(pg.locator("#scFlu .scFluR").first.bounding_box()["height"], 44)
            pg.click("#scFlu [data-flu='ONDO']")
            self.assertIn("fuori dalle monete seguite", pg.inner_text("#sheet"))
            self.assertEqual(self.errs, [])
            pg.close()


class SenzaDati(_Base):
    def test_scheda_assente(self):
        pg = self.pagina()
        self.assertFalse(pg.is_visible("#scFlu"))
        self.assertEqual(self.errs, [])
        pg.close()


del _Base

if __name__ == "__main__":
    unittest.main()
