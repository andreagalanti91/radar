"""Archivio, modelli e stato da pubblicare: si parte dall'8/12/2026 e si rigiocano i giorni veri con il giro del sito fino a oggi. Uso: esporta.py CARTELLA_DATI"""
import gzip, json, pickle, sys, time, requests, numpy as np; from pathlib import Path; import online as L; R, K = L.R, L.K; G, M = R.G, R.M; S = requests.Session()
g0 = int(np.datetime64("2026-12-08", "D").astype(int)); B, V, C = (pickle.load(open(K / f, "rb")) for f in ("TB.pkl", "VB.pkl", "CB.pkl")); cart = Path(sys.argv[1]) / R.DIR; cart.mkdir(parents=True, exist_ok=True)
c = lambda f: np.concatenate([f(a)[B[a]["fine"] < g0 * 1440] for a in L.SEI]); D = dict(X=c(lambda a: B[a]["X"]), A=c(lambda a: B[a]["A"]).astype(np.int32), fine=c(lambda a: B[a]["fine"]).astype(np.int32), R=c(lambda a: B[a]["R"]).astype(np.float32), V=c(lambda a: V[a]).astype(np.float32), mon=c(lambda a: np.full(len(B[a]["R"]), L.SEI.index(a))).astype(np.int8), grado=c(lambda a: B[a]["grado"]).astype(np.int8), l=c(lambda a: B[a]["l"]).astype(np.float32)); np.savez_compressed(R.BASE, **D); print("archivio", len(D["R"]), "tocchi", round(R.BASE.stat().st_size / 1e6, 1), "MB", flush=True)
mo = {}
for a in L.SEI:
    st = {"g": [], "m": [], "aperti": []}; da = (g0 - 14) * G; Q = R.scarica(S.get, a, "15m", (g0 - 86) * G, g0 * G)[:, [0, 2, 3, 4, 5, 6]]; Dd = R.scarica(S.get, a, "1d", (g0 - 275) * G, g0 * G); Mi = R.scarica(S.get, a, "1m", da - 1441 * M, g0 * G)
    for g in range(g0 - 14, g0):
        x, y = g * G - 1441 * M, (g + 1) * G; k = Mi[(Mi[:, 0] >= x) & (Mi[:, 0] < y)]; R.giornata(st, R.continui(k, x, y), Q[(Q[:, 0] >= (g - 71) * G) & (Q[:, 0] < y)], Dd[(Dd[:, 0] < g * G) & (Dd[:, 0] >= (g - 260) * G), 4], g); st["aperti"] = [x for x in st["aperti"] if x["r"] is None]
    t = B[a]
    for x in st["aperti"]: i = int(np.nonzero((t["A"] == x["t"] // M) & (np.abs(t["l"] / x["l"] - 1) < 1e-6))[0][0]); x["x"] = [float(f"{u:.5g}") for u in t["X"][i]]; x["V"], x["C"] = float(V[a][i]), float(C[a][i])
    mo[a] = st
for g in range(g0 - 7, g0 + 1): k = D["fine"] < g * 1440; R._scrivi(cart / f"modello-{R._giorno(g)}.json.gz", gzip.compress(json.dumps({"giorno": R._giorno(g), "tocchi": int(k.sum()), "alberi": R.addestra(D["X"][k], D["R"][k], g % 9973)}, separators=(",", ":")).encode(), 9, mtime=0))
f = cart / "tocchi.jsonl"; f.write_text(""); R._scrivi(cart / "stato.json", json.dumps({"giorno": g0, "tocchi": len(D["R"]), "monete": mo}).encode()); ora = int(time.time() * 1000)
while R.serve(cart, ora): R.giro(sys.argv[1], ora, S.get)
