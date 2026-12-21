"""Avvisi Telegram sui movimenti grandi dei wallet seguiti (radar/seguiti_avvisi.py, 21/12/2026). Documenti sintetici in una
cartella temporanea; l'invio è una funzione passata (niente rete)."""
import json
import tempfile
import unittest
from pathlib import Path

from radar import seguiti_avvisi as S

A = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"
B = "0x" + "b" * 40
H = S.ORA_MS
T0 = 1_800_000_000_000 - (1_800_000_000_000 % (24 * H)) + 12 * H    # mezzogiorno UTC: di giorno a Roma


def pos(moneta, nozionale, ingresso=100.0):
    return {"moneta": moneta, "dex": moneta.split(":")[0] if ":" in moneta else "", "lato": "long" if nozionale > 0 else "short",
            "monete": nozionale / ingresso, "valore": abs(nozionale), "ingresso": ingresso}


def doc(posizioni, ora, valore=2_000_000.0, chiuse=None, prezzi=None):
    return {"nome": "Wallet 3", "aggiornato_ms": ora - 5 * 60_000, "conto": {"valore_totale": valore, "esposizione": 1_000_000.0},
            "posizioni": posizioni, "prezzi": prezzi or {}, "operazioni": {"aperte": [], "chiuse": chiuse or []}}


class Invii:
    def __init__(self, esito=True, errore=False):
        self.testi, self.silenziosi, self.esito, self.errore = [], [], esito, errore

    def __call__(self, testo, disable_notification=False):
        self.testi.append(testo)
        self.silenziosi.append(disable_notification)
        if self.errore:
            raise RuntimeError("telegram giù")
        return self.esito


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = Path(self._t.name)
        (self.d / "elenco.json").write_text(json.dumps([{"indirizzo": A, "nome": "Wallet 3"}]))
        self.log = []

    def tearDown(self):
        self._t.cleanup()

    def giro(self, posizioni, ora, invia, env=None, **kw):
        (self.d / f"{A}.json").write_text(json.dumps(doc(posizioni, ora, **kw)))
        env = {"RADAR_AVVISI_VELOCI": "0", **(env or {})}     # modalità oraria pura (Wallet 3 è veloce per impostazione)
        return S.esegui(self.d, ora, invia, env=env, log=self.log.append)


class TestSoglie(unittest.TestCase):
    def foto(self, pos_, conto=2_000_000.0):
        return {"conto": conto, "posizioni": {c: {"nozionale": n, "ingresso": 100.0} for c, n in pos_.items()}}

    def test_quota_del_conto(self):
        self.assertEqual(S.confronta(self.foto({}), self.foto({"SOL": 400_000})), [])       # 20% del conto
        ev = S.confronta(self.foto({}), self.foto({"SOL": 500_000}))                         # 25%
        self.assertEqual([(e["moneta"], e["tipo"], e["lato"]) for e in ev], [("SOL", "apre", "long")])
        self.assertEqual(ev[0]["perche"], "grande")

    def test_un_milione_anche_se_sotto_il_25_per_cento(self):
        ev = S.confronta(self.foto({}, 10_000_000), self.foto({"xyz:SP500": -1_000_000}, 10_000_000))
        self.assertEqual([(e["moneta"], e["tipo"], e["lato"]) for e in ev], [("xyz:SP500", "apre", "short")])

    def test_chiusura_e_giro(self):
        ev = S.confronta(self.foto({"LIT": -600_000, "SOL": 600_000}), self.foto({"SOL": -700_000}))
        self.assertEqual({(e["moneta"], e["tipo"]) for e in ev}, {("LIT", "chiude"), ("SOL", "gira")})
        gira = [e for e in ev if e["tipo"] == "gira"][0]
        self.assertEqual((gira["lato_prima"], gira["lato"]), ("long", "short"))

    def test_aggiunte_e_riduzioni_non_avvisano(self):
        self.assertEqual(S.confronta(self.foto({"SOL": 600_000}), self.foto({"SOL": 1_900_000})), [])
        self.assertEqual(S.confronta(self.foto({"BTC": 600_000}), self.foto({"BTC": 50_000})), [])

    def test_btc_eth_cambiano_lato_anche_piccoli(self):
        ev = S.confronta(self.foto({"BTC": 100_000}), self.foto({"BTC": -100_000}))         # 5% del conto
        self.assertEqual(ev[0]["perche"], "BTC/ETH cambia lato")
        self.assertEqual(len(S.confronta(self.foto({}), self.foto({"ETH": 60_000}))), 1)
        self.assertEqual(S.confronta(self.foto({}), self.foto({"ETH": 10_000})), [])         # polvere (0,5%)
        self.assertEqual(S.confronta(self.foto({}), self.foto({"SOL": 100_000})), [])         # non principale, piccolo


