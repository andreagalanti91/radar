"""Metriche di lettura dei wallet seguiti (radar/seguiti_metriche.py) e loro uso in radar/seguiti.py. Niente rete."""
import json
import tempfile
import unittest
from pathlib import Path

from radar import seguiti as S
from radar import seguiti_metriche as M

ROOT = Path(__file__).resolve().parents[1]
W3 = ROOT / "data" / "seguiti" / "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352.json"
DAY = 86_400_000
ORA = 1_798_000_000_000   # 2026-12-23


def riga(g, valore, risultato):
    return [g, valore, risultato, valore, risultato]


class Rendimento(unittest.TestCase):
    def test_twr_calo_mesi_indice(self):
        conto = [riga("2026-01-30", 1000.0, 0.0), riga("2026-01-31", 1100.0, 100.0),   # +10%
                 riga("2026-02-01", 880.0, -120.0),                                       # −20%
                 riga("2026-02-02", 968.0, -32.0)]                                        # +10%
        r = M.rendimento(conto, minimo=100.0)
        self.assertAlmostEqual(r["twr"], round(1.1 * 0.8 * 1.1 - 1, 4))
        self.assertEqual((r["dd_max"], r["dd_dal"], r["dd_al"]), (-0.2, "2026-01-31", "2026-02-01"))
        self.assertEqual(r["mesi"], [["2026-01", 0.1], ["2026-02", round(0.8 * 1.1 - 1, 4)]])
        self.assertEqual(r["indice"], [["2026-01-30", 100.0], ["2026-01-31", 110.0], ["2026-02-01", 88.0], ["2026-02-02", 96.8]])
        self.assertEqual((r["dal"], r["al"], r["n_punti"], r["giorni"]), ("2026-01-30", "2026-02-02", 4, 3))
        self.assertIsNone(r["annuo"])   # meno di 90 giorni: niente annualizzato
        self.assertIn("Un punto al giorno", r["nota"])

    def test_depositi_e_prelievi_non_creano_rendimento(self):
        conto = [riga("2026-03-01", 10_000.0, 0.0),
                 riga("2026-03-02", 110_000.0, 0.0),     # deposito di 100 k$: risultato fermo
                 riga("2026-03-03", 60_000.0, 0.0),      # prelievo di 50 k$
                 riga("2026-03-04", 66_000.0, 6_000.0)]  # +10% sul conto di 60 k$
        r = M.rendimento(conto)
        self.assertAlmostEqual(r["twr"], 0.1)
        self.assertEqual(r["dd_max"], 0.0)
        self.assertAlmostEqual(r["indice"][2][1], 100.0)

    def test_deposito_in_un_tratto_rado_non_gonfia_il_rendimento(self):
        # caso reale di Wallet 2 (12/2025): conto da 2 k$, 300 k$ depositati in settimana, +1,8 k$ di risultato
        conto = [riga("2025-12-17", 2_063.75, -580.69), riga("2025-12-24", 303_882.29, 1_237.85)]
        r = M.rendimento(conto)
        self.assertLess(r["twr"], 0.02)      # con Δrisultato / valore prima sarebbe +88%
        self.assertGreater(r["twr"], 0.0)
        self.assertIn("Punti radi", r["nota"])

    def test_punto_sotto_mille_dollari_scartato(self):
        conto = [riga("2026-08-19", 900_000.0, 900_000.0), riga("2026-08-26", 915.0, 930_000.0),
                 riga("2026-09-02", 945_000.0, 945_000.0)]   # +5%, senza flussi
        pts, scartati = M.rendimenti_puntuali(conto)
        self.assertEqual(scartati, 1)
        self.assertEqual([p[0] for p in pts], ["2026-08-19", "2026-09-02"])
        self.assertAlmostEqual(pts[1][1], 0.05)
        self.assertIn("Punti scartati: 1", M.rendimento(conto)["nota"])

    def test_annuo_e_dal_seguito(self):
        conto = [riga("2025-01-01", 1000.0, 0.0), riga("2025-07-02", 1500.0, 500.0), riga("2026-01-01", 2000.0, 1000.0),
                 riga("2026-01-02", 1900.0, 900.0), riga("2026-01-03", 2090.0, 1090.0)]
        r = M.rendimento_con_seguito(conto, "2026-01-01")
        self.assertAlmostEqual(r["twr"], 1.09, places=4)
        self.assertIsNotNone(r["annuo"])
        ds = r["dal_seguito"]
        self.assertEqual((ds["dal"], ds["al"], ds["n_punti"]), ("2026-01-01", "2026-01-03", 3))
        self.assertAlmostEqual(ds["twr"], round(0.95 * 1.1 - 1, 4))
        self.assertEqual(ds["dd_max"], -0.05)
        self.assertIsNone(ds["annuo"])
        self.assertIsNone(M.rendimento_con_seguito(conto, None)["dal_seguito"])
        self.assertIsNone(M.rendimento([riga("2026-01-01", 1000.0, 0.0)]))


