"""Parte B: sei modifiche, imparate sul 2018-25 e provate sul 2026. Uso: b.py base | scelta | prova"""
import itertools, json, pickle, sys; from pathlib import Path; from multiprocessing import Pool; Q = Path(__file__).resolve().parent; sys.path.insert(0, str(Q.parent / "dwell_predittore"))
import numpy as np, pr as p; r, h = p.r, p.h; K = Q / "cache"; SEI = "BTC ETH BNB SOL XRP LTC".split(); NUOVE = "ADA DOGE LINK BCH TRX AVAX".split()
PIANI = [(s, o, c, l) for s in ("1", "1.5", "2", "mis") for o in ("liv", "1.5", "3") for c in (.03, .04) for l in (0, 1)]; BASE = ("1.5", "liv", .03, 0)
def esito(z, x, s, o, vo):
    """Esito di ogni tocco da solo con stop s e obiettivo o. Con s = 1,5% e o = livello è quello online."""
    d, l, px = x[:, 1], x[:, 2], x[:, 3]; sl = np.clip(vo / 2, .008, .03) if s == "mis" else np.full(len(d), float(s) / 100); S = l * (1 - d * sl); D = np.where(x[:, 4] > 0, (x[:, 4] * (1 - d * .001) / px - 1) * d, 0); T = px * (1 + d * (np.where((D >= .007) & (D <= .06), D, .02) if o == "liv" else float(o) / 100))
    u = r.esiti(z, dict(e=x[:, 0].astype(int), d=d, p=px), S, T).copy(); return u, (px - S) * d / px + r.CO
def una(a):
    t = pickle.load(open(p.K / "TB.pkl", "rb"))[a]; k = t["grado"] == 2; z = h.Mon(a); x = t["x"][k]; e = x[:, 0].astype(int); g = e // 1440; sg = np.asarray(z.sg, float); vo = np.clip(np.nan_to_num(sg[g], nan=.04), .008, .15); med = np.array([np.nanmedian(sg[max(0, i - 365):i]) if np.isfinite(sg[max(0, i - 365):i]).sum() > 60 else np.nan for i in g]); O = {}
    for s, o in itertools.product(("1", "1.5", "2", "mis"), ("liv", "1.5", "3")): u, per = esito(z, x, s, o, vo); O[s, o] = dict(o=u, per=per, R=np.clip(u[:, 0] / per, -1.5, 4))
    b = O["1.5", "liv"]; assert np.allclose(b["o"], t["o"][k]) and np.allclose(b["per"], t["per"][k]), a
    corsa = (z.C[e - 1] / z.C[e - 1441] - 1) * -x[:, 1]; t0 = t["A"][k] - e; giorno = (z.g0.weekday() + g) % 7; fine = b["o"][:, 1]; ordi = np.argsort(fine, kind="stable"); cs = np.r_[0, np.cumsum(b["R"][ordi])]; j = np.searchsorted(fine[ordi], e, "left"); m20 = np.where(j >= 20, (cs[j] - cs[np.maximum(j - 20, 0)]) / 20, 0)
    return a, dict(x=x, e=e, A=t["A"][k], t0=t0, y=t["y"][k], w=t["w"][k], d=x[:, 1], O=O, corsa=corsa, f1=corsa >= vo, f2=~(vo < med), f4=m20 >= 0, f5=giorno < 5, vo=vo)
def base():
    with Pool(4) as q: D = dict(q.imap_unordered(una, SEI + NUOVE))
    pickle.dump({a: D[a] for a in SEI + NUOVE}, open(K / "D.pkl", "wb")); print({a: (len(t["e"]), int((t["y"] == 2026).sum())) for a, t in D.items()})
def auto(t):
    """Piano del mese scelto sugli ultimi 3 anni: restituisce per ogni tocco (preso, R, o, per)."""
    n = len(t["e"]); mese = (np.array(t["A"], "datetime64[m]").astype("datetime64[M]")); ok = np.zeros(n, bool); R = np.zeros(n); o = np.zeros((n, 4)); per = np.ones(n); scelti = {}
    for M in np.unique(mese):
        a = int(M.astype("datetime64[m]").astype(int)) - t["t0"][0]; best, top = BASE, -9
        for P in PIANI:
            q = t["O"][P[0], P[1]]; k = (q["o"][:, 1] < a) & (t["e"] >= a - 3 * 525960) & (t["corsa"] >= P[2]) & ((P[3] == 0) | (t["d"] > 0))
            if k.sum() >= 30 and q["R"][k].mean() > top: best, top = P, q["R"][k].mean()
        k = mese == M; q = t["O"][best[0], best[1]]; ok[k] = ((t["corsa"] >= best[2]) & ((best[3] == 0) | (t["d"] > 0)))[k]; R[k], o[k], per[k] = q["R"][k], q["o"][k], q["per"][k]; scelti[str(M)] = best
    return ok, R, o, per, scelti
def regola(t, n):
    """n: numeri delle modifiche unite. Maschera, R, esiti, rischio."""
    if n == (6,): return auto(t)[:4]
    q = t["O"]["mis" if 3 in n else "1.5", "liv"]; ok = np.ones(len(t["e"]), bool)
    for f in n:
        if f != 3: ok &= t[f"f{f}"]
    return ok, q["R"], q["o"], q["per"]
