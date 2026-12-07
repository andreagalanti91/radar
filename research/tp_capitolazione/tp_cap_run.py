"""tp_capitolazione · esecuzione di PREREG.md (fase 2, dopo il commit del PREREG e di questo codice).

Ordine fisso: 0) controllo d'identità del motore con radar.weekly.simulate (se fallisce: stop, exit 1); 1) parte descrittiva
(MFE per trade, eventi, prezzo a 1/2/4 settimane, dicembre 2026); 2) le 11 varianti con metriche per periodo, con e senza il
trade aperto; 3) vicini; 4) placebo dentro i trade; 5) criteri e verdetto.
Dati: solo research/tp_capitolazione/data (tp_cap_freeze.py). Output: risultati.txt, trade.csv, eventi.csv, varianti.csv,
placebo.csv. Uso: python3 tp_cap_run.py  (NPL=1000 ripetizioni del placebo, modificabile solo per una prova di sintassi).
"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import tp_cap_engine as E  # noqa: E402
from radar import weekly as W  # noqa: E402

SEED, NPL = 20261207, int(os.environ.get("NPL", 1000))
CAP = 10000.0
OUT: list[str] = []


def say(*a) -> None:
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


def save() -> None:
    (HERE / "risultati.txt").write_text("\n".join(OUT) + "\n")


def rd(n: str) -> pd.DataFrame:
    x = pd.read_csv(HERE / "data" / f"{n}.csv.gz", index_col=0, parse_dates=True)
    return x[x["close"].notna()]


FL, FB, FE = rd("btc_long"), rd("btc_repo"), rd("eth")
FRAME = {"BTC": FL, "ETH": FE}
START = {"BTC": "2018-01-01", "ETH": str(FE.index[0].date())}
LAST = {a: str(f.index[-1].date()) for a, f in FRAME.items()}

# ---------------------------------------------------------------------------------------------- 0. controllo d'identità
KEYS = ("signal", "entry", "exit", "entry_px", "exit_px", "reason")


def same(a: dict, b: dict) -> list[str]:
    err = []
    ta, tb = a["trades"], b["trades"]
    if len(ta) != len(tb):
        err.append(f"trade {len(ta)} contro {len(tb)}")
    for x, y in zip(ta, tb):
        for k in KEYS:
            if x[k] != y[k]:
                err.append(f"{x['entry']} {k}: {x[k]} contro {y[k]}")
        if abs(x["pnl"] - y["pnl"]) > 1e-9:
            err.append(f"{x['entry']} pnl {x['pnl']} contro {y['pnl']}")
    ea, eb = a["equity"], b["equity"]
    if not ea.index.equals(eb.index) or float((ea - eb).abs().max()) >= 0.005:
        err.append(f"equity diversa (max {float((ea - eb).abs().max()):.6f} $)")
    oa, ob = a["open"], b["open"]
    if (oa is None) != (ob is None) or (oa and (oa["entry"] != ob["entry"] or abs(oa["pnl_close"] - ob["pnl_close"]) > 1e-9)):
        err.append("posizione aperta diversa")
    return err


say("# tp_capitolazione · risultati (PREREG.md)")
say(f"Dati: BTC lungo {FL.index[0].date()} → {LAST['BTC']}; BTC tool {FB.index[0].date()} → {FB.index[-1].date()}; "
    f"ETH {START['ETH']} → {LAST['ETH']}")
say("\n## 0. Controllo d'identità con radar.weekly.simulate")
bad = []
for name, fr, st in (("BTC lungo dal 2018", FL, "2018-01-01"), ("BTC tool dal 2021", FB, "2021-01-01"),
                     ("ETH da inizio dati", FE, START["ETH"]), ("ETH dal 2021", FE, "2021-01-01")):
    ref = W.simulate(fr, start=st)
    checks = {"regola nulla": E.simulate(fr, start=st),
              "evento mai scattato (A 1e9, vendi 50%)": E.simulate(fr, start=st, rule={"ev": ("A", 1e9), "act": ("sell", .5)}),
              "evento A 1,5 con vendita 0%": E.simulate(fr, start=st, rule={"ev": ("A", 1.5), "act": ("sell", 0.0)}),
              "evento B 3 con trailing 2,5": E.simulate(fr, start=st, rule={"ev": ("B", 3), "act": ("trail", 2.5)})}
    for lab, r in checks.items():
        e = same(ref, r)
        say(f"- {name} · {lab}: {'identico' if not e else 'DIVERSO: ' + '; '.join(e[:5])}")
        bad += e
if bad:
    say("\nCONTROLLO D'IDENTITÀ FALLITO: esecuzione fermata (PREREG sez. 3).")
    save()
    sys.exit(1)


# ---------------------------------------------------------------------------------------------- utilità
def tl(r: dict) -> list[dict]:
    return list(r["trades"]) + ([dict(r["open"], pnl=r["open"]["pnl_close"], exit=None)] if r["open"] else [])


def run(asset: str, rule=None, forced=None, end=None) -> dict:
    return E.simulate(FRAME[asset], start=START[asset], end=end, rule=rule, forced=forced)


def window(r: dict, s: str, e: str | None) -> dict:
    """Finestra della curva continua, rinormalizzata a 10.000 $ alla chiusura del giorno prima di s."""
    eq = r["equity"]
    prev = eq[eq.index < pd.Timestamp(s)]
    b0 = float(prev.iloc[-1]) if len(prev) else CAP
    x = eq[(eq.index >= pd.Timestamp(s)) & ((eq.index <= pd.Timestamp(e)) if e else True)] / b0 * CAP
    fin = float(x.iloc[-1])
    ends_last = x.index[-1] == eq.index[-1]
    if ends_last and r["open"]:      # posizione aperta chiusa all'ultima chiusura con la commissione (radar.weekly.metrics)
        fin *= (1 + r["open"]["pnl_close"]) / (1 + r["open"]["pnl"])
    xs = pd.concat([pd.Series([CAP]), x.reset_index(drop=True)])
    dd = float((xs / xs.cummax() - 1).min())
    yrs = (x.index[-1] - x.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (fin / CAP) ** (1 / yrs) - 1
    lo, hi = pd.Timestamp(s), (pd.Timestamp(e) if e else eq.index[-1])
    tr = [t for t in r["trades"] if lo <= pd.Timestamp(t["exit"]) <= hi]
    if ends_last and r["open"]:
        tr.append(dict(r["open"], pnl=r["open"]["pnl_close"]))
    pn = np.array([t["pnl"] for t in tr]) if tr else np.zeros(0)
    return dict(fin=round(fin), ret=round(100 * (fin / CAP - 1), 1), cagr=round(100 * cagr, 1), dd=round(100 * dd, 1),
                cd=round(cagr / abs(dd), 3) if dd < 0 else None, cd_raw=cagr / abs(dd) if dd < 0 else np.inf,
                n=len(pn), wr=round(100 * float((pn > 0).mean()), 1) if len(pn) else None,
                worst=round(100 * float(pn.min()), 1) if len(pn) else None,
                n_ev=sum(1 for t in tr if t.get("ev_done")))


def bh(asset: str, s: str, e: str | None) -> dict:
    f = FRAME[asset]
    x = f[(f.index >= pd.Timestamp(s)) & ((f.index <= pd.Timestamp(e)) if e else True)]
    eq = x["close"] / (x["open"].iloc[0] * (1 + W.SLIP) * (1 + W.FEE_SPOT)) * CAP
    xs = pd.concat([pd.Series([CAP]), eq.reset_index(drop=True)])
    dd = float((xs / xs.cummax() - 1).min())
    yrs = (eq.index[-1] - eq.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (float(eq.iloc[-1]) / CAP) ** (1 / yrs) - 1
    return dict(fin=round(float(eq.iloc[-1])), ret=round(100 * (float(eq.iloc[-1]) / CAP - 1), 1), cagr=round(100 * cagr, 1),
                dd=round(100 * dd, 1), cd=round(cagr / abs(dd), 3))


def groups(rv: dict, rb: dict) -> list[dict]:
    """Δ log P&L per trade W3.2: i trade della variante con ingresso dentro [ingresso, uscita] di un trade W3.2 si sommano a
    quel trade (rientri e trade nati da uscite anticipate inclusi); quelli fuori da ogni finestra fanno gruppo a sé."""
    bt, vt, last = tl(rb), tl(rv), rb["equity"].index[-1]
    out, used = [], set()
    for b in bt:
        lo, hi = pd.Timestamp(b["entry"]), (pd.Timestamp(b["exit"]) if b["exit"] else last)
        mem = [j for j, v in enumerate(vt) if j not in used and lo <= pd.Timestamp(v["entry"]) <= hi]
        used.update(mem)
        lv = sum(np.log1p(vt[j]["pnl"]) for j in mem)
        out.append(dict(entry=b["entry"], side=b["side"], d=float(lv - np.log1p(b["pnl"])),
                        ev=int(any(vt[j].get("ev_done") for j in mem))))
    for j, v in enumerate(vt):
        if j not in used:
            out.append(dict(entry=v["entry"], side=v["side"], d=float(np.log1p(v["pnl"])), ev=int(bool(v.get("ev_done")))))
    return out


def wo_best(ds: list[float]) -> float:
    if not ds:
        return 0.0
    a = np.array(ds)
    return float(a.sum() - a.max())


# ---------------------------------------------------------------------------------------------- basi
BASE = {a: run(a) for a in FRAME}
CUTEND = {a: (str((pd.Timestamp(BASE[a]["open"]["entry"]) - pd.Timedelta(days=1)).date()) if BASE[a]["open"] else None)
          for a in FRAME}
BASE_CUT = {a: (run(a, end=CUTEND[a]) if CUTEND[a] else BASE[a]) for a in FRAME}
ETH_P1 = (pd.Timestamp("2020-12-31") - pd.Timestamp(START["ETH"])).days >= 183
WIN = {"BTC": {"P1": ("2018-01-01", "2020-12-31"), "P2": ("2021-01-01", None), "IS 21-23": ("2021-01-01", "2023-12-31"),
               "OOS 24+": ("2024-01-01", None)},
       "ETH": {**({"P1": (START["ETH"], "2020-12-31")} if ETH_P1 else {}), "P2": ("2021-01-01", None),
               "IS 21-23": ("2021-01-01", "2023-12-31"), "OOS 24+": ("2024-01-01", None)}}
CRIT_WIN = [("BTC", "P1"), ("BTC", "P2"), ("ETH", "P2")]

# ---------------------------------------------------------------------------------------------- 1. descrittivo
say("\n## 1. Descrittivo (indipendente dalle regole)")
rows, evrows = [], []
H = (7, 14, 28)
DEFS = ("A1.5", "A2.0", "B3", "B4", "C1.5", "C2")
alld = {h: [] for h in H}
for a in FRAME:
    r, f = BASE[a], FRAME[a]
    idx = r["index"]
    C = f["close"].reindex(idx).to_numpy(float)
    for t in tl(r):
        s = 1 if t["side"] == "long" else -1
        i0, i1 = t["i0"], (t["i1"] if t.get("i1") is not None else len(idx))
        last_px = t["exit_px"] if t.get("exit_px") is not None and t["exit"] else float(C[-1])
        move = s * (last_px / t["entry_px"] - 1)
        mfe_c = s * (t["best"] / t["entry_px"] - 1)
        mfe_i = s * (t["ext"] / t["entry_px"] - 1)
        rpct = abs(t["entry_px"] - t["stop0"]) / t["entry_px"]
        ev = E.events_desc(f, t, idx, r["weekly"])
        rows.append(dict(asset=a, side=t["side"], signal=t["signal"], entry=t["entry"], exit=t["exit"] or "aperto",
                         entry_px=t["entry_px"], exit_px=round(last_px, 2), reason=t.get("reason", "aperto"),
                         pnl=round(100 * t["pnl"], 1), move=round(100 * move, 1), mfe_intra=round(100 * mfe_i, 1),
                         mfe_close=round(100 * mfe_c, 1),
                         restituito_close=round(100 * (mfe_c - move) / mfe_c, 0) if mfe_c > 0 else None,
                         restituito_intra=round(100 * (mfe_i - move) / mfe_i, 0) if mfe_i > 0 else None,
                         R_pct=round(100 * rpct, 1), mfe_R=round(mfe_c / rpct, 2),
                         **{f"n_{k}": len(v) for k, v in ev.items()},
                         **{f"primo_{k}": (str(idx[v[0]].date()) if v else "") for k, v in ev.items()}))
        for i in range(i0 + 1, i1):
            for h in H:
                if i + h < len(C):
                    alld[h].append(s * (C[i + h] / C[i] - 1))
        for k, v in ev.items():
            if not v:
                continue
            t_ = v[0]
            row = dict(asset=a, side=t["side"], entry=t["entry"], evento=k, giorno=str(idx[t_].date()),
                       prezzo=round(float(C[t_]), 2), n_eventi=len(v),
                       uscita_vs_evento=round(100 * s * (last_px / C[t_] - 1), 1),
                       ordine_apertura=(round(float(f["open"].reindex(idx).iloc[t_ + 1]), 2) if t_ + 1 < len(idx) else None))
            for h in H:
                row[f"fav_{h}g"] = round(100 * s * (C[t_ + h] / C[t_] - 1), 1) if t_ + h < len(C) else None
                row[f"aperto_{h}g"] = int(t_ + h < i1)
            evrows.append(row)
TR, EV = pd.DataFrame(rows), pd.DataFrame(evrows)
TR.to_csv(HERE / "trade.csv", index=False)
EV.to_csv(HERE / "eventi.csv", index=False)
with pd.option_context("display.width", 250, "display.max_columns", 40, "display.max_rows", 200):
    say(TR[["asset", "side", "entry", "exit", "pnl", "move", "mfe_intra", "mfe_close", "restituito_close", "R_pct", "mfe_R",
            "n_A1.5", "n_A2.0", "n_B3", "n_B4", "n_C1.5", "n_C2"]].to_string(index=False))
    for a in FRAME:
        x = TR[TR["asset"] == a]
        say(f"{a}: {len(x)} trade · MFE chiusura mediano {x['mfe_close'].median()}% · movimento finale mediano "
            f"{x['move'].median()}% · restituito mediano {x['restituito_close'].median()}%")
    say("\nPrimo evento per trade e cosa è successo dopo (movimento a favore del trade, %):")
    if len(EV):
        say(EV.to_string(index=False))
        for k in DEFS:
            x = EV[EV["evento"] == k]
            if len(x):
                say(f"{k}: {len(x)} trade con evento · mediana a 7/14/28 g "
                    + " / ".join(str(x[f'fav_{h}g'].median()) for h in H)
                    + f" · uscita W3.2 vs evento mediana {x['uscita_vs_evento'].median()}%")
    say("Tutti i giorni dei trade (riferimento): mediana a 7/14/28 g "
        + " / ".join(f"{100 * np.median(alld[h]):.1f}" for h in H) + " · media "
        + " / ".join(f"{100 * np.mean(alld[h]):.1f}" for h in H))

say("\nDicembre 2026 (solo descrizione):")
for a in FRAME:
    o = BASE[a]["open"]
    if not o:
        say(f"- {a}: nessuna posizione aperta all'ultima chiusura")
        continue
    s = 1 if o["side"] == "long" else -1
    trail = max(o["stop"], o["best"] - s * W.TRAIL_K * o["curatr"]) if s > 0 else min(o["stop"], o["best"] - s * W.TRAIL_K * o["curatr"])
    say(f"- {a}: {o['side']} dal {o['entry']} a {o['entry_px']:,.2f} · ultima chiusura {o['last']:,.2f} · trailing {trail:,.2f} · "
        f"MFE intragiornaliero {100 * s * (o['ext'] / o['entry_px'] - 1):.1f}%")
    x = EV[(EV["asset"] == a) & (EV["entry"] == o["entry"])] if len(EV) else EV
    for _, e in x.iterrows():
        say(f"    {e['evento']}: primo giorno {e['giorno']} (chiusura {e['prezzo']:,.2f}), ordine all'apertura dopo "
            f"{e['ordine_apertura']}")
h1 = rd("btc_1h")
d = h1[h1.index >= "2026-12-01"]
if len(d):
    say(f"- BTC orario dal 01/12: minimo {d['low'].min():,.2f} il {d['low'].idxmin()} UTC; ultima chiusura oraria "
        f"{d['close'].iloc[-1]:,.2f} ({d.index[-1]} UTC)")
save()

# ---------------------------------------------------------------------------------------------- 2. varianti
VAR = {"V1": {"ev": ("A", 1.5), "act": ("sell", .25)}, "V2": {"ev": ("A", 1.5), "act": ("sell", .50)},
       "V3": {"ev": ("A", 2.0), "act": ("sell", .25)}, "V4": {"ev": ("A", 2.0), "act": ("sell", .50)},
       "V5": {"ev": ("B", 3), "act": ("sell", .25)}, "V6": {"ev": ("B", 3), "act": ("sell", .50)},
       "V7": {"ev": ("B", 4), "act": ("sell", .25)}, "V8": {"ev": ("B", 4), "act": ("sell", .50)},
       "V9": {"ev": ("A", 2.0), "act": ("trail", 1.5)}, "V10": {"ev": ("B", 4), "act": ("trail", 1.5)},
       "V11": {"ev": ("A", 2.0), "act": ("sell_re", .25)}}
EXTRA = {"V9 k1,25": {"ev": ("A", 2.0), "act": ("trail", 1.25)}, "V9 k1,75": {"ev": ("A", 2.0), "act": ("trail", 1.75)},
         "V9 A1,5": {"ev": ("A", 1.5), "act": ("trail", 1.5)},
         "V10 k1,25": {"ev": ("B", 4), "act": ("trail", 1.25)}, "V10 k1,75": {"ev": ("B", 4), "act": ("trail", 1.75)},
         "V10 B3": {"ev": ("B", 3), "act": ("trail", 1.5)},
         "V11 A1,5": {"ev": ("A", 1.5), "act": ("sell_re", .25)}}
NEIGH = {"V1": ["V2", "V3"], "V2": ["V1", "V4"], "V3": ["V1", "V4"], "V4": ["V2", "V3"], "V5": ["V6", "V7"],
         "V6": ["V5", "V8"], "V7": ["V5", "V8"], "V8": ["V6", "V7"], "V9": ["V9 k1,25", "V9 k1,75", "V9 A1,5"],
         "V10": ["V10 k1,25", "V10 k1,75", "V10 B3"], "V11": ["V3", "V11 A1,5"]}

say("\n## 2. Varianti (curva continua; finestre rinormalizzate a 10.000 $)")
RES, MET, ROWS = {}, {}, []


def evaluate(name: str, rule) -> None:
    RES[name] = {a: run(a, rule) for a in FRAME}
    RES[name + "|cut"] = {a: (run(a, rule, end=CUTEND[a]) if CUTEND[a] else RES[name][a]) for a in FRAME}
    for ver in ("", "|cut"):
        for a in FRAME:
            for wn, (s, e) in WIN[a].items():
                MET[(name + ver, a, wn)] = window(RES[name + ver][a], s, e)


for a in FRAME:
    for wn, (s, e) in WIN[a].items():
        for ver, rb in (("", BASE[a]), ("|cut", BASE_CUT[a])):
            MET[("W3.2" + ver, a, wn)] = window(rb, s, e)
        MET[("B&H", a, wn)] = bh(a, s, e)
for n, rule in {**VAR, **EXTRA}.items():
    evaluate(n, rule)
# riferimento descrittivo "2021+ partenza flat" (convenzione del diario): BTC sul frame del tool, ETH sul suo frame
FLAT = {}
for n, rule in [("W3.2", None)] + list(VAR.items()):
    for a, fr in (("BTC", FB), ("ETH", FE)):
        FLAT[(n, a)] = window(E.simulate(fr, start="2021-01-01", rule=rule), "2021-01-01", None)

for name in ["B&H", "W3.2"] + list(VAR):
    for ver in ("", "|cut"):
        if name == "B&H" and ver:
            continue
        for a in FRAME:
            for wn in WIN[a]:
                m = MET[(name + ver, a, wn)]
                ROWS.append(dict(variante=name, versione="senza aperto" if ver else "con aperto", asset=a, periodo=wn,
                                 **{k: v for k, v in m.items() if k != "cd_raw"}))
    if name in VAR:
        for a in FRAME:
            ROWS.append(dict(variante=name, versione="2021+ flat", asset=a, periodo="2021+",
                             **{k: v for k, v in FLAT[(name, a)].items() if k != "cd_raw"}))
for a in FRAME:
    ROWS.append(dict(variante="W3.2", versione="2021+ flat", asset=a, periodo="2021+",
                     **{k: v for k, v in FLAT[("W3.2", a)].items() if k != "cd_raw"}))
VT = pd.DataFrame(ROWS)
VT.to_csv(HERE / "varianti.csv", index=False)
with pd.option_context("display.width", 250, "display.max_rows", 500):
    say(VT[VT["versione"] == "con aperto"].to_string(index=False))
save()

# ---------------------------------------------------------------------------------------------- 3–5. criteri e placebo
G = {n: {a: groups(RES[n][a], BASE[a]) for a in FRAME} for n in list(VAR) + list(EXTRA)}
GC = {n: {a: groups(RES[n + "|cut"][a], BASE_CUT[a]) for a in FRAME} for n in VAR}


def c1(name: str, ver: str = "") -> bool:
    return all(MET[(name + ver, a, w)]["fin"] >= MET[("W3.2" + ver, a, w)]["fin"]
               and MET[(name + ver, a, w)]["dd"] >= MET[("W3.2" + ver, a, w)]["dd"] for a, w in CRIT_WIN)


def c1_btc_p2(name: str) -> bool:
    m, b = MET[(name, "BTC", "P2")], MET[("W3.2", "BTC", "P2")]
    return m["fin"] >= b["fin"] and m["dd"] >= b["dd"]


def c2(name: str) -> bool:
    return all(MET[(name, a, w)]["cd_raw"] > MET[("W3.2", a, w)]["cd_raw"] for a, w in CRIT_WIN)


def c3(gr: dict) -> bool:
    return all(wo_best([g["d"] for g in gr[a]]) > 0 for a in FRAME)


def stat(gr: dict) -> float:
    return float(sum(g["d"] for a in FRAME for g in gr[a]))


def eligible(a: str) -> dict:
    """Per ogni trade W3.2: (ingresso, intervallo dei giorni-evento ammessi per il placebo)."""
    n = len(BASE[a]["index"])
    out = {}
    for t in tl(BASE[a]):
        i1 = t["i1"] if t.get("i1") is not None else None
        lo, hi = t["i0"] + 2, (i1 - 2 if i1 is not None else n - 2)
        if hi >= lo:
            out[t["entry"]] = (lo, hi)
    return out


ELIG = {a: eligible(a) for a in FRAME}
rng = np.random.default_rng(SEED)
say(f"\n## 3. Placebo dentro i trade ({NPL} ripetizioni, seme {SEED}) e criteri")
PL, VER = [], []
for n, rule in VAR.items():
    act = stat(G[n])
    evt = {a: [g["entry"] for g in G[n][a] if g["ev"] and g["entry"] in ELIG[a]] for a in FRAME}
    n_evt = sum(len(v) for v in evt.values())
    sims = []
    if n_evt:
        for _ in range(NPL):
            gp = {}
            for a in FRAME:
                forced = {e: int(rng.integers(ELIG[a][e][0], ELIG[a][e][1] + 1)) for e in evt[a]}
                gp[a] = groups(run(a, {"ev": ("A", 1e9), "act": rule["act"]}, forced=forced), BASE[a])
            sims.append(stat(gp))
    sims = np.array(sims)
    p = (int((sims >= act).sum()) + 1) / (len(sims) + 1) if len(sims) else 1.0
    PL.append(dict(variante=n, stat=round(act, 4), trade_con_evento=n_evt,
                   placebo_mediana=round(float(np.median(sims)), 4) if len(sims) else None, p=round(p, 4)))
    side_d = {sd: round(sum(g["d"] for a in FRAME for g in G[n][a] if g["side"] == sd), 4) for sd in ("long", "short")}
    crit = {"1": c1(n), "2": c2(n), "3": c3(G[n]), "4": all(c1_btc_p2(x) for x in NEIGH[n]), "5": p < 0.10,
            "6": c1(n, "|cut") and c3(GC[n])}
    ok = all(crit.values())
    verdict = ("non valutabile (< 5 trade con evento)" if n_evt < 5 else "PASSA") if ok else "non passa"
    VER.append(dict(variante=n, **{f"c{k}": v for k, v in crit.items()}, trade_con_evento=n_evt, delta_long=side_d["long"],
                    delta_short=side_d["short"], p=round(p, 4), verdetto=verdict))
    say(f"- {n} {rule}: Σ Δlog {act:+.4f} · senza il migliore BTC {wo_best([g['d'] for g in G[n]['BTC']]):+.4f} "
        f"ETH {wo_best([g['d'] for g in G[n]['ETH']]):+.4f} · trade con evento {n_evt} · long {side_d['long']:+.4f} "
        f"short {side_d['short']:+.4f} · p {p:.4f} · criteri {''.join(k for k, v in crit.items() if v) or '–'} → {verdict}")
    save()
ps = {r["variante"]: r["p"] for r in PL}
order, m, stop, holm = sorted(ps, key=ps.get), len(ps), False, {}
for i, k in enumerate(order):
    stop = stop or ps[k] > 0.10 / (m - i)
    holm[k] = not stop
for r in PL:
    r["holm_0.10"] = holm[r["variante"]]
pd.DataFrame(PL).to_csv(HERE / "placebo.csv", index=False)
VD = pd.DataFrame(VER)
VD.to_csv(HERE / "verdetto.csv", index=False)
say("\nVicini (criterio 1 su BTC P2): " + "; ".join(f"{n}: " + ", ".join(f"{x} {'sì' if c1_btc_p2(x) else 'no'}"
                                                                             for x in NEIGH[n]) for n in VAR))
say("Holm sulle 11 varianti (descrittivo, α 0,10): " + ", ".join(f"{k} {'sì' if v else 'no'}" for k, v in holm.items()))
say("\n## Verdetto\n" + VD.to_string(index=False))
save()
