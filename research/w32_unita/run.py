"""w32_unita · esecuzione unica dopo il commit del PREREG → risultati.txt, operazioni_alt.csv, curve.csv"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wu as U  # noqa: E402
from wu import A0, A1, E, K  # noqa: E402
import pr_run as P  # noqa: E402
import pr_stat as T  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402

out = []
FF = {a: x[x["close"].notna()] for a, x in {"BTC": build_features(load_all()), "ETH": build_features(load_asset("ETH"))}.items()}
FF = {a: x[:"2026-12-21"] for a, x in FF.items()}


def p(*a):
    s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


def _uno(a): return a, U.moneta(FR[a[0]], a[1])


def nucleo(g, lev=1.0):
    r = {a: K.fase(g).simulate(x, A0, lev=lev) for a, x in FF.items()}; e = {a: v["equity"].dropna() for a, v in r.items()}; b = r["BTC"]; lato = pd.Series(0, e["BTC"].index)
    for t in b["trades"] + ([b["open"]] if b["open"] else []): lato[t["entry"]:(t.get("exit") or lato.index[-1])] = 1 if t["side"] == "long" else -1
    return e, lato, r


def riga(n, e, extra=""):
    x = K.num(e); p(f"  {n:<44} {x['finale']:>7} $  CAGR {x['cagr']:>5}%  calo {x['dd']:>6}%  Sharpe {x['sharpe']:>5}  CAGR/calo {x['mar']:>5} {extra}"); return x


def main():
    global FR
    pn, _, _ = P.carica_ls(); M = E.matrici(pn); pf = E.L.pf14z(pn); M["cal"] = pn["open"].index
    FR = {s: pd.DataFrame({k: pn[k][s] for k in ("open", "high", "low", "close")} | {"funding": pn["f"][s], "pf14z": pf[s]}) for s in M["serie"] if pn["close"][s].notna().sum() >= 320 and np.nanmax(M["liq"][:, M["serie"].get_loc(s)]) >= U.LIQ}
    with Pool(4) as pool: R = pool.map(_uno, [(s, g) for g in range(7) for s in FR], chunksize=20)
    cand = {g: {s: v for (s, h), v in R if h == g and v} for g in range(7)}; N = {g: nucleo(g) for g in range(7)}
    e, lato, det = N[6]; ix = e["BTC"].index; ixa = ix[ix <= A1]; core = (e["BTC"] + e["ETH"].reindex(ix)) / 2
    p(f"Altcoin con abbastanza storia e liquidità almeno una volta: {len(cand[6])} serie\n\n1. ALTCOIN, conto a parte da 10.000 $, dal 2021 al 30/11/2026")
    es, tab, S = {}, [], {}
    for v in ("S1", "S2", "S3", "S4"):
        q = U.scegli(cand[6], M, lato, v); S[v] = q; r = np.array([x["pnl"] for x in q]); c = U.conto_alt(q, ixa); an = len(ixa) / 365.25
        z = U.caso(q, M, 2000); pv = (1 + (z >= r.mean()).sum()) / 2001; L = np.array([x["lato"] for x in q]); top = sorted(q, key=lambda x: -x["pnl"])[:2]
        riga(v, c, f"| operazioni {len(q)} ({len(q) / an:.1f}/anno) vinte {100 * (r > 0).mean():.0f}% media {100 * r.mean():+.1f}% (caso {100 * z.mean():+.1f}%, p {pv:.3f}) | long {(L > 0).sum()}: {100 * r[L > 0].mean() if (L > 0).any() else 0:+.1f}%  short {(L < 0).sum()}: {100 * r[L < 0].mean() if (L < 0).any() else 0:+.1f}%")
        h = [float(c[b] / c[a]) - 1 for a, b in ((ixa[0], pd.Timestamp("2023-12-31")), (pd.Timestamp("2023-12-31"), ixa[-1]))]; s2 = float(U.conto_alt([x for x in q if not any(x is y for y in top)], ixa).iloc[-1]) - 1
        gg = [float(U.conto_alt(U.scegli(cand[g], M, N[g][1], v), ixa).iloc[-1]) - 1 for g in range(7)]; u = .85 * core[ixa] / core[ixa[0]] + .15 * c; a, b = K.num(core[ixa]), K.num(u)
        p(f"     2021–23 {100 * h[0]:+.0f}%  2024–26 {100 * h[1]:+.0f}%  senza le 2 migliori {100 * s2:+.0f}%  7 giorni LUN→DOM {[round(100 * x) for x in gg]}  | 85/15 con W3.2: {b['finale']} $, calo {b['dd']}%, Sharpe {b['sharpe']}, CAGR/calo {b['mar']} (W3.2 sola {a['finale']} $, {a['dd']}%, {a['sharpe']}, {a['mar']})")
        es[v] = dict(p=pv, c1=r.mean() > 0, c2=min(h) > 0 and s2 > 0, c3=float(K.sharpe(K.sett(u).to_numpy())) > float(K.sharpe(K.sett(core[ixa]).to_numpy())) and b["cagr"] / -b["dd"] > a["cagr"] / -a["dd"], c4=sum(x > 0 for x in gg) >= 5, c5=len(q) / an <= 15 and (r > 0).mean() >= .5)
        tab += [dict(var=v, moneta=U.spoglia(x["serie"]), lato="long" if x["lato"] > 0 else "short", entra=x["entra"].date(), fine=x["fine"].date(), aperta=x["aperta"], expo=x["expo"], pnl=round(100 * x["pnl"], 2)) for x in q]
    corr, _ = T.holm({k: v["p"] for k, v in es.items()}); buone = []
    for v, x in es.items():
        x["c1"] = bool(x["c1"] and corr[v] <= .05); ok = all(x[f"c{i}"] for i in range(1, 6)); buone += [v] * ok
        p(f"  {v}: Holm {corr[v]:.3f} · criteri 1–5 {['sì' if x[f'c{i}'] else 'NO' for i in range(1, 6)]} → {'PASSA' if ok else 'RESPINTA'}")
    pd.DataFrame(tab).to_csv(HERE / "operazioni_alt.csv", index=False)

    p("\n2. OPZIONI + W3.2 nello stesso conto, 10.000 $ dal 2021 al 21/12/2026"); ops = U.operazioni_opzioni(); rw = e["BTC"].pct_change().fillna(0); cl = FF["BTC"]["close"]; et = e["ETH"].reindex(ix) / e["ETH"].iloc[0]
    ing = [t["entry"] for t in det["BTC"]["trades"] + ([det["BTC"]["open"]] if det["BTC"]["open"] else [])]
    con = lambda o, q=.05: (lambda z: ((z[0] + et) / 2, z[1]))(U.conto_opzioni(rw, cl, o, q, ing))  # noqa: E731
    base, esi = con(ops); best = sorted(esi, key=lambda x: -x["utile"])[:2]; nb = [x["n"] for x in best]
    a = riga("W3.2 com'è", core); b = riga("W3.2 + opzioni 5%", base, f"| {len(esi)} opzioni, in guadagno {sum(x['utile'] > 0 for x in esi)}"); sb = riga(f"  senza le 2 migliori (n. {nb})", con([o for o in ops if o["n"] not in nb])[0]); riga("  senza quella di dicembre 2026", con([o for o in ops if o["n"] != 23])[0])
    riga("  premio 2,5%", con(ops, .025)[0]); riga("  premio 10%", con(ops, .10)[0]); solo = U.conto_opzioni(rw * 0, cl, ops, .05)[0]; riga("  solo opzioni BTC, 5% per volta", solo)
    ver = pd.read_csv(HERE.parent / "opzioni_studio/b0r_prezzi_veri.csv").set_index("entra"); alt = [dict(o, mult=float(ver["mult_veri"][str(o["entra"].date())])) if o["n"] != 23 else o for o in ops]
    riga("  esiti dal singolo scambio vero (b0r)", con(alt)[0]); riga("  premi pagati il 15% in più", con([dict(o, mult=o["mult"] / 1.15) for o in ops])[0])
    p("  Operazioni W3.2 dal 2021:", {a_: (len(v["trades"]) + bool(v["open"]), sum(t["pnl"] > 0 for t in v["trades"])) for a_, v in det.items()}, "(totale con aperta, chiuse in guadagno)")
    for l_ in (1.1, 1.2): x = nucleo(6, l_)[0]; riga(f"  W3.2 con leva {l_} (confronto)", (x["BTC"] + x["ETH"].reindex(ix)) / 2)
    m = [(K.num(core[i:j])["mar"], K.num(base[i:j])["mar"]) for i, j in (("2021", "2023"), ("2024", "2026"))]; p("  CAGR/calo W3.2 → con opzioni: 2021–23", m[0], " 2024–26", m[1])
    okop = all(y > x for x, y in m) and sb["finale"] >= .95 * a["finale"]; p("  OPZIONI:", "conviene unirle" if okop else "non conviene secondo i criteri")
    for x in esi: p(f"    n. {x['n']} {x['entra'].date()} → {x['fine'].date()}  premio {1e4 * x['premio'] / 2:.0f} $  utile {1e4 * x['utile'] / 2:+.0f} $")
    ann = lambda z: {int(k): round(100 * float(v)) for k, v in (lambda y: y / y.shift(1).fillna(z.iloc[0]) - 1)(z.groupby(z.index.year).last()).items()}  # noqa: E731
    p("\n3. Anno per anno: W3.2", ann(core), "· con opzioni", ann(base));
    p("\n4. UNIONE FINALE:", "W3.2" + (" + opzioni" if okop else "") + (f" + altcoin {buone}" if buone else " · nessuna altcoin"))
    pd.DataFrame({"w32": core, "w32_opzioni": base, "solo_opzioni": solo} | {v: U.conto_alt(S[v], ixa).reindex(ix) for v in S}).round(5).to_csv(HERE / "curve.csv")
    (HERE / "risultati.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
