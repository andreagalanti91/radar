"""Wallet seguiti, validità giornaliera (radar/seguiti_check.py, CRITERI.md Parte 4). Solo dati sintetici, nessuna rete."""
import csv
import gzip
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from radar import seguiti_check as C

DAY = 86400_000
# 09/12/2026 12:00 UTC = 13:00 a Roma
ORA = int(datetime(2026, 12, 9, 12, tzinfo=timezone.utc).timestamp() * 1000)
PROF = {"calo": 0.15, "aperture_mese": 2.0, "durata_g": 40.0, "leva": 0.5, "btc_eth": 0.35}


def g(n: int, base=ORA) -> str:
    """Giorno UTC di n giorni fa."""
    return (datetime.fromtimestamp(base / 1000, timezone.utc) - timedelta(days=n)).strftime("%Y-%m-%d")


def serie(valori: list[tuple[float, float]], fine: int = 0) -> list[list]:
    """[(valore, risultato cumulato)] in giorni consecutivi che finiscono `fine` giorni fa."""
    n = len(valori)
    return [[g(fine + n - 1 - i), v, r, None, None] for i, (v, r) in enumerate(valori)]


def piatta(n=100, v=1_000_000.0, crescita=0.0):
    """Conto che cresce di `crescita` al giorno senza flussi."""
    out, r = [], 0.0
    for _ in range(n):
        out.append((v, r))
        d = v * crescita
        v, r = v + d, r + d
    return out


def misure(**kw):
    base = {"valore_conto": 1_000_000.0, "esposizione": 500_000.0, "leva": 0.5, "leva_mediana_7": 0.5,
            "twr_30": {"rendimento": 0.02, "calo": 0.03}, "twr_90": {"rendimento": 0.08, "calo": 0.05},
            "variazione_7g": {"valore_inizio": 1_000_000.0, "prelievi_netti": 0.0}, "giorni_senza_esecuzioni": 2.0,
            "posizione_aperta": True, "ritmo": {"aperture_mese": 2.0, "durata_mediana_g": 30.0, "n_chiuse": 4},
            "quota_btc_eth": 0.35, "liquidato_7g": 0.0}
    base.update(kw)
    return base


def codici(conds):
    return {c["codice"]: c["livello"] for c in conds}


class TwrEFlussi(unittest.TestCase):
    """Il caso del Wallet 1 (3,63 → 2,51 M$): un prelievo non è una perdita."""

    def test_prelievo_neutralizzato(self):
        v = piatta(40, 3_600_000.0)
        # 3 giorni fa: 1 M$ inviato fuori, risultato invariato; poi una perdita vera di 100.000 $
        v[-3] = (2_600_000.0, 0.0)
        v[-2] = (2_600_000.0, 0.0)
        v[-1] = (2_500_000.0, -100_000.0)
        pts = C.punti(serie(v))
        t = C.twr(pts, ORA, 30)
        self.assertAlmostEqual(t["rendimento"], -100_000 / 2_600_000, places=4)
        self.assertLess(t["calo"], 0.05)
        voci = [{"giorno": g(2), "classe": "esterno", "usd": -1_000_000.0}, {"giorno": g(2), "classe": "interno", "usd": 5e5}]
        s = C.scomponi(pts, voci, ORA)
        self.assertEqual(s["flussi"], -1_000_000.0)
        self.assertEqual(s["risultato"], -100_000.0)
        self.assertEqual(s["variazione"], -1_100_000.0)
        self.assertEqual(s["prelievi_netti"], 1_000_000.0)
        self.assertEqual(s["fonte_flussi"], "registro")
        self.assertEqual(C.scomponi(pts, None, ORA)["flussi"], -1_000_000.0)   # senza registro: Δvalore − Δrisultato

    def test_perdita_vera(self):
        v = piatta(40, 1_000_000.0)
        v[-1] = (700_000.0, -300_000.0)
        t = C.twr(C.punti(serie(v)), ORA, 30)
        self.assertAlmostEqual(t["rendimento"], -0.30, places=4)
        self.assertAlmostEqual(t["calo"], 0.30, places=4)

    def test_finestra_e_punti_mancanti(self):
        s = serie(piatta(100, 1e6, 0.001))
        s[50][1] = None   # un punto senza valore si salta
        pts = C.punti(s)
        self.assertEqual(len(pts), 99)
        t30, t90 = C.twr(pts, ORA, 30), C.twr(pts, ORA, 90)
        # ancora = ultimo punto (fine giornata UTC) ≤ 30 giorni fa: la finestra copre almeno 30 giorni (qui 31 intervalli)
        self.assertAlmostEqual(t30["rendimento"], 1.001 ** 31 - 1, places=6)
        self.assertEqual(t30["copertura_g"], 31.0)
        self.assertGreater(t90["rendimento"], t30["rendimento"])
        self.assertEqual(C.twr([], ORA, 30)["rendimento"], None)


