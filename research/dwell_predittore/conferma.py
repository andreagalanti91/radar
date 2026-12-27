"""Conferma del filtro su sei monete mai viste dal modello (PREREG, aggiunta 3). Uso: conferma.py dati | modelli | esito"""
import json, pickle, sys, time; from multiprocessing import Pool; import numpy as np, pr as p, esegui as E, ogni_giorno as O; from separa import confronta
NUOVE = "ADA DOGE LINK BCH TRX AVAX".split(); K = p.K
if __name__ == "__main__":
    if sys.argv[1] == "dati": T = p.archivio(monete=NUOVE); pickle.dump(T, open(K / "TN.pkl", "wb")); print({a: len(t["R"]) for a, t in T.items()})
    if sys.argv[1] == "modelli":
        T = pickle.load(open(K / "T.pkl", "rb")); N = pickle.load(open(K / "TN.pkl", "rb")); D = O.prepara(T | N); D["A"] = D["A"].copy(); n6 = D["da"][len(T)]
        for c in ("fine", "finec"): D[c] = np.r_[D[c][:n6], np.full(len(D["A"]) - n6, 1 << 60)]                          # le monete nuove non entrano mai nell'addestramento
        O._D = D; n = len(D["A"]); S = np.zeros((n, 2)); t0 = time.time()
        with Pool(4) as q:
            for j, (_, k, y) in enumerate(q.imap_unordered(O.un_giorno, [(g, 1) for g in range(O.G0 - O.ULT + 1, O.G1)[::-1]], chunksize=4)):
                S[k, 0] += y; S[k, 1] += 1
                if j % 500 == 499: print(j + 1, round(time.time() - t0), "s", flush=True)
        v = np.where(S[:, 1] == O.ULT, S[:, 0] / np.maximum(S[:, 1], 1), np.nan); pickle.dump({a: v[D["da"][i]:D["da"][i + 1]] for i, a in enumerate(T | N)}, open(K / "VN.pkl", "wb"))
    if sys.argv[1] == "esito":
        T = pickle.load(open(K / "T.pkl", "rb")) | pickle.load(open(K / "TN.pkl", "rb")); V = pickle.load(open(K / "VN.pkl", "rb")); VG = pickle.load(open(K / "VG.pkl", "rb"))["tutto"]; print("stesse previsioni di prima sulle sei monete vecchie:", {a: float(np.nanmax(np.abs(V[a] - VG[a]))) for a in VG}); c = O.correggi(T, V); f = lambda mo, g: confronta([T[a] for a in mo], [c[a] for a in mo], g); o = dict(forte=f(NUOVE, 2), medio=f(NUOVE, 1), debole=f(NUOVE, 0), per_moneta={a: f([a], 2) for a in NUOVE}); o["p_utile"] = E.pv(o["forte"]["t_si"]); o["passa"] = bool(o["p_utile"] <= .05 and o["forte"]["p"] <= .05); json.dump(o, open("conferma.json", "w"), indent=1, default=float)
        for n, x in o.items(): print(n, x if not isinstance(x, dict) else {a: (round(float(b), 4) if not isinstance(b, dict) else (b["si"], round(b["R_si"], 3), b["no"], round(b["R_no"], 3))) for a, b in x.items()})
    print("fine", sys.argv[1], flush=True)