class TestGiri(Base):
    def test_primo_giro_muto_poi_avviso(self):
        inv = Invii()
        st = self.giro([pos("BTC", 600_000)], T0, inv)
        self.assertEqual(inv.testi, [])
        self.assertIn("BTC", st["wallet"][A]["posizioni"])
        self.giro([pos("BTC", -600_000)], T0 + H, inv)
        self.assertEqual(len(inv.testi), 1)
        self.assertTrue(inv.testi[0].startswith("👛 <b>Wallet 3 · gira da LONG a SHORT BTC</b>"))

    def test_dedupe_stesso_documento_e_stessa_posizione(self):
        inv = Invii()
        self.giro([], T0, inv)
        self.giro([pos("SOL", 900_000)], T0 + H, inv)
        self.assertEqual(len(inv.testi), 1)
        S.esegui(self.d, T0 + H + 60_000, inv, env={"RADAR_AVVISI_VELOCI": "0"}, log=self.log.append)   # stesso documento
        self.giro([pos("SOL", 900_000)], T0 + 2 * H, inv)                     # stessa posizione: niente
        self.assertEqual(len(inv.testi), 1)

    def test_un_messaggio_per_wallet_con_piu_movimenti(self):
        inv = Invii()
        self.giro([pos("LIT", -700_000, 4.8)], T0, inv)
        chiusa = [{"moneta": "LIT", "chiusa_il": S._iso(T0 + 30 * 60_000), "prezzo_uscita": 2.1, "netto": 58_500.0}]
        self.giro([pos("BTC", 800_000, 42_000), pos("ETH", -700_000, 1_500)], T0 + H, inv, chiuse=chiusa)
        self.assertEqual(len(inv.testi), 1)
        t = inv.testi[0]
        self.assertTrue(t.startswith("👛 <b>Wallet 3 · 3 movimenti grandi</b>"))
        self.assertIn("BTC: apre LONG <b>$800.000</b> (40% del conto) a $42.000", t)
        self.assertIn("ETH: apre SHORT <b>$700.000</b> (35% del conto) a $1.500", t)
        self.assertIn("LIT: chiude SHORT <b>$700.000</b> (35% del conto) a $2,10 · risultato +$58.500", t)
        self.assertIn("Conto del wallet: $2,00M", t)
        self.assertNotIn("Copia sulla carta", t)                              # wallet non copiato

    def test_interruttore_spento(self):
        inv = Invii()
        self.giro([], T0, inv)
        self.giro([pos("SOL", 900_000)], T0 + H, inv, env={"RADAR_SEGUITI_AVVISI": "0"})
        self.assertEqual(inv.testi, [])
        self.giro([pos("SOL", 900_000)], T0 + 2 * H, inv, env={"RADAR_SEGUITI_AVVISI": "1"})   # riacceso: niente di vecchio
        self.assertEqual(inv.testi, [])

    def test_invio_non_riuscito_riprova_e_mai_messaggi_di_errore(self):
        inv = Invii(errore=True)
        self.giro([], T0, inv)
        self.giro([pos("SOL", 900_000)], T0 + H, inv)                         # eccezione nell'invio: nessuna eccezione fuori
        self.assertEqual(len(inv.testi), 1)
        self.assertTrue(any("invio non riuscito" in x for x in self.log))
        ok = Invii()
        self.giro([pos("SOL", 900_000)], T0 + 2 * H, ok)                      # il giro dopo riprova lo stesso avviso
        self.assertEqual(len(ok.testi), 1)
        self.assertIn("SOL: apre LONG", ok.testi[0])
        for t in inv.testi + ok.testi:                                        # nessun testo d'errore verso Telegram
            self.assertNotIn("errore", t.lower())
            self.assertNotIn("telegram giù", t)

    def test_avviso_non_consegnato_scade(self):
        no = Invii(esito=False)
        self.giro([], T0, no)
        for k in range(1, 9):
            self.giro([pos("SOL", 900_000)], T0 + k * H, no)
        n = len(no.testi)
        self.assertLessEqual(n, int(S.SCADENZA_ORE) + 1)
        self.giro([pos("SOL", 900_000)], T0 + 10 * H, no)
        self.assertEqual(len(no.testi), n)                                    # dopo la scadenza non riprova più
        st = json.loads((self.d / S.FILE).read_text())
        self.assertIn("scaduto", [r["esito"] for r in st["registro"]])

    def test_documento_vecchio_saltato(self):
        inv = Invii()
        self.giro([], T0, inv)
        (self.d / f"{A}.json").write_text(json.dumps(doc([pos("SOL", 900_000)], T0)))
        S.esegui(self.d, T0 + 5 * H, inv, env={"RADAR_AVVISI_VELOCI": "0"}, log=self.log.append)
        self.assertEqual(inv.testi, [])

    def test_notte_senza_suono(self):
        inv = Invii()
        notte = T0 + 11 * H                                                    # 23:00 UTC = 00:00 a Roma
        self.giro([], notte, inv)
        self.giro([pos("SOL", 900_000)], notte + H, inv)
        self.assertEqual(inv.silenziosi, [True])

    def test_riga_della_copia_sulla_carta(self):
        copia = {"copie": {A: {"attiva": True, "equity": 10_120.0, "rendimento_pct": 1.2,
                               "ultimo_giro": {"il": S._iso(T0 + H), "esito": "operato",
                                               "operazioni": [{"moneta": "BTC", "tipo": "apertura", "lato": "long",
                                                               "usd": 2_640.0, "prezzo": 42_944.0}],
                                               "esclusi": {"xyz:SP500": "mercato fuori dal dex principale (HIP-3)"}}}}}
        (self.d / S.FILE_COPIA).write_text(json.dumps(copia))
        inv = Invii()
        self.giro([], T0, inv)
        self.giro([pos("BTC", 600_000, 42_000), pos("xyz:SP500", -1_200_000, 7_490)], T0 + H, inv)
        t = inv.testi[0]
        self.assertIn("Copia sulla carta: BTC apre LONG $2.640 a $42.944; SP500 (xyz) non copiato "
                      "(mercato fuori dal dex principale (HIP-3)) · equity $10.120 (+1,20%)", t)

    def test_primo_giro_per_un_wallet_aggiunto_dopo(self):
        inv = Invii()
        self.giro([], T0, inv)
        (self.d / "elenco.json").write_text(json.dumps([{"indirizzo": A, "nome": "Wallet 3"}, {"indirizzo": B, "nome": "Wallet 4"}]))
        (self.d / f"{B}.json").write_text(json.dumps(doc([pos("BTC", 5_000_000)], T0 + H)))
        self.giro([], T0 + H, inv)
        self.assertEqual(inv.testi, [])

    def test_file_rotti_non_sollevano(self):
        (self.d / S.FILE).write_text("{rotto")
        (self.d / S.FILE_COPIA).write_text("[]")
        (self.d / f"{A}.json").write_text("non json")
        inv = Invii()
        self.assertIsNotNone(S.esegui(self.d, T0, inv, env={}, log=self.log.append))
        self.assertEqual(inv.testi, [])                                       # un errore non diventa mai un messaggio
        self.assertEqual(S.main(["--dati", str(self.d / "manca"), "--senza-telegram"]), 0)