def op(moneta, lato, netto, **k):
    o = {"moneta": moneta, "lato": lato, "netto": netto, "inizio_visibile": True, "eventi": [], "max_usd": 10_000.0,
         "durata_ore": 10.0, "stato": "chiusa"}
    o.update(k)
    return o


class Qualita(unittest.TestCase):
    def test_aggiunte_sotto_media(self):
        scala = [[0, "a", 1, 100.0], [60, "+", 1, 99.5], [120, "+", 1, 99.2]]   # scala d'ingresso entro l'1%: non conta
        self.assertEqual(M.aggiunte_sotto_media(scala, "long"), 0)
        media = [[0, "a", 1, 100.0], [1, "+", 1, 90.0], [2, "-", 1, 95.0], [3, "+", 2, 92.0], [4, "c", 3, 99.0]]
        self.assertEqual(M.aggiunte_sotto_media(media, "long"), 2)   # 90 < 100; 92 < 95 (medio dopo la prima aggiunta)
        self.assertEqual(M.aggiunte_sotto_media([[0, "a", 1, 100.0], [1, "+", 1, 105.0]], "short"), 1)
        self.assertEqual(M.aggiunte_sotto_media([[0, "a", 1, 100.0], [1, "+", 1, 95.0]], "short"), 0)

    def test_vinte_corrette_e_perdenti_aperte(self):
        chiuse = [op("BTC", "long", 1000.0, durata_ore=5.0,
                     eventi=[[0, "a", 1, 100.0], [1, "+", 1, 90.0], [2, "c", 2, 99.0]]),
                  op("ETH", "short", 300.0, durata_ore=20.0), op("SOL", "long", 200.0, durata_ore=30.0),
                  op("DOGE", "long", 100.0, durata_ore=40.0), op("XRP", "long", -400.0, durata_ore=50.0),
                  op("PEPE", "long", -50.0, polvere=True)]
        aperte = [{"moneta": "GRASS", "lato": "long", "netto": 50.0, "non_realizzato": -3000.0, "netto_con_aperto": -2950.0,
                   "max_usd": 10_000.0, "aperta_il": "2026-12-13T00:00:00Z", "inizio_visibile": True, "stato": "aperta",
                   "eventi": [[0, "a", 1, 0.6], [1, "+", 1, 0.45]]},
                  {"moneta": "BTC", "lato": "short", "netto": 0.0, "non_realizzato": 500.0, "netto_con_aperto": 500.0,
                   "max_usd": 10_000.0, "aperta_il": "2026-12-20T00:00:00Z", "inizio_visibile": True, "stato": "aperta", "eventi": []}]
        q = M.qualita(chiuse, aperte, ORA, {"BTC": 600.0, "ETH": 300.0, "SOL": 100.0})
        self.assertEqual(q["n_chiuse"], 5)                      # la polvere non conta
        self.assertEqual(q["vinte_chiuse"], 0.8)
        self.assertEqual(q["vinte_corretta"], round(4 / 6, 4))   # la GRASS in perdita conta come persa
        self.assertEqual(len(q["perdenti_aperte"]), 1)
        p = q["perdenti_aperte"][0]
        self.assertEqual((p["moneta"], p["non_realizzato"], p["pct"]), ("GRASS", -3000.0, -30.0))
        self.assertAlmostEqual(p["giorni"], (ORA - 1_797_120_000_000) / DAY, places=1)
        self.assertEqual(q["non_realizzato_perdenti"], -3000.0)
        a = q["aggiunte_in_perdita"]
        self.assertEqual((a["chiuse_con_aggiunte"], a["su"], a["di_cui_chiuse_in_utile"], a["aperte_con_aggiunte"]), (1, 5, 1, ["GRASS"]))
        self.assertEqual(q["profit_factor"], round(1600 / 400, 2))
        self.assertEqual(q["quota_3_migliori"], round(1500 / 1200, 4))
        self.assertEqual(q["durata_mediana_ore"], 30.0)
        self.assertEqual(q["quota_volume"], {"BTC": 0.6, "ETH": 0.3})

    def test_senza_operazioni(self):
        q = M.qualita([], [], ORA, {})
        self.assertEqual((q["vinte_chiuse"], q["vinte_corretta"], q["profit_factor"], q["quota_volume"]), (None, None, None, None))


