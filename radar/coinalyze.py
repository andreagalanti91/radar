"""Dati derivati di Binance e Bybit tramite Coinalyze (aggregatore con API gratuita; i server USA non raggiungono Binance/Bybit).

Chiave: variabile d'ambiente COINALYZE_API_KEY (GitHub Secret). Senza chiave il modulo non fa nulla (nessun errore).
Header di autenticazione: "api_key". Simboli: Binance BTCUSDT_PERP.A, Bybit BTCUSDT.6, OKX BTCUSDT_PERP.3.
Salva ogni giro (orario) in data/cz_daily.csv: per giorno e exchange funding (somma dei 3 pagamenti, frazione), open interest
in USD (chiusura), volume e volume in acquisto a mercato (base asset) → flusso = (2·bv − v)/v, liquidazioni long/short in USD;
e in data/cz_funding_8h.csv i pagamenti di funding Binance BTC ed ETH (time = ora del pagamento 00/08/16 UTC, colonne BTC, ETH),
usati da data.fetch_funding come prima fonte per i giorni non ancora nell'archivio mensile.
Convenzione verificata sui 93 pagamenti BTC di ottobre 2026 (errore massimo 1e-20 contro l'archivio ufficiale): il valore
orario di Coinalyze nelle ore P..P+7 è il tasso GIÀ PAGATO al pagamento P (00, 08 o 16 UTC), non la previsione del successivo.
Le unità di Coinalyze per il funding sono in percentuale: qui si dividono per 100.
"""
from __future__ import annotations

import os
import time

import pandas as pd
import requests

from .data import DATA_DIR

BASE = "https://api.coinalyze.net/v1"
SYMBOLS = {"binance": "BTCUSDT_PERP.A", "bybit": "BTCUSDT.6", "okx": "BTCUSDT_PERP.3"}
FUND_SYMBOLS = {"BTC": "BTCUSDT_PERP.A", "ETH": "ETHUSDT_PERP.A"}   # funding Binance per asset
DAILY = DATA_DIR / "cz_daily.csv"
FUND_8H = DATA_DIR / "cz_funding_8h.csv"
DAYS = 30


def _key() -> str | None:
    k = os.environ.get("COINALYZE_API_KEY", "").strip()
    return k or None


def _get(path: str, params: dict, key: str) -> list:
    for i in range(3):
        r = requests.get(f"{BASE}/{path}", params=params, headers={"api_key": key}, timeout=25)
        if r.status_code == 429:                       # limite di richieste: attesa breve e nuovo tentativo
            time.sleep(float(r.headers.get("Retry-After", 5)) + 1)
            continue
        r.raise_for_status()
        return r.json()
    return []


def _hist(rows: list) -> dict[str, pd.DataFrame]:
    inv = {v: k for k, v in SYMBOLS.items()}
    out = {}
    for x in rows or []:
        ex = inv.get(x.get("symbol"))
        h = pd.DataFrame(x.get("history") or [])
        if ex and len(h):
            h["t"] = pd.to_datetime(h["t"], unit="s")
            out[ex] = h.set_index("t").sort_index()
    return out


