"""Registro dell'eccesso short (Lezioni 139 e 141): SOLO annotazione, nessun avviso e nessun effetto sulle posizioni di W3.2.

L'«eccesso short» resta un'ipotesi (Lezione 141): prima di preregistrarla servono altri short con evento seguiti in tempo reale
(almeno 3 chiusi, Δlog > 0 in almeno 2 su 3). Questo modulo li annota: per ogni short W3.2 dal vivo (ingresso dal DA in poi)
il PRIMO evento del trade e, alla chiusura, l'esito.

Evento (definizioni identiche a research/w33_verifica/motore.py, Sim._event, e research/tp_capitolazione), alla chiusura del
giorno t, con t dopo il giorno d'ingresso, nessuna uscita nel giorno t e nessuna uscita settimanale decisa quel giorno:
- A1,5: discesa (Rif − C[t]) ≥ 1,5 · ATRw, con Rif = C[t−3] (il prezzo d'ingresso se t−3 precede l'ingresso);
- B3:   (EMA21w − C[t]) ≥ 3 · ATRw;
ATRw ed EMA21w dell'ultima settimana chiusa (aggiornati la domenica, come il trailing). Azione ipotetica: vendere metà
all'apertura successiva (prezzo registrato = apertura del giorno t+1, senza slippage; nel Δlog lo slippage e le commissioni
sono quelli del motore).

Esito alla chiusura dello short: prezzo d'uscita di W3.2 e Δlog = log(1 + pnl con metà venduta all'evento) − log(1 + pnl di
W3.2), sul capitale del trade, con slippage 0,1%, commissione perp e funding reale dei giorni dopo la vendita (stessa
contabilità di radar.weekly.simulate e del motore di ricerca: Δlog positivo = vendere metà avrebbe reso di più).

File: data/eccesso_short.csv (una riga per trade, scritta quando è nota l'apertura successiva all'evento; l'esito si aggiunge
alla chiusura). Le righe già scritte non si cancellano se una revisione dei dati sposta l'evento (è un registro).
"""
from __future__ import annotations

import csv
import io

import numpy as np
import pandas as pd

from . import weekly as W
from .data import DATA_DIR, write_atomic

FILE = DATA_DIR / "eccesso_short.csv"
DA = "2026-11-01"            # short dal vivo: BTC dal 16/11/2026, ETH dal 09/11/2026 (inizializzati con i loro eventi)
A_K, A_N, B_K, Q = 1.5, 3, 3.0, 0.5
COLS = ["asset", "segnale", "ingresso", "evento", "definizione", "chiusura_evento", "atr_w", "ema21_w", "esecuzione",
        "prezzo_apertura", "uscita", "prezzo_uscita", "motivo_uscita", "dlog", "registrato"]


def _weekly_daily(f: pd.DataFrame, w: pd.DataFrame, col: str) -> pd.Series:
    """Valore dell'ultima settimana W-SUN chiusa per ogni giorno (la domenica: la settimana appena chiusa)."""
    return w[col].reindex(f.index, method="ffill")


def primo_evento(f: pd.DataFrame, w: pd.DataFrame, tr: dict) -> dict | None:
    """Primo evento A1,5 | B3 di uno short (tr = trade grezzo di weekly.simulate, aperto o chiuso), oppure None."""
    if tr.get("side") != "short":
        return None
    idx = f.index
    C, O = f["close"].to_numpy(float), f["open"].to_numpy(float)
    atr, ema = _weekly_daily(f, w, "atr").to_numpy(float), _weekly_daily(f, w, "ema21").to_numpy(float)
    i0 = idx.searchsorted(pd.Timestamp(tr["entry"]))
    i1 = idx.searchsorted(pd.Timestamp(tr["exit"])) if tr.get("exit") else len(idx)   # giorno d'uscita escluso
    for t in range(i0 + 1, min(i1, len(idx))):
        day = idx[t]
        if day.dayofweek == 6 and day in w.index and W._decide(w.loc[day], -1):
            continue                                  # uscita settimanale decisa: nessun evento quel giorno (come il motore)
        ref = C[t - A_N] if t - A_N >= i0 else tr["entry_px"]
        a = (ref - C[t]) >= A_K * atr[t]
        b = (ema[t] - C[t]) >= B_K * atr[t]
        if not (a or b):
            continue
        e = t + 1
        return {"evento": str(day.date()), "definizione": "+".join(x for x, ok in (("A1,5", a), ("B3", b)) if ok),
                "chiusura_evento": round(float(C[t]), 2), "atr_w": round(float(atr[t]), 2), "ema21_w": round(float(ema[t]), 2),
                "esecuzione": str(idx[e].date()) if e < len(idx) else None,
                "prezzo_apertura": round(float(O[e]), 2) if e < len(idx) else None}
    return None