def ordine(lato, prezzo, q, px_ora, **k):
    o = {"moneta": k.pop("moneta", "BTC"), "lato": lato, "prezzo": prezzo, "quantita": q, "tipo": "limite", "riduce_solo": False,
         "prezzo_ora": px_ora, "distanza_pct": round(100 * (prezzo / px_ora - 1), 2)}
    o.update(k)
    return o


class ScenarioOrdini(unittest.TestCase):
    def test_short_che_gira_in_long(self):
        px = 100.0
        ordini = [ordine("compra", p, 4, px) for p in (96.0, 99.0, 97.0, 98.0)] + [ordine("vende", 105.0, 5, px)]
        pos = [{"moneta": "BTC", "monete": -10.0, "valore": 1000.0}, {"moneta": "ETH", "monete": 2.0, "valore": 500.0}]
        s = M.scenario_ordini(ordini, pos, {"BTC": px}, base=1000.0)
        b = s["monete"]["BTC"]
        self.assertEqual(b["posizione_ora"], {"monete": -10.0, "usd": -1000.0})
        self.assertEqual(b["se_scende"]["livelli"], [[99.0, -6.0], [98.0, -2.0], [97.0, 2.0], [96.0, 6.0]])
        self.assertTrue(b["se_scende"]["gira"])
        self.assertEqual(b["se_scende"]["gira_a"], 97.0)
        self.assertEqual(b["se_sale"]["livelli"], [[105.0, -15.0]])
        self.assertFalse(b["se_sale"]["gira"])
        # percorso con la posizione più grande in $: sopra (−15 × 105 = −1575) contro sotto (+6 × 96 = 576)
        self.assertEqual(b["posizione_se_tutti"], {"monete": -15.0, "usd": -1575.0, "percorso": "se_sale"})
        self.assertFalse(b["gira"])
        self.assertEqual(s["esposizione_ora"], 1500.0)
        self.assertEqual(s["esposizione_se_tutti"], 1575.0 + 500.0)   # ETH senza ordini resta com'è
        self.assertEqual((s["leva_ora"], s["leva_se_tutti"]), (1.5, 2.075))

    def test_giro_di_lato_scelto_come_caso_peggiore(self):
        px = 45_000.0
        ordini = [ordine("compra", 45_000.0 - 1000 * i, 10, px) for i in range(1, 5)]
        s = M.scenario_ordini(ordini, [{"moneta": "BTC", "monete": -5.0, "valore": 225_000.0}], {"BTC": px}, base=200_000.0)
        b = s["monete"]["BTC"]
        self.assertTrue(b["gira"])
        self.assertEqual(b["posizione_se_tutti"]["percorso"], "se_scende")
        self.assertEqual(b["posizione_se_tutti"]["monete"], 35.0)
        self.assertEqual(s["leva_se_tutti"], round(35 * 41_000 / 200_000, 3))

    def test_riduce_solo_non_inverte(self):
        px = 100.0
        ordini = [ordine("compra", 95.0, 20, px, riduce_solo=True), ordine("compra", 90.0, 3, px),
                  ordine("compra", 110.0, 0, px, tipo="stop", su_tutta_la_posizione=True)]
        s = M.scenario_ordini(ordini, [{"moneta": "BTC", "monete": -10.0, "valore": 1000.0}], {"BTC": px}, base=None)
        b = s["monete"]["BTC"]
        self.assertEqual(b["se_scende"]["livelli"], [[95.0, 0.0], [90.0, 3.0]])   # il riduce_solo chiude soltanto
        self.assertEqual(b["se_sale"]["livelli"], [[110.0, 0.0]])                 # stop su tutta la posizione: chiude
        self.assertTrue(b["se_scende"]["gira"])
        self.assertIsNone(s["leva_se_tutti"])

    def test_senza_posizione_e_senza_prezzo(self):
        o = ordine("compra", 50.0, 2, 55.0, moneta="ETH")
        o2 = {"moneta": "ETH", "lato": "compra", "prezzo": 40.0, "quantita": 1, "riduce_solo": False}
        s = M.scenario_ordini([o, o2], [], {}, base=100.0)
        e = s["monete"]["ETH"]
        self.assertEqual(e["posizione_ora"], {"monete": 0.0, "usd": 0.0})
        self.assertFalse(e["se_scende"]["gira"])   # da flat non si "gira"
        self.assertEqual(s["ordini_senza_prezzo"], 1)
        self.assertEqual(s["esposizione_se_tutti"], 100.0)


