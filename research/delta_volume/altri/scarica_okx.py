#!/usr/bin/env python3
"""Delta volume OKX BTC-USDT-SWAP al minuto dall'archivio pubblico dei trade.

Fonte: archivio pubblico OKX (pagina "Historical data", nessun login), file giornalieri
  https://static.okx.com/cdn/okex/traderecords/trades/daily/AAAAMMGG/BTC-USDT-SWAP-trades-AAAA-MM-GG.zip
elencati anche dall'endpoint pubblico /api/v5/public/market-data-history (module=1).
Primo giorno disponibile: 2021-10-01. ATTENZIONE: il "giorno" del file è in UTC+8
(file AAAA-MM-GG = dalle 16:00 UTC del giorno prima alle 16:00 UTC). Pubblicazione ~07 UTC del giorno dopo.
Colonne: instrument_name, trade_id, side (lato del TAKER), price, size (CONTRATTI:
1 contratto = 0.01 BTC, ctVal da /public/instruments), created_time (ms).

Stessa logica e stesse colonne di scarica_bybit.py (raw/okx_giorni/, ripresa, grezzi cancellati).
  python3 -I scarica_okx.py [--da AAAA-MM-GG] [--a AAAA-MM-GG] [--processi N]
  python3 -I scarica_okx.py --unisci          # -> okx_1m.csv.gz
"""
import argparse
import datetime as dt
import glob
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed

import pandas as pd

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
from scarica_bybit import COLONNE, aggrega, controlli, scarica  # noqa: E402

URL = "https://static.okx.com/cdn/okex/traderecords/trades/daily/{d8}/BTC-USDT-SWAP-trades-{d}.zip"
CT_VAL_BTC = 0.01
OFFSET_S = -8 * 3600  # i file giornalieri OKX coprono 00:00-24:00 UTC+8 (16:00 UTC del giorno prima)
PRIMO = "2021-10-01"
RAW = os.path.join(QUI, "raw")
GIORNI = os.path.join(RAW, "okx_giorni")
TMP = os.path.join(RAW, "okx_tmp")
LOG = os.path.join(RAW, "log_okx.csv")
USCITA = os.path.join(QUI, "okx_1m.csv.gz")


def leggi_trade_okx(fileobj):
    """CSV OKX -> (DataFrame timestamp s, side Buy/Sell, price, usd; doppio).

    Formati visti: dal 2021-10 al 2021-11 circa ogni trade compare DUE volte (stesso trade_id, una riga
    BUY e una SELL): il lato del taker non è ricavabile -> doppio=True, una riga per trade_id, side vuoto.
    Fino al 2022-06 circa i lati sono maiuscoli (BUY/SELL), poi minuscoli; si normalizza."""
    parti = []
    for c in pd.read_csv(fileobj, usecols=["trade_id", "side", "price", "size", "created_time"],
                         chunksize=5_000_000):
        parti.append(pd.DataFrame({
            "trade_id": c["trade_id"],
            "timestamp": c["created_time"] / 1000.0,
            "side": c["side"].astype(str).str.strip().str.lower().map({"buy": "Buy", "sell": "Sell"}),
            "price": c["price"].astype(float),
            "usd": c["price"].astype(float) * c["size"].astype(float) * CT_VAL_BTC}))
    df = pd.concat(parti, ignore_index=True)
    doppio = df["trade_id"].duplicated().mean() > 0.3
    if doppio:
        df = df.drop_duplicates("trade_id").copy()
        df["side"] = None
    return df.drop(columns="trade_id"), doppio


def lavora(giorno):
    dest_g = os.path.join(GIORNI, giorno + ".csv.gz")
    if os.path.exists(dest_g):
        return None
    grezzo = os.path.join(TMP, f"okx-{giorno}.zip")
    t = time.time()
    try:
        scarica(URL.format(d8=giorno.replace("-", ""), d=giorno), grezzo)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"giorno": giorno, "errore": "assente (404)"}
        raise
    mb = os.path.getsize(grezzo) / 1e6
    with zipfile.ZipFile(grezzo) as z:
        nomi = [n for n in z.namelist() if n.endswith(".csv")]
        with z.open(nomi[0]) as f:
            df, doppio = leggi_trade_okx(f)
    agg = aggrega(df)
    q = controlli(giorno, df, agg, offset_s=OFFSET_S)
    if doppio:  # lato del taker non disponibile: niente buy/delta (non si inventano)
        agg["buy_usd"] = float("nan")
        agg["delta_usd"] = float("nan")
        q["lati_ignoti"] = "doppio:lato_taker_assente"
    agg = agg.round({"vol_usd": 0, "buy_usd": 0, "delta_usd": 0})
    agg.to_csv(dest_g + ".part", index=False, compression="gzip")
    os.replace(dest_g + ".part", dest_g)
    os.remove(grezzo)
    q["mb_grezzo"] = round(mb, 1)
    q["secondi"] = round(time.time() - t, 1)
    return q


