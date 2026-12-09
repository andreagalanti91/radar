"""Riprova dell'invio Telegram (telegram.send) e riserva delle candele orarie dello stop di W3.2 (intraday.hourly_since).
Senza rete: requests.post / get finti, attese finte."""
import os
import unittest
from unittest import mock

import pandas as pd
import requests
from urllib3.exceptions import MaxRetryError, NewConnectionError

from radar import cli, intraday, telegram, weekly

ENV = {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "c"}


def resp(code, body=None, text=""):
    r = mock.Mock(ok=200 <= code < 300, status_code=code, text=text)
    r.json.return_value = body if body is not None else {}
    return r


OK = resp(200, {"ok": True, "result": {"message_id": 7}})


class TestSendRiprova(unittest.TestCase):
    def run_send(self, effects):
        sleeps = []
        with mock.patch.dict(os.environ, ENV), mock.patch("builtins.print"), \
                mock.patch.object(telegram.requests, "post", side_effect=effects) as post, \
                mock.patch.object(telegram, "_sleep", side_effect=sleeps.append, create=True):
            out = telegram.send("Stop toccato")
        return out, post.call_count, sleeps

    def test_429_con_retry_after_poi_200(self):
        out, n, sleeps = self.run_send([resp(429, {"ok": False, "error_code": 429, "parameters": {"retry_after": 7}}), OK])
        self.assertEqual(out, 7)            # valore vero: il chiamante marca l'evento
        self.assertEqual(n, 2)              # un solo messaggio consegnato
        self.assertEqual(sleeps, [7.0])     # rispetta retry_after

    def test_retry_after_con_tetto(self):
        out, n, sleeps = self.run_send([resp(429, {"parameters": {"retry_after": 600}}), OK])
        self.assertEqual((out, n), (7, 2))
        self.assertEqual(sleeps, [telegram.RETRY_AFTER_MAX])

    def test_timeout_di_lettura_non_si_ripete(self):
        out, n, sleeps = self.run_send([requests.exceptions.ReadTimeout("lettura"), OK])
        self.assertFalse(out)
        self.assertEqual(n, 1)              # nessun secondo POST: il messaggio potrebbe essere già arrivato
        self.assertEqual(sleeps, [])

    def test_connessione_caduta_dopo_invio_non_si_ripete(self):
        out, n, _ = self.run_send([requests.ConnectionError("Connection aborted."), OK])
        self.assertEqual((out, n), (False, 1))

    def test_400_nessuna_riprova(self):
        out, n, sleeps = self.run_send([resp(400, text="Bad Request"), OK])
        self.assertEqual((out, n, sleeps), (False, 1, []))

    def test_5xx_poi_ok(self):
        out, n, sleeps = self.run_send([resp(502), OK])
        self.assertEqual((out, n, sleeps), (7, 2, [2.0]))

    def test_connessione_non_aperta_si_ripete(self):
        e = requests.ConnectionError(MaxRetryError(None, "/", NewConnectionError(None, "rifiutata")))
        out, n, sleeps = self.run_send([e, requests.exceptions.ConnectTimeout("c"), OK])
        self.assertEqual((out, n, sleeps), (7, 3, [2.0, 5.0]))

    def test_tentativi_esauriti(self):
        out, n, _ = self.run_send([resp(503), resp(503), resp(503), OK])
        self.assertEqual((out, n), (False, 3))

    def test_tempo_massimo(self):
        clock = iter([0.0, 40.0, 40.0])
        with mock.patch.object(telegram, "_clock", side_effect=lambda: next(clock), create=True):
            out, n, sleeps = self.run_send([resp(429, {"parameters": {"retry_after": 10}}), OK])
        self.assertEqual((out, n, sleeps), (False, 1, []))   # 40 s + 10 s > 45 s: si rinuncia, il giro non si allunga

    def test_marcatore_solo_a_invio_confermato(self):
        """weekly_alerts: chiave dello stop salvata solo con il valore vero di send (stessa semantica di prima)."""
        st = {}
        c = _cur_long()
        h = _hours(pd.Timestamp("2026-12-08", tz="UTC"), 5, low=90.0)
        with mock.patch.dict(os.environ, ENV), mock.patch("builtins.print"), mock.patch.object(telegram, "_sleep", create=True), \
                mock.patch.object(telegram.requests, "post", side_effect=[resp(429, {"parameters": {"retry_after": 1}}), OK]), \
                mock.patch.object(weekly, "send_events", return_value=([], {})):
            cli.weekly_alerts(c, st, h=h)
        self.assertEqual(len(st["weekly_intraday_keys"]), 1)


# ------------------------------------------------------------------ candele orarie dello stop

NOW = pd.Timestamp.now(tz="UTC")                  # ora vera: il codice di prima non accettava `now`
START = NOW.floor("h") - pd.Timedelta(hours=5)    # 6 candele, l'ultima è l'ora in corso


def _hours(start, n, low=100.0):
    idx = pd.date_range(start, periods=n, freq="h")
    d = pd.DataFrame({"open": 105.0, "high": 110.0, "low": 104.0, "close": 106.0}, index=idx)
    d.iloc[-1, d.columns.get_loc("low")] = low
    return d


def _cur_long(trail=95.0):
    return {"status": "aperto", "side": "long", "trail": trail, "date": str((NOW - pd.Timedelta(days=1)).date()), "signal_date": "2026-11-30",
            "asset": "BTC", "price": 106.0, "entry_px": 100.0, "entry": "2026-12-01", "capital": 1000, "pnl_pct": 6.0}


