"""Incoerenze residue dei messaggi Telegram (stato/telegram-preview/INCOERENZE.md, voci 2, 6, 7, 9, 11–22; 07/12/2026).

Solo testo e forma: nessun cambio a quando partono i messaggi, a marcatori e stato, né ai numeri e alle decisioni di W3.2.
Ogni classe riproduce una voce: il test fallisce con i testi di prima e passa con quelli nuovi. Niente rete.
"""
from __future__ import annotations

import contextlib
import sys
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_alerts import Sender, _giro_finto, cur  # noqa: E402
from test_telegram_formato import LIMIT, check_html  # noqa: E402

from radar import allarme, cli, coherence, journal, resoconto, telegram, vix, weekly  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LUN, DOM = "2026-12-07", "2026-12-06"   # 07/12/2026 è lunedì


def eth_cur(status, **kw):
    return dict(cur(status, **kw), asset="ETH")


# ---------------------------------------------------------------- voce 2: «lunedì» quando è già lunedì

class TestVoce2Lunedi(unittest.TestCase):
    def test_riepilogo_di_lunedi_dice_oggi(self):
        self.assertEqual(pd.Timestamp(LUN).dayofweek, 0)
        e = eth_cur("segnale", date=DOM)
        m = telegram.today_brief({"weekly": cur("uscita", date=DOM), "weekly_eth": e}, LUN)
        riga1 = m.split("\n")[0]
        self.assertEqual(riga1, "📋 <b>Oggi 07/12 · chiudi BTC; entra LONG su ETH all'apertura di oggi</b>")
        self.assertIn("<b>Chiusura oggi all'apertura (00:00 UTC)</b>", m)
        self.assertIn("nuovo LONG, entrata oggi all'apertura (00:00 UTC)", m)
        self.assertNotIn("lunedì", m)
        self.assertEqual(check_html(m)[0], [])

    def test_domenica_resta_lunedi(self):
        m = telegram.today_brief({"weekly": cur("uscita", date=DOM), "weekly_eth": eth_cur("segnale", date=DOM)}, DOM)
        self.assertIn("chiudi BTC lunedì; entra LONG su ETH lunedì", m.split("\n")[0])
        self.assertIn("<b>Chiusura lunedì all'apertura</b>", m)
        self.assertIn("entrata lunedì all'apertura", m)
        self.assertNotIn("oggi all'apertura", m)

    def test_pre_analisi_con_segnale_di_lunedi(self):
        pv = {"position_block": {"side": "short", "stop": 70000.0}}
        lines, st = telegram._btc_lines(pv, {}, LUN)
        self.assertEqual(st, "segnale")
        self.assertIn("nuovo SHORT, entrata oggi all'apertura (00:00 UTC)", lines[0])

    def test_resoconto_del_lunedi(self):
        rep = {"weekly": cur("uscita", date=DOM), "weekly_eth": eth_cur("nessuno", date=DOM)}
        m = resoconto.build(rep, LUN)
        self.assertIn("chiudi BTC all'apertura di oggi", m.split("\n")[0])
        self.assertIn("<b>Chiusura oggi all'apertura (00:00 UTC)</b>", m)

    def test_helper(self):
        self.assertEqual(telegram.apertura(LUN), "oggi all'apertura (00:00 UTC)")
        self.assertEqual(telegram.apertura("2026-12-08"), "lunedì all'apertura")
        self.assertEqual(telegram.apertura(None), "lunedì all'apertura")


# ---------------------------------------------------------------- voce 6: errore di calcolo, stessa frase per BTC ed ETH

