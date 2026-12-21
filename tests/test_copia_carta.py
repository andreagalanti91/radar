"""Copia sulla carta dei wallet seguiti (radar/copia_carta.py, 21/12/2026). Documenti sintetici, nessuna rete, nessun file in
data/: ogni regola del modulo riprodotta con numeri calcolabili a mano."""
import json
import tempfile
import unittest
from pathlib import Path

from radar import copia_carta as C

A = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"
T0 = 1_800_000_000_000          # istante del primo giro (ms)
H = C.ORA_MS


def pos(moneta, nozionale, prezzo=None, dex="", ingresso=None):
    """Posizione del documento seguiti; il non realizzato è (prezzo − ingresso) × monete (ingresso predefinito = prezzo)."""
    prezzo = prezzo or 100.0
    ingresso = ingresso or prezzo
    q = nozionale / prezzo
    return {"moneta": moneta, "dex": dex, "lato": "long" if nozionale > 0 else "short", "monete": q,
            "valore": abs(nozionale), "ingresso": ingresso, "non_realizzato": (prezzo - ingresso) * q}


def doc(posizioni, valore=1_000_000.0, ora=T0, risultato=0.0, prezzi=None, operazioni=None):
    return {"nome": "Wallet 3", "aggiornato_ms": ora - 10 * 60_000, "aggiornato_il": C._iso(ora - 10 * 60_000),
            "conto": {"valore_totale": valore}, "posizioni": posizioni, "prezzi": prezzi or {},
            "serie": {"colonne_conto": ["giorno", "valore_totale", "risultato_totale", "valore_perp", "risultato_perp"],
                      "conto": [["2027-01-15", valore, risultato, valore, risultato]]},
            "operazioni": operazioni or {"aperte": [], "chiuse": []}}


def mercato(**prezzi):
    """mercato sintetico: volume alto, funding zero, salvo indicazioni (moneta=(mid, funding, volume))."""
    out = {}
    for c, v in prezzi.items():
        mid, fund, vol = (v if isinstance(v, tuple) else (v, 0.0, 1e9))
        out[c] = {"mid": mid, "mark": mid, "funding": fund, "volume": vol}
    return out


class TestScalaETetto(unittest.TestCase):
    def test_scala_sul_valore_del_conto(self):
        t, esc, scala = C.obiettivi(doc([pos("BTC", 300_000), pos("ETH", -200_000)]), 10_000, mercato(BTC=100, ETH=100))
        self.assertAlmostEqual(t["BTC"], 3_000)
        self.assertAlmostEqual(t["ETH"], -2_000)
        self.assertEqual(scala, 1.0)
        self.assertEqual(esc, {})

    def test_tetto_1x_scala_tutto_in_proporzione(self):
        # wallet a 2x: 1,5 M$ long BTC e 0,5 M$ short ETH su 1 M$ -> 20.000 $ su 10.000 $: scala 0,5
        t, _, scala = C.obiettivi(doc([pos("BTC", 1_500_000), pos("ETH", -500_000)]), 10_000, mercato(BTC=100, ETH=100))
        k = 1 / (1 + C.SLITTAMENTO + C.COMMISSIONE)                       # margine per i costi di esecuzione
        self.assertAlmostEqual(scala, 0.5 * k)
        self.assertAlmostEqual(t["BTC"], 7_500 * k)
        self.assertAlmostEqual(t["ETH"], -2_500 * k)
        self.assertLessEqual(sum(abs(v) for v in t.values()), 10_000 + 1e-6)

    def test_giro_apre_in_scala_e_rispetta_il_tetto(self):
        c = C.giro(None, A, doc([pos("BTC", 1_500_000), pos("ETH", -500_000)]), mercato(BTC=100, ETH=100), 10_000, T0)
        self.assertEqual(c["avvio_ms"], T0)
        self.assertEqual({o["tipo"] for o in c["operazioni"]}, {"apertura"})
        self.assertEqual({o["motivo"] for o in c["operazioni"]}, {"avvio"})
        self.assertLessEqual(c["leva"], 1.0)
        self.assertGreater(c["posizioni"]["BTC"]["monete"], 0)
        self.assertLess(c["posizioni"]["ETH"]["monete"], 0)


