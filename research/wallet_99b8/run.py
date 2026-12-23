"""Prova secondo PREREG.md. Uso: python run.py"""
import sys, warnings
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2])); import motore as M  # noqa: E401,E402
H = M.Path(__file__).resolve().parent; V = {"V1": (None, "tutte"), "V2": (.10, "tutte"), "V3": (.10, "sopra 200"), "V4": (.10, "W3.2 long"), "V5": (.10, "W3.2 fuori")}
VIC = {"base": {}, "ingresso 3%": dict(giu=.03), "ingresso 6%": dict(giu=.06), "passo 1,5%": dict(passo=.015), "passo 4%": dict(passo=.04), "uscita 0,5%": dict(tp=.005), "uscita 2%": dict(tp=.02), "uscita 3%": dict(tp=.03)}
PER = {"18–20": ("2018", "2020"), "21–23": ("2021", "2023"), "24–26": ("2024", "2026")}; N = 300


def lati():
    from radar import weekly as W
    from radar.data import load_all, load_asset
    from radar.features import build_features
    out = {}
    for a, x in (("BTC", load_all()), ("ETH", load_asset("ETH"))):
        f = build_features(x); f = f[f.close.notna()][:"2026-12-21"]; s = W.simulate(f); z = pd.Series(0, pd.date_range("2017-08-17", "2026-12-23", freq="h"))
        for t in s["trades"] + ([s["open"]] if s["open"] else []): z[pd.Timestamp(t["entry"]):(pd.Timestamp(t["exit"]) - pd.Timedelta("1h") if t.get("exit") else z.index[-1])] = 1 if t["side"] in ("long", 1) else -1
        out[a] = z
    return out


def filtri(a, d, L):
    g = d.close.resample("1D").last(); m = (g > g.rolling(200).mean()).shift(1); su = m.reindex(d.index.normalize()).fillna(False).to_numpy(bool); x = L[a].reindex(d.index).fillna(0).to_numpy()
    return {"tutte": np.ones(len(d), bool), "sopra 200": su, "W3.2 long": x == 1, "W3.2 fuori": x == 0}


def lavoro(z):
    a, v, L = z; d = M.dati(a); sl, fi = V[v]; F = filtri(a, d, L)[fi]; F = F & (d.index >= "2018-03-15"); R = {}
    for n, k in VIC.items(): k = dict(k); s = M.segnale(d, k.pop("giu", .04)); R[n] = M.opera(d, s, F, sl=sl, **k)
    T = R["base"]; e = M.curva(d, T, sl=sl); T1 = T[(T.entra >= "2021")]; o, h, l, c = (d[x].to_numpy(float) for x in ("open", "high", "low", "close")); g = np.random.default_rng(99); an = d.index.year.to_numpy(); caso = np.zeros(N)
    for y, k in T1.groupby(T1.entra.dt.year):
        J = np.flatnonzero((an == y) & F); J = g.choice(J, min(700, len(J)), replace=False); r = np.array([M.una(o, h, l, c, i, sl=sl)[1] for i in J]); caso += g.choice(r, (N, len(k))).sum(1)
    return a, v, R, e, caso


m = M.misura


def lui(z): s, lev, ds = z; return lev, s, *M.come_lui(ds, s, lev)  # noqa: E702


