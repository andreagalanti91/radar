"""Revisione esterna O-C1, O-C2, O-C3 (09/12/2026): come si comunica il piano di W3.2 e come si segue l'esecuzione.
Solo testi, stato dei promemoria, log e registro: segnali, stop, trailing, uscite e storico di W3.2 non cambiano (test congelati
in test_weekly.py e test_eth.py; identità con il commit di riferimento in test_ritocchi_d.py). Nessuna rete."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from radar import conferme, eccesso_short, journal, weekly

DOM = "2026-12-06"          # domenica del segnale: esecuzione lunedì 07/12 00:00 UTC = 01:00 in Italia (ora solare)


def plan_btc():
    return {"entry_est": 89150.0, "market": "spot", "expo": 1.0, "capital": 30000.0, "notional": 30000.0, "qty": 0.3365,
            "btc": 0.3365, "stop": 80150.0, "stop_pct": 10.1, "loss_usd": 3090.0, "trail_dist": 9000.0, "ema21": 84900.0}


def plan_eth():
    return {"entry_est": 3010.0, "market": "perp", "expo": 0.97, "capital": 30000.0, "notional": 29100.0, "qty": 9.668,
            "stop": 3485.0, "stop_pct": 15.8, "loss_usd": 4720.0, "trail_dist": 475.0, "ema21": 3290.0}


def trade(asset="BTC", reason="open", **k):
    t = {"signal": DOM, "entry": "2026-12-07", "side": "long" if asset == "BTC" else "short",
         "market": "spot" if asset == "BTC" else "perp", "expo": 1.0, "entry_px": 89300.0 if asset == "BTC" else 3000.0,
         "exit": None, "exit_px": None, "reason": reason, "move_pct": 0.1, "pnl_pct": 0.1}
    if reason != "open":
        t.update(exit="2026-12-08", exit_px=80000.0 if asset == "BTC" else 3500.0)
    t.update(k)
    return t


def cur(status, asset="BTC", trades=(), **k):
    L = asset == "BTC"
    c = {"asset": asset, "date": DOM, "week": DOM, "price": 89150.0 if L else 3010.0, "regime": "long" if L else "short",
         "ema21": 84900.0 if L else 3290.0, "flow": 0.6 if L else -0.7, "f1_ok": True, "capital": 30000.0,
         "status": status, "fund7": 0.0001, "history": {"trades": list(trades)}}
    if status in ("segnale", "aperto", "uscita"):
        c.update(side="long" if L else "short", signal_date=DOM)
    if status == "segnale":
        c["plan"] = plan_btc() if L else plan_eth()
    if status in ("aperto", "uscita"):
        c.update(entry="2026-12-07", entry_px=89300.0 if L else 3000.0, market="spot" if L else "perp",
                 expo=1.0 if L else 0.97, stop0=80150.0 if L else 3485.0, trail=82300.0 if L else 3420.0,
                 best=89300.0 if L else 2990.0, move_pct=0.1, pnl_pct=0.1, notional=30000.0 if L else 29100.0,
                 qty=0.336 if L else 9.7, dist_now=False)
    if status == "uscita":
        c.update(reason="ema", exit_date="2026-12-13")
    c.update(k)
    return c


class Sender:
    def __init__(self, fail=False):
        self.fail, self.texts = fail, []

    def __call__(self, text, **k):
        self.texts.append(text)
        return False if self.fail else 1000 + len(self.texts)


T = pd.Timestamp


# ------------------------------------------------------------------ O-C3 e O-C1: testi del piano

class TestPiano(unittest.TestCase):
    def test_nozionale_principale_quantita_indicativa(self):
        t = weekly.format_event({"type": "w_signal", "w": cur("segnale")})
        self.assertTrue(t.startswith("🟢 <b>BTC · Nuovo LONG: entra lunedì all'apertura</b>"))   # riga 1 invariata
        self.assertIn("Importo: <b>$30.000</b> su $30.000 · ≈ 0,3365 BTC al prezzo di domenica ($89.150)", t)
        self.assertIn("Quantità: ricalcola al prezzo a cui entri: $30.000 ÷ prezzo", t)
        self.assertNotIn("= 0,3365 BTC su", t)                       # prima: quantità come dato principale

    def test_banda_di_ricalcolo(self):
        t = weekly.format_event({"type": "w_signal", "w": cur("segnale")})
        # ATRw = 9.000 / 2,5 = 3.600: banda ±0,5 ATRw = ±$1.800 = ±2,0% attorno a $89.150
        self.assertIn("Se entri fuori da $87.350–$90.950 (±0,5 ATR settimanale = ±$1.800, ±2,0%) ricalcola quantità e "
                      "perdita allo stop", t)
        self.assertIn("il rischio allo stop cambia", t)
        self.assertNotRegex(t, r"(?i)non entrare|salta")                # la banda non fa saltare l'ingresso (H4a inerte)

    def test_orari_utc_e_italia(self):
        t = weekly.format_event({"type": "w_signal", "w": cur("segnale")})
        self.assertIn("Entrata: a mercato lun 07/12 00:00 UTC = 01:00 in Italia", t)
        estate = cur("segnale", signal_date="2026-07-05")
        self.assertIn("lun 06/07 00:00 UTC = 02:00 in Italia", weekly.format_event({"type": "w_signal", "w": estate}))
        u = weekly.format_event({"type": "w_exit_next", "w": cur("uscita")})
        self.assertIn("a mercato lun 14/12 00:00 UTC = 01:00 in Italia", u)

    def test_stop_come_ordine_e_margine_short(self):
        s = weekly.format_event({"type": "w_signal", "w": cur("segnale", "ETH")})
        self.assertIn("🛑 Uscita in perdita: piazza uno stop-market reduce-only a <b>$3.485</b> sull'exchange (circa −$4.720)", s)
        self.assertIn("Margine: isolato ≥ $29.100 (il nozionale), leva 1x", s)
        self.assertIn("margine isolato ≥ nozionale, leva 1x", s)
        self.assertIn("«Stop toccato» del controllo orario resta come riserva", s)
        l = weekly.format_event({"type": "w_signal", "w": cur("segnale")})
        self.assertIn("piazza uno stop-market di vendita a <b>$80.150</b> sull'exchange, per tutta la quantità comprata", l)   # spot: vendita, non apre posizioni
        self.assertNotIn("Margine:", l)

    def test_trailing_sposta_lo_stop_sull_exchange(self):
        w = cur("aperto", "ETH", trades=[trade("ETH")])
        t = weekly.format_event({"type": "w_trail", "w": w, "old": 3485.0})
        self.assertTrue(t.startswith("🔔 <b>ETH · Uscita automatica abbassata a $3.420</b>"))
        self.assertIn("Sposta lo stop-market reduce-only a <b>$3.420</b> sull'exchange.", t)

    def test_ingresso_eseguito_ripete_ordine_e_conferma(self):
        w = cur("aperto", trades=[trade()])
        t = weekly.format_event({"type": "w_entry", "trade": trade(), "w": w})
        self.assertIn("Piazza uno stop-market di vendita a <b>$82.300</b> sull'exchange", t)
        self.assertIn("/entrato &lt;prezzo&gt;", t)
        self.assertIn("≈ 0,3360 BTC al prezzo del modello ($89.300)", t)

    def test_piano_numeri_invariati(self):
        p = weekly.plan(-1, 100.0, 20.0, 110.0, 10000.0)
        self.assertEqual(set(p), {"market", "expo", "capital", "notional", "qty", "entry_est", "stop", "stop_pct", "loss_usd",
                                  "trail_dist", "ema21", "btc"})   # nessuna chiave nuova nel report


# ------------------------------------------------------------------ O-C2: conferma di esecuzione e promemoria

class TestPromemoria(unittest.TestCase):
    def setUp(self):
        self.st = {}
        conferme.registra(self.st, [{"type": "w_signal", "w": cur("segnale")}], T("2026-12-07 00:07"))
        self.key = f"BTC:ingresso:{DOM}"
        self.curs = {"BTC": cur("aperto", trades=[trade()])}     # il modello è entrato lunedì
        self.j = {"trades": []}

    def giro(self, when, j=None, curs=None, send=None):
        s = send or Sender()
        with mock.patch("builtins.print"):
            conferme.update(self.st, T(when), self.j if j is None else j, self.curs if curs is None else curs, s)
        return s

    def test_attesa_registrata_dall_apertura(self):
        x = self.st["conferme"]["attese"][self.key]
        self.assertEqual((x["kind"], x["t0"], x["inviati"]), ("ingresso", "2026-12-07T00:00:00", 0))

    def test_8_ore_poi_24_ore_e_basta(self):
        self.assertEqual(self.giro("2026-12-07 07:59").texts, [])
        s = self.giro("2026-12-07 08:00")                              # 09:00 in Italia
        self.assertEqual(len(s.texts), 1)
        self.assertTrue(s.texts[0].startswith("⏳ <b>BTC · Sei entrato nel LONG? Conferma nel diario</b>"))
        self.assertIn("/entrato &lt;prezzo&gt; [quantità] btc", s.texts[0])
        self.assertIn("/nonentro btc", s.texts[0])
        self.assertIn("Promemoria 1 di 2.", s.texts[0])
        self.assertIn("lun 07/12 00:00 UTC = 01:00 in Italia", s.texts[0])
        self.assertEqual(self.giro("2026-12-07 09:00").texts, [])      # nessun doppio
        self.assertEqual(self.giro("2026-12-07 23:30").texts, [])      # 24 ore non ancora passate
        self.assertEqual(self.giro("2026-12-08 00:00").texts, [])      # 24 ore = 01:00 in Italia: notte silenziosa
        self.assertEqual(self.giro("2026-12-08 05:59").texts, [])      # 06:59 in Italia
        s = self.giro("2026-12-08 06:00")                              # 07:00 in Italia
        self.assertEqual(len(s.texts), 1)
        self.assertIn("Promemoria 2 di 2 · ultimo", s.texts[0])
        self.assertNotIn(self.key, self.st["conferme"]["attese"])
        self.assertEqual(self.giro("2026-12-09 12:00").texts, [])

    def test_notte_silenziosa_sul_primo(self):
        st = {}
        conferme.registra(st, [{"type": "w_signal", "w": cur("segnale")}], T("2026-12-07 15:30"))   # messaggio in ritardo
        self.st = st
        self.assertEqual(self.giro("2026-12-07 22:59").texts, [])
        self.assertEqual(self.giro("2026-12-07 23:00").texts, [])      # 8 ore = 00:00 in Italia: notte
        self.assertEqual(len(self.giro("2026-12-08 06:00").texts), 1)  # alle 07:00 in Italia

    def test_invio_fallito_non_marca(self):
        self.assertEqual(len(self.giro("2026-12-07 08:00", send=Sender(fail=True)).texts), 1)
        self.assertEqual(self.st["conferme"]["attese"][self.key]["inviati"], 0)
        self.assertEqual(len(self.giro("2026-12-07 09:00").texts), 1)  # riproposto al giro dopo
        self.assertEqual(self.st["conferme"]["attese"][self.key]["inviati"], 1)

    def test_giri_saltati_un_solo_messaggio(self):
        s = self.giro("2026-12-08 10:00")                               # 34 ore: scaduti entrambi
        self.assertEqual(len(s.texts), 1)
        self.assertIn("ultimo", s.texts[0])
        self.assertEqual(self.giro("2026-12-08 11:00").texts, [])

    def test_nessun_promemoria_dopo_entrato(self):
        j = {"trades": [{"asset": "BTC", "side": "long", "entries": [{"price": 89310.0, "time": "2026-12-07 06:12:00"}],
                         "exits": [], "exit": None}]}
        self.assertEqual(self.giro("2026-12-07 08:00", j=j).texts, [])
        self.assertEqual(self.st["conferme"]["chiuse"][-1]["perché"], "/entrato")

    def test_entrato_vecchio_o_altro_asset_non_conta(self):
        j = {"trades": [{"asset": "BTC", "side": "long", "entries": [{"price": 60000.0, "time": "2026-11-02 06:12:00"}]},
                        {"asset": "ETH", "side": "long", "entries": [{"price": 3000.0, "time": "2026-12-07 06:12:00"}]}]}
        self.assertEqual(len(self.giro("2026-12-07 08:00", j=j).texts), 1)

    def test_nessun_promemoria_dopo_nonentro(self):
        j = {"trades": []}
        state = {"conferme": self.st["conferme"]}
        r = journal.handle("/nonentro", "2026-12-07 06:30:00", j, state)   # asset dedotto dall'unica attesa
        self.assertTrue(r.startswith("✅ <b>BTC · Registrato: non segui questo segnale</b>"))
        self.assertIn("Nessun altro promemoria", r)
        self.assertEqual(j["skips"], [{"asset": "BTC", "time": "2026-12-07 06:30:00", "kind": "ingresso", "signal_date": DOM}])
        self.assertEqual(self.giro("2026-12-07 08:00", j=j).texts, [])
        self.assertEqual(self.st["conferme"]["chiuse"][-1]["perché"], "/nonentro")

    def test_nonentro_ambiguo_chiede_l_asset(self):
        conferme.registra(self.st, [{"type": "w_signal", "w": cur("segnale", "ETH")}], T("2026-12-07 00:07"))
        r = journal.handle("/nonentro", "2026-12-07 06:30:00", {"trades": []}, {"conferme": self.st["conferme"]})
        self.assertIn("Specifica l'asset", r)
        self.assertIn("non segui", journal.handle("/nonentro eth", "2026-12-07 06:30:00", {"trades": []},
                                                  {"conferme": self.st["conferme"]}))
        self.assertIn("/nonentro", journal.HELP)

    def test_posizione_del_modello_chiusa(self):
        curs = {"BTC": cur("nessuno", trades=[trade(reason="stop")])}
        self.assertEqual(self.giro("2026-12-08 10:00", curs=curs).texts, [])
        self.assertEqual(self.st["conferme"]["chiuse"][-1]["perché"], "posizione del modello già chiusa")

    def test_segnale_ritirato(self):
        self.assertEqual(self.giro("2026-12-07 08:00", curs={"BTC": cur("nessuno")}).texts, [])
        self.assertEqual(self.st["conferme"]["chiuse"][-1]["perché"], "segnale ritirato")

    def test_asset_non_calcolato_nessuna_decisione(self):
        self.assertEqual(self.giro("2026-12-07 08:00", curs={"BTC": None}).texts, [])
        self.assertIn(self.key, self.st["conferme"]["attese"])

    @mock.patch.object(conferme, "USCITE", True)
    def test_uscita_annunciata_e_uscito(self):
        st = {}
        conferme.registra(st, [{"type": "w_exit_next", "w": cur("uscita", "ETH", trades=[trade("ETH")])}],
                          T("2026-12-14 00:05"))
        self.st, k = st, "ETH:uscita:" + DOM
        self.j = {"trades": [{"asset": "ETH", "side": "short", "strategy": "w2", "exits": [], "exit": None,
                              "entries": [{"price": 3000.0, "time": "2026-12-07 01:00:00"}]}]}   # entrato davvero
        self.assertEqual(st["conferme"]["attese"][k]["t0"], "2026-12-14T00:00:00")
        closed = {"ETH": cur("nessuno", "ETH", trades=[trade("ETH", reason="ema", exit="2026-12-14")])}
        s = self.giro("2026-12-14 08:00", curs=closed)
        self.assertTrue(s.texts[0].startswith("⏳ <b>ETH · Sei uscito dallo SHORT? Conferma nel diario</b>"))
        self.assertIn("/uscito &lt;prezzo&gt; [quantità] eth", s.texts[0])
        self.assertIn("Uscita del modello: a mercato lun 14/12 00:00 UTC = 01:00 in Italia", s.texts[0])
        j = {"trades": [{"asset": "ETH", "side": "short", "entries": [{"price": 3000.0, "time": "2026-12-07 01:00:00"}],
                         "exits": [{"price": 3100.0, "time": "2026-12-14 09:30:00"}]}]}
        self.assertEqual(self.giro("2026-12-15 07:00", j=j, curs=closed).texts, [])
        self.assertEqual(st["conferme"]["chiuse"][-1]["perché"], "/uscito")

    @mock.patch.object(conferme, "USCITE", True)
    def test_uscita_ritirata(self):
        st = {}
        conferme.registra(st, [{"type": "w_exit_next", "w": cur("uscita", trades=[trade()])}], T("2026-12-14 00:05"))
        self.st = st
        self.assertEqual(self.giro("2026-12-14 08:00", curs={"BTC": cur("aperto", trades=[trade()])}).texts, [])
        self.assertEqual(st["conferme"]["chiuse"][-1]["perché"], "uscita ritirata")

    @mock.patch.object(conferme, "USCITE", True)
    def test_altri_eventi_non_aprono_attese(self):
        st = {}
        w = cur("aperto", trades=[trade()])
        conferme.registra(st, [{"type": "w_trail", "w": w}, {"type": "w_info", "w": w}, {"type": "w_dist", "w": w},
                               {"type": "w_exit", "trade": trade(reason="ema"), "w": w}], T("2026-12-07 00:07"))
        self.assertEqual(st.get("conferme", {}).get("attese", {}), {})
        conferme.registra(st, [{"type": "w_exit", "trade": trade(reason="trail"), "w": w}], T("2026-12-09 00:07"))
        self.assertEqual(list(st["conferme"]["attese"]), [f"BTC:uscita:{DOM}"])

    def test_uscita_senza_posizione_vera_nessun_promemoria(self):
        """Chi non ha un'operazione aperta nel diario non riceve «Sei uscito?»."""
        self.st = st = {}
        conferme.registra(st, [{"type": "w_exit_next", "w": cur("uscita", trades=[trade()])}], T("2026-12-14 00:05"))
        self.assertEqual(self.giro("2026-12-14 09:00", j={"trades": []}, curs={"BTC": cur("uscita", trades=[trade()])}).texts, [])
        self.assertEqual(st["conferme"]["chiuse"][-1]["perché"], "nessuna operazione aperta nel diario")

    def test_promemoria_uscita_attivi_dal_2027(self):
        self.assertTrue(conferme.USCITE)                                  # sì dell'utente del 02/01/2027

    @mock.patch.object(conferme, "USCITE", False)
    def test_promemoria_uscita_si_possono_spegnere(self):
        st = {}
        w = cur("aperto", trades=[trade()])
        conferme.registra(st, [{"type": "w_exit_next", "w": cur("uscita", trades=[trade()])},
                               {"type": "w_exit", "trade": trade(reason="stop"), "w": w}], T("2026-12-14 00:05"))
        self.assertEqual(st.get("conferme", {}).get("attese", {}), {})

    def test_cli_registra_solo_a_invio_confermato(self):
        from radar import cli
        st = {}
        with mock.patch("builtins.print"):
            cli.weekly_alerts(cur("segnale"), st, Sender(fail=True), h=pd.DataFrame())
        self.assertNotIn("conferme", st)
        with mock.patch("builtins.print"):
            cli.weekly_alerts(cur("segnale"), st, Sender(), h=pd.DataFrame())
        self.assertIn(self.key, st["conferme"]["attese"])


