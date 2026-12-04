"""Wallet seguiti (radar/seguiti.py): ricostruzione delle operazioni dalle esecuzioni. Solo funzioni pure, niente rete."""
import csv
import io
import tempfile
import unittest
from pathlib import Path

from radar import seguiti as S

H = 3600_000
T0 = 1_780_000_000_000


class Libro:
    """Costruisce esecuzioni finte tenendo la posizione per moneta, come fa l'API (startPosition, closedPnl)."""

    def __init__(self):
        self.pos, self.costo, self.tid, self.righe = {}, {}, 0, []

    def fill(self, coin, ore, lato, sz, px, fee=1.0, oid=None, start=None, pnl=None, **extra):
        p = self.pos.get(coin, 0.0) if start is None else start
        d = sz if lato == "B" else -sz
        chiude = min(sz, abs(p)) if p * d < 0 else 0.0
        if pnl is None:
            pnl = chiude * (px - self.costo.get(coin, px)) * (1 if p > 0 else -1)
        dopo = p + d
        if p * d >= 0:   # apre o aggiunge: prezzo di carico medio
            self.costo[coin] = (abs(p) * self.costo.get(coin, px) + sz * px) / (abs(p) + sz)
        elif abs(d) > abs(p):   # inversione: il resto parte dal prezzo dell'esecuzione
            self.costo[coin] = px
        self.pos[coin] = dopo
        self.tid += 1
        f = {"coin": coin, "px": str(px), "sz": str(sz), "side": lato, "time": T0 + int(ore * H), "startPosition": str(p),
             "dir": "x", "closedPnl": str(pnl), "fee": str(fee), "feeToken": "USDC", "oid": oid or 1000 + self.tid,
             "tid": self.tid, "crossed": True, **extra}
        self.righe.append(S.normalizza(f, "0xme"))
        return self

    def ops(self):
        return S.ricostruisci(self.righe)


