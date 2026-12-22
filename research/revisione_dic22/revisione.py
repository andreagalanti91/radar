"""Revisione critica di W3.2 (22/12/2026): diagnosi descrittive, nessuna regola nuova. radar/weekly.py non si modifica.
Uso: python3 research/revisione_dic22/revisione.py   (circa un minuto) → revisione.txt"""
from __future__ import annotations

import contextlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research" / "premi")]
import pr_stat as T  # noqa: E402
import radar.data as D  # noqa: E402
from radar import weekly as W  # noqa: E402
from radar.features import build_features  # noqa: E402

out: list[str] = []


def p(*a) -> None:
    s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


@contextlib.contextmanager
def cambia(**k):
    old = {a: getattr(W, a) for a in k}
    for a, v in k.items(): setattr(W, a, v)
    try: yield
    finally:
        for a, v in old.items(): setattr(W, a, v)


def num(e: pd.Series) -> dict:
    e = e / e.iloc[0]; y = (e.index[-1] - e.index[0]).days / 365.25
    c = float(e.iloc[-1]) ** (1 / y) - 1; dd = float((e / e.cummax() - 1).min())
    return dict(finale=round(10000 * float(e.iloc[-1])), cagr=round(100 * c, 1), dd=round(100 * dd, 1), mar=round(c / abs(dd), 2) if dd else np.nan)


def riga(n, r):
    t = r["trades"]; a = num(r["equity"])
    p(f"  {n:<44} {a['finale']:>8} $  CAGR {a['cagr']:>5}%  DD {a['dd']:>6}%  MAR {a['mar']:>5}  chiusi {len(t):>2}  WR {100*np.mean([x['pnl']>0 for x in t]):.0f}%")


ft = build_features(D.load_all()); ft = ft[ft["close"].notna()]
old = pd.read_csv(ROOT / "research/w32_ufficiale/f_lungo.csv.gz", index_col=0, parse_dates=True)
fl = pd.concat([old[old.index < ft.index[0]], ft[[c for c in old if c in ft]]]).sort_index()
fl["pf14z"] = ft["pf14z"].reindex(fl.index).fillna(old["pf14z"].reindex(fl.index))
fl["funding"] = ft["funding"].reindex(fl.index).fillna(old["funding"].reindex(fl.index))
fe = build_features(D.load_asset("ETH")) if hasattr(D, "load_asset") else None
p("Dati fino al", ft.index[-1].date())

p("\nA. Numeri di oggi")
r18, r21 = W.simulate(fl, "2018-01-01"), W.simulate(ft)
riga("BTC dal 2018", r18); riga("BTC dal 2021", r21)
c = pd.read_csv(ROOT / "research/w32_ufficiale/f_tool.csv.gz", index_col=0, parse_dates=True)
j = c.index.intersection(ft.index)
p("  dati riscritti dopo il 24/11: giorni con pf14z diverso > 0,01:", int(((c.loc[j, "pf14z"] - ft.loc[j, "pf14z"]).abs() > .01).sum()),
  "· chiusure diverse:", int(((c.loc[j, "close"] - ft.loc[j, "close"]).abs() > .01).sum()))

p("\nB. Da dove viene il guadagno: motivo d'uscita e anni")
for n, tt in (("dal 2018", r18["trades"]),):
    d = pd.DataFrame(tt); d["log"] = np.log1p(d["pnl"]); d["anno"] = pd.to_datetime(d["exit"]).dt.year
    g = d.groupby(["side", "reason"])["log"].agg(["count", "sum"]); g["quota"] = (100 * g["sum"] / d["log"].sum()).round(0)
    p(g.to_string())
f7 = fl["funding"].fillna(0).rolling(7).mean()
p("  giorni con funding a 7 giorni > 0,0009 (soglia dell'uscita per distribuzione), per anno:",
  (f7["2019-10-01":] > W.FUND_HOT).groupby(f7["2019-10-01":].index.year).sum().to_dict())
p("  massimo annuo del funding a 7 giorni ×10^4:", (1e4 * f7["2019-10-01":].groupby(f7["2019-10-01":].index.year).max()).round(1).to_dict())
p("  ultima uscita per distribuzione:", max(t["exit"] for t in r18["trades"] if t["reason"] == "dist"))
p("\n  sensibilità della soglia di distribuzione (long)")
for h in (.0005, .0006, .0007, .0008, .0009, .0010, .0011, .0012, .0015, 9.):
    with cambia(FUND_HOT=h):
        a, b = W.simulate(fl, "2018-01-01"), W.simulate(ft)
        x, y = num(a["equity"]), num(b["equity"])
        p(f"    soglia {h if h < 1 else 'mai':<7} dal 2018 {x['finale']:>7} DD {x['dd']}  | dal 2021 {y['finale']:>7} DD {y['dd']}")

