"""Parti A e B: quando arriva il livello e se il tocco sarà forte. Uso: a.py dati | modelli | esito"""
import json, pickle, sys; from pathlib import Path; from multiprocessing import Pool; from math import erfc; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_schemi"), "/tmp/claude-0/s/531790966300/scratchpad/pysk"]
import numpy as np, pandas as pd, h; K = Q / "cache"; SEI = "BTC ETH BNB SOL XRP LTC".split(); G = 1440; F72 = 4320
NOMI = "distanza,dist/vol30,dist/vol24h,dist/vol7g,vol1h/30,vol4h/30,vol24h/30,vol7g/30,vol30,corsa1h,corsa4h,corsa24h,corsa3g,corsa se toccasse adesso,posto range 24h,del giorno,ordine,distanza opposta,ora sen,ora cos,giorno".split(","); MONO = [-1, -1, -1, -1] + [0] * 17
def istanti(z, passo, da=0, di=1):
    """Righe: e, lato, livello, X..., toccato 24h, 72h, forte 72h. Dati fino al minuto e-1."""
    off, lv, _ = z.D.fonte(True, None); o2, l2, _ = z.D.fonte(False, None); C, H, L = z.C, z.H, z.L; q = np.r_[0, np.cumsum(np.diff(np.log(C), prepend=np.log(C[0])) ** 2)]; out = []; gi = C[G - 1::G]; rg = np.diff(np.log(gi)); s30 = np.r_[np.full(31, np.nan), pd.Series(rg).rolling(30).std().values[29:]]; s30 = np.clip(s30, .008, .15)      # s30[g]: giorni chiusi prima di g
    n, mx = (3, .12) if di == 1 else (30, .15)      # di > 1: addendum 1, tutti i livelli fino al 15%, a fette
    for e in range(60 * G + da * passo, z.n - F72, passo * di):
        if z.anno[e] < 2018: continue
        g = e // G; c = C[e - 1]; v = lv[off[g]:off[g + 1]]; d = v / c - 1; s = s30[g]
        if not np.isfinite(s): continue
        rv = [np.sqrt((q[e] - q[e - w]) * G / w) / s for w in (60, 240, G, 7 * G)]; hh, ll = H[e - G:e].max(), L[e - G:e].min(); pos = (c - ll) / max(hh - ll, 1e-9); su, gi_ = np.sort(d[(d >= .003) & (d <= mx)])[:n], -np.sort(-d[(d <= -.003) & (d >= -mx)])[:n]; mh, ml = np.maximum.accumulate(H[e:e + F72]), np.minimum.accumulate(L[e:e + F72]); og = l2[o2[g]:o2[g + 1]]; ore = 2 * np.pi * (e % G) / G; gs = (z.g0.weekday() + g) % 7
        for lato, D, op in ((1, su, gi_), (-1, gi_, su)):
            for j, x in enumerate(D):
                l = c * (1 + x); t = int(np.searchsorted(mh, l * .999) if lato > 0 else np.searchsorted(-ml, -l * 1.001)); a = abs(x); f = 0
                if t < F72: i = e + t; u = l2[o2[i // G]:o2[i // G + 1]]; f = int(len(u) > 0 and np.abs(u / l - 1).min() < .002 and (C[i - 1] / C[i - 1 - G] - 1) * lato >= .03)
                out.append([e, lato, l, a, a / s, a / (rv[2] * s + 1e-4), a / (rv[3] * s + 1e-4), *rv, s, *((c / C[e - 1 - w] - 1) * lato for w in (60, 240, G, F72)), (l / C[e - 1 - G] - 1) * lato, pos if lato > 0 else 1 - pos, float(len(og) > 0 and np.abs(og / l - 1).min() < 1e-6), j, abs(op[0]) if len(op) else .12, np.sin(ore), np.cos(ore), gs, t < G, t < F72, f])
    return np.array(out)
def uno(a): z = h.Mon(a); return a, istanti(z, 240 if a == "BTC" else 480), str(z.g0)
def dati():
    with Pool(4) as p: R = {a: (x, g) for a, x, g in p.imap_unordered(uno, SEI)}
    pickle.dump(R, open(K / "A.pkl", "wb")); print({a: (len(x), x[:, -3:].mean(0).round(3)) for a, (x, g) in R.items()})
def tempo(x, g): return x[:, 0] + pd.Timestamp(g).value // 60_000_000_000
def fetta(k):
    import lightgbm as lgb; an, col = k; R = _R; t0 = pd.Timestamp(f"{an}-01-01").value // 60_000_000_000; X, Y = [], []
    for a, (x, g) in R.items(): m = tempo(x, g) + F72 < t0; X.append(x[m, 3:24]); Y.append(x[m, 24 + col])
    x, g = R["BTC"]; t = tempo(x, g); m = (t >= t0) & (t < pd.Timestamp(f"{an+1}-01-01").value // 60_000_000_000); X, Y = np.concatenate(X), np.concatenate(Y); o = np.zeros(m.sum())
    for s in range(3): o += lgb.train(dict(objective="binary", learning_rate=.05, num_leaves=15, min_data_in_leaf=500, feature_fraction=.6, bagging_fraction=.5, bagging_freq=1, lambda_l2=20, verbose=-1, seed=s, num_threads=1, monotone_constraints=MONO), lgb.Dataset(X, Y), 200).predict(x[m, 3:24], num_threads=1) / 3
    return an, col, np.nonzero(m)[0], o
def modelli():
    global _R
    _R = pickle.load(open(K / "A.pkl", "rb")); P = np.full((len(_R["BTC"][0]), 3), np.nan)
    with Pool(4) as p:
        for an, c, i, o in p.imap_unordered(fetta, [(a, c) for a in range(2026, 2020, -1) for c in range(3)]): P[i, c] = o
    np.save(K / "PA.npy", P)
def tabella(x):
    sys.path.insert(0, "/tmp/claude-0/s/531790966300/scratchpad/wt"); from radar.setup_dwell import ARRIVO as A; r = x[:, 4]; return np.array([[np.interp(v, np.r_[0, A["x"]], np.r_[1, A[f"{'su' if s > 0 else 'giu'}{w}"]]) for w in (24, 72)] for v, s in zip(r, x[:, 1])])
def tsett(v, w): _, i = np.unique(w, return_inverse=True); m = v.mean(); return m / max(np.sqrt((np.bincount(i, v - m) ** 2).sum()) / len(v), 1e-12)
def esito():
    from sklearn.linear_model import LogisticRegression; x, g = pickle.load(open(K / "A.pkl", "rb"))["BTC"]; P = np.load(K / "PA.npy"); t = tempo(x, g); an = pd.to_datetime(t * 60, unit="s").year.values; w = (t - 4 * G) // (7 * G); T = tabella(x); Y = x[:, 24:27]; lg = lambda p: np.log(np.clip(p, .002, .998) / (1 - np.clip(p, .002, .998))); B = np.full(len(x), np.nan); fo = (x[:, 16] >= .03) & (x[:, 18] > 0); Z = np.c_[lg(T[:, 1]), fo, np.clip(x[:, 16], -.1, .15) * 10, x[:, 18]]
    for a in range(2021, 2027): tr = an < a; tr &= t + F72 < t[an == a][0]; B[an == a] = LogisticRegression(C=1., max_iter=2000).fit(Z[tr], Y[tr, 2]).predict_proba(Z[an == a])[:, 1]
    k = an >= 2021; br = lambda p, y: (p - y) ** 2; dA = (br(T[:, 0], Y[:, 0]) - br(P[:, 0], Y[:, 0]) + br(T[:, 1], Y[:, 1]) - br(P[:, 1], Y[:, 1])) / 2; dB = br(B, Y[:, 2]) - br(P[:, 2], Y[:, 2]); out = {}
    for n, d, vecchi, nuovi, y in (("A", dA, T, P[:, :2], Y[:, :2]), ("B", dB, B[:, None], P[:, 2:], Y[:, 2:])):
        ba = y[k].mean(0); r = dict(casi=int(k.sum()), base=ba.tolist(), brier_base=float((ba * (1 - ba)).mean()), brier_prima=float(br(vecchi, y)[k].mean()), brier_nuovo=float(br(nuovi, y)[k].mean()), t=float(tsett(d[k], w[k])), periodi=[float(d[(an >= a) & (an <= b)].mean()) for a, b in ((2021, 2023), (2024, 2026))], anni={int(a): float(d[an == a].mean()) for a in range(2021, 2027)}); r["p"] = .5 * erfc(r["t"] / 2 ** .5); r["calibrazione"] = []
        for c in range(y.shape[1]):
            for q0, q1 in zip((0, .1, .2, .3, .4, .5, .6, .7, .8, .9), (.1, .2, .3, .4, .5, .6, .7, .8, .9, 1.01)):
                m = k & (nuovi[:, c] >= q0) & (nuovi[:, c] < q1); mv = k & (vecchi[:, c] >= q0) & (vecchi[:, c] < q1); r["calibrazione"].append([c, q0, int(m.sum()), float(nuovi[m, c].mean()) if m.any() else None, float(y[m, c].mean()) if m.any() else None, int(mv.sum()), float(vecchi[mv, c].mean()) if mv.any() else None, float(y[mv, c].mean()) if mv.any() else None])
        out[n] = r; print(n, {a: v for a, v in r.items() if a != "calibrazione"}); [print("  ", [round(u, 3) if isinstance(u, float) else u for u in c]) for c in r["calibrazione"]]
    json.dump(out, open(Q / "arrivo.json", "w"), indent=1)
if __name__ == "__main__": globals()[sys.argv[1]](); print("fine", sys.argv[1], flush=True)
