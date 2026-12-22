"""Ciclo 2 della sentinella (PREREG-2.md): quale finestra, quale volume, quale quota coprono più balzi a parità di allarmi."""
import itertools, json, numpy as np, pandas as pd, bal as B
from concurrent.futures import ProcessPoolExecutor as PP
MM, W, V, Q = ["BTC", "ETH", "SOL", "ZEC"], (3, 5, 15, 30, 60), (0, 2, 3, 5, 8, 12), (0, .52, .55)
SCELTE = [(w,) for w in W] + list(itertools.combinations(W, 2))


def dati(m):
    D = B.carica(m); i = D["i"] + B.MIN; lc, usd, tb = np.log(D["c"]), pd.Series(D["usd"], i), pd.Series(D["tb"], i); s = pd.Series(lc, i); g = s[s.index.hour * 60 + s.index.minute == 0].diff().rolling(30, min_periods=20).std().reindex(i, method="ffill").to_numpy(); X = {}
    for w in W:
        v = usd.rolling(w).sum(); med = v[::w].rolling(10080 // w, min_periods=7000 // w).median().reindex(i, method="ffill").shift(w); r = np.r_[np.full(w, np.nan), lc[w:] - lc[:-w]]
        X[w] = tuple(np.nan_to_num(a.astype(np.float32), nan=0., posinf=0., neginf=0.) for a in ((v / med).to_numpy(), r / (g * (w / 1440) ** .5), (tb.rolling(w).sum() / v).to_numpy()))
    return dict(m=m, i=i, lc=lc, h=np.log(D["h"]), l=np.log(D["l"]), sg=g, X=X, a=max(int(np.flatnonzero(np.isfinite(g))[0]) + 10080, i.get_indexer([B.DA], method="bfill")[0]), t=i.get_loc(B.TAGLIO), f=len(i) - 1500)


def primi(k):
    """Primo minuto di ogni episodio (4 ore senza allarmi)."""
    return k[np.r_[True, np.diff(k) >= 240]] if len(k) else k


def sel(P, w, v, q, d, z, a, b):
    vv, zz, qq = P["X"][w]; ok = d * zz[a:b] >= z
    if v: ok &= vv[a:b] >= v
    if q: ok &= (qq[a:b] >= q) if d > 0 else (qq[a:b] <= 1 - q)
    return np.flatnonzero(ok) + a


def tara(P, w, v, q, d, tetto):
    """z più basso che dà al massimo `tetto` episodi al mese nello sviluppo. Sotto z = 1,5 non è un movimento."""
    a, b = P["a"], P["t"]; K = sel(P, w, v, q, d, 1.5, a, b); zz = d * P["X"][w][1][K]; mesi = (b - a) / 43776; lo, hi = 1.5, 60.
    if len(primi(K)) / mesi <= tetto: return 1.5
    for _ in range(14):
        m = (lo + hi) / 2
        if len(primi(K[zz >= m])) / mesi > tetto: lo = m
        else: hi = m
    return round(hi, 2)


def balzi(P, d, a, b):
    lc = P["lc"]; k = np.arange(a + 240, b); k = k[d * (lc[k] - lc[k - 240]) >= 1.5 * P["sg"][k]]; k = k[np.r_[True, np.diff(k) >= 720]] if len(k) else k; out = []
    for x in k:
        i0 = x - 240 + int(np.argmin(d * lc[x - 240:x + 1])); fin = i0 + int(np.argmax(d * lc[i0:x + 240])); mz = i0 + int(np.argmax(d * (lc[i0:fin + 1] - lc[i0]) >= .5 * d * (lc[fin] - lc[i0]))); out.append((i0, mz, fin))
    return out


def copertura(K, bz): return float(np.mean([np.searchsorted(K, mz, "right") > np.searchsorted(K, i0) for i0, mz, _ in bz])) if bz else np.nan


def esito(P, js, d):
    """+1 prosegue di 0,5 σ prima di tornare indietro di 0,5 σ, −1 il contrario, 0 nessuno dei due in 4 ore."""
    lc, h, l, s = P["lc"], P["h"], P["l"], P["sg"]; o = []
    for j in js:
        e = slice(j + 1, j + 241); a = np.flatnonzero((h[e] >= lc[j] + .5 * s[j]) if d > 0 else (l[e] <= lc[j] - .5 * s[j])); b = np.flatnonzero((l[e] <= lc[j] - .5 * s[j]) if d > 0 else (h[e] >= lc[j] + .5 * s[j])); a = a[0] if len(a) else 9999; b = b[0] if len(b) else 9999; o.append(0 if a == b == 9999 else 1 if a < b else -1)
    return np.array(o)


def cerca(m):
    P = dati(m); out = []
    for d in (1, -1):
        bz = balzi(P, d, P["a"], P["t"])
        for liv, tetto in (("giallo", 8), ("rosso", 2)):
            Z = {(w, v, q, n): tara(P, w, v, q, d, tetto / n) for w in W for v in V for q in Q for n in (1, 2)}
            for S in SCELTE:
                for v in V:
                    for q in Q: z = [Z[w, v, q, len(S)] for w in S]; K = np.unique(np.concatenate([sel(P, w, v, q, d, y, P["a"], P["t"]) for w, y in zip(S, z)])); out.append(dict(m=m, d=d, liv=liv, w=S, v=v, q=q, z=z, cop=copertura(K, bz), mese=len(primi(K)) / ((P["t"] - P["a"]) / 43776)))
    return out


def prova(a):
    m, C = a; P = dati(m); A, F = P["t"], P["f"]; out = []
    for c in C:
        d = c["d"]; bz = balzi(P, d, A, F); K = np.unique(np.concatenate([sel(P, w, c["v"], c["q"], d, y, A, F) for w, y in zip(c["w"], c["z"])])); E = primi(K); e = esito(P, E, d); lc = P["lc"]; g = [d * (lc[j] - (d * lc[j - 60:j + 1]).min() * d) for j in E]
        out.append(dict(tipo=c["tipo"], m=m, verso="su" if d > 0 else "giù", liv=c["liv"], z=c["z"], mese=round(len(E) / ((F - A) / 43776), 1), balzi=len(bz), copertura=round(100 * copertura(K, bz)), prosegue=round(100 * (e > 0).mean()), torna=round(100 * (e < 0).mean()), gia_fatto=round(100 * float(np.median(g)), 2), dopo4h=round(100 * float(np.mean([d * (lc[j + 240] - lc[j]) for j in E])), 2), n=len(E)))
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
    with PP(4) as ex: T = pd.DataFrame([x for r in ex.map(cerca, MM) for x in r])
    R = T.groupby(["liv", "w", "v", "q"]).agg(cop=("cop", "mean"), peggio=("cop", "min"), mese=("mese", "mean")).reset_index(); SC = {}
    for liv in ("giallo", "rosso"):
        r = R[R.liv == liv].sort_values("cop", ascending=False); print(f"\nSVILUPPO · {liv}: le prime 8 su {len(r)}\n", r.head(8).round(3).to_string(index=False)); p = r[(r.v == 0) & (r.q == 0)].iloc[0]; u = r[r.w == (3,)].iloc[0]; print("solo prezzo, la migliore:", p.w, round(p["cop"], 3), "| solo 3 minuti, la migliore:", u.v, u.q, round(u["cop"], 3)); SC[liv] = {"scelta": r.iloc[0], "solo prezzo": p}
    C = {m: [] for m in MM}
    for liv in SC:
        for tipo, s in SC[liv].items():
            for x in T[(T.liv == liv) & (T.w == s.w) & (T.v == s.v) & (T.q == s.q)].itertuples(): C[x.m].append(dict(tipo=tipo, d=x.d, liv=liv, w=x.w, v=x.v, q=x.q, z=x.z))
    with PP(4) as ex: O = pd.DataFrame([x for r in ex.map(prova, C.items()) for x in r]).sort_values(["liv", "tipo", "verso"], ascending=[True, True, False])
    print("\nPROVA\n", O.to_string(index=False)); print(O.groupby(["liv", "tipo"])[["mese", "copertura", "prosegue", "torna", "gia_fatto", "dopo4h"]].mean().round(2).to_string())
    json.dump({k: v for k, v in C.items()}, open("ciclo2.json", "w"), default=float); O.to_csv("ciclo2_prova.csv", index=False)