p("\nC. Quanto è BTC e quanto è abilità (rendimenti settimanali, errore standard a blocchi di 13 settimane)")
btc = fl["close"].resample("W-SUN").last().pct_change()
for n, r, a, b in (("2018–20", r18, "2018", "2020"), ("2021–23", r18, "2021", "2023"), ("2024–26", r18, "2024", "2026"), ("2018–26", r18, "2018", "2026")):
    y = r["equity"].resample("W-SUN").last().pct_change()[a:b].iloc[1:-1]
    z = T.alfa(y, pd.DataFrame({"btc": btc}).reindex(y.index), 13.0, 2000)
    p(f"  {n}: alfa {z['alfa']:+.1f} punti l'anno ± {z['es']:.1f} (t {z['t']:.2f}), beta {z['beta'][0]:.2f}, n {z['n']}")
pos = pd.Series(0.0, fl.index)
for t in r18["trades"] + ([dict(r18["open"], exit="2099-01-01")] if r18["open"] else []):
    pos.loc[t["entry"]:pd.Timestamp(t["exit"]) - pd.Timedelta(days=1)] = t["expo"] * (1 if t["side"] == "long" else -1)
pos = pos["2018":]; rb = (fl["open"].shift(-1) / fl["open"] - 1)["2018":].fillna(0)
lw = lambda q: float(np.log1p(q * rb.to_numpy()).sum())  # noqa: E731
v = lw(pos.to_numpy()); n = len(pos); g = np.array([lw(np.roll(pos.to_numpy(), k)) for k in range(30, n - 30, 3)])
p(f"  stesse posizioni spostate nel tempo (rotazione circolare, {len(g)} spostamenti): quota che fa almeno come W3.2 = {np.mean(g >= v):.3f}"
  f" · moltiplicatore lordo W3.2 {np.exp(v):.1f}, mediana spostate {np.exp(np.median(g)):.2f}")

p("\nD. Le 7 chiusure settimanali (stesse regole, settimana che finisce in un giorno diverso)")
import types
src = Path(W.__file__).read_text()
for start, f in (("2018-01-01", fl), ("2021-01-01", ft)):
    ris = {}
    for k, g_ in enumerate(("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")):
        m = types.ModuleType("radar.w_fase"); m.__package__ = "radar"; m.__file__ = W.__file__
        exec(compile(src.replace("W-SUN", f"W-{g_}").replace("day.dayofweek == 6", f"day.dayofweek == {k}"), "w_fase", "exec"), m.__dict__)
        ris[g_] = num(m.simulate(f, start)["equity"])
    fin = sorted(x["finale"] for x in ris.values())
    p(f"  dal {start[:4]}:", {k: (x["finale"], x["dd"]) for k, x in ris.items()}, "· mediana", fin[3], "· DD peggiore", min(x["dd"] for x in ris.values()))

p("\nE. Uscita e ingresso opposto nella stessa domenica (oggi: una settimana d'attesa)")
w = r18["weekly"]
for t in r18["trades"]:
    if t["reason"] in ("ema", "dist"):
        s = pd.Timestamp(t["exit"]) - pd.Timedelta(days=1)
        o = "short" if t["side"] == "long" else "long"
        if bool(w.loc[s, o]):
            p("  occasione:", t["side"], "→", o, "alla chiusura", s.date())
p("\nF. BTC ed ETH insieme (capitali separati uguali)")
if fe is not None:
    fe = fe[fe["close"].notna()]; re_ = W.simulate(fe); riga("ETH dal 2021", re_)
    a, b = r21["equity"], re_["equity"].reindex(r21["equity"].index).ffill()
    s = (a / a.iloc[0] + b / b.iloc[0]); x = num(s); p("  insieme:", x)
    ra, rb_ = a.resample("W-SUN").last().pct_change(), b.resample("W-SUN").last().pct_change()
    k = (ra != 0) & (rb_ != 0); p(f"  correlazione settimanale {ra.corr(rb_):.2f}; quando sono entrambi in posizione {ra[k].corr(rb_[k]):.2f} ({int(k.sum())} settimane)")
p("\nG. Ultimi risultati: rendimento per operazione, prima e dopo la fine delle uscite per distribuzione")
d = pd.DataFrame(r18["trades"]); q = pd.to_datetime(d["entry"]) >= "2024-03-12"
p("  prima:", int((~q).sum()), "operazioni, media", round(100 * d[~q]["pnl"].mean(), 1), "% · dopo:", int(q.sum()), "operazioni, media", round(100 * d[q]["pnl"].mean(), 1), "%")
e = r18["equity"]
for a in ("2024-03-12", "2025-01-01"):
    x, b_ = num(e[a:]), num(fl["close"][a:]); p(f"  dal {a}: W3.2 {x} · BTC {b_}")
(HERE / "revisione.txt").write_text("\n".join(out) + "\n")
