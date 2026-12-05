"""Tenuta storica (N4, D3/D6/W10) dei supporti e resistenze di STRUTTURA (radar/livelli.struttura, dal 05/12/2026) contro livelli
casuali: stessa definizione, stesso codice e stessi semi dello studio N4 (research/notte_1511/n4/b_sr.py: outcome, analyse), cambia
solo la fonte dei livelli. A ogni domenica dal 03/01/2021 si calcolano i livelli con i soli dati fino a quel giorno
(livelli.struttura sul giornaliero ≤ t: pivot settimanali con 4 settimane complete dopo, nessun dato futuro); la zona è la fascia
del livello allargata di 0,25 ATR per lato come in b_sr.py; 20 zone casuali per zona reale (stessa larghezza, distanza casuale nella
stessa fascia di distanza). Tutti i livelli di struttura sono settimanali: tipo "W" (e "tutti").
Uscite (NON sovrascrivono quelle dello studio): research/preview/struttura/b_eventi.csv, b_tenuta.csv e research/preview/sr_hold_struttura.json
(stesso formato di sr_hold.json, letto da radar/preview.sr_rows per i livelli con "struttura").
Uso: python3 research/preview/sr_hold_struttura.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
N4 = ROOT / "research" / "notte_1511" / "n4"
OUT = HERE / "struttura"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(N4))
import b_sr  # noqa: E402  (outcome, bucket, analyse, BUCKETS, SCALES, NRAND dello studio)
from n4_data import raw  # noqa: E402
from radar import livelli  # noqa: E402


def eventi() -> pd.DataFrame:
    f = raw()
    w = f[["open", "high", "low", "close"]].resample("W-SUN").agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    w = w[w.index <= f.index[-1]]
    D = {k: f[k].to_numpy(float) for k in ("high", "low", "close")}
    Wk = {k: w[k].to_numpy(float) for k in ("high", "low", "close")}
    rng = np.random.default_rng(1511)
    ohlc = f[["open", "high", "low", "close"]]
    rows = []
    for t in (t for t in w.index if t >= pd.Timestamp("2021-01-03")):
        px = float(f.loc[t, "close"])
        atr = float(f.loc[t, "atr"]) if "atr" in f and pd.notna(f.loc[t, "atr"]) else px * 0.03     # come radar/levels.py
        it, iw = f.index.get_loc(t), w.index.get_loc(t)
        zs = []
        for z in livelli.struttura(ohlc[ohlc.index <= t], px):
            lo, hi = z["fascia"][0] - 0.25 * atr, z["fascia"][1] + 0.25 * atr
            side = "S" if z["tipo"] == "supporto" else "R"
            if (side == "S" and hi >= px) or (side == "R" and lo <= px):
                continue
            dist = abs(z["prezzo"] / px - 1)
            b = b_sr.bucket(dist)
            if b is None:
                continue
            zs.append(dict(lo=lo, hi=hi, side=side, dist=dist, b=b, typ="W", F=False, real=1, mid=z["prezzo"]))
            a_, b_ = [(a, bb) for a, bb, lab in b_sr.BUCKETS if lab == b][0]
            k, tries = 0, 0
            while k < b_sr.NRAND and tries < 500:
                tries += 1
                dd = rng.uniform(a_, b_)
                mid = px * (1 - dd) if side == "S" else px * (1 + dd)
                rlo, rhi = lo + (mid - z["prezzo"]), hi + (mid - z["prezzo"])
                if (side == "S" and rhi >= px) or (side == "R" and rlo <= px):
                    continue
                zs.append(dict(lo=rlo, hi=rhi, side=side, dist=dd, b=b, typ="W", F=False, real=0, mid=mid))
                k += 1
        for z in zs:
            r = dict(snap=t, **z)
            for sc, (tf, x, nt, no) in b_sr.SCALES.items():
                A, i0 = (D, it) if tf == "d" else (Wk, iw)
                r[sc] = b_sr.outcome(A["high"], A["low"], A["close"], i0, z["lo"], z["hi"], z["side"], x, nt, no)
            rows.append(r)
    E = pd.DataFrame(rows)
    E["month"] = E.snap.dt.to_period("M").astype(str)
    E["half"] = np.where(E.snap <= "2023-12-31", "2021-23", "2024-26")
    OUT.mkdir(exist_ok=True)
    E.to_csv(OUT / "b_eventi.csv", index=False, float_format="%.6g")
    return E


def main() -> None:
    E = eventi()
    b_sr.HERE = OUT                     # analyse scrive b_tenuta.csv qui, non nella cartella dello studio
    S = b_sr.analyse(E)
    S = S[S["scala"].isin(["D3", "W10"]) & S["tipo"].isin(["W", "tutti"])]
    pc = lambda x: round(float(x) * 100, 1)
    rows = [{"scale": r.scala, "side": r.lato, "type": r.tipo, "dist": r.distanza, "touches": int(r.n_tocchi),
             "hold_pct": pc(r.P_tenuta), "random_pct": pc(r.P_tenuta_casuale), "diff_pts": pc(r["diff"]),
             "ci_diff": [pc(r.ic_lo), pc(r.ic_hi)]} for _, r in S.iterrows()]
    core = S[(S.tipo != "tutti") & (S.distanza != "tutte")]
    out = {"source": f"research/preview/struttura/b_tenuta.csv: livelli di struttura (radar/livelli.struttura) dal 03/01/2021 al "
                     f"{E.snap.max().strftime('%d/%m/%Y')}, {int(E.real.sum())} zone reali contro {int((E.real == 0).sum())} casuali, "
                     "stessa definizione e stesso codice dello studio N4 (b_sr.py). Tenuta = rimbalzo di x% oltre la zona prima di una "
                     "chiusura x% oltre il lato opposto, dopo il primo tocco (D3: x = 3% in 30 giorni; W10: x = 10% in 12 settimane).",
           "verdict": f"{int(core.bh.sum())}/{len(core)} test superano la correzione (Benjamini-Hochberg 10%).",
           "rows": rows}
    (HERE / "sr_hold_struttura.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(out["source"]); print(out["verdict"])
    for r in rows:
        if r["scale"] == "D3":
            print(r)


if __name__ == "__main__":
    main()
