"""Bot Telegram, gruppo C delle decisioni del 05/12/2026 (stato/DECISIONI-05-12.md, stato/BOT-STATI.md): lista definitiva dei
messaggi (C1), VIX senza «Buy/Sell» (C2), resoconto del lunedì in formato W3.2 (C3), xinbox tolto (C4) e problemi 2, 3, 5, 6.
Nessuna rete e nessun messaggio vero: invii e getUpdates sono finti."""
import contextlib
import importlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import cli, coherence, journal, telegram, vix, weekly
from test_alerts import _fonti, _giro_finto, cur
from test_telegram_formato import LIMIT, check_html
from test_vix import q

ROOT = Path(__file__).resolve().parent.parent
CHAT = "12345"


def _src(rel: str) -> str:
    return (ROOT / rel).read_text()


def _upd(uid, text=None, **extra):
    m = {"message_id": uid, "date": 1793433600, "chat": {"id": int(CHAT)}}
    if text is not None:
        m["text"] = text
    m.update(extra)
    return {"update_id": uid, "message": m}


class _Diario(unittest.TestCase):
    """Base: diario e stato in una cartella temporanea, token e chat finti."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for p in (mock.patch.object(journal, "JOURNAL_FILE", self.tmp / "journal.json"),
                  mock.patch.object(journal, "STATE_FILE", self.tmp / "state.json"),
                  mock.patch.object(journal, "TG_STATE_FILE", self.tmp / "tg_state.json"),
                  mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "finto", "TELEGRAM_CHAT_ID": CHAT})):
            p.start()
            self.addCleanup(p.stop)
        (self.tmp / "state.json").write_text(json.dumps(
            {"tg_offset": 10, "weekly": {"status": "aperto", "side": "long", "signal_date": "2026-10-25"}}))

    def giro(self, ups, invio_ok=True):
        calls = []

        def fake(method, **kw):
            calls.append((method, kw))
            if method == "getUpdates":
                return {"ok": True, "result": ups}
            return {"ok": True} if (invio_ok(kw) if callable(invio_ok) else invio_ok) else {"ok": False, "description": "rete"}

        with mock.patch.object(journal, "_api", side_effect=fake), mock.patch("builtins.print"):
            n = journal.poll()
        return n, [kw for m, kw in calls if m == "sendMessage"]

    def stato(self):
        """state.json con sopra lo stato di getUpdates, che dal 12/12/2026 sta in tg_state.json (journal.load_tg_state)."""
        st = json.loads((self.tmp / "state.json").read_text())
        tg = self.tmp / "tg_state.json"
        return {**st, **json.loads(tg.read_text())} if tg.exists() else st


# ---------------------------------------------------------------- C4: xinbox tolto

class TestC4XinboxTolto(_Diario):
    def test_modulo_e_riferimenti_tolti(self):
        with self.assertRaises(ImportError):
            importlib.import_module("radar.xinbox")
        self.assertFalse((ROOT / "tests" / "test_xinbox.py").exists())
        for rel in ("radar/cli.py", "radar/journal.py", ".github/workflows/daily.yml", ".github/workflows/liqsnap.yml"):
            self.assertNotRegex(_src(rel), r"import xinbox|xinbox\.[a-z_]+\(|\"xinbox\"", rel)
        self.assertNotIn("/trade", journal.HELP)
        self.assertNotIn("trader", journal.HELP.lower())

    def test_comandi_del_trader_non_esistono_piu(self):
        j = {"exchange": "bybit/okx", "trades": [], "ref": {}}
        for c in ("/trade long 73200 stop 72100 tp 77600", "/trader riepilogo"):
            self.assertIn("Comando non riconosciuto", journal.handle(c, "2026-12-05 08:00:00", j, {}))

    def test_post_inoltrati_ignorati_senza_risposta(self):
        """Problema 7 (xinbox salvava qualsiasi messaggio inoltrato o foto): ora foto, inoltri e link non fanno nulla."""
        ups = [_upd(10, None, photo=[{"file_id": "x"}], caption="grafico"),
               _upd(11, "guarda https://x.com/a/status/1", forward_origin={"type": "user"}),
               _upd(12, "https://twitter.com/a/status/2")]
        n, sent = self.giro(ups)
        self.assertEqual((n, sent), (0, []))
        self.assertEqual(self.stato()["tg_offset"], 13)
        self.assertFalse((self.tmp / "journal.json").exists())

    def test_i_dati_storici_restano(self):
        self.assertTrue((ROOT / "data" / "xinbox" / "posts.json").exists())


# ---------------------------------------------------------------- C2: VIX senza «Buy/Sell» e «segnale»

class TestC2Vix(unittest.TestCase):
    def test_niente_buy_sell_segnale(self):
        casi = [vix.format_buy(q(31.2)), vix.format_sell(q(14.1)), vix.format_first(q(18.4)), vix.format_first(q(33.5)),
                vix.format_first(q(13.0, (), live=False))]
        for t in casi:
            errs, testo = check_html(t)
            self.assertEqual(errs, [], t)
            self.assertLess(len(t), LIMIT)
            for parola in ("buy", "sell", "segnale", "segnali"):
                self.assertNotIn(parola, testo.lower(), testo)
            self.assertIn("Solo contesto: W3.2 non cambia.", testo)

    def test_righe_di_testa(self):
        self.assertTrue(vix.format_buy(q(31.2)).startswith("📊 <b>VIX sopra 30 · paura alta sulle borse</b>"))
        self.assertTrue(vix.format_sell(q(14.1)).startswith("📊 <b>VIX sotto 15 · borse tranquille</b>"))
        self.assertTrue(vix.format_first(q(18.4)).startswith("📊 <b>VIX 18,4 · borse nella norma</b>"))   # un decimale (voce 17)

    def test_soglie_e_orari_invariati(self):
        self.assertEqual((vix.HIGH, vix.LOW, vix.REARM_HIGH, vix.REARM_LOW, vix.STEP_H), (30.0, 15.0, 25.0, 17.0, 4))


# ---------------------------------------------------------------- C1: messaggi morti tolti, allarme unico

class TestC1MessaggiTolti(_Diario):
    def test_salute_tutto_ok_non_parte_piu(self):
        """Con il riepilogo spento partiva «✅ Radar attivo · tutto ok»: messaggio dormiente, tolto. Con problemi parte come prima."""
        inviati = []
        with mock.patch.dict(os.environ, {"RADAR_HEARTBEAT": "1", "RADAR_DAILY_BRIEF": "0"}):
            st = {}
            self.assertFalse(cli.heartbeat(cur("nessuno"), st, pd.Timestamp("2026-12-05 07:10"), "2026-12-04", [],
                                           lambda t: inviati.append(t) or True))
            self.assertEqual((inviati, st.get("heartbeat")), ([], "2026-12-05"))
            self.assertTrue(cli.heartbeat(cur("nessuno"), {}, pd.Timestamp("2026-12-05 07:10"), "2026-12-04", ["x"],
                                          lambda t: inviati.append(t) or True))
        self.assertNotIn("tutto ok", _src("radar/weekly.py").split("def format_heartbeat")[1].split("\ndef ")[0].split('"""')[2])

    def test_comando_limit_e_v2_tolti(self):
        j = {"exchange": "bybit/okx", "trades": [], "ref": {}}
        st = {"weekly": {"status": "aperto", "side": "long", "signal_date": "2026-10-25"}}
        r = journal.handle("/entrato 67000 0,01 v2", "2026-12-05 08:00:00", j, st)
        self.assertIn("BTC · Ingresso LONG", r)                                  # «v2» non sceglie più un'altra strategia
        self.assertIn("W3.2 · id", r)
        self.assertEqual(j["trades"][0]["strategy"], "w2")
        self.assertIn("Comando non riconosciuto", journal.handle("/limit 66500 0,015", "2026-12-05 09:00:00", j, st))
        self.assertEqual(len(j["trades"][0]["entries"]), 1)
        self.assertNotIn("/limit", journal.HELP)
        self.assertNotIn("/limit", journal.__doc__)

    def test_comandi_wallet_tolti(self):
        j = {"exchange": "bybit/okx", "trades": [], "ref": {}}
        for c in ("/osservati", "/candidati", "/sostituisci 1 abc", "/conferma 1", "/scarta abc"):
            self.assertIn("Comando non riconosciuto", journal.handle(c, "2026-12-05 08:00:00", j, {}), c)
        aiuto = journal.handle("/aiuto", "2026-12-05 08:00:00", j, {})
        self.assertNotIn("allet", aiuto)
        self.assertNotIn("in pausa", aiuto)

    def test_sentinella_e_scout_non_inviano(self):
        for rel in ("radar/wallets.py", "radar/scout.py"):
            self.assertNotIn("telegram.send", _src(rel), rel)
            self.assertNotIn("SENTINELLA", _src(rel), rel)

    def test_eventi_v2_non_piu_calcolati(self):
        from radar import live
        self.assertFalse(hasattr(live, "diff_events"))
        self.assertNotIn("diff_events(report)", _src("radar/cli.py"))
        self.assertTrue(callable(live.save_state))                                # lo stato di v2 per la pagina resta

    def test_alias_inutilizzati_tolti(self):
        for n in ("_dm", "_pc"):
            self.assertFalse(hasattr(telegram, n), n)

    def test_chiavi_vecchie_fuori_dallo_stato(self):
        st = {"intra": {"seen": [1]}, "commod": {}, "intraday_keys": [], "weekly": {"status": "nessuno"}}
        with mock.patch.object(cli, "STATE_FILE", self.tmp / "s.json"):
            cli._save_state(st)
        self.assertEqual(set(json.loads((self.tmp / "s.json").read_text())), {"weekly"})


