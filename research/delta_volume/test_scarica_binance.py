"""Test puri (senza rete) per scarica_binance.py: python3 -I research/delta_volume/test_scarica_binance.py"""
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scarica_binance as sb  # noqa: E402


def _zip(cartella, nome, righe, intestazione=False):
    p = os.path.join(cartella, nome)
    testo = ""
    if intestazione:
        testo += ",".join(sb.COLONNE) + "\n"
    testo += "\n".join(",".join(map(str, r)) for r in righe) + "\n"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(nome.replace(".zip", ".csv"), testo)
    return p


class TestCostruisci(unittest.TestCase):
    def test_microsecondi_intestazione_delta(self):
        t0 = 1735689600000  # 2025-01-01T00:00Z in ms
        with tempfile.TemporaryDirectory() as d:
            a = _zip(d, "a.zip", [[t0, 1, 2, 0.5, 1.5, 10, t0 + 59999, 100, 5, 7, 70, 0]], intestazione=True)
            b = _zip(d, "b.zip", [[(t0 + 60000) * 1000, 1, 2, 0.5, 1.5, 10, 0, 100, 5, 2, 20, 0]])
            df = sb.costruisci("spot", [a, b])
        self.assertEqual(list(df["t_ms"]), [t0, t0 + 60000])
        self.assertEqual(list(df["t"]), ["2025-01-01T00:00:00Z", "2025-01-01T00:01:00Z"])
        self.assertEqual(list(df["delta_usd"]), [40.0, -60.0])

    def test_qc_buchi_duplicati(self):
        t0 = 1735689600000
        with tempfile.TemporaryDirectory() as d:
            righe = [[t0 + i * 60000, 1, 2, 0.5, 1.5, 10, 0, 100, 5, 7, 70, 0] for i in (0, 1, 1, 4)]
            df = sb.costruisci("perp", [_zip(d, "a.zip", righe)])
        q = sb.qc_serie(df)
        self.assertEqual(q["duplicati"], 1)
        self.assertEqual(q["minuti_mancanti"], 2)
        self.assertEqual(q["mancanti_per_mese"], {"2025-01": 2})
        self.assertEqual(q["delta_fuori_range"], 0)


if __name__ == "__main__":
    unittest.main()
