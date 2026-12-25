import sys, json, numpy as np, s
if __name__ == "__main__":
    A = s.Archivio(); T = {}; rng = np.random.default_rng(7); print("momenti", len(A.t), {j: int((A.m == j).sum()) for j in (0, 1)}, flush=True); n0 = len(A.e[0]); base = {}
    for no in s.SET:
        R, ch = A.esiti(no); I = A.vicini(ch); q = np.flatnonzero((A.anno >= 2021) & (I[:, -1] >= 0)); la, mu, tt, pw = s.decide(R, I, q)
        v = np.where(la > 0, R[0][q, 2] == 2, R[1][q, 2] == 2); f = np.quantile(pw, [0, .2, .4, .6, .8, 1]); print(f"\n{no}: decisioni {len(q)}; taratura probabilità detta -> avvenuta:", " ".join(f"{pw[z].mean()*100:.0f}->{v[z].mean()*100:.0f}%" for z in [(pw >= a) & (pw <= b) for a, b in zip(f[:-1], f[1:])]))
        net = np.where(la > 0, R[0][q, 0], R[1][q, 0]); print("  correlazione media detta/avvenuta", round(float(np.corrcoef(mu, net)[0, 1]), 3)); caso = {x: [] for x in s.SOG}
        for x in s.SOG: base[(no, x)] = s.opera(A, R, q, la, tt, x)
        for z in range(300):
            k = [int(rng.integers(360, n - 360)) for n in (n0, len(A.t) - n0)]; Rz = [np.concatenate([np.roll(r[:n0], k[0], 0), np.roll(r[n0:], k[1], 0)]) for r in R]; l2, _, t2, _ = s.decide(Rz, I, q)      # archivio con esiti spostati nel tempo: i simili non dicono piu' nulla
            for x in s.SOG: o = s.opera(A, R, q, l2, t2, x); caso[x].append(o[:, 4].mean() if len(o) else 0.)
        for x in s.SOG:
            O = base[(no, x)]; c = s.conto(O, s.SET[no][0]); u = O[:, 4].mean() if len(O) else 0; pv = (1 + sum(w >= u for w in caso[x])) / 301; b, e = (s.conto(O[O[:, 2] == j], s.SET[no][0]) for j in (0, 1)); L = O[:, 3] > 0
            print(f"  soglia {x}: {c['n']} op ({c['n']/6:.0f}/anno) vinte {c['wr']*100:.0f}% conto {c['fine']:.0f} calo {c['dd']*100:.1f}% PF {c['pf']:.2f} anni+ {c['anni']} | BTC {b['fine']:.0f} ETH {e['fine']:.0f} | media {u*1e4:+.1f} pb (caso {np.mean(caso[x])*1e4:+.1f}) p {pv:.3f} | long {O[L,4].mean()*1e4:+.0f} ({L.sum()}) short {O[~L,4].mean()*1e4:+.0f} ({(~L).sum()})", flush=True); T[f"{no}|{x}"] = dict(c, p=pv, btc=b["fine"], eth=e["fine"], media=u * 1e4, caso=float(np.mean(caso[x]) * 1e4))
    json.dump(T, open(s.Q / "cache/ris.json", "w"), default=float); np.save(s.Q / "cache/ops.npy", np.array([(k, v) for k, v in base.items()], dtype=object), allow_pickle=True)
