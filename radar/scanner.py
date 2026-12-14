"""Pagina Scanner (solo informativa): TRX sulla carta con il cancello di BTC e scanner settimanale di W3.2 sulle altcoin.

Blocco 1 · TRX sulla carta (research/w32_asset2/OSSERVAZIONE-TRX.md, regole fissate il 25/11/2026, da non cambiare):
- motore radar.weekly invariato (W3.2, parametri di BTC, rischio 25%, trailing 2,5 ATRw) su TRX con spot e perp TRXUSDT, storia
  dal 2019-09-01 e test dal 2020-06-01 come Q4 di PREREG.md;
- cancello: TRX entra solo se alla stessa domenica W3.2 su BTC (dal 2020-06-01, dati di BTC del giro) è in posizione nello stesso
  verso o vi entra quel giorno; le uscite sono quelle di TRX;
- registro in avanti dal 25/11/2026 in data/trx_carta.json su 10.000 $ di carta. Nessun capitale, nessun ordine, nessun avviso.

Blocco 2 · Scanner settimanale: dopo la chiusura della domenica (UTC) lo stato di W3.2 con i parametri di BTC sulle prime 200 crypto
di CoinGecko (lista rifatta ogni settimana, build_universo_top200: esclusioni dello studio, operabilità Bitget/OKX; se CoinGecko non
risponde resta la lista precedente, in .scanner-cache/universo_top200.json, altrimenti radar/scanner_universo.json dello studio), con
la scheda di qualità dello studio dove c'è. Fonte dei dati: archivio Binance; senza perp Binance vivo, OKX (candele, volumi taker con
le pagine: ~1440 giorni, funding ~3 mesi); senza nessuno dei due "dati insufficienti" con il motivo. Risultato compatto in
data/scanner.json; si ricalcola solo a settimana nuova. Lezione 123: scegliere gli asset con un buon passato non funziona.

Dati grezzi (mai in git): .scanner-cache/ (ignorata; nel workflow actions/cache). Fonti: data-api.binance.vision (spot giornaliero
con taker buy, 1 richiesta = 1000 giorni), data.binance.vision (perp USDT-M 1d con taker buy, funding mensile), OKX o Bitget per il
funding del mese non ancora archiviato. Finestra dello scanner: WINDOW_DAYS giorni (lo stato attuale è identico a quello calcolato
con la storia completa dello studio su 127 monete su 127, controllo del 25/11/2026 con finestre di 730, 1000 e 1200 giorni).
Se la cache manca si parte dai file dello studio (research/w32_asset2/crypto/data, già in git) e si scarica solo il resto.
Errori di rete: si tiene l'ultimo risultato con un avviso; il giro orario non si rompe (radar.cli._soft).
Campi informativi delle righe in posizione (research/emergenti/README.md §6, dal 27/11/2026): d_stop_in, lev_max = 1/(d + 0,05)
compatibile con lo stop, btc_sig (verso di BTC alla data del segnale della moneta), top100 (campi_posizione).

Dal controllo C3 del 04/12/2026 (stato/controllo/C3.md):
- prezzi delle righe (ult, px_in, trail) a 6 cifre significative e mai meno di 6 decimali (_px); d_in = distanza dello stop
  dall'ingresso calcolata prima di arrotondare, da cui d_stop_in e lev_max;
- perp Binance senza spot: alle 00:06 del lunedì l'archivio è fermo al sabato, la candela della domenica viene dal perp OKX o
  Bitget (scarica_riserva, riga con ris = "okx"/"bitget", mai in cache). Finché l'archivio non pubblica la domenica di queste
  monete (dati.attesa) il risultato è provvisorio; giro() ricalcola appena la sonda _archivio_ha trova il file;
- funding: il mese non ancora archiviato viene da OKX o Bitget (provvisorio), letto a pagine fino a coprire tutti i giorni; sulla
  riga ff (fonte dei 7 giorni di fund7), ff_dal (primo giorno provvisorio), ff_manc (giorni dopo l'archivio senza funding), ffg
  (giorni validi su 7, solo se meno di 7; con 0 cond.fund7 = None), usc_provv + usc_dist (uscita per distribuzione decisa su
  funding provvisorio: può cambiare quando arriva l'archivio). radar.weekly conta zero i giorni senza funding: qui lo si dichiara.

Dal 14/12/2026 (richiesta dell'utente: «capire in maniera chiara quando ci sono entrate»): le righe con evento «ingresso» hanno
subito px_in, trail (stop iniziale di W3.2), d_in, d_stop_in e lev_max, dall'apertura del lunedì 00:00 UTC (una richiesta per
moneta nuova, prezzi_ingressi) passata a radar.weekly.simulate con le stesse candele (ingresso_noto); se l'apertura non c'è
ancora, dalla chiusura della domenica (px_fonte «chiusura domenica», si riprova ai giri orari fino a PROVV_FINO_GIORNI giorni).
Regole e REGOLE invariati. Dal 14/12/2026 (richiesta dell'utente: «Toglierei tutti i capitali, andrei solo a %») nessun importo per
posizione: pagina e Telegram mostrano prezzi delle monete, distanza dello stop in %, leva massima e risultati in %; un "importo"
rimasto in un risultato salvato si toglie al primo giro (completa_salvato). Registro di tutti i segnali dal vivo, rendimenti del
paniere a pesi uguali e storico ricostruito: radar/scanner_segnali.py (data/scanner_segnali.json, out["segnali"]).
"""
from __future__ import annotations

import io
import json
import re
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from . import scanner_registro as SR
from . import scanner_segnali as SG
from . import weekly as W

ROOT = Path(__file__).resolve().parent.parent
UNIVERSO_FILE = Path(__file__).with_name("scanner_universo.json")
CACHE_DIR = ROOT / ".scanner-cache"
SEED_DIR = ROOT / "research" / "w32_asset2" / "crypto" / "data"
SPOT_API = "https://data-api.binance.vision/api/v3/klines"
ARCHIVE = "https://data.binance.vision/data/futures/um"
OKX_FUND = "https://www.okx.com/api/v5/public/funding-rate-history"
BITGET_FUND = "https://api.bitget.com/api/v2/mix/market/history-fund-rate"
OKX_CANDLES = "https://www.okx.com/api/v5/market/history-candles"
OKX_TAKER = "https://www.okx.com/api/v5/rubik/stat/taker-volume-contract"
OKX_INSTR = "https://www.okx.com/api/v5/public/instruments"
BITGET_CONTRACTS = "https://api.bitget.com/api/v2/mix/market/contracts"
BITGET_CANDLES = "https://api.bitget.com/api/v2/mix/market/candles"
CG_MARKETS = "https://api.coingecko.com/api/v3/coins/markets"
BN_TICKER = "https://data-api.binance.vision/api/v3/ticker/price"
S3_LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
# pausa minima fra due richieste allo stesso servizio (limiti pubblici: CoinGecko senza chiave ~10–30/min, OKX rubik 5 ogni 2 s,
# OKX candele 20 ogni 2 s, funding 10 ogni 2 s); con più thread le richieste si mettono in fila
PACE = {"https://api.coingecko.com/": 8.0, OKX_TAKER: 0.45, OKX_CANDLES: 0.12, OKX_FUND: 0.22, OKX_INSTR: 0.2, BITGET_CANDLES: 0.1}
WINDOW_DAYS = 1000          # ≈ 2,7 anni: SMA 40 settimane + z-score 180 giorni + un anno di simulazione (una sola richiesta spot)
THREADS = 12
MAX_ERR = 25                # oltre questi errori di rete il giro dello scanner si ferma e resta l'ultimo risultato
PROVV_FINO_GIORNI = 2       # risultato provvisorio (perp dell'archivio in ritardo): si riprova fino a 2 giorni dopo la domenica
RISERVA_GIORNI = 3          # perp senza spot: la fonte viva copre al massimo 3 giorni non ancora in archivio (oltre = perp fermo)
RISERVA_TOLL = 0.02         # scarto massimo fra riserva e archivio sulla chiusura dell'ultimo giorno in comune (scala, omonimi)
FUND_PAGINE = 10            # funding provvisorio: al più 10 pagine da 100 pagamenti (41 giorni a un pagamento l'ora)
SONDA_PERP = 3              # risultato provvisorio: prima di ricalcolare si guarda se l'archivio ha il file di al più 3 perp attesi
COLS = ["open", "high", "low", "close", "volume", "tbv"]

AVVISO = "Solo informativa: mostra dove sarebbe W3.2 su ogni moneta, non è un segnale per mettere capitale."   # lezione 123

# ---- TRX sulla carta (OSSERVAZIONE-TRX.md)
TRX = {"ticker": "TRX", "spot": "TRXUSDT", "perp": "TRXUSDT", "div": 1, "okx": "TRX-USDT-SWAP", "bitget": "TRXUSDT"}
TRX_SINCE = "2019-09-01"    # storia prezzi come lo studio (crypto/counts.py SINCE): stesse EMA iniziali
TRX_START = "2020-06-01"    # test dal 01/06/2020 (completa_da di TRX) e W3.2 di BTC dal 01/06/2020 (Q4)
TRX_LIVE_FROM = "2026-11-25"
TRX_CAPITALE = 10000.0
NOTA_TRX = "sulla carta: nessun capitale, nessun ordine"
TRX_RIF = {"fin": 87198, "dd": -22.5, "n": 12, "wr": 83, "senza_due_migliori": 17017, "dal": "2020-06-01",
           "nota": "backtest, non ripetibile: due operazioni fanno quasi tutto il risultato"}
TRX_VALUTAZIONI = [("2027-05-31", "6 mesi"), ("2027-11-30", "12 mesi")]
TRX_REGOLE = [
    "Motore W3.2 invariato (SMA 40 settimane, EMA 20/21, flusso perp di TRX, filtro MACD, trailing 2,5 ATR settimanali, uscita su "
    "EMA 21 e distribuzione, rischio 25%), su spot e perp TRXUSDT.",
    "Cancello: si entra solo se alla stessa domenica W3.2 su BTC è in posizione nello stesso verso (o vi entra quel giorno). Le "
    "uscite sono quelle di TRX.",
    "Capitale sulla carta 10.000 $, separato da BTC ed ETH. Regole fissate il 25/11/2026: non si cambiano durante l'osservazione.",
    "Con meno di 3 operazioni chiuse il registro non basta per giudicare. La decisione di passare a una quota reale spetta "
    "all'utente."]


MOTIVO_BREVE = {"trail": "trailing", "stop": "stop iniziale", "ema": "oltre la EMA 21", "dist": "distribuzione"}   # tabella dello scanner


class ReteNonDisponibile(RuntimeError):
    """Troppi errori di rete in un giro: si tiene l'ultimo risultato."""


# ------------------------------------------------------------------ rete
class Rete:
    """Richieste HTTP con pochi tentativi e un tetto di errori per giro (niente attese lunghe se la rete è giù).
    `get(url, params)` restituisce i byte della risposta, None per 404, eccezione per gli altri errori (iniettabile nei test)."""

    def __init__(self, get=None, max_err: int = MAX_ERR, pausa: float = 0.5):
        self._get = get or self._http
        self.max_err, self.pausa = max_err, pausa
        self.err = self.n = self.byte = 0
        self.per = {}                               # richieste per servizio (rapporto dei tempi)
        self._s = None
        self._lock, self._last = threading.Lock(), {}

    def _attendi(self, url: str):
        k = next((k for k in PACE if url.startswith(k)), None)
        if not k or not self.pausa:
            return
        with self._lock:
            w = self._last.get(k, 0) + PACE[k] - time.time()
            if w > 0:
                time.sleep(w)
            self._last[k] = time.time()

    def _http(self, url: str, params: dict | None = None) -> bytes | None:
        if self._s is None:
            self._s = requests.Session()
            self._s.headers["User-Agent"] = "RadarSignal/1.0"
        r = self._s.get(url, params=params, timeout=15)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.content

    def get(self, url: str, params: dict | None = None) -> bytes | None:
        last = None
        for i in range(2):
            if self.err >= self.max_err:
                raise ReteNonDisponibile(f"{self.err} errori di rete: giro interrotto" + (f" ({last!r})" if last else ""))
            try:
                self._attendi(url)
                self.n += 1
                k = re.sub(r"^https://([^/]+).*", r"\1", url)
                self.per[k] = self.per.get(k, 0) + 1
                out = self._get(url, params)
                self.byte += len(out or b"")
                return out
            except Exception as e:  # noqa: BLE001
                last = e
                if i == 0 and self.pausa:
                    time.sleep(self.pausa)
        self.err += 1
        raise last

    def json(self, url: str, params: dict | None = None):
        b = self.get(url, params)
        return None if b is None else json.loads(b)

    def zip_csv(self, url: str) -> pd.DataFrame | None:
        b = self.get(url)
        if b is None:
            return None
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            raw = z.read(z.namelist()[0]).decode()
        head = raw.split("\n", 1)[0]
        return pd.read_csv(io.StringIO(raw), header=0 if any(ch.isalpha() for ch in head) else None)


# ------------------------------------------------------------------ date
def _months(a: date, b: date):
    d = date(a.year, a.month, 1)
    while d <= b:
        yield d
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def _days(a: date, b: date):
    while a <= b:
        yield a
        a += timedelta(days=1)


def _month_end(m: date) -> date:
    return date(m.year + (m.month == 12), m.month % 12 + 1, 1) - timedelta(days=1)


def ultima_domenica(now: datetime | pd.Timestamp) -> date:
    """Ultima domenica la cui candela giornaliera è chiusa (UTC): di lunedì alle 00:30 è la domenica appena finita."""
    ts = pd.Timestamp(now)
    ts = ts.tz_convert("UTC").tz_localize(None) if ts.tzinfo else ts
    y = ts.date() - timedelta(days=1)
    return y - timedelta(days=(y.weekday() - 6) % 7)


