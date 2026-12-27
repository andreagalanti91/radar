"""La versione che va online, provata con il codice del sito (PREREG, aggiunta 4). Uso: online.py base | modelli | esito | esporta"""
import json, pickle, sys, time; from multiprocessing import Pool; import numpy as np; sys.path.insert(0, "/tmp/claude-0/s/531790966300/scratchpad/wt"); from radar import predittore as R, voto_dwell as VD
import pr as p, esegui as E, ogni_giorno as O; from separa import confronta
K = p.K; NUOVE = "ADA DOGE LINK BCH TRX AVAX".split(); SEI = list(R.MONETE)
def dati(a):
    t = pickle.load(open(K / ("T.pkl" if a in SEI else "TN.pkl"), "rb"))[a]; z = p.h.Mon(a); n = z.n // 15; ms = int(z.g0.value // 10**6); c = np.c_[ms + np.arange(n) * 900000, z.H.reshape(-1, 15).max(1), z.L.reshape(-1, 15).min(1), z.C[14::15], np.diff(z.v[::15]), np.diff(z.tk[::15])]; gg = z.C[1439::1440]; X = np.empty((len(t["R"]), 69))
    for i, x in enumerate(t["x"]):
        e = int(x[0]); q = e // 15; X[i] = VD.dati(c[max(0, q - 3100):q], gg[:e // 1440], x[2], int(x[1]), bool(x[6]), x[4], x[5])
        if e // 1440 < 200: X[i, 11] = 0
    return a, dict(X69=np.nan_to_num(X), A=t["A"], fine=t["fine"], R=t["R"], grado=t["grado"], l=t["x"][:, 2], y=t["y"], w=t["w"], x=t["x"], o=t["o"], per=t["per"], oc=t["oc"], perc=t["perc"], vecchi=t["X"])
def base():
    with Pool(4) as q: B = dict(q.imap_unordered(dati, SEI + NUOVE))
    B = {a: B[a] for a in SEI + NUOVE}; f = np.concatenate([B[a]["fine"] for a in SEI]); r = np.concatenate([B[a]["R"] for a in SEI]); o = np.argsort(f, kind="stable"); tu = (f[o], r[o])
    for a, t in B.items(): t["X"] = np.c_[t["X69"], R.memorie(t, tu, t["A"], t["grado"], t["l"])].astype(np.float16)
    pickle.dump(B, open(K / "TB.pkl", "wb")); j = [0, 2, 6, 9, 12, 13, 16, 17, 19]; t = B["BTC"]; print({a: len(t["R"]) for a, t in B.items()}, "| correlazione con i dati al minuto", [round(np.corrcoef(t["X69"][:, i], t["vecchi"][:, i])[0, 1], 3) for i in j])
def un(g):
    import lightgbm as lgb; tr = _D["six"] & (_D["fine"] < g * 1440); k = np.nonzero((_D["A"] >= g * 1440) & (_D["A"] < (g + R.ULTIMI) * 1440))[0]
    return k, lgb.train({**R.PAR, "seed": g % 9973}, lgb.Dataset(_D["X"][tr].astype(float), _D["R"][tr]), 200).predict(_D["X"][k].astype(float), num_threads=1) if len(k) else np.zeros(0)
def modelli():
    global _D
    B = pickle.load(open(K / "TB.pkl", "rb")); c = lambda n: np.concatenate([t[n] for t in B.values()]); da = np.cumsum([0] + [len(t["A"]) for t in B.values()]); _D = dict(X=c("X"), A=c("A"), fine=c("fine"), R=c("R"), six=np.arange(da[-1]) < da[6]); S = np.zeros((da[-1], 2)); t0 = time.time()
    with Pool(4) as q:
        for j, (k, y) in enumerate(q.imap_unordered(un, range(O.G0 - R.ULTIMI + 1, O.G1)[::-1], chunksize=4)):
            S[k, 0] += y; S[k, 1] += 1
            if j % 500 == 499: print(j + 1, round(time.time() - t0), "s", flush=True)
    v = np.where(S[:, 1] == R.ULTIMI, S[:, 0] / np.maximum(S[:, 1], 1), np.nan); pickle.dump({a: v[da[i]:da[i + 1]] for i, a in enumerate(B)}, open(K / "VB.pkl", "wb"))