class W32(unittest.TestCase):
    def test_lati_ed_etichette(self):
        self.assertEqual(M.lato_w32({"status": "aperto", "side": "short"}), "short")
        self.assertEqual(M.lato_w32({"status": "uscita", "side": "long"}), "long")
        self.assertEqual(M.lato_w32({"status": "nessuno", "side": "short"}), "flat")
        self.assertEqual(M.lato_w32({"status": "segnale", "side": "long"}), "flat")
        self.assertIsNone(M.lato_w32(None))
        self.assertEqual(M.etichetta("short", "short"), "stesso lato")
        self.assertEqual(M.etichetta("long", "short"), "lato opposto")
        self.assertEqual(M.etichetta("long", "flat"), "W3.2 flat")
        self.assertEqual(M.etichetta("flat", "flat"), "W3.2 flat")
        self.assertEqual(M.etichetta("flat", "long"), "wallet flat")
        self.assertIsNone(M.etichetta("long", None))

    def test_w32_flat_e_storico_assente(self):
        pos = [{"moneta": "BTC", "monete": -1.0}, {"moneta": "xyz:ETH", "monete": 3.0}]
        out = M.w32(pos, [], {"lati": {"BTC": "flat", "ETH": "short"}, "storico": {"BTC": None, "ETH": None}}, "2026-12-21", None)
        self.assertEqual(out["BTC"], {"wallet": "short", "w32": "flat", "etichetta": "W3.2 flat", "storico": None})
        self.assertEqual(out["ETH"]["etichetta"], "wallet flat")   # xyz:ETH non è ETH
        vuoto = M.w32(pos, [], None, "2026-12-21", None)
        self.assertEqual((vuoto["BTC"]["w32"], vuoto["BTC"]["etichetta"], vuoto["BTC"]["storico"]), (None, None, None))

    def test_storico_giorni_concordi_e_discordi(self):
        ops = [{"moneta": "BTC", "lato": "long", "aperta_il": "2026-12-01T10:00:00Z", "chiusa_il": "2026-12-04T10:00:00Z"},
               {"moneta": "BTC", "lato": "short", "aperta_il": "2026-12-06T10:00:00Z", "chiusa_il": None},
               {"moneta": "BTC", "lato": "long", "aperta_il": "2026-12-05T00:00:00Z", "chiusa_il": "2026-12-05T01:00:00Z", "polvere": True},
               {"moneta": "ETH", "lato": "long", "aperta_il": "2026-12-01T00:00:00Z", "chiusa_il": None}]
        w3 = [["2026-11-20", "2026-12-03", "long"], ["2026-12-08", None, "long"]]
        s = M.storico_lati(ops, "BTC", w3, "2026-12-09", "2026-12-10", "2026-12-01T10:00:00Z", giorni=10)
        # fine giornata 1..9/12: wallet L L L flat flat S S S S; W3.2 L L flat flat flat flat flat L L
        self.assertEqual((s["dal"], s["al"], s["giorni"]), ("2026-12-01", "2026-12-09", 9))
        self.assertEqual((s["concordi"], s["discordi"], s["neutri"]), (2, 2, 5))
        self.assertEqual(s["quota_concordi"], 0.5)
        self.assertIsNone(M.storico_lati(ops, "BTC", w3, "2026-11-01", "2026-12-10", "2026-12-01T00:00:00Z"))

    def test_intervalli_da_simulate(self):
        r = {"trades": [{"entry": "2026-05-25", "exit": "2026-08-20", "side": "short"}], "open": {"entry": "2026-11-16", "side": "short"}}
        self.assertEqual(M.intervalli_w32(r), [["2026-05-25", "2026-08-20", "short"], ["2026-11-16", None, "short"]])

    def test_contesto_senza_dati_non_alza_errori(self):
        with tempfile.TemporaryDirectory() as td:
            log = []
            c = M.carica_contesto(Path(td), log.append)
            self.assertEqual(c, {"lati": None, "storico": {"BTC": None, "ETH": None}, "btc_chiusure": None})
            (Path(td) / "state.json").write_text(json.dumps({"weekly": {"status": "aperto", "side": "short"}, "weekly_eth": {"status": "nessuno"}}))
            for n in ("spot", "perp", "funding", "metrics", "fng"):
                (Path(td) / f"{n}.csv").write_text("date,close\nrotto\n")
            c = M.carica_contesto(Path(td), log.append)
            self.assertEqual(c["lati"], {"BTC": "short", "ETH": "flat"})
            self.assertIsNone(c["storico"]["BTC"])          # csv illeggibili: storico assente, messaggio nel log
            self.assertTrue(any("storico W3.2 BTC" in x for x in log))


