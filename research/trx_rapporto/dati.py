"""Rapporto TRX · motore del tool (radar.scanner / radar.weekly) su TRX fino a ieri → rapporto.json. Descrittivo: regole già fissate, niente si ottimizza."""
import json, sys, warnings
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1]), str(H.parent / "coro")]
import coro as K  # noqa: E402
from radar import scanner as S, weekly as W  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402
CACHE = Path(sys.argv[1]); FINE = "2026-12-21"
s = S.aggiorna_moneta(S.Rete(), S.TRX, CACHE, date(2026, 12, 22), date.fromisoformat(S.TRX_SINCE), S.SEED_DIR); print("errore dati:", s["errore"])
fb, fe = (x[x["close"].notna()][:FINE] for x in (build_features(load_all()), build_features(load_asset("ETH")))); f = S.feats(s["spot"], s["perp"], s["funding"], fine=date(2026, 12, 21)); print(f.index[0].date(), f.index[-1].date(), "funding presente fino al", f["funding"].last_valid_index().date())
f = f.copy(); f[["open", "high", "low", "close"]] *= 1000                                      # solo per l'arrotondamento dei prezzi sotto 1 $


def porta(M, x, g, start="2020-06-01"):
    o = M.simulate(x, start=start); d = x.index[x.index.dayofweek == g]; q = pd.Series(0, d)
    for t in o["trades"] + ([o["open"]] if o["open"] else []):
        v = 1 if t["side"] == "long" else -1; z = pd.Timestamp(t["exit"]) if t.get("exit") else d[-1] + pd.Timedelta(days=1); q[(q.index >= t["entry"]) & (q.index < z)] = v; q[pd.Timestamp(t["signal"])] = v
    return q


def corri(gate=True, g=6, k=None, costi=1.0, start="2020-06-01", x=None):
    M = K.fase(g); q = porta(M, fb, g) if gate else None; vecchi = {n: getattr(M, n) for n in ("weekly_bars", "TRAIL_K", "STOP_K", "SLIP", "FEE_SPOT", "FEE_PERP")}; orig = M.weekly_bars

    def wb(z):
        w = orig(z)
        if q is not None: c = q.reindex(w.index).fillna(0); w["long"], w["short"] = w["long"] & (c > 0), w["short"] & (c < 0)
        return w
    M.weekly_bars = wb
    if k: M.TRAIL_K = M.STOP_K = k
    M.SLIP, M.FEE_SPOT, M.FEE_PERP = M.SLIP * costi, M.FEE_SPOT * costi, M.FEE_PERP * costi
    try: return M.simulate(f if x is None else x, start=start)
    finally:
        for n, v in vecchi.items(): setattr(M, n, v)


def ops(o): return o["trades"] + ([dict(o["open"], pnl=o["open"]["pnl_close"] if "pnl_close" in o["open"] else o["open"]["pnl"], exit=None, reason="open")] if o["open"] else [])


def eq(o): e = o["equity"].dropna(); return e / e.iloc[0]


def mis(e, L=None):
    m = K.num(e); r = dict(finale=m["finale"], dd=m["dd"], cagr=m["cagr"], sharpe=m["sharpe"], mar=m["mar"])
    if L is not None: u = np.array([t["pnl"] for t in L if t.get("exit")]); r.update(n=len(u), vinte=int((u > 0).sum()))
    return r


A, N = corri(), corri(False); orig = S.simula_con_cancello(f, S.cancello(fb)); print("scarto dal motore del tool:", float((A["equity"].dropna() / orig["equity"].dropna() - 1).abs().max())); C, P, HI, LO = f["close"], f["open"], f["high"], f["low"]
R = dict(fine=FINE, periodi={}); btc, eth = (W.simulate(x, start="2020-06-01")["equity"].dropna() for x in (fb, fe)); tieni = C["2020-06-01":] / P["2020-06-01"]; e = eq(A); en = eq(N)
btc, eth = btc / btc.iloc[0], eth / eth.iloc[0]
for nome, a in (("dal 06/2020", "2020-06-01"), ("dal 2021", "2021-01-01")):                      # partenza da capo a ogni periodo
    oa, on = corri(start=a), corri(False, start=a); b2 = sum(W.simulate(x, start=a)["equity"].dropna().pipe(lambda z: z / z.iloc[0]) for x in (fb, fe)) / 2; t = eq(oa).reindex(b2.index); R["periodi"][nome] = {"TRX con filtro BTC": mis(eq(oa), ops(oa)), "TRX senza filtro": mis(eq(on), ops(on)), "Tenere TRX": mis(C[a:] / P[a]), "W3.2 su BTC + ETH": mis(b2), "BTC + ETH + TRX, un terzo ciascuno": mis((2 * b2 + t) / 3), "BTC + ETH con un sesto a TRX": mis(b2 * 5 / 6 + t / 6)}
