"""alt50 · esecuzione unica dopo il commit del PREREG → risultati.txt, strategie.csv, coppie.csv, scelte.csv, curve.csv"""
import json, sys, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import a50 as A  # noqa: E402
import pr_run as P, pr_stat as T  # noqa: E402
from wu import E, K  # noqa: E402
import importlib.util
_sp = importlib.util.spec_from_file_location("wu_run", HERE.parent / "w32_unita/run.py"); _ = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_)
out = []; A0, MET, A1 = "2021-01-01", "2024-01-01", "2026-11-30"


def p(*a): s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


def _una(s):
    f = FR[s]; off = CAL.get_loc(f.index[0]); at = A.atr_sett(f).to_numpy(); sg = A.segnali(f, BTC); r = []
    for rit in (0, 1): r += [(s, k, rit, a + off, z + off, v, q) for k, x in sg.items() for a, z, v, q in A.operazioni(f, x, at, rit)]
    w = A.di_w32(f); return r + [(s, "A1", 0, a + off, z + off, v, q) for a, z, v, q in w]


def main():
    global FR, BTC, CAL
    pn, _S, _b = P.carica_ls(); b = pd.read_csv(HERE.parent / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); b = b[(b["serie"] == "BTCUSDT") & (b["data"] >= "2020-01-01")].set_index("data"); M = E.matrici(pn); CAL = pn["open"].index; pf = E.L.pf14z(pn); BTC = b["close"].reindex(CAL).ffill(); ser = list(M["serie"]); ns = len(ser)
    i0, im, i1 = (CAL.get_loc(pd.Timestamp(x)) for x in (A0, MET, A1)); T_ = len(CAL)
    with np.errstate(invalid="ignore"): amm = (M["eta"] >= 120) & (M["vol"] > 0) & (M["fok"] >= 6) & np.isfinite(M["liq"])
    top = np.zeros((T_, ns), bool)
    for i in range(i0 - 1, T_): ok = np.flatnonzero(amm[i]); top[i, ok[np.argsort(-M["liq"][i, ok], kind="stable")][:50]] = True
    righe = json.loads((HERE.parents[1] / "data/scanner.json").read_text())["righe"]; oggi = {}
    for x in sorted(righe, key=lambda x: x.get("rk") or 999):
        if x["t"] in ("BTC", "ETH"): continue
        s = [c for c in ser if c.split("#")[0].split("_")[0] in (x["t"] + "USDT", "1000" + x["t"] + "USDT") and pn["close"][c].iloc[-1] == pn["close"][c].iloc[-1]]
        if s and len(oggi) < 50: oggi[s[0]] = (x["t"], x["rk"])
    usa = [s for k, s in enumerate(ser) if top[:, k].any() or s in oggi]; FR = {}
    for s in usa:
        f = pd.DataFrame({k: pn[k][s] for k in ("open", "high", "low", "close")} | {"funding": pn["f"][s], "pf14z": pf[s]}); a, z = f["close"].first_valid_index(), f["close"].last_valid_index(); f = f[a:z]
        if len(f) >= 160: f[["open", "high", "low", "close"]] = f[["open", "high", "low", "close"]].ffill(); FR[s] = f
    p(f"Serie entrate almeno una volta fra le 50: {int(top.any(0).sum())}; prime 50 di oggi con dati: {len(oggi)}; monete ammesse a inizio 2021: {int(top[i0].sum())}")
    with Pool(4) as pool: R = pool.map(_una, list(FR), chunksize=8)
    e, lato, _r = _.nucleo(6); ix = CAL[(CAL >= A0) & (CAL <= A1)]; core = ((e["BTC"] + e["ETH"].reindex(e["BTC"].index)) / 2).reindex(ix); core /= core.iloc[0]; lat = lato.reindex(CAL).fillna(0).to_numpy()
    k_ = {s: j for j, s in enumerate(ser)}; tr = {(a, r): [] for a in A.NOMI for r in (0, 1)}
    for x in (y for r in R for y in r):
        s, st, rit, a, z, v, q = x; j = k_[s]; x_ = 1.0; liq = M["liq"][a - 1, j]; n = 0.0015 * 2 * min(1.0, 1.0)
        t = dict(s=s, st=st, a=a, z=z, v=v, p=q, extra=0.002 if not liq >= 100e6 else 0.0, costo=n, top=bool(top[a - 1, j]))
        tr[st, rit].append(t)
        if st == "A1" and lat[a] == v: tr["A2", 0].append(dict(t, st="A2"))
    tutte = [t for a in A.NOMI for t in tr[a, 0]]; dal = lambda L, a=i0, z=T_: [t for t in L if a <= t["a"] < z]  # noqa: E731
    dC = pn["close"].pct_change(fill_method=None) - pn["f"].fillna(0); al = dC.where(pd.DataFrame(np.r_[top[:1] & False, top[:-1]], CAL, ser)).mean(axis=1); bt = BTC.pct_change() - b["f"].reindex(CAL).fillna(0)
    sett = lambda x: np.expm1(np.log1p(x.fillna(0)).resample("W-SUN").sum())  # noqa: E731
    F = pd.concat([sett(bt[ix]), sett(al[ix])], axis=1); ris, cur, ps = [], {"w32": core}, {}

    def misura(nome, L, posti, a0, rit=None, extra_p=None):
        c = lambda q, m=0.0: pd.Series(A.portafoglio(q, T_, posti, m), CAL)[CAL[a0]:A1]  # noqa: E731
        eq = c(L); y = T.alfa(sett(eq.pct_change()), F, 8.0); u = np.array([A.esito(t) for t in L]); an = len(eq) / 365.25; m5 = sorted(L, key=lambda t: -A.esito(t))[:5]; ids = {id(t) for t in m5}
        h1, h2 = eq[MET] - 1, eq.iloc[-1] / eq[MET] - 1; s5, dop = c([t for t in L if id(t) not in ids]).iloc[-1] - 1, c(L, 1.0).iloc[-1] - 1; ri = c(rit).iloc[-1] - 1 if rit is not None else np.nan
        k0 = core[eq.index[0]:] / core[eq.index[0]]; mix = .85 * k0 + .15 * eq; n0, n1 = K.num(k0), K.num(mix); m = K.num(eq); cur[nome] = eq
        v = np.array([t["v"] for t in L]); d = dict(strategia=nome, finale=m["finale"], calo=m["dd"], sharpe=m["sharpe"], operazioni=len(L), anno=round(len(L) / an), vinte=round(100 * (u > 0).mean()), media=round(100 * u.mean(), 2),
                 long=round(100 * u[v > 0].mean(), 2), short=round(100 * u[v < 0].mean(), 2), alfa=round(y["alfa"], 1), es=round(y["es"], 1), p=max(y["p"], extra_p or 0), r2123=round(100 * h1), r2426=round(100 * h2), senza5=round(100 * s5), doppi=round(100 * dop),
                 ritardo=None if rit is None else round(100 * ri), mix_sharpe=f"{n1['sharpe']} / {n0['sharpe']}", mix_mar=f"{n1['mar']} / {n0['mar']}")
        d["c2"], d["c3"], d["c4"] = min(h1, h2) > 0, s5 > 0 and dop > 0 and not ri <= 0, n1["sharpe"] > n0["sharpe"] and n1["mar"] > n0["mar"]; ps[nome] = d["p"]; ris.append(d)

    for a in A.NOMI: misura(a, [t for t in dal(tr[a, 0]) if t["top"]], 50, i0, None if a in ("A1", "A2") else [t for t in dal(tr[a, 1]) if t["top"]])
    # M: impara
    rng = np.random.default_rng(1); LM, sc, vera, finta = [], [], 0.0, np.zeros(1000); per = {}
    for t in tutte: per.setdefault((t["s"], t["st"]), []).append(t)
    for anno in range(2022, 2027):
        g0 = CAL.get_loc(pd.Timestamp(f"{anno}-01-01")); g1 = CAL.get_loc(pd.Timestamp(f"{anno + 1}-01-01")) if anno < 2026 else T_; pr = {ser[j] for j in np.flatnonzero(top[g0 - 1])}
        s, cand = A.impara(tutte, pr, {x: M["eta"][g0 - 1, k_[x]] for x in ser}, g0); res = {c: sum(A.esito(t) for t in per[c] if g0 <= t["a"] < g1) for c in cand}; LM += [t for c in s for t in per[c] if g0 <= t["a"] < g1]
        vera += sum(res[c] for c in s) / 10; gr = {}; [gr.setdefault(c[0], []).append(c) for c in cand]; mon = sorted(gr)
        for q in range(1000):
            for x in rng.permutation(len(mon))[:len(s)]: finta[q] += res[gr[mon[x]][rng.integers(len(gr[mon[x]]))]] / 10
        sc += [dict(anno=anno, moneta=c[0], strategia=c[1], operazioni=sum(g0 <= t["a"] < g1 for t in per[c]), esito=round(100 * res[c], 1)) for c in s]; p(f"M {anno}: candidate {len(cand)}, scelte {[(c[0].replace('USDT', ''), c[1], round(100 * res[c])) for c in s]}")
    pm = (1 + (finta >= vera).sum()) / 1001; p(f"M somma degli esiti {100 * vera:+.0f}% contro caso {100 * finta.mean():+.0f}% (p {pm:.3f})"); misura("M", LM, 10, CAL.get_loc(pd.Timestamp("2022-01-01")), None, pm)
    co, ok = T.holm(ps)
    for d in ris: d["holm"] = round(co[d["strategia"]], 3); d["c1"] = ok[d["strategia"]] and d["alfa"] > 0; d["esito"] = "PASSA" if all(d[f"c{i}"] for i in range(1, 5)) else "respinta"
    R_ = pd.DataFrame(ris); R_.to_csv(HERE / "strategie.csv", index=False); p("\nSTRATEGIE (prime 50 del momento, 10.000 $; M dal 2022)"); pd.set_option("display.width", 300, "display.max_columns", 50); p(R_.drop(columns=["c1", "c2", "c3", "c4", "p"]).to_string(index=False)); p(R_[["strategia", "c1", "c2", "c3", "c4", "esito"]].to_string(index=False))
    x = K.num(core); p("W3.2 nello stesso periodo:", x); q = (1 + al[ix].fillna(0)).cumprod(); p("Tenere le 50 altcoin (peso uguale):", K.num(q))
    # persistenza delle coppie e tabella moneta per moneta
    cp = []
    for (s, st), L in per.items():
        a, z = [A.esito(t) for t in dal(L, i0, im)], [A.esito(t) for t in dal(L, im)]
        if a or z: cp.append(dict(serie=s, moneta=oggi.get(s, (s, None))[0], rango=oggi.get(s, (s, None))[1], strategia=st, n1=len(a), e1=100 * (np.prod(np.maximum(1 + np.array(a), 0)) - 1) if a else np.nan, m1=100 * np.mean(a) if a else np.nan, n2=len(z), e2=100 * (np.prod(np.maximum(1 + np.array(z), 0)) - 1) if z else np.nan, m2=100 * np.mean(z) if z else np.nan, vinte=100 * np.mean(np.array(a + z) > 0)))
    C = pd.DataFrame(cp).round(2); C.to_csv(HERE / "coppie.csv", index=False); p("\nPERSISTENZA (coppie con almeno 5 operazioni in ciascun periodo)")
    for nome, Q in (("tutte le monete", C), ("prime 50 di oggi", C[C.rango.notna()])):
        Q = Q[(Q.n1 >= 5) & (Q.n2 >= 5)]; u, v = Q.m1 > 0, Q.m2 > 0; r = Q.m1.rank().corr(Q.m2.rank()); rs = np.median([g.m1.rank().corr(g.m2.rank()) for _k, g in Q.groupby("strategia") if len(g) > 9])
        t = Q[Q.m1 >= Q.m1.quantile(.9)]; p(f"  {nome}: {len(Q)} coppie, Spearman {r:+.2f} (dentro la stessa strategia, mediana {rs:+.2f}); positive nel 2021–23 {100 * u.mean():.0f}%, nel 2024–26 {100 * v.mean():.0f}%, in entrambi {100 * (u & v).mean():.0f}% (attese se indipendenti {100 * u.mean() * v.mean():.0f}%); il 10% migliore del 2021–23 dopo: {100 * (t.m2 > 0).mean():.0f}% positive")
    pd.DataFrame(sc).to_csv(HERE / "scelte.csv", index=False); pd.DataFrame(cur).round(4).to_csv(HERE / "curve.csv"); (HERE / "risultati.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
