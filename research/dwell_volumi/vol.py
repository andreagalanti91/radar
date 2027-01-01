"""Rottura del livello e volumi che spariscono; ordini sfiorati (PREREG.md) -> esiti.json"""
import json, sys; from multiprocessing import Pool; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_schemi")]
import numpy as np, h; from h import s; from math import erfc, sqrt
CM, CT, FU, FINO = .0002, .0007, .0003 / 1440, 14400; PER = ((2018, 2026), (2018, 2022), (2023, 2026), (2025, 2026))
def esci(z, e, d, p, sl, tp, meta, ce):
    """Dal minuto e (prezzo d'ingresso p già preso, costo ce). Stop prima dell'obiettivo nello stesso minuto. Rende r, uscita, peggio."""
    w = slice(e, min(e + FINO, z.n)); O, C = z.O[w], z.C[w]; con, fav = (z.L[w], z.H[w]) if d > 0 else (z.H[w], z.L[w]); pr = lambda m: m[0] if len(m) else 1 << 40; fu = FU if d > 0 else 0; qt, cas, da, st = 1., -ce, 0, sl
    m1 = p * (1 + d * .01); meta = meta and (tp - m1) * d > 0
    a = pr(np.nonzero((con - sl) * d <= 0)[0]); b = pr(np.nonzero((fav[1:] - (m1 if meta else tp)) * d >= 0)[0]) + 1; peg = lambda i, j: ((con[i:j + 1] / p - 1) * d).min()
    ps = lambda j, x: O[j] if j and (O[j] - x) * d < 0 else x
    if meta and b < a and b < 1 << 39:
        cas += .5 * (.01 - CM) - fu * (b + 1); pg = peg(0, b); j0 = b + 1; c2 = pr(np.nonzero((con[j0:] - p) * d <= 0)[0]) + j0; t2 = pr(np.nonzero((fav[j0:] - tp) * d >= 0)[0]) + j0
        if min(c2, t2) >= 1 << 39: j = len(C) - 1; cas += .5 * ((C[j] / p - 1) * d - CT)
        elif c2 <= t2: j = c2; cas += .5 * ((ps(j, p) / p - 1) * d - CT)
        else: j = t2; cas += .5 * ((tp / p - 1) * d - CM)
        return cas - .5 * fu * (j - b), e + j, min(pg, cas)
    if min(a, b) >= 1 << 39: j = len(C) - 1; cas += (C[j] / p - 1) * d - CT
    elif a <= b: j = a; cas += (ps(j, sl) / p - 1) * d - CT
    else: j = b; cas += (tp / p - 1) * d - CM
    return cas - fu * (j + 1), e + j, min(peg(0, j - 1) if j else 0, cas)
def obiettivo(p, d, T): u = (T / p - 1) * d if T > 0 else 0; return T * (1 - d * .001) if .008 <= u <= .06 else p * (1 + d * .02)
def prepara(z):
    """Per ogni tocco: indicatori delle ore 2-12 dopo il tocco."""
    x = h.setup(z); x = x[x[:, 0] + 800 < z.n]; e, d, l = x[:, 0].astype(int), x[:, 1], x[:, 2]; cor = (z.C[e - 1] / z.C[e - 1441] - 1) * -d; V = lambda a, b: z.v[b] - z.v[a]; k = np.arange(1, 13); t = e[:, None] + 60 * k
    v1 = V(t - 60, t); pk = np.maximum.accumulate(v1, 1); us = np.mean([V(t - 60 - i * 1440, t - i * 1440) for i in range(1, 8)], 0); ol = (z.C[t - 1] / l[:, None] - 1) * -d[:, None]; su = (ol >= .003) & (ol <= .015) & (k >= 2); return dict(x=x, e=e, d=d, l=l, cor=cor, t=t, su=su, calo=v1 <= .5 * pk, poco=v1 <= us)
def entra(z, P, M, meta):
    """M: maschera tocco x ora; si entra alla prima ora vera."""
    o = []; 
    for i in np.flatnonzero(M.any(1)):
        t = int(P["t"][i, np.argmax(M[i])]); d = P["d"][i]; p = z.O[t]; w = slice(P["e"][i], t); es = z.L[w].min() if d > 0 else z.H[w].max(); di = np.clip((1 - es * (1 - d * .003) / p) * d, .01, .03); r, u, pg = esci(z, t, d, p, p * (1 - d * di), obiettivo(p, d, P["x"][i, 4]), meta, CT); o.append((t, r, u, pg, di + 2 * CT, i))
    o = np.array(o); return o[np.argsort(o[:, 0], kind="stable")]
def conto(z, o, a, b):
    y = z.anno[o[:, 0].astype(int)]; f, lib = [], -1
    for j in range(len(o)):
        if a <= y[j] <= b and o[j, 0] > lib: f.append(j); lib = o[j, 2]
    f = o[np.array(f, int)]; c = s.conto(dict(r=f[:, 1], peg=f[:, 3], R=f[:, 4], anno=z.anno[f[:, 0].astype(int)]), a, b); return dict(n=c["n"], vinte=round(100 * float(c["vinte"])), fine=round(float(c["fine"])), calo=round(100 * float(c["dd"]), 1), R=round(float(c["media"]), 3))