# ------------------------------------------------------------------ download per moneta
def _klines(rows) -> pd.DataFrame:
    """Klines (lista dell'API o tabella dell'archivio) -> giornaliero date, open, high, low, close, volume, tbv."""
    df = pd.DataFrame(rows).iloc[:, :12]
    if df.empty:
        return pd.DataFrame(columns=COLS, index=pd.DatetimeIndex([], name="date"))
    df.columns = range(df.shape[1])
    df = df[pd.to_numeric(df[0], errors="coerce").notna()]
    ot = pd.to_numeric(df[0]).astype("int64")
    ot = ot.where(ot < 10**14, ot // 1000)   # file recenti in microsecondi
    out = pd.DataFrame({"open": pd.to_numeric(df[1]).values, "high": pd.to_numeric(df[2]).values,
                        "low": pd.to_numeric(df[3]).values, "close": pd.to_numeric(df[4]).values,
                        "volume": pd.to_numeric(df[5]).values, "tbv": pd.to_numeric(df[9]).values},
                       index=pd.DatetimeIndex(pd.to_datetime(ot.values, unit="ms").normalize(), name="date"))
    return out[~out.index.duplicated(keep="last")].sort_index()


def scarica_spot(net: Rete, sym: str, da: date, oggi: date) -> pd.DataFrame:
    """Spot giornaliero con taker buy dall'API pubblica data-api.binance.vision (1000 giorni a richiesta), solo giorni chiusi."""
    rows, ms = [], int(datetime(da.year, da.month, da.day, tzinfo=timezone.utc).timestamp() * 1000)
    for _ in range(10):   # al massimo 10 pagine (27 anni): nessun ciclo infinito se l'API risponde male
        b = net.json(SPOT_API, {"symbol": sym, "interval": "1d", "startTime": ms, "limit": 1000})
        if not b:
            break
        rows += b
        nxt = int(b[-1][0]) + 86_400_000
        if len(b) < 1000 or nxt <= ms:
            break
        ms = nxt
    out = _klines(rows)
    return out[out.index.date < oggi]


def scarica_perp(net: Rete, sym: str, da: date, oggi: date) -> pd.DataFrame:
    """Perp USDT-M giornaliero con taker buy dall'archivio: mesi chiusi dal file mensile (il mese appena chiuso, se non ancora
    pubblicato, dai file giornalieri), mese in corso dai file giornalieri fino a ieri (quelli non ancora pubblicati mancano)."""
    mese = date(oggi.year, oggi.month, 1)
    prev = date(mese.year - (mese.month == 1), (mese.month - 2) % 12 + 1, 1)
    frames, giorni = [], list(_days(max(da, mese), oggi - timedelta(days=1)))
    for m in [m for m in _months(da, oggi) if m < mese]:
        df = net.zip_csv(f"{ARCHIVE}/monthly/klines/{sym}/1d/{sym}-1d-{m:%Y-%m}.zip")
        if df is not None:
            frames.append(_klines(df))
        elif m >= prev:   # mese appena chiuso non ancora archiviato
            giorni += list(_days(max(m, da), _month_end(m)))
    for d in giorni:
        df = net.zip_csv(f"{ARCHIVE}/daily/klines/{sym}/1d/{sym}-1d-{d:%Y-%m-%d}.zip")
        if df is not None:
            frames.append(_klines(df))
    out = pd.concat(frames) if frames else _klines([])
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out[(out.index.date >= da) & (out.index.date < oggi)]


def scarica_funding(net: Rete, c: dict, da: date, oggi: date) -> pd.DataFrame:
    """Funding giornaliero (somma): archivio mensile Binance per i mesi chiusi; i giorni dopo l'ultimo mese archiviato da OKX
    (o da Bitget se la moneta non ha il perp OKX). Colonna source = binance / okx / bitget.
    La fonte viva si legge a pagine finché copre tutti i giorni dopo l'archivio (al più FUND_PAGINE): con una pagina sola, 100
    pagamenti, chi paga ogni 4 ore arrivava a 16 giorni e il resto del mese restava senza funding, cioè zero per il motore
    (47 monete su 106 il 30/11/2026). Solo giorni chiusi."""
    sym, mese, frames = c["perp"], date(oggi.year, oggi.month, 1), []
    for m in [m for m in _months(da, oggi) if m < mese]:
        df = net.zip_csv(f"{ARCHIVE}/monthly/fundingRate/{sym}/{sym}-fundingRate-{m:%Y-%m}.zip")
        if df is None or not len(df):
            continue
        if "calc_time" not in df:
            df = df.set_axis(["calc_time", "interval_h", "last_funding_rate"][: df.shape[1]], axis=1)
        d = pd.to_datetime(pd.to_numeric(df["calc_time"]), unit="ms").dt.normalize()
        frames.append(pd.to_numeric(df["last_funding_rate"]).groupby(d.values).sum().to_frame("funding").assign(source="binance"))
    out = pd.concat(frames) if frames else pd.DataFrame(columns=["funding", "source"])
    last = out.index.max() if len(out) else pd.Timestamp(da) - pd.Timedelta(days=1)
    rec = None
    dal = (pd.Timestamp(last) + pd.Timedelta(days=1)).date()
    if c.get("okx"):
        try:
            rows = _okx_pagine(net, OKX_FUND, {"instId": c["okx"], "limit": 100}, "after", dal, ts=lambda r: r["fundingTime"], pagine=FUND_PAGINE)
        except ReteNonDisponibile:
            raise
        except RuntimeError:      # OKX risponde con un codice d'errore (perp non più quotato): nessun provvisorio, lo dice ff_manc
            rows = []
        x = pd.DataFrame(rows)
        if len(x):
            d = pd.to_datetime(pd.to_numeric(x["fundingTime"]), unit="ms").dt.normalize()
            r = pd.to_numeric(x["realizedRate"].replace("", None), errors="coerce").fillna(pd.to_numeric(x["fundingRate"], errors="coerce"))
            rec = r.groupby(d.values).sum().to_frame("funding").assign(source="okx")
    elif c.get("bitget"):
        rows = []
        for pg in range(1, FUND_PAGINE + 1):
            j = net.json(BITGET_FUND, {"symbol": c["bitget"], "productType": "usdt-futures", "pageSize": 100, "pageNo": pg}) or {}
            d = j.get("data") or []
            rows += d
            if len(d) < 100 or int(d[-1]["fundingTime"]) < _ms(dal):
                break
        x = pd.DataFrame(rows)
        if len(x):
            x = x.drop_duplicates(subset="fundingTime")
            d = pd.to_datetime(pd.to_numeric(x["fundingTime"]), unit="ms").dt.normalize()
            rec = pd.to_numeric(x["fundingRate"]).groupby(d.values).sum().to_frame("funding").assign(source="bitget")
    if rec is not None:
        rec = rec[(rec.index > last) & (rec.index.date < oggi)]
        out = pd.concat([out, rec]) if len(out) else rec
    out.index = pd.DatetimeIndex(out.index, name="date")
    return out.sort_index()


# ------------------------------------------------------------------ OKX (monete senza perp Binance)
def _ms(d: date) -> int:
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)


def _okx_pagine(net: Rete, url: str, params: dict, cur: str, da: date, ts=lambda r: r[0], pagine: int = 20) -> list:
    """Pagine OKX all'indietro (100 righe, cursore `after`/`end` = più vecchie di) fino a `da`; al massimo `pagine` pagine."""
    rows, c = [], None
    for _ in range(pagine):
        j = net.json(url, dict(params, **({cur: c} if c else {}))) or {}
        if str(j.get("code", "0")) != "0":
            raise RuntimeError(f"OKX {j.get('code')}: {str(j.get('msg'))[:60]}")
        d = j.get("data") or []
        if not d:
            break
        rows += d
        c = ts(d[-1])
        if int(c) < _ms(da) or len(d) < 100:
            break
    return rows


def scarica_okx_candele(net: Rete, inst: str, da: date, oggi: date) -> pd.DataFrame:
    """Candele giornaliere UTC (1Dutc) chiuse di OKX: spot X-USDT (volume in moneta) o perp X-USDT-SWAP (volCcy in moneta).
    Senza taker buy (tbv vuoto): servono solo i prezzi."""
    rows = _okx_pagine(net, OKX_CANDLES, {"instId": inst, "bar": "1Dutc", "limit": 100}, "after", da)
    if not rows:
        return _klines([])
    x = pd.DataFrame([r[:9] for r in rows], columns=["t", "open", "high", "low", "close", "vol", "volCcy", "volQuote", "confirm"])
    x = x[x["confirm"] == "1"]
    idx = pd.DatetimeIndex(pd.to_datetime(pd.to_numeric(x["t"]), unit="ms").dt.normalize().values, name="date")
    out = pd.DataFrame({k: pd.to_numeric(x[k]).values for k in ("open", "high", "low", "close")}, index=idx)
    out["volume"] = pd.to_numeric(x["volCcy"] if inst.endswith("-SWAP") else x["vol"]).values
    out["tbv"] = np.nan
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out[(out.index.date >= da) & (out.index.date < oggi)]


def scarica_okx_taker(net: Rete, inst: str, da: date, oggi: date) -> pd.DataFrame:
    """Volumi taker del perp OKX per giorno UTC (rubik taker-volume-contract, period 1Dutc, unit 0 = moneta): volume = acquisti +
    vendite, tbv = acquisti, come le klines Binance (il flusso pf14z usa solo il rapporto). Storia ~1440 giorni con le pagine
    (controllo del 25/11/2026: dal 17/12/2022, senza buchi, anche per BTC)."""
    rows = _okx_pagine(net, OKX_TAKER, {"instId": inst, "period": "1Dutc", "unit": "0", "limit": 100}, "end", da)
    if not rows:
        return pd.DataFrame(columns=["volume", "tbv"], index=pd.DatetimeIndex([], name="date"))
    x = pd.DataFrame([r[:3] for r in rows], columns=["t", "sell", "buy"])
    idx = pd.DatetimeIndex(pd.to_datetime(pd.to_numeric(x["t"]), unit="ms").dt.normalize().values, name="date")
    s, b = pd.to_numeric(x["sell"]).values, pd.to_numeric(x["buy"]).values
    out = pd.DataFrame({"volume": s + b, "tbv": b}, index=idx)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out[(out.index.date >= da) & (out.index.date < oggi)]


def scarica_okx_perp(net: Rete, inst: str, da: date, oggi: date) -> pd.DataFrame:
    """Perp OKX nello stesso formato del perp Binance: prezzi dalle candele, volume e taker buy dai volumi taker."""
    px = scarica_okx_candele(net, inst, da, oggi)[["open", "high", "low", "close"]]
    tk = scarica_okx_taker(net, inst, da, oggi)
    out = px.join(tk, how="outer")
    return out[out["close"].notna()][COLS]


def scarica_okx_funding(net: Rete, inst: str, da: date, oggi: date) -> pd.DataFrame:
    """Funding OKX giornaliero (somma dei realizzati): l'API dà solo ~3 mesi; la cache conserva quelli già scaricati."""
    rows = _okx_pagine(net, OKX_FUND, {"instId": inst, "limit": 100}, "after", da, ts=lambda r: r["fundingTime"], pagine=10)
    if not rows:
        return pd.DataFrame(columns=["funding", "source"], index=pd.DatetimeIndex([], name="date"))
    x = pd.DataFrame(rows)
    r = pd.to_numeric(x["realizedRate"].replace("", None), errors="coerce").fillna(pd.to_numeric(x["fundingRate"], errors="coerce"))
    d = pd.to_datetime(pd.to_numeric(x["fundingTime"]), unit="ms").dt.normalize()
    out = r.groupby(d.values).sum().to_frame("funding").assign(source="okx")
    out.index = pd.DatetimeIndex(out.index, name="date")
    return out[(out.index.date >= da) & (out.index.date < oggi)].sort_index()


# ------------------------------------------------------------------ riserva viva per i perp senza spot (archivio in ritardo)
def scarica_bitget_candele(net: Rete, sym: str, da: date, oggi: date) -> pd.DataFrame:
    """Candele giornaliere UTC (1Dutc) chiuse del perp USDT di Bitget, ultime 10: solo prezzi e volume in moneta (tbv vuoto).
    La candela del giorno in corso arriva insieme alle altre e si toglie con la data."""
    j = net.json(BITGET_CANDLES, {"symbol": sym, "productType": "usdt-futures", "granularity": "1Dutc", "limit": 10}) or {}
    if str(j.get("code", "00000")) != "00000":
        raise RuntimeError(f"Bitget {j.get('code')}: {str(j.get('msg'))[:60]}")
    rows = j.get("data") or []
    if not rows:
        return _klines([])
    x = pd.DataFrame([r[:6] for r in rows], columns=["t", "open", "high", "low", "close", "volume"])
    idx = pd.DatetimeIndex(pd.to_datetime(pd.to_numeric(x["t"]), unit="ms").dt.normalize().values, name="date")
    out = pd.DataFrame({k: pd.to_numeric(x[k]).values for k in ("open", "high", "low", "close", "volume")}, index=idx)
    out["tbv"] = np.nan
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out[(out.index.date >= da) & (out.index.date < oggi)]


def _perp_vivo(perp: pd.DataFrame | None) -> pd.DataFrame | None:
    pp = None if perp is None or not len(perp) else perp[perp["volume"] > 0]
    return pp if pp is not None and len(pp) else None


def scarica_riserva(net: Rete, c: dict, perp: pd.DataFrame | None, dom: date, oggi: date) -> tuple[pd.DataFrame | None, str | None, str | None]:
    """Perp Binance senza spot con l'archivio fermo prima della domenica `dom` (il file giornaliero della domenica esce il lunedì
    verso le 08–13 UTC, il giro è alle 00:06): candele chiuse dei giorni mancanti dal perp della stessa moneta su una fonte viva,
    OKX (c["okx"]) e poi Bitget (c["bitget"]). Solo prezzi: il flusso resta quello dell'archivio fino al sabato, come per le monete
    con lo spot (radar.weekly.live_flow è ritardato di un giorno). Controlli: l'ultimo giorno dell'archivio deve esserci anche
    nella riserva con la chiusura entro RISERVA_TOLL (altra scala o moneta omonima = scartata); tutti i giorni fino a `dom`
    presenti e con volume. Ritorna (candele dopo l'ultimo giorno dell'archivio, fonte, None) oppure (None, None, motivo);
    (None, None, None) se la riserva non serve (archivio già alla domenica) o il perp è fermo da oltre RISERVA_GIORNI."""
    pp = _perp_vivo(perp)
    fin = pd.Timestamp(dom)
    if pp is None or pp.index[-1] >= fin or (fin - pp.index[-1]).days > RISERVA_GIORNI:
        return None, None, None
    last = pp.index[-1]
    fonti = [(k, fn) for k, fn in (("okx", scarica_okx_candele), ("bitget", scarica_bitget_candele)) if c.get(k)]
    if not fonti:
        return None, None, "nessuna fonte di riserva: perp né su OKX né su Bitget"
    note = []
    for k, fn in fonti:
        try:
            x = fn(net, c[k], last.date(), oggi)
        except ReteNonDisponibile:
            raise
        except Exception as e:  # noqa: BLE001   una fonte rotta non ferma il giro: si prova la successiva
            note.append(f"riserva {k} non disponibile ({type(e).__name__})")
            continue
        x = x[x["volume"] > 0] if len(x) else x
        if last not in x.index:
            note.append(f"riserva {k} senza la candela del {last:%d/%m}: non confrontabile con l'archivio")
            continue
        sc = float(x.loc[last, "close"]) / float(pp.loc[last, "close"]) - 1
        if not np.isfinite(sc) or abs(sc) > RISERVA_TOLL:
            note.append(f"riserva {k} scartata: chiusura del {last:%d/%m} diversa del {abs(sc) * 100:.1f}% dall'archivio")
            continue
        new = x[x.index > last]
        if any(d not in new.index for d in pd.date_range(last + pd.Timedelta(days=1), fin)):
            note.append(f"riserva {k} senza la candela del {fin:%d/%m}")
            continue
        return new[COLS], k, None
    return None, None, "; ".join(note)