def fetch(key: str, days: int = DAYS, now: pd.Timestamp | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    now = now or pd.Timestamp.now('UTC').tz_localize(None)
    to, fr = int(now.timestamp()), int((now - pd.Timedelta(days=days)).timestamp())
    syms = ",".join(SYMBOLS.values())
    base = {"symbols": syms, "from": fr, "to": to}
    ohl = _hist(_get("ohlcv-history", {**base, "interval": "daily"}, key))
    oi = _hist(_get("open-interest-history", {**base, "interval": "daily", "convert_to_usd": "true"}, key))
    lq = _hist(_get("liquidation-history", {**base, "interval": "daily", "convert_to_usd": "true"}, key))
    f1 = _hist(_get("funding-rate-history", {**base, "interval": "1hour"}, key))
    rows = []
    for ex in SYMBOLS:
        idx = sorted(set().union(*(d[ex].index for d in (ohl, oi, lq) if ex in d)))
        for t in idx:
            o = ohl.get(ex, pd.DataFrame()).reindex([t]).iloc[0] if ex in ohl else None
            v, bv = (float(o["v"]), float(o["bv"])) if o is not None and pd.notna(o.get("v")) else (None, None)
            fr_day = None
            if ex in f1:   # pagamenti: tasso in vigore all'ultima ora prima delle 08, 16 e 24 UTC del giorno
                h = f1[ex]["c"]
                pays = [t + pd.Timedelta(hours=x) for x in (7, 15, 23)]
                got = [h.get(p) for p in pays]
                if all(g is not None and pd.notna(g) for g in got):
                    fr_day = sum(got) / 100
            rows.append({"date": t.date(), "exchange": ex, "funding": fr_day,
                         "oi_usd": float(oi[ex].loc[t, "c"]) if ex in oi and t in oi[ex].index else None,
                         "vol": v, "buy_vol": bv, "flow": (2 * bv - v) / v if v else None,
                         "liq_long_usd": float(lq[ex].loc[t, "l"]) if ex in lq and t in lq[ex].index else None,
                         "liq_short_usd": float(lq[ex].loc[t, "s"]) if ex in lq and t in lq[ex].index else None})
    daily = pd.DataFrame(rows)
    return daily, payments(key, fr, to)


def oi_hourly(days: int = 4, now: pd.Timestamp | None = None, key: str | None = None) -> pd.Series | None:
    """Open interest BTC di Binance in $ alla chiusura di ogni ora (dato di Binance, tramite Coinalyze). None senza chiave o dati.
    Copre le ore di oggi, che l'archivio pubblico di Binance pubblica solo il giorno dopo (radar/liqmap.py)."""
    key = key or _key()
    if not key:
        return None
    now = now or pd.Timestamp.now("UTC").tz_localize(None)
    rows = _get("open-interest-history", {"symbols": SYMBOLS["binance"], "interval": "1hour", "convert_to_usd": "true",
                                          "from": int((now - pd.Timedelta(days=days)).timestamp()), "to": int(now.timestamp())}, key)
    h = _hist(rows).get("binance")
    if h is None or "c" not in h:
        return None
    s = pd.to_numeric(h["c"], errors="coerce")
    s = s[(s > 0) & (s.index + pd.Timedelta(hours=1) <= now)]   # solo ore chiuse
    return s if len(s) else None


def payments(key: str, fr: int, to: int) -> pd.DataFrame:
    """Pagamenti di funding Binance BTC ed ETH (frazione) alle 00/08/16 UTC: valore della candela oraria che inizia all'ora del
    pagamento (tasso già pagato). Solo pagamenti già avvenuti."""
    inv = {v: k for k, v in FUND_SYMBOLS.items()}
    rows = _get("funding-rate-history", {"symbols": ",".join(FUND_SYMBOLS.values()), "interval": "1hour", "from": fr, "to": to}, key)
    cols = {}
    for x in rows or []:
        a = inv.get(x.get("symbol"))
        h = pd.DataFrame(x.get("history") or [])
        if a and len(h):
            h = h.assign(t=pd.to_datetime(h["t"], unit="s")).set_index("t")["c"].sort_index()
            cols[a] = h[h.index.hour.isin((0, 8, 16))] / 100
    if not cols:
        return pd.DataFrame()
    return pd.DataFrame(cols).rename_axis("time").reset_index()


def _merge(path, new: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    if new is None or not len(new):
        return pd.read_csv(path) if path.exists() else pd.DataFrame()
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=new.columns)
    out = pd.concat([old.astype({k: str for k in keys}), new.astype({k: str for k in keys})])
    out = out.drop_duplicates(keys, keep="last").sort_values(keys)
    out.to_csv(path, index=False)
    return out


def update(data_dir=None) -> dict | None:
    """Giro orario: scarica e salva; restituisce un riepilogo per il report (ultimo giorno chiuso). None senza chiave."""
    key = _key()
    if not key:
        return None
    global DAILY, FUND_8H
    if data_dir is not None:
        DAILY, FUND_8H = data_dir / "cz_daily.csv", data_dir / "cz_funding_8h.csv"
    daily, f8 = fetch(key)
    d = _merge(DAILY, daily, ["date", "exchange"])
    _merge(FUND_8H, f8, ["time"])
    if not len(d):
        return None
    d["date"] = d["date"].astype(str)
    last = sorted(d["date"].unique())[-2] if d["date"].nunique() > 1 else d["date"].max()   # ultimo giorno chiuso
    day = d[d["date"] == last].set_index("exchange")
    tot_v = pd.to_numeric(day["vol"], errors="coerce").sum()
    tot_bv = pd.to_numeric(day["buy_vol"], errors="coerce").sum()
    return {"date": last, "source": "Coinalyze (Binance, Bybit, OKX)",
            "by_exchange": {ex: {k: (None if pd.isna(r[k]) else float(r[k])) for k in
                                 ("funding", "oi_usd", "flow", "liq_long_usd", "liq_short_usd")} for ex, r in day.iterrows()},
            "flow_total": float((2 * tot_bv - tot_v) / tot_v) if tot_v else None,
            "liq_long_usd": float(pd.to_numeric(day["liq_long_usd"], errors="coerce").sum()),
            "liq_short_usd": float(pd.to_numeric(day["liq_short_usd"], errors="coerce").sum()),
            "oi_usd": float(pd.to_numeric(day["oi_usd"], errors="coerce").sum())}
