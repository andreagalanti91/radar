"""Supporti e resistenze di struttura su entrambi i lati del prezzo (radar/livelli.py, struttura; segnalazione del 05/12/2026:
«sul grafico vedo resistenze fino a 38 k, più in basso non è presente più niente»).

Dati reali: giornaliero BTC/USDT spot dal 01/09/2019 al 04/12/2026 (chiusura 45.500 $, copia di data/spot.csv del report
pubblicato il 05/12) e minimo/massimo delle ore successive del report (40.832,87 – 45.937,5 $, Binance spot 5 minuti).
Prima della correzione la mappa aveva un solo supporto di struttura (38.555 $), nessuna resistenza, e il 42.000 toccato in
giornata spariva dal grafico."""
import re
import unittest
from pathlib import Path

import pandas as pd

from radar import livelli as L

ROOT = Path(__file__).resolve().parents[1]
DATI = ROOT / "tests/dati_livelli/btc_ohlc_20261204.csv"
INTR = {"stato": "ok", "candele_fino": "2026-12-04", "da": "2026-12-05 00:00", "a": "2026-12-05 14:16", "min": 40832.87,
        "max": 45937.5, "ultimo": 43293.28, "n": 172, "fonte": "Binance spot, candele da 5 minuti"}
SR = ("supporto", "resistenza")


def daily() -> pd.DataFrame:
    return pd.read_csv(DATI, index_col=0, parse_dates=True)


