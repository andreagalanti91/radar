"""Wallet seguiti in produzione (05/12/2026, decisioni A1-A4 di stato/DECISIONI-05-12.md): voce di menu propria, sezione in un file a
parte (site/seguiti.js + site/seguiti/*.json, nessun peso su index.html), dati aggiornati ogni ora da radar.seguiti nel workflow
orario con errore non bloccante, file delle esecuzioni scritto in coda (niente riscrittura da 750 KB a ogni commit).
Niente rete: si usano i file di data/seguiti/ e un report sintetico."""
import gzip
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

from radar import seguiti as S
from radar.dashboard import pubblica_seguiti, render

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
JS = (ROOT / "radar" / "pages" / "seguiti.js").read_text()
DATI = ROOT / "data" / "seguiti"
TRE = ["0x2fcb6898d5a0623de19c3691904927685014c4d8", "0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f", "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"]
OSSERVATO = "0x99b807575a97d8bc68e758fea7ae311a828ec23b"   # 23/12/2026: mostrato in CopyTrading, senza avvisi
SOGLIA_TEST = 480_000   # pagina del report sintetico di tests/test_pagina_leggera.py: 637.342 byte prima della sezione; 409.239 dal 07/12 (codice delle viste secondarie a parte), stessa soglia di SOGLIA_INDEX


def elenco():
    return json.loads((DATI / "elenco.json").read_text())


class Menu(unittest.TestCase):
    def test_voce_di_menu_e_vista(self):
        self.assertRegex(T, r"(?m)^const SEG_ON = true;")
        self.assertIn('SEG_ON ? ["seguiti"] : []', T)                                  # in VIEWS: #seguiti raggiungibile
        self.assertIn('<a href="#seguiti" data-v="seguiti"><svg><use href="#i-seg"/></svg>CopyTrading</a>', T)   # menu laterale, sotto Altro (22/12/2026)
        self.assertIn('<a class="k-card altC" href="#seguiti">', T)                    # telefono: scheda nella pagina Altro
        self.assertNotIn("Wallet seguiti", T)
        self.assertIn('<div class="view" id="v-seguiti" hidden></div>', T)
        self.assertIn('<symbol id="i-seg" ', T)
        r = T[T.index("function route() {"):T.index("window.addEventListener(\"hashchange\"")]
        self.assertIn('if (ok === "seguiti") sgLoad();', r)                           # il file si scarica solo aprendo la sezione
        self.assertIn('s.src = R._seguiti || "seguiti.js"', T)
        self.assertIn("Riprova", T[T.index("const sgLoad"):T.index("const VIEWS")])

    def test_pagina_senza_il_codice_della_sezione(self):
        self.assertFalse((ROOT / "radar" / "pages" / "seguiti.html").exists())    # i .html di pages/ finirebbero dentro index.html
        self.assertNotIn("function derive(d)", T)


