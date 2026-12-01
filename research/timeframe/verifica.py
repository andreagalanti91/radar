"""Riproduzione: N=7 giorni, fase domenica, mode a = radar.weekly.simulate (BTC dal 2018 e dal 2021, ETH dal 2021)."""
import sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "dati_nuovi")); sys.path.insert(0, str(HERE))
from radar import weekly as W
import motore as M
import engine as E

def sunday_phase(u, n=7):
    pos = [i for i, d in enumerate(u.index) if d.dayofweek == 6][0]
    return (pos - (n - 1)) % n

out = []
for asset, long_, start in (("BTC", True, "2018-01-01"), ("BTC", False, "2021-01-01"), ("ETH", False, "2021-01-11")):
    f = M.frame(asset, long=long_)
    ref = W.metrics(W.simulate(f, start=start)) if hasattr(W, "metrics") else None
    rw = W.simulate(f, start=start)
    fin_ref = rw["equity"].iloc[-1]
    u = E.prepare(f)
    r = E.simulate(u, 7, sunday_phase(u), "a", start=start)
    m = E.metrics(r)
    out.append(f"{asset} dal {start}: weekly.simulate {fin_ref:,.0f} · engine {m['fin']:,} · trade {len(rw['trades'])}+{1 if rw['open'] else 0} vs {m['n']}")
print("\n".join(out)); open(HERE / "verifica.txt", "w").write("\n".join(out) + "\n")
