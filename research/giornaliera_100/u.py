"""Uscite e filtro sugli ingressi BTC già creati (Addendum 1). Uso: u.py segnali | scelta | prova"""
import itertools, json, pickle, sys; from pathlib import Path; from statistics import NormalDist; import numpy as np, pandas as pd
Q = Path(__file__).resolve().parent; K = Q / "cache"; R_ = Q.parent; G = 1440; CO = .0014; FU = .0003
SL = (.02, .03, .04, .06, .08, .1); TP = (.03, .05, .07, .1, .15); GG = (3, 7, 21); GW = (7, 21, 60); FI = ("nessuno", "non contro", "a favore"); NOMI = ["swing 4h", "swing 1h", "migrazione", "Infraday", "W3.2"]
def prezzi():
    k = np.load(R_ / "dwell_strategia2/cache/BTCUSDT_1m.npz"); x = k["x"][:, :4].astype(float); c = pd.Series(x[:, 3]).ffill().values
    return int(k["t0"]), *(np.where(np.isfinite(x[:, j]), x[:, j], c) for j in range(4))
def stato(t0, n):
    """Verso della W3.2 a ogni minuto (dal giorno dopo il segnale)."""
    s = np.zeros(n, np.int8); W = pd.read_csv(R_ / "w32_ufficiale/tab_operazioni_2018.csv")
    for r in W.itertuples(): a = mi(r.entrata) - t0; b = n if r.uscita == "aperta" else mi(r.uscita) - t0; s[max(a, 0):b] = 1 if r.verso == "long" else -1
    return s
