"""Reazione ai livelli Dwell contro livelli a caso (PREREG.md)."""
import json, sys; from multiprocessing import Pool; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_schemi")]
import numpy as np, h; T, S, D = (.005, .01, .015, .02), (.005, .002), 1440
def reazione(z, x):
    """Per tocco: minuti al primo +T e al primo superamento S dal livello, entro 24 ore."""
    e, d, l = x[:, 0].astype(int), x[:, 1], x[:, 2]; o = np.zeros((len(e), 6))
    for i in range(len(e)):
        if e[i] + D > z.n: o[i] = np.nan; continue
        s = slice(e[i], e[i] + D); f, c = ((z.H[s] / l[i] - 1, 1 - z.L[s] / l[i]) if d[i] > 0 else (1 - z.L[s] / l[i], z.H[s] / l[i] - 1)); f, c = np.maximum.accumulate(f), np.maximum.accumulate(c)
        rot = [np.searchsorted(c, y) for y in S]; su = [np.searchsorted(f, y) for y in T]; o[i] = [*(a < min(rot[0], D) for a in su), su[1] < min(rot[1], D), rot[0] < D]
    return o
def serie(seme):
    x = h.setup(_z, seme); k = x[:, 0] + D <= _z.n; x = x[k]; o = reazione(_z, x); e = x[:, 0].astype(int); co = (_z.C[e - 1] / _z.C[e - 1 - D] - 1) * -x[:, 1] >= .03; g = x[:, 6] > 0; y = _z.anno[e]; out = {}
    for n, m in (("tutti", g | True), ("del giorno", g), ("forti", g & co), ("del giorno senza corsa", g & ~co)):
        for p, a, b in (("2018-26", 2018, 2026), ("2018-22", 2018, 2022), ("2023-26", 2023, 2026), ("2026", 2026, 2026)): q = m & (y >= a) & (y <= b); out[f"{n}|{p}"] = [int(q.sum()), *o[q].mean(0).tolist()]
    return seme, out
def avvia(): global _z; _z = h.Mon("BTC")
if __name__ == "__main__":
    with Pool(4, avvia) as p: R = dict(p.imap_unordered(serie, [None, *range(1, 61)]))
    V = R.pop(None); o = {}; ps = []
    for k, v in V.items():
        c = np.array([r[k] for r in R.values()]); m = c.mean(0); pv = ((c[:, 1:] >= np.array(v[1:])).sum(0) + 1) / (len(c) + 1); o[k] = dict(casi=v[0], casi_caso=float(m[0]), veri=v[1:], caso=m[1:].tolist(), p=pv.tolist()); print(k, v[0], "|", *(f"{100*a:.1f}/{100*b:.1f} p{q:.2f}" for a, b, q in zip(v[1:], m[1:], pv)))
    ks = sorted((o[k]["p"][1], k) for k in o if k.endswith("2018-26")); mx = 0
    for i, (p, k) in enumerate(ks): mx = max(mx, min(1, p * (4 - i))); o[k]["holm"] = mx; print("Holm", k, round(mx, 3))
    for k in o: a = o[k]["veri"][1]; o[k]["netto"] = a * .01 - (1 - a) * .005 - .0013      # prudente: chi non fa né l'uno né l'altro conta come perdita
    json.dump(o, open(Q / "esiti.json", "w"), indent=1); print({k: round(100 * o[k]["netto"], 3) for k in o if "2018-26" in k})