class TestMoneteAmmesse(unittest.TestCase):
    def test_hip3_esclusi(self):
        for m in ("xyz:SP500", "para:BTC", "flx:GOLD", "@107"):
            self.assertFalse(C.ammessa(m, None)[0], m)
            self.assertFalse(C.ammessa(m, mercato(BTC=1))[0], m)

    def test_volume_sotto_soglia_escluso_con_motivo(self):
        m = mercato(BTC=100, GRASS=(0.3, 0.0, 500_000.0))
        t, esc, _ = C.obiettivi(doc([pos("BTC", 100_000), pos("GRASS", 100_000, 0.3), pos("xyz:SP500", -300_000, dex="xyz")]),
                                10_000, m)
        self.assertEqual(set(t), {"BTC"})
        self.assertIn("volume 24 h", esc["GRASS"])
        self.assertIn("HIP-3", esc["xyz:SP500"])

    def test_isteresi_del_volume(self):
        m = mercato(ZEC=(600.0, 0.0, 30e6))
        self.assertFalse(C.ammessa("ZEC", m, in_copia=False)[0])   # nuova: serve 50 M$
        self.assertTrue(C.ammessa("ZEC", m, in_copia=True)[0])     # già in copia: resta sopra 25 M$

    def test_senza_dati_di_mercato_lista_fissa(self):
        self.assertTrue(C.ammessa("SOL", None)[0])
        self.assertTrue(C.ammessa("HYPE", None)[0])
        self.assertFalse(C.ammessa("GRASS", None)[0])

    def test_moneta_che_diventa_esclusa_si_chiude(self):
        d = doc([pos("ZEC", 200_000, 600.0)], prezzi={"ZEC": 600.0})
        c = C.giro(None, A, d, mercato(ZEC=(600.0, 0.0, 80e6)), 10_000, T0)
        self.assertIn("ZEC", c["posizioni"])
        d2 = doc([pos("ZEC", 200_000, 600.0)], ora=T0 + H, prezzi={"ZEC": 600.0})
        c = C.giro(c, A, d2, mercato(ZEC=(600.0, 0.0, 10e6)), 10_000, T0 + H)
        self.assertNotIn("ZEC", c["posizioni"])
        self.assertTrue(c["operazioni"][-1]["motivo"].startswith("moneta esclusa"))


class TestRibilancio(unittest.TestCase):
    def test_soglie(self):
        eq = 10_000
        self.assertEqual(C.da_eseguire(0, 2_000, eq), "apertura")
        self.assertEqual(C.da_eseguire(2_000, 0, eq), "chiusura")
        self.assertEqual(C.da_eseguire(2_000, -50, eq), "inversione")            # gira anche se piccolo
        self.assertIsNone(C.da_eseguire(2_000, 2_150, eq))                      # Δ 7% dell'obiettivo
        self.assertEqual(C.da_eseguire(2_000, 2_300, eq), "aggiunta")           # Δ 13% e 3% dell'equity
        self.assertEqual(C.da_eseguire(2_000, 1_700, eq), "riduzione")
        self.assertIsNone(C.da_eseguire(500, 580, eq))                          # Δ 14% dell'obiettivo ma 0,8% dell'equity
        self.assertIsNone(C.da_eseguire(0, 5, eq))                              # sotto l'ordine minimo di 10 $

    def test_nessuna_operazione_se_il_wallet_cambia_poco(self):
        c = C.giro(None, A, doc([pos("BTC", 300_000)]), mercato(BTC=100), 10_000, T0)
        n = len(c["operazioni"])
        c = C.giro(c, A, doc([pos("BTC", 315_000)], ora=T0 + H), mercato(BTC=100), 10_000, T0 + H)   # +5%
        self.assertEqual(len(c["operazioni"]), n)
        c = C.giro(c, A, doc([pos("BTC", 400_000)], ora=T0 + 2 * H), mercato(BTC=100), 10_000, T0 + 2 * H)   # +33%
        self.assertEqual(c["operazioni"][-1]["tipo"], "aggiunta")

    def test_inversione_realizza_e_riapre(self):
        c = C.giro(None, A, doc([pos("BTC", 300_000)]), mercato(BTC=100), 10_000, T0)
        c = C.giro(c, A, doc([pos("BTC", -300_000, 110)], ora=T0 + H), mercato(BTC=110), 10_000, T0 + H)
        op = c["operazioni"][-1]
        self.assertEqual(op["tipo"], "inversione")
        self.assertEqual(op["lato"], "short")
        self.assertGreater(op["realizzato"], 0)                         # long da ~100 chiuso a ~110
        self.assertLess(c["posizioni"]["BTC"]["monete"], 0)
        self.assertAlmostEqual(c["posizioni"]["BTC"]["ingresso"], 110 * (1 - C.SLITTAMENTO), places=4)

    def test_chiusura_quando_il_wallet_chiude(self):
        c = C.giro(None, A, doc([pos("BTC", 300_000)]), mercato(BTC=100), 10_000, T0)
        c = C.giro(c, A, doc([], ora=T0 + H), mercato(BTC=100), 10_000, T0 + H)
        self.assertEqual(c["posizioni"], {})
        self.assertEqual(c["operazioni"][-1]["tipo"], "chiusura")
        self.assertAlmostEqual(c["esposizione"], 0)


