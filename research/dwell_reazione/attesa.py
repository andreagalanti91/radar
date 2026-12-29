"""Quanto dura l'attesa fra l'avviso (0,8% dal livello, tocco che sarebbe buono) e l'ingresso. BTC 2018 - 24/12/2026."""
import reg as R, numpy as np
R.avvia(); z = R._z; x = R.h.setup(z); e = x[:, 0].astype(int); d, l = x[:, 1], x[:, 2]; co = (z.C[e - 1] / z.C[e - 1441] - 1) * -d >= .03; k = (x[:, 6] > 0) & co; A = []
for i in np.flatnonzero(k):
    s = np.arange(e[i] - 1440, e[i]); p = l[i] * (1 + d[i] * .001); di = (z.C[s] / p - 1) * d[i]; ok = (di > 0) & (di <= .008) & ((p / z.C[s - 1440] - 1) * -d[i] >= .03); j = np.flatnonzero(ok); A.append(1440 - j[0] if len(j) else 0)
A = np.array(A); B = A[A > 0]; print("ingressi", len(A), "con avviso prima", round(np.mean(A > 0), 2), "minuti: mediana, 80, 90, 95%", np.percentile(B, [50, 80, 90, 95]))
