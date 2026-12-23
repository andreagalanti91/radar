"""Prove di quants.md secondo il PREREG. Uso: LIBRO=<cartella curve> python run.py"""
import glob, itertools, json, os, pickle, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); import qm as Q  # noqa: E401,E402
sys.path.insert(0, str(Q.H.parent / "coro")); import coro as K  # noqa: E401,E402
from radar import weekly as W  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402
FINE = "2026-12-21"; P = ((None, None), (None, "2023-12-31"), ("2024-01-01", None)); out = []; rng = np.random.default_rng(23)
def dici(*x): s = " ".join(str(y) for y in x); print(s, flush=True); out.append(s)  # noqa: E702
F = {a: (lambda f: f[f.close.notna()][:FINE])(build_features(x)) for a, x in (("BTC", load_all()), ("ETH", load_asset("ETH")))}
S = {a: W.simulate(f) for a, f in F.items()}; TR = {a: s["trades"] + ([s["open"]] if s["open"] else []) for a, s in S.items()}
eq = {a: s["equity"].dropna() / 1e4 for a, s in S.items()}; ix = eq["BTC"].index; RW = {a: Q.rend(e) for a, e in eq.items()}; C = {a: f["close"].reindex(ix) for a, f in F.items()}; ING = {a: [t["entry"] for t in TR[a]] for a in TR}
LATO = {a: pd.Series(0, ix) for a in TR}
for a in TR:
    for t in TR[a]: LATO[a][t["entry"]:t.get("exit") or ix[-1]] = 1 if t["side"] == "long" or t["side"] == 1 else -1
OB = Q.U.operazioni_opzioni(); L = Path(os.environ["LIBRO"])
def btc(ops=OB, rw=None): return Q.U.conto_opzioni(RW["BTC"] if rw is None else rw, C["BTC"], ops, .05, ING["BTC"])[0]  # noqa: E302,E704
def conto(b, e=None): return (b + (eq["ETH"] if e is None else e)) / 2  # noqa: E302,E704
B0 = btc(); R2 = conto(B0); M = [Q.m(R2, *p) for p in P]; vera = pickle.loads((L / "w32_opzioni.pkl").read_bytes())["curva"] / 1e4
dici(f"CONTROLLO: R2 rifatta {M[0]['fin']:,.0f} $ · salvata {1e4 * vera.iloc[-1]:,.0f} $ · scarto massimo {abs(R2 / vera.reindex(ix) - 1).max():.2e}")
f = lambda x: f"{x['fin']:>9,.0f} $ · {x['anno']:5.1f}%/anno · calo {x['calo']:6.1f}% · r/c {x['rc']:.2f}"  # noqa: E731
def riga(nome, e):  # noqa: E302
    x = [Q.m(e, *p) for p in P]; k, an = Q.pari_calo(e, M[0]["calo"]); dici(f"{nome:36s} {f(x[0])} | 21–23 {x[1]['rc']:.2f} | 24–26 {x[2]['rc']:.2f} | a pari calo {an:.1f}%/anno"); return x, an
dici("\n== A · VERIFICHE SULLA STRATEGIA IN USO"); r = Q.rend(R2)[1:]; J = json.loads((Q.H.parents[1] / "radar/confronto/confronto.json").read_text()); sh = [x["P"]["tutto"][5] for x in J["S"] if x["g"] != "Riferimento" and x["P"]["tutto"][5] is not None]; V = np.var(sh, ddof=1) / 365
for n in (100, 500, 1000): dici(f"A1 Sharpe corretto, {n} prove: {Q.sharpe_corretto(r, n):.2f} (varianza teorica) · {Q.sharpe_corretto(r, n, V):.2f} (varianza vera fra {len(sh)} strategie)")
cv = {}
for p in sorted(glob.glob(str(L / "*.pkl"))):
    try: c = pickle.loads(Path(p).read_bytes())["curva"]
    except Exception: continue  # noqa: E701
    c = c[~c.index.duplicated()]; 
    if len(c) > 1000 and c.index[0] <= pd.Timestamp("2021-02-01") and c.index[-1] >= pd.Timestamp("2026-10-31"): cv[Path(p).stem] = Q.rend(c.reindex(pd.date_range("2021-02-01", "2026-10-31")).ffill().bfill())
