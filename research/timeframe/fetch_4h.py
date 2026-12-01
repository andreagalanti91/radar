"""Candele spot 1h Binance (archivio pubblico data.binance.vision) → 4h, per BTCUSDT ed ETHUSDT. Congelate in dati/{SYM}_4h.csv.gz."""
import io, sys, zipfile, datetime as dt
from pathlib import Path
import pandas as pd, requests
HERE = Path(__file__).resolve().parent
H = {"User-Agent": "radar-research/1.0"}
COLS = ["t", "open", "high", "low", "close", "volume", "ct", "qv", "n", "tbv", "tbq", "ig"]

def get(url):
    r = requests.get(url, headers=H, timeout=60)
    if r.status_code != 200: return None
    z = zipfile.ZipFile(io.BytesIO(r.content)); return pd.read_csv(z.open(z.namelist()[0]), header=None, names=COLS)

for sym, y0 in (("BTCUSDT", 2017), ("ETHUSDT", 2017)):
    parts = []
    m = dt.date(y0, 8, 1); last = dt.date(2026, 11, 1)
    while m < last:
        d = get(f"https://data.binance.vision/data/spot/monthly/klines/{sym}/1h/{sym}-1h-{m:%Y-%m}.zip")
        if d is not None: parts.append(d)
        m = dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    day = dt.date(2026, 11, 1)
    while day <= dt.date(2026, 11, 30):
        d = get(f"https://data.binance.vision/data/spot/daily/klines/{sym}/1h/{sym}-1h-{day:%Y-%m-%d}.zip")
        if d is not None: parts.append(d)
        day += dt.timedelta(days=1)
    x = pd.concat(parts)
    t = x["t"].astype("int64"); t = t.where(t < 1e14, t // 1000)        # dal 2025 l'archivio spot è in microsecondi
    x.index = pd.to_datetime(t, unit="ms"); x = x[~x.index.duplicated()].sort_index()
    h4 = x[["open", "high", "low", "close", "volume"]].resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    h4.to_csv(HERE / f"dati/{sym}_4h.csv.gz")
    print(sym, len(parts), h4.index[0], h4.index[-1], len(h4))
