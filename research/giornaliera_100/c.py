"""Conto unico da 10.000 $, solo BTC, guadagni non reinvestiti, valori ogni ora con posizioni aperte (Addendum 1)."""
import json, pickle, numpy as np, pandas as pd, u as U
P = U.prezzi(); t0, O, H, L, C = P; n = len(O) // 60 * 60; Ch = C[59:n:60]; T = pd.to_datetime((t0 + np.arange(59, n, 60)) * 60, unit="s"); nh = len(Ch); CAP = 1e4; F, E = (pickle.load(open(U.K / f"{x}.pkl", "rb")) for x in "FE"); sc = json.load(open(U.Q / "scelta_uscite.json")); st = U.stato(t0, len(O)); G0 = T.normalize()
def ore(o):
    """Guadagno ora per ora per 100 $ di rischio a operazione, e valore della posizione aperta."""
    v, z = np.zeros(nh), np.zeros(nh)
    for e, d, r, x, S in zip(o["e"].astype(int), o["d"], o["r"], o["x"].astype(int), o["S"]):
        q = 100 / S; a, b = e // 60, min(x // 60, nh - 1); p = O[e]; w = np.r_[(Ch[a:b] / p - 1) * d - U.CO / 2, r]; v[a:b + 1] += q * np.diff(np.r_[0, w]); z[a:b + 1] += q
    return v, z
