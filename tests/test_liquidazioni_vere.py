"""Correzioni del 25/12/2026 sui dati delle liquidazioni: ora vera della lettura on-chain e rilettura in diretta (radar/liqsnap.view),
open interest vero di Binance per le ore di oggi (radar/liqmap.complete_oi), eventi OKX persi fra le pagine (radar/liqsources)."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from radar import coinalyze, liqmap, liqsnap, liqsources, livelli

ROOT = Path(__file__).resolve().parents[1]


def pos(side, liq, btc, acct, ex="hl", ts=0):
    return {"ex": ex, "acct": acct, "side": side, "btc": btc, "entry": 70000.0, "liq": liq, "lev": 10, "ts": ts}


def stato_hl(szi, liq, t=None):
    ps = [] if not szi else [{"position": {"coin": "BTC", "szi": str(szi), "entryPx": "70000", "liquidationPx": str(liq), "leverage": {"value": 10}}}]
    return {"time": int((t or time.time()) * 1000), "assetPositions": ps}


class TestOnChain(unittest.TestCase):
    def giro(self, acc, risposte, base=None, live=True):
        """view() con uno stato Hyperliquid salvato e risposte in diretta finte {conto: clearinghouseState}; ritorna (out, chiesti)."""
        chiesti = []

        class HL:
            def __init__(s, deadline=None): pass

            def states(s, addrs):
                chiesti.extend(addrs)
                ok = {a: risposte[a] for a in addrs if risposte.get(a)}
                return ok, len(addrs) - len(ok)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(liqsnap, "_HL", HL), mock.patch("builtins.print"):
            f = Path(d) / "hl_state.json"
            f.write_text(json.dumps({"mid": 70000.0, "last_hour": "x", "chain_at": int(time.time() - 2700), "acc": acc}))
            prima = f.read_bytes()
            out = liqsnap.view(Path(d), 70000.0, base, live=live)
            self.assertEqual(f.read_bytes(), prima)          # la catena resta l'unico scrittore
            self.assertEqual([p.name for p in Path(d).iterdir()], ["hl_state.json"])
        return out, chiesti

    def test_ora_vera_della_lettura(self):
        """Difetto 1: "ts" è l'ora del giro; l'ora dichiarata dev'essere quella della lettura più vecchia che forma i livelli."""
        t = time.time() - 2700
        out, _ = self.giro({"0xa": {"t": t, "p": [pos("long", 63000, 100, "0xa")]}}, {}, live=False)
        self.assertEqual(out["letto_da"], liqsnap._utc(t))
        self.assertNotEqual(out["letto_da"], out["ts"])
        rows, fonti, _ = livelli.liq_inputs({"liqmap": {"price": 70000.0, "ts": "2026-12-25 08:04:00", "onchain": out}})
        self.assertEqual(fonti[0]["agg"], liqsnap._utc(t))

    def test_rilettura_in_diretta(self):
        """Difetto 2: posizione chiusa dopo la fotografia → sparisce; ridotta → importo nuovo; ora = adesso."""
        t = time.time() - 6000
        acc = {"0xa": {"t": t, "p": [pos("long", 63000, 100, "0xa")]}, "0xb": {"t": t, "p": [pos("short", 77000, 200, "0xb")]},
               "0xc": {"t": t, "p": [pos("long", 20000, 500, "0xc")]}}
        out, chiesti = self.giro(acc, {"0xa": stato_hl(0, 0), "0xb": stato_hl(-150, 76000)})
        self.assertEqual(sorted(chiesti), ["0xa", "0xb"])    # il conto lontano dal prezzo non serve
        self.assertEqual(out["below"], [])
        self.assertAlmostEqual(out["above"][0]["usd"], 150 * 70000, delta=1)
        self.assertAlmostEqual(out["above"][0]["price"], 76000, delta=100)
        self.assertLess(time.time() - pd.Timestamp(out["letto_da"], tz="UTC").timestamp(), 121)

    def test_dato_vecchio_non_verificato_non_si_mostra(self):
        ora = time.time()
        acc = {"0xa": {"t": ora - 3 * 3600, "p": [pos("long", 63000, 100, "0xa")]}, "0xb": {"t": ora - 3000, "p": [pos("short", 77000, 100, "0xb")]}}
        out, _ = self.giro(acc, {})                          # Hyperliquid non risponde
        self.assertEqual(out["below"], [])                   # 3 ore: escluso
        self.assertEqual(len(out["above"]), 1)               # 50 minuti: resta, con la sua ora
        self.assertEqual(out["letto_da"], liqsnap._utc(ora - 3000))
        self.assertEqual(out["hl"]["esclusi_vecchi"], 1)

    def test_conti_gia_letti_dal_giro(self):
        acc = {"0xa": {"t": time.time() - 3000, "p": [pos("long", 63000, 100, "0xa")]}}
        out, chiesti = self.giro(acc, {}, base={"0xA": stato_hl(80, 62000)})
        self.assertEqual(chiesti, [])
        self.assertAlmostEqual(out["below"][0]["usd"], 80 * 70000, delta=1)

    def test_lighter_riletto(self):
        r = {"accounts": [{"index": 7, "positions": [{"symbol": "BTC", "sign": -1, "position": "60", "liquidation_price": "76000"}]}]}
        with mock.patch.object(liqsnap, "_lt_get", side_effect=[r, OSError("giù"), None]):
            f = liqsnap.reread("lighter", ["x", "y", "z"], time.monotonic() + 9)
        self.assertEqual(list(f), ["x"]); self.assertEqual(f["x"][0]["btc"], 60)