# ------------------------------------------------------------------ log del controllo orario dello stop

class TestLogStop(unittest.TestCase):
    def test_riga(self):
        h = pd.DataFrame({"open": [1.0], "high": [1.0], "low": [1.0], "close": [1.0]},
                         index=pd.DatetimeIndex([T("2026-12-09 11:00", tz="UTC")]))
        self.assertEqual(weekly.stop_check_line("BTC", "binance", h, 60631.2, False),
                         "[intraday] BTC stop controllato: fonte binance, ultima ora 11:00 UTC, livello 60.631, nessun tocco")

    def test_check_intraday_scrive_il_log_con_la_fonte(self):
        from radar import intraday
        c = cur("aperto", "ETH", trades=[trade("ETH")])
        idx = pd.date_range("2026-12-07 00:00", periods=12, freq="h", tz="UTC")
        h = pd.DataFrame({"open": 3000.0, "high": 3050.0, "low": 2950.0, "close": 3000.0}, index=idx)

        def fake(start, symbol):
            intraday.ESITI[symbol] = {"ok": True, "fonte": "Binance", "nota": None}
            return h
        with mock.patch.object(intraday, "hourly_since", side_effect=fake), mock.patch("builtins.print") as pr, \
                mock.patch.object(intraday, "perp_since", return_value=pd.DataFrame()):   # short: anche il perpetuo (A4)
            ev, _ = weekly.check_intraday(c, [])
        self.assertEqual(ev, [])
        righe = [a[0][0] for a in pr.call_args_list]
        self.assertIn("[intraday] ETH stop controllato: fonte binance, ultima ora 11:00 UTC, livello 3.420, nessun tocco", righe)