X = pd.DataFrame(cv); X = X.loc[:, X.std() > 0]; X = X.T[~X.T.round(9).duplicated()].T; dici(f"A2 PBO: {Q.pbo(X.to_numpy()):.2f} su {X.shape[1]} strategie provate")
D27 = {}; mem = [k for k in K.FAMIGLIA if k[0] == 6]; gg = {}
for a in F:
    gg[a] = []
    for (g, n, k, fs) in mem:
        o = (W.SMA_N if hasattr(W, "SMA_N") else None); z = K.voti(F[a], [(g, n, k, fs)], start="2018-01-01")[0]; z = z[0] if isinstance(z, tuple) else z; ex = pd.Series(z[:, 0], F[a].index).shift(1).fillna(0); q = F[a]["close"].pct_change().fillna(0)
        gg[a].append(ex * q - (ex.diff().abs().fillna(0)) * .0015)
T27 = pd.DataFrame({i: (gg["BTC"][i].reindex(F["BTC"].index).fillna(0) + gg["ETH"][i].reindex(F["BTC"].index).fillna(0)) / 2 for i in range(27)}); I0 = mem.index((6, 40, 2.5, 1.0)); Z = T27["2021-01-01":]
dici(f"A2 PBO: {Q.pbo(Z.to_numpy()):.2f} sulle 27 varianti di W3.2 della domenica (peso ricalcolato ogni giorno)"); SR = lambda z: z.mean() / z.std() * 365 ** .5  # noqa: E731
sw = SR(Z).to_numpy().reshape(3, 3, 3)[:, :, 1]; dici("A5 Sharpe 3×3 (righe media 30/40/50, colonne stop 2/2,5/3 ATR):", np.round(sw, 2).tolist(), f"· media dei 9 {sw.mean():.2f} · caduta verso il peggiore {(sw[1, 1] - sw.min()) / sw[1, 1]:.2f}")
sc, fi = [], []
for y in range(2021, 2027): b = SR(T27["2019-01-01":f"{y - 1}-12-31"]).to_numpy().argmax(); sc.append(T27[b][str(y)]); fi.append((y, mem[b][1:]))
sc = pd.concat(sc); a1 = lambda z: 100 * ((1 + z).prod() ** (365.25 / len(z)) - 1); dici(f"A6 scelta ogni anno sul passato: {a1(sc):.1f}%/anno, Sharpe {SR(sc):.2f} · W3.2 ferma {a1(Z[I0]):.1f}%/anno, Sharpe {SR(Z[I0]):.2f} · la migliore col senno di poi {max(a1(Z[i]) for i in range(27)):.1f}% · efficienza {a1(sc) / max(a1(Z[i]) for i in range(27)):.2f} · scelte {fi}")
def storie(k, g, n=10000, b=60):  # noqa: E302
    x = r.to_numpy(); N = len(x); j = rng.integers(0, N - b, (n, g // b + 1)); y = np.cumprod(1 + k * x[(j[:, :, None] + np.arange(b)).reshape(n, -1)[:, :g]], 1); y = np.c_[np.ones(n), y]; return y[:, -1] - 1, (y / np.maximum.accumulate(y, 1) - 1).min(1)
for nome, g in (("un anno", 365), ("sei anni", 2190)):
    u, d = storie(1., g); tetto = max([k for k in np.arange(.05, 1.01, .05) if (storie(k, g, 4000)[1] < -.10).mean() <= .05], default=0)
    dici(f"A3 {nome}: rendimento 5°/50°/95° {100 * np.quantile(u, .05):.0f}/{100 * np.median(u):.0f}/{100 * np.quantile(u, .95):.0f}% · in perdita {100 * (u < 0).mean():.0f}% · calo mediano {100 * np.median(d):.0f}%, 95° {100 * np.quantile(d, .05):.0f}%, 99° {100 * np.quantile(d, .01):.0f}% · P(calo > 10%) {100 * (d < -.1).mean():.0f}% · P(calo > 25%) {100 * (d < -.25).mean():.0f}% · quota per restare entro 10% nel 95% dei casi: {tetto:.0%}")
EXPO = {a: {pd.Timestamp(t["entry"]): float(t["expo"]) for t in TR[a]} for a in TR}
def costi(extra, pr):  # noqa: E302
    w = {}
    for a in TR:
        z = RW[a].copy()
        for t in TR[a]:
            for g in (t["entry"], t.get("exit")):
                if g: z[g] -= extra * EXPO[a][pd.Timestamp(t["entry"])]
        w[a] = z
    return conto(btc([dict(o, mult=o["mult"] * pr) for o in OB], w["BTC"]), (1 + w["ETH"]).cumprod())
dici("A4 costi 2×:", f(Q.m(costi(.002, .94))), "· 3×:", f(Q.m(costi(.004, .88)))); zz = next((x for x in np.arange(.005, .30, .005) if Q.m(costi(x, .94))["fin"] < 1e4), None); dici("A4 costo in più per lato che azzera il guadagno:", f"{zz:.1%}" if zz else "oltre il 30%")

dici("\n== B · REGOLE NUOVE"); riga("R2 in uso", R2); RIS = {}
def giudica(k, e, vic, p):  # noqa: E302
    x, an = riga(k, e); v = [riga("   vicino " + n, z)[0][0]["rc"] for n, z in vic.items()]; RIS[k] = dict(c=[all(x[i]["rc"] > M[i]["rc"] for i in range(3)), an > M[0]["anno"], bool(v) and all(z > M[0]["rc"] for z in v)], p=p)
# B1
d = pd.read_csv(Q.H.parent / "opzioni_import/storico_prezzi_veri.csv"); tutte = []
for q in d.itertuples():
    _, sc_, k, t = q.contratto.split("-"); sc_ = pd.to_datetime(sc_, format="%d%b%y"); ap = q.esce == "aperta"; en = pd.Timestamp(q.entra); fi_ = sc_ if ap else min(sc_, pd.Timestamp(q.esce)); s0 = float(k) / (1 + q.K_su_S); tutte.append((dict(n=q.n, entra=en, fine=fi_ if not ap else pd.Timestamp("2026-12-11"), scad=pd.Timestamp("2026-12-11") if ap else sc_, k=float(k), tipo=t, iv=q.iv_vera, mult=OB[-1]["mult"] if ap else q.mult), s0, q.premio * s0))
REG = pd.read_csv(Q.H.parent / "opzioni_studio/cache/btc_0800.csv", index_col=0, parse_dates=True).iloc[:, -1]; FB = F["BTC"]["close"]; SP = {}
def CB(o): g = o["fine"]; x = REG.get(g) if g >= o["scad"] else Q.S.spot(g.date()); return float(x if x is not None and np.isfinite(x) else FB[g])  # noqa: E302,E704
for dl in (.30, .20, .40):
    SP[dl] = []
    for o, s0, p0 in tutte: SP[dl].append(dict(o, **Q.spread(o, s0, CB(o), p0, dl), singola=o["mult"]))
T = pd.DataFrame(SP[.30]); rf = [Q.spread(dict(o), s0, CB(o), p0, 1e-9)["mult"] for o, s0, p0 in tutte]; dici("B1 controllo: senza la gamba venduta (delta ~0) il moltiplicatore dista da quello vero, in mediana,", round(float(np.median(np.abs(np.array(rf) - T.singola))), 3)); T.to_csv(Q.H / "spread.csv", index=False, float_format="%.4f"); dici("B1 operazioni:", len(T), "· medio opzione", round(T.singola.mean(), 2), "spread", round(T.mult.mean(), 2), "· in guadagno", int((T.singola > 1).sum()), "contro", int((T.mult > 1).sum()), "· qualità IV", T.q.value_counts().to_dict(), "· spread migliore in", int((T.mult > T.singola).sum()))
sB = {dl: conto(btc([dict(o, mult=next(x["mult"] for x in SP[dl] if x["n"] == o["n"])) for o in OB])) for dl in SP}; df = (T.mult - T.singola).to_numpy(); p1 = (np.array([rng.choice(df, len(df)).mean() for _ in range(5000)]) <= 0).mean(); giudica("B1 spread delta 0,30", sB[.30], {"0,20": sB[.20], "0,40": sB[.40]}, p1)
# B2
GB = {"BTC": B0, "ETH": eq["ETH"]}; z0 = Q.freno(GB, ING, forza=np.ones(99))[0]; dici(f"B2 controllo senza freno: {1e4 * z0.iloc[-1]:,.0f}"); fr = {s: Q.freno(GB, ING, tuple(s * x for x in (.04, .08, .12))) for s in (1, .5, 1.5)}; ml = np.array(fr[1][1]); dici("B2 importi:", {float(k): int((ml == k).sum()) for k in np.unique(ml)}); v = Q.m(fr[1][0])["rc"]
p2 = np.mean([Q.m(Q.freno(GB, ING, forza=rng.permutation(ml))[0])["rc"] >= v for _ in range(1000)]); giudica("B2 freno sul calo", fr[1][0], {"soglie ×0,5": fr[.5][0], "soglie ×1,5": fr[1.5][0]}, p2)
r2 = Q.rend(R2).to_numpy(); tt = 1.; mx = 1.; kk = 1.; e = []
for x in r2: tt *= 1 + kk * x; mx = max(mx, tt); dd = 1 - tt / mx; kn = 1. if dd <= .04 else .5 if dd <= .08 else .25; tt *= 1 - .001 * abs(kn - kk); kk = kn; e.append(tt)
riga("   B2 giornaliero (descrittivo)", pd.Series(e, ix))
# B3
def filtra(salta):  # noqa: E302
    w = {a: RW[a].copy() for a in RW}
    for a in RW:
        for t in TR[a]:
            if (a, t["entry"]) in salta: w[a][t["entry"]:t.get("exit") or ix[-1]] = 0
    return conto(btc([o for o in OB if ("BTC", str(o["entra"].date())) not in {(a, str(pd.Timestamp(g).date())) for a, g in salta}], w["BTC"]), (1 + w["ETH"]).cumprod())
TUT = [(a, t["entry"]) for a in TR for t in TR[a]]; HS = {n: {a: Q.hurst(F[a]["close"], n) for a in F} for n in (365, 200, 730)}; SL = {n: {(a, g) for a, g in TUT if HS[n][a].get(pd.Timestamp(g), 1) < .45} for n in HS}; dici("B3 ingressi", len(TUT), "bloccati", {n: len(x) for n, x in SL.items()}, "· Hurst agli ingressi", np.round(np.quantile([HS[365][a][pd.Timestamp(g)] for a, g in TUT], (0, .25, .5, .75, 1)), 2).tolist())
if len(SL[365]) >= 2:
    e3 = filtra(SL[365]); v = Q.m(e3)["rc"]; p3 = np.mean([Q.m(filtra({TUT[i] for i in rng.choice(len(TUT), len(SL[365]), replace=False)}))["rc"] >= v for _ in range(500)]); giudica("B3 regime (Hurst)", e3, {"200 giorni": filtra(SL[200]), "730 giorni": filtra(SL[730])}, p3)
else: dici("B3 non valutabile: meno di 2 ingressi bloccati")
# B4
cm = pd.read_json(Q.H / "cache/coinmetrics.json"); cm.index = pd.to_datetime(cm.time).dt.tz_localize(None).dt.normalize(); cm = cm[["PriceUSD", "CapMVRVCur", "IssTotUSD"]].astype(float); HT = Q.calore(cm.PriceUSD, cm.CapMVRVCur, cm.IssTotUSD).reindex(ix).ffill(); dici("B4 termometro oggi", round(HT.iloc[-1], 1), "· giorni sopra 66", int((HT > 66).sum()), "· sopra 85", int((HT > 85).sum()), "di", len(HT))
def caldo(h, s=0):  # noqa: E302
    k = pd.Series(np.where(h > 85 + s, 0., np.where(h > 66 + s, .5, 1.)), ix); w = {a: Q.scala(RW[a], LATO[a], k) for a in RW}; return conto(btc(rw=w["BTC"]), (1 + w["ETH"]).cumprod())
e4 = caldo(HT); v = Q.m(e4)["rc"]; hv = HT.to_numpy(); p4 = np.mean([Q.m(caldo(pd.Series(np.roll(hv, s), ix)))["rc"] >= v for s in range(30, len(hv) - 30, 14)]); giudica("B4 termometro del ciclo", e4, {"soglie −10": caldo(HT, -10), "soglie +10": caldo(HT, 10)}, p4)
# B5
D = {}
for a in ("BTC", "ETH"):
    q, o = (pd.read_csv(Q.H.parent / f"intraday2/data/{a}USDT_{x}.csv.gz", parse_dates=["ts"]).set_index("ts") for x in ("1h", "metrics_1h")); o = o["oi"][~o.index.duplicated()]; z = q[~q.index.duplicated()].copy(); z["oi"] = o.reindex(z.index).ffill(limit=2); D[a] = z[z.oi.notna()]
def prova(sg=.08, ore=72): return pd.concat([pd.DataFrame([(a, D[a].index[e], s, r) for e, s, u, r in Q.spurghi(D[a], sg, ore)], columns=["a", "t", "stop", "r"]) for a in D])  # noqa: E302,E704
E5 = prova(); E5.to_csv(Q.H / "spurghi.csv", index=False, float_format="%.5f"); g5 = lambda z: f"{len(z)} eventi, media {100 * z.r.mean():+.2f}%, vinti {100 * (z.r > 0).mean():.0f}%"  # noqa: E731
dici("B5 spurgo e recupero:", g5(E5), "· BTC", g5(E5[E5.a == "BTC"]), "· ETH", g5(E5[E5.a == "ETH"]), "· 21–23", g5(E5[E5.t < "2024"]), "· 24–26", g5(E5[E5.t >= "2024"])); vz = {"OI −6%": prova(.06), "OI −10%": prova(.10), "24 ore": prova(ore=24), "168 ore": prova(ore=168)}
for n, z in vz.items(): dici("   vicino", n, g5(z))
arr = {a: [D[a][x].to_numpy(float) for x in ("open", "low", "close")] for a in D}; pl = []
for _ in range(2000): pl.append(np.mean([(lambda o, l, c, i: Q.esito(o, l, c, i, o[i] * (1 + x.stop), 72)[0])(*arr[x.a], rng.integers(30, len(arr[x.a][0]) - 80)) for x in E5.itertuples()]))
p5 = np.mean(np.array(pl) >= E5.r.mean()); dici(f"B5 caso: media {100 * np.mean(pl):+.2f}%, p {p5:.3f}"); RIS["B5 spurgo e recupero"] = dict(c=[len(E5) >= 30, all(z.r.mean() > 0 for z in (E5[E5.a == "BTC"], E5[E5.a == "ETH"], E5[E5.t < "2024"], E5[E5.t >= "2024"])), all(z.r.mean() > 0 for z in vz.values())], p=p5)
dici("\n== VERDETTI (Holm m = 5)"); o = sorted(RIS, key=lambda k: RIS[k]["p"]); mm = 0
for i, k in enumerate(o): mm = max(mm, min(1, RIS[k]["p"] * (5 - i))); RIS[k]["h"] = mm
for k, x in RIS.items(): dici(f"{k:28s} criteri {x['c']} · p {x['p']:.3f} · Holm {x['h']:.3f} → {'PASSA' if all(x['c']) and x['h'] <= .05 else 'NON PASSA'}")
(Q.H / "risultati.txt").write_text("\n".join(out) + "\n"); pd.DataFrame({"R2": R2, "B1": sB[.30], "B2": fr[1][0], "B4": e4}).to_csv(Q.H / "curve.csv", float_format="%.6f")