def mi(t): return int(pd.Timestamp(t).value // 60_000_000_000)
def segnali():
    """Infraday: il tocco avviene dentro il minuto e, quindi si rientra all'apertura del minuto dopo. e = minuto d'ingresso (indice nell'archivio), d = verso, e per le originali r = netto, x = minuto d'uscita, S = distanza stop."""
    t0, O, H, L, C = prezzi(); n = len(O); F = {}; sys.path[:0] = [str(R_ / "range_swing"), str(R_ / "dwell_schemi")]; import rs
    D = rs.Dati(rs.carica()); Z = mi(D.idx[0]) - t0
    for nm, tf, c in (("swing 4h", "4h", (1, 3, 2, 0, 2)), ("swing 1h", "1h", (1, 15, 5, 0, 2))): a, b = (D.una(tf, 3, c, "2018-01-01", "2026-12-24", s) for s in (1, 0)); F[nm] = dict(e=Z + a.e.values * 15, d=a.lato.values, orig=dict(e=Z + b.e.values * 15, d=b.lato.values, r=b.r.values, x=Z + (b.x.values + 1) * 15, S=b.sd.values))
    import h; g0 = int(pd.Timestamp(h.Mon("BTC").g0).value // 60_000_000_000) - t0; v = pickle.load(open(R_ / "dwell_nuove/cache/ops.pkl", "rb"))["BTC"][(4, (5, 1, 1))]; F["migrazione"] = dict(e=g0 + v["e"], d=v["s"], orig=dict(e=g0 + v["e"], d=v["s"], r=v["r"], x=g0 + v["x"], S=v["S"]))
    v = pickle.load(open(R_ / "dwell_revisione/cache/V.pkl", "rb"))["BTC"]["1,5%", ""]; F["Infraday"] = dict(e=g0 + v["e"] + 1, d=v["d"], orig=dict(e=g0 + v["e"], d=v["d"], r=v["r"], x=g0 + v["x"], S=v["per"]))
    W = pd.read_csv(R_ / "w32_ufficiale/tab_operazioni_2018.csv"); d = np.where(W.verso == "long", 1., -1.); e = np.array([mi(t) - t0 for t in W.entrata]); x = np.array([n - 1 if t == "aperta" else mi(t) - t0 for t in W.uscita]); r = d * (W.prezzo_out / W.prezzo_in - 1).values - CO - FU * (d > 0) * (x - e) / G; F["W3.2"] = dict(e=e, d=d, orig=dict(e=e, d=d, r=r, x=x, S=np.full(len(e), .1), q=W.esposizione.values))
    v = [b for a, b in np.load(R_ / "setup_simili/cache/ops.npy", allow_pickle=True) if a == ("ampio", 2.5)][0]; v = v[v[:, 2] == 0]; F["simili"] = dict(e=(v[:, 1] - t0).astype(int), d=v[:, 3], orig=dict(e=(v[:, 1] - t0).astype(int), d=v[:, 3], r=v[:, 4], x=(v[:, 0] - t0).astype(int), S=np.full(len(v), .06)))
    for a, z in F.items():
        i = np.argsort(z["e"], kind="stable"); z["e"], z["d"] = z["e"][i].astype(int), z["d"][i].astype(float); o = z["orig"]; o["x"] = np.minimum(o["x"].astype(int), n - 1); print(a, "segnali", len(i), "operazioni originali", len(o["e"]), "media", round(100 * o["r"].mean(), 2), "% dal", pd.Timestamp((z["e"][0] + t0) * 60, unit="s"))
        q = o["d"] * (O[o["x"]] / O[np.minimum(o["e"].astype(int), n - 1)] - 1) - CO; print("   controllo prezzi: correlazione esito archiviato / prezzo di uscita", round(np.corrcoef(q, o["r"])[0, 1], 3))
    pickle.dump(F, open(K / "F.pkl", "wb"))
def esiti(P, e, d, gg):
    """(ingressi, stop, obiettivi, pari, durate) -> netto e minuto d'uscita. Stop prima dell'obiettivo nello stesso minuto; salto oltre lo stop = prezzo d'apertura."""
    t0, O, H, L, C = P; n = len(O); R = np.full((len(e), len(SL), len(TP), 2, len(gg)), np.nan); X = np.zeros(R.shape, int)
    for i, (a, s) in enumerate(zip(e, d)):
        b = min(a + gg[-1] * G, n - 1); p = O[a]; o = (O[a:b] / p - 1) * s; f = ((H if s > 0 else L)[a:b] / p - 1) * s; c = ((L if s > 0 else H)[a:b] / p - 1) * s; mf, mc = np.maximum.accumulate(f), -np.minimum.accumulate(c); m = len(f); fine = [min(g * G, m) for g in gg]
        if m < 2: continue
        kt = [int(np.searchsorted(mf, T)) for T in TP]
        for j, S in enumerate(SL):
            ks = int(np.searchsorted(mc, S)); u = int(np.searchsorted(mf, S)) + 1; kp = m
            if u < m: w = np.flatnonzero(c[u:] <= CO); kp = u + int(w[0]) if len(w) else m
            for pa in (0, 1):
                k0, liv = (kp, CO) if pa and u <= ks else (ks, -S)
                for t, T in enumerate(TP):
                    for g, z in enumerate(fine):
                        k = min(k0, kt[t]); 
                        if k >= z: k = z; r = (O[a + z] / p - 1) * s
                        elif k0 <= kt[t]: r = min(liv, o[k]) if k else liv
                        else: r = T
                        R[i, j, t, pa, g] = r - CO - FU * (s > 0) * k / G; X[i, j, t, pa, g] = a + k
    return R, X
def fila(e, x, ok):
    """Una posizione alla volta."""
    out, lib = [], -1
    for i in np.flatnonzero(ok):
        if e[i] >= lib: out.append(i); lib = x[i]
    return np.array(out, int)
def tsett(v, w):
    if len(v) < 5: return 0.
    _, i = np.unique(w, return_inverse=True); m = v.mean(); return float(m / max(np.sqrt((np.bincount(i, v - m) ** 2).sum()) / len(v), 1e-12))
def calo(r): c = 1 + np.cumsum(r); return float((np.maximum.accumulate(np.r_[1, c])[1:] - c).max()) if len(r) else 0.
anno = lambda e, t0: pd.DatetimeIndex(pd.to_datetime((np.asarray(e) + t0) * 60, unit="s")).year.values
def sett(e, t0): return (np.asarray(e) + t0 - 4 * G) // (7 * G)
def filtro(z, st, k): q = st[z["e"]] * z["d"]; return [np.ones(len(q), bool), q >= 0, q > 0][k]
def scelta():
    P = prezzi(); t0 = P[0]; st = stato(t0, len(P[1])); F = pickle.load(open(K / "F.pkl", "rb")); out, E = {}, {}
    for a in NOMI:
        z = F[a]; gg = GW if a == "W3.2" else GG; R, X = E[a] = esiti(P, z["e"], z["d"], gg); y = anno(z["e"], t0); w = sett(z["e"], t0); V = np.full((len(SL), len(TP), 2, 3, 3), np.nan); N_ = np.zeros(V.shape, int)
        for c in np.ndindex(*V.shape):
            j, t, pa, g, f = c; i = fila(z["e"], X[:, j, t, pa, g], filtro(z, st, f) & (y <= 2022)); N_[c] = len(i)
            if len(i) >= (10 if a == "W3.2" else 40): V[c] = tsett(R[i, j, t, pa, g] / SL[j], w[i])
        voto = np.full(V.shape, -9.)
        for c in np.ndindex(*V.shape):
            if np.isfinite(V[c]): j, t = c[:2]; q = [V[(a_, b_) + c[2:]] for a_, b_ in ((j, t), (j - 1, t), (j + 1, t), (j, t - 1), (j, t + 1)) if 0 <= a_ < len(SL) and 0 <= b_ < len(TP)]; voto[c] = np.nanmean(q)
        o = z["orig"]; k = anno(o["e"], t0) <= 2022; to = tsett(o["r"][k] / o["S"][k], sett(o["e"], t0)[k]); b = np.unravel_index(voto.argmax(), voto.shape); j, t, pa, g, f = map(int, b); out[a] = dict(cella=[j, t, pa, g, f], regola=f"stop {100*SL[j]:.0f}%, obiettivo {100*TP[t]:.0f}%, {'stop in pari' if pa else 'stop fermo'}, max {gg[g]} giorni, filtro W3.2 {FI[f]}", voto=float(voto[b]), n=int(N_[b]), t_originale=to, tiene="migliorata" if voto[b] > to else "originale", in_utile=float(np.nanmean(V > 0)))
        print(a, out[a])
    pickle.dump(E, open(K / "E.pkl", "wb")); json.dump(out, open(Q / "scelta_uscite.json", "w"), indent=1, ensure_ascii=False)
def nuova(a, F, E, st, sc): z = F[a]; R, X = E[a]; j, t, pa, g, f = sc[a]["cella"]; i = fila(z["e"], X[:, j, t, pa, g], filtro(z, st, f) & np.isfinite(R[:, j, t, pa, g])); return dict(e=z["e"][i], d=z["d"][i], r=R[i, j, t, pa, g], x=X[i, j, t, pa, g], S=np.full(len(i), SL[j]))
def riga(o, t0, a, b): k = (anno(o["e"], t0) >= a) & (anno(o["e"], t0) <= b); v = o["r"][k] / o["S"][k]; return dict(n=int(k.sum()), vinte=float((v > 0).mean()), R=float(v.mean()), t=tsett(v, sett(o["e"], t0)[k]), conto=float(1e4 * (1 + .01 * v.sum())), calo=100 * calo(.01 * v), media=float(100 * o["r"][k].mean()))
def prova():
    P = prezzi(); t0 = P[0]; st = stato(t0, len(P[1])); F, E = (pickle.load(open(K / f"{x}.pkl", "rb")) for x in "FE"); sc = json.load(open(Q / "scelta_uscite.json")); T = {}; ps = []
    for a in NOMI: n, o = nuova(a, F, E, st, sc), F[a]["orig"]; T[a] = {k: {p: riga(v, t0, *q) for p, q in (("2018-22", (2018, 2022)), ("2023-26", (2023, 2026)), ("2026", (2026, 2026)))} for k, v in (("originale", o), ("migliorata", n))}; ps.append((1 - NormalDist().cdf(T[a]["migliorata"]["2023-26"]["t"]), a))
    T["simili"] = dict(originale={p: riga(F["simili"]["orig"], t0, *q) for p, q in (("2023-26", (2023, 2026)), ("2026", (2026, 2026)))}); mx = 0
    for i, (p, a) in enumerate(sorted(ps)): mx = max(mx, min(1, p * (5 - i))); n, o = (T[a][k]["2023-26"] for k in ("migliorata", "originale")); T[a]["holm"] = mx; T[a]["migliora"] = bool(n["R"] > max(0, o["R"]) and n["calo"] <= o["calo"])
    for a, x in T.items():
        print(a, sc.get(a, {}).get("regola", ""), "| Holm", x.get("holm"), "migliora", x.get("migliora"))
        for k in ("originale", "migliorata"):
            for p, v in x.get(k, {}).items(): print(f"   {k:11s}{p} op {v['n']:4d} vinte {100*v['vinte']:.0f}% media {v['media']:+.2f}% R {v['R']:+.3f} t {v['t']:+.2f} conto a rischio 1% {v['conto']:.0f} calo {v['calo']:.1f}%")
    json.dump(T, open(Q / "prova_uscite.json", "w"), indent=1, ensure_ascii=False)
if __name__ == "__main__": globals()[sys.argv[1]]()
