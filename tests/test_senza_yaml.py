"""I test devono girare anche senza PyYAML, come sul runner del giro orario (requirements.txt non lo installa).

Verifica del sito del 05/12/2026: un test con `import yaml` non protetto falliva solo sul runner e faceva partire
l'avviso Telegram «test falliti» a ogni fascia di 6 ore. Qui i file di test che usano yaml girano in un processo
in cui `import yaml` fallisce: nessun errore ammesso (i test che ne hanno bisogno si saltano).
"""
import subprocess
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
QUESTO = Path(__file__).name

PROVA = """
import sys, unittest
sys.modules["yaml"] = None                     # import yaml -> ImportError, come senza il pacchetto
sys.path.insert(0, "tests")                     # come `unittest discover -s tests` del giro
nomi = sys.argv[1:]
r = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromNames(nomi))
sys.exit(1 if (r.errors or r.failures) else 0)
"""


class SenzaYaml(unittest.TestCase):
    def test_file_con_yaml_girano_senza_pyyaml(self):
        nomi = sorted(f.stem for f in TESTS.glob("test_*.py") if f.name != QUESTO and "yaml" in f.read_text())
        self.assertIn("test_bot_c", nomi)
        r = subprocess.run([sys.executable, "-c", PROVA, *nomi], cwd=TESTS.parent, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])


if __name__ == "__main__":
    unittest.main()
