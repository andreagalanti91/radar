"""margini_w32 · congelamento dei dati aggiuntivi per H6 (PREREG.md sez. 3). Nessun rendimento calcolato qui.

BTC ed ETH (giornalieri e orari, taglio 07/12/2026) NON si riscaricano: si leggono da research/w33_verifica/dati (già
congelati e committati). Qui si scarica solo il campione fuori da quello d'origine dell'ipotesi "eccesso short":
- dati/bitstamp_btcusd_1d.csv.gz : candele giornaliere BTC/USD Bitstamp dal primo giorno disponibile al 31/12/2017, API
  pubblica https://www.bitstamp.net/api/v2/ohlc/btcusd/ (step 86400). Giorni senza candela (borsa ferma, es. 01/2015)
  riempiti con la chiusura precedente (apertura = massimo = minimo = chiusura) e contati nel log.
- dati/log.txt : fonte, date, righe, giorni riempiti, confronto delle chiusure con research/short_w2/data/
  bitstamp_1d_2014_2017.csv (la parte Bitstamp del frame lungo di W3.2).
Uso: python3 research/margini_w32/dati.py
"""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

QUI = Path(__file__).resolve().parent
D = QUI / "dati"
API = "https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=86400&limit=1000&start={}"
INIZIO, FINE = pd.Timestamp("2011-08-01"), pd.Timestamp("2017-12-31")


def main() -> None:
    D.mkdir(exist_ok=True)
    rows, t = [], int(INIZIO.timestamp())
    while t <= int(FINE.timestamp()):
        with urllib.request.urlopen(urllib.request.Request(API.format(t), headers={"User-Agent": "python-urllib"}),
                                    timeout=30) as r:
            got = json.loads(r.read().decode())["data"]["ohlc"]
        if not got:
            break
        rows += got
        t = int(got[-1]["timestamp"]) + 86400
        time.sleep(0.5)
    x = pd.DataFrame(rows)
    x.index = pd.to_datetime(x["timestamp"].astype("int64"), unit="s")
    x = x[["open", "high", "low", "close", "volume"]].astype(float)
    x = x[~x.index.duplicated(keep="last")].sort_index()
    x = x[x.index <= FINE]
    n_raw = len(x)
    full = pd.date_range(x.index[0], FINE)
    miss = full.difference(x.index)
    x = x.reindex(full)
    c = x["close"].ffill()
    for k in ("open", "high", "low", "close"):
        x[k] = x[k].fillna(c)
    x["volume"] = x["volume"].fillna(0.0)
    x.index.name = "date"
    x.to_csv(D / "bitstamp_btcusd_1d.csv.gz")
    old = pd.read_csv(QUI.parent / "short_w2" / "data" / "bitstamp_1d_2014_2017.csv", index_col=0, parse_dates=True)
    j = old.index.intersection(x.index)
    dif = float((x.loc[j, "close"] / old.loc[j, "close"] - 1).abs().max())
    log = [f"Congelamento {pd.Timestamp.now('UTC'):%Y-%m-%d %H:%M} UTC · fonte API pubblica Bitstamp (ohlc btcusd, step 86400)",
           f"bitstamp_btcusd_1d: {x.index[0].date()} → {x.index[-1].date()} · {len(x)} righe · candele scaricate {n_raw} · "
           f"giorni riempiti {len(miss)}" + (f" (primo {miss[0].date()}, ultimo {miss[-1].date()})" if len(miss) else ""),
           f"giorni riempiti dal 2013-01-01: {int((miss >= '2013-01-01').sum())} · giorni a volume zero {int((x['volume'] == 0).sum())}",
           f"confronto con short_w2/data/bitstamp_1d_2014_2017.csv: {len(j)} giorni comuni, scarto massimo delle chiusure "
           f"{100 * dif:.4f}%",
           "BTC/ETH giornalieri e orari: research/w33_verifica/dati (taglio 2026-12-07), non riscaricati"]
    (D / "log.txt").write_text("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
