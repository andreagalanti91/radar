"""Confronto Binance spot / Bitget perpetual (PREREG.md) -> esiti.json"""
import importlib.util, json, sys, numpy as np, borsa as B, altre; from concurrent.futures import ThreadPoolExecutor; from math import comb
Q = B.Q; sp = importlib.util.spec_from_file_location("bg", Q / "scarica.py"); bg = importlib.util.module_from_spec(sp); sp.loader.exec_module(bg); UM = bg.U.replace("history-candles", "history-mark-candles")
z, W, da, g0 = B.carica(); S = np.c_[z.O, z.H, z.L, z.C]; O = dict(copertura=round(float(np.isfinite(W[da:, 0]).mean()), 5)); print("Bitget dal minuto", da, "copertura", O["copertura"]); W[:, 3] = np.where(np.isfinite(W[:, 3]), W[:, 3], np.nan)
# buchi: minuto senza dati = nessun movimento (ultima chiusura)
i = np.where(np.isfinite(W[:, 3]), np.arange(z.n), 0); np.maximum.accumulate(i, out=i); c = W[i, 3]; m = ~np.isfinite(W[:, 0]); W[m] = c[m, None]
# 1. ombre orarie
a0 = -(-da // 60) * 60; n = (z.n - a0) // 60; f = lambda P: (P[a0:a0 + n * 60, 1].reshape(n, 60).max(1), P[a0:a0 + n * 60, 2].reshape(n, 60).min(1)); (hs, ls), (hb, lb) = f(S), f(W); esc = hs / ls - 1; dl, dh = lb / ls - 1, hb / hs - 1; ba = W[a0:a0 + n * 60, 3] / S[a0:a0 + n * 60, 3] - 1
q = lambda v: [round(100 * float(x), 3) for x in np.nanpercentile(v, [1, 5, 50, 95, 99])]; O["ombre"] = {k: dict(ore=int(w.sum()), minimi=q(dl[w]), massimi=q(dh[w]), scarto_oltre_mezzo_punto=round(100 * float((np.maximum(abs(dl[w]), abs(dh[w])) > .005).mean()), 2)) for k, w in (("tutte", esc > -1), ("escursione >=3%", esc >= .03), ("escursione >=3%, 2023-26", (esc >= .03) & (z.anno[a0:a0 + n * 60:60] >= 2023)))}; O["base"] = q(ba)
for k, v in O["ombre"].items(): print(k, v)
print("scarto di prezzo Bitget/Binance, percentili 1 5 50 95 99:", O["base"])
# 2-4. stesse operazioni
V, o = B.setup(z, da); an = z.anno[np.array([v[0] for v in V])]; print("operazioni", len(V))
def mark(v):
    """Funzione mark(e, n, d): estremo contrario del mark per n minuti da e; scarica a pezzi da 200 minuti."""
    f = Q / f"cache/mark_{v}.npy"; D = {int(k): (h, l) for k, h, l in np.load(f)} if f.exists() else {}; nuovi = [False]
    def g(e, n, d):
        y = np.full(n, 1e18 if d > 0 else -1e18); 
        for j in range(0, n, 200):
            if e + j not in D:
                for k in bg.pezzo(g0 + (e + j) * 60000, UM): D[int((k[0] - g0) // 60000)] = (k[2], k[3])
                nuovi[0] = True
            y[j:j + 200] = [D[t][1 if d > 0 else 0] if t in D else y[0] for t in range(e + j, min(e + j + 200, e + n))]
        if nuovi[0]: np.save(f, np.array([(k, *w) for k, w in D.items()]))
        return y
    return g
def una(iv):
    i, (e, d, l, p, sl, tp, av) = iv; sc = e + 720; A = B.opera(S, d, av, sc, p, sl, tp, preso=e); X = B.opera(W, d, av, sc, p, sl, tp); K = W[av, 3] / S[av, 3]; Y = B.opera(W, d, av, sc, p * K, sl * K, tp * K); M = X
    if X[0] >= 0:
        fine = min(X[0] + B.FINO, z.n); lim = X[1] - X[0] + 1          # il mark serve solo fin dove può cambiare l'esito: prima l'uscita sull'ultimo prezzo, poi oltre se lì era uno stop
        g = mark(i); M = B.opera(W[:X[0] + lim], d, av, sc, p, sl, tp, mark=g, preso=X[0]) if X[2] != 1 else None
        if M is None:
            for L in (lim + 200, lim + 1500, B.FINO):
                M = B.opera(W[:min(X[0] + L, fine)], d, av, sc, p, sl, tp, mark=g, preso=X[0])
                if M[2] != 4 or L == B.FINO: break
    return A, X, M, Y
with ThreadPoolExecutor(6) as x: R = list(x.map(una, enumerate(V)))
A, X, M, Y = ([r[k] for r in R] for k in range(4)); pres = np.array([x[0] >= 0 for x in X]); mo = lambda T: np.array([t[2] for t in T]); PER = (("tutto", 2019, 2026), ("2019-22", 2019, 2022), ("2023-26", 2023, 2026)); O["n"] = len(V)
def riga(T, k): k = np.array(k); return {n: B.conto([t for t, g in zip(T, k) if g], an[k], a, b) for n, a, b in PER}
py = np.array([y[0] >= 0 for y in Y]); O["conti"] = {"Binance": riga(A, pres | True), "Bitget, stesso ordine": riga(X, pres), "Bitget, stop sul mark": riga(M, pres), "Bitget, prezzi corretti": riga(Y, py)}
for k, v in O["conti"].items(): print(f"{k:26}", v)
a, b, c = mo(A), mo(X), mo(M); O["confronto"] = dict(non_presi=int((~pres).sum()), non_presi_che_vincevano=int(((~pres) & (a == 2)).sum()), stop_solo_bitget=int((pres & (b == 1) & (a != 1)).sum()), stop_solo_binance=int((pres & (b != 1) & (a == 1)).sum()), stop_entrambe=int((pres & (b == 1) & (a == 1)).sum()), stesso_esito=int((pres & (a == b)).sum()), presi=int(pres.sum()), stop_evitati_col_mark=int((pres & (b == 1) & (c != 1)).sum()), non_presi_corretti=int((~py).sum()), stop_medio_bitget=round(100 * float(np.mean([x[3] for x in X if x[2] == 1])), 3), stop_peggiore_bitget=round(100 * min(x[3] for x in X if x[2] == 1), 2), stop_medio_mark=round(100 * float(np.mean([x[3] for x in M if x[2] == 1])), 3), stop_peggiore_mark=round(100 * min(x[3] for x in M if x[2] == 1), 2)); print(O["confronto"])
# ingressi presi solo su Bitget: livello del giorno, corsa >=3%, Binance arriva a meno dello 0,3% ma non tocca quel giorno
off, lv, _ = z.D.fonte(False, None); solo = quasi = 0
for g in range(da // 1440 + 2, z.n // 1440 - 1):
    s = slice(g * 1440, (g + 1) * 1440); c0 = S[s.start - 1, 3]
    for l in lv[off[g]:off[g + 1]]:
        d = 1 if l < c0 else -1; p = l * (1 + d * .001); ds = ((S[s, 2].min() if d > 0 else S[s, 1].max()) / p - 1) * d
        if 0 < ds <= .003:
            j = s.start + int(np.argmin(S[s, 2]) if d > 0 else np.argmax(S[s, 1]))
            if (p / S[j - 1440, 3] - 1) * -d >= .03: quasi += 1; solo += int((((W[s, 2].min() if d > 0 else W[s, 1].max()) / p) - 1) * d <= 0)
O["quasi_tocchi"] = dict(quasi=quasi, presi_solo_su_bitget=solo); print(O["quasi_tocchi"])
# 5. ombre delle ore violente contro le altre borse
D = json.load(open(Q / "cache/altre.json")); T = [int(t) for t in D["okx"]]; ris = []
for t in T:
    i = (t - g0) // 60000; bt = [W[i, 0], W[i:i + 60, 1].max(), W[i:i + 60, 2].min(), W[i + 59, 3]]; bs = [S[i, 0], S[i:i + 60, 1].max(), S[i:i + 60, 2].min(), S[i + 59, 3]]; giu = min(bs[0], bs[3]) / bs[2] - 1 >= bs[1] / max(bs[0], bs[3]) - 1
    om = lambda k: (min(k[0], k[3]) / k[2] - 1) if giu else (k[1] / max(k[0], k[3]) - 1); al = [om(D[n][str(t)]) for n in D]; ris.append((t, om(bt), om(bs), *al))
r = np.array(ris); df = r[:, 1] - np.median(r[:, 3:], 1); k = int((df > 0).sum()); n = len(df); p = min(1, 2 * sum(comb(n, i) for i in range(max(k, n - k), n + 1)) / 2 ** n); big = r[:, 1] > r[:, 2:].max(1)
O["ore_violente"] = dict(n=n, bitget_piu_lunga=k, p=round(p, 4), scarto_mediano=round(100 * float(np.median(df)), 3), scarto_peggiore=round(100 * float(df.max()), 2), bitget_la_piu_lunga_di_tutte=int(big.sum()), attesa_per_caso=n / 5, mediane={m: round(100 * float(np.median(r[:, i])), 2) for i, m in enumerate(["Bitget", "Binance spot", *D], 1)}); u = r[:, 0] >= 1672531200000; O["ore_violente"]["dal_2023"] = dict(n=int(u.sum()), bitget_piu_lunga=int((df[u] > 0).sum()), scarto_mediano=round(100 * float(np.median(df[u])), 3)); print(O["ore_violente"])
O["operazioni"] = [dict(quando=str(np.datetime64(g0 + v[0] * 60000, "ms"))[:16], verso=int(v[1]), ordine=round(v[3], 1), stop=round(v[4], 1), obiettivo=round(v[5], 1), binance=[x[2], round(100 * x[3], 2)], bitget=[y[2] if y[0] >= 0 else -1, round(100 * y[3], 2)], mark=[w[2], round(100 * w[3], 2)]) for v, (x, y, w, _) in zip(V, R)]
json.dump(O, open(Q / "esiti.json", "w"), indent=0, ensure_ascii=False)
