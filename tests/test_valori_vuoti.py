"""Revisione di gennaio 2027 (research/revisione_gen27, difetti A6, N5, N6): un giorno presente ma VUOTO nelle fonti di W3.2 spegne i
segnali fino a 15 giorni e i controlli guardavano solo le date. Solo avvisi: dati, segnali e posizione non cambiano. Niente rete."""
import unittest

import numpy as np
import pandas as pd

from radar import coherence, weekly

DAYS = pd.date_range("2026-10-01", "2026-11-21", freq="D")


def fonti():
    px = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 2.0, "taker_buy_volume": 1.0}, index=DAYS)
    return {"spot": px.copy(), "perp": px.copy(), "funding": pd.DataFrame({"funding": 1e-4}, index=DAYS),
            "metrics": pd.DataFrame({"taker_buy_share": 0.5}, index=DAYS)}


class Invio:
    def __init__(self):
        self.msgs = []

    def __call__(self, t):
        self.msgs.append(t)
        return True


class TestValoriVuoti(unittest.TestCase):
    def test_dati_pieni_nessun_avviso(self):
        self.assertEqual(coherence.gaps(fonti()), {})

    def test_giorno_vuoto_nel_perpetuo_e_nel_funding(self):
        d = fonti()
        d["perp"].loc["2026-11-10", ["volume", "taker_buy_volume"]] = np.nan
        d["funding"].loc["2026-11-12", "funding"] = np.nan
        self.assertEqual(coherence.gaps(d), {"perp": ["2026-11-10"], "funding": ["2026-11-12"]})

    def test_acquisti_mancanti_ma_stimati_dalle_metriche_non_sono_un_buco(self):
        d = fonti()
        d["perp"].loc["2026-11-10", "taker_buy_volume"] = np.nan          # giorno OKX provvisorio: stima dalle metriche
        self.assertEqual(coherence.gaps(d), {})
        d["metrics"].loc["2026-11-10", "taker_buy_share"] = np.nan        # senza la stima il flusso è davvero vuoto
        self.assertEqual(coherence.gaps(d).get("perp"), ["2026-11-10"])

    def test_ultimi_due_giorni_in_arrivo_non_si_segnalano(self):
        d = fonti()
        d["perp"].loc["2026-11-20":, "taker_buy_volume"] = np.nan
        d["metrics"] = d["metrics"].loc[:"2026-11-19"]
        self.assertEqual(coherence.gaps(d), {})

    def test_il_messaggio_dice_la_conseguenza_una_volta_sola(self):
        d, inv, st = fonti(), Invio(), {}
        d["perp"].loc["2026-11-10", "taker_buy_volume"] = np.nan
        d["metrics"].loc["2026-11-10", "taker_buy_share"] = np.nan
        for _ in range(2):
            coherence.update(d, None, None, st, send=inv)
        self.assertEqual(len(inv.msgs), 1)
        self.assertIn("i segnali di W3.2 possono restare spenti", inv.msgs[0])

    def test_domenica_mancante_dice_che_la_decisione_puo_saltare(self):
        d, inv = fonti(), Invio()
        d["spot"] = d["spot"].drop(pd.Timestamp("2026-11-15"))            # domenica
        coherence.update(d, None, None, {}, send=inv)
        self.assertIn("la decisione di quella settimana può essere saltata", inv.msgs[0])
        d, inv = fonti(), Invio()
        d["spot"] = d["spot"].drop(pd.Timestamp("2026-11-11"))            # mercoledì
        coherence.update(d, None, None, {}, send=inv)
        self.assertNotIn("saltata", inv.msgs[0])


class TestTestoConferma(unittest.TestCase):
    def test_la_conferma_arriva_martedi(self):
        import inspect
        t = inspect.getsource(weekly.format_event)
        self.assertNotIn("Lunedì ti confermo", t)
        self.assertEqual(t.count("Martedì mattina ti confermo"), 2)


if __name__ == "__main__":
    unittest.main()