def tw(v, w): return h.tsett(v, w)
def media(D, mo, n, a, b):
    q = [(regola(D[m], n), D[m]) for m in mo]; c = [(R[ok & (t["y"] >= a) & (t["y"] <= b)]) for (ok, R, _, _), t in q]; v = np.concatenate(c); return len(v), float(v.mean()), float((v > 0).mean())
def conto(t, n, a, b, ris=.005):
    ok, R, o, per = regola(t, n); f, lib = [], -1
    for j in np.nonzero(ok)[0]:
        if t["e"][j] > lib: f.append(j); lib = o[j, 1]
    f = np.array(f, int); return r.conto(dict(r=o[f, 0], per=per[f], peg=o[f, 2], R=R[f], y=t["y"][f]), a, b, ris)
NOMI = {(): "regola attuale", (1,): "1 corsa vera", (2,): "2 mercato mosso", (3,): "3 stop su misura", (4,): "4 freno agli errori", (5,): "5 niente fine settimana", (6,): "6 autotaratura"}
def scelta():
    D = pickle.load(open(K / "D.pkl", "rb")); o = {}
    for n, s in NOMI.items(): a, b = media(D, ["BTC"], n, 2018, 2025), media(D, SEI, n, 2018, 2025); c = conto(D["BTC"], n, 2018, 2025); o[s] = dict(n=list(n), btc=a, sei=b, conto=c); print(f"{s:24s} BTC {a[0]:4d} {a[1]:+.3f} | sei {b[0]:5d} {b[1]:+.3f} | conto BTC {c['n']} op {c['fine']:.0f} calo {100*c['dd']:.1f}%")
    B = o["regola attuale"]; f = [s for s, v in o.items() if v["n"] and v["btc"][1] > B["btc"][1] and v["sei"][1] > B["sei"][1]]; f = sorted(f, key=lambda s: -o[s]["sei"][1])[:3]; fin = [o[s]["n"] for s in f]; u = sorted({x for n in fin for x in n if x != 6})
    if len(u) >= 2: fin.append(u)
    print("finaliste", f, fin); json.dump(dict(scelta=o, finaliste=fin), open("scelta.json", "w"), indent=1)
def prova():
    from scipy.stats import norm
    D = pickle.load(open(K / "D.pkl", "rb")); fin = [tuple(n) for n in json.load(open("scelta.json"))["finaliste"]]; T = SEI + NUOVE; o = {}
    for n in [(), *fin, *[x for x in NOMI if x and x not in fin]]:
        v, w, dv, dw, vs, ws = [], [], [], [], [], []
        for m in T:
            t = D[m]; ok, R, _, _ = regola(t, n); b = t["O"]["1.5", "liv"]["R"]; k = t["y"] == 2026; v.append(R[ok & k]); w.append(t["w"][ok & k]); vs.append(b[~ok & k]); ws.append(t["w"][~ok & k]); dv.append((np.where(ok, R, 0) - b)[k]); dw.append(t["w"][k])
        v, w, vs, ws, dv, dw = map(np.concatenate, (v, w, vs, ws, dv, dw)); filtro = 3 not in n and n != (6,)
        if not n: tt = 0.
        elif filtro:
            W = np.r_[w, ws]; e = np.r_[(v - v.mean()) / len(v), -(vs - vs.mean()) / max(len(vs), 1)]; _, i = np.unique(W, return_inverse=True); tt = (v.mean() - vs.mean()) / np.sqrt((np.bincount(i, e) ** 2).sum())
        else: tt = tw(dv, dw)
        c, c1 = conto(D["BTC"], n, 2026, 2026), conto(D["BTC"], n, 2026, 2026, .01); s = "+".join(map(str, n)) or "base"; o[s] = dict(finalista=n in fin, casi=len(v), media=float(v.mean()), vinte=float((v > 0).mean()), t=float(tt), p=float(norm.sf(tt)) if n else None, btc=c, btc1=c1, tutto=conto(D["BTC"], n, 2018, 2026), per={m: [int((regola(D[m], n)[0] & (D[m]["y"] == 2026)).sum()), media(D, [m], n, 2026, 2026)[1]] for m in T})
        print(f"{s:8s} {'FIN' if n in fin else '   '} 12 monete 2026: {len(v):4d} {100*(v>0).mean():.0f}% {v.mean():+.3f} | contro base t {tt:+.2f} p {norm.sf(tt):.3f} | BTC 2026 {c['n']} op {100*c['vinte']:.0f}% {c['fine']:.0f} calo {100*c['dd']:.1f}% | BTC 18-26 {o[s]['tutto']['fine']:.0f} calo {100*o[s]['tutto']['dd']:.1f}%")
    ps = sorted((o["+".join(map(str, n))]["p"], "+".join(map(str, n))) for n in fin); mx = 0
    for i, (x, s) in enumerate(ps): mx = max(mx, min(1, x * (len(ps) - i))); o[s]["holm"] = mx; o[s]["passa"] = bool(o[s]["media"] > 0 and mx <= .05 and o[s]["btc"]["fine"] > max(6e4, o["base"]["btc"]["fine"])); print(s, "Holm", round(mx, 3), "PASSA" if o[s]["passa"] else "non passa")
    json.dump(o, open("prova.json", "w"), indent=1, default=float)
if __name__ == "__main__": globals()[sys.argv[1]]()
