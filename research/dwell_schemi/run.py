"""Prova onesta 2021-26 dei cinque metodi e descrittivi dell'archivio."""
import json, pickle, sys, time, numpy as np, h, s, q; from concurrent.futures import ProcessPoolExecutor
def uno(a): return a, h.archivio(h.Mon(a), scala=a == "BTC")
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: T = dict(ex.map(uno, q.MON))
    pickle.dump(T, open("cache/T.pkl", "wb")); t = T["BTC"]; print({a: len(x["y"]) for a, x in T.items()}, flush=True); t0 = time.time(); S, V, note = h.impara(T); print("secondi", round(time.time() - t0)); pickle.dump((S, V, note), open("cache/S.pkl", "wb"))
    r = lambda c: f"{c['fine']:7.0f} calo {c['dd']*100:4.1f}% n {c['n']:4d} vinte {c['vinte']*100:3.0f}% PF {c['pf']:.2f}"
    for n, k in [("tutti i tocchi", t["y"] > 0), ("forte", h.forte(t))] + list(zip(h.NOMI, S.T)): f, c = h.conto(t, k); u = [round(h.conto(t, k, y, y)[1]["fine"] - 6e4) for y in h.ANNI]; print(f"{n:18s} {r(c)} | 2021-23 {h.conto(t, k, 2021, 2023)[1]['fine']:.0f} 2024-26 {h.conto(t, k, 2024, 2026)[1]['fine']:.0f} | anni {u}")
    for A, n in note.items(): print(A, "famiglie", n["famiglie"], "regole", len(n["regole"]))
