"""Controlli e composizione «solo con stop e obiettivo» (a posteriori, descrittiva)."""
import json, numpy as np, pandas as pd, c as Z, u as U
OR = {a: Z.F[a]["orig"] for a in U.NOMI}; out = {}
def lista(nomi): return pd.concat([pd.DataFrame({k: OR[a][k] for k in "edrxS"}).assign(st=a) for a in nomi])
for nome, N in (("stop e obiettivo", ["swing 4h", "swing 1h", "Infraday"]), ("tutte originali", U.NOMI)):
    v = sum(Z.ore(OR[a])[0] for a in N); z = sum(Z.ore(OR[a])[1] for a in N)
    if nome == "tutte originali": v = v + Z.opzioni()[0]
    c1 = Z.mis(v, Z.A_)["calo"]; f = 10 / c1; x, y = Z.mis(v * f, Z.A_), Z.mis(v * f, Z.B_); s = pd.Series(v * f, Z.T)[Z.B_].resample("W").sum().values; t = s.mean() / s.std(ddof=1) * len(s) ** .5; r = np.random.default_rng(1); b = np.array([s[(r.integers(0, len(s) - 4, len(s) // 4)[:, None] + np.arange(4)).ravel()].sum() / 1454 for _ in range(4000)])
    q = lista(N); q["y"] = U.anno(q.e, Z.t0); q["g"] = 100 * f * q.r / q.S; w = q[q.y >= 2023]; g100 = 100 / y["al_giorno"]; h = Z.storie(v * f * g100, Z.B_)
    out[nome] = dict(rischio=100 * f, prima=x, dopo=y, t=float(t), int90=[float(np.quantile(b, a)) for a in (.05, .95)], op_anno=float(len(w) / 3.98), vinte=float((w.g > 0).mean()), senza5=float(w.g.sort_values()[:-5].sum() / 1454), costi_doppi=float((w.g - 100 * f * U.CO / w.S).sum() / 1454), ultimi2=float((y["anni"][2025] + y["anni"][2026]) / 723), leva=float(np.quantile(z[z > 0], .99) * f / 1e4), leva_max=float(z.max() * f / 1e4), rischio100=100 * f * g100, calo100=y["calo"] * g100, storie100=h, stop100=Z.mis(Z.stop100(v * f * g100, Z.B_), Z.B_), cap100=1e6 / y["al_giorno"], operazioni=float(w.g.sum() / 1454))
    d = out[nome]; print(nome, {k: (round(a, 3) if isinstance(a, float) else a) for k, a in d.items() if k not in ("prima", "dopo", "stop100")}); print("  2018-22", round(x["al_giorno"], 2), "$/g | 2023-26", round(y["al_giorno"], 2), "calo", round(y["calo"], 1), "mesi", round(y["mesi_utile"], 2), "peggior mese", round(y["peggior_mese"]), {**{a: round(b) for a, b in x["anni"].items()}, **{a: round(b) for a, b in y["anni"].items()}}, "stop100:", round(d["stop100"]["al_giorno"], 1), round(d["stop100"]["calo"]), round(d["stop100"]["giorni_utile"], 2))
json.dump(out, open(U.Q / "controlli.json", "w"), indent=1, ensure_ascii=False)