# ------------------------------------------------------------------ cache
def _rd(p: Path) -> pd.DataFrame | None:
    try:
        return pd.read_csv(p, index_col=0, parse_dates=True) if p.exists() else None
    except Exception:  # noqa: BLE001   cache illeggibile = assente
        return None


def _merge(old: pd.DataFrame | None, new: pd.DataFrame | None) -> pd.DataFrame | None:
    if old is None or not len(old):
        return new
    if new is None or not len(new):
        return old
    out = pd.concat([old, new])
    return out[~out.index.duplicated(keep="last")].sort_index()


def _seed(t: str, kind: str, seed_dir: Path | None) -> pd.DataFrame | None:
    """File dello studio (già in git, stesso formato e stessa scala dei prezzi): punto di partenza se la cache manca.
    Moneta con il simbolo cambiato dopo lo studio (STORIA): i file del ticker di prima, fino al giorno prima del cambio; da lì
    in poi aggiorna_moneta scarica il simbolo di oggi e la cache prende il nome del ticker nuovo (la storia resta raccordata,
    come POL con la storia di MATIC nei file dello studio)."""
    if seed_dir is None:
        return None
    x = _rd(Path(seed_dir) / f"{t}_{kind}.csv.gz")
    if x is None and t in STORIA:
        prima, dal = STORIA[t]
        x = _rd(Path(seed_dir) / f"{prima}_{kind}.csv.gz")
        if x is not None:
            x = x[x.index < pd.Timestamp(dal)]
    if x is not None and kind == "funding" and "source" not in x:
        x = x.assign(source="binance")
        x.loc[x.index >= pd.Timestamp("2026-11-01"), "source"] = "okx"   # novembre 2026 nello studio = OKX
    return x


def cache_moneta(c: dict, cache: Path, da: date, seed_dir: Path | None = SEED_DIR) -> dict:
    """Solo la cache su disco (o i file dello studio), senza rete."""
    lim = pd.Timestamp(max(da, date.fromisoformat(c["da"])) if c.get("da") else da)
    out = {}
    for kind in ("spot", "perp", "funding"):
        x = _rd(Path(cache) / _nome_cache(c, kind))
        x = _seed(c["ticker"], kind, None if c.get("fonte") == "okx" else seed_dir) if x is None else x
        out[kind] = None if x is None or (kind == "spot" and not (c.get("spot") or c.get("spot_okx"))) else x[x.index >= lim]
    return out | {"errore": None}


def _nome_cache(c: dict, kind: str) -> str:
    """File di cache per moneta e fonte: le serie OKX hanno un nome a parte (scala e simboli diversi da Binance)."""
    return f"{c['ticker']}_{'okx_' if c.get('fonte') == 'okx' else ''}{kind}.csv.gz"


def _scarica(net: Rete, c: dict, kind: str, a: date, oggi: date) -> pd.DataFrame | None:
    okx = c.get("fonte") == "okx"
    if kind == "spot":
        if c.get("spot"):
            return scarica_spot(net, c["spot"], a, oggi)
        return scarica_okx_candele(net, c["spot_okx"], a, oggi) if c.get("spot_okx") else None
    if kind == "perp":
        if okx:
            return scarica_okx_perp(net, c["perp"], a, oggi)
        new = scarica_perp(net, c["perp"], a, oggi)
        if new is not None and len(new) and c.get("div", 1) != 1:   # come lo studio (crypto/build.py scale): stessa scala dei file seme
            new[["open", "high", "low", "close"]] = new[["open", "high", "low", "close"]] / c["div"]
            new[["volume", "tbv"]] = new[["volume", "tbv"]] * c["div"]
        return new
    return scarica_okx_funding(net, c["perp"], a, oggi) if okx else scarica_funding(net, c, a, oggi)


def aggiorna_moneta(net: Rete, c: dict, cache: Path, oggi: date, da: date, seed_dir: Path | None = SEED_DIR) -> dict:
    """Serie spot, perp e funding di una moneta dalla cache, scaricando solo i giorni mancanti. Fonte Binance (prezzi perp divisi
    per c["div"] e volumi moltiplicati: 1000PEPEUSDT -> unità di PEPE, come i file dello studio) oppure OKX (c["fonte"] == "okx":
    candele, volumi taker e funding OKX; spot Binance se c'è). Ritorna {"spot", "perp", "funding", "errore"}: con un errore si
    usa la cache. Moneta senza perp (c["perp"] vuoto): niente da scaricare."""
    cache.mkdir(parents=True, exist_ok=True)
    t, out, err = c["ticker"], {}, None
    okx = c.get("fonte") == "okx"
    seed_dir = None if okx else seed_dir          # i file dello studio per le monete OKX non hanno il taker buy
    lim = pd.Timestamp(max(da, date.fromisoformat(c["da"])) if c.get("da") else da)
    for kind in ("spot", "perp", "funding"):
        p = cache / _nome_cache(c, kind)
        old = _rd(p)
        if old is None:
            old = _seed(t, kind, seed_dir)
        if old is not None:
            old = old[old.index >= lim]
        has = bool(c.get("spot") or c.get("spot_okx")) if kind == "spot" else bool(c.get("perp"))
        if not has:
            out[kind] = None
            continue
        try:
            if kind == "spot":
                a = (old.index.max().date() - timedelta(days=2)) if old is not None and len(old) else lim.date()
            elif kind == "perp":
                back = 3 if okx else 10
                a = (old.index.max().date() - timedelta(days=back)) if old is not None and len(old) else lim.date()
            elif okx:
                a = (old.index.max().date() - timedelta(days=3)) if old is not None and len(old) else lim.date()
            else:
                ob = old[old["source"] == "binance"] if old is not None and "source" in old else old
                a = (ob.index.max().date() - timedelta(days=45)) if ob is not None and len(ob) else lim.date()
            a = max(a, lim.date())
            new = _scarica(net, c, kind, a, oggi) if (kind == "funding" or a < oggi - timedelta(days=1)) else None
            # funding provvisorio già in cache: _merge lo sostituisce giorno per giorno con quello nuovo (archivio del mese appena
            # pubblicato o fonte viva); i giorni che la fonte viva non restituisce più restano, non diventano buchi
        except ReteNonDisponibile:
            raise
        except Exception as e:  # noqa: BLE001
            err = f"{kind}: {type(e).__name__}: {str(e)[:80]}"
            new = None
        x = _merge(old, new)
        if x is not None and len(x):
            x = x[x.index >= lim]
            if new is not None and len(new):
                x.round(10).to_csv(p, compression={"method": "gzip", "mtime": 0})   # mtime fisso: stessa impronta se i dati non cambiano
        out[kind] = x
    out["errore"] = err
    return out


# ------------------------------------------------------------------ feature (= research/w32_asset2/crypto/counts.py feats)
def _z(s: pd.Series, n: int) -> pd.Series:
    return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()


def feats(spot: pd.DataFrame | None, perp: pd.DataFrame | None, fund: pd.DataFrame | None, fine: date | None = None,
          riserva: pd.DataFrame | None = None) -> pd.DataFrame | None:
    """Giornaliero per radar.weekly: prezzi dallo spot (dal perp dove manca), pf14z dal perp con taker buy, funding (ffill 3 giorni).
    Come lo studio; in più dal vivo la fine è l'ultimo giorno dei prezzi (il perp dell'archivio arriva un giorno dopo: il flusso
    usato dalla domenica arriva fino al sabato). Un perp fermo da oltre 7 giorni (delistato) chiude la serie come nello studio.
    Giorni a volume zero tolti (prezzi congelati dopo un delisting).
    `riserva` (scarica_riserva): solo senza spot, prezzi dei giorni dopo l'ultimo del perp; niente flusso da quei giorni."""
    sp = None if spot is None or not len(spot) else spot[spot["volume"] > 0]
    pp = None if perp is None or not len(perp) else perp[perp["volume"] > 0]
    sp = sp if sp is None or len(sp) else None
    pp = pp if pp is None or len(pp) else None
    if sp is None and pp is None:
        return None
    rs = None
    if riserva is not None and len(riserva) and sp is None:
        rs = riserva[(riserva["volume"] > 0) & (riserva.index > pp.index[-1])]
        rs = rs if len(rs) else None
    end = max(x.index[-1] for x in (sp, pp, rs) if x is not None)
    if pp is not None and end - pp.index[-1] > pd.Timedelta(days=7):
        end = pp.index[-1]
    if fine is not None:
        end = min(end, pd.Timestamp(fine))
    idx = pd.date_range(min(x.index[0] for x in (sp, pp) if x is not None), end)
    px = pd.DataFrame(index=idx, columns=["open", "high", "low", "close"], dtype=float)
    if pp is not None:
        px = pp[["open", "high", "low", "close"]].reindex(idx)
    if sp is not None:
        px = sp[["open", "high", "low", "close"]].reindex(idx).combine_first(px)
    if rs is not None:
        px = px.combine_first(rs[["open", "high", "low", "close"]].reindex(idx))
    f = px.copy()
    if pp is not None:
        q = pp.reindex(idx)
        d = 2 * q["tbv"] - q["volume"]
        f["pf14z"] = _z(d.rolling(14).sum() / q["volume"].rolling(14).sum(), 180)
    else:
        f["pf14z"] = np.nan
    fu = fund["funding"] if fund is not None and len(fund) else pd.Series(dtype=float)
    f["funding"] = pd.to_numeric(fu, errors="coerce").reindex(idx).ffill(limit=3)
    return f[f["close"].notna()]


# ------------------------------------------------------------------ W3.2: stato, cancello
def _trades(o: dict) -> list[dict]:
    return o["trades"] + ([dict(o["open"])] if o["open"] else [])


def cancello(f_btc: pd.DataFrame, start: str = TRX_START) -> pd.Series:
    """Cancello di Q4 alle domeniche: +1/-1 se W3.2 su BTC (dal `start`) è in posizione (entrata ≤ domenica < uscita: un'uscita
    decisa quella domenica conta ancora) o vi entra quel giorno (segnale della domenica); 0 altrimenti."""
    f = f_btc[f_btc["close"].notna()]
    o = W.simulate(f, start=start)
    sun = f.index[f.index.dayofweek == 6]
    g = pd.Series(0, index=sun)
    for t in _trades(o):
        a, sd = pd.Timestamp(t["entry"]), (1 if t["side"] == "long" else -1)
        b = pd.Timestamp(t["exit"]) if t.get("exit") else sun[-1] + pd.Timedelta(days=1)
        g[(g.index >= a) & (g.index < b)] = sd
        if pd.Timestamp(t["signal"]) in g.index:
            g[pd.Timestamp(t["signal"])] = sd
    if o["pending"] and o["pending"]["kind"] == "enter":
        g[pd.Timestamp(o["pending"]["date"])] = int(o["pending"]["arg"])
    return g


def simula_con_cancello(f: pd.DataFrame, gate: pd.Series, start: str = TRX_START) -> dict:
    """radar.weekly.simulate invariato con gli ingressi filtrati dal cancello (come research/w32_asset2/lib.py csim): le candele
    settimanali sono quelle di weekly_bars, con long/short veri solo se il cancello è nello stesso verso. weekly.py non cambia: la
    funzione weekly_bars del modulo si sostituisce solo per la durata della chiamata."""
    orig = W.weekly_bars

    def wb(ff):
        w = orig(ff)
        g = gate.reindex(w.index).fillna(0)
        w["long"] = w["long"] & (g > 0)
        w["short"] = w["short"] & (g < 0)
        return w
    W.weekly_bars = wb
    try:
        return W.simulate(f, start=start)
    finally:
        W.weekly_bars = orig


def condizioni(w: pd.DataFrame) -> dict:
    """Condizioni di W3.2 all'ultima candela settimanale chiusa (stesse formule di weekly_bars/evaluate)."""
    wk = w.iloc[-1]
    e20_up = bool(wk["ema20"] > w["ema20"].iloc[-2]) if len(w) > 1 else None
    sma_dn = bool(wk["sma"] < w["sma"].iloc[-5]) if len(w) > 4 else None
    up = bool(wk["close"] > wk["sma"]) and bool(e20_up)
    dn = bool(wk["close"] < wk["sma"]) and bool(sma_dn) and e20_up is False
    fl = None if pd.isna(wk["flow"]) else round(float(wk["flow"]), 2)
    fu = wk["fund7"]
    return {"px_sma": 1 if wk["close"] > wk["sma"] else -1, "ema20": 1 if e20_up else -1, "sma_dn": sma_dn,
            "ema21": 1 if wk["close"] > wk["ema21"] else -1, "flow": fl, "f1": bool(wk["f1_ok"]),
            "macd": bool(wk["macd"] > wk["macd_sig"] and wk["macd"] > 0), "eta": int(wk["trend_age"]),
            "regime": "long" if up else "short" if dn else "neutro", "c_long": bool(wk["long"]), "c_short": bool(wk["short"]),
            "close": float(wk["close"]), "sma": float(wk["sma"]), "ema21_v": float(wk["ema21"]),
            "fund7": None if pd.isna(fu) else round(float(fu), 6),
            "dist": {"long": bool(wk["dist_long"]), "short": bool(wk["dist_short"])}}