def _w(eq, trades=(), dates=None):
    dates = dates or [str(d.date()) for d in pd.date_range("2026-11-01", periods=len(eq), freq="D")]
    return {"history": {"eq_dates": dates, "eq1": list(eq), "trades": list(trades)}}


def _stop(signal, exit_, pnl=-5.0, reason="stop", side="long"):
    return {"signal": signal, "entry": signal, "exit": exit_, "reason": reason, "pnl_pct": pnl, "side": side}


class TestC1AllarmeUnico(unittest.TestCase):
    """Soglie d'attenzione (guard) e limiti del backtest (limiti) in un solo messaggio a due livelli."""

    def setUp(self):
        from radar import allarme
        self.al = allarme
        self.msgs = []
        self.ok = lambda t: self.msgs.append(t) or True

    def test_livello_attenzione(self):
        st = {}
        out = self.al.update({"BTC": _w([100, 110, 92]), "ETH": None}, st, None, self.ok)
        self.assertEqual(len(self.msgs), 1)
        m = self.msgs[0]
        self.assertTrue(m.startswith("🚨 <b>BTC · Allarme strategia: attenzione</b>"), m)
        self.assertIn("−16,4% dal massimo del 02/11/2026 (soglia −15%)", m)
        self.assertIn("Livello 1 di 2", m)
        self.assertIn(telegram.foot(), m)
        self.assertEqual(check_html(m)[0], [])
        self.assertEqual(st["guard"]["sent"], ["dd:2026-11-02"])
        self.assertTrue(out["guard"]["alarm"])
        self.assertTrue(out["limiti"]["BTC"]["inside"])
        self.al.update({"BTC": _w([100, 110, 92]), "ETH": None}, st, None, self.ok)       # stesso evento: nessun doppione
        self.assertEqual(len(self.msgs), 1)

    def test_fuori_dal_backtest_un_solo_messaggio_per_i_due_livelli(self):
        """Calo −36%: scattano insieme la soglia d'attenzione (−15%) e quella «fuori dal backtest» (−35%, dal 02/01/2027). Prima due messaggi."""
        st = {}
        self.al.update({"BTC": _w([100, 110, 70])}, st, None, self.ok)
        self.assertEqual(len(self.msgs), 1)
        m = self.msgs[0]
        self.assertTrue(m.startswith("🚨 <b>BTC · Allarme strategia: fuori dal backtest</b>"), m)
        self.assertIn("peggiore storico −21,1%", m)
        self.assertIn("soglia −15%", m)
        self.assertIn("Livello 2 di 2", m)
        self.assertEqual(st["guard"]["sent"], ["dd:2026-11-02"])
        self.assertEqual(st["limiti"]["BTC"]["sent"], ["dd:2026-11-02"])

    def test_dal_primo_al_secondo_livello(self):
        st = {}
        self.al.update({"BTC": _w([100, 110, 92])}, st, None, self.ok)
        self.al.update({"BTC": _w([100, 110, 92, 70])}, st, None, self.ok)
        self.assertEqual(len(self.msgs), 2)
        self.assertIn("attenzione", self.msgs[0].split("\n")[0])
        self.assertIn("fuori dal backtest", self.msgs[1].split("\n")[0])

    def test_invio_fallito_si_riprova_e_niente_marcatori(self):
        st = {}
        with mock.patch("builtins.print"):
            self.al.update({"BTC": _w([100, 110, 70])}, st, None, lambda t: False)
        self.assertNotIn("sent", st["guard"])
        self.assertNotIn("sent", st["limiti"]["BTC"])
        self.al.update({"BTC": _w([100, 110, 70])}, st, None, self.ok)
        self.assertEqual(len(self.msgs), 1)

    def test_marcatori_gia_presenti_non_rifanno_partire_l_avviso(self):
        """Chi aveva già ricevuto i due avvisi separati non ne riceve un terzo dopo l'unione (stesse chiavi di stato)."""
        st = {"guard": {"sent": ["dd:2026-11-02"]}, "limiti": {"BTC": {"sent": ["dd:2026-11-02"]}}}
        self.al.update({"BTC": _w([100, 110, 70])}, st, None, self.ok)
        self.assertEqual(self.msgs, [])

    def test_eth_con_le_sue_soglie_e_chiavi(self):
        st = {}
        d = [str(x.date()) for x in pd.date_range("2026-11-25", periods=3, freq="D")]
        out = self.al.update({"BTC": None, "ETH": _w([100, 110, 92], dates=d)}, st, None, self.ok)
        self.assertTrue(self.msgs[0].startswith("🚨 <b>ETH · Allarme strategia: attenzione</b>"))
        self.assertIn("sent", st["guard_eth"])
        self.assertIsNone(out["guard"])
        self.assertTrue(out["guard_eth"]["alarm"])

    def test_un_modulo_rotto_non_ferma_l_altro(self):
        from radar import guard
        with mock.patch.object(guard, "compute", side_effect=RuntimeError("x")), mock.patch("builtins.print"):
            out = self.al.update({"BTC": _w([100, 110, 70])}, {}, None, self.ok)
        self.assertEqual(len(self.msgs), 1)
        self.assertIsNone(out["guard"])
        self.assertFalse(out["limiti"]["BTC"]["inside"])

    def test_il_giro_usa_l_allarme_unico(self):
        s = _src("radar/cli.py")
        self.assertIn('_im(".allarme", __package__).update(', s)
        self.assertNotIn('_im(".guard", __package__).update(', s)
        self.assertNotIn('_im(".limiti", __package__).update(', s)
        from radar import guard, limiti
        self.assertFalse(hasattr(guard, "format_alarm"))
        self.assertFalse(hasattr(limiti, "format_alarm"))


