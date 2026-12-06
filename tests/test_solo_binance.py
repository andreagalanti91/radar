"""Registro in avanti «solo Binance» (radar/solo_binance.py): stessa definizione dello studio research/delta_volume/, senza rete.

Dati di prova in tests/dati_solo_binance/ (vedi crea_dati.py): zip originali data.binance.vision del perp (02-05/12/2026) e
dello spot (03-04/12), trade sintetici Bybit (solo 03/12: il 04/12 «non ancora pubblicato») e OKX ricostruiti dagli aggregati
al minuto dello studio, eventi attesi copiati da research/delta_volume/risultati/eventi.csv.
"""
import csv
import gzip
import io
import json
import math
import re
import shutil
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path

import numpy as np

from radar import solo_binance as sb

QUI = Path(__file__).resolve().parent
DATI = QUI / "dati_solo_binance"
RADICE = QUI.parent
# ultimo evento CONTATO per soglia nello studio prima del 03/12/2026 (research/delta_volume/risultati/eventi.csv)
SEMI_0312 = {"6": "2026-12-02 21:45", "10": "2026-12-01 22:37", "15": "2026-11-29 08:22"}


class Risposta:
    def __init__(self, b):
        self.content = b

    def iter_content(self, n):
        for i in range(0, len(self.content), n):
            yield self.content[i:i + n]

    def close(self):
        pass

    def json(self):
        return json.loads(self.content)


class FontiFile(sb.Fonti):
    """Fonti lette dalla cartella dei dati di prova; un file assente vale come 404. `blocco` = byte per pezzo dello streaming."""

    def __init__(self, cartella=DATI, assenti=(), blocco=None):
        super().__init__()
        self.cartella = Path(cartella)
        self.assenti = set(assenti)
        self.chiamate = []
        self.blocco = blocco

    def _get(self, url, stream=False, params=None):
        self.chiamate.append(url)
        nome = url.rsplit("/", 1)[1]
        if "futures/um" in url:
            nome = "perp_" + nome
        elif "/spot/" in url:
            nome = "spot_" + nome
        p = self.cartella / nome
        if nome in self.assenti or "data-api" in url or not p.exists():
            return None
        r = Risposta(p.read_bytes())
        if self.blocco:
            orig = r.iter_content
            r.iter_content = lambda n: orig(self.blocco)
        return r


def giro(*a, **k):
    """sb.giro senza il log a schermo (il log del modulo resta visibile nel giro vero)."""
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return sb.giro(*a, **k)


def prepara(cartella, ultimo="2026-12-02", semi=SEMI_0312):
    """Stato come se il registro fosse arrivato al giorno `ultimo` con la de-sovrapposizione dello studio."""
    st = sb.stato_iniziale(date(2026, 12, 3))
    st["ultimo_giorno"] = ultimo
    st["ultimi_eventi"] = dict(semi)
    Path(cartella).mkdir(parents=True, exist_ok=True)
    (Path(cartella) / "stato.json").write_text(json.dumps(st))


def leggi(cartella):
    with open(Path(cartella) / "eventi.csv", newline="") as f:
        return {r["t"]: r for r in csv.DictReader(f)}


