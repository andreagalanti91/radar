"""Raccolta dati giornalieri (BTC e gli altri asset di W3.2, oggi ETH) da fonti pubbliche, con cache CSV incrementale.

Asset come parametro (ASSETS): stesse fonti e stessa costruzione per ogni asset; BTC usa i file storici (data/spot.csv, ...),
gli altri un prefisso (data/eth_spot.csv, data/eth_perp.csv, data/eth_funding.csv, data/eth_metrics.csv).

Fonti:
- Spot klines (con taker buy volume -> CVD spot): data-api.binance.vision
- Perp klines USDT-M (taker buy volume -> CVD perp): data.binance.vision (archivio)
  con fallback OKX per gli ultimi giorni non ancora archiviati (volume riscalato sul rapporto Binance/OKX di 28 giorni)
- Funding rate: archivio Binance mensile; dopo l'ultimo mese archiviato i pagamenti Binance esatti da Coinalyze (source
  "coinalyze", radar/coinalyze.py), poi il funding Binance ricostruito dall'indice di premio
  (archivio giornaliero, formula pubblica; source "premio") e OKX solo per i pagamenti senza file di premio (source "okx")
- Metrics (open interest, long/short ratio, taker ratio, 5m -> giornaliero): archivio Binance
- Fear & Greed index: alternative.me
"""
from __future__ import annotations

import io
import math
import os
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SYMBOL = "BTCUSDT"
OKX_INST = "BTC-USDT-SWAP"
# asset di W3.2: simbolo Binance (spot e perp USDT-M), contratto OKX per i giorni non ancora archiviati, prefisso dei file in data/
ASSETS = {"BTC": {"symbol": SYMBOL, "okx": OKX_INST, "prefix": ""},
          "ETH": {"symbol": "ETHUSDT", "okx": "ETH-USDT-SWAP", "prefix": "eth_"}}


def write_atomic(path, text: str) -> None:
    """Scrive `text` in un file provvisorio accanto a `path` e lo sostituisce in un colpo solo (os.replace): se il processo è
    fermato a metà (errore, limite di tempo del workflow) resta la versione precedente intera, mai un file troncato. Per
    data/state.json (marcatori degli avvisi inviati) e data/journal.json."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def cache_name(name: str, asset: str = "BTC") -> str:
    """Nome del file di cache (senza .csv) di una fonte per l'asset: BTC "spot", ETH "eth_spot"."""
    return ASSETS[asset]["prefix"] + name
START = date(2019, 9, 1)  # nascita del perp USDT-M Binance
METRICS_START = date(2021, 12, 1)
ARCHIVE = "https://data.binance.vision/data/futures/um"
KLINE_COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
              "quote_volume", "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"]

_session = requests.Session()


def _get(url: str, params: dict | None = None, retries: int = 4) -> requests.Response | None:
    for i in range(retries):
        try:
            r = _session.get(url, params=params, timeout=30)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i == retries - 1:
                raise
            time.sleep(2 ** (i + 1))
    return None


def _zip_csv(url: str, header_hint: str | None = None) -> pd.DataFrame | None:
    r = _get(url)
    if r is None:
        return None
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        raw = z.read(z.namelist()[0]).decode()
    first = raw.split("\n", 1)[0]
    has_header = header_hint is not None and header_hint in first
    return pd.read_csv(io.StringIO(raw), header=0 if has_header else None)


