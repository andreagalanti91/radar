"""12/12/2026, richiesta dell'utente «Non voglio visualizzare errori»: i 4 avvisi tecnici su Telegram (test falliti, salvataggio
dei dati non riuscito, giro orario non completato, catena oraria non completata) partono solo con la variabile del repository
RADAR_AVVISI_TECNICI = 1. Gli avvisi operativi (W3.2, stop, promemoria, riga di salute) non cambiano."""
import re
import unittest
from pathlib import Path

WF = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def _if_del_passo(testo: str, nome: str) -> str:
    m = re.search(r"- name: " + re.escape(nome) + r"\n(?:.*\n){0,3}?\s+if: (.*)\n", testo)
    assert m, nome
    return m.group(1)


class TestAvvisiTecniciSpenti(unittest.TestCase):
    def test_daily(self):
        t = (WF / "daily.yml").read_text()
        for nome in ("Avviso push fallito", "Avviso test falliti", "Avviso workflow fallito"):
            self.assertIn("vars.RADAR_AVVISI_TECNICI == '1'", _if_del_passo(t, nome), nome)

    def test_liqsnap(self):
        t = (WF / "liqsnap.yml").read_text()
        self.assertIn("vars.RADAR_AVVISI_TECNICI == '1'", _if_del_passo(t, "Avviso workflow fallito"))


if __name__ == "__main__":
    unittest.main()
