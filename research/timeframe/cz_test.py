"""Domanda 2 (PREREG): flusso perp aggregato Binance + Bybit + OKX (Coinalyze) dentro W3.2 al posto del solo Binance."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "dati_nuovi"))
from radar import weekly as W
from radar.features import _z
import motore as M

cz = pd.read_csv(HERE / "cz/cz_storico.csv", parse_dates=["date"])
out = []

def agg_pf14z(asset, exs=("binance", "bybit", "okx")):
    x = cz[(cz.asset == asset) & cz.ex.isin(exs)].copy()
    x["delta"] = 2 * x.bv - x.v
    g = x.pivot_table(index="date", columns="ex", values=["delta", "v"])
    full = g["v"].notna().all(axis=1)                      # solo giorni con tutti gli exchange
    dl, vv = g["delta"].sum(axis=1).where(full), g["v"].sum(axis=1).where(full)
    pf14 = dl.rolling(14).sum() / vv.rolling(14).sum()
    return _z(pf14, 180), (g["delta"].div(g["v"]))

def run(f, start, end):
    r = W.simulate(f[f.index <= end], start=start)
    e = r["equity"]; yrs = (e.index[-1] - e.index[0]).days / 365.25
    cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1; dd = (e / e.cummax() - 1).min()
    pn = [t["pnl"] for t in r["trades"]]
    return dict(fin=round(e.iloc[-1]), cd=round(cagr / abs(dd), 2), dd=round(dd * 100, 1), n=len(pn) + bool(r["open"]),
                wr=round(100 * np.mean([p > 0 for p in pn])) if pn else None)

END = "2026-11-24"
PER = {"intero": ("2021-07-01", END), "IS": ("2021-07-01", "2022-12-31"), "OOS": ("2023-01-01", END)}
res = []
for asset in ("BTC", "ETH"):
    f = M.frame(asset)
    z, share = agg_pf14z(asset)
    zb = f["pf14z"]
    j = pd.DataFrame({"bn": zb, "ag": z}).dropna()
    j = j[j.index >= "2021-01-01"]
    out.append(f"{asset}: z aggregato vs Binance dal 2021: correlazione {j.bn.corr(j.ag):.3f}, segno opposto {((j.bn > 0) != (j.ag > 0)).mean()*100:.1f}% dei giorni")
    lf_b, lf_a = W.live_flow(f), W.live_flow(f.assign(pf14z=z.reindex(f.index)))
    wb = pd.DataFrame({"b": lf_b.resample("W-SUN").last(), "a": lf_a.resample("W-SUN").last()}).dropna()
    wb = wb[wb.index >= "2021-07-01"]
    out.append(f"   domeniche dal 07/2021 con segno del flusso diverso: {((wb.b > 0) != (wb.a > 0)).sum()} su {len(wb)}")
    fa = f.copy(); fa["pf14z"] = z.reindex(f.index)
    for per, (s, e) in PER.items():
        rb, ra = run(f, s, e), run(fa, s, e)
        res.append(dict(asset=asset, periodo=per, **{f"W32_{k}": v for k, v in rb.items()}, **{f"AGG_{k}": v for k, v in ra.items()}))
df = pd.DataFrame(res); df.to_csv(HERE / "cz_risultati.csv", index=False)
out.append("\n" + df.to_string(index=False))
ok = all((r.AGG_cd > r.W32_cd) and (r.AGG_dd >= r.W32_dd - 2) and ((r.AGG_wr or 0) >= (r.W32_wr or 0)) for r in df[df.periodo == "intero"].itertuples()) \
     and all(r.AGG_cd >= r.W32_cd for r in df[df.periodo != "intero"].itertuples())
out.append(f"\nVERDETTO PREREG (migliora: CAGR/DD più alto, DD non peggiore di 2 punti, WR non più basso su BTC ed ETH; IS e OOS non peggiori): {'PASSA' if ok else 'NON PASSA'}")
# descrittivo: rapporto volumi per exchange (BTC, ultimo anno) e quota del volume
x = cz[(cz.date >= "2025-12-01")].groupby(["asset", "ex"])["v"].sum().unstack()
out.append("\nQuota del volume perp negli ultimi 12 mesi (%):\n" + (x.div(x.sum(axis=1), axis=0) * 100).round(1).to_string())
txt = "\n".join(out); print(txt); open(HERE / "cz_riassunto.txt", "w").write(txt + "\n")
