"""coro · fase 2 (una sola esecuzione, dopo il commit del PREREG). Uso: python3 research/coro/run.py → risultati.txt, curve.csv, alt.csv"""
from __future__ import annotations

import itertools
import multiprocessing as mp
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coro as K  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import _z, build_features  # noqa: E402

HERE, W0 = Path(__file__).resolve().parent, "2021-01-01"
out: list[str] = []


def p(*a):
    s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


def blocchi(n, B, L=13.0, seme=20261222):
    rng = np.random.default_rng(seme); w = np.zeros((B, n)); i = rng.integers(0, n, B); r = np.arange(B)
    for _ in range(n):
        w[r, i] += 1; i = np.where(rng.random(B) < 1 / L, rng.integers(0, n, B), (i + 1) % n)
    return w


def sharpe_pesato(w, x):
    """w: B × n; x: n × k con NaN ammessi → B × k (Sharpe annuo; 0 se senza variazione)."""
    m = np.isfinite(x).astype(float); y = np.nan_to_num(x)
    n, a, b = w @ m, w @ y, w @ (y * y)
    with np.errstate(all="ignore"):
        mu = a / n; sd = np.sqrt(np.maximum(b / n - mu ** 2, 0) * n / (n - 1)); s = mu / sd * np.sqrt(365.25 / 7)
    return np.where(np.isfinite(s) & (sd > 1e-9), s, 0.0)


def rif(g, f, start):
    """R: W3.2 del tool con chiusura nel giorno g, conti separati in parti uguali."""
    e = [K.fase(g).simulate(x, start)["equity"] for x in f.values()]
    return sum(x.reindex(e[0].index).ffill() / x.iloc[0] for x in e) / len(e)


def da_operazioni(f, start):
    """C3: obiettivi e uscite a stop dalle operazioni di W3.2 della domenica."""
    T, z = {}, {}
    for a, x in f.items():
        r = K.W.simulate(x, start); t = pd.Series(0.0, x.index[x.index >= start])
        for o in r["trades"] + ([r["open"]] if r["open"] else []):
            s = 1 if o["side"] == "long" else -1; i = t.index.get_loc(pd.Timestamp(o["entry"]))
            if o.get("exit"):
                j = t.index.get_loc(pd.Timestamp(o["exit"])); tocco = o["reason"] in ("stop", "trail")
                t.iloc[max(i - 1, 0):j - (0 if tocco else 1)] = s * o["expo"]
                if tocco: z[(a, t.index[j])] = o["exit_px"] / (1 - K.W.SLIP * s)
            else: t.iloc[i - 1:] = s * o["expo"]
        T[a] = t
    return pd.DataFrame(T), z


def riga(n, e, extra=""):
    x = K.num(e); p(f"  {n:<40} {x['finale']:>7} $  CAGR {x['cagr']:>5}%  calo {x['dd']:>6}%  Sharpe {x['sharpe']:>5}  CAGR/calo {x['mar']:>5} {extra}"); return x


def moneta(arg):
    """Una altcoin: rendimenti settimanali del coro (conto proprio) e dei 7 R, dal giorno 365 del tratto."""
    s, d = arg
    f = pd.DataFrame({k: d[k] for k in ("open", "high", "low", "close")}); f["funding"] = d["f"]
    v = d["quote_volume"]; f["pf14z"] = _z(((2 * d["tbs"] - 1) * v).rolling(14).sum() / v.rolling(14).sum(), 180)
    f = f.asfreq("D").ffill(); st = str(f.index[365].date())
    c = K.conto(pd.DataFrame({"X": K.voti(f, None, st)[0].mean(1)}, index=f.index)[st:], {"X": f}, True)["eq"]
    r = {"coro": K.sett(c)} | {f"R{g}": K.sett(K.fase(g).simulate(f, st)["equity"]) for g in range(7)}
    return s, pd.DataFrame(r)


