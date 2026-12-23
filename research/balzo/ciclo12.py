"""Ciclo 12: book ogni 10 s raccolto dal vivo. Uso: python ciclo12.py CARTELLA_live"""
import sys, json, glob, numpy as np, pandas as pd
R = np.random.default_rng(12); r = []
for f in sorted(glob.glob(sys.argv[1] + "/2026*.jsonl")):
    for l in open(f):
        try: r.append(json.loads(l))
        except ValueError: pass
righe = []; print("letture", len(r))
for m in ("BTC", "ZEC"):
    d = pd.DataFrame([{"t": x["t"], **{k: x[m + ".perp"][k] for k in ("mid", "b0.25", "a0.25", "b1", "a1")}} for x in r if m + ".perp" in x])
    d.index = pd.to_datetime(d.t, unit="s"); d = d.resample("10s").last(); lp = np.log(d.mid)
    print(f"{m}: {d.mid.notna().sum()} letture, {d.mid.dropna().index[0]:%d/%m %H:%M}-{d.mid.dropna().index[-1]:%d/%m %H:%M} UTC, prezzo {d.mid.dropna().iloc[0]:.1f} -> {d.mid.dropna().iloc[-1]:.1f}, min {d.mid.min():.1f} max {d.mid.max():.1f}")
    for b in ("0.25", "1"):
        s = (d["b" + b] - d["a" + b]) / (d["b" + b] + d["a" + b]); s = s - s.shift(1).rolling("60min", min_periods=60).median()
        for h in (1, 5):
            y = lp.shift(-6 * h) - lp; z = pd.DataFrame({"s": s, "y": y}).dropna(); a, c = z.s.rank().to_numpy(), z.y.rank().to_numpy(); a = (a - a.mean()) / a.std(); c = (c - c.mean()) / c.std(); n = len(a)
            rho = float((a * c).mean()); sh = R.integers(180, n - 180, 2000); nul = np.array([(np.roll(a, k) * c).mean() for k in sh]); p = (1 + (abs(nul) >= abs(rho)).sum()) / 2001
            e = z[z.s.abs() >= z.s.abs().quantile(.9)]; righe.append(dict(moneta=m, fascia=b, minuti=h, n=n, rho=rho, p=p, nel_verso_pct=100 * float((np.sign(e.s) * e.y).mean())))
t = pd.DataFrame(righe).sort_values("p"); t["holm"] = np.minimum(1, np.maximum.accumulate(t.p.to_numpy() * np.arange(len(t), 0, -1))); print(t.round(4).to_string(index=False)); print("utile:", bool(((t.holm < .05) & (t.nel_verso_pct > .10)).any()))
