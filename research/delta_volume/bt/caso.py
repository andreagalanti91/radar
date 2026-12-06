"""Caso illustrativo dello screenshot (05/12/2026). Non entra nel verdetto. Scrive risultati/caso_0512.md."""
import os
import numpy as np
import pandas as pd
from comune import RIS, carica_serie, esiti

MINUTI = ["2026-12-05 03:24", "2026-12-05 03:25", "2026-12-05 03:28", "2026-12-05 04:23", "2026-12-05 04:24",
          "2026-12-05 04:26"]


def main():
    d = carica_serie()
    es = esiti(d)
    t_ms = d["t_ms"]
    n = len(t_ms)
    r1, pred = d["r1"], d["pred"]
    md = ["# Caso dello screenshot · 05/12/2026 (illustrativo, non entra nel verdetto)\n",
          "| minuto UTC (ora it.) | close perp | delta perp | dev. std 24h | z | residuo impatto | assorbito | "
          "delta spot | conferma spot | r60 | r240 | peggior discesa 240 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in MINUTI:
        ts = pd.Timestamp(s, tz="UTC")
        i = int((ts.value // 10**6 - t_ms[0]) // 60000)
        res = r1[i] + r1[i + 1] - (pred[i] + pred[i + 1])
        ds = d["delta_spot"][i]
        it = (ts + pd.Timedelta(hours=1)).strftime("%H:%M")
        md.append(f"| {ts:%H:%M} ({it}) | {d['close'][i]:,.1f} | {d['delta'][i] / 1e6:+.2f} M$ | {d['sd'][i] / 1e6:.2f} M$ | "
                  f"{d['z'][i]:+.2f} | {100 * res:+.3f}% | {'sì' if res >= 0 else 'no'} | {ds / 1e6:+.2f} M$ | "
                  f"{'confermato' if ds <= 0 else 'solo Binance'} | {100 * es[60][0][i]:+.2f}% | "
                  f"{100 * es[240][0][i]:+.2f}% | {100 * es[240][1][i]:+.2f}% |")
    g = pd.Timestamp("2026-12-05", tz="UTC").value // 10**6
    a = int((g - t_ms[0]) // 60000)
    giorno = d["delta"][a:a + 1440]
    sd_g = np.nanstd(giorno, ddof=1)
    sd_med = np.nanmedian(d["sd"][a:a + 1440])
    zz = d["z"][a:a + 1440]
    md += ["",
           f"- Dev. std del delta perp nelle 1.440 minuti del 05/12: {sd_g / 1e6:.1f} M$; dev. std mobile (24 h "
           f"precedenti) mediana nella giornata: {sd_med / 1e6:.1f} M$. Un minuto a −6 M$ vale z ≈ "
           f"{-6e6 / sd_g:+.2f} (sulla dev. std del giorno) / {-6e6 / sd_med:+.2f} (su quella mobile): rumore.",
           f"- Minuti del 05/12 con z ≤ −6: {(zz <= -6).sum()}, ≤ −10: {(zz <= -10).sum()}, ≤ −15: {(zz <= -15).sum()}; "
           f"min z del giorno {np.nanmin(zz):+.1f}.",
           f"- Minuti del 05/12 con delta perp ≤ −6 M$: {(giorno <= -6e6).sum()} su 1.440."]
    open(os.path.join(RIS, "caso_0512.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