class TestCosti(unittest.TestCase):
    def test_commissione_e_slittamento(self):
        c = C.giro(None, A, doc([pos("BTC", 500_000, 50_000)]), mercato(BTC=50_000), 10_000, T0)
        op = c["operazioni"][0]
        q = 5_000 / 50_000
        self.assertAlmostEqual(op["prezzo"], 50_000 * 1.0005)
        self.assertAlmostEqual(op["commissione"], round(q * 50_025 * 0.00045, 4), places=4)
        self.assertAlmostEqual(op["slittamento"], round(q * 50_000 * 0.0005, 4), places=4)
        # equity = capitale − slittamento − commissione (prezzo invariato)
        self.assertAlmostEqual(c["equity"], round(10_000 - q * 50_000 * 0.0005 - q * 50_025 * 0.00045, 2), places=2)

    def test_vendita_allo_scoperto_paga_sotto_il_mid(self):
        c = C.giro(None, A, doc([pos("ETH", -300_000, 2_000)]), mercato(ETH=2_000), 10_000, T0)
        self.assertAlmostEqual(c["operazioni"][0]["prezzo"], 2_000 * 0.9995)


class TestFunding(unittest.TestCase):
    def test_long_paga_short_riceve_per_le_ore_trascorse(self):
        d = doc([pos("BTC", 500_000), pos("ETH", -300_000)])
        c = C.giro(None, A, d, mercato(BTC=(100, 0.0001, 1e9), ETH=(100, 0.0001, 1e9)), 10_000, T0)
        cont0 = c["contanti"]
        d2 = doc([pos("BTC", 500_000), pos("ETH", -300_000)], ora=T0 + 2 * H)
        c = C.giro(c, A, d2, mercato(BTC=(100, 0.0001, 1e9), ETH=(100, 0.0001, 1e9)), 10_000, T0 + 2 * H)
        qb, qe = c["posizioni"]["BTC"]["monete"], c["posizioni"]["ETH"]["monete"]
        atteso = -(qb * 100 * 0.0001 * 2) - (qe * 100 * 0.0001 * 2)       # long paga, short riceve
        self.assertAlmostEqual(c["contanti"] - cont0, atteso, places=6)
        self.assertLess(c["posizioni"]["BTC"]["funding"], 0)
        self.assertGreater(c["posizioni"]["ETH"]["funding"], 0)
        self.assertAlmostEqual(c["totali"]["funding"], round(atteso, 4), places=4)

    def test_funding_dal_documento_se_manca_il_mercato(self):
        d = doc([pos("BTC", 500_000)], prezzi={"BTC": 100})
        c = C.giro(None, A, d, None, 10_000, T0)
        d2 = doc([pos("BTC", 500_000)], ora=T0 + H, prezzi={"BTC": 100})
        d2["funding_orario"] = {"BTC": 0.0002}
        c = C.giro(c, A, d2, None, 10_000, T0 + H)
        self.assertAlmostEqual(c["totali"]["funding"], round(-c["posizioni"]["BTC"]["monete"] * 100 * 0.0002, 4), places=4)


