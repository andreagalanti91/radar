"""Registro di fiducia (radar/fiducia.py, research/fiducia/REGOLE.md): partenza, aggiornamento a mano, righe mai riscritte, stati, fonti mancanti, scheda."""
import copy
import json
import math
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from radar import fiducia as F

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
NOW = datetime(2026, 12, 22, 9, 0, tzinfo=timezone.utc)
B = F.BASE["w32_btc"]


def giorni(da, n, k=0.0):
    return {str((pd.Timestamp(da) + pd.Timedelta(days=i)).date()): 100 * (1 + k) ** i for i in range(n)}


def rep(fine="2026-12-21", k=0.001):
    n = (pd.Timestamp(fine) - pd.Timestamp("2026-10-01")).days + 1; s = giorni("2026-10-01", n, k)
    return {x: {"history": {"eq_dates": list(s), "eq1": list(s.values())}} for x in ("weekly", "weekly_eth")}


def scrivi(d, fino="2026-12-21"):
    (d / "conto_unico.json").write_text(json.dumps({"avvio": "2026-12-21", "righe": [["2026-12-21", 10000.0, 10000.0]]}))
    (d / "trx_carta.json").write_text(json.dumps({"inizio": "2026-11-25", "capitale": 10000.0, "capitale_ora": 10064.0, "dati_fino": fino}))
    (d / "emergenti_carta.json").write_text(json.dumps({"inizio": "2026-11-30", "rendimento": 1.26, "dati_fino": "2026-12-20"}))
    (d / "scanner_registro.json").write_text(json.dumps({"inizio": "2026-12-06", "settimane": [{"settimana": x, "carta": y} for x, y in (("2026-12-06", 100.0), ("2026-12-13", 101.0), ("2026-12-20", 97.0))]}))


class Calcolo(unittest.TestCase):
    def test_partenza_come_lo_studio(self):
        r = json.loads((ROOT / "research/fiducia/riferimento.json").read_text())
        self.assertEqual(r["soglia"], F.SOGLIA)
        for k, v in r["base"].items(): self.assertEqual({x: F.BASE[k][x] for x in v}, v, k)
        self.assertEqual(F.partenza(F.BASE["scanner"]), (0.0, 0.5, 0.4))

    def test_a_mano(self):
        s = F.stima(B, [["2026-11-01", 1.0], ["2026-11-08", 1.05]]); y = 7 / 365.25; p0 = 1 / (1 / 5.8 + .25)
        vol = math.sqrt((26 * .327 ** 2 + .05 ** 2 / y) / 27); m = (.64 * p0 + .05 / vol) / (p0 + y)
        self.assertAlmostEqual(s["fid"], F._phi(m * math.sqrt(p0 + y)), 9); self.assertAlmostEqual(s["fid0"], F._phi(.64 * math.sqrt(p0)), 9)
        self.assertAlmostEqual(s["peso"], y / (p0 + y), 9); self.assertAlmostEqual(s["z"], (.05 / vol - .64 * y) / math.sqrt(y), 9)

    def test_direzione(self):
        r = lambda k: [[g, v / 100] for g, v in giorni("2026-01-04", 365, k).items()][::7]  # noqa: E731
        su, giu, fermo = (F.stima(B, r(k)) for k in (.002, -.002, 0.0))
        self.assertGreater(su["fid"], su["fid0"]); self.assertLess(giu["fid"], fermo["fid"]); self.assertLess(fermo["fid"], fermo["fid0"])
        self.assertAlmostEqual(F.stima(F.BASE["scanner"], [["2026-12-06", 1.0]])["fid"], .5)


class Righe(unittest.TestCase):
    def test_una_per_domenica(self):
        r = [["2026-10-31", 1.0]]; F.aggiungi(r, giorni("2026-10-20", 63, .001), "2026-12-20")
        self.assertEqual([x[0] for x in r], ["2026-10-31"] + [str(x.date()) for x in pd.date_range("2026-11-01", "2026-12-20", freq="7D")])
        self.assertAlmostEqual(r[-1][1], 1.001 ** 50, 5); self.assertFalse(F.aggiungi(r, giorni("2026-10-20", 63, .001), "2026-12-20"))

    def test_domenica_non_chiusa(self):
        r = [["2026-12-13", 1.0]]; self.assertFalse(F.aggiungi(r, giorni("2026-12-01", 20), "2026-12-13")); self.assertEqual(len(r), 1)

    def test_passato_mai_riscritto(self):
        """La serie viene ricalcolata con altri numeri: le righe vecchie restano, la nuova segue solo la settimana nuova."""
        r = [["2026-12-13", 1.2]]; F.aggiungi(r, {"2026-12-13": 500.0, "2026-12-20": 550.0}, "2026-12-20"); self.assertEqual(r, [["2026-12-13", 1.2], ["2026-12-20", 1.32]])

    def test_solo_ultimo_valore(self):
        r = [["2026-11-25", 1.0]]; F.aggiungi(r, {"2026-11-25": 10000.0, "2026-12-21": 10064.0}, "2026-12-20"); self.assertEqual(r[-1], ["2026-12-21", 1.0064])
        self.assertFalse(F.aggiungi(r, {"2026-11-25": 10000.0, "2026-12-26": 9000.0}, "2026-12-20"))


