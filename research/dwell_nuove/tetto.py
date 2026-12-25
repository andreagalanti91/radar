"""Migrazione: obiettivo massimo 15% e periodo contato dall'ingresso."""
import controlli, pickle, numpy as np, d, o
X = pickle.load(open(d.Q / "cache/ops.pkl", "rb")); M = {a: d.Mon(a) for a in ("BTC", "ETH")}
def ent(t, y, z=M["BTC"]): g = z.gg.year.values[np.minimum(t["e"] // 1440, len(z.gg) - 1)]; return o.taglia(t, g >= y)
def prima(t, y, z=M["BTC"]): return o.taglia(t, z.gg.year.values[np.minimum(t["e"] // 1440, len(z.gg) - 1)] < y)
def f(z, tp): E = d.f4(z, (5, 1, 1)); E["T"][:] = tp; return o.esiti(z, E)
if __name__ == "__main__":
    print("partenze uguali", M["BTC"].g0, M["ETH"].g0)
    for tp in (9., .15): t = o.unisci([f(z, tp) for z in M.values()]); a, b = o.conto(ent(t, 2018)), o.conto(ent(t, 2021)); print("obiettivo", tp, "2018-26", round(a["fine"]), f"calo {a['dd']*100:.1f} PF {a['pf']:.2f} vinte {a['wr']*100:.0f}% n {a['n']}", "2021-26", round(b["fine"]), f"calo {b['dd']*100:.1f}", "toccati", int((t["mot"] == 2).sum()))
    O = d.insieme(X["BTC"], X["ETH"]); R = o.impara(O)
    for k in (4, 6, 8): t = ent(R[k][0], 2021); c = o.conto(t); print(d.NOMI[k], "imparato, ingressi dal 2021:", round(c["fine"]), "n", c["n"], f"calo {c['dd']*100:.1f} t {o.stat(t)[1]:.2f}")
    t = ent(O[4, (5, 1, 1)], 2018); i = np.argsort(-t["r"])[:5]; print("migliori", [(str(t["a"][j]), int(t["anno"][j]), round(float(t["r"][j]), 3)) for j in i]); k = np.ones(len(t["r"]), bool); k[i] = False; print("senza le 5 migliori", round(o.conto(o.taglia(t, k))["fine"]))
