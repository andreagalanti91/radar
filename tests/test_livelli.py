"""Mappa unica dei livelli (radar/livelli.py): riproduce lo studio (oggi.json), livelli rotti esclusi, nessun dato futuro,
unione con il cono (probabilità di tocco, trailing W3.2), file Coinglass facoltativo, card in Oggi e "Livelli vicini" in Grafico,
livelli già attraversati dopo l'ultima chiusura giornaliera ("toccati": fuori dalla mappa, senza probabilità)."""
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from radar import cone, livelli as L

ROOT = Path(__file__).resolve().parents[1]
IMP = ROOT / "research/livelli_import"
LIQ_L = [(54145, 0.7487), (53312, 0.7117), (51368, 1.18), (50535, 0.9971)]
LIQ_S = [(76915, 0.7208), (91076, 0.8396), (92742, 0.9299), (93853, 0.8866)]
WEEKLY = {"status": "aperto", "side": "short", "trail": 75763.76, "stop0": 82163.3, "entry_px": 65285.7}


def daily() -> pd.DataFrame:
    return pd.read_csv(IMP / "btc_giornaliero.csv", parse_dates=[0], index_col=0)


class Studio(unittest.TestCase):
    """(a) stessi livelli e zone di oggi.json sul giornaliero dello studio."""
    @classmethod
    def setUpClass(cls):
        cls.o = L.build(daily(), liq_long=LIQ_L, liq_short=LIQ_S, liq_fonte="Coinglass 24/11/2026 09:01", storici=L.STORICI)
        cls.ref = json.loads((IMP / "oggi.json").read_text())

    def test_supporti_resistenze(self):
        sr = lambda o, t: sorted(round(x["prezzo"]) for x in o["livelli"] if x["tipo"] == t)
        self.assertEqual(sr(self.o, "supporto"), [38555, 49000, 55130, 57800])
        self.assertEqual(sr(self.o, "resistenza"), [87396, 97924])
        prov = [x for x in self.o["livelli"] if x.get("provvisorio")]
        self.assertEqual([round(x["prezzo"]) for x in prov], [55130])
        self.assertIn("non ancora confermato", prov[0]["cosa"])

    def test_identico_a_oggi_json(self):
        key = lambda o: [(round(x["prezzo"], 2), x["tipo"], x["cosa"]) for x in o["livelli"]]
        self.assertEqual(key(self.o), key(self.ref))
        self.assertAlmostEqual(self.o["atr"], self.ref["atr"], places=6)
        self.assertAlmostEqual(self.o["prezzo"], self.ref["prezzo"], places=2)

    def test_zone(self):
        z = lambda o: [(round(q["da"], 2), round(q["a"], 2), q["n"], q["ruolo"], q["tipi"], q["liq"]) for q in o["zone"]]
        self.assertEqual(z(self.o), z(self.ref))

    def test_storico_non_resistenza(self):
        st = [x for x in self.o["livelli"] if x["prezzo"] == 69000]
        self.assertEqual([x["tipo"] for x in st], ["storico"])
        self.assertIn("non una resistenza attiva", st[0]["cosa"])

    def test_costanti(self):
        self.assertEqual((L.K, L.LIFE, L.GAP), (5, 365 * 3, 0.032))
        self.assertEqual(L.CICLO_MIN, ("2022-06-01", "2023-03-01"))


