"""B5 dipendenza dai dati. Ogni scenario passa da radar.features.build_features e radar.weekly.weekly_bars (codice vero) sui dati fermi alla domenica:
si cambia solo la fonte indicata e si confronta la decisione della domenica, con la posizione vera di W3.2, con quella presa."""
import sys
from concurrent.futures import ProcessPoolExecutor
from rg import *  # noqa: F401,F403


def lati(r):
    t = tutte(r)
    def l(g):
        g = str(g.date())
        for x in t:
            if x["entry"] <= g and (x["exit"] is None or x["exit"] > g): return 1 if x["side"] == "long" else -1
        return 0
    return l


def dec(wk, s):
    d = W._decide(wk, s)
    return "niente" if not d else ("entra " + ("long" if d[1] > 0 else "short")) if d[0] == "enter" else "esci " + d[1]


def togli(df, a, b): return df[(df.index < a) | (df.index > b)]
def vuota(df, a, b, col):
    df = df.copy(); df.loc[(df.index >= a) & (df.index <= b), col] = np.nan; return df


SC = {  # nome: (funzione sui dati, n giorni)
 "perp fermo da 3 giorni": lambda d, g: dict(d, perp=togli(d["perp"], g - 2*DAY, g)),
 "perp fermo da 7 giorni": lambda d, g: dict(d, perp=togli(d["perp"], g - 6*DAY, g)),
 "perp fermo da 30 giorni": lambda d, g: dict(d, perp=togli(d["perp"], g - 29*DAY, g)),
 "perp: 1 giorno vuoto, 7 giorni prima": lambda d, g: dict(d, perp=vuota(d["perp"], g - 7*DAY, g - 7*DAY, ["volume", "taker_buy_volume"])),
 "perp: 3 giorni vuoti, 7-9 giorni prima": lambda d, g: dict(d, perp=vuota(d["perp"], g - 9*DAY, g - 7*DAY, ["volume", "taker_buy_volume"])),
 "perp: 7 giorni vuoti, 7-13 giorni prima": lambda d, g: dict(d, perp=vuota(d["perp"], g - 13*DAY, g - 7*DAY, ["volume", "taker_buy_volume"])),
 "funding fermo da 3 giorni": lambda d, g: dict(d, funding=togli(d["funding"], g - 2*DAY, g)),
 "funding fermo da 7 giorni": lambda d, g: dict(d, funding=togli(d["funding"], g - 6*DAY, g)),
 "funding fermo da 30 giorni": lambda d, g: dict(d, funding=togli(d["funding"], g - 29*DAY, g)),
}


def giro(a):
    d = D.load_all() if a == "BTC" else D.load_asset(a); f = build_features(d); f = f[f["close"].notna()]; r = G(f, "2021-01-01"); l = lati(r); w = r["weekly"]; out = []
    for g in w.index[(w.index >= "2021-01-03")]:
        dd = {k: v[v.index <= g] for k, v in d.items()}; s = l(g); v = dec(w.loc[g], s)
        for n, fn in SC.items():
            x = W.weekly_bars(build_features(fn(dd, g))).loc[g]; out.append(dict(asset=a, dom=g, lato=s, scen=n, vera=v, presa=dec(x, s), flow0=w.loc[g, "flow"], flow1=x["flow"]))
    return pd.DataFrame(out)


def riass(d, chi):
    rr = []
    for (a, n), x in d.groupby(["asset", chi], sort=False):
        c = x[x.vera != x.presa]; e = lambda v, q: int((c.vera.str.startswith(v) & c.presa.str.startswith(q)).sum())  # noqa: E731
        ent, usc = int(x.vera.str.startswith("entra").sum()), int(x.vera.str.startswith("esci").sum())
        rr.append({"asset": a, "scenario": n, "domeniche": len(x), "diverse": len(c), "ingressi persi": f"{e('entra', 'niente')} su {ent}", "ingressi falsi": e("niente", "entra"), "lato opposto": e("entra", "entra"),
                   "uscite perse": f"{e('esci', 'niente')} su {usc}", "uscite false": e("niente", "esci"), "altro motivo": e("esci", "esci")})
    return pd.DataFrame(rr).to_string(index=False)


