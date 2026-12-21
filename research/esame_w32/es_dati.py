"""esame_w32 · DATI (sola lettura, PREREG.md §3). Riusa research/uscite_ideali/ui_dati.py (frame congelati al 24/11/2026, universo
delle 94 alt). Aggiunge: volume in dollari giornaliero delle alt (per le fasce di liquidità note alla data) e le candele a
1 minuto Binance spot/perp di BTC ed ETH (cache dello scratchpad, impronta SHA-256 verificata) per il rischio dentro la giornata."""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
UI = ROOT / "research" / "uscite_ideali"
if str(UI) not in sys.path:
    sys.path.insert(0, str(UI))
import ui_dati as D  # noqa: E402

W = D.W
END = D.END
START = {"BTC18": "2018-01-01", "BTC21": "2021-01-01", "ETH21": "2021-01-11"}
RIF = D.RIF_W32
SCRATCH = Path("/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad")
CACHE = Path(os.environ.get("ES_CACHE", str(SCRATCH / "cache_binance" / "build")))
MINUTI = {("BTC", "spot"): ("BTCUSDT_abs_spot.npz", "992fb6999d024a890f6f67b4de0af3c93b7046b8ab739f055a41516bce03f907"),
          ("ETH", "spot"): ("ETHUSDT_abs_spot.npz", "33298c551b6f451f2fc309049358f41337d59b2d5b2b0da7450c4473a08eba7c"),
          ("BTC", "perp"): ("BTCUSDT_1m.npz", "9250fac3ff5a070970e4cd53147f82631114a23fbdc4c45ba987fe3816b53aaa"),
          ("ETH", "perp"): ("ETHUSDT_1m.npz", "43e4157d0375df19a4175d67759ff031045e1cde92ebc8439d4c5ab17ee34822")}


def minuti_ok() -> list:
    """Elenco dei problemi sui file a 1 minuto (vuoto = tutto a posto): mancanti o con impronta diversa."""
    err = []
    for (a, m), (nome, sha) in MINUTI.items():
        p = CACHE / nome
        if not p.exists():
            err.append(f"manca {p}")
        else:
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for b in iter(lambda: fh.read(1 << 22), b""):
                    h.update(b)
            if h.hexdigest() != sha:
                err.append(f"impronta diversa: {p}")
    return err


def minuti(asset: str, mercato: str) -> dict:
    """{'g': giorno (int, giorni dal 1970) di ogni minuto, 't': ms, 'o','h','l','c'} fino al 24/11/2026 compreso."""
    z = np.load(CACHE / MINUTI[(asset, mercato)][0])
    assert 2.4e7 < z["t"][0] < 3.1e7                             # minuti dal 1970 (UTC)
    t = z["t"].astype(np.int64) * 60_000
    fine = (pd.Timestamp(END) - pd.Timestamp(0)).days
    g = t // 86_400_000
    k = g <= fine
    return dict(t=t[k], g=g[k], **{c: z[c][k] for c in ("o", "h", "l", "c")})


def giorni_int(idx: pd.DatetimeIndex) -> np.ndarray:
    return np.array([(d - pd.Timestamp(0)).days for d in idx], dtype=np.int64)


def principali() -> dict:
    return {k: D.frame_principale(k) for k in START}


def alt_incluse() -> pd.DataFrame:
    u = D.universo("scanner")
    return u[u["incluso"]].reset_index(drop=True)


def volume_usd(ticker: str) -> pd.Series:
    p = D._perp(ticker)
    v = (p["volume"] * p["close"])
    return v[~v.index.duplicated(keep="last")].sort_index()


def fasce(vol: pd.DataFrame, attive: pd.DataFrame, n: int = 3, win: int = 90, minimo: int = 30) -> pd.DataFrame:
    """Fascia di liquidità (0 = bassa … n−1 = alta) di ogni alt in ogni giorno, costante nel mese solare: classifica, fra le alt
    attive il primo giorno del mese, della mediana del volume in dollari dei `win` giorni che finiscono il giorno PRIMA. −1 = nessuna."""
    idx = attive.index
    med = vol.reindex(idx).rolling(win, min_periods=minimo).median().shift(1)
    out = pd.DataFrame(-1, index=idx, columns=attive.columns, dtype=int)
    primo = idx.to_series().groupby(idx.to_period("M")).transform("min")
    for d0, giorni in primo.groupby(primo).groups.items():
        m = med.loc[d0].where(attive.loc[d0])
        m = m.dropna()
        if len(m) < n * 2:
            continue
        q = np.floor(m.rank(method="first").sub(1) / len(m) * n).astype(int)
        for t, v in q.items():
            out.loc[giorni, t] = int(v)
    return out