# ---------------------------------------------------------------- problema 2: risposte ai comandi del diario

class TestP2RisposteDelDiario(_Diario):
    def test_risposta_non_consegnata_si_rimanda_al_giro_dopo(self):
        n, sent = self.giro([_upd(10, "/entrato 67000 0,01")], invio_ok=False)
        self.assertEqual(n, 1)
        st = self.stato()
        self.assertEqual(st["tg_offset"], 11)
        self.assertEqual(len(st["tg_pending"]), 1)                               # il comando è registrato, la risposta in sospeso
        self.assertIn("Ingresso LONG registrato", st["tg_pending"][0]["text"])
        self.assertEqual(len(json.loads((self.tmp / "journal.json").read_text())["trades"]), 1)
        n, sent = self.giro([])                                                  # giro dopo: nessun comando nuovo, parte la risposta
        self.assertEqual(len(sent), 1)
        self.assertIn("Ingresso LONG registrato", sent[0]["text"])
        self.assertEqual(sent[0]["reply_to_message_id"], 10)
        self.assertEqual(self.stato().get("tg_pending"), [])
        self.assertEqual(len(json.loads((self.tmp / "journal.json").read_text())["trades"]), 1)   # nessuna doppia registrazione
        n, sent = self.giro([])
        self.assertEqual(sent, [])

    def test_risposta_consegnata_niente_in_sospeso(self):
        n, sent = self.giro([_upd(10, "/registro")])
        self.assertEqual((n, len(sent)), (1, 1))
        self.assertFalse(self.stato().get("tg_pending"))

    def test_le_risposte_in_sospeso_non_crescono_senza_limite(self):
        self.giro([_upd(10 + i, "/registro") for i in range(30)], invio_ok=False)
        self.assertLessEqual(len(self.stato()["tg_pending"]), journal.PENDING_MAX)

    def test_il_diario_segue_lo_stato_nella_cache_del_push_fallito(self):
        """Con il push fallito lo stato (con l'offset dei comandi già letti) andava in cache e il diario no: al giro dopo il
        comando risultava letto ma l'operazione non c'era più. Ora viaggiano insieme."""
        s = _src(".github/workflows/daily.yml")
        self.assertIn("cp data/state.json data/journal.json .state-cache/", s)
        self.assertIn('Path("data/journal.json")', s)
        self.assertEqual(s.count("path: .state-cache\n"), 2)                     # ripristino e salvataggio della cartella intera


