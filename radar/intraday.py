"""Candele orarie per il controllo orario dello stop di W3.2 (radar/weekly.check_intraday).

Fonti, nell'ordine (raggiungibili dai runner GitHub negli USA, dove Binance fapi/api è bloccato):
1. data-api.binance.vision (spot BTCUSDT/ETHUSDT), due tentativi a ATTESA secondi di distanza;
2. riserva Coinbase Exchange (BTC-USD/ETH-USD), stessa conversione delle colonne di radar/avvisi_mercato._coinbase
   ([time, low, high, open, close, volume], secondi), 300 candele per chiamata.
Come prima sono comprese le ore chiuse e l'ora in corso (il tocco si vede appena avviene, stessi orari degli avvisi).

Equivalenza dei prezzi: i livelli di W3.2 vengono dalle candele giornaliere Binance in USDT; la riserva Coinbase è in USD.
Lo scarto USDT/USD è di norma entro ±0,1% (più ampio solo in momenti di stress dello stablecoin): con la riserva un tocco
molto vicino al livello può comparire su una fonte e non sull'altra. La regola di tocco NON cambia (minimo ≤ livello per i
LONG, massimo ≥ livello per gli SHORT, sul livello in dollari così com'è): nessuna correzione inventata del cambio.

Controlli su ogni fonte prima di usarla: righe presenti, prezzi > 0, massimo ≥ minimo, prima candela = inizio richiesto (il
giorno d'ingresso usa l'apertura della prima ora), ultima candela non più vecchia di MAX_ETA_H ore. Una fonte che non li
passa si scarta e si prova la successiva. Esito dell'ultimo scaricamento per simbolo in ESITI (lo legge radar/cli.py per la
riga di salute «stop non sorvegliato»): {"ok", "fonte", "nota"}.

Riuso delle candele degli avvisi di mercato (avvisi_mercato.hourly_giro) non possibile: il controllo dello stop gira prima
degli avvisi nello stesso giro, e quelle candele contengono solo ore chiuse (qui serve anche l'ora in corso).

Perpetuo (perp_since, difetto A4 del 22/12/2026): gli short di W3.2 hanno lo stop sul futures perpetuo, che può superare il
livello quando lo spot non lo tocca (14/01/2023: stop 21.332,5, spot 21.258, perpetuo 21.544). Fonte OKX (BTC/ETH-USDT-SWAP,
ultimo prezzo), raggiungibile dai runner come per i dati giornalieri; esito in ESITI[strumento]. Fonte giù = solo spot, come prima.

Il controllo orario dei livelli di v2 (conferma, limit DCA, stop, take profit) e il suo messaggio Telegram, spenti dal
12/11/2026, sono stati eliminati il 25/11/2026.
"""
from __future__ import annotations

import math
import time

import pandas as pd
import requests

KLINES = "https://data-api.binance.vision/api/v3/klines"
OKX = "https://www.okx.com/api/v5/market/candles"   # comprende l'ora in corso (history-candles no)
OKX_MAX = 300                # candele per chiamata a OKX
COINBASE = "https://api.exchange.coinbase.com/products/{}/candles"
TIMEOUT = 10                 # secondi per chiamata (prima 20 su un solo tentativo)
ATTESA = 2.0                 # secondi fra i due tentativi su Binance
MAX_ETA_H = 2.0              # ultima candela (apertura) più vecchia di così: fonte ferma
MAX_ORE = 1000               # come il limit di Binance
CB_PAGINA = 300              # candele per chiamata a Coinbase
ESITI: dict = {}             # {simbolo: {"ok": bool, "fonte": str | None, "nota": str | None}} dell'ultimo scaricamento
_sleep = time.sleep          # sostituibile nei test


def coinbase_product(symbol: str) -> str:
    """"BTCUSDT" -> "BTC-USD" (riserva in USD, vedi la nota sull'equivalenza dei prezzi)."""
    return symbol.removesuffix("USDT") + "-USD"


def _binance(symbol: str, t: pd.Timestamp, now: pd.Timestamp, get) -> pd.DataFrame:
    r = get(KLINES, params={"symbol": symbol, "interval": "1h", "startTime": int(t.timestamp() * 1000), "limit": MAX_ORE},
            timeout=TIMEOUT)
    r.raise_for_status()
    rows = [list(x[:5]) for x in r.json()]
    d = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close"])
    d["t"] = pd.to_datetime(pd.to_numeric(d["t"]), unit="ms", utc=True)
    return d.set_index("t").astype(float)


def _coinbase(symbol: str, t: pd.Timestamp, now: pd.Timestamp, get) -> pd.DataFrame:
    """Candele [time, low, high, open, close, volume] dall'ora di `t` a `now` (ora in corso compresa), a pagine di 300."""
    rows, a = [], t
    pagine = max(1, math.ceil(((now - t) / pd.Timedelta(hours=1) + 1) / CB_PAGINA))
    for _ in range(min(pagine, math.ceil(MAX_ORE / CB_PAGINA))):
        b = min(a + pd.Timedelta(hours=CB_PAGINA - 1), now)
        r = get(COINBASE.format(coinbase_product(symbol)),
                params={"granularity": 3600, "start": a.strftime("%Y-%m-%dT%H:%M:%SZ"), "end": b.strftime("%Y-%m-%dT%H:%M:%SZ")},
                timeout=TIMEOUT)
        r.raise_for_status()
        rows += [[x[0], x[3], x[2], x[1], x[4]] for x in r.json()]
        a = b.floor("h") + pd.Timedelta(hours=1)
        if a > now:
            break
    d = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close"])
    d["t"] = pd.to_datetime(pd.to_numeric(d["t"]), unit="s", utc=True)
    d = d.set_index("t").astype(float).sort_index()
    return d[~d.index.duplicated(keep="last")]


