"""ETH nel monitor Breve (09/12/2026): fotografia on-chain ETH (radar/liqsnap), funding orario ETH (radar/data), registro
dell'OI orario data/oi_1h.csv e letture in radar/breve. Dati sintetici, niente rete, tutto in cartelle temporanee."""
import csv
import gzip
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from radar import breve, liqsnap
from radar import data as D

NOW = pd.Timestamp("2026-12-09 18:20")
BTC_MID, ETH_MID = 90000.0, 3000.0


def _rows_gz(p: Path) -> list[dict]:
    return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))


class _FakeHL:
    """Sostituto di liqsnap._HL: metaAndAssetCtxs e clearinghouseState sintetici (BTC + ETH nello stesso conto)."""
    calls: list = []

    def __init__(self, session=None, per_s=7.0, deadline=None, eth=True):
        self.n429, self.stop, self.deadline = 0, False, deadline
        self.eth = eth

    def post(self, body):
        if body.get("type") == "metaAndAssetCtxs":
            uni = [{"name": "BTC"}] + ([{"name": "ETH"}] if self.eth else [])
            ctx = [{"midPx": str(BTC_MID), "openInterest": "1000"}] + ([{"midPx": str(ETH_MID), "openInterest": "50000"}] if self.eth else [])
            return [{"universe": uni}, ctx]
        return None

    def states(self, addrs):
        _FakeHL.calls.append(list(addrs))
        t = time.time() * 1000
        out = {}
        for i, a in enumerate(addrs):
            out[a] = {"time": t, "assetPositions": [
                {"position": {"coin": "BTC", "szi": str(-(i + 1) * 20), "entryPx": "88000", "liquidationPx": str(BTC_MID * 1.03)}},
                {"position": {"coin": "ETH", "szi": str((i + 1) * 1000), "entryPx": "3100", "liquidationPx": str(ETH_MID * 0.95)}}]}
        return out, 0


def _fake_lt(eth_ok=True):
    def lt_get(s, path, params, last=None):
        if path == "orderBookDetails":
            sym = "BTC" if params["market_id"] == 1 else "ETH"
            if sym == "ETH" and not eth_ok:
                raise ConnectionError("Lighter ETH giù")
            return {"order_book_details": [{"symbol": sym, "open_interest": "100"}]}
        if path == "account":
            return {"accounts": [{"index": 9, "positions": [
                {"symbol": "BTC", "sign": 1, "position": "30", "avg_entry_price": "91000", "liquidation_price": str(BTC_MID * 0.97),
                 "initial_margin_fraction": "10"},
                {"symbol": "ETH", "sign": -1, "position": "2000", "avg_entry_price": "2900", "liquidation_price": str(ETH_MID * 1.06),
                 "initial_margin_fraction": "10"}]}]}
        raise AssertionError(path)
    return lt_get


