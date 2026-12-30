"""Dwell Levels (radar/dwell_levels.py e interruttore del Grafico in radar/pages/grafico_famiglie.js, 14/12/2026). Definizione dello
studio research/dwell_levels (PREREG par. 4, dl_levels.py): candele 15m perp chiuse prima della mezzanotte UTC (10 giorni), griglia
logaritmica dello 0,1%, profilo 0,5·TPO + 0,5·VP normalizzati, picco = massimo su ±5 fasce non piatto e sopra il 70° percentile,
scelta per altezza con distanza minima dell'1%. Le funzioni sono copiate in radar/: qui il confronto con l'originale su serie fisse.
Dati sintetici, niente rete."""
from __future__ import annotations

import importlib.util
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from radar import dwell_levels as dw

ROOT = Path(__file__).resolve().parents[1]
GF = (ROOT / "radar/pages/grafico_famiglie.js").read_text()
NODE = shutil.which("node")
NOW = pd.Timestamp("2026-12-14 08:20")
T0 = NOW.floor("D")
RICERCA = ROOT / "research" / "dwell_levels" / "dl_levels.py"


def ricerca():
    """Il modulo dello studio, caricato dal file (solo nei test: il tool non importa da research/)."""
    s = importlib.util.spec_from_file_location("dl_levels_ricerca", RICERCA)
    m = importlib.util.module_from_spec(s)
    sys.modules[s.name] = m                                                   # serve a @dataclass
    s.loader.exec_module(m)
    return m


def serie_chento(seed=0):
    """La serie dell'esempio di Chento dello studio (test_dl.py): soste a 44.282, 46.362, 47.832, 49.568, 51.682."""
    rng = np.random.default_rng(seed)
    piani = [44282, 46362, 47832, 49568, 51682]
    lo, hi = [], []
    for _ in range(4):
        for i, p in enumerate(piani):
            for _ in range(40):
                c = p * (1 + rng.uniform(-0.0006, 0.0006))
                lo.append(c * 0.9997)
                hi.append(c * 1.0003)
            if i + 1 < len(piani):
                lo.append(p)
                hi.append(piani[i + 1])
        lo.append(piani[0])
        hi.append(piani[-1])
    return np.array(lo), np.array(hi), piani


def passeggiata(n=1000, seed=7, px=47000.0):
    """Passeggiata casuale con volume variabile (serie fissa, seme fisso)."""
    rng = np.random.default_rng(seed)
    c = px * np.exp(np.cumsum(rng.normal(0, 0.002, n)))
    o = np.r_[px, c[:-1]]
    hi = np.maximum(o, c) * (1 + rng.uniform(0, 0.0015, n))
    lo = np.minimum(o, c) * (1 - rng.uniform(0, 0.0015, n))
    vol = rng.lognormal(16, 0.6, n)
    return lo, hi, c, vol


def candele_df(lo, hi, cl, vol, fine=T0) -> pd.DataFrame:
    """Candele 15m con l'ultima che apre 15 minuti prima di `fine`."""
    idx = pd.date_range(end=fine - pd.Timedelta(minutes=15), periods=len(lo), freq="15min")
    return pd.DataFrame({"high": hi, "low": lo, "close": cl, "quote_volume": vol}, index=idx)


