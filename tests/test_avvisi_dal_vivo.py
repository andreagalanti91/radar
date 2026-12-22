"""Difetti dal vivo A3, A4 e A5 della revisione del 22/12/2026 (research/revisione_dic22/REVISIONE.md). Senza rete, Telegram finto.
A3: un errore negli avvisi di W3.2 non deve fermare il controllo dello stop né lasciare «Sistema ok».
A4: lo stop di uno short sta sul perpetuo: il controllo orario guarda anche il massimo del perpetuo, non solo lo spot.
A5: l'uscita retroattiva di oltre 7 giorni della posizione che l'utente ha in corso si comunica."""
import contextlib
import unittest
from unittest import mock

import pandas as pd

from radar import cli, intraday, telegram, weekly
from radar.data import DATA_DIR

from tests.test_alerts import SIG, Sender, cur, trade
from tests.test_eth import eth_cur

P = mock.patch
DATI = all((DATA_DIR / f"{n}.csv").exists() for n in ("spot", "perp", "funding", "metrics", "fng", "eth_spot", "eth_perp",
                                                      "eth_funding", "eth_metrics"))


def boom(*_a, **_k):
    raise ValueError("guasto simulato")


def ore(high, low=None, close=None, start="2026-08-25", n=6):
    low = high * 0.98 if low is None else low
    close = (high + low) / 2 if close is None else close
    return pd.DataFrame({"open": close, "high": high, "low": low, "close": close},
                        index=pd.date_range(start, periods=n, freq="h", tz="UTC"))


class Base(unittest.TestCase):
    def setUp(self):
        p1, p2 = P("builtins.print"), P.dict("os.environ", {"RADAR_HEARTBEAT": "1", "RADAR_DAILY_BRIEF": "1"})
        p1.start(), p2.start()
        self.addCleanup(p1.stop), self.addCleanup(p2.stop)
        intraday.ESITI.clear()
        self.addCleanup(intraday.ESITI.clear)


