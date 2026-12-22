"""Ciclo 5 (PREREG-3.md): volume insolito a prezzo fermo, ordini stop nei due versi."""
import itertools, numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP
VAR = list(itertools.product((.25, .5), (1, 2), (2, 4)))


def op(D, F, m, j, s, k, st, rr, cx=1.):
    c, h, l = D["c"], D["h"], D["l"]; P = c[j]; up, gi = P * (1 + k * s), P * (1 - k * s); q = slice(j + 1, j + 241); a, b = np.flatnonzero(h[q] >= up), np.flatnonzero(l[q] <= gi); a, b = (a[0] if len(a) else 9999), (b[0] if len(b) else 9999)
    if a == b == 9999: return None
    d = 1 if a <= b else -1; e = j + 1 + min(a, b); px = max(up, D["o"][e]) if d > 0 else min(gi, D["o"][e]); sl = min(st * k * s, .10); g = D["i"][j] + B.MIN
    if a == b: r, u, w = -sl, e, "stop"
    else:
        z = slice(e + 1, min(e + 1441, len(c))); av, fa = (l[z], h[z]) if d > 0 else (h[z], l[z]); x = np.flatnonzero(d * (av / px - 1) <= -sl); y = np.flatnonzero(d * (fa / px - 1) >= min(rr * sl, .15)); x, y = (x[0] if len(x) else 9999), (y[0] if len(y) else 9999)
        dentro = (l[e] <= px * (1 - sl)) if d > 0 else (h[e] >= px * (1 + sl))
        if dentro: r, u, w = -sl, e, "stop"
        elif x <= y and x < 9999: u = e + 1 + x; r, w = min(-sl, d * (D["o"][u] / px - 1)), "stop"
        elif y < 9999: r, u, w = min(rr * sl, .15), e + 1 + y, "obiettivo"
        else: u = z.stop - 1; r, w = d * (c[u] / px - 1), "tempo"
    f = d * F[1][(F[0] > D["i"][e].to_datetime64()) & (F[0] <= D["i"][u].to_datetime64())].sum(); net = r - f - (2 * B.COSTO[m] + .0002) * cx; return dict(m=m, g=g, d=d, entra=D["i"][e] + B.MIN, esce=D["i"][u] + B.MIN, net=net, R=net / sl, perche=w)


def uno(m):
    D = B.carica(m); F = B.fund(m); P = C.dati(m); a, f = P["a"], P["f"]; v, z, _ = P["X"][15]; k = np.arange(a, f); vr = pd.Series(np.abs(np.r_[0, np.diff(P["lc"])])).rolling(1440).mean().to_numpy() / P["sg"]; fermo = np.abs(z[k]) < 1; E = C.primi(k[(v[k] >= 8) & fermo]); dec = np.digitize(vr[k], np.nanquantile(vr[k], np.linspace(.1, .9, 9))); r = np.random.default_rng(9); lib = fermo & (v[k] < 8); K = np.concatenate([r.choice(k[lib & (dec == x)], 6 * int((dec[E - a] == x).sum())) for x in range(10)]); out = []
    for t, J in (("segnale", E), ("caso", K)):
        for w in VAR:
            for cx in ((1., 2.) if t == "segnale" else (1.,)):
                for j in J:
                    q = op(D, F, m, j, P["sg"][j], *w, cx=cx)
                    if q: out.append({**q, "v": w, "tipo": t, "cx": cx})
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    with PP(4) as ex: T = pd.DataFrame([x for r in ex.map(uno, C.MM) for x in r]).sort_values(["entra", "m"]).reset_index(drop=True)
    ts = lambda q: q.R.mean() / (((lambda w: w["sum"] - q.R.mean() * w["count"])(q.groupby(q.g.dt.to_period("W")).R.agg(["sum", "count"])) ** 2).sum() ** .5 / len(q)); S = T[(T.tipo == "segnale") & (T.cx == 1)]; r = pd.DataFrame([dict(k=v[0], stop=v[1], ob=v[2], n=len(a), sviluppo=a.R.mean(), t=ts(a), prova=b.R.mean()) for v, q in S.groupby("v") for a, b in [(q[q.g < B.TAGLIO], q[q.g >= B.TAGLIO])]]).sort_values("t", ascending=False); print(r.round(3).to_string(index=False)); v = tuple(r.iloc[0][["k", "stop", "ob"]]); q = T[T.v == v]; pr = q[q.g >= B.TAGLIO]; s, c, x2 = pr[(pr.tipo == "segnale") & (pr.cx == 1)], pr[pr.tipo == "caso"], pr[pr.cx == 2]; print("congelata", v, "\nprova", B.misure(s), "p", round(B.p_settimane(s), 4), "| costi doppi", round(x2.R.mean(), 3), "| a caso", round(c.R.mean(), 3)); s2 = q[(q.tipo == "segnale") & (q.cx == 1)]; print("tutto", B.misure(s2)); print(s.groupby("m").R.agg(["mean", "size"]).round(3).T.to_string())
    g = np.random.default_rng(1); W = lambda t: t.groupby(t.g.dt.to_period("W")).R.agg(["sum", "count"]).to_numpy(); b = lambda w: (lambda y: y[:, 0] / y[:, 1])(w[g.integers(0, len(w), (4000, len(w)))].sum(1)); print("p contro il caso", round(float((b(W(s)) <= b(W(c))).mean()), 4))
