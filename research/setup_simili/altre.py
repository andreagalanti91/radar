import json, numpy as np, s
A = s.Archivio(); rng = np.random.default_rng(11); n0 = len(A.e[0]); out = []
def carica(sy):
    z = np.load(s.DATI / f"{sy}USDT_1m.npz"); x = z["x"][:, :5].astype(float); t0 = int(z["t0"]); k = int(np.flatnonzero(~np.isnan(x[:, 3]))[0]); k += -(t0 + k) % 1440; x = x[k:]; t0 += k; c = x[:, 3]; c = c[np.maximum.accumulate(np.where(np.isnan(c), 0, np.arange(len(c))))]
    for j in range(3): x[:, j] = np.where(np.isnan(x[:, j]), c, x[:, j])
    x[:, 3] = c; x[:, 4] = np.nan_to_num(x[:, 4]); return t0, np.ascontiguousarray(x)
class M: pass
for no in ("ampio", "medio"):
    S, T, g = s.SET[no]; R, ch = A.esiti(no); tot = []; caso = []
    for sy in ("BNB", "SOL", "XRP", "LTC"):
        t0, x = carica(sy); e = s.istanti(t0, x); X = s.foto(t0, x, e); t = e + t0; an = t.astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970; I = np.full((len(e), s.K), -1, np.int32)
        for a in range(2021, 2027): rif = A.X[A.anno < a]; q = np.flatnonzero(an == a); I[q] = s.simili(s.norma(X[q], rif), t[q], s.norma(A.X, rif), A.t, ch, A.m) if len(q) else I[q]
        q = np.flatnonzero((an >= 2021) & (I[:, -1] >= 0)); m = M(); m.m = np.zeros(len(e), int); m.t = t; m.t0 = {0: t0}; m.anno = an; Rm = [s.esiti(x, e, la, S, T, g) for la in (1, -1)]
        la, mu, tt, pw = s.decide(R, I, q); O = s.opera(m, Rm, q, la, tt, 2.5); tot.append(O); c = s.conto(O, S); L = O[:, 3] > 0; cz = []
        for z in range(300): k = [int(rng.integers(360, n - 360)) for n in (n0, len(A.t) - n0)]; Rz = [np.concatenate([np.roll(r[:n0], k[0], 0), np.roll(r[n0:], k[1], 0)]) for r in R]; l2, _, t2, _ = s.decide(Rz, I, q); o = s.opera(m, Rm, q, l2, t2, 2.5); cz.append((o[:, 4].sum(), len(o)))
        caso.append(cz); print(f"{no} {sy}: {c['n']} op vinte {c['wr']*100:.0f}% conto {c['fine']:.0f} calo {c['dd']*100:.1f}% PF {c['pf']:.2f} anni+ {c['anni']} media {O[:,4].mean()*1e4:+.0f} pb | long {O[L,4].mean()*1e4:+.0f} ({L.sum()}) short {O[~L,4].mean()*1e4:+.0f} ({(~L).sum()})", flush=True); out.append([no, sy, c["n"], c["wr"], c["fine"], c["dd"], c["pf"]])
    A2 = np.concatenate(tot); u = A2[:, 4].mean(); z = np.array(caso).sum(0); mz = z[:, 0] / np.maximum(z[:, 1], 1); print(f"  insieme {len(A2)} op media {u*1e4:+.1f} pb, caso {mz.mean()*1e4:+.1f}, p {(1+(mz>=u).sum())/301:.3f}", flush=True); out.append([no, "insieme", len(A2), float((A2[:, 4] > 0).mean()), u * 1e4, float((1 + (mz >= u).sum()) / 301), mz.mean() * 1e4])
json.dump(out, open(s.Q / "cache/altre.json", "w"), default=float)
