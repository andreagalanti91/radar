"""Mercati (29/12/2026): misure, apprendimento, giro dal vivo con una fonte finta e pagina pubblicata."""
import copy, json, tempfile, unittest
from pathlib import Path
import numpy as np
from radar import mercati as M
from tests.test_scanner_posizioni import RIGHE
from tests.test_scanner_ux import NelBrowser as _Base

G, ORA, T0 = M.G, M.ORA, 20800                     # T0: un giorno qualsiasi (giovedì)


def candele(c, passo=ORA, fine=T0 * G, amp=.002, vol=1e6):
    c = np.asarray(c, float); n = len(c); t = fine - passo * np.arange(n, 0, -1); o = np.r_[c[0], c[:-1]]
    return np.c_[t, o, np.maximum(o, c) * (1 + amp), np.minimum(o, c) * (1 - amp), c, np.full(n, vol)].astype(float)


class Misure(unittest.TestCase):
    def test_24_ore_vere(self):
        """Il difetto dello screener preso a modello: «24 ore» fra chiusure giornaliere. Qui è la chiusura di 24 ore fa esatte, e con un buco non si inventa."""
        h = candele(100 + np.arange(200)); self.assertAlmostEqual(M.var(h, 24), 299 / 275 - 1)
        self.assertIsNone(M.var(np.delete(h, 190, 0), 24)); self.assertIsNone(M.var(h[-20:], 24))

    def test_tendenza(self):
        d = candele(np.linspace(50, 100, 400), G)
        self.assertEqual([M.tendenza(d, x)["v"] for x in (150, 60)], ["su", "giu"])
        t = M.tendenza(d, 100); self.assertEqual(M.tendenza(d, (t["ema21"] + t["sma40"]) / 2)["v"], "incerta")
        self.assertIsNone(M.tendenza(d[-200:], 150)["v"])

    def test_tendenza_usa_solo_settimane_chiuse(self):
        d = candele(np.linspace(50, 100, 400), G); u = d[(d[:, 0] // G + 4) % 7 == 0][-1, 0]; k = d.copy(); k[k[:, 0] > u, 4] *= 3
        self.assertEqual(M.tendenza(d, 100), M.tendenza(k, 100))

    def test_fase(self):
        self.assertEqual(M.fase(candele(np.linspace(50, 150, 200), G))["v"], "su"); self.assertEqual(M.fase(candele(np.linspace(150, 50, 200), G))["v"], "giu")
        self.assertEqual(M.fase(candele(100 + 3 * np.sin(np.arange(200) * 1.3), G))["v"], "laterale"); self.assertIsNone(M.fase(candele(np.ones(20), G))["v"])

    def test_range(self):
        c = 100 + 5 * np.sin(np.arange(400) / 8); h = candele(c); r = M.range_(h, 100.0)
        self.assertEqual((r["v"], r["ore"]), ("centro", 336)); self.assertAlmostEqual(r["alto"], 105, delta=.5); self.assertAlmostEqual(r["basso"], 95, delta=.5)
        self.assertEqual([M.range_(h, x)["v"] for x in (110, 104, 96, 90)], ["sopra", "alto", "basso", "sotto"])
        self.assertEqual(M.range_(candele(np.linspace(100, 200, 400)), 200.0)["v"], "nessuno")

    def test_ritracciamento(self):
        c = np.r_[np.full(300, 100.0), np.linspace(100, 200, 500)]
        for q, v in ((190, "su_lieve"), (150, "su_medio")): self.assertEqual(M.ritracciamento(candele(np.r_[c, np.linspace(200, q, 60)]), q)["v"], v)
        self.assertIsNone(M.ritracciamento(candele(c[:500]), 150)["v"])

    def test_forza_a_gruppi(self):
        X = {a: {"g7": g} for a, g in (("BTC", .1), ("A", .5), ("B", .1), ("C", -.3), ("NVDAB", 9), ("D", None))}; M.forze(X)
        self.assertEqual({a: x["forza"]["v"] for a, x in X.items()}, {"BTC": None, "A": "forte", "B": "media", "C": "debole", "NVDAB": None, "D": None})

    def test_esclusioni(self):
        for a in ("USDC", "USD1", "RLUSD", "NVDAB", "MUB", "PAXG", "BTCUP", "EUR"): self.assertTrue(M.esclusa(a), a)
        for a in ("BTC", "BNB", "ARB", "SHIB", "UNI", "UMA", "JUP", "PEPE"): self.assertFalse(M.esclusa(a), a)


class Impara(unittest.TestCase):
    def foto(self, v): return {"A": {"px": 100.0, "vol": .03, **{m: {"v": v if m == "tendenza" else None} for m in M.MISURE}}}

    def test_vota_prima_di_imparare(self):
        """Il voto usa le frequenze salvate nella foto, non quelle aggiornate dopo: nessuno sguardo al futuro."""
        s = M.vuoto(); M.fotografa(s, 10, self.foto("su")); f = copy.deepcopy(s["foto"]["10"]); s["conti"]["tendenza|1"]["su"] = [900.0, 1000.0]; M.matura(s, 11, {"A": 110.0})
        self.assertEqual(f["p"]["tendenza|1"]["su"], .5); self.assertEqual(s["pagella"]["tendenza|1"], [[11, 0.0]])
        self.assertAlmostEqual(s["conti"]["tendenza|1"]["su"][1], 1000 * M.LAMBDA + 1); self.assertAlmostEqual(s["conti"]["tendenza|1"]["su"][0], 900 * M.LAMBDA + 1)

    def test_una_misura_utile_prende_il_voto_e_una_a_caso_no(self):
        s, r = M.vuoto(), np.random.default_rng(1)
        for g in range(1, 500):
            M.matura(s, g, {a: 100 * (1.02 if (r.random() < (.75 if x["tendenza"] == "su" else .3)) else .98) for a, x in s["foto"].get(str(g - 1), {"m": {}})["m"].items()})
            X = {f"C{i}": {"px": 100.0, "vol": .03, **{m: {"v": None} for m in M.MISURE}, "tendenza": {"v": ("su", "giu")[r.integers(2)]}, "fase": {"v": ("su", "giu")[r.integers(2)]}} for i in range(20)}
            M.fotografa(s, g, X)
        self.assertTrue(M.voto(s["pagella"]["tendenza|1"])["aiuta"]); self.assertFalse(M.voto(s["pagella"]["fase|1"])["aiuta"])
        self.assertGreater(M.prob(s, "tendenza", "su", 1), .6); self.assertFalse(M.voto(s["pagella"]["tendenza|1"][:100])["aiuta"])   # sotto i 180 giorni nessun giudizio

    def test_fascia(self):
        s = M.vuoto(); self.assertIsNone(M.fascia(s, 100, .03, 7)); z = np.random.default_rng(2).normal(size=20000)
        for x in z: s["mosse"]["7"][int((x + M.LARGO) / M.PASSO)] += 1
        b, a = M.fascia(s, 100, .03, 7); k = 1.2816 * .03 * 7 ** .5; self.assertAlmostEqual(np.log(a / 100), k, delta=.004); self.assertAlmostEqual(np.log(b / 100), -k, delta=.004); self.assertIsNone(M.fascia(s, 100, None, 7))

    def test_seme(self):
        s = json.loads(M.SEME.read_text()); self.assertEqual(set(s["conti"]), {f"{m}|{o}" for m in M.MISURE for o in M.ORIZZONTI}); self.assertEqual(len(s["lista"]["monete"]), M.QUANTE)
        self.assertEqual({len(v) for v in s["pagella"].values()}, {M.PAGELLA}); self.assertEqual(len(s["foto"]), 31); self.assertFalse([a for a in s["lista"]["monete"] if M.esclusa(a)])
        self.assertEqual([k for k, v in s["pagella"].items() if M.voto(v)["aiuta"]], ["forza|1"])       # come in RISULTATI.md


class Risposta:
    status_code, headers = 200, {}
    def __init__(s, x): s.x = x
    def raise_for_status(s): pass
    def json(s): return s.x


class Fonte:
    """Binance finta: prezzi a caso ma ripetibili, candele dell'ora in corso comprese (vanno scartate). `rotte`: coppie che non rispondono."""
    def __init__(s, ora, monete, rotte=()): s.ora, s.monete, s.rotte, s.viste = ora, monete, set(rotte), []
    def get(s, url, params=None, timeout=None):
        via = url.rsplit("/v3/")[1]; p = params or {}
        if via == "exchangeInfo": return Risposta({"symbols": [{"baseAsset": a, "quoteAsset": "USDT", "status": "TRADING"} for a in s.monete]})
        if via == "ticker/price": return Risposta([{"symbol": a + "USDT", "price": "1"} for a in s.monete])
        if via == "ticker/24hr": return Risposta([{"symbol": a + "USDT", "quoteVolume": str(1e9 - i)} for i, a in enumerate(s.monete)])
        a = p["symbol"][:-4]; s.viste.append((a, p["interval"]))
        if a in s.rotte: raise OSError("giù")
        i = ORA if p["interval"] == "1h" else G; t = np.arange(s.ora // i - 999, s.ora // i + 1) * i; f = lambda x: 100 * np.exp(.1 * np.sin(x / G / 3 + sum(map(ord, a))) + .02 * np.sin(x / ORA / 5))
        return Risposta([[int(x), str(f(x)), str(max(f(x), f(x + i)) * 1.002), str(min(f(x), f(x + i)) * .998), str(f(x + i)), 0, 0, str(1e6)] for x in t])


class DalVivo(unittest.TestCase):
    def setUp(self):
        if "diario" not in self._testMethodName:          # il primo giro del diario ripassa 30 giorni di ogni mercato: serve solo ai suoi test
            v = M.diario; M.diario = lambda *a: None; self.addCleanup(setattr, M, "diario", v)
        self.c = Path(tempfile.mkdtemp()); s = json.loads(M.SEME.read_text()); self.g = s["giorno"]; self.monete = list(dict.fromkeys([*s["lista"]["monete"], *M.FISSE, *M.AZIONI, *(f"X{i}" for i in range(30))]))
    def giro(self, giorni, ore=5, rotte=()):
        ora = (self.g + giorni) * G + ore * ORA + 60_000; f = Fonte(ora, self.monete, rotte); r = M.main(self.c, ora, f); p = lambda n: json.loads((self.c / n).read_text()) if (self.c / n).exists() else None
        return r, p(M.STATO), p(M.VISTA), f

    def test_stesso_giorno_non_riscrive_lo_stato(self):
        r, s, v, _ = self.giro(0); self.assertEqual((r, s), (0, None)); self.assertEqual(v["aggiornato"], self.g * G + 5 * ORA); self.assertEqual(v["errori"], [])
        a = {m["a"]: m for m in v["mercati"]}; self.assertIsNone(a["NVDAB"]["fascia"]["7"]); self.assertEqual(len(a["BTC"]["fascia"]["30"]), 2); self.assertEqual(len(v["grafici"]["BTC"]), 180)

    def test_impara_una_volta_al_giorno(self):
        _, s, v, _ = self.giro(1); self.assertEqual((s["giorno"], v["dal_vivo"], s["persi"]), (self.g + 1, 1, 0)); self.assertEqual(s["pagella"]["fase|1"][-1][0], self.g + 1)
        _, s2, _, _ = self.giro(1, 9); self.assertEqual(s2, s)

    def test_recupera_i_giorni_saltati_e_dichiara_i_persi(self):
        _, s, _, _ = self.giro(4); self.assertEqual((s["giorno"], s["persi"], [x[0] - self.g for x in s["pagella"]["fase|1"][-4:]]), (self.g + 4, 0, [1, 2, 3, 4]))
        _, s, _, _ = self.giro(14); self.assertEqual((s["giorno"], s["persi"]), (self.g + 14, 4))

    def test_elenco_rifatto_il_lunedi(self):
        lun = 7 - (self.g + 3) % 7; _, s, _, f = self.giro(lun); self.assertEqual((s["lista"]["lunedi"], len(s["lista"]["monete"])), (self.g + lun, M.QUANTE)); self.assertFalse(set(s["lista"]["monete"]) & set(M.AZIONI))

    def test_un_mercato_che_non_risponde_si_dichiara(self):
        r, _, v, _ = self.giro(0, rotte=["SOL", "NVDAB"]); self.assertEqual((r, v["errori"]), (0, ["NVDAB", "SOL"])); self.assertNotIn("SOL", v["grafici"])

    def test_diario_scritto_ogni_ora_e_mai_contato_prima_dell_avvio(self):
        """02/01/2027: il diario si salva a ogni giro (data/mercati_diario.json); ciò che è successo prima dell'avvio serve solo alla mappa."""
        for o in range(3): _, _, v, _ = self.giro(0, 5 + o)
        d = json.loads((self.c / M.DIARIO).read_text()); self.assertEqual(d["avvio"], self.g * G + 5 * ORA); self.assertEqual(set(d["visto"].values()), {self.g * G + 6 * ORA}); self.assertFalse([e for e in d["eventi"] if e["conta"] and e["t"] <= d["avvio"]])
        self.assertEqual(v["diario"]["storia"]["tutti"]["uscite"], 7108); self.assertEqual(v["diario"]["min"], [100, 60])

    def test_diario_rotto_non_ferma_i_prezzi(self):
        (self.c / M.DIARIO).write_text("{"); r, _, v, _ = self.giro(0); self.assertEqual((r, v["diario"]), (0, None)); self.assertGreater(len(v["mercati"]), 50); self.assertEqual((self.c / M.DIARIO).read_text(), "{")

    def test_senza_btc_non_pubblica(self):
        r, s, v, _ = self.giro(1, rotte=["BTC"]); self.assertEqual((r, s, v), (1, None, None))


class DelloScanner(DalVivo):
    """Le monete dello Scanner si leggono in più: compaiono nella fotografia, non entrano in ciò che si impara."""
    for _n in [n for n in dir(DalVivo) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def scan(self, righe): (self.c / "scanner.json").write_text(json.dumps({"settimana": str(np.datetime64(self.dom, "D")), "righe": righe}))
    def setUp(self):
        super().setUp(); self.dom = self.g - 1 - (self.g - 1 + 4) % 7; p = lambda a: float(Fonte((self.dom + 1) * G, []).get(M.B.replace("api/v3/", "api/v3/klines"), {"symbol": a + "USDT", "interval": "1d"}).json()[-2][4]); self.p = p
    def test_si_aggiungono_solo_quelle_giuste(self):
        self.scan([{"t": "BTC", "ult": 1.0}, {"t": "X1", "ult": self.p("X1")}, {"t": "X2", "ult": self.p("X2") * 3}, {"t": "ZZZ", "ult": 5.0}, {"t": "X3", "ult": None}])
        r, s, v, _ = self.giro(0); a = {m["a"]: m for m in v["mercati"]}; self.assertEqual((r, v["errori"]), (0, [])); self.assertIn("X1", a); self.assertFalse(a["X1"]["elenco"]); self.assertIn(a["X1"]["forza"]["v"], ("forte", "media", "debole")); self.assertIn("X1", v["grafici"])
        for x in ("X2", "X3", "ZZZ"): self.assertNotIn(x, a)   # stessa sigla e prezzo diverso, niente prezzo, niente coppia
    def test_chi_impara_non_cambia(self):
        _, s0, v0, _ = self.giro(1); (self.c / M.STATO).unlink(); self.scan([{"t": "X1", "ult": self.p("X1")}]); _, s1, v1, _ = self.giro(1); self.assertEqual(s0, s1); self.assertEqual([m for m in v1["mercati"] if m["a"] != "X1"], v0["mercati"]); self.assertEqual(v0["classi"], v1["classi"])
    def test_scanner_illeggibile_non_ferma(self):
        (self.c / "scanner.json").write_text("{"); r, _, v, _ = self.giro(0); self.assertEqual((r, v["errori"]), (0, []))


class Pubblica(unittest.TestCase):
    def test_file_e_dati_mancanti(self):
        from radar.dashboard import pubblica_mercati
        d, s = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()); js, x = pubblica_mercati(s, d); self.assertIsNone(x["v"]); self.assertTrue((s / "mercati.js").exists()); self.assertFalse((s / "mercati").exists())
        (d / M.VISTA).write_text(json.dumps({"mercati": [], "grafici": {"BTC": [1, 2]}})); js, x = pubblica_mercati(s, d); self.assertTrue(x["v"]); self.assertNotIn("grafici", json.loads((s / "mercati/ora.json").read_text()))
        self.assertEqual(json.loads((s / "mercati/grafici.json").read_text()), {"BTC": [1, 2]})

    def test_fuori_dal_repository_e_niente_avvisi(self):
        r = Path(M.__file__).resolve().parents[1]; self.assertIn("data/mercati_ora.json", (r / ".gitignore").read_text()); self.assertNotIn("telegram", Path(M.__file__).read_text().lower())


class NelBrowser(_Base):
    for _n in [n for n in dir(_Base) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    @classmethod
    def setUpClass(cls):
        super().setUpClass(); c = Path(tempfile.mkdtemp()); s = json.loads(M.SEME.read_text()); M.main(c, s["giorno"] * G + 5 * ORA, Fonte(s["giorno"] * G + 5 * ORA, list(dict.fromkeys([*s["lista"]["monete"], *M.FISSE, *M.AZIONI])), ["SOL"]))
        v = json.loads((c / M.VISTA).read_text()); cls.graf = v.pop("grafici"); cls.ora = v

    def apri(self, w=400, h="#mercati", dati=True):
        pg = self.b.new_context(viewport={"width": w, "height": 860}).new_page(); self.errs, self.rete = [], []
        pg.on("pageerror", lambda e: self.errs.append(str(e))); pg.on("request", lambda r: self.rete.append(r.url))
        def via(r):
            u = r.request.url
            if "/mercati/" in u: return r.fulfill(status=200, content_type="application/json", body=json.dumps(self.graf if "grafici" in u else self.ora)) if dati else r.abort()
            return r.continue_() if "127.0.0.1" in u else r.abort()
        pg.route("**/*", via); pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1{h}", wait_until="load"); return pg

    RIGA = "#mkT tbody tr,.mkC"                   # tabella da 900 px, schede sul telefono (02/01/2027)

    def con_dati(self, pg):
        """Il sito di prova può non avere la fotografia oraria: la si dichiara presente e si ridisegna lo Scanner."""
        pg.wait_for_function("window.renderScanner && document.getElementById('scPosB').textContent.length > 20"); pg.evaluate("() => { R._mercati_dati.v = 'x'; renderScanner(); }"); pg.wait_for_selector(self.RIGA, state="attached")

    def test_tre_schede_senza_doppioni(self):
        """29/12/2026, «Scanner troppo confusionario»: W3.2 solo nei Segnali, prezzi di adesso solo in Mercati."""
        for w in (360, 400, 1280):
            pg = self.apri(w); self.con_dati(pg); self.assertEqual(pg.evaluate("location.hash"), "#scanner/mercati"); self.assertEqual(pg.locator("#scTabs [role=tab]").all_inner_texts(), ["Segnali", "Mercati", "Risultati"])
            pg.click("#meAll"); t = pg.inner_text("#scP-mercati"); self.assertEqual(pg.locator(self.RIGA).count(), len(self.ora["mercati"])); self.assertEqual(pg.locator("#mkT").count(), int(w >= 900))   # solo chi ha il prezzo di adesso
            for x in ("non un segnale", "Nessuna misura dice", "Non letti in questo giro: SOL", "Dati fermi" if __import__("time").time() * 1000 - self.ora["aggiornato"] > 3 * ORA else "Prezzi delle", "non hanno un prezzo orario: sono solo in Segnali", "Bitcoin", "Ethereum", "Che cosa è cambiato", "Usciti dal range", "Mosse insolite", "Controcorrente"): self.assertIn(x, t, w)
            for x in ("W3.2", "Short", "Long"): self.assertNotIn(x, t.replace("Short aperto", ""), w)
            self.assertRegex(pg.inner_text("#scQuaB .k-ans"), "Giornata in calo|Giornata in rialzo|Giornata divisa"); self.assertFalse(pg.is_visible("#scSub"))
            pg.click('#meF [data-v="azioni"]'); pg.evaluate("document.getElementById('meAll').hidden || document.getElementById('meAll').click()"); self.assertEqual(pg.locator(self.RIGA).count(), 12); self.assertIn("Non verificata", pg.inner_text("#meL")); pg.click('#meF [data-v="tutte"]'); pg.click("#meAll")
            if w < 900: pg.select_option("#meO", "nome")
            else: pg.click('[data-ord="nome"]'); self.assertEqual(pg.evaluate("document.activeElement.dataset.ord"), "nome")
            L = pg.locator("#mkT tbody th button,.mkC .n b").evaluate_all("L => L.map(b => b.firstChild.textContent)"); self.assertEqual(L, sorted(L, key=str.lower))
            self.assertEqual(pg.input_value("#meO"), "nome"); pg.click("#scDia summary"); self.assertIn("prima di sapere come va a finire", pg.inner_text("#scDiaB")); self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            pg.click("#scTb-segnali"); self.assertEqual(pg.locator("#scPosB .scRowB").count(), len(RIGHE)); self.assertTrue(pg.is_visible("#scSub")); self.assertFalse(pg.is_visible("#scMovB")); self.assertFalse(pg.is_visible("#scSumB"))
            pg.click("#scMov summary"); pg.click("#scRie summary"); self.assertTrue(pg.is_visible("#scMovB")); self.assertTrue(pg.is_visible("#scEspB")); self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            pg.click("#scTb-risultati"); self.assertIn("Forza contro BTC", pg.inner_text("#scVotB")); self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w)
            self.assertEqual(self.errs, []); pg.close()

    def test_scheda_unica(self):
        pg = self.apri(); self.con_dati(pg); pg.click('.mkC[data-t="BTC"]'); pg.wait_for_selector("#mkG svg"); t = pg.inner_text("#sheet .scCoin")
        for x in ("Fra 7 giorni, 8 volte su 10", "Casi simili", "Media di tutti i casi", "medie settimanali", "Perché è short", "Funding medio di 7 giorni", "Contratti aperti", "Livello Infraday sopra"): self.assertIn(x, t)   # prezzo di adesso e W3.2 insieme
        self.assertLess(t.index("medie settimanali"), t.index("Perché è short")); g = pg.locator("#mkG").bounding_box(); pg.mouse.move(g["x"] + 100, g["y"] + 60); self.assertTrue(pg.locator(".mkQ").is_visible())
        chiudi = lambda: (pg.keyboard.press("Escape"), pg.wait_for_function("!document.querySelector('#sheet[open]')"))
        chiudi(); pg.click('.mkB[data-t="BTC"]'); pg.wait_for_selector("#mkG svg"); self.assertEqual(pg.inner_text("#sheet .scCoin"), t)   # la stessa scheda da sintesi, elenco e Segnali
        chiudi(); pg.click("#scTb-segnali"); pg.click('#scPosB .scRowB[data-t="BTC"]'); pg.wait_for_selector("#mkG svg"); self.assertEqual(pg.inner_text("#sheet .scCoin"), t)
        chiudi(); pg.click("#scTb-mercati"); pg.click('#meF [data-v="azioni"]'); pg.fill("#meQ", "nvid"); pg.click('.mkC[data-t="NVDAB"]'); pg.wait_for_selector("#mkG svg"); t = pg.inner_text("#sheet .scCoin"); self.assertIn("non è stata verificata", t); self.assertIn("non seguito da W3.2", t); self.assertNotIn("Funding medio", t)
        self.assertEqual(self.errs, []); pg.close()

    def test_ricerca_e_vecchi_indirizzi(self):
        pg = self.apri(); self.con_dati(pg); pg.fill("#meQ", "nvid"); self.assertEqual(pg.locator(self.RIGA).count(), 1); pg.fill("#meQ", "zzz"); pg.click("#scMerB [data-reset]"); self.assertGreater(pg.locator(self.RIGA).count(), 5); self.assertEqual(pg.evaluate("document.activeElement.id"), "meQ")
        for h, k in (("monete", "segnali"), ("mercato", "mercati"), ("movimenti", "segnali")):
            pg.evaluate(f"location.hash = '#scanner/{h}'"); pg.wait_for_function(f"location.hash === '#scanner/{k}'"); self.assertTrue(pg.is_visible(f"#scP-{k}"))
        pg.fill("#scQ", "zzz"); pg.click("#scPosB [data-reset]"); self.assertEqual(pg.locator("#scPosB .scRowB").count(), len(RIGHE))   # le due ricerche sono indipendenti
        pg.evaluate("location.hash = '#mercati'"); pg.wait_for_function("location.hash === '#scanner/mercati'"); self.assertTrue(pg.locator(self.RIGA).first.is_visible()); self.assertEqual(pg.get_attribute('.tabbar a[data-v="scanner"]', "aria-current"), "page"); self.assertEqual(self.errs, []); pg.close()

    def test_menu_e_dati_assenti(self):
        pg = self.apri(400, "#altro"); self.assertFalse([u for u in self.rete if "mercati" in u]); self.assertEqual(pg.locator('a[href="#mercati"]').count(), 0)
        x = pg.locator("#v-altro .altC").evaluate_all("L => L.map(a => Math.round(a.getBoundingClientRect().left))"); self.assertEqual((len(x), len(set(x))), (8, 2)); self.assertEqual(self.errs, []); pg.close()   # due colonne sul telefono
        pg = self.apri(dati=False); pg.wait_for_function("window.renderScanner && document.getElementById('scPosB').textContent.length > 20"); pg.evaluate("() => { R._mercati_dati.v = 'x'; renderScanner(); }"); pg.wait_for_selector("[data-riprova]")
        self.assertIn("non sono arrivati", pg.inner_text("#scMerB")); pg.click("#scTb-segnali"); self.assertGreater(pg.locator("#scPosB .scRowB:visible").count(), 0); self.assertTrue(pg.evaluate("document.getElementById('scQua').hidden")); self.assertEqual(self.errs, []); pg.close()   # senza prezzi Mercati lo dice e i Segnali restano


if __name__ == "__main__":
    unittest.main()
