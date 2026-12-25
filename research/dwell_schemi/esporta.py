"""Modello finale per il tool: 10 alberi-modello su tutto l'archivio, in radar/voto_dwell.json (percorso come argomento)."""
import json, pickle, sys, numpy as np, h, lightgbm as lgb; from vivo import PA, esporta; from concurrent.futures import ProcessPoolExecutor
T = pickle.load(open("cache/T.pkl", "rb")); X, F, R, _, _ = h.passato(T, 2100)
def uno(s): b = lgb.train(PA | dict(seed=s), lgb.Dataset(np.c_[X, F], R), 200); return esporta(b), b.predict(np.c_[X[:50], F[:50]])
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: Z = list(ex.map(uno, range(10)))
    A = [dict(a, v=[float(f"{x:.5g}") for x in a["v"]]) for z in Z for a in z[0]]; prove = [dict(x=[float(v) for v in np.r_[X[i], F[i]]], voto=round(float(np.mean([z[1][i] for z in Z])), 4)) for i in range(0, 50, 10)]
    json.dump(dict(nota="research/dwell_schemi, 25/12/2026", tocchi=len(R), modelli=10, prove=prove, alberi=A), open(sys.argv[1], "w"), separators=(",", ":")); print(len(A), len(R))