# ---------------------------------------------------------------- problemi 3 e 5: coerenza

def _frame(days):
    return pd.DataFrame({"x": 1.0}, index=pd.DatetimeIndex(days))


class TestP5ChiaveDeiBuchi(unittest.TestCase):
    def dati(self, fine, manca):
        days = pd.date_range("2026-08-01", fine, freq="D")
        d = {k: _frame(days) for k in ("spot", "perp", "funding", "metrics")}
        d["perp"] = _frame(days.drop([pd.Timestamp(x) for x in manca]))
        return d

    def giro(self, st, fine, manca):
        out = []
        with mock.patch("builtins.print"):
            coherence.update(self.dati(fine, manca), None, None, st, send=lambda t: out.append(t) or True)
        return out

    def test_lo_stesso_buco_non_si_riannuncia_quando_scorre_la_finestra(self):
        """Buco di due giorni: il primo esce dalla finestra di 60 giorni, la chiave (primo giorno mancante) cambiava e
        l'avviso ripartiva per un buco già detto."""
        st = {}
        self.assertEqual(len(self.giro(st, "2026-11-21", ["2026-09-23", "2026-09-24"])), 1)
        self.assertEqual(self.giro(st, "2026-11-22", ["2026-09-23", "2026-09-24"]), [])
        self.assertEqual(self.giro(st, "2026-11-23", ["2026-09-23", "2026-09-24"]), [])   # il 23/09 è uscito dalla finestra
        self.assertEqual(self.giro(st, "2026-11-30", ["2026-09-23", "2026-09-24"]), [])

    def test_un_buco_nuovo_dopo_uno_gia_detto_si_annuncia(self):
        """Prima la chiave restava quella del primo giorno mancante: un secondo buco più recente passava in silenzio."""
        st = {}
        self.giro(st, "2026-11-21", ["2026-11-03"])
        m = self.giro(st, "2026-11-22", ["2026-11-03", "2026-11-15"])
        self.assertEqual(len(m), 1)
        self.assertIn("15/11", m[0])

    def test_marcatore_vecchio_non_rifa_partire_l_avviso(self):
        st = {"coherence": {"sent": ["gap:perp:2026-11-03"]}}
        self.assertEqual(self.giro(st, "2026-11-22", ["2026-11-03", "2026-11-04"]), [])

    def test_invio_fallito_si_riprova(self):
        st = {}
        with mock.patch("builtins.print"):
            coherence.update(self.dati("2026-11-21", ["2026-11-03"]), None, None, st, send=lambda t: False)
        self.assertEqual(len(self.giro(st, "2026-11-21", ["2026-11-03"])), 1)


