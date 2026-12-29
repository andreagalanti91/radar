"""Descrittivo: «+100 $ e stop fino a mezzanotte» sul piano prudente swing + Infraday (rischio 67 $)."""
import json, c as Z, u as U
o = {}
for nm, N, ris in (("swing + Infraday", ("swing 4h", "swing 1h", "Infraday"), 67), ("solo swing", ("swing 4h", "swing 1h"), 91)):
    v = sum(Z.ore(Z.F[a]["orig"])[0] for a in N) * ris / 100
    for s in (None, 100., 200., 300.):
        w = v if s is None else Z.stop100(v, Z.B_, s); x, y = Z.mis(w, Z.A_), Z.mis(w, Z.B_); o[f"{nm} {s}"] = (x, y); print(nm, "stop", s, "2018-22", round(x["al_giorno"], 2), "2023-26", round(y["al_giorno"], 2), "calo", round(y["calo"], 1), "giorni >=100", round(100 * y["giorni_100"], 1), "% in utile", round(100 * y["giorni_utile"]), "perdita", round(100 * y["giorni_perdita"]), "peggior giorno", round(y["peggior_giorno"]))
json.dump(o, open(U.Q / "freno.json", "w"), indent=1)