def dlog(f: pd.DataFrame, tr: dict, e: int) -> float | None:
    """Δlog del trade chiuso `tr` se si fosse venduta metà all'apertura del giorno di indice e (vedi il docstring del modulo)."""
    if not tr.get("exit") or tr.get("exit_px") is None:
        return None
    idx = f.index
    O, C = f["open"].to_numpy(float), f["close"].to_numpy(float)
    FU = f["funding"].fillna(0).to_numpy(float)
    i0, i1 = idx.searchsorted(pd.Timestamp(tr["entry"])), idx.searchsorted(pd.Timestamp(tr["exit"]))
    if not i0 < e <= i1:
        return None
    sg, fr = -1, W.FEE_PERP
    lt = W.exposure(sg, tr["sig_close"], tr["atr"])
    q = sg * lt / (O[i0] * (1 + W.SLIP * sg))          # quantità per 1 $ di capitale del trade (eq0 = 1)
    pe = O[e] * (1 - W.SLIP * sg)                       # vendita di metà all'apertura, con slippage
    px = float(tr["exit_px"])
    h = Q * q
    delta = h * (pe - px) - abs(h) * fr * (pe - px) + h * float(np.sum(C[e:i1] * FU[e:i1]))
    p0 = float(tr["pnl"])
    return float(np.log1p(p0 + delta) - np.log1p(p0))


def _read(path) -> list[dict]:
    try:
        with open(path, newline="") as fh:
            return [dict(r) for r in csv.DictReader(fh)]
    except OSError:
        return []


def _write(path, rows: list[dict]) -> None:
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=COLS, extrasaction="ignore", lineterminator="\n")
    wr.writeheader()
    for r in rows:
        wr.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in COLS})
    write_atomic(path, buf.getvalue())


def update(frames: dict, now=None, path=None) -> dict:
    """frames = {asset: feature giornaliere (None se l'asset non è calcolato)}. Aggiunge le righe nuove e l'esito degli short
    chiusi; restituisce {"righe": [...], "nuove": n, "esiti": n} per il report (solo informazione)."""
    path = path or FILE
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    rows = _read(path)
    by = {(r["asset"], r["segnale"]): r for r in rows}
    nuove = esiti = 0
    for a, f in frames.items():
        if f is None or len(f) == 0:
            continue
        f = f[f["close"].notna()]
        r = W.simulate(f)
        trades = r["trades"] + ([r["open"]] if r["open"] else [])
        for tr in trades:
            if tr["side"] != "short" or tr["entry"] < DA:
                continue
            k = (a, tr["signal"])
            row = by.get(k)
            if row is None:
                ev = primo_evento(f, r["weekly"], tr)
                if ev is None:
                    continue
                if ev["prezzo_apertura"] is None:
                    print(f"[eccesso_short] {a} short del {tr['entry']}: evento {ev['definizione']} alla chiusura del "
                          f"{ev['evento']}, apertura successiva non ancora nei dati")
                    continue
                row = {"asset": a, "segnale": tr["signal"], "ingresso": tr["entry"],
                       **{c: ev[c] for c in ("evento", "definizione", "chiusura_evento", "atr_w", "ema21_w", "esecuzione",
                                             "prezzo_apertura")},
                       "registrato": now.strftime("%Y-%m-%d %H:%M UTC")}
                rows.append(row)
                by[k] = row
                nuove += 1
                print(f"[eccesso_short] {a} short del {tr['entry']}: evento {row['definizione']} ({row['evento']}), "
                      f"apertura successiva {row['prezzo_apertura']} (solo registro)")
            if tr.get("exit") and not row.get("uscita"):
                e = f.index.searchsorted(pd.Timestamp(row["esecuzione"]))
                d = dlog(f, tr, e)
                row.update(uscita=tr["exit"], prezzo_uscita=tr["exit_px"], motivo_uscita=tr["reason"],
                           dlog=None if d is None else round(d, 6))
                esiti += 1
                print(f"[eccesso_short] {a} short del {tr['entry']} chiuso il {tr['exit']} a {tr['exit_px']}: Δlog "
                      f"{'n.d.' if d is None else f'{d:+.4f}'} (vendere metà all'evento contro tenere)")
    if nuove or esiti:
        _write(path, rows)
    return {"righe": rows, "nuove": nuove, "esiti": esiti,
            "nota": "Solo registro dell'ipotesi «eccesso short» (Lezione 141): nessun avviso, W3.2 non cambia."}
