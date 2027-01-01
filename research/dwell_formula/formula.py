"""Formule dei livelli Dwell: punteggio per prezzo e scelta dei picchi. Passo 1 del PREREG. Uso: formula.py <candele.pkl>"""
import sys, json, numpy as np, pandas as pd
B = .0005; NOMI = ("tempo", "estremi", "chiusure", "pivot", "ombre", "ombre*tempo", "bordi"); TF = {"1h": "1h", "4h": "4h", "1D": "1D"}; STORIA = {"90g": 90, "1a": 365, "3a": 1095, "tutto": 99999}
BERS = np.array([40700, 44270, 46362, 47850, 49568, 50637, 51674, 52411.]); SIG = .0015


def candele(k, tf): return k.resample(tf, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna().to_numpy()


def liscia(x, s):
    n = int(4 * s / B); w = np.exp(-.5 * (np.arange(-n, n + 1) * B / s) ** 2); return np.convolve(x, w / w.sum(), "same")


def coperte(a, b, e, n):
    """quante candele coprono ogni fascia, da ln a fino a ln b"""
    d = np.zeros(n + 1); i = np.clip(((a - e) / B).astype(int), 0, n); j = np.clip(((b - e) / B).astype(int) + 1, 0, n); np.add.at(d, i, 1); np.add.at(d, j, -1); return np.cumsum(d)[:n]


def punteggi(V, lo, hi):
    """V: o,h,l,c. Ritorna (prezzi, {nome: punteggio}) fra lo e hi, con un margine del 6% per le medie locali"""
    e, n = np.log(lo) - .06, int((np.log(hi / lo) + .12) / B); o, h, l, c = np.log(V).T; conta = lambda x: np.histogram(x, n, (e, e + n * B))[0].astype(float)
    t = coperte(l, h, e, n); u, g = np.maximum(o, c), np.minimum(o, c); om = coperte(u, h, e, n) + coperte(l, g, e, n)
    w = np.lib.stride_tricks.sliding_window_view; ph = h[3:-3][h[3:-3] >= w(h, 7).max(1)]; pl = l[3:-3][l[3:-3] <= w(l, 7).min(1)]
    z = int(.005 / B); m = liscia(t, .001); bo = np.abs(np.roll(m, -z) - np.roll(m, z)); bo[:z] = bo[-z:] = 0
    S = {"tempo": liscia(t, .001), "estremi": liscia(conta(h) + conta(l), SIG), "chiusure": liscia(conta(c), SIG), "pivot": liscia(conta(ph) + conta(pl), SIG), "ombre": liscia(om, .001), "ombre*tempo": liscia(np.sqrt(om * t), .001), "bordi": liscia(bo, .001)}
    return np.exp(e + (np.arange(n) + .5) * B), S


def livelli(p, s, lo, hi, quanti=16, dist=.012):
    q = int(.03 / B); med = np.convolve(s, np.ones(2 * q + 1) / (2 * q + 1), "same"); r = np.where(med > 0, s / np.where(med > 0, med, 1), 0); r = np.where((p >= lo) & (p <= hi), r, 0)
    pk = np.flatnonzero((r[1:-1] >= r[:-2]) & (r[1:-1] > r[2:]) & (r[1:-1] > 0)) + 1; out = []
    for i in pk[np.argsort(-r[pk], kind="stable")]:
        if all(abs(np.log(p[i] / x)) >= dist for x in out): out.append(p[i])
        if len(out) == quanti: break
    return np.sort(out)


def main():
    k = pd.read_pickle(sys.argv[1]); k = k[k.index < "2026-12-14"]; lo, hi = 39000, 54000; F = {}
    for tf in TF:
        for st, g in STORIA.items():
            V = candele(k[k.index >= k.index[-1] - pd.Timedelta(days=g)] if g < 9e4 else k, TF[tf]); p, S = punteggi(V, lo, hi)
            for n in NOMI: F[n, tf, st] = livelli(p, S[n], lo, hi)
    dist = lambda L, b: np.abs(np.log(b[:, None] / L[None])).min(1) if len(L) else np.ones(len(b)); ord_ = lambda b: max(((dist(L, b) <= .0025).sum(), -dist(L, b).mean()) for L in F.values())
    R = sorted(((int((dist(L, BERS) <= .0025).sum()), float(-100 * dist(L, BERS).mean()), *f, len(L)) for f, L in F.items()), reverse=True)
    for r in R[:12]: print(r)
    print("media delle 84: trovate %.2f" % np.mean([r[0] for r in R])); rng = np.random.default_rng(7); casi = []
    while len(casi) < 2000:
        b = np.sort(np.exp(rng.uniform(np.log(40000), np.log(53000), 8)))
        if np.diff(np.log(b)).min() >= .015: casi.append(ord_(b))
    v = R[0][0], R[0][1] / 100; casi = np.array(casi); pv = np.mean([(a, b) >= v for a, b in casi]); print("migliore a caso: media %.2f trovate" % casi[:, 0].mean(), "p =", pv)
    f = R[0][2:5]; L = F[f]; print("formula", f); print("livelli", L.round(0).tolist()); print({int(b): round(float(100 * (L[np.argmin(abs(L - b))] / b - 1)), 2) for b in BERS})
    json.dump({"classifica": R, "p": float(pv), "a_caso": float(casi[:, 0].mean()), "livelli": L.round(1).tolist()}, open("passo1.json", "w"), indent=0)


if __name__ == "__main__": main()
