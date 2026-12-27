"""Il registro online (radar/dwell_oi.py) rigiocato sul passato deve dare gli stessi tocchi, dati ed esiti dello studio. Uso: confronto_registro.py CARTELLA_DEL_SITO ANNO"""
import sys; import numpy as np, pandas as pd, pos as P, esegui as E; r = P.r
sys.path.insert(0, sys.argv[1]); from radar import dwell_oi as D
a = int(sys.argv[2]); z = E.mon("BTC"); F = r.forti(z); S, T, ok, per = r.piano(F, "1,5%", "a"); O = r.esiti(z, F, S, T); c = P.condizioni(z, F)[:, 0]; b0 = int(z.g0.value // 1_000_000); k = np.nonzero(z.anno[F["e"]] == a)[0]
g0, g1 = (int((pd.Timestamp(f"{y}-01-01", tz=z.g0.tz) - z.g0).days) for y in (a, a + 1)); g1 = min(g1, z.n // 1440); s = D.vuoto(f"{a}-01-01"); x = np.load(P.K / "POS_BTC.npz")["x"][:, 0]; t0 = P.T0 * 60000; n = np.nonzero(x > 0)[0]; oi = {t0 + int(i) * 300000: float(x[i]) for i in n if a * 1 - 1 <= 2020 + i / 105192 <= a + 1.1}
for g in range(g0 - 1, min(g1 + 11, z.n // 1440)):
    i, j = g * 1440 - 1441, (g + 1) * 1440
    if g >= g1:                                                        # dopo l'anno si seguono solo i casi aperti
        for q in range(g * 1440, j):
            for y in s["casi"]:
                if y["r"] is None: D.segui(y, [b0 + q * 60000, z.O[q], z.H[q], z.L[q], z.C[q]])
        continue
    D.giornata(s, np.c_[b0 + np.arange(i, j) * 60000, z.O[i:j], z.H[i:j], z.L[i:j], z.C[i:j]], [float(v) for v in z.D.liv[g]], oi)
A = {(b0 + int(F["e"][i]) * 60000, round(F["l"][i])): i for i in k}; B = {(y["t"], round(y["livello"])): y for y in s["casi"]}; com = A.keys() & B.keys(); dr = [abs(B[q]["r"] - O[A[q], 0]) for q in com if B[q]["r"] is not None]; do = [(B[q]["oi24"] < 0) == (c[A[q]] == 1) for q in com if B[q]["oi24"] is not None and np.isfinite(c[A[q]])]
print(a, "studio", len(A), "registro", len(B), "in comune", len(com), "| scarto massimo dell'esito", max(dr), "| stesso segno dell'open interest", sum(do), "su", len(do))