# ------------------------------------------------------------------ registro dell'eccesso short

def frame(closes, opens=None, start="2026-11-01"):
    idx = pd.date_range(start, periods=len(closes), freq="D")
    c = np.array(closes, float)
    o = np.array(opens if opens is not None else closes, float)
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c, "funding": 0.0}, index=idx)


def wbars(f, atr=100.0, ema=1000.0):
    w = pd.DataFrame(index=pd.date_range("2026-10-25", f.index[-1], freq="W-SUN"))
    w["atr"], w["ema21"], w["close"], w["dist_short"], w["dist_long"] = atr, ema, 900.0, False, False
    return w


class TestEccessoShort(unittest.TestCase):
    def setUp(self):
        # short entrato il 03/11 a 950; prezzo fermo, poi giù a 800 il 08/11: (C[t−3] − C[t]) = 150 ≥ 1,5 ATRw → A1,5
        closes = [950.0] * 7 + [800.0, 790.0, 780.0, 850.0, 900.0]
        opens = list(closes)
        opens[8] = 805.0                     # apertura del 09/11: prezzo dell'evento
        self.f = frame(closes, opens)
        self.w = wbars(self.f)
        self.tr = {"signal": "2026-11-02", "entry": "2026-11-03", "side": "short", "entry_px": 949.05, "sig_close": 900.0,
                   "atr": 100.0, "exit": None, "exit_px": None, "reason": "open", "pnl": 0.1}

    def test_evento_a(self):
        ev = eccesso_short.primo_evento(self.f, self.w, self.tr)
        self.assertEqual((ev["evento"], ev["definizione"], ev["esecuzione"], ev["prezzo_apertura"]),
                         ("2026-11-08", "A1,5", "2026-11-09", 805.0))

    def test_evento_b_e_nessun_evento(self):
        ev = eccesso_short.primo_evento(self.f, wbars(self.f, ema=1500.0), self.tr)   # 1.500 − 950 ≥ 3 ATRw già dal 04/11
        self.assertEqual((ev["evento"], ev["definizione"]), ("2026-11-04", "B3"))
        piatto = frame([950.0] * 12)
        self.assertIsNone(eccesso_short.primo_evento(piatto, wbars(piatto), self.tr))
        self.assertIsNone(eccesso_short.primo_evento(self.f, self.w, dict(self.tr, side="long")))

    def test_una_volta_per_trade_poi_esito(self):
        sim = {"trades": [], "open": self.tr, "weekly": self.w, "pending": None}
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"):
            p = Path(d) / "eccesso_short.csv"
            with mock.patch.object(eccesso_short.W, "simulate", return_value=sim):
                r1 = eccesso_short.update({"BTC": self.f}, now=T("2026-11-12 01:00", tz="UTC"), path=p)
                r2 = eccesso_short.update({"BTC": self.f}, now=T("2026-11-12 02:00", tz="UTC"), path=p)
            self.assertEqual((r1["nuove"], r2["nuove"]), (1, 0))
            self.assertEqual(len(p.read_text().strip().splitlines()), 2)        # intestazione + una riga
            chiuso = dict(self.tr, exit="2026-11-12", exit_px=900.9, reason="trail", pnl=0.04)
            with mock.patch.object(eccesso_short.W, "simulate", return_value=dict(sim, trades=[chiuso], open=None)):
                r3 = eccesso_short.update({"BTC": self.f}, path=p)
                r4 = eccesso_short.update({"BTC": self.f}, path=p)
            self.assertEqual((r3["esiti"], r4["esiti"]), (1, 0))
            row = eccesso_short._read(p)[0]
            self.assertEqual((row["uscita"], row["prezzo_uscita"], row["motivo_uscita"]), ("2026-11-12", "900.9", "trail"))
            # metà venduta a 805,8 (con slippage) invece di 900,9: Δlog > 0 per lo short
            self.assertGreater(float(row["dlog"]), 0)
            lt = weekly.exposure(-1, 900.0, 100.0)
            q = -lt / (950.0 * (1 - weekly.SLIP)) * 0.5
            pe, d = 805.0 * (1 + weekly.SLIP), None
            d = q * (pe - 900.9) - abs(q) * weekly.FEE_PERP * (pe - 900.9)
            self.assertAlmostEqual(float(row["dlog"]), np.log1p(0.04 + d) - np.log1p(0.04), places=6)

    def test_evento_senza_apertura_successiva_attende(self):
        f = self.f.iloc[:8]                                                   # dati fino al giorno dell'evento
        sim = {"trades": [], "open": self.tr, "weekly": wbars(f), "pending": None}
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"), \
                mock.patch.object(eccesso_short.W, "simulate", return_value=sim):
            p = Path(d) / "x.csv"
            self.assertEqual(eccesso_short.update({"BTC": f}, path=p)["nuove"], 0)
            self.assertFalse(p.exists())

    def test_registro_iniziale(self):
        rows = {r["asset"]: r for r in eccesso_short._read(eccesso_short.FILE)}
        self.assertEqual((rows["BTC"]["ingresso"], rows["BTC"]["esecuzione"], rows["BTC"]["prezzo_apertura"]),
                         ("2026-11-16", "2026-12-05", "45500.0"))
        self.assertEqual((rows["ETH"]["ingresso"], rows["ETH"]["esecuzione"], rows["ETH"]["definizione"]),
                         ("2026-11-09", "2026-12-06", "B3"))

    def test_come_la_ricerca(self):
        """Stessi eventi e Δlog di research/w33_verifica/eventi_short.csv (dati congelati, se presenti)."""
        d = Path(__file__).resolve().parents[1] / "research" / "w33_verifica"
        if not (d / "dati" / "btc.csv.gz").exists():
            self.skipTest("dati congelati di w33_verifica assenti")
        f = pd.read_csv(d / "dati" / "btc.csv.gz", index_col=0, parse_dates=True)
        f = f[(f.index >= "2017-08-01") & f["close"].notna()]
        r = weekly.simulate(f)
        tr = next(t for t in r["trades"] if t["entry"] == "2022-08-15")
        ev = eccesso_short.primo_evento(f, r["weekly"], tr)
        self.assertEqual(ev["esecuzione"], "2022-11-10")
        self.assertAlmostEqual(ev["prezzo_apertura"] * (1 + weekly.SLIP), 15938.6, places=1)
        self.assertAlmostEqual(eccesso_short.dlog(f, tr, f.index.searchsorted(T("2022-11-10"))), 0.050188, places=5)


if __name__ == "__main__":
    unittest.main()