class Confronto(unittest.TestCase):
    def serie(self, rendimenti, v0=100_000.0):
        out, v, pnl = [], v0, 0.0
        for i, r in enumerate(rendimenti):
            g = f"2026-{1 + (7 * i) // 28:02d}-{1 + (7 * i) % 28:02d}"
            out.append(riga(g, v, pnl))
            pnl += v * r
            v *= 1 + r
        return out

    def test_matrice_e_settimane_in_comune(self):
        r = [0.01, -0.02, 0.03, 0.0, 0.02, -0.01, 0.015]
        a = {"indirizzo": "0xa", "nome": "A", "serie": {"conto": self.serie(r)}, "rendimento": {"twr": 0.1, "dal_seguito": None},
             "qualita": {"vinte_chiuse": 0.9}, "scenario_ordini": {"leva_se_tutti": 2.0}, "conto": {"leva_effettiva": 1.0},
             "w32": {"BTC": {"etichetta": "stesso lato"}, "ETH": {"etichetta": None}}}
        b = {"indirizzo": "0xb", "nome": "B", "serie": {"conto": self.serie([2 * x for x in r])}}
        c = {"indirizzo": "0xc", "nome": "C", "serie": {"conto": self.serie(r[:3])}}
        conf = M.confronto([a, b, c], None, "2026-12-21T00:00:00Z")
        k = conf["correlazione"]
        self.assertEqual(k["etichette"], ["A", "B", "C"])
        self.assertEqual(k["matrice"][0][1], 1.0)
        self.assertEqual(k["n_settimane"][0][1], len(r) - 1)
        self.assertIsNone(k["matrice"][0][2])               # 2 settimane in comune: troppo poche
        self.assertEqual(conf["wallet"][0]["w32"], {"BTC": "stesso lato", "ETH": None})
        self.assertEqual((conf["wallet"][0]["vinte_chiuse"], conf["wallet"][0]["leva_se_tutti"]), (0.9, 2.0))
        self.assertIsNone(conf["wallet"][1]["twr"])

    def test_con_btc(self):
        chiusure = [(f"2026-01-{d:02d}", 100.0 + d) for d in range(1, 32)]
        w = M.settimanali_prezzo(chiusure)
        self.assertAlmostEqual(w["2026-W02"], 111 / 104 - 1)   # domenica 4/1 → domenica 11/1
        conf = M.confronto([], chiusure, None)
        self.assertEqual(conf["correlazione"]["etichette"], ["BTC"])


