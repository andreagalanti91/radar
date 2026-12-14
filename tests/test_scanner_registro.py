"""Scanner · campi informativi e registro sulla carta (radar/scanner_registro.py, 09/12/2026): rel_btc, protetto, esposizione,
registro delle operazioni dello scanner (ingressi, uscite, short invertito, idempotenza, dati mancanti, posizioni già aperte all'avvio).
Solo dati sintetici, nessuna rete."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from radar import scanner as SC
from radar import scanner_registro as SR

ROOT = Path(__file__).resolve().parents[1]


def btc_f(prezzi: dict) -> pd.DataFrame:
    """Chiusure giornaliere di BTC: {data: prezzo}."""
    s = pd.Series({pd.Timestamp(k): float(v) for k, v in prezzi.items()}).sort_index()
    return pd.DataFrame({"close": s})


def riga(t, lato, ult, **kw):
    r = {"t": t, "lato": lato, "evento": None, "ult": ult}
    r.update(kw)
    return r


def out(sett, righe, provv=False):
    return {"settimana": sett, "righe": righe, "provvisorio": provv, "dati": {}}


NOW = lambda d: datetime.fromisoformat(d + "T12:00:00").replace(tzinfo=timezone.utc)  # noqa: E731


class CampiRiga(unittest.TestCase):
    def test_protetto_long_short(self):
        # long da 100 con stop 110: +10% garantito; short da 100 con stop 105: −5% al massimo; short con stop 90: +10%
        self.assertEqual(SR.protetto(riga("A", "long", 120, px_in=100, trail=110)), 10.0)
        self.assertEqual(SR.protetto(riga("B", "short", 95, px_in=100, trail=105)), -5.0)
        self.assertEqual(SR.protetto(riga("C", "short", 80, px_in=100, trail=90)), 10.0)
        # d_in di stato_moneta (prima dell'arrotondamento) ha la precedenza
        self.assertEqual(SR.protetto(riga("D", "short", 80, px_in=100, trail=90, d_in=-0.071291)), 7.13)
        # ingresso del lunedì (senza trailing) e flat: nessun valore
        self.assertIsNone(SR.protetto(riga("E", "long", 1, evento="ingresso", d0=0.2)))
        self.assertIsNone(SR.protetto(riga("F", "flat", 1, px_in=1, trail=1)))

    def test_rel_btc(self):
        # long: moneta +20%, BTC +10% nello stesso intervallo -> +10 punti
        self.assertEqual(SR.rel_btc(riga("A", "long", 120, px_in=100), 50000, 55000), 10.0)
        # short: moneta −20% (short +20%), BTC −10% (short su BTC +10%) -> +10 punti; BTC +10% -> short su BTC −10% -> +30
        self.assertEqual(SR.rel_btc(riga("B", "short", 80, px_in=100), 50000, 45000), 10.0)
        self.assertEqual(SR.rel_btc(riga("B", "short", 80, px_in=100), 50000, 55000), 30.0)
        # prezzo di BTC mancante -> None; la riga BTC è il riferimento -> None
        self.assertIsNone(SR.rel_btc(riga("A", "long", 120, px_in=100), None, 55000))
        self.assertIsNone(SR.rel_btc(riga("BTC", "long", 120, px_in=100), 50000, 55000))

    def test_arricchisci_usa_chiusure_di_btc_alla_data(self):
        f = btc_f({"2026-11-15": 50000, "2026-12-06": 45000})
        o = out("2026-12-06", [riga("BTC", "short", 45100, ing="2026-11-16", px_in=50050, trail=48000),
                               riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=90),
                               riga("BBB", "long", 2, ing="2026-11-30", px_in=1, trail=1.5),       # BTC del 29/11 mancante
                               riga("NEW", "long", 3, evento="ingresso", sig="2026-12-06"),
                               riga("FLT", "flat", 1)])
        self.assertTrue(SR.arricchisci(o, f))
        R = {r["t"]: r for r in o["righe"]}
        self.assertEqual(R["AAA"]["rel_btc"], 10.0)        # short +20% contro short su BTC +10%
        self.assertEqual(R["AAA"]["protetto"], 10.0)
        self.assertIsNone(R["BBB"]["rel_btc"])
        self.assertEqual(R["BBB"]["protetto"], 50.0)
        self.assertIsNone(R["NEW"]["protetto"])
        self.assertNotIn("rel_btc", R["FLT"])
        # senza chiusure di BTC un rel_btc già calcolato resta; nessuna modifica
        self.assertFalse(SR.arricchisci(o, None))
        self.assertEqual(R["AAA"]["rel_btc"], 10.0)

    def test_esposizione(self):
        o = out("2026-12-06", [riga("A", "long", 110, px_in=100, trail=105),     # +10%, protetto +5
                               riga("B", "short", 90, px_in=100, trail=110),     # +10%, protetto −10
                               riga("C", "short", 110, px_in=100, trail=120),    # −10%
                               riga("D", "short", 1, evento="ingresso"),         # nuova, senza prezzo
                               riga("E", "flat", 1), riga("F", None, None)])
        e = SR.esposizione(o)
        self.assertEqual((e["long"], e["short"], e["n"], e["nuove"]), (1, 3, 4, 1))
        self.assertEqual((e["verso"], e["quota_verso"]), ("short", 75.0))
        self.assertAlmostEqual(e["media_aperte"], 3.33, places=2)
        # netta (1 − 3)/4 = −50%: mercato +10% -> −5%, −10% -> +5% (beta 1)
        self.assertEqual((e["netta"], e["impatto"]["su"], e["impatto"]["giu"]), (-50.0, -5.0, 5.0))
        self.assertEqual((e["protette"], e["con_stop"]), (1, 3))
        self.assertIn("beta 1", e["nota"])
        self.assertIsNone(SR.esposizione(out("2026-12-06", [riga("E", "flat", 1)]))["quota_verso"])


class Registro(unittest.TestCase):
    F = btc_f({"2026-11-15": 50000, "2026-12-06": 45000, "2026-12-13": 40000, "2026-12-16": 39000, "2026-12-20": 44000,
               "2026-12-27": 46000})

    def setUp(self):
        self.reg = SR.vuoto()

    def sett(self, d, righe, provv=False, now=None):
        return SR.aggiorna(self.reg, out(d, righe, provv), self.F, NOW(now or d))

    def op(self, t, ing=None):
        return next(o for o in self.reg["operazioni"] if o["t"] == t and (ing is None or o["ing"] == ing))

    def test_avvio_ingresso_uscita_short_invertito(self):
        # settimana 1 (avvio): AAA short già aperto (pre), BTC short già aperto (pre), NEW long ingresso nuovo
        self.assertTrue(self.sett("2026-12-06", [riga("BTC", "short", 45000, ing="2026-11-16", px_in=50000, trail=48000),
                                                 riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=95),
                                                 riga("NEW", "long", 10, evento="ingresso", sig="2026-12-06"),
                                                 riga("FLT", "flat", 3)]))
        a, n = self.op("AAA"), self.op("NEW")
        self.assertTrue(a["pre"])
        self.assertEqual((a["px_in"], a["nota_pre"], a["btc_in"]), (100, SR.NOTA_PRE, 50000.0))
        self.assertFalse(n["pre"])
        self.assertEqual((n["ing"], n["px_in"], n["px_in_stimato"], n["btc_in"]), ("2026-12-07", 10, True, 45000.0))
        self.assertEqual(self.reg["inizio"], "2026-12-06")
        p = self.reg["settimane"][0]
        self.assertEqual((p["carta"], p["carta_tutte"], p["btc_idx"], p["w32"], p["n"], p["n_pre"]), (100.0, 100.0, 100.0, 100.0, 1, 2))

        # settimana 2: NEW ha il px_in vero (11) e sale a 12.1; AAA scende a 72; BTC a 40000
        self.sett("2026-12-13", [riga("BTC", "short", 40000, ing="2026-11-16", px_in=50000, trail=44000),
                                 riga("AAA", "short", 72, ing="2026-11-16", px_in=100, trail=85),
                                 riga("NEW", "long", 12.1, ing="2026-12-07", px_in=11, trail=9)])
        n = self.op("NEW")
        self.assertEqual(n["px_in"], 11)
        self.assertNotIn("px_in_stimato", n)
        p = self.reg["settimane"][-1]
        self.assertAlmostEqual(p["carta"], 110.0, places=3)                      # solo NEW: +10%
        self.assertAlmostEqual(p["carta_tutte"], 100 * (1 + (0.10 + 0.10 + 0.1111111) / 3), places=3)
        self.assertAlmostEqual(p["btc_idx"], 100 * 40000 / 45000, places=3)
        self.assertAlmostEqual(p["w32"], 100 * (1 + 5000 / 45000), places=3)    # short su BTC

        # settimana 3: AAA esce dal trailing in settimana con px_out dello scanner (short invertito); NEW esce per EMA (stimato)
        self.sett("2026-12-20", [riga("BTC", "short", 44000, ing="2026-11-16", px_in=50000, trail=44000),
                                 riga("AAA", "flat", 90, evento="uscita", motivo="trailing", da="short", uscita="2026-12-17",
                                      px_out=85.1),
                                 riga("NEW", "flat", 11.5, evento="uscita", motivo="oltre la EMA 21", da="long",
                                      ing="2026-12-07", px_in=11, trail=10)])
        a, n = self.op("AAA"), self.op("NEW")
        self.assertEqual((a["usc"], a["px_out"], a["stimato"], a["motivo"]), ("2026-12-17", 85.1, False, "trailing"))
        self.assertAlmostEqual(a["rend"], 14.9)                                  # short da 100 a 85,1
        self.assertAlmostEqual(a["btc_rend"], (39000 / 50000 - 1) * 100)          # BTC del 16/12 (giorno prima dell'uscita)
        self.assertEqual((n["usc"], n["px_out"], n["stimato"]), ("2026-12-21", 11.5, True))
        self.assertAlmostEqual(n["rend"], 4.55)
        self.assertAlmostEqual(n["btc_rend"], (44000 / 45000 - 1) * 100, places=2)
        R = SR.riepilogo(self.reg)
        self.assertEqual(R["stato"], "attivo")
        self.assertEqual((R["stat"]["avanti"]["n"], R["stat"]["pre"]["n"]), (1, 1))   # pre contate a parte
        self.assertEqual(R["stat"]["avanti"]["stimati"], 1)
        self.assertEqual(R["chiuse"][0]["t"], "NEW")

    def test_in_raccolta_e_riepilogo(self):
        self.sett("2026-12-06", [riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=95)])
        R = SR.riepilogo(self.reg)
        self.assertEqual((R["stato"], R["aperte"]["pre"], R["aperte"]["n"], R["chiuse"]), ("in raccolta", 1, 0, []))

    def test_idempotente_senza_duplicati(self):
        w1 = [riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=95), riga("NEW", "long", 10, evento="ingresso")]
        self.assertTrue(self.sett("2026-12-06", w1))
        prima = json.dumps(self.reg, sort_keys=True)
        self.assertFalse(self.sett("2026-12-06", w1, now="2026-12-08"))           # stessa settimana rielaborata
        self.assertEqual(json.dumps(self.reg, sort_keys=True), prima)
        w2 = [riga("AAA", "short", 75, ing="2026-11-16", px_in=100, trail=90), riga("NEW", "long", 11, ing="2026-12-07", px_in=10.5)]
        self.sett("2026-12-13", w2)
        self.assertFalse(self.sett("2026-12-13", w2))
        self.assertFalse(self.sett("2026-12-06", w1))                             # settimana più vecchia: ignorata
        self.assertEqual(len(self.reg["operazioni"]), 2)
        self.assertEqual(len(self.reg["settimane"]), 2)
        self.assertEqual(len({(o["t"], o["ing"]) for o in self.reg["operazioni"]}), 2)

    def test_provvisorio_aspetta(self):
        w = [riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=95)]
        self.assertFalse(self.sett("2026-12-06", w, provv=True, now="2026-12-07"))
        self.assertEqual(self.reg["settimane"], [])
        self.assertTrue(self.sett("2026-12-06", w, provv=True, now="2026-12-09"))   # oltre 2 giorni: si registra com'è
        self.assertFalse(SR.aggiorna(self.reg, dict(out("2026-12-13", w), dati={"ritardo": True}), self.F, NOW("2026-12-14")))

    def test_dati_mancanti_resta_aperta(self):
        self.sett("2026-12-06", [riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=95),
                                 riga("BBB", "long", 2, ing="2026-11-30", px_in=1.5, trail=1.2)])
        self.sett("2026-12-13", [riga("AAA", None, None, nd="dati fermi al 2026-12-10")])   # BBB sparita dalla lista
        a, b = self.op("AAA"), self.op("BBB")
        self.assertNotIn("usc", a)
        self.assertNotIn("usc", b)
        self.assertEqual((a["nota"], b["nota"]), (SR.NOTA_MANC, SR.NOTA_MANC))
        self.assertEqual(self.reg["settimane"][-1]["carta_tutte"], 100.0)        # nessun rendimento inventato
        self.assertEqual(SR.riepilogo(self.reg)["aperte"]["manc"], ["AAA", "BBB"])
        # i dati tornano: la nota sparisce e il rendimento riparte dall'ultimo prezzo noto
        self.sett("2026-12-20", [riga("AAA", "short", 72, ing="2026-11-16", px_in=100, trail=85)])
        a = self.op("AAA")
        self.assertNotIn("nota", a)
        self.assertNotIn("usc", a)

    def test_verso_opposto_chiude_e_riapre(self):
        self.sett("2026-12-06", [riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=95)])
        self.sett("2026-12-13", [riga("AAA", "long", 90, evento="ingresso", sig="2026-12-13")])
        ch = self.op("AAA", "2026-11-16")
        self.assertEqual((ch["usc"], ch["px_out"], ch["stimato"], ch["motivo"]), ("2026-12-14", 90, True, "verso opposto"))
        self.assertAlmostEqual(ch["rend"], 10.0)
        nw = self.op("AAA", "2026-12-14")
        self.assertEqual((nw["lato"], nw["pre"], nw.get("px_in_stimato")), ("long", False, True))

    def test_file_e_giro(self):
        with tempfile.TemporaryDirectory() as d:
            o = out("2026-12-06", [riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=95)])
            r1 = SR.giro(o, Path(d), self.F, NOW("2026-12-07"))
            txt = (Path(d) / SR.FILE).read_text()
            r2 = SR.giro(o, Path(d), self.F, NOW("2026-12-07"))
            self.assertEqual((Path(d) / SR.FILE).read_text(), txt)
            self.assertEqual(r1, r2)
            self.assertEqual(r1["stato"], "in raccolta")
            self.assertIsNone(SR.giro(None, Path(d) / "vuota"))


class ScannerGiro(unittest.TestCase):
    """scanner.giro con un risultato salvato della settimana: aggiunge i campi, registra, non ricalcola né scarica."""

    def test_salvato_arricchito_e_registrato(self):
        with tempfile.TemporaryDirectory() as d:
            salvato = {"settimana": "2026-12-06", "regole": SC.REGOLE, "provvisorio": False, "righe": [
                riga("BTC", "short", 45000, ing="2026-11-16", px_in=50000, trail=48000),
                riga("AAA", "short", 80, ing="2026-11-16", px_in=100, trail=90, lev_max=10.0)], "dati": {}}
            (Path(d) / "scanner.json").write_text(json.dumps(salvato))
            f = btc_f({"2026-11-15": 50000, "2026-12-06": 45000})
            res = SC.giro(f, Path(d), now=NOW("2026-12-09"), net=object())
            R = {r["t"]: r for r in res["righe"]}
            self.assertEqual((R["AAA"]["rel_btc"], R["AAA"]["protetto"]), (10.0, 10.0))
            self.assertEqual(res["esposizione"]["short"], 2)
            self.assertEqual(res["registro_carta"]["aperte"]["pre"], 2)
            disk = json.loads((Path(d) / "scanner.json").read_text())
            self.assertIn("esposizione", disk)
            self.assertNotIn("registro_carta", disk)                              # il riepilogo non va in scanner.json
            self.assertTrue((Path(d) / SR.FILE).exists())


class Pagina(unittest.TestCase):
    T = (ROOT / "radar" / "dashboard_template.html").read_text()

    def test_blocchi(self):
        v = self.T[self.T.index('<div class="view" id="v-scanner"'):self.T.index("<!-- ============ GRAFICO")]
        for x in ('id="scEsp"', 'id="scEspB"', 'id="scSeg"', 'id="scSegB"', 'id="scRic"'):   # registro dei segnali al posto della carta (14/12)
            self.assertIn(x, v)
        js = self.T[self.T.index("/*@parte:scanner*/"):self.T.index("/*@fine:scanner*/")]
        for x in ("rel_btc", "protetto", "segnali", "esposizione", "In raccolta", "Solo informativ"):
            self.assertIn(x, js)


if __name__ == "__main__":
    unittest.main()
