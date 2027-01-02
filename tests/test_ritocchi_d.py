"""Ritocchi di solo testo del 05/12/2026 (stato/DECISIONI-05-12.md, gruppo D) e prova che W3.2 non cambia.

La prova d'identità carica `radar/weekly.py` del commit di riferimento (prima dei ritocchi) accanto a quello di lavoro e confronta
costanti, `evaluate()` (stato, livelli, operazioni, metriche: tutto il dizionario), il controllo orario dello stop, l'esito
all'uscita e lo stato degli avvisi dopo ogni giro. Senza git o senza quel commit (checkout a profondità 1) la prova si salta."""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

from radar import telegram as tg
from radar import weekly
from radar.data import DATA_DIR

ROOT = Path(__file__).resolve().parent.parent
RIF = "3061f39"   # ultimo commit con radar/weekly.py prima dei ritocchi di testo
FILES = ["spot", "perp", "funding", "metrics", "eth_spot", "eth_perp", "eth_funding", "eth_metrics"]


def _weekly_di(commit: str):
    """radar/weekly.py di un commit come modulo del pacchetto radar (None se git o il commit mancano)."""
    try:
        src = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:radar/weekly.py"], capture_output=True, text=True,
                             timeout=30, check=True).stdout
    except Exception:  # noqa: BLE001
        return None
    name = f"radar._weekly_{commit}"
    spec = importlib.util.spec_from_loader(name, loader=None, origin=f"{commit}:radar/weekly.py")
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "radar"
    sys.modules[name] = mod
    exec(compile(src, f"{commit}:radar/weekly.py", "exec"), mod.__dict__)   # noqa: S102
    return mod


def _costanti(mod) -> dict:
    return {k: v for k, v in vars(mod).items()
            if k.isupper() and isinstance(v, (int, float, str, tuple, dict, list, bool, type(None)))}


def _ore(cur: dict, verso: float) -> pd.DataFrame:
    """Due candele orarie finte attorno al prezzo: `verso` sposta minimo e massimo (per far toccare o no lo stop)."""
    p = float(cur["price"])
    i = pd.date_range(pd.Timestamp(cur["date"]) + pd.Timedelta(days=1), periods=2, freq="h")
    return pd.DataFrame({"open": [p, p], "high": [p * (1 + verso), p * (1 + verso)], "low": [p * (1 - verso), p * (1 - verso)],
                         "close": [p, p]}, index=i)


def _senza_ora(ev: list[dict]) -> list[dict]:
    return [{k: v for k, v in e.items() if k != "time"} for e in ev]


def confronta(old, new, f: pd.DataFrame, asset: str, giorni: list, test=None) -> dict:
    """Riproduce i giri nei `giorni` con il codice vecchio e nuovo. Restituisce i conteggi; con `test` verifica a ogni giro."""
    so = sn = None
    primo = True
    out = {"giri": 0, "messaggi_old": 0, "messaggi_new": 0, "tolti": [], "testi_diversi": []}
    for d in giorni:
        g = f[f.index <= d]
        co, cn = old.evaluate(g, asset=asset), new.evaluate(g, asset=asset)
        if test:
            test.assertEqual(json.dumps(co, sort_keys=True, default=str), json.dumps(cn, sort_keys=True, default=str),
                             f"evaluate diverso {asset} {d.date()}")
        lost = False if primo else None if asset == "BTC" else True
        primo = False
        for verso in (0.001, 0.25):   # stop non toccato / toccato, con e senza l'ultimo livello comunicato
            for told in (None, old.told_level(so, co)):
                a = old.check_intraday(co, [], _ore(co, verso), told)
                b = new.check_intraday(cn, [], _ore(cn, verso), new.told_level(sn, cn) if told is not None else None)
                if test:
                    test.assertEqual((_senza_ora(a[0]), a[1]), (_senza_ora(b[0]), b[1]), f"stop orario {asset} {d.date()}")
        if test and co.get("trail"):
            test.assertEqual(old.exit_at(co, co["trail"]), new.exit_at(cn, cn["trail"]))
        eo, so = old.diff_events(co, so, lost)
        en, sn = new.diff_events(cn, sn, lost)
        if test:
            test.assertEqual(sn.get("late_exit", []), [])   # campo nuovo del 22/12/2026 (difetto A5: uscite retroattive da confermare): vuoto nei giri normali
            test.assertEqual(so, {k: v for k, v in sn.items() if k != "late_exit" or k in so}, f"stato degli avvisi diverso {asset} {d.date()}")
        to, tn = [e["type"] for e in eo], [e["type"] for e in en]
        out["giri"] += 1
        out["messaggi_old"] += len(eo)
        out["messaggi_new"] += len(en)
        if to != tn:
            out["tolti"].append((asset, str(d.date()), to, tn))
            if test:   # l'unica differenza ammessa: il giorno d'ingresso non parte «uscita automatica spostata»
                test.assertIn("w_entry", tn)
                test.assertEqual([t for t in to if t != "w_trail"], tn, f"eventi diversi {asset} {d.date()}")
        for x, y in zip([e for e in eo if e["type"] in tn], en) if len(eo) != len(en) else zip(eo, en):
            mo, mn = old.format_event(x), new.format_event(y)
            if mo != mn:
                out["testi_diversi"].append((asset, str(d.date()), x["type"], mo, mn))
    return out


