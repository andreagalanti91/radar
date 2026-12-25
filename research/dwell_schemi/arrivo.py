import json, numpy as np, pandas as pd, h, pickle
z = h.Mon("BTC"); n = z.n // 15; H, L, C = z.H.reshape(-1, 15).max(1), z.L.reshape(-1, 15).min(1), z.C[14::15]; g = z.C[1439::1440]; r = np.diff(np.log(g)); vo = np.r_[np.full(30, np.nan), pd.Series(r).rolling(30).std().values[29:]]; vo = np.clip(vo, .008, .15)
i = np.arange(31 * 96, n - 288 - 1, 4); v = vo[i // 96 - 1]; an = (z.g0 + pd.to_timedelta(i * 15, unit="min")).year.values; X = np.r_[.1, .2, .3, .4, .5, .6, .8, 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4, 5, 6, 8]
roll = lambda a, w, f: getattr(pd.Series(a[::-1]).rolling(w), f)().values[::-1]; E = {}
for w in (96, 288): E[w] = (((roll(H, w, "max")[i + 1] / C[i]) - 1) / v, (1 - roll(L, w, "min")[i + 1] / C[i]) / v)
tab = lambda m: {w: [[float((E[w][s][m] >= x).mean()) for x in X] for s in (0, 1)] for w in E}
def pr(T, w, d, vv): return float(np.interp(abs(d) / vv, np.r_[0, X], np.r_[1, T[w][0 if d > 0 else 1]]))
if __name__ == "__main__":
    T = tab(an < 2024); t = pickle.load(open("cache/T.pkl", "rb"))["BTC"]; P = {96: [], 288: []}; O = {96: [], 288: []}
    import inspect, sys; sys.path.insert(0, "/tmp/claude-0/s/531790966300/scratchpad/wt"); from radar.dwell_vivi import _finestra; from radar.dwell_levels import LevelCfg; cfg = LevelCfg(); ms = int(z.g0.value // 10**6); k = np.c_[ms + np.arange(n) * 900000, H, L, C, np.diff(z.v[::15])]; g0 = int((pd.Timestamp("2024-01-01", tz="UTC") - z.g0.tz_localize("UTC") if z.g0.tz is None else pd.Timestamp("2024-01-01", tz="UTC") - z.g0).days)
    for q in range(g0, n // 96 - 4):
        for l in _finestra(k[(q - 11) * 96:q * 96], ms // 86400000 * 86400000 + q * 86400000, cfg):
            for o in (0, 32, 64):
                j = q * 96 + o; d = l / C[j - 1] - 1
                if .003 < abs(d) < .15:
                    for w in P: P[w].append(pr(T, w, d, vo[q - 1])); O[w].append(H[j:j + w].max() >= l if d > 0 else L[j:j + w].min() <= l)
    for w in P:
        p, o = np.array(P[w]), np.array(O[w], float); b = np.minimum((p * 10).astype(int), 9); R = [(k_, int((b == k_).sum()), round(p[b == k_].mean(), 3), round(o[b == k_].mean(), 3)) for k_ in range(10) if (b == k_).sum() > 30]; print(w // 4, "ore", len(p), "scarto medio", round(np.average([abs(x[2] - x[3]) for x in R], weights=[x[1] for x in R]), 3)); print(R)
    F = tab(an > 0); print(json.dumps(dict(x=X.tolist(), su24=[round(a, 3) for a in F[96][0]], giu24=[round(a, 3) for a in F[96][1]], su72=[round(a, 3) for a in F[288][0]], giu72=[round(a, 3) for a in F[288][1]])))
