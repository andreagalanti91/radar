"""Registro sulla carta di F3-M50, F4-FLOW e «metà 30 giorni dopo +15%» (radar/uscite_carta.py, decisione B2 del 05/12/2026).

Casi: posizione short con regola scattata e non scattata (percorso sintetico), registro che non riscrive il passato, dati
mancanti o vecchi → «non disponibile», esito di W3.2 identico con e senza il modulo, posizioni live del 02/12/2026 su una
copia ridotta dei file di data/ (tests/dati_uscite_carta, dal 01/09/2025). Niente rete."""
import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import uscite_carta as U
from radar import weekly as W

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "dati_uscite_carta"
NOW = pd.Timestamp("2026-12-05 12:00")


def frame(n=50, alto_giorno10=None, da="2026-10-01"):
    """Short da 100: chiusure 99, 96, 92, 88, 84 (+16%, attivazione), 80 (+20%), poi 86 fermo. Livello M50 dopo l'80: 90.
    pf14z sempre positivo (flusso contro lo short): striscia di 14 giorni completa alla chiusura del giorno 15."""
    c = [99, 96, 92, 88, 84, 80] + [86] * (n - 6)
    o = [100] + c[:-1]
    h = [max(a, b) + 0.5 for a, b in zip(o, c)]
    lo = [min(a, b) - 0.5 for a, b in zip(o, c)]
    if alto_giorno10 is not None:
        h[10] = alto_giorno10
    idx = pd.date_range(da, periods=n, freq="D")
    return pd.DataFrame({"open": o, "high": h, "low": lo, "close": c, "pf14z": 1.0}, index=idx, dtype=float)


def short(f):
    return dict(side="short", signal=str((f.index[0] - pd.Timedelta(days=1)).date()), entry=str(f.index[0].date()),
                entry_px=100.0, exit=None, exit_px=None, reason=None, trail=130.0, stop0=130.0)


def uscite(p, k):
    return [(e["data"], e["prezzo"], e["quota"]) for e in p[k]["eventi"] if e["tipo"] in ("uscita_meta", "stop_20")]


class Percorso(unittest.TestCase):
    def test_m50_scattata(self):
        f = frame(alto_giorno10=91)
        p = U.percorso(f, short(f))
        self.assertEqual(uscite(p, "F3-M50"), [("2026-10-11", 90.09, 0.5)])      # livello 90 toccato, slittamento 0,1%
        att = [e for e in p["F3-M50"]["eventi"] if e["tipo"] == "attivazione"]
        self.assertEqual(att[0]["data"], "2026-10-05")
        r = U.esito(p["F3-M50"]["eventi"], p["w32"])
        self.assertAlmostEqual(r["carta_pct"], 0.5 * 9.91 + 0.5 * 14.0, delta=0.01)
        self.assertAlmostEqual(r["w32_pct"], 14.0)
        self.assertAlmostEqual(r["differenza_punti"], 0.5 * 9.91 + 0.5 * 14.0 - 14.0, delta=0.01)

    def test_m50_non_scattata(self):
        f = frame()
        p = U.percorso(f, short(f))
        self.assertEqual(uscite(p, "F3-M50"), [])
        self.assertAlmostEqual(p["F3-M50"]["livello"], 90.0)
        self.assertEqual(U._stato("F3-M50", p["F3-M50"]["eventi"], None, False), "attiva, non scattata")
        self.assertEqual(U.esito(p["F3-M50"]["eventi"], p["w32"])["differenza_punti"], 0.0)

    def test_flow_e_calendario(self):
        f = frame()
        p = U.percorso(f, short(f))
        self.assertEqual(uscite(p, "F4-FLOW"), [("2026-10-17", 86.09, 0.5)])     # segnale alla chiusura del giorno 15
        self.assertEqual(p["F4-FLOW"]["eventi"][-1]["segnale_del"], "2026-10-16")
        self.assertEqual(uscite(p, "META-30G"), [("2026-11-05", 86.09, 0.5)])    # prima chiusura a +15% il 05/10, + 31 giorni
        senza_flusso = frame().assign(pf14z=-1.0)
        p2 = U.percorso(senza_flusso, short(senza_flusso))
        self.assertEqual(uscite(p2, "F4-FLOW"), [])
        self.assertEqual(U.striscia_flow(W.live_flow(senza_flusso), "short"), 0)

    def test_non_attiva_e_stop_20(self):
        f = frame()
        f[["open", "high", "low", "close"]] = 100.0
        p = U.percorso(f, short(f))
        for k in U.REGOLE:
            self.assertEqual(p[k]["eventi"], [])
            self.assertTrue(U._stato(k, [], None, False).startswith("non attiva"))
        f.iloc[3, f.columns.get_loc("high")] = 125.0                              # tocca 120 = stop −20%
        p = U.percorso(f, short(f))
        self.assertEqual(uscite(p, "F3-M50"), [("2026-10-04", 120.12, 1.0)])
        self.assertEqual(uscite(p, "META-30G"), [])                               # il calendario non ha lo stop −20%


