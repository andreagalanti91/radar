"""Strategia unica BTC: rimbalzo + rottura + giro (PREREG, aggiunta 2) -> unica.json"""
import json, numpy as np, motore as M; from multiprocessing import Pool
FR, FB, UB = (1, 2, 0, 1), (2, 0, 0, 1), (2, 0, 1, 0); CT, CM = M.m.CT, M.m.CM
def segnali(z, E, rit=0, costi=1):
    """Righe: minuto, verso, prezzo, costo, stop, obiettivo, tipo (0 rimbalzo, 1 rottura) + esito: r, uscita, peg, motivo."""
    O = []
    for f, k in (("rimbalzo", FB), ("rottura", FR)):
        X = E[f][M.maschera(E[f], k)].copy(); d = X[:, 1]
        if f == "rottura" and rit: X = X[X[:, 0] + rit < z.n]; d = X[:, 1]; X[:, 0] += rit; X[:, 2] = z.O[X[:, 0].astype(int)]
        u = np.where(X[:, 4] > 0, (X[:, 4] / X[:, 2] - 1) * d, 0)
        if f == "rimbalzo": S = (1 - X[:, 2] / (1 + d * .001) * (1 - d * .015) / X[:, 2]) * d; T = np.where((u >= .008) & (u <= .06), (X[:, 4] * (1 - d * .001) / X[:, 2] - 1) * d, .02)
        else: S = np.full(len(X), .025); T = u - .001; T = np.where((u <= 0) | (T < .007) | (T > .06), .02, T)
        x = np.ascontiguousarray(np.c_[X[:, 0], d, X[:, 2], X[:, 3], S, T]); o = np.zeros((len(x), 4)); M.qm.Z.esci(M.m.N(z.n), *(M.m.p(a) for a in (z.O, z.H, z.L, z.C, x)), len(x), M.W(0), M.W(0), M.W(.01), M.m.N(14400), M.m.p(o)); o[:, 0] -= (costi - 1) * (X[:, 3] + np.where(o[:, 3] == 2, CM, CT)); O.append(np.c_[x, np.full(len(x), f == "rottura"), o])
    O = np.concatenate(O); return O[np.lexsort((O[:, 6], O[:, 0]))]
def unica(z, S, gira=True, costi=1):
    """Una posizione alla volta. Motivo 5 = chiusa e girata."""
    F, lib = [], -1
    for s in S:
        e = s[0]
        if F and e < lib or F and e == lib and (F[-1][10] != 2 or F[-1][6] == s[6]):
            q = F[-1]
            if gira and s[6] == 1 and q[6] == 0 and q[1] != s[1] and q[0] < e < q[8]:
                a = slice(int(q[0]), int(e)); con = (z.L[a] if q[1] > 0 else z.H[a]); q[7] = (s[2] / q[2] - 1) * q[1] - q[3] - CT - (costi - 1) * (q[3] + CT) - (.0003 * (e - q[0]) / 1440 if q[1] > 0 else 0); q[9] = min(((con / q[2] - 1) * q[1]).min() - q[3], q[7]); q[8] = e; q[10] = 5; F.append(s.copy()); lib = s[8]
            continue
        F.append(s.copy()); lib = s[8]
    return np.array(F)
sola = lambda z, S, t: unica(z, S[S[:, 6] == t], False)
def conto(z, L, ris=.005, da=2018, a=2026, K=6e4):
    """Conto al minuto: L elenco di serie di operazioni (possono stare aperte insieme)."""
    P = np.concatenate(L); y = z.anno[P[:, 0].astype(int)]; P = P[(y >= da) & (y <= a)]; ev = sorted([(p[0], 1, i) for i, p in enumerate(P)] + [(p[8] + .5 if p[10] != 5 else p[8] - .5, 0, i) for i, p in enumerate(P)]); cap = K; ap = {}; pic = K; dd = 0; fin = []; t0 = None
    def segna(t1):
        nonlocal pic, dd
        if not ap or t1 <= t0: return
        w = slice(int(t0), int(t1)); v = np.full(w.stop - w.start, cap); b = v.copy()
        for i, q in ap.items(): p = P[i]; v += q * ((z.C[w] / p[2] - 1) * p[1] - p[3]); b += q * (np.maximum(((z.L[w] if p[1] > 0 else z.H[w]) / p[2] - 1) * p[1], -p[4]) - p[3])
        m = np.maximum.accumulate(np.r_[pic, v])[:-1]; dd = max(dd, (1 - b / m).max()); pic = max(pic, v.max())
    for t, c, i in ev:
        t1 = np.ceil(t); segna(t1); t0 = t1; p = P[i]
        if c: ap[i] = cap * min(1, ris / (p[4] + p[3] + CT))
        else: cap += ap.pop(i) * p[7]; pic = max(pic, cap); dd = max(dd, 1 - cap / pic)
        if not c: fin.append((int(p[0]), cap))
    r = P[:, 7]; R = r / (P[:, 4] + P[:, 3] + CT); return dict(n=len(P), vinte=round(100 * float((r > 0).mean()), 1), somma=round(100 * float(r.sum()), 1), fine=round(cap), calo=round(100 * dd, 1), R=round(float(R.mean()), 3))