# ---------------------------------------------------------------- modalità veloce

class FintaApi:
    """API pubblica finta: posizioni {moneta: (monete, ingresso, prezzo)} e ordini {oid: (moneta, "B"/"A", prezzo, quantità)}."""

    def __init__(self):
        self.pos, self.ordini, self.errore, self.errore_dex, self.chiamate = {}, {}, False, None, []

    def __call__(self, body):
        self.chiamate.append((body["type"], body.get("dex", "")))
        if self.errore:
            raise ConnectionError("giù")
        d = body.get("dex", "")
        if self.errore_dex is not None and d == self.errore_dex:
            raise TimeoutError("dex lento")
        if body["type"] == "perpDexs":
            return [None, {"name": "xyz"}, {"name": "para"}]
        if body["type"] == "clearinghouseState":
            ap = [{"position": {"coin": c, "szi": str(q), "entryPx": str(e), "positionValue": str(abs(q) * px),
                                "unrealizedPnl": str((px - e) * q)}}
                  for c, (q, e, px) in self.pos.items() if (c.split(":")[0] if ":" in c else "") == d]
            return {"marginSummary": {"accountValue": "1000000"}, "assetPositions": ap}
        if body["type"] == "frontendOpenOrders":
            return [{"coin": c, "side": lato, "limitPx": str(px), "sz": str(q), "oid": int(oid), "orderType": "Limit",
                     "isTrigger": False, "triggerPx": "0", "reduceOnly": False}
                    for oid, (c, lato, px, q) in self.ordini.items() if (c.split(":")[0] if ":" in c else "") == d]
        raise AssertionError(body)


