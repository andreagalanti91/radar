"""Avvisi informativi di mercato (radar/avvisi_mercato.py, research/avvisi/RISULTATI.md «SOGLIE RACCOMANDATE»).

Nessuna rete: requests.get del modulo è sostituito da una funzione che fa fallire il test; le candele orarie sono finte (o lette
da data/spot_1h.csv nel caso storico). Telegram finto che registra testo e parametri.
"""
from __future__ import annotations

import copy
import json
import os
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from radar import avvisi_mercato as A
from radar import telegram, weekly

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def _rete(*a, **k):
    raise AssertionError("chiamata di rete in un test")


class Tg:
    """Telegram finto: registra (testo, kwargs); ok=False simula un invio non confermato."""

    def __init__(self, ok=True):
        self.ok, self.calls = ok, []

    def __call__(self, text, **kw):
        self.calls.append((text, kw))
        return 7 if self.ok else False

    @property
    def texts(self):
        return [t for t, _ in self.calls]


def ore(now: str | pd.Timestamp, n: int = 800, seed: int = 0, s: float = 0.005, base: float = 100.0,
        ultimo: float | None = None) -> pd.DataFrame:
    """Candele orarie chiuse fino all'ora prima di `now` (passeggiata casuale con σ = s); `ultimo` = rendimento log
    dell'ultima ora in multipli di s."""
    now = pd.Timestamp(now)
    idx = pd.date_range(end=now.floor("h") - pd.Timedelta(hours=1), periods=n, freq="h")
    r = np.random.default_rng(seed).normal(0, s, n)
    if ultimo is not None:
        r[-1] = ultimo * s
    c = base * np.exp(np.cumsum(r))
    o = np.r_[base, c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0005, "low": np.minimum(o, c) * 0.9995, "close": c}, index=idx)


def piatte(start: str, n: int, close: float, high: float | None = None, low: float | None = None) -> pd.DataFrame:
    idx = pd.date_range(start, periods=n, freq="h")
    return pd.DataFrame({"open": close, "high": high or close, "low": low or close, "close": close}, index=idx)


def aperto(side="short", trail=100.0, date="2026-12-03", **kw):
    c = {"asset": kw.pop("asset", "BTC"), "status": "aperto", "side": side, "trail": trail, "signal_date": "2026-11-15",
         "date": date, "entry": "2026-11-16", "entry_px": 110.0 if side == "short" else 90.0, "price": 99.0}
    c.update(kw)
    return c


