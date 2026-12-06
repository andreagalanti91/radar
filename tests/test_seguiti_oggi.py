"""Wallet seguiti, analisi del Wallet 1 (0x2fcb…) del 05/12/2026: l'analisi scritta era ferma al 04/12 e il popup Metodo diceva
«oggi l'esposizione è 97.886 $» mentre dal 05/12 il wallet ha un long BTC da ~1,6 M$. Ora l'analisi è rigenerata e non contiene più
frasi con valori «di oggi»: la frase «Oggi» (esposizione, posizione maggiore, ordini in attesa) la calcola la pagina dai dati correnti
del wallet (radar/pages/seguiti.js, oggiFrase), nel punto indicato da "sintesi_oggi"."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "radar/pages/seguiti.js").read_text()
AN = ROOT / "research/wallet_seguiti/analisi_2fcb.json"
W1 = ROOT / "data/seguiti/0x2fcb6898d5a0623de19c3691904927685014c4d8.json"
# copia fissa dei dati del Wallet 1 (05/12/2026): i file di data/seguiti/ cambiano a ogni giro orario, i test non devono dipenderne
W1_FISSO = ROOT / "tests/dati_seguiti_oggi/w1_20261205.json"
NODE = shutil.which("node")


class Analisi(unittest.TestCase):
    def test_nessuna_frase_con_valori_di_oggi(self):
        a = json.loads(AN.read_text())
        self.assertIsInstance(a.get("sintesi_oggi"), int)
        for t in a["sintesi"]:
            self.assertNotRegex(t, r"(?i)\boggi\b", t)               # valori «di oggi» solo dalla pagina
        for c in a["comportamenti"]:
            self.assertNotRegex(c["frase"], r"(?i)\boggi\b", c["frase"])

    def test_analisi_allineata_ai_dati(self):
        # l'analisi scritta ha la sua data (la pagina la dichiara); i dati del wallet si aggiornano ogni ora, quindi l'analisi
        # può essere più vecchia dei dati ma mai più nuova. Il confronto per giorno uguale falliva al primo giro dopo mezzanotte
        # (avviso «test falliti» del 06/12 00:02 UTC)
        a, d = json.loads(AN.read_text()), json.loads(W1.read_text())
        self.assertRegex(a["aggiornato_il"], r"^\d{4}-\d{2}-\d{2}T")
        self.assertLessEqual(a["aggiornato_il"][:10], d["aggiornato_il"][:10])
        self.assertNotIn("97.886", json.dumps(a, ensure_ascii=False))


@unittest.skipUnless(NODE, "node non disponibile")
class FraseOggi(unittest.TestCase):
    def test_frase_calcolata_dai_dati_correnti(self):
        i, j = JS.index("const E = t =>"), JS.index("// ---- grafici")
        k0, k1 = JS.index("function oggiFrase(d, X)"), JS.index("const srcNote = d =>")
        stub = "const nfIT = (x, d = 0) => Number(x).toLocaleString('it-IT', { minimumFractionDigits: d, maximumFractionDigits: d });\n"
        d = json.loads(W1_FISSO.read_text())
        a = json.loads(AN.read_text())
        js = (stub + JS[i:j] + JS[k0:k1] + f"\nconst d = {json.dumps(d)}; d._analisi = {json.dumps(a)};\nconst X = derive(d);\n"
              "console.log(JSON.stringify({ oggi: oggiFrase(d, X), F: frasi(d, X), pos: d._analisi.sintesi_oggi }));")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.js"
            p.write_text(js)
            r = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        esp = d["conto"]["esposizione"]
        self.assertIn(f"esposizione ${esp / 1e6:.2f} M".replace(".", ","), o["oggi"])    # $1,77 M il 05/12, non $97.886
        self.assertIn(f"{len(d['ordini'])} ordini", o["oggi"])
        big = max(d["posizioni"], key=lambda p: abs(p["valore"]))
        self.assertIn(f"{big['lato']} su {big['moneta']}", o["oggi"])
        self.assertEqual(o["F"][o["pos"]], o["oggi"])                                        # al posto indicato dall'analisi
        self.assertEqual(len(o["F"]), len(a["sintesi"]) + 1)
        self.assertNotRegex(" ".join(o["F"]), r"97\.886")


class RitocchiSezione(unittest.TestCase):
    """Verifica sul sito del deploy 43b6311: date a cavallo d'anno senza anno, plurali («1 aperte», «1 volte»), fonte Hyperliquid."""

    def test_fonte_hyperliquid_nel_pie_di_pagina(self):
        t = (ROOT / "radar/dashboard_template.html").read_text()
        foot = t[t.index("<footer>"):t.index("</footer>")]
        self.assertIn("Hyperliquid", foot)

    def test_nessun_plurale_fisso_dopo_un_conteggio(self):
        for pat in (r'nOf\([^)]*\) \+ " volte"', r"\$\{X\.ap\.length\} aperte", r"\$\{X\.ch\.length\} chiuse \(", r"\$\{[lpm]\.n\} chiuse",
                    r"\$\{o\.n_aggiunte\} aggiunte", r"\$\{ord\.length\} ordini", r"\$\{s\.liv\.length\} ordini", r"dm\(o\.aperta_il\)\} →"):
            self.assertNotRegex(JS, pat)

    @unittest.skipUnless(NODE, "node non disponibile")
    def test_date_e_plurali_eseguiti(self):
        i, j = JS.index("const E = t =>"), JS.index("// ---- grafici")
        stub = "const nfIT = (x, d = 0) => Number(x).toLocaleString('it-IT', { minimumFractionDigits: d, maximumFractionDigits: d });\n"
        js = stub + JS[i:j] + """
console.log(JSON.stringify({ a: span("2025-12-19T10:00:00Z", "2026-11-17T08:00:00Z"), b: span("2026-03-02T10:00:00Z", "2026-11-17T08:00:00Z"),
  c: pl(1, "aperta", "aperte"), d: pl(2, "aperta", "aperte"), e: pl(1, "volta", "volte"), f: pl(0, "volta", "volte") }));"""
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.js"
            f.write_text(js)
            r = subprocess.run([NODE, str(f)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertEqual(o["a"], "19/12/25 → 17/11/26")     # EIGEN del Wallet 2: apertura del 2025, non «19/12 → 17/11/26»
        self.assertEqual(o["b"], "02/03 → 17/11/26")
        self.assertEqual((o["c"], o["d"], o["e"], o["f"]), ("1 aperta", "2 aperte", "1 volta", "0 volte"))

    def test_casi_a_cavallo_dannoi_nei_dati(self):
        n = 0
        for f in sorted((ROOT / "data/seguiti").glob("0x*.json")):
            for o in json.loads(f.read_text())["operazioni"]["chiuse"]:
                n += o["aperta_il"][:4] != o["chiusa_il"][:4]
        self.assertGreater(n, 0)        # i casi esistono (8 il 05/12/2026): span li mostra con l'anno


if __name__ == "__main__":
    unittest.main()


class TestiMinori(unittest.TestCase):
    """Verifica sul sito del 05/12 17:16: «peggiore: $0 (dic 25)» per un mese senza perdite (Wallet 2) e «125 operazioni visibili»
    sopra righe misurate su un altro totale (Wallet 1, «103 su 127» dell'analisi)."""
    def test_mese_peggiore_solo_se_in_perdita(self):
        i = JS.index("function monthBars(mm)")
        corpo = JS[i:JS.index("\n}\n", i)]
        self.assertIn("m.netto < 0", corpo)
        self.assertIn("nessun mese in perdita", corpo)

    def test_metodo_dichiara_il_totale_dell_analisi(self):
        i = JS.index("function sMetodo(d, X)")
        corpo = JS[i:JS.index("\n}\n", i)]
        self.assertIn("sulle operazioni dell'analisi del", corpo)
