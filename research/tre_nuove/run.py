"""tre_nuove · esecuzione dopo il commit del PREREG. Uso: python run.py A|B|C → risultati_X.txt, esiti_X.json, curve_X.csv"""
import json, sys, warnings
from multiprocessing import Pool

import numpy as np
import pandas as pd

import tn as N
from tn import QUI

warnings.filterwarnings("ignore"); sys.path.insert(0, str(QUI.parent / "w32_unita"))
import wu as U  # noqa: E402
from radar import weekly as W  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402

DA, A1 = "2021-01-01", "2026-11-30"; out, ES, CU = [], {}, {}
FF = {a: x[x["close"].notna()][:A1] for a, x in (("BTC", build_features(load_all())), ("ETH", build_features(load_asset("ETH"))))}
RR = {a: W.simulate(f, DA) for a, f in FF.items()}; EQ = {a: r["equity"].dropna() / 1e4 for a, r in RR.items()}; W32 = (EQ["BTC"] + EQ["ETH"]) / 2


def p(*a): s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


def f(x): return f"{x['finale']:>7} $  CAGR {x['cagr']:>5}%  calo {x['dd']:>6}%  Sharpe {x['sharpe']:>5}  C/D {x['mar']:>5}"


def giudica(n, e, pezzi, ops, plac, modo, vicini, fine=A1):
    """pezzi: rendimenti sul conto per operazione. vicini: liste di curve. Criterio 4 rivisto con Holm in fondo."""
    w = W32[:fine]; x = N.num(e); h1, h2 = e[:"2023-12-31"], e["2023-12-31":]; z = np.sort(np.asarray(pezzi)); s2 = float(np.prod(1 + z[:-2])) if len(z) > 2 else 0.0
    ci = lambda s: s if modo == "gia" else N.insieme(w, s, modo); xc, xw = N.num(ci(e)), N.num(w)  # noqa: E731
    c1 = lambda s: modo == "gia" or (N.num(s)["cagr"] > 0) and N.num(s)["dd"] >= -30  # noqa: E731
    c5 = lambda s: (lambda y: y["cagr"] > xw["cagr"] and y["dd"] >= -30 and y["mar"] >= xw["mar"])(N.num(ci(s)))  # noqa: E731
    vp = [bool(c1(v) and c5(v)) for v in vicini]
    c = {1: bool(c1(e) and x["dd"] >= -30), 2: bool(h1.iloc[-1] > h1.iloc[0] and h2.iloc[-1] > h2.iloc[0]), 3: s2 > 1, 4: None, 5: bool(c5(e)), 6: ops <= 50, 7: sum(vp) * 2 >= len(vp)}
    ES[n] = dict(sola=x, insieme=xc, w32=xw, p1=N.num(h1), p2=N.num(h2), senza2=round(1e4 * s2), n=len(z), vinte=round(100 * float((z > 0).mean())) if len(z) else 0, anno=round(ops, 1), p=plac, vicini=[(N.num(v)["cagr"], N.num(v)["dd"], N.num(ci(v))["cagr"], b) for v, b in zip(vicini, vp)], criteri=c)
    CU[n] = e; CU[n + "+W3.2"] = ci(e)
    p(f"\n{n}: sola    {f(x)} | {len(z)} op. ({ops:.0f}/anno), vinte {ES[n]['vinte']}% | senza 2 migliori {1e4 * s2:.0f} $ | caso p {plac:.3f}")
    p(f"    21–23   {f(N.num(h1))}\n    24–26   {f(N.num(h2))}\n    insieme {f(xc)}\n    W3.2    {f(xw)}\n    vicini (CAGR sola, calo, CAGR insieme, passa) {ES[n]['vicini']}\n    criteri {c}")


