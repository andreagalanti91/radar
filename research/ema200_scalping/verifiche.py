"""Controlli descrittivi dopo gli esiti: orari veri del Nasdaq, costi, mesi, frequenza di un mese come quello del post."""
import json, pickle, e as E, numpy as np, pandas as pd
D = pickle.load(open(E.K / "op_2026.pkl", "rb")) | {"NQ": pickle.load(open(E.K / "op_2018.pkl", "rb"))["NQ"]}; out = {}
def f(n, o): r = E.riass(o); print(f"{n:34s} op {r['n']:5d} vinte {100*r['vinte']:.0f}% lordo {r['R_lordo']:+.3f} (t {r['t_lordo']:+.1f}) netto {r['R']:+.3f} (t {r['t']:+.1f}) somma {100*r['somma']:+.1f}% conto {r['conto']:.0f} calo {100*r['calo']:.0f}% verdi {100*r['giorni_verdi']:.0f}%"); out[n] = r; return r
z = E.Mer("QQQ"); ny = pd.DatetimeIndex(pd.to_datetime(z.t * 60, unit="s", utc=True)).tz_convert("America/New_York"); ap = np.asarray((ny.hour != 17) & (ny.dayofweek != 5) & ~((ny.dayofweek == 4) & (ny.hour >= 17)) & ~((ny.dayofweek == 6) & (ny.hour < 18)))
o = D["QQQ"]["regola"]; f("QQQ come provato", o); f("  di cui a mercato aperto", o[ap[o.e]]); f("  di cui a mercato chiuso", o[~ap[o.e]])
q = E.Mer("QQQ*", z.t[ap], np.c_[z.O, z.H, z.L, z.C][ap], z.g[ap], z.m[ap], z.y[ap], "qqq"); w = q.corri(2026, 2026); r = f("QQQ solo orari del future", w); cs = [E.caso(q, w, s) for s in range(200)]; out["QQQ solo orari del future"]["p_caso"] = float((1 + sum(c >= r["R"] for c in cs)) / 201); print("   p contro il caso", out["QQQ solo orari del future"]["p_caso"], "caso medio", np.mean(cs)); w["ora"] = pd.to_datetime(q.t[w.e] * 60, unit="s"); w["ora_u"] = pd.to_datetime(q.t[w.u] * 60, unit="s"); w.to_pickle(E.K / "qqq_orari.pkl")
c = o.copy(); ex = np.where(c.mot == 2, .0002, .0005) + .0005; c["netto"] = c.lordo - ex; c["per"] = c.r + .001; f("QQQ con costi Binance", c)
for m, x in w.groupby(w.ora.dt.month): r = E.riass(x); print("   mese", m, r["n"], f"vinte {100*r['vinte']:.0f}% somma {100*r['somma']:+.2f}% conto {r['conto']:.0f}")
n = D["NQ"]["regola"]; gg = (n.groupby("g").netto.sum() > 0).values.astype(int); fi = np.convolve(gg, np.ones(14, int), "valid"); print("giorni NQ", len(gg), "verdi", gg.mean(), "| finestre di 14 giorni con almeno 12 verdi", (fi >= 12).mean()); out["finestre"] = dict(giorni=len(gg), verdi=float(gg.mean()), quota=float((fi >= 12).mean()))
# anche in dollari come nel post: rischio fisso, mesi in utile
R = n.assign(R=n.netto / n.per, M=pd.to_datetime("2017-01-01") + pd.to_timedelta(n.g, unit="D")); me = R.groupby(R.M.dt.to_period("M")).R.sum(); print("mesi NQ", len(me), "in utile", (me > 0).sum(), "mese migliore R", me.max(), "mesi >= +11R", (me >= 11).sum()); out["mesi"] = dict(n=len(me), utile=int((me > 0).sum()), massimo=float(me.max()))
print("vinte che servono per il pari NQ:", round(float(((n.per) / (n.per + n["T"] - .86 / n.p)).mean()), 3)); g0 = n[n.groupby("g").cumcount() == 0]; g1 = n[n.groupby("g").cumcount() == 1]; f("NQ prima operazione del giorno", g0); f("NQ seconda operazione", g1)
k = n.copy(); k["netto"] = k.lordo; k["per"] = k.r; f("NQ senza costi", k)
json.dump(out, open("verifiche.json", "w"), indent=1)
