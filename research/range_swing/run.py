"""Fasi: python3 run.py ricerca | rumore | prova | anni  (PREREG.md)"""
import sys, itertools, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, rs
A, B, FINE = "2018-01-01", "2023-01-01", "2026-12-24"; TFS = list(rs.TF)
def tutto(D, da, a, ex):
    for tf in TFS:
        for r in range(6): D.livelli(tf, r)
    J = [(i, r) for i in range(4) for r in range(6)]
    R = np.zeros((4, 6) + rs.FORMA)
    for (i, r), o in zip(J, ex.map(lambda j: D.cerca(TFS[j[0]], j[1], da, a), J)): R[i, r] = o
    return R
def voti(R, anni, n0=60, n1=250):
    n, wr, eq, dd, ok = R[..., 0], R[..., 1], R[..., 2], R[..., 3], R[..., 5]
    mar = np.where(n >= 20, (np.maximum(eq, 1e-9) ** (1 / anni) - 1) / np.maximum(dd, .01), np.nan)
    V = []                                   # vicine: un solo parametro cambiato (asse per asse)
    for ax in range(mar.ndim):
        k = mar.shape[ax]; ordinato = ax in (0, 6)      # timeframe e uscita: tutte le altre voci; le altre assi pure
        for s in range(1, k): V.append(np.roll(mar, s, ax))
    med = np.nanmedian(np.stack(V), 0); amm = (n >= n0) & (n <= n1) & (wr >= .55) & (dd <= .15) & (ok >= np.ceil(.8 * anni)) & (eq > 1)
    return np.where(amm, (mar + med) / 2, -np.inf), mar, med, amm
def finaliste(v):
    F = []
    for i in range(4): F.append(np.unravel_index(np.argmax(v[i]), v[i].shape) and (i, *np.unravel_index(np.argmax(v[i]), v[i].shape)))
    for s in range(5): w = v[:, :, s]; j = np.unravel_index(np.argmax(w), w.shape); F.append((j[0], j[1], s, *j[2:]))
    return [tuple(int(x) for x in f) for f in dict.fromkeys(F) if np.isfinite(v[f])]
def riga(R, f): o = R[f]; return dict(regola=rs.nome(TFS[f[0]], f[1], f[2:]), op=int(o[0]), vinte=round(o[1] * 100, 1), fine=round(o[2] * 1e4), calo=round(o[3] * 100, 1), pf=round(o[4], 2), anni=int(o[5]))
def ricerca(D, ex):
    R = tutto(D, A, B, ex); v, mar, med, amm = voti(R, 5); print("combinazioni", v.size, "con >=20 op", int((R[..., 0] >= 20).sum()), "in utile fra queste", round(float((R[..., 2] > 1)[R[..., 0] >= 20].mean()), 3), "ammesse", int(amm.sum()))
    F = finaliste(v); json.dump(F, open("finaliste.json", "w"))
    print(pd.DataFrame([{**riga(R, f), "voto": round(float(v[f]), 2), "mar": round(float(mar[f]), 2), "vicine": round(float(med[f]), 2)} for f in F]).to_string())
    for nm, ax, lab in (("timeframe", 0, TFS), ("range", 1, rs.RANGE), ("ingresso", 2, rs.SETUP), ("filtro", 3, rs.FILTRO), ("uscita", 4, rs.USCITA), ("stop", 5, ["strutturale", "doppio"]), ("lato", 6, rs.LATO)):
        g = R[..., 0] >= 20; ax_ = tuple(k for k in range(7) if k != ax); print(nm, {l: (round(float((R[..., 2] > 1)[np.take(np.indices(g.shape)[ax], 0, 0) * 0 == 0][0]) if False else float(np.where(g, R[..., 2] > 1, 0).sum(ax_)[i] / max(1, g.sum(ax_)[i])), 2), int(np.where(amm, 1, 0).sum(ax_)[i])) for i, l in enumerate(lab)})
def mescola(d, seme):
    g = np.random.default_rng(seme); n = len(d) // 96 * 96; X = d.iloc[:n]; rif = np.r_[X.open.iloc[0], X.close.values[95:-1:96]]; ord_ = g.permutation(n // 96); out = {}
    rel = {k: X[k].values.reshape(-1, 96) / rif[:, None] for k in ("open", "high", "low", "close")}; base = X.open.iloc[0] * np.r_[1, np.cumprod(rel["close"][ord_, -1])[:-1]]
    for k in rel: out[k] = (rel[k][ord_] * base[:, None]).ravel()
    for k in ("q", "tbq"): out[k] = X[k].values.reshape(-1, 96)[ord_].ravel()
    return pd.DataFrame(out, index=X.index)