class TestP3UnaVoltaSola(unittest.TestCase):
    def test_la_coerenza_non_fa_partire_anche_il_messaggio_di_salute(self):
        """Un buco nei dati aveva il suo avviso (coerenza), poi il messaggio di salute delle 07 e la riga del riepilogo. Ora:
        l'avviso suo e la riga del riepilogo; il messaggio di salute separato resta per gli altri problemi."""
        from radar.data import DATA_DIR, load_all
        if not all((DATA_DIR / f"{n}.csv").exists() for n in ("spot", "perp", "funding", "metrics", "fng")):
            self.skipTest("dati mancanti")
        d = load_all()
        with contextlib.ExitStack() as stack:
            brief, hb = _giro_finto(stack, d, RuntimeError("ETH rotto"), {},
                                    d["spot"].index.max() + pd.Timedelta(days=1, hours=7, minutes=10), return_value=False)
            stack.enter_context(mock.patch("radar.coherence.update",
                                           return_value={"problems": ["dati perp: 1 giorno mancante negli ultimi 60 (03/11)"]}))
            cli.daily()
        self.assertEqual(hb.call_args[0][4], ["W3.2 ETH non calcolato"])                   # problemi passati alla salute
        self.assertIn("dati perp: 1 giorno mancante", brief.call_args[1]["health"])         # riga del riepilogo


# ---------------------------------------------------------------- problema 6: formati