def _exit_px(f: pd.DataFrame, t: dict) -> float | None:
    """Prezzo d'uscita come in simulate, senza l'arrotondamento a 0,01 (inutile sotto 1 $): apertura del giorno per EMA 21 e
    distribuzione, livello dello stop (o apertura se peggiore) per stop e trailing; slittamento 0,1% incluso."""
    if not t.get("exit"):
        return None
    sg, o = (1 if t["side"] == "long" else -1), float(f.loc[pd.Timestamp(t["exit"]), "open"])
    if t.get("reason") in ("stop", "trail"):
        o = min(o, t["stop"]) if sg > 0 else max(o, t["stop"])
    return o * (1 - W.SLIP * sg)


def _entry_px(f: pd.DataFrame, t: dict) -> float:
    sg = 1 if t["side"] == "long" else -1
    return float(f.loc[pd.Timestamp(t["entry"]), "open"]) * (1 + W.SLIP * sg)


def _r(x, n=5):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), n)


def _px(x, cifre: int = 6):
    """Prezzo per le righe pubblicate: `cifre` cifre significative e mai meno di 6 decimali. Sopra 0,1 $ non cambia niente
    (75764.123457); sotto, i 6 decimali fissi lasciavano una cifra sola (SHIB 4,83516e-06 -> 5e-06, controllo C3 del 04/12/2026)."""
    if x is None:
        return None
    x = float(x)
    if not np.isfinite(x):
        return None
    if x == 0:
        return 0.0
    return round(x, max(6, cifre - 1 - int(np.floor(np.log10(abs(x))))))


