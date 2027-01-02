"""Scelte dell'utente del 02/01/2027 (research/revisione_gen27/PUNTI-CRITICI.md): 36.000 $ assegnati a W3.2, importi sul saldo vero, stop
generale a −35%, avviso «segnale annullato» con lo stop ancora sorvegliato (difetti N1, N4, A7). Niente rete."""
import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from radar import arresto, cli, journal, weekly  # noqa: E402
from test_esecuzione_w32 import DOM, Sender, cur, trade  # noqa: E402
from test_telegram_formato import check_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def vera(pnl=None, asset="BTC", side="long", chiusa=True, qty=0.2, avg=89000.0, sig=DOM, strat="w2", quando="2026-12-07 01:00:00"):
    return {"id": f"{quando[:10]}-{asset}{pnl}", "strategy": strat, "asset": asset, "side": side, "signal_date": sig, "avg": avg, "qty": qty,
            "fees": 0.0, "entries": [{"price": avg, "qty": qty, "time": quando}], "exits": [],
            "exit": {"price": 1.0, "time": "2026-12-20 01:00:00"} if chiusa else None, "pnl_usd": pnl}


class TestSaldo(unittest.TestCase):
    def test_capitale_assegnato(self):
        self.assertEqual([weekly.asset_capital(a) for a in ("BTC", "ETH")], [18000.0, 18000.0])
        y = (ROOT / ".github/workflows/daily.yml").read_text()
        self.assertIn("vars.RADAR_CAPITAL || '18000'", y)
        self.assertIn("vars.RADAR_ETH_CAPITAL || '18000'", y)

    def test_saldo_solo_operazioni_vere_chiuse_dell_asset(self):
        j = {"trades": [vera(-4500.0), vera(900.0, asset="ETH"), vera(-999.0, strat="breve"), vera(-50.0, chiusa=False), vera(None)]}
        self.assertEqual(arresto.saldo("BTC", j), 13500.0)
        self.assertEqual(arresto.saldo("ETH", j), 18900.0)
        self.assertEqual(arresto.saldo("BTC", {"trades": [vera(-20000.0)]}), 0.0)
        self.assertEqual(arresto.senza_importo(j, "BTC"), 1)

    def test_dopo_uno_stop_pieno_il_rischio_resta_il_25_per_cento_del_saldo(self):
        """N1: con gli importi fissi dopo uno stop pieno il rischio era il 34% del conto."""
        p = weekly.plan(-1, 60000.0, 4000.0, 62000.0, arresto.saldo("BTC", {"trades": [vera(-4540.0)]}))
        self.assertLess(p["loss_usd"] / 13460.0, 0.256)
        self.assertLessEqual(p["notional"], 13460.0)

    def test_il_giro_usa_il_saldo_e_non_tocca_le_percentuali(self):
        f = pd.DataFrame({"close": [1.0]})
        with mock.patch.object(weekly, "evaluate", side_effect=lambda f, capital=None, asset="BTC": {"capital": capital, "asset": asset}) as ev:
            w = arresto.evaluate(f, "BTC", {"trades": [vera(-4500.0)]}, {})
        self.assertEqual(ev.call_args.kwargs, {"capital": 13500.0, "asset": "BTC"})
        self.assertEqual(w["saldo"], {"assegnato": 18000.0, "ora": 13500.0, "senza_importo": 0})
        src = (ROOT / "radar/cli.py").read_text()
        self.assertNotIn("weekly.evaluate(", src)                       # ogni valutazione del giro passa dal saldo vero

    def test_il_messaggio_spiega_l_importo_solo_se_cambiato(self):
        w = cur("segnale")
        ev = {"type": "w_signal", "w": w | {"saldo": {"assegnato": 18000.0, "ora": 18000.0, "senza_importo": 0}}}
        self.assertNotIn("Saldo BTC", weekly.format_event(ev))
        m = weekly.format_event({"type": "w_signal", "w": w | {"saldo": {"assegnato": 18000.0, "ora": 13500.0, "senza_importo": 1}}})
        self.assertIn("Saldo BTC aggiornato: $18.000 − $4.500 dalle operazioni chiuse. 1 operazione chiusa senza quantità nel diario: "
                      "il suo risultato non è nel saldo.", m)
        self.assertEqual(check_html(m)[0], [])

    def test_risposta_a_uscito(self):
        j = {"exchange": "bybit", "trades": [], "ref": {}}
        journal.handle("/entrato 90000 0,2 btc long comm 0", "2027-01-05 01:00:00", j, {})
        r = journal.handle("/uscito 80000 0,2 btc comm 0", "2027-01-09 01:00:00", j, {})
        self.assertIn("(−11,11% sul capitale BTC)", r)
        self.assertIn("Saldo BTC: $18.000 → $16.000 · il prossimo importo parte da qui", r)
        journal.handle("/entrato 90000 btc long", "2027-01-15 01:00:00", j, {})
        self.assertIn("Manca la quantità: il saldo non si aggiorna", journal.handle("/uscito 80000 btc", "2027-01-19 01:00:00", j, {}))


