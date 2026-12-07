"""Famiglie di livelli L1–L6 per il Grafico (radar/livelli_famiglie.py): schema, nessun dato futuro, profilo su fixture nota,
numeri tondi, riserva senza orario, coerenza con lo studio research/dwell_time/livelli_fam.py, W3.2 e report["livelli"] invariati.
Test puri: nessuna rete."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from radar import avvisi_mercato as A  # noqa: E402
from radar import livelli  # noqa: E402
from radar import livelli_famiglie as LF  # noqa: E402

STUDIO = ROOT / "research" / "dwell_time"
ESEMPIO = ROOT / "tests" / "dati_livelli_famiglie" / "esempio_report.json"
NOW = pd.Timestamp("2026-06-15 08:30")
T = NOW.floor("D")


def orario(giorni: int = 420, fine: pd.Timestamp = NOW, seme: int = 7) -> pd.DataFrame:
    """Passeggiata casuale oraria deterministica (solo ore chiuse prima di `fine`), con volume in USDT."""
    idx = pd.date_range(fine.floor("h") - pd.Timedelta(days=giorni), fine.floor("h") - pd.Timedelta(hours=1), freq="h")
    rng = np.random.default_rng(seme)
    r = rng.normal(0, 0.006, len(idx))
    cl = 50000 * np.exp(np.cumsum(r))
    op = np.r_[50000, cl[:-1]]
    hi = np.maximum(op, cl) * (1 + np.abs(rng.normal(0, 0.002, len(idx))))
    lo = np.minimum(op, cl) * (1 - np.abs(rng.normal(0, 0.002, len(idx))))
    vol = rng.uniform(1e7, 5e7, len(idx))
    return pd.DataFrame({"open": op, "high": hi, "low": lo, "close": cl, "quote_volume": vol}, index=idx)


def giornaliero(h: pd.DataFrame) -> pd.DataFrame:
    return h.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def aff() -> dict:
    return LF.carica_affidabilita()


def costruisci(h=None, src="Binance spot", now=NOW, **k):
    hh = orario() if h is None else h
    return LF.build(giornaliero(orario()), now=now, h=hh if h is not False else None, src=src, scarica=False, aff=aff(), **k)


class TestSchema(unittest.TestCase):
    def controlla(self, out: dict):
        self.assertEqual(set(out), {"asset", "prezzo", "calcolato_al", "fonte_affidabilita", "famiglie"})
        self.assertEqual(out["asset"], "BTC")
        self.assertIsInstance(out["prezzo"], float)
        pd.Timestamp(out["calcolato_al"].replace(" UTC", ""))
        self.assertRegex(out["calcolato_al"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC$")
        self.assertEqual(out["fonte_affidabilita"], "research/dwell_time (Lezione 140)")
        self.assertEqual([x["id"] for x in out["famiglie"]], ["L1", "L2", "L3", "L4", "L5", "L6"])
        for fam in out["famiglie"]:
            self.assertEqual(set(fam), {"id", "nome", "descrizione", "affidabilita", "livelli", "nota"})
            self.assertIsInstance(fam["nome"], str)
            self.assertIsInstance(fam["descrizione"], str)
            self.assertTrue(fam["nota"] is None or isinstance(fam["nota"], str))
            a = fam["affidabilita"]
            self.assertEqual(set(a), {"frase", "tenute_pct", "caso_pct", "test"})
            self.assertIsInstance(a["frase"], str)
            self.assertLessEqual(len(fam["livelli"]), 6)
            for lv in fam["livelli"]:
                self.assertEqual(set(lv), {"prezzo", "etichetta", "lato", "dist_pct"})
                self.assertIsInstance(lv["prezzo"], float)
                self.assertIsInstance(lv["etichetta"], str)
                self.assertIn(lv["lato"], ("sopra", "sotto"))
                self.assertEqual(lv["lato"] == "sopra", lv["prezzo"] >= out["prezzo"])
                self.assertAlmostEqual(lv["dist_pct"], (lv["prezzo"] / out["prezzo"] - 1) * 100, places=1)
                self.assertLessEqual(abs(lv["dist_pct"]), LF.RAGGIO_REPORT * 100)
            if not fam["livelli"]:
                self.assertTrue(fam["nota"], f"{fam['id']} senza livelli e senza motivo")

    def test_schema_e_json(self):
        out = costruisci()
        self.controlla(out)
        self.assertEqual(json.loads(json.dumps(out)), out)
        self.assertEqual(out["calcolato_al"], "2026-06-15 08:30 UTC")
        self.assertTrue(all(f["livelli"] for f in out["famiglie"] if f["id"] in ("L1", "L4", "L5")))

    def test_esempio_reale_per_la_ui(self):
        self.controlla(json.loads(ESEMPIO.read_text()))

    def test_i_piu_vicini_entro_il_raggio(self):
        vals = [(100.0 + i, f"x{i}") for i in range(-40, 41)]
        r = LF.scegli("L1", vals, 100.0)
        self.assertEqual(len(r), 6)
        self.assertEqual(sorted(abs(x["dist_pct"]) for x in r), [0.0, 1.0, 1.0, 2.0, 2.0, 3.0])
        self.assertEqual([x["prezzo"] for x in r], sorted((x["prezzo"] for x in r), reverse=True))
        self.assertEqual(LF.scegli("L3", [(155.0, "EMA")], 100.0), [])
        self.assertEqual(len(LF.scegli("L3", [(147.0, "EMA")], 100.0)), 1)   # EMA21w a +47% (07/12/2026) resta visibile
        uniti = LF.scegli("L2", [(90.0, "Min 20 g"), (90.0, "Min 55 g")], 100.0)
        self.assertEqual([x["etichetta"] for x in uniti], ["Min 20 g / Min 55 g"])


class TestNessunDatoFuturo(unittest.TestCase):
    def test_candele_future_non_cambiano_i_livelli_di_oggi(self):
        h = orario()
        d = giornaliero(h)
        base = LF.livelli_giorno(d, h, T)
        # dati di oggi e dei giorni dopo, con estremi enormi: non devono entrare
        fut_h = pd.DataFrame({"open": 1e6, "high": 2e6, "low": 1.0, "close": 9e5, "quote_volume": 1e12},
                             index=pd.date_range(T, T + pd.Timedelta(days=3), freq="h"))
        h2 = pd.concat([h[h.index < T], fut_h])
        d2 = pd.concat([d[d.index < T], giornaliero(fut_h)])
        self.assertEqual(LF.livelli_giorno(d2, h2, T), base)
        # e la funzione usa davvero il giorno prima: con t = domani i livelli cambiano
        self.assertNotEqual(LF.livelli_giorno(d2, h2, T + pd.Timedelta(days=1))["L2"], base["L2"])

    def test_build_usa_dati_fino_a_ieri(self):
        h = orario()
        f = giornaliero(h)
        a = LF.build(f, now=NOW, h=h, src="Binance spot", scarica=False, aff=aff())
        f2 = pd.concat([f, pd.DataFrame({"open": [1.0], "high": [9e9], "low": [1.0], "close": [1.0]},
                                        index=[T + pd.Timedelta(days=1)])])
        b = LF.build(f2, now=NOW, h=h, src="Binance spot", scarica=False, aff=aff())
        self.assertEqual(a, b)


class TestProfilo(unittest.TestCase):
    def setUp(self):
        self.k0 = int(np.floor(np.log(50000) / LF.B))
        self.c = lambda j: float(np.exp((self.k0 + j + 0.5) * LF.B))       # centro della fascia j

    def candele(self, ore: list[int]):
        px = np.array([self.c(j) for j, n in enumerate(ore) for _ in range(n)])
        return px, px, px, np.ones(len(px))

    def test_poc_vah_val_su_fixture_nota(self):
        # 5 fasce con 1, 2, 10, 3, 1 ore (volume 1 l'una): POC = fascia 2; area di valore 70% di 17 = 11,9:
        # dal POC (10) si sale alla fascia 3 (3 > 2) e si arriva a 13 -> VAH = bordo alto della fascia 3, VAL = bordo basso della 2
        l5, l6 = LF.livelli_profilo(*self.candele([1, 2, 10, 3, 1]), px=self.c(2))
        self.assertAlmostEqual(l5[0], self.c(2), places=6)
        self.assertAlmostEqual(l5[1], float(np.exp((self.k0 + 4) * LF.B)), places=6)
        self.assertAlmostEqual(l5[2], float(np.exp((self.k0 + 2) * LF.B)), places=6)
        self.assertEqual(len(l6), 1)
        self.assertAlmostEqual(l6[0], self.c(2), places=6)

    def test_picchi_tpo_distanti(self):
        # secondo picco a 7 fasce (>= 4) dal primo; il picco a 2 fasce dal primo (fascia 4 a pari ore) non conta
        l5, l6 = LF.livelli_profilo(*self.candele([1, 2, 10, 3, 1, 0, 0, 0, 0, 5]), px=self.c(2))
        self.assertEqual([round(x, 4) for x in l6], [round(self.c(2), 4), round(self.c(9), 4)])
        # volume 22: POC 2 -> +3 (13) -> −1 (15) -> +4 a pari volume si sale (16 >= 15,4)
        self.assertAlmostEqual(l5[1], float(np.exp((self.k0 + 5) * LF.B)), places=6)
        self.assertAlmostEqual(l5[2], float(np.exp((self.k0 + 1) * LF.B)), places=6)

    def test_senza_volume_niente_l5_ma_l6(self):
        lo, hi, cl, _ = self.candele([1, 2, 10, 3, 1])
        l5, l6 = LF.livelli_profilo(lo, hi, cl, np.full(len(lo), np.nan), px=self.c(2))
        self.assertEqual(l5, [])
        self.assertEqual(len(l6), 1)


class TestTondi(unittest.TestCase):
    def test_multipli_di_5000(self):
        self.assertEqual(LF.tondi(47879.16), [40000.0, 45000.0, 50000.0, 55000.0])
        self.assertEqual(LF.tondi(100000.0), [float(x) for x in range(80000, 120001, 5000)])

    def test_tre_per_lato(self):
        r = LF.scegli("L4", [(v, LF._usd(v)) for v in LF.tondi(100000.0)], 101000.0)
        self.assertEqual([x["etichetta"] for x in r], ["115.000", "110.000", "105.000", "100.000", "95.000", "90.000"])
        self.assertEqual([x["lato"] for x in r], ["sopra"] * 3 + ["sotto"] * 3)


class TestRiserva(unittest.TestCase):
    def test_senza_orario_l5_l6_assenti_con_motivo(self):
        with mock.patch("builtins.print"):
            out = costruisci(h=False)
        fam = {x["id"]: x for x in out["famiglie"]}
        for k in ("L5", "L6"):
            self.assertEqual(fam[k]["livelli"], [])
            self.assertIn("non disponibili", fam[k]["nota"])
        for k in ("L1", "L4"):
            self.assertTrue(fam[k]["livelli"])
        # prezzo dalla chiusura giornaliera di ieri, non inventato
        self.assertAlmostEqual(out["prezzo"], round(float(giornaliero(orario())["close"].loc[T - pd.Timedelta(days=1)]), 2))

    def test_orario_incompleto_o_senza_volume(self):
        h = orario()
        buco = h[(h.index < T - pd.Timedelta(days=10)) | (h.index >= T - pd.Timedelta(days=5))]
        with mock.patch("builtins.print"):
            out = costruisci(h=buco)
        fam = {x["id"]: x for x in out["famiglie"]}
        self.assertEqual(fam["L5"]["livelli"], [])
        self.assertIn("ore su 720", fam["L5"]["nota"])
        h2 = h.copy()
        h2["quote_volume"] = np.nan
        with mock.patch("builtins.print"):
            out = costruisci(h=h2, src="Coinbase")
        fam = {x["id"]: x for x in out["famiglie"]}
        self.assertEqual(fam["L5"]["livelli"], [])
        self.assertIn("Volume orario non disponibile", fam["L5"]["nota"])
        self.assertIn("Coinbase", fam["L6"]["nota"])

    def test_riusa_le_candele_degli_avvisi(self):
        A._ULTIMO.clear()
        calls = []

        class R:
            def raise_for_status(self):
                pass

            def json(self):
                t0 = int((NOW.floor("h") - pd.Timedelta(hours=2)).timestamp() * 1000)
                return [[t0, "1", "2", "0.5", "1.5", "10", t0 + 1, "15.5", 1, "0", "0", "0"]]

        def get(url, params=None, timeout=None):
            calls.append(url)
            return R()

        h, src = A.hourly("BTC", NOW, get)
        self.assertEqual(src, "Binance spot")
        self.assertEqual(float(h["quote_volume"].iloc[0]), 15.5)                 # volume in USDT dalla colonna 7
        h2, src2 = A.hourly_giro("BTC", NOW + pd.Timedelta(minutes=20), get)
        self.assertEqual(len(calls), 1)                                         # nessun secondo download nello stesso giro
        pd.testing.assert_frame_equal(h, h2)
        A.hourly_giro("BTC", NOW + pd.Timedelta(hours=1), get)
        self.assertEqual(len(calls), 2)                                         # ora nuova: si riscarica
        A._ULTIMO.clear()


class TestAffidabilita(unittest.TestCase):
    def test_copia_allineata_allo_studio(self):
        src = STUDIO / "affidabilita_famiglie.json"
        if src.exists():
            self.assertEqual(json.loads(src.read_text()), aff())

    def test_frasi_prudenti(self):
        a = aff()
        for fam in ("L1", "L2", "L3", "L4", "L5", "L6"):
            x = LF.frase(fam, a)
            self.assertIn("nessun vantaggio dimostrato", x["frase"])
            self.assertIn("2018–2026", x["frase"])
            self.assertNotIn("funziona", x["frase"].lower())
            self.assertEqual(x["tenute_pct"], a["famiglie"][fam]["BTC"]["tutto"]["tenute_pct"])
            self.assertEqual(x["caso_pct"], a["famiglie"][fam]["BTC"]["placebo_tenute_pct_mediana"])
            self.assertEqual(x["test"], a["famiglie"][fam]["BTC"]["tutto"]["test"])
        l1 = LF.frase("L1", a)["frase"]
        self.assertEqual(l1, "Tiene nel 40% dei 302 test (incluse false rotture) contro il 43% di livelli casuali: "
                             "nessun vantaggio dimostrato (2018–2026).")
        self.assertIn("Pochi casi (67 test)", LF.frase("L3", a)["frase"])
        for fam in ("L1", "L2", "L3", "L4", "L5", "L6"):     # nessun dato sulle rotture che proseguono (revisione indipendente)
            fr = LF.frase(fam, a)["frase"]
            self.assertNotIn("100%", fr)
            self.assertNotIn("prosegu", fr)
            self.assertNotIn("ATR", fr)
        self.assertEqual(LF.frase("L1", {})["tenute_pct"], None)


class TestCoerenzaConLoStudio(unittest.TestCase):
    def test_stessi_livelli_di_livelli_fam(self):
        if not (STUDIO / "livelli_fam.py").exists():
            self.skipTest("studio non presente")
        sys.path.insert(0, str(STUDIO))
        import livelli_fam as LFr
        h = orario()
        hs = h.rename(columns={}).copy()
        hs["manca"] = False
        # un'ora mancante (come nello studio: esclusa dal profilo)
        hs.loc[hs.index[-100], "manca"] = True
        for t in (T, T - pd.Timedelta(days=17), T - pd.Timedelta(days=90)):
            hp = hs[hs.index < t]
            ref = LFr.livelli_giorno(hp, "BTC", t)
            d = LFr.giornaliero(hp)
            mio = LF.livelli_giorno(d, hp[~hp["manca"]], t)
            for fam in ("L1", "L2", "L3", "L4", "L5", "L6"):
                a = sorted(v for v, _ in mio[fam])
                b = sorted(ref[fam])
                self.assertEqual(len(a), len(b), f"{t.date()} {fam}")
                self.assertTrue(np.allclose(a, b, rtol=1e-12), f"{t.date()} {fam}: {a} {b}")


class TestNienteEffettiSuW32(unittest.TestCase):
    def test_non_modifica_gli_ingressi_ne_report_livelli(self):
        h = orario()
        f = giornaliero(h)
        f0, h0 = f.copy(), h.copy()
        px = float(f["close"].iloc[-1])
        s0 = copy.deepcopy(livelli.struttura(f, px))
        LF.build(f, now=NOW, h=h, src="Binance spot", scarica=False, aff=aff())
        pd.testing.assert_frame_equal(f, f0)
        pd.testing.assert_frame_equal(h, h0)
        self.assertEqual(livelli.struttura(f, px), s0)

    def test_modulo_solo_informativo_e_giro_isolato(self):
        src = (ROOT / "radar" / "livelli_famiglie.py").read_text()
        for vietato in ("telegram", "weekly", "strategy", "state.json", "_save_state", "send("):
            self.assertNotIn(vietato, src)
        self.assertNotRegex(src, r"(?m)^\s*(from|import)\s+\S*research")              # niente import da research/ a runtime
        cli = (ROOT / "radar" / "cli.py").read_text()
        self.assertIn('report["livelli_famiglie"] = _soft("famiglie di livelli (Grafico)"', cli)
        i_liv = cli.index('report["livelli"] = _soft(')
        i_fam = cli.index('report["livelli_famiglie"] = _soft(')
        self.assertGreater(i_fam, i_liv)                                        # dopo la mappa dei livelli, che non tocca
        self.assertLess(i_fam, cli.index("save_state(report)"))

    def test_errore_non_ferma_il_giro(self):
        from radar import cli
        with mock.patch("builtins.print"):
            self.assertIsNone(cli._soft("famiglie di livelli (Grafico)", lambda: LF.build(pd.DataFrame(
                columns=["open", "high", "low", "close"], index=pd.DatetimeIndex([])), now=NOW, scarica=False)))


if __name__ == "__main__":
    unittest.main()
