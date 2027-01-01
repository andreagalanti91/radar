"""I livelli esatti dello strumento online (radar/mappa_dwell.py) nelle regole Infraday e Rottura, e quanto vale per caso l'aggancio alle 8 linee. Uso: sito.py <cartella del sito>"""
import sys, json, importlib.util, numpy as np; SITO = sys.argv[1]
import passo2 as P
k = [m for m in sys.modules if m == "radar" or m.startswith("radar.")]; salvi = {m: sys.modules.pop(m) for m in k}; sys.path.insert(0, SITO); from radar import mappa_dwell as D; sys.path.pop(0)
for m in [m for m in sys.modules if m == "radar" or m.startswith("radar.")]: del sys.modules[m]
sys.modules.update(salvi); P.M.estendi(); z = P.Z["z"] = P.M.h.Mon("BTC"); P.Z["oggi"] = z.D.liv; n = z.n // 1440; f = lambda a: a[:n * 1440].reshape(n, 1440); V = np.c_[f(z.O)[:, 0], f(z.H).max(1), f(z.L).min(1), f(z.C)[:, -1]]; L = []
for g in range(z.D.ng):
    x = V[max(0, g - D.GIORNI):max(0, g - D.SALTA)]; x = x[np.isfinite(x).all(1)]
    if len(x) < 120: L.append(np.zeros(0)); continue
    c = V[g - 1, 3]; lo, hi = c * .85, c * 1.15; L.append(np.array([a for a, _ in D.livelli(*D.forza(x, lo, hi), lo, hi)]))
P.Z["formula"] = L; J = {}
from multiprocessing import get_context
with get_context("fork").Pool(2, maxtasksperchild=1) as pool: R = dict(pool.map(P.prova, [("oggi", None), ("formula", None)], chunksize=1))      # processi separati: il motore tiene in memoria i tocchi
for t in ("oggi", "formula"):
    o = R[t, None]; J[t] = {k: {b: o[k][b] for b in ("2018-2026", "2018-2025", "2026-2026")} for k in ("infraday", "rottura", "insieme")}
    for k, v in J[t].items(): print(t, k, {b: (q["n"], q["vinte"], q["fine"], q["calo"]) for b, q in v.items()})
g = (np.datetime64("2026-12-14") - np.datetime64(z.g0.date(), "D")).astype(int); x = V[g - D.GIORNI:g - D.SALTA]; A = np.array(D.livelli(*D.forza(x, 30000, 70000), 30000, 70000)); B = P.F.BERS; d = lambda b: np.abs(np.log(b[:, None] / A[None, :, 0])).min(1); w = (A[:, 0] > 39000) & (A[:, 0] < 54000); r = np.random.default_rng(3); C = []
while len(C) < 5000:
    b = np.sort(np.exp(r.uniform(np.log(40000), np.log(53000), 8)))
    if np.diff(np.log(b)).min() >= .015: C.append([(d(b) <= .0025).sum(), (d(b) <= .005).sum()])
C = np.array(C); v = ((d(B) <= .0025).sum(), (d(B) <= .005).sum()); print("livelli 39-54k", int(w.sum()), "trovate 0,25/0,5%", v, "a caso", C.mean(0), "p", (C[:, 0] >= v[0]).mean(), (C[:, 1] >= v[1]).mean()); J["linee"] = dict(trovate=[int(a) for a in v], caso=C.mean(0).tolist(), p=[float((C[:, i] >= v[i]).mean()) for i in (0, 1)]); json.dump(J, open("sito.json", "w"), indent=1)
