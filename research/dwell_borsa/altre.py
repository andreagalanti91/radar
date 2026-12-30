"""Candele orarie di Coinbase, OKX perpetual e Binance perpetual nelle ore più violente (domanda 5) -> cache/altre.json. Le ore si scelgono su Binance spot."""
import io, json, time, zipfile, requests, numpy as np, datetime as D; from concurrent.futures import ThreadPoolExecutor; import borsa as B
Q = B.Q; H = 3600000; S = requests.Session(); zt = lambda ms: D.datetime.fromtimestamp(ms / 1000, D.timezone.utc)
def ore(z, g0, da="2020-01-01", n=60):
    """Una al giorno: le n ore con più escursione (massimo / minimo - 1)."""
    m = z.n // 60 * 60; Hh = z.H[:m].reshape(-1, 60).max(1); Lo = z.L[:m].reshape(-1, 60).min(1); t = g0 + np.arange(len(Hh)) * H; k = t >= D.datetime.fromisoformat(da + "T00:00+00:00").timestamp() * 1000; r = np.where(k, Hh / Lo - 1, 0); out, gg = [], set()
    for i in np.argsort(-r):
        if t[i] // 86400000 in gg: continue
        gg.add(t[i] // 86400000); out.append(int(t[i]))
        if len(out) == n: return out
def prova(f):
    for k in range(5):
        try: return f()
        except Exception as e: er = e; time.sleep(1 + k)
    return f"KO {type(er).__name__}"
def okx(t): k = S.get("https://www.okx.com/api/v5/market/history-candles", params=dict(instId="BTC-USDT-SWAP", bar="1H", before=t - 1, after=t + 1), timeout=20).json()["data"]; k = next(x for x in k if int(x[0]) == t); return [float(x) for x in k[1:5]]
def coinbase(t): k = S.get("https://api.exchange.coinbase.com/products/BTC-USD/candles", params=dict(granularity=3600, start=zt(t).isoformat(), end=zt(t).isoformat()), timeout=20).json(); k = next(x for x in k if x[0] * 1000 == t); return [float(k[i]) for i in (3, 2, 1, 4)]
def perp(t):
    r = S.get(f"https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/1h/BTCUSDT-1h-{zt(t):%Y-%m-%d}.zip", timeout=30); r.raise_for_status(); z = zipfile.ZipFile(io.BytesIO(r.content))
    for l in z.read(z.namelist()[0]).decode().splitlines():
        c = l.split(",")
        if c[0][:1].isdigit() and int(c[0]) // (1000 if len(c[0]) > 14 else 1) == t: return [float(x) for x in c[1:5]]
    raise KeyError(t)
if __name__ == "__main__":
    z = B.h.Mon("BTC"); T = ore(z, int(z.g0.value // 1_000_000)); O = {}
    for n, f, w in (("okx", okx, 4), ("coinbase", coinbase, 4), ("binance perp", perp, 6)):
        with ThreadPoolExecutor(w) as x: O[n] = dict(zip(map(str, T), x.map(lambda t: prova(lambda: f(t)), T)))
        print(n, sum(isinstance(v, list) for v in O[n].values()), "su", len(T), [v for v in O[n].values() if not isinstance(v, list)][:3], flush=True)
    json.dump(O, open(Q / "cache/altre.json", "w")); print([f"{zt(t):%d/%m/%y %H}" for t in T[:12]])
