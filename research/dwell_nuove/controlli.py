import sys, numpy as np, pandas as pd, d, o; from concurrent.futures import ProcessPoolExecutor
G = 1440; V = (5, 1, 1)
def stato(z, m, k=1, lo=1):
    """Riscritta da zero: 1/-1/0 per giorno, decisa coi soli giorni chiusi."""
    st = [0] * z.D.ng
    for g in range(39, z.D.ng):
        oggi, prima, c = m[g], m[g - 5], z.C[g * G - 1]; mov = oggi / prima - 1; v = 1 if mov > 0 else -1 if mov < 0 else 0
        if v == 1 and mov >= max(k * z.S[g], .001) and c > oggi: st[g] = 1
        elif v == -1 and not lo and -mov >= max(k * z.S[g], .001) and c < oggi: st[g] = -1
        elif st[g - 1] == 1 and c > oggi and mov > 0: st[g] = 1
        elif st[g - 1] == -1 and c < oggi and mov < 0: st[g] = -1
    return np.array(st)
def ops(z, st, da=39):
    """Operazioni dal minuto: (giorno ingresso, verso, stop, giorno uscita, rendimento netto)."""
    R = []; g = da
    while g < len(st):
        if st[g] == 0 or st[g] == st[g - 1]: g += 1; continue
        f = g
        while f < len(st) and st[f] == st[g]: f += 1
        s = st[g]; p = z.O[g * G]; S = min(.1, max(.02, 2 * z.S[g])); x = (z.L if s > 0 else z.H)[g * G:f * G]; h = (x / p - 1) * s <= -S; i = int(np.argmax(h)) if h.any() else -1
        if i >= 0: r = min(-S, (z.O[g * G + i] / p - 1) * s); gg = i + 1
        else: r = (z.O[f * G] if f < len(st) else z.C[-1]) / p - 1; r *= s; gg = (f - g) * G
        R.append((g, s, S, g + (gg - 1) // G, r - .0014 - (.0003 * gg / G if s > 0 else 0), p)); g = f
    return R
def giornaliero(M, OP, ris=.005, da="2018-01-01"):
    """Conto giorno per giorno sul minimo di giornata, tutte le posizioni insieme."""
    ev = sorted((r[0], a, r) for a in OP for r in OP[a] if z0(M[a], r[0]) >= pd.Timestamp(da)); K = 6e4; ap = {}; pic = K; dd = 0; cur = []; n = M["BTC"].D.ng
    for g in range(ev[0][0], n):
        for e in ev:
            if e[0] == g: ap[e[1]] = (e[2], K * min(1, ris / (e[2][2] + .0014)))
        pic = max(pic, K); peg = K + sum(q * ((M[a].lo[g] if r[1] > 0 else M[a].hi[g]) / r[5] - 1) * r[1] if r[3] > g else q * r[4] for a, (r, q) in ap.items()); chi = K + sum(q * (M[a].cl[g] / r[5] - 1) * r[1] if r[3] > g else q * r[4] for a, (r, q) in ap.items()); dd = max(dd, 1 - peg / pic)
        for a in [a for a in ap if ap[a][0][3] <= g]: r, q = ap.pop(a); K += q * r[4]
        pic = max(pic, chi); cur.append((z0(M["BTC"], g), chi))
    return K, dd, cur
def z0(z, g): return z.gg[g]
def caso(z, st, seme):
    c = np.random.default_rng(seme); x = np.r_[np.zeros(39, int), np.roll(st[39:], c.integers(60, len(st) - 99))]; return ops(z, x)
def lavora(a):
    z = d.Mon(a); m = z.profilo(5)[:, 0]; st = stato(z, m); b = ops(z, st); t = o.esiti(z, d.f4(z, V)); media = pd.Series(z.c15.reshape(-1, 96).mean(1)).rolling(5).mean().shift(1).values; mm = ops(z, stato(z, media)); ug = len(b) == len(t["r"]) and max(abs(x[4] - y) for x, y in zip(b, t["r"]))
    tutte = {v: o.conto(o.esiti(z, d.f4(z, v)))["fine"] for v in d.GRI[4]}; al = lambda R, y0, y1: [(r[4], r[2], z.gg[r[0]].year, r[0]) for r in R if y0 <= z.gg[r[0]].year <= y1]
    C = [[(r[4], r[2], z.gg[r[0]].year, r[0]) for r in caso(z, st, s)] for s in range(300)] if a in ("BTC", "ETH") else []
    return a, dict(n=len(b), ug=ug, b=al(b, 2018, 2026), mm=al(mm, 2018, 2026), C=C, tutte=tutte, ops=b, hold=z.cl[-1] / z.O[39 * G], tempo=(st != 0).mean())
def K(R, ris=.005, costo=0):
    R = sorted(R, key=lambda r: r[3]); g = np.array([min(1, ris / (r[1] + .0014)) * (r[0] - costo) for r in R]); return 6e4 * np.prod(1 + g)
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: R = dict(ex.map(lavora, ("BTC", "ETH", "BNB", "SOL", "XRP", "LTC")))
    u = lambda k: R["BTC"][k] + R["ETH"][k]; per = lambda L, a, b: [r for r in L if a <= r[2] <= b]
    print("riscritta = motore (scarto massimo):", {a: (r["n"], r["ug"]) for a, r in R.items()}); M = {a: d.Mon(a) for a in ("BTC", "ETH")}; OP = {a: R[a]["ops"] for a in M}
    for ris in (.005, .01):
        for da in ("2018-01-01", "2021-01-01"): x = giornaliero(M, OP, ris, da); print(f"conto giornaliero rischio {ris*100}% dal {da[:4]}: {x[0]:.0f} calo vero {x[1]*100:.1f}%")
    print("BTC+ETH 2018-26", round(K(u("b"))), "2021-26", round(K(per(u("b"), 2021, 2026))), "costi doppi", round(K(u("b"), costo=.0014)), round(K(per(u("b"), 2021, 2026), costo=.0014)), "tempo investito", [round(R[a]["tempo"], 2) for a in R])
    print("media semplice 5g al posto del livello:", round(K(u("mm"))), round(K(per(u("mm"), 2021, 2026))), "op", len(u("mm")), "contro", len(u("b")))
    for n, y in (("2018-26", 2018), ("2021-26", 2021)):
        c = np.array([K([r for a in ("BTC", "ETH") for r in R[a]["C"][s] if r[2] >= y]) for s in range(300)]); v = K(per(u("b"), y, 2026)); print(f"a caso {n}: mediana {np.median(c):.0f} 95% {np.quantile(c,.95):.0f}; vera {v:.0f} batte il {100*(c<v).mean():.0f}%")
    for a, r in R.items(): w = np.array([x[0] for x in r["b"]]); print(a, "conto", round(K(r["b"])), "2021-26", round(K(per(r["b"], 2021, 2026))), "op", len(w), f"vinte {100*(w>0).mean():.0f}% | media semplice {K(r['mm']):.0f} varianti in utile {sum(q>6e4 for q in r['tutte'].values())}/12 tenere x{r['hold']:.1f}")
