"""modello_apprendimento · esecuzione dopo il commit del PREREG → risultati.txt, esiti.json, curve.csv, pesi.csv, quanto_serve.csv"""
import json, sys, warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

QUI = Path(__file__).resolve().parent; RIC = QUI.parent; sys.path[:0] = [str(RIC / "alt50"), str(RIC / "w32_unita"), str(RIC.parents[0])]; warnings.filterwarnings("ignore")
import ml as M  # noqa: E402

FINE = "2026-11-29"; out = []


def p(*a): s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


def sett(e): return e.dropna().resample("W-SUN").last().pct_change().dropna()[:FINE]


def gruppi():
    import a50 as A
    from radar.data import load_all, load_asset
    from radar.features import build_features
    ff = {a: x[x["close"].notna()] for a, x in (("BTC", build_features(load_all())), ("ETH", build_features(load_asset("ETH"))))}; g1 = {}
    for a, f in ff.items():
        S, at = A.segnali(f, ff["BTC"].close), A.atr_sett(f).to_numpy(float)
        for k, s in S.items():
            e, eq = 1.0, np.full(len(f), np.nan); eq[119] = 1.0
            for i, u, _, pp in A.operazioni(f, s, at): x = np.asarray(pp)[:u - i + 1]; eq[i:i + len(x)] = e * (1 + x); e *= 1 + x[-1]
            g1[f"{A.NOMI[k]} {a}"] = sett(pd.Series(eq, f.index).ffill()["2020-01-05":])
    L = lambda c: pd.read_csv(RIC / c, index_col=0, parse_dates=True)  # noqa: E731
    from radar import weekly as W
    g2 = {f"W3.2 {a}": sett(W.simulate(f, "2021-01-01")["equity"]) for a, f in ff.items()}; g2["Solo opzioni"] = sett(L("w32_unita/curve.csv").solo_opzioni)
    for x in "ABC":
        c = L(f"tre_nuove/curve_{x}.csv"); g2 |= {k: sett(c[k]) for k in c if "+" not in k and k != "A4"}
    c = L("alt50/curve.csv"); g2 |= {f"alt50 {A.NOMI[k]}": sett(c[k]) for k in S}; g2["Due motori, libro"] = sett(L("due_motori/curve.csv").libro); g2["Swing"] = sett(L("swing_sr/equity.csv").swing)
    b = ff["BTC"].close.resample("W-SUN").last(); v = b.pct_change().rolling(13).std(); ctx = pd.DataFrame({"s": np.sign(b / b.shift(13) - 1), "v": np.where(v > v.expanding(13).median(), 1.0, -1.0)}).fillna(0)
    G1 = pd.DataFrame(g1).fillna(0.0); G2 = pd.DataFrame(g2).fillna(0.0); return {"G1": (G1, "2021-01-04"), "G2": (G2, "2022-01-03")}, ctx, (g2["W3.2 BTC"], g2["W3.2 ETH"], ff)


def modelli(ctx):
    return {"L1": (lambda R, q=1.0: M.l1(R, q), (.5, 2.0)), "L2": (lambda R, q=52: M.l2(R, q), (26, 78)), "L3": (lambda R, q=52: M.l3(R, q), (26, 104)), "L4": (lambda R, q=100.0: M.l4(R, ctx, q), (30.0, 300.0))}


def _finto(s):
    rg = np.random.default_rng(s); T = 52 * 11; v = rg.uniform(.02, .06, 22); R = rg.standard_t(4, (T, 22)) / 2 ** .5 * v; R[:, 0] += 1.3 / 52 ** .5 * v[0]; c = np.sign(rg.normal(size=(T, 2)))
    return [[bool(W[52 * a - 1].argmax() == 0 and W[52 * a - 1, 0] > 0) for a in (1, 2, 3, 5, 10)] for W in (M.l1(R), M.l2(R), M.l3(R), M.l4(R, c))]


