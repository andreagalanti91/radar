#!/usr/bin/env python3
"""Delta volume Bybit BTCUSDT perp al minuto dall'archivio pubblico dei trade.

Fonte: https://public.bybit.com/trading/BTCUSDT/  (un file .csv.gz per giorno UTC,
dal 2020-03-25; colonne timestamp, side = lato del TAKER, size BTC, price,
foreignNotional = USDT). Pubblicazione con ritardo di 1-3 giorni.

Per ogni giorno: scarica in raw/tmp/, aggrega al minuto, scrive
raw/giorni/AAAA-MM-GG.csv.gz (piccolo) e CANCELLA il file grezzo (i grezzi
sono ~92 GB in totale, non si tengono). Ripresa: i giorni già aggregati si saltano.

Uso:
  python3 -I scarica_bybit.py                 # tutto l'archivio, 3 processi
  python3 -I scarica_bybit.py --da 2024-01-01 --a 2024-01-31
  python3 -I scarica_bybit.py --unisci        # raw/giorni/* -> bybit_1m.csv.gz

Uscita (bybit_1m.csv.gz), una riga per minuto con almeno un trade:
  t (unix s, inizio minuto UTC), close (ultimo prezzo), vol_usd, buy_usd
  (acquisti taker), delta_usd (= buy - sell = 2*buy - vol), n (numero trade).
Minuti senza trade: assenti (non inventati).
"""
import argparse
import datetime as dt
import glob
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed

import pandas as pd

BASE = "https://public.bybit.com/trading/BTCUSDT/"
QUI = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(QUI, "raw")
GIORNI = os.path.join(RAW, "giorni")
TMP = os.path.join(RAW, "tmp")
LOG = os.path.join(RAW, "log_bybit.csv")
USCITA = os.path.join(QUI, "bybit_1m.csv.gz")
COLONNE = ["t", "close", "vol_usd", "buy_usd", "delta_usd", "n"]


def elenco_giorni(html):
    """Date (AAAA-MM-GG) presenti nell'indice HTML dell'archivio."""
    return sorted(set(re.findall(r"BTCUSDT(\d{4}-\d{2}-\d{2})\.csv\.gz", html)))


