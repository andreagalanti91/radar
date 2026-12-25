"""Candele spot da 1 minuto (data.binance.vision, archivi mensili e giornalieri) -> cache/SIMBOLO_1m.npz. Uso: scarica.py BTCUSDT [ETHUSDT]"""
import io, sys, zipfile, numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
K = Path(__file__).resolve().parent / "cache"; U = "https://data.binance.vision/data/spot"
def uno(a):
    s, t, g = a; f = f"{s}-1m-{g}.zip"
    for _ in range(4):
        try:
            r = requests.get(f"{U}/{t}/klines/{s}/1m/{f}", timeout=60)
            if r.status_code == 404: return g, None
            r.raise_for_status(); z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 7, 10], low_memory=False); x = x[pd.to_numeric(x[0], errors="coerce").notna()].astype(float).values
            x[:, 0] = np.where(x[:, 0] > 1e14, x[:, 0] // 1000, x[:, 0]); return g, x
        except Exception as e: err = e
    raise err
def main(s):
    m = [("monthly", str(p)) for p in pd.period_range("2017-10", "2026-11", freq="M")] + [("daily", f"{d:%Y-%m-%d}") for d in pd.date_range("2026-12-01", "2026-12-24")]
    with ThreadPoolExecutor(8) as e: R = list(e.map(uno, [(s, t, g) for t, g in m]))
    print(s, "mancanti", [g for g, x in R if x is None]); X = np.vstack([x for _, x in R if x is not None]); t = (X[:, 0] // 60000).astype(np.int64); o = np.argsort(t, kind="stable"); t, X = t[o], X[o]; u = np.r_[True, np.diff(t) > 0]; t, X = t[u], X[u]
    n = int(t[-1] - t[0] + 1); G = np.full((n, 6), np.nan); G[t - t[0]] = X[:, 1:]; np.savez_compressed(K / f"{s}_1m.npz", t0=t[0], x=G.astype(np.float64)); print(s, n, "minuti, vuoti", int(np.isnan(G[:, 0]).sum()), pd.Timestamp(t[0], unit="m"), pd.Timestamp(t[-1], unit="m"))
for s in sys.argv[1:]: main(s)
