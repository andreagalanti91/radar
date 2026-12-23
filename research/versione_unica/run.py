"""Risultati della versione unica secondo il PREREG. Uso: LIBRO=<cartella curve> python run.py"""
import os, pickle, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); import vu as V  # noqa: E401,E402
from radar import weekly as W  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402
FINE, H = "2026-12-21", V.H; P1, P2 = (None, "2023-12-31"), ("2024-01-01", None); out = []
def dici(*x): s = " ".join(str(y) for y in x); print(s); out.append(s)  # noqa: E702
F = {a: (lambda f: f[f.close.notna()][:FINE])(build_features(x)) for a, x in (("BTC", load_all()), ("ETH", load_asset("ETH")))}
S = {a: W.simulate(f) for a, f in F.items()}; TR = {a: s["trades"] + ([s["open"]] if s["open"] else []) for a, s in S.items()}
eq = {a: s["equity"].dropna() / 1e4 for a, s in S.items()}; RW = {a: e / e.shift(1).fillna(1.) - 1 for a, e in eq.items()}; ix = RW["BTC"].index; assert (RW["ETH"].index == ix).all()
C = {a: f["close"].reindex(ix) for a, f in F.items()}; O = {a: f["open"].reindex(ix) for a, f in F.items()}
ING = {a: [t["entry"] for t in TR[a]] for a in TR} | {a + "_esce": [t["exit"] for t in TR[a] if t.get("exit")] for a in TR}; EX = {a: {pd.Timestamp(t["entry"]): float(t["expo"]) for t in TR[a]} for a in TR}
d = pd.read_csv(H / "opzioni_eth.csv"); d = d[d.mult.notna()]; OE = []
def viva(tipo, s, k, t, p):  # noqa: E302
    a, b = .05, 5.
    for _ in range(60): c = (a + b) / 2; a, b = (c, b) if V.U.bs(tipo, s, k, t, c) < p else (a, c)
    return a
for x in d.itertuples():
    g, sc, t = pd.Timestamp(x.entra), pd.Timestamp(x.scad), "C" if x.lato == "long" else "P"; ap = "aperta" in str(x.uscita) or "stima" in str(x.uscita)
    OE.append(dict(entra=g, fine=pd.Timestamp(x.esce), scad=sc, k=float(x.strike), tipo=t, iv=viva(t, x.indice, x.strike, x.gg / 365, x.premio), mult=float(x.mult), aperta=ap))
OB = V.U.operazioni_opzioni(); OPZ = {"BTC": OB, "ETH": OE}

# ---- opzioni ETH da sole
def solo(ops): return float(np.prod([1 + .05 * (o["mult"] - 1) for o in ops]))  # noqa: E302,E704
e1, e2 = [o for o in OE if o["entra"].year <= 2023], [o for o in OE if o["entra"].year >= 2024]; no2 = sorted(OE, key=lambda o: o["mult"])[:-2]
dv = pd.read_csv(H.parent / "opzioni_direzione/dati/dvol_ETH_1D.csv"); ct = [c for c in dv if c.lower() in ("t", "ts", "data", "date", "timestamp")][0]; cc = [c for c in dv if c.lower() in ("close", "c", "dvol", "chiusura")][0]
dv.index = pd.to_datetime(dv[ct]); dv = dv[cc].groupby(dv.index.normalize()).last().reindex(ix).ffill(); dv = dv.bfill() / 100
def finta(i, tipo, gg, tieni):  # noqa: E302
    """Opzione alla pari comprata il giorno i (apertura), tenuta `tieni` giorni o fino a scadenza, prezzata con la DVOL del giorno."""
    n = len(ix); s0 = O["ETH"].iloc[i]; v = dv.iloc[max(i - 1, 0)]; j = min(i + min(gg, tieni), n - 1); p = V.U.bs(tipo, s0, s0, gg / 365, v) * 1.03 + .0003 * s0; r = gg - (j - i); s1 = O["ETH"].iloc[j]
    w = V.U.bs(tipo, s1, s0, r / 365, dv.iloc[j - 1]) if r > 0 else max((s1 - s0) * (1 if tipo == "C" else -1), 0); return max(w * (.97 if r > 0 else 1) - .0003 * s1 * (w > 0), 0) / p
pos = [(ix.get_loc(o["entra"]), o["tipo"], (o["scad"] - o["entra"]).days, (o["fine"] - o["entra"]).days) for o in OE]; n = len(ix); primo = ix.get_loc("2021-03-25")
def caso(k): return np.mean([.05 * (finta(primo + (i - primo + k) % (n - primo - 1), t, gg, tn) - 1) for i, t, gg, tn in pos])  # noqa: E302,E704
vero = caso(0); K = range(7, n - primo - 8, 7); pl = np.array([caso(k) for k in K]); p = (1 + (pl >= vero).sum()) / (1 + len(pl))
dici("== OPZIONI ETH DA SOLE (13, 5% a operazione)"); dici(f"conto: tutto {1e4 * solo(OE):,.0f} · 2021–23 {1e4 * solo(e1):,.0f} ({len(e1)}) · 2024–26 {1e4 * solo(e2):,.0f} ({len(e2)}) · senza le 2 migliori {1e4 * solo(no2):,.0f} · vinte {sum(o['mult'] > 1 for o in OE)}/{len(OE)}")
dici(f"caso (scorrimento di 7 giorni, {len(pl)} posizioni): vero {vero:.4f}, media {pl.mean():.4f}, p {p:.3f} · mult medio stimato con DVOL {np.mean([finta(*q) for q in pos]):.2f} contro vero {np.mean([o['mult'] for o in OE]):.2f}")
cE = [solo(e1) > 1 and solo(e2) > 1, solo(no2) > 1, p <= .10, True]; dici("criteri 1–4:", cE, "→", "PASSA" if all(cE) else "NON PASSA")

