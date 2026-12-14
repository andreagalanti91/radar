"""Monitor di breve termine (radar/breve.py): trend, spinta in σ, stato squeeze, livelli e distanze, dati mancanti. Dati sintetici,
niente rete (get finto). Più la pagina #breve del template: nota obbligatoria, niente frasi d'ingresso, voce di menu solo con i dati."""
import json
import math
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from radar import breve

ROOT = Path(__file__).resolve().parents[1]
NOW = pd.Timestamp("2026-12-09 18:20")


def ore(n=800, end=NOW, step=0.0, noise=0.004, seed=1, p0=50000.0):
    """n candele orarie chiuse fino a `end` (esclusa l'ora in corso), passo log `step` più rumore."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(end=end.floor("h") - pd.Timedelta(hours=1), periods=n, freq="h")
    lr = step + rng.normal(0, noise, n)
    c = p0 * np.exp(np.cumsum(lr))
    o = np.r_[p0, c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.001, "low": np.minimum(o, c) * 0.999, "close": c}, index=idx)


class TestTrend(unittest.TestCase):
    def test_rialzo_ribasso_misto(self):
        self.assertEqual(breve.trend(ore(200, step=0.002, noise=0.0005))["stato"], "rialzo")
        self.assertEqual(breve.trend(ore(200, step=-0.002, noise=0.0005))["stato"], "ribasso")
        h = ore(200, step=0.002, noise=0.0005)
        h.iloc[-1, h.columns.get_loc("close")] = h["close"].iloc[-30]   # chiusura sotto la EMA 20 ma EMA 20 > EMA 50
        t = breve.trend(h)
        self.assertEqual(t["stato"], "misto")
        self.assertFalse(t["sopra20"])

    def test_momentum_10_candele(self):
        h = ore(100, step=0.001, noise=0.0)
        t = breve.trend(h)
        self.assertAlmostEqual(t["mom_pct"], (math.exp(0.01) - 1) * 100, places=2)

    def test_poche_candele(self):
        self.assertIsNone(breve.trend(ore(breve.MIN_CANDELE - 1)))
        self.assertIsNone(breve.trend(None))

    def test_4h_solo_blocchi_completi(self):
        h = ore(10, end=pd.Timestamp("2026-12-09 10:30"))   # 00..09: blocchi 00–03 e 04–07 completi, 08–09 no
        c4 = breve.a4h(h)
        self.assertEqual(list(c4.loc["2026-12-09"].index.hour), [0, 4])
        self.assertTrue((c4.index.hour % 4 == 0).all())
        self.assertNotIn(pd.Timestamp("2026-12-09 08:00"), c4.index)
        b = c4.loc[pd.Timestamp("2026-12-09 04:00")]
        x = h.loc["2026-12-09 04:00":"2026-12-09 07:00"]
        self.assertEqual(b["high"], x["high"].max())
        self.assertEqual(b["close"], x["close"].iloc[-1])


class TestSpinta(unittest.TestCase):
    def test_definizione_dello_studio(self):
        h = ore(800, noise=0.005, seed=3)
        sp = breve.spinta(h)
        t = h.index[-1]
        lr = np.log(h["close"]).diff()
        D = t.normalize()
        s = lr[(lr.index >= D - pd.Timedelta(days=30)) & (lr.index < D)].std()
        atteso = math.log(h["close"].iloc[-1] / h["close"].loc[t - pd.Timedelta(hours=4)]) / (s * 2)
        self.assertAlmostEqual(sp["sigma"], round(atteso, 2), places=2)
        self.assertEqual(sp["n_sigma"], 720)

    def test_spinta_forte(self):
        h = ore(800, noise=0.004, seed=4)
        h.iloc[-4:, h.columns.get_loc("close")] = h["close"].iloc[-5] * np.array([1.01, 1.02, 1.03, 1.04])
        self.assertGreater(breve.spinta(h)["sigma"], 2)

    def test_sigma_con_poche_ore(self):
        self.assertIsNone(breve.spinta(ore(500)))         # meno di 600 ore nei 30 giorni prima
        h = ore(800)
        self.assertIsNone(breve.spinta(h.drop(h.index[-5])))   # manca la chiusura di 4 ore prima
        self.assertIsNone(breve.spinta(None))


class TestSqueeze(unittest.TestCase):
    def test_stati(self):
        sp, oi, fu = {"sigma": 2.3}, {"var4h_pct": 1.2}, {"ultimo": -0.00001}
        self.assertTrue(breve.squeeze(sp, oi, fu)["stato"])
        self.assertFalse(breve.squeeze({"sigma": 1.9}, oi, fu)["stato"])
        self.assertFalse(breve.squeeze(sp, {"var4h_pct": -0.1}, fu)["stato"])
        self.assertFalse(breve.squeeze(sp, oi, {"ultimo": 0.0001})["stato"])
        self.assertTrue(breve.squeeze(sp, oi, {"ultimo": 0.0})["stato"])     # funding ≤ 0 comprende lo zero
        self.assertEqual(breve.squeeze(sp, oi, fu)["lezione"], 144)

    def test_dati_mancanti(self):
        q = breve.squeeze({"sigma": 2.5}, None, {"ultimo": -1e-5})
        self.assertIsNone(q["stato"])                                       # non valutabile, mai inventato
        self.assertIsNone(q["condizioni"]["oi"])
        self.assertFalse(breve.squeeze({"sigma": 1.0}, None, None)["stato"])  # una condizione già falsa basta


class TestLivelli(unittest.TestCase):
    def test_giorno_e_settimana(self):
        h = ore(800)
        lv = {l["nome"]: l for l in breve.giorno_settimana(h, NOW)}   # NOW = mercoledì 09/12
        ieri = h.loc["2026-12-08"]
        self.assertEqual(lv["Massimo di ieri"]["prezzo"], round(ieri["high"].max(), 2))
        self.assertEqual(lv["Minimo di ieri"]["prezzo"], round(ieri["low"].min(), 2))
        sett = h.loc["2026-11-30":"2026-12-06"]                       # lunedì–domenica precedenti
        self.assertEqual(lv["Massimo della settimana scorsa"]["prezzo"], round(sett["high"].max(), 2))
        self.assertEqual(lv["Minimo della settimana scorsa"]["da"], "2026-11-30")

    def test_giorno_incompleto_non_inventato(self):
        h = ore(800)
        h = h.drop(h.loc["2026-12-08 00:00":"2026-12-08 10:00"].index)
        nomi = [l["nome"] for l in breve.giorno_settimana(h, NOW)]
        self.assertNotIn("Massimo di ieri", nomi)
        self.assertIn("Massimo della settimana scorsa", nomi)
        self.assertEqual(breve.giorno_settimana(None, NOW), [])

    def test_distanze_pct_e_atr(self):
        out = breve.distanze([{"nome": "a", "prezzo": 51000}, {"nome": "b", "prezzo": 48000}, {"nome": "x", "prezzo": None}], 50000, 500)
        self.assertEqual([o["nome"] for o in out], ["a", "b"])
        self.assertEqual(out[0]["dist_pct"], 2.0)
        self.assertEqual(out[0]["dist_atr"], 2.0)
        self.assertEqual(out[1]["dist_pct"], -4.0)
        self.assertEqual(out[1]["dist_atr"], -4.0)
        self.assertIsNone(breve.distanze([{"prezzo": 1}], 2, None)[0]["dist_atr"])

    def test_atr(self):
        c = pd.DataFrame({"high": [11.0] * 15, "low": [9.0] * 15, "close": [10.0] * 15})
        self.assertEqual(breve.atr(c), 2.0)
        self.assertIsNone(breve.atr(c.iloc[:14]))

    def test_cluster_hyperliquid(self):
        t = NOW.tz_localize("UTC").timestamp()
        pos = lambda a, side, liq, btc: {"side": side, "btc": btc, "liq": liq, "acct": a, "ex": "hl", "ts": t}
        st = {"last_hour": "2026-12-09T18", "acc": {
            "0xa": {"t": t, "p": [pos("0xa", "short", 52000, 60)]},          # ~3,1 M$ sopra
            "0xb": {"t": t, "p": [pos("0xb", "long", 47500, 80)]},           # ~4 M$ sotto
            "0xc": {"t": t - 10 * 3600, "p": [pos("0xc", "long", 49500, 500)]}}}   # lettura vecchia: scartata
        hl = breve.hl_livelli(st, 50000, t)
        self.assertAlmostEqual(hl["sopra"]["price"], 52000, delta=150)
        self.assertAlmostEqual(hl["sotto"]["price"], 47500, delta=150)
        self.assertEqual(hl["conti"], 2)
        self.assertIsNone(breve.hl_livelli(None, 50000, t))


class TestFundingOI(unittest.TestCase):
    def test_funding(self):
        idx = pd.date_range("2026-11-25 00:00", "2026-12-09 16:00", freq="8h")
        cz = pd.DataFrame({"BTC": np.linspace(0.0001, -0.00002, len(idx)), "ETH": 0.00005}, index=idx)
        live = pd.DataFrame({"asset": ["BTC", "BTC"], "binance": [1e-5, -3e-5]},
                            index=pd.to_datetime(["2026-12-09 10:00", "2026-12-09 18:04"]))
        f = breve.funding(cz, "BTC", NOW, live)
        self.assertAlmostEqual(f["ultimo"], cz["BTC"].iloc[-1])
        self.assertEqual(f["n7"], 21)
        self.assertAlmostEqual(f["media7"], cz["BTC"].iloc[-21:].mean())
        self.assertEqual(f["live"], -3e-5)
        self.assertIsNone(breve.funding(cz, "ETH", NOW, live)["live"])    # campione orario solo per l'asset giusto
        self.assertIsNone(breve.funding(cz, "SOL", NOW))
        self.assertIsNone(breve.funding(None, "BTC", NOW))
        vecchio = breve.funding(cz, "BTC", NOW + pd.Timedelta(hours=5), live)
        self.assertIsNone(vecchio["live"])                                 # più vecchio di 3 ore: non mostrato

    def test_oi(self):
        idx = pd.date_range(end=NOW.floor("h"), periods=30, freq="h")
        oi = pd.Series(np.linspace(100, 129, 30), index=idx)
        v = breve.oi_var(oi, NOW)
        self.assertAlmostEqual(v["var4h_pct"], (129 / 125 - 1) * 100, places=2)
        self.assertAlmostEqual(v["var24h_pct"], (129 / 105 - 1) * 100, places=2)
        self.assertIsNone(breve.oi_var(oi.iloc[-10:], NOW)["var24h_pct"])
        self.assertIsNone(breve.oi_var(None, NOW))


class _Resp:
    def __init__(self, j):
        self.j = j

    def raise_for_status(self):
        pass

    def json(self):
        return self.j


class TestGiro(unittest.TestCase):
    def _get(self, url, params=None, timeout=None):
        if "okx" in url:
            idx = pd.date_range(end=NOW.floor("h"), periods=30, freq="h")
            return _Resp({"data": [[str(int(t.timestamp() * 1000)), "0", str(100 + i), "0"] for i, t in enumerate(idx)][::-1]})
        if "binance" in url:
            h = ore(200, end=NOW + pd.Timedelta(minutes=15), noise=0.001)
            idx = pd.date_range(end=NOW.floor("15min"), periods=200, freq="15min")
            return _Resp([[int(t.timestamp() * 1000), o, hh, l, c, 0] for t, (o, hh, l, c) in zip(idx, h[["open", "high", "low", "close"]].to_numpy())])
        raise ConnectionError("rete finta")

    def test_giro_completo_e_json(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            idx = pd.date_range("2026-12-01", "2026-12-09 16:00", freq="8h")
            pd.DataFrame({"time": idx, "BTC": -1e-5, "ETH": 2e-5}).to_csv(d / "cz_funding_8h.csv", index=False)
            out = breve.giro(None, None, NOW, data_dir=d, get=self._get, hourly=lambda a, n: (ore(800, seed=7), "test"))
        json.dumps(out, allow_nan=False)                                   # nessun NaN nel report
        self.assertIn("lezione 144", out["nota"])
        b = out["asset"]["BTC"]
        self.assertTrue(b["ok"])
        self.assertEqual(set(b["trend"]), {"15m", "1h", "4h"})
        self.assertIsNotNone(b["trend"]["15m"])
        self.assertIsNotNone(b["spinta"])
        self.assertEqual(b["funding"]["ultimo"], -1e-5)
        self.assertGreater(b["oi"]["var4h_pct"], 0)
        self.assertIn("livelli Hyperliquid non disponibili", b["note"])    # nessun hl_state.json
        self.assertTrue(all("dist_atr" in l for l in b["livelli"]))
        self.assertTrue(out["asset"]["ETH"]["ok"])

    def test_tutto_mancante_mai_eccezioni(self):
        def rotto(*a, **k):
            raise ConnectionError("nessuna rete")
        with tempfile.TemporaryDirectory() as d:
            out = breve.giro(None, None, NOW, data_dir=d, get=rotto, hourly=lambda a, n: (None, None))
        for a in ("BTC", "ETH"):
            x = out["asset"][a]
            self.assertFalse(x["ok"])
            self.assertIsNone(x["prezzo"])
            self.assertIsNone(x["squeeze"]["stato"])
            self.assertIn("candele orarie non disponibili", x["note"])
        json.dumps(out, allow_nan=False)


class TestPagina(unittest.TestCase):
    T = (ROOT / "radar" / "dashboard_template.html").read_text()

    def test_nota_e_niente_segnali(self):
        T = self.T
        self.assertIn('<div class="view" id="v-breve" hidden>', T)
        # nota «Monitor … lezione 144» in una riga (12/12/2026): sul telefono resta «Monitor, non un segnale (lezione 144)»
        nota = re.search(r'<p class="scInfo brOne" id="brNote">(.*?)</p>', T, re.S).group(1)
        self.assertIn("<b>Monitor</b>, non un segnale", nota)
        self.assertIn("nessun setup ha superato i test", nota)
        self.assertIn("lezione 144</a>)", nota)
        parte = re.search(r"/\*@parte:breve\*/(.*?)/\*@fine:breve\*/", T, re.S).group(1)
        for w in ("entra ora", "Entra ora", "compra ora", "vendi ora", "▲", "▼", "↑", "↓"):
            self.assertNotIn(w, parte)
        self.assertIn("non un suggerimento d'ingresso", parte)
        self.assertIn('localStorage.setItem(KEY', parte)
        self.assertIn("try { localStorage", parte)

    def test_pochi_dati_in_vista(self):
        """Vista essenziale (12/12/2026): prezzo, tre pillole di trend, flussi in una riga, 2 livelli chiave sopra e 2 sotto;
        dettaglio, tutti i livelli, calcolatore e registro in richiudibili chiusi (nessun «open» nel markup)."""
        T = self.T
        v = T[T.index('<div class="view" id="v-breve" hidden>'):T.index('<!-- ============ GRAFICO')]
        for d in ("brStatoD", "brLivD", "gbFull", "gbRules", "brCalc", "brReg", "brRules"):
            self.assertRegex(v, rf'<details class="[^"]*" id="{d}">')
        self.assertNotRegex(v, r"<details[^>]* open")
        parte = re.search(r"/\*@parte:breve\*/(.*?)/\*@fine:breve\*/", T, re.S).group(1)
        self.assertIn("slice(0, 2)", parte[parte.index("function keyLv("):])
        self.assertIn('l.tipo === "liq_hl" ? 0 : l.tipo === "trailing" ? 1 : l.tipo === "cono" ? 2 : l.tipo === "giorno" ? 3', parte)   # 14/12/2026: cono al posto dell'ALC
        self.assertIn("st.calcOpen = D.open; save();", parte)            # calcolatore: stato in localStorage (save ha il try/catch)
        self.assertIn('q.stato === true ? `<span class="k-pill warn"', parte)   # squeeze: etichetta solo se vero

    def test_voce_solo_con_i_dati(self):
        self.assertIn('[BREVE_ON && !!R.breve, "breve", "brv", "Breve", "grafico"]', self.T)
        self.assertIn('<symbol id="i-brv"', self.T)
        self.assertNotIn('href="#breve"', self.T.split("<script>\nconst R =")[0])   # voce aggiunta dal JS, non nel markup


if __name__ == "__main__":
    unittest.main()


class TestBreveNonUsaIlDiarioDiW32(unittest.TestCase):
    """La pagina Breve non propone un /entrato precompilato dal calcolatore: spiega la parola chiave «breve» del diario
    (radar/journal.py), che tiene le operazioni brevi fuori dal confronto con W3.2 e dai promemoria di conferma."""

    def test_nessun_comando_entrato_precompilato(self):
        from pathlib import Path
        s = Path(__file__).resolve().parent.parent.joinpath("radar", "dashboard_template.html").read_text()
        a = s.index("function regDraw(")
        b = s.index("function drawRules(")
        blocco = s[a:b]
        self.assertNotIn("const cmd = `/entrato", blocco)
        self.assertNotIn("brCopy", blocco)
        self.assertIn("aggiungi <b>breve</b> ai comandi del bot", blocco)
        self.assertIn("R.breve.registro", blocco)
        self.assertNotIn("oggi registra solo W3.2", blocco)


class TestNotaLivelliHyperliquid(unittest.TestCase):
    def test_nota_eth_non_dice_piu_solo_btc(self):
        s = Path(__file__).resolve().parent.parent.joinpath("radar", "dashboard_template.html").read_text()
        self.assertNotIn("il registratore del tool legge solo BTC", s)
        self.assertIn("Livelli di liquidazione Hyperliquid non disponibili per", s)
