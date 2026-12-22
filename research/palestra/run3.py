"""Palestra · terzo giro (PREREG-3.md): promozioni esigenti. Uso: python run3.py <cache>"""
import sys
import numpy as np, pandas as pd
import pal as P, run as R, run2 as Q


def mondo(cache):
    w, eq = P.versi_w32(); X, vix = P.carica(cache, "cry")
    for a in ("BTC", "ETH"):
        s = pd.read_csv(P.ROOT / f"research/w32_multi/data/{a}_spot_long.csv.gz", parse_dates=["date"], index_col="date"); s = s[s.index < X[a].index[0]]; s[["tbv", "funding", "oi"]] = np.nan; s["cl"] = "cry"; s["ok"] = True
        X[a] = pd.concat([s, X[a]])
    return P.indicatori(X, vix, w), eq


def titolari(T, su=.95, giu=.80, prud=30, minimo=40):
    """Per ogni segnale: la sua regola era titolare alla chiusura di quel giorno? E il registro delle promozioni."""
    ch = T.sort_values("fine"); y = np.clip(ch.R.to_numpy(), -1.5, 1.6); fine, reg = ch.fine.to_numpy(), ch.regola.to_numpy(); S, W, st, log, j = {}, {}, {}, [], 0; gg = pd.date_range(T.g.min(), T.g.max()); ok = np.zeros(len(T), bool); pg = T.groupby("g").indices; d = .5 ** (1 / P.META)
    for g in gg:
        for k in S: S[k] *= d; W[k] *= d
        while j < len(fine) and fine[j] <= g: S[reg[j]] = S.get(reg[j], 0) + y[j]; W[reg[j]] = W.get(reg[j], 0) + 1; j += 1
        for k in S:
            p = float(P.phi(S[k] / (W[k] + prud) * (W[k] + prud) ** .5 / 1.1)); n = st.get(k, False)
            if not n and p >= su and W[k] >= minimo or n and p < giu: st[k] = not n; log.append((g.date(), k, "titolare" if not n else "riserva", round(p, 3), round(W[k])))
        for i in pg.get(g, ()): ok[i] = st.get(T.regola.iat[i], False)
    return ok, log, {k: (round(S[k] / (W[k] + prud), 3), round(float(P.phi(S[k] / (W[k] + prud) ** .5 / 1.1)), 3), round(W[k])) for k in sorted(S)}


if __name__ == "__main__":
    X, eq = mondo(sys.argv[1]); T, E = P.tabella(X); T = T[~T.aperta].reset_index(drop=True); da, al = pd.Timestamp("2022-01-01"), pd.Timestamp("2026-12-21")
    def c(m, r=.015): t = T[m & (T.g >= da) & (T.g <= al)].copy(); t["pr"] = t.regola.ne("R3"); t = t.sort_values(["g", "pr"], kind="stable"); return Q.conto(t, E, X, r), t
    CU = {}
    for n, m in [("tutte", np.ones(len(T), bool)), ("R3 fissa", (T.regola == "R3").to_numpy())] + [(n, titolari(T, **k)[0]) for n, k in (("apprendimento 95%", {}), ("90%", dict(su=.9)), ("97,5%", dict(su=.975)), ("prudenza 15", dict(prud=15)), ("prudenza 60", dict(prud=60)))]:
        k, t = c(m); h = len(k) // 2; CU[n] = k; print(f"{n:18s}", {a: float(b) for a, b in P.misure(k).items()}, "segnali", len(t), "metà", round(100 * (k.iloc[h] - 1), 1), round(100 * (k.iloc[-1] / k.iloc[h] - 1), 1))
    ok, log, pag = titolari(T); print("\npromozioni e retrocessioni:"); [print("  ", *x) for x in log]; print("\npagella di oggi (media con prudenza, probabilità, operazioni pesate):"); [print("  ", k, *v) for k, v in pag.items()]
    t = T[ok & (T.g >= da)]; print("\nsegnali presi per regola:", t.groupby("regola").R.agg(["size", "mean"]).round(3).to_dict("index")); pd.DataFrame(CU).resample("W-SUN").last().round(4).to_csv("curve3.csv")