class TestP6Formati(unittest.TestCase):
    def test_coerenza_date_italiane(self):
        prev = {"2026-08-23": ["long", "2026-08-24", "2026-11-09", "ema"]}
        ch = coherence.history_changes(prev, {"2026-08-23": ["long", "2026-08-24", "2026-10-26", "trail"]})
        self.assertEqual(ch, ["trade con segnale del 23/08/2026: uscita 09/11/2026 (media a 21 settimane) diventata "
                              "26/10/2026 (uscita automatica)"])
        m = coherence.format_alert(["x"], "ETH")
        self.assertTrue(m.startswith("⚠️ <b>ETH · Dati da verificare prima della prossima decisione</b>"))
        self.assertNotIn("Apri la dashboard", m)       # link solo nei messaggi di trading (regola approvata il 25/11/2026)
        out = []
        days = pd.date_range("2026-10-01", "2026-11-21", freq="D")
        d = {k: _frame(days) for k in ("spot", "perp", "funding", "metrics")}
        d["funding"] = _frame(days.drop(pd.Timestamp("2026-11-12")))
        prov = {"last": [{"date": "2026-11-15", "changed": True, "decision_p": "ingresso short", "decision_d": "nessuna"}]}
        with mock.patch("builtins.print"):
            coherence.update(d, None, prov, {}, send=lambda t: out.append(t) or True)
        self.assertIn("fonte funding: 1 giorno mancante negli ultimi 60 (12/11)", out[0])
        self.assertIn("decisione del 15/11:", out[0])   # data recente: senza anno (regola comune delle date, 07/12/2026)
        self.assertNotRegex(out[0], r"\d{4}-\d{2}-\d{2}")

    def test_prefisso_unico_degli_avvisi_tecnici(self):
        self.assertTrue(telegram.format_run_stopped("X").startswith("⚠️ <b>Radar · giro interrotto</b>"))
        self.assertTrue(weekly.format_heartbeat(None, "2026-12-04", "x", ["a"], "2026-12-05").startswith("⚠️ <b>Radar · 1 problema tecnico</b>"))

    def test_eth_in_uscita_con_il_motivo_nel_riepilogo(self):
        e = cur("uscita", date="2026-12-06")
        e.update(asset="ETH", reason="ema", side="long")
        m = telegram.today_brief({"weekly": cur("nessuno", date="2026-12-06"), "weekly_eth": e}, "2026-12-07")
        # 07/12 è lunedì: «oggi all'apertura (00:00 UTC)» (INCOERENZE.md, voce 2)
        self.assertIn("<b>Chiusura oggi all'apertura (00:00 UTC)</b> (settimana chiusa sotto la media a 21 settimane)", m)

    def test_guard_senza_punto_decimale_ne_date_iso(self):
        from radar import guard
        g = guard.compute(_w([100, 110, 92]), "2026-11-01")
        self.assertEqual(g["why"], ["equity −16,4% dal massimo del 02/11/2026 (soglia −15%)"])


# ---------------------------------------------------------------- C3: resoconto del lunedì

def _rep():
    b = cur("aperto", date="2026-12-06")
    b.update(asset="BTC", side="short", entry="2026-11-16", entry_px=65286.0, price=60216.0, trail=75764.0, pnl_pct=7.5,
             capital=30000.0, history={"m1": {"n": 13, "win_rate": 92.3, "total_pct": 712.8, "max_dd_pct": -21.1},
                                       "final_10k_1x": 81278, "trades": []})
    e = {"asset": "ETH", "status": "nessuno", "price": 3010.0, "date": "2026-12-06", "capital": 30000.0,
         "history": {"m1": {"n": 11, "win_rate": 63.6, "total_pct": 410.0, "max_dd_pct": -27.5}, "final_10k_1x": 51000, "trades": []}}
    return {"weekly": b, "weekly_eth": e,
            "scanner": {"settimana": "2026-12-06", "conteggi": {"long": 5, "short": 41, "flat": 47, "nd": 49},
                        "nuovi": ["PEPE", "RUNE"], "uscite": ["XLM"], "provvisorio": False},
            "scommesse": {"importo": 100.0, "operazioni": [{"t": "PEPE", "v": "short", "stato": "aperta", "pnl_usd": 3.44},
                                                           {"t": "XRP", "v": "short", "stato": "chiusa", "pnl_usd": -3.0}]},
            "emergenti_carta": {"budget": 10000.0, "valore": 9880.0, "rendimento": -1.2, "posizioni": [{"t": "AAA"}], "n_chiuse": 0,
                                "stato": "in raccolta"},
            "trx_carta": {"capitale": 10000.0, "capitale_ora": 10000.0, "operazioni": [], "stato": {"lato": "flat"}}}


