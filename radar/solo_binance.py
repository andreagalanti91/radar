"""Registro in avanti dei minuti con vendite a mercato estreme sul perp BTCUSDT Binance («solo Binance»). Sola osservazione:
nessun avviso, nessun effetto su W3.2, niente in pagina (stato/STATO-registro-solo-binance.md).

Definizione identica allo studio research/delta_volume/ (PREREG.md + Deviazioni 1, 2, 3, 4, 14):
- delta_usd = 2·taker_buy_quote − quote_volume del minuto (klines 1m del perp USDⓈ-M, archivio data.binance.vision);
  minuti a volume zero = mancanti;
- z = delta / deviazione standard (ddof 1) dei 1.440 minuti precedenti (t escluso), almeno 1.200 minuti validi;
- evento VENDITA se z ≤ −S, S ∈ {6, 10, 15}; de-sovrapposizione separata per soglia: conta se sono passati ≥ 240 minuti
  dall'ultimo evento CONTATO della stessa soglia (lo stato si conserva fra i giorni in stato.json);
- esiti r_h = ln(close[t+1+h]/close[t+1]), h ∈ {60, 240, 720, 1440}; dd240 = ln(min low[t+2 … t+241] / close[t+1]);
- «solo Binance» per sede = delta della sede nello stesso minuto > 0 (1), ≤ 0 (0), vuoto se manca.

Fonti (solo archivi pubblici, raggiungibili dai runner USA; nessuna chiave, User-Agent di requests):
- perp e spot Binance: data.binance.vision daily klines (pubblicati il giorno dopo); spot di riserva: data-api.binance.vision;
- Bybit: public.bybit.com/trading/BTCUSDT/ (trade del giorno UTC, ritardo 2–3 giorni, ~400 MB): solo per i giorni con eventi;
- OKX: static.okx.com archivio giornaliero dei trade BTC-USDT-SWAP (giorno del file in UTC+8: file G = 16:00 UTC di G−1 →
  16:00 UTC di G; ritardo ~1 giorno, ~175 MB): solo per i file che contengono eventi.
Bybit e OKX si leggono in streaming (decompressione a blocchi), aggregando solo i minuti degli eventi; i file sono in ordine di
tempo, quindi si salta fino al primo minuto utile e ci si ferma dopo l'ultimo (se l'ordine non torna si rilegge tutto).

File: data/solo_binance/eventi.csv (una riga per evento; append-only: i campi vuoti si completano, i valori scritti non
cambiano mai, le differenze di un ricalcolo vanno nella colonna note) e data/solo_binance/stato.json. Scritture atomiche.
Robustezza: una fonte che non risponde (404, 403, rete, tempo) si riprova al giro dopo; dopo ATTESA_MAX_GIORNI il campo resta
vuoto con una nota. Limite di tempo interno per giro (LIMITE_S). Il modulo non solleva mai eccezioni verso il chiamante.

Uso: python -m radar.solo_binance [--dir CARTELLA] [--primo AAAA-MM-GG] [--limite SECONDI]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import sys
import time
import traceback
import zipfile
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

DIR = Path(__file__).resolve().parent.parent / "data" / "solo_binance"
PRIMO_GIORNO = date(2026, 12, 6)
SOGLIE = (6, 10, 15)
DISTANZA = 240
W = 1440
MINP = 1200
ORIZZ = (60, 240, 720, 1440)
LIMITE_S = 150
ATTESA_MAX_GIORNI = 10
TOLL_PREZZO = 0.02           # scarto di prezzo fra sedi oltre il quale si annota un'incoerenza
CT_VAL_OKX = 0.01            # BTC per contratto BTC-USDT-SWAP
# ultimo evento CONTATO per soglia nello studio (research/delta_volume/risultati/eventi.csv, VENDITA, fino al 05/12/2026):
# continua la de-sovrapposizione dello studio senza salti (tests/test_solo_binance.py lo verifica)
SEME = {"6": "2026-12-05 10:29", "10": "2026-12-04 22:40", "15": "2026-12-04 23:07"}

URL_PERP = "https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{d}.zip"
URL_SPOT = "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{d}.zip"
URL_SPOT_API = "https://data-api.binance.vision/api/v3/klines"
URL_BYBIT = "https://public.bybit.com/trading/BTCUSDT/BTCUSDT{d}.csv.gz"
URL_OKX = "https://static.okx.com/cdn/okex/traderecords/trades/daily/{d8}/BTC-USDT-SWAP-trades-{d}.zip"

ESITI = ("close_t1", "r60", "r240", "dd240", "r720", "r1440")
SEDI = ("spot", "bybit", "okx")
COLONNE = (["t", "supera", "conta_s6", "conta_s10", "conta_s15", "z", "close_perp", "delta_perp_usd", "quote_volume_usd",
            "delta_spot_usd", "solo_binance_spot", "delta_bybit_usd", "solo_binance_bybit", "delta_okx_usd",
            "solo_binance_okx"] + list(ESITI) + ["note"])
KLINE = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "trades",
         "taker_buy_base", "taker_buy_quote", "ignore"]


def log(msg: str) -> None:
    print(f"solo_binance: {msg}", flush=True)


class Scaduto(Exception):
    """Limite di tempo del giro raggiunto durante una lettura: la fonte si riprova al giro dopo."""


class NonOrdinato(Exception):
    """File dei trade non in ordine di tempo: va riletto per intero."""


# ----------------------------------------------------------------------------------------------------------- tempo e chiavi

def t_str(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def t_ms(s: str) -> int:
    return int(datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp() * 1000)


def ms_giorno(d: date) -> int:
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)


def giorno_di(tms: int) -> date:
    return datetime.fromtimestamp(tms / 1000, tz=timezone.utc).date()


def giorno_okx(tms: int) -> date:
    """Data del file OKX (giorno in UTC+8) che contiene il minuto UTC tms."""
    return giorno_di(tms + 8 * 3_600_000)


# ------------------------------------------------------------------------------------------------------------- formati

def _fmt(x, nd=None) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return ""
    if nd == 0:
        return str(int(round(x)))
    if nd is not None:
        return f"{x:.{nd}f}"
    return format(float(x), ".10g")


def _flag(delta) -> str:
    if delta is None or not math.isfinite(delta):
        return ""
    return "1" if delta > 0 else "0"


def leggi_klines_zip(contenuto: bytes) -> pd.DataFrame:
    """Zip giornaliero dei klines 1m (perp o spot) -> t_ms, low, close, quote_volume, taker_buy_quote (float).
    Gestisce l'intestazione presente in alcuni file e l'open_time in microsecondi (spot dal 2025)."""
    with zipfile.ZipFile(io.BytesIO(contenuto)) as z:
        nome = [n for n in z.namelist() if n.endswith(".csv")][0]
        raw = z.read(nome)
    df = pd.read_csv(io.BytesIO(raw), header=None, names=KLINE, dtype=str)
    df = df[pd.to_numeric(df["open_time"], errors="coerce").notna()]
    ot = df["open_time"].astype("int64").to_numpy()
    ot = np.where(ot > 10**14, ot // 1000, ot)
    out = pd.DataFrame({"t_ms": ot.astype("int64")})
    for c in ("low", "close", "quote_volume", "taker_buy_quote"):
        out[c] = df[c].astype("float64").to_numpy()
    return out.drop_duplicates("t_ms").sort_values("t_ms").reset_index(drop=True)


def griglia(df: pd.DataFrame, d0: date, giorni: int) -> pd.DataFrame:
    """Riporta i klines sulla griglia completa dei minuti (mancanti = NaN, non inventati) e calcola delta (NaN a volume zero)."""
    t0 = ms_giorno(d0)
    idx = pd.Index(t0 + 60_000 * np.arange(giorni * 1440, dtype=np.int64), name="t_ms")
    g = df.set_index("t_ms").reindex(idx)
    qv = g["quote_volume"].to_numpy(float)
    valido = np.nan_to_num(qv, nan=0.0) > 0                       # Deviazione 1
    g["delta"] = np.where(valido, 2 * g["taker_buy_quote"].to_numpy(float) - qv, np.nan)
    return g.reset_index()


def calcola_z(g: pd.DataFrame) -> np.ndarray:
    """z come in research/delta_volume/bt/prepara.py (Deviazione 2)."""
    delta = g["delta"].to_numpy(float)
    sd = pd.Series(delta).rolling(W, min_periods=MINP).std(ddof=1).shift(1).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        z = delta / sd
    z[~np.isfinite(delta)] = np.nan
    return z


def trova_eventi(t_arr: np.ndarray, z: np.ndarray, ultimi: dict) -> tuple[list[dict], dict]:
    """Eventi VENDITA de-sovrapposti per soglia (Deviazione 3). t_arr: minuti candidati del giorno (ms, crescenti) con z.
    ultimi: {"6": "AAAA-MM-GG HH:MM" | None, ...} ultimo evento CONTATO per soglia. Ritorna (eventi, ultimi aggiornati)."""
    ultimi = dict(ultimi)
    out = []
    zz = np.nan_to_num(z, nan=0.0)
    for i in np.flatnonzero(zz <= -SOGLIE[0]):
        tm = int(t_arr[i])
        conta = {}
        for S in SOGLIE:
            k = str(S)
            ok = zz[i] <= -S and (ultimi.get(k) is None or (tm - t_ms(ultimi[k])) // 60_000 >= DISTANZA)
            conta[S] = ok
            if ok:
                ultimi[k] = t_str(tm)
        if any(conta.values()):
            out.append({"t_ms": tm, "z": float(z[i]), "conta": conta,
                        "supera": [S for S in SOGLIE if zz[i] <= -S]})
    return out, ultimi


def calcola_esiti(tm: int, g: pd.DataFrame, disponibili_fino: int) -> dict:
    """Esiti dell'evento al minuto tm sulla griglia g (t_ms crescente, continua). disponibili_fino: ultimo minuto (ms, escluso)
    coperto da giorni pubblicati. Ritorna solo i campi calcolabili ora: {campo: valore float o NaN se un minuto manca}."""
    t0 = int(g["t_ms"].iloc[0])
    i = (tm - t0) // 60_000
    close = g["close"].to_numpy(float)
    low = g["low"].to_numpy(float)
    out = {}

    def c_ok(j):
        return tm + 60_000 * (j - i) < disponibili_fino and 0 <= j < len(close)
    if not c_ok(i + 1):
        return out
    c1 = close[i + 1]
    out["close_t1"] = c1
    for h in ORIZZ:
        j = i + 1 + h
        if c_ok(j):
            out[f"r{h}"] = math.log(close[j] / c1) if (math.isfinite(close[j]) and math.isfinite(c1)) else float("nan")
    if c_ok(i + 1 + 240):
        w = low[i + 2:i + 242]
        out["dd240"] = (math.log(np.min(w) / c1) if (np.all(np.isfinite(w)) and math.isfinite(c1)) else float("nan"))
    return out


# ------------------------------------------------------------------------------------------------- lettura dei trade

def gunzip_blocchi(blocchi):
    """Decompressione in streaming di un .gz (anche a più membri)."""
    d = zlib.decompressobj(47)
    for c in blocchi:
        while c:
            out = d.decompress(c)
            if out:
                yield out
            if d.eof:
                c = d.unused_data
                d = zlib.decompressobj(47)
            else:
                c = b""
    rest = d.flush()
    if rest:
        yield rest


def unzip_primo_blocchi(blocchi):
    """Decompressione in streaming della prima voce di uno zip (intestazione locale + deflate), senza scaricarlo tutto."""
    it = iter(blocchi)
    buf = b""
    while len(buf) < 30:
        try:
            buf += next(it)
        except StopIteration:
            raise ValueError("zip troppo corto")
    if buf[:4] != b"PK\x03\x04":
        raise ValueError("non è uno zip")
    flag, metodo = int.from_bytes(buf[6:8], "little"), int.from_bytes(buf[8:10], "little")
    csize = int.from_bytes(buf[18:22], "little")
    nl, el = int.from_bytes(buf[26:28], "little"), int.from_bytes(buf[28:30], "little")
    while len(buf) < 30 + nl + el:
        buf += next(it)
    dati = buf[30 + nl + el:]
    if metodo == 0:
        if flag & 8 or csize in (0, 0xFFFFFFFF):
            raise ValueError("zip non compresso senza dimensione")
        resto = csize
        while resto > 0:
            if not dati:
                try:
                    dati = next(it)
                except StopIteration:
                    return
            pezzo, dati = dati[:resto], dati[resto:]
            resto -= len(pezzo)
            yield pezzo
        return
    if metodo != 8:
        raise ValueError(f"metodo zip {metodo} non gestito")
    d = zlib.decompressobj(-15)
    c = dati
    while True:
        if c:
            out = d.decompress(c)
            if out:
                yield out
            if d.eof:
                return
        try:
            c = next(it)
        except StopIteration:
            rest = d.flush()
            if rest:
                yield rest
            return


FORMATI = {
    # Bybit: timestamp in secondi (float), side del taker Buy/Sell, foreignNotional in USDT
    "bybit": {"ts": "timestamp", "scala": 1.0, "side": "side", "price": "price", "usd": "foreignNotional"},
    # OKX: created_time in ms, side del taker buy/sell, size in contratti (0,01 BTC)
    "okx": {"ts": "created_time", "scala": 1000.0, "side": "side", "price": "price", "size": "size"},
}


def aggrega_minuti(blocchi, formato: str, minuti_s, scadenza: float, completo: bool = False) -> dict:
    """Trade grezzi (blocchi di testo CSV decompresso, con intestazione) -> {minuto unix s: {vol, buy, delta, close, n}} solo
    per i minuti richiesti. Con completo=False salta i blocchi prima del primo minuto utile e si ferma dopo l'ultimo
    (file in ordine di tempo; se l'ordine non torna solleva NonOrdinato). Minuti senza trade: assenti."""
    f = FORMATI[formato]
    minuti = set(int(m) for m in minuti_s)
    lo, hi = min(minuti), max(minuti) + 60
    resto = b""
    idx = None
    out: dict = {}
    ultimo_ts = -math.inf
    scala = f["scala"]

    def ts_di(riga: bytes) -> float:
        return float(riga.split(b",")[idx["ts"]]) / scala

    def leggi(righe):
        for r in righe:
            r = r.rstrip(b"\r")
            if not r:
                continue
            p = r.split(b",")
            try:
                ts = float(p[idx["ts"]]) / scala
                m = int(ts // 60) * 60
                if m not in minuti:
                    continue
                prezzo = float(p[idx["price"]])
                usd = float(p[idx["usd"]]) if "usd" in idx else prezzo * float(p[idx["size"]]) * CT_VAL_OKX
                lato = p[idx["side"]].strip().lower()
            except (ValueError, IndexError):
                continue
            a = out.setdefault(m, {"vol": 0.0, "buy": 0.0, "close": None, "ts": -math.inf, "n": 0, "ignoti": 0})
            a["vol"] += usd
            a["n"] += 1
            if lato == b"buy":
                a["buy"] += usd
            elif lato != b"sell":
                a["ignoti"] += 1
            if ts >= a["ts"]:
                a["ts"], a["close"] = ts, prezzo

    for b in blocchi:
        if time.monotonic() > scadenza:
            raise Scaduto()
        b = resto + b
        cut = b.rfind(b"\n")
        if cut < 0:
            resto = b
            continue
        testo, resto = b[:cut], b[cut + 1:]
        if idx is None:
            nl = testo.find(b"\n")
            intest = (testo if nl < 0 else testo[:nl]).decode().strip().split(",")
            idx = {k: intest.index(v) for k, v in f.items() if k != "scala"}
            testo = b"" if nl < 0 else testo[nl + 1:]
            if not testo:
                continue
        if not completo:
            nl1 = testo.find(b"\n")
            prima = testo if nl1 < 0 else testo[:nl1]
            ultima = testo[testo.rfind(b"\n") + 1:]
            try:
                t1, t2 = ts_di(prima.rstrip(b"\r")), ts_di(ultima.rstrip(b"\r"))
            except (ValueError, IndexError):
                t1, t2 = -math.inf, math.inf      # riga strana in testa o in coda: si legge il blocco per intero
            if t1 < ultimo_ts - 1 or t2 < t1:
                raise NonOrdinato()
            ultimo_ts = max(ultimo_ts, t2)
            if t2 < lo:
                continue
            if t1 >= hi:
                break
        leggi(testo.split(b"\n"))
    else:
        if resto and idx is not None:
            leggi([resto])
    for a in out.values():
        a["delta"] = 2 * a["buy"] - a["vol"] if a["ignoti"] == 0 else float("nan")
    return out


# -------------------------------------------------------------------------------------------------------------- fonti

class Fonti:
    """Accesso alle fonti pubbliche. I test sostituiscono `_get` (nessuna rete)."""

    def __init__(self):
        self.s = requests.Session()     # User-Agent standard di requests, nessuna chiave
        self.download: list[dict] = []
        self._perp: dict = {}

    def _get(self, url: str, stream: bool = False, params: dict | None = None):
        """Risposta aperta, oppure None se la risorsa non c'è o non è servita (404/403/410/451). Altri errori: eccezione."""
        r = self.s.get(url, stream=stream, params=params, timeout=(10, 60))
        if r.status_code in (403, 404, 410, 451):
            log(f"{url}: HTTP {r.status_code}")
            r.close()
            return None
        r.raise_for_status()
        return r

    def _conta(self, url, nbyte, t0):
        self.download.append({"url": url, "mb": round(nbyte / 1e6, 2), "s": round(time.monotonic() - t0, 1)})

    def _bytes(self, url: str) -> bytes | None:
        t0 = time.monotonic()
        r = self._get(url)
        if r is None:
            return None
        b = r.content
        self._conta(url, len(b), t0)
        return b

    def _blocchi(self, url: str, scadenza: float):
        """Generatore dei blocchi compressi (1 MB) di un download in streaming; None se assente."""
        t0 = time.monotonic()
        r = self._get(url, stream=True)
        if r is None:
            return None

        def gen():
            n = 0
            try:
                for c in r.iter_content(1 << 20):
                    n += len(c)
                    if time.monotonic() > scadenza:
                        raise Scaduto()
                    yield c
            finally:
                r.close()
                self._conta(url, n, t0)
        return gen()

    def perp_giorno(self, d: date) -> pd.DataFrame | None:
        if d not in self._perp:
            b = self._bytes(URL_PERP.format(d=d.isoformat()))
            if b is None:
                return None
            self._perp[d] = leggi_klines_zip(b)
        return self._perp[d]

    def spot_minuti(self, d: date, minuti_ms: list[int]) -> dict | None:
        """{t_ms: delta spot (NaN se volume zero o minuto assente)} dall'archivio del giorno; riserva: data-api.binance.vision."""
        b = self._bytes(URL_SPOT.format(d=d.isoformat()))
        if b is not None:
            df = leggi_klines_zip(b).set_index("t_ms")
            out = {}
            for m in minuti_ms:
                if m in df.index and df.at[m, "quote_volume"] > 0:
                    out[m] = 2 * df.at[m, "taker_buy_quote"] - df.at[m, "quote_volume"]
                else:
                    out[m] = float("nan")
            return out
        out = {}
        for m in minuti_ms:
            r = self._get(URL_SPOT_API, params={"symbol": "BTCUSDT", "interval": "1m", "startTime": m, "limit": 1})
            if r is None:
                return None
            k = r.json()
            ot = int(k[0][0]) if k else -1
            ot = ot // 1000 if ot > 10**14 else ot
            out[m] = (2 * float(k[0][10]) - float(k[0][7])) if ot == m and float(k[0][7]) > 0 else float("nan")
        log(f"spot {d}: archivio non ancora pubblicato, usata l'API data-api.binance.vision ({len(minuti_ms)} minuti)")
        return out

    def trade_minuti(self, sede: str, d: date, minuti_ms: list[int], scadenza: float) -> dict | None:
        """{t_ms: {delta, close, n}} dal file giornaliero dei trade di Bybit o OKX; None se il file non è disponibile."""
        url = (URL_BYBIT.format(d=d.isoformat()) if sede == "bybit"
               else URL_OKX.format(d8=d.strftime("%Y%m%d"), d=d.isoformat()))
        dec = gunzip_blocchi if sede == "bybit" else unzip_primo_blocchi
        minuti_s = [m // 1000 for m in minuti_ms]
        for completo in (False, True):
            bl = self._blocchi(url, scadenza)
            if bl is None:
                return None
            try:
                agg = aggrega_minuti(dec(bl), sede, minuti_s, scadenza, completo=completo)
                break
            except NonOrdinato:
                log(f"{sede} {d}: trade non in ordine di tempo, rilettura completa")
            finally:
                bl.close()
        return {s * 1000: a for s, a in agg.items()}


# ------------------------------------------------------------------------------------------------------------- registro

def leggi_registro(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with open(p, newline="") as f:
        return [{c: r.get(c, "") or "" for c in COLONNE} for r in csv.DictReader(f)]


def _scrivi_atomico(p: Path, testo: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(testo)
    os.replace(tmp, p)


def scrivi_registro(p: Path, righe: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLONNE, lineterminator="\n")
    w.writeheader()
    for r in sorted(righe, key=lambda r: r["t"]):
        w.writerow(r)
    _scrivi_atomico(p, buf.getvalue())


def _diversi(a: str, b: str) -> bool:
    try:
        x, y = float(a), float(b)
        return not math.isclose(x, y, rel_tol=1e-6, abs_tol=1e-6)
    except ValueError:
        return a != b


def nota(r: dict, testo: str) -> None:
    if testo and testo not in r["note"]:
        r["note"] = (r["note"] + " | " if r["note"] else "") + testo


def unisci(righe: dict, t: str, valori: dict, oggi: date) -> bool:
    """Completa la riga t con i valori (stringhe già formattate). Mai cambiare un valore già scritto: una differenza va nelle note.
    Ritorna True se la riga è cambiata."""
    nuova = t not in righe
    r = righe.setdefault(t, {c: "" for c in COLONNE} | {"t": t})
    prima = dict(r)
    for c, v in valori.items():
        if c in ("t", "note") or v == "":
            continue
        if r[c] == "":
            r[c] = v
        elif _diversi(r[c], v):
            nota(r, f"ricalcolo {oggi.isoformat()}: {c}={v} (resta {r[c]})")
    return nuova or r != prima


# --------------------------------------------------------------------------------------------------------------- stato

def stato_iniziale(primo: date) -> dict:
    seme = {k: (v if t_ms(v) < ms_giorno(primo) else None) for k, v in SEME.items()} if primo == PRIMO_GIORNO else \
        {str(S): None for S in SOGLIE}
    return {"primo_giorno": primo.isoformat(), "ultimo_giorno": (primo - timedelta(days=1)).isoformat(),
            "ultimi_eventi": seme, "in_attesa": {}, "tentativi": {}, "aggiornato": None}


def leggi_stato(p: Path, primo: date) -> dict:
    if p.exists():
        try:
            s = json.loads(p.read_text())
            s.setdefault("in_attesa", {})
            s.setdefault("tentativi", {})
            return s
        except (ValueError, OSError) as e:
            log(f"ATTENZIONE stato.json non leggibile ({type(e).__name__}): si ricostruisce dal registro")
            return None
    return stato_iniziale(primo)


def campi_vuoti(r: dict) -> list[str]:
    """Campi ancora da completare di una riga: vuoti e senza una nota di chiusura («campo: motivo»)."""
    att = [k for k in SEDI if r[f"delta_{k}_usd"] == "" and f"{k}:" not in r["note"]]
    return att + [k for k in ESITI if r[k] == "" and f"{k}:" not in r["note"]]


def ricostruisci_stato(righe: dict, primo: date) -> dict:
    """Stato perso o rotto: ultimo giorno e ultimi eventi dal registro; i campi vuoti tornano in attesa."""
    s = stato_iniziale(primo)
    for t in sorted(righe):
        r = righe[t]
        for S in SOGLIE:
            if r[f"conta_s{S}"] == "1":
                s["ultimi_eventi"][str(S)] = t
        s["ultimo_giorno"] = max(s["ultimo_giorno"], t[:10])
        att = campi_vuoti(r)
        if att:
            s["in_attesa"][t] = att
    return s


# ---------------------------------------------------------------------------------------------------------------- giro

class Giro:
    def __init__(self, cartella: Path, fonti: Fonti, oggi: date, limite_s: float, primo: date):
        self.dir = Path(cartella)
        self.f = fonti
        self.oggi = oggi
        self.scadenza = time.monotonic() + limite_s
        self.primo = primo
        self.p_reg = self.dir / "eventi.csv"
        self.p_stato = self.dir / "stato.json"
        self.righe = {r["t"]: r for r in leggi_registro(self.p_reg)}
        s = leggi_stato(self.p_stato, primo)
        self.stato = s if s is not None else ricostruisci_stato(self.righe, primo)
        self.cambiato = s is None or not self.p_stato.exists()   # primo giro: si scrive lo stato iniziale (semi)
        self.riepilogo = {"giorni": [], "eventi_nuovi": 0, "campi_completati": 0, "in_attesa": 0}

    # --- utilità
    def tempo(self, margine=0.0) -> bool:
        return time.monotonic() + margine < self.scadenza

    def salva(self) -> None:
        if not self.cambiato:
            return
        self.stato["aggiornato"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        scrivi_registro(self.p_reg, list(self.righe.values()))
        _scrivi_atomico(self.p_stato, json.dumps(self.stato, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
        self.cambiato = False

    def da_fare(self) -> bool:
        prossimo = date.fromisoformat(self.stato["ultimo_giorno"]) + timedelta(days=1)
        return prossimo < self.oggi or bool(self.stato["in_attesa"])

    def chiudi(self, t: str, campo: str, motivo: str | None = None) -> None:
        att = self.stato["in_attesa"].get(t, [])
        if campo in att:
            att.remove(campo)
            self.riepilogo["campi_completati"] += 1
        if motivo:
            nota(self.righe[t], f"{campo}: {motivo}")
        if not att:
            self.stato["in_attesa"].pop(t, None)
        self.cambiato = True

    # --- giorni nuovi
    def giorni_nuovi(self) -> None:
        while self.tempo(10):
            d = date.fromisoformat(self.stato["ultimo_giorno"]) + timedelta(days=1)
            if d >= self.oggi:
                return
            try:
                oggi_df = self.f.perp_giorno(d)
                if oggi_df is None:
                    ritardo = (self.oggi - d).days
                    log(f"perp {d}: non ancora nell'archivio" + (f" (ATTENZIONE: {ritardo} giorni di ritardo)" if ritardo > 2 else ""))
                    return
                ieri_df = self.f.perp_giorno(d - timedelta(days=1))
                if ieri_df is None:
                    log(f"perp {d - timedelta(days=1)}: assente, serve per la finestra di 1.440 minuti; si riprova al giro dopo")
                    return
            except Exception as e:  # noqa: BLE001  rete: si riprova al giro dopo
                log(f"perp {d}: errore {type(e).__name__}: {e}; si riprova al giro dopo")
                return
            self.elabora_giorno(d, pd.concat([ieri_df, oggi_df], ignore_index=True))

    def elabora_giorno(self, d: date, df: pd.DataFrame) -> None:
        g = griglia(df, d - timedelta(days=1), 2)
        z = calcola_z(g)
        oggi_m = g["t_ms"].to_numpy() >= ms_giorno(d)
        gd = g[oggi_m]
        zd = z[oggi_m]
        # controlli di qualità del giorno (solo log e note, nessuna correzione)
        presenti = int(gd["close"].notna().sum())
        zero = int((gd["quote_volume"].fillna(-1) == 0).sum())
        qv = gd["quote_volume"].to_numpy(float)
        fuori = int(np.nansum(np.abs(gd["delta"].to_numpy(float)) > qv * (1 + 1e-6) + 1))
        zdef = int(np.isfinite(zd).sum())
        avvisi = []
        if presenti < 1440:
            avvisi.append(f"{1440 - presenti} minuti mancanti")
        if zero:
            avvisi.append(f"{zero} minuti a volume zero")
        if fuori:
            avvisi.append(f"{fuori} minuti con delta fuori da ±volume")
        if zdef < 1440 - zero:
            avvisi.append(f"z definito in {zdef} minuti")
        eventi, ultimi = trova_eventi(gd["t_ms"].to_numpy(), zd, self.stato["ultimi_eventi"])
        zmin = f"{np.nanmin(zd):.2f}" if zdef else "n.d."
        log(f"perp {d}: {presenti} minuti, z min {zmin}, {len(eventi)} eventi"
            + (f" · ATTENZIONE: {'; '.join(avvisi)}" if avvisi else ""))
        ix = {int(t): k for k, t in enumerate(gd["t_ms"].to_numpy())}
        for e in eventi:
            k = ix[e["t_ms"]]
            r = gd.iloc[k]
            t = t_str(e["t_ms"])
            val = {"supera": "|".join(str(S) for S in e["supera"]),
                   **{f"conta_s{S}": "1" if e["conta"][S] else "0" for S in SOGLIE},
                   "z": _fmt(e["z"], 4), "close_perp": _fmt(r["close"]), "delta_perp_usd": _fmt(r["delta"], 0),
                   "quote_volume_usd": _fmt(r["quote_volume"], 0)}
            self.riepilogo["eventi_nuovi"] += t not in self.righe
            unisci(self.righe, t, val, self.oggi)
            log(f"  evento {t} z {e['z']:.2f} delta {r['delta'] / 1e6:+.1f} M$ soglie contate "
                f"{[S for S in SOGLIE if e['conta'][S]]}")
            att = campi_vuoti(self.righe[t])
            if att:
                self.stato["in_attesa"][t] = att
        self.stato["ultimi_eventi"] = ultimi
        self.stato["ultimo_giorno"] = d.isoformat()
        self.riepilogo["giorni"].append(d.isoformat())
        self.cambiato = True
        self.salva()

    # --- campi da completare
    def attese(self, campo) -> list[str]:
        return sorted(t for t, a in self.stato["in_attesa"].items() if campo in a)

    def scaduto(self, t: str) -> bool:
        return (self.oggi - date.fromisoformat(t[:10])).days > ATTESA_MAX_GIORNI

    def _rinuncia(self, gruppi: dict, campi, motivo_base: str) -> None:
        for ts in gruppi:
            if self.scaduto(ts):
                for c in campi:
                    if c in self.stato["in_attesa"].get(ts, []):
                        self.chiudi(ts, c, f"{motivo_base} dopo {ATTESA_MAX_GIORNI} giorni")

    def completa_spot(self) -> None:
        per_giorno: dict = {}
        for t in self.attese("spot"):
            per_giorno.setdefault(t[:10], []).append(t)
        for gs, ts in sorted(per_giorno.items()):
            if not self.tempo(10):
                return
            try:
                ris = self.f.spot_minuti(date.fromisoformat(gs), [t_ms(t) for t in ts])
            except Exception as e:  # noqa: BLE001
                log(f"spot {gs}: errore {type(e).__name__}: {e}; si riprova al giro dopo")
                ris = None
            if ris is None:
                self._rinuncia(ts, ["spot"], "spot non disponibile")
                continue
            for t in ts:
                v = ris.get(t_ms(t), float("nan"))
                unisci(self.righe, t, {"delta_spot_usd": _fmt(v, 0), "solo_binance_spot": _flag(v)}, self.oggi)
                self.chiudi(t, "spot", None if math.isfinite(v) else "minuto spot assente o a volume zero")

    def completa_sede(self, sede: str) -> None:
        per_file: dict = {}
        for t in self.attese(sede):
            d = giorno_di(t_ms(t)) if sede == "bybit" else giorno_okx(t_ms(t))
            per_file.setdefault(d, []).append(t)
        for d, ts in sorted(per_file.items()):
            if not self.tempo(20):
                log(f"{sede} {d}: tempo del giro finito, al giro dopo")
                return
            chiave = f"{sede}:{d.isoformat()}"
            try:
                ris = self.f.trade_minuti(sede, d, [t_ms(t) for t in ts], self.scadenza)
            except Scaduto:
                n = self.stato["tentativi"].get(chiave, 0) + 1
                self.stato["tentativi"][chiave] = n
                self.cambiato = True
                log(f"{sede} {d}: lettura interrotta dal limite di tempo (tentativo {n}); al giro dopo")
                ris = None
            except Exception as e:  # noqa: BLE001
                log(f"{sede} {d}: errore {type(e).__name__}: {str(e)[:120]}; si riprova al giro dopo")
                ris = None
            if ris is None:
                self._rinuncia(ts, [sede], f"file {sede} non disponibile")
                continue
            self.stato["tentativi"].pop(chiave, None)
            for t in ts:
                a = ris.get(t_ms(t))
                v = a["delta"] if a else float("nan")
                unisci(self.righe, t, {f"delta_{sede}_usd": _fmt(v, 0), f"solo_binance_{sede}": _flag(v)}, self.oggi)
                motivo = None
                if a is None:
                    motivo = "nessun trade nel minuto"
                elif not math.isfinite(v):
                    motivo = "lato del taker non riconosciuto"
                cp = self.righe[t]["close_perp"]
                if a and cp and a["close"] and abs(math.log(a["close"] / float(cp))) > TOLL_PREZZO:
                    nota(self.righe[t], f"{sede}: prezzo {a['close']} lontano dal perp {cp} (incoerente)")
                    log(f"  ATTENZIONE {sede} {t}: prezzo {a['close']} contro perp {cp}")
                self.chiudi(t, sede, motivo)
            log(f"{sede} {d}: {len(ts)} eventi completati")

    def completa_esiti(self) -> None:
        ts = sorted(set(t for c in ESITI for t in self.attese(c)))
        if not ts:
            return
        for t in ts:
            if not self.tempo(10):
                return
            tm = t_ms(t)
            d0 = giorno_di(tm)
            d_fine = giorno_di(tm + 60_000 * (1 + max(ORIZZ)))
            parti, d = [], d0
            while d <= d_fine:
                try:
                    df = self.f.perp_giorno(d)
                except Exception as e:  # noqa: BLE001
                    log(f"perp {d}: errore {type(e).__name__}: {e}")
                    df = None
                if df is None:
                    break
                parti.append(df)
                d += timedelta(days=1)
            if not parti:
                self._rinuncia([t], ESITI, "perp non disponibile")
                continue
            ng = (d - d0).days
            g = griglia(pd.concat(parti, ignore_index=True), d0, ng)
            es = calcola_esiti(tm, g, ms_giorno(d0) + ng * 86_400_000)
            att = list(self.stato["in_attesa"].get(t, []))
            for c in ESITI:
                if c in att and c in es:
                    v = es[c]
                    unisci(self.righe, t, {c: _fmt(v) if c == "close_t1" else _fmt(v, 8)}, self.oggi)
                    self.chiudi(t, c, None if math.isfinite(v) else "minuto del perp mancante")
            if any(c in self.stato["in_attesa"].get(t, []) for c in ESITI):
                self._rinuncia([t], ESITI, "perp non disponibile")

    def esegui(self) -> dict:
        if not self.da_fare():
            log(f"niente da fare (ultimo giorno {self.stato['ultimo_giorno']}, nessun campo in attesa)")
            self.salva()
            return self.riepilogo
        for passo in (self.giorni_nuovi, self.completa_spot, self.completa_esiti,
                      lambda: self.completa_sede("okx"), lambda: self.completa_sede("bybit")):
            try:
                passo()
            except Exception as e:  # noqa: BLE001  una fonte rotta non ferma gli altri passi
                log(f"ERRORE in un passo: {type(e).__name__}: {e}")
                traceback.print_exc(limit=3)
            self.salva()
        self.riepilogo["in_attesa"] = len(self.stato["in_attesa"])
        att = {}
        for a in self.stato["in_attesa"].values():
            for c in a:
                att[c] = att.get(c, 0) + 1
        log(f"fine: giorni {self.riepilogo['giorni'] or 'nessuno'}, eventi nuovi {self.riepilogo['eventi_nuovi']}, campi "
            f"completati {self.riepilogo['campi_completati']}, eventi con campi in attesa {self.riepilogo['in_attesa']} {att}")
        for x in self.f.download:
            log(f"  scaricato {x['url']}: {x['mb']} MB in {x['s']} s")
        return self.riepilogo


def giro(cartella: Path = DIR, fonti: Fonti | None = None, oggi: date | None = None, limite_s: float = LIMITE_S,
         primo: date = PRIMO_GIORNO) -> dict | None:
    """Un giro completo; non solleva mai eccezioni (ritorna None in caso di errore inatteso)."""
    try:
        oggi = oggi or datetime.now(timezone.utc).date()
        return Giro(Path(cartella), fonti or Fonti(), oggi, limite_s, primo).esegui()
    except Exception as e:  # noqa: BLE001
        log(f"ERRORE inatteso: {type(e).__name__}: {e}")
        traceback.print_exc(limit=5)
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default=str(DIR))
    ap.add_argument("--primo", default=PRIMO_GIORNO.isoformat(), help="primo giorno del registro (solo per prove)")
    ap.add_argument("--limite", type=float, default=LIMITE_S)
    a = ap.parse_args(argv)
    t0 = time.monotonic()
    giro(Path(a.dir), primo=date.fromisoformat(a.primo), limite_s=a.limite)
    log(f"durata {time.monotonic() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