def main():
    G, ctx, (wb, we, _) = gruppi(); ES, CU, PE = {}, {}, []
    ew, ee = (1 + wb).cumprod(), (1 + we).cumprod(); w32 = ((ew + ee) / 2).pct_change().fillna(((ew + ee) / 2).iloc[0] - 1)
    for g, (D, da) in G.items():
        R = D.to_numpy(); ix = D.index; k = ix >= da; c = ctx.reindex(ix).to_numpy(); meta = "2024-01-01"; S = lambda r: pd.Series(r, ix)[k]  # noqa: E731
        u = S(M.conto(R, M.uguali(R))); nu = M.num(u); nw = M.num(w32.reindex(ix).fillna(0)[k]); CU[f"{g} parti uguali"] = u; CU[f"{g} W3.2"] = w32.reindex(ix).fillna(0)[k]
        p(f"\n== {g}: {D.shape[1]} strategie, {k.sum()} settimane dal {ix[k][0].date()}\n  W3.2          {nw}\n  parti uguali  {nu}")
        tot = (1 + D[k]).prod().sort_values(ascending=False); p("  strategie: migliori", (1e4 * tot.head(4)).round().astype(int).to_dict(), "| in perdita", int((tot < 1).sum()), "su", len(tot))
        meglio = lambda n, b: n["sharpe"] > b["sharpe"] and n["mar"] > b["mar"]  # noqa: E731
        j = list(D).index(tot.index[0]); R1 = np.delete(R, j, 1); u1 = M.num(S(M.conto(R1, M.uguali(R1))))
        for n, (f, vic) in modelli(c).items():
            W = f(R); r = S(M.conto(R, W)); x = M.num(r); rg = np.random.default_rng(7); sh = np.array([(lambda q: q.mean() / q.std())(S(M.conto(R, W[:, rg.permutation(R.shape[1])]))) for _ in range(1000)]); pv = (1 + (sh >= r.mean() / r.std()).sum()) / 1001
            vv = [M.num(S(M.conto(R, f(R, q)))) for q in vic]; x1 = M.num(S(M.conto(R1, f(R1)))); h = [(M.num(r[:meta])["sharpe"], M.num(u[:meta])["sharpe"]), (M.num(r[meta:])["sharpe"], M.num(u[meta:])["sharpe"])]
            cr = {1: meglio(x, nu), 2: x["cagr"] > nw["cagr"] and x["dd"] >= -30, 3: all(a > b for a, b in h), 4: None, 5: sum(meglio(v, nu) for v in vv) * 2 >= len(vv), 6: meglio(x1, u1)}
            wm = pd.Series(W[k].mean(0), D.columns).sort_values(ascending=False); gi = np.abs(np.diff(W[k], axis=0)).sum(1).mean() * 52 / 2
            ES[f"{g} {n}"] = dict(num=x, uguali=nu, w32=nw, p=pv, meta=h, vicini=vv, senza=x1, senza_uguali=u1, criteri=cr, pesi=wm.head(5).round(3).to_dict(), investito=round(float(W[k].sum(1).mean()), 2), giro=round(float(gi), 1)); CU[f"{g} {n}"] = r
            PE.append(pd.DataFrame(W, ix, D.columns)[k].iloc[[-1]].T.set_axis([f"{g} {n}"], axis=1)); p(f"  {n} {x} | caso p {pv:.3f} | metà {h} | vicini {[(v['sharpe'], v['mar']) for v in vv]} | senza la migliore {x1['sharpe'], x1['mar']} contro {u1['sharpe'], u1['mar']}\n     criteri {cr} | investito {ES[f'{g} {n}']['investito']} giro {gi:.1f}/anno | pesi medi {wm.head(4).round(2).to_dict()}")
    h = 0
    for i, n in enumerate(sorted(ES, key=lambda a: ES[a]["p"])):
        h = max(h, min(1, (len(ES) - i) * ES[n]["p"])); ES[n]["p_holm"] = round(h, 3); ES[n]["criteri"][4] = h < .05; m = [a for a, v in ES[n]["criteri"].items() if not v]; ES[n]["esito"] = "valido" if not m else "ipotesi" if len(m) == 1 else "no"
    p("\nEsiti:"); [p(f"  {n}: Holm {ES[n]['p_holm']}, mancati {[a for a, v in ES[n]['criteri'].items() if not v]} → {ES[n]['esito']}") for n in ES]
    with Pool(4) as po: F = np.array(po.map(_finto, range(400), chunksize=10)).mean(0)
    q = pd.DataFrame(F, ["L1", "L2", "L3", "L4"], ["1 anno", "2 anni", "3 anni", "5 anni", "10 anni"]); q.to_csv(QUI / "quanto_serve.csv"); p("\nQuanto serve per riconoscere una strategia buona (Sharpe 1,3) fra 22:\n" + (100 * q).round().astype(int).to_string())
    (QUI / "risultati.txt").write_text("\n".join(out) + "\n"); (QUI / "esiti.json").write_text(json.dumps(ES, ensure_ascii=False, indent=1, default=lambda v: v.item())); pd.DataFrame(CU).round(6).to_csv(QUI / "curve.csv"); pd.concat(PE, axis=1).round(3).to_csv(QUI / "pesi.csv")


if __name__ == "__main__": main()