class TestC3ResocontoDelLunedi(unittest.TestCase):
    def setUp(self):
        from radar import resoconto
        self.r = resoconto

    def test_formato_w32(self):
        m = self.r.build(_rep(), "2026-12-07")
        righe = m.split("\n")
        self.assertEqual(righe[0], "📋 <b>Settimana chiusa dom 06/12 · nessuna azione</b>")
        self.assertEqual(check_html(m)[0], [])
        self.assertLess(len(m), LIMIT)
        vista = m.split("<blockquote")[0]
        for x in ("<b>BTC SHORT</b>", "<b>ETH</b>: nessuna posizione", "Scanner", "Sulla carta"):
            self.assertIn(x, vista)
        for x in ("Scommesse", "Short emergenti", "TRX"):
            self.assertIn(x, m)
        self.assertTrue(m.endswith(telegram.foot()))
        for vecchio in ("W3.1", "W2", "MACD", "RADAR SIGNAL", "RADARSIGNAL", "v2"):
            self.assertNotIn(vecchio, m)

    def test_azione_del_lunedi_nella_prima_riga(self):
        rep = _rep()
        rep["weekly_eth"] = dict(cur("segnale", date="2026-12-06"), asset="ETH", side="long")
        # il resoconto è di lunedì: l'ingresso deciso domenica è «all'apertura di oggi» (INCOERENZE.md, voce 2)
        self.assertIn("entra LONG su ETH all'apertura di oggi", self.r.build(rep, "2026-12-07").split("\n")[0])
        self.assertIn("entra LONG su ETH lunedì", self.r.build(rep, "2026-12-06").split("\n")[0])

    def test_registri_mancanti_si_dicono_senza_inventare(self):
        rep = {"weekly": _rep()["weekly"]}
        m = self.r.build(rep, "2026-12-07")
        self.assertIn("⚪ <b>ETH</b>: non calcolato", m)
        self.assertIn("Scanner: non disponibile", m)
        self.assertNotIn("Scommesse", m)
        self.assertEqual(self.r.build({}, "2026-12-07").split("\n")[0], "📋 <b>Settimana · dati non disponibili</b>")

    def test_non_invia_nulla_da_solo(self):
        s = _src("radar/resoconto.py")
        self.assertIn("--invia", s)
        with mock.patch.object(telegram, "send") as send, mock.patch("builtins.print"), \
                mock.patch.object(self.r, "carica", return_value=_rep()):
            self.r.main([])
        send.assert_not_called()

    def test_promemoria_aggiornato_a_w32_senza_segreti(self):
        s = _src("deploy/RESOCONTO-SETTIMANALE.md")
        for x in ("W3.2", "python3 -m radar.resoconto", "lunedì 08:41 ora italiana", "GitHub Secrets", "BTC", "ETH", "Scanner",
                  "Scommesse", "Short emergenti", "TRX"):
            self.assertIn(x, s)
        for x in ("W3.1", "rischio allo stop iniziale 10%"):
            self.assertNotIn(x, s)
        self.assertNotRegex(s, r"\d{8,10}:[A-Za-z0-9_-]{30,}")
        self.assertNotRegex(s, r"chat_id\s*=?\s*\d{6,}")


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------- correzioni dopo la revisione indipendente (05/12/2026)

class TestRevisioneRisposte(_Diario):
    def _api(self, risposte):
        calls = []

        def fake(method, **kw):
            calls.append(kw)
            r = risposte[min(len(calls) - 1, len(risposte) - 1)]
            if isinstance(r, Exception):
                raise r
            return r
        return calls, mock.patch.object(journal, "_api", side_effect=fake)

    def test_eccezione_nessun_secondo_invio_nello_stesso_giro(self):
        """Un timeout può arrivare dopo una consegna riuscita: ritentare subito in testo semplice mandava due risposte."""
        calls, p = self._api([TimeoutError("lento"), {"ok": True}])
        with p, mock.patch("builtins.print"):
            self.assertFalse(journal._reply(CHAT, "<b>x</b>", 5))
        self.assertEqual(len(calls), 1)

    def test_testo_semplice_solo_se_telegram_rifiuta_l_html(self):
        calls, p = self._api([{"ok": False, "description": "Bad Request: can't parse entities: Unsupported start tag"}, {"ok": True}])
        with p, mock.patch("builtins.print"):
            self.assertTrue(journal._reply(CHAT, "<b>x", 5))
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0].get("parse_mode"), "HTML")
        self.assertNotIn("parse_mode", calls[1])
        calls, p = self._api([{"ok": False, "description": "Too Many Requests: retry after 30"}, {"ok": True}])
        with p, mock.patch("builtins.print"):
            self.assertFalse(journal._reply(CHAT, "<b>x</b>", 5))
        self.assertEqual(len(calls), 1)

    def test_in_sospeso_con_data_e_tentativi(self):
        self.giro([_upd(10, "/registro")], invio_ok=False)
        p = self.stato()["tg_pending"][0]
        self.assertEqual(p["tries"], 1)
        self.assertRegex(p["since"], r"^\d{4}-\d{2}-\d{2}T")

    def test_scartata_dopo_tre_tentativi_falliti(self):
        self.giro([_upd(10, "/registro")], invio_ok=False)                      # tentativo 1
        n, sent = self.giro([], invio_ok=False)                                  # 2
        self.assertEqual((len(sent), self.stato()["tg_pending"][0]["tries"]), (1, 2))
        n, sent = self.giro([], invio_ok=False)                                  # 3: scartata
        self.assertEqual((len(sent), self.stato()["tg_pending"]), (1, []))
        n, sent = self.giro([], invio_ok=False)
        self.assertEqual(sent, [])

    def test_scartata_dopo_24_ore_senza_inviarla(self):
        st = self.stato()
        st["tg_pending"] = [{"text": "vecchia", "to": 3, "tries": 1, "since": "2020-01-01T00:00:00"},
                            {"text": "senza data", "to": 4}]                        # forma di prima della revisione: vale da ora
        (self.tmp / "state.json").write_text(json.dumps(st))
        n, sent = self.giro([])
        self.assertEqual([k["text"] for k in sent], ["senza data"])
        self.assertEqual(self.stato()["tg_pending"], [])


