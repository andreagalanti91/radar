"""Posizioni a margine BTCUSD di Bitfinex (long + short), al minuto, a pagine da 10.000 -> cache/bfx.npz. Un solo flusso, sotto il limite pubblico."""
import sys, time, numpy as np, pandas as pd, requests
from pathlib import Path
K = Path(__file__).resolve().parent / "cache"; T0 = int(pd.Timestamp("2017-12-28").value // 60_000_000_000); N = int((pd.Timestamp(sys.argv[1]) - pd.Timestamp("2017-12-28")).days) * 1440; f = K / "bfx.npz"; X = np.full((int((pd.Timestamp("2023-01-01") - pd.Timestamp("2017-12-28")).days) * 1440, 2), np.nan); fatto = set()
if f.exists(): z = np.load(f); X, fatto = z["x"], {tuple(a) for a in z["fatto"]}
S = requests.Session(); u = 0
for da in range(0, N, 10000):
    for j, l in enumerate(("long", "short")):
        if (da, j) in fatto: continue
        for t in range(12):
            r = S.get(f"https://api-pub.bitfinex.com/v2/stats1/pos.size:1m:tBTCUSD:{l}/hist", params=dict(limit=10000, sort=1, start=(T0 + da) * 60000, end=(T0 + da + 9999) * 60000), timeout=60)
            if r.status_code == 200: break
            print(da, l, r.status_code, r.text[:80], flush=True); time.sleep(20)
        r.raise_for_status(); a = np.array(r.json(), float).reshape(-1, 2); i = (a[:, 0] // 60000 - T0).astype(int); k = (i >= 0) & (i < len(X)); X[i[k], j] = a[k, 1]; fatto.add((da, j)); u += 1; time.sleep(3)
        if u % 10 == 0: np.savez_compressed(f, x=X, t0=T0, fatto=np.array(sorted(fatto))); print(da, N, np.isfinite(X[:da + 10000]).mean(0).round(3), flush=True)
np.savez_compressed(f, x=X, t0=T0, fatto=np.array(sorted(fatto))); print("fine", np.isfinite(X[:N]).mean(0).round(3), flush=True)
