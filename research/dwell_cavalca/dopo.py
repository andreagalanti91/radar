"""Controlli a posteriori (dichiarati tali in RISULTATI.md): non cambiano il giudizio."""
import json, numpy as np, studio as S; M = S.M
z, td, E = S.prepara(); z.da = int(np.flatnonzero(z.anno >= 2018)[0]); St, T = S.dist(E); PE = ((2018, 2022), (2023, 2026), (2025, 2026), (2026, 2026), (2018, 2026)); J = {}
f = lambda x, o: [[s[k] for k in ("n", "vinte", "fine", "calo", "t")] for s in (S.sunto(z, x, o, a, b) for a, b in PE)]
k = (E[:, 8] > 0) & (E[:, 5] >= .03); xb = np.c_[E[:, :3], St, T]
def inf(k): x = xb[k]; o = S.corri(z, td[20], x, "doppio", 1.); i = M.scelti(x, o, np.ones(len(x), bool)); return x[i], o[i]
J["infraday (uscite degli avvisi)"] = f(*inf(k))
for n in S.NN:
    v = td[n][E[:, 0].astype(int) // 1440] * E[:, 1]
    for a, s in ((1, "a favore"), (-1, "contro")): J[f"infraday {s} {n}"] = f(*inf(k & (v == a)))
rng = np.random.default_rng(11)
for v in ((20, 0, "tendenza"), (20, 0, "insegue 3%"), (50, 0, "insegue 5%"), (50, .03, "insegue 5%")):
    x, o = S.una(z, td, E, St, T, *v); J[str(v)] = f(x, o); J[str(v) + " anni"] = {a: S.sunto(z, x, o, a, a)["fine"] for a in range(2018, 2027)}
    for d, s in ((1, "long"), (-1, "short")): q = x[:, 1] == d; J[f"{v} {s}"] = f(x[q], o[q])
    B = np.array([[S.sunto(z, *S.caso(z, td, v[0], v[2], x[:, 3:5], int(len(x) * 1.35), rng), a, b)["fine"] for a, b in PE] for _ in range(100)]); J[str(v) + " caso"] = [np.median(B, 0).round().tolist(), [round(100 * float((a[2] > B[:, i]).mean())) for i, a in enumerate(J[str(v)])]]
for a, b in J.items(): print(a, b)
json.dump(J, open(S.Q / "dopo.json", "w"), indent=1)
