"""premi · PANNELLI: dai grezzi dell'archivio (pr_scarica.py) ai file compatti in research/premi/cache, con impronta SHA256.

Uso:  python3 -I research/premi/pr_pannelli.py            (scrive cache/ e MANIFEST.txt; non calcola rendimenti di strategie)
Convenzioni
  - Giorno D = [00:00, 24:00) UTC. Il funding pagato all'istante t spetta a chi è in posizione PRIMA di t: si attribuisce al
    giorno di (t − 1 minuto). Il pagamento delle 00:00 di lunedì è quindi di domenica: non lo prende chi entra lunedì alle 00:00.
  - Serie = simbolo + tratto: un buco di almeno 2 giorni senza scambi (volume zero o candela assente, anche nei file giornalieri) apre un tratto nuovo
    (moneta delistata e riquotata, spesso con un altro prezzo unitario). I simboli ...SETTLED sono serie a sé.
"""
from __future__ import annotations

import hashlib
import io
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pr_scarica import RAW  # noqa: E402

CACHE = HERE / "cache"
MESE_FINE = "2026-11"
KCOL = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count", "tbv", "tbqv", "ignore"]


def _csv(z: Path, nomi: list[str]) -> pd.DataFrame:
    with zipfile.ZipFile(z) as f:
        b = f.read(f.namelist()[0])
    prima = b[:40].decode("utf8", "ignore")
    testa = 0 if re.match(r"[a-z]", prima) else None
    d = pd.read_csv(io.BytesIO(b), header=testa)
    d = d.iloc[:, :len(nomi)]
    d.columns = nomi
    return d


def _t(x: pd.Series) -> pd.DatetimeIndex:
    x = x.astype("int64")
    x = x.where(x < 10**14, x // 1000)                  # dal 2025 lo spot è in microsecondi
    return pd.DatetimeIndex(pd.to_datetime(x, unit="ms"))


def candele(base: str, anche: str | None = None) -> pd.DataFrame | None:
    fs = sorted((RAW / base).glob("*.zip"))
    if fs and anche:
        fs += sorted((RAW / anche).glob("*.zip"))
    if not fs:
        return None
    d = pd.concat([_csv(f, KCOL) for f in fs])
    d.index = _t(d["open_time"])
    d = d[~d.index.duplicated()].sort_index()
    return d[["open", "high", "low", "close", "volume", "quote_volume", "tbv"]].astype(float)


def funding(simbolo: str) -> pd.Series | None:
    fs = sorted((RAW / f"data/futures/um/monthly/fundingRate/{simbolo}").glob("*.zip"))
    if not fs:
        return None
    d = pd.concat([_csv(f, ["calc_time", "ore", "rate"]) for f in fs])
    t = _t(d["calc_time"]).floor("min")
    s = pd.Series(d["rate"].to_numpy(float), index=t)
    return s[~s.index.duplicated()].sort_index()


def tratti(volume: pd.Series, buco: int = 2) -> pd.Series:
    """Numero di tratto per ogni giorno con scambi (indice = soli giorni con volume > 0)."""
    v = volume[volume > 0]
    salto = v.index.to_series().diff().dt.days.fillna(1) > buco
    return salto.cumsum().astype(int)


def alt() -> None:
    sim = [s for s in (RAW / "simboli.txt").read_text().split() if re.search(r"USDT(_?SETTLED)*$", s)]
    out, note = [], []
    for s in sim:
        k = candele(f"data/futures/um/monthly/klines/{s}/1d", f"data/futures/um/daily/klines/{s}/1d")
        if k is None:
            note.append(f"{s}: senza candele"); continue
        f = funding(s)
        tr = tratti(k["volume"])
        k = k.loc[tr.index]
        k["f"] = np.nan
        if f is None:
            note.append(f"{s}: senza funding")
        else:
            g = f.groupby((f.index - pd.Timedelta(minutes=1)).normalize()).sum()
            k["f"] = g.reindex(k.index)
        k["tbs"] = k["tbv"] / k["volume"]
        k["serie"] = [s if n == 0 else f"{s}#{n + 1}" for n in tr]
        out.append(k)
    d = pd.concat(out)
    d.index.name = "data"
    d = d.reset_index()
    d["quote_volume"] = d["quote_volume"].round(0)
    d["tbs"] = d["tbs"].round(5)
    d["f"] = d["f"].round(8)
    d = d[["serie", "data", "open", "high", "low", "close", "quote_volume", "tbs", "f"]].sort_values(["serie", "data"])
    d.to_csv(CACHE / "alt_1d.csv.gz", index=False, compression={"method": "gzip", "mtime": 0, "compresslevel": 9})
    (CACHE / "alt_note.txt").write_text("\n".join(note) + "\n")
    print(len(d), "righe,", d["serie"].nunique(), "serie,", len(note), "note")


def btceth() -> None:
    for a in ("BTC", "ETH"):
        s = candele(f"data/spot/monthly/klines/{a}USDT/1h")
        p = candele(f"data/futures/um/monthly/klines/{a}USDT/1h")
        mk = candele(f"data/futures/um/monthly/markPriceKlines/{a}USDT/1h")
        f = funding(f"{a}USDT")
        idx = pd.date_range("2020-01-01", f"{MESE_FINE}-30 23:00", freq="h")
        d = pd.DataFrame(index=idx)
        d["so"], d["sc"] = s["open"], s["close"]
        d["po"], d["ph"], d["pc"] = p["open"], p["high"], p["close"]
        manca = int(d["so"].isna().sum()), int(d["po"].isna().sum())
        d[["sc", "pc"]] = d[["sc", "pc"]].ffill(limit=12)      # manutenzioni: si resta all'ultimo prezzo noto
        d["so"] = d["so"].fillna(d["sc"]); d["po"] = d["po"].fillna(d["pc"]); d["ph"] = d["ph"].fillna(d["pc"])
        d["mh"] = mk["high"]                                   # le liquidazioni di Binance usano il mark, non l'ultimo prezzo
        nm = int(d["mh"].isna().sum()); d["mh"] = d["mh"].fillna(d["ph"])
        d["f"] = f.reindex(idx)                                # pagamento all'inizio dell'ora
        d.index.name = "t"
        d.to_csv(CACHE / f"{a.lower()}_1h.csv.gz", compression={"method": "gzip", "mtime": 0, "compresslevel": 9})
        print(a, len(d), "ore; ore mancanti spot/perp", manca, "; mark mancante", nm, "; pagamenti di funding", int(d["f"].notna().sum()))


def impronta(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def manifest() -> None:
    fs = sorted(CACHE.glob("*.csv.gz"))
    r = [f"{impronta(p)}  cache/{p.name}  {p.stat().st_size}\n" for p in fs]
    r += [f"{impronta(HERE.parents[1] / e)}  {e}  {(HERE.parents[1] / e).stat().st_size}\n" for e in
          ("research/trend_multi/data/IRX.csv.gz", "research/w32_ufficiale/f_lungo.csv.gz")]
    (HERE / "MANIFEST.txt").write_text("".join(r))
    print((HERE / "MANIFEST.txt").read_text())


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    cosa = sys.argv[1:] or ["btceth", "alt"]                   # "manifest" = solo le impronte
    if "btceth" in cosa:
        btceth()
    if "alt" in cosa:
        alt()
    manifest()
