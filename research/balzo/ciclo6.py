"""Ciclo 6 (PREREG-2.md): punteggio movimento × volume^p."""
import itertools, json, sys, numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP
GR = list(itertools.product((3, 5, 15, 30), (0, .25, .5, 1), (30, 7)))


def dati(m):
    P = C.dati(m); s7 = pd.Series(np.r_[np.nan, np.diff(P["lc"][::5])]).rolling(2016, min_periods=1500).std().shift(1).to_numpy() * 288 ** .5; P["s7"] = np.repeat(s7, 5)[:len(P["lc"])]; return P


def punti(P, w, p, sig, d):
    v, z, _ = P["X"][w]; z = d * z * (1 if sig == 30 else np.nan_to_num(P["sg"] / P["s7"]).astype(np.float32)); return np.where((z >= 1.5) & (v >= 2), z * np.maximum(v, 0) ** p, 0)


def tara(S, a, b, tetto):
    K = np.flatnonzero(S[a:b] > 0); s = S[a:b][K]; mesi = (b - a) / 43776; lo, hi = 1.5, 3000.
    for _ in range(26):
        m = (lo * hi) ** .5
        if len(C.primi(K[s >= m])) / mesi > tetto: lo = m
        else: hi = m
    return float(f"{hi:.4g}")


def misura(P, S, y, d, a, b):
    K = np.flatnonzero(S[a:b] >= y) + a; bz = C.balzi(P, d, a, b); lc = P["lc"]; resto = [d * (lc[f] - lc[K[np.searchsorted(K, i0)]]) / (d * (lc[f] - lc[i0])) for i0, mz, f in bz if np.searchsorted(K, mz, "right") > np.searchsorted(K, i0)]; return 100 * len(resto) / len(bz), 100 * float(np.median(resto)) if resto else np.nan, K


def uno(m):
    P = dati(m); a, t, f = P["a"], P["t"], P["f"]; out = []
    for d in (1, -1):
        for g in GR:
            S = punti(P, *g, d)
            for liv, te in (("giallo", 8), ("rosso", 2)):
                y = tara(S, a, t, te); c, r, _ = misura(P, S, y, d, a, t); c2, r2, K = misura(P, S, y, d, t, f); E = C.primi(K); e = C.esito(P, E, d); out.append(dict(m=m, d=d, liv=liv, w=g[0], p=g[1], sig=g[2], y=y, cop=c, resta=r, cop_prova=c2, resta_prova=r2, mese=len(E) / ((f - t) / 43776), prosegue=100 * (e > 0).mean(), torna=100 * (e < 0).mean(), n=len(E)))
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    with PP(4) as ex: T = pd.DataFrame([x for r in ex.map(uno, C.MM) for x in r])
    T.to_csv("ciclo6.csv", index=False, float_format="%.5g"); A = T.groupby(["liv", "w", "p", "sig"])[["cop", "resta", "cop_prova", "resta_prova", "mese", "prosegue", "torna"]].mean().reset_index()
    for liv in ("giallo", "rosso"): r = A[A.liv == liv].sort_values("cop", ascending=False); print(f"\n{liv}: ordinate per copertura nello SVILUPPO (cop); le colonne _prova non entrano nella scelta\n", r.head(12).round(1).to_string(index=False))