def aggrega(df):
    """Trade (timestamp s, side Buy/Sell taker, price, usd) -> DataFrame al minuto."""
    df = df.sort_values("timestamp", kind="stable")
    m = (df["timestamp"] // 60).astype("int64") * 60
    usd = df["usd"].astype(float)
    buy = usd.where(df["side"] == "Buy", 0.0)
    g = pd.DataFrame({"t": m, "close": df["price"].astype(float), "vol_usd": usd,
                      "buy_usd": buy, "n": 1})
    out = g.groupby("t").agg(close=("close", "last"), vol_usd=("vol_usd", "sum"),
                             buy_usd=("buy_usd", "sum"), n=("n", "sum")).reset_index()
    out["delta_usd"] = 2 * out["buy_usd"] - out["vol_usd"]
    return out[COLONNE]


def controlli(giorno, df_trade, agg, offset_s=0):
    """Controlli di qualità: ritorna dict con esito e anomalie (non corregge nulla).
    offset_s: inizio del "giorno" del file rispetto alla mezzanotte UTC (OKX: -8 h, giorno UTC+8)."""
    t0 = int(dt.datetime.strptime(giorno, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp()) + offset_s
    fuori = int(((agg["t"] < t0) | (agg["t"] >= t0 + 86400)).sum())
    lati = set(df_trade["side"].dropna().unique()) - {"Buy", "Sell"}
    if df_trade["side"].isna().any():
        lati.add(f"vuoto:{int(df_trade['side'].isna().sum())}")
    return {"giorno": giorno, "trade": len(df_trade), "minuti": len(agg),
            "minuti_fuori_giorno": fuori, "lati_ignoti": "|".join(sorted(map(str, lati))),
            "vol_usd": round(float(agg["vol_usd"].sum())),
            "prezzo_min": float(df_trade["price"].min()) if len(df_trade) else None,
            "prezzo_max": float(df_trade["price"].max()) if len(df_trade) else None}


def leggi_trade(percorso):
    df = pd.read_csv(percorso, usecols=["timestamp", "side", "price", "foreignNotional"],
                     dtype={"side": "category"})
    return df.rename(columns={"foreignNotional": "usd"})


def scarica(url, dest, tentativi=4):
    for k in range(tentativi):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(dest + ".part", "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            os.replace(dest + ".part", dest)
            return
        except Exception as e:  # rete instabile: riprova con attesa crescente
            if k == tentativi - 1:
                raise
            print(f"  riprovo {url}: {e}", file=sys.stderr)
            time.sleep(5 * (k + 1))


def lavora(giorno):
    """Un giorno: scarica, aggrega, salva, cancella il grezzo. Ritorna i controlli."""
    dest_g = os.path.join(GIORNI, giorno + ".csv.gz")
    if os.path.exists(dest_g):
        return None
    grezzo = os.path.join(TMP, f"BTCUSDT{giorno}.csv.gz")
    t = time.time()
    scarica(f"{BASE}BTCUSDT{giorno}.csv.gz", grezzo)
    mb = os.path.getsize(grezzo) / 1e6
    df = leggi_trade(grezzo)
    agg = aggrega(df)
    q = controlli(giorno, df, agg)
    agg = agg.round({"vol_usd": 0, "buy_usd": 0, "delta_usd": 0})
    agg.to_csv(dest_g + ".part", index=False, compression="gzip")
    os.replace(dest_g + ".part", dest_g)
    os.remove(grezzo)
    q["mb_grezzo"] = round(mb, 1)
    q["secondi"] = round(time.time() - t, 1)
    return q


def unisci():
    file = sorted(glob.glob(os.path.join(GIORNI, "*.csv.gz")))
    if not file:
        print("nessun giorno aggregato")
        return
    df = pd.concat([pd.read_csv(f) for f in file], ignore_index=True)
    # un trade a cavallo della mezzanotte può finire nel file del giorno dopo: si somma
    df = df.sort_values("t", kind="stable").groupby("t").agg(
        close=("close", "last"), vol_usd=("vol_usd", "sum"), buy_usd=("buy_usd", "sum"),
        delta_usd=("delta_usd", "sum"), n=("n", "sum")).reset_index()
    for c in ("vol_usd", "buy_usd", "delta_usd", "n"):
        df[c] = df[c].round().astype("int64")
    df[COLONNE].to_csv(USCITA, index=False, compression="gzip")
    print(f"{USCITA}: {len(df)} minuti, {len(file)} giorni, "
          f"{pd.to_datetime(df.t.min(), unit='s')} -> {pd.to_datetime(df.t.max(), unit='s')}, "
          f"{os.path.getsize(USCITA)/1e6:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--da", default="2000-01-01")
    ap.add_argument("--a", default="2100-01-01")
    ap.add_argument("--processi", type=int, default=3)
    ap.add_argument("--unisci", action="store_true")
    a = ap.parse_args()
    if a.unisci:
        return unisci()
    os.makedirs(GIORNI, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    for f in glob.glob(os.path.join(TMP, "*")):  # residui di un giro interrotto
        os.remove(f)
    with urllib.request.urlopen(BASE, timeout=60) as r:
        giorni = [g for g in elenco_giorni(r.read().decode()) if a.da <= g <= a.a]
    da_fare = [g for g in giorni if not os.path.exists(os.path.join(GIORNI, g + ".csv.gz"))]
    print(f"archivio: {len(giorni)} giorni nel periodo, da fare {len(da_fare)}", flush=True)
    nuovo_log = not os.path.exists(LOG)
    with open(LOG, "a") as flog, ProcessPoolExecutor(a.processi) as ex:
        campi = ["giorno", "trade", "minuti", "minuti_fuori_giorno", "lati_ignoti", "vol_usd",
                 "prezzo_min", "prezzo_max", "mb_grezzo", "secondi", "errore"]
        if nuovo_log:
            flog.write(",".join(campi) + "\n")
        fut = {ex.submit(lavora, g): g for g in da_fare}
        for i, f in enumerate(as_completed(fut), 1):
            g = fut[f]
            try:
                q = f.result()
                if q is None:
                    continue
                q["errore"] = ""
                avviso = ""
                if q["minuti"] < 1380 and g != giorni[0]:
                    avviso = f"  ATTENZIONE: solo {q['minuti']} minuti con trade"
                if q["minuti_fuori_giorno"] or q["lati_ignoti"]:
                    avviso += f"  ATTENZIONE: fuori giorno {q['minuti_fuori_giorno']}, lati {q['lati_ignoti']}"
                print(f"[{i}/{len(da_fare)}] {g} {q['mb_grezzo']} MB {q['trade']} trade "
                      f"{q['minuti']} min {q['secondi']} s{avviso}", flush=True)
            except Exception as e:
                q = {"giorno": g, "errore": f"{type(e).__name__}: {e}"[:200].replace(",", ";")}
                print(f"[{i}/{len(da_fare)}] {g} ERRORE {q['errore']}", flush=True)
            flog.write(",".join(str(q.get(c, "")) for c in campi) + "\n")
            flog.flush()


if __name__ == "__main__":
    main()
