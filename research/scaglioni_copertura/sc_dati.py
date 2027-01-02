"""Scaglioni e copertura · DATI (sola lettura). Frame costruiti come in research/revisione_dic22/revisione.py, ultimo giorno 01/01/2027."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import radar.data as D  # noqa: E402
from radar import weekly as W  # noqa: E402
from radar.features import build_features  # noqa: E402

FINE = "2027-01-01"
CAP = 60000.0
OPZ = "2021-03-25"          # primo giorno dei conti con opzioni (capitale fissato alla chiusura del 24/03/2021)


def frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(lungo dal 2014, tool dal 2019) fino a FINE."""
    ft = build_features(D.load_all())
    ft = ft[ft["close"].notna() & (ft.index <= FINE)]
    old = pd.read_csv(ROOT / "research/w32_ufficiale/f_lungo.csv.gz", index_col=0, parse_dates=True)
    fl = pd.concat([old[old.index < ft.index[0]], ft[[c for c in old if c in ft]]]).sort_index()
    for k in ("pf14z", "funding"):
        fl[k] = ft[k].reindex(fl.index).fillna(old[k].reindex(fl.index))
    return fl, ft[list(fl.columns)]


def dvol(idx: pd.DatetimeIndex) -> np.ndarray:
    s = pd.read_csv(HERE / "dati/dvol_btc_1d.csv", index_col=0, parse_dates=True)["close"]
    return s.reindex(idx).to_numpy(float)
