"""Pagina Scanner (radar/scanner.py): TRX sulla carta con il cancello di BTC e scanner settimanale di W3.2. Niente rete: serie
sintetiche servite da una rete finta (stessi formati di data-api.binance.vision, data.binance.vision e OKX) e i file dello studio
w32_asset2 già nel repository (estratto reale). Coperti: stato W3.2 e cancello, riproduzione di Q4 su TRX (87.198 $), registro in
avanti, degrado su errore di rete, ricalcolo solo a settimana nuova, pagina e menu della dashboard."""
import io
import json
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd

from radar import scanner as SC
from radar import weekly as W

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "research" / "w32_asset2" / "crypto" / "data"
UTC = timezone.utc


def serie(n=1100, end="2026-11-22", drift=1.0, seed=1, p0=10.0):
    """Spot sintetico giornaliero: trend accelerato (MACD che sale) con poco rumore; taker buy che cresce (flusso perp positivo)
    se drift > 0, che cala se drift < 0."""
    idx = pd.date_range(end=end, periods=n, freq="D")
    t = np.arange(n) / n
    rng = np.random.default_rng(seed)
    lp = np.log(p0) + drift * (0.4 * t + 1.6 * t ** 2) + rng.normal(0, 0.004, n).cumsum() * 0.2
    c = np.exp(lp)
    o = np.r_[c[0], c[:-1]]
    h, lo = np.maximum(o, c) * 1.01, np.minimum(o, c) * 0.99
    vol = np.full(n, 1000.0)
    share = 0.5 + 0.08 * drift * t + rng.normal(0, 0.003, n)
    return pd.DataFrame({"open": o, "high": h, "low": lo, "close": c, "volume": vol, "tbv": vol * share}, index=idx)


def zip_csv(text: str) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", text)
    return b.getvalue()


def kl_rows(df):
    ms = df.index.as_unit("ms").astype("int64")
    return [[int(m), str(r.open), str(r.high), str(r.low), str(r.close), str(r.volume), int(m) + 86399999, "0", 1, str(r.tbv), "0", "0"]
            for m, r in zip(ms, df.itertuples())]


class FakeNet:
    """Rete finta: risponde come le fonti vere a partire da tabelle {simbolo: df} (spot, perp con prezzi grezzi, funding)."""

    def __init__(self, spot, perp, fund, fail=False):
        self.spot, self.perp, self.fund, self.fail, self.calls = spot, perp, fund, fail, []

    def __call__(self, url, params=None):
        self.calls.append(url)
        if self.fail:
            raise ConnectionError("rete giù")
        path = urlparse(url).path
        if url == SC.SPOT_API:
            df = self.spot.get(params["symbol"])
            if df is None:
                return json.dumps([]).encode()
            df = df[df.index >= pd.Timestamp(params["startTime"], unit="ms")].iloc[: params["limit"]]
            return json.dumps(kl_rows(df)).encode()
        if url == SC.OKX_FUND or url == SC.BITGET_FUND:
            return json.dumps({"code": "0", "data": []}).encode()
        name = path.rsplit("/", 1)[-1][:-4]
        if "/klines/" in path:
            sym, _, per = name.split("-", 2)
            df = self.perp.get(sym)
            if df is None:
                return None
            x = df[df.index.strftime("%Y-%m-%d" if "/daily/" in path else "%Y-%m") == per]
            if not len(x):
                return None
            head = "open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore\n"
            return zip_csv(head + "\n".join(",".join(map(str, r)) for r in kl_rows(x)))
        if "/fundingRate/" in path:
            sym, per = name.split("-fundingRate-")
            df = self.fund.get(sym)
            x = None if df is None else df[df.index.strftime("%Y-%m") == per]
            if x is None or not len(x):
                return None
            ms = x.index.as_unit("ms").astype("int64")
            return zip_csv("calc_time,funding_interval_hours,last_funding_rate\n" + "\n".join(f"{m},8,{v}" for m, v in zip(ms, x["funding"])))
        raise AssertionError(f"url inatteso {url}")


def universo_finto():
    return [{"ticker": "BTC", "nome": "Bitcoin", "classe": "valutabile", "spot": "BTCUSDT", "perp": "BTCUSDT", "div": 1, "okx": "BTC-USDT-SWAP",
             "bitget": "BTCUSDT", "scheda": {"q1": {"c": 5}, "q4": None}},
            {"ticker": "UPX", "nome": "Su", "classe": "valutabile", "spot": "UPXUSDT", "perp": "1000UPXUSDT", "div": 1000, "okx": None,
             "bitget": "UPXUSDT", "scheda": None},
            {"ticker": "DNX", "nome": "Giù", "classe": "breve", "spot": None, "perp": "DNXUSDT", "div": 1, "okx": "DNX-USDT-SWAP", "bitget": None,
             "scheda": None}]


def rete_finta(end="2026-11-29", fail=False):
    up, dn, btc = serie(end=end, drift=1.0, seed=2, p0=0.01), serie(end=end, drift=-1.0, seed=3, p0=50.0), serie(end=end, drift=1.0, seed=4, p0=20000)
    perp_up = up.copy()
    perp_up[["open", "high", "low", "close"]] *= 1000           # 1000UPXUSDT: prezzo grezzo × 1000
    fund = {s: pd.DataFrame({"funding": 0.0001}, index=x.index) for s, x in (("BTCUSDT", btc), ("1000UPXUSDT", up), ("DNXUSDT", dn))}
    return FakeNet({"BTCUSDT": btc, "UPXUSDT": up}, {"BTCUSDT": btc, "1000UPXUSDT": perp_up, "DNXUSDT": dn}, fund, fail), up, dn


def feats_finte(df):
    return SC.feats(df, df, pd.DataFrame({"funding": 0.0001}, index=df.index))


