"""Nome visualizzato del bot Telegram «RadarSignal» (rebrand del 21/12/2026): telegram.allinea_nome_bot con richieste simulate.
Idempotente, al massimo una volta al giorno, mai messaggi in chat, mai eccezioni."""
import os
import unittest
from unittest import mock

import requests

from radar import telegram


class _Resp:
    def __init__(self, body, status=200):
        self.body, self.status_code, self.ok = body, status, 200 <= status < 300
        self.content = b"x"

    def json(self):
        return self.body


class _Bot:
    """Finto server del bot: ricorda nome e descrizione breve, registra i metodi chiamati."""

    def __init__(self, name="Radar Signal BTC", short="", fail=(), boom=()):
        self.name, self.short, self.fail, self.boom, self.calls = name, short, set(fail), set(boom), []

    def post(self, url, json=None, timeout=None):
        metodo = url.rsplit("/", 1)[1]
        self.calls.append(metodo)
        assert "/bot" in url and timeout == telegram.BOT_TIMEOUT
        if metodo in self.boom:
            raise requests.ConnectionError("rete giù")
        if metodo in self.fail:
            return _Resp({"ok": False, "error_code": 429, "description": "Too Many Requests: retry after 600"}, 429)
        if metodo == "getMyName":
            return _Resp({"ok": True, "result": {"name": self.name}})
        if metodo == "getMyShortDescription":
            return _Resp({"ok": True, "result": {"short_description": self.short}})
        if metodo == "setMyName":
            self.name = json["name"]
            return _Resp({"ok": True, "result": True})
        if metodo == "setMyShortDescription":
            self.short = json["short_description"]
            return _Resp({"ok": True, "result": True})
        raise AssertionError(f"metodo non previsto: {metodo}")


ENV = {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "1"}


class AllineaNomeBot(unittest.TestCase):
    def _run(self, bot, st, oggi="2026-12-21"):
        with mock.patch.dict(os.environ, ENV), mock.patch.object(telegram.requests, "post", side_effect=bot.post):
            return telegram.allinea_nome_bot(st, oggi=oggi)

    def test_nome_vecchio_viene_cambiato_una_volta(self):
        bot, st = _Bot(), {}
        self.assertEqual(self._run(bot, st), "fatto")
        self.assertEqual((bot.name, bot.short), ("RadarSignal", "Segnali e analisi su crypto e mercati"))
        self.assertEqual(bot.calls, ["getMyName", "setMyName", "getMyShortDescription", "setMyShortDescription"])
        self.assertEqual(st[telegram.BOT_NOME_KEY], "2026-12-21")
        self.assertNotIn("sendMessage", bot.calls)

    def test_stesso_giorno_nessuna_chiamata(self):
        bot, st = _Bot(), {telegram.BOT_NOME_KEY: "2026-12-21"}
        self.assertIsNone(self._run(bot, st))
        self.assertEqual(bot.calls, [])

    def test_gia_allineato_solo_letture(self):
        bot = _Bot(name="RadarSignal", short="Segnali e analisi su crypto e mercati")
        st = {telegram.BOT_NOME_KEY: "2026-12-20"}
        self.assertEqual(self._run(bot, st), "ok")
        self.assertEqual(bot.calls, ["getMyName", "getMyShortDescription"])
        self.assertEqual(st[telegram.BOT_NOME_KEY], "2026-12-21")

    def test_errori_non_propagano_e_si_riprova_domani(self):
        bot, st = _Bot(fail={"setMyName"}, boom={"getMyShortDescription"}), {}
        self.assertEqual(self._run(bot, st), "errore")
        self.assertEqual(bot.name, "Radar Signal BTC")
        self.assertEqual(st[telegram.BOT_NOME_KEY], "2026-12-21")
        self.assertIsNone(self._run(bot, st))                     # stesso giorno: niente secondo tentativo
        bot.fail.clear(); bot.boom.clear()
        self.assertEqual(self._run(bot, st, oggi="2026-12-22"), "fatto")
        self.assertEqual(bot.name, "RadarSignal")

    def test_senza_token_non_fa_nulla(self):
        st = {}
        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": ""}), \
                mock.patch.object(telegram.requests, "post", side_effect=AssertionError("nessuna chiamata")):
            self.assertIsNone(telegram.allinea_nome_bot(st))
        self.assertNotIn(telegram.BOT_NOME_KEY, st)

    def test_risposta_non_json_non_rompe(self):
        class Rotta(_Resp):
            def json(self):
                raise ValueError("html")
        st = {}
        with mock.patch.dict(os.environ, ENV), mock.patch.object(telegram.requests, "post", return_value=Rotta({}, 502)):
            self.assertEqual(telegram.allinea_nome_bot(st, oggi="2026-12-21"), "errore")

    def test_giro_orario_la_chiama_in_modo_non_bloccante(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "radar", "cli.py"), encoding="utf-8").read()
        self.assertIn('_soft("nome del bot Telegram", telegram.allinea_nome_bot, st)', src)


if __name__ == "__main__":
    unittest.main()