def _sett(entry: str, dom: date) -> int:
    """Chiusure settimanali dall'ingresso (lunedì) alla domenica `dom` compresa."""
    return max(0, ((dom - date.fromisoformat(entry)).days + 1) // 7)


# ------------------------------------------------------------------ scanner: una moneta
def stato_moneta(f: pd.DataFrame | None, dom: date) -> dict:
    """Stato W3.2 (parametri di BTC) alla chiusura della domenica `dom`, con le decisioni di quella domenica già applicate:
    lato = posizione dal lunedì; evento = ingresso (segnale della domenica), uscita (decisa la domenica o trailing in settimana)."""
    if f is None or not len(f):
        return {"lato": None, "nd": "dati non disponibili"}
    f = f[f.index <= pd.Timestamp(dom)]
    if not len(f) or f.index[-1] < pd.Timestamp(dom):
        return {"lato": None, "nd": f"dati fermi al {f.index[-1].date() if len(f) else '–'}"}
    w = W.weekly_bars(f)
    ok = w[w["sma"].notna() & w["flow"].notna()]
    if ok.empty or ok.index[0] >= pd.Timestamp(dom):
        if w["sma"].notna().sum() == 0:
            return {"lato": None, "nd": f"storia breve: {len(w)} settimane di prezzi, ne servono 40 (SMA 40 settimane)"}
        n_fl = int(f["pf14z"].notna().sum()) if "pf14z" in f else 0
        return {"lato": None, "nd": f"flusso perp non calcolabile: {n_fl} giorni validi di taker buy (servono 14 + 90 giorni)"}
    with np.errstate(divide="ignore", invalid="ignore"):   # prezzi sotto 0,005 $: entry_px di simulate arrotondato a 0 (campo move, non usato)
        o = W.simulate(f, start=str((ok.index[0] + pd.Timedelta(days=1)).date()))
    c = condizioni(w)
    c["dsma"] = round((c.pop("close") / c.pop("sma") - 1) * 100, 1)
    c.pop("ema21_v")
    out = {"lato": "flat", "evento": None, "cond": c, "ult": _px(float(f["close"].iloc[-1]))}
    if "funding" in f:   # weekly_bars conta zero i giorni senza funding: qui lo si dichiara (ffg = giorni validi su 7)
        fg = int(f["funding"][f.index > pd.Timestamp(dom) - pd.Timedelta(days=7)].notna().sum())
        if fg < 7:
            out["ffg"] = fg
        if fg == 0:
            c["fund7"] = None   # n.d., non 0,000%: il controllo della distribuzione non è valutabile
    op, pe = o["open"], o["pending"]
    if op:
        sg = 1 if op["side"] == "long" else -1
        px0 = _entry_px(f, op)
        last = float(f["close"].iloc[-1])
        tr = float(op["trail"]) if op.get("trail") else None
        out.update(lato=op["side"], ing=op["entry"], sig=op["signal"], sett=_sett(op["entry"], dom), px_in=_px(px0),
                   trail=_px(tr), mv=round((last / px0 - 1) * sg * 100, 1),
                   du=round((last - tr) / last * sg * 100, 1) if tr and last else None)
        if tr and px0:   # distanza dello stop dall'ingresso sui valori NON arrotondati: da qui d_stop_in e lev_max
            out["d_in"] = _r((px0 - tr) / px0 * sg, 6)
        if pe and pe["kind"] == "exit":
            out.update(lato="flat", evento="uscita", motivo=MOTIVO_BREVE.get(pe["arg"], pe["arg"]), da=op["side"])
            if pe["arg"] == "dist":
                out["usc_dist"] = str(dom + timedelta(days=1))
    elif pe and pe["kind"] == "enter":
        out.update(lato="long" if pe["arg"] > 0 else "short", evento="ingresso", sig=pe["date"], sett=0)
        wk = w.iloc[-1]   # ingresso al lunedì: distanza dello stop iniziale stimata sulla chiusura della domenica (2,5 ATRw)
        if wk["close"] > 0 and np.isfinite(wk["atr"]):
            out["d0"] = _r(W.STOP_K * float(wk["atr"]) / float(wk["close"]), 6)
    last = o["trades"][-1] if o["trades"] else None
    if out["evento"] is None and last and last["reason"] in ("trail", "stop") and pd.Timestamp(last["exit"]) > pd.Timestamp(dom) - pd.Timedelta(days=7):
        out.update(evento="uscita", motivo=MOTIVO_BREVE.get(last["reason"], last["reason"]), da=last["side"], uscita=last["exit"],
                   px_out=_px(_exit_px(f, last)))   # prezzo d'uscita del trade (solo informativo: registro sulla carta)
    if "usc_dist" not in out and last and last["reason"] == "dist":
        out["usc_dist"] = last["exit"]   # ultima operazione chiusa per distribuzione: campi_funding la tiene solo se provvisoria
    return out


def fonte_funding(fund: pd.DataFrame | None, dom: date, okx: bool = False) -> dict:
    """Da dove viene il funding dei 7 giorni che fanno fund7 alla domenica `dom`: ff = "binance" (archivio mensile), "okx" o
    "bitget" (giorni non ancora archiviati: provvisori, l'archivio li sostituisce al primo giro dopo la pubblicazione del mese),
    più fonti unite da "+", None se in quei giorni non c'è funding. ff_dal = primo giorno provvisorio (dopo l'ultimo
    dell'archivio); ff_manc = giorni dopo l'archivio, fino a `dom`, senza funding da nessuna fonte (solo se ce ne sono: per
    radar.weekly valgono zero). Per una moneta su fonte OKX (`okx`) il funding OKX è il dato definitivo: nessun ff_dal né
    ff_manc. Una serie senza la colonna source (file dello studio, cache vecchie) conta come archivio. I 3 giorni portati
    avanti come in feats."""
    out = {"ff": None}
    if fund is None or not len(fund) or "funding" not in fund:
        return out
    fin = pd.Timestamp(dom)
    x = fund[(fund.index <= fin) & pd.to_numeric(fund["funding"], errors="coerce").notna().values]
    if not len(x):
        return out
    src = x["source"].fillna("binance").astype(str) if "source" in x else pd.Series("okx" if okx else "binance", index=x.index)
    src = src[~src.index.duplicated(keep="last")].sort_index()
    g = src.reindex(pd.date_range(fin - pd.Timedelta(days=9), fin)).ffill(limit=3).iloc[-7:].dropna()
    out["ff"] = "+".join(sorted(set(g))) or None
    if not okx:
        bn = src[src == "binance"]
        pr = src[src != "binance"]
        pr = pr[pr.index > bn.index[-1]] if len(bn) else pr
        if len(pr):
            out["ff_dal"] = str(pr.index[0].date())
        if len(bn):   # giorni dopo l'archivio senza funding da nessuna fonte: per il motore valgono zero
            manc = len(pd.date_range(bn.index[-1] + pd.Timedelta(days=1), fin).difference(src.index))
            if manc:
                out["ff_manc"] = manc
    return out


def campi_funding(st: dict, fund: pd.DataFrame | None, dom: date, okx: bool = False) -> dict:
    """Fonte del funding sulla riga (fonte_funding) e uscite per distribuzione provvisorie: usc_provv = True con usc_dist (giorno
    dell'uscita, il lunedì) quando l'ultima uscita della moneta, quella decisa questa domenica oppure l'ultima operazione chiusa,
    è per distribuzione su funding non ancora d'archivio (domenica della decisione ≥ ff_dal) o, per quella di questa domenica,
    incompleto (ffg). Vale per la riga flat, per l'ingresso nuovo e per la posizione riaperta dopo quell'uscita: con il funding
    Binance del mese, che arriva dopo, l'uscita può sparire o cambiare data (controllo C3 del 04/12/2026: 5 stati su 90).
    Un'uscita decisa su funding d'archivio non porta né usc_provv né usc_dist. Le righe senza stato restano come sono."""
    if st.get("lato") is None:
        return st
    info = fonte_funding(fund, dom, okx)
    st.update(info)
    ud = st.pop("usc_dist", None)
    if ud:
        decisa = str(date.fromisoformat(ud) - timedelta(days=1))
        if (info.get("ff_dal") and decisa >= info["ff_dal"]) or (decisa == str(dom) and st.get("ffg") is not None):
            st.update(usc_provv=True, usc_dist=ud)
    return st


def lev_max(d: float | None) -> float | None:
    """Leva massima compatibile con lo stop (research/emergenti/README.md §6): 1/(d + 0,05) arrotondata per difetto a 0,5, tetto
    10, minimo 0; sotto 1 la cifra con una decimale (per difetto). d = distanza dello stop dal prezzo d'ingresso in frazione;
    stop oltre l'ingresso dalla parte del guadagno (d ≤ −0,05) = tetto."""
    if d is None or not np.isfinite(d):
        return None
    x = d + 0.05
    if x <= 0:
        return 10.0
    lv = 1 / x
    if lv >= 10:
        return 10.0
    if lv >= 1:
        return float(np.floor(lv * 2 + 1e-9) / 2)
    return max(0.0, float(np.floor(lv * 10 + 1e-9) / 10))


def campi_posizione(r: dict) -> dict:
    """Campi informativi delle righe in posizione (lato long/short): d_stop_in (% dello stop dal prezzo d'ingresso: trailing
    attuale; per un ingresso del lunedì lo stop iniziale stimato), lev_max, btc_sig (verso di W3.2 su BTC alla domenica del
    segnale della moneta: "stesso", "opposto", None se BTC flat o ignoto), top100 (rank attuale ≤ 100).
    La distanza è d_in di stato_moneta (calcolata prima di arrotondare i prezzi); dai prezzi pubblicati solo per le righe
    salvate prima che d_in esistesse."""
    if r.get("lato") not in ("long", "short"):
        return r
    sg = 1 if r["lato"] == "long" else -1
    px, tr = r.get("px_in"), r.get("trail")
    d = r["d_in"] if r.get("d_in") is not None else (px - tr) / px * sg if px and tr is not None else r.get("d0")
    g = r.get("g")
    r.update(d_stop_in=None if d is None else round(d * 100, 1), lev_max=lev_max(d),
             btc_sig=None if g not in ("long", "short") else "stesso" if g == r["lato"] else "opposto",
             top100=bool(r.get("rk") and r["rk"] <= 100))
    return r


def _arricchisci(out: dict | None) -> bool:
    """Aggiunge i campi di campi_posizione alle righe in posizione che non li hanno (risultati salvati prima del 27/11/2026)."""
    n = 0
    for r in (out or {}).get("righe") or []:
        if r.get("lato") in ("long", "short") and "lev_max" not in r:
            campi_posizione(r)
            n += 1
    return n > 0


# ------------------------------------------------------------------ ingressi del lunedì: prezzo e stop appena noti (14/12/2026)
# Un ingresso deciso alla chiusura della domenica si esegue all'apertura del lunedì 00:00 UTC, che esiste da subito (mercato 24/7).
# Le regole non cambiano: prezzo d'ingresso e stop iniziale escono da radar.weekly.simulate (stato_moneta) sulle stesse candele
# più la sola apertura del lunedì; la settimana dopo il ricalcolo dà gli stessi numeri dall'archivio.
FONTE_APERTURA, FONTE_CHIUSURA = "apertura lunedì", "chiusura domenica"
APERTURA_TOLL = RISERVA_TOLL   # apertura del lunedì oltre il 2% dalla chiusura della domenica = altra scala o moneta omonima: scartata


def _apertura_righe(net: Rete, c: dict, lun: date) -> tuple[str, list]:
    """Una sola richiesta: candela di 1 ora che apre alle 00:00 UTC di `lun`, dalla fonte dei prezzi della moneta (spot Binance;
    altrimenti OKX spot o perp; altrimenti Bitget perp). Ritorna (fonte, [(ms, open)])."""
    ms = _ms(lun)
    if c.get("spot"):
        b = net.json(SPOT_API, {"symbol": c["spot"], "interval": "1h", "startTime": ms, "limit": 1}) or []
        return "binance", [(int(x[0]), float(x[1])) for x in b]
    inst = c.get("spot_okx") or (c.get("perp") if c.get("fonte") == "okx" else c.get("okx"))
    if inst:
        j = net.json(OKX_CANDLES, {"instId": inst, "bar": "1H", "after": ms + 3_600_000, "limit": 1}) or {}
        if str(j.get("code", "0")) != "0":
            raise RuntimeError(f"OKX {j.get('code')}: {str(j.get('msg'))[:60]}")
        return "okx", [(int(x[0]), float(x[1])) for x in j.get("data") or []]
    if c.get("bitget"):
        j = net.json(BITGET_CANDLES, {"symbol": c["bitget"], "productType": "usdt-futures", "granularity": "1H",
                                      "startTime": ms, "endTime": ms + 3_600_000, "limit": 1}) or {}
        if str(j.get("code", "00000")) != "00000":
            raise RuntimeError(f"Bitget {j.get('code')}: {str(j.get('msg'))[:60]}")
        return "bitget", [(int(x[0]), float(x[1])) for x in j.get("data") or []]
    return "", []


def prezzo_apertura(net: Rete, c: dict, lun: date, rif: float | None) -> tuple[float | None, str | None]:
    """Apertura del lunedì 00:00 UTC della moneta `c` (al più una richiesta). (prezzo, None) oppure (None, motivo). Controllo:
    entro APERTURA_TOLL dalla chiusura della domenica `rif` (stessa scala dei prezzi della riga)."""
    try:
        fonte, rows = _apertura_righe(net, c, lun)
    except ReteNonDisponibile:
        return None, "rete non disponibile"
    except Exception as e:  # noqa: BLE001   una fonte rotta non ferma il giro: resta la chiusura della domenica
        return None, f"apertura non disponibile ({type(e).__name__})"
    if not fonte:
        return None, "nessuna fonte dell'apertura"
    px = next((o for t, o in rows if t == _ms(lun)), None)
    if px is None or not np.isfinite(px) or px <= 0:
        return None, f"apertura del {lun:%d/%m} non ancora disponibile ({fonte})"
    if rif and rif > 0 and abs(px / rif - 1) > APERTURA_TOLL:
        return None, f"apertura {fonte} scartata: {abs(px / rif - 1) * 100:.1f}% dalla chiusura della domenica"
    return float(px), None


def ingresso_noto(f: pd.DataFrame | None, dom: date, px: float) -> dict | None:
    """Prezzo d'ingresso e stop iniziale di un ingresso deciso alla domenica `dom`, eseguito all'apertura `px` del lunedì: le stesse
    candele più il lunedì con la sola apertura (high = low = close = apertura), poi stato_moneta, cioè radar.weekly.simulate:
    px_in = apertura con lo slittamento dello 0,1% (come le righe aperte), trail = stop di W3.2 valido dal lunedì (stop iniziale
    2,5 ATRw dalla chiusura della domenica, a cricchetto con il trailing 2,5 ATRw dall'apertura), d_in prima di arrotondare.
    None se lo stato non è un ingresso del lunedì (dati mancanti o diversi)."""
    if f is None or not len(f) or px is None or not np.isfinite(px) or px <= 0:
        return None
    f = f[f.index <= pd.Timestamp(dom)]
    lun = pd.Timestamp(dom) + pd.Timedelta(days=1)
    if not len(f) or f.index[-1] != pd.Timestamp(dom):
        return None
    riga = pd.DataFrame({k: [np.nan] for k in f.columns}, index=pd.DatetimeIndex([lun], name=f.index.name))
    riga[["open", "high", "low", "close"]] = float(px)
    st = stato_moneta(pd.concat([f, riga]), lun.date())
    if st.get("lato") not in ("long", "short") or st.get("ing") != str(lun.date()):
        return None
    return {k: st[k] for k in ("lato", "px_in", "trail", "d_in") if st.get(k) is not None}


def completa_ingresso(r: dict, f: pd.DataFrame | None, dom: date, px: float | None, fonte: str) -> bool:
    """Riempie px_in, trail, d_in (e con campi_posizione d_stop_in, lev_max) di una riga con evento «ingresso», con la fonte del
    prezzo (px_fonte) e l'apertura usata (px_ap). La riga deve avere lo stesso lato calcolato da ingresso_noto."""
    if r.get("evento") != "ingresso" or r.get("lato") not in ("long", "short") or px is None:
        return False
    x = ingresso_noto(f, dom, px)
    if not x or x.pop("lato") != r["lato"] or "px_in" not in x or "trail" not in x:
        return False
    r.update(x, px_ap=_px(px), px_fonte=fonte)
    campi_posizione(r)
    return True


def prezzi_ingressi(rows: list[dict], dati: dict, net: Rete | None, dom: date) -> dict:
    """Per le righe con evento «ingresso» senza l'apertura vera: al più una richiesta per moneta (prezzo_apertura); se l'apertura
    non c'è, la chiusura della domenica dalle candele già scaricate (fonte «chiusura domenica», si riprova ai giri dopo).
    `dati` = {ticker: (moneta dell'universo, giornaliero di feats)}. Ritorna il conteggio per fonte e le note."""
    lun = dom + timedelta(days=1)
    cnt, note = {}, {}
    for r in rows:
        if r.get("evento") != "ingresso" or r.get("px_fonte") == FONTE_APERTURA or r["t"] not in dati:
            continue
        c, f = dati[r["t"]]
        if f is None or not len(f) or pd.Timestamp(dom) not in f.index:
            continue
        chiusa = float(f.loc[pd.Timestamp(dom), "close"])
        px, nota = prezzo_apertura(net, c, lun, chiusa) if net is not None else (None, "senza rete")
        ok = completa_ingresso(r, f, dom, px, FONTE_APERTURA) if px is not None else False
        if not ok and r.get("px_fonte") != FONTE_CHIUSURA:
            ok = completa_ingresso(r, f, dom, chiusa, FONTE_CHIUSURA)
            if nota:
                note[r["t"]] = nota
        if ok:
            cnt[r["px_fonte"]] = cnt.get(r["px_fonte"], 0) + 1
    return {"fonti": cnt, "note": note}


def completa_salvato(prev: dict | None, now: datetime, net: Rete | None = None, cache: Path = CACHE_DIR,
                     seed_dir: Path | None = SEED_DIR, universo: list[dict] | None = None) -> bool:
    """Giro orario su un risultato già salvato della settimana: ingressi del lunedì ancora senza apertura vera (risultato salvato
    prima di questo calcolo, o apertura non ancora disponibile) entro PROVV_FINO_GIORNI giorni dalla domenica. Dati dalla cache
    su disco (nessun download), una richiesta per moneta. Toglie out["importo"] dei risultati salvati prima del 14/12/2026 (solo %).
    True se qualcosa è cambiato."""
    if not prev or not prev.get("settimana"):
        return False
    cambiato = prev.pop("importo", None) is not None
    dom = date.fromisoformat(prev["settimana"])
    oggi = pd.Timestamp(now).date()
    if dom != ultima_domenica(now) or oggi > dom + timedelta(days=PROVV_FINO_GIORNI):
        return cambiato
    da_fare = [r for r in prev.get("righe") or [] if r.get("evento") == "ingresso" and r.get("lato") in ("long", "short")
               and r.get("px_fonte") != FONTE_APERTURA]
    if not da_fare:
        return cambiato
    try:
        mon = {c["ticker"]: c for c in (universo if universo is not None else universo_precedente(cache)["monete"])}
    except Exception:  # noqa: BLE001
        return cambiato
    dati = {}
    for r in da_fare:
        c = mon.get(r["t"])
        if not c or not c.get("perp"):
            continue
        s = cache_moneta(c, cache, oggi - timedelta(days=WINDOW_DAYS), seed_dir)
        dati[r["t"]] = (c, feats(s["spot"], s["perp"], s["funding"]))
    prima = [(r.get("px_fonte"), r.get("px_in")) for r in da_fare]
    ris = prezzi_ingressi(da_fare, dati, net or Rete(), dom)
    if [(r.get("px_fonte"), r.get("px_in")) for r in da_fare] != prima:
        SR.arricchisci(prev, None)
        prev.setdefault("dati", {})["ingressi"] = ris
        cambiato = True
    return cambiato


def _verso_btc(lato: str | None, btc: str | None) -> str | None:
    if lato in (None, "flat") or btc is None:
        return None
    return "BTC flat" if btc == "flat" else "stesso" if lato == btc else "opposto"


# ------------------------------------------------------------------ scanner: giro settimanale
def carica_universo(path: Path = UNIVERSO_FILE) -> list[dict]:
    return json.loads(Path(path).read_text())["monete"]


def _load(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text()) if p.exists() else None
    except Exception:  # noqa: BLE001
        return None


def calcola_scanner(universo: list[dict], net: Rete, now: datetime, cache: Path = CACHE_DIR, seed_dir: Path | None = SEED_DIR,
                    threads: int = THREADS) -> dict:
    """Scarica (solo i giorni mancanti) e calcola lo stato di tutte le monete alla domenica appena chiusa."""
    t0 = time.time()
    oggi = pd.Timestamp(now).date()
    dom = ultima_domenica(now)
    da = oggi - timedelta(days=WINDOW_DAYS)

    def uno(c):
        if not c.get("perp"):                      # nessun perp con taker buy: niente da scaricare
            return c, {"spot": None, "perp": None, "funding": None, "errore": None}, None
        s = aggiorna_moneta(net, c, cache, oggi, da, seed_dir)
        ris = None
        s["solo_perp"] = c.get("fonte") != "okx" and (s["spot"] is None or not len(s["spot"]))
        if s["solo_perp"]:                         # archivio fermo al sabato: domenica da OKX o Bitget (mai in cache)
            try:
                ris, s["ris"], s["ris_nota"] = scarica_riserva(net, c, s["perp"], dom, oggi)
            except ReteNonDisponibile:
                raise
            except Exception as e:  # noqa: BLE001
                s["ris_nota"] = f"riserva non riuscita ({type(e).__name__})"
        return c, s, feats(s["spot"], s["perp"], s["funding"], riserva=ris)
    with ThreadPoolExecutor(threads) as ex:
        res = list(ex.map(uno, universo))
    t_dl = time.time() - t0
    rows, errori, perp_ok, f_btc = [], [], 0, None
    attesa, ris_n, fermi = [], {}, []
    dati_t = {}
    for c, s, f in res:
        dati_t[c["ticker"]] = (c, f)
        st = stato_moneta(f, dom) if c.get("perp") else {"lato": None, "nd": c.get("nd") or "nessuna fonte dati"}
        if c["ticker"] == "BTC":
            f_btc = f
        if s["errore"]:
            errori.append(c["ticker"])
        pp = s.get("perp")
        if pp is not None and len(pp) and pp.index[-1] >= pd.Timestamp(dom) - pd.Timedelta(days=1):
            perp_ok += 1
        extra = {}
        pv = _perp_vivo(pp) if s.get("solo_perp") else None
        if pv is not None and 0 < (pd.Timestamp(dom) - pv.index[-1]).days <= RISERVA_GIORNI:
            attesa.append(c["perp"])               # domenica non ancora nell'archivio: si ricalcola quando arriva
            if s.get("ris"):
                extra["ris"] = s["ris"]            # chiusura della domenica da questa fonte viva, non dall'archivio
                ris_n[s["ris"]] = ris_n.get(s["ris"], 0) + 1
            else:
                fermi.append(c["ticker"])
                if st.get("lato") is None and st.get("nd", "").startswith("dati fermi"):
                    st["nd"] += f" (domenica non ancora nell'archivio Binance; {s.get('ris_nota') or 'riserva non disponibile'}: si riprova)"
        if c.get("perp"):
            campi_funding(st, s.get("funding"), dom, c.get("fonte") == "okx")
        if c.get("fonte") == "okx":
            fu = s.get("funding")
            extra["fo"] = "okx"
            extra["fq"] = str(fu.index[0].date()) if fu is not None and len(fu) else None   # funding OKX solo da questa data
        rows.append({"t": c["ticker"], "n": c.get("nome"), "cl": c.get("classe"), "rk": c.get("rank_oggi"),
                     "bg": bool(c.get("bitget")), "ok": bool(c.get("okx")), "q": c.get("scheda"), **st, **extra,
                     **({"err": s["errore"]} if s["errore"] else {})})
    if len(errori) > len(rows) / 2:   # rete in gran parte giù: meglio l'ultimo risultato completo che uno fatto di cache vecchie
        raise ReteNonDisponibile(f"dati non aggiornati per {len(errori)} monete su {len(rows)}")
    ingressi = prezzi_ingressi(rows, dati_t, net, dom)   # ingressi del lunedì: apertura vera (una richiesta per moneta nuova)
    btc = next((r["lato"] for r in rows if r["t"] == "BTC"), None)
    # cancello di Q4 (W3.2 su BTC in posizione alla domenica o vi entra quel giorno): concordanza della settimana e, per ogni
    # posizione, al segnale (registro delle scommesse)
    gate = pd.Series(dtype=int)
    if f_btc is not None and len(f_btc):
        try:
            w = W.weekly_bars(f_btc[f_btc.index <= pd.Timestamp(dom)])
            okw = w[w["sma"].notna() & w["flow"].notna()]
            gate = cancello(f_btc[f_btc.index <= pd.Timestamp(dom)], start=str((okw.index[0] + pd.Timedelta(days=1)).date()))
        except Exception:  # noqa: BLE001
            gate = pd.Series(dtype=int)
    gdir = lambda d: {1: "long", -1: "short", 0: "flat"}.get(int(gate.get(pd.Timestamp(d), 0))) if len(gate) else None  # noqa: E731
    g_dom = gdir(dom) or btc
    for r in rows:
        r["btc"] = _verso_btc(r["lato"], g_dom) if r["t"] != "BTC" else None
        if r.get("sig") and r["lato"] in ("long", "short"):
            r["g"] = gdir(r["sig"])
        campi_posizione(r)
    n_ok = sum(r["lato"] is not None for r in rows)
    cnt = {k: sum(r["lato"] == k for r in rows) for k in ("long", "short", "flat")} | {"nd": len(rows) - n_ok}
    in_ritardo = perp_ok < 0.9 * max(n_ok, 1)
    provv = in_ritardo or bool(attesa)
    nota = None
    if in_ritardo:
        nota = "Flusso perp dell'archivio non ancora completo per tutte le monete: risultato provvisorio, si ricalcola al prossimo giro."
    elif attesa:
        da_ris = ", ".join(f"{n} da {k.upper() if k == 'okx' else k.capitalize()}" for k, n in sorted(ris_n.items()))
        nota = (f"Risultato provvisorio: la domenica non è ancora nell'archivio Binance per {len(attesa)} monete senza spot"
                + (f" (chiusura {da_ris})" if da_ris else "") + (f"; senza dati della domenica: {', '.join(fermi)}" if fermi else "")
                + ". Si ricalcola quando l'archivio la pubblica.")
    fp = [r for r in rows if r.get("ff_dal")]
    funding = {"provv": len(fp), "provv_dal": min((r["ff_dal"] for r in fp), default=None),
               "nd": [r["t"] for r in rows if r.get("ffg") == 0], "parziale": [r["t"] for r in rows if (r.get("ffg") or 0) > 0],
               "buchi": [r["t"] for r in rows if r.get("ff_manc")],
               "usc_provv": [r["t"] for r in rows if r.get("usc_provv")]}
    return {"settimana": str(dom), "calcolato": pd.Timestamp(now).isoformat(timespec="minutes"), "n": len(rows), "conteggi": cnt,
            "nuovi": [r["t"] for r in rows if r.get("evento") == "ingresso"],
            "uscite": [r["t"] for r in rows if r.get("evento") == "uscita"], "btc": btc, "btc_cancello": g_dom, "provvisorio": provv,
            "finestra_giorni": WINDOW_DAYS, "righe": rows, "avviso": AVVISO,
            "dati": {"ritardo": False, "nota": nota, "attesa": attesa, "perp_in_ritardo": in_ritardo, "riserva": ris_n,
                     "fermi": fermi, "funding": funding, "ingressi": ingressi,
                     "errori": errori, "richieste": net.n, "mb": round(net.byte / 1e6, 2),
                     "secondi_download": round(t_dl, 1), "secondi": round(time.time() - t0, 1)}}


def _archivio_ha(net: Rete, simboli: list[str], giorno: date) -> bool:
    """Sonda leggera prima di ricalcolare un risultato provvisorio: l'archivio ha pubblicato il file giornaliero di `giorno`
    per almeno uno dei primi SONDA_PERP perp attesi? Errore di rete = non ancora (si riprova al giro dopo)."""
    for sym in simboli[:SONDA_PERP]:
        try:
            if net.get(f"{ARCHIVE}/daily/klines/{sym}/1d/{sym}-1d-{giorno:%Y-%m-%d}.zip") is not None:
                return True
        except Exception:  # noqa: BLE001
            return False
    return False


# versione del calcolo: un risultato salvato con un'altra versione si ricalcola al primo giro, e con lui la lista della settimana
# (aggiorna_universo). 2 = correzioni del 04/12/2026; 3 = TON/Gram con il simbolo di oggi (GRAM) e la storia raccordata, 05/12/2026
REGOLE = 3


def giro(f_btc: pd.DataFrame | None, data_dir: Path, now: datetime | None = None, net: Rete | None = None,
         cache: Path = CACHE_DIR, universo: list[dict] | None = None, seed_dir: Path | None = SEED_DIR) -> dict:
    """Giro dello scanner (_giro) più i campi informativi del 09/12/2026 (radar/scanner_registro.py): rel_btc e protetto sulle
    righe, esposizione, registro sulla carta (data/scanner_registro.json; riepilogo in out["registro_carta"], non salvato in
    scanner.json). Il registro non tocca il risultato dello scanner e un suo errore non rompe il giro."""
    now = now or datetime.now(timezone.utc)
    out = _giro(f_btc, data_dir, now, net, cache, universo, seed_dir)
    if out:
        rg = SR.giro(out, data_dir, f_btc, now)
        if rg:
            out["registro_carta"] = rg
        sg = SG.giro(out, data_dir, now, cache, seed_dir, universo)   # registro di tutti i segnali, solo %
        if sg:
            out["segnali"] = sg
    return out


def _giro(f_btc: pd.DataFrame | None, data_dir: Path, now: datetime | None = None, net: Rete | None = None,
          cache: Path = CACHE_DIR, universo: list[dict] | None = None, seed_dir: Path | None = SEED_DIR) -> dict:
    """Un giro orario: se c'è una settimana nuova completa (o l'ultimo risultato era provvisorio, entro 2 giorni dalla domenica)
    ricalcola e salva data/scanner.json; altrimenti restituisce il risultato salvato. Errori di rete: ultimo risultato + avviso.
    Un risultato della stessa settimana salvato con un'altra versione del calcolo (REGOLE) si ricalcola una volta.
    Provvisorio perché la domenica di alcuni perp senza spot non era ancora nell'archivio (dati.attesa): prima di ricalcolare una
    sonda di poche richieste guarda se l'archivio l'ha pubblicata; finché non c'è resta il risultato salvato.
    Se la lista della settimana ha ancora un simbolo da aggiornare (aggiorna_universo, meta "da_migrare") il risultato non porta
    la versione corrente: ogni giro riprova la lista (poche richieste) finché non riesce, poi ricalcola una volta.
    f_btc non serve allo scanner (BTC è una riga come le altre): serve solo a rel_btc (chiusure di BTC alle date d'ingresso)."""
    now = now or datetime.now(timezone.utc)
    data_dir = Path(data_dir)
    path = data_dir / "scanner.json"
    prev = _load(path)
    dom = ultima_domenica(now)

    def salvato():
        # campi nuovi sulle righe salvate, senza ricalcolo; ingressi del lunedì ancora senza apertura: una richiesta per moneta
        if _arricchisci(prev) | completa_salvato(prev, now, net, cache, seed_dir, universo) | SR.arricchisci(prev, f_btc):
            path.write_text(json.dumps(prev, ensure_ascii=False, separators=(",", ":"), default=str))
        return prev
    stessa = bool(prev) and prev.get("settimana") == str(dom)
    vecchie = stessa and prev.get("regole") != REGOLE
    if prev and not vecchie and ((stessa and (not prev.get("provvisorio")
                                              or pd.Timestamp(now).date() > dom + timedelta(days=PROVV_FINO_GIORNI)))
                                 or (prev.get("settimana") or "") > str(dom)):
        return salvato()
    net = net or Rete()
    if stessa and not vecchie:   # provvisorio, entro la finestra
        d0 = prev.get("dati") or {}
        if d0.get("attesa") and not d0.get("perp_in_ritardo") and not _archivio_ha(net, d0["attesa"], dom):
            return salvato()
    try:
        meta = None
        if universo is None:
            u = aggiorna_universo(net, now, cache)
            universo, meta = u["monete"], u["meta"]
            if meta.get("da_migrare") and stessa and prev.get("lista_in_sospeso") == REGOLE:
                return salvato()   # lista ancora da aggiornare: il risultato salvato è già quello che uscirebbe, niente ricalcolo
        out = calcola_scanner(universo, net, now, cache, seed_dir)
        if meta:
            out["universo"] = meta
    except Exception as e:  # noqa: BLE001
        print(f"[radar] scanner: aggiornamento non riuscito ({e!r}): resta l'ultimo risultato")
        base = prev or {"settimana": None, "righe": [], "conteggi": {}, "nuovi": [], "uscite": [], "avviso": AVVISO}
        nota = (f"Aggiornamento della settimana del {dom:%d/%m/%Y} non riuscito ({type(e).__name__}): "
                + (f"risultato della settimana del {date.fromisoformat(prev['settimana']):%d/%m/%Y}." if prev and prev.get("settimana")
                   else "nessun risultato salvato."))
        return dict(base, dati=dict(base.get("dati") or {}, ritardo=True, nota=nota, errore=f"{type(e).__name__}: {str(e)[:120]}"))
    # la versione del calcolo si scrive solo se anche la lista usata è a posto: con un simbolo ancora da aggiornare (una lista
    # degli exchange non ha risposto) il risultato resta "di un'altra versione" e il giro dopo riprova la lista; il calcolo si
    # rifà solo quando la lista è aggiornata (lista_in_sospeso = versione con cui questo risultato è già stato calcolato)
    if meta and meta.get("da_migrare"):
        out["lista_in_sospeso"] = REGOLE
    else:
        out["regole"] = REGOLE
    SR.arricchisci(out, f_btc)   # rel_btc, protetto, esposizione: solo informativi
    data_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), default=str))
    d = out["dati"]
    print(f"[radar] scanner {out['settimana']}: {out['conteggi']} · nuovi {out['nuovi']} · {d['richieste']} richieste, "
          f"{d['mb']} MB, download {d['secondi_download']} s, totale {d['secondi']} s" + (" · PROVVISORIO" if out["provvisorio"] else ""))
    if d.get("attesa"):
        print(f"[radar] scanner: domenica non ancora nell'archivio per {len(d['attesa'])} perp senza spot · riserva {d.get('riserva') or {}}"
              f" · fermi al sabato {d.get('fermi') or []}")
    fu = d.get("funding") or {}
    parti = ([f"provvisorio (non d'archivio) su {fu['provv']} monete dal {fu.get('provv_dal')}"] if fu.get("provv") else []) + \
        [f"{k} {fu[v]}" for k, v in (("assente negli ultimi 7 giorni", "nd"), ("parziale", "parziale"), ("giorni mancanti dopo l'archivio", "buchi"),
                                      ("uscite per distribuzione provvisorie", "usc_provv")) if fu.get(v)]
    if parti:
        print("[radar] scanner: funding " + " · ".join(parti))
    return out