def seed_feats(t, fine="2026-11-24"):
    """Feature dai file dello studio con la storia dal 2019-09-01 (crypto/counts.py SINCE), come trx_giro."""
    xs = (SC._seed(t, k, SEED) for k in ("spot", "perp", "funding"))
    return SC.feats(*(x[x.index >= SC.TRX_SINCE] for x in xs), fine=date.fromisoformat(fine))


class TestDate(unittest.TestCase):
    def test_ultima_domenica(self):
        self.assertEqual(SC.ultima_domenica(datetime(2026, 11, 30, 0, 5, tzinfo=UTC)), date(2026, 11, 29))   # lunedì 00:05
        self.assertEqual(SC.ultima_domenica(datetime(2026, 11, 29, 23, 0, tzinfo=UTC)), date(2026, 11, 22))  # domenica non chiusa
        self.assertEqual(SC.ultima_domenica(datetime(2026, 11, 25, 12, 0, tzinfo=UTC)), date(2026, 11, 22))


class TestStatoW32(unittest.TestCase):
    def test_trend_sintetici(self):
        up = SC.stato_moneta(feats_finte(serie(drift=1.0, seed=2)), date(2026, 11, 22))
        self.assertEqual(up["lato"], "long")
        self.assertEqual((up["cond"]["px_sma"], up["cond"]["ema20"]), (1, 1))
        self.assertGreater(up["cond"]["flow"], 0)
        self.assertGreater(up["sett"], 0)
        self.assertLess(up["trail"], up["ult"])                  # trailing sotto il prezzo per un long
        dn = SC.stato_moneta(feats_finte(serie(drift=-1.0, seed=3, p0=50.0)), date(2026, 11, 22))
        self.assertEqual(dn["lato"], "short")
        self.assertEqual(dn["cond"]["regime"], "short")
        self.assertGreater(dn["trail"], dn["ult"])

    def test_storia_insufficiente_e_dati_fermi(self):
        self.assertIsNone(SC.stato_moneta(feats_finte(serie(n=200)), date(2026, 11, 22))["lato"])
        r = SC.stato_moneta(feats_finte(serie(end="2026-11-10")), date(2026, 11, 22))
        self.assertIsNone(r["lato"])
        self.assertIn("fermi", r["nd"])
        self.assertIsNone(SC.stato_moneta(None, date(2026, 11, 22))["lato"])

    def test_estratto_reale_sol_e_trx(self):
        # studio (README w32_asset2, 25/11/2026): SOL short dal 09/11; TRX flat
        f = seed_feats("SOL")
        s = SC.stato_moneta(f[f.index >= pd.Timestamp("2026-11-24") - pd.Timedelta(days=SC.WINDOW_DAYS)], date(2026, 11, 22))
        self.assertEqual((s["lato"], s["ing"]), ("short", "2026-11-09"))
        self.assertEqual(SC.stato_moneta(seed_feats("TRX"), date(2026, 11, 22))["lato"], "flat")

    def test_verso_btc(self):
        self.assertEqual(SC._verso_btc("long", "long"), "stesso")
        self.assertEqual(SC._verso_btc("short", "long"), "opposto")
        self.assertEqual(SC._verso_btc("short", "flat"), "BTC flat")
        self.assertIsNone(SC._verso_btc("flat", "long"))


class TestCampiPosizione(unittest.TestCase):
    """research/emergenti/README.md §6: distanza dello stop, leva massima compatibile, verso di BTC al segnale, top 100."""

    def test_lev_max(self):
        self.assertEqual(SC.lev_max(0.15), 5.0)          # 1/0,20
        self.assertEqual(SC.lev_max(0.10), 6.5)          # 6,67 -> per difetto a 0,5
        self.assertEqual(SC.lev_max(0.0), 10.0)          # tetto
        self.assertEqual(SC.lev_max(-0.2), 10.0)         # stop già oltre l'ingresso dalla parte del guadagno
        self.assertEqual(SC.lev_max(0.83), 1.0)          # 1,14
        self.assertEqual(SC.lev_max(1.5), 0.6)           # sotto 1: una decimale
        self.assertEqual(SC.lev_max(20.0), 0.0)          # minimo 0
        self.assertIsNone(SC.lev_max(None))

    def test_campi_long_short_ingresso_flat(self):
        lo = SC.campi_posizione({"lato": "long", "px_in": 100.0, "trail": 80.0, "g": "short", "rk": 150, "sig": "2026-11-01"})
        self.assertEqual((lo["d_stop_in"], lo["lev_max"], lo["btc_sig"], lo["top100"]), (20.0, 4.0, "opposto", False))
        sh = SC.campi_posizione({"lato": "short", "px_in": 1.0, "trail": 1.83, "g": "short", "rk": 12})
        self.assertEqual((sh["d_stop_in"], sh["lev_max"], sh["btc_sig"], sh["top100"]), (83.0, 1.0, "stesso", True))
        ing = SC.campi_posizione({"lato": "short", "evento": "ingresso", "d0": 0.5, "g": "flat", "rk": None})
        self.assertEqual((ing["d_stop_in"], ing["lev_max"], ing["btc_sig"], ing["top100"]), (50.0, 1.5, None, False))
        fl = SC.campi_posizione({"lato": "flat", "rk": 5})
        self.assertNotIn("lev_max", fl)

    def test_campi_nel_giro_e_sulle_righe_salvate(self):
        net, _, _ = rete_finta(end="2026-11-29")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            uni = universo_finto()
            uni[1]["rank_oggi"] = 150
            out = SC.giro(None, d, datetime(2026, 11, 30, 0, 30, tzinfo=UTC), net=SC.Rete(net, pausa=0), cache=d / "c", universo=uni, seed_dir=None)
            rows = {r["t"]: r for r in out["righe"]}
            for t in ("UPX", "DNX"):
                r = rows[t]
                sg = 1 if r["lato"] == "long" else -1
                dd = (r["px_in"] - r["trail"]) / r["px_in"] * sg if r.get("px_in") else r["d0"]
                self.assertEqual(r["d_stop_in"], round(dd * 100, 1))
                self.assertEqual(r["lev_max"], SC.lev_max(dd))
                self.assertEqual(r["btc_sig"], None if r.get("g") not in ("long", "short") else "stesso" if r["g"] == r["lato"] else "opposto")
            self.assertFalse(rows["UPX"]["top100"])
            # BTC al segnale, non oggi: DNX short con BTC long oggi; al segnale vale g
            self.assertEqual(rows["DNX"]["btc"], "opposto")
            # risultato salvato senza i campi (settimana già calcolata): si aggiungono senza ricalcolo né richieste
            old = json.loads((d / "scanner.json").read_text())
            for r in old["righe"]:
                for k in ("lev_max", "d_stop_in", "btc_sig", "top100"):
                    r.pop(k, None)
            (d / "scanner.json").write_text(json.dumps(old))
            n0 = len(net.calls)
            again = SC.giro(None, d, datetime(2026, 12, 1, 9, tzinfo=UTC), net=SC.Rete(net, pausa=0), cache=d / "c", universo=uni, seed_dir=None)
            self.assertEqual(len(net.calls), n0)
            self.assertEqual({r["t"]: r.get("lev_max") for r in again["righe"]}, {t: r.get("lev_max") for t, r in rows.items()})
            self.assertIn("lev_max", json.loads((d / "scanner.json").read_text())["righe"][1])


