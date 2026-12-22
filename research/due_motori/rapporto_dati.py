"""due_motori · confronto completo W3.2 / motore 2 / insieme (descrittivo, stessa finestra e stessi conti per tutti) → rapporto.json"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dm as E  # noqa: E402
import coro as K  # noqa: E402
import pr_run as P  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402

A0, A1 = "2021-01-01", "2026-11-30"
M = E.matrici(P.carica_ls()[0])
FF = {"BTC": build_features(load_all()), "ETH": build_features(load_asset("ETH"))}; FF = {a: x[x["close"].notna()][:A1] for a, x in FF.items()}


def lib(a): return E.libro(M, a[0], E.D(), a[1])


def w32(g, mult=1.0, assets=("BTC", "ETH")):
    W = K.fase(g); W.FEE_SPOT *= mult; W.FEE_PERP *= mult; W.SLIP *= mult; eq, val, tr = [], [], []
    for a in assets:
        r = W.simulate(FF[a], A0); e = r["equity"] / r["equity"].iloc[0]; n = pd.Series(0.0, e.index)
        for o in r["trades"] + ([r["open"]] if r["open"] else []): n[o["entry"]:(o.get("exit") or e.index[-1])] = o["expo"]
        eq.append(e / len(assets)); val.append(n * e / len(assets)); tr += [o | {"asset": a} for o in r["trades"]]
    t = sum(eq); return t.pct_change().fillna(0), (1 - sum(val) / t).clip(0, 1), tr


def misure(r, rf):
    r = r.dropna(); e = (1 + r).cumprod(); e0 = pd.concat([pd.Series([1.0], [e.index[0] - pd.Timedelta(days=1)]), e]); dd = e0 / e0.cummax() - 1
    s = E.sett(r); m = (1 + r).groupby(r.index.to_period("M")).prod() - 1; y = (1 + r).groupby(r.index.year).prod() - 1; an = len(r) / 365.25
    sotto = dd < 0; lung = int(sotto.groupby((~sotto).cumsum()).sum().max()); a12 = e0 / e0.shift(365) - 1
    c = e.iloc[-1] ** (1 / an) - 1; r2 = r["2022":]; e2 = (1 + r2).prod(); rng = np.random.default_rng(7); w = s.to_numpy(); n = len(w); fin, cal = [], []
    for _ in range(3000):                                                                    # un anno a caso: blocchi di 8 settimane
        i = (rng.integers(0, n, 7)[:, None] + np.arange(8)).ravel()[:52] % n; q = np.r_[1, np.cumprod(1 + w[i])]; fin.append(q[-1] - 1); cal.append((q / np.maximum.accumulate(q) - 1).min())
    neg = s[s < 0]
    return dict(finale=1e4 * e.iloc[-1], tot=100 * (e.iloc[-1] - 1), cagr=100 * c, vol=100 * s.std() * 52.18 ** .5, dd=100 * dd.min(), sotto=lung, sharpe=s.mean() / s.std() * 52.18 ** .5,
                sortino=s.mean() * 52.18 / ((s.clip(upper=0) ** 2).mean() * 52.18) ** .5, mar=c / -dd.min(), g_min=100 * r.min(), g_max=100 * r.max(), m_min=100 * m.min(), m_max=100 * m.max(), m_pos=100 * (m > 0).mean(),
                anno12=100 * a12.min(), pf=float(s[s > 0].sum() / -neg.sum()), da22_x=e2, da22=100 * (e2 ** (365.25 / len(r2)) - 1), p_perdita=100 * np.mean(np.array(fin) < 0), mediana_anno=100 * np.median(fin),
                dd_anno=100 * np.median(cal), dd_anno5=100 * np.percentile(cal, 5), anni={int(k): 100 * v for k, v in y.items()})


def oper(p, giorni, lato, extra=None):
    p = np.asarray(p, float); g, l_ = p[p > 0], p[p <= 0]; lato = np.asarray(lato)
    return dict(n=len(p), wr=100 * len(g) / len(p), vinc=100 * g.mean(), perd=100 * l_.mean(), payoff=g.mean() / -l_.mean(), pf=g.sum() / -l_.sum(), media=100 * p.mean(), migliore=100 * p.max(), peggiore=100 * p.min(),
                giorni=float(np.median(giorni)), long=int((lato > 0).sum()), short=int((lato < 0).sum()), wr_l=100 * (p[lato > 0] > 0).mean(), wr_s=100 * (p[lato < 0] > 0).mean(),
                **(extra or {}))


def main():
    with Pool(2) as pool: q = pool.map(lib, [(g, m) for m in (1.0, 2.0) for g in range(7)])
    r7, r7d = q[:7], q[7:]; gio = lambda x: x["eq"].pct_change()[A0:A1]  # noqa: E731
    L = pd.concat(map(gio, r7), axis=1).mean(axis=1); Ld = pd.concat(map(gio, r7d), axis=1).mean(axis=1); ix = L.index; rf = (P.rf_giornaliero() / 365.25).reindex(ix)
    W = {g: w32(g) for g in range(7)}; Wd = w32(6, 2.0); al = lambda x: x.reindex(ix).fillna(0)  # noqa: E731
    uni = lambda w, l_, c=1.0: al(w[0]) + w[1].reindex(ix).ffill() * l_ - w[1].reindex(ix).diff().abs().fillna(0) * .001 * c  # noqa: E731
    con = lambda w: al(w[0]) + w[1].reindex(ix).ffill() * rf  # noqa: E731
    bh = sum(FF[a]["close"].reindex(ix) / FF[a]["close"].reindex(ix).iloc[0] for a in FF) / 2
    S = {"w32": al(W[6][0]), "w32rf": con(W[6]), "m2": L, "due7": uni(W[6], L), "due1": uni(W[6], gio(r7[0])), "bh": bh.pct_change().fillna(0)}
    d = {k: misure(v, rf) for k, v in S.items()}
    for k, v in {"w32": al(Wd[0]), "w32rf": con(Wd), "m2": Ld, "due7": uni(Wd, Ld, 2), "due1": uni(Wd, gio(r7d[0]), 2)}.items(): x = misure(v, rf); d[k] |= dict(c2_finale=x["finale"], c2_cagr=x["cagr"], c2_dd=x["dd"], c2_sharpe=x["sharpe"])
    sette = {"w32": [al(W[g][0]) for g in range(7)], "w32rf": [con(W[g]) for g in range(7)], "m2": [gio(x) for x in r7], "due7": [uni(W[g], L) for g in range(7)], "due1": [uni(W[g], gio(r7[(g + 1) % 7])) for g in range(7)]}
    for k, v in sette.items():
        x = [misure(y, rf) for y in v]; f = [y["finale"] for y in x]; d[k] |= dict(g_med=np.median(f), g_lo=min(f), g_hi=max(f), g_dd=np.mean([y["dd"] for y in x]), g_ddp=min(y["dd"] for y in x), g_sh=np.mean([y["sharpe"] for y in x]), g_tutti=[round(y) for y in f])
    scen = {}                                                                                # motore 2 ridotto: si toglie ogni giorno la parte di alfa oltre x
    for x in (0, 5, 10, 15): l_ = L - (32.4 - x) / 100 / 365.25; a, b = misure(uni(W[6], l_), rf), [misure(uni(W[g], l_), rf) for g in range(7)]; scen[x] = dict(finale=a["finale"], cagr=a["cagr"], dd=a["dd"], sharpe=a["sharpe"], med=np.median([y["finale"] for y in b]), dd7=np.mean([y["dd"] for y in b]), m2=misure(l_, rf)["finale"])
    t = W[6][2]; gg = lambda a, b: (pd.Timestamp(b) - pd.Timestamp(a)).days  # noqa: E731
    an = len(ix) / 365.25; o1 = lambda t: oper([x["pnl"] for x in t], [gg(x["entry"], x["exit"]) for x in t], [1 if x["side"] == "long" else -1 for x in t], dict(anno=len(t) / an, ordini=2 * len(t) / an))  # noqa: E731
    reg = [x["reg"][x["reg"]["dal"] >= A0] for x in r7]; tu = pd.concat(reg)
    o2 = lambda x, n: oper(x["pnl"], (x["al"] - x["dal"]).dt.days, x["lato"], dict(anno=len(x) / an / n, val=100 * x["val"].mean()))  # noqa: E731
    op = {"w32": o1(t), "w32_btc": o1([x for x in t if x["asset"] == "BTC"]), "w32_eth": o1([x for x in t if x["asset"] == "ETH"]), "m2": o2(tu, 7), "m2_lun": o2(reg[0], 1)}
    op["m2"]["ordini"] = op["m2_lun"]["ordini"] = sum(x["ordini"][A0:A1].sum() for x in r7) / 7 / an
    lati = {k: 100 * float(tu[tu["lato"] == v]["usd"].sum() / tu["usd"].sum()) for k, v in (("long", 1), ("short", -1))}
    s = pd.DataFrame({k: E.sett(v) for k, v in S.items()}); wk = s["bh"]; su, giu = wk > 0, wk < 0
    reg_ = {k: dict(mercato_su=100 * float(s[k][su].mean()), mercato_giu=100 * float(s[k][giu].mean())) for k in S}
    out = dict(scenari=scen, dd_serie={k: [round(100 * float(z), 2) for z in (lambda e: e / e.cummax() - 1)((1 + v).cumprod()).resample('W-SUN').min()] for k, v in S.items()}, misure=d, op=op, lati=lati, corr={k: float(s["w32"].corr(s[k])) for k in S} | {"m2_bh": float(s["m2"].corr(s["bh"])), "w32_bh": float(s["w32"].corr(s["bh"]))}, mercato=reg_, fermo=100 * float(W[6][1].reindex(ix).mean()),
               curve={k: [round(float(z), 4) for z in (1 + v).cumprod().resample("W-SUN").last()] for k, v in S.items()}, date=[str(x.date()) for x in (1 + L).cumprod().resample("W-SUN").last().index])
    fl = lambda o: {k: fl(v) for k, v in o.items()} if isinstance(o, dict) else [fl(v) for v in o] if isinstance(o, (list, tuple)) else round(float(o), 3) if isinstance(o, (float, np.floating)) else int(o) if isinstance(o, np.integer) else o  # noqa: E731
    (HERE / "rapporto.json").write_text(json.dumps(fl(out)))
    for k, v in fl(d).items(): print(k, v)
    for k, v in fl(op).items(): print(k, v)
    print(fl({k: out[k] for k in ("scenari", "lati", "corr", "mercato", "fermo")}))


if __name__ == "__main__":
    main()