def aggiorna_universo(net: Rete, now: datetime, cache: Path = CACHE_DIR, static: Path = UNIVERSO_FILE) -> dict:
    """Lista della settimana: si rifà una volta per settimana (domenica chiusa più recente dell'ultima lista) dalle prime 200 di
    CoinGecko; se CoinGecko non risponde resta la lista precedente (cache, altrimenti quella statica dello studio). Una lista
    della stessa settimana fatta con un'altra versione del calcolo (REGOLE) si aggiorna una volta senza rifare la classifica
    (_migra_universo): senza, il ricalcolo del risultato userebbe ancora i simboli di prima."""
    dom = ultima_domenica(now)
    prev = universo_precedente(cache, static)
    nota = None
    stessa = (prev.get("aggiornato") or "") > str(dom)
    if stessa and prev.get("regole") == REGOLE:
        u = prev
    else:
        try:
            oggi = pd.Timestamp(now).date()
            u = _migra_universo(net, oggi, prev, static) if stessa else dict(build_universo_top200(net, oggi, prev, static), regole=REGOLE)
            Path(cache).mkdir(parents=True, exist_ok=True)
            (Path(cache) / UNIV_CACHE).write_text(json.dumps(u, ensure_ascii=False, separators=(",", ":")))
        except ReteNonDisponibile:
            raise
        except Exception as e:  # noqa: BLE001
            print(f"[radar] scanner: universo top 200 non aggiornato ({e!r}): resta la lista precedente")
            u, nota = prev, (f"Simboli della lista non aggiornati ({type(e).__name__}): resta la lista precedente." if stessa else
                             f"Classifica CoinGecko non disponibile ({type(e).__name__}): resta la lista precedente.")
    m = u["monete"]
    cnt = {"binance": sum(x.get("fonte") == "binance" for x in m), "okx": sum(x.get("fonte") == "okx" for x in m),
           "senza": sum(not x.get("fonte") for x in m), "operabili": sum(bool(x.get("bitget") or x.get("okx")) for x in m)}
    ex = {}
    for x in u.get("esclusi", []):
        ex.setdefault(x["motivo"], []).append(x["t"])
    vecchi = {prima for prima, _ in STORIA.values()}   # lista con un ticker di prima di un cambio di simbolo e non ancora aggiornata
    da_migrare = u.get("regole") != REGOLE and any(x.get("ticker") in vecchi for x in m)
    meta = {"aggiornato": u.get("aggiornato"), "fonte": u.get("fonte"), "n": len(m), "fonti": cnt, "esclusi": ex, "da_migrare": da_migrare,
            "avvisi": list(u.get("avvisi") or []) + ([nota] if nota else []), "richieste": u.get("richieste"), "secondi": u.get("secondi")}
    return {"monete": m, "meta": meta}


def ultimo(data_dir: Path) -> dict | None:
    """Ultimo risultato salvato (se il giro dello scanner si è rotto): con l'avviso di dati non aggiornati."""
    prev = _load(Path(data_dir) / "scanner.json")
    _arricchisci(prev)
    SR.arricchisci(prev, None)
    if prev:
        rg = SR.giro(None, data_dir)   # riepilogo del registro, senza registrare
        if rg:
            prev["registro_carta"] = rg
        sg = SG.giro(None, data_dir, calcola=False)   # registro dei segnali: solo lettura
        if sg:
            prev["segnali"] = sg
        prev["dati"] = dict(prev.get("dati") or {}, ritardo=True, nota="Scanner non calcolato in questo giro: ultimo risultato salvato.")
    return prev


# ------------------------------------------------------------------ TRX sulla carta
def _reg_vuoto() -> dict:
    return {"inizio": TRX_LIVE_FROM, "capitale": TRX_CAPITALE, "operazioni": [], "stato": None, "dati_fino": None, "aggiornato": None}


def aggiorna_registro(reg: dict, o: dict, f: pd.DataFrame, gate: pd.Series, now: datetime) -> dict:
    """Registro in avanti: le operazioni simulate con ingresso dal 25/11/2026 entrano una volta; una chiusa non si riscrive più,
    una aperta si aggiorna (trailing, ultimo prezzo, risultato) finché si chiude. Il passato prima del 25/11 non entra."""
    reg = json.loads(json.dumps(reg)) if reg else _reg_vuoto()
    ops = reg.setdefault("operazioni", [])
    viste = set()
    for t in _trades(o):
        if t["entry"] < reg["inizio"]:
            continue
        k = f"{t['side']}|{t['entry']}"
        viste.add(k)
        r = next((x for x in ops if x["chiave"] == k), None)
        if r and r["stato"] == "chiusa":
            continue
        if r is None:
            r = {"chiave": k, "verso": t["side"], "segnale": t["signal"], "ingresso": t["entry"], "prezzo_in": _r(_entry_px(f, t)),
                 "esposizione": t["expo"], "mercato": t["market"], "btc_al_segnale": int(gate.get(pd.Timestamp(t["signal"]), 0))}
            ops.append(r)
        if t.get("exit"):
            r.update(stato="chiusa", uscita=t["exit"], prezzo_out=_r(_exit_px(f, t)), motivo=W.REASONS.get(t["reason"], t["reason"]),
                     pnl_pct=round(t["pnl"] * 100, 2))
            r.pop("trailing", None)
            r.pop("ultimo", None)
        else:
            op = o["open"]
            r.update(stato="aperta", trailing=_r(op["trail"]), ultimo=_r(op["last"]), pnl_pct=round(op["pnl"] * 100, 2),
                     motivo="posizione aperta")
    for r in ops:   # un'operazione aperta che il calcolo non vede più (dati riscritti): resta, con la nota
        if r["stato"] == "aperta" and r["chiave"] not in viste:
            r["nota"] = f"non più presente nel calcolo del {pd.Timestamp(now).date()} (dati riscritti): da controllare"
    cap = reg.get("capitale", TRX_CAPITALE)
    for r in ops:
        r["capitale_prima"] = round(cap, 2)
        cap_dopo = cap * (1 + r["pnl_pct"] / 100)
        r["esito_usd"] = round(cap_dopo - cap, 2)
        if r["stato"] == "chiusa":
            cap = cap_dopo
    aperta = next((r for r in ops if r["stato"] == "aperta"), None)
    reg["capitale_ora"] = round(cap + (aperta["esito_usd"] if aperta else 0.0), 2)
    reg["capitale_chiuse"] = round(cap, 2)
    return reg