class TestLiqsnapEth(unittest.TestCase):
    def _record(self, root, eth=True, eth_lt_ok=True, extra_patches=()):
        _FakeHL.calls = []
        hl_cls = lambda **k: _FakeHL(eth=eth, **k)   # noqa: E731
        with mock.patch.object(liqsnap, "_HL", hl_cls), mock.patch.object(liqsnap, "_lt_get", _fake_lt(eth_lt_ok)), \
                mock.patch.object(liqsnap, "lighter_accounts", lambda d, s: ["0xl1"]), \
                mock.patch.object(liqsnap, "rotation", lambda addrs, hour, slots=6: list(addrs)):
            ps = [mock.patch.object(liqsnap, n, v) for n, v in extra_patches]
            for p in ps:
                p.start()
            try:
                return liqsnap.record(root, None, ["0xa", "0xb"], None, prio=["0xa", "0xb"], chain=True)
            finally:
                for p in ps:
                    p.stop()

    def test_eth_file_separati_e_btc_invariato(self):
        with tempfile.TemporaryDirectory() as root:
            out = self._record(root)
            d = Path(root) / "liqsnap"
            m = out["ts"][:7]
            names = sorted(p.name for p in d.iterdir())
            for n in (f"hl_{m}.csv.gz", f"lighter_{m}.csv.gz", f"hl_eth_{m}.csv.gz", f"lighter_eth_{m}.csv.gz",
                      f"coverage_{m}.csv", f"coverage_eth_{m}.csv", "hl_eth_state.json", "lighter_eth_state.json"):
                self.assertIn(n, names)
            # BTC: solo prezzo BTC e solo le posizioni BTC (60 BTC short a +3%)
            btc = _rows_gz(d / f"hl_{m}.csv.gz")
            self.assertTrue(all(float(r["mid"]) == BTC_MID for r in btc))
            self.assertAlmostEqual(sum(float(r["short_usd"]) for r in btc), 60 * BTC_MID, delta=2)
            self.assertEqual(sum(float(r["long_usd"]) for r in btc), 0)
            # ETH: 3000 ETH long a −5% su Hyperliquid, 2000 short a +6% su Lighter
            eth = _rows_gz(d / f"hl_eth_{m}.csv.gz")
            self.assertTrue(all(float(r["mid"]) == ETH_MID for r in eth))
            self.assertAlmostEqual(sum(float(r["long_usd"]) for r in eth), 3000 * ETH_MID, delta=2)
            self.assertEqual([int(r["k"]) for r in eth], [-20])
            lt = _rows_gz(d / f"lighter_eth_{m}.csv.gz")
            self.assertAlmostEqual(sum(float(r["short_usd"]) for r in lt), 2000 * ETH_MID, delta=2)
            # copertura: BTC solo hl/lighter, ETH nel file a parte
            self.assertEqual({r["ex"] for r in csv.DictReader(open(d / f"coverage_{m}.csv"))}, {"hl", "lighter"})
            self.assertEqual({r["ex"] for r in csv.DictReader(open(d / f"coverage_eth_{m}.csv"))}, {"hl_eth", "lighter_eth"})
            # nessuna lettura Hyperliquid in più per ETH: stessi conti già letti per BTC
            self.assertEqual(_FakeHL.calls, [["0xa", "0xb"]])
            self.assertTrue(out["eth"]["hl"]["recorded"])
            self.assertTrue(out["hl"]["recorded"])
            self.assertEqual(out["mid"], BTC_MID)
            # stato ETH leggibile da breve.hl_livelli
            st = json.loads((d / "hl_eth_state.json").read_text())
            lv = breve.hl_livelli(st, ETH_MID, time.time())
            self.assertAlmostEqual(lv["sotto"]["price"], ETH_MID * 0.95, delta=ETH_MID * 0.005)
            # BTC chiusa nell'ora, ETH non ancora: il giro dopo nella stessa ora non riscrive BTC
            self.assertTrue(liqsnap.done_this_hour(d, out["ts"][:13]))

    def test_fonte_eth_giu_btc_salvato(self):
        def rotto(*a, **k):
            raise RuntimeError("ETH giù")
        with tempfile.TemporaryDirectory() as root:
            out = self._record(root, extra_patches=[("run_hl_eth", rotto), ("run_lighter_eth", rotto)])
            d = Path(root) / "liqsnap"
            m = out["ts"][:7]
            self.assertTrue((d / f"hl_{m}.csv.gz").exists())
            self.assertTrue((d / f"lighter_{m}.csv.gz").exists())
            self.assertTrue(out["hl"]["recorded"] and out["lighter"]["recorded"])
            self.assertFalse(any(p.name.startswith(("hl_eth", "lighter_eth", "coverage_eth")) for p in d.iterdir()))
            self.assertFalse(out["eth"]["hl"]["ok"])

    def test_prezzo_eth_assente_btc_salvato(self):
        with tempfile.TemporaryDirectory() as root:
            out = self._record(root, eth=False)
            d = Path(root) / "liqsnap"
            self.assertTrue(out["hl"]["recorded"])
            self.assertNotIn("eth", out)
            self.assertFalse(any("eth" in p.name for p in d.iterdir()))   # nessun dato ETH inventato senza prezzo

    def test_oi_lighter_eth_giu_fotografia_eth_comunque(self):
        with tempfile.TemporaryDirectory() as root:
            out = self._record(root, eth_lt_ok=False)
            self.assertTrue(out["eth"]["lighter"]["recorded"])
            self.assertIsNone(out["eth"]["lighter"]["coverage"]["oi_usd"])

    def test_caldi_eth_riletti(self):
        """Conti con ETH grande vicino al prezzo nello stato ETH ma non letti per BTC: una lettura in più, con lo stesso limitatore."""
        with tempfile.TemporaryDirectory() as root:
            d = Path(root) / "liqsnap"
            d.mkdir()
            now = time.time()
            p = {"ex": "hl", "acct": "0xz", "side": "long", "btc": 5000, "entry": 3100, "liq": ETH_MID * 0.9, "lev": 5, "ts": now}
            (d / "hl_eth_state.json").write_text(json.dumps({"acc": {"0xz": {"t": now, "p": [p]}}}))
            self._record(root)
            self.assertEqual(_FakeHL.calls, [["0xa", "0xb"], ["0xz"]])


