"""Tutti i livelli Dwell di BTC adesso: oggi (10 giorni) + memoria (60 giorni), età dell'ultimo tocco, tocchi e forza."""
import sys, json; sys.path[:0] = ["/home/user/radar"]
import numpy as np, pandas as pd, ds, dl_levels as dl
from radar import range_carta as R
ora = pd.Timestamp.now("UTC").tz_localize(None); d = R.piena(R.candele("BTC", "15m", 75 * 96, ora)); d = d[d.index >= d.index[0].normalize() + pd.Timedelta(days=1)]; P = d.close.iloc[-1]; b = dl.griglia(.001)
def liv(fine): w = d[(d.index >= fine - pd.Timedelta(days=10)) & (d.index < fine)]; return dl.dwell_levels(w.low.values, w.high.values, w.q.values), w
g0 = ora.normalize(); oggi, w = liv(g0); k, t, v = dl.profili(w.low.values, w.high.values, w.q.values, b); pr = dl.profilo_usato(t, v); T = []; visti = {}
for h in range(0, 61):
    f = g0 - pd.Timedelta(days=h)
    if f - pd.Timedelta(days=10) < d.index[0]: break
    for x in liv(f)[0]:
        q = round(float(x), 1); visti.setdefault(q, [f, f, 0]); visti[q][0] = f; visti[q][2] += 1
for q in sorted(visti, key=lambda q: visti[q][1], reverse=True):
    if all(abs(q / y - 1) >= .006 for y in T): T.append(q)
print("ora", ora, "prezzo", P)
for q in sorted(T, reverse=True):
    if abs(q / P - 1) > .22: continue
    c = d[(d.low <= q * 1.001) & (d.high >= q * .999)]; u = c.index[-1] if len(c) else None; gg = (ora - u).total_seconds() / 86400 if u is not None else None
    print(f"{q:9.1f}  {(q/P-1)*100:+6.1f}%  {'OGGI' if q in [round(float(x),1) for x in oggi] else 'memoria'}  in lista {visti[q][0]:%d/%m}->{visti[q][1]:%d/%m} ({visti[q][2]} g)  ultimo tocco {u:%d/%m %H:%M} ({gg:.1f} g fa)  ore di permanenza 60g {len(c)/4:.0f}")
x = d[d.index >= "2026-12-01"].resample("1D").agg(dict(high="max", low="min", close="last")); print(x.round(0).T.to_string())