class FintaApi:
    """Risposte finte dell'API pubblica per un giro completo di seguiti.aggiorna (nessuna rete)."""

    def __init__(self):
        self.log, self.calls = [], 0

    def post(self, body, weight=20):
        self.calls += 1
        t = body["type"]
        if t == "perpDexs":
            return [None]
        if t == "userFillsByTime":
            f = lambda k, lato, start, pnl: {"time": ORA - (40 - k) * DAY, "tid": k, "coin": "BTC", "side": lato, "px": "40000",
                                             "sz": "1", "startPosition": start, "closedPnl": pnl, "fee": "1", "oid": k, "dir": "x"}
            return [f(1, "B", "0", "0"), f(2, "A", "1", "500"), f(3, "A", "0", "0")]
        if t == "userFunding":
            return []
        if t == "clearinghouseState":
            return {"marginSummary": {"accountValue": "100000", "totalNtlPos": "40000", "totalMarginUsed": "4000"}, "withdrawable": "0",
                    "assetPositions": [{"position": {"coin": "BTC", "szi": "-1", "positionValue": "40000", "entryPx": "40000",
                                                     "unrealizedPnl": "0", "leverage": {"value": 10, "type": "cross"}, "marginUsed": "4000",
                                                     "cumFunding": {"sinceOpen": "0"}}}]}
        if t == "frontendOpenOrders":
            return [{"coin": "BTC", "side": "B", "limitPx": "38000", "sz": "3", "origSz": "3", "orderType": "Limit", "timestamp": ORA, "oid": 9}]
        if t == "spotClearinghouseState":
            return {"balances": []}
        if t in ("userAbstraction", "delegatorSummary"):
            return None
        if t == "allMids":
            return {"BTC": "40000"}
        if t == "userNonFundingLedgerUpdates":
            return []
        if t == "portfolio":
            av = [[ORA - (40 - i) * DAY, str(100_000 + 100 * i)] for i in range(41)]
            pn = [[ORA - (40 - i) * DAY, str(100 * i)] for i in range(41)]
            return [["allTime", {"accountValueHistory": av, "pnlHistory": pn, "vlm": "0"}]]
        raise AssertionError(t)


