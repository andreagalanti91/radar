"""Seconda prova sulla "calamita" delle liquidazioni (regole in PREREG.md).

Uso: python research/liq_calamita/studio.py CARTELLA   (BTCUSDT.pkl e ETHUSDT.pkl: candele 1h con open, high, low, close, oi_usd)
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from radar import liqmap  # noqa: E402

S = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
SPLIT = pd.Timestamp("2024-01-01")
HMAX, K, GAP = 72, 300, 60      # ore future, controlli per evento, distanza minima dei controlli in passi da 4 ore (10 giorni)


def _maps(a):
    asset, part, n = a
    h = pd.read_pickle(S / f"{asset}.pkl").dropna()
    idx = [i for i in range(22 * 24, len(h) - HMAX) if h.index[i].hour % 4 == 0][part::n]
    out = []
    for i in idx:
        w0 = h.iloc[i - liqmap.LOOKBACK_H:i]
        if (w0.index[-1] - w0.index[0]) > pd.Timedelta(hours=liqmap.LOOKBACK_H + 24):
            continue
        p = float(w0["close"].iloc[-1])
        w = liqmap.window(liqmap.build(w0, long_share=0.5), p, 0.12)
        # prezzi non arrotondati ai dollari (ETH): distanza dal centro della fascia
        up, dn = liqmap.clusters(w, p, "short"), liqmap.clusters(w, p, "long")
        f = lambda c: [(abs(x["dist_pct"]) / 100, x["usd"], x["sig"]) for x in c]
        out.append((i, p, f(up), f(dn), liqmap.imbalance(w, p, 0.05)["pct"], float(w0["oi_usd"].iloc[-1])))
    return out


def boot(x, week, rng, n=2000):
    """Media e intervallo al 95% con blocchi di una settimana."""
    x = np.asarray(x, float)
    _, w = np.unique(week, return_inverse=True)
    s, c = np.bincount(w, x), np.bincount(w)
    j = rng.integers(0, len(s), (n, len(s)))
    m = s[j].sum(1) / c[j].sum(1)
    return x.mean(), *np.percentile(m, [2.5, 97.5])


def asset_run(asset, maps):
    rng = np.random.default_rng(11)
    h = pd.read_pickle(S / f"{asset}.pkl").dropna()
    M = sorted(maps)
    i0 = np.array([m[0] for m in M]); px = np.array([m[1] for m in M]); t = h.index[i0]
    lr = np.log(h["close"]).diff()
    v24, v7 = lr.rolling(24).std().to_numpy()[i0 - 1], lr.rolling(168).std().to_numpy()[i0 - 1]
    mom = lr.rolling(24).sum().to_numpy()[i0 - 1] / (v7 * np.sqrt(24))
    F = np.column_stack([np.log(v24), np.log(v7), mom]); F = (F - F.mean(0)) / F.std(0)
    hi, lo, cl = (h[c].to_numpy() for c in ("high", "low", "close"))
    j = i0[:, None] + np.arange(HMAX)
    UP, DN = np.maximum.accumulate(hi[j] / px[:, None] - 1, 1), np.maximum.accumulate(1 - lo[j] / px[:, None], 1)
    r12 = cl[i0 + 11] / px - 1
    n = len(M); week = t.to_period("W").astype(str).to_numpy(); old = np.asarray(t < SPLIT)
    NN = np.empty((n, K), int)
    for a in range(n):
        d = ((F - F[a]) ** 2).sum(1); d[max(0, a - GAP):a + GAP + 1] = np.inf
        NN[a] = np.argpartition(d, K)[:K]
    out = [f"\n===== {asset} · {n} mappe, {t[0].date()} → {t[-1].date()}"]
    P = out.append

    def riga(nome, eff, hit, ctl, who, unit="pt", k=100):
        who = np.asarray(who); eff = np.asarray(eff)
        m, a, b = boot(eff, week[who], rng)
        e1, e2 = eff[old[who]].mean(), eff[~old[who]].mean()
        P(f"  {nome}: n {len(eff)}, vero {np.mean(hit)*k:.2f} controllo {np.mean(ctl)*k:.2f} → {m*k:+.2f} {unit} [{a*k:+.2f}; {b*k:+.2f}]; prima del 2024 {e1*k:+.2f}, dopo {e2*k:+.2f}")
        return m * k, a * k, b * k, e1 * k, e2 * k
    ok = lambda r, soglia: r[0] >= soglia and r[1] > 0 and r[3] > 0 and r[4] > 0
    esiti = {}
    # P1
    P("P1 · il cluster più grande è raggiunto più di un livello qualsiasi a pari distanza, volatilità e movimento?")
    ev = [(a, s, c[0]) for a in range(n) for s, cs in ((0, M[a][2]), (1, M[a][3])) if cs for c in [max(cs, key=lambda q: q[1])] if 0.005 <= c[0] <= 0.08]
    for H in (24, 4, 12, 72):
        hit = np.array([(UP, DN)[s][a, H - 1] >= d for a, s, d in ev], float)
        ctl = np.array([((UP, DN)[s][NN[a], H - 1] >= d).mean() for a, s, d in ev])
        who = np.array([e[0] for e in ev]); side = np.array([e[1] for e in ev])
        r = riga(f"{H:>2} ore{' (principale)' if H == 24 else ''}", hit - ctl, hit, ctl, who)
        if H == 24:
            esiti["P1"] = ok(r, 3)
            for s, nm in ((0, "sopra"), (1, "sotto")):
                q = side == s; riga(f"   solo {nm}", (hit - ctl)[q], hit[q], ctl[q], who[q])
    # P2, P3
    P("P2 · il prezzo tocca il cluster prima del livello alla stessa distanza dalla parte opposta?")
    fp = lambda X, a, d: (X[a] < np.expand_dims(np.asarray(d), -1)).sum(-1)      # ora del primo tocco, HMAX = mai
    who, hit, ctl, peso = [], [], [], []
    for a in range(n):
        for s, cs in ((0, M[a][2]), (1, M[a][3])):
            c = next((q for q in cs if q[2]), None)
            if not c or not 0.005 <= c[0] <= 0.03:
                continue
            A, B = (UP, DN) if s == 0 else (DN, UP)
            x, y = int((A[a] < c[0]).sum()), int((B[a] < c[0]).sum())
            if x == y:
                continue
            u, z = (A[NN[a]] < c[0]).sum(1), (B[NN[a]] < c[0]).sum(1)
            q = u != z
            if q.sum() < 50:
                continue
            who.append(a); hit.append(float(x < y)); ctl.append((u < z)[q].mean()); peso.append(c[1] / M[a][5])
    who, hit, ctl, peso = map(np.array, (who, hit, ctl, peso))
    r = riga("principale", hit - ctl, hit, ctl, who); esiti["P2"] = ok(r, 3)
    P("P3 · i cluster grandi attirano più dei piccoli? (stessa prova, per terzi di peso)")
    q1, q2 = np.quantile(peso, [1 / 3, 2 / 3]); e = hit - ctl
    for nm, q in (("terzo più piccolo", peso <= q1), ("terzo medio", (peso > q1) & (peso <= q2)), ("terzo più grande", peso > q2)):
        riga(nm, e[q], hit[q], ctl[q], who[q])
    big, small = peso > q2, peso <= q1
    uw, wi = np.unique(week[who], return_inverse=True)
    sb, cb, ss, cs_ = (np.bincount(wi, v, len(uw)) for v in (e * big, big * 1.0, e * small, small * 1.0))
    jj = rng.integers(0, len(uw), (2000, len(uw)))
    df = sb[jj].sum(1) / cb[jj].sum(1) - ss[jj].sum(1) / cs_[jj].sum(1); o = old[who]
    dd = lambda m: e[big & m].mean() - e[small & m].mean()
    r = (dd(np.ones(len(e), bool)) * 100, *(np.percentile(df, [2.5, 97.5]) * 100), dd(o) * 100, dd(~o) * 100)
    P("  grandi − piccoli: %+.2f pt [%+.2f; %+.2f]; prima del 2024 %+.2f, dopo %+.2f" % r); esiti["P3"] = ok(r, 3)
    # P4
    P("P4 · rendimento a 12 ore verso il lato con più liquidazioni (squilibrio ≥ 20%), in %")
    imb = np.array([m[4] for m in M]); who = np.flatnonzero(np.abs(imb) >= 20); sg = np.sign(imb[who])
    x, c = sg * r12[who], sg * r12[NN[who]].mean(1)
    r = riga("principale", x - c, x, c, who, "%"); esiti["P4"] = ok(r, 0.10)
    # impressione
    lv = [([d for d, _, s in M[a][2] if s][:3], [d for d, _, s in M[a][3] if s][:3]) for a in range(n)]
    tocco = lambda a, L: any(UP[a, 23] >= d for d in L[0]) or any(DN[a, 23] >= d for d in L[1])
    x = np.array([tocco(a, lv[a]) for a in range(n)], float)
    c = np.array([np.mean([tocco(a, lv[b]) for b in NN[a][:40]]) for a in range(n)])
    P("Impressione · almeno uno dei 6 livelli mostrati toccato entro 24 ore, contro i 6 livelli di altri giorni simili")
    riga("descrittivo", x - c, x, c, np.arange(n))
    P(f"ESITI {asset}: " + ", ".join(f"{k} {'passa' if v else 'non passa'}" for k, v in esiti.items()))
    return out


def main():
    N = 4
    with ProcessPoolExecutor(N) as ex:
        out = []
        maps = {a: sum(ex.map(_maps, [(a, p, N) for p in range(N)]), []) for a in ("BTCUSDT", "ETHUSDT")}
        for o in ex.map(asset_run, maps, maps.values()):
            out += o
    txt = "\n".join(out).strip() + "\n"
    print(txt)
    Path(__file__).with_name("risultati.txt").write_text(txt)


if __name__ == "__main__":
    main()