class TestVoce6ErroreDiCalcolo(unittest.TestCase):
    def test_testo_con_e_senza_stop_da_sorvegliare(self):
        con = telegram.format_w3_error("KeyError: 'close'", "BTC", True)
        senza = telegram.format_w3_error("KeyError: 'close'")
        self.assertIn("Stop di BTC non sorvegliato finché dura", con)
        self.assertNotIn("non sorvegliato", senza)
        self.assertTrue(con.startswith("⚠️ <b>BTC · Segnale non calcolato in questo giro</b>"))
        self.assertEqual(check_html(con)[0], [])

    def test_riga_di_salute_uguale_per_i_due_asset(self):
        st = {"weekly": {"status": "aperto"}, "weekly_eth": {"status": "segnale"}}
        self.assertEqual(cli.w3_ko_line(st, "BTC"), "W3.2 BTC non calcolato: stop di BTC non sorvegliato finché dura")
        self.assertEqual(cli.w3_ko_line(st, "ETH"), "W3.2 ETH non calcolato: stop di ETH non sorvegliato finché dura")
        self.assertEqual(cli.eth_ko_line(st), cli.w3_ko_line(st, "ETH"))
        self.assertEqual(cli.w3_ko_line({"weekly": {"status": "nessuno"}}, "BTC"), "W3.2 BTC non calcolato")
        self.assertFalse(cli.stop_scoperto({}, "BTC"))

    def test_nel_giro_btc_che_fallisce(self):
        """cli.daily con weekly.evaluate di BTC in errore e un long aperto nello stato: il messaggio e la riga di salute dicono che
        lo stop non è sorvegliato; quando parte il messaggio (marcatore w3_error_alert) non cambia."""
        from radar.data import DATA_DIR, load_all
        if not all((DATA_DIR / f"{n}.csv").exists() for n in ("spot", "perp", "funding", "metrics", "fng")):
            self.skipTest("dati mancanti")
        d = load_all()
        st = {"weekly": {"status": "aperto", "side": "long"}}
        with contextlib.ExitStack() as stack, mock.patch.dict("os.environ", {"RADAR_HEARTBEAT": "1", "RADAR_DAILY_BRIEF": "1"}):
            _, hb = _giro_finto(stack, d, RuntimeError("ETH rotto"), st,
                                d["spot"].index.max() + pd.Timedelta(days=1, hours=3, minutes=7), return_value=False)
            s = Sender()
            stack.enter_context(mock.patch.object(cli.telegram, "send", side_effect=s))
            stack.enter_context(mock.patch.object(cli.weekly, "evaluate", side_effect=KeyError("close")))
            cli.daily()
        err = [t for t in s.texts if "Segnale non calcolato" in t]
        self.assertEqual(len(err), 1)
        self.assertIn("Stop di BTC non sorvegliato finché dura", err[0])
        self.assertIn("W3.2 BTC non calcolato: stop di BTC non sorvegliato finché dura", hb.call_args[0][4])
        self.assertIn("w3_error_alert", st)   # marcatore come prima: scritto solo con l'invio confermato


# ---------------------------------------------------------------- voci 12, 16: dollari e date

class TestVoce12Dollari(unittest.TestCase):
    def test_usd_c(self):
        self.assertEqual(telegram.usd_c(13.4), "$13,40")
        self.assertEqual(telegram.usd_c(1.62, sign=True), "+$1,62")
        self.assertEqual(telegram.usd_c(-2.5, sign=True), "−$2,50")
        self.assertEqual(telegram.usd_c(1250.4), "$1.250")
        self.assertEqual(telegram.usd_c(-2024.0, sign=True), "−$2.024")
        self.assertEqual(telegram.musd("long 38,2 M$ · short 1.021,5 M$"), "long $38,2M · short $1.021,5M")

    def test_storico_del_resoconto_e_aiuto(self):
        w = cur("aperto", date=DOM)
        w["history"] = {"m1": {"n": 13, "win_rate": 69.2, "max_dd_pct": -21.1}, "final_10k_1x": 81278}
        m = resoconto.build({"weekly": w}, LUN)
        self.assertIn("BTC dal 2021: $10.000 → $81.278", m)
        self.assertNotRegex(m, r"\d \$")
        self.assertIn("≥ $20.000", journal.HELP)
        self.assertNotIn("000 $", journal.HELP)

    def test_scommesse_sopra_e_sotto_100(self):
        rep = {"scommesse": {"operazioni": [{"stato": "aperta", "pnl_usd": 120.0}, {"stato": "chiusa", "pnl_usd": 3.5}]}}
        self.assertIn("Scommesse +$124 (", resoconto._carta(rep)[0])
        rep["scommesse"]["operazioni"] = [{"stato": "aperta", "pnl_usd": 1.62}]
        self.assertIn("Scommesse +$1,62 (", resoconto._carta(rep)[0])

    def test_liquidazioni_in_milioni(self):
        from radar import avvisi_mercato as AM
        liq = {"total": {"1h": {"long_usd": 48_600_000.0, "short_usd": 2_900_000.0, "n": 10}},
               "per_exchange": {"okx": {"1h": {"n": 10}}}}
        self.assertIn("long $48,6M · short $2,9M", AM.liq_riga(liq, None))
        td = {"items": [{"key": "liq24h", "value": "long 38,2 M$ · short 21,5 M$", "read": ""}]}
        self.assertIn("liquidazioni 24h long $38,2M / short $21,5M", telegram._ctx_lines(td)[0])