@unittest.skipUnless(RICERCA.exists(), "research/dwell_levels/dl_levels.py assente")
class UgualeAlloStudio(unittest.TestCase):
    def test_stessi_parametri(self):
        from dataclasses import asdict
        R = ricerca()
        self.assertEqual(asdict(dw.LevelCfg()), asdict(R.LevelCfg()))
        self.assertEqual(asdict(dw.LevelCfg()), {"giorni": 10, "passo": 0.001, "fonte": "TPO+VP", "raggio": 0.005, "distanza": 0.01,
                                                "percentile": 70.0, "min_copertura": 0.90})

    def test_stesso_risultato_su_serie_fisse(self):
        R = ricerca()
        lo, hi, piani = serie_chento()
        a, b = dw.dwell_levels(lo, hi, np.ones(len(lo)) * 1e6), R.dwell_levels(lo, hi, np.ones(len(lo)) * 1e6)
        np.testing.assert_array_equal(a, b)
        self.assertEqual(len(a), 5)
        for p, x in zip(piani, a):
            self.assertLess(abs(x / p - 1), 0.0011)
        for seed in (1, 7, 42):
            lo, hi, _, vol = passeggiata(seed=seed)
            for fonte in ("TPO+VP", "TPO", "VP"):
                np.testing.assert_array_equal(dw.dwell_levels(lo, hi, vol, dw.LevelCfg(fonte=fonte)),
                                              R.dwell_levels(lo, hi, vol, R.LevelCfg(fonte=fonte)))
        P = np.full(60, 0.1)
        P[10], P[14], P[30], P[50] = 5.0, 4.0, 3.0, 0.15
        self.assertEqual(dw.picchi(P, 2, 10, 70), R.picchi(P, 2, 10, 70))

    def test_giro_come_lo_studio(self):
        """calcola() = finestra() + dwell_levels() dello studio sulla stessa serie (tutti i livelli, prima del tetto per lato)."""
        R = ricerca()
        lo, hi, cl, vol = passeggiata(n=1100, seed=3)
        c = candele_df(lo, hi, cl, vol)
        r = dw.calcola(c, NOW, per_lato=1000)
        t_ms = np.asarray((c.index - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1), np.int64)
        m = R.finestra(t_ms, int((T0 - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1)))
        atteso = R.dwell_levels(lo[m], hi[m], vol[m])
        self.assertEqual(sorted(o["prezzo"] for o in r["livelli"]), [round(float(v), 1) for v in atteso])
        self.assertEqual(r["n_candele"], 960)


class Definizione(unittest.TestCase):
    def test_distanza_minima_e_tetto_per_lato(self):
        lo, hi, cl, vol = passeggiata(n=960, seed=11)
        r = dw.calcola(candele_df(lo, hi, cl, vol), NOW, per_lato=1000)
        px = sorted(o["prezzo"] for o in r["livelli"])
        self.assertTrue(all(b / a - 1 >= 0.0099 for a, b in zip(px, px[1:])), px)   # almeno 1% (10 fasce dello 0,1%)
        r2 = dw.calcola(candele_df(lo, hi, cl, vol), NOW, per_lato=2)
        self.assertLessEqual(sum(o["lato"] == "sopra" for o in r2["livelli"]), 2)
        self.assertLessEqual(sum(o["lato"] == "sotto" for o in r2["livelli"]), 2)

    def test_nessun_dato_futuro_e_fissi_nel_giorno(self):
        lo, hi, cl, vol = passeggiata(n=1200, seed=5)
        c = candele_df(lo, hi, cl, vol, fine=T0 + pd.Timedelta(hours=10))   # 40 candele dopo la mezzanotte
        base = dw.calcola(c, NOW)
        dopo = c.copy()
        m = dopo.index >= T0                                                  # candele del giorno: non contano
        dopo.loc[m, ["high", "low", "close"]] = [[60100.0, 59900.0, 60000.0]] * int(m.sum())
        self.assertEqual(dw.calcola(dopo, NOW), base)
        self.assertEqual(dw.calcola(c, T0 + pd.Timedelta(hours=23)), base)   # stesso giorno: stessi livelli
        self.assertEqual(base["al"], T0.strftime("%Y-%m-%d %H:%M"))

    def test_copertura_minima(self):
        lo, hi, cl, vol = passeggiata(n=800, seed=5)
        with self.assertRaises(ValueError):
            dw.calcola(candele_df(lo, hi, cl, vol), NOW)


