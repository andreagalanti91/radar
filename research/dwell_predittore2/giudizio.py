"""Giudizio C e D (PREREG.md), Holm su 4 con arrivo.json. BTC 2021-26, errore per settimana."""
import json, pickle, sys, numpy as np; from math import erfc; import c as M; from a import tsett; p = M.p; K = M.K; pv = lambda t: float(.5 * erfc(t / 2 ** .5))
C = pickle.load(open(K / "C.pkl", "rb")); n = np.cumsum([0] + [len(t["A"]) for t in C.values()]); PC, PD = np.load(K / "PC.npy"), np.load(K / "PD.npy"); S = {a: slice(n[i], n[i + 1]) for i, a in enumerate(C)}; J = json.load(open(M.Q / "arrivo.json")); o = {}
TG = np.array(M.TG)
def scelta(a, k): t = C[a]; q = PC[S[a]][k]; per = t["per"][k][:, None]; ev = q * (TG - .0004) / per - (1 - q); j = ev.argmax(1); return t["RT"][k][np.arange(len(j)), j], j, q
def coppia(a, anni, g=2): t = C[a]; k = (t["grado"] == g) & (t["y"] >= anni[0]) & (t["y"] <= anni[1]) & np.isfinite(PC[S[a]][:, 0]); v, j, q = scelta(a, k); return v, t["Rp"][k], t["w"][k], j, q, t["PT"][k]
v, b, w, j, q, y = coppia("BTC", (2021, 2026)); d = v - b; al = [coppia(a, (2021, 2026)) for a in C if a != "BTC"]; dal = np.concatenate([x[0] - x[1] for x in al]); wal = np.concatenate([x[2] for x in al]); per = [float((x[0] - x[1]).mean()) for x in (coppia("BTC", (2021, 2023)), coppia("BTC", (2024, 2026)))]
o["C"] = dict(casi=len(v), R_scelto=float(v.mean()), R_attuale=float(b.mean()), t=float(tsett(d, w)), periodi=per, altre=dict(casi=len(dal), diff=float(dal.mean()), t=float(tsett(dal, wal))), scelte=np.bincount(j, minlength=5).tolist())
bc = []
for g in (2, 1, 0):      # quote fisse per grado calcolate solo sul passato (anno per anno) contro il modello
    t = C["BTC"]; q_ = PC[S["BTC"]]; e0, e1, W = [], [], []
    for a in range(2021, 2027): k = (t["grado"] == g) & (t["y"] == a); r = t["PT"][(t["grado"] == g) & (t["y"] < a)].mean(0); e0.append((r - t["PT"][k]) ** 2); e1.append((q_[k] - t["PT"][k]) ** 2); W.append(t["w"][k])
    e0, e1, W = np.concatenate(e0), np.concatenate(e1), np.concatenate(W); u = (e0 - e1).mean(1); bc.append(dict(grado=g, casi=len(u), quote_fisse=float(e0.mean()), modello=float(e1.mean()), t=float(tsett(u, W)), per_obiettivo=[[float(x) for x in f.mean(0)] for f in (e0, e1)]))
o["C"]["brier"] = bc
T = {a: dict(fine=t["fine"], R=t["R"], A=t["A"]) for a, t in C.items()}; D = {}
for z, nm in ((0, "sei"), (1, "dodici")):
    mon = M.DOD[:6] if z == 0 else M.DOD; co = p.correggi({a: T[a] for a in mon}, {a: PD[S[a], z] for a in mon}); D[nm] = {}
    def sep(ms, a0, a1, g=2):
        f = lambda c: np.concatenate([c(a) for a in ms]); k = f(lambda a: (C[a]["grado"] == g) & (C[a]["y"] >= a0) & (C[a]["y"] <= a1) & np.isfinite(co[a])); c, R, W = (f(x)[k] for x in (lambda a: co[a], lambda a: C[a]["R"], lambda a: C[a]["w"])); s = c > 0
        if s.sum() < 5 or (~s).sum() < 5: return dict(si=int(s.sum()), no=int((~s).sum()), t=0.)
        h = np.where(s, (R - R[s].mean()) / s.sum(), -(R - R[~s].mean()) / (~s).sum()); _, i = np.unique(W, return_inverse=True); return dict(si=int(s.sum()), no=int((~s).sum()), R_si=float(R[s].mean()), R_no=float(R[~s].mean()), v_si=float((R[s] > 0).mean()), v_no=float((R[~s] > 0).mean()), t=float((R[s].mean() - R[~s].mean()) / np.sqrt((np.bincount(i, h) ** 2).sum())), corr=float(np.corrcoef(c, R)[0, 1]))
    D[nm] = {"BTC": sep(["BTC"], 2021, 2026), "BTC 21-23": sep(["BTC"], 2021, 2023), "BTC 24-26": sep(["BTC"], 2024, 2026), "BTC tutti i gradi": {g: sep(["BTC"], 2021, 2026, g) for g in (0, 1)}, "altre 5": sep(M.DOD[1:6], 2021, 2026)} | ({"nuove 6": sep(M.DOD[6:], 2021, 2026)} if z else {})
o["D"] = D; t4 = {"A": J["A"]["t"], "B": J["B"]["t"], "C": o["C"]["t"], "D": D["dodici"]["BTC"]["t"]}; mx = 0; o["holm"] = {}
for i, (a, t) in enumerate(sorted(t4.items(), key=lambda q: -q[1])): mx = max(mx, min(1, pv(t) * (4 - i))); o["holm"][a] = mx
df = lambda x: x.get("R_si", 0) - x.get("R_no", 0); s, d2 = D["sei"], D["dodici"]; o["passa"] = dict(A=o["holm"]["A"] <= .05 and min(J["A"]["periodi"]) > 0, B=o["holm"]["B"] <= .05 and min(J["B"]["periodi"]) > 0, C=o["holm"]["C"] <= .05 and min(per) > 0 and dal.mean() > 0, D=o["holm"]["D"] <= .05 and df(d2["BTC"]) > df(s["BTC"]) and df(d2["BTC 21-23"]) > 0 and df(d2["BTC 24-26"]) > 0)
o["passa"] = {a: bool(b) for a, b in o["passa"].items()}; json.dump(o, open(M.Q / "giudizio.json", "w"), indent=1)
print("C", {a: x for a, x in o["C"].items() if a != "brier"}); [print("  Brier", x) for x in bc]
for a in D: [print("D", a, k, x) for k, x in D[a].items()]
print("Holm", o["holm"], "\nPASSA", o["passa"])