def unisci():
    file = sorted(glob.glob(os.path.join(GIORNI, "*.csv.gz")))
    df = pd.concat([pd.read_csv(f) for f in file], ignore_index=True)
    df = df.sort_values("t", kind="stable")
    g = df.groupby("t")
    df = pd.concat([g["close"].last(), g[["vol_usd", "n"]].sum(),
                    g[["buy_usd", "delta_usd"]].sum(min_count=1)], axis=1).reset_index()
    for c in ("vol_usd", "n"):
        df[c] = df[c].round().astype("int64")
    for c in ("buy_usd", "delta_usd"):  # vuoti dove il file non dà il lato del taker
        df[c] = df[c].round().astype("Int64")
    df[COLONNE].to_csv(USCITA, index=False, compression="gzip")
    print(f"{USCITA}: {len(df)} minuti, {len(file)} giorni, "
          f"{pd.to_datetime(df.t.min(), unit='s')} -> {pd.to_datetime(df.t.max(), unit='s')}, "
          f"{os.path.getsize(USCITA)/1e6:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ieri = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
    ap.add_argument("--da", default=PRIMO)
    ap.add_argument("--a", default=ieri)
    ap.add_argument("--processi", type=int, default=2)
    ap.add_argument("--unisci", action="store_true")
    a = ap.parse_args()
    if a.unisci:
        return unisci()
    os.makedirs(GIORNI, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    for f in glob.glob(os.path.join(TMP, "*")):
        os.remove(f)
    giorni = [d.strftime("%Y-%m-%d") for d in pd.date_range(max(a.da, PRIMO), a.a, freq="D")]
    da_fare = [g for g in giorni if not os.path.exists(os.path.join(GIORNI, g + ".csv.gz"))]
    print(f"giorni nel periodo {len(giorni)}, da fare {len(da_fare)}", flush=True)
    campi = ["giorno", "trade", "minuti", "minuti_fuori_giorno", "lati_ignoti", "vol_usd",
             "prezzo_min", "prezzo_max", "mb_grezzo", "secondi", "errore"]
    nuovo_log = not os.path.exists(LOG)
    with open(LOG, "a") as flog, ProcessPoolExecutor(a.processi) as ex:
        if nuovo_log:
            flog.write(",".join(campi) + "\n")
        fut = {ex.submit(lavora, g): g for g in da_fare}
        for i, f in enumerate(as_completed(fut), 1):
            g = fut[f]
            try:
                q = f.result()
                if q is None:
                    continue
                q.setdefault("errore", "")
                avviso = ""
                if q.get("minuti", 1440) < 1380:
                    avviso = f"  ATTENZIONE: solo {q['minuti']} minuti con trade"
                if q.get("minuti_fuori_giorno") or q.get("lati_ignoti"):
                    avviso += f"  ATTENZIONE: fuori giorno {q['minuti_fuori_giorno']}, lati {q['lati_ignoti']}"
                print(f"[{i}/{len(da_fare)}] {g} {q.get('mb_grezzo')} MB {q.get('trade')} trade "
                      f"{q.get('minuti')} min {q.get('secondi')} s {q['errore']}{avviso}", flush=True)
            except Exception as e:
                q = {"giorno": g, "errore": f"{type(e).__name__}: {e}"[:200].replace(",", ";")}
                print(f"[{i}/{len(da_fare)}] {g} ERRORE {q['errore']}", flush=True)
            flog.write(",".join(str(q.get(c, "")) for c in campi) + "\n")
            flog.flush()


if __name__ == "__main__":
    main()
