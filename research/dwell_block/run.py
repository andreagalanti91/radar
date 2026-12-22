"""dwell_block · esecuzione unica → risultati.txt, varianti.csv, operazioni.csv"""
import importlib.util, sys, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "premi"), str(HERE.parent / "coro"), str(HERE.parent / "w32_unita")]
import db as X  # noqa: E402
import pr_stat as T, coro as K  # noqa: E402
_s = importlib.util.spec_from_file_location("wu_run", HERE.parent / "w32_unita/run.py"); WR = importlib.util.module_from_spec(_s); _s.loader.exec_module(WR)
out = []


def p(*a): s = " ".join(map(str, a)); out.append(s); print(s, flush=True)


def carica(a, trades):
    d = pd.read_csv(HERE / f"cache/{a.lower()}_15m.csv.gz", index_col=0, parse_dates=True); f = pd.read_csv(HERE.parent / f"premi/cache/{a.lower()}_1h.csv.gz", index_col=0, parse_dates=True)["f"].fillna(0)
    O, H, L, C = (d[k].to_numpy(float) for k in ("open", "high", "low", "close")); g = d.resample("D").agg({"high": "max", "low": "min", "close": "last"}); aD = pd.Series(X.atr(*(g[k].to_numpy() for k in ("high", "low", "close")), 14), g.index).shift(1)
    w = WR.U.verso(trades, g.index); return d.index, dict(O=O, H=H, L=L, C=C, F=f.reindex(d.index).fillna(0).cumsum().to_numpy(), aS=X.atr(H, L, C, 480), aD=aD.reindex(d.index, method="ffill").to_numpy(), d=(2 * d["tbq"] - d["q"]).cumsum().to_numpy(), w=w.reindex(d.index, method="ffill").to_numpy())


def asset(a):
    ix, D = carica(a, TR[a]); i0 = ix.searchsorted(pd.Timestamp("2021-01-01")); bl = X.blocchi(D["H"], D["L"], D["C"]); bl = [b for b in bl if b[0] >= i0]
    rng = np.random.default_rng(7); la = np.log([b[2] / b[1] for b in bl]); i = np.sort(rng.integers(i0, len(ix) - 2500, 20000)); w = rng.choice(la, 20000); u = rng.random(20000); ca = [(int(j), D["C"][j] * np.exp(-x * y), D["C"][j] * np.exp(x * (1 - y))) for j, x, y in zip(i, w, u)]
    return a, ix, {v: X.operazioni(D, bl, v) for v in X.VAR}, {v: np.array([t[3] for t in X.operazioni(D, ca, v, sovrapposte=True)]) for v in X.VAR}, len(bl), float(np.median(la)), D["C"]


def main():
    global TR
    e, _l, r = WR.nucleo(6); TR = {a: v["trades"] + ([v["open"]] if v["open"] else []) for a, v in r.items()}; cal = pd.date_range("2021-01-01", "2026-11-30"); core = ((e["BTC"] + e["ETH"].reindex(e["BTC"].index)) / 2).reindex(cal); core /= core.iloc[0]
    with Pool(2) as q: R = q.map(asset, ["BTC", "ETH"])
    for a, ix, _o, _c, n, l, _C in R: p(f"{a}: {n} blocchi dal 2021, larghezza mediana {100 * l:.2f}%")
    rng = np.random.default_rng(3); ris, ps, tt = [], {}, []
    for v in X.VAR:
        eq = pd.Series(0.0, cal); L, caso = [], np.zeros(5000)
        for a, ix, o, c, *_x in R:
            x = pd.DataFrame(o[v], columns=["i", "u", "verso", "R", "rischio"]); x["asset"], x["entra"], x["esce"] = a, ix[x.i], ix[x.u]; x["var"] = v; x["conto"] = [r_ * X.size(k) for r_, k in zip(x.R, x.rischio)]; L.append(x)
            s = (1 + x.groupby(x.esce.dt.normalize())["conto"].sum()).reindex(cal).fillna(1).cumprod(); eq += s / 2
            for j in range(5000): caso[j] += rng.choice(c[v], len(x)).sum()
        x = pd.concat(L); tt.append(x); caso /= max(len(x), 1); pv = (1 + (caso >= x.R.mean()).sum()) / 5001; ps[v] = pv; m = K.num(eq); per = x.entra < "2024"; g = x.groupby("asset").R.mean(); mix = .85 * core + .15 * eq; a, b = K.num(core), K.num(mix); s5 = x.conto.sort_values().iloc[:-5].sum()
        d = dict(variante=v, finale=m["finale"], calo=m["dd"], operazioni=len(x), vinte=round(100 * (x.R > 0).mean()), R=round(x.R.mean(), 3), es=round(x.R.std() / np.sqrt(len(x)), 3), R_caso=round(caso.mean(), 3), p=round(pv, 4), R_21_23=round(x.R[per].mean(), 3), R_24_26=round(x.R[~per].mean(), 3), R_BTC=round(g.get("BTC", np.nan), 3), R_ETH=round(g.get("ETH", np.nan), 3), senza5=round(100 * s5, 1), mix_sharpe=f"{b['sharpe']}/{a['sharpe']}", mix_mar=f"{b['mar']}/{a['mar']}")
        d["c2"], d["c3"], d["c4"] = min(d["R_21_23"], d["R_24_26"], d["R_BTC"], d["R_ETH"]) > 0, s5 > 0, b["sharpe"] > a["sharpe"] and b["mar"] > a["mar"]; ris.append(d)
    co, ok = T.holm(ps)
    for d in ris: d["holm"] = round(co[d["variante"]], 3); d["c1"] = ok[d["variante"]] and d["R"] > 0; d["esito"] = "PASSA" if all(d[f"c{i}"] for i in range(1, 5)) else "respinta"
    pd.set_option("display.width", 300, "display.max_columns", 40); Z = pd.DataFrame(ris); Z.to_csv(HERE / "varianti.csv", index=False); pd.concat(tt).round(4).to_csv(HERE / "operazioni.csv", index=False); p(Z.to_string(index=False)); p("W3.2 BTC+ETH stesso periodo:", K.num(core))
    for a, ix, *_y, C in R: q = pd.Series(C, ix).resample("D").last()["2021":]; p("Tenere", a, K.num(q / q.iloc[0]))
    (HERE / "risultati.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
