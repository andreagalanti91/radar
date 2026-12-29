"""Sblocchi di ANT (richiesta dell'utente del 29/12/2026): date, origine della data, promemoria Telegram 5 e 2 giorni di borsa prima."""
import copy
import tempfile
import unittest
from unittest import mock
from datetime import date, datetime, timedelta, timezone

from radar import eventi_azioni as ea
from tests.test_eventi_azioni import NOW, Rete, cartella_dati

UTC = timezone.utc


def tabella(fy=None, t1=None):
    t = copy.deepcopy(ea.SBLOCCHI)
    t[3]["risultati"], t[4]["risultati"] = fy, t1
    return t


def rep(t=None, righe=()):
    return {"eventi_azioni": {"prossimi": [], "piu_avanti": ea.eventi_sblocchi(list(righe), t)}}


class Date(unittest.TestCase):
    def test_date_fisse_e_termini(self):
        e = ea.eventi_sblocchi([])
        self.assertEqual([x["data"] for x in e], ["2027-01-05", "2027-01-19", "2027-02-02", "2027-04-02", "2027-05-17"])
        self.assertEqual([x["promemoria"] for x in e], [False, False, False, True, True])
        self.assertEqual([x["certezza"] for x in e], ["fissata"] * 3 + ["al più tardi"] * 2)
        for x, n in zip(e, (48, 62, 76)):   # giorni dal prospetto del 18/11/2026
            self.assertEqual(date.fromisoformat(x["data"]), date(2026, 11, 18) + timedelta(days=n))
        self.assertEqual(date(2026, 11, 18) + timedelta(days=180), date(2027, 5, 17))
        self.assertEqual(ea.secondo_giorno_pieno(date(2027, 3, 31), None), date(2027, 4, 2))

    def test_secondo_giorno_pieno(self):
        f = ea.secondo_giorno_pieno
        self.assertEqual(f(date(2027, 2, 24), "dopo la chiusura"), date(2027, 2, 26))
        self.assertEqual(f(date(2027, 2, 24), "prima dell'apertura"), date(2027, 2, 25))
        self.assertEqual(f(date(2027, 2, 11), "dopo la chiusura"), date(2027, 2, 16))   # fine settimana e festa del 15/02
        self.assertEqual(f(date(2027, 3, 24), None), date(2027, 3, 29))                 # Venerdì Santo 26/03

    def test_ufficiale_vince_sulla_stima(self):
        righe = [{"ticker": "ANT", "data": "2027-03-03", "trimestre": "2026-12-31", "momento": "post-market"}]
        e = ea.eventi_sblocchi(righe)[3]
        self.assertEqual((e["data"], e["certezza"]), ("2027-03-05", "stimata"))
        self.assertIn("non da Anthropic", e["nota"])
        e = ea.eventi_sblocchi(righe, tabella(("2027-02-24", "dopo la chiusura")))[3]
        self.assertEqual((e["data"], e["certezza"], e["risultati"]), ("2027-02-26", "ufficiale", "2027-02-24"))
        e = ea.eventi_sblocchi([], tabella(None, ("2027-05-14", "dopo la chiusura")))[4]   # mai oltre il 180° giorno
        self.assertEqual(e["data"], "2027-05-17")

    def test_giro_senza_wallet(self):   # il difetto trovato il 29/12: tolti i wallet, ANT non era più seguita
        self.assertTrue(ea.titoli_seguiti([], [])["ANT"]["priorita"])
        with tempfile.TemporaryDirectory() as tmp:
            r = ea.giro(cartella_dati(tmp), now=NOW, get=Rete(), env={})
        e = [x for x in r["prossimi"] + r["piu_avanti"] if x["tipo"] == "lockup" and x["tickers"] == ["ANT"]]
        self.assertEqual([x["data"] for x in e], ["2027-01-05", "2027-01-19", "2027-02-02", "2027-04-02", "2027-05-17"])


class Falsi(unittest.TestCase):
    def test_nessuna_quotazione_da_un_titolo_di_giornale(self):   # visto con i dati veri del 30/12: «ANT: quotazione» il 05/01
        n = {"titolo": "Anthropic IPO: 303 million shares hit the market on January 5", "data": "2026-12-21T08:00:00+00:00",
             "fonte": "X", "link": "https://x.it", "ticker_feed": "ANT"}
        self.assertTrue(ea.eventi_da_notizie([dict(n, tickers=["ANT"])], {}))       # il titolo da solo ingannerebbe
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(ea, "_feed_titolo", lambda t, get: [n] if t["ticker"] == "ANT" else []):
            r = ea.giro(cartella_dati(tmp), now=NOW, get=Rete(), env={})
        self.assertFalse([e for e in r["prossimi"] + r["piu_avanti"] if e["tipo"] == "quotazione" and e["tickers"] == ["ANT"]])