def alt():
    x = pd.read_csv(HERE.parent / "premi/cache/alt_1d.csv.gz", parse_dates=["data"])
    fuori = set(re.findall(r"\w+", "\n".join(r.split("#")[0] for r in (HERE.parent / "premi/escluse.txt").read_text().splitlines())))
    g = [(s, d.set_index("data").sort_index()) for s, d in x.groupby("serie")]
    g = [(s, d) for s, d in g if len(d) >= 1100 and re.split(r"USDT", s)[0] not in fuori]
    with mp.Pool(mp.cpu_count()) as pool: return dict(pool.map(moneta, g, chunksize=2))


def main():
    suf = ""
    if "--deriva" in sys.argv: K.DERIVA, suf = True, "_deriva"; p("DEVIAZIONE 1: quantità ferme fra un cambio di obiettivo e l'altro")
    f = {"BTC": build_features(load_all()), "ETH": build_features(load_asset("ETH"))}
    f = {a: x[x["close"].notna()] for a, x in f.items()}
    fine = min(x.index[-1] for x in f.values()); f = {a: x[:fine] for a, x in f.items()}
    V = {a: K.voti(x, None, W0)[0] for a, x in f.items()}
    ix = f["BTC"].index[f["BTC"].index >= W0]
    vo = lambda sel: pd.DataFrame({a: pd.Series(V[a][:, sel].mean(1), f[a].index).reindex(ix) for a in f})  # noqa: E731
    tutti = np.arange(len(K.FAMIGLIA)); T = vo(tutti)
    p("Dati fino al", fine.date(), "· membri per asset", len(tutti))

    p("\n1. BTC+ETH dal 2021 (10.000 $)")
    R = {g: rif(g, f, W0) for g in range(7)}
    for g in range(7): riga(f"R · W3.2, chiusura {K.GIORNI[g]}" + (" (in uso)" if g == 6 else ""), R[g])
    c2 = K.conto(T, f, True); c1 = K.conto(T, f, False); t3, z3 = da_operazioni(f, W0); c3 = K.conto(t3, f, True, forzate=z3)
    anni = (ix[-1] - ix[0]).days / 365.25
    ex = lambda c: f" ordini/anno {c['ordini'] / anni:.0f}  esposizione media {100 * c['lordo'].mean():.0f}%  giorno peggiore {100 * c['eq'].pct_change().min():.1f}%"  # noqa: E731
    riga("C2 · coro, conto condiviso (CANDIDATO)", c2["eq"], ex(c2)); riga("C1 · coro, conti separati", c1["eq"], ex(c1))
    riga("C3 · W3.2 domenica, conto condiviso", c3["eq"], ex(c3))
    pd.DataFrame({"C2": c2["eq"], "C1": c1["eq"], "C3": c3["eq"], **{f"R_{K.GIORNI[g]}": R[g] for g in R}, "voto_BTC": T["BTC"], "voto_ETH": T["ETH"]}).round(5).to_csv(HERE / f"curve{suf}.csv")

    S = pd.DataFrame({"C2": K.sett(c2["eq"]), "C1": K.sett(c1["eq"]), "C3": K.sett(c3["eq"])} | {f"R{g}": K.sett(R[g]) for g in R})["2021-01-04":]
    Rn = [f"R{g}" for g in range(7)]; sh = lambda d: pd.Series(K.sharpe(d.to_numpy()), d.columns)  # noqa: E731
    s = sh(S); esito = {}
    esito["1 Sharpe > media dei 7 e di almeno 6 giorni"] = bool(s["C2"] > s[Rn].mean() and (s["C2"] > s[Rn]).sum() >= 6)
    p(f"\n2. Criteri\n  Sharpe C2 {s['C2']:.2f} · media dei 7 R {s[Rn].mean():.2f} · batte {(s['C2'] > s[Rn]).sum()} giorni su 7 · C1 {s['C1']:.2f} · C3 {s['C3']:.2f}")
    w = blocchi(len(S), 5000); b = sharpe_pesato(w, S.to_numpy()); b = pd.DataFrame(b, columns=S.columns)
    for n, x, y in (("C2 − media R", b["C2"] - b[Rn].mean(axis=1), s["C2"] - s[Rn].mean()), ("C2 − domenica", b["C2"] - b["R6"], s["C2"] - s["R6"]),
                    ("C1 − media R", b["C1"] - b[Rn].mean(axis=1), s["C1"] - s[Rn].mean()), ("C3 − domenica", b["C3"] - b["R6"], s["C3"] - s["R6"])):
        p(f"  differenza di Sharpe {n}: {y:+.2f} ± {x.std():.2f} (p {np.mean(x - x.mean() >= y):.3f}) — non decide")
    m = {k: sh(S[a:z]) for k, a, z in (("2021–23", "2021", "2023"), ("2024–26", "2024", "2026"))}
    for k, q in m.items(): p(f"  {k}: C2 {q['C2']:.2f} · media R {q[Rn].mean():.2f} · domenica {q['R6']:.2f}")
    esito["2 Sharpe > media in entrambe le metà"] = all(q["C2"] > q[Rn].mean() for q in m.values())
    vol = S[Rn].std().mean(); y = S * vol / S.std(); e = pd.concat([pd.DataFrame(1.0, [S.index[0] - pd.Timedelta(days=7)], S.columns), (1 + y).cumprod()])
    dd = (e / e.cummax() - 1).min(); fi = e.iloc[-1]
    p(f"  a pari volatilità: C2 {1e4 * fi['C2']:.0f} $, calo {100 * dd['C2']:.1f}% · R mediana {1e4 * fi[Rn].median():.0f} $, calo medio {100 * dd[Rn].mean():.1f}% · domenica {1e4 * fi['R6']:.0f} $, calo {100 * dd['R6']:.1f}%")
    esito["3 a pari volatilità: calo e finale"] = bool(dd["C2"] >= dd[Rn].mean() and fi["C2"] >= fi[Rn].median())
    ok4 = []
    for n, k in (("costi doppi (solo C2)", dict(costi=2.0)), ("un giorno di ritardo (solo C2)", dict(ritardo=1))):
        q = float(K.sharpe(K.sett(K.conto(T, f, True, **k)["eq"])["2021-01-04":].to_numpy())); ok4.append(q > s[Rn].mean() and (q > s[Rn]).sum() >= 6)
        p(f"  {n}: Sharpe {q:.2f}, batte {(q > s[Rn]).sum()} su 7")
    esito["4 costi doppi e ritardo"] = all(ok4)

    A = alt(); A = {k: v for k, v in A.items() if v.abs().sum().sum() > 0}
    sett_ = pd.DatetimeIndex(sorted(set().union(*[v.index for v in A.values()])))
    X = np.concatenate([v.reindex(sett_).to_numpy(float) for v in A.values()], 1)                 # settimane × (monete·8)
    dif = lambda q: (q.reshape(len(q), -1, 8)[:, :, 0] - q.reshape(len(q), -1, 8)[:, :, 1:].mean(2))  # noqa: E731
    v0 = sharpe_pesato(np.ones((1, len(sett_))), X); d0 = dif(v0)[0]; bb = dif(sharpe_pesato(blocchi(len(sett_), 2000), X)).mean(1)
    pa = float(np.mean(bb - bb.mean() >= d0.mean())); q0 = v0.reshape(-1, 8)
    pd.DataFrame(q0, index=list(A), columns=["coro", *[f"R_{g}" for g in K.GIORNI]]).round(3).to_csv(HERE / f"alt{suf}.csv")
    p(f"  altcoin: {len(A)} monete · Sharpe medio coro {q0[:, 0].mean():.2f}, R {q0[:, 1:].mean():.2f} · differenza {d0.mean():+.3f} ± {bb.std():.3f}, p {pa:.4f}, positiva nel {100 * (d0 > 0).mean():.0f}% delle monete")
    esito["5 meccanismo sulle altcoin"] = bool(d0.mean() > 0 and pa < 0.05)
    p("\n3. ESITO"); [p(f"  {k}: {'sì' if v else 'NO'}") for k, v in esito.items()]
    p("  VERDETTO:", "PASSA (carta)" if all(esito.values()) else "RESPINTA")

    p("\n4. Descrittivo")
    for n, e in (("C2", c2["eq"]), ("W3.2 domenica", R[6]), ("W3.2 media 7 giorni", sum(R.values()) / 7)):
        a = e.groupby(e.index.year).last(); a = a / a.shift(1).fillna(e.iloc[0]) - 1; p(f"  {n:<20}", {int(k): f"{100 * v:+.0f}%" for k, v in a.items()})
    for b_ in (0.05, 0.20): c = K.conto(T, f, True, banda=b_); riga(f"C2 banda {b_}", c["eq"], ex(c))
    dom = np.array([i for i, x in enumerate(K.FAMIGLIA) if x[0] == 6]); par = np.array([i for i, x in enumerate(K.FAMIGLIA) if x[1:] == (40, 2.5, 1.0)])
    base = np.array([K.FAMIGLIA.index((6, 40, 2.5, 1.0))]); mai = np.array([i for i, x in enumerate(K.FAMIGLIA) if x[3] == np.inf])
    for n, q in (("solo domenica, 27 parametri", dom), ("solo 7 giorni, parametri W3.2", par), ("solo membro base (stop a chiusura)", base), ("senza uscita distribuzione (63)", mai)):
        c = K.conto(vo(q), f, True); riga("condiviso · " + n, c["eq"], ex(c))
    tr = S["C2"].groupby(S.index.to_period("Q")).sum().idxmax(); j = S[S.index.to_period("Q") != tr]; p(f"  senza il trimestre migliore di C2 ({tr}): Sharpe C2 {sh(j)['C2']:.2f}, media R {sh(j)[Rn].mean():.2f}")
    old = pd.read_csv(HERE.parent / "w32_ufficiale/f_lungo.csv.gz", index_col=0, parse_dates=True); ft = f["BTC"]
    fl = pd.concat([old[old.index < ft.index[0]], ft[[c for c in old if c in ft]]]).sort_index()
    for c in ("pf14z", "funding"): fl[c] = ft[c].reindex(fl.index).fillna(old[c].reindex(fl.index))
    fl = {"BTC": fl[:"2020-12-31"]}; p("  Solo BTC, 2018–20:")
    riga("coro", K.conto(pd.DataFrame({"BTC": K.voti(fl["BTC"], None, "2018-01-01")[0].mean(1)}, index=fl["BTC"].index)["2018":], fl, True)["eq"])
    for g in range(7): riga(f"R {K.GIORNI[g]}", rif(g, fl, "2018-01-01"))
    p("  Leva (esposizione moltiplicata, 2.000 ricampionamenti a blocchi di 13 settimane)")
    for l in (1.0, 1.25, 1.5):
        c = K.conto(T, f, True, leva=l); r = K.sett(c["eq"])["2021-01-04":].to_numpy(); rng = np.random.default_rng(1); dds = []
        for _ in range(2000):
            i = rng.integers(0, len(r)); q = []
            while len(q) < len(r): n = rng.geometric(1 / 13); q += [(i + h) % len(r) for h in range(n)]; i = rng.integers(0, len(r))
            z = np.cumprod(1 + r[np.array(q[:len(r)])]); dds.append((z / np.maximum.accumulate(z) - 1).min())
        riga(f"C2 leva {l}", c["eq"], f" calo atteso mediano {100 * np.median(dds):.0f}%, 1 caso su 20 oltre {100 * np.percentile(dds, 5):.0f}%")
    p("  Voto di oggi:", {a: round(float(T[a].iloc[-1]), 2) for a in T}, "· pesi nel conto", {a: round(float(x / max(1, T.iloc[-1].abs().sum())), 2) for a, x in T.iloc[-1].items()})
    (HERE / f"risultati{suf}.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
