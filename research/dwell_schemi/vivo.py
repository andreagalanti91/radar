"""Il voto dal vivo (candele da 15 minuti, solo numpy) dà gli stessi risultati dello studio? Alberi anno per anno, tocchi forti BTC 2021-26. Poi esporta il modello finale."""
import json, pickle, sys, numpy as np, h, lightgbm as lgb; sys.path.insert(0, "/tmp/claude-0/s/531790966300/scratchpad/wt/radar"); import voto_dwell as VD
PA = dict(objective="l2", learning_rate=.03, num_leaves=8, min_data_in_leaf=200, feature_fraction=.5, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, verbose=-1, num_threads=1)
def esporta(b):
    A = []
    for t in b.dump_model()["tree_info"]:
        N, V = [], []
        def giu(n):
            if "leaf_value" in n: V.append(n["leaf_value"]); return -len(V)
            i = len(N); N.append(None); assert n.get("decision_type", "<=") == "<="; a = giu(n["left_child"]); N[i] = (n["split_feature"], n["threshold"], a, giu(n["right_child"])); return i
        giu(t["tree_structure"]); A.append(dict(d=[n[0] for n in N], s=[n[1] for n in N], a=[n[2] for n in N], b=[n[3] for n in N], v=[float(f"{x:.6g}") for x in V]))
    return A
arr = lambda A: [(np.array(a["d"]), np.array(a["s"], float), np.array(a["a"]), np.array(a["b"]), np.array(a["v"], float)) for a in A]
if __name__ == "__main__":
    T = pickle.load(open("cache/T.pkl", "rb")); V = pickle.load(open("cache/V.pkl", "rb"))["BTC"]; t = T["BTC"]; z = h.Mon("BTC"); n = z.n // 15; ms = int(z.g0.value // 10**6); c = np.c_[ms + np.arange(n) * 900000, z.H.reshape(-1, 15).max(1), z.L.reshape(-1, 15).min(1), z.C[14::15], np.diff(z.v[::15]), np.diff(z.tk[::15])]; gg = z.C[1439::1440]; f = np.nonzero(h.forte(t) & (t["y"] >= 2021))[0]; vv = np.full(len(t["y"]), np.nan); ve = vv.copy()
    for A in h.ANNI:
        X, F, R, _, _ = h.passato(T, A); b = lgb.train(PA | dict(seed=0), lgb.Dataset(np.c_[X, F], R), 200); m = arr(esporta(b)); i = f[t["y"][f] == A]; ve[i] = [VD.valuta(np.r_[t["X"][j], t["F"][j]], m) for j in i]
        for j in i: x = t["x"][j]; e = int(x[0]); q = e // 15; vv[j] = VD.valuta(VD.dati(c[q - 3100:q], gg[:e // 1440], x[2], int(x[1]), bool(x[6]), x[4], x[5]), m)
    print("alberi riscritti = LightGBM: scarto massimo", np.abs(ve[f] - V[f]).max()); print("voto a 15 minuti contro studio: correlazione", np.corrcoef(vv[f], V[f])[0, 1].round(3), "stesso segno", ((vv[f] > 0) == (V[f] > 0)).mean().round(3))
    for nn, w in (("studio", V), ("dal vivo", vv)): k = np.zeros(len(t["y"]), bool); k[f] = w[f] > 0; print(nn, int(k.sum()), t["R"][k].mean().round(3), {a: round(float(b), 3) for a, b in h.conto(t, k)[1].items()})
    X, F, R, _, _ = h.passato(T, 2100); A = esporta(lgb.train(PA | dict(seed=0), lgb.Dataset(np.c_[X, F], R), 200)); json.dump(dict(nota="research/dwell_schemi, 25/12/2026", tocchi=len(R), dati=h.CTX, alberi=A), open(VD.FILE, "w"), separators=(",", ":")); print("file", VD.FILE.stat().st_size, "tocchi", len(R))