def sim(a):
    z = h.Mon(a); P = prepara(z); O = {}; tt = P["su"] | True
    for v in ("calo", "poco", "senza volumi"):
        for c in ("tutti", "corsa"):
            for g in (0, 1):
                M = P["su"] & (P[v] if v in P else tt) & ((P["cor"] >= .03)[:, None] if c == "corsa" else tt); o = entra(z, P, M, g); R = o[:, 1] / o[:, 4]; w = z.sett[o[:, 0].astype(int) // 1440]; t = h.tsett(R, w); O[f"{v}|{c}|{'metà' if g else 'tutto'}"] = dict(casi=len(o), t=round(float(t), 2), p=.5 * erfc(t / sqrt(2)), **{f"{x}-{y}": conto(z, o, x, y) for x, y in PER})
    if a != "BTC": return a, O, None
    S = {}; rg = np.random.default_rng(0)
    for c in ("tutti", "corsa"):
        o = entra(z, P, P["su"] & ((P["cor"] >= .03)[:, None] if c == "corsa" else tt), 0); i = o[:, 5].astype(int); k = np.argmax(P["su"][i], 1); R = np.clip(o[:, 1] / o[:, 4], -2, 6); y = z.anno[o[:, 0].astype(int)]
        for v in ("calo", "poco"):
            m = P[v][i, k]; df = lambda m: R[m].mean() - R[~m].mean(); ve = df(m); ca = []
            for _ in range(2000):
                q = m.copy()
                for u in np.unique(y): j = np.flatnonzero(y == u); q[j] = m[rg.permutation(j)]
                ca.append(df(q))
            S[f"{v}|{c}"] = dict(si=[int(m.sum()), round(float(R[m].mean()), 3)], no=[int((~m).sum()), round(float(R[~m].mean()), 3)], p=round((np.sum(np.array(ca) >= ve) + 1) / 2001, 4), per={f"{A}-{B}": round(float(R[m & (y >= A) & (y <= B)].mean() - R[~m & (y >= A) & (y <= B)].mean()), 3) for A, B in PER[1:3]})
    return a, O, dict(S=S, B=sfiorati(z))
def sfiorati(z):
    """Tocchi forti con l'ordine più lontano dal livello."""
    off, lv, _ = z.D.fonte(False, None); O = {}
    for an in (.001, .003, .005, .008):
        o = []
        for g in range(12, z.n // 1440 - 1):
            if z.anno[g * 1440] < 2018: continue
            L = np.sort(lv[off[g]:off[g + 1]]); a, b = g * 1440, (g + 1) * 1440
            for l in L:
                for d in (1, -1):
                    p = l * (1 + d * an); w = slice(a, b); hit = np.flatnonzero(((z.L[w] <= p) if d > 0 else (z.H[w] >= p)) & ((z.C[a - 1:b - 1] - p) * d > 0))
                    if not len(hit): continue
                    e = a + int(hit[0]); q = l * (1 + d * .001); y = slice(e - 1440, e)
                    if (z.C[e - 1] / z.C[e - 1441] - 1) * -d < .03 or ((z.L[y] <= q) & (z.H[y] >= q)).any(): continue
                    T = [x for x in L if (x / l - 1) * d >= .008]; T = (min(T) if d > 0 else max(T)) if T else 0; sl = l * (1 - d * .015); r, u, pg = esci(z, e, d, p, sl, obiettivo(p, d, T), False, CM); o.append((e, r, u, pg, (p - sl) * d / p + CM + CT, 0))
        o = np.array(o); o = o[np.argsort(o[:, 0], kind="stable")]; O[f"{100*an:.1f}%"] = dict(casi=len(o), **{f"{x}-{y}": conto(z, o, x, y) for x, y in PER})
    return O
if __name__ == "__main__":
    with Pool(4) as p: R = {a: (o, e) for a, o, e in p.imap_unordered(sim, ["BTC", "ETH", "BNB", "SOL", "XRP"], chunksize=1)}
    B, X = R["BTC"]; ks = [k for k in B if not k.startswith("senza")]; mx = 0
    for i, k in enumerate(sorted(ks, key=lambda k: B[k]["p"])): mx = max(mx, min(1, B[k]["p"] * (len(ks) - i))); B[k]["holm"] = round(mx, 4)
    for k, v in B.items(): print(f"{k:26} casi {v['casi']} t {v['t']} holm {v.get('holm')}", *(f"| {x} n{c['n']} {c['vinte']}% {c['fine']} calo {c['calo']} R{c['R']}" for x, c in v.items() if isinstance(c, dict)), "| altre", {a: R[a][0][k]["2018-2026"]["fine"] for a in R if a != "BTC"})
    print("separazione"); [print("  ", k, v) for k, v in X["S"].items()]; print("sfiorati"); [print("  ", k, v) for k, v in X["B"].items()]; json.dump(dict(regole=B, altre={a: R[a][0] for a in R if a != "BTC"}, **X), open(Q / "esiti.json", "w"), indent=0, ensure_ascii=False)
