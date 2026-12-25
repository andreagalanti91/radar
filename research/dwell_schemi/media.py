"""Media di 10 modelli: dati al minuto e a 15 minuti, tutte e sei le monete."""
import pickle, sys, numpy as np, h, lightgbm as lgb; from vivo import PA, VD; from concurrent.futures import ProcessPoolExecutor
def righe15(a):
    z = h.Mon(a); t = T[a]; n = z.n // 15; ms = int(z.g0.value // 10**6); c = np.c_[ms + np.arange(n) * 900000, z.H.reshape(-1, 15).max(1), z.L.reshape(-1, 15).min(1), z.C[14::15], np.diff(z.v[::15]), np.diff(z.tk[::15])]; gg = z.C[1439::1440]; f = np.nonzero(h.forte(t) & (t["y"] >= 2021))[0]; return a, f, np.array([VD.dati(c[int(x[0]) // 15 - 3100:int(x[0]) // 15], gg[:int(x[0]) // 1440], x[2], int(x[1]), bool(x[6]), x[4], x[5]) for x in t["x"][f]])
def anno(k): A, se = k; X, F, R, _, _ = h.passato(T, A); b = lgb.train(PA | dict(seed=se), lgb.Dataset(np.c_[X, F], R), 200); return A, se, {a: (b.predict(np.c_[T[a]["X"][f], T[a]["F"][f]]) * (T[a]["y"][f] == A), b.predict(D[a][1]) * (T[a]["y"][f] == A)) for a, (f, _) in D.items()}
T = pickle.load(open("cache/T.pkl", "rb")); D = {}
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: D.update({a: (f, x) for a, f, x in ex.map(righe15, T)})
    pickle.dump(D, open("cache/D.pkl", "wb")); P = {a: np.zeros((2, 10, len(f))) for a, (f, _) in D.items()}
    with ProcessPoolExecutor(4) as ex:
        for A, se, o in ex.map(anno, [(A, s) for A in h.ANNI for s in range(10)]):
            for a, (u, w) in o.items(): P[a][0, se] += u; P[a][1, se] += w
    pickle.dump(P, open("cache/P.pkl", "wb"))
    for a, (f, _) in D.items():
        t = T[a]; M = P[a].mean(1); 
        for j, nn in enumerate(("al minuto", "15 minuti")): k = np.zeros(len(t["y"]), bool); k[f] = M[j] > 0; c = h.conto(t, k)[1]; n = np.zeros(len(t["y"]), bool); n[f] = M[j] <= 0; uni = [t["R"][f][P[a][j, s] > 0].mean() for s in range(10)]; print(f"{a} {nn}: confermati {k.sum()} {t['R'][k].mean():+.3f}R t {h.tsett(t['R'][k], t['w'][k]):+.1f} vinte {100*(t['o'][k,0]>0).mean():.0f}% | no {t['R'][n].mean():+.3f}R | conto {c['fine']:.0f} calo {100*c['dd']:.1f}% n {c['n']} PF {c['pf']:.2f} | anni {[round(h.conto(t, k, y, y)[1]['fine'] - 6e4) for y in h.ANNI]} | un modello solo: media {np.mean(uni):+.3f}R min {min(uni):+.3f}")
        print("   stesso segno", ((M[0] > 0) == (M[1] > 0)).mean().round(3))