class SenzaFuturo(unittest.TestCase):
    """(b) un livello rotto in chiusura non è attivo; (c) i livelli noti a una data non cambiano aggiungendo dati futuri."""
    def test_rotto_in_chiusura_escluso(self):
        d = daily()
        sup = next(s for s in L.attivi(d) if s["tipo"] == "supporto" and round(s["prezzo"]) == 57800)
        d2 = d.copy()
        extra = pd.DataFrame({"open": [57000.0], "high": [58000.0], "low": [56000.0], "close": [sup["prezzo"] - 1]},
                             index=[d.index[-1] + pd.Timedelta(days=1)])
        d2 = pd.concat([d2, extra])
        self.assertNotIn(57800, [round(s["prezzo"]) for s in L.attivi(d2) if s["tipo"] == "supporto"])
        self.assertNotIn(57800.19, [round(x["prezzo"], 2) for x in L.build(d2)["livelli"] if x["tipo"] == "supporto"])
        # solo un minimo sotto il livello (senza chiusura sotto) non lo rompe
        extra.loc[:, "close"] = sup["prezzo"] + 100
        self.assertIn(57800, [round(s["prezzo"]) for s in L.attivi(pd.concat([d, extra])) if s["tipo"] == "supporto"])

    def test_troncamento(self):
        d = daily()
        full = {(s["tipo"], s["prezzo"], s["formato"], s["confermato"]) for s in L.swings(d)}
        for cut in ("2019-06-30", "2021-11-17", "2023-01-04", "2024-08-07", "2025-10-08", "2026-07-01"):
            t = pd.Timestamp(cut)
            part = L.swings(d.loc[:t])
            known = {(s["tipo"], s["prezzo"], s["formato"], s["confermato"]) for s in part if s["confermato"] <= t}
            self.assertEqual(known, {x for x in full if x[3] <= t}, cut)
            self.assertTrue(all(s["confermato"] > s["formato"] for s in part))
            # attivi a quella data = swing noti, non scaduti, mai chiusi oltre il livello fino a quella data (solo dati ≤ t)
            exp = sorted((s[0], s[1]) for s in full if s[3] <= t and s[3] + pd.Timedelta(days=L.LIFE) >= t and not (
                (d.loc[s[3]:t, "close"] < s[1]).any() if s[0] == "supporto" else (d.loc[s[3]:t, "close"] > s[1]).any()))
            self.assertEqual(sorted((s["tipo"], s["prezzo"]) for s in L.attivi(d.loc[:t])), exp, cut)


class ConCono(unittest.TestCase):
    """(d) probabilità per ogni livello, monotone nella distanza, coerenti con il cono; trailing W3.2 con posizione aperta."""
    @classmethod
    def setUpClass(cls):
        cls.d = daily()
        rep = {"weekly": WEEKLY, "liqmap": {
            "price": 61300, "ts": "2026-11-24 08:02:00",
            "below": [{"price": 59168.0, "usd": 5.7e7, "sig": True}, {"price": 60061.0, "usd": 7e6, "sig": False}],
            "above": [{"price": 64894.0, "usd": 5.5e7, "sig": True}],
            "onchain": {"mid": 60400, "ts": "2026-11-24T08:02", "below": [{"price": 58211.0, "usd": 3.9e7}], "above": [{"price": 62892.0, "usd": 1.5e7}]}}}
        cls.rep = rep
        cls.o = L.compute(cls.d, rep, None, n_paths=3000)

    def test_probabilita_ovunque(self):
        for x in self.o["livelli"]:
            self.assertIsInstance(x["prob"], int, x)
            self.assertTrue(0 <= x["prob"] <= 100)
        for z in self.o["zone"]:
            self.assertTrue(0 <= z["prob"] <= 100)

    def test_monotone(self):
        px = self.o["prezzo"]
        up = sorted((x for x in self.o["livelli"] if x["prezzo"] > px), key=lambda x: x["prezzo"])
        dn = sorted((x for x in self.o["livelli"] if x["prezzo"] < px), key=lambda x: -x["prezzo"])
        for side in (up, dn):
            p = [x["prob"] for x in side]
            self.assertEqual(p, sorted(p, reverse=True))
            self.assertGreater(p[0], p[-1])

    def test_stessi_cammini_del_cono(self):
        c = cone.compute(cone.history(self.d), WEEKLY, None, n_paths=3000)
        tr = next(o for o in c["levels"] if o["label"] == "Trailing W3.2")
        mine = next(x for x in self.o["livelli"] if x["tipo"] == "trailing")
        self.assertEqual(mine["prob"], tr["prob"])
        self.assertEqual(round(mine["prezzo"]), round(WEEKLY["trail"]))

    def test_trailing_solo_con_posizione(self):
        o = L.compute(self.d, {"weekly": {**WEEKLY, "status": "piatto"}}, None, n_paths=1000)
        self.assertFalse([x for x in o["livelli"] if x["tipo"] == "trailing"])
        self.assertFalse([x for x in self.o["zone"] if "trailing" in x["tipi"]])     # il trailing non entra nelle zone

    def test_fonti_liquidazioni(self):
        lq = [x for x in self.o["livelli"] if x["tipo"].startswith("liq_")]
        self.assertEqual({x["fonte"] for x in lq}, {L.FONTE_STIMA, L.FONTE_ONCHAIN})
        self.assertNotIn(60061, [round(x["prezzo"]) for x in lq])                    # solo cluster significativi della stima
        for x in lq:
            self.assertEqual(x["reale"], x["fonte"] == L.FONTE_ONCHAIN)
            self.assertIn("reali" if x["reale"] else "stimate", x["cosa"])
        self.assertEqual([f["fonte"] for f in self.o["fonti_liq"]], [L.FONTE_STIMA, L.FONTE_ONCHAIN])
        self.assertIn("tranne quelle on-chain", self.o["nota_liq"])

    def test_nota_fissa(self):
        # 05/12/2026: la nota parla dei supporti di STRUTTURA (la mappa del tool), misurati da research/preview/rotture_struttura.py;
        # prima citava i 15 casi dello studio precedente (altri livelli: research/livelli_import/rotture.csv)
        j = json.loads((ROOT / "research/preview/rotture_struttura.json").read_text())
        ev = j["eventi"]
        self.assertEqual(len(ev), j["casi"])
        self.assertEqual(sum(e["rientro5"] for e in ev), j["rientro5"])
        n, rie = j["casi"], j["rientro5"]
        for t in ("contesto, non un segnale", "supporto di struttura", f"{n} casi dal {j['dal']}",
                  f"circa il {round(-j['ext14_mediana_pct'])}%", f"circa il {round(-j['rif_calo6_ext14_mediana_pct'])}%",
                  f"{rie} casi su {n}", "entro 5 giorni"):
            self.assertIn(t, self.o["nota"])
        self.assertNotIn("15 casi", self.o["nota"])

    def test_non_tocca_w32(self):
        src = (ROOT / "radar/weekly.py").read_text()
        self.assertNotRegex(src, r"from \.livelli|import livelli|\.livelli import")
        w = dict(WEEKLY)
        L.compute(self.d, {"weekly": w}, None, n_paths=500)
        self.assertEqual(w, WEEKLY)


