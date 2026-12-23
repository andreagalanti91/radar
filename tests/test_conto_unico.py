"""Conto unico sulla carta (radar/conto_unico.py, research/conto_unico/REGOLE.md): avvio, somma delle parti, opzione, passato mai riscritto,
dati mancanti. Dal 23/12/2026 è solo un registro: la scheda in Posizioni è di radar/conto_opzioni.py."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import conto_unico as C

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 23, 0, 5, tzinfo=timezone.utc)


def sim(rend, trades=(), aperta=None, da="2026-12-20"):
    ix = pd.date_range(da, periods=len(rend) + 1)
    e = [10000.0]
    for r in rend:
        e.append(e[-1] * (1 + r))
    return {"equity": pd.Series(e, ix), "trades": list(trades), "open": aperta, "pending": None}


SHORT = {"side": "short", "entry": "2026-11-16", "entry_px": 65285.7}


def trx(fino, cap=10064.0, ops=()):
    return {"dati_fino": fino, "capitale_ora": cap, "operazioni": list(ops), "stato": {"lato": "short"}}


def opz(**k):
    return {"chiave": "2026-12-27|long", "entra": "2026-12-28", "stato": "aperta", "tipo": "call", "strike": 50000.0, "capitale": 30000.0, "quota": 0.05,
            "spesa": 1500.0, "scadenza": "2027-01-29", **k}


VECCHIA = {"chiave": "2026-11-15|short", "entra": "2026-11-16", "stato": "scaduta", "tipo": "put", "strike": 65000.0, "capitale": 30000.0, "quota": 0.05,
           "spesa": 1480.94, "incasso": 9819.56, "chiusa": "2026-12-11", "scadenza": "2026-12-11"}


class Conto(unittest.TestCase):
    def test_avvio_diecimila(self):
        r = C._vuoto()
        self.assertAlmostEqual(C._totale(r), 10000.0)
        self.assertAlmostEqual(sum(C.PESI.values()), 1.0)

    def test_un_giorno_a_mano(self):
        r = C._vuoto()
        self.assertTrue(C.avanza(r, sim([.5, .02], aperta=SHORT), sim([.5, -.01], aperta=SHORT), trx("2026-12-22", 10064 * 1.03), [VECCHIA], None))
        att = 10000 * (5 / 12 * (.95 * 1.02 + .05) + 5 / 12 * .99 + 1 / 6 * 1.03)   # il +50% del 21/12 è prima dell'avvio: non conta
        self.assertAlmostEqual(C._totale(r), att, 6)
        self.assertEqual(r["righe"][-1], ["2026-12-22", round(att, 2), round(5000 * 1.02 + 5000 * .99, 2)])
        self.assertEqual((r["opz_viste"], r["movimenti"]), ([], []))                 # opzione dell'11/12 finita prima dell'avvio

    def test_stesso_giorno_nessuna_riga(self):
        r = C._vuoto(); a = (sim([0, .02]), sim([0, 0]), trx("2026-12-22"), [], None)
        self.assertTrue(C.avanza(r, *a)); prima = copy.deepcopy(r)
        self.assertFalse(C.avanza(r, *a))
        self.assertEqual(r, prima)

    def test_passato_mai_riscritto(self):
        r = C._vuoto()
        C.avanza(r, sim([0, .02]), sim([0, 0]), trx("2026-12-22"), [], None); riga = list(r["righe"][1])
        C.avanza(r, sim([0, -.30, .01]), sim([0, 0, 0]), trx("2026-12-23"), [], None)   # dati del 22 riscritti dopo
        self.assertEqual(r["righe"][1], riga)
        self.assertAlmostEqual(r["w32_btc"], 5000 * 1.02 * 1.01, 6)

    def test_dato_mancante_conto_fermo(self):
        r = C._vuoto()
        self.assertFalse(C.avanza(r, sim([0, .02]), sim([0, .02]), trx("2026-12-21"), [], None))
        self.assertTrue(C.avanza(r, sim([0, .02, .01]), sim([0, 0, 0]), trx("2026-12-23"), [], None))    # il giorno saltato rientra
        self.assertEqual([x[0] for x in r["righe"]], ["2026-12-21", "2026-12-23"])
        self.assertAlmostEqual(r["w32_btc"], 5000 * 1.02 * 1.01, 6)

    def test_opzione_ciclo_completo(self):
        """Ingresso il 28/12: premio 5% del conto BTC, valore dal registro, incasso alla scadenza, W3.2 con quota ferma fino all'ingresso dopo."""
        r = C._vuoto(); lungo = {"side": "long", "entry": "2026-12-28", "entry_px": 48000.0}
        q = 10000 * 5 / 12; rd = [0] * 9                                              # 20/12 → 29/12, prezzi fermi
        C.avanza(r, sim(rd[:7]), sim(rd[:7]), trx("2026-12-27"), [VECCHIA], None)
        C.avanza(r, sim(rd[:8], aperta=lungo), sim(rd[:8]), trx("2026-12-28"), [VECCHIA, opz()], {"chiave": "2026-12-27|long", "valore": 3000.0})
        self.assertAlmostEqual(r["opzione"]["spesa"], q * .05, 6)
        self.assertAlmostEqual(C._totale(r), 10000 + q * .05, 6)                      # premio raddoppiato
        self.assertAlmostEqual(r["btc_w3"], q * .95, 6)
        C.avanza(r, sim(rd, aperta=lungo), sim(rd), trx("2026-12-29"), [VECCHIA, opz(stato="scaduta", chiusa="2026-12-29", incasso=6000.0)], None)
        self.assertIsNone(r["opzione"])
        self.assertAlmostEqual(r["opz_utile"], q * .05 * 3, 6)
        self.assertAlmostEqual(r["btc_w3"], q * .95, 6)                               # l'utile resta fermo fino al prossimo ingresso
        self.assertAlmostEqual(C._totale(r), 10000 + q * .15, 6)
        self.assertEqual([m["t"] for m in r["movimenti"]], ["compra Call $50.000", "apre long", "scade Call $50.000"])

    def test_inversione_opzione_vecchia_e_nuova_lo_stesso_giorno(self):
        """W3.2 esce e rientra lunedì: l'opzione vecchia si vende, la nuova si compra sul conto aggiornato, nulla si perde."""
        r = C._vuoto(); q = 10000 * 5 / 12; rd = [0] * 15
        a, b = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}, {"side": "short", "entry": "2027-01-04", "entry_px": 1.0}
        C.avanza(r, sim(rd[:8], aperta=a), sim(rd[:8]), trx("2026-12-28"), [opz()], None)
        o1 = opz(stato="venduta", chiusa="2027-01-04", incasso=750.0); o2 = opz(chiave="2027-01-03|short", entra="2027-01-04", tipo="put")
        C.avanza(r, sim(rd, [dict(a, exit="2027-01-04", exit_px=1.0, pnl=0.0)], b), sim(rd), trx("2027-01-04"), [o1, o2], None)
        tot = q - q * .05 / 2
        self.assertAlmostEqual(C._btc(r), tot, 6)
        self.assertAlmostEqual(r["btc_w3"], tot * .95, 6)
        self.assertAlmostEqual(r["opzione"]["spesa"], tot * .05, 6)
        self.assertEqual(r["opzione"]["chiave"], "2027-01-03|short")

    def test_mai_due_opzioni_insieme(self):
        """Vendita della vecchia non ancora registrata (OKX fermo): la nuova aspetta e il valore della vecchia non si perde."""
        r = C._vuoto(); rd = [0] * 16; a, b = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}, {"side": "short", "entry": "2027-01-04", "entry_px": 1.0}
        o2 = opz(chiave="2027-01-03|short", entra="2027-01-04", tipo="put"); ch = [dict(a, exit="2027-01-04", exit_px=1.0, pnl=0.0)]
        C.avanza(r, sim(rd[:8], aperta=a), sim(rd[:8]), trx("2026-12-28"), [opz()], None)
        C.avanza(r, sim(rd[:15], ch, b), sim(rd[:15]), trx("2027-01-04"), [opz(), o2], None)
        self.assertEqual(r["opzione"]["chiave"], "2026-12-27|long"); self.assertAlmostEqual(C._totale(r), 10000.0, 6)
        C.avanza(r, sim(rd, ch, b), sim(rd), trx("2027-01-05"), [opz(stato="venduta", chiusa="2027-01-05", incasso=1500.0), o2], None)
        self.assertEqual(r["opzione"]["chiave"], "2027-01-03|short"); self.assertAlmostEqual(C._totale(r), 10000.0, 6)

    def test_opzione_registrata_in_ritardo(self):
        r = C._vuoto(); lungo = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}; rd = [0] * 9
        C.avanza(r, sim(rd[:8], aperta=lungo), sim(rd[:8]), trx("2026-12-28"), [], None)
        self.assertIsNone(r["opzione"])
        C.avanza(r, sim(rd, aperta=lungo), sim(rd), trx("2026-12-29"), [opz()], None)
        self.assertAlmostEqual(C._totale(r), 10000.0, 6)
        self.assertAlmostEqual(r["opzione"]["spesa"], 10000 * 5 / 12 * .05, 6)

    def test_come_lo_studio(self):
        """Stesso conto BTC di research/w32_unita/wu.conto_opzioni, giorno per giorno."""
        r = C._vuoto(); q = 10000 * 5 / 12; rd = [0, .01, -.02, .03, 0, .01, .02, .04, -.05, .02, .01, .03]
        t1 = {"side": "long", "entry": "2026-12-28", "entry_px": 1.0}
        for n in range(2, len(rd) + 1):
            d = str((pd.Timestamp("2026-12-20") + pd.Timedelta(days=n)).date())
            reg = [] if d < "2026-12-28" else [opz()] if d < "2026-12-30" else [opz(stato="scaduta", chiusa="2026-12-30", incasso=4500.0)]
            C.avanza(r, sim(rd[:n], aperta=t1 if d >= "2026-12-28" else None), sim([0] * n), trx(d), reg, None)
        w, fermo = .95, .05
        for i, x in enumerate(rd[1:], 1):
            if i == 7: s = w + fermo; w, fermo = .95 * s, 0.05 * s * 3                 # 28/12: ingresso; premio che rende 3 volte
            w *= 1 + x
        self.assertAlmostEqual(C._btc(r), q * (w + fermo), 6)

    def test_sezione(self):
        r = C._vuoto(); sb, se, t = sim([0, .02], aperta=SHORT), sim([0, .02], aperta=SHORT), trx("2026-12-22")
        C.avanza(r, sb, se, t, [VECCHIA], None); b = C.build(r, NOW)
        self.assertEqual([p["n"] for p in b["parti"]], ["BTC", "Opzioni su BTC", "ETH", "TRX"])
        self.assertAlmostEqual(sum(p["ris"] for p in b["parti"]), b["ris"], 1)
        self.assertEqual((b["parti"][0]["verso"], b["parti"][3]["verso"], b["ritardo"], b["rivedere"]), ("short", "short", False, False))
        self.assertEqual(b["valutazioni"][0]["data"], "2027-05-31")
        self.assertEqual({"finale", "calo", "w32_finale", "w32_calo"} - set(b["rif"]), set())