class TestFundingLiveEth(unittest.TestCase):
    ROWS = [{"market": "Binance (Futures)", "symbol": "BTCUSDT", "funding_rate": 0.005},
            {"market": "Bybit (Futures)", "symbol": "BTCUSDT", "funding_rate": 0.007},
            {"market": "Binance (Futures)", "symbol": "ETHUSDT", "funding_rate": -0.002},
            {"market": "Bybit (Futures)", "symbol": "ETHUSDT", "funding_rate": 0.001}]

    def _run(self, rows, **kw):
        resp = mock.Mock(); resp.json.return_value = rows
        with mock.patch.object(D, "_get", return_value=resp), \
                mock.patch("pandas.Timestamp.utcnow", return_value=pd.Timestamp("2026-12-09 17:30", tz="UTC")):
            return D.record_live_funding("BTC", **kw)

    def test_eth_in_file_a_parte(self):
        with tempfile.TemporaryDirectory() as t:
            b, e = Path(t) / "fl.csv", Path(t) / "fl_eth.csv"
            r = self._run(self.ROWS, path=b, eth_path=e)
            self.assertAlmostEqual(r["binance"], 0.00005)
            self.assertEqual(set(pd.read_csv(b)["asset"]), {"BTC"})              # file BTC invariato nel formato e nel contenuto
            x = pd.read_csv(e)
            self.assertEqual(list(x.columns), ["time", "asset", "binance", "bybit"])
            self.assertEqual(list(x["asset"]), ["ETH"])
            self.assertAlmostEqual(x["binance"].iloc[0], -0.00002)
            self.assertTrue(D.live_funding_8h("ETH", path=b).empty)              # funding provvisorio W3.2 di ETH non cambia

    def test_percorso_esplicito_senza_eth(self):
        with tempfile.TemporaryDirectory() as t:
            self._run(self.ROWS, path=Path(t) / "fl.csv")
            self.assertEqual(sorted(p.name for p in Path(t).iterdir()), ["fl.csv"])   # i test non toccano data/

    def test_eth_rotto_btc_salvato(self):
        rows = self.ROWS[:2] + [{"market": "Binance (Futures)", "symbol": "ETHUSDT", "funding_rate": 9.0}]   # 9%/8h: fuori scala
        with tempfile.TemporaryDirectory() as t:
            b, e = Path(t) / "fl.csv", Path(t) / "fl_eth.csv"
            self.assertIsNotNone(self._run(rows, path=b, eth_path=e))
            self.assertTrue(b.exists())
            self.assertFalse(e.exists())
            rows2 = self.ROWS[:2] + [{"market": "Binance (Futures)", "symbol": "ETHUSDT", "funding_rate": "abc"}]
            self.assertIsNotNone(self._run(rows2, path=b, eth_path=e))
            self.assertEqual(len(pd.read_csv(b)), 2)
            self.assertFalse(e.exists())


