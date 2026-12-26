"""Open interest, rapporto long/short (metrics) e premio del perpetual ogni 5 minuti da data.binance.vision -> cache/POS_MONETA.npz"""
import io, sys, zipfile, numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
K = Path(__file__).resolve().parent / "cache"; U = "https://data.binance.vision/data/futures/um"; T0 = pd.Timestamp("2020-01-01"); FINE = pd.Timestamp("2026-12-24"); N = int((FINE - T0).days + 1) * 288; INI = {"BTC": "2020-09-01"}
S = requests.Session(); S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=24))
def uno(u):
    for _ in range(5):
        try:
            r = S.get(f"{U}/{u}", timeout=60)
            if r.status_code == 404: return None
            r.raise_for_status(); z = zipfile.ZipFile(io.BytesIO(r.content)); return z.read(z.namelist()[0]).decode()
        except Exception as e: err = e
    raise err
def main(a):
    s = a + "USDT"; X = np.full((N, 3), np.nan)                                   # open interest (contratti), rapporto conti long/short, premio
    gg = [f"daily/metrics/{s}/{s}-metrics-{d:%Y-%m-%d}.zip" for d in pd.date_range(INI.get(a, "2021-11-01"), FINE)]; mm = [f"monthly/premiumIndexKlines/{s}/5m/{s}-5m-{p}.zip" for p in pd.period_range("2020-01", "2026-11", freq="M")] + [f"daily/premiumIndexKlines/{s}/5m/{s}-5m-{d:%Y-%m-%d}.zip" for d in pd.date_range("2026-12-01", FINE)]
    with ThreadPoolExecutor(20) as e: G, M = list(e.map(uno, gg)), list(e.map(uno, mm))
    for t in G:
        if not t: continue
        d = pd.read_csv(io.StringIO(t)); i = ((pd.to_datetime(d.create_time) - T0).dt.total_seconds() // 300).astype(int).values; k = (i >= 0) & (i < N); o = pd.to_numeric(d.sum_open_interest, errors="coerce").values; c = pd.to_numeric(d.count_long_short_ratio, errors="coerce").values; X[i[k], 0] = np.where(o > 0, o, np.nan)[k]; X[i[k], 1] = np.where(c > 0, c, np.nan)[k]
    for t in M:
        if not t: continue
        d = pd.read_csv(io.StringIO(t), header=None, usecols=[0, 4], low_memory=False).apply(pd.to_numeric, errors="coerce").dropna().values; ms = np.where(d[:, 0] > 1e14, d[:, 0] / 1000, d[:, 0]); i = ((ms / 1000 - T0.timestamp()) // 300).astype(int) + 1; k = (i >= 0) & (i < N); X[i[k], 2] = d[k, 1]      # chiusura della candela: nota 5 minuti dopo l'apertura
    np.savez_compressed(K / f"POS_{a}.npz", x=X); v = ~np.isnan(X); print(a, "giorni mancanti", sum(t is None for t in G), "mesi/giorni premio mancanti", sum(t is None for t in M), "| prima riga", [str(T0 + pd.Timedelta(minutes=5 * int(np.argmax(v[:, j]))))[:10] for j in range(3)], "| pieni dal primo %", [round(100 * v[np.argmax(v[:, j]):, j].mean(), 1) for j in range(3)], flush=True)
for a in sys.argv[1:]: main(a)
