"""Candele 15m perp BTC/ETH da data.binance.vision (archivi mensili) → cache/{btc,eth}_15m.csv.gz"""
import io, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
H = Path(__file__).resolve().parent / "cache"; U = "https://data.binance.vision/data/futures/um/monthly/klines/{s}/15m/{s}-15m-{m}.zip"
N = ["t", "open", "high", "low", "close", "v", "ct", "q", "n", "tb", "tbq", "x"]


def mese(a):
    s, m = a
    with urllib.request.urlopen(U.format(s=s, m=m), timeout=60) as r: z = zipfile.ZipFile(io.BytesIO(r.read()))
    d = pd.read_csv(z.open(z.namelist()[0]), header=None, names=N, low_memory=False); return d[pd.to_numeric(d["t"], errors="coerce").notna()][["t", "open", "high", "low", "close", "q", "tbq"]].astype(float)


for s in ("BTCUSDT", "ETHUSDT"):
    with ThreadPoolExecutor(8) as p: d = pd.concat(p.map(mese, [(s, str(m)) for m in pd.period_range("2020-01", "2026-11", freq="M")]))
    d["t"] = pd.to_datetime(d["t"].astype("int64"), unit="ms"); d = d.drop_duplicates("t").set_index("t").sort_index(); d.to_csv(H / f"{s[:3].lower()}_15m.csv.gz"); print(s, len(d), d.index[0], d.index[-1], "candele mancanti", len(pd.date_range(d.index[0], d.index[-1], freq="15min")) - len(d))