class Base(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(A.requests, "get", side_effect=_rete)
        p.start()
        self.addCleanup(p.stop)
        q = mock.patch("builtins.print")
        q.start()
        self.addCleanup(q.stop)

    def giro(self, st, now, H, assets=None, ok=True, liq=None, told=None):
        tg = Tg(ok)
        with mock.patch.object(A, "hourly", side_effect=lambda a, n, get=None: (H.get(a), "test" if H.get(a) is not None else None)):
            log = A.update(st, pd.Timestamp(now), assets or {}, send=tg, liq=liq, told=told)
        return tg, log


# ------------------------------------------------------------------ 3 · movimento forte

class TestMovimento(Base):
    NOW = "2026-12-04 14:07"     # venerdì, 15:07 a Roma: giorno

    def test_parte_oltre_5_sigma(self):
        st = {}
        tg, _ = self.giro(st, self.NOW, {"BTC": ore(self.NOW, ultimo=-7)})
        self.assertEqual(len(tg.calls), 1)
        t, kw = tg.calls[0]
        self.assertTrue(t.startswith("⚪ <b>BTC · Movimento forte: −3,"), t)
        self.assertIn("in 1 ora</b>", t.split("\n")[0])
        self.assertIn("(chiusura oraria delle 14:00 UTC)", t)
        self.assertEqual(kw, {"disable_notification": True})          # ⚪: silenzioso
        self.assertNotIn("Apri la dashboard", t)
        self.assertEqual(st["avvisi_mercato"]["inviati"], 1)

    def test_non_parte_sotto_soglia(self):
        tg, _ = self.giro({}, self.NOW, {"BTC": ore(self.NOW, ultimo=3)})
        self.assertEqual(tg.calls, [])

    def test_finestra_di_4_ore(self):
        h = ore(self.NOW)
        c = h["close"].to_numpy().copy()
        sig = float(np.log(h["close"]).diff().iloc[-721:-1].std())
        for i, k in zip(range(-4, 0), (2.8, 2.8, 2.8, 2.8)):          # 4 ore da 2,8σ: nessuna oltre 5σ, somma 11,2σ > 10σ
            c[i] = c[i - 1] * np.exp(k * sig)
        h["close"] = c
        h["high"], h["low"] = np.maximum(h["open"], c) * 1.0005, np.minimum(h["open"], c) * 0.9995
        tg, _ = self.giro({}, self.NOW, {"ETH": h})
        self.assertEqual(len(tg.calls), 1)
        self.assertIn("ETH · Movimento forte: +", tg.texts[0])
        self.assertIn("in 4 ore", tg.texts[0])
        self.assertIn("(soglia 10)", tg.texts[0])

    def test_sigma_come_misura(self):
        """σ = dev. std dei rendimenti log delle 720 ore precedenti, ora corrente esclusa (research/avvisi/misura.py)."""
        h = ore(self.NOW, ultimo=6)
        ev, _ = A.movimenti("BTC", h, {})
        lr = np.log(h["close"]).diff()
        sig = float(lr.iloc[-721:-1].std())
        self.assertAlmostEqual(ev[0]["sigma"], abs(float(lr.iloc[-1])) / sig, places=9)
        self.assertAlmostEqual(ev[0]["pct"], (h["close"].iloc[-1] / h["close"].iloc[-2] - 1) * 100, places=9)
        self.assertEqual(A.movimenti("BTC", ore(self.NOW, n=500, ultimo=9), {})[0], [])   # meno di 600 ore: nessuna σ

    def test_pausa_6_ore_per_direzione(self):
        st = {}
        self.giro(st, self.NOW, {"BTC": ore(self.NOW, ultimo=-7)})
        n2 = pd.Timestamp(self.NOW) + pd.Timedelta(hours=1)
        tg, _ = self.giro(st, n2, {"BTC": ore(n2, seed=0, ultimo=-7)})          # stessa direzione dopo 1 ora: in pausa
        self.assertEqual(tg.calls, [])
        tg, _ = self.giro(st, n2 + pd.Timedelta(hours=1), {"BTC": ore(n2 + pd.Timedelta(hours=1), seed=0, ultimo=8)})
        self.assertEqual(len(tg.calls), 1)                                       # direzione opposta: parte
        n7 = pd.Timestamp(self.NOW) + pd.Timedelta(hours=6)
        tg, _ = self.giro(st, n7, {"BTC": ore(n7, seed=0, ultimo=-7)})          # 6 ore dopo il primo: parte di nuovo
        self.assertEqual(len(tg.calls), 1)

    def test_stessa_candela_non_si_rivaluta(self):
        st = {}
        h = ore(self.NOW, ultimo=-7)
        self.giro(st, self.NOW, {"BTC": h})
        tg, _ = self.giro(st, pd.Timestamp(self.NOW) + pd.Timedelta(minutes=30), {"BTC": h})   # giro delle :37
        self.assertEqual(tg.calls, [])

    def test_riga_delle_liquidazioni_solo_btc_e_descrittiva(self):
        liq = {"stale": False, "total": {"1h": {"long_usd": 45_230_000.0, "short_usd": 3_100_000.0, "n": 120}},
               "per_exchange": {"okx": {"1h": {"n": 80}}, "gate": {"1h": {"n": 40}}, "kraken": {"1h": {"n": 0}}}}
        tg, _ = self.giro({}, self.NOW, {"BTC": ore(self.NOW, ultimo=-7), "ETH": ore(self.NOW, seed=1, ultimo=-7)},
                          liq=lambda: liq)
        btc, eth = tg.texts
        self.assertIn("Liquidazioni reali dell'ultima ora: long $45,2M · short $3,1M (2 exchange)", btc)
        self.assertNotIn("Liquidazioni", eth)
        tg, _ = self.giro({}, self.NOW, {"BTC": ore(self.NOW, ultimo=-7)}, liq=lambda: dict(liq, stale=True))
        self.assertNotIn("Liquidazioni", tg.texts[0])                            # dato fermo: nessuna riga

    def test_dati_vecchi_nessun_avviso(self):
        h = ore(pd.Timestamp(self.NOW) - pd.Timedelta(hours=3), ultimo=-9)      # ultima candela chiusa 3 ore fa
        tg, log = self.giro({}, self.NOW, {"BTC": h})
        self.assertEqual(tg.calls, [])
        self.assertIn("vecchie", log["note"][0])
        tg, log = self.giro({}, self.NOW, {})                                    # nessuna fonte
        self.assertEqual(tg.calls, [])


# ------------------------------------------------------------------ anti-rumore

class TestAntiRumore(Base):
    def test_notte_in_coda_e_riepilogo_alle_07(self):
        st = {}
        n1 = "2026-12-04 01:07"                                                  # 02:07 a Roma
        tg, _ = self.giro(st, n1, {"BTC": ore(n1, ultimo=-7), "ETH": ore(n1, seed=1, ultimo=8)})
        self.assertEqual(tg.calls, [])
        q = st["avvisi_mercato"]["coda"]
        self.assertEqual([(x["asset"], x["motivo"], x["consegna"]) for x in q],
                         [("BTC", "notte", "2026-12-04"), ("ETH", "notte", "2026-12-04")])
        n2 = "2026-12-04 05:07"                                                  # 06:07 a Roma: ancora notte
        tg, _ = self.giro(st, n2, {"BTC": ore(n2, seed=2)})
        self.assertEqual(tg.calls, [])
        n3 = "2026-12-04 06:07"                                                  # 07:07 a Roma: un solo riepilogo
        tg, log = self.giro(st, n3, {"BTC": ore(n3, seed=3), "ETH": ore(n3, seed=4)})
        self.assertEqual(len(tg.calls), 1)
        t, kw = tg.calls[0]
        self.assertEqual(kw, {"disable_notification": True})
        self.assertTrue(t.startswith("⚪ <b>Avvisi di mercato della notte · 2</b>"), t)
        self.assertIn("• 04/12 01:00 UTC · BTC −3,", t)
        self.assertIn("• 04/12 01:00 UTC · ETH +4,", t)
        self.assertEqual(st["avvisi_mercato"]["coda"], [])
        self.assertEqual(st["avvisi_mercato"]["inviati"], 0)                    # il riepilogo non conta nel tetto
        tg, _ = self.giro(st, "2026-12-04 07:07", {"BTC": ore("2026-12-04 07:07", seed=5)})
        self.assertEqual(tg.calls, [])                                           # nessun secondo riepilogo

    def test_notte_dalle_23_consegna_il_giorno_dopo(self):
        st = {}
        n = "2026-12-04 22:07"                                                   # 23:07 a Roma
        self.giro(st, n, {"BTC": ore(n, ultimo=-7)})
        self.assertEqual(st["avvisi_mercato"]["coda"][0]["consegna"], "2026-12-05")
        self.assertTrue(A.notte(pd.Timestamp(n)))
        self.assertFalse(A.notte(pd.Timestamp("2026-07-04 05:07")))             # estate: 07:07 a Roma
        self.assertTrue(A.notte(pd.Timestamp("2026-07-04 04:59")))

    def test_riepilogo_non_confermato_si_riprova(self):
        st = {"avvisi_mercato": {"coda": [{"t": "2026-12-04 01:00:00", "tipo": "movimento_forte", "asset": "BTC",
                                           "riga": "04/12 01:00 UTC · BTC −3,50% in 1 ora · $96", "motivo": "notte",
                                           "consegna": "2026-12-04"}]}}
        n = "2026-12-04 06:07"
        tg, _ = self.giro(st, n, {"BTC": ore(n)}, ok=False)
        self.assertEqual(len(tg.calls), 1)
        self.assertEqual(len(st["avvisi_mercato"]["coda"]), 1)
        tg, _ = self.giro(st, "2026-12-04 07:07", {"BTC": ore("2026-12-04 07:07")})
        self.assertEqual(len(tg.calls), 1)
        self.assertEqual(st["avvisi_mercato"]["coda"], [])

    def test_tetto_giornaliero(self):
        st = {"avvisi_mercato": {"giorno": "2026-12-04", "inviati": 4}}
        n = "2026-12-04 14:07"
        tg, log = self.giro(st, n, {"BTC": ore(n, ultimo=-7)})
        self.assertEqual(tg.calls, [])                                           # oltre il tetto: in coda, niente messaggio
        q = st["avvisi_mercato"]["coda"]
        self.assertEqual((q[0]["motivo"], q[0]["consegna"]), ("tetto", "2026-12-05"))
        tg, _ = self.giro(st, "2026-12-04 15:07", {"BTC": ore("2026-12-04 15:07", seed=9)})
        self.assertEqual(tg.calls, [])                                           # non esce prima della mattina dopo
        tg, _ = self.giro(st, "2026-12-05 06:07", {"BTC": ore("2026-12-05 06:07", seed=8)})
        self.assertEqual(len(tg.calls), 1)
        self.assertTrue(tg.texts[0].startswith("⚪ <b>Avvisi di mercato in attesa · 1</b>"))
        self.assertIn("Oltre 4 avvisi informativi in un giorno", tg.texts[0])
        self.assertEqual(st["avvisi_mercato"]["inviati"], 0)                    # contatore del giorno nuovo

    def test_contatore_e_coda_limitata(self):
        st = {"avvisi_mercato": {"giorno": "2026-12-04", "inviati": 3}}
        n = "2026-12-04 14:07"
        tg, _ = self.giro(st, n, {"BTC": ore(n, ultimo=-7), "ETH": ore(n, seed=1, ultimo=-7)})
        self.assertEqual(len(tg.calls), 1)                                       # il 4° parte, il 5° va in coda
        self.assertEqual(st["avvisi_mercato"]["inviati"], 4)
        self.assertEqual(st["avvisi_mercato"]["coda"][0]["asset"], "ETH")
        am = {"coda": []}
        ev = {"t": "2026-12-04 01:00:00", "tipo": "movimento_forte", "asset": "BTC"}
        for _ in range(A.MAX_CODA + 3):
            A.accoda(am, ev, "x", pd.Timestamp("2026-12-04 01:07"), "notte")
        self.assertEqual((len(am["coda"]), am["scartati"]), (A.MAX_CODA, 3))
        self.assertIn("• +3 non elencati", A.format_riepilogo(am["coda"], 3))

    def test_invio_fallito_entra_nel_riepilogo(self):
        st = {}
        n = "2026-12-04 14:07"
        tg, _ = self.giro(st, n, {"BTC": ore(n, ultimo=-7)}, ok=False)
        self.assertEqual(st["avvisi_mercato"]["coda"][0]["motivo"], "invio")
        self.assertEqual(st["avvisi_mercato"].get("inviati"), 0)
        tg, _ = self.giro(st, "2026-12-04 15:07", {"BTC": ore("2026-12-04 15:07", seed=4)})
        self.assertEqual(len(tg.calls), 1)
        self.assertIn("non consegnato al primo tentativo", tg.texts[0])


# ------------------------------------------------------------------ 2 · stop vicino

class TestStopVicino(Base):
    NOW = "2026-12-04 14:07"

    def h(self, close=98.5, high=None, n=800):
        h = ore(self.NOW, n=n, base=close, s=0.0)        # σ nulla: nessun movimento forte
        h["close"] = close
        h["open"] = close
        h["high"], h["low"] = close, close
        if high is not None:
            h.loc[h.index[-5], "high"] = high
        return h

    def test_parte_entro_il_2_percento(self):
        st = {}
        w = aperto()
        tg, _ = self.giro(st, self.NOW, {"BTC": self.h()}, {"BTC": (w, None)})
        self.assertEqual(len(tg.calls), 1)
        t, kw = tg.calls[0]
        self.assertEqual(kw, {})                                                 # 🟠: notifica normale
        self.assertEqual(t.split("\n")[0], "🟠 <b>BTC · Stop vicino: prezzo a 1,5% dal livello</b>")
        self.assertIn("Livello: <b>$100</b> · prezzo $98 (chiusura oraria delle 14:00 UTC)", t)
        self.assertIn("Posizione: SHORT dal 16/11 a $110", t)
        self.assertIn("«Stop toccato»", t)
        self.assertEqual(t.split("\n")[-1], telegram.foot())
        self.assertIn("BTC:2026-11-15:100", st["avvisi_mercato"]["stop"])

    def test_non_parte_oltre_il_2_percento_o_dal_lato_sbagliato(self):
        for c in (97.5, 100.5):
            tg, _ = self.giro({}, self.NOW, {"BTC": self.h(c)}, {"BTC": (aperto(), None)})
            self.assertEqual(tg.calls, [], c)
        tg, _ = self.giro({}, self.NOW, {"BTC": self.h()}, {"BTC": (aperto(status="uscita"), None)})
        self.assertEqual(tg.calls, [])                                           # uscita decisa: niente da sorvegliare
        tg, _ = self.giro({}, self.NOW, {"BTC": self.h()}, {"BTC": ({"status": "nessuno", "date": "2026-12-03"}, None)})
        self.assertEqual(tg.calls, [])

    def test_gia_toccato_niente_preavviso(self):
        tg, _ = self.giro({}, self.NOW, {"BTC": self.h(high=100.2)}, {"BTC": (aperto(), None)})
        self.assertEqual(tg.calls, [])

    def test_pausa_12_ore(self):
        st = {}
        w = {"BTC": (aperto(), None)}
        self.giro(st, self.NOW, {"BTC": self.h()}, w)
        n = pd.Timestamp(self.NOW) + pd.Timedelta(hours=11)
        tg, _ = self.giro(st, n, {"BTC": ore(n, s=0.0, base=98.5)}, w)
        self.assertEqual(tg.calls, [])
        n = pd.Timestamp(self.NOW) + pd.Timedelta(hours=12)
        tg, _ = self.giro(st, n, {"BTC": ore(n, s=0.0, base=98.5)}, w)
        self.assertEqual(len(tg.calls), 1)
        tg, _ = self.giro({"avvisi_mercato": {"stop": {"BTC:2026-11-15:100": "2026-12-04 10:00:00"}}}, self.NOW,
                          {"BTC": self.h()}, {"BTC": (aperto(trail=99.0, signal_date="2026-11-15"), None)})
        self.assertEqual(len(tg.calls), 1)                                       # livello diverso: altra chiave

    def test_livello_come_check_intraday(self):
        """Stesso livello del controllo orario «Stop toccato»: trailing, stop del piano con l'apertura del giorno d'ingresso,
        il più protettivo con l'ultimo comunicato."""
        hs = piatte("2026-12-04 00:00", 6, 95.0, high=120.0, low=80.0)
        hs.loc[hs.index[0], "open"] = 96.0
        casi = [(aperto(side="short", trail=100.0), None), (aperto(side="short", trail=100.0), 99.0),
                (aperto(side="long", trail=90.0), 91.0),
                ({"asset": "BTC", "status": "segnale", "side": "long", "signal_date": "2026-12-06", "date": "2026-12-06",
                  "plan": {"stop": 85.0, "trail_dist": 9.0}}, None),
                ({"asset": "ETH", "status": "segnale", "side": "short", "signal_date": "2026-12-06", "date": "2026-12-06",
                  "plan": {"stop": 110.0, "trail_dist": 9.0}}, 104.0)]
        for cur, told in casi:
            ev, _ = weekly.check_intraday(cur, [], hs, told=told)
            self.assertEqual(A.livello_stop(cur, hs, told), ev[0]["level"], (cur["status"], cur["side"], told))

    def test_ingresso_in_sospeso_e_ultimo_comunicato(self):
        tg, _ = self.giro({}, self.NOW, {"BTC": self.h(98.5)}, {"BTC": (aperto(trail=103.0), None)}, told={"BTC": 100.0})
        self.assertIn("Livello: <b>$100</b>", tg.texts[0])                       # comunicato più protettivo del modello

    def test_esito_al_livello_dalla_posizione(self):
        w = aperto(uscite={"entry_px": 110.0, "calc": {"sg": -1, "expo": 1.0, "fee": 0.0, "slip": 0.0, "pnl_pct": 0.0,
                                                       "px0": 110.0, "capital": 1000.0}})
        tg, _ = self.giro({}, self.NOW, {"BTC": self.h()}, {"BTC": (w, None)})
        self.assertIn("Esito a questo livello: <b>+9,09%</b> (+$91)", tg.texts[0])

    def test_dati_incoerenti_con_w32(self):
        h = self.h()
        cur = aperto(date="2026-12-02", price=120.0)                             # chiusura delle 23:00 a 98,5: scarto 18%
        tg, log = self.giro({}, self.NOW, {"BTC": h}, {"BTC": (cur, None)})
        self.assertEqual(tg.calls, [])
        self.assertIn("diversa dalla giornaliera", log["note"][0])


# ------------------------------------------------------------------ 1 · formazione W3.2

class TestFormazione(Base):
    SUN = "2026-12-06 20:07"

    def f(self, last="2026-12-05"):
        return pd.DataFrame({"close": [1.0, 1.0]}, index=pd.DatetimeIndex([pd.Timestamp(last) - pd.Timedelta(days=1),
                                                                             pd.Timestamp(last)]))

    def cur(self, **kw):
        return {"asset": "BTC", "status": "nessuno", "date": "2026-12-05", "price": 100.0, "capital": 30000.0} | kw

    def giro_f(self, st, now, esito="long", cur=None, ok=True):
        from radar import preview
        with mock.patch.object(preview, "outcome", return_value=esito) as oc, \
                mock.patch.object(preview, "proj_bar", return_value=pd.Series({"atr": 4.0, "ema21": 95.0})), \
                mock.patch.object(preview, "scenarios", return_value=[{"lo": None, "hi": 90.0, "outcome": "short"},
                                                                     {"lo": 90.0, "hi": 99.0, "outcome": "none"},
                                                                     {"lo": 99.0, "hi": None, "outcome": "long"}]), \
                mock.patch.object(preview, "current_flow", return_value=0.5), \
                mock.patch.object(preview, "thresholds", return_value={}), \
                mock.patch.object(weekly, "weekly_bars", return_value=None):
            tg, log = self.giro(st, now, {"BTC": ore(now, s=0.0, base=100.0)}, {"BTC": (cur or self.cur(), self.f())}, ok=ok)
        return tg, oc

    def test_parte_domenica_dalle_20(self):
        st = {}
        tg, oc = self.giro_f(st, self.SUN)
        self.assertEqual(len(tg.calls), 1)
        t, kw = tg.calls[0]
        self.assertEqual(kw, {})                                                 # 🟠
        self.assertEqual(t.split("\n")[0], "🟠 <b>BTC · Ingresso W3.2 probabile stanotte: LONG</b>")
        self.assertIn("Prezzo: <b>$100</b> (chiusura oraria delle 20:00 UTC)", t)
        self.assertIn("scatterebbe il LONG (LONG se chiude sopra $99).", t)
        self.assertIn("🛑 Stop previsto: ~$90 (−10,0% dal prezzo)", t)
        self.assertIn("La conferma arriva con il messaggio «Nuovo segnale» dopo la chiusura delle 00:00 UTC.", t)
        self.assertEqual(oc.call_args[0][1:], (100.0, 0))                        # ultima chiusura oraria, W3.2 senza posizione
        self.assertEqual(st["avvisi_mercato"]["formazione"], {"BTC": "2026-12-06"})
        tg, _ = self.giro_f(st, "2026-12-06 21:07")                              # una volta per asset e settimana
        self.assertEqual(tg.calls, [])

    def test_non_parte(self):
        for now, esito, cur in (("2026-12-06 19:07", "long", None),            # prima delle 20:00 UTC
                                ("2026-12-05 20:07", "long", None),            # non è domenica
                                (self.SUN, "none", None),                       # nessun segnale alla chiusura attuale
                                (self.SUN, "long", self.cur(status="aperto", side="short", trail=150.0, signal_date="x"))):
            tg, _ = self.giro_f({}, now, esito, cur)
            self.assertEqual(tg.calls, [], (now, esito))
        st = {}
        self.giro_f(st, self.SUN, "none")
        self.assertEqual(st["avvisi_mercato"]["formazione"], {"BTC": "2026-12-06"})   # valutata una volta sola
        tg, _ = self.giro_f(st, "2026-12-06 22:07", "long")
        self.assertEqual(tg.calls, [])

    def test_dati_giornalieri_non_fino_a_sabato(self):
        tg, _ = self.giro_f({}, self.SUN, cur=self.cur(date="2026-12-04"))
        self.assertEqual(tg.calls, [])

    def test_invio_fallito_si_riprova(self):
        st = {}
        self.giro_f(st, self.SUN, ok=False)
        self.assertNotIn("BTC", st["avvisi_mercato"].get("formazione", {}))
        tg, _ = self.giro_f(st, "2026-12-06 21:07")
        self.assertEqual(len(tg.calls), 1)

    @unittest.skipUnless((DATA / "spot_1h.csv").exists() and (DATA / "spot.csv").exists(), "dati mancanti")
    def test_storico_domenica_15_11_2026(self):
        """Caso vero della ricerca (risultati.json, FD BTC 2026-11-15 20:00: short, confermato): dati giornalieri fino a
        sabato e chiusura oraria delle 19:00 da data/spot_1h.csv. La domenica prima (08/11) nessun avviso."""
        from radar.data import load_all
        from radar.features import build_features
        f = build_features(load_all())
        h = pd.read_csv(DATA / "spot_1h.csv", index_col=0, parse_dates=True)
        if h.index[-1] < pd.Timestamp("2026-11-15 19:00"):
            self.skipTest("candele orarie non arrivano al 15/11/2026")
        res = {}
        for sun in ("2026-11-15", "2026-11-08"):
            fs = f.loc[:pd.Timestamp(sun) - pd.Timedelta(days=1)]
            cur = weekly.evaluate(fs)
            now = pd.Timestamp(sun) + pd.Timedelta(hours=20, minutes=7)
            res[sun] = A.formazione("BTC", cur, fs, h.loc[:pd.Timestamp(sun) + pd.Timedelta(hours=19)], now, {})
        self.assertEqual(res["2026-11-15"]["evento"]["side"], "short")
        self.assertIsNotNone(res["2026-11-15"]["evento"]["stop"])
        self.assertIsNone(res["2026-11-08"]["evento"])


# ------------------------------------------------------------------ W3.2 invariata, Telegram, rete, giro

class TestW32Invariata(Base):
    def test_stato_esistente_identico(self):
        p = DATA / "state.json"
        st = json.loads(p.read_text()) if p.exists() else {}
        st.setdefault("weekly", {"status": "aperto", "side": "short", "trail": 100.0, "signal_date": "2026-11-15"})
        st.pop(A.KEY, None)
        prima = copy.deepcopy(st)
        w, e = aperto(), aperto(asset="ETH")
        w0, e0 = copy.deepcopy(w), copy.deepcopy(e)
        n = "2026-12-04 14:07"
        H = {"BTC": ore(n, s=0.0, base=98.5), "ETH": ore(n, seed=1, ultimo=-8)}
        H["BTC"].loc[:, ["open", "high", "low", "close"]] = 98.5
        tg, _ = self.giro(st, n, H, {"BTC": (w, None), "ETH": (e, None)}, told={"BTC": 100.0})
        self.assertEqual(len(tg.calls), 2)                                       # stop vicino BTC + movimento ETH
        self.assertEqual(set(st) - set(prima), {A.KEY})
        self.assertEqual({k: v for k, v in st.items() if k != A.KEY}, prima)
        self.assertEqual((w, e), (w0, e0))

    def test_solo_messaggi_nessuna_chiave_di_w32_nel_modulo(self):
        src = (ROOT / "radar" / "avvisi_mercato.py").read_text()
        for k in ('st["weekly', "st['weekly", "_save_state", "write_atomic", "state.json\")"):
            self.assertNotIn(k, src)


class TestTelegramSend(unittest.TestCase):
    def test_disable_notification_solo_se_richiesto(self):
        r = mock.Mock(ok=True)
        r.json.return_value = {"ok": True, "result": {"message_id": 5}}
        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "c"}), \
                mock.patch.object(telegram.requests, "post", return_value=r) as post, mock.patch("builtins.print"):
            self.assertEqual(telegram.send("x"), 5)
            self.assertNotIn("disable_notification", post.call_args[1]["json"])     # comportamento predefinito invariato
            self.assertEqual(set(post.call_args[1]["json"]), {"chat_id", "text", "parse_mode", "disable_web_page_preview"})
            telegram.send("x", disable_notification=True)
            self.assertIs(post.call_args[1]["json"]["disable_notification"], True)