class TestRevisioneAllarme(unittest.TestCase):
    def test_gia_fuori_dal_backtest_resta_livello_2(self):
        """Limiti già superati e già annunciati; arriva un evento nuovo solo delle soglie d'attenzione (2 stop di fila): il
        messaggio non può dire «attenzione», che è il livello più basso."""
        from radar import allarme
        msgs = []
        st = {"guard": {"sent": ["dd:2026-11-02"]}, "limiti": {"BTC": {"sent": ["dd:2026-11-02"]}}}
        w = _w([100, 110] + [70] * 8,
               [_stop("2026-11-03", "2026-11-05", -2.0), _stop("2026-11-06", "2026-11-08", -2.0, "trail")])
        with mock.patch("builtins.print"):
            allarme.update({"BTC": w}, st, None, lambda t: msgs.append(t) or True)
        self.assertEqual(len(msgs), 1)
        self.assertTrue(msgs[0].startswith("🚨 <b>BTC · Allarme strategia: fuori dal backtest</b>"), msgs[0])
        self.assertIn("2 stop consecutivi in perdita", msgs[0])
        self.assertIn("Livello 2 di 2", msgs[0])
        self.assertEqual(st["limiti"]["BTC"]["sent"], ["dd:2026-11-02"])           # nessun marcatore dei limiti inventato


class TestRevisioneMinori(unittest.TestCase):
    def test_d5_capitale_di_w32_prima_di_quello_arrotondato(self):
        w = cur("aperto", date="2026-12-04", capital=30049.4, pnl_pct=10.0)
        pb = {"side": "long", "entry_px": 100000.0, "entry_date": "2026-11-16", "pnl_pct": 10.0, "pnl_usd": 3004.0,
              "capital_usd": 30000.0, "price": 130000.0, "stop": 120000.0}
        ev = weekly.format_event({"type": "w_trail", "w": dict(w, entry_px=100000.0, price=130000.0, trail=120000.0), "old": 118000.0})
        brief = telegram.today_brief({"weekly": w, "preview": {"position_block": pb}, "weekly_eth": w}, "2026-12-05")
        self.assertIn("(+$3.005)", ev)
        self.assertIn("<b>BTC LONG</b> · <b>+10,00%</b> (+$3.005)", brief)

    def test_resoconto_avvisa_se_i_dati_sono_prima_della_domenica(self):
        from radar import resoconto
        rep = _rep()
        self.assertNotIn("non arrivano", resoconto.build(rep, "2026-12-07"))
        rep["weekly"]["date"] = "2026-12-04"
        m = resoconto.build(rep, "2026-12-07")
        self.assertIn("⚠️ Dati fermi al 04/12: non arrivano alla chiusura di dom 06/12", m.split("<blockquote")[0])

    def test_cache_dello_stato_ripiego_sul_percorso_vecchio(self):
        try:
            import yaml
        except ImportError:                       # il runner del giro non ha PyYAML (requirements.txt)
            self.skipTest("PyYAML non installato")
        d = yaml.safe_load(_src(".github/workflows/daily.yml"))
        passi = [s for j in d["jobs"].values() for s in j["steps"]]
        nuovo = next(s for s in passi if s.get("name") == "Stato salvato in cache da un giro con push fallito")
        vecchio = next(s for s in passi if "percorso di prima" in (s.get("name") or ""))
        self.assertEqual(nuovo["with"]["path"], ".state-cache")
        self.assertEqual(vecchio["with"]["path"], ".state-cache/state.json")
        self.assertEqual(vecchio["uses"], "actions/cache/restore@v4")
        self.assertEqual((vecchio["with"]["key"], vecchio["with"]["restore-keys"]), (nuovo["with"]["key"], nuovo["with"]["restore-keys"]))
        self.assertEqual(vecchio["if"], f"steps.{nuovo['id']}.outputs.cache-matched-key == ''")
        self.assertLess(passi.index(nuovo), passi.index(vecchio))
        self.assertLess(passi.index(vecchio), next(i for i, s in enumerate(passi) if s.get("name") == "Scelta dello stato più recente"))
        self.assertIn("da togliere dopo il 12/12/2026", _src(".github/workflows/daily.yml"))

    def test_scout_candidati_visti_senza_invio(self):
        s = _src("radar/scout.py")
        blocco = s[s.index("    new_c = update_watch("):s.index('    log(f"[scout] fatto in')]
        self.assertIn('c["notified"] = today', blocco)
        self.assertEqual(blocco.count("wallets.save_watch(watch, data_dir / WATCH)"), 2)
        self.assertNotIn("telegram", blocco)
