"""Fotografia di adesso: i 100 momenti passati piu' simili (BTC ed ETH) e che cosa e' successo dopo. Uso: adesso.py [ingresso short]"""
import sys, time, json, numpy as np, requests, s
def vivi(t0, x):
    """Allunga i minuti in archivio con quelli di oggi (Binance spot)."""
    t = (t0 + len(x)) * 60000; R = []
    while True:
        k = requests.get("https://data-api.binance.vision/api/v3/klines", params=dict(symbol="BTCUSDT", interval="1m", startTime=t, limit=1000), timeout=10).json(); R += k
        if len(k) < 1000: break
        t = k[-1][0] + 60000
    a = np.array([[float(k[i]) for i in (1, 2, 3, 4, 7)] for k in R]   # volume in dollari, come l'archivio
                 ); assert (np.diff([k[0] for k in R]) == 60000).all(); return np.concatenate([x, a[:-1]]), a[-1, 3]
if __name__ == "__main__":
    A = s.Archivio(); t0, x = A.t0[0], A.x[0]; print("scarto di volume archivio", x[-3000:, 4].mean()); y, px = vivi(t0, x); print("volume di oggi", y[len(x):, 4].mean(), "minuti aggiunti", len(y) - len(x)); e = np.array([len(y)]); y = np.r_[y, [[px] * 4 + [0]]]
    f = s.foto(t0, y, e); print("prezzo", px); [print(f"  {n:18s} {v:+.2f}") for n, v in zip(s.NOMI, f[0])]
    ING = float(sys.argv[1]) if len(sys.argv) > 1 else 50600.; P = s.norma(A.X, A.X); q = s.norma(f, A.X); g = 10
    ch = A.t + g * 1440; I = s.simili(q, [t0 + e[0]], P, A.t, ch, A.m)[0]; print("simili: BTC", (A.m[I] == 0).sum(), "ETH", (A.m[I] == 1).sum(), "| anni", dict(zip(*np.unique(A.anno[I], return_counts=True)))); tutti = A.t + g * 1440 < A.t0[0] + len(x)
    def quota(giu, su):
        r = np.concatenate([s.primo(A.x[j], A.e[j], giu, su, g) for j in (0, 1)]); return [np.mean(r[I] == 1), np.mean(r[I] == 2), np.mean(r[tutti] == 1), np.mean(r[tutti] == 2), np.mean(r[tutti & (A.m == 0)] == 1)]
    print(f"entro {g} giorni, da {px:.0f}: chi arriva prima? (simili | tutti i momenti)"); out = []
    for b in (48200, 47860, 46362, 45078, 43311):
        for a in (ING, 51379):
            z = quota(1 - b / px, a / px - 1); print(f"  giù {b} ({(b/px-1)*100:+.1f}%) prima di {a:.0f} ({(a/px-1)*100:+.1f}%): simili {z[0]*100:.0f}% contro {z[1]*100:.0f}% | sempre {z[2]*100:.0f}% contro {z[3]*100:.0f}%"); out.append((b, a, *map(float, z)))
    SE = []
    for no in s.SET:
        R, c2 = A.esiti(no); I2 = s.simili(q, [t0 + e[0]], P, A.t, c2, A.m)[0]
        for r, n in zip(R, ("long", "short")): v = r[I2, 0]; SE.append([no, n, float(v.mean()), float(v.mean() / v.std() * 10), float(np.mean(r[I2, 2] == 2)), float(np.mean(r[I2, 2] == 1))]); print(f"  setup {no:6s} {n:5s} media {v.mean()*100:+.2f}% (t {v.mean()/v.std()*10:+.1f}) obiettivo {np.mean(r[I2,2]==2)*100:.0f}% stop {np.mean(r[I2,2]==1)*100:.0f}% | sempre media {r[:,0].mean()*100:+.2f}%")
    d = {}
    for h in (1, 3, 7): r = np.array([A.x[A.m[i]][min(A.e[A.m[i]][i - (len(A.e[0]) if A.m[i] else 0)] + h * 1440, len(A.x[A.m[i]]) - 1), 3] / A.x[A.m[i]][A.e[A.m[i]][i - (len(A.e[0]) if A.m[i] else 0)], 0] - 1 for i in I]); print(f"  dopo {h} giorni: mediana {np.median(r)*100:+.1f}% scende {np.mean(r<0)*100:.0f}% metà dei casi fra {np.percentile(r,25)*100:+.1f}% e {np.percentile(r,75)*100:+.1f}%")
    json.dump(dict(prezzo=float(px), ora=int(time.time()), righe=out, setup=SE), open(s.Q / "cache/adesso.json", "w"))