def stato_trx(o: dict, f: pd.DataFrame, gate: pd.Series) -> dict:
    """Stato attuale di TRX alla data dei dati: posizione, condizioni proprie (senza cancello) all'ultima domenica, cancello di BTC."""
    w = W.weekly_bars(f)
    c = condizioni(w)
    dom = w.index[-1]
    g = int(gate.get(dom, 0))
    btc = "long" if g > 0 else "short" if g < 0 else "flat"
    s = {"data": str(f.index[-1].date()), "domenica": str(dom.date()), "prezzo": _r(float(f["close"].iloc[-1])), "cond": c,
         "btc": btc, "lato": "flat", "pending": None}
    if o["open"]:
        op = o["open"]
        s.update(lato=op["side"], ingresso=op["entry"], prezzo_in=_r(_entry_px(f, op)), trailing=_r(op["trail"]),
                 pnl_pct=round(op["pnl"] * 100, 2))
    if o["pending"]:
        pe = o["pending"]
        s["pending"] = {"tipo": pe["kind"], "verso": ("long" if pe["arg"] > 0 else "short") if pe["kind"] == "enter" else None,
                        "motivo": W.REASONS.get(pe["arg"]) if pe["kind"] == "exit" else None, "segnale": pe["date"]}
    if s["lato"] == "flat" and not s["pending"]:
        if c["c_long"] or c["c_short"]:
            v = "long" if c["c_long"] else "short"
            s["perche"] = f"condizione {v} di TRX vera, ma W3.2 su BTC è {btc}: cancello chiuso"
        else:
            s["perche"] = f"nessuna condizione d'ingresso di TRX (regime {c['regime']})"
    return s


def build_trx(reg: dict, now: datetime, dati: dict | None = None) -> dict:
    oggi = pd.Timestamp(now).date()
    chiuse = [r for r in reg.get("operazioni", []) if r["stato"] == "chiusa"]
    cap0 = reg.get("capitale", TRX_CAPITALE)
    capn = reg.get("capitale_ora", cap0)
    return {"nota": NOTA_TRX, "inizio": reg.get("inizio", TRX_LIVE_FROM), "capitale": cap0, "capitale_ora": capn,
            "risultato_usd": round(capn - cap0, 2), "risultato_pct": round((capn / cap0 - 1) * 100, 2),
            "operazioni": reg.get("operazioni", []), "chiuse": len(chiuse), "stato": reg.get("stato"),
            "dati_fino": reg.get("dati_fino"), "aggiornato": reg.get("aggiornato"), "rif": TRX_RIF, "regole": TRX_REGOLE,
            "valutazioni": [{"data": d, "cosa": k, "giorni": (date.fromisoformat(d) - oggi).days} for d, k in TRX_VALUTAZIONI],
            "dati": dati or {"ritardo": False, "nota": None}}


def trx_giro(f_btc: pd.DataFrame | None, data_dir: Path, now: datetime | None = None, net: Rete | None = None,
             cache: Path = CACHE_DIR, seed_dir: Path | None = SEED_DIR) -> dict:
    """Un giro orario di TRX sulla carta: ricalcolo solo quando c'è un giorno chiuso nuovo (dati TRX e BTC), altrimenti il
    registro salvato. Errore di rete: cache su disco se c'è, altrimenti l'ultimo registro con l'avviso. Mai ordini né avvisi."""
    now = now or datetime.now(timezone.utc)
    data_dir = Path(data_dir)
    path = data_dir / "trx_carta.json"
    reg = _load(path) or _reg_vuoto()
    oggi = pd.Timestamp(now).date()
    ieri = oggi - timedelta(days=1)
    btc_last = f_btc.index[-1].date() if f_btc is not None and len(f_btc) else None
    if f_btc is None or btc_last is None:
        return build_trx(reg, now, {"ritardo": True, "nota": "Dati di BTC non disponibili in questo giro: registro non aggiornato."})
    if reg.get("dati_fino") and reg["dati_fino"] >= str(min(ieri, btc_last)) and reg.get("stato"):
        return build_trx(reg, now)
    net = net or Rete()
    dati = {"ritardo": False, "nota": None}
    try:
        s = aggiorna_moneta(net, TRX, cache, oggi, date.fromisoformat(TRX_SINCE), seed_dir)
    except ReteNonDisponibile as e:   # rete giù: si calcola sulla cache (o sui file dello studio), il registro resta coerente
        s = dict(cache_moneta(TRX, cache, date.fromisoformat(TRX_SINCE), seed_dir), errore=f"rete: {str(e)[:80]}")
    if s["errore"]:
        dati = {"ritardo": True, "nota": f"Dati di TRX non aggiornati ({s['errore']}): calcolo sull'ultima cache."}
    f = feats(s["spot"], s["perp"], s["funding"], fine=btc_last)
    if f is None or not len(f):
        return build_trx(reg, now, {"ritardo": True, "nota": "Dati di TRX non disponibili: registro non aggiornato."})
    gate = cancello(f_btc)
    o = simula_con_cancello(f, gate)
    reg = aggiorna_registro(reg, o, f, gate, now)
    reg["stato"] = stato_trx(o, f, gate)
    reg["dati_fino"] = str(f.index[-1].date())
    reg["aggiornato"] = pd.Timestamp(now).isoformat(timespec="minutes")
    data_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=1, default=str))
    st = reg["stato"]
    print(f"[radar] TRX sulla carta: {st['lato']} al {reg['dati_fino']} · BTC {st['btc']} · capitale {reg['capitale_ora']} $"
          + (f" · in sospeso {st['pending']}" if st["pending"] else ""))
    return build_trx(reg, now, dati)


# ------------------------------------------------------------------ universo top 200 (settimanale)
# Regole di esclusione = research/w32_asset2/crypto/universe.py (copiate: il modulo dello studio legge file locali non in git;
# tests/test_scanner.py controlla che restino uguali)
EXCL_CAT = {"stablecoins": "stablecoin", "yield-bearing-stablecoins": "stablecoin", "wrapped-tokens": "wrapped",
            "bridged-tokens": "bridged", "liquid-staking-tokens": "staked", "liquid-restaking-tokens": "staked",
            "tokenized-btc": "wrapped", "tokenized-gold": "oro/materie prime", "tokenized-silver": "oro/materie prime",
            "tokenized-commodities": "oro/materie prime", "tokenized-treasuries": "rwa/fondo", "tokenized-money-market-fund-mmfs": "rwa/fondo",
            "tokenized-private-credit": "rwa/fondo", "tokenized-credit": "rwa/fondo", "tokenized-stock": "rwa/azione tokenizzata",
            "tokenized-exchange-traded-funds-etfs": "rwa/fondo", "tokenized-products": "rwa/fondo"}
NOT_EXCL = {"spx6900"}
EXCL_MANUAL = {"midas-fasanara-global-open": "rwa/fondo"}
# simbolo CoinGecko -> ticker Binance di oggi. Lo studio (25/11/2026) aveva anche GRAM -> TON, ma TONUSDT è fermo dal 30/06/2026
# (spot) e dal 23/06/2026 (perp): dal 02/07/2026 il simbolo è GRAM (GRAMUSDT spot e perp su Binance, GRAM-USDT-SWAP su OKX,
# GRAMUSDT su Bitget; verificato il 05/12/2026 su data-api.binance.vision, data.binance.vision e sulle liste OKX e Bitget).
# BTT -> BTTC resta giusto: lo spot è BTTCUSDT; il perp 1000BTTCUSDT è delistato e BTT non ha perp né su OKX né su Bitget
TICK = {"BTT": "BTTC"}
TICK_ID = {"beam-2": "BEAMX"}
# cambi di simbolo 1:1 successivi allo studio: ticker di oggi -> (ticker dei file dello studio, primo giorno del simbolo nuovo).
# La storia fino al giorno prima viene da quei file (_seed), poi si scarica il simbolo di oggi: serie raccordata, stessi prezzi
# (TONUSDT chiude a 1,600 il 30/06/2026, GRAMUSDT apre a 1,600 il 02/07/2026)
STORIA = {"GRAM": ("TON", "2026-07-02")}
CUT_FROM = {"LIT": "2025-12-23", "SUN": "2021-06-18", "PUMP": "2025-07-10"}
TOP_N = 200
UNIV_CACHE = "universo_top200.json"      # in .scanner-cache/: lista della settimana (fuori da git)
# regola di riserva, solo se una categoria CoinGecko non ha risposto: nomi e prezzi tipici delle classi escluse
RISERVA = [(re.compile(r"\b(wrapped|bridged)\b", re.I), "wrapped"), (re.compile(r"\b(staked|restaked|liquid staking)\b", re.I), "staked"),
           (re.compile(r"\b(gold|silver|xaut|paxg)\b", re.I), "oro/materie prime"), (re.compile(r"\b(tokenized|treasury|fund)\b", re.I), "rwa/fondo")]


def _riserva(x: dict) -> str:
    nome = f"{x.get('name', '')} {x.get('symbol', '')}"
    px = x.get("current_price")
    if px and abs(float(px) - 1) < 0.02 and ("usd" in nome.lower() or "eur" in nome.lower()):
        return "stablecoin"
    return next((lab for rx, lab in RISERVA if rx.search(nome)), "")


CAT_NOMI = {"Stablecoins": "stablecoins", "Yield-Bearing Stablecoin": "yield-bearing-stablecoins", "Wrapped-Tokens": "wrapped-tokens",
            "Bridged-Tokens": "bridged-tokens", "Liquid Staking Tokens": "liquid-staking-tokens", "Liquid Restaking Tokens": "liquid-restaking-tokens",
            "Tokenized BTC": "tokenized-btc", "Tokenized Gold": "tokenized-gold", "Tokenized Silver": "tokenized-silver",
            "Tokenized Commodities": "tokenized-commodities", "Tokenized Treasuries": "tokenized-treasuries",
            "Tokenized Money Market Fund (MMFs)": "tokenized-money-market-fund-mmfs", "Tokenized Private Credit": "tokenized-private-credit",
            "Tokenized Credit": "tokenized-credit", "Tokenized Stocks": "tokenized-stock",
            "Tokenized Exchange-Traded Funds (ETFs)": "tokenized-exchange-traded-funds-etfs", "Tokenized Assets": "tokenized-products"}
CG_COIN = "https://api.coingecko.com/api/v3/coins/"


def categorie_moneta(net: Rete, cg_id: str) -> set[str]:
    """Motivi d'esclusione di una moneta dalle sue categorie CoinGecko (nomi delle categorie di EXCL_CAT, come /coins/categories/list)."""
    j = None
    for k in range(3):                           # 429 frequenti senza chiave: nuovi tentativi distanziati
        try:
            j = net.json(CG_COIN + cg_id, {"localization": "false", "tickers": "false", "market_data": "false", "community_data": "false",
                                           "developer_data": "false", "sparkline": "false"})
            break
        except ReteNonDisponibile:
            raise
        except Exception:  # noqa: BLE001
            if k == 2:
                raise
            time.sleep(20 if net.pausa else 0)
    if not isinstance(j, dict) or "categories" not in j:
        raise ValueError("categorie assenti")
    return {EXCL_CAT[CAT_NOMI[c]] for c in (j.get("categories") or []) if c in CAT_NOMI}


def _classi_studio(path: Path = ROOT / "research" / "w32_asset2" / "crypto" / "data" / "universe_raw.csv") -> dict:
    """Classificazione dello studio (id CoinGecko -> motivo d'esclusione, "" = inclusa)."""
    try:
        u = pd.read_csv(path, usecols=["id_cg", "escluso"]).dropna(subset=["id_cg"])
        return {i: ("" if pd.isna(x) else str(x)) for i, x in zip(u["id_cg"], u["escluso"])}
    except Exception:  # noqa: BLE001
        return {}


def _da_statico(m: dict) -> dict:
    return dict(m, fonte="binance", spot_okx=None, id=None)


def universo_precedente(cache: Path = CACHE_DIR, static: Path = UNIVERSO_FILE) -> dict:
    """Lista della settimana precedente (cache), altrimenti quella dello studio (radar/scanner_universo.json, 25/11/2026)."""
    u = _load(Path(cache) / UNIV_CACHE)
    if u and u.get("monete"):
        return u
    s = json.loads(Path(static).read_text())
    return {"aggiornato": None, "fonte": "studio w32_asset2 (25/11/2026), lista statica", "monete": [_da_statico(m) for m in s["monete"]],
            "esclusi": [], "avvisi": []}


def _s3_simboli(net: Rete, prefix: str = "data/futures/um/daily/klines/") -> set[str]:
    out, marker = set(), ""
    for _ in range(10):
        b = net.get(S3_LIST, {"prefix": prefix, "delimiter": "/", "marker": marker})
        t = (b or b"").decode("utf-8", "replace")
        keys = re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:]
        out |= {k[len(prefix):].strip("/") for k in keys}
        if "<IsTruncated>true</IsTruncated>" not in t or not keys:
            break
        nm = re.findall(r"<NextMarker>([^<]+)</NextMarker>", t)
        marker = nm[0] if nm else keys[-1]
    return out


def _perp_attivo(net: Rete, sym: str, oggi: date) -> bool:
    """Perp USDT-M ancora vivo nell'archivio: file giornaliero di 2 o 3 giorni fa presente e con volume (un perp delistato può
    continuare ad avere file a volume zero e prezzo fermo: TONUSDT dal 07/2026)."""
    for k in (2, 3):
        d = oggi - timedelta(days=k)
        df = net.zip_csv(f"{ARCHIVE}/daily/klines/{sym}/1d/{sym}-1d-{d:%Y-%m-%d}.zip")
        if df is not None:
            x = _klines(df)
            return bool(len(x) and float(x["volume"].iloc[-1]) > 0)
    return False