class Coinglass(unittest.TestCase):
    """(e) file facoltativo: assente, valido, vecchio (ignorato e dichiarato), illeggibile."""
    NOW = pd.Timestamp("2026-11-24 10:00")

    def test_assente(self):
        with tempfile.TemporaryDirectory() as t:
            rows, st = L.coinglass(Path(t) / L.COINGLASS_FILE, self.NOW)
        self.assertEqual((rows, st["stato"]), ([], "assente"))

    def _file(self, t, data):
        p = Path(t) / L.COINGLASS_FILE
        p.write_text(json.dumps({"data": data, "long": [[51368, 1.18], [54145, 0.7487]], "short": [[76915, 0.7208]]}))
        return p

    def test_valido(self):
        with tempfile.TemporaryDirectory() as t:
            rows, st = L.coinglass(self._file(t, "2026-11-24 09:01"), self.NOW)
            o = L.liq_inputs({}, Path(t), self.NOW)
        self.assertEqual(st["stato"], "valido")
        self.assertEqual(len(rows), 3)
        self.assertEqual({r["fonte"] for r in rows}, {"Coinglass, 24/11/2026 09:01"})
        self.assertFalse(any(r["reale"] for r in rows))
        self.assertEqual(o[1][0]["fonte"], "Coinglass, 24/11/2026 09:01")
        b = L.build(daily(), liq=rows)
        self.assertIn("liquidazioni di long stimate: 1,18 miliardi $", [x["cosa"] for x in b["livelli"]])

    def test_vecchio_ignorato(self):
        with tempfile.TemporaryDirectory() as t:
            rows, st = L.coinglass(self._file(t, "2026-11-10 09:01"), self.NOW)
        self.assertEqual((rows, st["stato"], st["data"]), ([], "vecchio", "2026-11-10 09:01"))

    def test_illeggibile(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / L.COINGLASS_FILE
            p.write_text("{non json")
            rows, st = L.coinglass(p, self.NOW)
        self.assertEqual((rows, st["stato"]), ([], "illeggibile"))


class ToccatiOggi(unittest.TestCase):
    """(g) controllo del 04/12/2026, M3: il "primo supporto" 50.855 $ era dato a −1,9% con tocco 86–87% mentre il minimo della
    giornata era già 50.100 $. Un livello di prezzo attraversato dal minimo o dal massimo DOPO l'ultima candela giornaliera
    completa esce da "livelli" (non può essere primo supporto / prima resistenza né avere una probabilità di tocco) e finisce in
    "toccati" con estremo, intervallo e fonte. Senza dato intraday la mappa resta com'era e dichiara fin dove arrivano le candele."""
    INTR = {"stato": "ok", "candele_fino": "2026-11-23", "da": "2026-11-24 00:00", "a": "2026-11-24 14:27", "min": 54900.0,
            "max": 61800.0, "ultimo": 56000.0, "fonte": "Binance spot, candele da 5 minuti", "n": 174}
    REP = {"weekly": WEEKLY, "liqmap": {"price": 56000, "ts": "2026-11-24 14:02:00",
                                         "below": [{"price": 55500.0, "usd": 5.7e7, "sig": True}], "above": []}}

    @classmethod
    def setUpClass(cls):
        cls.d = daily()
        cls.base = L.compute(cls.d, cls.REP, None, n_paths=1000)
        cls.o = L.compute(cls.d, cls.REP, None, n_paths=1000, intraday=cls.INTR)

    @staticmethod
    def primo(o, tipo, up=False):
        px = o["prezzo"]
        c = [x["prezzo"] for x in o["livelli"] if x["tipo"] == tipo and (x["prezzo"] > px) == up]
        return round(min(c, key=lambda p: abs(p - px))) if c else None

    def test_difetto_riprodotto(self):
        """Minimo di oggi 54.900 sotto 60.000, 57.800 e 55.130: il primo supporto diventa il successivo ancora intatto (53.486).
        Dal 05/12/2026 supporti e resistenze sono quelli di struttura (L.struttura: swing settimanali di tutta la storia)."""
        self.assertEqual(self.primo(self.base, "supporto"), 60000)                 # senza intraday: comportamento precedente
        self.assertEqual(self.primo(self.o, "supporto"), 53486)
        self.assertEqual(sorted(round(x["prezzo"]) for x in self.o["livelli"] if x["tipo"] == "supporto"), [42000, 45821, 49000, 53486])
        self.assertEqual(sorted(round(x["prezzo"]) for x in self.o["toccati"] if x["tipo"] == "supporto"), [55130, 57800, 60000])

    def test_campo_toccato(self):
        for x in self.o["toccati"]:
            self.assertNotIn("prob", x, x)                                          # nessuna previsione su un livello già toccato
            self.assertIn(x["tipo"], L.TOCCABILI)
            t = x["toccato"]
            self.assertEqual((t["lato"], t["estremo"]), ("minimo", 54900.0) if x["ruolo"] == "sotto" else ("massimo", 61800.0))
            self.assertEqual((t["da"], t["a"], t["fonte"]), (self.INTR["da"], self.INTR["a"], self.INTR["fonte"]))
            self.assertTrue(54900.0 <= x["prezzo"] <= 61800.0)
        for x in self.o["livelli"]:
            self.assertNotIn("toccato", x)
            if x["tipo"] in L.TOCCABILI:
                self.assertFalse(54900.0 <= x["prezzo"] <= 61800.0, x)
        self.assertEqual({k: self.o["intraday"][k] for k in ("stato", "candele_fino", "min", "max", "fonte")},
                         {"stato": "ok", "candele_fino": "2026-11-23", "min": 54900.0, "max": 61800.0, "fonte": self.INTR["fonte"]})
        self.assertEqual(self.o["intraday"]["toccati"], len(self.o["toccati"]))

    def test_nota_per_la_pagina(self):
        """Una frase pronta: fin dove arrivano le candele, intervallo delle ore dopo con fonte, livelli già toccati."""
        n = self.o["nota_intraday"]
        for txt in ("Già toccati dopo la chiusura del 23/11", "minimo 54.900 $, massimo 61.800 $ fino alle 14:27 UTC del 24/11",
                    "Binance spot, candele da 5 minuti", "resistenza 57.800 $", "supporto 55.130 $", "non hanno una probabilità di tocco",
                    "rotto solo se la chiusura giornaliera lo supera"):
            self.assertIn(txt, n)
        self.assertEqual(self.base["nota_intraday"], "Livelli calcolati sulle candele giornaliere fino al 23/11: minimo e massimo delle ore "
                         "successive non disponibili, un livello può essere già stato toccato.")
        calmo = L.compute(self.d, {}, None, n_paths=500, intraday={**self.INTR, "min": 60900.0, "max": 61800.0})
        self.assertEqual(calmo["toccati"], [])
        self.assertIn("fino al 23/11; dopo (minimo 60.900 $, massimo 61.800 $", calmo["nota_intraday"])
        self.assertIn("non ha toccato", calmo["nota_intraday"])

    def test_resto_invariato(self):
        """Fuori dall'intervallo di oggi nulla cambia; liquidazioni (mappe rifatte a ogni giro) e trailing W3.2 non si marcano."""
        key = lambda xs: sorted((x["tipo"], x["prezzo"], x.get("prob")) for x in xs)
        hit = {(x["tipo"], x["prezzo"]) for x in self.o["toccati"]}
        self.assertEqual(key(self.o["livelli"]), key(x for x in self.base["livelli"] if (x["tipo"], x["prezzo"]) not in hit))
        self.assertEqual(len(self.o["livelli"]) + len(self.o["toccati"]), len(self.base["livelli"]))
        self.assertIn(55500, [round(x["prezzo"]) for x in self.o["livelli"] if x["tipo"] == "liq_long"])
        self.assertTrue([x for x in self.o["livelli"] if x["tipo"] == "trailing"])
        self.assertEqual((self.o["prezzo"], self.o["data"], self.o["atr"], self.o["tocco"]),
                         (self.base["prezzo"], self.base["data"], self.base["atr"], self.base["tocco"]))

    def test_zone_solo_livelli_intatti(self):
        hit = [x["prezzo"] for x in self.o["toccati"]]
        for z in self.o["zone"]:
            self.assertFalse([p for p in hit if z["da"] <= p <= z["a"]], z)
            self.assertTrue(0 <= z["prob"] <= 100)

    def test_resistenza_toccata(self):
        o = L.compute(self.d, {}, None, n_paths=500, intraday={**self.INTR, "min": 60900.0, "max": 80000.0})
        self.assertEqual(self.primo(self.base, "resistenza", True), 64854)
        self.assertEqual(self.primo(o, "resistenza", True), 82850)
        t = min((x for x in o["toccati"] if x["tipo"] == "resistenza"), key=lambda x: x["prezzo"])
        self.assertEqual((round(t["prezzo"]), t["toccato"]["lato"], t["toccato"]["estremo"]), (64854, "massimo", 80000.0))
        self.assertEqual(self.primo(o, "supporto"), 60000)                         # il minimo di oggi non l'ha raggiunto

    def test_senza_intraday(self):
        """Dato mancante, non valido o riferito a un altro giorno: mappa identica a prima, con la data delle candele usate."""
        for intr in (None, {"stato": "assente", "candele_fino": "2026-11-23", "motivo": "nessuna fonte"},
                     {"stato": "incoerente", "candele_fino": "2026-11-23", "min": 1.0, "max": 2.0},
                     {**self.INTR, "candele_fino": "2026-11-22"}):
            o = L.compute(self.d, self.REP, None, n_paths=1000, intraday=intr)
            self.assertEqual(o["livelli"], self.base["livelli"], intr)
            self.assertEqual(o["zone"], self.base["zone"])
            self.assertEqual(o["toccati"], [])
            self.assertNotEqual(o["intraday"]["stato"], "ok")
            self.assertEqual(o["intraday"]["candele_fino"], "2026-11-23")
        self.assertEqual(self.base["intraday"], {"stato": "assente", "candele_fino": "2026-11-23", "toccati": 0})
        self.assertEqual(self.base["toccati"], [])

    def test_intraday_fonte(self):
        """L.intraday: intervallo dalla mezzanotte UTC dopo l'ultima candela a ora, dalla funzione delle candele (nessuna rete qui)."""
        now, seen = pd.Timestamp("2026-11-24 14:27"), []

        def ok(a, b):
            seen.append((a, b))
            return {"low": 54900.0, "high": 61800.0, "close": 56000.0, "n": 174, "src": "binance_spot_5m"}
        r = L.intraday(self.d, now, ok)
        self.assertEqual(seen, [(pd.Timestamp("2026-11-24 00:00"), now)])
        self.assertEqual(r, {"stato": "ok", "candele_fino": "2026-11-23", "da": "2026-11-24 00:00", "a": "2026-11-24 14:27",
                             "min": 54900.0, "max": 61800.0, "ultimo": 56000.0, "n": 174, "fonte": "Binance spot, candele da 5 minuti"})
        self.assertEqual(L.intraday(self.d, now, lambda a, b: {**ok(a, b), "src": "okx_spot_1m"})["fonte"], "OKX spot, candele da 1 minuto")

    def test_intraday_morbido(self):
        """Fonte muta, rotta, incoerente o candele giornaliere ferme: mai eccezioni, mai numeri inventati."""
        now = pd.Timestamp("2026-11-24 14:27")

        def rotta(a, b):
            raise OSError("rete")
        for fn, stato in ((lambda a, b: None, "assente"), (rotta, "assente"),
                          (lambda a, b: {"low": 62000.0, "high": 61000.0, "close": 61500.0, "src": "x_5m"}, "incoerente"),     # minimo > massimo
                          (lambda a, b: {"low": float("nan"), "high": 61000.0, "close": 61000.0, "src": "x_5m"}, "incoerente"),
                          (lambda a, b: {"low": 70000.0, "high": 71000.0, "close": 70500.0, "src": "x_5m"}, "incoerente"),     # non contiene la chiusura (61.271)
                          (lambda a, b: {"low": 40000.0, "high": 41000.0, "close": 40500.0, "src": "x_5m"}, "incoerente")):
            r = L.intraday(self.d, now, fn)
            self.assertEqual((r["stato"], r["candele_fino"]), (stato, "2026-11-23"))
            self.assertTrue(r["motivo"])
            self.assertFalse({"min", "max"} & set(r))
        vecchio = L.intraday(self.d, pd.Timestamp("2026-11-30 10:00"), lambda a, b: self.fail("fonte chiamata con candele ferme"))
        self.assertEqual(vecchio["stato"], "assente")
        self.assertIn("ferme", vecchio["motivo"])
        self.assertEqual(L.intraday(self.d, pd.Timestamp("2026-11-23 23:00"), lambda a, b: self.fail("niente da chiedere"))["stato"], "assente")


class Dashboard(unittest.TestCase):
    """(f) una sola card in Oggi al posto di "Fra 30 giorni"; "Livelli vicini" in Grafico legge report.livelli."""
    T = (ROOT / "radar/dashboard_template.html").read_text()

    def test_card_unica(self):
        blk = self.T[self.T.index("// ---- Mappa unica dei livelli"):self.T.index("// Contesto (report.context")]
        self.assertNotIn("Fra 30 giorni", self.T)
        self.assertIn("Livelli e probabilità a ${H} giorni", blk)
        self.assertIn("R.livelli", blk)
        self.assertIn("volatilità, non dalla direzione", blk)          # diciture brevi in Oggi, complete nel Grafico
        self.assertIn("L.nota_prob", blk)
        self.assertEqual(self.T.count('id="cnCard"'), 1)
        pos = self.T.index('<div class="view" id="v-posizioni"')
        self.assertTrue(pos < self.T.index('id="cnCard"') < self.T.index('<div class="view" id="v-opzioni"'))   # solo in Posizioni dal 22/12/2026
        self.assertIn("LightweightCharts.createChart", blk)            # grafico con i livelli: sezione Grafico
        self.assertNotIn("new Chart(", self.T)                         # niente Chart.js

    def test_livelli_vicini_nuova_fonte(self):
        self.assertIn("const NEWLV = R.livelli", self.T)
        sr = self.T[self.T.index("window.srLevels = px =>"):self.T.index("const REF_SUBS")]
        self.assertIn("NEWLV ?", sr)
        self.assertNotIn("R.levels", self.T.replace(": R.levels;", "", 2))   # report.levels solo come riserva in srLevels

    def test_render(self):
        from radar.dashboard import render
        o = L.build(daily(), liq_long=LIQ_L, liq_fonte="Coinglass, 24/11/2026 09:01")
        rep = {"date": o["data"], "price": o["prezzo"], "livelli": o}
        with tempfile.TemporaryDirectory() as t:
            html = render(rep, Path(t) / "index.html", standalone=False).read_text()
        self.assertIn('"livelli": {"data": "2026-11-23"', html)

    def test_cli_soft(self):
        src = (ROOT / "radar/cli.py").read_text()
        self.assertIn('report["livelli"] = _soft("mappa dei livelli", lambda: mod("livelli").compute(f, report, DATA_DIR, intraday=mod("livelli").intraday(f)))', src)
        self.assertLess(src.index('report["cone"] = _soft'), src.index('report["livelli"] = _soft'))


if __name__ == "__main__":
    unittest.main()
