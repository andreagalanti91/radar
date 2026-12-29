"""Regole di giornata: dati, operazioni, scelta, prova (PREREG.md). Uso: g.py dati | scelta | prova"""
import json, pickle, sys; from pathlib import Path; from multiprocessing import Pool; from statistics import NormalDist; import numpy as np, pandas as pd
Q = Path(__file__).resolve().parent; K = Q / "cache"; S = Path("/tmp/claude-0/s/531790966300/scratchpad"); N = 390; SC = 41.47
VAR = [("prima candela", k) for k in (5, 15, 30)] + [("rottura apertura", k) for k in (5, 15, 30)] + [("zona di rumore", k) for k in (1., 1.5)] + [("ultima mezz'ora", k) for k in (0, 1)] + [("notte", k) for k in (0, 1)] + [("ieri", 0)] + [("gap", k) for k in ("chiude", "segue")]
def matrice(n, t, x, costo):
    """Giorni x 390 minuti: O H L C V. Minuti mancanti riempiti con l'ultima chiusura; sessioni con meno di 180 minuti scartate."""
    ny = pd.DatetimeIndex(pd.to_datetime(np.asarray(t, "int64") * 60, unit="s", utc=True)).tz_convert("America/New_York"); m = np.asarray(ny.hour * 60 + ny.minute) - 570; g = np.asarray((ny.tz_localize(None).normalize() - pd.Timestamp("2015-01-01")).days); k = (m >= 0) & (m < N) & np.asarray(ny.dayofweek < 5); u, i = np.unique(g[k], return_inverse=True)
    A = np.full((5, len(u), N), np.nan); A[:, i, m[k]] = np.asarray(x, float)[k].T; ok = (np.isfinite(A[3]).sum(1) >= 180) & np.isfinite(A[3][:, :5]).all(1); A, u = A[:, ok], u[ok]; C = pd.DataFrame(A[3]).ffill(axis=1).values
    for j in range(3): A[j] = np.where(np.isfinite(A[j]), A[j], C)
    fin = np.array([np.nonzero(np.isfinite(r))[0][-1] for r in A[3]]); A[3] = C; A[4] = np.nan_to_num(A[4]); d = pd.Timestamp("2015-01-01") + pd.to_timedelta(u, "D"); rot = np.asarray(pd.Series(d).dt.month % 3 == 0) & np.asarray((pd.Series(d).dt.day >= 8) & (pd.Series(d).dt.day <= 21)) & (costo == "nq")
    pickle.dump(dict(A=A, d=d, fin=fin, rot=rot, costo=costo), open(K / f"{n}.pkl", "wb")); print(n, len(d), d[0].date(), d[-1].date(), "sessioni corte", int((fin < 380).sum()))
