import sys
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
import regole as R, pandas as pd, numpy as np
_orig = R.contesto
def patch(data="2023-01-17"):
    def cx(asset, periodo):
        c = _orig(asset, periodo)
        if periodo == "OOS":
            c = dict(c); c["t0"] = int(c["idx"].searchsorted(pd.Timestamp(data)))
        return c
    R.contesto = cx
    R.base.cache_clear(); R._w32_r.cache_clear()
def varianti():
    f2 = R.F2(0.30, 0.10)
    return {"F0": R.F0(), "F1-G1": R.F1("G1"), "F1-G2": R.F1("G2"), "F2": f2, "F3-T33": R.F3(0.33, 1.0), "F3-T50": R.F3(0.50, 1.0),
            "F3-M33": R.F3(0.33, 0.5), "F3-M50": R.F3(0.50, 0.5), "F4-FLOW": R.F4("FLOW"), "F4-DVOL": R.F4("DVOL"), "F4-MVRV": R.F4("MVRV"),
            "F4-OI": R.F4("OI"), "F4-LIQ": R.F4("LIQ"), "F5": R.F5(R.F1("G2"), f2)}
def fetta(e, da="2023-01-01"):
    e = e.dropna(); b = e[e.index < da].iloc[-1]; s = e[e.index >= da]
    s = pd.concat([pd.Series([b], [pd.Timestamp(da) - pd.Timedelta(days=1)]), s]) / b * 10000.0
    return s
def ins_fetta(reg, **kw):
    es = [fetta(R.simula(_orig(a, "2021"), reg, **kw)["equity"]) for a in ("BTC", "ETH")]
    e = pd.concat(es, axis=1).dropna().sum(axis=1)
    return R.metriche_eq(e, 20000.0), [R.metriche_eq(x) for x in es]