class TestA3(Base):
    def test_errore_negli_eventi_lo_stop_si_controlla_lo_stesso(self):
        s, st = Sender(), {}
        with P.object(weekly, "send_events", side_effect=boom):
            cli.weekly_alerts(cur("aperto"), st, s, h=ore(71000.0, low=69000.0))       # minimo sotto lo stop 70.000
        self.assertEqual(len(s.texts), 1)
        self.assertIn("Stop toccato: chiudi il LONG", s.texts[0])
        self.assertTrue(st["weekly_intraday_keys"])                                    # una volta sola

    def test_errore_nel_controllo_non_perde_gli_eventi_inviati(self):
        s, st, pr = Sender(), {"weekly": {"notified": [], "entered": []}}, []
        with P.object(weekly, "check_intraday", side_effect=boom):
            sent = cli.weekly_alerts(cur("segnale"), st, s, h=ore(71000.0), problemi=pr)
        self.assertEqual([e["type"] for e in sent], ["w_signal"])
        self.assertIn(SIG, st["weekly"]["notified"])                                   # marcato: non si ripete al giro dopo
        self.assertEqual(pr, ["controllo dello stop di BTC in errore: stop di BTC non sorvegliato finché dura"])

    def test_un_messaggio_che_non_si_compone_si_dice(self):
        """Errore in un solo evento (send_events lo isola): non si marca, si riprova e va nella salute, non solo nel log."""
        s, st, pr = Sender(), {"weekly": {"notified": [], "entered": []}}, []
        with P.object(weekly, "format_event", side_effect=boom):
            self.assertEqual(cli.weekly_alerts(cur("segnale"), st, s, h=ore(71000.0, low=70500.0), problemi=pr), [])
        self.assertNotIn(SIG, st["weekly"]["notified"])
        self.assertEqual(pr, ["avvisi W3.2 BTC in errore: ingressi e uscite di BTC non inviati finché dura"])

    def test_messaggio_subito_e_una_volta_al_giorno(self):
        riga = "avvisi W3.2 ETH in errore: ingressi e uscite di ETH non inviati finché dura"
        altra = "controllo dello stop di BTC in errore: stop di BTC non sorvegliato finché dura"
        s, st, notte = Sender(), {}, pd.Timestamp("2026-12-22 03:07")
        hb = lambda now, pr, send=s: cli.heartbeat(cur("aperto"), st, now, "2026-12-21", pr, send)  # noqa: E731
        self.assertFalse(hb(notte, [riga], Sender(fail=True)))                         # non confermato: si riprova
        self.assertTrue(hb(notte, [riga]))
        self.assertFalse(hb(notte + pd.Timedelta(hours=1), [riga]))
        self.assertFalse(hb(pd.Timestamp("2026-12-22 07:07"), [riga]))                 # alle 07 non si ripete
        self.assertTrue(hb(pd.Timestamp("2026-12-22 09:07"), [riga, altra]))           # guasto diverso: si dice
        self.assertFalse(hb(pd.Timestamp("2026-12-22 10:07"), [riga, altra]))
        self.assertTrue(hb(pd.Timestamp("2026-12-23 02:07"), [riga]))                  # giorno nuovo
        self.assertIn("• " + riga, s.texts[0])

    @unittest.skipUnless(DATI, "dati mancanti")
    def giro(self, *guasti):
        """cli.daily() con dati veri, rete e Telegram finti, stop di BTC ed ETH toccati; ritorna i testi inviati."""
        from radar.data import load_all, load_asset
        d, s = load_all(), Sender()
        ora = d["spot"].index.max() + pd.Timedelta(days=1, hours=9, minutes=7)
        h = pd.DataFrame({"open": [50000.0], "high": [1e6], "low": [1.0], "close": [50000.0]}, index=[ora.floor("h")])
        aperto = {"status": "aperto"}
        with contextlib.ExitStack() as stack:
            for p in (P.object(cli, "update_all", return_value=d), P.object(cli, "update_asset", return_value=load_asset("ETH")),
                      P.object(cli, "_load_state", return_value={"weekly": aperto, "weekly_eth": aperto}),
                      P.object(cli, "_save_state"), P.object(cli, "_now", return_value=ora), P.object(cli, "diario_giro"),
                      P.object(telegram, "send", s), P("radar.coinalyze.update"), P("radar.provlog.update", return_value=None),
                      P("radar.conferme.update"), P.object(cli, "avvisi_mercato"), P("radar.vix.update"),
                      P("radar.allarme.update", return_value={}), P("radar.coherence.update", return_value={"problems": []}),
                      P("radar.preview.build", return_value=None), P("radar.macro.build", return_value=None),
                      P.object(cli, "stale_sources", return_value={}), P.object(cli, "collect_liquidations"),
                      P.object(cli, "evaluate", side_effect=RuntimeError("v2 fermo qui")),
                      P("radar.intraday.hourly_since", return_value=h), P("radar.intraday.perp_since", return_value=h, create=True),
                      *[P(g, side_effect=boom) for g in guasti]):
                stack.enter_context(p)
            cli.daily()
        return s.texts

    def test_giro_completo(self):
        t = self.giro()
        self.assertTrue(any("✅ Sistema ok" in x for x in t))
        t = self.giro("radar.weekly.send_events")
        self.assertFalse(any("✅ Sistema ok" in x for x in t))
        for a in ("BTC", "ETH"):
            self.assertTrue(any(f"avvisi W3.2 {a} in errore" in x for x in t), a)
        t = self.giro("radar.weekly.check_intraday")
        self.assertFalse(any("✅ Sistema ok" in x for x in t))
        self.assertTrue(any("controllo dello stop di ETH in errore" in x for x in t))

    def test_controlli_rotti_nella_riga_di_salute(self):
        """Coerenza e allarme strategia in errore: niente «Sistema ok», ma nessun messaggio separato in più."""
        base = len(self.giro())
        for g, riga in (("radar.coherence.update", "controlli di coerenza di BTC non eseguiti"),
                        ("radar.allarme.update", "allarme strategia non calcolato")):
            t = self.giro(g)
            self.assertEqual(len(t), base, g)
            self.assertFalse(any("✅ Sistema ok" in x for x in t), g)
            self.assertTrue(any(riga in x for x in t), g)

    def test_allarme_errore_di_un_asset(self):
        from radar import allarme, guard, limiti
        with P.object(guard, "check", side_effect=boom), P.object(limiti, "check", return_value=(None, [])):
            out = allarme.update({"BTC": cur("aperto")}, {}, None, Sender())
        self.assertEqual(out["errori"], ["soglie d'attenzione BTC"])


