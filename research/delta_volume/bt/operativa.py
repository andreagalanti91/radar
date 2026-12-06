"""Prova operativa in capitale: 10.000 $ a 1x, short a ogni evento VENDITA (ingresso close(t+1), uscita dopo 240 min),
costi 0,15% a operazione (Deviazione 9), capitalizzato; confronto con buy & hold del perp nello stesso periodo.
Drawdown misurato sulla curva a fine operazione (non mark-to-market intraday). Scrive risultati/operativa.md."""
import os
import numpy as np
import pandas as pd
from comune import RIS, SOGLIE, COSTO, T_P2, T_FINE, carica_serie, esiti, eventi


def main():
    d = carica_serie()
    t_ms, z, close = d["t_ms"], d["z"], d["close"]
    r240 = esiti(d)[240][0]
    periodi = {"P1 2020–23": (t_ms[0], T_P2), "P2 2024–26": (T_P2, T_FINE), "Tutto 2020–26": (t_ms[0], T_FINE),
               "Dal 2021": (int(pd.Timestamp("2021-01-01", tz="UTC").value // 10**6), T_FINE)}
    md = ["# Prova operativa in capitale (short a ogni VENDITA, 240 min, 1x, costi inclusi)\n",
          "| S | periodo | trade | win rate | capitale finale | rendimento | max DD (fine trade) | MAR | buy & hold |",
          "|---|---|---|---|---|---|---|---|---|"]
    for S in SOGLIE:
        ev = eventi(z, t_ms, S, -1)
        ev = ev[np.isfinite(r240[ev])]
        for nome, (a, b) in periodi.items():
            e = ev[(t_ms[ev] >= a) & (t_ms[ev] < b)]
            pnl = -(np.exp(r240[e]) - 1) - COSTO
            eq = 10_000 * np.cumprod(1 + pnl)
            picco = np.maximum.accumulate(np.concatenate([[10_000], eq]))
            dd = (np.concatenate([[10_000], eq]) / picco - 1).min()
            i0 = int(np.searchsorted(t_ms, a))
            i1 = int(np.searchsorted(t_ms, b)) - 1
            bh = close[i1] / close[i0] - 1
            anni = (t_ms[i1] - t_ms[i0]) / (365.25 * 86_400_000)
            cagr = (eq[-1] / 10_000) ** (1 / anni) - 1
            mar = cagr / abs(dd) if dd < 0 else np.nan
            md.append(f"| {S} | {nome} | {len(e)} | {100 * (pnl > 0).mean():.0f}% | {eq[-1]:,.0f} $ | "
                      f"{100 * (eq[-1] / 10_000 - 1):+.1f}% | {100 * dd:.1f}% | {mar:.2f} | {100 * bh:+.0f}% |")
    md.append("\nMAR = CAGR / |max DD|. Il buy & hold è sul close del perp nello stesso periodo.")
    open(os.path.join(RIS, "operativa.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
