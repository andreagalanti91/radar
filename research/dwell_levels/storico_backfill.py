"""Costruisce data/dwell_storico.json (storico dei Dwell Levels per il Grafico, richiesta del 15/12/2026).

Fino al 30/11/2026: livelli giornalieri della cache dello studio (dl_build, configurazione primaria, Binance perp 15m, gli stessi di
livelli_giornalieri in dl_levels.py). Dal 01/12/2026 a ieri: radar/dwell_levels.calcola sulle candele 15m del giro (Binance perp, riserva
OKX swap). Unione in segmenti con radar/dwell_levels.unisci_giorno (tutti i livelli della definizione, senza tetto per lato).
Uso: python3 research/dwell_levels/storico_backfill.py <cartella dl_build> <data/dwell_storico.json> <ultimo giorno YYYY-MM-DD>"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from radar import dwell_levels as dw  # noqa: E402

build, out, fine = sys.argv[1], Path(sys.argv[2]), pd.Timestamp(sys.argv[3])
f = glob.glob(f"{build}/BTC_g10_p0.001_TPO+VP_r0.005_d0.01_q70_c0.9_105018756_389aa53c8a6f287b_*.npz")[0]
z = np.load(f)
seg: list = []
for i, g in enumerate(z["d"]):
    dw.unisci_giorno(seg, int(g), z["v"][z["a"][i]:z["b"][i]])
ultimo = int(z["d"][-1])
print("cache:", pd.Timestamp(int(z["d"][0]), unit="D").date(), "→", pd.Timestamp(ultimo, unit="D").date(), len(seg), "segmenti")
import requests  # noqa: E402
fonti = {}
for T in pd.date_range(pd.Timestamp(ultimo + 1, unit="D"), fine, freq="D"):
    c, fonte = dw.candele(T, requests.get, dw.LevelCfg().giorni * dw.BARRE_GIORNO)
    g = int((T - pd.Timestamp(0)) // pd.Timedelta(days=1))
    if c is None:
        print(T.date(), "nessuna candela")
        continue
    r = dw.calcola(c, T)
    dw.unisci_giorno(seg, g, r["_tutti"])
    ultimo, fonti[str(T.date())] = g, fonte
    print(T.date(), fonte, r["_tutti"])
d = {"segmenti": seg, "ultimo": ultimo, "definizione": "research/dwell_levels PREREG par. 4; segmenti: radar/dwell_levels.py, unisci_giorno",
     "fonte": "cache dello studio (Binance perp) fino al 30/11/2026; poi il giro: " + ", ".join(sorted(set(fonti.values())))}
out.write_text(json.dumps(d, separators=(",", ":")))
print(len(seg), "segmenti,", out.stat().st_size, "byte")