class TestStopGenerale(unittest.TestCase):
    def giro(self, j, st, px=89000.0, ok=True):
        s = Sender(fail=not ok)
        with mock.patch("builtins.print"):
            g = arresto.update(j, {"BTC": {"price": px, "date": "2027-02-01"}, "ETH": {"price": 3000.0, "date": "2027-02-01"}}, st, s)
        return g, s.texts

    def test_senza_operazioni_vere_non_parte_mai(self):
        st = {}
        g, t = self.giro({"trades": []}, st)
        self.assertEqual((g["conto"], g["ferma_sotto"], g["calo"], t), (36000.0, 23400.0, 0.0, []))

    def test_due_stop_pieni_non_lo_fanno_scattare_il_35_si_una_volta_sola(self):
        st = {}
        j = {"trades": [vera(-4540.0), vera(-4540.0, asset="ETH")]}
        self.assertEqual(self.giro(j, st)[1], [])                       # −25,2%: previsto
        j["trades"].append(vera(-3600.0))
        self.assertEqual(self.giro(j, st, ok=False)[0]["scattato"], None)   # invio fallito: si riprova
        g, t = self.giro(j, st)
        self.assertEqual(len(t), 1)
        self.assertIn("Stop generale di W3.2: fermati", t[0])
        self.assertIn("−35,2% dal massimo di $36.000", t[0])
        self.assertEqual(check_html(t[0])[0], [])
        self.assertEqual(self.giro(j, st)[1], [])
        m = weekly.format_event({"type": "w_signal", "w": cur("segnale") | {"fermo": st["arresto"]["scattato"]}})
        self.assertIn("Stop generale raggiunto il 01/02", m)

    def test_massimo_con_la_posizione_aperta_e_calo_da_li(self):
        st, j = {}, {"trades": [vera(chiusa=False, qty=0.2, avg=89000.0)]}
        self.assertEqual(self.giro(j, st, px=149000.0)[0]["massimo"], 48000.0)      # +12.000 $ non ancora incassati
        self.assertEqual(self.giro(j, st, px=89000.0)[0]["calo"], -25.0)
        with mock.patch.object(weekly, "CAPITAL", 30000.0):                          # capitale aumentato: il massimo si sposta con lui
            self.assertEqual(self.giro(j, st, px=89000.0)[0]["massimo"], 60000.0)

    def test_asset_non_calcolato_nessuna_decisione(self):
        with mock.patch("builtins.print"):
            self.assertIsNone(arresto.update({"trades": [vera(chiusa=False)]}, {"BTC": None}, {}, Sender()))


ENTRATO = {"notified": [DOM], "entered": [DOM], "exit_done": [], "exit_announced": [], "status": "aperto", "signal_date": DOM, "side": "long",
           "trail": 82300.0, "trail_notified": 82300.0, "trail_sig": DOM, "date": "2026-12-07"}