class Promemoria(unittest.TestCase):
    def giri(self, r, da, giorni, st=None, ok=True, env=None):
        """Un giro ogni ora: (giorno e ora UTC, testo) di ogni invio."""
        st, out = {} if st is None else st, []
        for h in range(giorni * 24):
            t = da + timedelta(hours=h)
            ea.avviso_sblocchi(r, t, st, send=lambda m, t=t: out.append((t, m)) or ok, env=env or {})
        return out, st

    def test_due_promemoria_per_sblocco(self):
        r = rep(tabella(("2027-02-24", "dopo la chiusura"), ("2027-04-29", "dopo la chiusura")))
        out, _ = self.giri(r, datetime(2026, 12, 30, tzinfo=UTC), 150)
        self.assertEqual([t.date().isoformat() for t, _ in out], ["2027-02-19", "2027-02-24", "2027-04-26", "2027-04-29"])
        self.assertTrue(all(t.astimezone(ea.ROMA).hour == 14 for t, _ in out))
        m = out[0][1]
        for x in ("1,7 miliardi", "ven 26/02", "5 giorni di borsa", "mer 24/02", "non è un segnale"):
            self.assertIn(x, m)
        self.assertNotIn("stimata", m)
        self.assertIn("3,0 miliardi", out[2][1])

    def test_data_non_ufficiale_dichiarata(self):
        out, _ = self.giri(rep(), datetime(2027, 5, 1, tzinfo=UTC), 20)
        self.assertEqual([t.date().isoformat() for t, _ in out], ["2027-05-10", "2027-05-13"])
        self.assertIn("termine ultimo", out[0][1])

    def test_data_saputa_tardi_e_data_spostata(self):
        r = rep(tabella(("2027-02-24", "dopo la chiusura")))
        out, st = self.giri(r, datetime(2027, 2, 24, 15, tzinfo=UTC), 3)
        self.assertEqual(len(out), 1)                                  # solo quello della fascia in corso
        out, _ = self.giri(rep(tabella(("2027-03-03", "dopo la chiusura"))), datetime(2027, 2, 25, tzinfo=UTC), 12, st)
        self.assertEqual([t.date().isoformat() for t, _ in out], ["2027-02-26", "2027-03-03"])

    def test_non_invia(self):
        r, t = rep(tabella(("2027-02-24", "dopo la chiusura"))), datetime(2027, 2, 19, 15, tzinfo=UTC)
        no = lambda m: self.fail(m)  # noqa: E731
        self.assertEqual(ea.avviso_sblocchi(r, t, {}, send=no, env={"RADAR_EVENTI_AVVISI": "0"}), 0)
        self.assertEqual(ea.avviso_sblocchi(r, t.replace(hour=5), {}, send=no, env={}), 0)
        self.assertEqual(ea.avviso_sblocchi(r, t.replace(day=20), {}, send=no, env={}), 0)   # sabato
        self.assertEqual(ea.avviso_sblocchi({}, t, {}, send=no, env={}), 0)
        self.assertEqual(ea.avviso_sblocchi(rep(), datetime(2027, 1, 4, 15, tzinfo=UTC), {}, send=no, env={}), 0)  # i piccoli: sera prima

    def test_invio_fallito_si_riprova(self):
        r, t, st = rep(tabella(("2027-02-24", "dopo la chiusura"))), datetime(2027, 2, 19, 15, tzinfo=UTC), {}
        self.assertEqual(ea.avviso_sblocchi(r, t, st, send=lambda m: False, env={}), 0)
        self.assertEqual(st, {})
        self.assertEqual(ea.avviso_sblocchi(r, t, st, send=lambda m: True, env={}), 1)

    def test_marcatore_della_sera_conservato(self):
        st = {ea.KEY_STATO: {"sera": "2027-02-18"}}
        ea.avviso_sblocchi(rep(tabella(("2027-02-24", "dopo la chiusura"))), datetime(2027, 2, 19, 15, tzinfo=UTC), st, send=lambda m: 1, env={})
        self.assertEqual(st[ea.KEY_STATO]["sera"], "2027-02-18")

    def test_sera_prima_dello_sblocco_piccolo(self):
        ev = [e for e in ea.eventi_sblocchi([]) if e["data"] == "2027-01-05"]
        out = []
        self.assertTrue(ea.avviso_sera({"eventi_azioni": {"prossimi": ev}}, datetime(2027, 1, 4, 19, 10, tzinfo=UTC), {},
                                       send=lambda m: out.append(m) or 1, env={}))
        self.assertIn("sblocco fino a 303 milioni di azioni", out[0])

    def test_collegato_al_giro(self):
        import inspect

        from radar import cli
        self.assertIn('mod("eventi_azioni").avviso_sblocchi(report, _now(), st)', inspect.getsource(cli.daily))


if __name__ == "__main__":
    unittest.main()
