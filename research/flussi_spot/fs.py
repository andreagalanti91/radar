"""flussi_spot · motore, test e fase 2 (PREREG.md). Uso: --test | --fase2 (una volta)"""
from __future__ import annotations
import hashlib, subprocess, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; PR = ROOT / "research/premi"
for p in (HERE, PR, ROOT / "research/uscite_ideali", ROOT): sys.path.insert(0, str(p))
import pr_ls as L, pr_stat as T, pr_run as R  # noqa: E402
from fs_scarica import base  # noqa: E402
OUT = HERE / "risultati"; S_FINE, P_INIZIO = "2023-12-31", "2024-01-01"


def flusso_z(q: pd.DataFrame, tb: pd.DataFrame, n=14) -> pd.DataFrame:
    """(acquisti − vendite) / volume a n giorni, z a 180 giorni, media di 3 giorni: come live_flow di W3.2."""
    return L._z((2 * tb - q).rolling(n).sum() / q.rolling(n).sum(), 180).rolling(3, min_periods=2).mean()


def carica():
    d = pd.read_csv(PR / "cache/alt_1d.csv.gz", parse_dates=["data"]); d = d[d["data"] >= "2020-01-01"]
    pn = L.pannello(d, R.escluse()); b = d[d["serie"] == "BTCUSDT"].set_index("data").reindex(pn["open"].index)
    s = pd.read_csv(HERE / "cache/spot_1d.csv.gz", parse_dates=["data"]); q, tb = (s.pivot(index="data", columns="spot", values=c) for c in ("quote", "tbq"))
    z = flusso_z(q, tb).reindex(pn["open"].index); spot = pd.DataFrame({c: z[base(c)] if base(c) in z else np.nan for c in pn["open"].columns}, index=z.index)
    return pn, b, spot


def sposta(x, k): y = x.copy(); y.index = y.index - pd.Timedelta(days=k); return y


def sette(pn, b, punti: dict, mult=1.0) -> dict:
    """Per ogni punteggio: media settimanale dei 7 portafogli (esecuzione lunedì … domenica); indice = lunedì della settimana."""
    acc = {n: [] for n in punti}; fat, rf = [], R.rf_giornaliero()
    for k in range(7):
        pk = {c: sposta(v, k) for c, v in pn.items()}; S = L.settimane(pk); amm = L.ammesse(S, R.U0); bk = sposta(b, k)
        o, f = bk["open"], bk["f"].fillna(0); btc = (o.shift(-7) / o - 1 - f.rolling(7).sum().shift(-6)).reindex(S["lun"]); fat.append(L.fattori(S, amm, btc))
        for n, z in punti.items():
            W = L.matrice_pesi(sposta(z, k).reindex(S["sab"]).to_numpy(float), S, amm, R.U0); r = L.corri(W, S, mult); att = L.attive(W)
            liq = np.expm1(pd.Series(np.log1p(sposta(rf, k)), sposta(rf, k).index).rolling(7).sum().shift(-6) / 365).reindex(S["lun"])
            acc[n].append({c: r[c].where(att) for c in ("lordo", "netto", "rot", "n")} | {"liq": liq.where(att)})
    M = lambda L_: pd.concat(L_, axis=1).dropna().mean(axis=1)
    F = pd.concat(fat).groupby(level=0).mean()
    return {n: {c: M([a[c] for a in v]) for c in v[0]} | {"giorni": [a["netto"].dropna() for a in v]} for n, v in acc.items()} | {"_F": F}


def al(y, F=None): r = T.alfa(y, F, 8.0); return {k: round(r[k], 4 if k == "p" else 2) for k in ("alfa", "es", "t", "p", "n")}


def anno_top(y): return int(y.groupby(y.index.year).sum().idxmax())


def filtro(spot_z: pd.DataFrame) -> pd.DataFrame:
    """F3: operazioni di W3.2 sulle alt con il flusso spot noto al sabato (segnale di domenica, esecuzione lunedì)."""
    import ui_dati as U
    from radar import weekly as W
    u = U.universo("scanner"); righe = []
    for m in u[u.incluso].itertuples():
        s = m.ticker + "USDT"
        if s not in spot_z: continue
        for t in W.simulate(U.frame_alt(m.ticker), start=m.inizio)["trades"]:
            z = spot_z[s].get(pd.Timestamp(t["signal"]) - pd.Timedelta(days=1), np.nan)
            righe.append(dict(moneta=m.ticker, segnale=t["signal"], lato=t["side"], pnl=100 * t["pnl"], z=z))
    d = pd.DataFrame(righe).dropna(); d["conc"] = np.where(d.lato == "long", d.z > 0, d.z < 0); d["mese"] = d.segnale.str[:7]; return d