class TestVoce16Date(unittest.TestCase):
    def test_regola(self):
        self.assertEqual(telegram.data_breve("2026-11-02", "2026-12-07"), "02/11")
        self.assertEqual(telegram.data_breve("2025-03-09", "2026-12-07"), "09/03/2025")
        self.assertEqual(telegram.data_breve("2026-12-28", "2027-01-05"), "28/12")     # cambio d'anno ma data vicina
        self.assertEqual(telegram.data_breve("2026-11-02"), "02/11/2026")              # senza riferimento: anno
        self.assertEqual(telegram.anni_brevi("dal 31/10/2026 e dal 09/03/2025", "2026-12-07"), "dal 31/10 e dal 09/03/2025")

    def test_allarme_senza_anno_per_le_date_recenti(self):
        dates = [str(x.date()) for x in pd.date_range("2026-11-01", periods=3, freq="D")]
        w = {"date": dates[-1], "history": {"eq_dates": dates, "eq1": [100, 112, 94.5], "trades": []}}
        out = []
        with mock.patch("builtins.print"):
            allarme.update({"BTC": w}, {}, None, send=lambda t: out.append(t) or 1)
        self.assertEqual(len(out), 1)
        self.assertIn("dal massimo del 02/11 (soglia −15%)", out[0])
        self.assertIn("sullo storico dal vivo dal 31/10.", out[0])
        self.assertNotRegex(out[0], r"\d{2}/\d{2}/\d{4}")

    def test_coerenza_storico_vecchio_con_l_anno(self):
        prev = {"2025-03-09": ["short", "2025-03-10", "2025-04-21", "trail"]}
        cur_ = {"2025-03-09": ["short", "2025-03-10", "2025-04-28", "ema"]}
        ch = coherence.history_changes(prev, cur_, "2026-12-07")
        self.assertIn("segnale del 09/03/2025: uscita 21/04/2025", ch[0])
        rec = coherence.history_changes({"2026-11-22": ["long", "2026-11-23", None, None]}, {}, "2026-12-07")
        self.assertEqual(rec, ["trade con segnale del 22/11 (LONG) non più presente nello storico"])


# ---------------------------------------------------------------- voci 13–15: lato, stato, nome delle fonti

class TestVoci13a15(unittest.TestCase):
    def test_lato_maiuscolo_nel_riepilogo_e_nella_salute(self):
        m = telegram.today_brief({"weekly": cur("aperto", date="2026-12-04"), "weekly_eth": eth_cur("aperto", date="2026-12-04")},
                                 "2026-12-05")
        self.assertIn("<b>BTC LONG</b>", m)
        self.assertNotRegex(m, r"<b>(BTC|ETH) (long|short)</b>")
        hb = weekly.format_heartbeat(cur("aperto"), "2026-11-21", "22/11", ["x"], "2026-11-22",
                                     {"ETH": None})
        self.assertIn("🟢 BTC LONG · ⚪ ETH non calcolato", hb)
        hb = weekly.format_heartbeat(cur("nessuno"), "2026-11-21", "22/11", ["x"], "2026-11-22")
        self.assertIn("⚪ BTC nessuna posizione", hb)
        self.assertNotIn("fuori", hb)

    def test_scenari_e_formazione(self):
        pv = {"price": 89150.0, "week_close_utc": DOM, "position_block": None,
              "scenarios": [{"lo": None, "hi": 83800.0, "outcome": "short"}, {"lo": 93500.0, "hi": None, "outcome": "long"}]}
        lines, _ = telegram._btc_lines(pv, {"status": "nessuno"}, "2026-12-05")
        self.assertIn("SHORT se chiude sotto $83.800 · LONG se chiude sopra $93.500", lines[1])
        from radar import avvisi_mercato as AM
        t = AM.format_formazione({"asset": "ETH", "side": "short", "price": 2840.0, "t": "2026-12-06 20:00:00",
                                  "stop": 3315.0, "stop_pct": 16.7, "fascia": "sotto $2.905"})
        self.assertIn("(SHORT se chiude sotto $2.905)", t)

    def test_nessuna_posizione_nella_riga_1(self):
        m = telegram.today_brief({"weekly": cur("nessuno", date="2026-12-04"), "weekly_eth": eth_cur("nessuno", date="2026-12-04")},
                                 "2026-12-05")
        self.assertEqual(m.split("\n")[0], "📋 <b>Oggi 05/12 · nessuna posizione, nessuna azione</b>")

    def test_nomi_delle_fonti(self):
        self.assertEqual(cli.NOMI_FONTI, telegram.NOMI_FONTI)
        self.assertEqual(cli.source_lines({"perp": "HTTPError", "eth_funding": "Timeout"}, {"eth_spot": "2026-12-03"}),
                         ["fonte futures non disponibile (HTTPError)", "fonte ETH funding non disponibile (Timeout)",
                          "fonte ETH prezzi ferma al 03/12"])
        idx = pd.date_range("2026-10-06", "2026-12-05", freq="D")
        d = {k: pd.DataFrame({"x": 1.0}, index=idx) for k in ("spot", "funding", "metrics")}
        d["perp"] = pd.DataFrame({"x": 1.0}, index=idx.drop([pd.Timestamp("2026-12-02")]))
        out = []
        with mock.patch("builtins.print"):
            coherence.update(d, None, None, {}, send=lambda t: out.append(t) or True)
        self.assertIn("• fonte futures: 1 giorno mancante negli ultimi 60 (02/12)", out[0])
        self.assertNotIn("perp", out[0])
        td = {"items": [{"key": "pf14z", "value": "+0,62σ", "read": "terzile alto: perp in acquisto"}]}
        self.assertEqual(telegram._ctx_lines(td), ["Flussi: futures +0,62σ (in acquisto)"])

    def test_testi_di_w32_senza_perp(self):
        e = eth_cur("segnale", date=DOM)
        e["plan"] = {"entry_est": 3010.0, "market": "perp", "expo": 0.97, "capital": 30000.0, "notional": 29100.0, "qty": 9.668,
                     "stop": 3485.0, "stop_pct": 15.8, "loss_usd": 4720.0, "trail_dist": 475.0, "ema21": 3290.0}
        e.update(side="short", signal_date=DOM, flow=-0.7)
        t = weekly.format_event({"type": "w_signal", "w": e})
        self.assertIn("<b>Mercato</b>: futures perpetui, margine isolato", t)
        self.assertNotRegex(t, r"\bperp\b")
        self.assertEqual(weekly._why_not_signal({"regime": "neutro", "flow": -0.2, "chart": {}}, "long"),
                         "tendenza settimanale ora neutra; flusso dei futures ora −0,20σ")


