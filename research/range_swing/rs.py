"""Interfaccia Python del motore range swing (rs.c). Vedi PREREG.md."""
import ctypes as ct, os, subprocess
from pathlib import Path
import numpy as np, pandas as pd
Q = Path(__file__).parent / "cache"; Q.mkdir(exist_ok=True); SO = Q / "rs.so"; SRC = Path(__file__).parent / "rs.c"
if not SO.exists() or SO.stat().st_mtime < SRC.stat().st_mtime:
    subprocess.run(["gcc", "-O3", "-march=native", "-w", "-shared", "-fPIC", "-o", str(SO), str(SRC), "-lm"], check=True)
LIB = ct.CDLL(str(SO)); LIB.libero.restype = ct.c_double
TF = {"1h": (4, 14 * 96), "4h": (16, 30 * 96), "12h": (48, 60 * 96), "1D": (96, 90 * 96)}
RANGE = ["20 candele", "50 candele", "100 candele", "settimana prec.", "mese prec.", "ultimo swing"]
SETUP = ["rientro nel range", "riconquista del mid", "rottura e ritest", "ritorno al POC", "ritorno al VWAP mese"]
FILTRO = ["nessuno", "V", "D", "M", "Y", "P", "T", "L", "T+V", "T+D", "T+M", "T+Y", "T+P", "T+L", ">=3 conferme", ">=4 conferme", ">=5 conferme"]
USCITA = ["primo obiettivo", "POC", "obiettivo pieno", "meta e meta", "1R", "2R", "3R", "5%", "10%", "15%", "VWAP mese", "stop mobile 3 ATR"]
LATO = ["long", "short", "entrambi"]; NM = 12
COL = ["n", "wr", "eq", "dd", "pf", "anni_ok", "giorni", "media", "anni", "r_medio", "peggiore", "espos"]
FORMA = (5, 17, 12, 2, 3, NM)
P = lambda a: a.ctypes.data_as(ct.c_void_p)

def carica(sym="BTCUSDT"):
    d = pd.read_csv(Q / f"{sym}_15m.csv.gz", parse_dates=["t"]).set_index("t")
    d = d.reindex(pd.date_range("2017-10-01", d.index[-1], freq="15min")); buco = d.close.isna()
    d["close"] = d.close.ffill()
    for k in ("open", "high", "low"): d[k] = d[k].fillna(d.close)
    d[["q", "tbq"]] = d[["q", "tbq"]].fillna(0.0); d["buco"] = buco
    return d

def funding(idx, sym="BTCUSDT"):
    f = pd.read_csv(Path(__file__).parents[2] / ("data/funding.csv" if sym[:3] == "BTC" else "data/eth_funding.csv"))
    s = pd.Series(f.iloc[:, 1].values, index=pd.to_datetime(f.iloc[:, 0])).groupby(level=0).last()
    g = idx.normalize(); v = s.reindex(g).values
    lo = np.where(np.isnan(v), 0.0003, v); sh = np.where(np.isnan(v), 0.0, v)
    return np.cumsum(lo / 96), np.cumsum(sh / 96)

class Dati:
    def __init__(s, d, sym="BTCUSDT"):
        s.idx = d.index; s.n = len(d) // 96 * 96; n = s.n; s.idx = s.idx[:n]
        s.O, s.H, s.L, s.C, s.V, s.TB = (np.ascontiguousarray(d[k].values[:n], float) for k in ("open", "high", "low", "close", "q", "tbq"))
        s.cl, s.cs = funding(s.idx, sym)
        s.yr = (s.idx.year.values - 2017).astype(np.int32)
        s.wk = ((s.idx - pd.Timestamp("2017-09-25")).days.values // 7).astype(np.int32); s.mo = (s.idx.year.values * 12 + s.idx.month.values).astype(np.int32)
        tp = (s.H + s.L + s.C) / 3
        g = pd.DataFrame({"a": tp * s.V, "v": s.V, "m": s.mo, "d": np.arange(n) // 96})
        s.vm15 = (g.groupby("m").a.cumsum() / g.groupby("m").v.cumsum()).ffill().values; s.vd15 = (g.groupby("d").a.cumsum() / g.groupby("d").v.cumsum()).ffill().values
        dc = pd.Series(s.C[95::96]); ma = dc.rolling(200).mean(); t = np.where(ma.isna(), 0, np.where(dc > ma, 1, -1)); s.tr_d = t.astype(np.int8)
        s.liv = {}
    def livelli(s, tf, r):
        if (tf, r) not in s.liv:
            f = TF[tf][0]; m = s.n // f; a = [np.empty(m) for _ in range(4)]
            LIB.livelli(s.n, P(s.H), P(s.L), P(s.C), P(s.V), f, r, P(s.wk), P(s.mo), *map(P, a))
            fine = (np.arange(m) + 1) * f; vm = np.ascontiguousarray(s.vm15[fine - 1]); vd = np.ascontiguousarray(s.vd15[fine - 1])
            k = fine // 96 - 1; tr = np.ascontiguousarray(np.where(k >= 0, s.tr_d[np.maximum(k, 0)], 0).astype(np.int8)); s.liv[(tf, r)] = (*a, vm, vd, tr)
        return s.liv[(tf, r)]
    def pos(s, g): return int(np.searchsorted(s.idx.values, np.datetime64(pd.Timestamp(g))))
    def _b(s): return (s.n, P(s.O), P(s.H), P(s.L), P(s.C), P(s.V), P(s.TB), P(s.cl), P(s.cs))
    def cerca(s, tf, r, da, a, rischio=.02):
        f, mb = TF[tf]; o = np.zeros(FORMA); lv = s.livelli(tf, r)
        LIB.cerca(*s._b(), P(s.yr), f, mb, *map(P, lv), s.pos(da), s.pos(a), ct.c_double(rischio), P(o)); return o
    def una(s, tf, r, c, da, a, sovr=0):
        f, mb = TF[tf]; o = np.zeros((2 * s.n // f + 8, 8)); m = LIB.una(*s._b(), f, mb, *map(P, s.livelli(tf, r)), s.pos(da), s.pos(a), c[0] + 1, c[1], c[2], c[3], c[4], sovr, P(o))
        t = pd.DataFrame(o[:m], columns=["e", "x", "lato", "r", "sd", "mae", "tp", "mask"]); t[["e", "x", "mask"]] = t[["e", "x", "mask"]].astype(int)
        t["ingresso"] = s.idx[t.e]; t["uscita"] = s.idx[np.minimum(t.x + 1, s.n - 1)]; t["p_in"] = s.O[t.e]; return t

def conto(t, rischio=.02, lev=1.0, cap=10000.0):
    q = np.minimum(lev, rischio / t.sd.values); eq = cap; pk = cap; dd = 0; E = []
    for a, r, m in zip(q, t.r.values, t.mae.values):
        dd = max(dd, 1 - eq * (1 + a * m) / pk); eq *= 1 + a * r; pk = max(pk, eq); dd = max(dd, 1 - eq / pk); E.append(eq)
    v = q * t.r.values; pf = v[v > 0].sum() / max(1e-12, -v[v < 0].sum())
    return dict(n=len(t), wr=float((t.r > 0).mean()) if len(t) else 0, fine=eq, dd=dd, pf=pf, eq=np.array(E), espos=q)
def nome(tf, r, c): return f"{tf} | {RANGE[r]} | {SETUP[c[0]]} | filtro {FILTRO[c[1]]} | uscita {USCITA[c[2]]} | stop {'doppio' if c[3] else 'strutturale'} | {LATO[c[4]]}"