def diff(d: pd.DataFrame, B=4000) -> dict:
    a, b = d[d.conc].pnl, d[~d.conc].pnl; g = d.assign(sa=d.pnl * d.conc, na=d.conc * 1.0, sb=d.pnl * ~d.conc, nb=(~d.conc) * 1.0).groupby("mese")[["sa", "na", "sb", "nb"]].sum().to_numpy()
    w = g[np.random.default_rng(1).integers(0, len(g), (B, len(g)))].sum(1); s = w[:, 0] / w[:, 1] - w[:, 2] / w[:, 3]; x = a.mean() - b.mean(); es = np.nanstd(s, ddof=1); t = x / es
    return dict(concordi=len(a), media_c=round(a.mean(), 2), discordi=len(b), media_d=round(b.mean(), 2), diff=round(x, 2), es=round(es, 2), t=round(t, 2), p=round(T.t_sf(t, len(g) - 1), 4))


def fase2():
    st = subprocess.run(["git", "status", "--porcelain", str(HERE)], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    if st: sys.exit("non committato:\n" + st)
    if OUT.exists(): sys.exit("risultati già presenti")
    h, n = (HERE / "MANIFEST.txt").read_text().split()[:2]
    if hashlib.sha256((HERE / n).read_bytes()).hexdigest() != h: sys.exit("impronta dei dati diversa")
    OUT.mkdir(); log = []
    def P(*x): log.append(" ".join(map(str, x))); print(log[-1], flush=True)
    P("commit", subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip(), pd.Timestamp.now("UTC"))
    pn, b, spot = carica(); perp = L.pf14z(pn).rolling(3, min_periods=2).mean(); lr = np.log(pn["close"]).diff(); con = spot.notna()
    pt = {"F1": spot, "F2": spot - perp, "perp": perp.where(con), "mom14": lr.rolling(14).sum().where(con), "mom30": lr.rolling(30).sum().where(con)}
    X = sette(pn, b, pt); X2 = sette(pn, b, {k: pt[k] for k in ("F1", "F2")}, 2.0); F = X["_F"]; ps, V = {}, {}
    for k in ("F1", "F2"):
        r = X[k]; g = r["lordo"]; e = r["netto"] - r["liq"]; y = anno_top(g); ye = anno_top(e); Fx = F.assign(**{c: X[c]["lordo"] for c in ("perp", "mom14", "mom30")})
        V[k] = dict(lordo=al(g, F), S=al(g[:S_FINE], F), P=al(g[P_INIZIO:], F), senza_anno=(y, al(g[g.index.year != y], F)), oltre_stili=al(g, Fx), netto_liq=al(e), netto_liq_S=al(e[:S_FINE]), netto_liq_P=al(e[P_INIZIO:]),
                    netto_senza_anno=(ye, al(e[e.index.year != ye])), costi_doppi=al(X2[k]["netto"] - X2[k]["liq"]), giorni=[round(5218 * q.mean(), 1) for q in r["giorni"]], rot=round(r["rot"].mean(), 2), posizioni=round(r["n"].mean()))
        ps[k] = V[k]["lordo"]["p"]; P(f"\n{k}"); [P("  ", a, c) for a, c in V[k].items()]
        P("   per anno netto %", ((1 + r["netto"]).groupby(r["netto"].index.year).prod() * 100 - 100).round(1).to_dict(), "liquidità", ((1 + r["liq"]).groupby(r["liq"].index.year).prod() * 100 - 100).round(1).to_dict())
    P("\nriferimento flusso perp, stesse monete", al(X["perp"]["lordo"], F)); d = filtro(flusso_da_spot()); d.to_csv(OUT / "f3_operazioni.csv", index=False)
    V["F3"] = {n: diff(q) for n, q in (("tutto", d), ("S", d[d.segnale <= S_FINE]), ("P", d[d.segnale >= P_INIZIO]), ("long", d[d.lato == "long"]), ("short", d[d.lato == "short"]))}
    ps["F3"] = V["F3"]["tutto"]["p"]; P("\nF3"); [P("  ", a, c) for a, c in V["F3"].items()]; hc, _ = T.holm(ps); P("\nHolm", {k: round(v, 4) for k, v in hc.items()})
    for k in ("F1", "F2"):
        v = V[k]; i = [hc[k] <= .05, v["S"]["alfa"] > 0 and v["P"]["alfa"] > 0, v["senza_anno"][1]["alfa"] > 0, v["oltre_stili"]["alfa"] > 0 and v["oltre_stili"]["t"] >= 1.65]
        s = [v["netto_liq"]["alfa"] > 0 and v["netto_liq"]["p"] <= .05, v["netto_liq_P"]["alfa"] > 0, v["netto_senza_anno"][1]["alfa"] > 0, v["costi_doppi"]["alfa"] > 0, sum(x > 0 for x in v["giorni"]) >= 6]
        P(k, "VERDETTO:", "PASSA" if all(i + s) else "CONTESTO (informazione, non strategia)" if all(i) else "NON DIMOSTRATA", "| informazione", i, "| strategia", s)
    v = V["F3"]; i = [hc["F3"] <= .05, v["S"]["diff"] > 0 and v["P"]["diff"] > 0, v["long"]["diff"] > 0 and v["short"]["diff"] > 0, v["P"]["media_c"] > 0]; P("F3 VERDETTO:", "PASSA" if all(i) else "NON DIMOSTRATA", i)
    (OUT / "fase2.log").write_text("\n".join(log) + "\n")


def flusso_da_spot():
    s = pd.read_csv(HERE / "cache/spot_1d.csv.gz", parse_dates=["data"]); return flusso_z(*(s.pivot(index="data", columns="spot", values=c) for c in ("quote", "tbq")))


def test():
    g = np.random.default_rng(3); i = pd.date_range("2020-01-01", periods=700); q = pd.DataFrame(g.lognormal(15, .3, (700, 3)), i); tb = q * g.uniform(.4, .6, (700, 3)); z = flusso_z(q, tb); q2, t2 = q.copy(), tb.copy(); q2.iloc[500:] *= 9; t2.iloc[500:] = 0
    assert np.allclose(z.iloc[:500], flusso_z(q2, t2).iloc[:500], equal_nan=True), "futuro nel flusso"
    pn, b, sp = carica(); c = pd.Timestamp("2024-03-11")                                                   # lunedì: i dati da domenica in poi non contano
    a, bb = sp.copy(), sp.copy(); bb.loc["2024-03-10":] = g.normal(size=bb.loc["2024-03-10":].shape); S = L.settimane(pn); am = L.ammesse(S, R.U0); k = list(S["lun"]).index(c)
    w = [L.matrice_pesi(x.reindex(S["sab"]).to_numpy(float), S, am, R.U0)[k] for x in (a, bb)]; assert np.allclose(*w) and abs(w[0]).sum() > .9 and abs(w[0].sum()) < 1e-9
    P3 = L.segnali(pn)["P3"]; x = L.corri(L.matrice_pesi(P3.reindex(S["sab"]).to_numpy(float), S, am, R.U0), S); r = al(x["lordo"][L.attive(L.matrice_pesi(P3.reindex(S["sab"]).to_numpy(float), S, am, R.U0))], L.fattori(S, am, (b["open"].shift(-7) / b["open"] - 1 - b["f"].fillna(0).rolling(7).sum().shift(-6)).reindex(S["lun"])))
    assert abs(r["alfa"] - 23.8) < .05, r                                                                       # riproduce P3 di premi
    rf = R.rf_giornaliero(); s = pd.Series(np.log1p(rf), rf.index).rolling(7).sum().shift(-6) / 365; assert .03 < np.expm1(s.loc["2024-01-01":"2024-12-23"].iloc[::7]).sum() < .06, "liquidità"
    d = pd.DataFrame(dict(segnale=np.repeat(pd.date_range("2020", periods=80, freq="MS").strftime("%Y-%m-%d"), 20), lato="long", conc=g.random(1600) < .5)); d["mese"] = d.segnale.str[:7]
    f = [diff(d.assign(pnl=g.normal(0, 15, 1600)), 400)["p"] < .05 for _ in range(150)]; assert np.mean(f) < .11; e = diff(d.assign(pnl=g.normal(0, 15, 1600) + 5 * d.conc), 1000); assert 3 < e["diff"] < 7 and e["p"] < .01
    print("test OK · falsi positivi F3", np.mean(f), "· copertura spot dell'universo", round((am & sp.reindex(S["sab"]).notna().to_numpy())[k].sum() / am[k].sum(), 2))


if __name__ == "__main__": {"--test": test, "--fase2": fase2}[sys.argv[1]]()
