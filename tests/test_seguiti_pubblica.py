"""Pubblicazione dei Wallet seguiti (21/12/2026): confronto.json e copia_carta.json finiscono in site/seguiti/ se ci sono."""
import json
import tempfile
import unittest
from pathlib import Path

from radar.dashboard import pubblica_seguiti


class FileFacoltativi(unittest.TestCase):
    def test_confronto_e_copia_pubblicati_se_presenti(self):
        with tempfile.TemporaryDirectory() as td:
            dati, site = Path(td) / "dati", Path(td) / "site"
            dati.mkdir()
            a = "0x" + "2" * 40
            (dati / "elenco.json").write_text(json.dumps([{"indirizzo": a, "nome": "W"}]))
            self.assertTrue(pubblica_seguiti(site, dati))
            for nome in ("confronto.json", "copia_carta.json"):
                self.assertFalse((site / "seguiti" / nome).exists(), nome)
            (dati / "confronto.json").write_text(json.dumps({"wallet": {}, "correlazione": None}))
            (dati / "copia_carta.json").write_text(json.dumps({"solo_carta": True, "copie": {}}))
            self.assertTrue(pubblica_seguiti(site, dati))
            for nome in ("confronto.json", "copia_carta.json"):
                self.assertTrue((site / "seguiti" / nome).exists(), nome)
            self.assertTrue(json.loads((site / "seguiti" / "copia_carta.json").read_text())["solo_carta"])


if __name__ == "__main__":
    unittest.main()