# ---- conti
L = Path(os.environ["LIBRO"]); lib = lambda k: pickle.loads((L / f"{k}.pkl").read_bytes())["curva"] / 1e4  # noqa: E731
RIF = {"R0 W3.2": lib("w32"), "R1 conto condiviso": lib("coro_C3"), "R2 W3.2 + opzioni BTC": lib("w32_opzioni"), "R3 conto unico con TRX": lib("conto_unico")}
VAR = {"U1 riequilibrato, opz. BTC+ETH": dict(), "U2 riequilibrato, opz. BTC": dict(usa=("BTC",)), "U3 condiviso, opz. BTC+ETH": dict(base=1.)}
def fai(k, ops=OPZ, rw=RW, **z): return V.conto(rw, ING, EX, C, ops, **(k | z))  # noqa: E302,E704
dici("\n== CONTROLLO MOTORE: condiviso senza opzioni", f"{1e4 * V.conto(RW, ING, EX, C, {}, base=1., q=0.)[0].iloc[-1]:,.0f} (R1 = 175.007)")
def senza2(k):  # noqa: E302
    _, es, _ = fai(k); b = {(x.a, x.entra) for x in es.nlargest(2, "utile").itertuples()}; return fai(k, {a: [o for o in v if (a, o["entra"]) not in b] for a, v in OPZ.items()})[0]
RT = {a: r.where(~r.index.isin(pd.to_datetime(ING[a])), 0.) for a, r in RW.items()}
def tardi(a, o):  # noqa: E302
    g = o["entra"]; s0, s1 = O[a][g], C[a][g]; T = (o["scad"] - g).days; return dict(o, mult=o["mult"] * V.U.bs(o["tipo"], s0, o["k"], T / 365, o["iv"]) / V.U.bs(o["tipo"], s1, o["k"], (T - 1) / 365, o["iv"]))
OT = {a: [tardi(a, o) for o in v] for a, v in OPZ.items()}; e0t = sum((1 + RT[a]).cumprod() for a in RT) / 2; z = lambda e: f"{V.m(e)['fin']:>9,.0f} $ calo {V.m(e)['calo']:6.1f}% r/c {V.m(e)['rc']:.2f}"  # noqa: E731
dici("\n== CONTI (10.000 $, 2021 → 21/12/2026)"); T = {}
for k, e in RIF.items(): T[k] = [V.m(e), V.m(e, *P1), V.m(e, *P2)]
CU = {k: fai(v) for k, v in VAR.items()}
for k, (e, es, tg) in CU.items(): T[k] = [V.m(e), V.m(e, *P1), V.m(e, *P2)]
for k, (a, b, c) in T.items(): dici(f"{k:32s} {a['fin']:>9,.0f} $ · {a['anno']:5.1f}%/anno · calo {a['calo']:6.1f}% · r/c {a['rc']:.2f} | 2021–23 {b['rc']:.2f} | 2024–26 {c['rc']:.2f}")
R0, R2 = T["R0 W3.2"], T["R2 W3.2 + opzioni BTC"]; dici("\n== CRITERI DELLE VARIANTI"); dici("R0 aperta un giorno dopo:", z(e0t))
for k, v in VAR.items():
    a, b, c = T[k]; s2, ric, tar = senza2(v), fai(v, rincaro=1.15)[0], fai(v, OT, RT)[0]
    cr = [a["rc"] > R2[0]["rc"] and b["rc"] > R2[1]["rc"] and c["rc"] > R2[2]["rc"], V.m(s2)["rc"] > R0[0]["rc"], V.m(ric)["rc"] > R0[0]["rc"] and V.m(tar)["rc"] > V.m(e0t)["rc"], a["calo"] >= -25]
    dici(k, cr, "→", "PASSA" if all(cr) and (all(cE) or k[:2] == "U2") else "NON PASSA", "\n   senza le 2 opzioni migliori", z(s2), "· premi +15%", z(ric), "· un giorno dopo", z(tar), f"· riduzioni per non usare leva {CU[k][2]}")
rng = np.random.default_rng(7); dici("\n== IMPORTO PER IL CALO DEL 10%")
for k, e in list(RIF.items()) + [(k, x[0]) for k, x in CU.items()]:
    q, w = V.quota(e); r = (e / e.shift(1).fillna(1.) - 1).to_numpy(); N = len(r); b = rng.integers(0, N - 60, (2000, N // 60 + 1)); y = np.cumprod(1 + q * r[(b[:, :, None] + np.arange(60)).reshape(2000, -1)[:, :N]], 1); y = np.c_[np.ones(2000), y]; dd = (y / np.maximum.accumulate(y, 1) - 1).min(1)
    dici(f"{k:32s} quota {q:.0%} → {w['fin']:>7,.0f} $ · {w['anno']:.1f}%/anno · calo {w['calo']:.1f}% · nel 5% peggiore delle storie rimescolate {100 * np.quantile(dd, .05):.1f}%")
pd.DataFrame({k: e for k, e in RIF.items()} | {k: x[0] for k, x in CU.items()}).to_csv(H / "curve.csv", float_format="%.6f"); (H / "risultati.txt").write_text("\n".join(out) + "\n")
