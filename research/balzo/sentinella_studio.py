"""Taratura e prova della sentinella (PREREG-2.md)."""
import sys, json, numpy as np, pandas as pd, bal as B
from concurrent.futures import ProcessPoolExecutor as PP
MM = ["BTC", "ETH", "SOL", "ZEC"]; GV, GZ = (3, 5, 8, 12, 20, 30), (5, 7, 10, 14)


def minuti(D):
    x = pd.DataFrame({k: D[k] for k in ("c", "h", "l", "usd", "tb")}, index=D["i"] + B.MIN); lc = np.log(x.c); r = lc.diff(); s = r.rolling(10080, min_periods=7000).std().shift(3); v = x.usd.rolling(3).sum()
    med = v[::3].rolling(3360, min_periods=2300).median().reindex(x.index, method="ffill").shift(3)          # mediana ogni 3 minuti: stessa cosa, molto più veloce
    x["V"] = v / med; x["Z"] = lc.diff(3) / (s * 3 ** .5); x["Q"] = x.tb.rolling(3).sum() / v; g = lc[lc.index.hour * 60 + lc.index.minute == 0].diff().rolling(30, min_periods=20).std(); x["sg"] = g.reindex(x.index, method="ffill"); x["lc"] = lc; return x


def episodi(x, v, z, d, q=.55):
    ok = (x.V >= v) & (d * x.Z >= z) & ((x.Q >= q) if d > 0 else (x.Q <= 1 - q)); t = x.index[ok.to_numpy()]; out, u = [], pd.Timestamp("1970")
    for a in t:
        if a - u >= pd.Timedelta("4h"): out.append(a)
        u = a
    return out


def tara(x, d, tetto):
    y = x[(x.index >= B.DA) & (x.index < B.TAGLIO)]; mesi = (y.index[-1] - max(y.index[0], B.DA)).days / 30.4
    for z in GZ:
        for v in GV:
            n = len(episodi(y, v, z, d)) / mesi
            if n <= tetto: return v, z, round(n, 1)
    return v, z, round(n, 1)


def prosegue(lc, h, l, j, d, s):
    """True se fa +0,5σ nel verso prima di −0,5σ, entro 4 ore; None se nessuno dei due (conta come no)."""
    e = slice(j + 1, j + 241); a = np.flatnonzero((h[e] if d > 0 else -l[e]) >= d * lc[j] + .5 * s); b = np.flatnonzero((-l[e] if d > 0 else h[e]) >= -d * lc[j] + .5 * s); return bool(len(a) and (not len(b) or a[0] < b[0]))