ENV_V = {"RADAR_AVVISI_VELOCI": A}


class TestSoglieVeloci(unittest.TestCase):
    def f(self, pos_=None, ordini=None):
        return {"posizioni": {c: {"monete": q, "prezzo": px, "ingresso": px} for c, (q, px) in (pos_ or {}).items()},
                "ordini": {k: {"moneta": c, "lato": l, "prezzo": px, "quantita": q, "tipo": "limite", "riduce_solo": False}
                           for k, (c, l, px, q) in (ordini or {}).items()}}

    def test_nuova_chiusa_girata_da_20000(self):
        self.assertEqual(S.confronta_veloce(self.f(), self.f({"SOL": (190, 100)})), [])               # 19.000 $
        self.assertEqual([e["tipo"] for e in S.confronta_veloce(self.f(), self.f({"SOL": (200, 100)}))], ["apre"])
        self.assertEqual([e["tipo"] for e in S.confronta_veloce(self.f({"SOL": (300, 100)}), self.f())], ["chiude"])
        self.assertEqual([e["tipo"] for e in S.confronta_veloce(self.f({"SOL": (300, 100)}), self.f({"SOL": (-300, 100)}))],
                         ["gira"])

    def test_aggiunta_e_riduzione(self):
        base = self.f({"BTC": (10, 50_000)})                                                       # 500.000 $
        self.assertEqual(S.confronta_veloce(base, self.f({"BTC": (10.9, 50_000)})), [])            # +9%
        ev = S.confronta_veloce(base, self.f({"BTC": (11, 50_000)}))                                # +10% e 50.000 $
        self.assertEqual((ev[0]["tipo"], ev[0]["usd"]), ("aggiunge", 50_000))
        self.assertEqual(S.confronta_veloce(self.f({"ETH": (100, 2_000)}), self.f({"ETH": (115, 2_000)})), [])  # 30.000 $
        self.assertEqual(S.confronta_veloce(base, self.f({"BTC": (8, 50_000)}))[0]["tipo"], "riduce")
        # soglie sulle monete, non sul nozionale: il prezzo che sale non è un'aggiunta
        self.assertEqual(S.confronta_veloce(base, self.f({"BTC": (10, 60_000)})), [])

    def test_ordini_raggruppati_e_riassunti(self):
        scala = {str(i): ("BTC", "compra", 35_053 + i * 1_000, 2.0) for i in range(8)}             # 8 acquisti 35.053–42.053
        ev = S.confronta_veloce(self.f({"BTC": (-16.3, 45_000)}), self.f({"BTC": (-16.3, 45_000)}, scala))
        self.assertEqual(len(ev), 1)
        r = S.riga_veloce(ev[0])
        # 2 × (8 × 35.053 + 1.000 × (0 + … + 7)) = 616.848 $; 16 BTC comprati su 16,3 di short
        self.assertIn("BTC: nuovi acquisti limite 35.053–42.053 per <b>$616.848</b> (8 ordini): "
                      "se eseguiti riduce lo short a ~0,3 BTC · prezzo $45.000", r)
        piccoli = {"1": ("BTC", "compra", 40_000, 6.0)}                                             # 240.000 $
        self.assertEqual(S.confronta_veloce(self.f(), self.f(None, piccoli)), [])
        tolti = S.confronta_veloce(self.f(None, scala), self.f())
        self.assertEqual((tolti[0]["stato"], tolti[0]["tipo"]), ("tolti", "ordini"))
        self.assertIn("tolti (cancellati o eseguiti)", S.riga_veloce(tolti[0]))

    def test_effetto_degli_ordini(self):
        ev = {"moneta": "BTC", "lato_ordini": "compra", "quantita": 90.0, "riduce_solo": False, "posizione": -16.3}
        self.assertEqual(S.effetto_ordini(ev), "se eseguiti chiude lo short e va long ~74 BTC")
        self.assertEqual(S.effetto_ordini({**ev, "quantita": 16.3}), "se eseguiti chiude lo short")
        self.assertEqual(S.effetto_ordini({**ev, "posizione": 5.0}), "se eseguiti porta il long a ~95 BTC")
        self.assertEqual(S.effetto_ordini({**ev, "posizione": 0.0, "lato_ordini": "vende", "quantita": 4.0}),
                         "se eseguiti apre un short di ~4,00 BTC")
        self.assertEqual(S.effetto_ordini({**ev, "riduce_solo": True}), "se eseguiti chiude lo short")


