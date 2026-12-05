"""Card "Funding e flussi dei futures" (radar/funding_ctx.py, E2 variante A): i sei stati e le soglie, file mancanti o vecchi
("non disponibile" esplicito, mai eccezioni), soglia delle 17 ore sui pagamenti 8h, confronto con i numeri dell'anteprima
(stato/ux-varianti/funding/dati.json) su una copia ridotta dei file di data/ del 03/12/2026 08:03 UTC. Niente rete."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from radar import funding_ctx as F

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "dati_funding_ctx"
ANTEPRIMA = ROOT / "stato" / "ux-varianti" / "funding" / "dati.json"
NOW = pd.Timestamp("2026-12-02 12:00")          # mercoledì: settimana lun 30/11 → dom 06/12


def pagamenti(a, b, cambio="2026-12-01 16:00", fino=NOW, da="2026-10-01"):
    """Pagamenti 8h: `a` fino a prima di `cambio`, `b` da `cambio` in poi."""
    idx = pd.date_range(da, fino, freq="8h")
    return pd.Series([a if t < pd.Timestamp(cambio) else b for t in idx], index=idx)


def dati(a, b, pf=0.5, now=NOW, pf_fino=None, **kw):
    """Argomenti di compute(): feature giornaliere fino a ieri, funding giornaliero = somma dei 3 pagamenti."""
    pays = pagamenti(a, b, fino=now, **kw)
    daily = pays.groupby(pays.index.normalize()).sum()
    daily = daily[daily.index < now.normalize()]
    idx = pd.date_range("2026-06-01", now.normalize() - pd.Timedelta(days=1))
    pfs = pd.Series(pf, index=idx)
    if pf_fino is not None:
        pfs[pfs.index > pd.Timestamp(pf_fino)] = float("nan")
    feats = pd.DataFrame({"close": 1.0, "funding": daily.reindex(idx), "pf14z": pfs}, index=idx)
    return {"feats": feats, "pays": pays, "daily_raw": daily}


class Stati(unittest.TestCase):
    def esito(self, side, a, b, pf):
        r = F.compute("BTC", side, NOW, **dati(a, b, pf))
        self.assertTrue(r["disponibile"], r)
        return r

    def test_attiva_short(self):
        r = self.esito("short", -0.00012, -0.00012, 0.5)        # fund7 ≈ −0,00036 < −0,0003 e flusso > 0
        self.assertEqual(r["stato"], "attiva")
        self.assertAlmostEqual(r["funding"]["stima_domenica"], -0.00036)
        self.assertTrue(r["esito"]["funding_ok"] and r["esito"]["flusso_ok"])
        self.assertEqual(r["esito"]["testo"], "La regola di distribuzione scatterebbe domenica.")

    def test_attiva_long(self):
        r = self.esito("long", 0.0004, 0.0004, -0.5)             # fund7 ≈ 0,0012 > 0,0009 e flusso < 0
        self.assertEqual(r["stato"], "attiva")
        self.assertEqual(r["funding"]["soglia_giorno"], 0.0009)

    def test_vicina_funding_senza_flusso(self):
        r = self.esito("short", -0.00012, -0.00012, -0.5)        # funding oltre soglia ma flusso dal lato sbagliato
        self.assertEqual(r["stato"], "vicina")
        r = self.esito("short", -0.00009, -0.00009, 0.5)         # progresso 0,9
        self.assertEqual(r["stato"], "vicina")

    def test_lontana(self):
        r = self.esito("short", 0.00005, 0.00005, 0.5)           # funding dal lato opposto: progresso negativo
        self.assertEqual(r["stato"], "lontana")
        self.assertLess(r["esito"]["progresso_funding"], 0)

    def test_si_avvicina(self):
        r = self.esito("short", -0.00004, -0.00008, -0.5)        # 24 ore fa 0,40, ora 0,71
        self.assertAlmostEqual(r["esito"]["progresso_24h_prima"], 0.4)
        self.assertAlmostEqual(r["esito"]["progresso_funding"], (5 * -0.00004 + 16 * -0.00008) / 7 / -0.0003)
        self.assertEqual(r["stato"], "si avvicina")

    def test_si_allontana(self):
        r = self.esito("short", -0.000085, -0.00005, -0.5)       # 24 ore fa 0,85, ora 0,58
        self.assertEqual(r["stato"], "si allontana")

    def test_stabile_a_meta_strada(self):
        r = self.esito("short", -0.00006, -0.00006, -0.5)        # 0,6 e 0,6
        self.assertEqual(r["stato"], "stabile")
        self.assertEqual(r["esito"]["testo"], "La regola di distribuzione è a metà strada, ferma.")

    def test_sei_stati_e_soglie(self):
        self.assertEqual(set(F.STATI), {"attiva", "vicina", "lontana", "si avvicina", "si allontana", "stabile"})
        c = F.classifica
        self.assertEqual(c(2.0, 2.0, True, True), "attiva")
        self.assertEqual(c(0.8, 0.0, False, True), "vicina")
        self.assertEqual(c(0.4999, 0.0, True, False), "lontana")
        self.assertEqual(c(0.5, 0.39, False, False), "si avvicina")
        self.assertEqual(c(0.5, 0.40, False, False), "stabile")     # variazione esattamente 0,1: ferma
        self.assertEqual(c(0.79, 0.90, False, False), "si allontana")
        self.assertEqual(c(0.6, None, False, False), "stabile")

    def test_lunedi_non_somma_la_domenica_prima(self):
        now = pd.Timestamp("2026-11-30 05:00")                    # lunedì: 24 ore prima è la settimana precedente
        r = F.compute("BTC", "short", now, **dati(-0.00005, -0.00005, -0.5, now=now, cambio="2026-11-29 16:00"))
        self.assertAlmostEqual(r["funding"]["stima_24h_prima"], 3 * -0.00005)
        self.assertAlmostEqual(r["funding"]["stima_domenica"], 3 * -0.00005)


class NonDisponibile(unittest.TestCase):
    def test_nessuna_posizione(self):
        r = F.compute("BTC", None, NOW, **dati(0.0001, 0.0001))
        self.assertFalse(r["disponibile"])
        self.assertEqual(r["stato"], "non disponibile")
        self.assertIn("nessuna posizione", r["motivo"])

    def test_funding_8h_fermo_oltre_17_ore(self):
        d = dati(-0.00006, -0.00006, -0.5)
        d["pays"] = d["pays"][d["pays"].index <= "2026-12-01 16:00"]      # fermo da 20 ore, giornaliero fresco: nessuna riserva
        r = F.compute("BTC", "short", NOW, **d)
        self.assertFalse(r["disponibile"])
        self.assertEqual(r["stato"], "non disponibile")
        self.assertIn("funding fermo (ultimo pagamento 8h: 01/12 16:00 UTC)", r["motivo"])

    def test_funding_8h_entro_17_ore(self):
        d = dati(-0.00006, -0.00006, -0.5)
        d["pays"] = d["pays"][d["pays"].index <= "2026-12-01 20:00"]      # ultimo pagamento 01/12 16:00
        r = F.compute("BTC", "short", pd.Timestamp("2026-12-02 09:00"), **d)
        self.assertTrue(r["disponibile"])                                  # 17 ore esatte: ancora valido
        self.assertEqual(r["funding"]["metodo"], "pagamenti 8h")

    def test_flusso_vecchio(self):
        r = F.compute("BTC", "short", NOW, **dati(-0.00006, -0.00006, -0.5, pf_fino="2026-11-27"))
        self.assertFalse(r["disponibile"])
        self.assertIn("flusso dei futures fermo", r["motivo"])

    def test_candele_vecchie(self):
        d = dati(-0.00006, -0.00006, -0.5)
        d["feats"] = d["feats"][d["feats"].index <= "2026-11-25"]
        r = F.compute("BTC", "short", NOW, **d)
        self.assertFalse(r["disponibile"])
        self.assertIn("candele", r["motivo"])

    def test_troppi_giorni_senza_funding(self):
        d = dati(-0.00006, -0.00006, -0.5, now=pd.Timestamp("2026-12-05 12:00"))
        keep = lambda s: s[(s.index < "2026-11-30") | (s.index >= "2026-12-04")]   # lun–mer senza funding da nessuna fonte
        d["pays"], d["daily_raw"] = keep(d["pays"]), keep(d["daily_raw"])
        d["feats"].loc["2026-11-30":"2026-12-03", "funding"] = float("nan")
        r = F.compute("BTC", "short", pd.Timestamp("2026-12-05 12:00"), **d)
        self.assertFalse(r["disponibile"])
        self.assertIn("funding mancante", r["motivo"])

    def test_input_rotti_mai_eccezioni(self):
        for kw in ({"feats": None, "pays": None, "daily_raw": None},
                   {"feats": pd.DataFrame({"x": [1]}), "pays": "rotto", "daily_raw": 3},
                   {"feats": dati(0, 0)["feats"], "pays": pd.Series(dtype=float), "daily_raw": pd.Series(dtype=float)}):
            r = F.compute("BTC", "short", NOW, **kw)
            self.assertFalse(r["disponibile"])
            self.assertTrue(r["motivo"])
            json.dumps(r)

    def test_cartella_vuota_e_file_rotti(self):
        with tempfile.TemporaryDirectory() as td:
            r = F.build(td, sides={"BTC": "short", "ETH": "long"}, now=NOW, verbose=False)
            self.assertEqual(set(r), {"BTC", "ETH"})
            for a in r.values():
                self.assertFalse(a["disponibile"])
                self.assertIn("mancano", a["motivo"])
            for p in FIX.iterdir():
                shutil.copy(p, td)
            Path(td, "spot.csv").write_text("rotto\n\x00\x01")
            r = F.build(td, sides={"BTC": "short", "ETH": "short"}, now="2026-12-03 08:03", verbose=False)
            self.assertFalse(r["BTC"]["disponibile"])
            self.assertTrue(r["ETH"]["disponibile"])            # un asset rotto non ferma l'altro
            json.dumps(r)

    def test_dati_vecchi_dal_vivo(self):
        r = F.build(FIX, now="2026-12-05 14:00", verbose=False)     # file del 03/12, giro del 05/12
        for a in r.values():
            self.assertFalse(a["disponibile"])
            self.assertIn("fermo", a["motivo"])


class Anteprima(unittest.TestCase):
    """Copia ridotta dei file di data/ del 03/12/2026 08:03 UTC: gli stessi numeri di stato/ux-varianti/funding/dati.json."""

    def test_numeri_dell_anteprima(self):
        a = json.loads(ANTEPRIMA.read_text())
        r = F.build(FIX, now=a["asof"], verbose=False)
        b = r["BTC"]
        self.assertTrue(b["disponibile"])
        self.assertEqual((b["side"], b["domenica"], b["stato"]), (a["side"], a["domenica"], a["esito"]["frase"]))
        for k in ("soglia_giorno", "fund7_ora", "stima_domenica", "stima_24h_prima", "media_ultimi_3_pagamenti_8h",
                  "ultimo_campione_orario"):
            self.assertAlmostEqual(b["funding"][k], a["funding"][k], places=12, msg=k)
        for k in ("live_flow_ora", "stima_domenica", "stima_24h_prima"):
            self.assertAlmostEqual(b["flusso"][k], a["flusso"][k], places=9, msg=k)
        self.assertAlmostEqual(b["flusso"]["oggi_parziale_coinalyze"], a["flusso"]["oggi_parziale_coinalyze"], places=4)
        for k in ("funding_ok", "flusso_ok"):
            self.assertEqual(b["esito"][k], a["esito"][k])
        for k in ("progresso_funding", "progresso_24h_prima"):
            self.assertAlmostEqual(b["esito"][k], a["esito"][k], places=9)
        self.assertEqual(b["funding"]["giorni_settimana"][:3], a["funding"]["giorni_settimana"][:3])
        self.assertEqual(b["funding"]["metodo"], "pagamenti 8h")

    def test_eth_e_lato_dallo_stato(self):
        r = F.build(FIX, now="2026-12-03 08:03", verbose=False)    # lati da state.json della copia
        e = r["ETH"]
        self.assertTrue(e["disponibile"])
        self.assertEqual(e["side"], "short")
        self.assertIsNone(e["funding"]["ultimo_campione_orario"])     # funding_live.csv ha solo BTC
        self.assertIsNone(e["flusso"]["oggi_parziale_coinalyze"])     # cz_daily.csv è solo BTC
        self.assertIn(e["stato"], F.STATI)


if __name__ == "__main__":
    unittest.main()