class Giro(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = Path(self.t.name); scrivi(self.d)

    def test_scrive_una_volta(self):
        a = F.giro(rep(), self.d, NOW); prima = (self.d / F.FILE).read_bytes(); b = F.giro(rep(), self.d, NOW)
        self.assertEqual(a, b); self.assertEqual((self.d / F.FILE).read_bytes(), prima)
        self.assertEqual([x["id"] for x in a["strategie"]], list(F.BASE)); x = {i["id"]: i for i in a["strategie"]}
        self.assertEqual((x["conto_unico"]["sett"], x["w32_btc"]["sett"], x["scanner"]["pct"], x["trx"]["pct"]), (0, 7, -3.0, .6)); self.assertTrue(all(i["stato"] == "raccolta" for i in a["strategie"]))
        self.assertEqual(x["w32_btc"]["giudizio"], "2027-05-01")

    def test_fonte_mancante_non_cancella(self):
        a = F.giro(rep(), self.d, NOW); (self.d / "trx_carta.json").unlink(); (self.d / "scanner_registro.json").write_text("{rotto")
        self.assertEqual(F.giro({}, self.d, NOW), a)

    def test_livello_mai_contato_due_volte(self):
        """TRX ed emergenti danno solo l'ultimo valore: conto fermo per una settimana = indice fermo, non guadagno ripetuto."""
        F.giro(rep(), self.d, NOW); scrivi(self.d, "2026-12-27")
        e = json.loads((self.d / "emergenti_carta.json").read_text()); (self.d / "emergenti_carta.json").write_text(json.dumps(e | {"dati_fino": "2026-12-27", "rendimento": -2.0}))
        F.giro(rep("2026-12-27"), self.d, NOW + timedelta(days=6)); r = json.loads((self.d / F.FILE).read_text())["strategie"]
        self.assertEqual(r["trx"]["righe"], [["2026-11-25", 1.0], ["2026-12-21", 1.0064], ["2026-12-27", 1.0064]])
        self.assertEqual(r["emergenti"]["righe"], [["2026-11-30", 1.0], ["2026-12-20", 1.0126], ["2026-12-27", 0.98]])

    def test_file_rotto_non_riparte(self):
        (self.d / F.FILE).write_text("{rotto")
        with self.assertRaises(ValueError): F.giro(rep(), self.d, NOW)
        self.assertEqual((self.d / F.FILE).read_text(), "{rotto")

    def test_stati(self):
        def st(k, n=60, lim="dentro"):
            r = [[g, v / 100] for g, v in giorni("2026-01-04", 7 * n + 1, k).items()][::7]; reg = {"strategie": {"w32_btc": {"righe": r}}}
            return F.build(reg, NOW, {"w32_btc": {"limiti": {"stato": lim}}})["strategie"][0]["stato"]
        self.assertEqual([st(.0005), st(-.004), st(.006), st(-.004, 20), st(.0005, 5, "fuori dai limiti")], ["linea", "sotto", "sopra", "raccolta", "fuori"])

    def test_mai_certezza(self):
        self.assertEqual((F._pct(0.0), F._pct(1.0), F._pct(.843)), (1, 99, 84)); self.assertEqual({x["id"]: x["fid"] for x in esempio()["strategie"]}["w32_eth"], 1)

    def test_report_non_cambia_e_aggancio(self):
        r = rep(); c = copy.deepcopy(r); F.giro(r, self.d, NOW); self.assertEqual(r, c)
        s = (ROOT / "radar" / "cli.py").read_text(); i = s.index('report["fiducia"]')
        for k in ('report["apprendimento"]', 'report["conto_unico"]', 'report["emergenti_carta"]'): self.assertGreater(i, s.index(k))


def esempio():
    """Dopo un anno, con una strategia che va male e una fuori dai limiti: numeri inventati, solo per la pagina."""
    v = {"conto_unico": .001, "w32_btc": .0012, "w32_eth": -.004, "trx": -.001, "emergenti": .0004, "scanner": -.0005}
    reg = {"strategie": {k: {"righe": [[g, x / 100] for g, x in giorni("2026-12-20", 365, r).items()][::7]} for k, r in v.items()}}
    return F.build(reg, datetime(2027, 12, 21, tzinfo=timezone.utc), {"trx": {"limiti": {"stato": "fuori dai limiti"}}})


def avvio():
    with tempfile.TemporaryDirectory() as t: scrivi(Path(t)); return F.giro(rep(), Path(t), NOW)


class Pagina(unittest.TestCase):
    def test_scheda_in_posizioni(self):
        v = T[T.index('<div class="view" id="v-posizioni"'):T.index('<div class="view" id="v-opzioni"')]; self.assertIn('id="fdCard"', v)
        i = T.index("function renderFiducia"); self.assertLess(T.rindex("/*@parte:brevi*/", 0, i), i); self.assertGreater(T.index("/*@fine:brevi*/"), i)

    def test_nessun_avviso(self):
        s = (ROOT / "radar" / "fiducia.py").read_text(); self.assertNotIn("telegram", s.lower()); self.assertNotIn("send", s)


if __name__ == "__main__":
    unittest.main()