class Giro(unittest.TestCase):
    """Fonti: Binance perp (quote volume, k[7]); riserva OKX swap (volCcyQuote, k[7]; solo candele confermate)."""
    def _get(self, binance=True, okx=True):
        lo, hi, cl, vol = passeggiata(n=1000, seed=9)
        c = candele_df(lo, hi, cl, vol)
        ms = lambda t: int((t - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1))   # noqa: E731

        class Resp:
            def __init__(self, js, st=200):
                self.js, self.status_code = js, st

            def raise_for_status(self):
                if self.status_code >= 400:
                    raise RuntimeError("HTTP")

            def json(self):
                return self.js

        def get(url, params=None, timeout=None):
            if "binance" in url:
                if not binance:
                    return Resp({}, 451)
                end = params["endTime"]
                rows = [[ms(t), "0", str(h), str(lo_), str(cl_), "1", ms(t) + 899999, str(v)]
                        for t, (h, lo_, cl_, v) in c.iterrows() if ms(t) <= end]
                return Resp(rows[-params["limit"]:])
            if not okx:
                return Resp({}, 500)
            after = params["after"]
            rows = [[str(ms(t)), "0", str(h), str(lo_), str(cl_), "1", "1", str(v), "1"]
                    for t, (h, lo_, cl_, v) in c.iterrows() if ms(t) < after][::-1][:300]
            return Resp({"data": rows})
        return get, c

    def test_binance_perp(self):
        get, c = self._get()
        out = dw.giro(NOW, get)
        self.assertEqual(out["fonte"], "Binance perp")
        self.assertIsNone(out["nota_dati"])
        self.assertTrue(out["livelli"])
        self.assertEqual(out["valido_per"], "2026-12-14")
        self.assertIn("lezione 140", out["nota"])
        self.assertEqual(out["livelli"], dw.calcola(c, NOW)["livelli"])

    def test_riserva_okx_dichiarata(self):
        from radar import alc
        vecchio, alc._sleep = alc._sleep, lambda s: None
        try:
            get, c = self._get(binance=False)
            out = dw.giro(NOW, get)
        finally:
            alc._sleep = vecchio
        self.assertEqual(out["fonte"], "OKX swap")
        self.assertIn("riserva", out["nota_dati"])
        self.assertEqual(out["livelli"], dw.calcola(c, NOW)["livelli"])

    def test_senza_fonti_mai_eccezioni(self):
        get, _ = self._get(binance=False, okx=False)
        out = dw.giro(NOW, get)
        self.assertEqual(out["livelli"], [])
        self.assertIn("non disponibili", out["nota_dati"])

    def test_nel_grafico_json(self):
        from radar.dashboard import split
        r, files = split({"dwell_levels": {"asset": "BTC", "livelli": []}, "breve": {"x": 1}, "grafico_breve": {}, "previsioni_breve": {}})
        self.assertNotIn("dwell_levels", r)
        self.assertEqual(json.loads(files["grafico.json"])["dwell_levels"], {"asset": "BTC", "livelli": []})
        for k in ("breve", "grafico_breve", "previsioni_breve"):           # vista Breve tolta: niente in pagina né file a parte
            self.assertNotIn(k, r)
        self.assertNotIn("grafico_breve.json", files)


