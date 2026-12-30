"""Bitget BTCUSDT perpetual, ultimo prezzo a 1 minuto -> cache/bitget_1m.npy (apertura ms, O, H, L, C). Riprende da dove era rimasto. Uso: scarica.py parte parti"""
import sys, time, requests, numpy as np; from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
K = Path(__file__).resolve().parent / "cache"; U = "https://api.bitget.com/api/v2/mix/market/history-candles"; A, B, P = 1562803200000, 1798156800000, 200 * 60000; S = requests.Session(); S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=8))
def pezzo(a, url=U, g="1m", ms=60000):
    for t in range(8):
        try:
            r = S.get(url, params=dict(symbol="BTCUSDT", productType="usdt-futures", granularity=g, startTime=a, endTime=a + 200 * ms, limit=200), timeout=20)
            if r.status_code == 429: time.sleep(1.5 * (t + 1)); continue
            return [[float(x) for x in k[:5]] for k in r.json()["data"]]
        except Exception: time.sleep(1 + t)
    raise SystemExit(f"non scaricato {a}")
if __name__ == "__main__":
    M = 250 * P; t0 = time.time()
    for a in range(A, B, M):
        f = K / f"b_{a}.npy"
        if f.exists(): continue
        with ThreadPoolExecutor(5) as x: D = [k for p in x.map(pezzo, range(a, min(a + M, B), P)) for k in p]
        d = np.array(D); d = d[np.unique(d[:, 0], return_index=True)[1]]; np.save(f, d); print(f.name, len(d), round(time.time() - t0), flush=True)
    d = np.concatenate([np.load(f) for f in sorted(K.glob("b_*.npy"))]); d = d[np.unique(d[:, 0], return_index=True)[1]]; np.save(K / "bitget_1m.npy", d); print("fatto", d.shape)