class Ricostruzione(unittest.TestCase):
    def test_apertura_aggiunte_chiusura(self):
        ops = (Libro().fill("BTC", 0, "B", 1, 100).fill("BTC", 1, "B", 1, 110).fill("BTC", 2, "B", 2, 120)
               .fill("BTC", 10, "A", 4, 130).ops())
        self.assertEqual(len(ops), 1)
        o = ops[0]
        self.assertEqual((o["moneta"], o["lato"], o["stato"], o["inizio_visibile"]), ("BTC", "long", "chiusa", True))
        self.assertEqual((o["n_aggiunte"], o["n_riduzioni"], o["n_esecuzioni"]), (2, 0, 4))
        self.assertEqual(o["durata_ore"], 10.0)
        self.assertAlmostEqual(o["prezzo_ingresso"], 112.5)      # (100 + 110 + 2×120) / 4
        self.assertAlmostEqual(o["prezzo_uscita"], 130.0)
        self.assertEqual(o["max_monete"], 4.0)
        self.assertAlmostEqual(o["max_usd"], 4 * 120)            # posizione dopo ogni esecuzione × prezzo di quella esecuzione
        self.assertAlmostEqual(o["realizzato"], 4 * (130 - 112.5))
        self.assertAlmostEqual(o["commissioni"], 4.0)
        self.assertAlmostEqual(o["netto"], 70.0 - 4.0)
        self.assertAlmostEqual(o["netto_pct"], round(100 * 66 / 480, 2))
        self.assertEqual([e[1] for e in o["eventi"]], ["a", "+", "+", "c"])
        self.assertEqual(o["eventi"][0], [T0 // 1000, "a", 1.0, 100.0])
        self.assertEqual(o["id"], f"BTC|{T0}")

    def test_riduzione_parziale_e_operazione_aperta(self):
        ops = (Libro().fill("ETH", 0, "A", 10, 50).fill("ETH", 5, "B", 4, 40).fill("ETH", 6, "B", 3, 45).ops())
        self.assertEqual(len(ops), 1)
        o = ops[0]
        self.assertEqual((o["lato"], o["stato"], o["chiusa_il"], o["durata_ore"]), ("short", "aperta", None, None))
        self.assertEqual((o["n_aggiunte"], o["n_riduzioni"]), (0, 2))
        self.assertAlmostEqual(o["residuo"], -3.0)
        self.assertAlmostEqual(o["realizzato"], 4 * 10 + 3 * 5)
        self.assertAlmostEqual(o["prezzo_uscita"], (4 * 40 + 3 * 45) / 7, places=4)
        self.assertEqual([e[1] for e in o["eventi"]], ["a", "-", "-"])
        self.assertEqual(S.posizioni_finali(ops), {"ETH": -3.0})

    def test_stesso_ordine_un_solo_evento(self):
        # un ordine eseguito in tre pezzi è una sola aggiunta, non tre
        ops = (Libro().fill("SOL", 0, "B", 1, 10, oid=7).fill("SOL", 0.01, "B", 1, 10, oid=7)
               .fill("SOL", 1, "B", 1, 11, oid=8).fill("SOL", 1.01, "B", 1, 11, oid=8).fill("SOL", 1.02, "B", 1, 11, oid=8)
               .fill("SOL", 2, "A", 5, 12, oid=9).ops())
        o = ops[0]
        self.assertEqual((o["n_esecuzioni"], o["n_aggiunte"], o["n_riduzioni"]), (6, 1, 0))
        self.assertEqual([(e[1], e[2]) for e in o["eventi"]], [("a", 2.0), ("+", 3.0), ("c", 5.0)])

    def test_inversione_chiude_e_riapre(self):
        ops = (Libro().fill("BTC", 0, "B", 2, 100).fill("BTC", 3, "A", 5, 110, fee=5.0).fill("BTC", 8, "B", 3, 100).ops())
        self.assertEqual(len(ops), 2)
        a, b = ops
        self.assertEqual((a["lato"], a["stato"], b["lato"], b["stato"]), ("long", "chiusa", "short", "chiusa"))
        self.assertEqual(a["chiusa_ms"], b["aperta_ms"])           # stessa esecuzione: chiusura + nuova apertura
        self.assertAlmostEqual(a["realizzato"], 20.0)              # tutto il risultato alla parte che chiude
        self.assertAlmostEqual(a["commissioni"], 1.0 + 5.0 * 2 / 5)  # commissione in proporzione alla quantità
        self.assertAlmostEqual(b["commissioni"], 5.0 * 3 / 5 + 1.0)
        self.assertAlmostEqual(b["prezzo_ingresso"], 110.0)
        self.assertAlmostEqual(b["max_monete"], 3.0)
        self.assertAlmostEqual(b["realizzato"], 30.0)
        self.assertEqual([e[1] for e in a["eventi"]], ["a", "c"])
        self.assertEqual([e[1] for e in b["eventi"]], ["a", "c"])
        self.assertAlmostEqual(a["realizzato"] + b["realizzato"], sum(float(f["pnl"]) for f in self._righe(0)))

    def _righe(self, _):
        return Libro().fill("BTC", 0, "B", 2, 100).fill("BTC", 3, "A", 5, 110, fee=5.0).fill("BTC", 8, "B", 3, 100).righe

    def test_inizio_non_visibile(self):
        # short di 10 già aperto a 50 prima della prima esecuzione: aggiunge 5 a 56, riduce 3 a 40, chiude a 45
        costo = (10 * 50 + 5 * 56) / 15
        lb = Libro()
        lb.costo["XRP"] = 50.0
        lb.fill("XRP", 0, "A", 5, 56, start=-10.0).fill("XRP", 4, "B", 3, 40).fill("XRP", 9, "B", 12, 45)
        ops = lb.ops()
        self.assertEqual(len(ops), 1)
        o = ops[0]
        self.assertFalse(o["inizio_visibile"])
        self.assertTrue(o["ingresso_stimato"])
        self.assertEqual((o["lato"], o["stato"], o["n_aggiunte"], o["n_riduzioni"]), ("short", "chiusa", 1, 1))
        self.assertAlmostEqual(o["prezzo_ingresso"], costo, places=4)   # ricavato dal closedPnl della prima riduzione
        self.assertEqual(o["max_monete"], 15.0)
        self.assertAlmostEqual(o["realizzato"], 3 * (costo - 40) + 12 * (costo - 45), places=6)
        self.assertEqual(o["eventi"][0][1], "+")                       # nessun evento "apre": non si è visto
        self.assertEqual(o["eventi"][-1][1], "c")
        # la parte già aperta conta nell'esposizione massima al suo prezzo di carico
        self.assertGreaterEqual(o["max_usd"], 10 * 50 - 0.01)
        stima, senza = S.non_realizzato_iniziale(ops)
        self.assertAlmostEqual(stima, -(56 - 50) * 10, places=4)        # short in perdita di 6 a moneta alla prima esecuzione
        self.assertEqual(senza, 0)

    def test_inizio_non_visibile_ancora_aperta_usa_lo_stato(self):
        lb = Libro()
        lb.fill("UNI", 0, "A", 5, 8, start=-10.0)
        ops = lb.ops()
        self.assertIsNone(ops[0]["prezzo_ingresso"])
        pos = [S.posizione({"coin": "UNI", "szi": "-15", "entryPx": "9.0", "positionValue": "105", "unrealizedPnl": "30",
                            "liquidationPx": "40", "leverage": {"type": "cross", "value": 5}, "marginUsed": "21",
                            "cumFunding": {"sinceOpen": "-2.5"}})]
        S.completa_aperte(ops, pos)
        o = ops[0]
        self.assertAlmostEqual(o["prezzo_ingresso"], 9.0)
        self.assertEqual((o["non_realizzato"], o["prezzo_liq"]), (30.0, 40.0))
        self.assertAlmostEqual(o["netto_con_aperto"], 30.0 - 1.0)
        self.assertEqual(pos[0]["funding_da_apertura"], 2.5)            # cumFunding è "pagato": qui col segno del conto
        self.assertTrue(S.quadra_posizioni(ops, pos)["ok"])

    def test_posizione_senza_esecuzioni(self):
        ops = Libro().fill("BTC", 0, "B", 1, 100).ops()
        pos = [S.posizione({"coin": "BTC", "szi": "1", "entryPx": "100", "positionValue": "100", "unrealizedPnl": "0"}),
               S.posizione({"coin": "ICP", "szi": "-1000", "entryPx": "7.07", "positionValue": "1800", "unrealizedPnl": "5270"})]
        ops = S.aggiungi_senza_esecuzioni(ops, pos, {"BTC"})
        self.assertEqual(len(ops), 2)
        o = ops[1]
        self.assertTrue(o["senza_esecuzioni"])
        self.assertEqual((o["moneta"], o["lato"], o["aperta_il"], o["eventi"], o["residuo"]), ("ICP", "short", None, [], -1000.0))
        self.assertAlmostEqual(o["max_usd"], 7070.0)
        q = S.quadra_posizioni(ops, pos)
        self.assertTrue(q["ok"])
        self.assertEqual((q["senza_esecuzioni"], q["coincidono"]), (["ICP"], 1))
        fuori = S.attribuisci_funding(ops, [(T0 - 50 * H, "ICP", -3.0, 0)])
        self.assertEqual((fuori, o["funding"]), (0.0, -3.0))

    def test_quadratura_segnala_differenze(self):
        ops = Libro().fill("BTC", 0, "B", 2, 100).ops()
        pos = [S.posizione({"coin": "BTC", "szi": "3", "entryPx": "100", "positionValue": "300", "unrealizedPnl": "0"})]
        q = S.quadra_posizioni(ops, pos)
        self.assertFalse(q["ok"])
        self.assertEqual(q["differenze"], [{"moneta": "BTC", "ricostruita": 2.0, "stato": 3.0}])
        self.assertFalse(S.quadra_posizioni(ops, [])["ok"])            # posizione ricostruita che nello stato non c'è

    def test_salto_esecuzioni_mancanti(self):
        # dopo l'apertura manca un pezzo: l'esecuzione successiva parte da zero → operazione chiusa "fine non visibile"
        lb = Libro().fill("BTC", 0, "B", 2, 100)
        lb.fill("BTC", 5, "A", 1, 120, start=0.0, pnl=0.0)
        ops = lb.ops()
        self.assertEqual(len(ops), 2)
        self.assertEqual((ops[0]["stato"], ops[0]["salti"], ops[0]["fine_visibile"]), ("chiusa", 1, False))
        self.assertEqual((ops[1]["lato"], ops[1]["stato"], ops[1]["inizio_visibile"]), ("short", "aperta", True))

    def test_monete_di_altri_dex_e_spot(self):
        lb = (Libro().fill("xyz:SILVER", 0, "A", 100, 70).fill("SILVER", 0, "B", 1, 30).fill("xyz:SILVER", 2, "B", 100, 65)
              .fill("SILVER", 3, "A", 1, 31).fill("@107", 1, "B", 5, 20).fill("PURR/USDC", 1, "B", 5, 1))
        ops = lb.ops()
        self.assertEqual([(o["moneta"], o["dex"], o["lato"]) for o in ops], [("SILVER", "", "long"), ("xyz:SILVER", "xyz", "short")])
        self.assertAlmostEqual(ops[1]["realizzato"], 500.0)            # le due monete omonime non si mescolano
        self.assertAlmostEqual(ops[0]["realizzato"], 1.0)
        self.assertEqual((S.dex_di("xyz:SILVER"), S.dex_di("BTC")), ("xyz", ""))
        self.assertEqual((S.mercato("@107"), S.mercato("PURR/USDC"), S.mercato("xyz:SILVER")), ("spot", "spot", "perp"))

    def test_somme_coincidono_con_le_esecuzioni(self):
        lb = Libro()
        for i, (lato, sz, px) in enumerate([("B", 3, 100), ("A", 1, 105), ("A", 6, 95), ("B", 2, 90), ("B", 5, 99), ("A", 5, 101)]):
            lb.fill("BTC", i, lato, sz, px, fee=0.7 + i)
        ops = lb.ops()
        self.assertAlmostEqual(sum(o["realizzato"] for o in ops), sum(float(f["pnl"]) for f in lb.righe), places=2)
        self.assertAlmostEqual(sum(o["commissioni"] for o in ops), sum(float(f["fee"]) for f in lb.righe), places=2)
        self.assertEqual(S.posizioni_finali(ops), {"BTC": -2.0})

    def test_stesso_millisecondo_segue_la_catena(self):
        # tre esecuzioni nello stesso millisecondo con tid in ordine sbagliato: vale la catena delle posizioni
        base = {"coin": "BTC", "px": "100", "time": T0, "dir": "x", "closedPnl": "0", "fee": "0", "feeToken": "USDC", "oid": 5}
        r = [S.normalizza({**base, "tid": 1, "side": "A", "sz": "3", "startPosition": "5"}),
             S.normalizza({**base, "tid": 2, "side": "B", "sz": "2", "startPosition": "3"}),
             S.normalizza({**base, "tid": 3, "side": "B", "sz": "3", "startPosition": "0"})]
        self.assertEqual([f["tid"] for f in S.ordina(r)], [3, 2, 1])
        ops = S.ricostruisci(r)
        self.assertEqual(len(ops), 1)
        self.assertEqual((ops[0]["stato"], ops[0]["max_monete"], ops[0].get("salti"), ops[0]["residuo"]), ("aperta", 5.0, None, 2.0))
        # giro chiuso (0 → 1 → 3 → 0): decide la posizione lasciata dall'esecuzione precedente
        prima = S.normalizza({**base, "time": T0 - 1, "tid": 9, "side": "B", "sz": "1", "startPosition": "0"})
        giro = [S.normalizza({**base, "tid": 1, "side": "A", "sz": "3", "startPosition": "3"}),
                S.normalizza({**base, "tid": 2, "side": "B", "sz": "2", "startPosition": "1"})]
        self.assertEqual([f["tid"] for f in S.ordina(giro + [prima])], [9, 2, 1])

    def test_liquidazione_solo_se_del_wallet(self):
        altrui = {"liquidatedUser": "0xaltro", "markPx": "1", "method": "market"}
        mia = {"liquidatedUser": "0xME", "markPx": "1", "method": "market"}
        ops = (Libro().fill("BTC", 0, "A", 1, 100, liquidation=altrui).fill("BTC", 1, "B", 1, 90)
               .fill("ETH", 0, "A", 1, 100).fill("ETH", 1, "B", 1, 150, liquidation=mia).ops())
        per = {o["moneta"]: o for o in ops}
        self.assertNotIn("liquidazione", per["BTC"])
        self.assertNotIn("chiusura_forzata", per["BTC"])
        self.assertTrue(per["ETH"]["liquidazione"])
        self.assertEqual(per["ETH"]["chiusura_forzata"], "liquidazione")   # short liquidato in perdita
        self.assertNotIn("liquidazione_incerta", per["ETH"])

    def test_chiusura_forzata_incerta_e_regolamento(self):
        # "liquidato" ma in guadagno (come LIT): chiusura forzata di tipo incerto, non liquidazione certa
        mia = {"liquidatedUser": "0xme", "markPx": "1", "method": "market"}
        lb = (Libro().fill("LIT", 0, "A", 10, 100).fill("LIT", 5, "B", 10, 80, liquidation=mia)
              .fill("IP", 0, "A", 10, 5).fill("IP", 9, "B", 10, 1))
        lb.righe[-1]["dir"] = "Settlement"
        per = {o["moneta"]: o for o in lb.ops()}
        lit, ip = per["LIT"], per["IP"]
        self.assertEqual((lit["chiusura_forzata"], lit["liquidazione_incerta"], lit["liquidazione"]), ("incerta", True, True))
        self.assertAlmostEqual(lit["risultato_esecuzioni_forzate"], 200.0)
        self.assertEqual((ip["chiusura_forzata"], ip["regolamento"]), ("regolamento", True))
        self.assertNotIn("liquidazione", ip)
        # le due colonne e il tipo di chiusura arrivano nel CSV delle operazioni
        doc = {"operazioni": {"chiuse": [S._pulisci(o) for o in per.values()], "aperte": []}}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ops.csv"
            self.assertEqual(S.scrivi_csv_operazioni(doc, p), 2)
            righe = {r["moneta"]: r for r in csv.DictReader(io.StringIO(p.read_text(encoding="utf-8")))}
        self.assertEqual((righe["LIT"]["liquidazione"], righe["LIT"]["liquidazione_incerta"], righe["LIT"]["chiusura_forzata"]),
                         ("True", "True", "incerta"))
        self.assertEqual((righe["IP"]["regolamento"], righe["IP"]["chiusura_forzata"], righe["IP"]["liquidazione"]), ("True", "regolamento", ""))

    def test_polvere(self):
        # inversione che lascia un residuo da pochi dollari: resta nell'elenco e nelle somme, ma è marcata
        lb = (Libro().fill("BTC", 0, "B", 1, 50000).fill("BTC", 1, "A", 1.0001, 51000).fill("BTC", 2, "B", 0.0001, 52000, fee=30.0))
        ops = lb.ops()
        self.assertEqual(len(ops), 2)
        self.assertEqual(S.marca_polvere(ops), 1)
        self.assertNotIn("polvere", ops[0])
        self.assertTrue(ops[1]["polvere"])
        self.assertLess(ops[1]["max_usd"], S.SOGLIA_POLVERE)
        self.assertAlmostEqual(sum(o["realizzato"] for o in ops), sum(float(f["pnl"]) for f in lb.righe), places=2)
        self.assertEqual(S.marca_polvere(ops, soglia=1.0), 0)             # la soglia è dichiarata e si può cambiare
        self.assertNotIn("polvere", ops[1])

    def test_eventi_compatti_oltre_il_massimo(self):
        lb = Libro().fill("BTC", 0, "B", 1, 100)
        for i in range(1, 80):
            lb.fill("BTC", i * 0.1, "B", 1, 100 + i)
        lb.fill("BTC", 100, "A", 80, 200)
        o = lb.ops()[0]
        self.assertEqual(o["n_aggiunte"], 79)                           # il conteggio resta quello vero
        self.assertLessEqual(len(o["eventi"]), S.MAX_EVENTI)
        self.assertTrue(o["eventi_fusi"])
        self.assertEqual((o["eventi"][0][1], o["eventi"][-1][1]), ("a", "c"))
        self.assertAlmostEqual(sum(e[2] for e in o["eventi"] if e[1] in "a+"), 80.0)


class Funding(unittest.TestCase):
    def test_attribuito_nel_periodo(self):
        ops = (Libro().fill("BTC", 0, "B", 1, 100).fill("BTC", 10, "A", 1, 110).fill("BTC", 20, "A", 1, 110)
               .fill("ETH", 0, "A", 1, 50).ops())
        voci = [(T0 + 5 * H, "BTC", -2.0, 0), (T0 + 15 * H, "BTC", -9.0, 0), (T0 + 25 * H, "BTC", 1.5, 0),
                (T0 + 5 * H, "ETH", 0.5, 0), (T0 + 5 * H, "SOL", -4.0, 0)]
        fuori = S.attribuisci_funding(ops, voci)
        a, b = [o for o in ops if o["moneta"] == "BTC"]
        self.assertEqual((a["funding"], b["funding"]), (-2.0, 1.5))
        self.assertAlmostEqual(a["netto"], 10.0 - 2.0 - 2.0)            # realizzato − commissioni + funding
        self.assertEqual(fuori, -13.0)                                  # fra le due operazioni e su una moneta mai vista
        # giro successivo: il funding già attribuito resta e si sommano solo le voci nuove
        gia = {o["id"]: o["funding"] for o in ops}
        S.attribuisci_funding(ops, [(T0 + 30 * H, "BTC", 1.0, 0)], gia)
        self.assertEqual((a["funding"], b["funding"]), (-2.0, 2.5))

    def test_voce_giornaliera_va_a_chi_copre_di_piu(self):
        # l'API aggrega i giorni passati: voce datata a inizio giorno, operazione aperta 6 ore dopo
        g0 = (T0 // S.DAY + 1) * S.DAY
        lb = Libro()
        lb.righe = []
        ops = S.ricostruisci([S.normalizza({"coin": "BTC", "px": "100", "sz": "1", "side": "A", "time": g0 + 6 * H, "startPosition": "0",
                                            "closedPnl": "0", "fee": "0", "tid": 1, "oid": 1})])
        self.assertEqual(S.attribuisci_funding(ops, [(g0, "BTC", -7.0, S.DAY)]), 0.0)
        self.assertEqual(ops[0]["funding"], -7.0)
        self.assertEqual(S.attribuisci_funding(ops, [(g0, "BTC", -7.0, 0)]), -7.0)   # la stessa voce, se oraria, cade prima

    def test_prima_di_un_inizio_non_visibile(self):
        lb = Libro()
        lb.fill("BTC", 0, "B", 1, 100, start=5.0, pnl=0.0)
        ops = lb.ops()
        self.assertEqual(S.attribuisci_funding(ops, [(T0 - 40 * H, "BTC", -3.0, 0)]), 0.0)
        self.assertEqual(ops[0]["funding"], -3.0)


class Unione(unittest.TestCase):
    def test_unione_incrementale_senza_duplicati(self):
        lb = Libro().fill("BTC", 0, "B", 1, 100).fill("BTC", 1, "B", 1, 110).fill("BTC", 2, "A", 2, 120).fill("ETH", 3, "A", 1, 50)
        vecchie, nuove = lb.righe[:3], lb.righe[1:]                     # il giro nuovo riparte dall'ultima già salvata
        tutte = S.unisci(vecchie, nuove)
        self.assertEqual([f["tid"] for f in tutte], [1, 2, 3, 4])
        self.assertEqual(S.unisci(tutte, nuove), tutte)                 # ripetere il giro non cambia nulla
        self.assertEqual(S.unisci([], list(reversed(lb.righe))), tutte)  # l'ordine d'arrivo non conta
        self.assertEqual(len(S.ricostruisci(tutte)), 2)

    def test_file_delle_esecuzioni_andata_e_ritorno(self):
        lb = Libro().fill("xyz:SILVER", 0, "A", 100, 70.123).fill("xyz:SILVER", 2, "B", 100, 65.5)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x_fills.csv.gz"
            S.scrivi_fills(p, lb.righe)
            prima = p.read_bytes()
            lette = S.leggi_fills(p)
            self.assertEqual(lette, lb.righe)
            S.scrivi_fills(p, S.unisci(lette, lb.righe))
            self.assertEqual(p.read_bytes(), prima)                     # stessi dati, stesso file (nessun commit a vuoto)
            self.assertEqual(S.ricostruisci(lette)[0]["realizzato"], S.ricostruisci(lb.righe)[0]["realizzato"])
        self.assertEqual(S.leggi_fills(Path(d) / "manca.csv.gz"), [])


class Trasformazioni(unittest.TestCase):
    A = "0x2fcb6898d5a0623de19c3691904927685014c4d8"

    def test_ordini_tipo_e_trigger(self):
        base = {"coin": "BTC", "side": "A", "limitPx": "57370.0", "sz": "7.5", "origSz": "20.0", "oid": 1, "timestamp": T0,
                "triggerCondition": "N/A", "isTrigger": False, "triggerPx": "0.0", "reduceOnly": False, "orderType": "Limit"}
        o = S.ordine(base)
        self.assertEqual((o["moneta"], o["lato"], o["tipo"], o["prezzo"], o["quantita"], o["riduce_solo"]),
                         ("BTC", "vende", "limite", 57370.0, 7.5, False))
        self.assertEqual(o["quantita_iniziale"], 20.0)
        stop = S.ordine({**base, "side": "B", "isTrigger": True, "triggerPx": "60000", "limitPx": "66000", "orderType": "Stop Market",
                         "reduceOnly": True, "triggerCondition": "Price above 60000", "isPositionTpsl": True, "coin": "xyz:SILVER"})
        self.assertEqual((stop["tipo"], stop["prezzo"], stop["trigger"], stop["riduce_solo"], stop["lato"], stop["dex"]),
                         ("stop", 60000.0, 60000.0, True, "compra", "xyz"))
        self.assertTrue(stop["a_mercato"] and stop["su_tutta_la_posizione"])
        tp = S.ordine({**base, "isTrigger": True, "triggerPx": "70000", "limitPx": "69900", "orderType": "Take Profit Limit"})
        self.assertEqual((tp["tipo"], tp["trigger"], tp["limite"], tp["a_mercato"]), ("presa di profitto", 70000.0, 69900.0, False))

    def test_flussi_classi_e_segni(self):
        def f(delta):
            return S.flusso({"time": T0, "delta": delta}, self.A)
        self.assertEqual((f({"type": "deposit", "usdc": "100.5"})["usd"], f({"type": "deposit", "usdc": "1"})["classe"]), (100.5, "esterno"))
        self.assertEqual(f({"type": "withdraw", "usdc": "99", "fee": "1"})["usd"], -100.0)
        dentro = f({"type": "send", "user": self.A, "destination": self.A, "sourceDex": "spot", "destinationDex": "", "token": "USDC",
                    "amount": "50", "usdcValue": "50"})
        self.assertEqual((dentro["classe"], dentro["verso"]), ("interno", "spot→perp"))
        evm = f({"type": "send", "user": self.A, "destination": "0x2000000000000000000000000000000000000000", "token": "USDC",
                 "amount": "1000000", "usdcValue": "1000000.0"})
        self.assertEqual((evm["classe"], evm["usd"], evm["controparte"]), ("esterno", -1000000.0, "HyperEVM"))
        arriva = f({"type": "spotTransfer", "token": "UETH", "amount": "2", "usdcValue": "7000", "user": "0xabc", "destination": self.A})
        self.assertEqual((arriva["classe"], arriva["usd"], arriva["controparte"], arriva["token"]), ("esterno", 7000.0, "0xabc", "UETH"))
        self.assertEqual(f({"type": "accountClassTransfer", "usdc": "10", "toPerp": True})["classe"], "interno")
        self.assertEqual(f({"type": "cStakingTransfer", "token": "HYPE", "amount": "100", "isDeposit": True})["classe"], "altro")

    def test_flussi_depositi_veri_separati_dai_trasferimenti(self):
        def f(delta):
            return S.flusso({"time": T0, "delta": delta}, self.A)
        voci = [f({"type": "deposit", "usdc": "1000"}), f({"type": "deposit", "usdc": "500"}),
                f({"type": "spotTransfer", "token": "UETH", "amount": "2", "usdcValue": "7000", "user": "0xabc", "destination": self.A}),
                f({"type": "internalTransfer", "usdc": "30", "user": "0xdef", "destination": self.A}),
                f({"type": "withdraw", "usdc": "399", "fee": "1"}),
                f({"type": "send", "user": self.A, "destination": "0x2000000000000000000000000000000000000000", "token": "USDC",
                   "amount": "2000", "usdcValue": "2000"}),
                f({"type": "internalTransfer", "usdc": "70", "user": self.A, "destination": "0xdef"}),
                f({"type": "accountClassTransfer", "usdc": "10", "toPerp": True}),
                f({"type": "cStakingTransfer", "token": "HYPE", "amount": "100", "isDeposit": True})]
        self.assertEqual([v.get("sottoclasse") for v in voci],
                         ["deposito", "deposito", "ricevuto_da_indirizzo", "ricevuto_da_indirizzo", "prelievo", "inviato_hyperevm",
                          "inviato_a_indirizzo", None, None])
        r = S.riepilogo_flussi(voci)
        self.assertEqual(r, {"depositi_esterni": 1500.0, "ricevuti_da_indirizzi": 7030.0, "ricevuti_hyperevm": 0.0,
                             "prelievi_esterni": -400.0, "inviati_hyperevm": -2000.0, "inviati_a_indirizzi": -70.0})
        est = [v["usd"] for v in voci if v["classe"] == "esterno"]
        self.assertAlmostEqual(sum(r.values()), sum(est))                 # le sei voci ricompongono il netto esterno

    def test_prezzo_corrente_sugli_ordini(self):
        o = S.applica_prezzo({"moneta": "BTC", "prezzo": 57370.0}, {"BTC": 52000.0})
        self.assertEqual((o["prezzo_ora"], o["distanza_pct"]), (52000.0, 10.33))
        self.assertNotIn("distanza_pct", S.applica_prezzo({"moneta": "ETH", "prezzo": 1.0}, {"BTC": 52000.0}))

    def test_riepilogo_ed_elenco(self):
        doc = {"aggiornato_il": "2026-12-04T12:00:00Z", "copertura_dal": "2025-11-19T11:58:08Z",
               "conto": {"valore_totale": 2600000.0, "valore_perp": 850000.0, "esposizione": 98000.0, "leva_effettiva": 0.037, "non_realizzato": 300.0},
               "posizioni": [{}, {}], "ordini": [{}, {}, {}],
               "operazioni": {"n_chiuse_senza_polvere": 103, "n_aperte_senza_polvere": 21},
               "quadratura": {"posizioni": {"ok": True}, "storia_conto": {"ricostruito_con_aperto": 1300.0, "ricostruito_netto": 1000.0}},
               "serie": {"conto": [[f"2026-{m:02d}-{g:02d}", 1000.0 + g, 0, 0, 0] for m in (10, 11) for g in range(1, 29)] + [["2026-12-01", None, 0, 0, 0]]}}
        r = S.riepilogo(doc)
        self.assertEqual((r["valore_conto"], r["esposizione"], r["risultato_visibile"], r["n_posizioni"], r["n_ordini"]),
                         (2600000.0, 98000.0, 1300.0, 2, 3))
        self.assertEqual((len(r["serie_valore"]), r["serie_valore"][-1]), (30, ["2026-11-28", 1028.0]))
        self.assertLess(len(S.json.dumps(r)), 1500)
        a, b = "0x" + "a" * 40, "0x" + "b" * 40
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / S.ELENCO
            p.write_text(S.json.dumps([{"indirizzo": a, "nome": "Wallet 1", "aggiunto": "2026-12-04", "origine": "utente"},
                                       {"indirizzo": b, "nome": "Wallet 2", "riepilogo": {"valore_conto": 5}}]), encoding="utf-8")
            self.assertTrue(S.aggiorna_elenco({a: doc, b: {"errore": "rete"}}, Path(d)))
            elenco = S.json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual((elenco[0]["nome"], elenco[0]["aggiunto"], elenco[0]["origine"]), ("Wallet 1", "2026-12-04", "utente"))
            self.assertEqual(elenco[0]["riepilogo"]["valore_conto"], 2600000.0)
            self.assertEqual(elenco[1]["riepilogo"], {"valore_conto": 5})   # in errore: resta il riepilogo di prima
            self.assertEqual(len(S.leggi_elenco(Path(d))), 2)

    def test_serie_giornaliera(self):
        g = S.DAY
        port = [["allTime", {"accountValueHistory": [[10 * g + 5, "100"], [17 * g + 5, "150"]], "pnlHistory": [[10 * g + 5, "0"], [17 * g + 5, "40"]]}],
                ["perpAllTime", {"accountValueHistory": [[10 * g + 5, "80"], [17 * g + 5, "90"]], "pnlHistory": [[10 * g + 5, "0"], [17 * g + 5, "30"]]}],
                ["week", {"accountValueHistory": [[15 * g, "120"], [16 * g, "130"], [16 * g + 100, "135"]],
                          "pnlHistory": [[15 * g, "0"], [16 * g, "5"], [17 * g + 5, "10"]]}]]
        s = S.serie_giornaliera(port)
        self.assertEqual([r[0] for r in s], ["1970-01-11", "1970-01-16", "1970-01-17", "1970-01-18"])
        self.assertEqual(s[0], ["1970-01-11", 100.0, 0.0, 80.0, 0.0])
        self.assertEqual(s[2][:3], ["1970-01-17", 135.0, 35.0])        # ultimo punto del giorno; risultato riportato al cumulato
        self.assertEqual(s[-1], ["1970-01-18", 150.0, 40.0, 90.0, 30.0])
        # i punti dei giri precedenti restano (la storia dell'API è rada oltre il mese)
        s2 = S.serie_giornaliera(port, [["1970-01-05", 1.0, 2.0, 3.0, 4.0]])
        self.assertEqual(s2[0], ["1970-01-05", 1.0, 2.0, 3.0, 4.0])
        self.assertEqual(len(s2), 5)

    def test_realizzato_giornaliero(self):
        lb = Libro().fill("BTC", 0, "B", 1, 100).fill("BTC", 1, "A", 1, 110).fill("@107", 1, "B", 1, 5)
        giorno = S._giorno(T0)
        r = S.realizzato_giornaliero(lb.righe, {giorno: -3.0, "2030-01-01": 1.0})
        self.assertEqual(r[0], [giorno, 10.0, 2.0, -3.0, 2])            # lo spot resta fuori
        self.assertEqual(r[-1], ["2030-01-01", 0.0, 0.0, 1.0, 0])


if __name__ == "__main__":
    unittest.main()
