"""tre_nuove · dopo i risultati: C2 senza limite di posti, un'operazione per sblocco; quanto conta il giorno d'ingresso e l'anno. → finestra.txt"""
import numpy as np, pandas as pd
import diagnosi as Z, run as R, tn as N
from run import DA, A1, QUI, W32, f, p
M, B = Z.dati(); EV = N.eventi(pd.read_csv(QUI / "dati/sblocchi.csv.gz"), pd.read_csv(QUI / "dati/mappa.csv")); tot = {}
p("ingresso (giorni prima) → op., media per op., mediana, vinte, t per moneta | per anno (media %, op.)")
for k in (45, 40, 35, 33, 31, 30, 29, 28, 27, 25, 21, 14, 7):
    _, es = N.short_sblocchi(EV, M, B, DA, A1, prima=k, coperta=True, posti=1000); t = pd.DataFrame(es); m = t.groupby("serie").rend.mean()
    p(f"  {k:>2}  {len(t):>3}  {100 * t.rend.mean():6.2f}%  {100 * t.rend.median():6.2f}%  {100 * (t.rend > 0).mean():3.0f}%  t {m.mean() / m.std() * len(m) ** .5:5.2f} |", {y: (round(100 * g.rend.mean(), 1), len(g)) for y, g in t.groupby(t.entra.dt.year)})
p("ingresso → conto con 4 posti: CAGR, calo | con W3.2 CAGR, calo"); y = []
for k in range(24, 37):
    e, es = N.short_sblocchi(EV, M, B, DA, A1, prima=k, coperta=True); a, b = N.num(e), N.num(N.insieme(W32, e, "sopra")); y.append((a["cagr"], a["dd"], b["cagr"], b["dd"])); p(f"  {k}", y[-1])
p("mediana dei 13 ingressi", np.median(np.array(y, float), 0).round(1)); e, _ = N.short_sblocchi(EV, M, B, DA, A1, prima=30, coperta=True); h = (1 + .5 * e.pct_change().fillna(0)).cumprod(); p("C2 a metà importo", f(N.num(h)))
(QUI / "finestra.txt").write_text("\n".join(R.out) + "\n")
