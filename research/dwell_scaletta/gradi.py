"""Numeri per la pagina: gradi del tocco (forte, medio, debole) e quattro modi di gestirlo."""
import json, s, numpy as np, q
z = q.Mon("BTC"); gi, me = z.tocchi(False, None), z.tocchi(True, None); og = np.sort(gi[:, 0]); lv = [np.asarray(z.D.fonte(False, None)[1][a:b], float) for a, b in zip(z.D.fonte(False, None)[0][:-1], z.D.fonte(False, None)[0][1:])]
def righe(t, solo_mem):
    e = t[:, 0].astype(int); k = (e > 11 * 1440) & (z.anno[e] >= 2018); t, e = t[k], e[k]; v = t[:, 1]; l = t[:, 2] / (1 - v * .001)
    if solo_mem: k = np.array([not len(lv[i // 1440]) or abs(lv[i // 1440] / x - 1).min() >= .006 for i, x in zip(e, l)]); t, e, v, l = t[k], e[k], v[k], l[k]
    c = (z.C[e - 1] / z.C[e - 1441] - 1) * v; i = np.argsort(e, kind="stable"); return np.ascontiguousarray(np.c_[e, -v, l, t[:, 2], np.maximum(t[:, 5], 0)].astype(float))[i], c[i]
def quote(x):
    w = {}
    for e, d, l, p0, _ in x:
        y = slice(int(e), min(int(e) + 4320, z.n)); con = ((z.L if d > 0 else z.H)[y] / l - 1) * -d; fav = ((z.H if d > 0 else z.L)[y] / l - 1) * d; k = np.argmax(con >= .015) if (con >= .015).any() else 1 << 30
        for o in (.01, .015, .02, .03): j = np.argmax(fav[1:] >= o) + 1 if (fav[1:] >= o).any() else 1 << 30; w[o] = w.get(o, 0) + (j < k)
    return {f"{o*100:g}": round(100 * a / len(x)) for o, a in w.items()}
A, ca = righe(gi, False); B, cb = righe(me, True); G = {"forte": A[ca >= .03], "medio": B[cb >= .03], "debole": A[ca < .03], "debole_mem": B[cb < .03]}; OUT = {}
for n, x in G.items():
    r = {"casi": len(x), "quote": quote(x)}
    for i, ing in (("unico", "unico"), ("scala", "3 ordini fino a 0,8%")):
        for g in (0, 1): t = s.opera(z, x, (ing, .015, 0, g)); c, a, b = s.conto(t), s.conto(t, 2018, 2022), s.conto(t, 2023, 2026); r[f"{i}{g}"] = dict(n=c["n"], vinte=round(100 * c["vinte"]), fine=round(c["fine"]), calo=round(100 * c["dd"], 1), prima=round(a["fine"]), dopo=round(b["fine"]), pf=round(c["pf"], 2))
    OUT[n] = r; print(n, r["casi"], r["quote"]); [print("   ", k, v) for k, v in r.items() if k not in ("casi", "quote")]
t = s.opera(z, G["forte"], ("3 ordini fino a 0,8%", .015, 0, 0)); print("ordini presi", np.bincount(t["np"])[1:] / len(t["np"]), "durata mediana ore", np.median(t["x"] - t["e"]) / 60, "vince se 1/2/3 ordini", [round((t["r"][t["np"] == k] > 0).mean(), 2) for k in (1, 2, 3)]); print("pari serve", {o: round(100 * (.015 + .0009) / (.015 + o)) for o in (.01, .015, .02, .03)})
json.dump(OUT, open("gradi.json", "w"), indent=1)
