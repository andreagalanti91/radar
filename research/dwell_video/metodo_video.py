"""Metodo del video su BTC (PREREG.md) -> esiti_video.json"""
import ctypes, itertools, json, subprocess, sys; from multiprocessing import Pool; from pathlib import Path
import numpy as np; Q = Path(__file__).resolve().parent; sys.path.insert(0, str(Q.parents[1]))
from radar.dwell_levels import LevelCfg, dwell_levels, griglia, n_fasce, picchi, centro, profili, profilo_usato
so = Path("/tmp") / "esci_v.so"; subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(Q / "esci_v.c")], check=True); E = ctypes.CDLL(str(so)); D = ctypes.POINTER(ctypes.c_double); P = lambda a: a.ctypes.data_as(D)
z = np.load(Q.parent / "dwell_2026/cache/BTCUSDT_1m.npz"); X = z["x"]; G0 = int(z["t0"]) // 1440; assert int(z["t0"]) % 1440 == 0
O, H, L, C = (np.ascontiguousarray(X[:, i]) for i in range(4)); V = X[:, 4]; n = len(O); Cf = C.copy(); i = np.maximum.accumulate(np.where(np.isnan(Cf), 0, np.arange(n))); Cf = Cf[i]
AN = (np.datetime64(0, "D") + G0 + np.arange(n // 1440 + 1)).astype("datetime64[Y]").astype(int) + 1970
def barre(m, h=H, l=L):
    k = n // m; a = h[:k * m].reshape(-1, m); b = l[:k * m].reshape(-1, m); ok = ~np.isnan(a).all(1); hi, lo = np.full(k, np.nan), np.full(k, np.nan); hi[ok], lo[ok] = np.nanmax(a[ok], 1), np.nanmin(b[ok], 1); return hi, lo
H15, L15 = barre(15); V15 = np.nansum(V[:n // 15 * 15].reshape(-1, 15), 1); H4, L4 = barre(240); b = griglia(.001)
SETT = 156
LUN = (G0 + 3) % 7; LUN1 = -LUN % 7; KB = int(np.log(1000) / b); NB = int(np.log(200000) / b) - KB; _S = []      # primo lunedì dei dati; griglia fissa 1.000-200.000 $
def somme():
    """Profili TPO e volumi cumulati per settimana intera (i giorni prima del primo lunedì non contano)."""
    if not _S:
        q = (n // 1440 - LUN1) // 7; T, W_ = np.zeros((q + 1, NB)), np.zeros((q + 1, NB))
        for w in range(q):
            s = slice((LUN1 + 7 * w) * 96, (LUN1 + 7 * w + 7) * 96); k = ~np.isnan(H15[s]); T[w + 1], W_[w + 1] = T[w], W_[w]
            if k.any(): kk, t, v = profili(L15[s][k], H15[s][k], V15[s][k], b); T[w + 1, kk - KB] += t; W_[w + 1, kk - KB] += v
        _S.append((T, W_))
    return _S[0]
def livelli(tipo, g):
    """Livelli validi nel giorno g (indice dall'inizio dei dati), solo candele chiuse prima."""
    if tipo == "10g": s = slice(max(0, (g - 10) * 96), g * 96); k = ~np.isnan(H15[s]); return dwell_levels(L15[s][k], H15[s][k], V15[s][k]) if k.sum() >= 864 else np.array([])
    if tipo == "anni":
        T, W_ = somme(); w = (g - LUN1) // 7; a0 = max(0, w - SETT)      # settimane intere chiuse prima del lunedì g
        if w - a0 < 8: return np.array([])
        t, v = T[w] - T[a0], W_[w] - W_[a0]; i = np.flatnonzero(t > 0); i = np.arange(i[0], i[-1] + 1); return centro(np.array(picchi(profilo_usato(t[i], v[i]), n_fasce(.01, b), n_fasce(.015, b), 30)) + i[0] + KB, b)
    s = slice(max(0, (g - 7 * SETT) * 6), g * 6); w = np.r_[H4[s], L4[s]]; w = np.log(w[~np.isnan(w)]) / b
    if len(w) < 600: return np.array([])
    k0 = int(w.min()); c = np.convolve(np.bincount((w - k0 + 3).astype(int), minlength=int(w.max()) - k0 + 7), np.ones(5), "same").astype(float); idx = picchi(c, n_fasce(.01, b), n_fasce(.015, b), 50); return centro(np.array(idx) + k0 - 3, b) if idx else np.array([])
def un(a):
    t, g = a; return livelli(t, g)
def calendario(pool, t):
    N = n // 1440 + 1; gg = list(range(N)) if t == "10g" else [g for g in range(N) if (g + LUN) % 7 == 0]; R = pool.map(un, [(t, g) for g in gg], 20); K = [np.array([])] * N
    for a, r in zip(gg, R):
        for g in range(a, a + 1 if t == "10g" else min(a + 7, N)): K[g] = r
    return K
def perni(hi, lo, w=3):
    """Alternanza di massimi e minimi: (barra, tipo, prezzo), noti alla chiusura della barra + w."""
    f = lambda a, s: np.array([j for j in range(w, len(a) - w) if s * a[j] == np.nanmax(s * a[j - w:j + w + 1]) and s * a[j] > s * a[j - 1]], int)
    A = [(j, 1, hi[j]) for j in f(hi, 1)] + [(j, -1, lo[j]) for j in f(lo, -1)]; return sorted(A)
def segnali(PE, K, m, seme=None):
    """Righe: minuto, verso, prezzo, stop, obiettivo a livello, segnale (0 tiene, 1 cede), distanza del perno opposto; ordinate nel tempo."""
    sp = None if seme is None else np.random.default_rng(seme); ult = {1: None, -1: None}; F = []
    for j, s, p in PE:
        a = ult[s]; op = ult[-s]; ult[s] = (j, p)
        if not a or not op or not a[0] < op[0] < j: continue
        t = (j + 4) * m; t1 = a[0] * m
        if t >= n or t1 < 1440 or np.isnan(O[t]): continue
        g = t // 1440; lv = K[g]
        if not len(lv): continue
        if sp is not None: lv = np.sort(lv * (1 + sp2(g, len(lv), seme)))
        d = -s; u = (a[1] / lv - 1) * d; ok = (u >= -.015) & (u <= .002) & ((Cf[t1 - 1440] / lv - 1) * d > 0)      # d = +1: minimi, il livello fa da appoggio
        if not ok.any(): continue
        tiene = (p - a[1]) * d > 0; v = d if tiene else -d; px = O[t]; st = a[1] * (1 - d * .001) if tiene else op[1] * (1 + d * .001); S = (1 - st / px) * v
        if not .004 <= S <= .04: continue
        q = (lv / px - 1) * v - .001; q = q[(q >= .008) & (q <= .06)]; F.append((t, v, px, S, q.min() if len(q) else 2 * S, 0 if tiene else 1, (op[1] / px - 1) * d))
    return np.array(sorted(F)).reshape(-1, 7)
def sp2(g, k, seme): r = np.random.default_rng([seme, g // 7]); return r.uniform(.005, .03, k) * r.choice([-1, 1], k)
def prova(F, seg, ob):
    A = F[F[:, 5] == seg]; x = np.ascontiguousarray(np.c_[A[:, :4], A[:, 4] if ob == 0 else 2 * A[:, 3]]); o = np.zeros((len(x), 3)); E.esci_v(ctypes.c_long(n), P(O), P(H), P(L), P(C), P(x), ctypes.c_long(len(x)), P(o)); R, lib = [], -1
    for i in range(len(x)):
        if x[i, 0] > lib: R.append((*x[i], *o[i])); lib = o[i, 1]
    return np.array(R).reshape(-1, 8)
def conto(R, da, a):
    y = AN[R[:, 0].astype(int) // 1440]; R = R[(y >= da) & (y <= a)]; c = pic = 6e4; dd = 0
    for r in R: c *= 1 + min(1, .005 / (r[3] + .0014)) * r[5]; pic = max(pic, c); dd = max(dd, 1 - c / pic)
    return dict(op=len(R), utile=round(100 * float((R[:, 5] > 0).mean()), 1) if len(R) else 0, conto=round(c), calo=round(100 * dd, 1), R=round(float((R[:, 5] / (R[:, 3] + .0014)).mean()), 3) if len(R) else 0)
LIV, SEG, BAR, OBI = ("10g", "anni", "ombre"), ("tiene", "cede"), (15, 60), ("livello", "2R")
def caso(a):
    l, s, m, o, seme = a; return conto(prova(segnali(PE[m], K[l], m, seme), s, o), 2018, 2026)["conto"]
if __name__ == "__main__":
    PE = {m: perni(*barre(m)) for m in BAR}
    somme()
    with Pool(3) as p: K = {t: calendario(p, t) for t in LIV}
    ES, tut = {}, {}
    for l, m in itertools.product(LIV, BAR):
        F = segnali(PE[m], K[l], m)
        for s, o in itertools.product(range(2), range(2)): R = prova(F, s, o); k = (l, s, m, o); tut[k] = R; ES["|".join((l, SEG[s], f"{m}m", OBI[o]))] = dict(dev=conto(R, 2018, 2023), pro=conto(R, 2024, 2026), tutto=conto(R, 2018, 2026), a26=conto(R, 2026, 2026))
        A = F[F[:, 5] == 0]; x = np.ascontiguousarray(np.c_[A[:, :4], A[:, 6]]); k2 = A[:, 6] > .001; x = np.ascontiguousarray(x[k2]); o = np.zeros((len(x), 3)); E.esci_v(ctypes.c_long(n), P(O), P(H), P(L), P(C), P(x), ctypes.c_long(len(x)), P(o)); ES[f"{l}|{m}m|risale prima di rompere"] = dict(casi=len(x), su100=round(100 * float((o[:, 2] == 2).mean()), 1), attese=round(100 * float((x[:, 3] / (x[:, 3] + x[:, 4])).mean()), 1))
    buone = [k for k in tut if (c := conto(tut[k], 2018, 2023))["op"] >= 100]; best = max(buone, key=lambda k: conto(tut[k], 2018, 2023)["conto"]); l, s, m, o = best
    with Pool(3) as p: N = p.map(caso, [(*best, i) for i in range(40)])
    vero = conto(tut[best], 2018, 2026)["conto"]; ES["scelta"] = dict(nome="|".join((l, SEG[s], f"{m}m", OBI[o])), caso_mediano=int(np.median(N)), batte=round(float(np.mean(vero > np.array(N))), 3), passa=bool(conto(tut[best], 2024, 2026)["conto"] > 6e4 and np.mean(vero > np.array(N)) >= .95))
    g = int(np.datetime64("2026-12-18").astype(int)) - G0; VID = [40066.5, 40699.9, 42168.4, 42904, 43381.1, 44274.8, 46361.8, 47220.9, 47825.6]; ES["linee"] = {t: {str(v): round(100 * float(np.abs(K[t][g] / v - 1).min()), 2) for v in VID} for t in LIV}; ES["livelli_18_12"] = {t: [round(float(x)) for x in K[t][g] if 39000 < x < 53000] for t in LIV}
    t = int(np.datetime64("2026-12-18T13:52").astype("datetime64[m]").astype(int)) - G0 * 1440; ES["dopo"] = dict(prezzo=C[t], min_prima=float(np.nanmin(L[t - 720:t])), min_dopo=float(np.nanmin(L[t:])), max_24h=float(np.nanmax(H[t:t + 1440])), max_dopo=float(np.nanmax(H[t:])))
    (Q / "esiti_video.json").write_text(json.dumps(ES, indent=1, ensure_ascii=False))
    for k, v in ES.items(): print(k, v)