# ---------------------------------------------------------------- voci 17–18, 22: VIX, percorsi, icona

class TestVoci17a22(unittest.TestCase):
    def q(self, v, closes=(24.2, 26.8, 28.9)):
        d = pd.Timestamp("2026-12-04")
        idx = pd.bdate_range(end=d - pd.Timedelta(days=1), periods=len(closes))
        return {"value": v, "time": d + pd.Timedelta(hours=16, minutes=35), "day": d, "live": True,
                "closes": pd.Series(list(closes), index=idx), "prev": closes[-1], "source": "Yahoo ^VIX"}

    def test_vix_un_decimale_e_nessun_percorso(self):
        for t in (vix.format_buy(self.q(31.4)), vix.format_first(self.q(16.8, (17.4, 17.1, 16.9))),
                  vix.format_sell(self.q(14.6, (15.9, 15.4, 15.2)))):
            self.assertNotRegex(t, r"VIX (<b>)?\d+,\d\d\b")
            self.assertNotIn("research/", t)
            self.assertEqual(check_html(t)[0], [])
            self.assertLess(len(t), LIMIT)
        self.assertIn("VIX <b>31,4</b> alle 16:35 UTC · oggi +2,5 punti", vix.format_buy(self.q(31.4)))

    def test_riepilogo_s_p_500(self):
        from radar import macro
        r = macro.telegram_lines({"assets": [{"key": "spx", "close": 6852.4, "d1_pct": 0.4}]})
        self.assertEqual(r, ["Mercati: S&P 500 6.852 (+0,4%)"])

    def test_salute_una_sola_data(self):
        hb = weekly.format_heartbeat(cur("aperto"), "2026-12-05", "06/12 07:07 UTC", ["fonte futures non disponibile (x)"],
                                     "2026-12-06", None, "Segnali calcolati sui dati fino al 05/12: decisioni possibili in ritardo.")
        self.assertEqual(hb.count("05/12"), 1)
        self.assertIn("\nUltimo giro 06/12 07:07 UTC\n", hb)
        senza = weekly.format_heartbeat(cur("aperto"), "2026-12-05", "06/12 07:07 UTC", ["x"], "2026-12-06")
        self.assertIn("Dati fino al 05/12 · ultimo giro 06/12 07:07 UTC", senza)   # senza nota la data resta

    def test_ripristino_senza_icona_di_guasto(self):
        w = cur("aperto", date="2026-11-24")
        t = weekly.format_event({"type": "w_restore", "w": w, "last": None})
        self.assertTrue(t.startswith("ℹ️ <b>BTC · Avvisi ripristinati: nessuna azione</b>"), t)


# ---------------------------------------------------------------- voci 19–20, 9: diario