def _okx_rows(end, n, base=100.0):
    idx = pd.date_range(end=end, periods=n, freq="h")
    return [[str(int(t.timestamp() * 1000)), "0", str(base + i), "0"] for i, t in enumerate(idx)][::-1]


class _Resp:
    def __init__(self, j):
        self.j = j

    def raise_for_status(self):
        pass

    def json(self):
        return self.j


class TestOIFile(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def _get(self, ok=True):
        def get(url, params=None, timeout=None):
            self.calls.append((url, dict(params or {})))
            if not ok:
                raise ConnectionError("OKX giù")
            return _Resp({"data": _okx_rows(NOW.floor("h"), int(params["limit"]))})
        return get

    def _file(self, d, end, n, asset="BTC"):
        idx = pd.date_range(end=end, periods=n, freq="h")
        pd.DataFrame({"time": idx.strftime("%Y-%m-%d %H:%M"), "asset": asset, "oi": np.arange(n) + 100.0}).to_csv(
            Path(d) / "oi_1h.csv", index=False)

    def test_file_vuoto_una_chiamata_e_registro(self):
        with tempfile.TemporaryDirectory() as d:
            s, fonte = breve.oi_serie("BTC", NOW, self._get(), Path(d))
            self.assertEqual((fonte, len(self.calls), self.calls[0][1]["limit"]), ("OKX", 1, 30))
            x = pd.read_csv(Path(d) / "oi_1h.csv")
            self.assertEqual((list(x.columns), len(x), set(x["asset"])), (["time", "asset", "oi"], 30, {"BTC"}))
            # secondo giro nella stessa ora: il file basta, nessuna chiamata
            s2, fonte2 = breve.oi_serie("BTC", NOW, self._get(), Path(d))
            self.assertEqual((fonte2, len(self.calls)), ("file", 1))
            self.assertEqual(breve.oi_var(s2, NOW), breve.oi_var(s, NOW))

    def test_ore_mancanti_solo_aggiunte(self):
        with tempfile.TemporaryDirectory() as d:
            self._file(d, NOW.floor("h") - pd.Timedelta(hours=2), 40)
            before = (Path(d) / "oi_1h.csv").read_bytes()
            breve.oi_serie("BTC", NOW, self._get(), Path(d))
            self.assertEqual(self.calls[0][1]["limit"], 6)                  # solo le ore mancanti (+ margine), non 30
            after = (Path(d) / "oi_1h.csv").read_bytes()
            self.assertTrue(after.startswith(before))                       # solo aggiunte in coda
            x = pd.read_csv(Path(d) / "oi_1h.csv", parse_dates=["time"])
            self.assertEqual(len(x), 42)
            self.assertFalse(x.duplicated(["time", "asset"]).any())

    def test_okx_giu_usa_il_file_solo_se_recente(self):
        with tempfile.TemporaryDirectory() as d:
            self._file(d, NOW.floor("h") - pd.Timedelta(hours=1), 30)
            s, fonte = breve.oi_serie("BTC", NOW, self._get(ok=False), Path(d))
            self.assertEqual(fonte, "file (OKX non disponibile)")
            self.assertIsNotNone(breve.oi_var(s, NOW)["var4h_pct"])
            self._file(d, NOW.floor("h") - pd.Timedelta(hours=6), 30)
            s, fonte = breve.oi_serie("BTC", NOW, self._get(ok=False), Path(d))
            self.assertEqual((s, fonte), (None, None))                      # file vecchio: nessun dato spacciato per attuale

    def test_taglio_60_giorni(self):
        with tempfile.TemporaryDirectory() as d:
            self._file(d, NOW.floor("h") - pd.Timedelta(hours=3), 61 * 24)
            breve.oi_serie("BTC", NOW, self._get(), Path(d))
            x = pd.read_csv(Path(d) / "oi_1h.csv", parse_dates=["time"])
            self.assertGreaterEqual(x["time"].min(), NOW - pd.Timedelta(days=breve.OI_TAGLIO_GIORNI))
            self.assertEqual(x["time"].max(), NOW.floor("h"))

    def test_giro_una_chiamata_per_asset_e_eth(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "liqsnap").mkdir()
            t = NOW.tz_localize("UTC").timestamp()
            pos = {"side": "long", "btc": 4000, "liq": 2850.0, "acct": "0xe", "ex": "hl", "ts": t}
            (d / "liqsnap" / "hl_eth_state.json").write_text(json.dumps({"last_hour": "2026-12-09T18", "acc": {"0xe": {"t": t, "p": [pos]}}}))
            pd.DataFrame({"time": ["2026-12-09 17:30"], "asset": ["ETH"], "binance": [-4e-5], "bybit": [1e-5]}).to_csv(
                d / "funding_live_eth.csv", index=False)
            pd.DataFrame({"time": ["2026-12-09 17:30"], "asset": ["BTC"], "binance": [2e-5], "bybit": [1e-5]}).to_csv(
                d / "funding_live.csv", index=False)
            idx = pd.date_range("2026-12-01", "2026-12-09 16:00", freq="8h")
            pd.DataFrame({"time": idx, "BTC": -1e-5, "ETH": 2e-5}).to_csv(d / "cz_funding_8h.csv", index=False)

            def get(url, params=None, timeout=None):
                if "okx" in url:
                    return self._get()(url, params, timeout)
                raise ConnectionError("rete finta")
            h = lambda a, n: (breve.pd.DataFrame({"open": 3000.0, "high": 3010.0, "low": 2990.0, "close": 3000.0},  # noqa: E731
                                                 index=pd.date_range(end=NOW.floor("h") - pd.Timedelta(hours=1), periods=200, freq="h")), "t")
            out = breve.giro(None, None, NOW, data_dir=d, get=get, hourly=h)
            okx = [c for c in self.calls if "okx" in c[0]]
            self.assertEqual(sorted(c[1]["instId"] for c in okx), ["BTC-USDT-SWAP", "ETH-USDT-SWAP"])   # una per asset
            e, b = out["asset"]["ETH"], out["asset"]["BTC"]
            self.assertEqual(e["funding"]["live"], -4e-5)
            self.assertEqual(b["funding"]["live"], 2e-5)
            self.assertIsNotNone(e["liq_hl"])
            self.assertAlmostEqual(e["liq_hl"]["sotto"]["price"], 2850, delta=15)
            self.assertIn("liq_hl", {l["tipo"] for l in e["livelli"]})
            self.assertNotIn("livelli Hyperliquid non disponibili", e["note"])
            self.assertIsNone(b["liq_hl"])                                   # BTC senza hl_state.json: None con nota, come prima
            self.assertIn("livelli Hyperliquid non disponibili", b["note"])
            self.assertEqual(e["oi"]["fonte"], "OKX")
            json.dumps(out, allow_nan=False)
            out2 = breve.giro(None, None, NOW, data_dir=d, get=get, hourly=h)   # secondo giro nella stessa ora: solo file
            self.assertEqual(len([c for c in self.calls if "okx" in c[0]]), 2)
            self.assertEqual(out2["asset"]["ETH"]["oi"]["fonte"], "file")

    def test_eth_senza_dati_none_con_nota(self):
        with tempfile.TemporaryDirectory() as d:
            out = breve.giro(None, None, NOW, data_dir=d, get=self._get(ok=False), hourly=lambda a, n: (None, None))
            e = out["asset"]["ETH"]
            self.assertIsNone(e["liq_hl"])
            self.assertIn("livelli Hyperliquid non disponibili", e["note"])
            self.assertIn("open interest non disponibile", e["note"])


if __name__ == "__main__":
    unittest.main()
