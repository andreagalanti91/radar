"""Ciclo 11 (PREREG-2.md): prova di resistenza dello strappo in salita, 4 ore."""
import numpy as np, pandas as pd, bal as B, ciclo2 as C, ciclo4 as C4, ciclo6 as C6, ciclo9 as C9
from concurrent.futures import ProcessPoolExecutor as PP
TAG = B.TAGLIO


def uno(a):
    m, g = a; B.COSTO.setdefault(m, .0012); C.W = (5,)
    if g == "C": D, F, da, fine = C4.dati((m, "C")); B.carica = lambda x: D; B.TAGLIO = D["i"][-3000] + B.MIN
    else: B.TAGLIO = TAG; D = C9.carica(m); F = B.fund(m); B.carica = lambda x: D
    P = C.dati(m); i = P["i"]
    if g == "C": x0 = max(int(np.flatnonzero(np.isfinite(P["sg"]))[0]) + 10080, i.get_indexer([da], method="bfill")[0]); t = f = len(i) - 1500
    else: x0, t, f = P["a"], P["t"], P["f"]
    S = C6.punti(P, 5, .5, 30, 1); y = C6.tara(S, x0, t, 2); o = []; rg = np.random.default_rng(sum(map(ord, m))); lc = P["lc"]; E = [C.primi(np.flatnonzero(S[x0:t] >= y) + x0)] + ([C.primi(np.flatnonzero(S[t:f] >= y) + t)] if f > t else [])
    for x in np.concatenate(E):
        t0 = i[x] ; q = {}
        for n, r in (("r1", 1), ("r5", 5)): fu = F[1][(F[0] > (t0 + r * B.MIN).to_datetime64()) & (F[0] <= (t0 + (r + 240) * B.MIN).to_datetime64())].sum(); q[n] = np.exp(lc[x + r + 240] - lc[x + r]) - 1 - fu - 2 * B.COSTO[m]
        z = np.clip(x + rg.integers(-43200, 43200, 200), x0, f); q["caso"] = float(np.mean(np.exp(lc[z + 240] - lc[z]) - 1)) - 2 * B.COSTO[m]; sl = float(np.clip(P["sg"][x], .005, .10)); op = B.opera(D, F, m, t0, 1, sl, .15, 4, ritardo=1)
        # convenzione: P["i"] è la chiusura del minuto; opera() con g = chiusura compra alla chiusura successiva
        o.append(dict(m=m, gr="C" if g == "C" else "B" if m in C.MM else "A" if x < t else "A dopo", t=t0, **q, **{k: op[k] for k in ("R", "entra", "esce", "net", "perche", "sl")}))
    return o


def p0(v, k, n=10000):
    G = v.groupby(v.t.dt.strftime("%Y-%m"))[k].agg(["sum", "size"]).to_numpy(float); rg = np.random.default_rng(4); b = G[rg.integers(0, len(G), (n, len(G)))].sum(1); return float((b[:, 0] / b[:, 1] <= 0).mean())


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    with PP(4) as ex: V = pd.DataFrame([x for r in ex.map(uno, [(m, "k") for m in C9.TUTTE + C.MM] + [(m, "C") for m in C4.VECCHIE]) for x in r])
    V.to_csv("ciclo11_operazioni.csv", index=False, float_format="%.5g"); V["d"] = V.r1 - V.caso; R = []
    for n, v in [(g, V[V.gr == g]) for g in ("A", "B", "C", "A dopo")] + [("BTC", V[(V.m == "BTC") & (V.gr == "B")]), ("BTC 2018-20", V[(V.m == "BTC") & (V.gr == "C")])]:
        w = v[v.r1 < v.r1.quantile(.99)]; R.append(dict(gruppo=n, n=len(v), netto=100 * v.r1.mean(), p=p0(v, "r1"), ritardo5=100 * v.r5.mean(), p5=p0(v, "r5"), senza_top1=100 * w.r1.mean(), a_caso=100 * v.caso.mean(), p_caso=p0(v, "d"), mediana=100 * v.r1.median(), vinte=100 * (v.r1 > 0).mean()))
    print(pd.DataFrame(R).round(3).to_string(index=False)); y = V[V.gr != "C"]; print("\nper anno\n", y.groupby([y.t.dt.year, y.gr == "B"]).r1.agg(["size", "mean"]).unstack().mul([1, 1, 100, 100]).round(2).to_string()); print(y.groupby(y.t.dt.year).r1.mean().mul(100).round(2).to_dict())
    for n, v in (("BTC ETH SOL ZEC", V[V.gr == "B"]), ("BTC ETH SOL", V[(V.gr == "B") & (V.m != "ZEC")]), ("32 monete", y)):
        T = v.assign(g=v.t).sort_values(["entra", "m"]).reset_index(drop=True); print("\nconto", n, B.misure(T), "p R", round(p0(T, "R"), 4), "uscite", T.perche.value_counts().to_dict(), "op/anno", round(len(T) / 5.9)); s, k = B.conto(T); print("  per anno %", (100 * s.groupby(s.index.year).last().pipe(lambda z: z / z.shift(1).fillna(10000) - 1)).round(1).to_dict(), "eseguite", k)
