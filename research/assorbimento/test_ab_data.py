"""Test del lettore dei dati (python3 -I test_ab_data.py). Solo dati finti in memoria: nessuna rete, nessun file reale."""
import hashlib
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as D  # noqa: E402

HDR = "open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore\n"
T0_MS = 1735689600000            # 2025-01-01 00:00 UTC in millisecondi


def row(t, o=100.0, h=101.0, l=99.0, c=100.5, v=10.0, qv=1000.0, n=5, tbv=4.0, tbq=400.0, close=None):
    close = t + 59999 if close is None else close
    return f"{t},{o},{h},{l},{c},{v},{close},{qv},{n},{tbv},{tbq},0\n"


class Tempi(unittest.TestCase):
    def test_millisecondi_e_microsecondi_danno_gli_stessi_minuti(self):
        ms = np.array([T0_MS, T0_MS + 60000, 1577836800000])
        us = ms * 1000
        self.assertTrue(np.array_equal(D.to_minutes(ms), D.to_minutes(us)))
        self.assertEqual(int(D.to_minutes(ms)[0]), T0_MS // 60000)
        self.assertEqual(str(np.datetime64(int(D.to_minutes(us)[0]) * 60, "s")), "2025-01-01T00:00:00")

    def test_soglia_senza_ambiguita_fino_al_2100(self):
        ms_2100 = 4102444800000                       # 2100-01-01 in ms: resta sotto la soglia
        self.assertEqual(int(D.to_minutes([ms_2100])[0]), ms_2100 // 60000)
        us_2017 = 1502928000000 * 1000                # 2017-08-17 in microsecondi: sopra la soglia
        self.assertEqual(int(D.to_minutes([us_2017])[0]), 1502928000000 // 60000)

    def test_file_misto_ms_e_us(self):
        raw = (row(T0_MS) + row((T0_MS + 60000) * 1000, close=(T0_MS + 119999) * 1000 + 999)).encode()
        p = D.parse_klines(raw)
        self.assertEqual(list(np.diff(p["t"])), [1])


class Lettura(unittest.TestCase):
    def test_con_e_senza_intestazione_stesso_risultato(self):
        body = row(T0_MS, qv=1000.0, tbq=400.0) + row(T0_MS + 60000, o=100.5, qv=2000.0, tbq=1500.0)
        a = D.parse_klines(body.encode())
        b = D.parse_klines((HDR + body).encode())
        for k in D.NAMES:
            self.assertTrue(np.array_equal(a[k], b[k]), k)
        self.assertEqual(len(a["t"]), 2)

    def test_colonne_per_posizione_non_per_nome(self):
        # intestazione con nomi sbagliati e scambiati: conta solo la posizione
        bad = "a,b,c,d,e,quote_volume,g,volume,i,taker_buy_quote_volume,taker_buy_volume,l\n"
        body = row(T0_MS, o=1, h=2, l=0.5, c=1.5, v=7.0, qv=1234.0, tbv=3.0, tbq=617.0)
        p = D.parse_klines((bad + body).encode())
        self.assertEqual((p["o"][0], p["h"][0], p["l"][0], p["c"][0]), (1.0, 2.0, 0.5, 1.5))
        self.assertEqual((p["v"][0], p["qv"][0], p["tbq"][0]), (7.0, 1234.0, 617.0))

    def test_poche_colonne_errore(self):
        with self.assertRaises(ValueError):
            D.parse_klines(b"1735689600000,1,2,0.5,1.5\n")

    def test_delta_taker(self):
        # acquisti aggressivi 400 su 1000 scambiati: vendite 600, delta -200
        self.assertEqual(float(D.delta_usd(1000.0, 400.0)), -200.0)
        self.assertEqual(float(D.delta_usd(1000.0, 1000.0)), 1000.0)
        self.assertEqual(float(D.delta_usd(1000.0, 0.0)), -1000.0)

    def test_unione_ordina_toglie_duplicati_e_taglia_la_fine(self):
        from datetime import date
        a = D.parse_klines((row(T0_MS + 60000, c=2.0) + row(T0_MS, c=1.0)).encode())
        b = D.parse_klines((row(T0_MS + 60000, c=3.0) + row(T0_MS + 86400000, c=9.0)).encode())
        u = D.assemble([a, b], end=date(2025, 1, 1))
        self.assertEqual(list(u["t"] - T0_MS // 60000), [0, 1])
        self.assertEqual(list(u["c"]), [1.0, 3.0])       # duplicato: resta l'ultimo; il 2 gennaio è tagliato


class Scarico(unittest.TestCase):
    def test_checksum(self):
        data = b"contenuto"
        sha = hashlib.sha256(data).hexdigest()
        self.assertTrue(D.verify(data, f"{sha}  BTCUSDT-1m-2025-01.zip\n"))
        self.assertFalse(D.verify(data + b"x", f"{sha}  BTCUSDT-1m-2025-01.zip\n"))

    def test_percorsi_e_user_agent(self):
        self.assertEqual(D.url_of(D.rel_spot("BTCUSDT", 2025, 1)),
                         "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2025-01.zip")
        self.assertEqual(D.url_of(D.rel_perp("ETHUSDT", 2020, 2)),
                         "https://data.binance.vision/data/futures/um/monthly/klines/ETHUSDT/1m/ETHUSDT-1m-2020-02.zip")
        self.assertTrue(D.rel_spot("BTCUSDT", 2025, 1).startswith("spot/"))
        self.assertEqual(D.UA["User-Agent"], "python-research-client/1.0 (public data download)")
        self.assertEqual(len(list(D.months(D.START, D.END))), 83)


if __name__ == "__main__":
    unittest.main(verbosity=1)