def correggi(B, V, a, sei=SEI):
    """Correzione quotidiana: retta sulle sei seguite, scarto della moneta. Uguale a radar/predittore.correzione (test_online.py)."""
    c = lambda n: np.concatenate([(V[m] if n == "V" else B[m][n])[np.isfinite(V[m])] for m in sei]); x, y, t = c("V"), c("R"), c("fine"); o = np.argsort(t, kind="stable"); x, y, t = x[o], y[o], t[o]; s = [np.r_[0, np.cumsum(u)] for u in (np.ones(len(x)), x, y, x * x, x * y)]; b = B[a]; m = b["A"] // 1440 * 1440; j = np.searchsorted(t, m, "left"); n, sx, sy, xx, xy = (u[j] for u in s); f = np.isfinite(V[a]); q = np.argsort(b["fine"][f], kind="stable"); u, v, w = V[a][f][q], b["R"][f][q], b["fine"][f][q]; i = np.searchsorted(w, m, "left"); z = [np.r_[0, np.cumsum(g)][i] for g in (np.ones(len(u)), u, v)]
    with np.errstate(all="ignore"): B1 = np.maximum((n * xy - sx * sy) / (n * xx - sx * sx), 0); A1 = (sy - B1 * sx) / n; r = A1 + B1 * V[a] + (z[2] - A1 * z[0] - B1 * z[1]) / (z[0] + 200)
    return np.where(n >= 500, r, np.nan)
def esito():
    B = pickle.load(open(K / "TB.pkl", "rb")); V = pickle.load(open(K / "VB.pkl", "rb")); C = {a: correggi(B, V, a) for a in B}; pickle.dump(C, open(K / "CB.pkl", "wb")); f = lambda mo, g, a=2021, b=2026: confronta([B[m] for m in mo], [C[m] for m in mo], g, a, b); o = {"conferma forte": f(NUOVE, 2), "nuove medio": f(NUOVE, 1), "nuove debole": f(NUOVE, 0)}
    for n, mo in (("BTC", ["BTC"]), ("cinque seguite", SEI[1:])):
        for g, q in ((2, "forte"), (1, "medio"), (0, "debole")): o[f"{n} {q}"] = f(mo, g)
    o["BTC forte 21-23"], o["BTC forte 24-26"] = f(["BTC"], 2, 2021, 2023), f(["BTC"], 2, 2024, 2026); x = o["conferma forte"]; o["p_utile"], o["passa"] = E.pv(x["t_si"]), bool(E.pv(x["t_si"]) <= .05 and x["p"] <= .05); o["per moneta"] = {a: f([a], 2) for a in SEI + NUOVE}
    for n, v in o.items(): print(f"{n:18s} approvati {v['si']:5d} {100*v['g_si']:2.0f}% {v['R_si']:+.3f} (t {v['t_si']:+.1f}) | scartati {v['no']:5d} {100*v['g_no']:2.0f}% {v['R_no']:+.3f} | diff t {v['t']:+.2f} p {v['p']:.4f}" if isinstance(v, dict) and "si" in v else (n, {a: (y["si"], round(y["R_si"], 3), y["no"], round(y["R_no"], 3)) for a, y in v.items()} if isinstance(v, dict) else v))
    t = B["BTC"]; F = t["grado"] == 2; c = np.nan_to_num(C["BTC"], nan=-9); o["conti"] = {}
    for n, k in (("forti tutti", F), ("forti favorevoli", F & (c > 0)), ("forti contrari", F & (c <= 0)), ("medi favorevoli", (t["grado"] == 1) & (c > 0)), ("medi contrari", (t["grado"] == 1) & (c <= 0)), ("deboli favorevoli", (t["grado"] == 0) & (c > 0)), ("deboli contrari", (t["grado"] == 0) & (c <= 0))):
        u = p.opera(t, k); y = {ri: p.r.conto(dict(r=u["r"], per=u["per"], peg=u["peg"], R=u["R"], y=u["y"]), 2021, 2026, ri) for ri in (.005, .01)}; o["conti"][n] = dict(y[.005], fine1=y[.01]["fine"], dd1=y[.01]["dd"], long=int((u["d"][u["y"] >= 2021] > 0).sum()), anni={int(q): [int((u["y"] == q).sum()), int((u["R"][u["y"] == q] > 0).sum()), E.conto(u, q, q)["fine"] - 6e4] for q in range(2021, 2027)}); q = o["conti"][n]; print(f"{n:18s} n {q['n']:4d} v {100*q['vinte']:.0f}% {q['fine']:.0f}$ calo {100*q['dd']:.1f}% PF {q['pf']:.2f} R {q['R']:+.3f} | rischio 1%: {q['fine1']:.0f}$ calo {100*q['dd1']:.1f}% | long {q['long']} | {[round(v[2]) for v in q['anni'].values()]}")
    json.dump(o, open("online.json", "w"), indent=1, default=float)
if __name__ == "__main__": globals()[sys.argv[1]](); print("fine", sys.argv[1], flush=True)