class TestDocumentoVecchio(unittest.TestCase):
    def test_vecchio_non_opera_e_annota(self):
        d = doc([pos("BTC", 300_000)], ora=T0)
        c = C.giro(None, A, d, mercato(BTC=100), 10_000, T0 + 4 * H)    # documento di 4 h prima
        self.assertEqual(c["ultimo_giro"]["esito"], "non operato")
        self.assertIn("vecchio", c["ultimo_giro"]["motivo"])
        self.assertEqual(c["posizioni"], {})
        self.assertIsNone(c["avvio_ms"])                                # l'avvio è il primo giro operato
        self.assertTrue(any("vecchio" in n["testo"] for n in c["note"]))
        c = C.giro(c, A, doc([pos("BTC", 300_000)], ora=T0 + 5 * H), mercato(BTC=100), 10_000, T0 + 5 * H)
        self.assertEqual(c["avvio_ms"], T0 + 5 * H)
        self.assertEqual(c["operazioni"][0]["motivo"], "avvio")

    def test_mancante(self):
        c = C.giro(None, A, None, None, 10_000, T0)
        self.assertEqual(c["ultimo_giro"]["esito"], "non operato")
        self.assertIn("mancante", c["ultimo_giro"]["motivo"])


class TestConfronto(unittest.TestCase):
    def test_rendimento_ponderato_del_wallet_e_scarto(self):
        m0 = mercato(BTC=100)
        c = C.giro(None, A, doc([pos("BTC", 1_000_000)], valore=1_000_000, risultato=0), m0, 10_000, T0)
        # il wallet guadagna 100.000 $ (+10%) con BTC a 110; la copia ha il 100% dell'equity in BTC
        d = doc([pos("BTC", 1_100_000, 110, ingresso=100)], valore=1_100_000, risultato=100_000, ora=T0 + H)
        c = C.giro(c, A, d, mercato(BTC=110), 10_000, T0 + H)
        conf = c["confronto"]
        self.assertAlmostEqual(conf["rendimento_wallet_pct"], 10.0, places=3)
        self.assertAlmostEqual(conf["scarto_intero_wallet_punti"], conf["rendimento_copia_pct"] - 10.0, places=3)
        self.assertLess(abs(conf["scarto_punti"]), 0.3)                 # solo i costi
        # deposito di 1 M$: il valore sale, il risultato no -> rendimento del wallet invariato
        d = doc([pos("BTC", 1_100_000, 110, ingresso=100)], valore=2_100_000, risultato=100_000, ora=T0 + 2 * H)
        c = C.giro(c, A, d, mercato(BTC=110), 10_000, T0 + 2 * H)
        self.assertAlmostEqual(c["confronto"]["rendimento_wallet_pct"], 10.0, places=3)
        # poi +21.000 $ su 2,1 M$ = +1%: (1,10 × 1,01 − 1) = 11,1%
        d = doc([pos("BTC", 1_100_000, 110, ingresso=100)], valore=2_121_000, risultato=121_000, ora=T0 + 3 * H)
        c = C.giro(c, A, d, mercato(BTC=110), 10_000, T0 + 3 * H)
        self.assertAlmostEqual(c["confronto"]["rendimento_wallet_pct"], 11.1, places=3)
        self.assertEqual(len(c["serie"]["punti"]), 4)
        self.assertEqual(c["serie"]["colonne"], ["t", "equity", "rend_copia_pct", "rend_wallet_pct", "rend_wallet_copiabile_pct"])

    def test_fedelta_sulle_sole_monete_copiate(self):
        """W3 reale: gran parte del risultato viene da SP500 (HIP-3), che la copia non può seguire. Lo scarto del criterio
        misura la fedeltà sulle monete copiate; quello sull'intero wallet resta informativo."""
        m = mercato(BTC=100)
        sp = lambda px: pos("xyz:SP500", -800_000 * px / 7_500, px, dex="xyz", ingresso=7_500)
        c = C.giro(None, A, doc([pos("BTC", 200_000), sp(7_500)], valore=1_000_000), m, 10_000, T0)
        # SP500 scende del 10%: lo short del wallet guadagna 80.000 $ (+8% del conto); BTC piatto
        d = doc([pos("BTC", 200_000), sp(6_750)], valore=1_080_000, risultato=80_000, ora=T0 + H)
        c = C.giro(c, A, d, m, 10_000, T0 + H)
        conf = c["confronto"]
        self.assertAlmostEqual(conf["rendimento_wallet_pct"], 8.0, places=3)
        self.assertAlmostEqual(conf["rendimento_wallet_copiabile_pct"], 0.0, places=6)
        self.assertLess(abs(conf["scarto_punti"]), 0.05)                # la copia è fedele: solo i costi
        self.assertLess(conf["scarto_intero_wallet_punti"], -7.9)       # ma rappresenta una parte del wallet
        self.assertIn("nota_copiabile", conf)
        self.assertIs(c["criteri"]["copertura"]["esito"], False)        # BTC = 20% dell'esposizione
        self.assertFalse(c["criteri"]["copertura"]["bloccante"])
        # ora BTC sale del 10%: +20.000 $ sul conto da 1,08 M$ = +1,85% copiabile; la copia (20% in BTC) fa ~+2%
        d = doc([pos("BTC", 220_000, 110, ingresso=100), sp(6_750)], valore=1_100_000, risultato=100_000, ora=T0 + 2 * H)
        c = C.giro(c, A, d, mercato(BTC=110), 10_000, T0 + 2 * H)
        self.assertAlmostEqual(c["confronto"]["rendimento_wallet_copiabile_pct"], 20_000 / 1_080_000 * 100, places=3)
        self.assertLess(abs(c["confronto"]["scarto_punti"]), 0.3)

    def test_fedelta_con_tetto_e_realizzato(self):
        # wallet a 2x su BTC: la copia è scalata a ~0,5 -> il rendimento copiabile si scala allo stesso modo
        c = C.giro(None, A, doc([pos("BTC", 2_000_000)], valore=1_000_000), mercato(BTC=100), 10_000, T0)
        scala = c["ultimo_giro"]["scala_tetto"]
        self.assertLess(scala, 0.51)
        # il wallet chiude BTC a 105: +100.000 $ realizzati, nelle operazioni chiuse
        chiuse = [{"moneta": "BTC", "netto": 100_000.0}]
        d = doc([], valore=1_100_000, risultato=100_000, ora=T0 + H, operazioni={"aperte": [], "chiuse": chiuse})
        c = C.giro(c, A, d, mercato(BTC=105), 10_000, T0 + H)
        self.assertAlmostEqual(c["confronto"]["rendimento_wallet_copiabile_pct"], scala * 10.0, places=2)
        self.assertLess(abs(c["confronto"]["scarto_punti"]), 0.3)
        self.assertEqual(c["posizioni"], {})

    def test_quota_copiabile_media(self):
        c = C.giro(None, A, doc([pos("BTC", 300_000), pos("xyz:SP500", -300_000, dex="xyz")]), mercato(BTC=100), 10_000, T0)
        c = C.giro(c, A, doc([pos("BTC", 300_000)], ora=T0 + H), mercato(BTC=100), 10_000, T0 + H)
        self.assertEqual(c["confronto"]["quota_esposizione_wallet_copiabile_pct"], 100.0)
        self.assertEqual(c["confronto"]["quota_esposizione_wallet_copiabile_media_pct"], 75.0)
        self.assertIs(c["criteri"]["copertura"]["esito"], True)

    def test_calo_massimo(self):
        c = C.giro(None, A, doc([pos("BTC", 1_000_000)]), mercato(BTC=100), 10_000, T0)
        c = C.giro(c, A, doc([pos("BTC", 1_000_000)], ora=T0 + H), mercato(BTC=120), 10_000, T0 + H)
        c = C.giro(c, A, doc([pos("BTC", 1_000_000)], ora=T0 + 2 * H), mercato(BTC=90), 10_000, T0 + 2 * H)
        self.assertGreater(c["calo_max_pct"], 20)
        self.assertIs(c["criteri"]["calo"]["esito"], False)              # oltre il 20%: falso subito

    def test_ritardo_e_costo_del_ritardo(self):
        c = C.giro(None, A, doc([]), mercato(BTC=100), 10_000, T0)
        t_ev = (T0 + 20 * 60_000) // 1000                                # il wallet apre 20 minuti dopo il giro
        ops = {"aperte": [{"moneta": "BTC", "eventi": [[t_ev, "a", 1000.0, 98.0]]}], "chiuse": []}
        d = doc([pos("BTC", 300_000)], ora=T0 + H, operazioni=ops)
        c = C.giro(c, A, d, mercato(BTC=100), 10_000, T0 + H)
        op = c["operazioni"][-1]
        self.assertAlmostEqual(op["ritardo_ore"], round((T0 + H - t_ev * 1000) / H, 2))
        self.assertAlmostEqual(op["costo_ritardo_bp"], round((100 - 98) / 98 * 1e4, 1))
        self.assertIsNotNone(c["confronto"]["ritardo_medio_ore"])


