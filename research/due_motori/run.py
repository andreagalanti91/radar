"""due_motori · fase 2, una sola esecuzione dopo il commit del PREREG → risultati.txt, curve.csv"""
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
import pr_stat as T  # noqa: E402

A0, A1 = "2021-01-01", "2026-11-30"
out = []


def p(*a):
    s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


def _uno(a):
    g, mult, senza = a
    return E.libro(M, g, E.D(), mult, senza)


def w32():
    """Per ogni giorno di chiusura g: rendimento giornaliero di W3.2 (BTC ed ETH, conti separati) e quota di capitale fermo."""
    from radar.data import load_all, load_asset
    from radar.features import build_features
    f = {"BTC": build_features(load_all()), "ETH": build_features(load_asset("ETH"))}; f = {a: x[x["close"].notna()] for a, x in f.items()}
    ris = {}
    for g in range(7):
        W, eq, val = K.fase(g), [], []
        for x in f.values():
            r = W.simulate(x, A0); e = r["equity"] / r["equity"].iloc[0]; n = pd.Series(0.0, e.index)
            for o in r["trades"] + ([r["open"]] if r["open"] else []): n[o["entry"]:(o.get("exit") or e.index[-1])] = o["expo"]
            eq.append(e / 2); val.append(n * e / 2)                      # impegnato ≈ esposizione d'ingresso × conto
        tot = eq[0] + eq[1]; ris[g] = (tot.pct_change().fillna(0), (1 - (val[0] + val[1]) / tot).clip(0, 1))
    return ris


def main():
    global M
    pn, _, _ = P.carica_ls(); M = E.matrici(pn)
    d = pd.read_csv(E.HERE.parent / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); btc = d[d["serie"] == "BTCUSDT"].set_index("data")
    fd = E.fattori(M, E.D(), btc)[A0:A1]; F = E.sett(fd); rf = (P.rf_giornaliero() / 365.25).reindex(fd.index)
    with Pool(4) as pool: base, doppi = np.array_split(np.array(pool.map(_uno, [(g, m, None) for m in (1.0, 2.0) for g in range(7)]), dtype=object), 2)
    contr = sum(r["contr"] for r in base); top = contr.nlargest(3); senza = np.isin(M["serie"], top.index)
    with Pool(4) as pool: st3 = pool.map(_uno, [(g, 1.0, senza) for g in range(7)])
    gio = lambda rr: pd.concat([r["eq"].pct_change() for r in rr], axis=1).mean(axis=1)[A0:A1]  # noqa: E731
    L = gio(base); ecc = lambda x: E.sett(x) - E.sett(rf)  # noqa: E731

    def riga(n, y, B=4000):
        a = T.alfa(y, F, 8, B=B); p(f"  {n:<34} {a['alfa']:+6.1f} ± {a['es']:.1f}  t {a['t']:+.2f}  p {a['p']:.3f}  90% [{a['lo90']:+.1f}; {a['hi90']:+.1f}]  beta {a['beta'][0]:+.2f}/{a['beta'][1]:+.2f}  n {a['n']}"); return a
    y = ecc(L); es = {}
    p("1. Libro: alfa netta meno liquidità, punti l'anno"); a = riga("media 7 tranche, 2021–26", y); es["1 significativa (p ≤ 0,025)"] = a["alfa"] > 0 and a["p"] <= .025
    b = [riga(n, z) for n, z in (("2021–23", y[:"2023"]), ("2024–26", y["2024":]), ("senza il 2021", y["2022":]))]; es["2 metà e senza 2021"] = all(x["alfa"] > 0 for x in b)
    c = [riga(f"tranche {K.GIORNI[g]}", ecc(base[g]["eq"].pct_change()[A0:A1]), 1000) for g in range(7)]; es["3 almeno 6 tranche"] = sum(x["alfa"] > 0 for x in c) >= 6
    k = [riga("costi doppi", ecc(gio(doppi))), riga("senza i 3 mesi migliori", T.senza_mesi_migliori(y)), riga(f"senza {', '.join(x.split('#')[0] for x in top.index)}", ecc(gio(st3)))]
    es["4 costi doppi, mesi, monete"] = all(x["alfa"] > 0 for x in k)
    n = (L.index[-1] - L.index[0]).days / 7
    p("  libro da solo:", T.metriche((1 + L).cumprod()), "\n  anni", T.per_anno((1 + L).cumprod()))
    p(f"  ordini a settimana per tranche {sum(r['ordini'][A0:A1].sum() for r in base) / 7 / n:.1f} · rotazione {sum(r['rot'][A0:A1].sum() for r in base) / 7 / n:.2f}")
    p("\n2. Insieme a W3.2 (10.000 $ dal 2021 al 30/11/2026)"); mig, dd, cur = [], [], {}
    for g, (r, fermo) in w32().items():
        r, fermo = r.reindex(L.index).fillna(0), fermo.reindex(L.index).ffill().fillna(1)
        serie = {"sola": r, "con titoli di stato": r + fermo * rf.fillna(0), "due motori": r + fermo * L.fillna(0) - fermo.diff().abs().fillna(0) * 0.001}
        m = {k_: K.num((1 + v).cumprod()) for k_, v in serie.items()}; s = {k_: float(K.sharpe(E.sett(v).to_numpy())) for k_, v in serie.items()}
        mig.append(s["due motori"] > s["con titoli di stato"]); dd.append(m["due motori"]["dd"] - m["con titoli di stato"]["dd"])
        cur |= {f"{K.GIORNI[g]} {k_}": (1 + v).cumprod() for k_, v in serie.items()}
        p(f"  {K.GIORNI[g]} fermo {100 * fermo.mean():.0f}% corr {r.corr(L):+.2f} | " + " | ".join(f"{k_}: {v['finale']} $, calo {v['dd']}%, Sharpe {v['sharpe']}" for k_, v in m.items()))
    es["5 insieme migliore"] = sum(mig) >= 6 and np.mean(dd) >= 0; p(f"  migliora in {sum(mig)} giorni su 7 · differenza media di calo {np.mean(dd):+.1f} punti")
    pd.DataFrame(cur | {"libro": (1 + L).cumprod()}).round(5).to_csv(HERE / "curve.csv")
    p("\n3. ESITO"); [p(f"  {k_}: {'sì' if v else 'NO'}") for k_, v in es.items()]
    v = list(es.values()); p("  VERDETTO:", "PASSA (carta)" if all(v) else "IPOTESI" if all(v[1:4]) and a["alfa"] > 0 else "RESPINTA")
    (HERE / "risultati.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
