"""Esecuzione unica della storia del diario dei range (PREREG-DIARIO.md). Prima: g.py, uni.py (dal 01/01/2024), ore.py nella cartella corrente."""
import json, pickle, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from radar import diario_range as D, mercati as M
H, U = pickle.load(open("h1.pkl", "rb")), pickle.load(open("uni.pkl", "rb")); LUN = np.array(sorted(U)); DA, A = (int(pd.Timestamp(x).value // 10**6) for x in ("2024-01-01", "2027-01-01"))


def una(a):
    h = H[a]; h = h[h[:, 0] < A]
    def conta(t): k = int(np.searchsorted(LUN, t // M.G, "right")) - 1; return k >= 0 and a in U[LUN[k]] and DA <= t
    E, _ = D.scorri(a, h, DA, None, M.range_, conta)
    for e in E: D.completa(e, h)
    return E


def prova(E, f):
    """Media per giorno; p a una coda a blocchi di 28 giorni."""
    g = {}
    for e in E:
        x = f(e)
        if x is not None: g.setdefault(e["t"] // M.G, []).append(x)
    k = sorted(g); v = np.array([np.mean(g[i]) for i in k]); y = np.array([pd.Timestamp(i, unit="D").year for i in k]); n = len(v); R = np.random.default_rng(2012027)
    i = (R.integers(0, n, (10000, -(-n // 28)))[:, :, None] + np.arange(28)).reshape(10000, -1)[:, :n] % n
    return {"giorni": n, "m": float(v.mean()), "p": float((1 + (v[i].mean(1) <= 0).sum()) / 10001), **{str(a): float(v[y == a].mean()) for a in (2024, 2025, 2026)}}


if __name__ == "__main__":
    t = time.time()
    with ProcessPoolExecutor(4) as ex: E = [e for L in ex.map(una, sorted(H), chunksize=2) for e in L]
    C = [e for e in E if e["conta"]]; anno = lambda e: pd.Timestamp(e["t"], unit="ms").year; print(len(E), "eventi,", len(C), "contati,", round(time.time() - t), "s")
    P = {"uscita 1 g": prova(C, lambda e: None if e["x1"] is None else e["x1"] - D.COSTI), "uscita 7 g": prova(C, lambda e: None if e["x7"] is None else e["x7"] - D.COSTI), "rientro": prova(C, lambda e: e["r"] and e["r"]["x"])}
    mx = 0
    for j, k in enumerate(sorted(P, key=lambda k: P[k]["p"])): mx = max(mx, min(1, P[k]["p"] * (3 - j))); P[k]["holm"] = mx
    for k, x in P.items(): a = [x[str(y)] > 0 for y in (2024, 2025, 2026)]; x["esito"] = "utile" if x["holm"] < .05 and all(a) else "ipotesi" if all(a) else "non aiuta"; print(k, json.dumps(x))
    S = {"prove": P, "tutti": D.conto(C), "sopra": D.conto([e for e in C if e["v"] == "sopra"]), "sotto": D.conto([e for e in C if e["v"] == "sotto"])}
    for y in (2024, 2025, 2026):
        S[str(y)] = D.conto([e for e in C if anno(e) == y]); B = [e["r"] for e in C if e["a"] == "BTC" and anno(e) == y and e["r"] and e["r"]["es"]]; c = 60000 * np.cumprod([1, *(1 + r["x"] for r in B)])
        S[f"BTC {y}"] = {"operazioni": len(B), "in_utile": sum(r["x"] > 0 for r in B), "conto": round(float(c[-1])), "calo": round(float((1 - c / np.maximum.accumulate(c)).max() * 100), 1)}
    for k, x in S.items():
        if k != "prove": print(k, json.dumps(x))
    rr = [e["r"]["R"] for e in C if e["r"] and e["r"]["R"] is not None]; print("R medio", np.mean(rr), "mediano", np.median(rr)); pickle.dump(E, open("eventi.pkl", "wb"))
    Path("storia.json").write_text(json.dumps({"dal": "2024-01-01", "al": "2026-12-31", **{k: S[k] for k in ("tutti", "sopra", "sotto", "2024", "2025", "2026")}}))