class Condizioni(unittest.TestCase):
    def test_tutto_bene(self):
        self.assertEqual(C.condizioni(misure(), PROF), [])
        self.assertEqual(C.livello([]), "valido")

    def test_rendimento(self):
        self.assertEqual(codici(C.condizioni(misure(twr_30={"rendimento": -0.06}), PROF))["rendimento"], "osservare")
        self.assertEqual(codici(C.condizioni(misure(twr_90={"rendimento": -0.01, "calo": 0.05}), PROF))["rendimento"], "osservare")
        self.assertEqual(codici(C.condizioni(misure(twr_30={"rendimento": -0.15}), PROF))["rendimento"], "invalida")
        self.assertEqual(codici(C.condizioni(misure(twr_90={"rendimento": -0.10, "calo": 0.05}), PROF))["rendimento"], "invalida")

    def test_calo_rispetto_al_profilo(self):
        def lv(dd, prof=PROF):
            return codici(C.condizioni(misure(twr_90={"rendimento": 0.0, "calo": dd}), prof)).get("calo")
        self.assertIsNone(lv(0.14))
        self.assertEqual(lv(0.15), "osservare")          # = riferimento
        self.assertEqual(lv(0.24), "osservare")          # 1,5 × 0,15 = 0,225 ma il minimo è 25%
        self.assertEqual(lv(0.25), "invalida")
        self.assertEqual(lv(0.40), "grave")
        alto = {**PROF, "calo": 0.25}
        self.assertEqual(lv(0.36, alto), "osservare")    # max(1,5 × 25%; 25%) = 37,5%
        self.assertEqual(lv(0.375, alto), "invalida")
        self.assertEqual(lv(0.49, alto), "invalida")     # max(2 × 25%; 40%) = 50%
        self.assertEqual(lv(0.50, alto), "grave")

    def test_conto_sotto_soglia_prelievo_o_perdita(self):
        prel = misure(valore_conto=200_000.0, variazione_7g={"valore_inizio": 900_000.0, "prelievi_netti": 700_000.0})
        self.assertEqual(codici(C.condizioni(prel, PROF))["conto"], "grave")
        persa = misure(valore_conto=200_000.0, variazione_7g={"valore_inizio": 300_000.0, "prelievi_netti": 0.0})
        self.assertEqual(codici(C.condizioni(persa, PROF))["conto"], "invalida")

    def test_prelievo_grande_sopra_soglia(self):
        m = misure(valore_conto=2_500_000.0, variazione_7g={"valore_inizio": 3_600_000.0, "prelievi_netti": 1_000_000.0})
        self.assertNotIn("prelievo", codici(C.condizioni(m, PROF)))     # 28% del conto: si riporta, non cambia la validità
        m = misure(valore_conto=1_000_000.0, variazione_7g={"valore_inizio": 2_000_000.0, "prelievi_netti": 1_000_000.0})
        self.assertEqual(codici(C.condizioni(m, PROF))["prelievo"], "osservare")

    def test_inattivita(self):
        self.assertEqual(codici(C.condizioni(misure(giorni_senza_esecuzioni=30.0), PROF))["inattivita"], "osservare")
        self.assertEqual(codici(C.condizioni(misure(giorni_senza_esecuzioni=70.0), PROF))["inattivita"], "osservare")  # posizione aperta
        m = misure(giorni_senza_esecuzioni=60.0, posizione_aperta=False)
        self.assertEqual(codici(C.condizioni(m, PROF))["inattivita"], "invalida")

    def test_stile(self):
        self.assertEqual(C.stile_fuori(misure(), PROF), [])
        self.assertEqual(len(C.stile_fuori(misure(leva_mediana_7=1.6), PROF)), 1)       # > max(1,5; 1,5)
        self.assertEqual(C.stile_fuori(misure(leva_mediana_7=1.5), PROF), [])
        self.assertEqual(len(C.stile_fuori(misure(leva_mediana_7=3.1), {**PROF, "leva": 1.5})), 1)   # oltre 3 (filtro 7)
        self.assertEqual(len(C.stile_fuori(misure(ritmo={"aperture_mese": 7.5, "durata_mediana_g": 30, "n_chiuse": 4}), PROF)), 1)
        self.assertEqual(len(C.stile_fuori(misure(ritmo={"aperture_mese": 2, "durata_mediana_g": 5, "n_chiuse": 4}), PROF)), 1)
        self.assertEqual(C.stile_fuori(misure(ritmo={"aperture_mese": 2, "durata_mediana_g": 5, "n_chiuse": 2}), PROF), [])
        self.assertEqual(len(C.stile_fuori(misure(quota_btc_eth=0.10), PROF)), 1)       # profilo ≥ 30% e quota < 15%
        self.assertEqual(len(C.stile_fuori(misure(quota_btc_eth=0.45), {**PROF, "btc_eth": 0.0})), 1)   # scarto ≥ 40 punti
        self.assertEqual(C.stile_fuori(misure(quota_btc_eth=None, ritmo={}), PROF), [])  # senza dati non conta
        self.assertEqual(codici(C.condizioni(misure(leva_mediana_7=2.0), PROF))["stile"], "osservare")
        due = misure(leva_mediana_7=2.0, quota_btc_eth=0.0)
        self.assertEqual(codici(C.condizioni(due, PROF))["stile"], "invalida")

    def test_liquidazioni(self):
        self.assertEqual(codici(C.condizioni(misure(liquidato_7g=50_000.0), PROF))["liquidazione"], "osservare")
        self.assertEqual(codici(C.condizioni(misure(liquidato_7g=100_000.0), PROF))["liquidazione"], "grave")

    def test_ordine_per_gravita(self):
        conds = C.condizioni(misure(liquidato_7g=200_000.0, twr_30={"rendimento": -0.06}), PROF)
        self.assertEqual(conds[0]["livello"], "grave")
        self.assertEqual(C.livello(conds), "grave")