class Integrazione(unittest.TestCase):
    def test_giro_completo_scrive_metriche_confronto_e_riepilogo(self):
        a = "0x" + "a" * 40
        with tempfile.TemporaryDirectory() as td:
            dati = Path(td) / "data"
            d = dati / "seguiti"
            d.mkdir(parents=True)
            (dati / "state.json").write_text(json.dumps({"weekly": {"status": "nessuno"}, "weekly_eth": {"status": "aperto", "side": "long"}}))
            (d / S.ELENCO).write_text(json.dumps([{"indirizzo": a, "nome": "Wallet X", "aggiunto": "2026-12-10"}]))
            out = S.aggiorna(data_dir=d, api=FintaApi(), ora_ms=ORA, log=lambda *_: None)
            doc = out[a]
            self.assertNotIn("errore", doc)
            self.assertAlmostEqual(doc["rendimento"]["twr"], 0.04, places=3)
            self.assertEqual(doc["rendimento"]["dal_seguito"]["dal"], "2026-12-10")
            self.assertEqual(doc["qualita"]["vinte_chiuse"], 1.0)
            self.assertEqual(doc["qualita"]["quota_volume"], {"BTC": 1.0, "ETH": 0.0})
            sc = doc["scenario_ordini"]["monete"]["BTC"]
            self.assertTrue(sc["gira"])
            self.assertEqual(sc["posizione_se_tutti"]["monete"], 2.0)
            self.assertEqual(doc["w32"]["BTC"]["etichetta"], "W3.2 flat")
            self.assertEqual(doc["w32"]["ETH"]["etichetta"], "wallet flat")
            self.assertIsNone(doc["w32"]["BTC"]["storico"])   # nessun csv di W3.2 accanto: storico null
            salvato = json.loads((d / f"{a}.json").read_text())
            self.assertEqual(salvato["rendimento"]["twr"], doc["rendimento"]["twr"])
            conf = json.loads((d / S.CONFRONTO).read_text())
            self.assertEqual([w["nome"] for w in conf["wallet"]], ["Wallet X"])
            r = json.loads((d / S.ELENCO).read_text())[0]["riepilogo"]
            self.assertEqual((r["twr"], r["w32"]), (doc["rendimento"]["twr"], {"BTC": "W3.2 flat", "ETH": "wallet flat"}))
            self.assertIn("twr_dal_seguito", r)
            self.assertIn("vinte_corretta", r)

    def test_errore_di_una_metrica_non_ferma_il_giro(self):
        a = "0x" + "b" * 40
        vera = M.qualita
        log = []
        try:
            M.qualita = lambda *x, **k: 1 / 0
            with tempfile.TemporaryDirectory() as td:
                out = S.aggiorna([{"indirizzo": a}], data_dir=Path(td), api=FintaApi(), ora_ms=ORA, log=log.append)
        finally:
            M.qualita = vera
        self.assertIsNone(out[a]["qualita"])
        self.assertIsNotNone(out[a]["rendimento"])
        self.assertTrue(any("metrica qualita" in x for x in log))


@unittest.skipUnless(W3.exists(), "documento di Wallet 3 assente")
class Wallet3Reale(unittest.TestCase):
    """Ordine di grandezza sul documento vero (analisi manuale del 21/12/2026: +149% dal 12/11/2025, calo massimo −25%)."""

    def test_ordine_di_grandezza(self):
        d = json.loads(W3.read_text(encoding="utf-8"))
        r = M.rendimento(d["serie"]["conto"])
        self.assertTrue(1.2 <= r["twr"] <= 1.8, r["twr"])
        self.assertTrue(-0.35 <= r["dd_max"] <= -0.15, r["dd_max"])
        q = M.qualita(d["operazioni"]["chiuse"], d["operazioni"]["aperte"], d["aggiornato_ms"])
        self.assertTrue(0.75 <= q["vinte_chiuse"] <= 0.95, q["vinte_chiuse"])
        self.assertLessEqual(q["vinte_corretta"], q["vinte_chiuse"])


if __name__ == "__main__":
    unittest.main()