class TestA4(Base):
    """Caso vero: 14/01/2023, short BTC con stop 21.332,5; massimo spot 21.258, massimo del perpetuo 21.544."""
    L = 21332.5

    def corto(self, status="aperto"):
        c = cur(status, side="short")
        if status == "aperto":
            c.update(trail=self.L, stop0=self.L, market="perp")
        return c

    def test_tocco_solo_sul_perpetuo(self):
        spot, perp = ore(21258.0), ore(21544.0)
        ev, keys = weekly.check_intraday(self.corto(), [], spot, hp=perp)
        self.assertEqual(len(ev), 1)
        t = weekly.format_intraday(ev, self.corto())
        self.assertIn("Stop toccato sul perpetuo: controlla l'ordine", t)
        self.assertIn("$21.544", t)
        self.assertIn("$21.258", t)
        self.assertIn("/uscito", t)
        self.assertNotIn("chiudi lo SHORT", t)                                         # il modello non è uscito
        self.assertEqual(weekly.check_intraday(self.corto(), keys, spot, hp=perp)[0], [])          # una volta
        ev, keys2 = weekly.check_intraday(self.corto(), keys, ore(21340.0), hp=perp)               # poi tocca lo spot
        self.assertIn("Stop toccato: chiudi lo SHORT", weekly.format_intraday(ev, self.corto()))
        self.assertEqual(weekly.check_intraday(self.corto(), keys2, ore(21340.0), hp=perp)[0], [])

    def test_spot_toccato_un_solo_messaggio(self):
        ev, keys = weekly.check_intraday(self.corto(), [], ore(21400.0), hp=ore(21544.0))
        self.assertEqual(len(ev), 1)
        self.assertIn("chiudi lo SHORT", weekly.format_intraday(ev))
        self.assertEqual(weekly.check_intraday(self.corto(), keys, ore(21400.0), hp=ore(21544.0))[0], [])

    def test_senza_perpetuo_o_long_come_prima(self):
        for hp in (None, pd.DataFrame(), ore(21300.0)):
            self.assertEqual(weekly.check_intraday(self.corto(), [], ore(21258.0), hp=hp), ([], []))
        lungo = cur("aperto")                                                          # long in spot: il perpetuo non conta
        self.assertEqual(weekly.check_intraday(lungo, [], ore(72000.0, low=70500.0), hp=ore(72000.0, low=60000.0)), ([], []))

    def test_scarica_il_perpetuo_solo_per_gli_short(self):
        with P.object(intraday, "hourly_since", return_value=ore(21258.0)), \
                P.object(intraday, "perp_since", return_value=ore(21544.0)) as pp:
            self.assertEqual(len(weekly.check_intraday(self.corto(), [])[0]), 1)
            self.assertEqual(pp.call_args[0][1], "BTC-USDT-SWAP")
            pp.reset_mock()
            weekly.check_intraday(cur("aperto"), [])
            pp.assert_not_called()

    def test_fonte_okx(self):
        now = pd.Timestamp("2026-12-07 05:20", tz="UTC")
        t0 = pd.Timestamp("2026-12-07", tz="UTC")
        righe = [[str(int((t0 + pd.Timedelta(hours=i)).timestamp() * 1000)), "100", str(110 + i), "90", "105", "1", "1", "1", "0"]
                 for i in range(6)][::-1]                                              # OKX: dalla più recente
        r = mock.Mock(**{"json.return_value": {"code": "0", "data": righe}})
        d = intraday.perp_since("2026-12-07", "BTC-USDT-SWAP", get=lambda *a, **k: r, now=now)
        self.assertEqual((len(d), d["high"].max(), d.index[0]), (6, 115.0, t0))
        self.assertTrue(intraday.ESITI["BTC-USDT-SWAP"]["ok"])
        with P.object(intraday, "_sleep"):
            d = intraday.perp_since("2026-12-07", "BTC-USDT-SWAP", get=boom, now=now)
        self.assertTrue(d.empty)
        self.assertFalse(intraday.ESITI["BTC-USDT-SWAP"]["ok"])
        self.assertEqual(cli.stop_perp_line(self.corto()), "futures di BTC non letti: stop dello short controllato solo sullo spot")
        self.assertIsNone(cli.stop_perp_line(cur("aperto")))

    def test_ordine_con_il_prezzo_di_attivazione(self):
        w = cur("segnale", side="short")
        self.assertNotIn("Attivazione dello stop", weekly.format_event({"type": "w_signal", "w": cur("segnale")}))   # spot
        w["plan"] = dict(w["plan"], market="perp", stop=84000.0)
        self.assertIn("Attivazione dello stop", weekly.format_event({"type": "w_signal", "w": w}))


