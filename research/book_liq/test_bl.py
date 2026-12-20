"""Test di non regressione dello studio book_liq (unittest, nessuna rete).

  python3 -I research/book_liq/test_bl.py          controlli veloci (ρ di Spearman, metà per giorni, taglio dati)
  BL_REGR=<cartella uscite> python3 -I research/book_liq/test_bl.py
      in più: le uscite di bl_run.py sui dati del 22/11 (--profilo 2026-11-22 --fine 2026-11-22T12:33) coincidono con
      risultati.txt e i CSV committati il 22/11 (eb35f396)
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
FILES = ("risultati.txt", "h1_squilibrio.csv", "h2_episodi.csv", "h2_muri.csv", "h3_confluenza.csv", "h3_episodi.csv",
         "h4_giorni.csv")


def _spearman_ref(x, y) -> float:
    """Riferimento indipendente: formula 1 − 6Σd²/(n(n²−1)) valida senza pareggi."""
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y)); n = len(x)
    return 1 - 6 * float(((rx - ry) ** 2).sum()) / (n * (n * n - 1))


class TestFunzioni(unittest.TestCase):
    def setUp(self):
        # bl_run.py è uno script: se ne leggono le sole funzioni pure, senza eseguire il corpo
        src = (HERE / "bl_run.py").read_text()
        ns: dict = {"__file__": str(HERE / "bl_run.py")}
        code = src.split("ap = argparse.ArgumentParser()")[0]
        exec(compile(code.replace("import bl_data as D  # noqa: E402", "D = None"), "bl_run_head", "exec"), ns)
        self.ns = ns

    def test_spearman_senza_pareggi(self):
        rng = np.random.default_rng(1)
        x, y = rng.normal(size=300), rng.normal(size=300)
        y = y + 0.3 * x
        self.assertAlmostEqual(self.ns["spearman"](x, y), _spearman_ref(x, y), places=12)

    def test_spearman_ranghi_spostati(self):
        # la permutazione a blocchi sposta i ranghi già calcolati: deve dare lo stesso ρ che ricalcolarli
        rng = np.random.default_rng(2)
        x, y = rng.normal(size=200), rng.normal(size=200)
        rk, pe = self.ns["_rank"], self.ns["_pearson"]
        for s in (24, 77, 150):
            self.assertEqual(pe(rk(x), np.roll(rk(y), s)), self.ns["spearman"](x, np.roll(y, s)))

    def test_meta_per_giorni(self):
        ts = pd.Series(pd.to_datetime(["2026-11-07 08:53", "2026-11-07 20:00", "2026-11-08 01:00", "2026-11-09 05:00",
                                       "2026-11-10 23:59"]))
        split, lab = self.ns["metà_per_giorni"](ts)
        self.assertEqual(split, pd.Timestamp("2026-11-09"))
        self.assertEqual(lab, ("07/11-08/11", "09/11-10/11"))


    def test_controllo_git_rifiuta_file_non_committato(self):
        ns = self.ns
        ns["FILE_GIT"] = ("PREREG.md", "file_che_non_esiste_in_git.md")
        with self.assertRaises(SystemExit):
            ns["controlla_commit"]()
        ns["FILE_GIT"] = ("PREREG.md",)          # committato il 22/11 e invariato
        ns["controlla_commit"]()


@unittest.skipUnless(os.environ.get("BL_REGR"), "BL_REGR non impostata")
class TestNonRegressione(unittest.TestCase):
    def test_uscite_identiche_al_22_11(self):
        nuovo = Path(os.environ["BL_REGR"])
        for f in FILES:
            with self.subTest(file=f):
                self.assertEqual((nuovo / f).read_text(), (HERE / f).read_text(), f"{f} diverso dal 22/11")


if __name__ == "__main__":
    sys.exit(unittest.main())