class Giro(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); self.addCleanup(self.t.cleanup)
        (self.d / "trx_carta.json").write_text(json.dumps(trx("2026-12-22"))); (self.d / "opzioni_carta.json").write_text(json.dumps([VECCHIA]))

    def giro(self, *a):
        with mock.patch.object(C.W, "simulate", side_effect=[sim([0, .02]), sim([0, .01])]): return C.giro("b", *(a or ("e",)), self.d, NOW)

    def test_scrive_e_rilegge(self):
        a = self.giro(); prima = (self.d / C.FILE).read_bytes(); b = self.giro()
        self.assertEqual(a["valore"], b["valore"]); self.assertEqual((self.d / C.FILE).read_bytes(), prima)

    def test_eth_mancante_resta_l_ultimo_stato(self):
        self.assertIsNone(C.giro("b", None, self.d, NOW)); self.assertFalse((self.d / C.FILE).exists())
        a = self.giro(); prima = (self.d / C.FILE).read_bytes()
        self.assertEqual(C.giro("b", None, self.d, NOW), json.loads(json.dumps(a))); self.assertEqual((self.d / C.FILE).read_bytes(), prima)

    def test_file_rotto_non_riparte(self):
        (self.d / C.FILE).write_text("{rotto")
        with self.assertRaises(ValueError): self.giro()
        self.assertEqual((self.d / C.FILE).read_text(), "{rotto")

    def test_agganciato_dopo_opzioni_e_trx(self):
        s = (ROOT / "radar" / "cli.py").read_text(); i = s.index('report["conto_unico"]')
        self.assertGreater(i, s.index('report["trx_carta"]')); self.assertGreater(i, s.index('report["opzioni"]'))


if __name__ == "__main__":
    unittest.main()