class Storico(unittest.TestCase):
    """«Tutti i livelli, anche passati» (15/12/2026): data/dwell_storico.json, segmenti [prezzo, dal, al] in giorni UTC."""
    def test_unisci_prolunga_apre_chiude(self):
        seg = []
        dw.unisci_giorno(seg, 10, [100.0, 200.0])
        dw.unisci_giorno(seg, 11, [100.05, 300.0])          # 100 → 100,05 entro una fascia: stesso segmento; 200 si chiude
        dw.unisci_giorno(seg, 13, [100.05])                 # giorno 12 mancante: segmento nuovo
        self.assertEqual([q[1:] for q in seg], [[10, 11], [10, 10], [11, 11], [13, 13]])
        self.assertEqual(seg[0][0], 100.0)                  # round(100.05, 1)
        self.assertEqual(seg[1][0], 200.0)

    def test_fuori_tolleranza_apre_segmento_e_idempotente(self):
        seg = []
        dw.unisci_giorno(seg, 1, [100.0])
        dw.unisci_giorno(seg, 2, [100.2])                   # 0,2% > una fascia: livello diverso
        self.assertEqual([q[1:] for q in seg], [[1, 1], [2, 2]])
        dw.unisci_giorno(seg, 2, [500.0])                   # giorno già presente: nessuna modifica
        self.assertEqual(len(seg), 2)

    def test_un_livello_non_prolunga_due_segmenti(self):
        seg = []
        dw.unisci_giorno(seg, 1, [100.0, 100.08])
        dw.unisci_giorno(seg, 2, [100.04])
        self.assertEqual(sorted(q[1:] for q in seg), [[1, 1], [1, 2]])

    def test_giro_aggiorna_file_e_manda_i_passati(self):
        get, c = Giro._get(Giro(), binance=True)
        with tempfile.TemporaryDirectory() as t:
            g = int((NOW.floor("D") - pd.Timestamp(0)) // pd.Timedelta(days=1))
            (Path(t) / dw.STORICO).write_text(json.dumps({"segmenti": [[47000.0, g - 30, g - 20]], "ultimo": g - 1}))
            out = dw.giro(NOW, get, data_dir=t)
            st = json.loads((Path(t) / dw.STORICO).read_text())
            self.assertEqual(st["ultimo"], g)
            self.assertEqual(len(st["segmenti"]), 1 + dw.calcola(c, NOW)["n_definizione"])   # tutti i livelli, non solo i mostrati
            self.assertEqual(out["storico"], [[47000.0, g - 30, g - 20]])                     # quelli di oggi sono le linee intere
            self.assertNotIn("_tutti", out)
            dw.giro(NOW, get, data_dir=t)                                                        # secondo giro dello stesso giorno
            self.assertEqual(json.loads((Path(t) / dw.STORICO).read_text()), st)

    def test_senza_data_dir_nessun_file(self):
        get, _ = Giro._get(Giro())
        out = dw.giro(NOW, get)
        self.assertNotIn("storico", out)
        self.assertNotIn("_tutti", out)

    def test_storico_nel_repo(self):
        st = json.loads((ROOT / "data" / dw.STORICO).read_text())
        seg = st["segmenti"]
        self.assertGreater(len(seg), 2000)
        self.assertTrue(all(len(q) == 3 and q[0] > 0 and q[1] <= q[2] <= st["ultimo"] for q in seg))
        self.assertEqual(min(q[1] for q in seg), 18271)                                         # 10/01/2020, primo giorno della cache


class Zone(unittest.TestCase):
    """Zone storiche (16/12/2026): giorni in lista sommati per fascia logaritmica fissa dell'1%, soglia 20 giorni, nessun dato futuro."""
    def test_somma_giorni_e_mediana_pesata(self):
        seg = [[100.3, 1, 10], [100.8, 20, 34], [100.5, 40, 40]]          # stessa fascia dell'1% (1,01^463 ≈ 100,17): 10 + 15 + 1 giorni
        z = dw.zone_storiche(seg, 100)
        self.assertEqual(z, [{"prezzo": 100.8, "giorni": 26, "volte": 3, "ultimo": 40}])   # mediana pesata: 100,8 ha 15 giorni su 26
        self.assertEqual(dw.zone_storiche([[100.0, 1, 15], [100.3, 1, 15]], 100), [])     # 100 è nella fascia sotto: 15 + 15 separati

    def test_soglia(self):
        seg = [[100.0, 1, 19], [500.0, 1, 20]]
        self.assertEqual([o["prezzo"] for o in dw.zone_storiche(seg, 100)], [500.0])       # 19 giorni: sotto i 20
        self.assertEqual(len(dw.zone_storiche(seg, 100, min_giorni=19)), 2)

    def test_fasce_fisse(self):
        b = math.log(1.01)
        lo, hi = math.exp(5000 * b) * 1.0001, math.exp(5001 * b) * 1.0001              # fasce 5000 e 5001, vicine ma separate
        z = dw.zone_storiche([[lo, 1, 15], [hi, 1, 15]], 100)
        self.assertEqual(z, [])                                                          # 15 + 15 non si sommano fra fasce diverse
        z = dw.zone_storiche([[lo, 1, 15], [lo * 1.005, 1, 15]], 100)
        self.assertEqual(len(z), 1)
        self.assertEqual(z[0]["giorni"], 30)
        self.assertEqual([o["prezzo"] for o in dw.zone_storiche([[300.0, 1, 30], [100.0, 1, 30], [200.0, 1, 30]], 100)], [100.0, 200.0, 300.0])

    def test_nessun_dato_futuro(self):
        seg = [[100.0, 1, 15], [100.0, 50, 60], [100.0, 18, 40]]   # il secondo inizia dopo il giorno 30; il terzo è a cavallo
        z = dw.zone_storiche(seg, 30)
        self.assertEqual(z, [{"prezzo": 100.0, "giorni": 15 + 13, "volte": 2, "ultimo": 30}])

    def test_dati_non_validi_mai_eccezioni(self):
        self.assertEqual(dw.zone_storiche(None, 10), [])
        self.assertEqual(dw.zone_storiche([[0, 1, 30], [-5, 1, 30], ["x", 1, 2], [100.0, 9, 3], [1], None, [float("nan"), 1, 40]], 100), [])
        self.assertEqual(dw.zone_storiche([[100.0, 1, 30]], "x"), [])

    def test_giro_manda_le_zone(self):
        get, c = Giro._get(Giro(), binance=True)
        with tempfile.TemporaryDirectory() as t:
            g = int((NOW.floor("D") - pd.Timestamp(0)) // pd.Timedelta(days=1))
            (Path(t) / dw.STORICO).write_text(json.dumps({"segmenti": [[47000.0, g - 30, g - 1], [9000.0, g - 5, g - 1]], "ultimo": g - 1}))
            out = dw.giro(NOW, get, data_dir=t)
            self.assertEqual([o["prezzo"] for o in out["zone"]], [47000.0])
            self.assertEqual(out["zone"][0]["giorni"], 30)

    def test_storico_reale(self):
        st = json.loads((ROOT / "data" / dw.STORICO).read_text())
        z = dw.zone_storiche(st["segmenti"], st["ultimo"])
        self.assertTrue(60 <= len(z) <= 250, len(z))
        self.assertTrue(all(o["giorni"] >= 20 for o in z))
        self.assertEqual([o["prezzo"] for o in z], sorted(o["prezzo"] for o in z))


class Interruttore(unittest.TestCase):
    def test_interruttore_on_off_ricordato(self):
        self.assertIn('dw.id = "gxDwSw"', GF)
        self.assertIn('dw.setAttribute("aria-pressed", String(dwOn && dwUsa()))', GF)   # filtro come gli altri della riga #gxSw
        self.assertIn('KDW = "radarDwell"', GF)
        self.assertIn('let dwOn = false, dwAll = false; try { const v = localStorage.getItem(KDW); dwOn = v === "1" || v === "2"; dwAll = v === "2"; } catch (_) {}', GF)
        self.assertIn('try { localStorage.setItem(KDW, !dwOn ? "0" : dwAll ? "2" : "1"); } catch (_) {}', GF)
        self.assertIn('const sw = $("gxSw"); if (sw) sw.insertBefore(dw, sw.firstChild);', GF)   # in testa alla riga dei filtri (21/12)
        self.assertIn("lineStyle: o.sty != null ? o.sty : 3", GF)              # linee orizzontali continue (sty: 0)
        self.assertIn('tag: "DW"', GF)                                         # etichetta: DW + prezzo

    def test_nota_obbligatoria(self):
        nota = ("Livelli dove il prezzo è rimasto più a lungo (10 giorni). Mappa, non segnale: nei test (lezione 140) i livelli di tempo e "
                "volume al prezzo hanno tenuto quanto livelli casuali. Studio della strategia \\\"da livello a livello\\\" in corso.")
        self.assertIn(f'const NOTA_DW = "{nota}";', GF)
        self.assertEqual(dw.NOTA, nota.replace('\\"', '"'))

    @unittest.skipUnless(NODE, "node non disponibile")
    def test_parser(self):
        js = (f"const {{ parseDw }} = require({json.dumps(str(ROOT / 'radar/pages/grafico_famiglie.js'))});\n"
              "console.log(JSON.stringify([parseDw({asset: 'BTC', livelli: [{prezzo: 47000, fonte: 'TPO', ore: 5}, {prezzo: 'x'}, {prezzo: 48000}, {prezzo: 47000}]}),"
              " parseDw({asset: 'ETH', livelli: []}), parseDw(null), parseDw({asset: 'BTC', livelli: [], nota_dati: 'giù'}),"
              " parseDw({asset: 'BTC', livelli: [], storico: [[47000, 1, 3], [0, 1, 2], [48000, 5, 4], [49000, 1.5, 2], 'x', [50000, 7, 7]]}),"
              " parseDw({asset: 'BTC', livelli: [], zone: [{prezzo: 50000, giorni: 30, volte: 4, ultimo: 9}, {prezzo: 47000, giorni: 20, ultimo: 5},"
              " {prezzo: 0, giorni: 30, ultimo: 1}, {prezzo: 1, giorni: 2.5, ultimo: 1}, {prezzo: 2, giorni: 30}, 'x', null]})]));")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.js"
            p.write_text(js)
            out = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        a, eth, nul, vuoto, sto, zon = json.loads(out.stdout)
        self.assertEqual(sto["storico"], [[47000, 1, 3], [50000, 7, 7]])
        self.assertEqual(zon["zone"], [{"prezzo": 47000, "giorni": 20, "volte": None, "ultimo": 5}, {"prezzo": 50000, "giorni": 30, "volte": 4, "ultimo": 9}])
        self.assertEqual(a["zone"], [])
        self.assertEqual(a["storico"], [])
        self.assertEqual([o["prezzo"] for o in a["livelli"]], [48000, 47000])
        self.assertIsNone(eth)
        self.assertIsNone(nul)
        self.assertEqual(vuoto["notaDati"], "giù")


if __name__ == "__main__":
    unittest.main()
