"""Prova del metodo di Popeye secondo il PREREG. Uso: python run.py"""
import sys, warnings
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); import pop as P  # noqa: E401,E402
from pathlib import Path
H = Path(__file__).resolve().parent; ORE = 240; REG = ("P1", "P2", "P3", "P4", "P5")
def dati(a, tf):  # noqa: E302
    d = pd.read_pickle(H / f"cache/{a}.pkl"); q = d.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); s, e = q.close.rolling(200).mean(), q.close.ewm(span=200, adjust=False).mean(); t = pd.Series(np.where((q.close > s) & (q.close > e), 1, np.where((q.close < s) & (q.close < e), -1, 0)), q.index)
    if tf == 4: return q, t.to_numpy()
    t.index = t.index + pd.Timedelta(hours=3); return d, t.reindex(d.index).ffill().fillna(0).to_numpy()                       # la candela a 4 ore vale dalla sua ultima ora
def opera(d, S, tf, modo=0):  # noqa: E302
    """Una posizione per volta. modo 0 = metà e metà, 1 = tutto a metà range, 2 = tutto al bordo opposto."""
    o, h, l, c = (d[x].to_numpy(float) for x in ("open", "high", "low", "close")); lib = -1; out = []
    for i, lato, st, t1, t2, lim in S:
        if i <= lib: continue
        a, b = (t1, t2) if modo == 0 else (t1, t1) if modo == 1 else (t2, t2); r, u, pl = P.esito(o, h, l, c, i, lato, st, a, b, ORE, lim, passo=tf); e = lim or o[i]; lib = u
        out.append((d.index[i], d.index[u], lato, e, st, t1, t2, abs(e - st) / e, r, pl))
    return pd.DataFrame(out, columns=["entra", "esce", "lato", "prezzo", "stop", "meta", "bordo", "sl", "R", "pl"])
def caso(d, T, tf, n, seme):  # noqa: E302
    """Media in R delle stesse operazioni (lato, stop e obiettivi in %) aperte a ore casuali dello stesso anno."""
    o, h, l, c = (d[x].to_numpy(float) for x in ("open", "high", "low", "close")); g = np.random.default_rng(seme); an = d.index.year.to_numpy(); pos = {y: np.flatnonzero(an == y) for y in np.unique(an)}; out = np.zeros(n)
    for x in T.itertuples():
        k = pos[x.entra.year]; k = k[k < len(d) - 5]
        for j, i in enumerate(g.choice(k, n)): out[j] += P.esito(o, h, l, c, i, x.lato, o[i] * x.stop / x.prezzo, o[i] * x.meta / x.prezzo, o[i] * x.bordo / x.prezzo, ORE, None, passo=tf)[0]
    return out
def lavoro(z):  # noqa: E302
    a, tf = z; d, t = dati(a, tf); Z = {k: P.zone(d, k) for k in (12, 8, 18)}; R = {}
    for q in REG:
        S = P.segnali(d, Z[12], q, trend=t); T = opera(d, S, tf); m = T[T.entra >= "2021"].iloc[: 400]; T21 = T[T.entra >= "2021"]
        cam = T21 if len(T21) <= 250 else T21.sample(250, random_state=1); R[q] = dict(T=T.assign(a=a), v={"perni 8": opera(d, P.segnali(d, Z[8], q, trend=t), tf), "perni 18": opera(d, P.segnali(d, Z[18], q, trend=t), tf), "tutto a metà range": opera(d, S, tf, 1), "tutto al bordo opposto": opera(d, S, tf, 2)}, caso=caso(d, cam, tf, 300, 7), vero=cam.R.sum(), n=len(cam))
    return a, tf, R
def conto(T, rischio=.01, dal="2021-01-01"):  # noqa: E302
    """Conto unico: a ogni operazione rischia l'1%, al massimo metà conto per moneta; utile contato alla chiusura."""
    x = T[T.entra >= dal].sort_values("esce"); q = np.minimum(rischio / x.sl, .5); e = (1 + q * x.pl).cumprod(); v = np.r_[1, e]; an = (pd.Timestamp("2026-12-22") - pd.Timestamp(dal)).days / 365.25; return 100 * (v[-1] ** (1 / an) - 1), 100 * (v / np.maximum.accumulate(v) - 1).min()
if __name__ == "__main__":
    out = []; dici = lambda *x: (print(*x), out.append(" ".join(map(str, x))))  # noqa: E731
    with ProcessPoolExecutor(4) as E: res = {(a, tf): r for a, tf, r in E.map(lavoro, [(a, tf) for tf in (1, 4) for a in ("BTC", "ETH")])}
    ver = {}; tutte = []
    for tf in (1, 4):
        for q in REG:
            A, B = res["BTC", tf][q], res["ETH", tf][q]; T = pd.concat([A["T"], B["T"]]).assign(regola=f"{q} {tf}h"); tutte.append(T); D = T[T.entra >= "2021"]; f = lambda z: f"{z.R.mean():+.2f}" if len(z) else "–"  # noqa: E731
            pz = [D[D.a == "BTC"], D[D.a == "ETH"], T[T.entra < "2021"], D[D.entra < "2024"], D[D.entra >= "2024"]]; cs = (A["caso"] + B["caso"]) / (A["n"] + B["n"]); vr = (A["vero"] + B["vero"]) / (A["n"] + B["n"]); p = (1 + (cs >= vr).sum()) / (1 + len(cs)); an, ca = conto(T); vi = {k: pd.concat([A["v"][k], B["v"][k]]) for k in A["v"]}; vi = {k: z[z.entra >= "2021"].R.mean() for k, z in vi.items()}
            g = 100 * (D.R > 0).mean(); dici(f"{q} {tf}h · dal 2021 {len(D):4d} op ({len(D) / 6:.0f}/anno) · vinte {g:.0f}% · R medio {f(D)} (lordo {(D.R + .002 / D.sl).mean():+.2f}) · BTC {f(pz[0])} ETH {f(pz[1])} · 2018–20 {f(pz[2])} · 21–23 {f(pz[3])} · 24–26 {f(pz[4])} · stop mediano {100 * D.sl.median():.1f}% · conto {an:+.1f}%/anno calo {ca:.1f}% · a caso {cs.mean():+.2f} p {p:.3f} · vicini", {k: round(float(v), 2) for k, v in vi.items()})
            ver[f"{q} {tf}h"] = dict(p=p, c=[len(D) >= 40 and all(len(z) and z.R.mean() > 0 for z in pz), all(v > 0 for v in vi.values()), an >= -ca and ca >= -10])
    o = sorted(ver, key=lambda k: ver[k]["p"]); mm = 0
    for i, k in enumerate(o): mm = max(mm, min(1, ver[k]["p"] * (10 - i))); ver[k]["h"] = mm
    dici("\nVERDETTI (guadagno ovunque, vicini, conto · Holm m = 10)")
    for k, v in ver.items(): dici(k, v["c"], f"p {v['p']:.3f} Holm {v['h']:.3f} →", "PASSA" if all(v["c"]) and v["h"] <= .05 else "NON PASSA")
    pd.concat(tutte).to_csv(H / "operazioni.csv.gz", index=False, float_format="%.5f"); (H / "risultati.txt").write_text("\n".join(out) + "\n")
