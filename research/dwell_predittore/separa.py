"""Contorno (a posteriori): tocchi approvati (previsione corretta >0) contro scartati, per grado e versione del modello, 2021-26, ogni tocco un caso."""
import json, pickle, numpy as np, pr as p, esegui as E, ogni_giorno as O
T = pickle.load(open(p.K / "T.pkl", "rb")); VG, V = (pickle.load(open(p.K / f, "rb")) for f in ("VG.pkl", "V.pkl")); VER = {"tutte le fonti, ogni giorno": O.correggi(T, VG["tutto"]), "tutte le fonti, ogni trimestre": p.correggi(T, V["tutto"]), "solo prezzo, ogni trimestre": p.correggi(T, V["prezzo"])}
def confronta(L, C, gr, a=2021, b=2026):
    c = lambda f: np.concatenate([f(t, v)[(t["grado"] == gr) & (t["y"] >= a) & (t["y"] <= b) & np.isfinite(v)] for t, v in zip(L, C)]); R, w, k = c(lambda t, v: t["R"]), c(lambda t, v: t["w"]), c(lambda t, v: v) > 0
    if k.sum() < 5 or (~k).sum() < 5: return dict(si=int(k.sum()), no=int((~k).sum()), R_si=float(R[k].mean()) if k.any() else 0, R_no=float(R[~k].mean()), g_si=0, g_no=0, t=0, p=1, t_si=0)
    f = np.where(k, (R - R[k].mean()) / k.sum(), -(R - R[~k].mean()) / (~k).sum()); _, i = np.unique(w, return_inverse=True); t = (R[k].mean() - R[~k].mean()) / np.sqrt((np.bincount(i, f) ** 2).sum()); return dict(si=int(k.sum()), no=int((~k).sum()), R_si=R[k].mean(), R_no=R[~k].mean(), g_si=(R[k] > 0).mean(), g_no=(R[~k] > 0).mean(), t=t, p=E.pv(t), t_si=p.h.tsett(R[k], w[k]))
if __name__ == "__main__":
    out = {}
    for n, c in VER.items():
        for gn, mo in (("BTC", ["BTC"]), ("altre", E.ALTRE)):
            for g, gr in ((2, "forte"), (1, "medio"), (0, "debole")):
                x = confronta([T[a] for a in mo], [c[a] for a in mo], g); out[f"{n} | {gn} | {gr}"] = x; print(f"{n:32s}{gn:6s}{gr:7s} approvati {x['si']:5d} {100*x['g_si']:2.0f}% {x['R_si']:+.3f} (t {x['t_si']:+.1f}) | scartati {x['no']:5d} {100*x['g_no']:2.0f}% {x['R_no']:+.3f} | diff t {x['t']:+.2f} p {x['p']:.4f}")
        t = T["BTC"]; o = p.opera(t, (t["grado"] == 2) & (np.nan_to_num(c["BTC"], nan=-9) > 0)); k = E.conto(o); out[f"{n} | conto"] = k; no = E.conto(p.opera(t, (t["grado"] == 2) & ~(np.nan_to_num(c["BTC"], nan=-9) > 0))); print("   conto approvati", {a: round(float(b), 3) for a, b in k.items()}, "| scartati", round(no["fine"]), round(no["dd"], 3))
    out["per moneta"] = {a: confronta([T[a]], [VER["tutte le fonti, ogni giorno"][a]], 2) for a in T}; print({a: (x["si"], round(x["R_si"], 3), x["no"], round(x["R_no"], 3)) for a, x in out["per moneta"].items()}); json.dump(out, open("separa.json", "w"), indent=1, default=float)
