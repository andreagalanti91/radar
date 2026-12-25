"""Il passato del livello (volte respinto e rotto nei 60 giorni prima) dice come andrà il prossimo tocco? BTC al minuto, 2018-2026."""
import sys, numpy as np, h, m
sys.path.append("/tmp/claude-0/s/531790966300/scratchpad/wt"); from radar.dwell_vivi import tocchi
B = m.Min("BTC"); Q = 900_000; k = len(B.H) // 15; c = np.c_[np.arange(k) * Q, B.H[:k * 15].reshape(-1, 15).max(1), B.L[:k * 15].reshape(-1, 15).min(1), B.C[14:k * 15:15], np.zeros(k)].astype(float)
for f in (0, 1):
    E = B.eventi(0, f); w = B.esiti(E, 1, 0)[:, 3]; R = []
    for i in np.nonzero((B.anno[E["e"]] >= 2018) & np.isin(w, (1, 2)))[0]:
        b = int(E["e"][i]) // 15; x = c[max(0, b - 60 * 96):b]; liv = E["p"][i] / (1 + E["s"][i] * .001); t = tocchi(x, liv, 0); R.append((t["respinti"], t["rotti"], w[i] == 2, B.anno[E["e"][i]]))
    R = np.array(R, float); n = R[:, 0] + R[:, 1]; q = R[:, 0] / np.maximum(n, 1); print(m.FON[f], len(R), f"respinge {R[:,2].mean()*100:.1f}%")
    for no, M in (("mai provato", n == 0), ("1-3 prove", (n > 0) & (n < 4)), ("4+ prove, respinto <45%", (n >= 4) & (q < .45)), ("4+ prove, 45-60%", (n >= 4) & (q >= .45) & (q < .6)), ("4+ prove, respinto ≥60%", (n >= 4) & (q >= .6))): print(f"   {no:26s} {M.sum():5d}  respinge {R[M,2].mean()*100:5.1f}%   2018-22 {R[M&(R[:,3]<2023),2].mean()*100:5.1f}   2023-26 {R[M&(R[:,3]>=2023),2].mean()*100:5.1f}")