def tt(z, F, a=2018, b=2025): e = F[:, 0].astype(int); k = (z.anno[e] >= a) & (z.anno[e] <= b); R = F[:, 7] / (F[:, 4] + F[:, 3] + CT); return float(M.h.tsett(R[k], z.sett[e[k] // 1440]))
def caso(s): S = segnali(G["z"], M.eventi(G["z"], s)); F = unica(G["z"], S); return tt(G["z"], F), conto(G["z"], [F], da=2018, a=2025)["fine"], conto(G["z"], [F], da=2025)["fine"]
G = {}; PE = ((2018, 2026), (2018, 2025), (2025, 2026), (2026, 2026))
if __name__ == "__main__":
    M.estendi(); z = G["z"] = M.h.Mon("BTC"); E = M.eventi(z); S = segnali(z, E); F = unica(z, S); Q = lambda L, **k: {f"{a}-{b}": conto(z, L, da=a, a=b, **k) for a, b in PE}; J = {"Dwell BTC (una posizione, gira)": Q([F]), "due conti separati": Q([sola(z, S, 0), sola(z, S, 1)]), "una posizione, senza giro": Q([unica(z, S, False)]), "Infraday da solo": Q([sola(z, S, 0)]), "rottura da sola": Q([sola(z, S, 1)]), "ritardo 15 min": Q([unica(z, segnali(z, E, 15))]), "costi doppi": Q([unica(z, segnali(z, E, 0, 2), True, 2)]), "ritardo 15 min e costi doppi": Q([unica(z, segnali(z, E, 15, 2), True, 2)]), "rischio 1%": Q([F], ris=.01)}
    J["anni"] = {A: {k: conto(z, L, da=A, a=A) for k, L in (("unica", [F]), ("separati", [sola(z, S, 0), sola(z, S, 1)]), ("infraday", [sola(z, S, 0)]))} for A in range(2018, 2027)}; k = z.anno[F[:, 0].astype(int)]; J["motivi 2018-26"] = {n: {m: int(((F[:, 6] == t) & (F[:, 10] == v)).sum()) for v, m in ((1, "stop"), (2, "obiettivo"), (4, "tempo"), (5, "girata"))} for t, n in enumerate(("rimbalzo", "rottura"))}; q = F[:, 10] == 5; J["girate"] = dict(n=int(q.sum()), media_chiusura=round(100 * float(F[q, 7].mean()), 2), media_rottura_dopo=round(100 * float(F[np.flatnonzero(q) + 1, 7].mean()), 2))
    X = np.load(M.Q / "cache/griglia.npz")["X"][1]; af = {}
    for j, A in enumerate(range(2022, 2027)): na = X[..., 24:33][..., :A - 2018].sum(-1) / (A - 2018); t = np.where((na >= 10) & (na <= 60), X[..., 19 + j], -9); c = np.unravel_index(t.argmax(), t.shape); af[A] = [M.nome(1, M.FIL[c[1]], M.USC[c[0]]), int(X[c][24 + A - 2018]), round(float(X[c][10 + A - 2018]), 2)]
    J["rottura scelta anno per anno"] = dict(anni=af, somma_R=round(sum(v[2] for v in af.values()), 2)); J["t"] = round(tt(z, F), 2)
    with Pool(4) as p: C = np.array(p.map(caso, range(60), chunksize=3))
    J["caso"] = dict(p_t=round((1 + int((C[:, 0] >= tt(z, F)).sum())) / 61, 3), p_conto=round((1 + int((C[:, 1] >= J["Dwell BTC (una posizione, gira)"]["2018-2025"]["fine"]).sum())) / 61, 3), mediana_1825=round(float(np.median(C[:, 1]))), mediana_2526=round(float(np.median(C[:, 2]))))
    np.save(M.Q / "cache/unica.npy", F); json.dump(J, open(M.Q / "unica.json", "w"), indent=1, ensure_ascii=False)
    for a, b in J.items(): print(a, *(f"{x} {y}" for x, y in b.items()) if isinstance(b, dict) else [b], sep="\n   ")
