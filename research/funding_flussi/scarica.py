"""Scarica dall'archivio pubblico Binance (data.binance.vision) i dati orari per lo studio: pagamenti di funding 8h,
indice di premio 1h (per ricostruire il funding previsto ora per ora) e klines perp 1h del 2021 (taker_1h.csv parte dal 2022)."""
import io, zipfile, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests

A = "https://data.binance.vision/data/futures/um/monthly"
C = Path(__file__).resolve().parent / "cache"; C.mkdir(exist_ok=True)
months = pd.period_range("2020-12", "2026-11", freq="M")

def get(url, cols):
    r = requests.get(url, timeout=60)
    if r.status_code != 200:
        return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    raw = z.open(z.namelist()[0]).read().decode()
    has = not raw[:1].isdigit()
    d = pd.read_csv(io.StringIO(raw), header=0 if has else None)
    d = d.iloc[:, :len(cols)]; d.columns = cols
    return d

def fund(m):
    return get(f"{A}/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{m}.zip", ["t", "interval", "rate"])
def prem(m):
    return get(f"{A}/premiumIndexKlines/BTCUSDT/1h/BTCUSDT-1h-{m}.zip", ["t", "o", "h", "l", "c"])
def kl(m):
    return get(f"{A}/klines/BTCUSDT/1h/BTCUSDT-1h-{m}.zip", ["t", "o", "h", "l", "c", "v", "ct", "qv", "n", "tb"])

for name, fn, ms in (("fund8h", fund, months), ("prem1h", prem, months), ("perp1h_2021", kl, months[:13])):
    with ThreadPoolExecutor(8) as ex:
        fr = [d for d in ex.map(fn, [str(m) for m in ms]) if d is not None]
    d = pd.concat(fr)
    d["t"] = pd.to_numeric(d["t"]); d["t"] = d["t"].where(d["t"] < 10**14, d["t"] // 1000)
    d["t"] = pd.to_datetime(d["t"], unit="ms")
    d = d.drop_duplicates("t").sort_values("t")
    d.to_csv(C / f"{name}.csv", index=False)
    print(name, len(fr), "mesi", len(d), "righe", d["t"].min(), d["t"].max())
