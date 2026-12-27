"""Il motore del sito (radar/predittore.py) rigioca giorni veri con candele scaricate dal vivo: stessi tocchi, gradi, esiti e dati dello studio? Uso: rigioca.py DAL AL [monete]"""
import pickle, sys, requests, numpy as np; from concurrent.futures import ThreadPoolExecutor; import online as L; R, K = L.R, L.K; G, M = R.G, R.M; S = requests.Session()
B = pickle.load(open(K / "TB.pkl", "rb")); g0, g1 = (int(np.datetime64(x, "D").astype(int)) for x in sys.argv[1:3]); tot = [0, 0, 0]
def una(a):
    st = {"g": [], "m": [], "aperti": []}; fatti = []; C = R.scarica(S.get, a, "15m", (g0 - 72) * G, (g1 + 1) * G)[:, [0, 2, 3, 4, 5, 6]]; D = R.scarica(S.get, a, "1d", (g0 - 262) * G, (g1 + 1) * G); Mi = R.scarica(S.get, a, "1m", g0 * G - 1441 * M, (g1 + 1) * G)
    for g in range(g0, g1 + 1):
        da, al = g * G - 1441 * M, (g + 1) * G; k = Mi[(Mi[:, 0] >= da) & (Mi[:, 0] < al)]; n = R.giornata(st, R.continui(k, da, al), C[(C[:, 0] >= (g - 71) * G) & (C[:, 0] < al)], D[(D[:, 0] < g * G) & (D[:, 0] >= (g - 260) * G), 4], g); fatti += n; st["aperti"] = [x for x in st["aperti"] if x["r"] is None]
    return a, fatti
with ThreadPoolExecutor(3) as q: F = dict(q.map(una, sys.argv[3:] or R.MONETE))
for a, f in F.items():
    t = B[a]; k = np.nonzero((t["A"] >= (g0 + 1) * 1440) & (t["A"] < (g1 + 1) * 1440))[0]; s = {(int(t["A"][i]), round(float(t["l"][i] / t["l"][i] * t["l"][i]), 6)): i for i in k}; v = {int(x["t"] // M): x for x in f if x["t"] >= (g0 + 1) * G}; ug = es = gr = 0; dx = []
    for i in k:
        x = v.get(int(t["A"][i]))
        if x is None or abs(x["l"] / t["l"][i] - 1) > 1e-6 or x["d"] != t["x"][i, 1]: continue
        ug += 1; gr += x["grado"] == t["grado"][i]; es += x["r"] is None and t["fine"][i] >= (g1 + 1) * 1440 or x["r"] is not None and abs(R.esito(x) - t["R"][i]) < 1e-3; dx.append(np.abs(np.array(x["x"]) - t["X69"][i]))
    d = np.array(dx); print(f"{a}: studio {len(k)}, sito {len(v)}, uguali {ug}, grado {gr}, esito {es}, scarto massimo sui dati {np.nanmax(d) if len(d) else 0:.4f} (dato {int(np.nanmax(d, 0).argmax()) if len(d) else -1})"); tot = [tot[0] + len(k), tot[1] + ug, tot[2] + es]
print("totale", tot)