if __name__ == "__main__":
    out = []; dici = lambda *x: (print(*x, flush=True), out.append(" ".join(map(str, x))))  # noqa: E731
    L = lati(); Z = {}
    with ProcessPoolExecutor(4) as E:
        for a, v, *r in E.map(lavoro, [(a, v, L) for v in V for a in ("BTC", "ETH")]): Z[a, v] = r
    W = pd.read_csv(H.parent / "quants_md/curve.csv", index_col=0, parse_dates=True)["R2"]; rw = W.pct_change().fillna(0); ver = {}; salva = {}; fm = lambda x: f"{x[0]:+6.1f}%/anno calo {x[1]:6.1f}% r/c {x[2]:.2f}"  # noqa: E731
    dici("W3.2 + opzioni BTC (in uso):", fm(m(W)))
    for v in V:
        A = {a: Z[a, v] for a in ("BTC", "ETH")}; T = {a: A[a][0]["base"] for a in A}; tt = pd.concat([T[a].assign(a=a) for a in A]); D = tt[tt.entra >= "2021"]; q = M.conto([A[a][1] for a in A]); q1 = q["2021":]; med = {}
        for a in A:
            for p, (x, y) in PER.items(): r = T[a][(T[a].entra >= x) & (T[a].entra <= y + "-12-31")].r; med[f"{a} {p}"] = 100 * r.mean() if len(r) else np.nan
        vic = {n: 100 * pd.concat([A[a][0][n].pipe(lambda t: t[t.entra >= "2021"]).r for a in A]).sum() / 2 / 5.98 for n in VIC}
        cs = A["BTC"][2] + A["ETH"][2]; vero = D.r.sum(); p = (1 + (cs >= vero).sum()) / (1 + N); g = q.resample("1D").last().pct_change(); u = (1 + rw + .5 * g.reindex(W.index).fillna(0)).cumprod(); salva[v] = u; x = [(m(W[i:j]), m(u[i:j])) for i, j in (("2021", "2026"), ("2021", "2023"), ("2024", "2026"))]; s = m(q1)
        dici(f"\n{v} · {len(D)} op ({len(D) / 5.98:.0f}/anno) · in utile {100 * (D.r > 0).mean():.0f}% · stop {(D.motivo == 'stop').sum()} · vincita media {100 * D.r[D.r > 0].mean():+.2f}% perdita media {100 * D.r[D.r <= 0].mean():+.2f}% · peggiore {100 * D.r.min():+.1f}% · perdita aperta peggiore {100 * D.peggio.min():.0f}% · durata mediana {(D.esce - D.entra).median()} massima {(D.esce - D.entra).max()}")
        dici("   da sola dal 2021:", fm(s), "· 2018–20:", fm(m(q["2018-03-15":"2020"]))); dici("   media per operazione %:", {k: round(z, 2) for k, z in med.items()}); dici("   vicini, somma %/anno:", {k: round(z, 1) for k, z in vic.items()}); dici(f"   caso: {100 * cs.mean():+.0f}% contro {100 * vero:+.0f}% · p {p:.3f}"); dici("   W3.2+opzioni con aggiunta:", " | ".join(f"{a[2]:.2f}→{b[2]:.2f} ({b[0]:+.1f}%/anno, {b[1]:.1f}%)" for a, b in x))
        ver[v] = [p, all(z > 0 for z in med.values() if z == z), all(z > 0 for z in vic.values()), s[1] >= -10, all(b[2] > a[2] for a, b in x[1:])]
    o = sorted(ver, key=lambda k: ver[k][0]); mm = 0
    for i, k in enumerate(o): mm = max(mm, min(1, ver[k][0] * (5 - i))); ver[k].append(mm)
    dici("\nVERDETTI [media ovunque, vicini, calo ≤10%, aiuta W3.2] e Holm"); [dici(k, x[1:5], f"Holm {x[5]:.3f}", "PASSA" if all(x[1:5]) and x[5] <= .05 else "NON PASSA") for k, x in ver.items()]
    # L: come lui, senza stop, conto nuovo a ogni inizio mese
    ds = {a: M.dati(a) for a in ("BTC", "ETH")}; ix = ds["BTC"].index.intersection(ds["ETH"].index); ds = {a: d.reindex(ix) for a, d in ds.items()}; st = pd.date_range("2018-04-01", "2026-06-01", freq="MS")
    with ProcessPoolExecutor(4) as E: esiti = list(E.map(lui, [(s, lev, ds) for lev in (4, 2) for s in st]))
    for lev in (4, 2):
        es = [e[1:] for e in esiti if e[0] == lev]; g = [(f - s).days / 30.4 for s, f, _ in es if f is not None]; viv = [q for _, f, q in es if f is None]
        dici(f"\nL leva {lev}: {len(es)} partenze mensili 04/2018–06/2026 · azzerati {len(g)} · mesi all'azzeramento: mediana {np.median(g) if g else 0:.0f}, entro 12 mesi {sum(x <= 12 for x in g)} · date", sorted({str(f)[:10] for _, f, _ in es if f is not None}), f"· sopravvissuti {len(viv)}, conto mediano {np.median(viv) if viv else 0:.2f}")
    A = pd.concat([Z[a, "V1"][0]["base"] for a in ds]).sort_values("esce"); w = [(A[(A.esce >= s) & (A.esce < s + pd.Timedelta("18D")) & (A.entra >= s)]) for s in pd.date_range("2018-04-01", "2026-12-01", freq="D")]; w = [x for x in w if len(x) >= 5]; dici(f"Finestre di 18 giorni con almeno 5 operazioni chiuse: {len(w)}, tutte in utile {100 * np.mean([(x.r > 0).all() for x in w]):.0f}%")
    M.FEE = .0002; dici("Costi 0,02% per lato (descrittivo), somma %/anno dal 2021:", {v: round(sum(100 * M.opera(M.dati(a), M.segnale(M.dati(a)), filtri(a, M.dati(a), L)[f] & (M.dati(a).index >= "2021"), sl=k).r.sum() for a in ("BTC", "ETH")) / 2 / 5.98, 1) for v, (k, f) in V.items()}); M.FEE = .001
    dici("W3.2 nel periodo del wallet (05–21/12):", {a: L[a]["2026-12-05":"2026-12-22"].resample("1D").first().value_counts().to_dict() for a in L}, f"· W3.2+opzioni {100 * (W['2026-12-21':].iloc[0] / W['2026-12-04'] - 1):+.1f}%")
    pd.concat([Z[a, v][0]["base"].assign(a=a, v=v) for a, v in Z]).drop(columns=["i", "u"]).to_csv(H / "operazioni.csv.gz", index=False, float_format="%.5f"); pd.DataFrame(salva).assign(W32=W).to_csv(H / "curve.csv", float_format="%.5f"); pd.DataFrame(esiti, columns=["leva", "avvio", "azzerato", "conto"]).to_csv(H / "come_lui.csv", index=False); (H / "risultati.txt").write_text("\n".join(out) + "\n")
