"""Controlli incrociati del motore: (1) stesse uscite con il motore indipendente di research/ingressi_uscite; (2) nessuno sguardo al futuro
(storico troncato = stesso conto fino a quel giorno); (3) A1–A3 ricalcolate con una formula chiusa per operazione; (4) numero e risultato lordo delle coperture B1/B4 (descrittivo)."""
import sys

import numpy as np
import pandas as pd

import sc_motore as M
import sc_run as X
from sc_dati import CAP, ROOT, W

m = X.Mondo(); p = X.p
f, s = m.c["18"]
p("CONTROLLI INCROCIATI")
# 1. motore indipendente (nato per W3.1, rischio 10%): si carica con quel valore e si rimette il 25%
W.R_LONG = W.R_SHORT = .10
sys.path.insert(0, str(ROOT / "research/ingressi_uscite"))
import iu_engine as I  # noqa: E402
W.R_LONG = W.R_SHORT = I.R = .25
I.round = lambda x, n=0: x      # quel motore arrotonda il prezzo d'ingresso al centesimo: senza arrotondamento i due conti coincidono
for v, t in (("U2", dict(levels=(1,), frac=.5)), ("U3", dict(levels=(1, 2), frac=1 / 3))):
    a = I.simulate(f, dict(tp=t), s, capital=CAP)["equity"].to_numpy(); b = m.gira(v, "18")["e"] * CAP
    p(f"  {v}: motore di ingressi_uscite {a[-1]:,.2f} $ · questo {b[-1]:,.2f} $ · scarto massimo {np.abs(a - b).max():.1e} $")
    assert np.abs(a - b).max() < .01
# 2. troncamento
peggio = 0.0
for v in M.VARIANTI:
    k = m.campioni(v)[0]
    intero = m.gira(v, k)
    for g in ("2022-02-10", "2023-06-15", "2024-11-20", "2026-03-03", "2026-10-11"):
        ff, st = m.c[k]; ft = ff[:g]; w = W.weekly_bars(ft)
        r = M.possesso(ft, M.conto(ft, {}, st, CAP, w), M.VARIANTI[v][2], st, m.dv) if v[0] == "A" else M.conto(ft, M.VARIANTI[v][2], st, CAP, w, m.dv)
        peggio = max(peggio, np.abs(r["e"] / intero["e"][:len(r["e"])] - 1).max())
p(f"  storico troncato in 5 date × 22 prove: scarto relativo massimo {peggio:.1e}"); assert peggio < 1e-9
# 3. A1–A3 in forma chiusa
O, C, FU = (f[c].fillna(0).to_numpy(float) for c in ("open", "close", "funding"))
t0 = f.index.searchsorted(pd.Timestamp(s)); T = m.rif["18"]["trades"] + [m.rif["18"]["open"]]
for v, q in (("A1", 1.0), ("A2", .5), ("A3", 1.0)):
    if v == "A3":
        L = [t for t in T if t["side"] > 0]
        per = list(zip([(t0, O[t0])] + [(t["i1"], t["exit_raw"]) for t in L], [(t["i0"], O[t["i0"]]) for t in L] + [None]))
    else:
        per = [((t["i0"], O[t["i0"]]), (t["i1"], t["exit_raw"]) if t["exit"] is not None else None) for t in T if t["side"] < 0]
    n = 1 / O[t0]
    for (i0, a), b in per:
        i1, z = b or (len(C), C[-1])
        g = a * .999 * (1 - .0005) - (z * 1.001 * (1 + .0005) if b else z) + (C[i0:i1] * FU[i0:i1]).sum()
        n_ = n * (1 + q * g / (z * (1.002 if g > 0 else .998))) if b else n
        fin = n * (C[-1] + q * g) if not b else n_ * C[-1]
        n = n_
    e = m.gira(v, "18")["e"][-1]
    p(f"  {v}: formula chiusa {fin*CAP:,.2f} $ · motore {e*CAP:,.2f} $"); assert abs(fin / e - 1) < 1e-9
# 4. descrittivo
for v in ("B1", "B4"):
    r = m.gira(v, "18"); t = r["trades"]
    x = pd.DataFrame(t); p(f"  {v}: operazioni con copertura {int((x.get('n_h', 0) > 0).sum())}, risultato lordo delle coperture {x['pnl_h'].sum()*CAP:,.0f} $ (chiuse)")
X.salva("6_verifica")