def opzioni():
    B = pd.read_csv(U.R_ / "opzioni_studio/operazioni_B0r.csv"); v, z = np.zeros(nh), np.zeros(nh); h = lambda t: min((U.mi(t) - t0) // 60, nh - 1)
    for r in B.itertuples(): v[h(r.entra)] -= 100; v[h(r.esce)] += 100 * r.mult
    return v, z
Y = np.asarray(T.year); A_, B_ = (Y >= 2018) & (Y <= 2022), (Y >= 2023); giorno = np.asarray((G0 - pd.Timestamp("2017-10-01")).days)
def calo(v): c = np.r_[0, np.cumsum(v)]; return float((np.maximum.accumulate(c) - c).max())
def mis(v, k):
    d = np.bincount(giorno[k] - giorno[k].min(), v[k]); s = pd.Series(v[k], T[k]); m = s.resample("ME").sum(); an = s.resample("YE").sum(); return dict(al_giorno=float(d.mean()), totale=float(d.sum()), calo=100 * calo(v[k]) / CAP, giorni_utile=float((d > 0).mean()), giorni_perdita=float((d < 0).mean()), giorni_100=float((d >= 100).mean()), mesi_utile=float((m > 0).mean()), peggior_giorno=float(d.min()), peggior_mese=float(m.min()), anni={int(i.year): float(x) for i, x in an.items()}, sharpe=float(d.mean() / d.std() * 365 ** .5))
def storie(v, k, N=2000, bl=20, seme=0):
    d = np.bincount(giorno[k] - giorno[k].min(), v[k]); r = np.random.default_rng(seme); i = r.integers(0, len(d) - bl, (N, 19))[..., None] + np.arange(bl); s = CAP + np.cumsum(d[i].reshape(N, -1)[:, :365], 1); m = s.min(1); return dict(meta=float((m <= CAP / 2).mean()), zero=float((m <= 0).mean()), utile=float((s[:, -1] > CAP).mean()), calo_mediano=float(np.median((np.maximum.accumulate(np.c_[np.full(N, CAP), s], 1)[:, 1:] - s).max(1)) / CAP * 100))
def stop100(v, k, soglia=100.):
    """Appena la giornata tocca +100 $ si chiude tutto fino a mezzanotte UTC."""
    w = v.copy(); g = giorno; ini = np.r_[True, g[1:] != g[:-1]]; c = np.cumsum(v); base = np.repeat((c - v)[ini], np.diff(np.r_[np.flatnonzero(ini), nh])); q = pd.Series((c - base) >= soglia).groupby(g).cummax().values; ferma = np.r_[False, q[:-1]] & ~ini; w[ferma] = 0; return w
if __name__ == "__main__":
    orig = {a: ore(F[a]["orig"]) for a in F}; mig = {a: ore(U.nuova(a, F, E, st, sc)) for a in U.NOMI}; op = opzioni(); out = {}
    comp = {"scelta (2018-22)": [(mig if sc[a]["tiene"] == "migliorata" else orig)[a] for a in U.NOMI] + [op], "tutte originali": [orig[a] for a in U.NOMI] + [op], "originali senza opzioni": [orig[a] for a in U.NOMI], "tutte + simili": [orig[a] for a in F] + [op], "solo W3.2 + opzioni": [orig["W3.2"], op], "solo swing 4h + 1h": [orig["swing 4h"], orig["swing 1h"]]}
    print("una per una, rischio 100 $ a operazione"); K_ = {**orig, "opzioni": op}
    for a, (v, z) in K_.items(): x, y = mis(v, A_), mis(v, B_); print(f"  {a:12s} 2018-22 {x['al_giorno']:+.2f} $/g calo {x['calo']:.1f}% | 2023-26 {y['al_giorno']:+.2f} $/g calo {y['calo']:.1f}%")
    m = pd.DataFrame({a: pd.Series(v, T).resample("ME").sum() for a, (v, z) in K_.items()}); print("correlazioni mensili\n", m.corr().round(2).to_string())
    for a, L_ in comp.items():
        v, z = sum(x[0] for x in L_), sum(x[1] for x in L_); c1 = mis(v, A_)["calo"]; out[a] = {}
        print(f"\n== {a}: calo 2018-22 a 100 $ di rischio {c1:.1f}%")
        for dd in (10, 20, 30):
            f = dd / c1; x, y, s = mis(v * f, A_), mis(v * f, B_), storie(v * f, B_); out[a][dd] = dict(rischio=100 * f, prima=x, dopo=y, storie=s, leva=float(np.quantile(z[z > 0], .99) * f / CAP)); print(f"  calo voluto {dd}%: rischio {100*f:.0f} $ a op | 2018-22 {x['al_giorno']:+.1f} $/g | 2023-26 {y['al_giorno']:+.1f} $/g calo {y['calo']:.1f}% giorni +{100*y['giorni_utile']:.0f}/-{100*y['giorni_perdita']:.0f}% mesi in utile {100*y['mesi_utile']:.0f}% peggior giorno {y['peggior_giorno']:.0f} mese {y['peggior_mese']:.0f} | anni", {i: round(q) for i, q in y["anni"].items()}, f"| leva 99° {out[a][dd]['leva']:.1f}")
        f = 100 / mis(v, B_)["al_giorno"]; x, y, s, s1 = mis(v * f, A_), mis(v * f, B_), storie(v * f, B_), storie(v * f, A_ | B_); w = stop100(v * f, B_); ys = mis(w, B_); cap = y["calo"] / 10 * CAP; out[a]["100"] = dict(rischio=100 * f, prima=x, dopo=y, storie=s, storie_tutto=s1, leva=float(np.quantile(z[z > 0], .99) * f / CAP), stop=ys, capitale_calo10=max(y["calo"], x["calo"]) / 10 * CAP)
        print(f"  per 100 $/g: rischio {100*f:.0f} $ a op, calo 2023-26 {y['calo']:.0f}% (2018-22 {x['calo']:.0f}%), peggior giorno {y['peggior_giorno']:.0f}, leva {out[a]['100']['leva']:.1f}, un anno: metà conto {100*s['meta']:.0f}% azzerato {100*s['zero']:.0f}% (tutto il periodo {100*s1['meta']:.0f}/{100*s1['zero']:.0f}) | giorni ≥100 $ {100*y['giorni_100']:.0f}%\n     +100 e stop: {ys['al_giorno']:+.1f} $/g calo {ys['calo']:.0f}% giorni in utile {100*ys['giorni_utile']:.0f}% | capitale per calo 10%: {out[a]['100']['capitale_calo10']:.0f}")
    pickle.dump(dict(orig=orig, mig=mig, op=op, T=T), open(U.K / "conto.pkl", "wb")); json.dump(out, open(U.Q / "conto.json", "w"), indent=1, ensure_ascii=False)
