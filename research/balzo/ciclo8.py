"""Ciclo 8 (PREREG-2.md): dopo un allarme contrario, la posizione W3.2 peggiora?"""
import numpy as np, pandas as pd, bal as B, ciclo2 as C, ciclo6 as C6
P = C6.dati("BTC"); i, lc = P["i"], P["lc"]; T = pd.read_csv("../w32_ufficiale/tab_operazioni_2021.csv", parse_dates=["entrata"]); T = T[T.uscita != "aperta"]; T["uscita"] = pd.to_datetime(T.uscita); Y = pd.read_csv("ciclo6.csv"); Y = Y[(Y.m == "BTC") & (Y.w == 5) & (Y.p == .5) & (Y.sig == 30)].set_index(["d", "liv"]).y; S = {d: C6.punti(P, 5, .5, 30, d) for d in (1, -1)}; g = np.random.default_rng(1); R = []
for n, t in enumerate(T.itertuples()):
    d = 1 if t.verso == "long" else -1; a, b = i.get_indexer([t.entrata], method="bfill")[0], i.get_indexer([t.uscita], method="bfill")[0]
    if a < 0 or b < 0 or a < P["a"]: continue
    for liv in ("giallo", "rosso", "caso"):
        k = C.primi(np.flatnonzero(S[-d][a:b] >= Y[-d, liv]) + a) if liv != "caso" else g.integers(a, b, 300)
        for j in k: R.append(dict(op=n, verso=t.verso, anno=t.entrata.year, liv=liv, h24=100 * d * (lc[min(j + 1440, b)] - lc[j]), h72=100 * d * (lc[min(j + 4320, b)] - lc[j]), fine=100 * d * (lc[b] - lc[j])))
R = pd.DataFrame(R); print("operazioni", R.op.nunique()); base = R[R.liv == "caso"].groupby("op")[["h24", "h72", "fine"]].mean(); out = []
for liv in ("giallo", "rosso"):
    for nome, q in (("tutte", R), ("2021-23", R[R.anno <= 2023]), ("2024-26", R[R.anno >= 2024]), ("long", R[R.verso == "long"]), ("short", R[R.verso == "short"])):
        x = q[q.liv == liv]
        if len(x) < 5: continue
        ops = x.op.unique(); w = {o: x[x.op == o] for o in ops}; bs = [pd.concat([w[o] for o in g.choice(ops, len(ops))]).fine.mean() for _ in range(1000)]; out.append(dict(avviso=liv, gruppo=nome, n=len(x), operazioni=len(ops), **{c: round(x[c].mean(), 2) for c in ("h24", "h72", "fine")}, **{c + "_caso": round(base.loc[x.op, c].mean(), 2) for c in ("h24", "h72", "fine")}, peggiora_dopo=round(100 * (x.fine < 0).mean()), p_uscire=round(float(np.mean(np.array(bs) >= 0)), 3)))
print(pd.DataFrame(out).to_string(index=False))