def dati():
    q = lambda f: f.to_numpy(); D = pd.concat([pd.read_parquet(f) for f in sorted((S / "nq").glob("*.parquet"))]).drop_duplicates("timestamp"); matrice("NQ", q(D.timestamp).astype("datetime64[m]").astype("int64"), np.c_[q(D.open), q(D.high), q(D.low), q(D.close), q(D.volume)], "nq")
    D = pd.read_pickle(S / "qqq.pkl"); matrice("QQQ", q(D.t) // 60000, D[list("ohlcv")].to_numpy(), "qqq"); sys.path.insert(0, str(Q.parent / "dwell_schemi")); import h; from q import m as mm
    for a in ("BTC", "ETH"):
        e = np.load(Q.parent / f"ema200_scalping/cache/{a}.npz"); k = np.load(mm.K / f"{a}USDT_1m.npz"); v = np.zeros(len(e["t"])); j = e["t"] - int(k["t0"]); o = j < len(k["x"]); v[o] = np.nan_to_num(k["x"][j[o], 4]); v[~o] = 1.; matrice(a, e["t"], np.c_[e["x"], v], "cripto")
class M:
    def __init__(z, n, D=None):
        D = D or pickle.load(open(K / f"{n}.pkl", "rb")); z.n = n; z.O, z.H, z.L, z.C, z.V = D["A"]; z.d, z.fin, z.rot, z.k = D["d"], D["fin"], D["rot"], D["costo"]; g = len(z.d); z.cl = z.C[np.arange(g), z.fin]; z.pc = np.r_[np.nan, z.cl[:-1]]; z.y = np.asarray(z.d.year); z.w = np.asarray((z.d - pd.Timestamp("2015-01-05")).days) // 7
        z.r = z.cl / z.O[:, 0] - 1; z.vo = pd.Series(np.abs(z.r)).rolling(14).mean().shift(1).values * 1.25; mv = np.abs(z.C / z.O[:, :1] - 1); z.rum = pd.DataFrame(mv).rolling(14).mean().shift(1).values; tp = (z.H + z.L + z.C) / 3; z.vw = np.cumsum(tp * z.V, 1) / np.maximum(np.cumsum(z.V, 1), 1e-9)
        z.ph, z.pl = (np.r_[np.nan, f(a, 1)[:-1]] for f, a in ((np.max, z.H), (np.min, z.L)))
    def costo(z, p): return .0007 if z.k == "cripto" else (.305 + .25) / (p * (SC if z.k == "qqq" else 1))
    def tieni(z, g, e, s, S_, T=None):
        """Da apertura del minuto e fino a stop, obiettivo o fine sessione: (e, prezzo, uscita, prezzo, verso)."""
        f = z.fin[g]; p = z.O[g, e]; con, fav = (z.L[g, e:f + 1], z.H[g, e:f + 1]) if s > 0 else (z.H[g, e:f + 1], z.L[g, e:f + 1]); ks = (con - S_) * s <= 0; kt = (fav - T) * s >= 0 if T is not None else np.zeros_like(ks); k = np.nonzero(ks | kt)[0]
        if len(k): j = e + k[0]; x = (S_ if j == e or (z.O[g, j] - S_) * s > 0 else z.O[g, j]) if ks[k[0]] else T; return e, p, j, x, s
        return e, p, f, z.C[g, f], s
    def giorno(z, g, fam, k):
        """Operazioni del giorno g. Usa solo candele già chiuse per decidere."""
        O, H, L, C, f = z.O[g], z.H[g], z.L[g], z.C[g], z.fin[g]; pc = np.nan if z.rot[g] else z.pc[g]
        if fam == "prima candela":
            s = np.sign(C[k - 1] - O[0]); S_ = L[:k].min() if s > 0 else H[:k].max(); return [z.tieni(g, k, s, S_)] if s and (O[k] - S_) * s > 0 else []
        if fam == "rottura apertura":
            a, b = H[:k].max(), L[:k].min(); j = np.nonzero((C[k:f - 15] > a) | (C[k:f - 15] < b))[0]
            if not len(j): return []
            e = k + j[0] + 1; s = 1 if C[e - 1] > a else -1; S_ = b if s > 0 else a; return [z.tieni(g, e, s, S_)] if (O[e] - S_) * s > 0 else []
        if fam == "zona di rumore":
            if not np.isfinite(z.rum[g, 0]): return []
            su, giu = (max(O[0], pc), min(O[0], pc)) if np.isfinite(pc) else (O[0], O[0]); U, B = su * (1 + k * z.rum[g]), giu * (1 - k * z.rum[g]); out, pos, e, p = [], 0, 0, 0.
            for t in range(29, f - 1, 30):
                c = C[t]; q = pos
                if pos > 0 and c < max(U[t], z.vw[g, t]) or pos < 0 and c > min(B[t], z.vw[g, t]): q = 0
                if q == 0: q = 1 if c > U[t] and c > z.vw[g, t] else -1 if c < B[t] and c < z.vw[g, t] else 0
                if q != pos:
                    if pos: out.append((e, p, t + 1, O[t + 1], pos))
                    pos, e, p = q, t + 1, O[t + 1]
            if pos: out.append((e, p, f, C[f], pos))
            return out
        if fam == "ultima mezz'ora":
            if f < 385 or not np.isfinite(pc): return []
            s = np.sign(C[29] / pc - 1); return [(360, O[360], f, C[f], s)] if s and (not k or np.sign(C[359] / C[329] - 1) == s) else []
        if fam == "notte":
            if g == 0 or z.rot[g] or z.rot[g - 1] or (z.d[g] - z.d[g - 1]).days > 4 or (k and z.r[g - 1] >= 0): return []
            return [(0, z.pc[g], 0, O[0], 1)]
        if fam == "ieri":
            a, b = z.ph[g], z.pl[g]
            if z.rot[g] or not np.isfinite(a) or not b < O[0] < a: return []
            j = np.nonzero((C[:f - 15] > a) | (C[:f - 15] < b))[0]; me = (a + b) / 2
            if not len(j): return []
            e = j[0] + 1; s = 1 if C[e - 1] > a else -1; return [z.tieni(g, e, s, me)]
        if not np.isfinite(pc) or not np.isfinite(z.vo[g]) or abs(O[0] / pc - 1) < .25 * z.vo[g]: return []
        s = np.sign(O[0] - pc); p = O[1]; return ([z.tieni(g, 1, -s, p + (O[0] - pc), pc)] if (p - pc) * s > 0 else []) if k == "chiude" else ([z.tieni(g, 1, s, pc)] if (p - pc) * s > 0 else [])
    def serie(z, fam, k):
        """Rendimento netto e lordo di ogni giorno (quota del valore della posizione) e operazioni."""
        T = [z.giorno(g, fam, k) for g in range(len(z.d))]; l = np.array([sum((x / p - 1) * s for e, p, u, x, s in t) for t in T]); c = np.array([sum(z.costo(p) + z.costo(x) for e, p, u, x, s in t) for t in T]); return l - c, l, T
def tsett(v, w):
    if len(v) < 5: return 0.
    _, i = np.unique(w, return_inverse=True); m = v.mean(); return float(m / max(np.sqrt((np.bincount(i, v - m) ** 2).sum()) / len(v), 1e-12))
def tutte(n):
    z = M(n); return n, {v: z.serie(*v) for v in VAR}
def carica():
    f = K / "serie.pkl"
    if not f.exists():
        with Pool(4) as p: pickle.dump(dict(p.map(tutte, ("NQ", "QQQ", "BTC", "ETH"))), open(f, "wb"))
    return pickle.load(open(f, "rb"))
nome = lambda n, v: f"{n} · {v[0]} {v[1]}"
def stat(z, x, k):
    r, l, T = x; h = np.array([len(t) > 0 for t in T]) & k; v = r[h]; g = k.sum(); return dict(giorni=int(g), op=int(sum(len(T[i]) for i in np.nonzero(k)[0])), vinti=float((v > 0).mean()) if len(v) else 0., netto=float(v.mean()) if len(v) else 0., lordo=float(l[h].mean()) if len(v) else 0., t=tsett(v, z.w[h]), somma=float(v.sum()), sharpe=float(r[k].mean() / max(r[k].std(), 1e-12) * np.sqrt(252)))
def scelta():
    D = carica(); fin = []; R = {}
    for n in ("NQ", "BTC", "ETH"):
        z = M(n); k = z.y <= 2021; st = {v: stat(z, D[n][v], k) for v in VAR}; R[n] = {nome(n, v): s for v, s in st.items()}
        for v, s in st.items(): print(f"{nome(n, v):32s} giorni {s['op']:5d} vinti {100*s['vinti']:.0f}% lordo {1e4*s['lordo']:+6.1f} netto {1e4*s['netto']:+6.1f} pb t {s['t']:+.2f} Sharpe {s['sharpe']:+.2f}")
        for fam in dict.fromkeys(v[0] for v in VAR): b = max((v for v in VAR if v[0] == fam), key=lambda v: st[v]["t"]); fin.append((st[b]["t"], n, b))
    fin = [x for x in sorted(fin, key=lambda x: -x[0]) if x[0] > 1][:5]; print("finaliste", fin); json.dump(dict(scelta=R, finaliste=[(n, *v) for _, n, v in fin]), open(Q / "scelta.json", "w"), indent=1)
def prova():
    D = carica(); fin = [(a, (b, c)) for a, b, c in json.load(open(Q / "scelta.json"))["finaliste"]]; out = {}; rng = np.random.default_rng(0); ps = []
    for n, v in fin:
        z = M(n); k = z.y >= 2022; s = stat(z, D[n][v], k); r, l, T = D[n][v]; h = np.array([len(t) > 0 for t in T]) & k; c = (l - r)[h]; caso = np.array([(l[h] * rng.choice((-1, 1), h.sum()) - c).mean() for _ in range(500)]); s["p"] = 1 - NormalDist().cdf(s["t"]); s["p_caso"] = float((1 + (caso >= s["netto"]).sum()) / 501); s["anni"] = {int(y): float(r[z.y == y].sum()) for y in np.unique(z.y)}
        if n == "NQ": q = M("QQQ"); s["2026"] = stat(q, D["QQQ"][v], q.y == 2026)
        out[nome(n, v)] = s; ps.append((s["p"], nome(n, v)))
    mx = 0
    for i, (p, a) in enumerate(sorted(ps)): mx = max(mx, min(1, p * (len(ps) - i))); out[a]["holm"] = mx; out[a]["passa"] = bool(out[a]["netto"] > 0 and mx <= .05 and out[a]["p_caso"] <= .05)
    for a, s in out.items(): print(f"{a:32s} op {s['op']} vinti {100*s['vinti']:.0f}% lordo {1e4*s['lordo']:+.1f} netto {1e4*s['netto']:+.1f} pb t {s['t']:+.2f} Holm {s['holm']:.3f} caso {s['p_caso']:.3f} Sharpe {s['sharpe']:+.2f} {'PASSA' if s['passa'] else 'no'} | anni", {y: round(100 * x, 1) for y, x in s["anni"].items()}, "| 2026:", {k: round(x, 4) for k, x in s.get("2026", {}).items()})
    json.dump(out, open(Q / "prova.json", "w"), indent=1)
if __name__ == "__main__": globals()[sys.argv[1]]()
