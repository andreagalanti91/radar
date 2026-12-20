"""Prepara la cartella dati del rifacimento (ADDENDUM-2026-12-20.md) dal ramo di deploy, tagliata a --fine.

  git fetch origin claude/vibrant-brahmagupta-fvv2gh
  python3 -I research/book_liq/bl_prepara.py --ref <commit> --fine 2026-12-20T08:00 --dest <cartella>

Legge i file con `git show <ref>:data/...` (il ramo di lavoro non cambia) e tiene solo ciò che è noto prima di --fine:
orderbook.csv, book_walls.csv (ts < fine), liquidations.csv (time < fine), liq_events/AAAA-MM.csv (ts in ms < fine),
liqsnap/{hl,lighter}_AAAA-MM.csv.gz (ts < fine), spot_1h.csv (candele chiuse entro fine), spot.csv (giorni chiusi prima del
giorno di fine). Scrive ORIGINE.txt con commit, fine e righe per file.
"""
from __future__ import annotations

import argparse
import io
import re
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def show(ref: str, path: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], capture_output=True, check=True).stdout


def lista(ref: str, cartella: str) -> list[str]:
    r = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "--name-only", f"{ref}:{cartella}"], capture_output=True, text=True,
                       check=True)
    return r.stdout.split()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True, help="commit del ramo di deploy (non un nome di ramo: deve restare fisso)")
    ap.add_argument("--fine", required=True)
    ap.add_argument("--dest", required=True)
    a = ap.parse_args()
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", a.ref], capture_output=True, text=True, check=True).stdout.strip()
    fine = pd.Timestamp(a.fine)
    dest = Path(a.dest); (dest / "liq_events").mkdir(parents=True, exist_ok=True); (dest / "liqsnap").mkdir(exist_ok=True)
    rep = [f"ref {sha}", f"fine {fine} UTC (escluso)"]

    def tieni(nome: str, df: pd.DataFrame, keep, comp: str | None = None):
        out = df[keep].reset_index(drop=True)
        out.to_csv(dest / nome, index=False, compression=comp)
        rep.append(f"{nome}: {len(out)} righe su {len(df)}")

    for nome, col in (("orderbook.csv", "ts"), ("book_walls.csv", "ts")):
        x = pd.read_csv(io.BytesIO(show(sha, f"data/{nome}")), dtype=str, keep_default_na=False)
        tieni(nome, x, pd.to_datetime(x[col]) < fine)
    x = pd.read_csv(io.BytesIO(show(sha, "data/liquidations.csv")), dtype=str, keep_default_na=False)
    tieni("liquidations.csv", x, pd.to_datetime(x["time"]) < fine)
    for f in lista(sha, "data/liq_events"):
        if re.fullmatch(r"20\d\d-\d\d\.csv", f):
            x = pd.read_csv(io.BytesIO(show(sha, f"data/liq_events/{f}")), dtype=str, keep_default_na=False)
            tieni(f"liq_events/{f}", x, pd.to_datetime(x["ts"].astype("int64"), unit="ms") < fine)
    for f in lista(sha, "data/liqsnap"):
        if re.fullmatch(r"(hl|lighter)_20\d\d-\d\d\.csv\.gz", f):
            x = pd.read_csv(io.BytesIO(show(sha, f"data/liqsnap/{f}")), compression="gzip", dtype=str, keep_default_na=False)
            tieni(f"liqsnap/{f}", x, pd.to_datetime(x["ts"]) < fine, comp="gzip")
    x = pd.read_csv(io.BytesIO(show(sha, "data/spot_1h.csv")), dtype=str, keep_default_na=False)
    tieni("spot_1h.csv", x, pd.to_datetime(x["t"]) + pd.Timedelta(hours=1) <= fine)
    x = pd.read_csv(io.BytesIO(show(sha, "data/spot.csv")), dtype=str, keep_default_na=False)
    tieni("spot.csv", x, pd.to_datetime(x["date"]) < fine.normalize())
    (dest / "ORIGINE.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
