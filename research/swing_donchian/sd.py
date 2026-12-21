"""swing_donchian · motore, test e fase 2 (PREREG.md). Uso: python3 sd.py --riproduci | --fase2 (una volta) | --test"""
from __future__ import annotations
import subprocess, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
for p in (ROOT, ROOT / "research" / "uscite_ideali"):
    sys.path.insert(0, str(p))
NS = (5, 10, 20, 30, 60, 90, 150, 250, 360); PUB = "2025-03-20"; OUT = HERE / "risultati"
DATI = Path(__import__("os").environ.get("SD_DATI", ROOT / "data"))   # fase 2: dati del ramo pubblicato (fino al 20/12/2026)


def pesi(c: pd.Series, ns=NS, tv=.25, cap=2.0, soglia=.20) -> pd.Series:
    """Peso obiettivo deciso alla chiusura di t (solo dati fino a t). Media dei modelli; NaN→0 finché manca storia."""
    x = c.to_numpy(float); vol = c.pct_change().rolling(90).std().to_numpy() * np.sqrt(365)
    tot = np.zeros(len(x))
    for n in ns:
        hi, lo = c.rolling(n).max().to_numpy(), c.rolling(n).min().to_numpy(); mid = (hi + lo) / 2
        on, stop, w = False, np.nan, 0.0
        for t in range(len(x)):
            if np.isnan(hi[t]) or np.isnan(vol[t]) or vol[t] <= 0:
                on, w = False, 0.0; continue
            tgt = min(tv / vol[t], cap)
            if on and x[t] <= stop:
                on, w = False, 0.0
            elif not on and x[t] >= hi[t]:
                on, stop, w = True, mid[t], tgt
            elif on:
                if abs(tgt / w - 1) > soglia: w = tgt
                stop = max(stop, mid[t])
            tot[t] += w
    return pd.Series(tot / len(ns), c.index)


def rend(f: pd.DataFrame, w: pd.Series, costo=.002, ritardo=0) -> pd.Series:
    """Rendimento giornaliero netto: peso deciso alla chiusura di t-1, eseguito all'apertura di t."""
    C, O = f["close"], f["open"]; new = w.shift(1 + ritardo).fillna(0); old = new.shift(1).fillna(0)
    return ((1 + old * (O / C.shift(1) - 1)) * (1 + new * (C / O - 1)) - 1 - (new - old).abs() * costo).fillna(0)


def t40(c: pd.Series) -> pd.Series:
    """Long sopra la SMA 40 settimane, decisione alla chiusura della domenica."""
    w = c[c.index.dayofweek == 6]; s = (w > w.rolling(40).mean()).astype(float)
    return s.reindex(c.index).ffill().fillna(0)


def mis(r: pd.Series) -> dict:
    e = (1 + r).cumprod(); a = len(r) / 365; cagr = e.iloc[-1] ** (1 / a) - 1; v = r.std() * np.sqrt(365)
    dd = min((e / e.cummax()).min(), e.min()) - 1 if e.iloc[0] < 1 else (e / e.cummax()).min() - 1
    return dict(finale=round(1e4 * e.iloc[-1]), cagr=round(100 * cagr, 1), vol=round(100 * v, 1), sharpe=round(r.mean() * 365 / v, 2) if v else 0,
                dd=round(100 * dd, 1), cagr_dd=round(cagr / abs(dd), 2) if dd else np.nan)


def alfa(y: pd.Series, X: pd.DataFrame, L=20) -> dict:
    d = pd.concat([y.rename("y"), X], axis=1).dropna(); Y = d["y"].to_numpy(); Z = np.column_stack([np.ones(len(d)), d.iloc[:, 1:].to_numpy()])
    b = np.linalg.lstsq(Z, Y, rcond=None)[0]; u = (Y - Z @ b)[:, None] * Z; S = u.T @ u
    for l in range(1, L + 1):
        G = u[l:].T @ u[:-l]; S += (1 - l / (L + 1)) * (G + G.T)
    I = np.linalg.inv(Z.T @ Z); se = np.sqrt((I @ S @ I)[0, 0]) * np.sqrt(len(d) / (len(d) - Z.shape[1])); t = b[0] / se
    from math import erf
    return dict(alfa=round(36500 * b[0], 1), se=round(36500 * se, 1), t=round(t, 2), p=.5 * (1 - erf(t / 2 ** .5)), beta=[round(x, 2) for x in b[1:]], n=len(d))


