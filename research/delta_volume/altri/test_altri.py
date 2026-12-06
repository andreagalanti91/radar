"""Test puri (senza rete) degli script di research/delta_volume/altri.
python3 -m unittest discover -s research/delta_volume/altri -p 'test_*.py' -q
"""
import io
import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scarica_bybit as sb  # noqa: E402
import scarica_liq as sl  # noqa: E402
import scarica_okx as so  # noqa: E402


class TestBybit(unittest.TestCase):
    def test_elenco(self):
        html = '<a href="BTCUSDT2020-03-26.csv.gz">x</a><a href="BTCUSDT2020-03-25.csv.gz">'
        self.assertEqual(sb.elenco_giorni(html), ["2020-03-25", "2020-03-26"])

    def test_aggrega_delta_e_close_ordinato(self):
        # trade non ordinati (succede nei file 2020): close = ultimo per timestamp
        df = pd.DataFrame({"timestamp": [65.0, 61.0, 10.0, 130.0],
                           "side": ["Sell", "Buy", "Buy", "Buy"],
                           "price": [99.0, 101.0, 100.0, 102.0],
                           "usd": [30.0, 50.0, 20.0, 5.0]})
        a = sb.aggrega(df).set_index("t")
        self.assertEqual(list(a.index), [0, 60, 120])
        self.assertEqual(a.loc[60, "vol_usd"], 80.0)
        self.assertEqual(a.loc[60, "buy_usd"], 50.0)
        self.assertEqual(a.loc[60, "delta_usd"], 20.0)
        self.assertEqual(a.loc[60, "close"], 99.0)
        self.assertEqual(a.loc[60, "n"], 2)

    def test_controlli_fuori_giorno_e_lati(self):
        df = pd.DataFrame({"timestamp": [0.0, 86400.0], "side": ["Buy", None],
                           "price": [1.0, 1.0], "usd": [1.0, 1.0]})
        q = sb.controlli("1970-01-01", df, sb.aggrega(df))
        self.assertEqual(q["minuti_fuori_giorno"], 1)
        self.assertIn("vuoto:1", q["lati_ignoti"])


class TestOkx(unittest.TestCase):
    def test_contratti_in_usd_e_lati(self):
        csv = ("instrument_name,trade_id,side,price,size,created_time,source\n"
               "BTC-USDT-SWAP,1,sell,50000,2,1000,0\n"
               "BTC-USDT-SWAP,2,buy,50000,1,2000,0\n")
        df, doppio = so.leggi_trade_okx(io.StringIO(csv))
        self.assertFalse(doppio)
        self.assertEqual(list(df["side"]), ["Sell", "Buy"])
        self.assertEqual(list(df["usd"]), [1000.0, 500.0])  # 1 contratto = 0.01 BTC
        a = sb.aggrega(df)
        self.assertEqual(a["delta_usd"].iloc[0], -500.0)

    def test_formato_vecchio_doppio_maiuscolo(self):
        csv = ("instrument_name,trade_id,side,price,size,created_time\r\n"
               "BTC-USDT-SWAP,7,SELL,100,4.0,1000\r\nBTC-USDT-SWAP,7,BUY,100,4.0,1000\r\n")
        df, doppio = so.leggi_trade_okx(io.StringIO(csv))
        self.assertTrue(doppio)
        self.assertEqual(len(df), 1)
        self.assertEqual(df["usd"].iloc[0], 4.0)
        self.assertTrue(df["side"].isna().all())
        csv1 = "instrument_name,trade_id,side,price,size,created_time\nX,1,BUY,100,1,0\nX,2,SELL,100,1,0\n"
        df1, d1 = so.leggi_trade_okx(io.StringIO(csv1))
        self.assertFalse(d1)
        self.assertEqual(list(df1["side"]), ["Buy", "Sell"])

    def test_giorno_utc8(self):
        # il file OKX del 1970-01-02 inizia alle 16:00 UTC del 1970-01-01
        df = pd.DataFrame({"timestamp": [57600.0], "side": ["Buy"], "price": [1.0], "usd": [1.0]})
        q = sb.controlli("1970-01-02", df, sb.aggrega(df), offset_s=so.OFFSET_S)
        self.assertEqual(q["minuti_fuori_giorno"], 0)


class TestLiq(unittest.TestCase):
    def test_binance_cm_lati_duplicati(self):
        df = pd.DataFrame({"time": [1000, 1000, 2000], "side": ["SELL", "SELL", "BUY"],
                           "order_status": ["FILLED"] * 3, "accumulated_fill_quantity": [7, 7, 3]})
        ev = sl.parse_binance_cm(df)
        self.assertEqual(len(ev), 2)
        self.assertEqual(dict(zip(ev.side, ev.usd)), {"long": 700.0, "short": 300.0})

    def test_gate_segno(self):
        rows = [{"size": "-327", "order_size": "327", "fill_price": "100", "time": 3600},
                {"size": "3080", "order_size": "-3080", "fill_price": "0", "order_price": "200", "time": 3601}]
        ev = sl.parse_gate(rows)
        self.assertEqual(list(ev.side), ["short", "long"])
        self.assertAlmostEqual(ev.usd.iloc[1], 3080 * 0.0001 * 200)

    def test_orario_zeri_solo_ore_coperte(self):
        ev = pd.DataFrame({"ts": [3_600_000 + 5], "side": ["long"], "usd": [10.0]})
        ore = pd.date_range("1970-01-01 00:00", periods=3, freq="h", tz="UTC")
        o = sl.orario(ev, "x", ore)
        self.assertEqual(len(o), 3)
        self.assertEqual(list(o.long_liq_usd), [0.0, 10.0, 0.0])
        self.assertEqual(list(o.n), [0, 1, 0])
        self.assertEqual(len(sl.orario(ev, "x")), 1)  # senza copertura: solo ore con eventi


if __name__ == "__main__":
    unittest.main()
