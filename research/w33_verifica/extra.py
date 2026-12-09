"""w33_verifica · analisi aggiuntive NON preregistrate (dichiarate in RISULTATI.md, "Deviazioni"): solo diagnostica, nessun
criterio. 1) escursione massima in R di ogni long di W3.2 (BTC dal 2018) con e senza ritardo di 1 giorno e giorno del TP 2,5R;
2) V1 contro V0 senza il long del 2019 e senza i long 2019 e 2024. Output: extra.txt.
Uso: python3 research/w33_verifica/extra.py"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
import identita  # noqa: E402
import motore as M  # noqa: E402

FB = identita.rd("btc")
TP, S, CAP = (2.5, 0.5), "2018-01-01", 10000.0
out = []


def mar(r: dict) -> tuple:
    eq = r["equity"]
    fin = float(eq.iloc[-1]) * ((1 + r["open"]["pnl_close"]) / (1 + r["open"]["pnl"]) if r["open"] else 1.0)
    xs = pd.concat([pd.Series([CAP]), eq.reset_index(drop=True)])
    dd = float((xs / xs.cummax() - 1).min())
    yrs = (eq.index[-1] - eq.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (fin / CAP) ** (1 / yrs) - 1
    return round(fin), round(100 * dd, 1), round(float(cagr / abs(dd)), 3)


out.append("## Escursione massima dei long W3.2 in multipli di R (massimo intraday fra ingresso e uscita)")
for d in (0, "1d"):
    r = M.simulate(FB, start=S, tp=TP, delay=d)
    tr = list(r["trades"]) + ([r["open"]] if r["open"] else [])
    for t in tr:
        if t["side"] != "long":
            continue
        i1 = t["i1"] if t.get("i1") is not None else len(FB) - 1
        mx = float(FB["high"].iloc[t["i0"]:i1 + 1].max())
        R = t["entry_px"] - t["stop0"]
        out.append(f"- ritardo {d}: long {t['entry']} → {t.get('exit')}: escursione {(mx - t['entry_px']) / R:.2f}R, "
                   f"TP {t['part_day'] or '—'}")
out.append("\n## V1 contro V0 senza alcuni long (nessun ingresso nella finestra), BTC dal 2018: capitale, DD, MAR")
for lab, blk in (("senza long 2019", [("2019-05-12", "2019-09-30")]),
                 ("senza long 2019 e 2024-09", [("2019-05-12", "2019-09-30"), ("2024-09-22", "2025-03-01")])):
    a0, a1 = mar(M.simulate(FB, start=S, block=blk)), mar(M.simulate(FB, start=S, block=blk, tp=TP))
    out.append(f"- {lab}: V0 {a0} · V1 {a1}")
(QUI / "extra.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