def coinbase_rows(start, n, low_last):
    """Formato Coinbase: [time s, low, high, open, close, volume], dal più recente."""
    out = []
    for i in range(n):
        t = int((start + pd.Timedelta(hours=i)).timestamp())
        out.append([t, low_last if i == n - 1 else 104.0, 110.0, 105.0, 106.0, 3.0])
    return out[::-1]


class FakeGet:
    """requests.get finto: candele dall'inizio richiesto all'ora in corso; il minimo dell'ultima candela è `low`."""
    def __init__(self, binance_ok=False, coinbase_ok=True, low=90.0, da=None):
        self.calls, self.binance_ok, self.coinbase_ok, self.low, self.da = [], binance_ok, coinbase_ok, low, da

    def __call__(self, url, params=None, timeout=None):
        self.calls.append(url)
        if "binance" in url:
            if not self.binance_ok:
                raise requests.ConnectionError("giù")
            a = pd.Timestamp(params["startTime"], unit="ms", tz="UTC")
            n = int((NOW.floor("h") - a) / pd.Timedelta(hours=1)) + 1
            return resp(200, [[int((a + pd.Timedelta(hours=i)).timestamp() * 1000), "105", "110", "104", "106"]
                              for i in range(n)])
        if not self.coinbase_ok:
            raise requests.exceptions.HTTPError("503")
        assert "/products/BTC-USD/candles" in url, url
        a = pd.Timestamp(params["start"])
        a = max(a, self.da) if self.da is not None else a        # storia di Coinbase che parte solo da `da`
        b = min(pd.Timestamp(params["end"]).floor("h"), NOW.floor("h"))
        n = int((b - a) / pd.Timedelta(hours=1)) + 1
        return resp(200, coinbase_rows(a, n, self.low) if n > 0 else [])


class TestIntradayRiserva(unittest.TestCase):
    def setUp(self):
        intraday.__dict__.setdefault("ESITI", {})
        intraday.ESITI.clear()
        p1, p2 = mock.patch.object(intraday, "_sleep", create=True), mock.patch("builtins.print")
        p1.start(), p2.start()
        self.addCleanup(p1.stop), self.addCleanup(p2.stop)

    def fetch(self, g, start=None):
        """hourly_since con requests.get finto (vale anche per la firma di prima, senza `get` né `now`)."""
        with mock.patch.object(intraday.requests, "get", side_effect=g):
            return intraday.hourly_since(START if start is None else start, "BTCUSDT")

    def test_binance_ok(self):
        g = FakeGet(binance_ok=True)
        h = self.fetch(g)
        self.assertEqual(len(h), 6)
        self.assertEqual(len(g.calls), 1)
        self.assertEqual(intraday.ESITI["BTCUSDT"]["fonte"], "Binance")

    def test_binance_in_errore_usa_coinbase_e_trova_il_tocco(self):
        g = FakeGet(binance_ok=False, low=90.0)
        h = self.fetch(g)
        self.assertEqual(sum("binance" in u for u in g.calls), 2)       # due tentativi su Binance
        self.assertEqual(h.index[0], START)
        self.assertEqual(intraday.ESITI["BTCUSDT"], {"ok": True, "fonte": "Coinbase", "nota": None})
        hev, keys = weekly.check_intraday(_cur_long(95.0), [], h)       # stessa regola: minimo 90 ≤ livello 95
        self.assertEqual(len(hev), 1)
        self.assertEqual(hev[0]["level"], 95.0)

    def test_check_intraday_senza_h_usa_la_riserva(self):
        g = FakeGet(binance_ok=False, low=90.0)
        with mock.patch.object(intraday.requests, "get", side_effect=g):
            hev, _ = weekly.check_intraday(_cur_long(95.0), [])
        self.assertEqual(len(hev), 1)

    def test_entrambe_in_errore_stop_non_sorvegliato(self):
        g = FakeGet(binance_ok=False, coinbase_ok=False)
        h = self.fetch(g)
        self.assertTrue(h.empty)
        self.assertFalse(intraday.ESITI["BTCUSDT"]["ok"])
        line = cli.stop_orario_line(_cur_long())
        self.assertEqual(line, "candele orarie di BTC non disponibili: stop di BTC non sorvegliato finché dura")
        hl = cli.health("2026-12-07", [line], NOW.tz_localize(None))
        self.assertIn("stop di BTC non sorvegliato", hl)

    def test_nessuna_riga_senza_stop_da_sorvegliare(self):
        intraday.ESITI["BTCUSDT"] = {"ok": False, "fonte": None, "nota": "x"}
        self.assertIsNone(cli.stop_orario_line({"status": "nessuno", "asset": "BTC"}))
        intraday.ESITI.clear()
        self.assertIsNone(cli.stop_orario_line(_cur_long()))     # controllo non eseguito in questo giro: nessun allarme

    def test_candele_incomplete_scartate(self):
        vecchie = FakeGet(binance_ok=False, da=START)
        h = self.fetch(vecchie, START - pd.Timedelta(hours=10))   # prima candela diversa dall'inizio richiesto
        self.assertTrue(h.empty)                                  # le fonti non coprono le prime 10 ore
        self.assertFalse(intraday.ESITI["BTCUSDT"]["ok"])

    def test_eth_coinbase_product(self):
        self.assertEqual(intraday.coinbase_product("ETHUSDT"), "ETH-USD")


if __name__ == "__main__":
    unittest.main()
