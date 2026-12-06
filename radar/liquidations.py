"""Raccolta delle liquidazioni reali di BTC (OKX, perpetual USDT) da oggi in avanti.

Lo storico delle liquidazioni non è disponibile gratis: lo costruiamo noi. Ogni ora si scaricano le
liquidazioni recenti e si aggiungono a data/liquidations.csv senza doppioni. Fra qualche mese ci saranno
dati reali per testare segnali basati sulle liquidazioni (oggi usiamo solo un sostituto).
"""
from __future__ import annotations

import pandas as pd
import requests

from .data import DATA_DIR

URL = "https://www.okx.com/api/v5/public/liquidation-orders"
CT_VAL = 0.01  # BTC per contratto BTC-USDT-SWAP


COLS = ["time", "liquidated", "btc", "price", "usd"]


def _da_eventi(ev_dir) -> pd.DataFrame:
    """Righe OKX già paginate da liqsources in data/liq_events/YYYY-MM.csv, nel formato di liquidations.csv."""
    parts = []
    for f in sorted(ev_dir.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].csv")):
        try:
            e = pd.read_csv(f)
        except Exception as ex:  # noqa: BLE001
            print(f"[liquidazioni] {f.name} non letto: {type(ex).__name__}")
            continue
        e = e[e["exchange"] == "okx"]
        if len(e):
            parts.append(pd.DataFrame({"time": pd.to_datetime(pd.to_numeric(e["ts"]), unit="ms"), "liquidated": e["side"],
                                       "btc": pd.to_numeric(e["btc"]), "price": pd.to_numeric(e["price"])}))
    return pd.concat(parts) if parts else pd.DataFrame(columns=COLS[:4])


def _unisci(frames) -> pd.DataFrame:
    """Unione senza doppioni: stessa ora al millisecondo, lato, prezzo e quantità (btc a 8 decimali) = stesso evento."""
    df = pd.concat([f[COLS[:4]] for f in frames if len(f)], ignore_index=True)
    df["time"] = pd.to_datetime(df["time"].astype(str), format="mixed")
    df["btc"] = pd.to_numeric(df["btc"]).round(8)
    df["price"] = pd.to_numeric(df["price"])
    df = df.drop_duplicates(subset=COLS[:4]).sort_values(["time", "price", "btc"], kind="mergesort").reset_index(drop=True)
    df["usd"] = (df["btc"] * df["price"]).round(2)
    return df[COLS]


def collect() -> int:
    """Aggiorna data/liquidations.csv con TUTTE le liquidazioni OKX raccolte.

    Fino al 06/12/2026 qui si scaricava una sola pagina da 100 eventi per giro: nelle ore attive il file perdeva
    la maggior parte degli eventi (~26% dei dollari rispetto a liq_events). Ora si uniscono: file esistente
    (storico dal 30/10) + eventi OKX paginati da liqsources + l'ultima pagina REST (riserva se liqsources fallisce)."""
    try:  # altre fonti (Gate, Deribit, Kraken, dYdX, Lighter, OKX paginato) in data/liq_events/
        from . import liqsources
        liqsources.collect()
    except Exception as e:
        print(f"[liq-fonti] {type(e).__name__}")
    frames = []
    try:
        r = requests.get(URL, params={"instType": "SWAP", "uly": "BTC-USDT", "state": "filled", "limit": 100}, timeout=20)
        r.raise_for_status()
        det = (r.json().get("data") or [{}])[0].get("details", [])
        if det:
            df = pd.DataFrame(det)
            frames.append(pd.DataFrame({"time": pd.to_datetime(pd.to_numeric(df["ts"]), unit="ms"), "liquidated": df["posSide"],
                                        "btc": pd.to_numeric(df["sz"]) * CT_VAL, "price": pd.to_numeric(df["bkPx"])}))
    except Exception as e:
        print(f"[liquidazioni] {type(e).__name__}")
    frames.append(_da_eventi(DATA_DIR / "liq_events"))
    path = DATA_DIR / "liquidations.csv"
    if path.exists():
        frames.insert(0, pd.read_csv(path))
    if not any(len(f) for f in frames):
        return 0
    out = _unisci(frames)
    tmp = path.with_suffix(".csv.tmp")
    out.to_csv(tmp, index=False)
    tmp.replace(path)
    return len(out)
