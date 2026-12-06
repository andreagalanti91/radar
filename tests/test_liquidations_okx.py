"""data/liquidations.csv deve contenere tutte le liquidazioni OKX raccolte, non solo l'ultima pagina da 100 del giro orario.

Prima della correzione radar/liquidations.collect scaricava una pagina sola: nelle ore attive restava ~26% dei dollari
rispetto agli eventi OKX paginati in data/liq_events. Il test riproduce il caso con dati finti e senza rete."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import liquidations as L


def _okx_detail(ts, side, px, sz):
    return {"ts": str(ts), "posSide": side, "bkPx": str(px), "sz": str(sz)}


class UnioneOkx(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ev = self.tmp / "liq_events"
        self.ev.mkdir()
        t0 = 1796083200000  # 2026-12-01 00:00 UTC circa
        # 300 eventi OKX nell'ora (come li salva liqsources, paginati) + 2 di altri exchange da ignorare
        rows = []
        for i in range(300):
            ts, px, sz = t0 + i * 1000, 60000 + i, 10 + i % 7
            rows.append(f"{ts},okx,{ts}-{px}-{sz},{'long' if i % 3 else 'short'},{px}.0,{round(sz * 0.01, 8)},{round(sz * 0.01 * px, 2)}")
        rows.append(f"{t0},gate,x1,long,60000.0,1.0,60000.0")
        rows.append(f"{t0},deribit,x2,short,60000.0,2.0,120000.0")
        (self.ev / "2026-12.csv").write_text("ts,exchange,id,side,price,btc,usd\n" + "\n".join(rows) + "\n")
        # il vecchio file: solo gli ultimi 100 (una pagina), con btc/usd in virgola mobile come li scriveva il vecchio codice
        last = range(200, 300)
        old = pd.DataFrame({"time": [pd.to_datetime(t0 + i * 1000, unit="ms") for i in last],
                            "liquidated": ["long" if i % 3 else "short" for i in last],
                            "btc": [(10 + i % 7) * 0.01 for i in last], "price": [60000.0 + i for i in last]})
        old["usd"] = old["btc"] * old["price"]
        self.path = self.tmp / "liquidations.csv"
        old.to_csv(self.path, index=False)
        self.page = [_okx_detail(t0 + i * 1000, "long" if i % 3 else "short", 60000 + i, 10 + i % 7) for i in range(299, 199, -1)]

    def _run(self, page=None):
        resp = mock.Mock()
        resp.raise_for_status = mock.Mock()
        resp.json = mock.Mock(return_value={"data": [{"details": self.page if page is None else page}]})
        with mock.patch.object(L, "DATA_DIR", self.tmp), \
             mock.patch("radar.liqsources.collect", return_value={}), \
             mock.patch.object(L.requests, "get", return_value=resp):
            return L.collect()

    def test_tutti_gli_eventi_okx_senza_doppioni(self):
        self._run()
        df = pd.read_csv(self.path, parse_dates=["time"])
        self.assertEqual(len(df), 300)  # prima: 100
        atteso = sum(round((10 + i % 7) * 0.01, 8) * (60000 + i) for i in range(300))
        self.assertAlmostEqual(df["usd"].sum(), atteso, delta=1.0)
        self.assertEqual(list(df.columns), ["time", "liquidated", "btc", "price", "usd"])
        self.assertTrue(df["time"].is_monotonic_increasing)

    def test_idempotente(self):
        self._run()
        a = self.path.read_text()
        self._run()
        self.assertEqual(a, self.path.read_text())

    def test_storia_vecchia_conservata(self):
        # righe del vecchio file non presenti in liq_events (prima di novembre) restano
        old = pd.read_csv(self.path)
        extra = pd.DataFrame({"time": ["2026-10-30 15:15:31.499"], "liquidated": ["short"], "btc": [0.0001],
                              "price": [77747.6], "usd": [7.77476]})
        pd.concat([extra, old]).to_csv(self.path, index=False)
        self._run()
        df = pd.read_csv(self.path)
        self.assertEqual(len(df), 301)
        self.assertEqual(str(df["time"].iloc[0])[:19], "2026-10-30 15:15:31")

    def test_rest_fuori_uso_non_perde_nulla(self):
        resp_err = mock.Mock(side_effect=Exception("403"))
        with mock.patch.object(L, "DATA_DIR", self.tmp), \
             mock.patch("radar.liqsources.collect", return_value={}), \
             mock.patch.object(L.requests, "get", resp_err):
            L.collect()
        self.assertEqual(len(pd.read_csv(self.path)), 300)


class LoadSenzaDoppioni(unittest.TestCase):
    """Righe ripetute in data/liq_events (merge di git) non vanno contate due volte da liqsources.load."""
    def test_doppioni_scartati(self):
        from radar import liqsources
        d = Path(tempfile.mkdtemp())
        rows = ["1795313805216,okx,1795313805216-59965.3-3.15,long,59965.3,0.0315,1888.91",
                "1795313809767,gate,g1,short,59963.8,0.0134,803.51"]
        (d / "2026-11.csv").write_text("ts,exchange,id,side,price,btc,usd\n" + "\n".join(rows + rows) + "\n")
        ev = liqsources.load(2, d)
        self.assertEqual(len(ev), 2)
        self.assertAlmostEqual(sum(e["usd"] for e in ev), 1888.91 + 803.51, places=2)


if __name__ == "__main__":
    unittest.main()