def principali():
    from radar import data as D, weekly as W
    from radar.features import build_features
    rd = lambda n: pd.read_csv(DATI / f"{n}.csv", index_col=0, parse_dates=True)
    out = {}
    for a, pre in (("BTC", ""), ("ETH", "eth_")):
        d = {k: rd(pre + k) for k in ("spot", "perp", "funding", "metrics")}; d["fng"] = rd("fng")
        s = d["spot"][["open", "high", "low", "close"]].dropna()
        w3 = W.simulate(build_features(d), start="2021-01-11")["equity"]
        out[a] = (s, w3.pct_change().fillna(w3.iloc[0] / 1e4 - 1))
    lungo = pd.read_csv(ROOT / "research/p2_nuovi/data/f_long.csv.gz", index_col=0, parse_dates=True)[["open", "high", "low", "close"]].dropna()
    s = out["BTC"][0]; out["BTC_L"] = pd.concat([lungo[lungo.index < s.index[0]], s])
    return out


def riproduci():
    f = principali()["BTC_L"]; w = pesi(f["close"], soglia=0.0); r = (w.shift(1) * f["close"].pct_change()).loc["2015-01-01":"2025-03-19"].fillna(0)
    return dict(mis(r), articolo="CAGR 30 vol 17 Sharpe 1.58 DD 19", **{"a": alfa(r, f["close"].pct_change().rename("b").to_frame())})


def mix(rs, da=None, a=None):
    """50/50 ribilanciato ogni giorno."""
    return pd.concat(rs, axis=1).loc[da:a].fillna(0).mean(axis=1)


def fase2():
    st = subprocess.run(["git", "status", "--porcelain", str(HERE)], capture_output=True, text=True, cwd=ROOT).stdout
    if [x for x in st.splitlines() if "pycache" not in x]: sys.exit("file non committati: " + st)
    if OUT.exists(): sys.exit("risultati già presenti")
    OUT.mkdir(); log = []
    def P(*x): log.append(" ".join(map(str, x))); print(log[-1], flush=True)
    P("commit", subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip(), pd.Timestamp.now("UTC"))
    M = principali(); P("riproduzione", riproduci())
    F = {a: M[a][0] for a in ("BTC", "ETH")}; F["BTC"] = M["BTC_L"]; BH = {a: rend(F[a], pd.Series(1., F[a].index), 0) for a in F}
    W32 = mix([M["BTC"][1], M["ETH"][1]], "2021-01-11")
    def combo(k=1, rit=0, **kw): return {a: rend(F[a], pesi(F[a]["close"], **kw), .002 * k, rit) for a in F}
    R = combo(); T = {a: rend(F[a], t40(F[a]["close"])) for a in F}; be = lambda D, da=None, a=None: mix([D["BTC"], D["ETH"]], da, a)
    A = alfa(be(R, PUB), be(BH, PUB).rename("bh").to_frame())
    def C(Rx, da="2021-01-11", a=None): return alfa(be(Rx, da, a), pd.concat([W32.rename("w32"), be(BH, da).rename("bh")], axis=1).loc[da:a])
    c = C(R)
    import ui_dati as U
    u = U.universo("tutte"); u = u[u.incluso]; ra, ba = [], []
    for m in u.itertuples():
        f = U.frame_alt(m.ticker)[["open", "high", "low", "close"]]
        ra.append(rend(f, pesi(f["close"]), .003).loc[max(PUB, m.inizio):].rename(m.ticker)); ba.append(rend(f, pd.Series(1., f.index), 0).loc[max(PUB, m.inizio):].rename(m.ticker))
    ra, ba = pd.concat(ra, axis=1).mean(axis=1), pd.concat(ba, axis=1).mean(axis=1); B = alfa(ra, ba.rename("bh").to_frame())
    ps = sorted([("A", A["p"]), ("B", B["p"]), ("C", c["p"])], key=lambda z: z[1]); h, q = {}, 0
    for i, (k, p) in enumerate(ps): q = max(q, min(1, p * (3 - i))); h[k] = round(q, 4)
    for k, v in (("A post-pubblicazione BTC+ETH", A), ("B post-pubblicazione alt", B), ("C oltre W3.2", c)): P(k, v, "Holm", h[k[0]])
    P("alt nell'indice", len(u), "strategia", mis(ra), "tenute", mis(ba))
    righe = []
    for et, da, a in (("BTC+ETH dal 2021", "2021-01-11", None), ("BTC+ETH 2021-23", "2021-01-11", "2023-12-31"), ("BTC+ETH 2024-26", "2024-01-01", None), ("BTC+ETH dopo pubblicazione", PUB, None)):
        for n, D in (("Donchian", be(R, da, a)), ("tenere", be(BH, da, a)), ("T40", be(T, da, a)), ("W3.2", W32.loc[da:a]), ("50% W3.2 + 50% Donchian", mix([W32, be(R)], da, a))): righe.append(dict(periodo=et, regola=n, **mis(D)))
    for et, da, a in (("BTC 2018-20", "2018-01-01", "2020-12-31"), ("BTC dal 2021", "2021-01-01", None), ("BTC dopo pubblicazione", PUB, None)):
        for n, D in (("Donchian", R), ("tenere", BH), ("T40", T)): righe.append(dict(periodo=et, regola=n, **mis(D["BTC"].loc[da:a])))
    t = pd.DataFrame(righe); t.to_csv(OUT / "tabella.csv", index=False); P(t.to_string(index=False))
    P("C 2021-23", C(R, "2021-01-11", "2023-12-31")); P("C 2024-26", C(R, "2024-01-01"))
    for n, Rx in (("costi doppi", combo(2)), ("un giorno dopo", combo(1, 1)), ("volatilità 15%", combo(tv=.15)), ("volatilità 40%", combo(tv=.40)), ("solo n 5-30", combo(ns=NS[:4])), ("solo n 90-360", combo(ns=NS[5:]))):
        P("vicino", n, "| C", C(Rx), "| A", alfa(be(Rx, PUB), be(BH, PUB).rename("bh").to_frame()), "| 2021→", mis(be(Rx, "2021-01-11")))
    x = be(R, "2021-01-11"); top = x.groupby(x.index.to_period("M")).sum().nlargest(3).index; y = x.where(~x.index.to_period("M").isin(top), 0.0)
    P("senza i 3 mesi migliori", list(map(str, top)), mis(y))
    an = pd.concat({n: ((1 + D["BTC"].loc["2018":]).groupby(D["BTC"].loc["2018":].index.year).prod() - 1) * 100 for n, D in (("Donchian", R), ("tenere", BH))}, axis=1).round(1); an.to_csv(OUT / "anni_btc.csv"); P(an.to_string())
    ent = sum(int(((pesi(F["BTC"]["close"], ns=(n,)) > 0).astype(int).diff() == 1).loc["2021":].sum()) for n in NS); P("ingressi BTC dal 2021, somma dei 9 modelli", ent, "esposizione media BTC", round(pesi(F["BTC"]["close"]).loc["2021":].mean(), 3))
    (OUT / "fase2.log").write_text("\n".join(log) + "\n")