def ramo_a():
    b, g = (pd.read_csv(QUI / f"dati/{k}.csv", index_col=0, parse_dates=True).iloc[:, 0] for k in ("btc", "gld")); P = pd.DataFrame({"btc": b, "oro": g.reindex(b.index, method="ffill")})[:A1]
    rg = np.random.default_rng(7)
    def caso(q, base):
        z = q[DA:A1]; t = 0
        for k in rg.integers(8, len(z) - 8, 1000): t += N.conto_rot(P, pd.DataFrame(np.roll(z.to_numpy(), k, 0), z.index, z.columns), DA, A1)[0].iloc[-1] >= base
        return (t + 1) / 1001
    for n, s, te, vic in (("A1", (8,), None, [(6,), (12,)]), ("A2", (4, 8, 12), None, [(3, 6, 10), (6, 10, 14)]), ("A3", (4, 8, 12), .4, [(3, 6, 10), (6, 10, 14)])):
        q = N.quote_rot(P, s, te); e, per, o = N.conto_rot(P, q, DA, A1); giudica(n, e, per[per != 0], o, caso(q, e.iloc[-1]), "70/30", [N.conto_rot(P, N.quote_rot(P, v, te), DA, A1)[0] for v in vic])
        p("    2012–18 mai visto dalla fonte:", f(N.num(N.conto_rot(P, q, "2012-01-01", "2018-12-31")[0])))
    for d, a in ((DA, A1), ("2012-01-01", "2018-12-31")):
        for n, c in (("BTC fermo", (1, 0)), ("oro fermo", (0, 1)), ("50/50 mensile", None)):
            r = P.pct_change()[d:a].fillna(0); e = (1 + r @ np.array(c)).cumprod() if c else (1 + (0.5 * (1 + r).groupby([r.index.year, r.index.month]).cumprod()).sum(axis=1).groupby([r.index.year, r.index.month]).last() - 1).cumprod().set_axis(pd.date_range(d, periods=len(r.groupby([r.index.year, r.index.month])), freq="ME"))
            p(f"  rif. {d[:4]}–{a[:4]} {n:<14}", f(N.num(e)))
    # A4: oro nella parte ferma di ciascun conto W3.2
    ix = W32.index; ferma = {}
    for a, r in RR.items():
        x = pd.Series(1.0, ix)
        for t in r["trades"] + ([r["open"]] if r["open"] else []): x[pd.Timestamp(t["entry"]):pd.Timestamp(t.get("exit") or ix[-1])] = max(0.0, 1 - t["expo"])
        ferma[a] = x
    ro = P.oro.pct_change().fillna(0).reindex(ix); mer = P.oro[P.index.dayofweek == 2]
    def a4(n, sposta=0):
        s = (mer > mer.shift(n)).astype(float); s = pd.Series(np.roll(s.to_numpy(), sposta), s.index + N.G).reindex(P.index).ffill().shift(1).reindex(ix).fillna(0); e = 0; per = []; k = 0
        for a in EQ:
            q = s * ferma[a]; dq = (q - q.shift(1).fillna(0)).abs(); net = q * ro - dq * 0.0005; e = e + (1 + EQ[a].pct_change().fillna(EQ[a].iloc[0] - 1) + net).cumprod() / 2; cam = dq > .02; k += cam.sum(); z = (1 + net / 2).groupby(cam.cumsum()).prod() - 1; per += list(z[z != 0])
        return e, per, k / 5.91
    e, per, k = a4(12); t = sum(a4(12, j)[0].iloc[-1] >= e.iloc[-1] for j in rg.integers(8, len(mer) - 8, 1000)); giudica("A4", e, per, k, (t + 1) / 1001, "gia", [a4(8)[0], a4(16)[0]])
    p("    parte ferma media", {a: round(float(x.mean()), 2) for a, x in ferma.items()}, "| oro sempre nella parte ferma:", f(N.num(sum((1 + EQ[a].pct_change().fillna(0) + ferma[a].shift(1).fillna(1) * ro).cumprod() / 2 for a in EQ))))


def _lun(a):
    import op_engine as eng, superficie as sup
    g, S, d, l = a; r = {}; k = pd.read_csv(QUI.parent / "opzioni_studio/cache/btc_0800.csv", index_col=0, parse_dates=True); s = {t: N.spread_lunedi(g, S, t, sup, eng, d, l) for t in "PC"}
    for c in ("P", "C", "PC"):
        if all(s[t] for t in c): r[c] = N.percorso([s[t] for t in c], k.open_1200, k.open_0800, sup)
    sc = sup.scadenza_vicina(g, 30); v = sup.iv(g, sc, S, "C", F=S)[0] if sc else float("nan"); return (d, l, g), r, v