class TestVeloce(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = Path(self._t.name)
        (self.d / "elenco.json").write_text(json.dumps([{"indirizzo": A, "nome": "Wallet 3"}]))
        self.api, self.inv, self.log = FintaApi(), Invii(), []

    def tearDown(self):
        self._t.cleanup()

    def passo(self, t, env=None):
        return S.esegui_veloce(self.d, t, self.api, self.inv, env={**ENV_V, **(env or {})}, log=self.log.append)

    def test_primo_passaggio_muto_poi_un_messaggio_aggregato(self):
        self.api.pos = {"BTC": (-12.0, 47_864, 45_131), "xyz:SP500": (-120.0, 7_490, 7_318)}
        self.passo(T0)
        self.assertEqual(self.inv.testi, [])
        self.assertTrue((self.d / S.FILE_VELOCI).exists())
        self.api.pos["BTC"] = (-16.3, 47_864, 45_131)                                              # aggiunge allo short
        self.api.ordini = {str(i): ("BTC", "B", 35_053 + i * 1_049, 2.0) for i in range(43)}       # scala di acquisti
        self.api.pos["SOL"] = (500.0, 120, 125)                                                     # nuova da 62.500 $
        self.passo(T0 + 90_000)
        self.assertEqual(len(self.inv.testi), 1)
        t = self.inv.testi[0]
        righe = t.split("\n")
        self.assertEqual(righe[0], "👛 <b>Wallet 3 · 3 movimenti</b>")
        self.assertRegex(righe[1], r"^\d{2}/\d{2} \d{2}:\d{2} UTC · \d{2}:\d{2} in Italia$")
        self.assertIn("BTC: aggiunge allo SHORT", t)
        self.assertIn("12 → 16 BTC", t)
        self.assertIn("non realizzato +$", t)
        self.assertIn("BTC: nuovi acquisti limite 35.053–79.111 per <b>$4,91M</b> (43 ordini): "
                      "se eseguiti chiude lo short e va long ~70 BTC", t)
        self.assertIn("SOL: apre LONG <b>$62.500</b>", t)
        self.assertEqual(righe[-1], '<a href="https://andreagalanti91.github.io/radar/#seguiti">Apri la pagina · Wallet seguiti</a>')

    def test_un_messaggio_ogni_3_minuti_con_accumulo(self):
        self.api.pos = {"BTC": (-10.0, 45_000, 45_000)}
        self.passo(T0)
        self.api.pos["BTC"] = (-12.0, 45_000, 45_000)
        self.passo(T0 + 90_000)
        self.assertEqual(len(self.inv.testi), 1)
        self.api.pos["ETH"] = (300.0, 1_500, 1_500)                                                # 450.000 $ dopo 90 s
        self.passo(T0 + 180_000)
        self.assertEqual(len(self.inv.testi), 1)                                                    # in coda
        self.api.pos["SOL"] = (-1_000.0, 120, 120)
        self.passo(T0 + 270_000)                                                                    # 3 minuti dall'invio
        self.assertEqual(len(self.inv.testi), 2)
        self.assertIn("ETH: apre LONG", self.inv.testi[1])
        self.assertIn("SOL: apre SHORT", self.inv.testi[1])
        self.assertNotIn("BTC", self.inv.testi[1])                                                  # già avvisato
        self.passo(T0 + 600_000)
        self.assertEqual(len(self.inv.testi), 2)                                                    # niente di nuovo

    def test_errore_api_nessun_invio_e_riprova(self):
        self.api.pos = {"BTC": (-10.0, 45_000, 45_000)}
        self.passo(T0)
        self.api.pos = {}
        self.api.errore = True
        self.passo(T0 + 90_000)
        self.assertEqual(self.inv.testi, [])
        self.assertTrue(any("API non riuscita" in x for x in self.log))
        self.api.errore = False
        self.passo(T0 + 180_000)
        self.assertEqual(len(self.inv.testi), 1)
        self.assertIn("BTC: chiude SHORT", self.inv.testi[0])

    def test_un_dex_in_errore_non_sembra_una_chiusura(self):
        self.api.pos = {"xyz:SP500": (-120.0, 7_490, 7_318), "BTC": (-10.0, 45_000, 45_000)}
        self.passo(T0)
        self.api.errore_dex = "xyz"
        self.passo(T0 + 90_000)
        self.assertEqual(self.inv.testi, [])

    def test_primo_passaggio_senza_stato_anche_con_errore(self):
        self.api.errore = True
        self.passo(T0)
        self.assertEqual(self.inv.testi, [])
        self.api.errore = False
        self.api.pos = {"BTC": (-10.0, 45_000, 45_000)}
        self.passo(T0 + 90_000)
        self.assertEqual(self.inv.testi, [])                                                        # prima fotografia

    def test_invio_che_solleva_non_esce_e_non_manda_errori(self):
        self.api.pos = {}
        self.passo(T0)
        self.api.pos = {"BTC": (-10.0, 45_000, 45_000)}
        self.inv = Invii(errore=True)
        self.passo(T0 + 90_000)
        self.inv = Invii()
        self.passo(T0 + 180_000)
        self.assertEqual(len(self.inv.testi), 1)                                                    # ritentato, una volta
        self.assertNotIn("errore", self.inv.testi[0].lower())

    def test_interruttore(self):
        self.api.pos = {}
        self.passo(T0)
        self.api.pos = {"BTC": (-10.0, 45_000, 45_000)}
        self.passo(T0 + 90_000, env={"RADAR_SEGUITI_AVVISI": "0"})
        self.passo(T0 + 400_000)
        self.assertEqual(self.inv.testi, [])

    def test_dex_letti(self):
        self.api.pos = {"xyz:SP500": (-120.0, 7_490, 7_318)}
        self.passo(T0)                                                                              # completo: tutti i dex
        self.assertEqual({d for t, d in self.api.chiamate if t == "clearinghouseState"}, {"", "xyz", "para"})
        self.api.chiamate.clear()
        self.passo(T0 + 90_000)                                                                     # parziale: dex noti
        self.assertEqual({d for t, d in self.api.chiamate if t == "clearinghouseState"}, {"", "xyz"})
        self.assertNotIn(("perpDexs", ""), self.api.chiamate)                                       # elenco tenuto nello stato

    def test_stato_in_percorso_da_env(self):
        p = self.d / "tmp" / "veloci.json"
        self.passo(T0, env={"RADAR_AVVISI_VELOCI_STATO": str(p)})
        self.assertTrue(p.exists())
        self.assertFalse((self.d / S.FILE_VELOCI).exists())


class TestNienteDoppioni(Base):
    def test_la_modalita_oraria_non_invia_per_i_wallet_veloci(self):
        inv = Invii()
        (self.d / f"{A}.json").write_text(json.dumps(doc([], T0)))
        S.esegui(self.d, T0, inv, env={}, log=self.log.append)                                     # predefinito: W3 veloce
        (self.d / f"{A}.json").write_text(json.dumps(doc([pos("BTC", -900_000)], T0 + H)))
        st = S.esegui(self.d, T0 + H, inv, env={}, log=self.log.append)
        self.assertEqual(inv.testi, [])
        self.assertIn("BTC", st["wallet"][A]["posizioni"])                                         # fotografia aggiornata
        self.assertEqual(st["registro"][-1]["esito"], "modalità veloce")

    def test_elenco_dei_wallet_veloci(self):
        self.assertEqual(S.indirizzi_veloci({}), [A])
        self.assertEqual(S.indirizzi_veloci({"RADAR_AVVISI_VELOCI": "0"}), [])
        self.assertEqual(S.indirizzi_veloci({"RADAR_AVVISI_VELOCI": f"{B}, x"}, log=lambda *_: None), [B])


class TestCicloLiqsnap(unittest.TestCase):
    """liqsnap.yml: la modalità veloce gira nelle attese, non fa slittare :02 e :20 e un errore non ferma il ciclo."""

    def setUp(self):
        import re
        try:
            import yaml
        except ImportError:
            self.skipTest("yaml assente")
        wf = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "liqsnap.yml"
        job = next(iter(yaml.safe_load(wf.read_text())["jobs"].values()))
        self.steps = job["steps"]
        ciclo = next(s for s in self.steps if s.get("name") == "Una fotografia all'ora per ~5 ore (e avvio orario di daily.yml)")
        self.env, run = ciclo["env"], ciclo["run"]
        self.veloce = re.search(r"\n(\s*veloce\(\) \{\n.*?\n\s*\})\n", run, re.S).group(1)
        self.attendi = re.search(r"\n(\s*attendi\(\) \{\n.*?\n\s*\})\n", run, re.S).group(1)

    def test_chiamata_ambiente_e_cache(self):
        self.assertIn("timeout -k 5 40 python -m radar.seguiti_avvisi veloce", self.veloce)
        self.assertIn('veloce "$1" || true', self.attendi)
        self.assertEqual(self.env["RADAR_SEGUITI_AVVISI"], "${{ vars.RADAR_SEGUITI_AVVISI || '1' }}")
        self.assertIn("RADAR_AVVISI_VELOCI_STATO", self.env)
        nomi = [s.get("name") for s in self.steps]
        i_rip, i_ciclo = nomi.index("Stato degli avvisi veloci dei wallet seguiti"), nomi.index(
            "Una fotografia all'ora per ~5 ore (e avvio orario di daily.yml)")
        i_salva, i_riavvio = nomi.index("Salva lo stato degli avvisi veloci"), nomi.index("Riavvio della catena")
        self.assertLess(i_rip, i_ciclo)
        self.assertLess(i_ciclo, i_salva)
        self.assertLess(i_salva, i_riavvio)                                                         # salvata prima del riavvio
        self.assertTrue(self.steps[i_salva]["continue-on-error"])
        self.assertEqual(self.steps[i_rip]["with"]["path"], self.steps[i_salva]["with"]["path"])

    def simula(self, resto, durata_diario, durata_veloce, codice_veloce=0):
        import os
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            clock, log = Path(t) / "clock", Path(t) / "log"
            t0 = 1_800_000_000
            clock.write_text(str(t0))
            script = ('date() { cat "$CLOCK"; }\n'
                      'sleep() { echo $(( $(cat "$CLOCK") + $1 )) > "$CLOCK"; }\n'
                      'timeout() { case "$*" in *seguiti_avvisi*) d=$DV; c=$CV; echo "v $(cat "$CLOCK")" >> "$LOG";; '
                      '*) d=$DD; c=0; echo "d $(cat "$CLOCK")" >> "$LOG";; esac; '
                      'echo $(( $(cat "$CLOCK") + d )) > "$CLOCK"; return $c; }\n'
                      + self.veloce + "\n" + self.attendi + '\nattendi "$TARGET"\n')
            subprocess.run(["bash", "-e", "-c", script], check=True, capture_output=True, env=dict(
                os.environ, CLOCK=str(clock), LOG=str(log), DD=str(durata_diario), DV=str(durata_veloce),
                CV=str(codice_veloce), TARGET=str(t0 + resto)))
            righe = [x.split() for x in log.read_text().splitlines()] if log.exists() else []
            return int(clock.read_text()) - (t0 + resto), [(k, int(v) - t0) for k, v in righe]

    def test_02_e_20_non_slittano_e_un_errore_non_ferma(self):
        for resto in (18 * 60, 58 * 60, 300, 200, 161, 100):
            for dd in (2, 60, 160):
                for dv in (3, 45):
                    for cv in (0, 124):
                        ritardo, inizi = self.simula(resto, dd, dv, cv)
                        self.assertEqual(ritardo, 0, (resto, dd, dv, cv))
                        self.assertTrue(all(resto - s > 60 for k, s in inizi if k == "v"), (resto, dd, dv, inizi))
        _, inizi = self.simula(18 * 60, 2, 5)
        v = [s for k, s in inizi if k == "v"]
        self.assertGreaterEqual(len(v), 10)                                                          # ~ogni 90 s
        self.assertEqual({b - a for a, b in zip(v, v[1:])}, {90})


if __name__ == "__main__":
    unittest.main()
