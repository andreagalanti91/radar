"""Palestra · motore (PREREG.md): indicatori, regole R1–R13, esiti TP/SL/tempo per ogni giorno, apprendimento giornaliero, conto con pavimento −10%."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(ROOT))
CRY = ["BTC", "ETH", "SOL", "TRX"]; ETF = ["SPY", "QQQ", "GLD", "SLV", "USO"]
# prime 10 aziende USA a inizio anno (memoria, approssimate) fra quelle con dati in repo
TOP = {2010: "XOM MSFT WMT GOOGL AAPL JNJ PG IBM BRK-B JPM", 2011: "XOM AAPL MSFT BRK-B GE WMT GOOGL IBM PG JNJ", 2012: "XOM AAPL MSFT IBM WMT GOOGL BRK-B PG JNJ GE", 2013: "AAPL XOM GOOGL BRK-B WMT MSFT GE IBM JNJ PG",
       2014: "AAPL XOM GOOGL MSFT BRK-B GE JNJ WMT PG JPM", 2015: "AAPL XOM MSFT BRK-B GOOGL JNJ WMT GE PG JPM", 2016: "AAPL GOOGL MSFT BRK-B XOM AMZN META GE JNJ JPM", 2017: "AAPL GOOGL MSFT BRK-B XOM AMZN META JNJ JPM GE",
       2018: "AAPL GOOGL MSFT AMZN META BRK-B JNJ JPM XOM WMT", 2019: "MSFT AAPL AMZN GOOGL BRK-B META JNJ JPM XOM WMT", 2020: "AAPL MSFT GOOGL AMZN META BRK-B JPM JNJ WMT PG", 2021: "AAPL MSFT AMZN GOOGL META TSLA BRK-B JNJ WMT JPM",
       2022: "AAPL MSFT GOOGL AMZN TSLA META NVDA BRK-B JPM JNJ", 2023: "AAPL MSFT GOOGL AMZN BRK-B JNJ XOM JPM TSLA NVDA", 2024: "AAPL MSFT GOOGL AMZN NVDA META TSLA BRK-B LLY AVGO", 2025: "AAPL NVDA MSFT AMZN GOOGL META TSLA AVGO BRK-B LLY", 2026: "NVDA AAPL GOOGL MSFT AMZN META AVGO TSLA BRK-B LLY"}
SL_ATR, RAPP, TEMPO, PRUD, PEN, SOGLIA, PMIN = 1.5, 1.5, 20, 30, 200, 0.10, 0.70
FEE = {"cry": 0.0015, "tf": 0.0010}; META = 2 * 365


# ---------------------------------------------------------------- dati
def _repo(t):
    for d in ("swing_sr_multi", "multi_asset", "multi_asset/data/dow2000"):
        f = ROOT / "research" / d / (f"{t}.csv.gz" if "dow" in d else f"data/{t}.csv.gz")
        if f.exists(): return pd.read_csv(f, parse_dates=["date"], index_col="date")
    raise FileNotFoundError(t)


def carica(cache, quali="cry tf"):
    P = {}
    vix = pd.read_csv(ROOT / "research/multi_asset/data/VIX.csv.gz", parse_dates=["date"], index_col="date").close
    if "cry" in quali:
        for a in CRY: x = pd.read_csv(Path(cache) / f"{a}.csv.gz", parse_dates=["date"], index_col="date"); x["cl"] = "cry"; x["ok"] = True; P[a] = x
    if "tf" in quali:
        for a in ETF + sorted({t for v in TOP.values() for t in v.split()}):
            x = _repo(a).loc["2006":, ["open", "high", "low", "close", "volume"]].astype(float); x["cl"] = "tf"; x[["tbv", "funding", "oi"]] = np.nan
            x["ok"] = True if a in ETF else [a in TOP.get(y, "").split() for y in x.index.year]; P[a] = x
    return P, vix


def versi_w32():
    from radar import weekly as W; from radar.data import load_all, load_asset; from radar.features import build_features
    out, eq = {}, {}
    for a, d in (("BTC", load_all()), ("ETH", load_asset("ETH"))):
        o = W.simulate(build_features(d)); e = o["equity"].dropna(); v = pd.Series(0, e.index)
        for t in o["trades"] + ([o["open"]] if o["open"] else []): v[t["entry"]:t.get("exit") or None] = 1 if t["side"] == "long" else -1
        out[a], eq[a] = v, e / e.iloc[0]
    return out, eq


# ---------------------------------------------------------------- indicatori (tutti noti alla chiusura del giorno)
def z(s, n): return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()
def rsi(c, n):
    d = c.diff(); u, g = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / g.replace(0, 1e-12))


def indicatori(P, vix, w32=None):
    btc = P["BTC"].close if "BTC" in P else None; spy = P["SPY"].close if "SPY" in P else None
    for a, x in P.items():
        c, r = x.close, x.close.pct_change(); x["atr"] = pd.concat([x.high - x.low, (x.high - c.shift()).abs(), (x.low - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean() / c
        s = r.rolling(20).std(); x["s20"], x["s100"] = c.rolling(20).mean(), c.rolling(100).mean(); x["rsi3"] = rsi(c, 3); x["vz"] = z(np.log(x.volume.replace(0, np.nan)), 60).fillna(0); x["vr"] = x.volume / x.volume.rolling(20).mean().shift()
        x["r3"], x["r5"] = c.pct_change(3), c.pct_change(5); x["sig"] = s
        fl = (2 * x.tbv - x.volume).rolling(3).sum() / x.volume.rolling(3).sum(); x["fz"] = z(fl, 180); x["fu7"] = x.funding.fillna(0).rolling(7).sum() if a in CRY else np.nan
        x["fq"] = x.fu7.rolling(365, min_periods=120).rank(pct=True); x["do3"] = x.oi.ffill(limit=2).pct_change(3, fill_method=None)
        bb = 4 * c.rolling(20).std() / x.s20; x["sq"] = bb.rolling(120).rank(pct=True).shift(); x["up"], x["dn"] = x.s20 + 2 * c.rolling(20).std(), x.s20 - 2 * c.rolling(20).std()
        x["gap"] = x.open / c.shift() - 1; v = vix.reindex(x.index, method="ffill"); x["vx"], x["vxr"] = v, v / v.rolling(20).mean(); x["vxz"] = z(np.log(v), 250)
        x["bt"] = np.sign(btc / btc.rolling(100).mean() - 1).reindex(x.index, method="ffill") if btc is not None else np.nan
        x["rs"] = c.pct_change(126) - spy.reindex(x.index, method="ffill").pct_change(126) if spy is not None else np.nan
        x["w"] = w32["ETH" if a == "ETH" else "BTC"].reindex(x.index).fillna(0) if w32 and a in CRY else 0
    return P


def regole(x, a):
    """{regola: (long, short)} · serie booleane alla chiusura del giorno."""
    c, cr = x.close, x.cl.iloc[0] == "cry"; no = pd.Series(False, x.index); H20, L20, H55, L55 = x.high.rolling(20).max().shift(), x.low.rolling(20).min().shift(), x.high.rolling(55).max().shift(), x.low.rolling(55).min().shift()
    g3 = x.r3 / (x.sig.shift(3) * 3 ** .5); R = {"R1": ((c > H20) & (x.vr > 1.5), (c < L20) & (x.vr > 1.5)), "R2": (c > H55, c < L55), "R3": ((x.sq <= .2) & (c > x.up), (x.sq <= .2) & (c < x.dn)),
         "R4": ((c > x.s100) & (x.s20 > x.s100) & (x.rsi3 < 15), (c < x.s100) & (x.s20 < x.s100) & (x.rsi3 > 85)), "R5": ((g3 < -2.5) & (x.vz > 1.5), (g3 > 2.5) & (x.vz > 1.5))}
    if cr:
        R |= {"R6": ((x.fz > 1.5) & (x.r3 > 0), (x.fz < -1.5) & (x.r3 < 0)), "R7": ((x.r5 < 0) & (x.fz > 1), (x.r5 > 0) & (x.fz < -1)),
              "R8": ((x.fq < .1) & (c > x.s20) & (c.shift() <= x.s20.shift()), (x.fq > .9) & (c < x.s20) & (c.shift() >= x.s20.shift())), "R9": ((x.do3 < -.1) & (x.r3 < -.05), (x.do3 < -.1) & (x.r3 > .05)),
              "R12": ((x.w > 0) & (x.rsi3 < 30), (x.w < 0) & (x.rsi3 > 70))}
    else:
        sg = x.sig.shift(); R |= {"R10": ((x.gap > 2 * sg) & (x.vr > 2) & (c > x.open), (x.gap < -2 * sg) & (x.vr > 2) & (c < x.open)), "R11": ((c >= .98 * c.rolling(252).max()) & (x.rs > 0) if a != "SPY" else no, no),
                                  "R13": ((x.vxr.rolling(5).max() > 1.3) & (x.vx < x.vx.shift()) & (x.vx > 20) & (x.vx.shift() >= x.vx.shift(2)), no)}
    k = x.ok & x.atr.notna() & x.s100.notna(); return {n: tuple((s & k).fillna(False).to_numpy(bool) for s in v) for n, v in R.items()}


# ---------------------------------------------------------------- esito di un ingresso all'apertura del giorno dopo, per ogni giorno e verso
def esiti(x, sl_atr=SL_ATR, tempo=TEMPO):
    """res, dur (giorni di mercato fino all'uscita), sl e percorso giornaliero del rendimento netto sul nozionale. NaN se il futuro manca (operazione ancora aperta)."""
    O, Hh, L, C = (x[k].to_numpy(float) for k in ("open", "high", "low", "close")); n = len(x); cr = x.cl.iloc[0] == "cry"; fee = FEE[x.cl.iloc[0]]
    fu = x.funding.fillna(0).to_numpy(float) if cr else np.r_[1, np.diff(x.index.values).astype("timedelta64[D]").astype(float)] * .06 / 365
    sl = np.clip(sl_atr * x.atr.to_numpy(float), .03, .10); tp = np.clip(RAPP * sl, .05, .15); out = {}
    for d in (1, -1):
        e = np.r_[O[1:], np.nan]; vivo = np.isfinite(e) & np.isfinite(sl); res = np.full(n, np.nan); dur = np.zeros(n, int); per = np.full((n, tempo), np.nan, np.float32); car = np.zeros(n)
        for j in range(1, tempo + 1):
            i = np.flatnonzero(vivo); i = i[i + j < n]
            if not len(i): break
            k = i + j; car[i] += (fu[k] if d > 0 else (-fu[k] if cr else 0 * fu[k])); o, h, l, c = (d * (v[k] / e[i] - 1) for v in (O, Hh if d > 0 else L, L if d > 0 else Hh, C))
            g = np.where(o <= -sl[i], o, np.where(l <= -sl[i], -sl[i], np.where(h >= tp[i], tp[i], c if j == tempo else np.nan))); q = np.where(np.isfinite(g), g, c) - car[i] - 2 * fee; per[i, j - 1] = q
            f = np.isfinite(g); res[i[f]] = q[f]; dur[i[f]] = j; vivo[i[f]] = False
        out[d] = dict(res=res, dur=dur, per=per, sl=sl, tp=tp)
    return out


FEAT = ["t20", "t100", "r5", "rsi", "flu", "fun", "bt", "vz", "atr", "vix", "doi"]
def tabella(P, sl_atr=SL_ATR, tempo=TEMPO):
    """Tutti i segnali, uno per operazione aperta (stessa regola, verso e mercato), con caratteristiche ed esito. E = esiti per (mercato, verso)."""
    E, righe = {}, []
    for a, x in P.items():
        es = esiti(x, sl_atr, tempo); E[a] = es; x["i"] = np.arange(len(x)); at = x.atr.to_numpy()
        B = np.clip(np.nan_to_num(np.c_[(x.close / x.s20 - 1) / x.atr / 2, (x.close / x.s100 - 1) / x.atr / 5, x.r5 / (x.sig * 5 ** .5), (x.rsi3 - 50) / 25, x.fz, -(x.fq - .5) * 4, x.bt, x.vz, z(x.atr, 250), x.vxz, x.do3 * 10]), -3, 3)
        for nome, (lo, sh) in regole(x, a).items():
            for d, m in ((1, lo), (-1, sh)):
                lib, r = 0, es[d]
                for i in np.flatnonzero(m):
                    if i < lib or i + 1 >= len(x): continue
                    ap = not np.isfinite(r["res"][i]); u = len(x) - 1 if ap else i + r["dur"][i]; lib = u
                    righe.append((x.index[i], x.index[u], a, x.cl.iloc[0], nome, d, i, r["res"][i], r["sl"][i], r["tp"][i], ap, *(B[i, :7] * d), *B[i, 7:]))
    T = pd.DataFrame(righe, columns=["g", "fine", "a", "cl", "regola", "d", "i", "res", "sl", "tp", "aperta"] + FEAT); T["R"] = T.res / T.sl; return T.sort_values(["g", "a", "regola", "d"]).reset_index(drop=True), E


# ---------------------------------------------------------------- apprendimento giornaliero: previsione per ogni segnale con i soli esiti chiusi entro quel giorno
def phi(v): return .5 * (1 + np.vectorize(__import__("math").erf)(v / 2 ** .5))
def impara(T, modo, prud=PRUD, pen=PEN):
    """Colonna 'prev' (risultato atteso in unità di rischio) e 'p' (probabilità, solo A1)."""
    gg = np.sort(T.g.unique()); pos = {g: i for i, g in enumerate(gg)}; ch = T[~T.aperta].sort_values("fine"); y = np.clip(T.R.to_numpy(), -1.5, 1.6); kk = T.regola + T.d.astype(str) + T.cl; K = {k: i for i, k in enumerate(sorted(kk.unique()))}; ki = kk.map(K).to_numpy()
    prev, p = np.zeros(len(T)), np.full(len(T), .5); per_g = T.groupby("g").indices; fine = ch.fine.to_numpy(); ordi = ch.index.to_numpy(); j = 0; ult = gg[0]; nk = len(K)
    if modo == "A1": S, W = np.zeros(nk), np.zeros(nk)
    X = np.c_[np.eye(nk)[ki], T[FEAT].to_numpy()]; XX, XY = np.zeros((X.shape[1],) * 2), np.zeros(X.shape[1])
    for g in gg:
        dec = .5 ** ((g - ult) / np.timedelta64(1, "D") / META); ult = g; a = j
        while j < len(fine) and fine[j] <= g: j += 1
        n = ordi[a:j]; q = per_g[pd.Timestamp(g)]
        if modo == "A1":
            S *= dec; W *= dec; np.add.at(S, ki[n], y[n]); np.add.at(W, ki[n], 1); m = S[ki[q]] / (W[ki[q]] + prud); prev[q] = m; p[q] = phi(m * np.sqrt(W[ki[q]] + prud) / 1.1)
        else:
            XX *= dec; XY *= dec; XX += X[n].T @ X[n]; XY += X[n].T @ y[n]; prev[q] = X[q] @ np.linalg.solve(XX + pen * np.eye(len(XY)), XY)
    return prev, p


def scegli(T, modo, soglia=SOGLIA, pmin=PMIN, **k):
    if modo == "A0": return np.ones(len(T), bool), np.zeros(len(T))
    prev, p = impara(T, modo, **k); return (p >= pmin) & (prev > 0) if modo == "A1" else prev > soglia, prev


# ---------------------------------------------------------------- conto: rischio 1% × distanza dal pavimento, una posizione per mercato, rischio totale ≤ 4%
def conto(ops, date_, idx, E, rischio=.01, tetto=.04, pav=.10):
    """ops = [(giorno, mercato, verso, riga)] già in ordine di preferenza nel giorno. date_ = calendario. Ritorna curva e operazioni eseguite."""
    cal = {g: i for i, g in enumerate(date_)}; per_g = {}
    for o in ops: per_g.setdefault(o[0], []).append(o)
    eq = pk = 1.0; ap = {}; curva = np.ones(len(date_)); fatte = []
    for t, g in enumerate(date_):
        for a in list(ap):
            q = ap[a]; ix = idx[a].get(g)
            if ix is None or ix <= q[0]: continue
            v = q[2][ix - q[0] - 1] * q[3]; eq += v - q[4]; q[4] = v
            if ix - q[0] >= q[5]: fatte.append((q[6], g, a, q[1], v, q[2][ix - q[0] - 1], q[3])); del ap[a]
        pk = max(pk, eq); curva[t] = eq; cu = max(0.0, 1 + (eq / pk - 1) / pav)
        for _, a, d, i in per_g.get(g, ()):
            if a in ap or cu <= 0 or sum(x[7] for x in ap.values()) + rischio * cu > tetto + 1e-12: continue
            e = E[a][d]; du = e["dur"][i] or int(np.isfinite(e["per"][i]).sum())
            if du: ap[a] = [i, d, e["per"][i], rischio * cu * eq / e["sl"][i], 0.0, e["dur"][i] or 10 ** 6, g, rischio * cu]; ap[a][2] = np.nan_to_num(e["per"][i], nan=0.0)
    return pd.Series(curva, date_), fatte


def misure(c):
    an = (c.index[-1] - c.index[0]).days / 365.25; f = c.iloc[-1] / c.iloc[0]; r = c.pct_change().dropna(); return dict(finale=round(1e4 * f), cagr=round(100 * (f ** (1 / an) - 1), 1), calo=round(100 * float((c / c.cummax() - 1).min()), 1), sharpe=round(float(r.mean() / r.std() * (len(r) / an) ** .5), 2) if r.std() > 0 else 0)