def _migra_universo(net: Rete, oggi: date, prev: dict, static: Path = UNIVERSO_FILE) -> dict:
    """Lista della settimana in corso fatta con un'altra versione del calcolo: restano le stesse monete con gli stessi dati (la
    classifica non si rifà a metà settimana: cambierebbero le righe della pagina e gli ingressi dei registri sulla carta); solo
    le monete salvate con il ticker di prima di un cambio di simbolo (STORIA) si risolvono di nuovo con le liste di oggi."""
    vecchi = {prima: nuovo for nuovo, (prima, _) in STORIA.items()}
    rifare = [m for m in prev.get("monete", []) if m.get("ticker") in vecchi and m.get("id")]
    out = dict(prev, regole=REGOLE)
    if rifare:
        top = [{"id": m["id"], "symbol": vecchi[m["ticker"]], "name": m.get("nome"), "market_cap_rank": m.get("rank_oggi") or TOP_N}
               for m in rifare]
        nuove = build_universo_top200(net, oggi, prev, static, top=top)
        if nuove.get("avvisi"):   # una lista degli exchange non ha risposto: meglio la lista di prima che una moneta risolta a metà
            raise RuntimeError("liste degli exchange non disponibili: " + "; ".join(nuove["avvisi"])[:120])
        per_id = {m["id"]: m for m in nuove["monete"]}
        out["monete"] = [per_id.get(m.get("id"), m) if m.get("ticker") in vecchi else m for m in prev["monete"]]   # stesso ordine
        out["avvisi"] = list(prev.get("avvisi") or []) + list(nuove.get("avvisi") or [])
        print("[radar] scanner: lista della settimana aggiornata per i cambi di simbolo: "
              + ", ".join(f"{m['ticker']} -> {vecchi[m['ticker']]}" for m in rifare if m["id"] in per_id))
    return out


def build_universo_top200(net: Rete, oggi: date, prev: dict, static: Path = UNIVERSO_FILE, threads: int = THREADS,
                          top: list[dict] | None = None) -> dict:
    """Prime 200 di CoinGecko (/coins/markets) senza stablecoin, wrapped/bridged, staked, oro/argento, RWA/fondi/azioni
    tokenizzate (regole dello studio); operabilità dalle liste pubbliche Bitget (perp USDT) e OKX (SWAP); fonte dei dati: perp
    USDT-M Binance vivo nell'archivio, altrimenti perp OKX (candele, volumi taker, funding), altrimenti nessuna ("dati
    insufficienti"). Le monete dello studio tengono simboli, date e scheda di qualità di radar/scanner_universo.json.
    Eccezione se la classifica CoinGecko non arriva: il chiamante tiene la lista precedente.
    `top` = righe già note (id, symbol, name, market_cap_rank) al posto della classifica: solo quelle monete, senza chiedere
    nulla a CoinGecko (_migra_universo)."""
    t0, n0 = time.time(), net.n
    avvisi = []
    date_dal_chiamante = top is not None       # righe già note: nessuna richiesta a CoinGecko, nessun taglio alle prime 200
    for k in range(0 if date_dal_chiamante else 3):   # CoinGecko senza chiave risponde spesso 429: due nuovi tentativi distanziati
        try:
            top = net.json(CG_MARKETS, {"vs_currency": "usd", "order": "market_cap_desc", "per_page": 250, "page": 1})
            break
        except ReteNonDisponibile:
            raise
        except Exception as e:  # noqa: BLE001
            if k == 2:
                raise RuntimeError(f"classifica CoinGecko non disponibile ({type(e).__name__})") from e
            time.sleep(30 * (k + 1) if net.pausa else 0)
    if not date_dal_chiamante:
        if not isinstance(top, list) or len(top) < TOP_N:
            raise RuntimeError("classifica CoinGecko incompleta")
        top = sorted([x for x in top if x.get("market_cap_rank")], key=lambda x: x["market_cap_rank"])[:TOP_N]
    # classificazione: già nota (studio del 25/11/2026 e settimane precedenti) oppure, per gli id nuovi, categorie della singola
    # moneta (/coins/{id}) confrontate con i nomi delle categorie escluse. CoinGecko senza chiave limita molto (429): così bastano
    # poche richieste a settimana invece di 17 elenchi di categoria
    note = _classi_studio() | {m["id"]: "" for m in prev.get("monete", []) if m.get("id")} | \
        {x["id"]: x["motivo"] for x in prev.get("esclusi", []) if x.get("id")}
    nuovi = [x for x in top if x["id"] not in note and x["id"] not in EXCL_MANUAL and x["id"] not in NOT_EXCL]
    cat, mancanti = {}, []
    for x in nuovi:
        try:
            cat[x["id"]] = categorie_moneta(net, x["id"])
        except ReteNonDisponibile:
            raise
        except Exception:  # noqa: BLE001
            mancanti.append(x["id"])
    if mancanti:
        avvisi.append(f"categorie CoinGecko non disponibili per {', '.join(mancanti)}: regola di riserva sui nomi")
    # liste di operabilità e dei simboli Binance (se una lista non arriva: valori della settimana precedente)
    prev_m = {m["ticker"]: m for m in prev.get("monete", [])}

    def lista(nome, f):
        try:
            return f()
        except ReteNonDisponibile:
            raise
        except Exception as e:  # noqa: BLE001
            avvisi.append(f"lista {nome} non disponibile ({type(e).__name__}): valori della settimana precedente")
            return None
    bg = lista("Bitget", lambda: {x["baseCoin"]: x["symbol"] for x in (net.json(BITGET_CONTRACTS, {"productType": "USDT-FUTURES"}) or {})["data"]
                                  if x.get("quoteCoin") == "USDT" and x.get("symbolType", "perpetual") == "perpetual" and x.get("symbolStatus", "normal") == "normal"})
    ok_sw = lista("OKX SWAP", lambda: {x["instId"][:-10]: x["instId"] for x in (net.json(OKX_INSTR, {"instType": "SWAP"}) or {})["data"]
                                     if x["instId"].endswith("-USDT-SWAP") and x.get("state", "live") == "live"})
    ok_sp = lista("OKX SPOT", lambda: {x["instId"][:-5]: x["instId"] for x in (net.json(OKX_INSTR, {"instType": "SPOT"}) or {})["data"]
                                     if x["instId"].endswith("-USDT") and x.get("state", "live") == "live"})
    bn_sp = lista("Binance spot", lambda: {x["symbol"] for x in net.json(BN_TICKER) or []})
    bn_um = lista("archivio perp Binance", lambda: _s3_simboli(net))
    static_m = {m["ticker"]: m for m in json.loads(Path(static).read_text())["monete"]}
    try:   # classe dello studio (valutabile, breve, solo prezzo, senza dati) per le monete fuori dalla lista statica
        cl_studio = dict(pd.read_csv(ROOT / "research" / "w32_asset2" / "crypto" / "universe.csv", usecols=["ticker", "classe"]).values)
    except Exception:  # noqa: BLE001
        cl_studio = {}
    righe, esclusi = [], []
    for x in top:
        sym = str(x["symbol"]).upper()
        t = TICK_ID.get(x["id"], TICK.get(sym, sym))
        if x["id"] in EXCL_MANUAL or x["id"] in NOT_EXCL:
            ex = EXCL_MANUAL.get(x["id"], "")
        elif x["id"] in cat:
            ex = ",".join(sorted(cat[x["id"]]))
        elif x["id"] in note:
            ex = note[x["id"]]
        else:
            ex = _riserva(x)
        if ex:
            esclusi.append({"id": x["id"], "t": t, "n": x.get("name"), "rk": x["market_cap_rank"], "motivo": ex})
            continue
        righe.append((t, x))
    viste = set()
    cand = {}
    for t, x in righe:
        if t in viste:
            continue
        viste.add(t)
        s = static_m.get(t)
        ts = STORIA[t][0] if t in STORIA else t      # ticker con cui la moneta è nei file dello studio
        pv = prev_m.get(t, {})
        c = {"ticker": t, "nome": x.get("name"), "id": x["id"], "rank_oggi": int(x["market_cap_rank"]),
             "classe": s["classe"] if s else ("nuova" if ts not in cl_studio or cl_studio[ts] == "esclusa" else cl_studio[ts]), "da": (s or {}).get("da") or CUT_FROM.get(t), "scheda": (s or {}).get("scheda"),
             "bitget": (bg.get(t) if bg is not None else pv.get("bitget")), "okx": (ok_sw.get(t) if ok_sw is not None else pv.get("okx"))}
        if s:
            pp = [s["perp"]]
            c["spot"] = s["spot"]
        else:
            pp = [p for p in (f"{t}USDT", f"1000{t}USDT", f"1M{t}USDT", f"1000000{t}USDT") if bn_um is None or p in bn_um]
            c["spot"] = f"{t}USDT" if (bn_sp is not None and f"{t}USDT" in bn_sp) else (pv.get("spot") if bn_sp is None else None)
        cand[t] = (c, pp, pv)

    def attivo(item):
        c, pp, pv = item
        if bn_um is None:                                  # archivio non elencato: scelta della settimana precedente
            return next((p for p in pp if pv.get("fonte") == "binance" and pv.get("perp") == p), None)
        return next((p for p in pp if _perp_attivo(net, p, oggi)), None)
    with ThreadPoolExecutor(threads) as ex_:
        vivi = list(ex_.map(attivo, cand.values()))
    monete = []
    for (c, pp, pv), perp in zip(cand.values(), vivi):
        swap = ok_sw.get(c["ticker"]) if ok_sw is not None else pv.get("okx") or (pv.get("perp") if pv.get("fonte") == "okx" else None)
        if perp:
            c.update(fonte="binance", perp=perp, spot_okx=None,
                     div=1000000 if perp.startswith(("1M", "1000000")) else 1000 if perp.startswith("1000") else 1)
        elif swap:
            c.update(fonte="okx", perp=swap, div=1,
                     spot_okx=None if c.get("spot") else (ok_sp.get(c["ticker"]) if ok_sp is not None else pv.get("spot_okx")))
        else:
            c.update(fonte=None, perp=None, div=1, spot_okx=None,
                     nd=("perp solo su Bitget, senza volumi taker storici pubblici: flusso perp non calcolabile" if c.get("bitget") else
                         "nessun perp su Binance, OKX o Bitget: flusso perp non calcolabile"))
        monete.append(c)
    monete.sort(key=lambda m: m["rank_oggi"])
    return {"aggiornato": str(oggi), "fonte": "CoinGecko /coins/markets (prime 200), liste Bitget e OKX, archivio data.binance.vision",
            "n_top": TOP_N, "n": len(monete), "monete": monete, "esclusi": esclusi, "avvisi": avvisi,
            "richieste": net.n - n0, "secondi": round(time.time() - t0, 1)}


# ------------------------------------------------------------------ universo (file statico, si rifà solo a mano)
def build_universo(research: Path = ROOT / "research" / "w32_asset2") -> dict:
    """radar/scanner_universo.json dai file dello studio: monete valutabili e brevi con perp USDT-M Binance attivo e perp su Bitget
    o OKX (universe.csv, ops.csv), simboli Binance correnti (sources.csv), scheda di qualità (risultati_crypto.csv = Q1, W3.2 da
    sola; risultati_q4.csv = con il cancello di BTC). `python -m radar.scanner universo` lo riscrive."""
    import re
    cr = research / "crypto"
    u = pd.read_csv(cr / "universe.csv")
    src = pd.read_csv(cr / "data" / "sources.csv").set_index("ticker")
    ops = pd.read_csv(cr / "data" / "ops.csv").set_index("ticker")
    q1 = pd.read_csv(research / "risultati_crypto.csv").set_index("ticker")
    q4 = pd.read_csv(research / "risultati_q4.csv").set_index("ticker")
    cut = {"LIT": "2025-12-23", "SUN": "2021-06-18", "PUMP": "2025-07-10"}   # = crypto/universe.py CUT_FROM

    def seg(txt, kind):
        out = [re.match(rf"binance {kind} (\S+) (\d{{4}}-\d\d-\d\d)\.\.(\d{{4}}-\d\d-\d\d)", p.strip()) for p in str(txt).split("|")]
        return [m.groups() for m in out if m and m.group(3) >= "2026-11-01"]   # segmento ancora attivo al 25/11/2026

    def num(x, n=1):
        return None if pd.isna(x) else round(float(x), n)

    def scheda(d, t):
        if t not in d.index:
            return None
        r = d.loc[t]
        if pd.isna(r["fin"]) or pd.isna(r["n"]):
            return None
        c = [bool(r[k]) for k in ("c1", "c2", "c3", "c4", "c5")]
        return {"c": sum(c), "f": "" if all(c) else ",".join(str(i + 1) for i, v in enumerate(c) if not v), "fin": num(r["fin"], 0),
                "dd": num(r["dd"]), "wr": num(r["wr"], 0), "n": None if pd.isna(r["n"]) else int(r["n"]), "cd": num(r["cd"], 2),
                "bh": num(r["bh_cd"], 2), "p": num(r["p"], 4), "da": r["inizio"]}
    rows = []
    sel = u[((u.bitget_perp == True) | (u.okx_perp == True)) & u.classe.isin(["valutabile", "breve"])]  # noqa: E712
    for r in sel.itertuples():
        pp, sp = seg(src.loc[r.ticker, "perp"], "perp"), seg(src.loc[r.ticker, "spot"], "spot")
        if not pp:
            continue
        perp = pp[-1][0]
        o = ops.loc[r.ticker] if r.ticker in ops.index else None
        s1, s4 = scheda(q1, r.ticker), scheda(q4, r.ticker)
        if s4 is not None:
            s4["ok"] = bool(q4.loc[r.ticker, "passa_davvero"])
        rows.append({"ticker": r.ticker, "nome": r.nome, "rank_oggi": None if pd.isna(r.rank_oggi) else int(r.rank_oggi),
                     "classe": r.classe, "spot": sp[-1][0] if sp else None, "perp": perp,
                     "div": 1000000 if perp.startswith(("1M", "1000000")) else 1000 if perp.startswith("1000") else 1,
                     "okx": (o["okx_perp_simbolo"] if o is not None and bool(o["okx_perp"]) else None),
                     "bitget": (o["bitget_perp_simbolo"] if o is not None and bool(o["bitget_perp"]) else None),
                     "da": cut.get(r.ticker), "scheda": {"q1": s1, "q4": s4}})
    rows.sort(key=lambda x: (x["rank_oggi"] is None, x["rank_oggi"] or 0, x["ticker"]))
    return {"fonte": "research/w32_asset2 (25/11/2026): universe.csv, data/sources.csv, data/ops.csv, risultati_crypto.csv, risultati_q4.csv",
            "criteri": {"1": "CAGR/DD > buy & hold", "2": "DD ≥ −35%", "3": "WR ≥ 60%", "4": "IS e OOS positivi", "5": "≥ 8 trade"},
            "n": len(rows), "monete": rows}


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["universo"]:
        u = build_universo()
        UNIVERSO_FILE.write_text(json.dumps(u, ensure_ascii=False, indent=0, default=str))
        print(f"{UNIVERSO_FILE}: {u['n']} monete")
    else:
        print("uso: python -m radar.scanner universo")