@unittest.skipUnless(all((DATA_DIR / f"{n}.csv").exists() for n in FILES), "dati mancanti")
class TestIdentitaW32(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = _weekly_di(RIF)
        if cls.old is None:
            raise unittest.SkipTest(f"commit {RIF} non disponibile (git assente o storia parziale)")
        from radar.data import load_all, load_asset
        from radar.features import build_features
        # capitale assegnato cambiato il 02/01/2027 (18.000 $): cambiano solo i dollari, qui si confronta a parità di capitale
        cls.capitali = weekly.CAPITAL, weekly.ETH_CAPITAL
        weekly.CAPITAL, weekly.ETH_CAPITAL = cls.old.CAPITAL, cls.old.ETH_CAPITAL
        cls.F = {}
        for a in ("BTC", "ETH"):
            f = build_features(load_all() if a == "BTC" else load_asset(a))
            cls.F[a] = f[f["close"].notna()]

    @classmethod
    def tearDownClass(cls):
        weekly.CAPITAL, weekly.ETH_CAPITAL = cls.capitali

    def test_costanti_invariate(self):
        self.assertEqual(_costanti(self.old), _costanti(weekly))

    def test_storia_intera_identica(self):
        """Tutta la storia di BTC ed ETH: evaluate identico in ogni campo (stato, livelli, operazioni, metriche, curva)."""
        for a, f in self.F.items():
            co, cn = self.old.evaluate(f, asset=a), weekly.evaluate(f, asset=a)
            self.assertEqual(json.dumps(co, sort_keys=True, default=str), json.dumps(cn, sort_keys=True, default=str), a)
            self.assertGreater(len(cn["history"]["trades"]), 5)
            ro, rn = self.old.simulate(f), weekly.simulate(f)
            self.assertEqual(ro["trades"], rn["trades"], a)
            self.assertTrue(ro["equity"].equals(rn["equity"]), a)
            self.assertEqual(self.old.metrics(ro), weekly.metrics(rn), a)

    def test_giri_d_ingresso_e_d_uscita(self):
        """Giri riprodotti nei giorni di segnale, ingresso, uscita e successivo di ogni operazione: valutazione, stop orario, esito
        all'uscita e stato degli avvisi identici; cambia solo il messaggio in più del giorno d'ingresso (D3)."""
        tolti = 0
        for a, f in self.F.items():
            giorni = set()
            for t in weekly.evaluate(f, asset=a)["history"]["trades"]:
                for k in ("signal", "entry", "exit"):
                    if t.get(k):
                        d = pd.Timestamp(t[k])
                        giorni.update((d, d + pd.Timedelta(days=1)))
            giorni = sorted(d for d in giorni if f.index[60] <= d <= f.index[-1] and d >= pd.Timestamp(weekly.START))
            r = confronta(self.old, weekly, f, a, giorni, test=self)
            self.assertGreater(r["giri"], 40)
            tolti += len(r["tolti"])
        self.assertGreater(tolti, 0, "D3: nessun giorno d'ingresso con il doppio messaggio trovato")


def _cur(**k) -> dict:
    base = {"asset": "BTC", "status": "aperto", "side": "long", "signal_date": "2026-11-15", "entry": "2026-11-16",
            "entry_px": 100000.0, "price": 101000.0, "trail": 92000.0, "stop0": 90500.0, "pnl_pct": 0.5, "capital": 30000.0,
            "qty": 0.2, "notional": 20000.0, "market": "spot", "expo": 0.67, "ema21": 95000.0, "date": "2026-11-16",
            "week": "2026-11-16", "move_pct": 1.0, "history": {"trades": []}}
    base.update(k)
    return base


def _trade(**k) -> dict:
    t = {"signal": "2026-11-15", "entry": "2026-11-16", "entry_px": 100000.0, "side": "long", "reason": "open", "exit": None,
         "exit_px": None, "pnl_pct": None, "move_pct": None, "market": "spot", "expo": 0.67}
    t.update(k)
    return t


class TestD1Salute(unittest.TestCase):
    def test_prezzi_e_metriche_con_una_fonte_indietro(self):
        m = weekly.format_heartbeat(_cur(), "2026-12-04", "05/12 07:02 UTC", ["fonte x non disponibile"], "2026-12-05",
                                    behind=["metriche fino al 03/12"])
        self.assertIn("Prezzi fino al 04/12 · metriche fino al 03/12 · ultimo giro 05/12 07:02 UTC", m)
        self.assertNotIn("Dati fino al", m)

    def test_senza_fonti_indietro_resta_dati_fino_al(self):
        m = weekly.format_heartbeat(_cur(), "2026-12-04", "05/12 07:02 UTC", ["x"], "2026-12-05")
        self.assertIn("Dati fino al 04/12 · ultimo giro", m)

    def test_il_giro_passa_la_data_dei_prezzi(self):
        """cli.heartbeat: con i prezzi al 04/12 e le metriche al 03/12 il messaggio dice le due date, non il minimo."""
        from radar import cli
        out = []
        ok = cli.heartbeat(_cur(), {}, pd.Timestamp("2026-12-05 07:10"), "2026-12-03", ["W3.2 ETH non calcolato"],
                           send=lambda t: out.append(t) or True, price_until="2026-12-04", behind=["metriche fino al 03/12"])
        self.assertTrue(ok)
        self.assertIn("Prezzi fino al 04/12 · metriche fino al 03/12", out[0])


class TestD2Pari(unittest.TestCase):
    def _msg(self, pnl):
        t = _trade(reason="trail", exit="2026-11-20", exit_px=100100.0, pnl_pct=pnl, move_pct=0.1)
        return weekly.format_event({"type": "w_exit", "trade": t, "w": _cur(status="nessuno", side=None)})

    def test_zero_e_in_pari(self):
        for pnl in (0.0, 0.004, -0.004):
            h = self._msg(pnl).split("\n")[0]
            self.assertIn("LONG chiuso in pari", h, pnl)
            self.assertNotIn("perdita", h)
            self.assertNotIn("profitto", h)
            self.assertNotIn("🛑", h)

    def test_un_centesimo_resta_profitto_o_perdita(self):
        self.assertIn("chiuso in profitto: +0,01%", self._msg(0.01))
        self.assertIn("chiuso in perdita: −0,01%", self._msg(-0.01))


class TestD3UnSoloMessaggio(unittest.TestCase):
    def _giro(self, mod, trail=92000.0):
        st = {"notified": ["2026-11-15"], "exit_announced": [], "exit_done": [], "entered": [], "pending_signal": "2026-11-15",
              "trail_notified": 90000.0, "trail_sig": "2026-11-15", "side": "long", "status": "segnale"}
        cur = _cur(trail=trail, history={"trades": [_trade()]})
        return mod.pending_events(cur, st), cur

    def test_ingresso_senza_secondo_messaggio(self):
        (ev, _), cur = self._giro(weekly)
        self.assertEqual([e["type"] for e in ev], ["w_entry"])
        self.assertIn("Uscita automatica: <b>$92.000</b>", weekly.format_event(ev[0]))

    def test_il_livello_dell_ingresso_resta_quello_comunicato(self):
        """Lo stato dopo l'invio è lo stesso di prima (ingresso + spostamento): l'ultimo livello comunicato è quello dell'ingresso."""
        (ev, st), cur = self._giro(weekly)
        for e in ev:
            weekly.apply_marks(st, e)
        self.assertEqual((st["trail_notified"], st["trail_sig"]), (92000.0, "2026-11-15"))
        self.assertEqual(weekly.told_level(st, cur), 92000.0)

    def test_livello_non_migliorato_abbastanza_stato_invariato(self):
        """Sotto il passo dello 0,5% non partiva e non parte nulla, e il livello comunicato resta quello del segnale."""
        (ev, st), cur = self._giro(weekly, trail=90100.0)
        self.assertEqual([e["type"] for e in ev], ["w_entry"])
        for e in ev:
            weekly.apply_marks(st, e)
        self.assertEqual(st["trail_notified"], 90000.0)

    def test_dal_giorno_dopo_lo_spostamento_parte(self):
        (ev, st), cur = self._giro(weekly)
        for e in ev:
            weekly.apply_marks(st, e)
        cur2 = _cur(trail=94000.0, date="2026-11-17", history={"trades": [_trade()]})
        ev2, _ = weekly.pending_events(cur2, st)
        self.assertEqual([e["type"] for e in ev2], ["w_trail"])
        self.assertEqual(ev2[0]["old"], 92000.0)


class TestD4EthNelRiepilogo(unittest.TestCase):
    def test_eth_non_calcolato_ha_la_sua_riga(self):
        m = tg.today_brief({"weekly": _cur()}, "2026-12-05", "⚠️ 1 problema tecnico: W3.2 ETH non calcolato")
        righe = m.split("\n")
        self.assertIn("⚪ <b>ETH</b>: non calcolato in questo giro", righe)
        self.assertLess(righe.index("⚪ <b>ETH</b>: non calcolato in questo giro"), next(i for i, x in enumerate(righe) if "blockquote" in x))

    def test_eth_calcolato_niente_riga_in_piu(self):
        m = tg.today_brief({"weekly": _cur(), "weekly_eth": _cur(asset="ETH", status="nessuno", side=None, price=3000.0)}, "2026-12-05")
        self.assertNotIn("non calcolato", m)
        self.assertIn("<b>ETH</b>: nessuna posizione", m)


class TestD5StessoArrotondamento(unittest.TestCase):
    def test_riepilogo_ed_evento_dicono_gli_stessi_dollari(self):
        """29,61% su 30.000 $: l'evento dice +$8.883 (capitale per la percentuale mostrata); la pre-analisi porta 8.884 (dalla
        percentuale non arrotondata). Il riepilogo deve dire la stessa cifra dell'evento."""
        w = _cur(pnl_pct=29.61, capital=30000.0, price=130000.0, trail=120000.0)
        pb = {"side": "long", "entry_px": 100000.0, "entry_date": "2026-11-16", "pnl_pct": 29.61, "pnl_usd": 8884.0,
              "capital_usd": 30000.0, "price": 130000.0, "stop": 120000.0}
        brief = tg.today_brief({"weekly": w, "weekly_eth": _cur(asset="ETH", status="nessuno")}, "2026-12-05")
        brief_pv = tg.today_brief({"weekly": w, "preview": {"position_block": pb}, "weekly_eth": _cur(asset="ETH", status="nessuno")},
                                  "2026-12-05")
        ev = weekly.format_event({"type": "w_trail", "w": w, "old": 118000.0})
        self.assertIn("+$8.883", ev)
        self.assertIn("+$8.883", brief)
        self.assertIn("+$8.883", brief_pv)
        self.assertNotIn("8.884", brief_pv)


if __name__ == "__main__":
    unittest.main()
