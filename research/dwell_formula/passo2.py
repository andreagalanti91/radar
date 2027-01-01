"""Passo 2 del PREREG: i livelli della formula (ombre*tempo, 1D, 3 anni) contro quelli a 10 giorni del sito, sulle stesse regole. Serie a caso = spostamento settimanale ±1-4% di dwell_scala (motore già esistente; il PREREG diceva ±0,5-3%)."""
import sys, json, time; from multiprocessing import Pool; from pathlib import Path; Q = Path(__file__).resolve().parent; sys.path[:0] = [str(Q.parent / "dwell_2026"), str(Q.parent / "dwell_reazione"), str(Q)]
import numpy as np, motore as M, unica as U, reg as G, formula as F
Z = {}; AM = .1625
def giornalieri(z, quanti=16, g0=1095, salta=0):
    n = z.n // 1440; f = lambda a: a[:n * 1440].reshape(n, 1440); V = np.c_[f(z.O)[:, 0], f(z.H).max(1), f(z.L).min(1), f(z.C)[:, -1]]; V = V[:n]; L = []
    for g in range(z.D.ng):
        x = V[max(0, g - g0):max(0, g - salta)]; x = x[np.isfinite(x).all(1)]
        if len(x) < 120: L.append(np.zeros(0)); continue
        c = V[g - 1, 3]; lo, hi = c * np.exp(-AM), c * np.exp(AM); p, S = F.punteggi(x, lo, hi); L.append(F.livelli(p, S["ombre*tempo"], lo, hi, quanti))
    return L
def prova(a):
    tipo, seme = a; z = Z["z"]; z.D.liv = Z[tipo]; z.D.lista = {}; E = M.eventi(z, seme); S = U.segnali(z, E); A, B = U.sola(z, S, 0), U.sola(z, S, 1); o = {}
    for n, l in (("infraday", [A]), ("rottura", [B]), ("insieme", [A, B])): o[n] = {f"{a}-{b}": U.conto(z, l, da=a, a=b) for a, b in ((2018, 2026), (2018, 2025), (2026, 2026), *(((y, y) for y in range(2018, 2026)) if seme is None else ()))}
    x = M.h.setup(z, seme); x = x[(x[:, 0] + 1440 <= z.n) & (x[:, 6] > 0)]; r = G.reazione(z, x); e = x[:, 0].astype(int); co = (z.C[e - 1] / z.C[e - 1441] - 1) * -x[:, 1] >= .03; y = z.anno[e]
    o["tocchi"] = {n: [int(k.sum()), float(r[k, 1].mean())] for n, k in (("tutti", y > 0), ("forti", co), ("tutti 2026", y == 2026), ("forti 2026", co & (y == 2026)))}; return a, o
if __name__ == "__main__":
    t = time.time(); M.estendi(); z = Z["z"] = M.h.Mon("BTC"); Z["oggi"] = z.D.liv; Z["formula"] = giornalieri(z, 16, 1500, 90) if "memoria" in sys.argv else giornalieri(z); print("livelli al giorno", np.mean([len(x) for x in Z["formula"]]).round(1), "oggi", np.mean([len(x) for x in Z["oggi"]]).round(1), "sec", round(time.time() - t)); print("ultimo giorno", Z["formula"][-1].round(0).tolist())
    with Pool(4) as p: R = dict(p.imap_unordered(prova, [("oggi", None), ("formula", None)] + [("formula", s) for s in range(1, 41)]))
    J = {}
    for n in ("oggi", "formula"):
        V = R[n, None]; J[n] = V
        for k in ("infraday", "rottura", "insieme"):
            for b in ("2018-2026", "2018-2025", "2026-2026"): v = V[k][b]; print(f"{n:8} {k:9} {b} n {v['n']:4} utile {v['vinte']:5}% conto {v['fine']:7} calo {v['calo']}%" + (f"  a caso media {np.mean([R['formula', s][k][b]['fine'] for s in range(1, 41)]):.0f}, batte {100 * np.mean([R['formula', s][k][b]['fine'] < v['fine'] for s in range(1, 41)]):.0f}%" if n == "formula" else ""))
            if n == "formula": print("   anni", {y: V[k][f"{y}-{y}"]["fine"] for y in range(2018, 2026)})
        print(n, "tocchi", {k: [v[0], round(100 * v[1], 1)] + ([round(100 * np.mean([R['formula', s]['tocchi'][k][1] for s in range(1, 41)]), 1), float(np.mean([R['formula', s]['tocchi'][k][1] < v[1] for s in range(1, 41)]))] if n == "formula" else []) for k, v in V["tocchi"].items()})
    J["a caso"] = [R["formula", s] for s in range(1, 41)]; json.dump(J, open(Q / ("passo2_memoria.json" if "memoria" in sys.argv else "passo2.json"), "w")); print("sec", round(time.time() - t))