class TestCancelloTRX(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fb, cls.ft = seed_feats("BTC"), seed_feats("TRX")
        cls.gate = SC.cancello(cls.fb)

    def test_cancello_btc(self):
        g = self.gate
        self.assertEqual(int(g[pd.Timestamp("2026-11-08")]), 1)     # long dal 24/08, uscita il 09/11: la domenica 08/11 conta ancora
        self.assertEqual(int(g[pd.Timestamp("2026-11-15")]), -1)    # segnale short della domenica: vi entra quel giorno
        self.assertEqual(int(g[pd.Timestamp("2026-11-22")]), -1)
        self.assertTrue(set(g.unique()) <= {-1, 0, 1})

    def test_riproduce_q4(self):
        o = SC.simula_con_cancello(self.ft, self.gate)
        self.assertEqual(round(float(o["equity"].iloc[-1])), 87198)   # OSSERVAZIONE-TRX.md: 87.198 $ da 10.000, 12 trade
        self.assertEqual(len(o["trades"]) + bool(o["open"]), 12)
        self.assertEqual(W.weekly_bars.__qualname__, "weekly_bars")   # il motore torna quello originale
        self.assertFalse(any(t["side"] == "long" and self.gate.get(pd.Timestamp(t["signal"]), 0) <= 0 for t in o["trades"]))

    def test_registro_vuoto_al_25_11(self):
        o = SC.simula_con_cancello(self.ft, self.gate)
        reg = SC.aggiorna_registro(None, o, self.ft, self.gate, datetime(2026, 11, 25, tzinfo=UTC))
        self.assertEqual(reg["operazioni"], [])                      # niente prima del 25/11/2026
        self.assertEqual(reg["capitale_ora"], 10000.0)
        st = SC.stato_trx(o, self.ft, self.gate)
        self.assertEqual((st["lato"], st["btc"]), ("flat", "short"))
        self.assertIn("perche", st)


class TestRegistro(unittest.TestCase):
    def setUp(self):
        idx = pd.date_range("2026-11-20", "2027-01-20")
        self.f = pd.DataFrame({"open": np.linspace(0.30, 0.36, len(idx)), "close": np.linspace(0.301, 0.361, len(idx))}, index=idx)
        self.gate = pd.Series(1, index=idx[idx.dayofweek == 6])
        self.now = datetime(2027, 1, 20, tzinfo=UTC)

    def o(self, aperta_pnl=0.03, chiusa_pnl=0.10):
        base = dict(signal="2026-11-29", entry="2026-11-30", side="long", expo=1.0, market="spot")
        vecchia = dict(base, signal="2026-11-15", entry="2026-11-16", exit="2026-11-23", reason="ema", pnl=0.5, stop=0.2)
        chiusa = dict(base, exit="2026-12-14", reason="trail", pnl=chiusa_pnl, stop=0.33123)
        aperta = dict(base, signal="2026-12-27", entry="2026-12-28", trail=0.34567, last=0.35912, pnl=aperta_pnl)
        return {"trades": [vecchia, chiusa], "open": aperta, "pending": None}

    def test_prezzi_capitale_e_congelamento(self):
        reg = SC.aggiorna_registro(None, self.o(), self.f, self.gate, self.now)
        ops = reg["operazioni"]
        self.assertEqual([r["ingresso"] for r in ops], ["2026-11-30", "2026-12-28"])   # quella del 16/11 è prima del 25/11
        c = ops[0]
        self.assertEqual(c["stato"], "chiusa")
        self.assertAlmostEqual(c["prezzo_in"], round(float(self.f.loc["2026-11-30", "open"]) * 1.001, 5))
        self.assertNotEqual(c["prezzo_in"], round(c["prezzo_in"], 2))                    # 5 decimali, non 0,01
        px_exit = min(float(self.f.loc["2026-12-14", "open"]), 0.33123) * 0.999         # trailing: livello dello stop, slittamento
        self.assertAlmostEqual(c["prezzo_out"], round(px_exit, 5))
        self.assertEqual(c["motivo"], W.REASONS["trail"])
        self.assertEqual(c["esito_usd"], 1000.0)
        self.assertEqual(ops[1]["stato"], "aperta")
        self.assertEqual(ops[1]["capitale_prima"], 11000.0)
        self.assertEqual(reg["capitale_ora"], 11330.0)                                   # 11.000 × 1,03
        # giro dopo: la chiusa non si riscrive, l'aperta si aggiorna
        reg2 = SC.aggiorna_registro(reg, self.o(aperta_pnl=-0.02, chiusa_pnl=0.99), self.f, self.gate, self.now)
        self.assertEqual(reg2["operazioni"][0]["pnl_pct"], 10.0)
        self.assertEqual(reg2["operazioni"][1]["pnl_pct"], -2.0)
        self.assertEqual(reg2["capitale_ora"], 10780.0)
        # l'aperta sparisce dal calcolo (dati riscritti): resta con la nota
        o3 = self.o()
        o3["open"] = None
        reg3 = SC.aggiorna_registro(reg2, o3, self.f, self.gate, self.now)
        self.assertIn("da controllare", reg3["operazioni"][1]["nota"])

    def test_build_trx(self):
        reg = SC.aggiorna_registro(None, self.o(), self.f, self.gate, self.now)
        b = SC.build_trx(reg, datetime(2026, 11, 25, tzinfo=UTC))
        self.assertEqual(b["nota"], "sulla carta: nessun capitale, nessun ordine")
        self.assertEqual(b["rif"]["fin"], 87198)
        self.assertEqual(b["rif"]["senza_due_migliori"], 17017)
        self.assertEqual([v["data"] for v in b["valutazioni"]], ["2027-05-31", "2027-11-30"])
        self.assertEqual(b["chiuse"], 1)


class TestScannerGiro(unittest.TestCase):
    def test_download_calcolo_e_ricalcolo_solo_a_settimana_nuova(self):
        net, up, dn = rete_finta(end="2026-11-29")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            lun = datetime(2026, 11, 30, 0, 30, tzinfo=UTC)
            out = SC.giro(None, d / "data", lun, net=SC.Rete(net, pausa=0), cache=d / "c", universo=universo_finto(), seed_dir=None)
            self.assertEqual(out["settimana"], "2026-11-29")
            rows = {r["t"]: r for r in out["righe"]}
            self.assertEqual(rows["UPX"]["lato"], "long")
            self.assertEqual(rows["DNX"]["lato"], "short")
            self.assertEqual(rows["UPX"]["btc"], "stesso")
            self.assertEqual(rows["DNX"]["btc"], "opposto")
            self.assertAlmostEqual(rows["UPX"]["ult"], SC._px(float(up["close"].iloc[-1])))   # prezzo spot, non il perp × 1000 (6 cifre significative sotto 0,1 $)
            self.assertAlmostEqual(rows["DNX"]["ult"], SC._px(float(dn["close"].iloc[-1])))   # senza spot: prezzo dal perp
            self.assertEqual(out["conteggi"], {"long": 2, "short": 1, "flat": 0, "nd": 0})
            self.assertFalse(out["provvisorio"])
            pc = pd.read_csv(d / "c" / "UPX_perp.csv.gz", index_col=0, parse_dates=True)
            self.assertAlmostEqual(float(pc["volume"].iloc[-1]), 1000.0 * 1000)                # scala dello studio: volume × 1000
            self.assertAlmostEqual(float(pc["close"].iloc[-1]), float(up["close"].iloc[-1]))  # prezzo / 1000
            saved = json.loads((d / "data" / "scanner.json").read_text())
            self.assertEqual(saved["settimana"], "2026-11-29")
            self.assertLess(len((d / "data" / "scanner.json").read_bytes()), 200_000)
            # stessa settimana, ore dopo: nessuna richiesta, risultato salvato
            n0 = len(net.calls)
            again = SC.giro(None, d / "data", datetime(2026, 12, 2, 15, tzinfo=UTC), net=SC.Rete(net, pausa=0), cache=d / "c",
                            universo=universo_finto(), seed_dir=None)
            self.assertEqual(len(net.calls), n0)
            self.assertEqual(again["calcolato"], out["calcolato"])
            # settimana nuova: si ricalcola, scaricando solo i giorni mancanti
            net2, _, _ = rete_finta(end="2026-12-06")
            nxt = SC.giro(None, d / "data", datetime(2026, 12, 7, 1, tzinfo=UTC), net=SC.Rete(net2, pausa=0), cache=d / "c",
                          universo=universo_finto(), seed_dir=None)
            self.assertEqual(nxt["settimana"], "2026-12-06")
            self.assertLess(len(net2.calls), len(net.calls) / 3)

    def test_provvisorio_si_ricalcola(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "scanner.json").write_text(json.dumps({"settimana": "2026-11-29", "provvisorio": True, "righe": [], "regole": SC.REGOLE}))
            net = FakeNet({}, {}, {}, fail=True)
            r = SC.giro(None, d, datetime(2026, 11, 30, 5, tzinfo=UTC), net=SC.Rete(net, pausa=0), universo=universo_finto(), cache=d / "c", seed_dir=None)
            self.assertTrue(net.calls)                               # provvisorio entro 2 giorni: si riprova
            self.assertTrue(r["dati"]["ritardo"])
            net.calls.clear()
            SC.giro(None, d, datetime(2026, 12, 3, 5, tzinfo=UTC), net=SC.Rete(net, pausa=0), universo=universo_finto(), cache=d / "c", seed_dir=None)
            self.assertFalse(net.calls)                              # oltre 2 giorni: resta com'è


class TestDegradoRete(unittest.TestCase):
    def test_scanner_rete_giu_tiene_l_ultimo(self):
        net = FakeNet({}, {}, {}, fail=True)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            prev = {"settimana": "2026-11-22", "righe": [{"t": "BTC", "lato": "short"}], "conteggi": {"short": 1}, "dati": {"ritardo": False}}
            (d / "scanner.json").write_text(json.dumps(prev))
            r = SC.giro(None, d, datetime(2026, 11, 30, 1, tzinfo=UTC), net=SC.Rete(net, max_err=5, pausa=0), universo=universo_finto() * 20,
                        cache=d / "c", seed_dir=None)
            self.assertEqual(r["righe"], prev["righe"])
            self.assertTrue(r["dati"]["ritardo"])
            self.assertIn("22/11/2026", r["dati"]["nota"])
            self.assertLessEqual(len(net.calls), 2 * 5 + 2 * SC.THREADS)   # tetto di errori: niente migliaia di richieste
            self.assertEqual(json.loads((d / "scanner.json").read_text()), prev)   # file salvato intatto
            r0 = SC.giro(None, d / "vuota", datetime(2026, 11, 30, 1, tzinfo=UTC), net=SC.Rete(net, max_err=5, pausa=0),
                         universo=universo_finto(), cache=d / "c", seed_dir=None)
            self.assertEqual(r0["righe"], [])
            self.assertTrue(r0["dati"]["ritardo"])
            self.assertIn("non riuscito", SC.ultimo(d)["dati"]["nota"] + r["dati"]["nota"])

    def test_trx_rete_giu(self):
        net = FakeNet({}, {}, {}, fail=True)
        fb = seed_feats("BTC")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            # senza cache né file dello studio: registro non aggiornato, nessuna eccezione
            r = SC.trx_giro(fb, d, datetime(2026, 11, 25, 10, tzinfo=UTC), net=SC.Rete(net, max_err=3, pausa=0), cache=d / "c", seed_dir=None)
            self.assertTrue(r["dati"]["ritardo"])
            self.assertEqual(r["operazioni"], [])
            # con i file dello studio come cache: si calcola sull'ultima cache, con l'avviso
            r = SC.trx_giro(fb, d, datetime(2026, 11, 25, 10, tzinfo=UTC), net=SC.Rete(net, max_err=3, pausa=0), cache=d / "c", seed_dir=SEED)
            self.assertTrue(r["dati"]["ritardo"])
            self.assertEqual(r["stato"]["lato"], "flat")
            self.assertEqual(r["dati_fino"], "2026-11-24")
            self.assertTrue((d / "trx_carta.json").exists())
            # stesso giorno: nessun ricalcolo, nessuna richiesta
            net.calls.clear()
            SC.trx_giro(fb, d, datetime(2026, 11, 25, 11, tzinfo=UTC), net=SC.Rete(net, pausa=0), cache=d / "c", seed_dir=SEED)
            self.assertFalse(net.calls)
            self.assertTrue(SC.trx_giro(None, d, datetime(2026, 11, 25, 11, tzinfo=UTC))["dati"]["ritardo"])   # BTC assente


class TestUniversoEPagina(unittest.TestCase):
    def test_universo_statico(self):
        u = json.loads(SC.UNIVERSO_FILE.read_text())
        m = {x["ticker"]: x for x in u["monete"]}
        self.assertEqual(u["n"], len(u["monete"]))
        self.assertGreater(u["n"], 100)
        self.assertTrue(all(x["bitget"] or x["okx"] for x in u["monete"]))   # operabili su Bitget o OKX
        self.assertEqual((m["PEPE"]["perp"], m["PEPE"]["div"]), ("1000PEPEUSDT", 1000))
        self.assertEqual(m["TRX"]["scheda"]["q4"]["fin"], 87198)
        self.assertTrue(m["TRX"]["scheda"]["q4"]["ok"])
        self.assertNotIn("NaN", SC.UNIVERSO_FILE.read_text())

    def test_pagina_e_avviso(self):
        from radar.dashboard import render
        T = (ROOT / "radar" / "dashboard_template.html").read_text()
        v = T[T.index('<div class="view" id="v-scanner"'):T.index("<!-- ============ GRAFICO")]
        self.assertIn("Solo informativa:", v)                                                 # avviso fisso nel markup, una riga
        self.assertIn("non è un segnale per mettere capitale", v)
        self.assertIn('data-reg="${k}"', T)                                                  # TRX nei «Registri sulla carta» apre il suo registro
        self.assertIn("T.nota", T)                                                           # nota fissa di TRX nel popup del registro
        with tempfile.TemporaryDirectory() as t:
            html = render({"date": "2026-11-25", "price": 1.0, "scanner": {"settimana": "2026-11-22", "righe": []},
                           "trx_carta": SC.build_trx(SC._reg_vuoto(), datetime(2026, 11, 25, tzinfo=UTC))}, Path(t) / "i.html", standalone=False).read_text()
            sc = json.loads((Path(t) / "scanner.json").read_text())   # dati dello Scanner in un file a parte (pagina leggera, 26/11/2026)
        self.assertEqual(sc["trx_carta"]["nota"], "sulla carta: nessun capitale, nessun ordine")
        self.assertNotIn('"trx_carta"', html)
        self.assertIn('"scanner": "scanner.json?v=', html)

    def test_struttura_pagina(self):
        T = (ROOT / "radar" / "dashboard_template.html").read_text()
        v = T[T.index('<div class="view" id="v-scanner"'):T.index("<!-- ============ GRAFICO")]
        # Scanner a schede (21/12/2026): testata («?», avviso), barra di schede, poi Movimenti (22/12/2026: nuovi ingressi, uscite, lista) ·
        # Mercato (riepilogo, flussi, esposizione) · Monete (lista unica) · Risultati (registro, storico, carta) · Guida (come funziona, legenda, apprendimento, fonti)
        ordine = ['id="scInfoB"', 'id="scWarn"', 'role="tablist"', 'id="scP-movimenti"', 'id="scEnt"', 'id="scUsc"', 'id="scMov"', 'id="scP-mercato"', 'id="scSum"', 'id="scFlu"', 'id="scEsp"',
                  'id="scP-monete"', 'id="scPos"', 'id="scP-risultati"', 'id="scSeg"', 'id="scRic"', 'id="scReg"',
                  'id="scP-guida"', 'id="scHow"', 'id="scLeg"', 'id="scApp"', 'id="scFon"']
        pos = [v.index(x) for x in ordine]
        self.assertEqual(pos, sorted(pos))
        for vecchio in ('id="scEvid"', '<template id="scLeg">', 'id="scAll"', '<details class="k-card scHow"'):
            self.assertNotIn(vecchio, T)                                                      # «Le monete che segui» e «Tutte le monete» nella lista unica
        for vecchio in ('id="trxBody"', 'id="scBody"', 'id="scBet"', 'id="scEmc"'):
            self.assertNotIn(vecchio, v)                                                      # contenuti spostati nei popup
        self.assertIn("Solo carta · nessun ordine", v)                                        # avvertenza dei registri sempre in vista
        for w in ("long</span></dt>", "short</span></dt>", "flat</span></dt>", "Nel verso di BTC", "Settimane in posizione", "uscita automatica"):
            self.assertIn(w, v)                                                               # legenda in parole semplici
        js = T[T.index("// ---- Scanner (pagina a sé)"):T.index("// ---- pre-analisi della prossima chiusura")]
        for w in ("Com'è messo il mercato crypto?", "Monete", "Nuovi ingressi", "Lista dei movimenti", "Registri sulla carta", "Da dove vengono i dati"):
            self.assertIn(w, v)
        for w in ("Scommesse sulla carta", "TRX sulla carta · cancello di BTC", "Cerca (es. SOL, Solana)", "In cima: BTC, ETH e preferite",
                  '"segnale W3.2 aperto"', "+23,9% contro +3,8%", "−39% contro −56%", "Come leggere lo Scanner"):
            self.assertIn(w, js)
        for k, l in (("tutte", "Tutte"), ("long", "Long"), ("short", "Short"), ("flat", "Flat"), ("btc", "Nel verso di BTC"), ("pref", "Preferite")):
            self.assertIn(f'["{k}", "{l}"]', js)                                              # filtri a pillole
        for k, l in (("ris", "Rendimento"), ("stop", "Uscita più vicina"), ("rel", "vs BTC"), ("sett", "Settimane")):
            self.assertIn(f'["{k}", "{l}"]', js)                                              # ordinamento
        self.assertNotIn("CAGR/DD", js)                                                       # niente classifica per rendimento passato (lezione 123)
        self.assertIn('det("Dati tecnici", dettaglio(r))', js)                                # dettagli tecnici nel popup della moneta
        self.assertIn("Registro vuoto.", js)
        self.assertIn("Parte con gli ingressi della settimana che chiude domenica", js)

    def test_preferite_di_default(self):
        T = (ROOT / "radar" / "dashboard_template.html").read_text()
        self.assertIn('SC_PREF_DEF = ["SOL", "TAO"]', T)
        js = T[T.index("const SC_PREF_KEY"):T.index("function renderScanner()")]
        self.assertIn("try { const v = localStorage.getItem(SC_PREF_KEY)", js)               # senza storage la pagina funziona
        self.assertIn("try { localStorage.setItem(SC_PREF_KEY", js)
        self.assertIn("catch (_)", js)
        self.assertIn("Array.isArray(s) ? s : SC_PREF_DEF", js)

    def test_giro_orario_in_cli(self):
        src = (ROOT / "radar" / "cli.py").read_text()
        self.assertIn('report["trx_carta"] = _soft("TRX sulla carta", lambda: mod("scanner").trx_giro(f, DATA_DIR))', src)
        self.assertIn('_soft("scanner settimanale", lambda: mod("scanner").giro(f, DATA_DIR))', src)
        self.assertIn('or _soft("scanner (ultimo salvato)", lambda: mod("scanner").ultimo(DATA_DIR))', src)
        self.assertIn(".scanner-cache/", (ROOT / ".gitignore").read_text())
        wf = (ROOT / ".github" / "workflows" / "daily.yml").read_text()
        self.assertIn("path: .scanner-cache", wf)
        self.assertIn("key: radar-scanner-${{ hashFiles('.scanner-cache/**') }}", wf)

    def test_nessun_avviso_ne_ordini(self):
        src = (ROOT / "radar" / "scanner.py").read_text()
        for w in ("telegram", "send(", "place_order", "api_key"):
            self.assertNotIn(w, src)


# ------------------------------------------------------------------ universo top 200 settimanale
def cg_top(n=205):
    """Classifica finta: BTC, una stablecoin nota, una wrapped nuova (categorie), una moneta nuova con perp OKX, una senza perp,
    una solo prezzo; il resto riempitivo."""
    base = [("bitcoin", "btc", "Bitcoin", 70000), ("tether", "usdt", "Tether", 1.0), ("wrapped-foo", "wfoo", "Wrapped Foo", 3.0),
            ("okxcoin", "okc", "OkCoin", 2.0), ("nonecoin", "nnc", "None Coin", 5.0), ("solana", "sol", "Solana", 140),
            ("frozcoin", "froz", "Frozen", 1.2)]
    out = [{"id": i, "symbol": s, "name": nm, "current_price": px, "market_cap_rank": k + 1, "market_cap": 1e9 / (k + 1)}
           for k, (i, s, nm, px) in enumerate(base)]
    out += [{"id": f"riemp{k}", "symbol": f"rp{k}", "name": f"Riemp {k}", "current_price": 1.5, "market_cap_rank": len(base) + k + 1,
             "market_cap": 1e6} for k in range(n - len(base))]
    return out


class RetiUniverso:
    """Risponde alle liste dell'universo: CoinGecko, Bitget, OKX, Binance spot, listing S3 e file giornalieri dell'archivio."""

    def __init__(self, cg_ok=True):
        self.cg_ok, self.calls = cg_ok, []

    def __call__(self, url, params=None):
        self.calls.append(url)
        if url.startswith("https://api.coingecko.com/"):
            if not self.cg_ok:
                raise ConnectionError("429")
            if url == SC.CG_MARKETS:
                return json.dumps(cg_top()).encode()
            cid = url.rsplit("/", 1)[-1]
            cats = {"wrapped-foo": ["Wrapped-Tokens", "Ethereum Ecosystem"]}.get(cid, ["Layer 1 (L1)"])
            return json.dumps({"id": cid, "categories": cats}).encode()
        if url == SC.BITGET_CONTRACTS:
            return json.dumps({"data": [{"symbol": "BTCUSDT", "baseCoin": "BTC", "quoteCoin": "USDT", "symbolType": "perpetual", "symbolStatus": "normal"},
                                        {"symbol": "SOLUSDT", "baseCoin": "SOL", "quoteCoin": "USDT", "symbolType": "perpetual", "symbolStatus": "normal"}]}).encode()
        if url == SC.OKX_INSTR:
            if params["instType"] == "SWAP":
                return json.dumps({"data": [{"instId": "BTC-USDT-SWAP", "state": "live"}, {"instId": "OKC-USDT-SWAP", "state": "live"}]}).encode()
            return json.dumps({"data": [{"instId": "OKC-USDT", "state": "live"}]}).encode()
        if url == SC.BN_TICKER:
            return json.dumps([{"symbol": "BTCUSDT"}, {"symbol": "SOLUSDT"}]).encode()
        if url == SC.S3_LIST:
            pre = params["prefix"]
            return ("<ListBucketResult><Prefix>" + pre + "</Prefix><IsTruncated>false</IsTruncated>" +
                    "".join(f"<CommonPrefixes><Prefix>{pre}{s}/</Prefix></CommonPrefixes>" for s in ("BTCUSDT", "SOLUSDT", "DEADUSDT", "FROZUSDT")) +
                    "</ListBucketResult>").encode()
        if "/daily/klines/" in url:
            if "/BTCUSDT/" in url or "/SOLUSDT/" in url or "/FROZUSDT/" in url:
                vol = "0" if "/FROZUSDT/" in url else "1000"
                return zip_csv(f"1795449600000,1,1,1,1,{vol},0,0,0,0,0,0")
            return None
        raise AssertionError(f"url inatteso {url}")


class TestUniversoSettimanale(unittest.TestCase):
    def test_regole_uguali_allo_studio(self):
        import ast
        src = (ROOT / "research" / "w32_asset2" / "crypto" / "universe.py").read_text()
        val = {t.id: ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n, ast.Assign)
               for t in n.targets if isinstance(t, ast.Name) and t.id in ("EXCL_CAT", "NOT_EXCL", "EXCL_MANUAL", "TICK", "TICK_ID", "CUT_FROM")}
        # TICK: lo studio (25/11/2026) portava GRAM -> TON, ma dal 02/07/2026 il simbolo sugli exchange è GRAM. L'unica differenza
        # ammessa sono i cambi di simbolo dichiarati in SC.STORIA (ricontrollo del 05/12/2026, R2 · M2: tests/test_scanner_c3.py)
        cambi = {oggi: prima for oggi, (prima, _) in SC.STORIA.items()}
        self.assertEqual(SC.TICK | cambi, val.pop("TICK"))
        self.assertFalse(set(SC.TICK) & set(cambi))
        for k, v in val.items():
            self.assertEqual(getattr(SC, k), v, k)
        self.assertEqual(set(SC.CAT_NOMI.values()), set(SC.EXCL_CAT))       # ogni categoria esclusa ha il suo nome CoinGecko

    def test_esclusioni_fonti_e_operabilita(self):
        net = RetiUniverso()
        prev = SC.universo_precedente(Path("/inesistente"))
        u = SC.build_universo_top200(SC.Rete(net, pausa=0), date(2026, 11, 30), prev)
        m = {x["ticker"]: x for x in u["monete"]}
        ex = {x["t"]: x["motivo"] for x in u["esclusi"]}
        self.assertEqual(ex.get("USDT"), "stablecoin")                         # nota dallo studio, nessuna richiesta
        self.assertEqual(ex.get("WFOO"), "wrapped")                            # nuova: categorie della moneta
        self.assertNotIn(SC.CG_COIN + "tether", net.calls)
        self.assertNotIn(SC.CG_COIN + "bitcoin", net.calls)
        self.assertEqual(len(u["monete"]) + len(u["esclusi"]), SC.TOP_N)       # solo le prime 200
        self.assertEqual((m["BTC"]["fonte"], m["BTC"]["perp"], m["BTC"]["classe"]), ("binance", "BTCUSDT", "valutabile"))
        self.assertEqual(m["BTC"]["scheda"]["q1"]["fin"], 225069.0)            # scheda dello studio conservata
        self.assertEqual((m["OKC"]["fonte"], m["OKC"]["perp"], m["OKC"]["spot_okx"]), ("okx", "OKC-USDT-SWAP", "OKC-USDT"))
        self.assertEqual(m["OKC"]["okx"], "OKC-USDT-SWAP")
        self.assertIsNone(m["NNC"]["fonte"])
        self.assertIsNone(m["FROZ"]["fonte"])                                   # perp nell'archivio ma a volume zero: delistato
        self.assertIn("flusso perp non calcolabile", m["NNC"]["nd"])
        self.assertEqual(m["SOL"]["bitget"], "SOLUSDT")
        self.assertIsNone(m["SOL"]["okx"])                                     # non nella lista OKX finta
        self.assertEqual(u["avvisi"], [])

    def test_senza_coingecko_resta_la_lista_precedente(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            vecchia = {"aggiornato": "2026-11-23", "monete": [{"ticker": "AAA", "perp": "AAAUSDT", "fonte": "binance"}], "esclusi": []}
            (d / SC.UNIV_CACHE).write_text(json.dumps(vecchia))
            net = RetiUniverso(cg_ok=False)
            u = SC.aggiorna_universo(SC.Rete(net, pausa=0), datetime(2026, 11, 30, 1, tzinfo=UTC), d)
            self.assertEqual([x["ticker"] for x in u["monete"]], ["AAA"])
            self.assertIn("lista precedente", " ".join(u["meta"]["avvisi"]))
            self.assertEqual(json.loads((d / SC.UNIV_CACHE).read_text()), vecchia)   # cache intatta
            # senza cache: lista statica dello studio
            u0 = SC.aggiorna_universo(SC.Rete(RetiUniverso(cg_ok=False), pausa=0), datetime(2026, 11, 30, 1, tzinfo=UTC), d / "vuota")
            self.assertGreater(len(u0["monete"]), 100)
            # stessa settimana con lista già aggiornata: nessuna richiesta
            (d / SC.UNIV_CACHE).write_text(json.dumps(dict(vecchia, aggiornato="2026-11-30")))
            net2 = RetiUniverso()
            SC.aggiorna_universo(SC.Rete(net2, pausa=0), datetime(2026, 12, 1, 1, tzinfo=UTC), d)
            self.assertEqual(net2.calls, [])


class FakeOKX:
    """Candele, volumi taker e funding OKX da tabelle {instId: df} (stesse forme dell'API: righe dalla più recente)."""

    def __init__(self, px, oggi):
        self.px, self.oggi, self.calls = px, pd.Timestamp(oggi), []

    def __call__(self, url, params=None):
        self.calls.append(url)
        inst = params["instId"]
        df = self.px[inst.replace("-SWAP", "")]
        cur = params.get("after") or params.get("end")
        x = df[df.index < (pd.Timestamp(int(cur), unit="ms") if cur else self.oggi + pd.Timedelta(days=1))].iloc[::-1].iloc[:100]
        ms = x.index.as_unit("ms").astype("int64")
        if url == SC.OKX_CANDLES:
            rows = [[str(m), str(r.open), str(r.high), str(r.low), str(r.close), str(r.volume / 10), str(r.volume), "0",
                     "0" if d >= self.oggi else "1"] for m, r, d in zip(ms, x.itertuples(), x.index)]
        elif url == SC.OKX_TAKER:
            rows = [[str(m), str(r.volume - r.tbv), str(r.tbv)] for m, r in zip(ms, x.itertuples())]
        elif url == SC.OKX_FUND:
            x = x.iloc[:90]
            rows = [{"fundingTime": str(m), "realizedRate": "0.0001", "fundingRate": "0.0001"} for m in x.index.as_unit("ms").astype("int64")]
        else:
            raise AssertionError(url)
        return json.dumps({"code": "0", "data": rows}).encode()


class TestFonteOKX(unittest.TestCase):
    def test_moneta_okx_calcolabile(self):
        up = serie(end="2026-11-30", drift=1.0, seed=5, p0=3.0)            # comprende il giorno in corso (non chiuso)
        net = FakeOKX({"OKC-USDT": up}, "2026-11-30")
        c = {"ticker": "OKC", "fonte": "okx", "perp": "OKC-USDT-SWAP", "spot": None, "spot_okx": "OKC-USDT", "div": 1}
        with tempfile.TemporaryDirectory() as d:
            s = SC.aggiorna_moneta(SC.Rete(net, pausa=0), c, Path(d), date(2026, 11, 30), date(2026, 11, 30) - pd.Timedelta(days=SC.WINDOW_DAYS).to_pytimedelta(), SEED)
            self.assertIsNone(s["errore"])
            self.assertEqual(s["perp"].index[-1], pd.Timestamp("2026-11-29"))                  # solo giorni chiusi
            self.assertAlmostEqual(float(s["perp"]["tbv"].iloc[-1]), float(up["tbv"].loc["2026-11-29"]))
            self.assertEqual(len(s["funding"]), 89)                                             # ~3 mesi di funding OKX
            self.assertTrue((Path(d) / "OKC_okx_perp.csv.gz").exists())                         # cache separata per la fonte OKX
            st = SC.stato_moneta(SC.feats(s["spot"], s["perp"], s["funding"]), date(2026, 11, 29))
            self.assertEqual(st["lato"], "long")
            self.assertGreater(st["cond"]["flow"], 0)
            self.assertGreater(st["du"], 0)                                                     # distanza dall'uscita automatica

    def test_taker_breve_dati_insufficienti(self):
        # taker buy di soli 100 giorni (l'API OKX senza pagine): z-score a 180 giorni con almeno 90 valori -> flusso mai calcolabile
        sp = serie(drift=1.0, seed=2)
        pp = sp.copy()
        pp.loc[pp.index < pp.index[-100], ["volume", "tbv"]] = np.nan
        f = SC.feats(sp, pp, pd.DataFrame({"funding": 0.0001}, index=sp.index))
        self.assertTrue(f["pf14z"].isna().all())
        r = SC.stato_moneta(f, date(2026, 11, 22))
        self.assertIsNone(r["lato"])
        self.assertIn("flusso perp non calcolabile", r["nd"])

    def test_monete_senza_perp_marcate(self):
        net, _, _ = rete_finta(end="2026-11-29")
        u = universo_finto() + [{"ticker": "NNC", "nome": "None", "classe": "nuova", "perp": None, "fonte": None, "okx": None, "bitget": None,
                                 "nd": "nessun perp su Binance, OKX o Bitget: flusso perp non calcolabile"}]
        with tempfile.TemporaryDirectory() as d:
            out = SC.calcola_scanner(u, SC.Rete(net, pausa=0), datetime(2026, 11, 30, 0, 30, tzinfo=UTC), Path(d), None)
        r = {x["t"]: x for x in out["righe"]}["NNC"]
        self.assertIsNone(r["lato"])
        self.assertIn("flusso perp non calcolabile", r["nd"])
        self.assertEqual(out["conteggi"]["nd"], 1)
        self.assertEqual(out["btc_cancello"], "long")
        self.assertEqual({x["t"]: x.get("g") for x in out["righe"]}["UPX"], "long")             # cancello di BTC al segnale


if __name__ == "__main__":
    unittest.main()