class TestCriteri(unittest.TestCase):
    def test_in_corso_poi_soddisfatti(self):
        c = C.giro(None, A, doc([pos("BTC", 300_000)]), mercato(BTC=100), 10_000, T0)
        self.assertEqual(c["criteri"]["durata"]["esito"], "in_corso")
        self.assertEqual(c["criteri"]["scarto"]["esito"], "in_corso")
        self.assertFalse(c["criteri"]["soddisfatti"])
        t = T0
        for _ in range(8 * 7 * 4):                                       # 8 settimane, un giro ogni 6 ore esatte
            t += 6 * H
            c = C.giro(c, A, doc([pos("BTC", 300_000)], ora=t), mercato(BTC=100), 10_000, t)
        for k in ("durata", "scarto", "calo", "continuita"):
            self.assertIs(c["criteri"][k]["esito"], True, k)
        self.assertTrue(c["criteri"]["soddisfatti"])

    def test_interruzioni_oltre_6_ore(self):
        c = C.giro(None, A, doc([pos("BTC", 300_000)]), mercato(BTC=100), 10_000, T0)
        t = T0
        for _ in range(4):
            t += 7 * H
            c = C.giro(c, A, doc([pos("BTC", 300_000)], ora=t), mercato(BTC=100), 10_000, t)
        self.assertEqual(len(c["giri"]["buchi_oltre_6h"]), 4)
        self.assertIs(c["criteri"]["continuita"]["esito"], False)

    def test_buco_in_corso_contato(self):
        c = C.giro(None, A, doc([pos("BTC", 300_000)]), mercato(BTC=100), 10_000, T0)
        c = C.giro(c, A, doc([pos("BTC", 300_000)], ora=T0), mercato(BTC=100), 10_000, T0 + 8 * H)   # vecchio
        self.assertGreater(c["giri"]["buco_in_corso_ore"], 6)
        self.assertEqual(c["criteri"]["continuita"]["valore"], 1)


