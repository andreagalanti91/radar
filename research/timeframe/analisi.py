"""Riassunto della Domanda 1 secondo i criteri del PREREG."""
import pandas as pd, numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent
d = pd.read_csv(HERE / "risultati.csv")
ref = d[d.domenica & (d["mode"] == "a")].set_index("periodo")
w7 = d[(d.tf == "7g") & (d["mode"] == "a")].groupby("periodo")["cd"].median()
out = []
out.append("RIFERIMENTO W3.2 (7 g, domenica, a):")
for p in ref.index: out.append(f"  {p:9s} fin {ref.loc[p,'fin']:>9,} CAGR/DD {ref.loc[p,'cd']:5.2f} DD {ref.loc[p,'dd']:6.1f} n {ref.loc[p,'n']:3d} WR {ref.loc[p,'wr']}")
out.append("MEDIANA DELLE 7 FASI (7 g, a): " + ", ".join(f"{p} {v:.2f}" for p, v in w7.items()))
per = ["BTC_2018", "BTC_2021", "ETH_2021", "BTC_IS", "BTC_OOS", "ETH_IS", "ETH_OOS"]
for mode in ("a", "b"):
    out.append(f"\n=== VERSIONE {mode} · mediana sulle fasi: CAGR/DD (DD%) [quota fasi > mediana 7 fasi] ===")
    out.append("tf    " + "  ".join(f"{p:>16s}" for p in per) + "   esito")
    for tf in ["4h", "1g", "2g", "3g", "4g", "5g", "7g", "10g", "14g"]:
        x = d[(d.tf == tf) & (d["mode"] == mode)]
        cells, ok = [], True
        for p in per:
            g = x[x.periodo == p]
            med_cd, med_dd = g["cd"].median(), g["dd"].median()
            share = (g["cd"] > w7[p]).mean()
            cells.append(f"{med_cd:5.2f} ({med_dd:5.1f}) [{share*100:3.0f}%]")
            c1 = med_cd > ref.loc[p, "cd"]
            c3 = med_dd >= ref.loc[p, "dd"] - 3
            if not (c1 and c3): ok = False
            if p in ("BTC_2018", "ETH_2021") and share < 0.75: ok = False
        out.append(f"{tf:5s} " + "  ".join(f"{c:>16s}" for c in cells) + ("   PASSA" if ok else "   no"))
# dettaglio fasi 7g: le fasi sono contate dall'inizio di ciascun frame, quindi si riallineano per giorno della settimana
out.append("\n=== 7 giorni, versione a, per giorno di chiusura della candela (CAGR/DD; finale $) — aggiorna la lezione 94 ===")
x = d[(d.tf == "7g") & (d["mode"] == "a")].copy()
GG = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
x["giorno"] = [GG[(6 + (r.fase - int(ref.loc[r.periodo, "fase"]))) % 7] for _, r in x.iterrows()]
pv = x.pivot_table(index="giorno", columns="periodo", values="cd").reindex(GG)[per]
fin = x.pivot_table(index="giorno", columns="periodo", values="fin").reindex(GG)[["BTC_2018", "BTC_2021", "ETH_2021"]]
out.append(pv.round(2).to_string()); out.append(fin.astype(int).to_string())
rk = pv.rank(ascending=False).loc["dom"]
out.append("posizione della domenica (1 = migliore): " + ", ".join(f"{p} {int(v)}/7" for p, v in rk.items()))
# migliori assoluti per periodo
out.append("\n=== migliore singola configurazione per periodo (a posteriori, NON utilizzabile) ===")
for p in per:
    g = d[d.periodo == p].sort_values("cd", ascending=False).head(3)
    out.append(p + ": " + " | ".join(f"{r.tf} f{r.fase} {r['mode']} {r.cd:.2f} ({r.fin:,})" for _, r in g.iterrows()))
# operazioni
out.append("\n=== numero di operazioni (mediana fasi, BTC_2021 / ETH_2021) ===")
for mode in ("a", "b"):
    s = d[(d["mode"] == mode) & d.periodo.isin(["BTC_2021", "ETH_2021"])].groupby(["tf", "periodo"])["n"].median().unstack()
    out.append(f"versione {mode}:\n" + s.reindex(["4h","1g","2g","3g","4g","5g","7g","10g","14g"]).to_string())
txt = "\n".join(out); print(txt); open(HERE / "riassunto.txt", "w").write(txt + "\n")
