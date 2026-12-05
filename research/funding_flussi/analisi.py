"""Verifica storica (PREREG.md): la lettura oraria di funding e flusso perp stima meglio della giornaliera, a metà
settimana, la condizione di distribuzione di W3.2 della domenica? Sola lettura di radar/ (weekly_bars, build_features)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from radar.data import load_all
from radar.features import build_features
from radar import weekly as W

H = Path(__file__).resolve().parent; C = H / "cache"
f = build_features(load_all()); f = f[f["close"].notna()]
w = W.weekly_bars(f)
fund_d = f["funding"].fillna(0)
pf = f["pf14z"]

# ---------------- funding: pagamenti 8h e tasso previsto ora per ora dall'indice di premio 1h
p8 = pd.read_csv(C / "fund8h.csv", parse_dates=["t"]); p8["t"] = p8["t"].dt.round("h")
p8 = p8.groupby("t")["rate"].last()
pr = pd.read_csv(C / "prem1h.csv", parse_dates=["t"]).set_index("t")["c"]

def predicted(t):
    """Tasso previsto al tempo t per il prossimo pagamento: premi orari chiusi del periodo in corso pesati 1..k (formula Binance)."""
    P0 = t.floor("8h"); x = pr[(pr.index >= P0) & (pr.index < t)]
    if len(x) == 0:     # appena dopo un pagamento: si usa l'ultimo periodo completo
        x = pr[(pr.index >= P0 - pd.Timedelta(hours=8)) & (pr.index < P0)]
    k = np.arange(1, len(x) + 1); pavg = float((x.values * k).sum() / k.sum())
    return pavg + float(np.clip(W.FUND_HOT * 0 + 0.0001 - pavg, -0.0005, 0.0005))

# controllo della ricostruzione: periodo completo (8 premi orari) contro il pagamento vero
chk = []
for P in p8.index[(p8.index >= "2021-01-01")][::5]:
    x = pr[(pr.index >= P - pd.Timedelta(hours=8)) & (pr.index < P)]
    if len(x) == 8:
        k = np.arange(1, 9); pv = (x.values * k).sum() / k.sum()
        chk.append(abs(pv + np.clip(0.0001 - pv, -0.0005, 0.0005) - p8[P]))
print(f"ricostruzione funding da premio 1h: errore medio {np.mean(chk):.2e}, p95 {np.percentile(chk,95):.2e} (n={len(chk)})")

# ---------------- flusso perp orario (2021 dall'archivio, dal 2022 data/taker_1h.csv)
k21 = pd.read_csv(C / "perp1h_2021.csv", parse_dates=["t"]).set_index("t")[["v", "tb"]]
t1h = pd.read_csv(ROOT / "data/taker_1h.csv", parse_dates=["t"]).set_index("t")[["perp_vol", "perp_taker"]]
t1h.columns = ["v", "tb"]
hp = pd.concat([k21[k21.index < "2022-01-01"], t1h[t1h.index >= "2022-01-01"]]).dropna()
hp["d"] = 2 * hp["tb"] - hp["v"]
chkv = hp["v"].resample("D").sum().reindex(f.index).dropna()
rel = (chkv / f["perp_vol"].reindex(chkv.index) - 1).abs()
print(f"volume perp orario sommato contro giornaliero: scarto mediano {rel.median():.2%}, giorni {len(rel)}")
pdel, pvol, pf14 = f["perp_delta"], f["perp_vol"], f["perp_flow14"]

def pf_partial(D, t, src_shift=pd.Timedelta(0)):
    """pf14z del giorno D stimato con le ore chiuse fino a t (ore prese da t - src_shift: placebo)."""
    a, b = D - src_shift, t - src_shift
    x = hp[(hp.index >= a) & (hp.index < b)]
    if len(x) == 0:
        return np.nan
    win = slice(D - pd.Timedelta(days=13), D - pd.Timedelta(days=1))
    num = pdel.loc[win].sum() + x["d"].sum(); den = pvol.loc[win].sum() + x["v"].sum()
    val = num / den
    hist = pf14.loc[D - pd.Timedelta(days=179): D - pd.Timedelta(days=1)].dropna()
    s = pd.concat([hist, pd.Series([val])])
    return (val - s.mean()) / s.std()

# ---------------- posizione W3 per settimana
tr = pd.read_csv(ROOT / "research/weekly_w3_trades.csv", parse_dates=["ingresso", "uscita"])
side = pd.Series(0, index=w.index)
for _, r in tr.iterrows():
    E = r["ingresso"]; X = r["uscita"] if pd.notna(r["uscita"]) else w.index[-1] + pd.Timedelta(days=1)
    side[(side.index >= E + pd.Timedelta(days=6)) & (side.index <= X - pd.Timedelta(days=1))] = 1 if r["lato"] == "long" else -1

CHECK = {"mer 12": (4, 12), "gio 12": (3, 12), "ven 12": (2, 12), "sab 12": (1, 12), "sab 20": (1, 20), "dom 12": (0, 12)}
weeks = w.index[(w.index >= "2021-01-10") & (w.index <= "2026-11-29")]
rows = []
for S in weeks:
    days = pd.date_range(S - pd.Timedelta(days=6), S)
    flow_days = [S - pd.Timedelta(days=k) for k in (3, 2, 1)]
    truth = w.loc[S]
    for name, (back, hr) in CHECK.items():
        D = S - pd.Timedelta(days=back); t = D + pd.Timedelta(hours=hr); y = D - pd.Timedelta(days=1)
        # G-pers
        g_f = fund_d.loc[D - pd.Timedelta(days=7): y].mean()
        g_fl = pf.loc[D - pd.Timedelta(days=3): y].mean()
        # G-proj
        kn = [fund_d[d] for d in days if d < D]; m = 7 - len(kn)
        gp_f = (sum(kn) + m * fund_d[y]) / 7
        gp_fl = np.mean([pf[d] if d < D else pf[y] for d in flow_days])
        est = {"G-pers": (g_f, g_fl), "G-proj": (gp_f, gp_fl)}
        for lab, sh in (("O-proj", pd.Timedelta(0)), ("Placebo", pd.Timedelta(days=7))):
            paid = [p8.get(D + pd.Timedelta(hours=h) - sh, np.nan) for h in (0, 8, 16) if D + pd.Timedelta(hours=h) <= t]
            r_t = predicted(t - sh)
            rem = 3 * len([d for d in days if d >= D]) - len(paid)
            o_f = (sum(kn) + np.nansum(paid) + rem * r_t) / 7
            pp = pf_partial(D, t, sh) if D in flow_days or D < flow_days[0] else np.nan
            if D > flow_days[-1]:
                o_fl = gp_fl     # domenica: i tre giorni del flusso sono già chiusi
            else:
                fill = pp if not np.isnan(pp) else pf[y]
                o_fl = np.mean([pf[d] if d < D else fill for d in flow_days])
            est[lab] = (o_f, o_fl)
        # controllo dell'approssimazione (non una variante): tasso del periodo in corso perfetto (pagamento vero successivo a t)
        nxt = t.floor("8h") + pd.Timedelta(hours=8)
        paid = [p8.get(D + pd.Timedelta(hours=h), np.nan) for h in (0, 8, 16) if D + pd.Timedelta(hours=h) <= t]
        rem = 3 * len([d for d in days if d >= D]) - len(paid)
        est["O-oracolo"] = ((sum(kn) + np.nansum(paid) + rem * p8.get(nxt, np.nan)) / 7, est["O-proj"][1])
        for lab, (ef, efl) in est.items():
            rows.append({"S": S, "check": name, "est": lab, "fund7": ef, "flow": efl, "t_fund7": truth["fund7"],
                         "t_flow": truth["flow"], "t_dl": bool(truth["dist_long"]), "t_ds": bool(truth["dist_short"]),
                         "side": int(side[S])})
R = pd.DataFrame(rows)
R["dl"] = (R["fund7"] > W.FUND_HOT) & (R["flow"] < 0)
R["ds"] = (R["fund7"] < W.FUND_COLD) & (R["flow"] > 0)
R["e_dl"] = R["dl"] != R["t_dl"]; R["e_ds"] = R["ds"] != R["t_ds"]
R["e_cond"] = R["e_dl"] | R["e_ds"]
R["e_hot"] = (R["fund7"] > W.FUND_HOT) != (R["t_fund7"] > W.FUND_HOT)
R["e_cold"] = (R["fund7"] < W.FUND_COLD) != (R["t_fund7"] < W.FUND_COLD)
R["e_flow"] = np.sign(R["flow"]) != np.sign(R["t_flow"])
R["ae_f"] = (R["fund7"] - R["t_fund7"]).abs()
R["e_pos"] = np.where(R["side"] > 0, R["e_dl"], np.where(R["side"] < 0, R["e_ds"], np.nan))
R["per"] = np.where(R["S"] < "2024-01-01", "2021-23", "2024-oggi")
R.to_csv(H / "settimane.csv", index=False)

order = list(CHECK)
def tab(g):
    return g.groupby(["check", "est"]).agg(n=("e_cond", "size"), err_cond=("e_cond", "sum"), err_dl=("e_dl", "sum"),
            err_ds=("e_ds", "sum"), err_pos=("e_pos", "sum"), err_hot=("e_hot", "sum"), err_cold=("e_cold", "sum"),
            err_flow=("e_flow", "sum"), mae_fund7_e5=("ae_f", lambda x: round(x.mean() * 1e5, 2))).reindex(order, level=0)
out = []
for per, g in [("tutto", R)] + list(R.groupby("per")):
    t = tab(g); t.insert(0, "periodo", per); out.append(t)
T = pd.concat(out); T.to_csv(H / "risultati.csv")
pd.set_option("display.width", 200); print(T.to_string())
wk = R[(R.check == "dom 12") & (R.est == "G-pers")]
print("settimane", len(wk), "dist_long vere", wk.t_dl.sum(), "dist_short vere", wk.t_ds.sum(),
      "settimane in posizione", (wk.side != 0).sum(), "long", (wk.side > 0).sum(), "short", (wk.side < 0).sum())
print("dist del lato in posizione vere:", ((wk.side > 0) & wk.t_dl).sum() + ((wk.side < 0) & wk.t_ds).sum())
print("settimane con fund7>HOT:", (wk.t_fund7 > W.FUND_HOT).sum(), " fund7<COLD:", (wk.t_fund7 < W.FUND_COLD).sum())