class TestCandeleOrarie(unittest.TestCase):
    def test_riserva_coinbase_e_solo_ore_chiuse(self):
        now = pd.Timestamp("2026-12-04 14:07")
        t0 = int((now.floor("h") - pd.Timedelta(hours=2)).timestamp())

        class R:
            def __init__(self, data):
                self.data = data

            def raise_for_status(self):
                pass

            def json(self):
                return self.data

        calls = []

        def get(url, params=None, timeout=None):
            calls.append((url, timeout))
            if "binance" in url:
                raise ConnectionError("bloccato")
            first = len([c for c in calls if "coinbase" in c[0]]) == 1
            # [time, low, high, open, close, volume]; l'ora 14:00 non è chiusa alle 14:07
            return R([[t0 + 7200, 9, 11, 10, 10.5, 1], [t0 + 3600, 9, 11, 10, 10.2, 1], [t0, 9, 11, 10, 10.1, 1]] if first else [])

        with mock.patch("builtins.print"):
            h, src = A.hourly("ETH", now, get)
        self.assertEqual(src, "Coinbase")
        self.assertEqual(list(h.index), [pd.Timestamp("2026-12-04 12:00"), pd.Timestamp("2026-12-04 13:00")])
        self.assertEqual(list(h["close"]), [10.1, 10.2])
        self.assertTrue(all(t <= A.TIMEOUT for _, t in calls))
        self.assertIn("data-api.binance.vision", calls[0][0])                    # prima fonte: raggiungibile dai runner USA
        with mock.patch("builtins.print"):
            self.assertEqual(A.hourly("ETH", now, lambda *a, **k: (_ for _ in ()).throw(OSError("giù"))), (None, None))