class Struttura(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = daily()
        cls.o = L.compute(cls.d, {}, None, n_paths=500, intraday=INTR)
        # quello che il grafico mostra: livelli della mappa + livelli già toccati oggi (LVX.rowsTc, srLevels)
        cls.vis = [x for x in cls.o["livelli"] + cls.o["toccati"] if x["tipo"] in SR]

    def lati(self, px):
        return sorted((x["prezzo"] for x in self.vis if x["prezzo"] <= px), reverse=True), sorted(x["prezzo"] for x in self.vis if x["prezzo"] > px)

    def test_dati(self):
        self.assertEqual(str(self.d.index[-1].date()), "2026-12-04")
        self.assertEqual(self.o["prezzo"], 45500.0)

    def test_tre_per_lato_prezzo_report_e_live(self):
        for px in (45500.0, 41300.0):
            sotto, sopra = self.lati(px)
            self.assertGreaterEqual(len(sotto), 3, (px, sotto))
            self.assertGreaterEqual(len(sopra), 3, (px, sopra))
            self.assertLess(min(sotto), 33000, (px, sotto))       # non si ferma più a 38,5 k

    def test_massimo_sei_per_lato(self):
        st = [x for x in self.vis if x.get("struttura")]
        self.assertLessEqual(sum(x["prezzo"] > 45500 for x in st), L.SR_MAX)
        self.assertLessEqual(sum(x["prezzo"] <= 45500 for x in st), L.SR_MAX)

    def test_zone_storiche_sotto(self):
        sotto, _ = self.lati(41300.0)
        self.assertTrue(any(32917 <= p <= 39600 for p in sotto), sotto)   # fascia di 37.024 di radar/levels.py
        self.assertTrue(any(25211 <= p <= 31804 for p in sotto), sotto)   # fascia di 29.364

    def test_resistenze_sopra_report(self):
        _, sopra = self.lati(45500.0)
        self.assertTrue(any(48190 <= p <= 49000 for p in sopra), sopra)
        self.assertTrue(any(56553 <= p <= 61844 for p in sopra), sopra)

    def test_toccato_oggi_resta_visibile(self):
        tc = [x for x in self.o["toccati"] if x["tipo"] in SR]
        x = next((x for x in tc if abs(x["prezzo"] - 42000) < 1), None)      # minimo di swing del 12/2021 (42.000,30) e del 04/12
        self.assertIsNotNone(x, [y["prezzo"] for y in tc])
        self.assertIn("minimo delle ultime 5 settimane (04/12)", x["cosa"])
        self.assertEqual(x["toccato"]["lato"], "minimo")
        self.assertNotIn("prob", x)                                   # toccato: niente probabilità di tocco
        self.assertEqual(sum(1 for y in self.vis if abs(y["prezzo"] - 42000) < 1), 1)   # una riga sola (struttura + minimo 5 settimane)

    def test_descrizione_e_prezzi_veri(self):
        w = L.weekly(self.d)
        veri = set(w["low"].round(2)) | set(w["high"].round(2))
        for x in (y for y in self.vis if y.get("struttura")):
            self.assertRegex(x["cosa"], r"^(minimo|massimo) di swing settimanale del \d\d/\d{4}, (\d+ tocchi dal \d\d/\d{4} \(fascia .+\)|1 tocco)")
            self.assertIn(round(x["prezzo"], 2), veri, x)                 # nessun prezzo inventato
            self.assertEqual(x["tipo"], "resistenza" if x["prezzo"] > 45500 else "supporto")
            self.assertLessEqual(x["fascia"][0], x["prezzo"])
            self.assertLessEqual(x["prezzo"], x["fascia"][1])

    def test_probabilita_dove_ce_il_cono(self):
        for x in self.o["livelli"]:
            if x.get("struttura"):
                self.assertTrue(x.get("prob") is None or 0 <= x["prob"] <= 100, x)

    def test_senza_futuro(self):
        """Tagliando i dati al 30/06/2026 ogni livello è un pivot (prezzo, settimana) anche sulla storia completa: un pivot usa
        solo le SR_K settimane complete dopo, nessun dato futuro."""
        w, k = L.weekly(self.d), L.SR_K
        piv = {(float(w["low"].iloc[j]), str(w.index[j].date())) for j in range(k, len(w) - k) if w["low"].iloc[j] == w["low"].iloc[j - k:j + k + 1].min()}
        piv |= {(float(w["high"].iloc[j]), str(w.index[j].date())) for j in range(k, len(w) - k) if w["high"].iloc[j] == w["high"].iloc[j - k:j + k + 1].max()}
        for cut in ("2022-06-30", "2024-03-31", "2026-06-30"):
            part = L.struttura(self.d.loc[:cut], 50000.0, minimo=99, massimo=99, raggio=9)
            self.assertTrue(part)
            for x in part:
                self.assertIn((x["prezzo"], x["formato"]), piv, cut)

    def test_studio_invariato(self):
        """build() senza struttura resta lo studio (oggi.json): un solo supporto di swing attivo su questi dati."""
        o = L.build(self.d, storici=L.STORICI)
        self.assertEqual([round(x["prezzo"]) for x in o["livelli"] if x["tipo"] in SR and not x.get("provvisorio")], [38555])


class Tenuta(unittest.TestCase):
    """La tenuta storica D3 di Oggi (preview.sr_rows) per un livello di struttura viene SOLO dalla tabella misurata sui livelli di
    struttura (research/preview/sr_hold_struttura.json), mai da quella dello studio N4 (sr_hold.json, altri livelli)."""
    @staticmethod
    def tab(hold):
        return {"rows": [{"scale": "D3", "side": s, "type": t, "dist": d, "touches": 99, "hold_pct": hold, "random_pct": hold - 1}
                         for s in SR for t in ("W", "tutti") for d in ("0-3%", "3-8%", "8-15%", "tutte")]}

    def test_tabella_della_struttura(self):
        from radar import preview
        o = L.compute(daily(), {}, None, n_paths=300)
        vecchia, nuova = self.tab(11.0), self.tab(77.0)
        rr = preview.sr_rows(o, tab=vecchia, tab_str=nuova)
        vicine = [r for r in rr if r["hold_pct"] is not None]
        self.assertTrue(vicine)
        self.assertEqual({r["hold_pct"] for r in vicine}, {77.0})
        self.assertTrue(all(r["hold_pct"] is None for r in preview.sr_rows(o, tab=vecchia, tab_str={})))   # tabella mancante: niente %
        # livelli dello studio (senza "struttura"): tabella N4 come prima
        st = L.build(daily(), storici=L.STORICI)
        self.assertEqual({r["hold_pct"] for r in preview.sr_rows(st, tab=vecchia, tab_str=nuova) if r["hold_pct"] is not None} or {11.0}, {11.0})

    def test_file_misurato(self):
        import json
        from radar import preview
        j = json.loads(preview.SR_HOLD_STR.read_text())
        self.assertNotEqual(preview.SR_HOLD_STR, preview.SR_HOLD)
        self.assertIn("livelli.struttura", j["source"])
        d3 = [r for r in j["rows"] if r["scale"] == "D3" and r["type"] == "W"]
        self.assertEqual(len(d3), 8)
        self.assertTrue(all(r["touches"] >= 20 for r in d3))

    def test_nota_intraday_ruolo_sul_prezzo_intraday(self):
        o = L.compute(daily(), {}, None, n_paths=300, intraday={**INTR, "ultimo": 41300.0})
        self.assertIn("resistenza 42.000 $", o["nota_intraday"])
        self.assertIn("resistenza 45.821 $", o["nota_intraday"])
        o = L.compute(daily(), {}, None, n_paths=300, intraday={**INTR, "ultimo": 43293.28})
        self.assertIn("supporto 42.000 $", o["nota_intraday"])


class Pagina(unittest.TestCase):
    T = (ROOT / "radar/dashboard_template.html").read_text()

    def test_grafico_con_toccati_e_ruolo_sul_prezzo_live(self):
        lvx = self.T[self.T.index("const LVX = window.LVX"):self.T.index("// riga della scala")]
        self.assertIn('o.prezzo > p ? "resistenza" : "supporto"', lvx)
        self.assertIn("const rowsTc", lvx)
        self.assertIn("L.toccati", lvx)
        self.assertIn("LVX.rowsTc().forEach", self.T)                   # linee del Grafico
        self.assertIn("const all = LVX.rowsTc(px);", self.T)           # tabella del Grafico
        sr = self.T[self.T.index("const SRALL"):self.T.index("const REF_SUBS")]
        self.assertIn("NEWLV.toccati", sr)
        self.assertTrue(re.search(r"window\.onRef\(\(\) => \{ table\(\); if \(cs\) \{ nowPx\(\); drawLevels\(\);", self.T))


if __name__ == "__main__":
    unittest.main()
