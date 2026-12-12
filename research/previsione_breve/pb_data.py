"""Dati dello studio research/previsione_breve (PREREG.md, par. 3).

Nessun download: si riusano le cache già verificate degli studi precedenti (SQ_CACHE).
  - alc_build/{SYM}_5m.npz  (research/alc/alc_data.py build): candele 5m del perp USDT-M Binance 2020-01 -> 2026-11 costruite
    dai klines 1m letti PER POSIZIONE (lezione 144), con quote_volume, taker_buy_quote e OI di fine candela (nan = manca,
    OI <= 0 già escluso).
  - build/{SYM}_funding.npz (research/scalping_squeeze/sq_data.py): funding pagato, t = minuto del pagamento (00/08/16 UTC).

Costruisce SQ_CACHE/pb_build/{SYM}_1h.npz su una GRIGLIA ORARIA COMPLETA (t = minuto d'inizio, multipli di 60): o, h, l, c,
qv, tbq, oi (OI alla fine dell'ora = OI dell'ultima candela 5m dell'ora; nan se manca), fund (ultimo funding pagato con
t_pagamento <= fine dell'ora, in frazione), n5 (candele 5m presenti). Un'ora con meno di 12 candele 5m resta nan (mai
riempita).

Uso:  python3 -I pb_data.py build       (costruisce le candele orarie)
      python3 -I pb_data.py conteggi    (SOLO conteggi: ore, ore utilizzabili, dati mancanti; nessun esito)
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("SQ_CACHE",
                       "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache_binance")
BUILD = os.path.join(CACHE, "pb_build")
SYMBOLS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}


def _m(y: int, mo: int, d: int) -> int:
    return int(datetime(y, mo, d, tzinfo=timezone.utc).timestamp() // 60)


T_DATA0 = _m(2020, 1, 1)
T_END = _m(2026, 12, 1)          # primo minuto escluso (dati fino al 30/11/2026 23:59)


def hourly_from_5m(z: dict, t0: int = T_DATA0, t_end: int = T_END) -> dict:
    """Candele 5m -> griglia oraria completa [t0, t_end). Un'ora è valida solo con tutte e 12 le candele 5m."""
    t5 = np.asarray(z["t"], dtype=np.int64)
    keep = (t5 >= t0) & (t5 < t_end)
    t5 = t5[keep]
    grid = np.arange(t0, t_end, 60, dtype=np.int64)
    n = len(grid)
    hi_idx = (t5 - t0) // 60
    pos = (t5 - t0) % 60 // 5                                # 0..11 dentro l'ora
    n5 = np.bincount(hi_idx, minlength=n)
    out = {"t": grid, "n5": n5.astype(np.int64)}

    def by_pos(col, p):
        a = np.full(n, np.nan)
        m = pos == p
        a[hi_idx[m]] = np.asarray(z[col], float)[keep][m]
        return a

    o, c = by_pos("o", 0), by_pos("c", 11)
    h = np.full(n, -np.inf)
    l = np.full(n, np.inf)
    np.maximum.at(h, hi_idx, np.asarray(z["h"], float)[keep])
    np.minimum.at(l, hi_idx, np.asarray(z["l"], float)[keep])
    qv = np.bincount(hi_idx, weights=np.asarray(z["qv"], float)[keep], minlength=n)
    tbq = np.bincount(hi_idx, weights=np.asarray(z["tbq"], float)[keep], minlength=n)
    oi = by_pos("oi", 11) if "oi" in z else np.full(n, np.nan)
    full = n5 == 12
    for k, a in (("o", o), ("h", h), ("l", l), ("c", c), ("qv", qv), ("tbq", tbq)):
        a = a.astype(float)
        a[~full] = np.nan
        out[k] = a
    oi = np.where(full & (oi > 0), oi, np.nan)
    out["oi"] = oi
    return out


def attach_funding(hb: dict, f_t: np.ndarray, f_rate: np.ndarray) -> np.ndarray:
    """Ultimo funding pagato con t_pagamento <= fine dell'ora (t + 60). nan prima del primo pagamento."""
    f_t = np.asarray(f_t, dtype=np.int64)
    order = np.argsort(f_t, kind="stable")
    f_t, f_rate = f_t[order], np.asarray(f_rate, float)[order]
    j = np.searchsorted(f_t, hb["t"] + 60, side="right") - 1
    out = np.full(len(hb["t"]), np.nan)
    ok = j >= 0
    out[ok] = f_rate[j[ok]]
    return out


def build(asset: str) -> str:
    sym = SYMBOLS[asset]
    z = np.load(os.path.join(CACHE, "alc_build", f"{sym}_5m.npz"))
    z = {k: z[k] for k in z.files}
    hb = hourly_from_5m(z)
    f = np.load(os.path.join(CACHE, "build", f"{sym}_funding.npz"))
    hb["fund"] = attach_funding(hb, f["t"], f["rate"])
    os.makedirs(BUILD, exist_ok=True)
    np.savez_compressed(os.path.join(BUILD, f"{sym}_1h.npz"), **hb)
    return (f"{asset}: {len(hb['t'])} ore sulla griglia, complete {int((hb['n5'] == 12).sum())}, "
            f"con OI {int(np.isfinite(hb['oi']).sum())}, con funding {int(np.isfinite(hb['fund']).sum())}")


def load_hourly(asset: str) -> dict:
    z = np.load(os.path.join(BUILD, f"{SYMBOLS[asset]}_1h.npz"))
    return {k: z[k] for k in z.files}


def counts() -> None:
    """Solo conteggi (FASE 1, lezione 132): nessun rendimento futuro, nessun esito."""
    sys.path.insert(0, HERE)
    import pb_core as C
    for asset in SYMBOLS:
        hb = load_hourly(asset)
        F = C.features(hb)
        td = F["tdec"]
        for name, a, b in (("riscaldamento 2020", T_DATA0, C.T_DEV0), ("sviluppo 2021-24", C.T_DEV0, C.T_TEST0),
                           ("prova 2025-11/2026", C.T_TEST0, T_END)):
            m = (td >= a) & (td < b)
            core = F["core"] & m
            miss = {f: int((~np.isfinite(F["X"][:, j]) & core).sum()) for j, f in enumerate(C.FEATURES)}
            print(f"{asset} {name}: ore {int(m.sum())}, con ingressi di prezzo validi {int(core.sum())}, "
                  f"mancanti fra queste: {miss}")
        for H in C.HORIZONS_A + (24,):
            for name, a, b in (("sviluppo", C.T_DEV0, C.T_TEST0), ("prova", C.T_TEST0, T_END)):
                m = F["core"] & (td >= a) & (td < b) & (td + 60 * H <= T_END)
                al = m & ((td // 60) % H == 0)
                print(f"{asset} H={H}h {name}: decisioni orarie possibili {int(m.sum())} "
                      f"(indipendenti ~{int(m.sum()) // H}; allineate per il conto descrittivo {int(al.sum())})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "conteggi"])
    a = ap.parse_args()
    if a.cmd == "build":
        for asset in SYMBOLS:
            print(build(asset))
    else:
        counts()
    return 0


if __name__ == "__main__":
    sys.exit(main())