class Isteresi(unittest.TestCase):
    def test_decidi(self):
        d = C.decidi
        self.assertEqual(d(None, ["valido"]), C.VALIDO)
        self.assertEqual(d(C.VALIDO, ["valido", "osservare"]), C.OSSERVARE)
        self.assertEqual(d(C.VALIDO, ["invalida", "invalida"]), C.OSSERVARE)
        self.assertEqual(d(C.OSSERVARE, ["invalida", "invalida", "invalida"]), C.NON_VALIDO)
        self.assertEqual(d(C.OSSERVARE, ["invalida", "grave", "invalida"]), C.NON_VALIDO)
        self.assertEqual(d(C.VALIDO, ["valido", "grave"]), C.NON_VALIDO)                 # grave: subito
        self.assertEqual(d(C.NON_VALIDO, ["grave", "valido", "valido"]), C.NON_VALIDO)    # uscita: 3 giorni
        self.assertEqual(d(C.NON_VALIDO, ["valido", "valido", "valido"]), C.VALIDO)
        self.assertEqual(d(C.NON_VALIDO, ["valido", "osservare", "valido"]), C.OSSERVARE)
        self.assertEqual(d(C.OSSERVARE, ["osservare", "valido", "valido"]), C.OSSERVARE)
        self.assertEqual(d(C.OSSERVARE, ["valido", "valido", "valido"]), C.VALIDO)

    def test_giorni_e_secondo_giro(self):
        m = misure()
        inv = [{"codice": "rendimento", "livello": "invalida", "motivo": "x"}]
        w = None
        for n, giorno in enumerate(["2026-12-07", "2026-12-08"]):
            w = C.aggiorna_wallet(w, giorno, m, inv)
            self.assertEqual(w["stato"], C.OSSERVARE)
        # il secondo giro dello stesso giorno non conta come un giorno in più
        w = C.aggiorna_wallet(w, "2026-12-08", m, inv)
        self.assertEqual(w["stato"], C.OSSERVARE)
        self.assertEqual(len(w["storia"]), 2)
        # un giorno senza dati non conta e non interrompe la serie
        w = C.aggiorna_wallet(w, "2026-12-09", None, None)
        self.assertEqual(w["stato"], C.OSSERVARE)
        self.assertTrue(w["motivo"].startswith("dati non aggiornati"))
        w = C.aggiorna_wallet(w, "2026-12-10", m, inv)
        self.assertEqual(w["stato"], C.NON_VALIDO)
        self.assertEqual(w["dal"], "2026-12-10")
        # rifare il giro dello stesso giorno con dati buoni torna allo stato di partenza del giorno
        w2 = C.aggiorna_wallet(w, "2026-12-10", m, [])
        self.assertEqual(w2["stato"], C.OSSERVARE)
        self.assertEqual(w2["dal"], "2026-12-07")
        w = C.aggiorna_wallet(w, "2026-12-11", m, [])
        self.assertEqual(w["stato"], C.NON_VALIDO)
        self.assertIn("per uscire", w["motivo"])
        self.assertEqual(w["dal"], "2026-12-10")


