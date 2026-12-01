"""Griglia della Domanda 1 (PREREG): timeframe × fase × versione × periodo. Scrive risultati.csv e riassunto.txt."""
import sys, itertools
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "dati_nuovi")); sys.path.insert(0, str(HERE))
import motore as M, engine as E

END = "2026-11-24"
PERIODI = {  # nome: (asset, frame lungo?, start, end)
    "BTC_2018": ("BTC", True, "2018-01-01", END), "BTC_2021": ("BTC", False, "2021-01-01", END), "ETH_2021": ("ETH", False, "2021-01-11", END),
    "BTC_IS": ("BTC", True, "2018-01-01", "2022-12-31"), "BTC_OOS": ("BTC", False, "2023-01-01", END),
    "ETH_IS": ("ETH", False, "2021-01-11", "2022-12-31"), "ETH_OOS": ("ETH", False, "2023-01-01", END)}
TF = [("4h", "4h", 1)] + [(f"{n}g", "1d", n) for n in (1, 2, 3, 4, 5, 7, 10, 14)]
_U = {}

def units(asset, long_, unit):
    k = (asset, long_, unit)
    if k not in _U:
        f = M.frame(asset, long=long_)
        intr = None
        if unit == "4h":
            intr = pd.read_csv(HERE / f"dati/{asset}USDT_4h.csv.gz", index_col=0, parse_dates=True)
            intr = intr[intr.index <= pd.Timestamp(END) + pd.Timedelta(hours=23)]
        _U[k] = E.prepare(f, unit, intr)
    return _U[k]

def sunday_phase(u, n):
    pos = next(i for i, d in enumerate(u.index) if d.dayofweek == 6)
    return (pos - (n - 1)) % n

def job(a):
    per, tf, unit, n, ph, mode = a
    asset, long_, s, e = PERIODI[per]
    u = units(asset, long_, unit)
    r = E.simulate(u, n, ph, mode, unit, start=s, end=e)
    m = E.metrics(r)
    dom = (unit == "1d" and n == 7 and ph == sunday_phase(u, 7))
    return dict(periodo=per, tf=tf, durata=n, fase=ph, mode=mode, domenica=dom, **m)

if __name__ == "__main__":
    jobs = []
    for per in PERIODI:
        for tf, unit, n in TF:
            phases = range(n) if unit == "1d" else [0]
            for ph, mode in itertools.product(phases, ("a", "b")):
                jobs.append((per, tf, unit, n, ph, mode))
    with ProcessPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(job, jobs, chunksize=4))
    df = pd.DataFrame(res); df.to_csv(HERE / "risultati.csv", index=False)
    print(len(df), "simulazioni")