def ramo_b():
    k = pd.read_csv(QUI.parent / "opzioni_studio/cache/btc_0800.csv", index_col=0, parse_dates=True); FI = "2026-11-23"; lun = [g for g in pd.date_range("2018-01-01", FI, freq="W-MON") if g in k.index]; base = (.2, .1); alt = [(.15, .1), (.25, .1), (.2, .05), (.2, .15)]
    with Pool(4) as po: R = po.map(_lun, [(g, float(k.open_1200[g]), d, l) for d, l in [base] + alt for g in lun], chunksize=40)
    T = {c: {} for c in [base] + alt}; iv = {}
    for (d, l, g), r, v in R: T[(d, l)][g] = r; iv[g] = v
    iv = pd.Series(iv).sort_index(); alta = iv > iv.rolling(13, min_periods=8).mean()  # 13 lunedì ≈ 90 giorni, oggi compreso
    lato = U.verso(RR["BTC"]["trades"] + ([RR["BTC"]["open"]] if RR["BTC"]["open"] else []), EQ["BTC"].index); ix = pd.date_range(DA, FI); rg = np.random.default_rng(7)
    def scelte(c, n, da=DA, verso=None):
        o = []
        for g in lun:
            if g < pd.Timestamp(da) or (n in ("B3", "B4") and not alta[g]): continue
            if n in ("B1", "B3"): t = "PC"
            else:
                v = lato.get(g, 0)
                if not v: continue
                t = ("P" if v > 0 else "C") if verso is None else verso[g]
            if T[c][g].get(t): o.append(T[c][g][t])
        return o
    for n in ("B1", "B2", "B3", "B4"):
        e, z = N.conto_opz(scelte(base, n), ix)
        if n in ("B1", "B3"): pl = (1 + sum(rg.choice(z, len(z)).mean() <= 0 for _ in range(5000))) / 5001
        else: pl = (1 + sum(N.conto_opz(scelte(base, n, verso=dict(zip(lun, rg.choice(["P", "C"], len(lun))))), ix)[0].iloc[-1] >= e.iloc[-1] for _ in range(500))) / 501
        giudica(n, e, z, len(z) / 5.9, pl, "sopra", [N.conto_opz(scelte(c, n), ix)[0] for c in alt], FI)
        p("    media per operazione", f"{100 * z.mean():.2f}% del conto; peggiore {100 * z.min():.1f}%; 2024–26 da solo vedi sopra")
        if n in ("B1", "B3"): e0, z0 = N.conto_opz([x for x in scelte(base, n, "2018-01-01") if x["g"] < pd.Timestamp("2020-12-01")], pd.date_range("2018-01-01", "2020-12-31")); p("    2018–20:", f(N.num(e0)), len(z0), "op.")
        pd.DataFrame([dict(entra=o["g"].date(), scade=o["sc"].date(), lato=o["lato"], esito_su_rischio=round(o["esito"], 3)) for o in scelte(base, n)]).to_csv(QUI / f"segnali_{n}.csv", index=False)


def _caso(a):
    s, kw = a; rg = np.random.default_rng(s); ix = MM["open"].index; V, O = MM["vm"].to_numpy(), MM["open"].to_numpy(); col = np.array(MM["open"].columns); r = []
    for d, q in EV[["data", "q"]].itertuples(index=False):
        i = ix.searchsorted(pd.Timestamp(d)) - kw["prima"]
        if 0 <= i < len(ix):
            ok = np.flatnonzero((V[i] >= 10e6) & np.isfinite(O[i]) & ~OCC[min(i + 30, len(ix) - 1)])
            if len(ok): r.append((col[rg.choice(ok)], d, q))
    return N.short_sblocchi(pd.DataFrame(r, columns=["serie", "data", "q"]), MM, BT, DA, A1, **kw)[0].iloc[-1]