def uno(m):
    D = B.carica(m); x = minuti(D); lc, h, l, sg = x.lc.to_numpy(), np.log(x.h.to_numpy()), np.log(x.l.to_numpy()), x.sg.to_numpy(); G = B.griglia(D, m); bk = B._file("book", m); out, ev = [], []; r = np.random.default_rng(4); pv = np.flatnonzero((x.index >= B.TAGLIO) & (x.index < B.FINE - pd.Timedelta("1D")))
    if bk is not None: bk = bk.copy(); bk.index += pd.Timedelta("5min"); su, gi = bk["1"], bk["-1"]; msu, mgi = (q.rolling(2016, min_periods=1000).median().shift(1) for q in (su, gi))
    for d in (1, -1):
        # balzi: primo istante in cui il movimento in 4 ore raggiunge 1,5 σ; uno ogni 12 ore
        mv = d * (lc - np.r_[np.full(240, np.nan), lc[:-240]]); k = pv[mv[pv] >= 1.5 * sg[pv]]; bz, u = [], -10 ** 9
        for a in k:
            if a - u >= 720: bz.append(a)
            u = a
        for liv, tetto in (("giallo", 8), ("rosso", 2)):
            v, z, n0 = tara(x, d, tetto); E = [t for t in episodi(x, v, z, d) if t >= pd.Timestamp("2023-01-08")]; P = [t for t in E if B.TAGLIO <= t < B.FINE - pd.Timedelta("1D")]; js = x.index.get_indexer(P); cop, rit = 0, []
            tutti = np.flatnonzero(((x.V >= v) & (d * x.Z >= z) & ((x.Q >= .55) if d > 0 else (x.Q <= .45))).to_numpy())
            for a in bz:
                w = slice(a - 240, a + 1); i0 = a - 240 + int(np.argmin(d * lc[w])); fin = i0 + int(np.argmax(d * lc[i0:a + 240])); q = tutti[(tutti >= i0) & (tutti <= fin)]
                if len(q) and d * (lc[q[0]] - lc[i0]) <= .5 * d * (lc[fin] - lc[i0]): cop += 1
            pr = [prosegue(lc, h, l, j, d, sg[j]) for j in js]; cs = [prosegue(lc, h, l, j, d, sg[j]) for j in r.choice(pv, 4000)]
            for j in js: i0 = j - 60 + int(np.argmin(d * lc[j - 60:j + 1])); rit.append((j - i0, d * (lc[j] - lc[i0])))
            wk = pd.Series(np.array(pr, float) - np.mean(cs), index=pd.DatetimeIndex(P)).groupby(lambda t: t.to_period("W")).agg(["sum", "count"]).to_numpy(); bb = wk[r.integers(0, len(wk), (4000, len(wk)))].sum(1); p = float((bb[:, 0] / bb[:, 1] <= 0).mean())
            F = {f"{k}m": round(100 * float(np.nanmean([d * (lc[j + k] - lc[j]) for j in js])), 2) for k in (15, 60, 240, 1440)}
            out.append(dict(m=m, verso="su" if d > 0 else "giù", livello=liv, v=v, z=z, mese_svil=n0, mese_prova=round(len(P) / ((B.FINE - B.TAGLIO).days / 30.4), 1), balzi=len(bz), copertura=round(100 * cop / max(1, len(bz))), precisione=round(100 * np.mean(pr)), caso=round(100 * np.mean(cs)), p=round(p, 3), min_ritardo=int(np.median([a for a, _ in rit])), gia_fatto=round(100 * float(np.median([b for _, b in rit])), 2), **F))
            for t in E:
                g = t.floor("5min"); j = x.index.get_loc(t); w = dict(m=m, d=d, liv=liv, t=t, pr=prosegue(lc, h, l, j, d, sg[j]), V=x.V.iloc[j], Z=x.Z.iloc[j], doi=G.doi.get(g, np.nan), r4=d * (lc[min(j + 240, len(lc) - 1)] - lc[j]))
                if bk is not None and g in bk.index: w |= dict(dav=(su if d > 0 else gi)[g] / (msu if d > 0 else mgi)[g], die=(gi if d > 0 else su)[g] / (mgi if d > 0 else msu)[g], sq=(gi[g] - su[g]) / (gi[g] + su[g]) * d)
                ev.append(w)
        # volume insolito fermo
    v = out[0]["v"]; f = x.index[((x.V >= v) & (x.Z.abs() < 2) & (x.index >= B.TAGLIO)).to_numpy()]; u, Lf = pd.Timestamp("1970"), []
    for a in f:
        if a - u >= pd.Timedelta("4h"): Lf.append(a)
        u = a
    jj = x.index.get_indexer(Lf); jj = jj[jj < len(lc) - 241]; am = lambda J: np.mean([(h[j + 1:j + 241].max() - l[j + 1:j + 241].min()) / sg[j] for j in J]); return out, ev, dict(m=m, v=v, fermi_mese=round(len(jj) / 29.7, 1), ampiezza4h=round(am(jj), 2), caso=round(am(r.choice(pv, 3000)), 2), verso4h=round(100 * float(np.mean([lc[j + 240] - lc[j] for j in jj])), 2))


if __name__ == "__main__":
    with PP(4) as ex: R = list(ex.map(uno, MM))
    pd.set_option("display.width", 250); T = pd.DataFrame([q for r in R for q in r[0]]); print(T.to_string(index=False)); T.to_csv("sentinella_taratura.csv", index=False); print("\nvolume fermo"); print(pd.DataFrame([r[2] for r in R]).to_string(index=False)); E = pd.DataFrame([q for r in R for q in r[1]]); E.to_csv("sentinella_episodi.csv", index=False, float_format="%.5g"); g = np.random.default_rng(8); ps = {}
    print("\ncontesto all'allarme giallo: quota che prosegue")
    for nome, c in (("book davanti sottile", lambda e: e.dav < 1), ("OI in calo", lambda e: e.doi < 0)):
        for d in (1, -1):
            e = E[(E.liv == "giallo") & (E.d == d)].dropna(subset=["dav" if "book" in nome else "doi"]); a = c(e); w = e.assign(a=a).groupby(e.t.dt.to_period("W")).apply(lambda q: pd.Series([q.pr[q.a].sum(), q.a.sum(), q.pr[~q.a].sum(), (~q.a).sum()]), include_groups=False).to_numpy(float); b = w[g.integers(0, len(w), (4000, len(w)))].sum(1); df = b[:, 0] / b[:, 1] - b[:, 2] / b[:, 3]; p = 2 * min((df <= 0).mean(), (df >= 0).mean()); ps[nome, d] = p
            print(f"{nome:22}{'su' if d>0 else 'giù':4} sì {100*e.pr[a].mean():.0f}% (n {a.sum()}, 4h {100*e.r4[a].mean():+.2f}%)  no {100*e.pr[~a].mean():.0f}% (n {(~a).sum()}, 4h {100*e.r4[~a].mean():+.2f}%)  p {p:.3f}")
