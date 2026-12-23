"""Versione unica · un conto solo per W3.2 (BTC, ETH) e opzioni comprate. Funzioni pure (regole nel PREREG)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1]), str(H.parent / "w32_unita")]
import wu as U  # noqa: E402


def conto(rw, ing, expo, close, opz, base=.5, premio_base=.5, q=.05, rincaro=1., usa=("BTC", "ETH"), costo=.001):
    """rw: rendimento giornaliero di W3.2 per moneta (conto suo =1); ing: {moneta: date d'ingresso}; expo: {moneta: {data: esposizione}}.
    All'ingresso il capitale di W3.2 è (1−q)·base·conto e il premio q·premio_base·conto; quantità ferme fino all'uscita. Senza leva: nozionali + premi ≤ conto."""
    ix = rw["BTC"].index; T = pd.Series(1., ix); s = dict.fromkeys(rw, 0.); no = dict.fromkeys(rw, 0.); viva = {}; es = []; tot = 1.; tagli = 0
    da = {(a, o["entra"]): o for a in usa for o in opz.get(a, [])}; din = {a: {pd.Timestamp(d) for d in ing[a]} for a in rw}; fuori = {a: {pd.Timestamp(d) for d in ing[a + "_esce"]} for a in rw}
    for i, g in enumerate(ix):
        prem = 0.
        for a in rw:
            if g in din[a]: s[a] = (1 - q) * base * tot; no[a] = expo[a][g] * s[a]
        for a in rw:
            if (a, g) in da:
                o = da[a, g]; p = q * premio_base * tot; viva[a] = dict(o, premio=p, val=p, v0=U.bs(o["tipo"], close[a].shift(1).get(g, close[a][g]), o["k"], max((o["scad"] - g).days, 1) / 365, o["iv"]))
        if any(g in din[a] for a in rw):                                     # mai leva: si riduce tutto in proporzione
            v = sum(no.values()); lim = tot - sum(x["val"] for x in viva.values())
            if v > lim: tagli += 1; k = lim / v; tot -= costo * sum(no[a] * (1 - k) for a in rw if g not in din[a]); s, no = {a: x * k for a, x in s.items()}, {a: x * k for a, x in no.items()}
        for a in rw:
            d = s[a] * rw[a].iloc[i]; tot += d; s[a] += d
            if s[a]: no[a] = no[a] * float(close[a].iloc[i] / close[a].iloc[i - 1]) if i and g not in din[a] else no[a]
            if g in fuori[a]: s[a] = no[a] = 0.
        for a, x in list(viva.items()):
            if g >= x["fine"]: n = x["premio"] * x["mult"] / rincaro; es.append(dict(a=a, entra=x["entra"], fine=g, premio=x["premio"], utile=n - x["premio"])); del viva[a]
            else: n = x["premio"] / rincaro * U.bs(x["tipo"], close[a].iloc[i], x["k"], (x["scad"] - g).days / 365, x["iv"]) / x["v0"]
            tot += n - x["val"]; x["val"] = n
        T.iloc[i] = tot
    return T, pd.DataFrame(es), tagli


def m(e, a=None, b=None):
    """Rendimento l'anno, calo massimo (dal valore iniziale compreso) e rapporto, anche su un pezzo della curva."""
    z = e[:b] if b else e; base = z[z.index < pd.Timestamp(a)].iloc[-1] if a else 1.; z = z[a:] / base; v = np.r_[1., z.to_numpy()]
    c = v[-1] ** (365.25 / len(z)) - 1; d = (v / np.maximum.accumulate(v) - 1).min(); return dict(fin=1e4 * v[-1], anno=100 * c, calo=100 * d, rc=c / -d if d else np.nan)


def quota(e, lim=.10):
    r = e / e.shift(1).fillna(1.) - 1; f = lambda k: -m((1 + k * r).cumprod())["calo"] / 100  # noqa: E731
    a, b = 0., 1.
    for _ in range(40): k = (a + b) / 2; a, b = (k, b) if f(k) < lim else (a, k)
    k = np.floor(a * 20 + 1e-9) / 20; return k, m((1 + k * r).cumprod())