def test():
    g = np.random.default_rng(1); i = pd.date_range("2018-01-01", periods=1500); c = pd.Series(100 * np.exp(np.cumsum(g.normal(0, .03, 1500))), i)
    w = pesi(c)
    for k in (400, 900, 1300): assert np.allclose(pesi(c.iloc[:k]), w.iloc[:k]), "sguardo al futuro"
    s = pd.Series(np.r_[np.linspace(100, 101, 100) + np.tile([0, .5], 50), 110, 104, 100, 90, 120], pd.date_range("2020", periods=105)); q = pesi(s, ns=(5,))
    assert q.iloc[100] > 0 and q.iloc[101] == 0 and q.iloc[104] > 0, q.tail(6)          # punto medio ≈ 105: 104 chiude
    f = pd.DataFrame({"open": [10, 11, 12.], "close": [10, 12, 12.]}, pd.date_range("2020", periods=3))
    assert abs(rend(f, pd.Series([1., 1, 0], f.index), .01).iloc[1] - (12 / 11 - 1 - .01)) < 1e-12                       # apertura successiva + costo
    ts = []
    for k in range(200):
        g = np.random.default_rng(k); b = pd.Series(g.normal(0, .03, 700)); ts.append(alfa(b * .3 + g.normal(0, .01, 700), b.rename("b").to_frame())["p"] < .05)
    assert .01 <= np.mean(ts) <= .11, np.mean(ts); print("test OK · falsi positivi al 5%:", np.mean(ts))


if __name__ == "__main__":
    {"--test": test, "--fase2": fase2, "--riproduci": lambda: print(riproduci())}[sys.argv[1]]()