class TestSerieEParametri(unittest.TestCase):
    def test_compattazione_giornaliera_dei_punti_vecchi(self):
        punti = [[C._iso(T0 + i * H)[:16] + "Z", 1, 0, 0] for i in range(2_500)]
        ora = T0 + 2_500 * H
        out = C.compatta_serie(punti, ora)
        self.assertLessEqual(len(out), C.MAX_PUNTI)
        limite = C._iso(ora - C.GIORNI_ORARI * C.GIORNO_MS)[:16] + "Z"
        vecchi = [p[0][:10] for p in out if p[0] < limite]
        self.assertEqual(len(vecchi), len(set(vecchi)))                  # uno al giorno
        self.assertEqual(out[-1], punti[-1])

    def test_capitale_e_wallet_da_env(self):
        self.assertEqual(C.leggi_capitale("10.000"), 10_000)
        self.assertEqual(C.leggi_capitale("10,000"), 10_000)
        self.assertEqual(C.leggi_capitale("25000"), 25_000)
        self.assertEqual(C.leggi_capitale("12500,5"), 12_500.5)
        self.assertIsNone(C.leggi_capitale("abc"))
        self.assertIsNone(C.leggi_capitale("50"))
        w, cap = C.parametri({}, log=lambda *_: None)
        self.assertEqual((w, cap), ([C.WALLET_DEFAULT], 10_000))
        b = "0x" + "b" * 40
        w, cap = C.parametri({"RADAR_COPIA_WALLET": f"{A.upper().replace('0X', '0x')}, {b}, pippo",
                              "RADAR_COPIA_CAPITALE": "5.000"}, log=lambda *_: None)
        self.assertEqual(w, [A, b])
        self.assertEqual(cap, 5_000)


