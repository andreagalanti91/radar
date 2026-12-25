"""Palestra · dati Binance (archivio pubblico data.binance.vision): perp giornaliero, flusso, funding e open interest. Uso: python dati.py <cache>"""
import io, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import pandas as pd, requests
B = "https://data.binance.vision/data/futures/um/"
CRY, TF = ["BTC", "ETH", "SOL", "TRX"], ["SPY", "QQQ", "XAU", "XAG", "CL", "NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "TSM", "COIN", "MSTR", "PLTR", "AMD", "HOOD"]
FINE = date(2026, 12, 21); K = ["t", "open", "high", "low", "close", "volume", "ct", "qv", "n", "tbv", "tbq", "x"]


def zcsv(url, names=None):
    for _ in range(3):
        try: r = requests.get(url, timeout=30)
        except requests.RequestException: continue
        if r.status_code == 404: return None
        if r.ok:
            raw = zipfile.ZipFile(io.BytesIO(r.content)); t = raw.read(raw.namelist()[0]).decode(); h = t[:1].isalpha()
            return pd.read_csv(io.StringIO(t), header=0 if h else None, names=None if h and not names else names)
    raise RuntimeError(url)


def mesi(a, b):
    while a <= b: yield a; a = (a.replace(day=28) + timedelta(days=5)).replace(day=1)


def moneta(s, da, pool):
    M = [m for m in mesi(da, date(2026, 11, 1))]; G = [date(2026, 12, d) for d in range(1, 22)]
    k = list(pool.map(lambda u: zcsv(u, K), [f"{B}monthly/klines/{s}/1d/{s}-1d-{m:%Y-%m}.zip" for m in M] + [f"{B}daily/klines/{s}/1d/{s}-1d-{g}.zip" for g in G]))
    p = pd.concat([x for x in k if x is not None]); p = p[p.t.astype(str).str.isdigit()].astype({c: float for c in ("open", "high", "low", "close", "volume", "tbv", "qv")})
    p.index = pd.to_datetime(p.t.astype("int64"), unit="ms").dt.normalize().values; p = p[~p.index.duplicated()].sort_index()[["open", "high", "low", "close", "volume", "tbv", "qv"]]
    f = pd.concat([x for x in pool.map(zcsv, [f"{B}monthly/fundingRate/{s}/{s}-fundingRate-{m:%Y-%m}.zip" for m in M]) if x is not None])
    p["funding"] = f.groupby(pd.to_datetime(f.calc_time, unit="ms").dt.normalize()).last_funding_rate.sum()
    return p


def oi(s, da, pool):
    G = [da + timedelta(days=i) for i in range((FINE - da).days + 1)]
    def g(d):
        x = zcsv(f"{B}daily/metrics/{s}/{s}-metrics-{d}.zip"); return d, None if x is None or not len(x) else float(x.sum_open_interest.iloc[-1])
    return pd.Series({pd.Timestamp(d): v for d, v in pool.map(g, G)})


if __name__ == "__main__":
    C = Path(sys.argv[1]); C.mkdir(exist_ok=True)
    with ThreadPoolExecutor(24) as pool:
        for a in CRY + TF:
            f = C / f"{a}.csv.gz"
            if f.exists(): continue
            s = a + "USDT"; da = date(2020, 1, 1) if a in CRY else date(2025, 12, 1); p = moneta(s, da, pool)
            p["oi"] = oi(s, date(2021, 12, 1) if a in CRY else p.index[0].date(), pool); p.to_csv(f, index_label="date"); print(a, len(p), p.index[0].date(), p.index[-1].date(), p.isna().sum().to_dict(), flush=True)