class TestVoci19e20Diario(unittest.TestCase):
    def setUp(self):
        self.j = {"exchange": "bybit", "trades": [],
                  "ref": {"w2": {"signal_date": DOM, "entry": 89210.0, "entry_time": "2026-12-07 00:00:00"}}}
        self.st = {"weekly": {"status": "segnale", "side": "long", "signal_date": DOM}}

    def test_risposte_con_riga_1_in_grassetto(self):
        r = journal.handle("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00", self.j, self.st)
        self.assertEqual(r.split("\n")[:3], ["✅ <b>BTC · Ingresso LONG registrato a $89.310</b>",
                                             "Quantità: 0,3 BTC = $26.793", "Commissioni: $13,40 · bybit"])
        self.assertIn("slittamento +0,112%", r)
        r = journal.handle("/aggiungi 89380 0,0365 comm 1,6", "2026-12-07 06:40:00", self.j, self.st)
        self.assertTrue(r.startswith("✅ <b>BTC · Pezzo aggiunto all'ingresso LONG a $89.380</b>\n"), r)
        r = journal.handle("/uscito 95480 0,15 btc", "2027-01-11 07:02:00", self.j, self.st)
        self.assertTrue(r.startswith("✅ <b>BTC · Uscita parziale dal LONG a $95.480</b>\n"), r)
        r = journal.handle("/uscito 95420 btc", "2027-01-11 07:30:00", self.j, self.st)
        self.assertTrue(r.startswith("✅ <b>BTC · Uscita dal LONG registrata a $95.420</b>\n"), r)
        for c in ("/entrato", "/ciao", "/exchange"):
            r = journal.handle(c, "2026-12-07 06:12:00", {"exchange": "bybit", "trades": [], "ref": {}}, {})
            self.assertRegex(r.split("\n")[0], r"^❔ <b>[^<]+</b>$", c)
        self.assertTrue(journal.errore_comando("ValueError").startswith("❔ <b>Comando non registrato</b>\n"))
        for r in (journal.HELP, journal.summary({"trades": []})):
            self.assertRegex(r.split("\n")[0], r"^📒 <b>")

    def test_short_con_l_articolo_giusto(self):
        j = {"exchange": "okx", "trades": [], "ref": {}}
        journal.handle("/entrato 70000 btc short", "2026-10-31 08:00:00", j, {})
        r = journal.handle("/uscito 65325", "2026-11-09 03:00:00", j, {})
        self.assertIn("BTC · Uscita dallo SHORT registrata a $65.325", r)

    def test_registro_in_italiano_e_singolare(self):
        journal.handle("/entrato 89310 0,30 btc", "2026-12-07 06:12:00", self.j, self.st)
        self.j["trades"][0]["signal"].update(exit=95600.0, exit_time="2027-01-11 00:00:00")
        journal.handle("/uscito 95420 btc", "2027-01-11 07:30:00", self.j, self.st)
        s = journal.summary(self.j)
        self.assertNotIn("slippage", s)
        self.assertIn("Medie su 1 operazione (1 chiusa): slittamento", s)
        self.assertIn("(W3.2, 1 operazione)", s)
        self.assertIn("W3.2 BTC LONG", s)

    def test_voce_9_rami_v2_morti_tolti(self):
        src = (ROOT / "radar" / "journal.py").read_text()
        self.assertNotIn('strat == "v2"', src)
        self.assertNotIn('a["strategy"] == "v2"', src)
        self.assertEqual(journal.parse("/entrato 67000 v2")[1]["strategy"], "w2")   # «v2» non arriva mai come strategia


# ---------------------------------------------------------------- voci 7, 11: workflow

class TestVoci7e11Workflow(unittest.TestCase):
    def test_messaggi_senza_nomi_dei_job(self):
        for nome in ("daily.yml", "liqsnap.yml"):
            s = (ROOT / ".github" / "workflows" / nome).read_text()
            for riga in s.splitlines():
                if "text=$(printf" in riga:
                    self.assertNotIn("$JOB", riga, nome)
                    self.assertNotRegex(riga, r"\((run|snap|liqsnap)\b", nome)
        liq = (ROOT / ".github" / "workflows" / "liqsnap.yml").read_text()
        self.assertIn("Radar · catena oraria non completata</b>", liq)

    def test_wallets_yml_senza_alert_telegram(self):
        s = (ROOT / ".github" / "workflows" / "wallets.yml").read_text()
        self.assertNotIn("alert Telegram sui cambi", s)
        self.assertNotIn("RADAR_WALLET_ALERTS=1", s)
        self.assertIn("solo nel log", s)


if __name__ == "__main__":
    unittest.main()
