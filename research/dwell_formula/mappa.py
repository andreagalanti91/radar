"""Mappa per il sito: griglia fissa, niente numero massimo, tre gradi di forza (rapporto fra il punteggio e la media locale ±3%). Uso: mappa.py <cartella>"""
import sys, numpy as np, pandas as pd, formula as F
k = pd.read_pickle(sys.argv[1] + "/bin.pkl"); g = k.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna(); B = F.BERS
def picchi(q, lo, hi, dist=.012):
    lo = np.exp(np.floor(np.log(lo) / F.B) * F.B + .06) ; p, S = F.punteggi(q.to_numpy(), lo, hi); s = S["ombre*tempo"]; n = int(.03 / F.B); med = np.convolve(s, np.ones(2 * n + 1) / (2 * n + 1), "same"); r = np.where(med > 0, s / np.maximum(med, 1e-9), 0)
    i = np.flatnonzero((r[1:-1] >= r[:-2]) & (r[1:-1] > r[2:]) & (r[1:-1] > 0) & (p[1:-1] >= lo) & (p[1:-1] <= hi)) + 1; o = []
    for j in i[np.argsort(-r[i], kind="stable")]:
        if all(abs(np.log(p[j] / x[0])) >= dist for x in o): o.append((p[j], r[j]))
    return np.array(sorted(o))
def mem(fine, salta=90, giorni=1500): f = pd.Timestamp(fine); return g[(g.index < f - pd.Timedelta(days=salta)) & (g.index >= f - pd.Timedelta(days=giorni))]
for nome, sa in (("memoria", 90), ("con la visita in corso", 0)):
    for fine in ("2026-12-01", "2026-12-14", "2027-01-01"):
        L = picchi(mem(fine, sa), 38500, 54500); t = []
        for so in (1.2, 1.0, 0): X = L[L[:, 1] >= so, 0]; d = np.abs(np.log(B[:, None] / X[None])).min(1); n = ((X > 39000) & (X < 54000)).sum(); t.append(f"forza>={so}: {n} livelli, {(d <= .005).sum()}/8 entro 0,5% (a caso {8*n*.01/.325:.1f})")
        print(nome, fine, " | ".join(t))
L = picchi(mem("2027-01-01"), 38500, 60000); C = picchi(mem("2027-01-01"), 42000, 57000); print("stabile spostando il centro:", {round(x) for x, _ in C if 43000 < x < 56000} == {round(x) for x, _ in L if 43000 < x < 56000}); print([(round(a), round(b, 2)) for a, b in L])
for b in B: i = np.argmin(abs(L[:, 0] - b)); print(int(b), "->", round(L[i, 0]), "forza %.2f" % L[i, 1], "scarto %.2f%%" % (100 * (L[i, 0] / b - 1)))