class Pubblicazione(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        sys.path.insert(0, str(ROOT / "tests"))
        from test_pagina_leggera import report
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "index.html"
        render(json.loads(json.dumps(report())), cls.out)
        cls.html = cls.out.read_text()
        cls.R = json.JSONDecoder().raw_decode(cls.html, cls.html.index("const R = ") + len("const R = "))[0]
        cls.site = cls.out.parent

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_file_della_sezione_nel_sito(self):
        body = (self.site / "seguiti.js").read_text()
        self.assertEqual(self.R["_seguiti"], f"seguiti.js?v={hashlib.sha1(body.encode()).hexdigest()[:10]}")
        self.assertIn("function derive(d)", body)
        self.assertIn(".sg-card{", body)                         # il CSS viaggia con il JS
        self.assertNotIn("function derive(d)", self.html)        # niente codice della sezione dentro index.html

    def test_peso_della_pagina(self):
        self.assertLess(self.out.stat().st_size, SOGLIA_TEST)

    def test_dati_dei_tre_wallet(self):
        pub = json.loads((self.site / "seguiti" / "elenco.json").read_text())
        self.assertEqual([w["indirizzo"] for w in pub], TRE + [OSSERVATO])
        for w in pub:
            self.assertTrue((self.site / "seguiti" / f"{w['indirizzo']}.json").exists(), w["nome"])
            self.assertIn("riepilogo", w)
        self.assertEqual(pub[0]["analisi"], f"analisi_{TRE[0]}.json")                     # analisi scritta solo per il riferimento
        self.assertTrue((self.site / "seguiti" / pub[0]["analisi"]).exists())
        self.assertFalse(any("analisi" in w for w in pub[1:]))                               # gli altri due: solo dati calcolati

    def test_errore_non_ferma_il_sito(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(pubblica_seguiti(Path(d), Path(d) / "manca"))

    def test_indirizzo_non_valido_e_percorso_dell_analisi(self):
        with tempfile.TemporaryDirectory() as d:
            dati, site = Path(d) / "dati", Path(d) / "site"
            dati.mkdir()
            (dati / "elenco.json").write_text(json.dumps([{"indirizzo": "../x"}, {"indirizzo": TRE[1].upper().replace("0X", "0x"), "analisi": "../../etc/passwd"}]))
            self.assertTrue(pubblica_seguiti(site, dati).startswith("seguiti.js?v="))
            pub = json.loads((site / "seguiti" / "elenco.json").read_text())
            self.assertEqual([w["indirizzo"] for w in pub], [TRE[1]])
            self.assertNotIn("analisi", pub[0])
            self.assertNotIn("riepilogo", pub[0])                # nessun file del wallet: l'elenco lo segnala come non raccolto


class ChiaviLetteDalJS(unittest.TestCase):
    """Le chiavi che la sezione legge esistono davvero nei file di data/seguiti/ (l'anteprima leggeva chiavi poi tolte)."""
    CONTO = ["valore_totale", "esposizione", "non_realizzato", "leva_effettiva", "margine_usato"]
    POS = ["moneta", "lato", "monete", "valore", "ingresso", "prezzo_liq", "non_realizzato"]
    ORD = ["moneta", "lato", "tipo", "prezzo", "quantita", "valore", "riduce_solo"]
    OP = ["id", "moneta", "lato", "stato", "inizio_visibile", "aperta_il", "chiusa_il", "durata_ore", "n_aggiunte", "n_riduzioni",
          "max_usd", "prezzo_ingresso", "prezzo_uscita", "commissioni", "funding", "netto", "netto_pct", "eventi"]
    FLUSSI = ["netto_esterno", "depositi_esterni", "prelievi_esterni", "ricevuti_da_indirizzi", "ricevuti_hyperevm", "inviati_hyperevm", "inviati_a_indirizzi", "voci"]
    RIEP = ["valore_conto", "risultato_visibile", "n_posizioni", "n_ordini", "serie_valore"]

    def test_chiavi_nel_codice(self):
        for k in ["valore_totale", "esposizione", "non_realizzato", "copertura_al", "eventi", "prezzo_ora", "distanza_pct", "chiusura_forzata",
                  "polvere", "netto_con_aperto", "ricostruito_con_aperto", "prezzi", "dal_seguito", "vinte_corretta", "indice"]:
            self.assertRegex(JS, rf"\b{k}\b", k)
        for vecchia in ("scala_ordini", "prezzi.json", "esposizione_per_mese", "osservazioni", "[testo dall'analisi]", "In arrivo",
                        "validita.json", "confronto.json", "_analisi", "sottoclasse", "n_polvere"):   # parti tolte il 22/12/2026
            self.assertNotIn(vecchia, JS, vecchia)

    def test_chiavi_nei_dati(self):
        for w in elenco():
            d = json.loads((DATI / f"{w['indirizzo']}.json").read_text())
            for k in self.CONTO:
                self.assertIn(k, d["conto"], (w["nome"], k))
            for p in d["posizioni"]:
                self.assertTrue(set(self.POS) <= set(p), (w["nome"], p["moneta"]))
            for o in d["ordini"]:
                self.assertTrue(set(self.ORD) <= set(o), (w["nome"], o["moneta"]))
                self.assertIn(o["moneta"], d["prezzi"])        # distanza calcolabile per ogni ordine
            for o in d["operazioni"]["chiuse"] + d["operazioni"]["aperte"]:
                self.assertTrue(set(self.OP) <= set(o), (w["nome"], o["id"]))
            for o in d["operazioni"]["aperte"]:
                self.assertIn("netto_con_aperto", o)
            for k in self.FLUSSI:
                self.assertIn(k, d["flussi"], (w["nome"], k))
            self.assertIn("n_polvere", d["operazioni"])
            sc = d["quadratura"]["storia_conto"]
            self.assertIn("volume_portfolio_perp", sc)
            self.assertEqual(d["serie"]["colonne_conto"][:3], ["giorno", "valore_totale", "risultato_totale"])
            for k in self.RIEP:
                self.assertIn(k, w["riepilogo"], (w["nome"], k))

    def test_analisi_del_riferimento(self):
        a = json.loads((ROOT / "research" / "wallet_seguiti" / "analisi_2fcb.json").read_text())
        self.assertEqual(a["indirizzo"], TRE[0])
        self.assertGreaterEqual(len(a["sintesi"]), 4)          # 3 frasi a vista, le altre nel popup (A4)
        for k in ("comportamenti", "limiti", "confronto_w32", "aggiornato_il"):
            self.assertIn(k, a)
        self.assertTrue({"rapporto_guadagno_perdita_medi", "calo_massimo_periodo_coperto"} <= set(a["numeri"]))


class SoloWallet3(unittest.TestCase):
    """22/12/2026: «manteniamo solo wallet 3», sezione rinominata «CopyTrading». La pagina conosce un solo indirizzo e non ha più elenco,
    confronto, validità, proposte."""

    def test_un_solo_indirizzo_nel_codice(self):
        self.assertEqual(set(re.findall(r"0x[0-9a-fA-F]{40}", JS)), {TRE[2]})
        self.assertIn(f'const PRIMO = "{TRE[2]}";', JS)                # 23/12/2026: gli altri mostrati arrivano da elenco.json (mostra)
        self.assertIn("x.indirizzo === PRIMO || x.mostra === true", JS)
        self.assertIn('const TITOLO = "CopyTrading";', JS)
        self.assertNotRegex(JS, r"user: (?!a\b)")                     # tempo reale: a = WALLET, nessun altro
        self.assertIn("a = WALLET, d = S.d", JS)
        self.assertEqual(sorted(re.findall(r"(?<![.\w])get\(([^)]*)\)", JS)), sorted(['WALLET + ".json"', '"elenco.json"', '"copia_carta.json"', '"pump.json"']))

    def test_quattro_azioni_e_colori_separati(self):
        css = (ROOT / "radar" / "pages" / "seguiti.css").read_text()
        self.assertIn('const QUATTRO = ["apre_long", "chiude_long", "apre_short", "chiude_short"];', JS)
        lati = "".join(re.findall(r"--sg[LS]:[^;}]+", css))
        self.assertIn("--tint", lati)
        self.assertNotRegex(lati, r"--(green|red)")                    # verde e rosso solo per guadagno e perdita


class DatiDeiTreWallet(unittest.TestCase):
    def test_elenco(self):
        e = elenco()
        self.assertEqual([w["indirizzo"] for w in e], TRE + [OSSERVATO])
        self.assertEqual(e[0]["analisi"], "research/wallet_seguiti/analisi_2fcb.json")
        self.assertEqual(S.leggi_elenco(DATI), e)

    def test_quadratura(self):
        for w in elenco():
            d = json.loads((DATI / f"{w['indirizzo']}.json").read_text())
            self.assertTrue(d["quadratura"]["posizioni"]["ok"], w["nome"])
            self.assertLess(abs(d["quadratura"]["realizzato"]["scarto"]), 1.0, w["nome"])
            self.assertEqual(w["riepilogo"]["n_posizioni"], len(d["posizioni"]))
            fills = S.leggi_fills(DATI / f"{w['indirizzo']}_fills.csv.gz")
            self.assertEqual(len(fills), d["n_esecuzioni"] + d["n_esecuzioni_spot"], w["nome"])   # perp + spot
            self.assertEqual(len({f["tid"] for f in fills}), len(fills))


class Workflow(unittest.TestCase):
    def test_passo_orario_non_bloccante(self):
        wf = (ROOT / ".github" / "workflows" / "daily.yml").read_text()
        i = wf.index("      - name: Wallet seguiti (Hyperliquid)")
        passo = wf[i:wf.index("      - name:", i + 10)]
        self.assertIn("python -m radar.seguiti || rc=$?", passo)   # dal 09/12 poi radar.seguiti_check (tests/test_seguiti_check.py)
        self.assertIn("continue-on-error: true", passo)
        self.assertRegex(passo, r"timeout-minutes: \d+")
        self.assertIn("if: steps.gate.outputs.skip != 'true'", passo)
        self.assertLess(i, wf.index("run: python -m radar.cli daily"))   # prima del giro: la dashboard pubblica i dati nuovi
        # i segreti Telegram nel passo servono solo a radar.seguiti_check (avviso di validità, 09/12/2026): radar.seguiti non invia nulla
        self.assertNotIn("telegram", (ROOT / "radar" / "seguiti.py").read_text().lower().replace("nessun avviso telegram", ""))


class FileDelleEsecuzioni(unittest.TestCase):
    def riga(self, tid, t):
        return {"time": t, "tid": tid, "coin": "BTC", "side": "B", "px": "100", "sz": "1", "dir": "Open Long", "start": str(tid - 1),
                "pnl": "0", "fee": "0", "feeToken": "USDC", "oid": tid, "crossed": 1, "liq": 0}

    def test_aggiunta_in_coda(self):
        a = [self.riga(i, 1000 + i) for i in range(1, 4)]
        b = a + [self.riga(i, 1000 + i) for i in range(4, 6)]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x_fills.csv.gz"
            self.assertEqual(S.scrivi_fills(p, a), "riscritto")
            prima = p.read_bytes()
            self.assertEqual(S.scrivi_fills(p, a, S.leggi_fills(p)), "invariato")
            self.assertEqual(p.read_bytes(), prima)
            self.assertEqual(S.scrivi_fills(p, b, S.leggi_fills(p)), "aggiunte")
            dopo = p.read_bytes()
            self.assertTrue(dopo.startswith(prima))                          # i byte già nel repository non cambiano
            self.assertEqual(S.leggi_fills(p), b)
            self.assertEqual(gzip.decompress(dopo).decode().count("tid"), 1)  # una sola intestazione
            riordinate = [b[1], b[0]] + b[2:]                                  # ordine delle vecchie cambiato: si riscrive
            self.assertEqual(S.scrivi_fills(p, riordinate, b), "riscritto")
            self.assertEqual(S.leggi_fills(p), riordinate)
            self.assertFalse(list(Path(d).glob("*.tmp")))

    def test_scrittura_atomica(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a" / "x.json"
            S.scrivi_atomico(p, b"{}\n")
            self.assertEqual(p.read_bytes(), b"{}\n")
            self.assertEqual([x.name for x in p.parent.iterdir()], ["x.json"])


class Testi(unittest.TestCase):
    def test_descrizione_non_indicazioni(self):
        self.assertIn("Contesto, non segnale", JS)
        self.assertIn("Non è consulenza finanziaria", JS)
        # la scheda «Copia sulla carta» (21/12/2026, radar/copia_carta.py) parla di copia solo dentro il suo blocco, con l'avvertenza
        i, j = JS.index("// ---- copia sulla carta"), JS.index("// ---- fine copia sulla carta") + len("// ---- fine copia sulla carta")
        self.assertIn("Solo sulla carta.", JS[i:j])
        resto = JS[:i] + JS[j:]
        for parola in ("compra ora", "vendi", "consigli", "segnale di", "copia"):
            self.assertNotRegex(resto.lower(), rf"\b{parola}\b", parola)
        for t in ("Se sale", "Se scende", "Scattano solo se il prezzo ci arriva"):   # ordini: condizionale, mai "farà"
            self.assertIn(t, JS)
        self.assertNotRegex(JS, r"\bfarà [a-z]")


if __name__ == "__main__":
    unittest.main()
