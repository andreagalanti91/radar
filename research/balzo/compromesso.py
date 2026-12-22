"""Versione finale della sentinella: quanti avvisi al mese per quanta copertura (prova, soglie tarate sullo sviluppo)."""
import numpy as np, pandas as pd, ciclo2 as C, ciclo6 as C6
from concurrent.futures import ProcessPoolExecutor as PP


def uno(m):
    P = C6.dati(m); a, t, f = P["a"], P["t"], P["f"]; o = []
    for d in (1, -1):
        S = C6.punti(P, 5, .5, 30, d)
        for k in (1, 2, 4, 8, 16, 30):
            y = C6.tara(S, a, t, k); c, r, K = C6.misura(P, S, y, d, t, f); E = C.primi(K); bz = C.balzi(P, d, t, f); veri = np.mean([any(i0 - 5 <= e <= fi for i0, _, fi in bz) for e in E]); o.append(dict(m=m, d=d, tetto=k, mese=len(E) / ((f - t) / 43776), copertura=c, resta=r, veri=100 * veri))
    return o


if __name__ == "__main__":
    with PP(4) as ex: T = pd.DataFrame([x for r in ex.map(uno, C.MM) for x in r])
    T.to_csv("compromesso.csv", index=False, float_format="%.4g"); print(T.groupby("tetto")[["mese", "copertura", "resta", "veri"]].mean().round(1).to_string()); q = T[T.m.isin(["BTC", "ZEC"])]; print(q.groupby(["tetto"]).agg(al_mese_BTC_e_ZEC=("mese", "sum"), copertura=("copertura", "mean"), veri=("veri", "mean")).round(1).to_string())