class Registro(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def giro(self, f, now):
        with mock.patch.object(U, "_trades", lambda _f: [short(f)]), mock.patch.object(U, "REGISTRO_DAL", "2026-01-01"):
            return U.aggiorna(self.tmp, {"BTC": f}, now)

    def test_non_riscrive_il_passato(self):
        f1 = frame(n=13, alto_giorno10=91)
        o1 = self.giro(f1, f1.index[-1] + pd.Timedelta(hours=30))
        reg1 = json.loads((self.tmp / U.FILE).read_text())["eventi"]
        self.assertIn("BTC|2026-10-01|F3-M50|uscita_meta", [e["chiave"] for e in reg1])
        self.assertEqual(o1["BTC"]["posizioni"][0]["regole"]["F3-M50"]["stato"], "scattata")
        # dati rivisti: il massimo del giorno 10 non tocca più il livello; serie più lunga (FLOW e calendario scattano)
        f2 = frame(n=50)
        o2 = self.giro(f2, f2.index[-1] + pd.Timedelta(hours=30))
        reg2 = json.loads((self.tmp / U.FILE).read_text())["eventi"]
        self.assertEqual(reg2[:len(reg1)], reg1)                                  # eventi scritti identici, solo aggiunte
        self.assertGreater(len(reg2), len(reg1))
        m50 = o2["BTC"]["posizioni"][0]["regole"]["F3-M50"]
        self.assertEqual(m50["stato"], "scattata")                                # vale il registro
        self.assertTrue(any("vale il registro" in c for c in o2["controlli"]))
        o3 = self.giro(f2, f2.index[-1] + pd.Timedelta(hours=31))
        self.assertEqual(o3["registro"]["nuovi"], 0)
        self.assertEqual(json.loads((self.tmp / U.FILE).read_text())["eventi"], reg2)

    def test_ricostruito(self):
        f = frame(n=11, alto_giorno10=91)                                         # ultimo giorno 11/10 (uscita M50)
        self.giro(f, pd.Timestamp("2026-10-12 12:00"))
        ev = {e["chiave"]: e for e in json.loads((self.tmp / U.FILE).read_text())["eventi"]}
        self.assertTrue(ev["BTC|2026-10-01|F3-M50|attivazione"]["ricostruito"])   # 05/10, registrato il 12/10
        self.assertFalse(ev["BTC|2026-10-01|F3-M50|uscita_meta"]["ricostruito"])  # 11/10, registrato al giro dopo
        self.assertEqual(ev["BTC|2026-10-01|F3-M50|uscita_meta"]["registrato_il"], "2026-10-12")


class NonDisponibile(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_file_mancanti(self):
        o = U.build(self.tmp, now=NOW, verbose=False)
        for a in ("BTC", "ETH"):
            self.assertFalse(o[a]["disponibile"])
            self.assertEqual(o[a]["stato"], "non disponibile")
            self.assertIn("mancano", o[a]["motivo"])
            self.assertEqual(o[a]["posizioni"], [])
        self.assertFalse((self.tmp / U.FILE).exists())                           # nessun evento: nessun file

    def test_candele_vecchie(self):
        f = frame()
        with mock.patch.object(U, "_trades", lambda _f: [short(f)]):
            o = U.aggiorna(self.tmp, {"BTC": f}, f.index[-1] + pd.Timedelta(days=5))
        self.assertFalse(o["BTC"]["disponibile"])
        self.assertIn("ferme al", o["BTC"]["motivo"])
        self.assertFalse((self.tmp / U.FILE).exists())

    def test_posizione_diversa_dal_giro(self):
        f = frame()
        cur = {"status": "aperto", "side": "short", "entry": "2026-10-08", "entry_px": 95.0}
        with mock.patch.object(U, "_trades", lambda _f: [short(f)]):
            o = U.aggiorna(self.tmp, {"BTC": f}, f.index[-1] + pd.Timedelta(days=1), weekly={"BTC": cur})
        self.assertFalse(o["BTC"]["disponibile"])
        self.assertIn("diversa dal giro", o["BTC"]["motivo"])

    def test_registro_illeggibile_non_si_riscrive(self):
        (self.tmp / U.FILE).write_text("{rotto")
        f = frame()
        with mock.patch.object(U, "_trades", lambda _f: [short(f)]):
            o = U.aggiorna(self.tmp, {"BTC": f}, f.index[-1] + pd.Timedelta(days=1))
        self.assertFalse(o["BTC"]["disponibile"])
        self.assertEqual((self.tmp / U.FILE).read_text(), "{rotto")


class SuFileVeri(unittest.TestCase):
    """Copia ridotta di data/ (01/09/2025 → 02/12/2026): posizioni live BTC short dal 16/11, ETH short dal 09/11."""
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for p in FIX.iterdir():
            shutil.copy(p, self.tmp / p.name)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_w32_identica_con_e_senza_modulo(self):
        prima = {}
        for a in ("BTC", "ETH"):
            f = U.load(a, self.tmp)
            r = W.simulate(f)
            prima[a] = (json.dumps(W.evaluate(f, asset=a), sort_keys=True), r["equity"].copy(), copy.deepcopy(r["trades"]))
        curs = {a: json.loads(prima[a][0]) for a in prima}
        curs_copia = copy.deepcopy(curs)
        o = U.build(self.tmp, now=NOW, weekly=curs, verbose=False)
        self.assertTrue(o["BTC"]["disponibile"] and o["ETH"]["disponibile"])
        self.assertEqual(curs, curs_copia)                                        # lo stato del giro non si tocca
        for a in ("BTC", "ETH"):
            f = U.load(a, self.tmp)
            r = W.simulate(f)
            self.assertEqual(json.dumps(W.evaluate(f, asset=a), sort_keys=True), prima[a][0])
            pd.testing.assert_series_equal(r["equity"], prima[a][1])
            self.assertEqual(r["trades"], prima[a][2])
        self.assertNotIn("uscite_carta", (ROOT / "radar" / "weekly.py").read_text())

    def test_posizioni_live(self):
        o = U.build(self.tmp, now=NOW, verbose=False)
        b = o["BTC"]["posizioni"]
        self.assertEqual([(p["lato"], p["ingresso"], p["prezzo_ingresso"], p["stato_w32"]) for p in b],
                         [("short", "2026-11-16", 65285.7, "aperta")])
        for k in U.REGOLE:                                                        # miglior chiusura al 02/12: +9,7%
            self.assertTrue(b[0]["regole"][k]["stato"].startswith("non attiva"))
        e = o["ETH"]["posizioni"]
        self.assertEqual([(p["lato"], p["ingresso"], p["prezzo_ingresso"]) for p in e], [("short", "2026-11-09", 2125.33)])
        m50 = e[0]["regole"]["F3-M50"]
        self.assertEqual(m50["stato"], "attiva, non scattata")
        self.assertEqual(m50["eventi"][0]["data"], "2026-11-14")
        self.assertAlmostEqual(m50["livello_meta"], 1874.21, places=2)
        self.assertEqual(e[0]["regole"]["META-30G"]["uscita_prevista"], "2026-12-15")
        self.assertEqual(e[0]["regole"]["F4-FLOW"]["stato"], "attiva, non scattata")
        self.assertEqual(o["registro"]["nuovi"], 3)
        self.assertEqual(U.build(self.tmp, now=NOW, verbose=False)["registro"]["nuovi"], 0)


class Giro(unittest.TestCase):
    def test_cli_campo_opzionale(self):
        src = (ROOT / "radar" / "cli.py").read_text()
        self.assertIn('report["uscite_carta"] = _soft("uscite sulla carta", lambda: mod("uscite_carta").build(', src)

    def test_build_non_solleva(self):
        with mock.patch.object(U, "load", side_effect=RuntimeError("guasto")):
            o = U.build(Path(tempfile.mkdtemp()), now=NOW, verbose=False)
        self.assertIn("guasto", o["BTC"]["motivo"])

    def test_niente_yaml(self):
        self.assertNotIn("yaml", (ROOT / "radar" / "uscite_carta.py").read_text())
