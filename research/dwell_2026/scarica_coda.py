"""BTC al minuto dal 23/12 al 31/12/2026 (giorni chiusi UTC) dall'archivio pubblico Binance -> cache/btc_coda.npy"""
import numpy as np, requests, datetime as D; from pathlib import Path
a = int(D.datetime(2026, 12, 23, tzinfo=D.timezone.utc).timestamp() * 1000); b = int(D.datetime(2027, 1, 1, tzinfo=D.timezone.utc).timestamp() * 1000); o = []
while a < b:
    k = requests.get("https://data-api.binance.vision/api/v3/klines", params=dict(symbol="BTCUSDT", interval="1m", startTime=a, endTime=b - 1, limit=1000), timeout=20).json(); o += [[x[0] // 60000, *map(float, (x[1], x[2], x[3], x[4], x[7], x[10]))] for x in k]; a = k[-1][0] + 60000
np.save(Path(__file__).parent / "cache/btc_coda.npy", np.array(o)); print(len(o), "minuti su", 9 * 1440)
