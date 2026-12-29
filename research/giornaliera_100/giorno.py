"""Un'operazione al giorno, +100 $ e stop (Addendum 2). Uso: giorno.py scelta | prova"""
import json, pickle, sys; from statistics import NormalDist; import numpy as np, pandas as pd, u as U
N_ = (5e3, 1e4, 2e4, 3e4); PE = (50., 100., 150., 200.); GOAL = 100.; G = 1440; ORE = ((0, "0"), (480, "8"), (870, "14:30"))
class B:
    def __init__(s, P=None):
        s.t0, O, H, L, C = P or U.prezzi(); s.n = len(O) // G; m = s.n * G; s.O, s.H, s.L, s.C = (x[:m].reshape(-1, G) for x in (O, H, L, C)); s.d = pd.to_datetime((s.t0 + np.arange(s.n) * G) * 60, unit="s"); s.y = np.asarray(s.d.year); s.w = np.asarray((s.d - pd.Timestamp("2017-09-25")).days) // 7
    def contesto(s, st, vm):
        s.st = st[:s.n * G].reshape(-1, G)[:, 0]; c = s.C[:, -1]; s.ieri = np.r_[0, np.sign(c / s.O[:, 0] - 1)[:-1]]; s.m20 = pd.Series(c).rolling(20).mean().shift(1).values; s.vm = vm; s.ph, s.pl = np.r_[np.nan, s.H.max(1)[:-1]], np.r_[np.nan, s.L.min(1)[:-1]]
    def ora(s, k, nome):
        p = s.O[:, k]; d = {"sempre long": np.ones(s.n), "W3.2": s.st.astype(float), "come ieri": s.ieri, "contro ieri": -s.ieri, "media 20 giorni": np.sign(np.nan_to_num(p - s.m20)), "VWAP del mese": np.sign(np.nan_to_num(p - s.vm[:, k]))}[nome]; return np.full(s.n, k), d
    def evento(s, nome):
        e, d = np.zeros(s.n, int), np.zeros(s.n)
        for g in range(1, s.n):
            C, m = s.C[g, :1319], None
            if nome == "ritracciamento W3.2":
                if s.st[g]: j = np.flatnonzero((C / s.O[g, 0] - 1) * s.st[g] <= -.01); m = (j[0], s.st[g]) if len(j) else None
            else:
                su, giu = np.flatnonzero(C > s.ph[g]), np.flatnonzero(C < s.pl[g]); a, b = (x[0] if len(x) else 9999 for x in (su, giu)); m = (min(a, b), 1 if a < b else -1) if min(a, b) < 9999 else None
                if m and nome == "rifiuto ieri": m = (m[0], -m[1])
                if m and nome == "rottura con W3.2" and m[1] != s.st[g]: m = None
            if m: e[g], d[g] = m[0] + 1, m[1]
        return e, d
    def tocchi(s, e0, dd, ok):
        e, d = np.zeros(s.n, int), np.zeros(s.n)
        for a, v in sorted(zip(e0[ok], dd[ok]))[::-1]:
            if a % G < 1320 and a // G < s.n: e[a // G], d[a // G] = a % G, v
        return e, d
    def esiti(s, e, d, co=(.0007, .0007, .0007)):
        """Guadagno netto in $ di ogni giorno per (posizione, perdita). co: costo in entrata, obiettivo, altre uscite."""
        R = np.zeros((s.n, len(N_), len(PE))); M = np.zeros(R.shape, np.int8)
        for g in np.flatnonzero(d):
            a, v = e[g], d[g]; p = s.O[g, a]; f = ((s.H if v > 0 else s.L)[g, a:] / p - 1) * v; c = ((s.L if v > 0 else s.H)[g, a:] / p - 1) * v; o = (s.O[g, a:] / p - 1) * v; mf, mc = np.maximum.accumulate(f), np.minimum.accumulate(c); fu = U.FU * (v > 0) * (G - a) / G; fine = (s.C[g, -1] / p - 1) * v
            for i, N in enumerate(N_):
                kt = np.searchsorted(mf, GOAL / N + co[0] + co[1] + fu)
                for j, X in enumerate(PE):
                    S = X / N - co[0] - co[2]
                    if S <= 0: R[g, i, j] = np.nan; continue
                    ks = np.searchsorted(-mc, S)
                    if ks <= kt and ks < len(f): R[g, i, j] = N * ((min(-S, o[ks]) if ks else -S) - co[0] - co[2]); M[g, i, j] = 1
                    elif kt < len(f): R[g, i, j] = GOAL; M[g, i, j] = 2
                    else: R[g, i, j] = N * (fine - co[0] - co[2] - fu); M[g, i, j] = 3
        return R, M
def regole(b):
    R = {f"{n}, ore {h}": b.ora(k, n) for n in ("sempre long", "W3.2", "come ieri", "contro ieri", "media 20 giorni", "VWAP del mese") for k, h in ORE}; R |= {n: b.evento(n) for n in ("rottura ieri", "rifiuto ieri", "rottura con W3.2", "ritracciamento W3.2")}
    sys.path.insert(0, str(U.R_ / "dwell_predittore")); import pr; t = pickle.load(open(pr.K / "TB.pkl", "rb"))["BTC"]; e0 = t["A"].astype(int) - b.t0 + 1; R["tocco Dwell qualsiasi"] = b.tocchi(e0, t["x"][:, 1], np.ones(len(e0), bool)); R["tocco Dwell medio o forte"] = b.tocchi(e0, t["x"][:, 1], t["grado"] >= 1); return R
