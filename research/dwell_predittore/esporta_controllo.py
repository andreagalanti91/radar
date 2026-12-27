"""I tocchi rigiocati dal sito dall'8 al 24/12 sono quelli dello studio, con le stesse previsioni?"""
import json, pickle, sys, numpy as np; from pathlib import Path; import online as L; R, K = L.R, L.K; B, V, C = (pickle.load(open(K / f, "rb")) for f in ("TB.pkl", "VB.pkl", "CB.pkl")); N = [json.loads(x) for x in (Path(sys.argv[1]) / R.DIR / "tocchi.jsonl").read_text().splitlines()]; fin = int(np.datetime64("2026-12-24", "D").astype(int)) * 1440; g0 = int(np.datetime64("2026-12-08", "D").astype(int)) * 1440; tot = tr = 0; dV, dC, dR, dX = [], [], [], []; se = [0, 0]
for a in L.SEI:
    t = B[a]; m = L.SEI.index(a); S = {(r["A"], round(r["l"], 4)): r for r in N if r["mon"] == m}
    for i in np.nonzero((t["fine"] >= g0) & (t["fine"] < fin))[0]:
        if t["o"][i, 3] == 4 and t["fine"][i] >= fin - 1: continue      # tagliati a fine dati nello studio: il sito li segue fino all'esito
        tot += 1; r = S.get((int(t["A"][i]), round(float(t["l"][i]), 4)))
        if r: tr += 1; dV.append(r["V"] - V[a][i]); dC.append(r["C"] - C[a][i]); se[int((r["C"] > 0) != (C[a][i] > 0))] += 1; dR.append(r["R"] - t["R"][i]); dX.append(np.abs(np.array(r["X"]) - t["X"][i]).max())
print("chiusi nello studio 8-23/12:", tot, "ritrovati:", tr, "| scarto massimo previsione", np.abs(dV).max(), "corretta", np.abs(dC).max(), "esito", np.abs(dR).max(), "dati", max(dX), "| stesso segno", se[0], "su", sum(se), "| righe nuove in tutto", len(N))