class TestGiro(unittest.TestCase):
    def test_cli_chiama_gli_avvisi_dopo_w32_e_non_si_ferma(self):
        from radar import cli
        src = (ROOT / "radar" / "cli.py").read_text()
        i = src.index('_soft("stato dopo gli avvisi di W3.2"')
        self.assertLess(i, src.index('_soft("avvisi di mercato", avvisi_mercato'))
        st = {"weekly": {"trail_notified": 100.0, "trail_sig": "2026-11-15"}}
        prima = copy.deepcopy(st)
        with mock.patch.object(A, "update", return_value={}) as up:
            cli.avvisi_mercato(st, aperto(), None, None, None)
        self.assertEqual(up.call_args[1]["told"], {"BTC": 100.0})
        self.assertEqual(st, prima)
        with mock.patch.object(A, "update", side_effect=RuntimeError("rotto")), mock.patch("builtins.print"):
            self.assertIsNone(cli._soft("avvisi di mercato", cli.avvisi_mercato, st, aperto(), None, None, None))


# ------------------------------------------------------------------ correzioni dei testi esistenti (INCOERENZE.md, solo forma)

class TestCorrezioniTesti(unittest.TestCase):
    def test_esempio_entrato_senza_w2(self):
        from radar import journal
        r = journal.handle("/entrato 89310 0,30", "2026-12-07 06:12:00", {"exchange": "bybit", "trades": [], "ref": {}}, {})
        self.assertIn("Esempio: /entrato 89310 btc long", r)
        self.assertNotIn("w2", r)

    def test_allarme_livello_2_un_calo_una_riga(self):
        from radar import allarme
        dates = [str(x.date()) for x in pd.date_range("2026-11-01", periods=3, freq="D")]
        w = {"history": {"eq_dates": dates, "eq1": [100, 112, 86], "trades": []}}
        msgs = []
        with mock.patch("builtins.print"):
            allarme.update({"BTC": w}, {}, None, lambda t: msgs.append(t) or True)
        m = msgs[0]
        self.assertEqual(m.count("dal massimo del 02/11/2026"), 1, m)
        self.assertIn("• Calo del conto del modello dal massimo del 02/11/2026: −23,2% (soglia −15%, peggiore storico −21,1%)", m)
        self.assertNotIn("quity", m)
        msgs.clear()
        with mock.patch("builtins.print"):
            allarme.update({"BTC": dict(w, history=dict(w["history"], eq1=[100, 112, 94.5]))}, {}, None,
                           lambda t: msgs.append(t) or True)
        self.assertIn("• Calo del conto del modello −15,6% dal massimo del 02/11/2026 (soglia −15%)", msgs[0])   # livello 1

    def test_icona_neutra_se_l_uscita_automatica_e_in_profitto(self):
        base = {"asset": "BTC", "status": "aperto", "side": "long", "signal_date": "2026-11-22", "entry": "2026-11-23",
                "entry_px": 86420.0, "price": 92000.0, "capital": 30000.0, "pnl_pct": 6.0, "move_pct": 6.4, "market": "spot",
                "expo": 1.0, "ema21": 84900.0, "notional": 30000.0, "qty": 0.35, "date": "2026-12-05", "fund7": 0.001,
                "flow": -0.4, "history": {"trades": []}}
        for tr, ic in ((88000.0, "📍"), (82300.0, "🛑")):
            w = dict(base, trail=tr)
            for ev in ({"type": "w_info", "w": w}, {"type": "w_dist", "w": w},
                       {"type": "w_retract", "kind": "exit", "w": w, "key": "2026-12-06", "side": "long", "why": "x"}):
                t = weekly.format_event(ev)
                self.assertIn(f"{ic} Uscita automatica: ", t, (tr, ev["type"]))
        s = dict(base, side="short", entry_px=3180.0, trail=3100.0)
        self.assertEqual(weekly._exit_icon(s), "📍")
        self.assertEqual(weekly._exit_icon(dict(s, trail=3420.0)), "🛑")
        self.assertEqual(weekly._exit_icon({"trail": 1.0}), "🛑")                 # ingresso ignoto: come prima


if __name__ == "__main__":
    unittest.main()