def rumore(d, ex):
    d = d[d.index < B]; res = []
    for s in range(20):
        v, *_ , amm = voti(tutto(rs.Dati(mescola(d, s)), A, B, ex), 5); res.append((float(v.max()), int(amm.sum())))
    v, *_, amm = voti(tutto(rs.Dati(d), A, B, ex), 5); m = np.array([x[0] for x in res]); k = np.array([x[1] for x in res])
    print("miglior voto vero", round(float(v.max()), 2), "| a caso:", np.sort(m).round(2).tolist(), "p", round((1 + (m >= v.max()).sum()) / 21, 3)); print("ammesse vere", int(amm.sum()), "| a caso", np.sort(k).tolist(), "p", round((1 + (k >= amm.sum()).sum()) / 21, 3))
def caso(D, t, f, a, n=2000, seme=0):
    import ctypes as ct
    g = np.random.default_rng(seme); fb, mb = rs.TF[TFS[f[0]]]; e1 = D.pos(a); h = f[4 - 0]; med = []
    yr = D.yr; anni = {y: np.arange(np.searchsorted(yr, y), min(e1 - 97, np.searchsorted(yr, y, "right")))[::fb] for y in np.unique(yr[t.e])}
    atr = t.sd.values * D.O[t.e] / 1.5; S = np.zeros(n)
    for e, l, sd, tp, at in zip(t.e.values, t.lato.values, t.sd.values, t.tp.values, atr):
        S += [LIBERO(e1, *map(rs.P, (D.O, D.H, D.L, D.C, D.cl, D.cs)), mb, int(x), int(l), ct.c_double(sd), ct.c_double(tp), fb, ct.c_double(at)) for x in g.choice(anni[yr[e]], n)]
    return S / len(t)
LIBERO = rs.LIB.libero
def holm(p):
    p = np.array(p); o = np.argsort(p); q = np.empty(len(p)); m = 0
    for k, i in enumerate(o): m = max(m, min(1, p[i] * (len(p) - k))); q[i] = m
    return q
def prova(D, E, ex):
    F = [tuple(f) for f in json.load(open("finaliste.json"))]; r = []; ps = []
    for i, f in enumerate(F):
        t = D.una(TFS[f[0]], f[1], f[2:], B, FINE); k = rs.conto(t); u = E.una(TFS[f[0]], f[1], f[2:], B, FINE); ke = rs.conto(u); t.to_csv(f"op_finalista_{i+1}.csv", index=False)
        pl = caso(D, t, f, FINE); p = (1 + (pl >= t.r.mean()).sum()) / (1 + len(pl)); ps.append(p); q = k["espos"] * t.r.values; y = pd.Series(1 + q).groupby(t.ingresso.dt.year.values).prod() - 1
        r.append(dict(n=i + 1, regola=rs.nome(TFS[f[0]], f[1], f[2:]), op=k["n"], vinte=round(k["wr"] * 100, 1), fine=round(k["fine"]), calo=round(k["dd"] * 100, 1), pf=round(k["pf"], 2), anni={int(a): round(b * 100, 1) for a, b in y.items()}, media=round(t.r.mean() * 100, 2), caso=round(pl.mean() * 100, 2), p=round(p, 4), eth_op=ke["n"], eth_vinte=round(ke["wr"] * 100, 1), eth_fine=round(ke["fine"]), eth_calo=round(ke["dd"] * 100, 1)))
    h = holm(ps)
    for x, q in zip(r, h):
        x["p_holm"] = round(float(q), 3); a = x["anni"]; x["PROMOSSA"] = bool(x["fine"] > 1e4 and x["vinte"] >= 50 and x["pf"] >= 1.2 and x["calo"] <= 15 and sum(v > 0 for v in a.values()) >= 3 and q < .05 and x["eth_fine"] > 1e4)
    d = pd.DataFrame(r); d.to_csv("prova.csv", index=False)
    for x in r: print(json.dumps(x, ensure_ascii=False))
def anni(D, ex):
    eq = 1e4; T = []
    for y in range(2020, 2027):
        v, *_ = voti(tutto(D, A, f"{y}-01-01", ex), y - 2018, 12 * (y - 2018), 50 * (y - 2018)); f = tuple(int(x) for x in np.unravel_index(np.argmax(v), v.shape))
        t = D.una(TFS[f[0]], f[1], f[2:], f"{y}-01-01", min(f"{y+1}-01-01", FINE)); k = rs.conto(t, cap=eq); print(y, rs.nome(TFS[f[0]], f[1], f[2:]), "| op", k["n"], "vinte", round(k["wr"] * 100), "anno %", round((k["fine"] / eq - 1) * 100, 1), "calo %", round(k["dd"] * 100, 1)); eq = k["fine"]; T.append(t)
    k = rs.conto(pd.concat(T)); print("totale 2020-26:", {a: (round(float(k[a]), 3)) for a in ("n", "wr", "fine", "dd", "pf")})
if __name__ == "__main__":
    fase = sys.argv[1]; d = rs.carica()
    with ThreadPoolExecutor(4) as ex:
        if fase == "ricerca": ricerca(rs.Dati(d[d.index < B]), ex)
        if fase == "rumore": rumore(d, ex)
        if fase == "prova": prova(rs.Dati(d), rs.Dati(rs.carica("ETHUSDT"), "ETHUSDT"), ex)
        if fase == "anni": anni(rs.Dati(d), ex)