def ramo_c():
    global MM, BT, EV, OCC
    a = pd.read_csv(QUI.parent / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); a = a[~a.serie.str.contains("#|SETTLED|BTCUSDT|USDCUSDT")]; cal = pd.date_range(a.data.min(), A1); MM = {k: a.pivot(index="data", columns="serie", values=v).reindex(cal) for k, v in (("open", "open"), ("high", "high"), ("close", "close"), ("f", "f"), ("vm", "quote_volume"))}
    MM["vm"] = MM["vm"].rolling(30, min_periods=20).mean().shift(1); BT = FF["BTC"][["open", "close", "funding"]].reindex(cal); BT["funding"] = BT.funding.fillna(0); c = FF["BTC"].close; sotto = (c < c.ewm(span=50, adjust=False).mean()).shift(1).reindex(cal).fillna(False).to_numpy(bool)
    sb = pd.read_csv(QUI / "dati/sblocchi.csv.gz"); mp = pd.read_csv(QUI / "dati/mappa.csv"); EV = N.eventi(sb, mp); e3, e8 = N.eventi(sb, mp, .03), N.eventi(sb, mp, .08)
    OCC = pd.DataFrame(0.0, cal, MM["open"].columns)
    for s, d, _ in EV.itertuples(index=False):
        if s in OCC.columns and pd.Timestamp(d) in OCC.index: OCC.loc[pd.Timestamp(d), s] = 1
    OCC = OCC.rolling(61, center=True, min_periods=1).max().to_numpy() > 0
    cl = MM["close"]; rel = np.log(cl).sub(np.log(BT.close), axis=0); righe = []
    for s, d, q in EV.itertuples(index=False):
        i = cal.searchsorted(pd.Timestamp(d))
        if s in cl and 31 <= i < len(cal) - 14 and MM["vm"][s].iloc[i - 30] >= 10e6 and cal[i] >= pd.Timestamp(DA):
            x = rel[s].to_numpy(); med = np.nanmedian(np.where(MM["vm"].iloc[i - 30] >= 10e6, rel.iloc[i - 1] - rel.iloc[i - 31], np.nan)); righe.append((s, d, q, x[i - 1] - x[i - 31], x[i - 1] - x[i - 8], x[min(i + 13, len(cal) - 1)] - x[i - 1], med))
    r = pd.DataFrame(righe, columns=["serie", "data", "q", "m30_0", "m7_0", "p0_14", "altre30"]); r.to_csv(QUI / "studio_sblocchi.csv", index=False); r["extra"] = r.m30_0 - r.altre30
    p(f"Studio degli eventi (contro BTC, log): {len(r)} sblocchi liquidi, {r.serie.nunique()} monete"); [p(f"  {k:<8} media {100 * r[k].mean():6.2f}%  mediana {100 * r[k].median():6.2f}%  in calo {100 * (r[k] < 0).mean():.0f}%  t per moneta {(lambda m: m.mean() / m.std() * len(m) ** .5)(r.groupby('serie')[k].mean()):.2f}") for k in ("m30_0", "m7_0", "p0_14", "altre30", "extra")]
    for n, kw in (("C1", dict(prima=30, dopo=0)), ("C2", dict(prima=30, dopo=0, coperta=True)), ("C3", dict(prima=14, dopo=14, coperta=True)), ("C4", dict(prima=30, dopo=0, filtro=sotto))):
        e, es = N.short_sblocchi(EV, MM, BT, DA, A1, **kw)
        with Pool(4) as po: cs = np.array(po.map(_caso, [(s, kw) for s in range(500)], chunksize=10))
        vic = [N.short_sblocchi(x, MM, BT, DA, A1, **kw)[0] for x in (e3, e8)] + [N.short_sblocchi(EV, MM, BT, DA, A1, **dict(kw, prima=kw["prima"] + d))[0] for d in (-7, 7)]
        giudica(n, e, [x["peso"] for x in es], len(es) / 5.91, (1 + (cs >= e.iloc[-1]).sum()) / 501, "sopra", vic); p(f"    caso: mediana {1e4 * np.median(cs):.0f} $; stop {sum(x['motivo'] == 'stop' for x in es)} su {len(es)}"); pd.DataFrame(es).to_csv(QUI / f"operazioni_{n}.csv", index=False)


if __name__ == "__main__":
    x = sys.argv[1]; {"A": ramo_a, "B": ramo_b, "C": ramo_c}[x](); (QUI / f"risultati_{x}.txt").write_text("\n".join(out) + "\n"); (QUI / f"esiti_{x}.json").write_text(json.dumps(ES, ensure_ascii=False, indent=1, default=float)); pd.DataFrame(CU).round(5).to_csv(QUI / f"curve_{x}.csv")
