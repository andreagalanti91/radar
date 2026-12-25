"""Palestra · il modulo dal vivo (radar/palestra.py) rivive il 2026 giorno per giorno e deve dare le stesse operazioni e le stesse pagelle dello studio. Uso: python verifica.py <cache>"""
import sys
from datetime import date
import numpy as np, pandas as pd
import pal as P, run3 as S, semina as M
from radar import palestra as L

X, _ = S.mondo(sys.argv[1]); T, E = P.tabella(X); f0, f1 = pd.Timestamp("2025-12-31"), pd.Timestamp("2026-12-21"); s0, s1 = M.seme(X, T, f0), M.seme(X, T, f1)
st = M.storia(X, f0); st["date"] = pd.to_datetime(st.date); Y = {a: st[st.moneta == a].set_index("date")[L.COL].astype(float) for a in L.MONETE}; reg = {**s0, "diario": []}; ch = []
for g in pd.date_range(f0 + pd.Timedelta(days=1), f1):
    for a in L.MONETE: Y[a].loc[g] = X[a].loc[g, L.COL].astype(float); Y[a] = Y[a].tail(L.GIORNI_STORIA)
    L.impara(reg, Y, g.date()); ch += reg["diario"][-1]["chiusi"]
A = pd.DataFrame(ch); B = T[(T.fine > f0) & (T.fine <= f1) & ~T.aperta & (T.g < f1)].assign(g=lambda t: t.g.astype(str).str[:10]); u = A.merge(B, left_on=["r", "a", "d", "g"], right_on=["regola", "a", "d", "g"], how="outer", suffixes=("", "_s"), indicator=True)
print("operazioni chiuse nel 2026: dal vivo", len(A), "studio", len(B), "| solo da una parte", (u._merge != "both").sum()); d = (u.R - u.R_s).abs().dropna(); print("scarto massimo del risultato", round(float(d.max()), 4), "| oltre 0,002:", int((d > .002).sum()))
if (u._merge != "both").any(): print(u[u._merge != "both"][["r", "regola", "a", "d", "g", "R", "R_s", "_merge"]].to_string())
for k, p in reg["punteggi"].items(): q = s1["punteggi"][k]; print(k, "s", round(p["s"], 3), round(q["s"], 3), "| w", round(p["w"], 2), round(q["w"], 2), "|", p["stato"], q["stato"])
print("aperte: dal vivo", len([v for v in reg["virtuali"] if v["g"] < "2026-12-21"]), "studio", len(s1["virtuali"]))