def fonti(F):
    p("\nALTRA FONTE PER TUTTA LA STORIA (dati completi, ma di un'altra borsa)")
    p("W3.2 usa GIÀ una sola borsa per il flusso (perpetuo Binance): «una sola borsa al posto dell'insieme» qui diventa «un'altra borsa, o l'insieme, al posto di Binance».")
    cz = pd.read_csv(ROOT / "research/timeframe/cz/cz_storico.csv", parse_dates=["date"]); from radar.features import _z
    def z(a, ex):
        x = cz[(cz.asset == a) & cz.ex.isin(ex)].copy(); x["dl"] = 2*x.bv - x.v; g = x.pivot_table(index="date", columns="ex", values=["dl", "v"]); ok = g["v"].notna().all(axis=1) & (g["v"].shape[1] == len(ex))
        g1 = g["dl"].sum(axis=1).where(ok); v = g["v"].sum(axis=1).where(ok); i = pd.date_range(g.index[0], g.index[-1]); g1, v = g1.reindex(i), v.reindex(i); return _z(g1.rolling(14).sum() / v.rolling(14).sum(), 180)
    cb = pd.read_csv(ROOT / "research/notte_1511/n3/data/coinbase_btcusd_1d.csv", index_col=0, parse_dates=True).iloc[:-1]
    righe_, dd = [], []
    for a, k in (("BTC", "BTC21"), ("ETH", "ETH21")):
        f = F[k][0]; casi = {}
        for n, ex in (("flusso solo Binance (Coinalyze)", ["binance"]), ("flusso solo Bybit", ["bybit"]), ("flusso solo OKX", ["okx"]), ("flusso Binance+Bybit+OKX", ["binance", "bybit", "okx"])):
            casi[n] = (f.assign(pf14z=z(a, ex).reindex(f.index)), "2021-07-01", "2026-11-30")
        pe = D._cached("perp" if a == "BTC" else "eth_perp"); g = f.copy()
        for c in ("open", "high", "low", "close"): g[c] = pe[c].reindex(f.index).fillna(f[c])
        casi["prezzo del perpetuo Binance al posto dello spot"] = (g, "2021-07-01", "2026-11-30")
        if a == "BTC":
            g = f.copy()
            for c in ("open", "high", "low", "close"): g[c] = cb[c].reindex(f.index)
            casi["prezzo Coinbase BTC-USD"] = (g[g.index >= "2020-10-05"].dropna(subset=["close"]), "2021-07-12", str(cb.index[-1].date()))
        for n, (g, s, e) in casi.items():
            g = g[g.index <= e]; b = G(f[f.index <= e], s); r = G(g, s); l = lati(b); x, y = num(b["equity"]), num(r["equity"])
            w0, w1 = b["weekly"], r["weekly"]; i = [q for q in w0.index if q >= pd.Timestamp(s) and q in w1.index and q in f.index]
            for q in i: dd.append(dict(asset=a, fonte=n, dom=q, vera=dec(w0.loc[q], l(q)), presa=dec(w1.loc[q], l(q))))
            A, B = {t["signal"] for t in tutte(b)}, {t["signal"] for t in tutte(r)}
            righe_.append({"asset": a, "fonte": n, "periodo": f"{s[2:]} → {e[2:]}", "W3.2 $": round(x["fin"]), "con la fonte $": round(y["fin"]), "calo W3.2": round(x["dd"], 1), "calo fonte": round(y["dd"], 1), "operazioni solo W3.2": len(A - B), "solo fonte": len(B - A),
                           "segno flusso diverso": f"{int(((w0.flow[i] > 0) != (w1.flow[i] > 0)).sum())}/{len(i)}"})
    p(pd.DataFrame(righe_).to_string(index=False)); p("\nDecisioni della domenica con l'altra fonte, a parità di posizione\n" + riass(pd.DataFrame(dd), "fonte"))


PREZZO = {}


def prezzo(w):
    """Condizioni d'ingresso SENZA il flusso (stesse formule di weekly_bars): lato long e lato short."""
    c = w["close"]; up = (c > w["sma"]) & (w["ema20"] > w["ema20"].shift(1)); dn = (c < w["sma"]) & (w["sma"] < w["sma"].shift(4)) & (w["ema20"] < w["ema20"].shift(1))
    x = pd.DataFrame({"l": up & (c > w["ema21"]) & w["f1_ok"], "s": dn & (c < w["ema21"])}).fillna(False)
    assert ((x["l"] & (w["flow"] > 0)) == w["long"]).all() and ((x["s"] & (w["flow"] < 0)) == w["short"]).all(); return x


