"""Le due regole insieme contro 60 serie di livelli a caso -> caso_insieme.json"""
import json, numpy as np, motore as M, unica as U; from multiprocessing import Pool
def f(s): S = U.segnali(z, M.eventi(z, s)); L = [U.sola(z, S, 0), U.sola(z, S, 1)]; return U.tt(z, np.concatenate(L)), U.conto(z, L, a=2025)["fine"], U.conto(z, L, da=2025)["fine"]
if __name__ == "__main__":
    M.estendi(); z = M.h.Mon("BTC")
    with Pool(4) as p: C = np.array(p.map(f, [None, *range(60)], chunksize=3))
    J = dict(t=round(C[0, 0], 2), p_t=round(float((C[:, 0] >= C[0, 0]).mean()), 3), p_conto=round(float((C[:, 1] >= C[0, 1]).mean()), 3), p_conto_2526=round(float((C[:, 2] >= C[0, 2]).mean()), 3), mediana_1825=round(float(np.median(C[1:, 1]))), mediana_2526=round(float(np.median(C[1:, 2])))); print(J); json.dump(J, open(M.Q / "caso_insieme.json", "w"))