def _okx(inst: str, t: pd.Timestamp, now: pd.Timestamp, get) -> pd.DataFrame:
    """Candele del perpetuo [ts, open, high, low, close, …] dalla più recente. Oltre OKX_MAX ore _controllo le scarta."""
    r = get(OKX, params={"instId": inst, "bar": "1H", "limit": OKX_MAX, "before": int(t.timestamp() * 1000) - 1}, timeout=TIMEOUT)
    r.raise_for_status()
    d = pd.DataFrame([list(x[:5]) for x in r.json().get("data") or []], columns=["t", "open", "high", "low", "close"])
    d["t"] = pd.to_datetime(pd.to_numeric(d["t"]), unit="ms", utc=True)
    return d.set_index("t").astype(float).sort_index()


def _controllo(d: pd.DataFrame, t: pd.Timestamp, now: pd.Timestamp) -> str | None:
    """None se le candele sono utilizzabili, altrimenti il motivo (per il log)."""
    if d is None or d.empty:
        return "nessuna candela"
    px = d[["open", "high", "low", "close"]]
    if not (px > 0).all().all() or (d["high"] < d["low"]).any():
        return "prezzi non validi"
    if d.index[0] != t:
        return f"prima candela {d.index[0]:%d/%m %H:%M} invece di {t:%d/%m %H:%M} UTC"
    eta = (now - d.index[-1]) / pd.Timedelta(hours=1)
    if eta > MAX_ETA_H + 1:      # indice = apertura: l'ora in corso ha età < 1
        return f"ultima candela {d.index[-1]:%d/%m %H:%M} UTC, vecchia di {eta:.1f} ore"
    return None


def _utc(x) -> pd.Timestamp:
    x = pd.Timestamp(x)
    return x.tz_localize("UTC") if x.tzinfo is None else x.tz_convert("UTC")


def perp_since(start, inst: str = "BTC-USDT-SWAP", get=None, now=None) -> pd.DataFrame:
    """Candele orarie del perpetuo OKX da `start`, ora in corso compresa (due tentativi). DataFrame vuoto se la fonte non dà
    candele valide (esito in ESITI[inst]). Mai eccezioni."""
    get = get or requests.get
    t, now = _utc(start), _utc(pd.Timestamp.now(tz="UTC") if now is None else now)
    if t > now:
        ESITI[inst] = {"ok": True, "fonte": None, "nota": "nessuna ora dopo la chiusura"}
        return pd.DataFrame()
    nota = None
    for i in range(2):
        if i:
            _sleep(ATTESA)
        try:
            d = _okx(inst, t, now, get)
            nota = _controllo(d, t, now)
        except Exception as e:  # noqa: BLE001
            nota = type(e).__name__
        if not nota:
            ESITI[inst] = {"ok": True, "fonte": "OKX", "nota": None}
            return d
        print(f"[intraday] {inst} OKX: {nota}")
    ESITI[inst] = {"ok": False, "fonte": None, "nota": f"OKX: {nota}"}
    return pd.DataFrame()


def hourly_since(start, symbol: str = "BTCUSDT", get=None, now=None) -> pd.DataFrame:
    """Candele orarie (UTC, ora in corso compresa) da `start` (timestamp o giorno): Binance, secondo tentativo su Binance,
    riserva Coinbase. DataFrame vuoto se nessuna fonte dà candele valide (esito in ESITI[symbol]). Mai eccezioni."""
    get = get or requests.get
    t = pd.Timestamp(start)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    if t > now:                  # nessuna ora da controllare: non è un guasto delle fonti
        ESITI[symbol] = {"ok": True, "fonte": None, "nota": "nessuna ora dopo la chiusura"}
        return pd.DataFrame()
    note = []
    for nome, fn in (("Binance", _binance), ("Binance (2° tentativo)", _binance), ("Coinbase", _coinbase)):
        if nome.startswith("Binance (2"):
            _sleep(ATTESA)
        try:
            d = fn(symbol, t, now, get)
        except Exception as e:  # noqa: BLE001
            note.append(f"{nome}: {type(e).__name__}")
            print(f"[intraday] {symbol} {nome}: {type(e).__name__}")
            continue
        motivo = _controllo(d, t, now)
        if motivo:
            note.append(f"{nome}: {motivo}")
            print(f"[intraday] {symbol} {nome} scartato: {motivo}")
            continue
        if nome == "Coinbase":
            print(f"[intraday] {symbol}: Binance non disponibile, candele dalla riserva Coinbase ({coinbase_product(symbol)}, "
                  "USD: scarto tipico da USDT entro ±0,1%)")
        ESITI[symbol] = {"ok": True, "fonte": nome.split(" ")[0], "nota": None}
        return d
    ESITI[symbol] = {"ok": False, "fonte": None, "nota": "; ".join(note)}
    print(f"[intraday] {symbol}: nessuna fonte di candele orarie, stop non sorvegliato in questo giro ({'; '.join(note)})")
    return pd.DataFrame()