def _months(start: date, end: date):
    d = date(start.year, start.month, 1)
    while d <= end:
        yield d
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def _days(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def _months_end(m: date) -> date:
    return date(m.year + (m.month == 12), m.month % 12 + 1, 1) - timedelta(days=1)


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _klines_to_daily(df: pd.DataFrame) -> pd.DataFrame:
    df = df.iloc[:, :12].copy()
    df.columns = KLINE_COLS
    df = df[pd.to_numeric(df["open_time"], errors="coerce").notna()]
    ot = pd.to_numeric(df["open_time"]).astype("int64")
    # alcuni file recenti dello spot sono in microsecondi
    ot = ot.where(ot < 10**14, ot // 1000)
    df["date"] = pd.to_datetime(ot, unit="ms").dt.normalize()
    for c in ["open", "high", "low", "close", "volume", "quote_volume", "taker_buy_volume"]:
        df[c] = pd.to_numeric(df[c])
    return df.set_index("date")[["open", "high", "low", "close", "volume", "quote_volume", "taker_buy_volume"]]


def _merge_cache(name: str, new: pd.DataFrame) -> pd.DataFrame:
    path = DATA_DIR / f"{name}.csv"
    if path.exists():
        old = pd.read_csv(path, index_col=0, parse_dates=True)
        new = pd.concat([old, new])
    new = new[~new.index.duplicated(keep="last")].sort_index()
    DATA_DIR.mkdir(exist_ok=True)
    new.to_csv(path)
    return new


def _cache_last(name: str) -> date | None:
    path = DATA_DIR / f"{name}.csv"
    if not path.exists():
        return None
    idx = pd.read_csv(path, index_col=0, parse_dates=True, usecols=[0]).index
    return idx.max().date() if len(idx) else None


# ---------------------------------------------------------------- spot
def fetch_spot(asset: str = "BTC") -> pd.DataFrame:
    sym = ASSETS[asset]["symbol"]
    rows, start_ms = [], int(datetime(START.year, START.month, START.day, tzinfo=timezone.utc).timestamp() * 1000)
    while True:
        r = _get("https://data-api.binance.vision/api/v3/klines",
                 {"symbol": sym, "interval": "1d", "startTime": start_ms, "limit": 1000})
        batch = r.json()
        if not batch:
            break
        rows += batch
        start_ms = batch[-1][0] + 86_400_000
        if len(batch) < 1000:
            break
    df = _klines_to_daily(pd.DataFrame(rows))
    df = df[df.index.date < _today()]  # solo candele chiuse
    return _merge_cache(cache_name("spot", asset), df)


def fetch_spot_1h() -> pd.DataFrame:
    """Candele orarie spot (solo OHLC) dal 2022-02: il backtest le usa per ordinare TP1 e stop a pareggio."""
    last = _cache_last("spot_1h")
    start = datetime.combine(last, datetime.min.time(), tzinfo=timezone.utc) if last else datetime(2022, 2, 1, tzinfo=timezone.utc)
    rows, start_ms = [], int(start.timestamp() * 1000)
    while True:
        r = _get("https://data-api.binance.vision/api/v3/klines",
                 {"symbol": SYMBOL, "interval": "1h", "startTime": start_ms, "limit": 1000})
        batch = r.json()
        if not batch:
            break
        rows += batch
        start_ms = batch[-1][0] + 3_600_000
        if len(batch) < 1000:
            break
    d = pd.DataFrame(rows).iloc[:, :5]
    d.columns = ["t", "open", "high", "low", "close"]
    d["t"] = pd.to_datetime(pd.to_numeric(d["t"]), unit="ms")
    d = d.set_index("t").astype(float)
    d = d[d.index.normalize().date < _today()]  # solo giorni chiusi
    return _merge_cache("spot_1h", d)


# ---------------------------------------------------------------- perp
def _okx_perp_daily(asset: str = "BTC") -> pd.DataFrame:
    r = _get("https://www.okx.com/api/v5/market/history-candles",
             {"instId": ASSETS[asset]["okx"], "bar": "1Dutc", "limit": 100})
    d = pd.DataFrame(r.json()["data"]).iloc[:, :8]
    d.columns = ["ts", "open", "high", "low", "close", "vol", "volCcy", "volQuote"]
    d["date"] = pd.to_datetime(pd.to_numeric(d["ts"]), unit="ms").dt.normalize()
    out = d.set_index("date").astype(float)
    out = out.rename(columns={"volCcy": "volume", "volQuote": "quote_volume"})
    return out[["open", "high", "low", "close", "volume", "quote_volume"]].sort_index()


RATIO_DAYS, RATIO_MIN = 28, 10


def okx_volume_ratio(binance: pd.DataFrame, okx: pd.DataFrame, days: int = RATIO_DAYS) -> float | None:
    """Mediana di volume Binance / volume OKX sugli ultimi `days` giorni presenti in entrambe le fonti (solo righe Binance).
    None con meno di RATIO_MIN giorni in comune o rapporto non valido: in quel caso il volume OKX resta com'è."""
    b = binance
    if "source" in b:
        b = b[b["source"].fillna("binance") == "binance"]
    j = pd.concat([b["volume"].rename("b"), okx["volume"].rename("o")], axis=1, sort=True).dropna()
    j = j[(j["b"] > 0) & (j["o"] > 0)].tail(days)
    if len(j) < RATIO_MIN:
        return None
    r = float((j["b"] / j["o"]).median())
    return r if 0 < r < 100 else None


def fetch_perp(asset: str = "BTC") -> pd.DataFrame:
    sym, name = ASSETS[asset]["symbol"], cache_name("perp", asset)
    last = _cache_last(name)
    today = _today()
    start = (last - timedelta(days=10)) if last else START  # riprova gli ultimi giorni: l'archivio può avere buchi
    frames = []
    this_month = date(today.year, today.month, 1)
    months = [m for m in _months(start, today) if m < this_month]
    days = list(_days(max(start, this_month), today - timedelta(days=1)))
    with ThreadPoolExecutor(8) as ex:
        for m, df in zip(months, ex.map(lambda m: _zip_csv(f"{ARCHIVE}/monthly/klines/{sym}/1d/{sym}-1d-{m:%Y-%m}.zip", "open_time"), months)):
            if df is not None:
                frames.append(_klines_to_daily(df))
            elif m >= START:  # mese appena chiuso non ancora archiviato: usa i file giornalieri
                days += [d for d in _days(max(m, start), min(_months_end(m), today - timedelta(days=1)))]
    with ThreadPoolExecutor(8) as ex:
        for df in ex.map(lambda d: _zip_csv(f"{ARCHIVE}/daily/klines/{sym}/1d/{sym}-1d-{d:%Y-%m-%d}.zip", "open_time"), days):
            if df is not None:
                frames.append(_klines_to_daily(df))
    new = pd.concat(frames) if frames else pd.DataFrame()
    if len(new):
        new["source"] = "binance"
    out = _merge_cache(name, new) if len(new) else pd.read_csv(DATA_DIR / f"{name}.csv", index_col=0, parse_dates=True)
    if "source" in out:  # le righe OKX sono provvisorie: ricalcola sempre quali mancano dall'archivio Binance
        out = out[out["source"].fillna("binance") == "binance"]
    # riempi gli ultimi giorni non ancora archiviati con OKX (taker buy stimato dopo, dalle metrics)
    have = set(out.index.date)
    missing = [d for d in _days(today - timedelta(days=60), today - timedelta(days=1)) if d not in have]
    if missing:
        okx_all = _okx_perp_daily(asset)
        ratio = okx_volume_ratio(out, okx_all)
        okx = okx_all[okx_all.index.isin(pd.to_datetime(missing))].copy()
        if len(okx):
            # volume OKX ≈ 0,5–0,6× Binance: senza correzione i giorni provvisori pesano meno nel flusso a 14 giorni
            # (research/dati_provvisori). Riscalato con la mediana Binance/OKX dei 28 giorni precedenti con entrambe le fonti.
            if ratio is not None:
                okx[["volume", "quote_volume"]] *= ratio
                print(f"[dati] perp {asset}: {len(okx)} giorni OKX provvisori, volume ×{ratio:.3f} (mediana Binance/OKX 28 giorni)")
            else:
                print(f"[dati] perp {asset}: {len(okx)} giorni OKX provvisori, volume NON riscalato (meno di "
                      f"{RATIO_MIN} giorni in comune con l'archivio)")
            okx["taker_buy_volume"] = float("nan")
            okx["source"] = "okx"
            # salvati su disco: il backtest e gli agenti leggono il CSV. Al prossimo giro l'archivio
            # Binance (riscaricato sugli ultimi 10 giorni) sovrascrive queste righe appena disponibile.
            out = _merge_cache(name, pd.concat([out, okx]))
    return out


# ---------------------------------------------------------------- funding
def fetch_funding(asset: str = "BTC") -> pd.DataFrame:
    sym, name = ASSETS[asset]["symbol"], cache_name("funding", asset)
    last = _cache_last(name)
    today = _today()
    # i giorni recenti arrivano da OKX; si riscaricano i mesi Binance per sovrascriverli appena archiviati
    start = (last - timedelta(days=45)) if last else START
    this_month = date(today.year, today.month, 1)
    months = [m for m in _months(start, today) if m < this_month]
    frames = []
    with ThreadPoolExecutor(8) as ex:
        for df in ex.map(lambda m: _zip_csv(f"{ARCHIVE}/monthly/fundingRate/{sym}/{sym}-fundingRate-{m:%Y-%m}.zip", "calc_time"), months):
            if df is not None:
                df = df.rename(columns={"last_funding_rate": "rate"})
                if "calc_time" not in df:  # file senza header: calc_time, interval, rate
                    df = df.set_axis(["calc_time", "interval_h", "rate"][: len(df.columns)], axis=1)
                df["date"] = pd.to_datetime(pd.to_numeric(df["calc_time"]), unit="ms").dt.normalize()
                frames.append(df.groupby("date")["rate"].sum().to_frame("funding").assign(source="binance"))
    out = _merge_cache(name, pd.concat(frames)) if frames else pd.read_csv(DATA_DIR / f"{name}.csv", index_col=0, parse_dates=True)
    out = _funding_sources(out, this_month, name)
    # giorni dopo l'ultimo mese archiviato: funding Binance ricostruito dall'indice di premio (archivio giornaliero, formula
    # pubblica) e, per i pagamenti il cui file di premio non c'è ancora, il tasso OKX dello stesso pagamento.
    # Errore sul funding medio 7g alla decisione della domenica: p95 ~0,9e-5 contro ~5,7e-5 di OKX da solo
    # (research/dati_provvisori). Le righe provvisorie si ricalcolano a ogni giro finché arriva l'archivio mensile.
    arch = out[out["source"] == "binance"].index.max() if len(out) else None
    first = (arch + pd.Timedelta(days=1)).date() if arch is not None and not pd.isna(arch) else this_month
    days = list(_days(first, today - timedelta(days=1)))
    if not days:
        return out
    okx8 = pd.Series(dtype=float)
    try:
        r = _get("https://www.okx.com/api/v5/public/funding-rate-history", {"instId": ASSETS[asset]["okx"], "limit": 100})
        o = pd.DataFrame(r.json()["data"]) if r is not None else pd.DataFrame()
        if len(o):
            okx8 = pd.Series(pd.to_numeric(o["realizedRate"]).values,
                             index=pd.to_datetime(pd.to_numeric(o["fundingTime"]), unit="ms")).sort_index()
    except (requests.RequestException, ValueError, KeyError) as e:
        print(f"[dati] funding {asset}: OKX non disponibile ({type(e).__name__})")
    prem_days = [first - timedelta(days=1)] + days          # il pagamento delle 00:00 usa i premi del giorno prima
    with ThreadPoolExecutor(8) as ex:
        prem = [p for p in ex.map(lambda d: _premium_day(sym, d), prem_days) if p is not None]
    prem8 = premium_funding_8h(pd.concat(prem).sort_index()) if prem else pd.Series(dtype=float)
    try:                                                       # stima dal vivo: mai bloccante
        live8 = live_funding_8h(asset)
    except Exception as e:  # noqa: BLE001
        print(f"[warn] funding dal vivo non letto: {e}"); live8 = None
    try:                                                       # Coinalyze (tasso Binance esatto): mai bloccante
        exact8 = exact_funding_8h(asset)
    except Exception as e:  # noqa: BLE001
        print(f"[warn] funding Coinalyze non letto: {e}"); exact8 = None
    prov = provisional_funding(prem8, okx8, days, live8, exact8)
    if not len(prov):
        print(f"[dati] funding {asset}: nessun giorno provvisorio calcolabile (premio e OKX assenti): resta la cache")
        return out
    vc = prov["source"].value_counts()
    print(f"[dati] funding {asset}: {len(prov)} giorni provvisori ({int(vc.get('coinalyze', 0))} esatti Coinalyze, "
          f"{int(vc.get('premio', 0))} dal premio Binance, {int(vc.get('live', 0))} dal vivo, {int(vc.get('okx', 0))} con pagamenti OKX)"
          + (f"; mancano {len(days) - len(prov)} giorni" if len(prov) < len(days) else ""))
    return _merge_cache(name, prov)      # stessi giorni: vince il ricalcolo; i giorni non ricalcolabili restano come in cache


# indice di premio → funding Binance USDT-M (formula pubblica): F = P + clamp(I − P, ±0,05%), I = 0,01% ogni 8 ore,
# P = media dei premi del periodo pesata 1, 2, …, n; tetto ±0,3% (mai raggiunto da BTC/ETH).
PREM_I, PREM_CLAMP, PREM_CAP, PREM_MIN = 0.0001, 0.0005, 0.003, 0.9


def _premium_day(sym: str, d: date) -> pd.Series | None:
    """Indice di premio a 1 minuto di un giorno (archivio giornaliero data.binance.vision, pubblicato verso le 08:30 UTC del
    giorno dopo). None se il file non c'è ancora o non si scarica: il pagamento userà OKX."""
    try:
        df = _zip_csv(f"{ARCHIVE}/daily/premiumIndexKlines/{sym}/1m/{sym}-1m-{d:%Y-%m-%d}.zip", "open_time")
    except (requests.RequestException, zipfile.BadZipFile):
        return None
    if df is None or not len(df):
        return None
    ot = pd.to_numeric(df.iloc[:, 0], errors="coerce")
    ok = ot.notna()
    ot = ot[ok].astype("int64")
    ot = ot.where(ot < 10**14, ot // 1000)
    return pd.Series(pd.to_numeric(df.iloc[:, 4][ok]).values, index=pd.to_datetime(ot.values, unit="ms"))


def premium_funding_8h(prem: pd.Series) -> pd.Series:
    """Tasso Binance per ogni pagamento (indice = ora del pagamento 00/08/16 UTC) dai premi a 1 minuto. Il minuto [t, t+1m)
    appartiene al pagamento successivo. Periodi con meno del 90% dei 480 minuti: esclusi (mai stimati)."""
    if not len(prem):
        return pd.Series(dtype=float)
    prem = prem[~prem.index.duplicated()].sort_index()
    df = pd.DataFrame({"p": prem.values, "pay": (prem.index + pd.Timedelta(minutes=1)).ceil("8h")})
    df["k"] = df.groupby("pay").cumcount() + 1
    g = df.assign(pw=df["p"] * df["k"]).groupby("pay")
    pavg = g["pw"].sum() / g["k"].sum()
    rate = (pavg + (PREM_I - pavg).clip(-PREM_CLAMP, PREM_CLAMP)).clip(-PREM_CAP, PREM_CAP)
    return rate[g.size() >= PREM_MIN * 480]


def provisional_funding(prem8: pd.Series, okx8: pd.Series, days, live8: pd.Series | None = None,
                        exact8: pd.Series | None = None) -> pd.DataFrame:
    """Funding giornaliero provvisorio (somma dei 3 pagamenti 00/08/16 del giorno). Per ogni pagamento la prima fonte
    disponibile: Coinalyze (tasso Binance esatto) > premio Binance (ricostruito) > dal vivo (CoinGecko) > OKX.
    source = la fonte peggiore fra i 3 pagamenti ("coinalyze", "premio", "live", "okx"); un giorno con un pagamento
    assente in tutte le fonti NON si scrive (niente dati inventati)."""
    order = ("coinalyze", "premio", "live", "okx")
    srcs = (("coinalyze", exact8), ("premio", prem8), ("live", live8), ("okx", okx8))
    rows = {}
    for d in days:
        d = pd.Timestamp(d)
        vals, worst = [], 0
        for h in (0, 8, 16):
            p = d + pd.Timedelta(hours=h)
            for i, (name, ser) in enumerate(srcs):
                if ser is not None and p in ser.index and not pd.isna(ser[p]):
                    vals.append(float(ser[p])); worst = max(worst, i)
                    break
        if len(vals) == 3:
            rows[d] = (sum(vals), order[worst])
    out = pd.DataFrame([v for v in rows.values()], index=pd.DatetimeIndex(list(rows), name="date"),
                       columns=["funding", "source"])
    return out


def _funding_sources(out: pd.DataFrame, this_month: date, name: str = "funding") -> pd.DataFrame:
    """Colonna "source" del funding (registro provvisori/definitivi, radar/provlog.py). Le righe salvate prima della colonna
    non la hanno: quelle dal mese corrente in poi (l'archivio Binance è solo mensile) sono OKX, le precedenti Binance.
    Solo un'etichetta: i valori di "funding" non cambiano."""
    src = out["source"] if "source" in out else pd.Series(pd.NA, index=out.index, dtype="object")
    miss = src.isna()
    if miss.any():
        out = out.copy()
        out["source"] = src.where(~miss, pd.Series(["okx" if d >= this_month else "binance" for d in out.index.date],
                                                   index=out.index))
        out.to_csv(DATA_DIR / f"{name}.csv")
    return out


# ---------------------------------------------------------------- metrics (OI, L/S)
def _metrics_day(d: date, asset: str = "BTC") -> pd.DataFrame | None:
    sym = ASSETS[asset]["symbol"]
    df = _zip_csv(f"{ARCHIVE}/daily/metrics/{sym}/{sym}-metrics-{d:%Y-%m-%d}.zip", "create_time")
    if df is None or not len(df):
        return None
    for c in df.columns[2:]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    tr = df["sum_taker_long_short_vol_ratio"]
    # l'archivio ha righe con open interest 0 (es. 07/03/2022, 10/07/2024): ultimo valore valido del giorno
    oi = df["sum_open_interest"].where(df["sum_open_interest"] > 0).dropna()
    oi_usd = df["sum_open_interest_value"].where(df["sum_open_interest_value"] > 0).dropna()
    return pd.DataFrame({
        "oi": [oi.iloc[-1] if len(oi) else float("nan")],
        "oi_usd": [oi_usd.iloc[-1] if len(oi_usd) else float("nan")],
        "top_ls": [df["count_toptrader_long_short_ratio"].mean()],
        "top_ls_pos": [df["sum_toptrader_long_short_ratio"].mean()],
        "global_ls": [df["count_long_short_ratio"].mean()],
        "taker_buy_share": [(tr / (1 + tr)).mean()],
    }, index=pd.DatetimeIndex([pd.Timestamp(d)], name="date"))


def fetch_metrics(asset: str = "BTC") -> pd.DataFrame:
    name = cache_name("metrics", asset)
    last = _cache_last(name)
    start = (last - timedelta(days=3)) if last else METRICS_START
    days = list(_days(start, _today() - timedelta(days=1)))
    frames = []
    with ThreadPoolExecutor(16) as ex:
        for df in ex.map(lambda d: _metrics_day(d, asset), days):
            if df is not None:
                frames.append(df)
    if frames:
        return _merge_cache(name, pd.concat(frames))
    return pd.read_csv(DATA_DIR / f"{name}.csv", index_col=0, parse_dates=True)


# ---------------------------------------------------------------- fear & greed
def fetch_fng() -> pd.DataFrame:
    r = _get("https://api.alternative.me/fng/", {"limit": 0, "format": "json"})
    d = pd.DataFrame(r.json()["data"])
    d["date"] = pd.to_datetime(pd.to_numeric(d["timestamp"]), unit="s").dt.normalize()
    out = d.set_index("date")[["value"]].astype(float).rename(columns={"value": "fng"})
    return _merge_cache("fng", out)


# ---------------------------------------------------------------- taker buy orario (spot e perp) per v2 su carta
def _klines_1h(df: pd.DataFrame) -> pd.DataFrame:
    """Klines 1h (API o archivio) -> volume e taker buy base indicizzati sull'ora di apertura UTC."""
    df = df.iloc[:, :12].copy()
    df.columns = KLINE_COLS
    df = df[pd.to_numeric(df["open_time"], errors="coerce").notna()]
    ot = pd.to_numeric(df["open_time"]).astype("int64")
    ot = ot.where(ot < 10**14, ot // 1000)  # alcuni file recenti sono in microsecondi
    out = pd.DataFrame({"vol": pd.to_numeric(df["volume"]).values, "taker": pd.to_numeric(df["taker_buy_volume"]).values},
                       index=pd.DatetimeIndex(pd.to_datetime(ot, unit="ms"), name="t"))
    return out[~out.index.duplicated(keep="last")]


PERP_GAP_DAYS = 30   # finestra in cui si cercano ore perp mancanti da riscaricare


def perp_restart(old: pd.DataFrame | None, now: pd.Timestamp, t0: pd.Timestamp) -> pd.Timestamp:
    """Giorno da cui riscaricare il perp orario: il primo giorno con perp vuoto (ore con spot ma senza perp) negli ultimi
    PERP_GAP_DAYS giorni; se non ce ne sono, l'ultimo perp disponibile − 1 giorno; senza storico, t0."""
    if old is None or "perp_vol" not in old or not old["perp_vol"].notna().any():
        return t0
    win = old[(old.index >= (now - pd.Timedelta(days=PERP_GAP_DAYS)).normalize()) & (old.index < now)]
    holes = win.index[win["perp_vol"].isna()]
    last = (old["perp_vol"].dropna().index.max() - pd.Timedelta(days=1)).normalize()
    return max(t0, min(holes.min().normalize(), last)) if len(holes) else max(t0, last)


def fetch_taker_1h() -> pd.DataFrame:
    """Volume e taker buy base orari dal 2022-01 (data/taker_1h.csv: spot_vol, spot_taker, perp_vol, perp_taker).

    - spot: data-api.binance.vision/api/v3/klines (col 5 volume, col 9 taker buy base), in tempo reale;
    - perp: archivio data.binance.vision (mensile per lo storico, giornaliero per il mese in corso). L'API fapi è
      bloccata (451) e l'archivio giornaliero arriva con ~1 giorno di ritardo: le ultime ore hanno spesso il perp
      vuoto. Regola di v2 su carta (paper.dt_4h): se manca il perp della barra di conferma si usa il solo spot.
    Solo ore chiuse; il perp si riscarica dal primo giorno con perp mancante negli ultimi 30 giorni (perp_restart), così
    un buco in mezzo (es. 28/10/2026, 24 ore vuote) si recupera appena l'archivio lo pubblica.
    """
    path = DATA_DIR / "taker_1h.csv"
    old = pd.read_csv(path, index_col=0, parse_dates=True) if path.exists() else None
    t0 = pd.Timestamp("2022-01-01")
    now = pd.Timestamp(datetime.now(timezone.utc).replace(tzinfo=None)).floor("h")  # ora in corso: esclusa
    s_from = old["spot_vol"].dropna().index.max() - pd.Timedelta(hours=2) if old is not None else t0
    p_from = perp_restart(old, now, t0)
    # spot
    rows, start_ms = [], int(s_from.tz_localize("UTC").timestamp() * 1000)
    while True:
        batch = _get("https://data-api.binance.vision/api/v3/klines",
                     {"symbol": SYMBOL, "interval": "1h", "startTime": start_ms, "limit": 1000}).json()
        if not batch:
            break
        rows += batch
        start_ms = batch[-1][0] + 3_600_000
        if len(batch) < 1000:
            break
    spot = _klines_1h(pd.DataFrame(rows)) if rows else pd.DataFrame(columns=["vol", "taker"])
    # perp: mesi chiusi dall'archivio mensile (se manca, giorni singoli), mese in corso dai file giornalieri
    today = _today()
    this_month = date(today.year, today.month, 1)
    months = [m for m in _months(p_from.date(), today) if m < this_month]
    days = list(_days(max(p_from.date(), this_month), today))
    frames = []
    with ThreadPoolExecutor(8) as ex:
        for m, df in zip(months, ex.map(lambda m: _zip_csv(f"{ARCHIVE}/monthly/klines/{SYMBOL}/1h/{SYMBOL}-1h-{m:%Y-%m}.zip", "open_time"), months)):
            if df is not None:
                frames.append(_klines_1h(df))
            else:
                days += list(_days(max(m, p_from.date()), _months_end(m)))
    with ThreadPoolExecutor(8) as ex:
        for df in ex.map(lambda d: _zip_csv(f"{ARCHIVE}/daily/klines/{SYMBOL}/1h/{SYMBOL}-1h-{d:%Y-%m-%d}.zip", "open_time"), days):
            if df is not None:
                frames.append(_klines_1h(df))
    perp = pd.concat(frames) if frames else pd.DataFrame(columns=["vol", "taker"])
    perp = perp[~perp.index.duplicated(keep="last")]
    new = pd.concat([spot.add_prefix("spot_"), perp.add_prefix("perp_")], axis=1).astype(float)
    if old is not None:
        new = new.combine_first(old)   # i valori nuovi prevalgono, i vecchi restano dove non riscaricati
    new = new[(new.index >= t0) & (new.index < now)].sort_index().round(4)
    new.index.name = "t"
    DATA_DIR.mkdir(exist_ok=True)
    new[["spot_vol", "spot_taker", "perp_vol", "perp_taker"]].to_csv(path)
    return new


CRITICAL = ("spot", "perp", "funding", "metrics")   # usate da W3: se mancano si avvisa e si valuta sull'ultima cache
STALE_HOURS = 36                                    # una fonte giornaliera è "vecchia" se l'ultima candela ha chiuso da oltre 36 ore


def _cached(name: str) -> pd.DataFrame | None:
    path = DATA_DIR / f"{name}.csv"
    return pd.read_csv(path, index_col=0, parse_dates=True) if path.exists() else None


def update_all(verbose: bool = True, errors: dict | None = None) -> dict[str, pd.DataFrame]:
    """Scarica tutte le fonti, una per volta e isolate: un errore non ferma le altre.
    - fonti W3 (CRITICAL): se lo scaricamento fallisce si usa l'ultima cache su disco e l'errore va in `errors`
      (il chiamante manda un avviso "fonte non disponibile"); senza cache l'eccezione risale (niente dati inventati);
    - fonti non usate da W3 (fng, spot_1h, taker_1h): errore registrato in `errors`, cache su disco o tabella vuota."""
    errors = {} if errors is None else errors
    out = {}
    for name, fn in [("spot", fetch_spot), ("spot_1h", fetch_spot_1h), ("perp", fetch_perp), ("funding", fetch_funding),
                     ("metrics", fetch_metrics), ("fng", fetch_fng), ("taker_1h", fetch_taker_1h)]:
        t = time.time()
        try:
            df = fn()
            if df is None or not len(df):
                raise ValueError("nessuna riga")
        except Exception as e:  # noqa: BLE001
            errors[name] = f"{type(e).__name__}: {str(e)[:120]}"
            df = _cached(name)
            print(f"[data] {name:8s} NON aggiornata ({errors[name]}): "
                  + (f"uso la cache fino al {df.index.max().date()}" if df is not None and len(df) else "nessuna cache"))
            if df is None or not len(df):
                if name in CRITICAL:
                    raise
                df = pd.DataFrame(columns=["fng"] if name == "fng" else [], index=pd.DatetimeIndex([], name="date"))
        out[name] = df
        if verbose and len(df):
            print(f"[data] {name:8s} {len(df):5d} righe  {df.index.min().date()} -> {df.index.max().date()}  ({time.time()-t:.1f}s)")
    return out


def stale_sources(d: dict[str, pd.DataFrame], now: pd.Timestamp | None = None, names=CRITICAL,
                  hours: float = STALE_HOURS) -> dict[str, str]:
    """Fonti giornaliere ferme: {nome: ultimo giorno} se l'ultima candela (indice = giorno, chiusura alle 24:00 UTC)
    ha chiuso da più di `hours` ore."""
    now = pd.Timestamp(datetime.now(timezone.utc).replace(tzinfo=None)) if now is None else pd.Timestamp(now)
    out = {}
    for k in names:
        df = d.get(k)
        last = df.index.max() if df is not None and len(df) else None
        if last is None or now - (last + pd.Timedelta(days=1)) > pd.Timedelta(hours=hours):
            out[k] = str(last.date()) if last is not None else "mai"
    return out


def load_all() -> dict[str, pd.DataFrame]:
    return {n: pd.read_csv(DATA_DIR / f"{n}.csv", index_col=0, parse_dates=True)
            for n in ["spot", "perp", "funding", "metrics", "fng"]}


# ---------------------------------------------------------------- altri asset di W3.2 (oggi ETH)
ASSET_NEEDED = ("spot", "perp", "funding")   # senza una di queste (né cache) il W3.2 dell'asset non si calcola
ASSET_SOURCES = ASSET_NEEDED + ("metrics",)  # metrics: solo la stima del taker buy dei giorni OKX provvisori


def update_asset(asset: str, errors: dict | None = None, verbose: bool = True) -> dict[str, pd.DataFrame] | None:
    """Fonti W3.2 di un asset (spot, perp, funding, metrics) con le stesse fonti e regole di BTC: archivio data.binance.vision
    per perp e funding, OKX provvisorio per i giorni non ancora archiviati (colonna "source" = "okx"). Una fonte che non si
    scarica usa l'ultima cache e finisce in `errors` con il prefisso dell'asset (es. "eth_perp"). Mai eccezioni: senza dati né
    cache per spot, perp o funding ritorna None e il giro di BTC prosegue. La chiave "fng" va aggiunta dal chiamante."""
    errors = {} if errors is None else errors
    fns = {"spot": fetch_spot, "perp": fetch_perp, "funding": fetch_funding, "metrics": fetch_metrics}
    out = {}
    for name in ASSET_SOURCES:
        key, t = cache_name(name, asset), time.time()
        try:
            df = fns[name](asset)
            if df is None or not len(df):
                raise ValueError("nessuna riga")
        except Exception as e:  # noqa: BLE001
            errors[key] = f"{type(e).__name__}: {str(e)[:120]}"
            try:
                df = _cached(key)
            except Exception:  # noqa: BLE001   cache illeggibile = assente
                df = None
            print(f"[data] {key:12s} NON aggiornata ({errors[key]}): "
                  + (f"uso la cache fino al {df.index.max().date()}" if df is not None and len(df) else "nessuna cache"))
            if df is None or not len(df):
                if name in ASSET_NEEDED:
                    print(f"[data] {asset}: W3.2 non calcolabile in questo giro (manca {name})")
                    return None
                df = pd.DataFrame(index=pd.DatetimeIndex([], name="date"))
        out[name] = df
        if verbose and len(df):
            print(f"[data] {key:12s} {len(df):5d} righe  {df.index.min().date()} -> {df.index.max().date()}  ({time.time()-t:.1f}s)")
    return out


def load_asset(asset: str) -> dict[str, pd.DataFrame]:
    """Cache su disco delle fonti W3.2 di un asset, più il Fear & Greed comune (lo usa build_features)."""
    out = {n: pd.read_csv(DATA_DIR / f"{cache_name(n, asset)}.csv", index_col=0, parse_dates=True) for n in ASSET_SOURCES}
    out["fng"] = pd.read_csv(DATA_DIR / "fng.csv", index_col=0, parse_dates=True)
    return out


def is_critical(key: str) -> bool:
    """Fonte usata da W3.2 (BTC: CRITICAL; altri asset: le stesse con il prefisso, es. "eth_perp")."""
    return key in CRITICAL or any(key == cache_name(n, a) for a in ASSETS if a != "BTC" for n in ASSET_SOURCES)


# ---------------------------------------------------------------- funding Binance dal vivo (aggregatore CoinGecko)
LIVE_FUNDING = DATA_DIR / "funding_live.csv"
# ETH in un file a parte (09/12/2026, monitor Breve): funding_live.csv resta solo BTC, così live_funding_8h (funding provvisorio
# di W3.2) e funding_ctx non cambiano. Stesso formato (time, asset, binance, bybit), stessa chiamata CoinGecko del BTC.
LIVE_FUNDING_ETH = DATA_DIR / "funding_live_eth.csv"
LIVE_MAX_ABS = 0.02     # |tasso| per 8 ore oltre il 2%: dato incoerente, la riga ETH non si scrive


def _live_rec(rows: list, asset: str) -> dict:
    sym = ASSETS[asset]["symbol"]
    want = {"Binance (Futures)": "binance", "Bybit (Futures)": "bybit"}
    rec = {}
    for x in rows or []:
        ex = want.get(x.get("market"))
        if ex and str(x.get("symbol", "")).upper().replace("-", "").replace("_", "") == sym and x.get("funding_rate") is not None:
            rec[ex] = float(x["funding_rate"]) / 100          # CoinGecko riporta il tasso in percentuale
    return rec


def _live_append(path, now, asset: str, rec: dict) -> None:
    line = pd.DataFrame([{"time": now, "asset": asset, **{k: rec.get(k) for k in ("binance", "bybit")}}])
    old = pd.read_csv(path) if Path(path).exists() else None
    out = pd.concat([old, line]) if old is not None else line
    out.tail(20000).to_csv(path, index=False)


def record_live_funding(asset: str = "BTC", path=None, eth_path=None) -> dict | None:
    """Registra il funding corrente di Binance e Bybit (perp USDT) dall'API pubblica gratuita di CoinGecko (/derivatives):
    Binance blocca i server USA, l'aggregatore no. Un campione per giro (orario). Unità: frazione per 8 ore.
    Con asset BTC e i percorsi predefiniti la stessa risposta registra anche ETH in data/funding_live_eth.csv (nessuna chiamata
    in più; radar/cli.py chiama solo record_live_funding("BTC")). `eth_path` esplicito: ETH lì anche con `path` esplicito.
    Un errore su ETH non tocca la riga BTC."""
    if eth_path is None and path is None and asset == "BTC":
        eth_path = LIVE_FUNDING_ETH
    path = path or LIVE_FUNDING
    try:
        r = _get("https://api.coingecko.com/api/v3/derivatives", {"include_tickers": "unexpired"})
        rows = r.json() if r is not None else []
    except (requests.RequestException, ValueError) as e:
        print(f"[dati] funding dal vivo: CoinGecko non disponibile ({type(e).__name__})")
        return None
    now = pd.Timestamp.utcnow().tz_localize(None).floor("min")
    if eth_path is not None and asset == "BTC":
        try:
            re_ = _live_rec(rows, "ETH")
            bad = {k: v for k, v in re_.items() if not math.isfinite(v) or abs(v) > LIVE_MAX_ABS}
            if bad:
                print(f"[dati] funding dal vivo ETH: valori fuori scala {bad}, riga non scritta")
            elif not re_:
                print("[dati] funding dal vivo ETH: ETHUSDT assente nella risposta CoinGecko, riga non scritta")
            else:
                _live_append(eth_path, now, "ETH", re_)
        except Exception as e:  # noqa: BLE001
            print(f"[dati] funding dal vivo ETH non registrato ({type(e).__name__}): BTC non toccato")
    rec = _live_rec(rows, asset)
    if not rec:
        return None
    _live_append(path, now, asset, rec)
    return {"time": str(now), **rec}


CZ_FUNDING = DATA_DIR / "cz_funding_8h.csv"


def exact_funding_8h(asset: str = "BTC", path=None) -> pd.Series:
    """Pagamenti Binance esatti da Coinalyze (radar/coinalyze.py, colonne BTC/ETH; indice = ora del pagamento). Identici
    all'archivio ufficiale sui 31 giorni di ottobre 2026 (BTC ed ETH). Serie vuota se il file o la colonna mancano."""
    path = Path(path or CZ_FUNDING)
    if not path.exists():
        return pd.Series(dtype=float)
    d = pd.read_csv(path, parse_dates=["time"])
    if asset not in d:
        return pd.Series(dtype=float)
    return d.set_index("time")[asset].dropna().astype(float).sort_index()


def live_funding_8h(asset: str = "BTC", path=None) -> pd.Series:
    """Stima di ogni pagamento Binance (00/08/16 UTC) dall'ultimo campione registrato nelle 2 ore prima del pagamento
    (il tasso previsto converge a quello pagato a fine periodo). Serie vuota se il registro non c'è."""
    path = path or LIVE_FUNDING
    out = {}
    if not Path(path).exists():
        return pd.Series(out, dtype=float)
    d = pd.read_csv(path, parse_dates=["time"])
    d = d[(d["asset"] == asset) & d["binance"].notna()].sort_values("time")
    if d.empty:
        return pd.Series(out, dtype=float)
    pays = pd.date_range(d["time"].min().floor("8h") + pd.Timedelta(hours=8), d["time"].max().ceil("8h"), freq="8h")
    for p in pays:
        w = d[(d["time"] > p - pd.Timedelta(hours=2)) & (d["time"] <= p)]
        if len(w):
            out[p] = float(w["binance"].iloc[-1])
    return pd.Series(out, dtype=float)
