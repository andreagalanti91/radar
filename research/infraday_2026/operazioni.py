"""Tutte le operazioni BTC del 2026, per grado: archivio dello studio + tocchi del motore del sito (stesso calcolo) per gli ultimi giorni."""
import json, pickle, sys, datetime as dt; from pathlib import Path; import numpy as np, b as B, pr as p
from zoneinfo import ZoneInfo
RO = ZoneInfo("Europe/Rome"); S = Path(sys.argv[1]); T = pickle.load(open(p.K / "TB.pkl", "rb"))["BTC"]; G = {2: "forte", 1: "medio", 0: "debole"}; CS, CT, FU = .0009, .0004, .0003
J = [t for t in map(json.loads, open(S / "oggi_tocchi.jsonl")) if t["mon"] == 0]; ult = int(T["A"].max()); pari = tot = 0
for t in J:
    if t["A"] > ult: continue
    k = np.nonzero((T["A"] == t["A"]) & (np.abs(T["x"][:, 2] / t["l"] - 1) < 1e-6) & (T["x"][:, 1] == t["d"]))[0]; tot += 1
    if len(k): pari += abs(T["R"][k[0]] - t["R"]) < 2e-4 and T["grado"][k[0]] == t["grado"]
    else: print("manca in archivio", t["A"], t["grado"], t["l"])
print("archivio fino a", dt.datetime.fromtimestamp(ult * 60, RO), "| uguali", pari, "su", tot)
X = []; aperte = {int(T["A"][i]) for i in np.nonzero(T["o"][:, 3] == 4)[0] if T["A"][i] > ult - 20160}      # aperte alla fine dell'archivio: valgono quelle del sito
for i in np.nonzero(T["y"] == 2026)[0]:
    x = T["x"][i]
    if int(T["A"][i]) in aperte: continue
    X.append(dict(A=int(T["A"][i]), fine=int(T["fine"][i]), g=int(T["grado"][i]), d=int(x[1]), l=x[2], px=x[3], r=T["o"][i, 0], per=T["per"][i], peg=T["o"][i, 2], mot=int(T["o"][i, 3])))
for t in J:
    if t["A"] > ult or t["A"] in aperte: px = t["l"] * (1 + t["d"] * .001); per = (px - t["l"] * (1 - t["d"] * .015)) * t["d"] / px + CS; X.append(dict(A=t["A"], fine=t["fine"], g=t["grado"], d=t["d"], l=t["l"], px=px, r=t["R"] * per, per=per, peg=None, mot=None))
X.sort(key=lambda o: o["A"]); O = {}
for g in (2, 1, 0):
    lib, o = -1, []
    for x in X:
        if x["g"] == g and x["A"] > lib: o.append(x); lib = x["fine"]
    O[G[g]] = o
print("motivi", {n: {m: sum(x["mot"] == m for x in o) for m in {x["mot"] for x in o}} for n, o in O.items()})
for n, o in O.items():
    for x in o:
        fee = CS if (x["r"] / x["per"] < -.98) else CT; x["esito"] = "stop" if x["r"] / x["per"] < -.98 else "obiettivo" if x["mot"] in (None, 2, 1) else str(x["mot"]); x["stop"] = x["l"] * (1 - x["d"] * .015); ore = (x["fine"] - x["A"]) / 60; f = FU * ore / 24 if x["d"] > 0 else 0; x["uscita"] = x["stop"] if x["esito"] == "stop" else x["px"] * (1 + x["d"] * (x["r"] + fee + f)); x["ore"] = ore
        for a, b in (("A", "apre"), ("fine", "chiude")): x[b] = dt.datetime.fromtimestamp(x[a] * 60, RO).strftime("%Y-%m-%d %H:%M")
json.dump(O, open("operazioni_2026.json", "w"), indent=0, default=float)
for n, o in O.items():
    r = np.array([x["r"] for x in o]); R = np.array([x["r"] / x["per"] for x in o]); print(n, len(o), "vinte", (r > 0).sum(), "somma %", round(r.sum() * 100, 2), "tutto capitale %", round((np.prod(1 + r) - 1) * 100, 2), "conto 0,5%", round(6e4 * np.prod(1 + np.minimum(1, .005 / np.array([x["per"] for x in o])) * r)), "media vinta/persa", round(r[r > 0].mean() * 100, 2), round(r[r <= 0].mean() * 100, 2))
k = T["y"] == 2026; print("forti presi tutti, anche insieme", (k & (T["grado"] == 2)).sum(), round(T["o"][k & (T["grado"] == 2), 0].sum() * 100, 2))
for x in []: print(x["apre"], "LONG " if x["d"] > 0 else "SHORT", round(x["px"], 1), round(x["stop"], 1), round(x["uscita"], 1), x["chiude"], x["mot"], x["esito"], round(x["r"] * 100, 2))