bn = {(x["side"], x["entry"]) for x in ops(A)}; righe, cap = [], 10000.0; qb = S.cancello(fb)
for t in ops(A):
    v = 1 if t["side"] == "long" else -1; a = pd.Timestamp(t["entry"]); b = pd.Timestamp(t["exit"] or FINE); w = f[a:b]; px = t["entry_px"]; px = P[a] * (1 + v * W.SLIP); pu = t["exit_px"] if t["exit"] else C[b]; adv = (w["low"].min() if v > 0 else w["high"].max()) if len(w) else px; fav = w["high"].max() if v > 0 else w["low"].min(); u = t["pnl"]; d = cap * u
    righe.append(dict(verso=t["side"], entra=str(a.date()), esce=t["exit"], giorni=(b - a).days, px_in=px / 1000, px_out=pu / 1000, expo=t["expo"], stop0=t["stop0"] / 1000, mossa=100 * v * (pu / px - 1), pnl=100 * u, usd=d, cap=cap + d, contro=100 * min(v * (adv / px - 1), 0), favore=100 * max(v * (fav / px - 1), 0), motivo=t["reason"], prima=cap)); cap += d
R["ops"] = righe; R["bloccate"] = [dict(verso=t["side"], entra=t["entry"], esce=t["exit"], pnl=100 * t["pnl"], btc=int(qb.get(pd.Timestamp(t["signal"]), 0))) for t in ops(N) if (t["side"], t["entry"]) not in bn]
u = np.array([x["pnl"] / 100 for x in righe if x["esce"]]); o = np.sort(u)[::-1]; R["concentrazione"] = {str(k): round(10000 * float(np.prod(1 + o[k:]))) for k in range(5)}; R["chiuse"] = dict(finale=round(10000 * float(np.prod(1 + u))), media_v=100 * u[u > 0].mean(), media_p=100 * u[u <= 0].mean(), pf=float(u[u > 0].sum() / -u[u <= 0].sum()))
R["giorni"] = [mis(eq(corri(g=g)), ops(corri(g=g))) for g in range(7)]; R["trail"] = {str(k): mis(eq(corri(k=k))) for k in (2.0, 2.25, 2.5, 2.75, 3.0)}; R["costi2"] = mis(eq(corri(costi=2.0)))
anni = lambda z: {int(k): round(100 * float(v), 1) for k, v in (lambda y: y / y.shift(1).fillna(1.0) - 1)(z.groupby(z.index.year).last()).items()}  # noqa: E731
R["anni"] = {"TRX": anni(e), "Tenere TRX": anni(tieni), "BTC + ETH": anni((btc + eth) / 2)}; r = lambda z: np.log(z).resample("W-SUN").last().diff().dropna()  # noqa: E731
R["corr"] = dict(trx_btc_prezzo=float(r(C["2020-06-01":]).corr(r(fb["close"]["2020-06-01":]))), strategia=float(r(e).corr(r((btc + eth) / 2)))); R["in_posizione"] = 100 * sum(x["giorni"] for x in righe) / len(e); op = A["open"]; R["aperta"] = dict(ultimo=float(C.iloc[-1] / 1000), stop=op["trail"] / 1000 if op else None)
R["date"] = [str(d.date()) for d in e.index[::7]]; ts = (btc + eth) / 2; R["curve"] = {k: [round(1e4 * float(z.asof(d))) for d in e.index[::7]] for k, z in (("trx", e), ("tieni", tieni), ("be", ts))}; dd = lambda z: z / z.cummax() - 1  # noqa: E731
R["dd"] = {k: [round(100 * float(dd(z).asof(d)), 1) for d in e.index[::7]] for k, z in (("trx", e), ("tieni", tieni), ("be", ts))}
(H / "rapporto.json").write_text(json.dumps(R, ensure_ascii=False, default=float)); print(json.dumps({k: v for k, v in R.items() if k not in ("date", "curve", "dd", "ops")}, ensure_ascii=False, indent=0, default=float)[:7000]); print(pd.DataFrame(righe).round(4).to_string())
