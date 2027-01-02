"""esame_w32 · ricostruisce le candele a 1 minuto (Binance spot e perp, BTC ed ETH, 2020 → 30/11/2026) dagli archivi mensili pubblici di
data.binance.vision già scaricati e controllati con il loro .CHECKSUM. La cache originale del 21/12/2026 è andata persa con il contenitore.
Uso: python3 es_minuti.py <cartella zip> <cartella uscita> → stampa le impronte da mettere in es_dati.MINUTI."""
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

raw, out = Path(sys.argv[1]), Path(sys.argv[2])
for a in ("BTC", "ETH"):
    for mk, pre, nome in (("spot", "spot", f"{a}USDT_abs_spot.npz"), ("perp", "futures_um", f"{a}USDT_1m.npz")):
        parti = []
        for p in sorted(raw.glob(f"{pre}_{a}USDT-1m-*.zip")):
            with zipfile.ZipFile(p) as z:
                b = z.read(z.namelist()[0])
            d = pd.read_csv(io.BytesIO(b), header=0 if b[:9] == b"open_time" else None, usecols=range(5))
            d.columns = ["t", "o", "h", "l", "c"]
            t = d["t"].to_numpy(np.int64)
            d["t"] = t // (60_000_000 if t[0] > 10 ** 14 else 60_000)
            assert str(np.datetime64(int(d["t"].iloc[0]) * 60, "s").astype("datetime64[M]")) == p.stem[-7:], p
            parti.append(d)
        d = pd.concat(parti).drop_duplicates("t", keep="last").sort_values("t")
        np.savez_compressed(out / nome, **{c: d[c].to_numpy(np.int64 if c == "t" else float) for c in d})
        print(a, mk, len(d), nome, hashlib.sha256((out / nome).read_bytes()).hexdigest())
