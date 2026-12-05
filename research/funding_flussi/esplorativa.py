"""ESPLORATIVA (fuori PREREG, non decide il verdetto): proiezione del funding con la media degli ultimi 3 pagamenti (24 ore)
invece del tasso istantaneo; flusso come O-proj. Serve solo a scegliere cosa mostrare nella card."""
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent
R = pd.read_csv(H / "settimane.csv", parse_dates=["S"])
p8 = pd.read_csv(H / "cache/fund8h.csv", parse_dates=["t"]); p8["t"] = p8["t"].dt.round("h"); p8 = p8.groupby("t")["rate"].last()
import sys; sys.path.insert(0, str(H.parents[1]))
from radar.data import load_all
from radar.features import build_features
f = build_features(load_all()); fund_d = f["funding"].fillna(0)
CHECK = {"mer 12": (4, 12), "gio 12": (3, 12), "ven 12": (2, 12), "sab 12": (1, 12), "sab 20": (1, 20), "dom 12": (0, 12)}
o = R[R.est == "O-proj"].copy()
vals = []
for _, r in o.iterrows():
    S = r.S; back, hr = CHECK[r.check]; D = S - pd.Timedelta(days=back); t = D + pd.Timedelta(hours=hr)
    days = pd.date_range(S - pd.Timedelta(days=6), S)
    kn = [fund_d[d] for d in days if d < D]
    paid = [p8.get(D + pd.Timedelta(hours=h), np.nan) for h in (0, 8, 16) if D + pd.Timedelta(hours=h) <= t]
    last3 = p8[p8.index <= t].iloc[-3:].mean()
    rem = 3 * len([d for d in days if d >= D]) - len(paid)
    vals.append((sum(kn) + np.nansum(paid) + rem * last3) / 7)
o["fund7"] = vals
HOT, COLD = 0.0009, -0.0003
o["e_cond"] = (((o.fund7 > HOT) & (o.flow < 0)) != o.t_dl) | (((o.fund7 < COLD) & (o.flow > 0)) != o.t_ds)
o["ae"] = (o.fund7 - o.t_fund7).abs() * 1e5
G = R[R.est == "G-proj"].groupby("check").agg(err=("e_cond", "sum"), mae=("ae_f", lambda x: x.mean() * 1e5))
X = o.groupby("check").agg(err=("e_cond", "sum"), mae=("ae", "mean"))
out = G.join(X, lsuffix="_Gproj", rsuffix="_O24h").reindex(list(CHECK)).round(2)
print(out.to_string()); out.to_csv(H / "esplorativa.csv")