NUOVO = "2026-12-06"


class TestA5(Base):
    def stato(self, **kw):
        return {"notified": [SIG], "entered": [SIG], "exit_announced": [], "exit_done": [], "trail_notified": 70000.0,
                "trail_sig": SIG, "side": "long", "status": "aperto", "signal_date": SIG, "date": "2026-12-21"} | kw

    def riscritto(self, status="aperto"):
        """I dati rivisti chiudono il trade il 30/11 e ne aprono uno nuovo il 07/12: oggi è il 22/12."""
        nuovo = dict(trade(entry="2026-12-07"), signal=NUOVO)
        kw = {"signal_date": NUOVO, "entry": "2026-12-07"} if status == "aperto" else {}
        return cur(status, date="2026-12-22", trades=[trade("2026-11-30", 74776.59, "dist")] + ([nuovo] if kw else []), **kw)

    def test_uscita_retroattiva_comunicata(self):
        s = Sender()
        sent, st = weekly.send_events(self.riscritto("nessuno"), self.stato(), s)
        self.assertEqual([e["type"] for e in sent], ["w_exit"])
        self.assertIn("in ritardo", s.texts[0])
        self.assertIn("Se sei ancora in posizione", s.texts[0])
        self.assertEqual(weekly.send_events(self.riscritto("nessuno"), st, s)[0], [])  # una volta sola

    def test_rientro_avverte_di_non_raddoppiare(self):
        s = Sender()
        sent, st = weekly.send_events(self.riscritto(), self.stato(), s)
        self.assertEqual([e["type"] for e in sent], ["w_exit", "w_signal"])
        for t in s.texts:
            self.assertIn("non aprire una seconda posizione", t)
        self.assertEqual(weekly.send_events(self.riscritto(), st, s)[0], [])

    def test_lato_opposto_prima_si_chiude(self):
        c = self.riscritto()
        c["side"] = c["history"]["trades"][-1]["side"] = "short"
        s = Sender()
        weekly.send_events(c, self.stato(), s)
        self.assertIn("chiudi prima il LONG", s.texts[1])
        self.assertNotIn("non aprire una seconda posizione", s.texts[1])

    def test_invio_fallito_resta_in_sospeso(self):
        """Al giro dopo lo stato parla già del trade nuovo: l'uscita non confermata non deve perdersi."""
        _, st = weekly.send_events(self.riscritto(), self.stato(), Sender(fail=True))
        self.assertNotIn(SIG, st["exit_done"])
        sent, st = weekly.send_events(self.riscritto(), st, Sender())
        self.assertEqual([e["type"] for e in sent], ["w_exit", "w_signal"])
        self.assertEqual(weekly.send_events(self.riscritto(), st, Sender())[0], [])

    def test_silenzio_dove_serve(self):
        """Uscita già annunciata, posizione non in corso per l'utente, primo avvio e stato perso: come prima."""
        c = self.riscritto("nessuno")
        for prev in (self.stato(exit_announced=[SIG], status="uscita"), self.stato(status="nessuno", signal_date=None)):
            sent, st = weekly.send_events(c, prev, Sender())
            self.assertEqual(sent, [])
            self.assertIn(SIG, st["exit_done"])
        self.assertEqual([e["type"] for e in weekly.send_events(c, None, Sender())[0]], ["w_restore"])
        self.assertEqual(weekly.send_events(c, None, Sender(), lost=False)[0], [])

    def test_uscita_recente_invariata(self):
        c = cur("nessuno", date="2026-12-02", trades=[trade("2026-11-30", 74776.59, "dist")])
        s = Sender()
        weekly.send_events(c, self.stato(), s)
        self.assertNotIn("in ritardo", s.texts[0])

    def test_eth(self):
        c = eth_cur("nessuno", date="2026-12-22", trades=[dict(trade("2026-11-30", 1700.0, "dist"), side="short")])
        s = Sender()
        weekly.send_events(c, self.stato(side="short"), s)
        self.assertIn("ETH · SHORT chiuso", s.texts[0])


if __name__ == "__main__":
    unittest.main()