def main():
    F = frames()
    for a, k in (("BTC", "BTC21"), ("ETH", "ETH21")): PREZZO[a] = prezzo(W.weekly_bars(F[k][0]))
    p("\n## B5. DIPENDENZA DAI DATI (decisioni settimanali dal 03/01/2021; la posizione di partenza è sempre quella vera)")
    with ProcessPoolExecutor(2) as ex: d = pd.concat(list(ex.map(giro, ("BTC", "ETH"))))
    p("«fermo» = le righe degli ultimi n giorni, domenica compresa, non ci sono. «vuoto» = la riga c'è ma i volumi no (i giorni dopo sono regolari).")
    p(riass(d, "scen"))
    x = d[d.scen == "perp fermo da 7 giorni"]
    p(f"Con il perp fermo da 7 giorni il flusso della domenica non risulta mancante (mancante nel {100*x.flow1.isna().mean():.0f}% delle domeniche): resample(...).last() in weekly_bars (radar/weekly.py) riprende l'ultimo valore valido della settimana, cioè il flusso di una settimana prima, e decide con quello.")
    p("\nUN SOLO GIORNO VUOTO nel perp (dati prima e dopo regolari), secondo quanti giorni prima della domenica cade: il flusso è una somma a 14 giorni, quindi un giorno vuoto lo toglie per 14 giorni")
    rr = []
    for a, k in (("BTC", "BTC21"), ("ETH", "ETH21")):
        f = F[k][0]; f = f[f["close"].notna()]; r = G(f, "2021-01-01"); l = lati(r); w = r["weekly"]; t = {z["signal"]: z["pnl"] for z in tutte(r)}
        for k_ in range(1, 17):
            n = pe = 0; fa = us = vec = man = 0; lost = []
            for g in w.index[w.index >= "2021-01-03"]:
                fm = f[f.index <= g].tail(60)["pf14z"].copy(); fm[(fm.index >= g - k_*DAY) & (fm.index < g - k_*DAY + 14*DAY)] = np.nan
                fl = W.live_flow(pd.DataFrame({"pf14z": fm})).resample("W-SUN").last(); x = w.loc[g].copy(); x["flow"] = fl.loc[g] if g in fl.index else np.nan
                f0 = w.loc[g, "flow"]; v0, v1 = (f0 > 0, f0 < 0), (x["flow"] > 0, x["flow"] < 0)
                x["dist_long"] = bool(x["fund7"] > W.FUND_HOT and v1[1]); x["dist_short"] = bool(x["fund7"] < W.FUND_COLD and v1[0])
                pl, ps = PREZZO[a].loc[g]; x["long"], x["short"] = bool(pl and v1[0]), bool(ps and v1[1])
                s = l(g); v, q = dec(w.loc[g], s), dec(x, s); man += pd.isna(x["flow"]); vec += (not pd.isna(x["flow"])) and x["flow"] != f0
                if v != q:
                    n += 1
                    if v.startswith("entra"): pe += 1; lost.append(t.get(str(g.date()), np.nan))
                    elif v == "niente" and q.startswith("entra"): fa += 1
                    elif v.startswith("esci"): us += 1
            rr.append({"asset": a, "giorni prima": k_, "flusso mancante %": round(100*man/313), "flusso vecchio %": round(100*vec/313), "decisioni diverse": n, "ingressi persi": pe, "ingressi falsi": fa, "uscite perse": us, "somma dei risultati persi %": round(100*np.nansum(lost))})
    q = pd.DataFrame(rr); p(q.to_string(index=False))
    c = q[q["giorni prima"] <= 15].groupby("asset")[["ingressi persi", "ingressi falsi", "uscite perse"]].mean(); p("Media sui 15 posti in cui il buco pesa (un ingresso perso può arrivare 1-2 settimane dopo, se le condizioni reggono): " + " · ".join(f"{a}: {z['ingressi persi']:.1f} ingressi persi su {14 if a == 'BTC' else 15}, {z['ingressi falsi']:.1f} falsi, {z['uscite perse']:.1f} uscite perse" for a, z in c.iterrows()))
    fonti(F)
if __name__ == "__main__": main()