class TestStudio(unittest.TestCase):
    """Stessi eventi, z, delta, close e esiti dello studio sui giorni reali 03-04/12/2026."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        prepara(cls.tmp)
        cls.fonti = FontiFile(blocco=97)    # streaming a pezzi piccoli: righe spezzate fra un blocco e l'altro
        cls.ris = giro(Path(cls.tmp), fonti=cls.fonti, oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        cls.righe = leggi(cls.tmp)
        cls.stato = json.loads((Path(cls.tmp) / "stato.json").read_text())
        with open(DATI / "attesi_studio.csv", newline="") as f:
            cls.attesi = list(csv.DictReader(f))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_giorni_processati(self):
        self.assertEqual(self.ris["giorni"], ["2026-12-03", "2026-12-04", "2026-12-05"])
        self.assertEqual(self.stato["ultimo_giorno"], "2026-12-05")   # anche il 05/12, presente nei dati di prova
        self.assertEqual(self.stato["ultimi_eventi"]["6"], "2026-12-05 10:29")   # = SEME del modulo (ultimo dello studio)

    def test_stessi_eventi_per_soglia(self):
        for S in sb.SOGLIE:
            attesi = sorted(r["t"] for r in self.attesi if r["S"] == str(S))
            nostri = sorted(t for t, r in self.righe.items() if r[f"conta_s{S}"] == "1" and t < "2026-12-05")
            self.assertEqual(nostri, attesi, f"S={S}")

    def test_stesso_z_delta_close_esiti(self):
        for a in self.attesi:
            r = self.righe[a["t"]]
            self.assertAlmostEqual(float(r["z"]), float(a["z"]), places=2)
            self.assertAlmostEqual(float(r["delta_perp_usd"]) / 1e6, float(a["delta_musd"]), places=3)
            self.assertAlmostEqual(float(r["close_t1"]), float(a["close_t1"]), places=6)
            for h in sb.ORIZZ:
                self.assertAlmostEqual(float(r[f"r{h}"]), float(a[f"r{h}"]), delta=1e-6 * max(1, abs(float(a[f"r{h}"]))) + 1e-8)

    def test_soglie_superate(self):
        r = self.righe["2026-12-03 09:39"]       # z −31,41: contato solo a S=15 (S=6 e S=10 entro 240 minuti)
        self.assertEqual(r["supera"], "6|10|15")
        self.assertEqual((r["conta_s6"], r["conta_s10"], r["conta_s15"]), ("0", "0", "1"))

    def test_sedi_e_flag(self):
        with open(DATI / "attesi_sedi.csv", newline="") as f:
            attesi = {r["t"]: r for r in csv.DictReader(f)}
        for t, a in attesi.items():
            r = self.righe[t]
            self.assertEqual(r["delta_okx_usd"] != "", True, t)
            self.assertAlmostEqual(float(r["delta_okx_usd"]), float(a["okx"]), delta=2)
            self.assertEqual(r["solo_binance_okx"], "1" if float(a["okx"]) > 0 else "0")
            if a["bybit"]:
                self.assertAlmostEqual(float(r["delta_bybit_usd"]), float(a["bybit"]), delta=2)
                self.assertEqual(r["solo_binance_bybit"], "1" if float(a["bybit"]) > 0 else "0")
            else:   # file Bybit del 04/12 non ancora pubblicato: campo vuoto e in attesa
                self.assertEqual(r["delta_bybit_usd"], "")
                self.assertEqual(r["solo_binance_bybit"], "")
                self.assertIn("bybit", self.stato["in_attesa"][t])
        self.assertEqual(self.righe["2026-12-04 23:07"]["solo_binance_okx"], "1")   # OKX in acquisto: «solo Binance»

    def test_spot(self):
        r = self.righe["2026-12-03 09:39"]
        self.assertNotEqual(r["delta_spot_usd"], "")
        self.assertIn(r["solo_binance_spot"], ("0", "1"))
        self.assertEqual(r["solo_binance_spot"], "1" if float(r["delta_spot_usd"]) > 0 else "0")

    def test_okx_nel_giorno_utc8(self):
        """Un evento dopo le 16:00 UTC sta nel file OKX del giorno dopo."""
        self.assertEqual(sb.giorno_okx(sb.t_ms("2026-12-04 18:00")), date(2026, 12, 5))
        self.assertEqual(sb.giorno_okx(sb.t_ms("2026-12-04 15:59")), date(2026, 12, 4))
        self.assertTrue(any("BTC-USDT-SWAP-trades-2026-12-05.zip" in u for u in self.fonti.chiamate))


class TestRegistro(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_append_only_e_completamento(self):
        prepara(self.tmp)
        # primo giro: Bybit e OKX non ancora pubblicati, perp solo fino al 04/12 (esiti incompleti)
        assenti = {"BTCUSDT2026-12-03.csv.gz", "BTC-USDT-SWAP-trades-2026-12-03.zip", "BTC-USDT-SWAP-trades-2026-12-04.zip",
                   "BTC-USDT-SWAP-trades-2026-12-05.zip", "perp_BTCUSDT-1m-2026-12-05.zip"}
        giro(self.tmp, fonti=FontiFile(assenti=assenti), oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        r1 = leggi(self.tmp)
        self.assertEqual(r1["2026-12-03 09:39"]["delta_bybit_usd"], "")
        self.assertEqual(r1["2026-12-04 22:40"]["r1440"], "")
        self.assertNotEqual(r1["2026-12-03 09:39"]["r1440"], "")
        # secondo giro senza nulla di nuovo: le righe non cambiano
        giro(self.tmp, fonti=FontiFile(assenti=assenti), oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        self.assertEqual(leggi(self.tmp), r1)
        # terzo giro con i file pubblicati: i campi vuoti si completano, quelli scritti restano identici
        giro(self.tmp, fonti=FontiFile(), oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        r3 = leggi(self.tmp)
        self.assertLessEqual(set(r1), set(r3))
        self.assertEqual(set(r3) - set(r1), {"2026-12-05 10:29"})   # il 05/12 arriva solo ora
        for t in r1:
            for c, v in r1[t].items():
                if v != "":
                    self.assertEqual(r3[t][c], v, (t, c))
        self.assertNotEqual(r3["2026-12-03 09:39"]["delta_bybit_usd"], "")
        self.assertNotEqual(r3["2026-12-04 22:40"]["r1440"], "")
        self.assertNotEqual(r3["2026-12-04 22:40"]["delta_okx_usd"], "")

    def test_valori_scritti_non_cambiano_e_differenza_in_nota(self):
        prepara(self.tmp)
        giro(self.tmp, fonti=FontiFile(), oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        p = self.tmp / "eventi.csv"
        testo = p.read_text().replace(leggi(self.tmp)["2026-12-03 09:39"]["z"], "-31.0000")
        p.write_text(testo)
        st = json.loads((self.tmp / "stato.json").read_text())
        st["ultimo_giorno"] = "2026-12-02"           # si rifanno i giorni (come dopo un giro interrotto)
        st["ultimi_eventi"] = SEMI_0312
        (self.tmp / "stato.json").write_text(json.dumps(st))
        giro(self.tmp, fonti=FontiFile(), oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        r = leggi(self.tmp)["2026-12-03 09:39"]
        self.assertEqual(r["z"], "-31.0000")
        self.assertIn("ricalcolo 2026-12-06: z=-31.4", r["note"])
        self.assertEqual(len(leggi(self.tmp)), len(set(leggi(self.tmp))))   # nessuna riga doppia

    def test_desovrapposizione_fra_giorni(self):
        """L'ultimo evento del giorno prima (stato.json) blocca quelli entro 240 minuti del giorno dopo."""
        # 03/12 04:20 (z −8,5) è a 200 minuti da un evento fittizio delle 01:00: non conta a S=6
        prepara(self.tmp, semi={"6": "2026-12-03 01:00", "10": None, "15": None})
        giro(self.tmp, fonti=FontiFile(), oggi=date(2026, 12, 5), limite_s=60, primo=date(2026, 12, 3))
        r = leggi(self.tmp)
        self.assertNotIn("2026-12-03 04:20", r)                  # 200 minuti dopo
        self.assertNotIn("2026-12-03 04:47", r)                  # 227 minuti dopo
        self.assertEqual(r["2026-12-03 05:20"]["conta_s6"], "1")   # 260 minuti dopo: conta (nello studio non contava)
        # stessa cosa spezzando i giorni: evento alle 23:00 del 02/12 -> le 01:00 del 03/12 sono entro 240 minuti
        ev, ult = sb.trova_eventi(np.array([sb.t_ms("2026-12-03 01:00"), sb.t_ms("2026-12-03 03:00")]),
                                  np.array([-7.0, -11.0]), {"6": "2026-12-02 23:00", "10": None, "15": None})
        self.assertEqual([(sb.t_str(e["t_ms"]), e["conta"][6], e["conta"][10]) for e in ev],
                         [("2026-12-03 03:00", True, True)])
        self.assertEqual(ult, {"6": "2026-12-03 03:00", "10": "2026-12-03 03:00", "15": None})

    def test_fonte_assente_campo_vuoto_senza_eccezioni(self):
        prepara(self.tmp)

        class Rotta(FontiFile):
            def _get(self, url, stream=False, params=None):
                if "okx" in url or "bybit" in url or "/spot/" in url:
                    raise OSError("rete giù")
                return super()._get(url, stream, params)
        ris = giro(self.tmp, fonti=Rotta(), oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        self.assertIsNotNone(ris)
        r = leggi(self.tmp)["2026-12-03 09:39"]
        for c in ("delta_okx_usd", "delta_bybit_usd", "delta_spot_usd", "solo_binance_okx"):
            self.assertEqual(r[c], "")
        st = json.loads((self.tmp / "stato.json").read_text())
        self.assertEqual(set(st["in_attesa"]["2026-12-03 09:39"]), {"spot", "bybit", "okx"})

    def test_rinuncia_dopo_attesa_massima(self):
        prepara(self.tmp)
        giro(self.tmp, fonti=FontiFile(assenti={"BTCUSDT2026-12-03.csv.gz"}), oggi=date(2026, 12, 6), limite_s=60,
                primo=date(2026, 12, 3))
        giro(self.tmp, fonti=FontiFile(assenti={"BTCUSDT2026-12-03.csv.gz", "BTCUSDT2026-12-04.csv.gz"}),
                oggi=date(2026, 12, 20), limite_s=60, primo=date(2026, 12, 3))
        r = leggi(self.tmp)["2026-12-03 09:39"]
        self.assertEqual(r["delta_bybit_usd"], "")
        self.assertIn("bybit: file bybit non disponibile dopo 10 giorni", r["note"])
        self.assertNotIn("2026-12-03 09:39", json.loads((self.tmp / "stato.json").read_text())["in_attesa"])

    def test_niente_da_fare_senza_rete(self):
        """Giorno non ancora concluso e nessun campo in attesa: nessuna richiesta, uscita immediata."""
        f = FontiFile()
        giro(self.tmp, fonti=f, oggi=sb.PRIMO_GIORNO)
        self.assertEqual(f.chiamate, [])
        st = json.loads((self.tmp / "stato.json").read_text())
        self.assertEqual(st["ultimo_giorno"], "2026-12-05")
        self.assertEqual(st["ultimi_eventi"], sb.SEME)
        self.assertEqual(leggi(self.tmp), {})
        # giorno concluso ma non ancora pubblicato: una sola richiesta, stato invariato
        prima = (self.tmp / "stato.json").read_text()
        f = FontiFile()
        giro(self.tmp, fonti=f, oggi=date(2026, 12, 7))
        self.assertEqual(len(f.chiamate), 1)
        self.assertEqual((self.tmp / "stato.json").read_text(), prima)

    def test_tempo_finito_si_riprova(self):
        prepara(self.tmp)

        class Lenta(FontiFile):
            def trade_minuti(self, sede, d, minuti_ms, scadenza):
                raise sb.Scaduto()
        giro(self.tmp, fonti=Lenta(), oggi=date(2026, 12, 6), limite_s=60, primo=date(2026, 12, 3))
        st = json.loads((self.tmp / "stato.json").read_text())
        self.assertIn("okx", st["in_attesa"]["2026-12-03 09:39"])
        self.assertGreaterEqual(st["tentativi"]["okx:2026-12-03"], 1)


class TestPezzi(unittest.TestCase):
    def test_esiti(self):
        import pandas as pd
        n = 3 * 1440
        close = 100 * np.exp(np.arange(n) * 1e-4)
        g = pd.DataFrame({"t_ms": sb.ms_giorno(date(2026, 12, 6)) + 60_000 * np.arange(n), "close": close, "low": close * 0.99})
        tm = int(g.t_ms[10])
        es = sb.calcola_esiti(tm, g, int(g.t_ms.iloc[-1]) + 60_000)
        self.assertAlmostEqual(es["close_t1"], close[11])
        for h in sb.ORIZZ:
            self.assertAlmostEqual(es[f"r{h}"], h * 1e-4, places=10)
        self.assertAlmostEqual(es["dd240"], math.log(close[12] * 0.99 / close[11]), places=12)
        # dati solo fino a t+300: r60 e r240 sì, r720 no
        es = sb.calcola_esiti(tm, g, tm + 301 * 60_000)
        self.assertIn("r240", es)
        self.assertIn("dd240", es)
        self.assertNotIn("r720", es)

    def test_streaming_bybit_gzip_a_piu_membri_e_ordine(self):
        intest = "timestamp,symbol,side,size,price,tickDirection,trdMatchID,grossValue,homeNotional,foreignNotional,RPI\n"
        a = intest + "60.5,BTCUSDT,Buy,1,100,x,y,0,1,100,0\n120.1,BTCUSDT,Sell,1,99,x,y,0,1,99,0\n"
        b = "120.9,BTCUSDT,Buy,1,98,x,y,0,1,30,0\n200,BTCUSDT,Sell,1,97,x,y,0,1,97,0\n"
        blob = gzip.compress(a.encode()) + gzip.compress(b.encode())
        pezzi = [blob[i:i + 7] for i in range(0, len(blob), 7)]
        out = sb.aggrega_minuti(sb.gunzip_blocchi(pezzi), "bybit", [120], 1e18)
        self.assertEqual(set(out), {120})
        self.assertEqual(out[120]["n"], 2)
        self.assertAlmostEqual(out[120]["delta"], 2 * 30 - 129)
        self.assertEqual(out[120]["close"], 98)
        disordinato = intest + "300,BTCUSDT,Buy,1,1,x,y,0,1,1,0\n60,BTCUSDT,Buy,1,1,x,y,0,1,5,0\n"
        with self.assertRaises(sb.NonOrdinato):
            sb.aggrega_minuti([disordinato[:90].encode(), disordinato[90:].encode()], "bybit", [60], 1e18)
        self.assertEqual(sb.aggrega_minuti([disordinato.encode()], "bybit", [60], 1e18, completo=True)[60]["vol"], 5)

    def test_streaming_okx_zip(self):
        testo = ("instrument_name,trade_id,side,price,size,created_time,source\r\n"
                 "BTC-USDT-SWAP,1,buy,50000,2,60000,0\r\nBTC-USDT-SWAP,2,sell,50010,1,61000,0\r\n")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("x.csv", testo)
        b = buf.getvalue()
        out = sb.aggrega_minuti(sb.unzip_primo_blocchi([b[i:i + 5] for i in range(0, len(b), 5)]), "okx", [60], 1e18)
        self.assertAlmostEqual(out[60]["vol"], 50000 * 2 * 0.01 + 50010 * 0.01)
        self.assertAlmostEqual(out[60]["delta"], 1000 - 500.1)
        self.assertEqual(out[60]["close"], 50010)

    def test_seme_uguale_allo_studio(self):
        p = RADICE / "research" / "delta_volume" / "risultati" / "eventi.csv"
        if not p.exists():
            self.skipTest("eventi dello studio assenti")
        ultimi = {}
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                if r["tipo"] == "VENDITA":
                    ultimi[r["S"]] = max(ultimi.get(r["S"], ""), r["t"])
        self.assertEqual(ultimi, sb.SEME)

    def test_attesi_copiati_dallo_studio(self):
        p = RADICE / "research" / "delta_volume" / "risultati" / "eventi.csv"
        if not p.exists():
            self.skipTest("eventi dello studio assenti")
        with open(p, newline="") as f:
            studio = [r for r in csv.DictReader(f) if r["tipo"] == "VENDITA" and r["t"][:10] in ("2026-12-03", "2026-12-04")]
        with open(DATI / "attesi_studio.csv", newline="") as f:
            attesi = list(csv.DictReader(f))
        self.assertEqual([(r["S"], r["t"], r["z"]) for r in attesi], [(r["S"], r["t"], r["z"]) for r in studio])

    def test_nessun_import_pesante(self):
        s = (RADICE / "radar" / "solo_binance.py").read_text()
        self.assertIsNone(re.search(r"^\s*(import|from)\s+(yaml|pyarrow)\b", s, re.M))
        self.assertNotRegex(s, r"headers\s*=")     # User-Agent standard di requests, nessuna intestazione inventata
        self.assertNotRegex(s, r"(?i)api[_-]?key|secret")

    def test_passo_nel_workflow(self):
        wf = (RADICE / ".github" / "workflows" / "daily.yml").read_text()
        m = re.search(r"- name: Registro solo Binance \(sola osservazione\)\n(.*?)\n      - ", wf, re.S)
        self.assertIsNotNone(m)
        passo = m.group(1)
        self.assertIn("continue-on-error: true", passo)
        self.assertIn("timeout-minutes: 3", passo)
        self.assertIn("python -m radar.solo_binance", passo)
        self.assertNotIn("TELEGRAM", passo)
        self.assertLess(wf.index("run: python -m radar.solo_binance"), wf.index("\n          git add data/\n"))
        self.assertLess(sb.LIMITE_S + 20, 3 * 60)   # il limite interno arriva prima di quello del passo


if __name__ == "__main__":
    unittest.main()