def cand(a, ratio, **kw):
    r = {"address": a, "value": 1e6, "history_days": 300, "pnl_all": 5e5, "pnl_30d": 1e4, "dd_pct": 0.1, "n_ops_active": 6,
         "openings_month": 3, "dur_median_days": 8, "turnover": 4, "lev": 1.0, "lev_total": 0.8, "perp_pnl_all": 4e5,
         "n_ops_closed": 8, "ratio": ratio, "btc_eth_share": 0.0, "btc_eth_ops_long": 0, "btc_eth_ops_short": 0}
    r.update(kw)
    return r


class Proposte(unittest.TestCase):
    def setUp(self):
        self.righe = [cand("0xa", 9), cand("0xb", 8), cand("0xc", 7, btc_eth_share=0.5, btc_eth_ops_long=2, btc_eth_ops_short=1),
                      cand("0xd", 6), cand("0xe", 20, perp_pnl_all=1e5),   # risultato dai perp < 50%: filtro 9
                      cand("0xf", 19, n_ops_closed=3),                       # filtro 10
                      cand("0xg", 18, is_vault=True), cand("0xs", 30)]

    def test_filtri_e_ordine(self):
        p = C.proponi(self.righe, "0xw", {"btc_eth": 0.0}, misure(), {"0xs", "0xw"}, set())
        self.assertEqual([c["indirizzo"] for c in p], ["0xa", "0xb", "0xc"])
        self.assertEqual(p[0]["confronto"]["conto"], [1e6, 1_000_000.0])

    def test_preferenza_btc_eth(self):
        p = C.proponi(self.righe, "0xw", {"btc_eth": 0.67}, misure(), {"0xs"}, set())
        self.assertEqual([c["indirizzo"] for c in p], ["0xc", "0xa", "0xb"])
        self.assertTrue(p[0]["preferenza_btc_eth"])

    def test_cooldown_30_giorni(self):
        st = {"0xa": "2026-11-10", "0xb": "2026-11-09"}
        ex = C.esclusi_cooldown(st, "2026-12-09")
        self.assertEqual(ex, {"0xa"})   # 29 giorni: escluso; 30 giorni: di nuovo proponibile
        p = C.proponi(self.righe, "0xw", {}, None, {"0xs"}, ex)
        self.assertEqual([c["indirizzo"] for c in p], ["0xb", "0xc", "0xd"])

    def test_pool(self):
        righe = self.righe + [cand("0xh", 5, lev=4.0), cand("0xi", 4, lev=4.0, dd_pct=0.3)]
        a = [r["address"] for r in C.pool(righe, {"0xs"})]
        self.assertIn("0xh", a)          # manca solo il filtro 7: si riverifica
        self.assertNotIn("0xi", a)       # ne mancano due
        self.assertNotIn("0xe", a)       # filtro 9 non fra 3, 5, 7
        self.assertNotIn("0xs", a)

    def test_serve_proposta(self):
        w = {"indirizzo": "0xw", "stato": C.NON_VALIDO}
        self.assertTrue(C.serve_proposta(w, [], "2026-12-09"))
        self.assertFalse(C.serve_proposta(w, [{"per": "0xw", "giorno": "2026-12-05"}], "2026-12-09"))
        self.assertTrue(C.serve_proposta(w, [{"per": "0xw", "giorno": "2026-12-02"}], "2026-12-09"))
        self.assertFalse(C.serve_proposta({**w, "stato": C.OSSERVARE}, [], "2026-12-09"))


