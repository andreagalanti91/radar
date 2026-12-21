"""Verifica del 21/12/2026: l'interruttore «Wallet seguiti» era il 13° della riga dei filtri, fuori vista anche a 1280 px.
Ora «Wallet seguiti» e «Dwell» stanno in testa alla riga #gxSw."""
import re
import unittest
from pathlib import Path

JS = (Path(__file__).resolve().parents[1] / "radar" / "pages" / "grafico_famiglie.js").read_text(encoding="utf-8")


class InTesta(unittest.TestCase):
    def test_wallet_seguiti_e_dwell_inseriti_per_primi(self):
        self.assertRegex(JS, r"sw\.insertBefore\(wb, sw\.firstChild\)")
        self.assertRegex(JS, r"sw\.insertBefore\(dw, sw\.firstChild\)")
        self.assertIsNone(re.search(r"sw\.appendChild\((wb|dw)\)", JS))
        # Wallet seguiti è inserito dopo Dwell, quindi finisce primo
        self.assertLess(JS.index("sw.insertBefore(dw, sw.firstChild)"), JS.index("sw.insertBefore(wb, sw.firstChild)"))


if __name__ == "__main__":
    unittest.main()
