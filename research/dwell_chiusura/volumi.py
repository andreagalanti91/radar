"""Scambi orari in dollari di BTC su cinque mercati -> cache/vol.npz (ore dall'epoca). Binance spot, Binance perp, Bitget perp, OKX perp, Coinbase spot."""
import io, json, time, zipfile, datetime as D, numpy as np, requests; from concurrent.futures import ThreadPoolExecutor as T; from pathlib import Path
Q = Path(__file__).resolve().parent; H = 3_600_000; A = int(D.datetime(2017, 12, 20, tzinfo=D.timezone.utc).timestamp() * 1000); Z = int(D.datetime(2027, 1, 1, tzinfo=D.timezone.utc).timestamp() * 1000); s = requests.Session(); s.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=24))
def g(u, p=None, grezzo=False):
    for i in range(7):
        try:
            r = s.get(u, params=p, timeout=25)
            if r.status_code == 404: return None
            if r.ok: return r.content if grezzo else r.json()
        except requests.RequestException: pass
        time.sleep(.4 * 2 ** i)
    raise SystemExit(f"non scaricato: {u} {p}")
def vision(m):
    out = []
    for base, n in (("spot", 0), ("futures/um", 1)):
        b = g(f"https://data.binance.vision/data/{base}/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{m}.zip", None, True)
        if b is None: continue
        z = zipfile.ZipFile(io.BytesIO(b)); L = [l.split(",") for l in z.read(z.namelist()[0]).decode().splitlines() if l[:1].isdigit()]; out += [(n, int(l[0]) // (1000 if len(l[0]) > 13 else 1), float(l[7])) for l in L]
    return out
def giorno(d):
    out = []
    for base, n in (("spot", 0), ("futures/um", 1)):
        b = g(f"https://data.binance.vision/data/{base}/daily/klines/BTCUSDT/1h/BTCUSDT-1h-{d}.zip", None, True)
        if b is None: continue
        z = zipfile.ZipFile(io.BytesIO(b)); L = [l.split(",") for l in z.read(z.namelist()[0]).decode().splitlines() if l[:1].isdigit()]; out += [(n, int(l[0]) // (1000 if len(l[0]) > 13 else 1), float(l[7])) for l in L]
    return out
def bitget(a): return [(2, int(k[0]), float(k[6])) for k in (g("https://api.bitget.com/api/v2/mix/market/history-candles", dict(symbol="BTCUSDT", productType="USDT-FUTURES", granularity="1H", endTime=a + 200 * H, limit=200)) or {}).get("data") or []]
def okx(a): return [(3, int(k[0]), float(k[7])) for k in (g("https://www.okx.com/api/v5/market/history-candles", dict(instId="BTC-USDT-SWAP", bar="1H", after=a + 100 * H, limit=100)) or {}).get("data") or []]
iso = lambda t: D.datetime.fromtimestamp(t / 1000, D.timezone.utc).isoformat()
def coin(a): return [(4, k[0] * 1000, k[5] * k[4]) for k in g("https://api.exchange.coinbase.com/products/BTC-USD/candles", dict(granularity=3600, start=iso(a), end=iso(a + 299 * H))) or []]
if __name__ == "__main__":
    f19 = int(D.datetime(2019, 7, 1, tzinfo=D.timezone.utc).timestamp() * 1000); f20 = int(D.datetime(2019, 11, 1, tzinfo=D.timezone.utc).timestamp() * 1000); mesi = [f"{y}-{m:02d}" for y in range(2017, 2027) for m in range(1, 13) if (y, m) >= (2017, 12)]; V = np.full((5, (Z - A) // H), np.nan); R = []
    with T(8) as a, T(8) as b, T(6) as c, T(5) as d:
        P = [(a.submit(vision, m)) for m in mesi] + [a.submit(giorno, f"2026-12-{i:02d}") for i in range(1, 32)] + [b.submit(bitget, t) for t in range(f19, Z, 200 * H)] + [c.submit(okx, t) for t in range(f20, Z, 100 * H)] + [d.submit(coin, t) for t in range(A, Z, 300 * H)]
        for p in P:
            for n, t, v in p.result():
                i = (t - A) // H
                if 0 <= i < V.shape[1]: V[n, i] = v
    np.savez_compressed(Q / "cache/vol.npz", A=A, V=V)
    for n, x in zip(("Binance spot", "Binance perp", "Bitget perp", "OKX perp", "Coinbase"), V): k = np.flatnonzero(x > 0); print(n, len(k), iso(A + int(k[0]) * H)[:10], iso(A + int(k[-1]) * H)[:13], f"buchi {int((~(x[k[0]:k[-1] + 1] > 0)).sum())}")