class TestOpenInterest(unittest.TestCase):
    def setUp(self):
        t = pd.date_range("2026-12-20", periods=80, freq="h")
        self.vero = pd.Series(1000 + 40 * np.sin(np.arange(80) / 3), index=t)
        self.b = pd.DataFrame({"high": 101.0, "low": 99.0, "close": 100.0, "oi_usd": self.vero.where(np.arange(80) < 70)}, index=t)
        self.okx = pd.DataFrame({"oi_usd": np.linspace(300, 400, 80)}, index=t)      # OKX va da un'altra parte

    def test_dato_vero_al_posto_della_stima(self):
        h, i = liqmap.complete_oi(self.b, self.vero * 1.004, self.okx)
        self.assertEqual((i["cz_h"], i["extended_h"], i["oi_until"]), (10, 0, str(self.b.index[-1])))
        self.assertTrue(np.allclose(h["oi_usd"], self.vero))                           # nessun salto alla giunzione
        vecchio, _ = liqmap.extend_oi(self.b, self.okx)                                # com'era prima
        self.assertGreater(abs(vecchio["oi_usd"].iloc[-1] / self.vero.iloc[-1] - 1), 0.03)

    def test_ultima_ora_mancante_resta_dichiarata(self):
        _, i = liqmap.complete_oi(self.b, self.vero.iloc[:79], self.okx)
        self.assertEqual((i["cz_h"], i["extended_h"], i["oi_until"]), (9, 1, str(self.b.index[78])))

    def test_dato_sbagliato_rifiutato(self):
        for cz in (None, self.vero * 1.2, self.vero.iloc[60:], self.vero * np.linspace(0.97, 1.03, 80)):
            h, i = liqmap.complete_oi(self.b, cz, self.okx)
            self.assertEqual((i["cz_h"], i["extended_h"]), (0, 10)); self.assertNotEqual(i["cz"], "ok")
            self.assertEqual(i["oi_until"], str(self.b.index[69]))

    def test_coinalyze_solo_ore_chiuse(self):
        now = pd.Timestamp("2026-12-25 08:04")
        hist = [{"t": int(pd.Timestamp(f"2026-12-25 0{h}:00").timestamp()), "o": 1, "h": 1, "l": 1, "c": 5e9 + h} for h in (6, 7, 8)]
        with mock.patch.object(coinalyze, "_get", return_value=[{"symbol": "BTCUSDT_PERP.A", "history": hist}]) as g:
            s = coinalyze.oi_hourly(now=now, key="k")
        self.assertEqual(list(s.index.hour), [6, 7]); self.assertEqual(s.iloc[-1], 5e9 + 7)
        self.assertEqual(g.call_args[0][1]["interval"], "1hour")
        with mock.patch.dict("os.environ", {"COINALYZE_API_KEY": ""}):
            self.assertIsNone(coinalyze.oi_hourly())

    def test_ore_ricostruite_dichiarate(self):
        lm = {"price": 100.0, "ts": "2026-12-25 08:04:00", "below": [{"price": 95, "usd": 1e8, "sig": True}]}
        for n in (0, 8):
            f = livelli.liq_inputs({"liqmap": {**lm, "as_of": {"binance": {"estimated_h": n}}}})[1][0]
            self.assertEqual(f.get("ricostruite_h"), n or None)


class TestEventiOkx(unittest.TestCase):
    def test_rilegge_le_ore_prima(self):
        """L'API salta eventi in ogni pagina: un giro che si ferma all'ultimo evento salvato non li ritrova più."""
        t0 = 1_798_000_000_000
        ev = [t0 - i * 60_000 for i in range(600)]            # un evento al minuto

        def get(url, p):
            pag = [t for t in ev if t < p.get("after", t0 + 1)][:100]
            return {"data": [{"details": [{"ts": str(t), "bkPx": "50000", "sz": "1", "posSide": "long", "side": "sell"} for t in pag]}]}
        with mock.patch.object(liqsources, "_get", side_effect=get):
            out = liqsources.fetch_okx(t0 - 30 * 60_000)
        self.assertLessEqual(min(e["ts"] for e in out), t0 - 150 * 60_000)
        self.assertGreater(min(e["ts"] for e in out), t0 - 260 * 60_000)   # ma non all'infinito


class TestPagina(unittest.TestCase):
    def test_ora_italiana_e_testi(self):
        t = (ROOT / "radar/dashboard_template.html").read_text()
        self.assertIn("lettura del", t); self.assertIn("di Binance ricostruite da OKX", t)
        self.assertIn("romeT(d,", t[t.index("const fAgg"):t.index("const fAgg") + 500])


if __name__ == "__main__":
    unittest.main()