def prepara():
    P = U.prezzi(); b = B(P); t0, O, H, L, C = P; m = b.n * G; x = np.nan_to_num(np.load(U.R_ / "dwell_strategia2/cache/BTCUSDT_1m.npz")["x"][:m, 4]); me = np.repeat(np.asarray(b.d.year * 12 + b.d.month), G); q = pd.DataFrame({"a": (H + L + C)[:m] / 3 * x, "v": x}).groupby(me).cumsum(); vm = np.r_[np.nan, (q.a / q.v).values[:-1]].reshape(-1, G); b.contesto(U.stato(t0, len(O)), vm); return b
def calo(v): c = np.r_[0, np.cumsum(v)]; return float((np.maximum.accumulate(c) - c).max())
def riga(b, r, M, k):
    v, m = r[k], M[k]; att = m > 0; s = pd.Series(v, b.d[k]); me = s.resample("ME").sum(); w = v[att]; vi, pe = w[w > 0], w[w <= 0]; return dict(giorni=int(k.sum()), op=int(att.sum()), centrati=float((m[att] == 2).mean()), vinti=float((w > 0).mean()), media_op=float(w.mean()), al_giorno=float(v.mean()), t=U.tsett(w, b.w[k][att]), calo=calo(v), mesi=float((me > 0).mean()), peggior_mese=float(me.min()), pari=float(-pe.mean() / (vi.mean() - pe.mean())), anni={int(i.year): float(x) for i, x in s.resample("YE").sum().items()})
def scelta():
    b = prepara(); R = regole(b); k = (b.y >= 2018) & (b.y <= 2022); T, E = {}, {}
    for a, (e, d) in R.items():
        r, M = E[a] = b.esiti(e, d); V = np.full(r.shape[1:], np.nan)
        for i, j in np.ndindex(*V.shape):
            q = k & (M[:, i, j] > 0)
            if q.sum() >= 100: V[i, j] = U.tsett(r[q, i, j], b.w[q])
        Z = np.array([[np.nanmean([V[x, y] for x, y in ((i, j), (i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= x < 4 and 0 <= y < 4]) if np.isfinite(V[i, j]) else -9 for j in range(4)] for i in range(4)]); i, j = np.unravel_index(Z.argmax(), Z.shape); x = riga(b, r[:, i, j], M[:, i, j], k); T[a] = dict(cella=[int(i), int(j)], voto=float(Z[i, j]), prima=x, positive=int(np.nansum(np.nanmean(r[k], 0) > 0)))
        print(f"{a:32s} pos. {N_[i]/1e3:.0f}k perdita {PE[j]:.0f} voto {Z[i,j]:+.2f} op {x['op']} a +100 {100*x['centrati']:.0f}% vinti {100*x['vinti']:.0f}% (pari {100*x['pari']:.0f}%) media {x['al_giorno']:+.1f} $/g calo {x['calo']:.0f} $ | celle positive {T[a]['positive']}/16")
    fin = sorted(T, key=lambda a: -T[a]["voto"])[:5]; print("finaliste", fin); json.dump(dict(tab=T, finaliste=fin), open(U.Q / "giornaliera_scelta.json", "w"), indent=1, ensure_ascii=False); pickle.dump((b, R, E), open(U.K / "Q.pkl", "wb"))
def prova():
    b, R, E = pickle.load(open(U.K / "Q.pkl", "rb")); J = json.load(open(U.Q / "giornaliera_scelta.json")); k = (b.y >= 2023) & (b.d < "2026-12-25"); out = {}; ps = []; rng = np.random.default_rng(0)
    for a, x in J["tab"].items(): i, j = x["cella"]; out[a] = riga(b, E[a][0][:, i, j], E[a][1][:, i, j], k); out[a]["positive"] = int(np.nansum(np.nanmean(E[a][0][k], 0) > 0))
    for a in J["finaliste"]:
        i, j = J["tab"][a]["cella"]; e, d = R[a]; att = d != 0; su, gi = (b.esiti(e, np.where(att, s, 0.))[0][:, i, j] for s in (1, -1)); z = [np.where(rng.random(b.n) < .5, su, gi)[k].mean() for _ in range(300)]; o = out[a]; o["p"] = 1 - NormalDist().cdf(o["t"]); o["p_caso"] = float((1 + sum(q >= o["al_giorno"] for q in z)) / 301); o["caso"] = float(np.mean(z)); m2 = riga(b, b.esiti(e, d, (.0006, .0002, .0006))[0][:, i, j], E[a][1][:, i, j], k); o["maker"] = m2["al_giorno"]; o["finalista"] = 1; ps.append((o["p"], a))
    mx = 0
    for i, (p, a) in enumerate(sorted(ps)): mx = max(mx, min(1, p * (5 - i))); out[a]["holm"] = mx; out[a]["passa"] = bool(out[a]["al_giorno"] > 0 and mx <= .05 and out[a]["calo"] <= 2000)
    for a, o in sorted(out.items(), key=lambda q: -q[1].get("finalista", 0)): i, j = J["tab"][a]["cella"]; print(f"{'*' if 'holm' in o else ' '}{a:30s} {N_[i]/1e3:.0f}k/-{PE[j]:.0f} op {o['op']} a +100 {100*o['centrati']:.0f}% vinti {100*o['vinti']:.0f}% (pari {100*o['pari']:.0f}%) {o['al_giorno']:+.1f} $/g t {o['t']:+.2f} calo {o['calo']:.0f} $ mesi {100*o['mesi']:.0f}% peggior mese {o['peggior_mese']:.0f} celle {o['positive']}/16", {y: round(v) for y, v in o["anni"].items()} if "holm" in o else "", {q: round(o[q], 3) for q in ("holm", "p_caso", "caso", "maker", "passa") if q in o})
    json.dump(out, open(U.Q / "giornaliera_prova.json", "w"), indent=1, ensure_ascii=False)
if __name__ == "__main__": globals()[sys.argv[1]]()