def dopo(status="nessuno", **k):
    return cur(status, date="2026-12-09", regime="neutro", **k)


def ore(hi, lo):
    return pd.DataFrame({"open": (hi + lo) / 2, "high": hi, "low": lo, "close": (hi + lo) / 2},
                        index=pd.date_range("2026-12-10", periods=3, freq="h", tz="UTC"))


class TestSegnaleAnnullato(unittest.TestCase):
    def test_operazione_cancellata_dopo_l_ingresso_un_solo_avviso(self):
        """A7: prima nessun evento."""
        prev = copy.deepcopy(ENTRATO)
        ko, st = weekly.send_events(dopo(), prev, Sender(fail=True))[1], None
        self.assertFalse(ko["orfano"]["detto"])
        s = Sender()
        with mock.patch("builtins.print"):
            ev, st = weekly.send_events(dopo(), ko, s)                     # invio fallito: si riprova al giro dopo
        self.assertEqual([(e["type"], e["kind"]) for e in ev], [("w_retract", "trade")])
        self.assertIn("BTC · Segnale LONG annullato: se sei entrato, chiudi", s.texts[0])
        self.assertIn("tieni lo stop a <b>$82.300</b>", s.texts[0])
        self.assertEqual(check_html(s.texts[0])[0], [])
        self.assertEqual(weekly.send_events(dopo(), st, Sender())[0], [])

    def test_uscita_gia_annunciata_niente_messaggi_contrari(self):
        prev = ENTRATO | {"status": "uscita", "pending_exit": DOM, "exit_announced": [DOM]}
        ev, st = weekly.diff_events(dopo(), prev)
        self.assertEqual([e["kind"] for e in ev], ["trade"])
        self.assertIsNone(st["pending_exit"])

    def test_stessa_posizione_con_un_altra_data_non_e_annullata(self):
        n = dopo("aperto") | {"signal_date": "2026-11-29"}
        ev, st = weekly.diff_events(n, copy.deepcopy(ENTRATO))
        self.assertEqual([e["type"] for e in ev], ["w_signal"])
        self.assertIn("Se sei già entrato con il segnale del 06/12, resta dentro", weekly.format_event(ev[0]))
        self.assertNotIn("orfano", st)

    def test_dati_piu_vecchi_o_operazione_presente_nessun_avviso(self):
        self.assertEqual(weekly.diff_events(dopo() | {"date": "2026-12-06"}, copy.deepcopy(ENTRATO))[0], [])
        self.assertEqual(weekly.diff_events(dopo("aperto", trades=[trade()]), copy.deepcopy(ENTRATO))[0], [])

    def test_operazione_che_ritorna_si_riannuncia(self):
        st = weekly.diff_events(dopo(), copy.deepcopy(ENTRATO))[1]
        ev, st = weekly.diff_events(dopo("aperto", trades=[trade()]), st)
        self.assertEqual([e["type"] for e in ev], ["w_signal"])
        self.assertNotIn("orfano", st)

    def test_lo_stop_resta_sorvegliato_solo_per_chi_e_entrato(self):
        st0 = {"weekly": weekly.diff_events(dopo(), copy.deepcopy(ENTRATO))[1]}
        for trades, n in (([vera(chiusa=False)], 1), ([], 0), ([vera(-1.0)], 0), ([vera(chiusa=False, sig=None, quando="2027-01-20 01:00:00")], 0)):
            st, s = copy.deepcopy(st0), Sender()
            with mock.patch.object(journal, "load", lambda t=trades: {"trades": t}), mock.patch("builtins.print"):
                cli.weekly_alerts(dopo(), st, s, ore(83000, 81000))
                cli.weekly_alerts(dopo(), st, s, ore(83000, 81000))
            self.assertEqual(len(s.texts), n, trades)
            if n:
                self.assertIn("Stop toccato: chiudi il LONG", s.texts[0])
                self.assertIn("$82.300", s.texts[0])


if __name__ == "__main__":
    unittest.main()