class TestEseguiFile(unittest.TestCase):
    def _dati(self, d: Path, documento: dict):
        (d / "elenco.json").write_text(json.dumps([{"indirizzo": A, "nome": "Wallet 3"}]))
        (d / f"{A}.json").write_text(json.dumps(documento))

    def test_scrive_il_registro_e_non_solleva(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self._dati(d, doc([pos("BTC", 300_000), pos("xyz:SP500", -500_000, dex="xyz")]))
            out = C.esegui(d, T0, mercato_fn=lambda: mercato(BTC=100), env={}, log=lambda *_: None)
            self.assertIsNotNone(out)
            f = json.loads((d / C.FILE).read_text())
            self.assertTrue(f["solo_carta"])
            self.assertIn("criteri_reale", f)
            c = f["copie"][A]
            self.assertEqual(c["capitale_iniziale"], 10_000)
            self.assertIn("xyz:SP500", c["ultimo_giro"]["esclusi"])
            for k in ("durata", "scarto", "calo", "continuita"):
                self.assertIn(c["criteri"][k]["esito"], (True, False, "in_corso"))

    def test_errori_mai_fuori_dal_modulo(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self._dati(d, doc([pos("BTC", 300_000)]))
            (d / C.FILE).write_text("{non json")
            righe = []

            def rotto():
                raise RuntimeError("rete giù")
            out = C.esegui(d, T0, mercato_fn=rotto, env={}, log=righe.append)
            self.assertIsNotNone(out)                                    # lista fissa e prezzi del documento
            (d / f"{A}.json").write_text(json.dumps({"aggiornato_ms": "x", "posizioni": "x"}))
            self.assertIsNotNone(C.esegui(d, T0 + H, mercato_fn=lambda: None, env={}, log=righe.append))
            self.assertEqual(C.main(["--dati", str(d / "manca")]), 0)

    def test_capitale_cambiato_non_tocca_la_copia_avviata(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self._dati(d, doc([pos("BTC", 300_000)]))
            C.esegui(d, T0, mercato_fn=lambda: mercato(BTC=100), env={}, log=lambda *_: None)
            self._dati(d, doc([pos("BTC", 300_000)], ora=T0 + H))
            out = C.esegui(d, T0 + H, mercato_fn=lambda: mercato(BTC=100), env={"RADAR_COPIA_CAPITALE": "50000"},
                           log=lambda *_: None)
            self.assertEqual(out["copie"][A]["capitale_iniziale"], 10_000)


class TestWorkflow(unittest.TestCase):
    def test_passo_wallet_seguiti(self):
        wf = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "daily.yml").read_text()
        i = wf.index("python -m radar.seguiti_check")
        j = wf.index("python -m radar.copia_carta || ")
        k = wf.index("python -m radar.seguiti_avvisi || ")
        self.assertLess(i, j)
        self.assertLess(j, k)
        self.assertLess(k, wf.index("exit $rc", i))


if __name__ == "__main__":
    unittest.main()
