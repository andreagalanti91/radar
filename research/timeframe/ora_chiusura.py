"""Esplorativo (trailing sulle chiusure giornaliere come W3.2) (fuori dal PREREG, suggerito dalla revisione): candela settimanale chiusa a ore diverse (ogni 4 ore, 42 fasi)."""
import sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "research" / "timeframe"))
import run as Rn, engine as E
rows = []
for per in ("BTC_2018", "BTC_2021", "ETH_2021", "BTC_OOS", "ETH_OOS"):
    asset, long_, s, e = Rn.PERIODI[per]
    u = Rn.units(asset, long_, "4h")
    full = pd.date_range(u.index[0], u.index[-1], freq="4h")      # 9 buchi del 2018–19: candele piatte, posizione = calendario
    u = u.reindex(full); c = u["close"].ffill()
    for k in ("open", "high", "low"): u[k] = u[k].fillna(c)
    u["close"] = c; u[["flow", "fund7"]] = u[["flow", "fund7"]].ffill(); u["fu"] = u["fu"].fillna(0)
    for ph in range(42):
        r = E.simulate(u, 42, ph, "a", "4h", start=s, end=e, best_daily=True); m = E.metrics(r)
        endpos = next(i for i in range(len(u)) if (i - ph) % 42 == 41)
        t = u.index[endpos] + pd.Timedelta(hours=4)        # istante di chiusura della candela
        rows.append(dict(periodo=per, chiusura=f"{['lun','mar','mer','gio','ven','sab','dom'][t.dayofweek]} {t.hour:02d}:00", **m))
d = pd.DataFrame(rows); d.to_csv(HERE / "ora_chiusura.csv", index=False)
out = []
for per, g in d.groupby("periodo", sort=False):
    g = g.sort_values("cd", ascending=False).reset_index(drop=True)
    dom = g[g.chiusura == "lun 00:00"]
    out.append(f"{per}: migliore {g.chiusura[0]} {g.cd[0]:.2f} · mediana {g.cd.median():.2f} · chiusura W3.2 (lun 00:00 = fine domenica) {dom.cd.iloc[0]:.2f}, posizione {dom.index[0]+1}/42")
txt = "\n".join(out); print(txt); open(HERE / "ora_chiusura.txt", "w").write(txt + "\n")
