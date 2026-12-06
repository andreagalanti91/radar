"""Rigenera i dati di prova di tests/test_solo_binance.py (serve la cartella research/delta_volume/ completa, non nel repo).

- perp_*.zip / spot_*.zip: zip giornalieri originali di data.binance.vision (perp 02-05/12/2026, spot 03-04/12/2026),
  copiati da research/delta_volume/dati/raw/;
- BTCUSDT2026-12-03.csv.gz (formato Bybit) e BTC-USDT-SWAP-trades-*.zip (formato OKX): trade SINTETICI ricostruiti dagli
  aggregati al minuto di research/delta_volume/altri/{bybit,okx}_1m.csv.gz (un acquisto e una vendita taker per minuto, stessi
  volume, delta e close), solo per i minuti degli eventi ±2 e qualche minuto lontano; il file Bybit del 04/12 manca apposta;
- attesi_studio.csv: righe VENDITA del 03-04/12/2026 di research/delta_volume/risultati/eventi.csv;
- attesi_sedi.csv: delta Bybit/OKX al minuto degli eventi dagli aggregati dello studio.
Uso: python3 -I tests/dati_solo_binance/crea_dati.py
"""
import gzip
import io
import shutil
import zipfile
from pathlib import Path

import pandas as pd

QUI = Path(__file__).resolve().parent
R = QUI.parents[1] / "research" / "delta_volume"
GIORNI = ("2026-12-03", "2026-12-04")

for d in ("2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05"):
    shutil.copy(R / "dati" / "raw" / "perp" / f"BTCUSDT-1m-{d}.zip", QUI / f"perp_BTCUSDT-1m-{d}.zip")
for d in GIORNI:
    shutil.copy(R / "dati" / "raw" / "spot" / f"BTCUSDT-1m-{d}.zip", QUI / f"spot_BTCUSDT-1m-{d}.zip")

ev = pd.read_csv(R / "risultati" / "eventi.csv")
ev = ev[(ev.tipo == "VENDITA") & ev.t.str[:10].isin(GIORNI)]
ev.to_csv(QUI / "attesi_studio.csv", index=False)
minuti = sorted(set(int(pd.Timestamp(t, tz="UTC").timestamp()) for t in ev.t))
vicini = sorted(set(m + 60 * k for m in minuti for k in range(-2, 3)))
lontani = [int(pd.Timestamp(x, tz="UTC").timestamp()) for x in ("2026-12-02 16:30", "2026-12-03 00:05", "2026-12-03 15:00",
                                                                     "2026-12-04 15:30", "2026-12-04 23:58")]
scelti = sorted(set(vicini + lontani))

by = pd.read_csv(R / "altri" / "bybit_1m.csv.gz")
ok = pd.read_csv(R / "altri" / "okx_1m.csv.gz")
by = by[by.t.isin(scelti)]
ok = ok[ok.t.isin(scelti)]


def trade(df):
    out = []
    for r in df.itertuples():
        sell = r.vol_usd - r.buy_usd
        if r.buy_usd > 0:
            out.append((r.t + 10.5, "Buy", r.close, float(r.buy_usd)))
        if sell > 0:
            out.append((r.t + 50.25, "Sell", r.close, float(sell)))
    return out


righe = ["timestamp,symbol,side,size,price,tickDirection,trdMatchID,grossValue,homeNotional,foreignNotional,RPI"]
for ts, lato, p, usd in trade(by[by.t < int(pd.Timestamp("2026-12-04", tz="UTC").timestamp())]):
    righe.append(f"{ts:.3f},BTCUSDT,{lato},{usd / p:.6f},{p:.2f},ZeroPlusTick,x,{usd * 1e8:.6e},{usd / p:.6f},{usd!r},0")
(QUI / "BTCUSDT2026-12-03.csv.gz").write_bytes(gzip.compress(("\n".join(righe) + "\n").encode(), mtime=0))

ok = ok.assign(file=pd.to_datetime(ok.t + 8 * 3600, unit="s").dt.strftime("%Y-%m-%d"))
for f, g in ok.groupby("file"):
    righe = ["instrument_name,trade_id,side,price,size,created_time,source"]
    for k, (ts, lato, p, usd) in enumerate(trade(g)):
        righe.append(f"BTC-USDT-SWAP,{k},{lato.lower()},{p},{usd / (p * 0.01)!r},{int(ts * 1000)},0")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"BTC-USDT-SWAP-trades-{f}.csv", "\r\n".join(righe) + "\r\n")
    (QUI / f"BTC-USDT-SWAP-trades-{f}.zip").write_bytes(buf.getvalue())

ts_ev = pd.DataFrame({"t": minuti})
att = ts_ev.merge(by[["t", "delta_usd"]].rename(columns={"delta_usd": "bybit"}), on="t", how="left") \
           .merge(ok[["t", "delta_usd"]].rename(columns={"delta_usd": "okx"}), on="t", how="left")
att["t"] = pd.to_datetime(att.t, unit="s").dt.strftime("%Y-%m-%d %H:%M")
att.to_csv(QUI / "attesi_sedi.csv", index=False)
print(att.to_string())