def doc_wallet(stato, a="0xw"):
    return {"wallet": {a: {"stato": stato, "nome": "Wallet 1", "motivo": "m"}}, "proposte": []}


class Telegram(unittest.TestCase):
    def test_primo_avvio_silenzioso(self):
        self.assertFalse(C.da_avvisare(doc_wallet(C.NON_VALIDO), None, ORA)["invia"])

    def test_solo_al_cambio(self):
        prec = {"wallet": {}, "telegram": {"stati_avvisati": {"0xw": C.VALIDO}}}
        self.assertFalse(C.da_avvisare(doc_wallet(C.VALIDO), prec, ORA)["invia"])
        d = C.da_avvisare(doc_wallet(C.NON_VALIDO), prec, ORA)
        self.assertTrue(d["invia"])
        self.assertEqual(d["cambi"], ["0xw"])

    def test_uno_al_giorno(self):
        prec = {"telegram": {"stati_avvisati": {"0xw": C.VALIDO}, "ultimo_invio": "2026-12-09"}}
        self.assertFalse(C.da_avvisare(doc_wallet(C.OSSERVARE), prec, ORA)["invia"])

    def test_notte_roma(self):
        prec = {"telegram": {"stati_avvisati": {"0xw": C.VALIDO}}}
        notte = int(datetime(2026, 12, 9, 22, 30, tzinfo=timezone.utc).timestamp() * 1000)   # 23:30 a Roma
        mattina = int(datetime(2026, 12, 9, 5, 59, tzinfo=timezone.utc).timestamp() * 1000)  # 06:59 a Roma
        sette = int(datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc).timestamp() * 1000)     # 07:00 a Roma
        self.assertFalse(C.da_avvisare(doc_wallet(C.OSSERVARE), prec, notte)["invia"])
        self.assertFalse(C.da_avvisare(doc_wallet(C.OSSERVARE), prec, mattina)["invia"])
        self.assertTrue(C.da_avvisare(doc_wallet(C.OSSERVARE), prec, sette)["invia"])

    def test_proposta_nuova(self):
        prec = {"telegram": {"stati_avvisati": {"0xw": C.NON_VALIDO}, "proposte_avvisate": ["p1"]}}
        d = doc_wallet(C.NON_VALIDO)
        d["proposte"] = [{"id": "p1", "per": "0xw", "candidati": []}]
        self.assertFalse(C.da_avvisare(d, prec, ORA)["invia"])
        d["proposte"].append({"id": "p2", "per": "0xw", "candidati": [{"indirizzo": "0x" + "a" * 40}]})
        dec = C.da_avvisare(d, prec, ORA)
        self.assertTrue(dec["invia"])
        testo = C.messaggio(d, dec["cambi"], dec["proposte"], {})
        self.assertIn("Proposte per Wallet 1", testo)
        self.assertIn("decidi tu", testo)


