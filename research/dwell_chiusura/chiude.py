import sys, json; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_2026"), str(Q.parent / "dwell_posizioni")]
import numpy as np, motore as M; h, m = M.h, M.m; import pos
CM, CT, FU = .0002, .0007, .0003
def carica():
    M.estendi(); z = h.Mon("BTC"); pos.carica(z); d = np.load(Q / "cache/vol.npz"); V = d["V"]; us = np.nanmean(np.stack([np.r_[np.full(24 * i, np.nan), v[:-24 * i]] for v in V for i in range(1, 8)]).reshape(5, 7, -1), 1); z.g0m = int(z.g0.value // 60_000_000_000); z.dh = (z.g0m * 60000 - int(d["A"])) // 3_600_000; z.su = V > us; z.ok = ~np.isnan(V) & ~np.isnan(us); z.V, z.us = V, us; z.off, z.lv, _ = z.D.fonte(False); return z
def alti(z, b):
    """Ora chiusa al minuto b (b multiplo di 60): maggioranza dei mercati presenti sopra il solito."""
    i = b // 60 - 1 + z.dh; n = z.ok[:, i].sum(0); return (z.su[:, i] & z.ok[:, i]).sum(0) * 2 > n
def dpos(z, a, b):
    """Variazione delle posizioni aperte; nan dopo la fine dell'archivio (24/12/2026)."""
    i, j = pos.indice(z, a), pos.indice(z, b); n = len(z.oi) - 1; return np.where(j > n, np.nan, z.oi[np.minimum(j, n)] / z.oi[np.minimum(i, n)] - 1)
def prossimo(z, t, p, s):
    """Livello del giorno di t ad almeno 0,8% da p nel verso s, 0,1% prima; 2% se manca o oltre il 6%."""
    g = t // 1440; L = z.lv[z.off[g]:z.off[g + 1]]; q = (L * (1 - s * .001) / p - 1) * s; q = q[q >= .007]; q = q.min() if len(q) else .02; return q if q <= .06 else .02
# ---------------------------------------------------------------- A
def esito(z, b, s, p, k=.015, giorni=3):
    H, L = z.H[b:b + giorni * 1440], z.L[b:b + giorni * 1440]; u, v = (H, L) if s > 0 else (L, H); a, c = np.flatnonzero((u / p - 1) * s >= k), np.flatnonzero((v / p - 1) * s <= -k); a, c = a[0] if len(a) else 10**9, c[0] if len(c) else 10**9; return np.nan if a == c else float(a < c)
def parteA(z, E):
    E = E[(E[:, 8] > 0) & (E[:, 5] >= .02)]; e = E[:, 0].astype(int); b = (e // 60 + 1) * 60; k = (b + 4320 < z.n) & (z.anno[e] >= 2020) & (pos.indice(z, e) > 300); E, e, b = E[k], e[k], b[k]; s = -E[:, 1]; l = E[:, 2] / (1 + E[:, 1] * .001); p = z.C[b - 1]; x = (p / l - 1) * s
    return dict(anno=z.anno[e], w=z.sett[e // 1440], x=x, v=alti(z, b), o=dpos(z, b - 60, b), y=np.array([esito(z, i, j, q) for i, j, q in zip(b, s, p)]), s=s)
# ---------------------------------------------------------------- B
def segui(z, e, s, p, S, T, var, fine=10 * 1440):
    """Un'operazione minuto per minuto. Ritorna (r, minuto finale, peggio, passata dal livello)."""
    cas, q, st, y, mem = -(CM if var[1] == 0 else CT), 1., -S, e, None; peg = cas; v = var[0]; lim = min(e + fine, z.n); liv = T
    while y < lim:
        u, w, o, c = ((a[y] / p - 1) * s for a in ((z.H, z.L, z.O, z.C) if s > 0 else (z.L, z.H, z.O, z.C)))
        if s > 0: cas -= q * FU / 1440
        if mem is not None and y == mem:                                    # fine dell'ora del tocco: si decide
            liP = p * (1 + s * liv) / (1 - s * .001); ol = (z.O[y] / liP - 1) * s >= .003; al = bool(alti(z, y)); gi = dpos(z, y - 60, y) < 0
            if not (v == 5 or ol and (v == 1 or al and (v != 3 or gi))): return cas + q * (o - CT), y, min(peg, cas + q * (o - CT)), True
            P = z.O[y]; liv = (1 + s * o) * (1 + s * prossimo(z, y, P, s)) - 1; liv *= s; st = max(0. if v == 5 else (liP * (1 - s * .01) / p - 1) * s, 0.); mem = -1
            if o <= st: return cas + q * (o - CT), y, min(peg, cas + q * (o - CT)), True
        if w <= st: r = cas + q * ((o if y > e and o < st else st) - CT); return r, y, min(peg, r), mem is not None
        peg = min(peg, cas + q * w)
        if y > e and mem is None and u >= T:
            if v == 0: return cas + T - CM, y, peg, True
            mem = (y // 60 + 1) * 60
            if v != 4: cas += .5 * (T - CM); q = .5; st = 0.
            if v != 4 and c <= 0: return cas + q * (c - CT), y, peg, True
        elif mem == -1 and u >= liv: return cas + q * (liv - CM), y, peg, True
        y += 1
    y = min(y, z.n - 1); r = cas + q * ((z.C[y - (y == lim)] / p - 1) * s - CT); return r, y, min(peg, r), mem is not None
def operazioni(z, E):
    o = []
    R = E["rimbalzo"]; k = (R[:, 8] > 0) & (R[:, 5] >= .03); o.append((0, R[k])); R = E["rottura"]; k = (R[:, 8] > 0) & (R[:, 5] >= .02) & (R[:, 6] > 0); o.append((1, R[k])); return o
def misura(x, tipo):
    s, p = x[1], x[2]; S = -(p / (1 + s * .001) * (1 - s * .015) / p - 1) * s if tipo == 0 else .025; T = (x[4] * (1 - s * .001) / p - 1) * s if x[4] > 0 else .02; return S, T if .007 <= T <= .06 else .02
def parteB(z, E, v, da):
    righe = []
    for tipo, R in operazioni(z, E):
        lib = -1
        for x in R:
            e = int(x[0])
            if e <= lib or e < da: continue
            S, T = misura(x, tipo); r, f, g, l = segui(z, e, x[1], x[2], S, T, (v, tipo)); lib = f; righe.append((e, f, r, g, S + (CM if tipo == 0 else CT) + CT, tipo, x[1], l))
    return np.array(sorted(righe), float)
def sunto(z, a, y0=2018, y1=2026):
    e = a[:, 0].astype(int); k = (z.anno[e] >= y0) & (z.anno[e] <= y1); a = a[k]; a = a[np.argsort(a[:, 1])]
    if not len(a): return dict(n=0)
    c, d = M.conto(a[:, 2], a[:, 3], a[:, 4]); return dict(n=len(a), vinte=round(100 * float((a[:, 2] > 0).mean())), fine=round(float(c)), calo=round(100 * float(d), 1), R=round(float((a[:, 2] / a[:, 4]).sum()), 1))
# ---------------------------------------------------------------- C
def parteC(z, E, v, da):
    R = E["rottura"]; R = R[(R[:, 8] > 0) & (R[:, 5] >= .02) & (R[:, 0] >= da)]; righe = []; lib = -1
    for x in R:
        b, s = int(x[0]), x[1]
        if b % 60: b = (b // 60 + 1) * 60
        if not alti(z, b): continue
        g = (b - 1) // 1440; L = z.lv[z.off[g]:z.off[g + 1]]; q = (z.C[b - 1] / L - 1) * s; k = np.flatnonzero((q >= .002) & (q <= .016))
        if not len(k): continue
        l = L[k[np.argmin(q[k])]]; i0 = b // 60 - 1 + z.dh; est = z.H[b - 60:b].max() if s > 0 else z.L[b - 60:b].min()
        for j in range(1, 25):
            f = b + 60 * j
            if f + 10 >= z.n: break
            est = max(est, z.H[f - 60:f].max()) if s > 0 else min(est, z.L[f - 60:f].min())
            if (z.C[f - 1] / l - 1) * s > -.001: continue
            if f <= lib: break
            if v >= 1:
                i = f // 60 - 1 + z.dh; w = z.V[:, i - 3:i] if j > 3 else z.V[:, i0 + 1:i]
                if w.shape[1] == 0 or np.nanmedian(np.nanmean(w, 1) / z.V[:, i0]) >= .5: break
            if v == 2:
                a, c = pos.indice(z, b), pos.indice(z, f - 60)
                if c <= a or np.nanmax(z.oi[a:c + 1]) / z.oi[a] - 1 < .01: break
            d = -s; p = z.O[f]; S = float(np.clip((est * (1 + s * .001) / p - 1) * s, .01, .025)); T = prossimo(z, f, p, d); r, y, g_, _ = segui(z, f, d, p, S, T, (0, 1)); lib = y; righe.append((f, y, r, g_, S + 2 * CT, 1, d, 0)); break
    return np.array(righe, float).reshape(-1, 8)
if __name__ == "__main__":
    z = carica(); E = M.eventi(z); J = {}; A = parteA(z, E["rimbalzo"]); PE = ((2020, 2022), (2023, 2026), (2026, 2026)); ba = ~np.isnan(A["y"]); print("A tocchi", ba.sum())
    X = [("oltre", A["x"] >= .003), ("sul livello", np.abs(A["x"]) < .003), ("respinto", A["x"] <= -.003)]; VV = [("tutti", ba), ("scambi alti", A["v"]), ("scambi bassi", ~A["v"]), ("alti e posizioni giù", A["v"] & (A["o"] < -.005)), ("alti e posizioni non giù", A["v"] & ~(A["o"] < -.005))]
    for a, ka in X:
        for b, kb in VV: k = ka & kb & ba; J[f"A {a} | {b}"] = r = [[int((k & (A["anno"] >= i) & (A["anno"] <= j)).sum()), round(100 * float(A["y"][k & (A["anno"] >= i) & (A["anno"] <= j)].mean())) if (k & (A["anno"] >= i) & (A["anno"] <= j)).any() else None] for i, j in ((2020, 2026),) + PE]; print("A", a, "|", b, r)
    da = int(np.flatnonzero(~np.isnan(z.oi))[0]) * 5 - z.t0 + 1500 if False else int(np.searchsorted(pos.indice(z, np.arange(z.n)), np.flatnonzero(~np.isnan(z.oi))[0])) + 11 * 1440; print("da", z.g0 + __import__("pandas").Timedelta(minutes=da)); B = {v: parteB(z, E, v, da) for v in range(6)}
    for v, a in B.items(): J[f"B{v}"] = r = [sunto(z, a, i, j) for i, j in ((2020, 2026),) + PE]; print("V", v, r)
    b0 = B[0]; ch = lambda a: {(int(x[0]), int(x[5])): x[2] / x[4] for x in a}; c0 = ch(b0)
    for v in range(1, 6):
        c = ch(B[v]); T = sorted(set(c) | set(c0)); d = np.array([c.get(t, 0) - c0.get(t, 0) for t in T]); w = z.sett[np.array([t[0] for t in T]) // 1440]; J[f"B{v} t"] = t = round(float(h.tsett(d, w)), 2); print("V", v, "diff R", round(d.sum(), 1), "t", t)
    for v in range(3): a = parteC(z, E, v, da); J[f"C{v}"] = r = [sunto(z, a, i, j) for i, j in ((2020, 2026),) + PE] + [round(float(h.tsett(a[:, 2] / a[:, 4], z.sett[a[:, 0].astype(int) // 1440])), 2) if len(a) > 1 else 0]; print("C", v, r)
    json.dump(J, open(Q / "esiti.json", "w"), indent=1)
