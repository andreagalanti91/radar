"""w33_verifica · esecuzione di PREREG.md (FASE 2, solo dopo il commit di PREREG.md e del codice).

Ordine fisso: 0) controllo d'identità (identita.py; se fallisce: stop, exit 1); 1) (a) riproduzione dei numeri dichiarati;
2) tabella principale dal 01/01/2021 e dal 2018; 3) (b) TP long +2,5R, criteri B1–B7; 4) (c) eccesso short; 5) (d) ETH R12,5 +
tetto congiunto; 6) (e) ritardo di esecuzione e slippage; 7) verdetti.
Dati: solo research/w33_verifica/dati (dati.py). Output in research/w33_verifica/: risultati.txt e CSV (tabella.csv, trade.csv,
placebo.csv, eventi_short.csv, rischio_griglia.csv, ritardi.csv, verdetti.csv).
Uso: python3 research/w33_verifica/esegui.py   (NPL = ripetizioni dei placebo, predefinito 1000)
"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
import identita  # noqa: E402
import motore as M  # noqa: E402
from motore import W  # noqa: E402

SEED, NPL, CAP = 20261209, int(os.environ.get("NPL", 1000)), 10000.0
OUT: list[str] = []


def say(*a) -> None:
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


def save() -> None:
    (identita.OUTD / "risultati.txt").write_text("\n".join(OUT) + "\n")


# ------------------------------------------------------------------------------------------------ 0. identità
say("# w33_verifica · risultati (PREREG.md)")
say("\n## 0. Controllo d'identità")
if identita.main() != 0:
    say("CONTROLLO D'IDENTITÀ FALLITO: esecuzione fermata (PREREG sez. 4).")
    save()
    sys.exit(1)
say((identita.OUTD / "identita.txt").read_text().rstrip())

FB, FE = identita.rd("btc"), identita.rd("eth")
HB, HE = identita.rh("btc"), identita.rh("eth")
FR = {"BTC": FB, "ETH": FE}
HR = {"BTC": HB, "ETH": HE}
S0 = {"BTC": "2018-01-01", "ETH": str(FE.index[0].date())}
LAST = str(min(FB.index[-1], FE.index[-1]).date())
say(f"Dati: BTC {FB.index[0].date()} → {FB.index[-1].date()}, ETH {FE.index[0].date()} → {FE.index[-1].date()}")

# ------------------------------------------------------------------------------------------------ varianti (PREREG sez. 5)
TP = (2.5, 0.5)
XS = dict(q=0.5, a=1.5, b=3.0)
RULES = {"V0": {}, "V1": dict(tp=TP), "V2": dict(xs=XS), "V3": dict(tp=TP, xs=XS)}
R25, R125 = (0.25, 0.25), (0.125, 0.125)


def run(asset: str, start: str | None = None, **kw) -> dict:
    return M.simulate(FR[asset], start=start or S0[asset], **kw)


# ------------------------------------------------------------------------------------------------ metriche
def tl(r: dict) -> list[dict]:
    return list(r["trades"]) + ([dict(r["open"], pnl=r["open"]["pnl_close"], exit=None)] if r["open"] else [])


def adj_last(res: list[dict]) -> float:
    """Fattore sull'ultimo giorno: posizioni aperte chiuse all'ultima chiusura con la commissione (radar.weekly.metrics)."""
    tot = sum(float(r["equity"].iloc[-1]) for r in res)
    fin = sum(float(r["equity"].iloc[-1]) * ((1 + r["open"]["pnl_close"]) / (1 + r["open"]["pnl"]) if r["open"] else 1.0)
              for r in res)
    return fin / tot


def win(eq: pd.Series, res: list[dict], s: str, e: str | None = None) -> dict:
    """Finestra della curva continua rinormalizzata a 10.000 $ (per asset) alla chiusura del giorno prima di s.
    MAR = CAGR / |DD giornaliero|."""
    base = CAP * len(res)
    prev = eq[eq.index < pd.Timestamp(s)]
    b0 = float(prev.iloc[-1]) if len(prev) else base
    x = eq[(eq.index >= pd.Timestamp(s)) & ((eq.index <= pd.Timestamp(e)) if e else True)] / b0 * base
    ends_last = x.index[-1] == eq.index[-1]
    fin = float(x.iloc[-1]) * (adj_last(res) if ends_last else 1.0)
    xs = pd.concat([pd.Series([base]), x.reset_index(drop=True)])
    dd = float((xs / xs.cummax() - 1).min())
    yrs = (x.index[-1] - x.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (fin / base) ** (1 / yrs) - 1
    lo, hi = pd.Timestamp(s), (pd.Timestamp(e) if e else eq.index[-1])
    tr = []
    for r in res:
        tr += [t for t in r["trades"] if lo <= pd.Timestamp(t["exit"]) <= hi]
        if ends_last and r["open"]:
            tr.append(dict(r["open"], pnl=r["open"]["pnl_close"]))
    pn = np.array([t["pnl"] for t in tr]) if tr else np.zeros(0)
    nparts = sum(1 for t in tr if t.get("part_done") and lo <= pd.Timestamp(t["part_day"]) <= hi)
    return dict(fin=round(fin), ret=round(100 * (fin / base - 1), 1), cagr=round(100 * cagr, 2), dd=round(100 * dd, 1),
                mar=round(cagr / abs(dd), 3) if dd < 0 else np.inf, n=len(pn),
                wr=round(100 * float((pn > 0).mean()), 1) if len(pn) else None, parts=nparts)


def m1(r: dict, s: str, e: str | None = None) -> dict:
    return win(r["equity"], [r], s, e)


def mp(p: dict, s: str, e: str | None = None) -> dict:
    return win(p["equity"], list(p["assets"].values()), s, e)


def bh(asset: str, s: str, e: str | None = None) -> dict:
    f = FR[asset]
    x = f[(f.index >= pd.Timestamp(s)) & ((f.index <= pd.Timestamp(e)) if e else True)]
    eq = x["close"] / (x["open"].iloc[0] * (1 + W.SLIP) * (1 + W.FEE_SPOT)) * CAP
    xs = pd.concat([pd.Series([CAP]), eq.reset_index(drop=True)])
    dd = float((xs / xs.cummax() - 1).min())
    yrs = (eq.index[-1] - eq.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (float(eq.iloc[-1]) / CAP) ** (1 / yrs) - 1
    return dict(fin=round(float(eq.iloc[-1])), ret=round(100 * (float(eq.iloc[-1]) / CAP - 1), 1), cagr=round(100 * cagr, 2),
                dd=round(100 * dd, 1), mar=round(cagr / abs(dd), 3), n=1, wr=None, parts=0)


def fmt(m: dict) -> str:
    return (f"{m['fin']:>9,} $ · {m['ret']:+8.1f}% · DD {m['dd']:6.1f}% · CAGR {m['cagr']:6.2f}% · MAR {m['mar']:.3f} · "
            f"trade {m['n']} · WR {m['wr']}% · prese {m['parts']}").replace(",", ".")


def interp(grid: list[dict], dd: float) -> dict | None:
    """grid = [{R, dd, cagr, fin}]: interpolazione lineare in |DD| di CAGR e capitale finale; None fuori griglia."""
    g = sorted(grid, key=lambda x: abs(x["dd"]))
    t = abs(dd)
    for a, b in zip(g, g[1:]):
        if abs(a["dd"]) <= t <= abs(b["dd"]):
            w_ = 0.0 if abs(b["dd"]) == abs(a["dd"]) else (t - abs(a["dd"])) / (abs(b["dd"]) - abs(a["dd"]))
            return {k: a[k] + w_ * (b[k] - a[k]) for k in ("R", "cagr", "fin")}
    return None


ROWS, VERD = [], []


def row(sez: str, nome: str, m: dict, **extra) -> None:
    ROWS.append(dict(sezione=sez, variante=nome, **m, **extra))


# ------------------------------------------------------------------------------------------------ 1. (a) riproduzione
say("\n## 1. (a) Riproduzione dei numeri dichiarati (BTC dal 01/01/2018, 10.000 $, costi inclusi)")
CLAIM = {"V0": (284654, -37.3, 1.22), "V1": (312858, -30.4, 1.55), "V2": (331985, -37.3, 1.29), "V3": (364878, -30.4, 1.63)}
TOL = dict(fin=0.03, dd=1.0, mar=0.05)


def check(m: dict, c: tuple) -> str:
    ok = [abs(m["fin"] / c[0] - 1) <= TOL["fin"] if c[0] else True, abs(m["dd"] - c[1]) <= TOL["dd"] if c[1] else True,
          abs(m["mar"] - c[2]) <= TOL["mar"] if c[2] else True]
    return "riprodotto" if all(ok) else "NON riprodotto"


repro = []
for end in (None, "2026-12-06"):
    lab = f"taglio {end or LAST}"
    for v, kw in RULES.items():
        r = run("BTC", end=end, **kw)
        m = m1(r, S0["BTC"])
        c = CLAIM[v]
        st = check(m, c)
        say(f"- {lab} · {v}: {fmt(m)} · dichiarato {c[0]:,} $ / {c[1]}% / {c[2]} → {st}".replace(",", "."))
        row("a", f"{v} {lab}", m, dichiarato=c[0], esito=st)
        if end is None:
            repro.append(st)
for mult, c in ((1.0, 1.29), (2.0, 1.45), (3.0, 1.51)):
    m = m1(run("BTC", tp=(mult, 0.5)), S0["BTC"])
    st = "riprodotto" if abs(m["mar"] - c) <= TOL["mar"] else "NON riprodotto"
    say(f"- vicino TP {mult}R 50%: MAR {m['mar']:.3f} · dichiarato {c} → {st}")
    repro.append(st)
for v, kw, c in (("V0", {}, (202082, None, 0.99)), ("V3", dict(tp=TP, xs=XS), (254376, None, 1.08))):
    m = m1(run("BTC", slip=0.003, delay="1d", **kw), S0["BTC"])
    st = check(m, c)
    say(f"- stress slippage 0,3% + ritardo 1 giorno · {v}: {fmt(m)} · dichiarato {c[0]:,} $ / MAR {c[2]} → {st}".replace(",", "."))
    repro.append(st)
m = m1(run("BTC", delay="1d"), S0["BTC"])
st = check(m, (216895, None, None))
say(f"- ritardo 1 giorno da solo · V0: {fmt(m)} · dichiarato 216.895 $ → {st}".replace(",", "."))
repro.append(st)
VERD.append(dict(domanda="a", criterio="numeri dichiarati riprodotti (tolleranze sez. 6a)",
                 esito=f"{repro.count('riprodotto')}/{len(repro)} riprodotti"))
save()

# ------------------------------------------------------------------------------------------------ 2. tabella principale
say("\n## 2. Tabella principale")
BASE = {a: {v: run(a, **kw) for v, kw in RULES.items()} for a in FR}
F21 = {a: {v: run(a, start="2021-01-01", **kw) for v, kw in RULES.items()} for a in FR}
PF = {}
for s in ("2020-01-01", "2021-01-01"):
    PF[s] = {
        "V0": M.portfolio(FR, start=s),
        "V3": M.portfolio(FR, start=s, tp=TP, xs=XS),
        "V4": M.portfolio(FR, start=s, R={"BTC": R25, "ETH": R125}, cap=0.25, tp=TP, xs=XS),
        "V5": M.portfolio(FR, start=s, R={"BTC": R25, "ETH": R125}, cap=0.25),
        "V5b ETH R12,5 senza tetto": M.portfolio(FR, start=s, R={"BTC": R25, "ETH": R125}),
    }
say("### Dal 01/01/2021 (partenza da flat, 10.000 $ per asset)")
for a in FR:
    for v, r in F21[a].items():
        m = m1(r, "2021-01-01")
        say(f"- {a} {v}: {fmt(m)}")
        row("dal2021", f"{a} {v}", m)
    m = bh(a, "2021-01-01")
    say(f"- {a} buy & hold: {fmt(m)}")
    row("dal2021", f"{a} B&H", m)
for v, p in PF["2021-01-01"].items():
    m = mp(p, "2021-01-01")
    caps = sum(x["n_cap"] for x in p["assets"].values())
    say(f"- Portafoglio BTC+ETH {v}: {fmt(m)} · ingressi ridotti/saltati dal tetto {caps}")
    row("dal2021", f"PTF {v}", m, tetto=caps)
say("### Dal 01/01/2018 (BTC) e da inizio dati (ETH), curva continua")
for a in FR:
    for v, r in BASE[a].items():
        m = m1(r, S0[a])
        say(f"- {a} {v}: {fmt(m)}")
        row("lungo", f"{a} {v}", m)
    m = bh(a, S0[a])
    say(f"- {a} buy & hold: {fmt(m)}")
    row("lungo", f"{a} B&H", m)
pd.DataFrame([dict(asset=a, variante=v, **{k: t.get(k) for k in ("signal", "entry", "exit", "side", "entry_px", "exit_px",
                                                                   "reason", "expo", "pnl", "part_kind", "part_day", "part_px")})
              for a in FR for v, r in BASE[a].items() for t in tl(r)]).to_csv(identita.OUTD / "trade.csv", index=False)
save()

# ------------------------------------------------------------------------------------------------ 3. (b) TP long
say("\n## 3. (b) TP parziale LONG 50% a +2,5R (V1 contro V0), criteri B1–B7")
b_ok = {}
V0b, V1b = BASE["BTC"]["V0"], BASE["BTC"]["V1"]
mv0, mv1 = m1(V0b, S0["BTC"]), m1(V1b, S0["BTC"])
# B1 periodi
WIN = {"2018–20": ("2018-01-01", "2020-12-31"), "2021–23": ("2021-01-01", "2023-12-31"), "2024+": ("2024-01-01", None)}
res = []
for k, (s, e) in WIN.items():
    a0, a1 = m1(V0b, s, e), m1(V1b, s, e)
    better = (a1["mar"] - a0["mar"] >= 0.02) or (a1["dd"] - a0["dd"] >= 1.0 and a1["fin"] >= 0.97 * a0["fin"])
    neutral = a1["parts"] == 0
    res.append("neutro" if neutral else ("migliora" if better else "NO"))
    say(f"- B1 {k}: V0 {fmt(a0)}\n         V1 {fmt(a1)} → {res[-1]}")
b_ok["B1"] = res.count("NO") == 0 and res.count("migliora") >= 2
# B2 senza il trade migliore
t0 = tl(V0b)
best = max(t0, key=lambda t: t["pnl"])
g0 = {t["entry"]: t for t in t0}
dl = {t["entry"]: np.log1p(t["pnl"]) - np.log1p(g0[t["entry"]]["pnl"]) for t in tl(V1b) if t["entry"] in g0}
best_d = max(dl, key=dl.get)
ok2 = []
for lab, ent in (("trade migliore di W3.2", best["entry"]), ("trade con il guadagno maggiore del TP", best_d)):
    tt = g0[ent]
    blk = [(tt["signal"], tt["exit"] or LAST)]
    a0, a1 = m1(run("BTC", block=blk), S0["BTC"]), m1(run("BTC", block=blk, tp=TP), S0["BTC"])
    ok2.append(a1["mar"] >= a0["mar"])
    say(f"- B2 senza {lab} ({tt['side']} {ent}, W3.2 {100 * tt['pnl']:+.1f}%, Δlog TP {dl.get(ent, 0):+.3f}): "
        f"V0 MAR {a0['mar']:.3f} DD {a0['dd']}% · V1 MAR {a1['mar']:.3f} DD {a1['dd']}% → {'ok' if ok2[-1] else 'NO'}")
b_ok["B2"] = all(ok2)
say("- Δlog per trade long (V1 − V0): " + ", ".join(f"{k} {v:+.3f}" for k, v in sorted(dl.items()) if abs(v) > 1e-12))
# B3 vicini
nb = {}
for mult, q in ((2.0, 0.5), (3.0, 0.5), (2.5, 0.33), (2.5, 0.67)):
    nb[(mult, q)] = m1(run("BTC", tp=(mult, q)), S0["BTC"])
info = {}
for mult, q in ((1.0, 0.5), (1.5, 0.5), (3.5, 0.5), (4.0, 0.5)):
    info[(mult, q)] = m1(run("BTC", tp=(mult, q)), S0["BTC"])
for (mult, q), m in list(nb.items()) + list(info.items()):
    say(f"- B3 vicino {mult}R quota {int(q * 100)}%{' (informativo)' if (mult, q) in info else ''}: {fmt(m)}")
    row("b3", f"TP {mult}R {int(q * 100)}%", m)
med = float(np.median([m["mar"] for m in nb.values()]))
b_ok["B3"] = all(m["mar"] > mv0["mar"] for m in nb.values()) and (mv1["mar"] - med) <= 0.10
say(f"- B3: MAR V0 {mv0['mar']:.3f}, V1 {mv1['mar']:.3f}, mediana dei 4 vicini {med:.3f}")
# B4 taglio di rischio uniforme
RG = [0.10, 0.125, 0.15, 0.175, 0.20, 0.225, 0.25]
grid = []
for rr in RG:
    m = m1(run("BTC", R=(rr, rr)), S0["BTC"])
    grid.append(dict(R=rr, dd=m["dd"], cagr=m["cagr"], fin=m["fin"], mar=m["mar"], tipo="uniforme BTC dal 2018"))
    m = m1(run("BTC", R=(rr, 0.25)), S0["BTC"])
    grid.append(dict(R=rr, dd=m["dd"], cagr=m["cagr"], fin=m["fin"], mar=m["mar"], tipo="solo long BTC dal 2018"))
gu = [g for g in grid if g["tipo"].startswith("uniforme")]
gl = [g for g in grid if g["tipo"].startswith("solo long")]
iu, il = interp(gu, mv1["dd"]), interp(gl, mv1["dd"])
for lab, ii in (("uniforme", iu), ("solo long (informativo)", il)):
    say(f"- B4 W3.2 con rischio {lab} a pari DD {mv1['dd']}%: " +
        (f"R {100 * ii['R']:.1f}% → {ii['fin']:,.0f} $, CAGR {ii['cagr']:.2f}% (V1: {mv1['fin']:,} $, CAGR {mv1['cagr']:.2f}%)"
         .replace(",", ".") if ii else "fuori griglia"))
b_ok["B4"] = bool(iu) and mv1["cagr"] > iu["cagr"]
# B5 placebo
rng = np.random.default_rng(SEED)
longs = [t for t in tl(V0b) if t["side"] == "long"]
nlast = len(FB) - 1
pl_day, pl_r = [], []
for _ in range(NPL):
    # giorno-evento t uniforme fra il giorno dopo l'ingresso e il giorno prima dell'uscita: vendita all'apertura di t+1
    fd = {t["signal"]: int(rng.integers(t["i0"] + 1, max(t["i0"] + 2, t["i1"] if t.get("i1") is not None else nlast)))
          for t in longs}
    pl_day.append(m1(run("BTC", forced_day=fd, forced_q=0.5), S0["BTC"])["mar"])
    fm = {t["signal"]: float(rng.uniform(1.0, 4.0)) for t in longs}
    pl_r.append(m1(run("BTC", tp=TP, forced_mult=fm), S0["BTC"])["mar"])
pd.DataFrame({"mar_giorno_casuale": pl_day, "mar_R_casuale": pl_r}).to_csv(identita.OUTD / "placebo.csv", index=False)
p_day = (1 + sum(x >= mv1["mar"] for x in pl_day)) / (NPL + 1)
p_r = (1 + sum(x >= mv1["mar"] for x in pl_r)) / (NPL + 1)
say(f"- B5 placebo giorno casuale ({NPL}): MAR mediano {np.median(pl_day):.3f}, p {p_day:.3f} (criterio ≤ 0,05)")
say(f"- B5 placebo R casuale U(1,4) ({NPL}, informativo): MAR mediano {np.median(pl_r):.3f}, p {p_r:.3f}")
b_ok["B5"] = p_day <= 0.05
# B6 stress costi
ok6 = []
for lab, kw in (("slippage 0,3% + ritardo 1 giorno", dict(slip=0.003, delay="1d")), ("slippage 0,5%", dict(slip=0.005))):
    a0, a1 = m1(run("BTC", **kw), S0["BTC"]), m1(run("BTC", tp=TP, **kw), S0["BTC"])
    ok6.append(a1["mar"] >= a0["mar"])
    say(f"- B6 {lab}: V0 {fmt(a0)}\n         V1 {fmt(a1)} → {'ok' if ok6[-1] else 'NO'}")
b_ok["B6"] = all(ok6)
# B7 ETH
e0, e1 = m1(BASE["ETH"]["V0"], S0["ETH"]), m1(BASE["ETH"]["V1"], S0["ETH"])
b_ok["B7"] = e1["mar"] >= e0["mar"] - 0.02 and e1["dd"] >= e0["dd"] - 1.0
say(f"- B7 ETH da inizio dati: V0 {fmt(e0)}\n         V1 {fmt(e1)} → {'ok' if b_ok['B7'] else 'NO'}")
for k in sorted(b_ok):
    VERD.append(dict(domanda="b", criterio=k, esito="passa" if b_ok[k] else "NON passa"))
VERD.append(dict(domanda="b", criterio="TP long +2,5R regge (B1–B7 tutti)", esito="SÌ" if all(b_ok.values()) else "NO"))
save()

# ------------------------------------------------------------------------------------------------ 4. (c) eccesso short
say("\n## 4. (c) Eccesso short (V2 contro V0)")
ev_rows = []
DEFS = {"unione A1,5|B3 (proposta)": dict(a=1.5, b=3.0), "A1,5 (L139)": dict(a=1.5, b=None), "A2,0 (L139)": dict(a=2.0, b=None),
        "B3 (L139)": dict(a=None, b=3.0), "B4 (L139)": dict(a=None, b=4.0)}
n_main = 0
for a in FR:
    r0 = BASE[a]["V0"]
    g = {t["entry"]: t for t in tl(r0)}
    for dn, dd_ in DEFS.items():
        rv = run(a, xs=dict(q=0.5, **dd_))
        for t in tl(rv):
            if t["side"] != "short":
                continue
            b = g.get(t["entry"])
            d = (np.log1p(t["pnl"]) - np.log1p(b["pnl"])) if b else np.nan
            ev_rows.append(dict(asset=a, definizione=dn, ingresso=t["entry"], uscita=t.get("exit"), evento=t["part_day"],
                                prezzo_evento=t["part_px"], uscita_px=t.get("exit_px"), pnl_w32=b["pnl"] if b else None,
                                dlog=d))
            if dn.startswith("unione") and t["part_day"]:
                n_main += 1
ev = pd.DataFrame(ev_rows)
ev.to_csv(identita.OUTD / "eventi_short.csv", index=False)
say("- Short di W3.2 ed eventi (definizione proposta):")
for _, x in ev[ev["definizione"].str.startswith("unione")].iterrows():
    nn = (lambda v, d="—": v if pd.notna(v) else d)
    say(f"  {x['asset']} short {x['ingresso']} → {nn(x['uscita'], 'aperto')}: evento eseguito {nn(x['evento'])} "
        f"a {nn(x['prezzo_evento'])}; uscita W3.2 {nn(x['uscita_px'])}; Δlog {x['dlog']:+.3f}")
say("- Eventi dichiarati BTC: 15/10/2018, 15/08/2022, 01/12/2025")
for dn in DEFS:
    s_ = ev[(ev["definizione"] == dn) & ev["evento"].notna()]
    say(f"- {dn}: {len(s_)} eventi, Δlog medio {s_['dlog'].mean():+.3f}, positivi {int((s_['dlog'] > 0).sum())}/{len(s_)}")
for a in FR:
    a0, a2 = m1(BASE[a]["V0"], S0[a]), m1(BASE[a]["V2"], S0[a])
    say(f"- {a} V0 {fmt(a0)}\n      V2 {fmt(a2)}")
sub = ev[ev["definizione"].str.startswith("unione") & ev["evento"].notna()]
if n_main < 6:
    c_es = f"IPOTESI ({n_main} eventi < 6): nessuna promozione possibile"
else:
    okc = all(m1(BASE[a]["V2"], S0[a])["mar"] >= m1(BASE[a]["V0"], S0[a])["mar"] for a in FR) and \
        (sub["dlog"] > 0).mean() >= 2 / 3
    c_es = f"{n_main} eventi: " + ("passa" if okc else "NON passa")
VERD.append(dict(domanda="c", criterio="eccesso short (≥ 6 eventi, MAR BTC ed ETH, ≥ 2/3 positivi)", esito=c_es))
save()

# ------------------------------------------------------------------------------------------------ 5. (d) ETH R12,5 + tetto
say("\n## 5. (d) ETH rischio 12,5% + tetto congiunto 25% (portafoglio BTC+ETH, 10.000 $ per asset)")
rg_rows = []
d_ok = []
for s in ("2020-01-01", "2021-01-01"):
    P = PF[s]
    gu_p, gu3 = [], []
    for rr in RG:
        mm = mp(M.portfolio(FR, start=s, R={"BTC": (rr, rr), "ETH": (rr, rr)}), s)
        gu_p.append(dict(R=rr, dd=mm["dd"], cagr=mm["cagr"], fin=mm["fin"], mar=mm["mar"], tipo=f"PTF W3.2 uniforme da {s}"))
        mm = mp(M.portfolio(FR, start=s, R={"BTC": (rr, rr), "ETH": (rr, rr)}, tp=TP, xs=XS), s)
        gu3.append(dict(R=rr, dd=mm["dd"], cagr=mm["cagr"], fin=mm["fin"], mar=mm["mar"], tipo=f"PTF W3.3 uniforme da {s}"))
    rg_rows += gu_p + gu3
    ms = {v: mp(p, s) for v, p in P.items()}
    for v, m in ms.items():
        caps = sum(x["n_cap"] for x in P[v]["assets"].values())
        say(f"- da {s} · {v}: {fmt(m)} · tetto attivo {caps}")
        row("d", f"PTF {v} da {s}", m, tetto=caps)
    for k_, (sk, e_) in {"2021–23": ("2021-01-01", "2023-12-31"), "2024+": ("2024-01-01", None)}.items():
        if s == "2020-01-01":
            say(f"  finestra {k_}: " + " · ".join(f"{v} MAR {mp(P[v], sk, e_)['mar']:.3f} DD {mp(P[v], sk, e_)['dd']}%"
                                                   for v in ("V0", "V5", "V3", "V4")))
    iu5, iu4 = interp(gu_p, ms["V5"]["dd"]), interp(gu3, ms["V4"]["dd"])
    say(f"- da {s} · V5 contro W3.2 con rischio uniforme a pari DD: " +
        (f"R {100 * iu5['R']:.1f}% → CAGR {iu5['cagr']:.2f}% (V5 {ms['V5']['cagr']:.2f}%)" if iu5 else "fuori griglia"))
    say(f"- da {s} · V4 contro W3.3-regole con rischio uniforme a pari DD: " +
        (f"R {100 * iu4['R']:.1f}% → CAGR {iu4['cagr']:.2f}% (V4 {ms['V4']['cagr']:.2f}%)" if iu4 else "fuori griglia"))
    d_ok.append(ms["V5"]["mar"] > ms["V0"]["mar"] and bool(iu5) and ms["V5"]["cagr"] > iu5["cagr"])
pd.DataFrame(grid + rg_rows).to_csv(identita.OUTD / "rischio_griglia.csv", index=False)
VERD.append(dict(domanda="d", criterio="V5 MAR > V0 e CAGR > taglio uniforme a pari DD (da 2020 e da 2021)",
                 esito="passa" if all(d_ok) else "NON passa"))
save()

# ------------------------------------------------------------------------------------------------ 6. (e) ritardi e slippage
say("\n## 6. (e) Ritardo di esecuzione e slippage (informazione operativa)")
rit = []
for a, s in (("BTC", "2018-01-01"), ("BTC", "2021-01-01"), ("ETH", S0["ETH"])):
    for v in ("V0", "V3"):
        for dl_ in (0, 4, 8, 12, 24, "1d"):
            for sl in (0.001, 0.003, 0.005):
                kw = dict(RULES[v], slip=sl, delay=dl_)
                if isinstance(dl_, int) and dl_ > 0:
                    kw["hourly"] = HR[a]
                m = m1(run(a, start=s, **kw), s)
                rit.append(dict(asset=a, da=s, variante=v, ritardo=str(dl_), slippage=sl, **m))
rt = pd.DataFrame(rit)
rt.to_csv(identita.OUTD / "ritardi.csv", index=False)
for (a, s, v), g in rt.groupby(["asset", "da", "variante"], sort=False):
    say(f"- {a} da {s} {v}: " + " | ".join(f"{r_['ritardo']}h/{100 * r_['slippage']:.1f}% {r_['fin']:,}$ MAR {r_['mar']:.2f}"
                                          .replace(",", ".") for _, r_ in g.iterrows()))
save()

# ------------------------------------------------------------------------------------------------ 7. verdetti
say("\n## 7. Verdetti")
for v in VERD:
    say(f"- ({v['domanda']}) {v['criterio']}: {v['esito']}")
pd.DataFrame(VERD).to_csv(identita.OUTD / "verdetti.csv", index=False)
pd.DataFrame(ROWS).to_csv(identita.OUTD / "tabella.csv", index=False)
save()