def scrivi_fills(p: Path, righe):
    with gzip.open(p, "wt", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "tid", "coin", "side", "px", "sz", "dir", "start", "pnl", "fee", "feeToken", "oid", "crossed", "liq"])
        for r in righe:
            w.writerow(r)


class GiroCompleto(unittest.TestCase):
    """controlla/esegui su una cartella finta: nessuna rete (api=None), Telegram finto."""
    A = "0x" + "1" * 40

    def prepara(self, d: Path, valori, aggiornato=ORA - 3600_000, liq=0):
        d.mkdir(exist_ok=True)
        (d / "elenco.json").write_text(json.dumps([{"indirizzo": self.A, "nome": "Wallet 1", "profilo_scelta": PROF}]))
        iso = datetime.fromtimestamp(aggiornato / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        doc = {"aggiornato_il": iso, "copertura_dal": "2026-01-01T00:00:00Z",
               "conto": {"valore_totale": valori[-1][0], "esposizione": 400_000.0, "leva_effettiva": 0.4},
               "serie": {"conto": serie(valori), "realizzato": []}, "flussi": {"voci": []},
               "operazioni": {"chiuse": [{"stato": "chiusa", "inizio_visibile": True, "aperta_il": "2026-11-01T00:00:00Z",
                                          "chiusa_il": "2026-12-01T00:00:00Z", "durata_ore": 720.0, "max_usd": 1e5}] * 4,
                              "aperte": []}}
        (d / f"{self.A}.json").write_text(json.dumps(doc))
        t = ORA - 2 * DAY
        scrivi_fills(d / f"{self.A}_fills.csv.gz", [[t, 1, "BTC", "B", "40000", "5", "Open Long", "0", "0", "1", "USDC", 9, 0, liq],
                                                    [t + 1, 2, "ZEC", "A", "500", "300", "Open Short", "0", "0", "1", "USDC", 9, 0, 0]])

    def test_primo_avvio_poi_cambio(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            self.prepara(d, piatta(100, 1e6, 0.001))
            inviati = []
            doc = C.esegui(d, ORA, invia=lambda t: inviati.append(t) or 1, log=lambda *_: None)
            w = doc["wallet"][self.A]
            self.assertEqual(w["stato"], C.VALIDO, w["motivo"])
            self.assertAlmostEqual(w["misure"]["quota_btc_eth"], 200_000 / 350_000, places=4)
            self.assertEqual(w["misure"]["ritmo"]["n_chiuse"], 4)
            self.assertEqual(inviati, [])                      # primo avvio silenzioso
            self.assertTrue((d / C.FILE).exists())
            # il giorno dopo: liquidazione grande = non più valido subito, un messaggio
            domani = ORA + DAY
            self.prepara(d, piatta(100, 1e6, 0.001), aggiornato=domani - 3600_000, liq=1)
            doc = C.esegui(d, domani, invia=lambda t: inviati.append(t) or 1, log=lambda *_: None)
            self.assertEqual(doc["wallet"][self.A]["stato"], C.NON_VALIDO)
            self.assertEqual(len(inviati), 1)
            self.assertIn("non più valido", inviati[0])
            self.assertEqual(doc["telegram"]["stati_avvisati"][self.A], C.NON_VALIDO)
            # stesso giorno, altro giro: nessun secondo messaggio
            C.esegui(d, domani + 3600_000, invia=lambda t: inviati.append(t) or 1, log=lambda *_: None)
            self.assertEqual(len(inviati), 1)

    def test_proposta_con_ricerca_finta(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            v = piatta(100, 1e6)
            v[-1] = (500_000.0, -500_000.0)   # calo del 50%: grave
            self.prepara(d, v)
            righe = [cand("0x" + c * 40, 10 - i) for i, c in enumerate("abcd")]
            doc, _ = C.controlla(d, ORA, None, lambda api, seg: righe, log=lambda *_: None)
            self.assertEqual(doc["wallet"][self.A]["stato"], C.NON_VALIDO)
            self.assertEqual(len(doc["proposte"]), 1)
            self.assertEqual(len(doc["proposte"][0]["candidati"]), 3)
            self.assertEqual(set(doc["proposti_storico"]), {"0x" + c * 40 for c in "abc"})

    def test_dati_vecchi_senza_rete(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            self.prepara(d, piatta(100, 1e6), aggiornato=ORA - 40 * 3600_000)
            doc, _ = C.controlla(d, ORA, None, None, log=lambda *_: None)
            w = doc["wallet"][self.A]
            self.assertFalse(w["dati_aggiornati"])
            self.assertEqual(w["storia"][-1]["livello"], None)


if __name__ == "__main__":
    unittest.main()


class FintaApi:
    """Risposte finte di POST /info per la ricerca dei candidati (nessuna rete)."""

    def __init__(self, ora=ORA):
        self.ora, self.chiamate = ora, []

    def post(self, body, weight=20):
        self.chiamate.append((body["type"], weight))
        t = body["type"]
        if t == "perpDexs":
            return [None, {"name": "xyz"}]
        if t == "portfolio":
            # 400 giorni, +0,2% al giorno senza flussi; punti settimanali in allTime, giornalieri in month
            def win(giorni, passo):
                # stessa curva in tutte le finestre: valore = 1 M$ × 1,002^(giorni da 400 giorni fa), risultato = valore − 1 M$
                av, pnl = [], []
                for i in range(giorni // passo + 1):
                    eta = 400 - giorni + i * passo
                    ts = self.ora - (giorni - i * passo) * DAY
                    v = 1e6 * 1.002 ** eta
                    av.append([ts, str(v)])
                    pnl.append([ts, str(v - 1e6)])
                return {"accountValueHistory": av, "pnlHistory": pnl, "vlm": "3000000"}
            return [["allTime", win(400, 7)], ["month", win(30, 1)], ["week", win(7, 1)], ["perpAllTime", win(400, 7)]]
        if t == "userFills":
            out, tid = [], 0
            for k in range(8):   # 8 operazioni BTC long e short da 5 giorni, una ogni 10 giorni
                s = 1 if k % 2 else -1
                for j, start in ((0, 0.0), (5, float(s))):
                    tid += 1
                    lato = ("B" if s > 0 else "A") if j == 0 else ("A" if s > 0 else "B")
                    out.append({"time": self.ora - (85 - 10 * k - j) * DAY, "coin": "BTC", "side": lato, "sz": "1", "px": "40000",
                                "startPosition": str(start), "dir": "Open" if j == 0 else "Close", "closedPnl": "100" if j else "0",
                                "fee": "1", "tid": tid})
            return out
        if t == "clearinghouseState":
            return {"marginSummary": {"accountValue": "500000"}, "assetPositions": []}
        if t == "userRole":
            return {"role": "user"}
        if t == "userNonFundingLedgerUpdates":
            return [{"delta": {"type": "send", "user": "0xamico", "destination": "0x" + "1" * 40}}] if body["user"] == "0xb" else []
        raise AssertionError(t)


class RicercaCandidati(unittest.TestCase):
    def test_misure_del_giorno_e_tempo(self):
        api = FintaApi()
        base = [cand("0xa", 9), cand("0xb", 8), cand("0xc", 7)]
        r = C.cerca_candidati(api, {"0xs"}, ORA, righe_base=base, log=lambda *_: None)
        self.assertEqual(r["info"]["misurati"], 3)
        m = r["righe"][0]
        self.assertTrue(all(C.filtri(m).values()), C.filtri(m))
        # l'ancora è l'ultimo punto ≤ 30 giorni fa: un punto settimanale di allTime, fra 30 e 37 giorni fa
        self.assertTrue(1.002 ** 30 - 1 < m["ret_30d"] < 1.002 ** 37 - 1, m["ret_30d"])
        self.assertEqual(m["openings_month"], 8 / 3)
        self.assertEqual(m["btc_eth_share"], 1.0)
        self.assertEqual(m["lev"], 0.0)
        self.assertEqual(sum(w for t, w in api.chiamate if t == "clearinghouseState"), 3 * 2 * 2)   # 2 per dex
        # tempo finito dopo il primo candidato: ricerca parziale, dichiarata
        orologio = iter([0.0, 0.0, 200.0, 200.0, 200.0])
        r = C.cerca_candidati(FintaApi(), set(), ORA, righe_base=base, orologio=lambda: next(orologio), log=lambda *_: None)
        self.assertEqual(r["info"]["misurati"], 1)
        self.assertFalse(r["info"]["completo"])

    def test_collegato(self):
        api = FintaApi()
        self.assertFalse(C.collegato(api, "0xa", {"0x" + "1" * 40}))
        self.assertTrue(C.collegato(api, "0xb", {"0x" + "1" * 40}))

    def test_proposta_salta_i_collegati(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            g = GiroCompleto()
            v = piatta(100, 1e6)
            v[-1] = (500_000.0, -500_000.0)
            g.prepara(d, v)
            righe = [cand(a, 10 - i) for i, a in enumerate(["0xa", "0xb", "0xc", "0xd"])]
            C._LEGAMI.clear()
            doc, _ = C.controlla(d, ORA, FintaApi(), lambda api, seg: {"righe": righe, "info": {"misurati": 4}}, log=lambda *_: None,
                                 verifica=C.collegato)
            p = doc["proposte"][0]
            self.assertEqual([c["indirizzo"] for c in p["candidati"]], ["0xa", "0xc", "0xd"])
            self.assertEqual(p["esclusi_collegati"], ["0xb"])
            self.assertEqual(p["ricerca"], {"misurati": 4})


class Pagina(unittest.TestCase):
    """Pagina Wallet seguiti: validita.json pubblicato se c'è, etichetta per wallet e sezione «Proposte»."""

    def test_pubblicazione_facoltativa(self):
        from radar.dashboard import pubblica_seguiti
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as td:
            dati, site = Path(td) / "dati", Path(td) / "site"
            dati.mkdir()
            a = "0x" + "1" * 40
            (dati / "elenco.json").write_text(json.dumps([{"indirizzo": a, "nome": "W"}]))
            self.assertTrue(pubblica_seguiti(site, dati))
            self.assertFalse((site / "seguiti" / "validita.json").exists())
            (dati / "validita.json").write_text(json.dumps({"wallet": {}, "proposte": []}))
            pubblica_seguiti(site, dati)
            self.assertTrue((site / "seguiti" / "validita.json").exists())
        js = (root / "radar" / "pages" / "seguiti.js").read_text()
        self.assertIn('get("validita.json").catch(() => null)', js)     # senza il file la pagina resta com'era
        self.assertIn("${vList(w.indirizzo)}", js)
        self.assertIn('root.querySelector("#sgProp").innerHTML = propHtml()', js)
        self.assertIn("Nessuna sostituzione automatica: decidi tu.", js)
        css = (root / "radar" / "pages" / "seguiti.css").read_text()
        self.assertIn('#v-seguiti[data-open="1"] #sgProp{display:none}', css)


class Workflow(unittest.TestCase):
    def test_passo_wallet_seguiti(self):
        y = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "daily.yml").read_text()
        passo = y[y.index("- name: Wallet seguiti (Hyperliquid)"):y.index("- name: Aggiorna dati, segnale")]
        self.assertIn("continue-on-error: true", passo)
        self.assertIn("python -m radar.seguiti || rc=$?", passo)
        self.assertIn('python -m radar.seguiti_check || echo "seguiti_check non riuscito"', passo)
        self.assertIn("TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}", passo)
        self.assertIn("TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}", passo)
