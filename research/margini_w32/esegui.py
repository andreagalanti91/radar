"""margini_w32 · esecuzione di PREREG.md (FASE 2, solo dopo il commit di PREREG.md e del codice).

Ordine fisso: 0) controllo d'identità (identita.py; se fallisce: stop, exit 1); 1) W3.2 di riferimento e buy & hold;
2) riproduzione del numero dichiarato dalla revisione esterna per H2a; 3) varianti H1, H2a, H2b, H3a, H3b, H4a, H4b, H5 con i
criteri C1–C8; 4) H6 (eccesso short fuori campione, Bitstamp ≤ 2017); 5) Holm (m = 6) e verdetti.
Dati: research/w33_verifica/dati (taglio 07/12/2026) e research/margini_w32/dati/bitstamp_btcusd_1d.csv.gz.
Output in research/margini_w32/: risultati.txt, tabella.csv, finestre.csv, trade_cambiati.csv, vicini.csv, griglia.csv,
placebo.csv, h6_eventi.csv, verdetti.csv.
Uso: python3 research/margini_w32/esegui.py   (NPL = ripetizioni dei placebo, predefinito 1000)
Prova su dati sintetici: MW_DATI=<dir> MW_H6=<dir>/bitstamp_btcusd_1d.csv.gz MW_OUT=<dir>/out NPL=3 python3 .../esegui.py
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
OUTD = identita.OUTD
OUTD.mkdir(parents=True, exist_ok=True)
OUT: list[str] = []


def say(*a) -> None:
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


def save() -> None:
    (OUTD / "risultati.txt").write_text("\n".join(OUT) + "\n")


# ------------------------------------------------------------------------------------------------ 0. identità
say("# margini_w32 · risultati (PREREG.md)")
say("\n## 0. Controllo d'identità")
if identita.main() != 0:
    say("CONTROLLO D'IDENTITÀ FALLITO: esecuzione fermata (PREREG sez. 4).")
    save()
    sys.exit(1)
say((OUTD / "identita.txt").read_text().rstrip())

FR = {"BTC": M.prep(identita.rd("btc")), "ETH": M.prep(identita.rd("eth"))}
HR = {"BTC": identita.rh("btc"), "ETH": identita.rh("eth")}
HG = {a: M.hourly_grid(HR[a], FR[a].index) for a in FR}
F6 = identita.rh6()
S0 = {"BTC": "2018-01-01", "ETH": str(FR["ETH"].index[0].date())}
LAST = {a: str(FR[a].index[-1].date()) for a in FR}
say(f"Dati: BTC {FR['BTC'].index[0].date()} → {LAST['BTC']}, ETH {FR['ETH'].index[0].date()} → {LAST['ETH']}, "
    f"Bitstamp (H6) {F6.index[0].date()} → {F6.index[-1].date()} · ore mancanti BTC {HG['BTC']['miss']}, ETH {HG['ETH']['miss']}")

# ------------------------------------------------------------------------------------------------ motore: esecuzione con cache
_BARS: dict = {}
_RUNS: dict = {}


def _frz(x):
    if isinstance(x, dict):
        return tuple(sorted((k, _frz(v)) for k, v in x.items()))
    if isinstance(x, (list, set)):
        return tuple(sorted(_frz(v) for v in x))
    return x


def run(a: str, cfg: dict | None = None, start: str | None = None, delay=0, slip: float = W.SLIP, block=None,
        bars: pd.DataFrame | None = None, **extra) -> dict:
    """cfg = dict(sig=argomenti di M.bars, sim=argomenti di M.Sim). Risultati in cache (tranne placebo: bars/extra)."""
    cfg = cfg or {}
    sig, sim = cfg.get("sig") or {}, dict(cfg.get("sim") or {})
    key = None
    if bars is None and not extra:
        key = (a, _frz(sig), _frz(sim), start or S0[a], delay, slip, _frz(block or []))
        if key in _RUNS:
            return _RUNS[key]
    if bars is None and sig:
        kb = (a, _frz(sig))
        if kb not in _BARS:
            _BARS[kb] = M.bars(FR[a], **sig)
        bars = _BARS[kb]
    kw = dict(sim, start=start or S0[a], slip=slip, delay=delay, block=block or [], **extra)
    if isinstance(delay, int) and delay > 0:
        kw["hg"] = HG[a]
    if bars is not None:
        kw["bars"] = bars
    r = M.Sim(FR[a], **kw).run()
    if key is not None:
        _RUNS[key] = r
    return r


# ------------------------------------------------------------------------------------------------ metriche (come w33_verifica)
def tl(r: dict) -> list[dict]:
    return list(r["trades"]) + ([dict(r["open"], pnl=r["open"]["pnl_close"], exit=None, reason="open")] if r["open"] else [])


def win(r: dict, s: str, e: str | None = None) -> dict:
    """Finestra della curva continua rinormalizzata a 10.000 $ alla chiusura del giorno prima di s. MAR = CAGR / |DD
    giornaliero|. La posizione aperta si chiude all'ultima chiusura con la commissione (radar.weekly.metrics)."""
    eq = r["equity"]
    prev = eq[eq.index < pd.Timestamp(s)]
    b0 = float(prev.iloc[-1]) if len(prev) else CAP
    x = eq[(eq.index >= pd.Timestamp(s)) & ((eq.index <= pd.Timestamp(e)) if e else True)] / b0 * CAP
    ends_last = x.index[-1] == eq.index[-1]
    adj = ((1 + r["open"]["pnl_close"]) / (1 + r["open"]["pnl"])) if (ends_last and r["open"]) else 1.0
    fin = float(x.iloc[-1]) * adj
    xs = pd.concat([pd.Series([CAP]), x.reset_index(drop=True)])
    dd = float((xs / xs.cummax() - 1).min())
    yrs = (x.index[-1] - x.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (fin / CAP) ** (1 / yrs) - 1
    lo, hi = pd.Timestamp(s), (pd.Timestamp(e) if e else eq.index[-1])
    tr = [t for t in r["trades"] if lo <= pd.Timestamp(t["exit"]) <= hi]
    if ends_last and r["open"]:
        tr.append(dict(r["open"], pnl=r["open"]["pnl_close"]))
    pn = np.array([t["pnl"] for t in tr]) if tr else np.zeros(0)
    return dict(fin=round(fin), ret=round(100 * (fin / CAP - 1), 1), cagr=round(100 * cagr, 2), dd=round(100 * dd, 1),
                mar=round(cagr / abs(dd), 3) if dd < 0 else float("inf"), n=len(pn),
                wr=round(100 * float((pn > 0).mean()), 1) if len(pn) else None)


def bh(f: pd.DataFrame, s: str) -> dict:
    x = f[f.index >= pd.Timestamp(s)]
    eq = x["close"] / (x["open"].iloc[0] * (1 + W.SLIP) * (1 + W.FEE_SPOT)) * CAP
    xs = pd.concat([pd.Series([CAP]), eq.reset_index(drop=True)])
    dd = float((xs / xs.cummax() - 1).min())
    yrs = (eq.index[-1] - eq.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (float(eq.iloc[-1]) / CAP) ** (1 / yrs) - 1
    return dict(fin=round(float(eq.iloc[-1])), ret=round(100 * (float(eq.iloc[-1]) / CAP - 1), 1), cagr=round(100 * cagr, 2),
                dd=round(100 * dd, 1), mar=round(cagr / abs(dd), 3), n=1, wr=None)


def fmt(m: dict) -> str:
    return (f"{m['fin']:>9,} $ · {m['ret']:+8.1f}% · CAGR {m['cagr']:6.2f}% · DD {m['dd']:6.1f}% · MAR {m['mar']:.3f} · "
            f"trade {m['n']} · WR {m['wr']}%").replace(",", ".")


def interp(grid: list[dict], dd: float) -> dict | None:
    g = sorted(grid, key=lambda x: abs(x["dd"]))
    t = abs(dd)
    for a, b in zip(g, g[1:]):
        if abs(a["dd"]) <= t <= abs(b["dd"]):
            w_ = 0.0 if abs(b["dd"]) == abs(a["dd"]) else (t - abs(a["dd"])) / (abs(b["dd"]) - abs(a["dd"]))
            return {k: a[k] + w_ * (b[k] - a[k]) for k in ("R", "cagr", "fin")}
    return None


WIN = {"2018–20": ("2018-01-01", "2020-12-31"), "2021–23": ("2021-01-01", "2023-12-31"), "2024+": ("2024-01-01", None)}
DELAYS, SLIPS = (0, 4, 8, 12, 24), (0.001, 0.003, 0.005)
RG = [0.10, 0.125, 0.15, 0.175, 0.20, 0.225, 0.25]
ROWS, FIN, CAMBI, VIC, GRI, VERD, PLAC = [], [], [], [], [], [], {}


def row(sez: str, nome: str, m: dict, **extra) -> None:
    ROWS.append(dict(sezione=sez, variante=nome, **m, **extra))


def stato(mv: dict, m0: dict) -> str:
    """C1: confronto di una finestra (PREREG sez. 6)."""
    dm, ddd = mv["mar"] - m0["mar"], mv["dd"] - m0["dd"]            # ddd > 0: DD meno profondo
    if dm >= 0.02 or (ddd >= 1.0 and mv["fin"] >= 0.97 * m0["fin"]):
        return "migliora"
    if dm <= -0.02 or ddd <= -1.0:
        return "peggiora"
    return "uguale"


def tkey(t: dict) -> tuple:
    return (t["signal"], t["entry"], t.get("exit"), t.get("reason"), t["side"])


def cambi(r0: dict, rv: dict) -> list[dict]:
    """C7: trade di W3.2 senza un trade identico nella variante + trade della variante con un segnale che W3.2 non ha."""
    a, b = tl(r0), tl(rv)
    kb, sb, sa = {tkey(t): t for t in b}, {t["signal"]: t for t in b}, {t["signal"] for t in a}
    f = lambda t, p: {f"{p}_ingresso": t["entry"], f"{p}_uscita": t.get("exit"), f"{p}_motivo": t.get("reason"),  # noqa: E731
                      f"{p}_expo": t["expo"], f"{p}_pnl": round(100 * t["pnl"], 2)}
    rows = []
    for t in a:
        m = kb.get(tkey(t))
        if m is not None and abs(m["pnl"] - t["pnl"]) < 1e-9:
            continue
        v = sb.get(t["signal"])
        rows.append(dict(tipo="cambiato" if v else "sparito", segnale=t["signal"], lato=t["side"], **f(t, "w32"),
                         **(f(v, "var") if v else {})))
    iv = [(pd.Timestamp(t["entry"]), pd.Timestamp(t.get("exit") or "2100-01-01")) for t in a
          if any(x["segnale"] == t["signal"] for x in rows)]
    for t in b:
        if t["signal"] not in sa:
            lo, hi = pd.Timestamp(t["entry"]), pd.Timestamp(t.get("exit") or "2100-01-01")
            sost = any(lo <= y and x <= hi for x, y in iv)      # si sovrappone a un trade di W3.2 già contato: non si riconta
            rows.append(dict(tipo="sostituto" if sost else "nuovo", segnale=t["signal"], lato=t["side"], **f(t, "var")))
    return rows


def conta(rows: list[dict]) -> int:
    return sum(x["tipo"] != "sostituto" for x in rows)


def episodio_top(r0: dict, rv: dict, last: str) -> tuple | None:
    """C2: episodio (unione degli intervalli segnale→uscita dei trade di W3.2 e della variante che si sovrappongono) in cui
    la variante guadagna di più su W3.2 (Δ log equity)."""
    iv = sorted((pd.Timestamp(t["signal"]), pd.Timestamp(t.get("exit") or last)) for t in tl(r0) + tl(rv))
    if not iv:
        return None
    mer = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= mer[-1][1]:
            mer[-1][1] = max(mer[-1][1], b)
        else:
            mer.append([a, b])
    d = np.log(rv["equity"]) - np.log(r0["equity"])
    best, bd = None, 0.0
    for a, b in mer:
        pre = d[d.index <= a]
        x = float(d[d.index <= b].iloc[-1]) - (float(pre.iloc[-1]) if len(pre) else 0.0)
        if x > bd + 1e-12:
            best, bd = (str(a.date()), str(b.date())), x
    return (best, bd) if best else None


# ------------------------------------------------------------------------------------------------ 1. riferimento
say("\n## 1. W3.2 di riferimento e buy & hold (10.000 $, costi inclusi)")
for a in FR:
    for lab, st in ((f"da {S0[a]}", S0[a]), ("dal 2021-01-01", "2021-01-01")):
        m = win(run(a, start=st), st)
        say(f"- {a} W3.2 {lab}: {fmt(m)}")
        row("riferimento", f"{a} W3.2 {lab}", m)
        m = bh(FR[a], st)
        say(f"- {a} buy & hold {lab}: {fmt(m)}")
        row("riferimento", f"{a} B&H {lab}", m)
r0b = run("BTC")
for k, (s, e) in WIN.items():
    say(f"- BTC W3.2 finestra {k}: {fmt(win(r0b, s, e))}")
say("- BTC W3.2 per ritardo (slippage 0,1%): " + " | ".join(
    f"{d} h {win(run('BTC', delay=d), S0['BTC'])['fin']:,} $ MAR {win(run('BTC', delay=d), S0['BTC'])['mar']:.2f}".replace(",", ".")
    for d in DELAYS))
save()

# ------------------------------------------------------------------------------------------------ 2. riproduzione H2a
say("\n## 2. Riproduzione del numero dichiarato dalla revisione esterna (H2a: soglie dimezzate, BTC dal 2018)")
HALF = dict(sig=dict(fund=(W.FUND_HOT / 2, W.FUND_COLD / 2)))
m = win(run("BTC", HALF), S0["BTC"])
rip = abs(m["fin"] / 299641 - 1) <= 0.03 and abs(m["mar"] - 1.38) <= 0.05
say(f"- soglie dimezzate: {fmt(m)} · dichiarato 299.641 $ / MAR 1,38 → {'riprodotto' if rip else 'NON riprodotto'}")
DBL = dict(sig=dict(fund=(W.FUND_HOT * 2, W.FUND_COLD * 2)))
m2 = win(run("BTC", DBL), S0["BTC"])
bt = max(tl(r0b), key=lambda t: t["pnl"])
m2b = win(run("BTC", DBL, block=[(bt["signal"], bt.get("exit") or LAST["BTC"])]), S0["BTC"])
say(f"- soglie raddoppiate (informativo): {fmt(m2)}; senza il trade migliore di W3.2: {fmt(m2b)} · dichiarato "
    f"\"senza-migliore 82.421 $\" (definizione non nota)")
VERD.append(dict(ipotesi="H2", variante="riproduzione", criterio="numero dichiarato (±3% capitale, ±0,05 MAR)",
                 esito="riprodotto" if rip else "NON riprodotto"))
save()

# ------------------------------------------------------------------------------------------------ 3. varianti (PREREG sez. 5)
H, C = W.FUND_HOT, W.FUND_COLD
VAR = {
    "H1": dict(nome="isteresi sul flusso h 0,2", cfg=dict(sig=dict(h_in=0.2, h_out=0.2)), delay=0,
               vicini={"h 0,1": dict(sig=dict(h_in=0.1, h_out=0.1)), "h 0,3": dict(sig=dict(h_in=0.3, h_out=0.3))},
               info={"solo ingresso h 0,2": dict(sig=dict(h_in=0.2)), "solo uscita h 0,2": dict(sig=dict(h_out=0.2))}),
    "H2a": dict(nome="soglie di distribuzione dimezzate", cfg=HALF, delay=0,
                vicini={"×0,4": dict(sig=dict(fund=(H * 0.4, C * 0.4))), "×0,6": dict(sig=dict(fund=(H * 0.6, C * 0.6)))},
                info={"×0,25": dict(sig=dict(fund=(H * 0.25, C * 0.25))), "×0,75": dict(sig=dict(fund=(H * 0.75, C * 0.75))),
                      "×2": DBL}),
    "H2b": dict(nome="distribuzione su funding_z ±2", cfg=dict(sig=dict(fund_z=2.0)), delay=0,
                vicini={"z 1,5": dict(sig=dict(fund_z=1.5)), "z 2,5": dict(sig=dict(fund_z=2.5))}, info={}),
    "H3a": dict(nome="trailing con ATRw della miglior chiusura", cfg=dict(sim=dict(trail_mode="best")), delay=0,
                vicini={"k 2,0": dict(sim=dict(trail_mode="best", trail_k=2.0)), "k 3,0": dict(sim=dict(trail_mode="best", trail_k=3.0))},
                info={"W3.2 con k 2,0": dict(sim=dict(trail_k=2.0)), "W3.2 con k 3,0": dict(sim=dict(trail_k=3.0))}),
    "H3b": dict(nome="trailing con ATRw dell'ingresso", cfg=dict(sim=dict(trail_mode="entry")), delay=0,
                vicini={"k 2,0": dict(sim=dict(trail_mode="entry", trail_k=2.0)), "k 3,0": dict(sim=dict(trail_mode="entry", trail_k=3.0))},
                info={}),
    "H4a": dict(nome="salta l'ingresso oltre 0,5 ATRw dal segnale (ritardo 8 h)", cfg=dict(sim=dict(skip_k=0.5)), delay=8,
                vicini={"0,25 ATRw": dict(sim=dict(skip_k=0.25)), "1,0 ATRw": dict(sim=dict(skip_k=1.0))},
                info={"0,5 ATRw solo a sfavore": dict(sim=dict(skip_k=0.5, skip_dir="adverse"))}),
    "H4b": dict(nome="stop iniziale dal prezzo eseguito (ritardo 8 h)", cfg=dict(sim=dict(anchor="stop")), delay=8,
                vicini={}, info={"anche esposizione sul prezzo eseguito": dict(sim=dict(anchor="stop+expo"))}),
    "H5": dict(nome="rischio dimezzato dopo 2 stop consecutivi", cfg=dict(sim=dict(cut=(2, 0.5))), delay=0,
               vicini={"dopo 1 stop": dict(sim=dict(cut=(1, 0.5))), "dopo 3 stop": dict(sim=dict(cut=(3, 0.5)))}, info={}),
}
IPO = {"H1": "H1", "H2a": "H2", "H2b": "H2", "H3a": "H3", "H3b": "H3", "H4a": "H4", "H4b": "H4", "H5": "H5"}
FB = FR["BTC"]
LF = W.live_flow(FB)
F7 = FB["funding"].fillna(0).rolling(7).mean().where(FB["funding"].notna().cummax())      # come W3.2, NaN prima del primo funding
FZ = FB["funding_z"]


def giro(rng, s: pd.Series) -> pd.Series:
    n = int(s.notna().sum())
    return M.settimanale(M.ruota(s, int(rng.integers(90, max(91, n - 90)))))


def placebo(v: str, rng, rv: dict, rb: dict):
    """Una ripetizione del placebo della variante v (BTC dal 2018, ritardo primario); None se non costruibile."""
    if v == "H1":
        return run("BTC", bars=M.bars(FB, h_in=0.2, h_out=0.2, mag=giro(rng, LF)))
    if v == "H2a":
        return run("BTC", bars=M.bars(FB, fund=(H / 2, C / 2), fund_alt=giro(rng, F7)))
    if v == "H2b":
        return run("BTC", bars=M.bars(FB, fund_z=2.0, fund_alt=giro(rng, FZ)))
    if v == "H4a":
        sigs = [t["signal"] for t in tl(rb)]
        n = min(len(rv["skips"]), len(sigs))
        if n == 0:
            return None
        return run("BTC", delay=8, skip_signals=set(rng.choice(sigs, n, replace=False).tolist()))
    if v == "H5":
        n = rv["n_half"]
        if n == 0:
            return None
        return run("BTC", half_idx=set(int(x) for x in rng.choice(rb["n_ent"], n, replace=False)))
    return None


RES = {}
for iv, (v, sp) in enumerate(VAR.items()):
    cfg, D = sp["cfg"], sp["delay"]
    say(f"\n## 3.{iv + 1} {v} · {sp['nome']}" + (f" · confronto con W3.2 allo stesso ritardo di {D} h" if D else ""))
    c = {}
    # tabella: BTC dal 2018 e dal 2021, ETH da inizio dati e dal 2021
    met = {}
    for a in FR:
        for lab, st in (("lungo", S0[a]), ("2021", "2021-01-01")):
            m0, mv = win(run(a, start=st, delay=D), st), win(run(a, cfg, start=st, delay=D), st)
            met[(a, lab)] = (m0, mv)
            say(f"- {a} da {st}: W3.2 {fmt(m0)}\n  {' ' * (len(a) + 15)}{v:>5} {fmt(mv)}")
            row(v, f"{a} da {st} W3.2 (ritardo {D} h)", m0)
            row(v, f"{a} da {st} {v}", mv)
    rb, rv = run("BTC", delay=D), run("BTC", cfg, delay=D)
    m0, mv = met[("BTC", "lungo")]
    # C7 trade che cambiano
    ch = cambi(rb, rv)
    che = cambi(run("ETH", delay=D), run("ETH", cfg, delay=D))
    for x in ch:
        CAMBI.append(dict(variante=v, asset="BTC", **x))
    for x in che:
        CAMBI.append(dict(variante=v, asset="ETH", **x))
    say(f"- C7 trade che cambiano: BTC {conta(ch)}, ETH {conta(che)}" + (f" · ingressi saltati BTC {len(rv['skips'])}" if rv["skips"] else "")
        + (f" · ingressi a rischio dimezzato BTC {rv['n_half']}" if rv["n_half"] else ""))
    for x in ch:
        d0 = f"{x['w32_ingresso']}→{x['w32_uscita']} {x['w32_motivo']} {x['w32_pnl']}%" if "w32_ingresso" in x else "—"
        d1 = f"{x['var_ingresso']}→{x['var_uscita']} {x['var_motivo']} {x['var_pnl']}%" if "var_ingresso" in x else "—"
        say(f"  BTC {x['tipo']} {x['lato']} segnale {x['segnale']}: W3.2 {d0} | {v} {d1}")
    for x in rv["skips"]:
        say(f"  BTC ingresso saltato: segnale {x['signal']} {x['side']}, distanza {x['gap_atr']:+.2f} ATRw")
    n_ch = conta(ch)
    # C1 finestre
    st1 = []
    for k, (s, e) in WIN.items():
        a0, a1 = win(rb, s, e), win(rv, s, e)
        st1.append(stato(a1, a0))
        FIN.append(dict(variante=v, finestra=k, esito=st1[-1], **{f"w32_{q}": a0[q] for q in a0}, **{f"var_{q}": a1[q] for q in a1}))
        say(f"- C1 {k}: W3.2 MAR {a0['mar']:.3f} DD {a0['dd']}% {a0['fin']:,} $ · {v} MAR {a1['mar']:.3f} DD {a1['dd']}% "
            f"{a1['fin']:,} $ → {st1[-1]}".replace(",", "."))
    c["C1"] = st1.count("migliora") >= 2 and st1.count("peggiora") == 0
    # C2 senza il trade migliore di W3.2 e senza l'episodio che contribuisce di più alla variante
    best = max(tl(rb), key=lambda t: t["pnl"])
    blocks = [("trade migliore di W3.2", (best["signal"], best.get("exit") or LAST["BTC"]))]
    top = episodio_top(rb, rv, LAST["BTC"])
    if top:
        blocks.append((f"episodio più favorevole alla variante (Δlog {top[1]:+.3f})", top[0]))
    ok2 = []
    for lab, blk in blocks:
        a0, a1 = win(run("BTC", delay=D, block=[blk]), S0["BTC"]), win(run("BTC", cfg, delay=D, block=[blk]), S0["BTC"])
        ok2.append(a1["mar"] >= a0["mar"])
        say(f"- C2 senza {lab} [{blk[0]} → {blk[1]}]: W3.2 MAR {a0['mar']:.3f} DD {a0['dd']}% · {v} MAR {a1['mar']:.3f} "
            f"DD {a1['dd']}% → {'ok' if ok2[-1] else 'NO'}")
    c["C2"] = all(ok2) and top is not None
    # C3 vicini
    if sp["vicini"]:
        nb = {}
        for lab, cf in sp["vicini"].items():
            nb[lab] = win(run("BTC", cf, delay=D), S0["BTC"])
            VIC.append(dict(variante=v, vicino=lab, tipo="vicino", **nb[lab]))
            say(f"- C3 vicino {lab}: {fmt(nb[lab])}")
        med = float(np.median([x["mar"] for x in nb.values()]))
        c["C3"] = all(x["mar"] >= m0["mar"] for x in nb.values()) and (mv["mar"] - med) <= 0.10
        say(f"- C3: MAR W3.2 {m0['mar']:.3f}, {v} {mv['mar']:.3f}, mediana dei vicini {med:.3f}")
    else:
        say("- C3: nessun parametro, non applicabile")
    for lab, cf in sp["info"].items():
        x = win(run("BTC", cf, delay=D), S0["BTC"])
        VIC.append(dict(variante=v, vicino=lab, tipo="informativo", **x))
        say(f"- (informativo) {lab}: {fmt(x)}")
    # C4 griglia ritardi × slippage
    ok4 = []
    for d_ in DELAYS:
        for sl in SLIPS:
            a0, a1 = win(run("BTC", delay=d_, slip=sl), S0["BTC"]), win(run("BTC", cfg, delay=d_, slip=sl), S0["BTC"])
            inerte = v in ("H4a", "H4b") and d_ == 0
            ok = (a1["mar"] >= a0["mar"]) if inerte else (a1["mar"] > a0["mar"])
            ok4.append(ok)
            GRI.append(dict(variante=v, ritardo=d_, slippage=sl, w32_fin=a0["fin"], w32_dd=a0["dd"], w32_mar=a0["mar"],
                            var_fin=a1["fin"], var_dd=a1["dd"], var_mar=a1["mar"], ok=ok))
    say(f"- C4 griglia ritardi 0/4/8/12/24 h × slippage 0,1/0,3/0,5%: {v} batte W3.2 in {sum(ok4)}/{len(ok4)} celle")
    say("  " + " | ".join(f"{g['ritardo']}h/{100 * g['slippage']:.1f}% {g['w32_mar']:.2f}→{g['var_mar']:.2f}"
                          for g in GRI[-len(ok4):]))
    c["C4"] = all(ok4)
    # C5 ETH
    e0, e1 = met[("ETH", "lungo")]
    c["C5"] = e1["mar"] >= e0["mar"] - 0.02 and e1["dd"] >= e0["dd"] - 1.0
    say(f"- C5 ETH da inizio dati: MAR {e0['mar']:.3f} → {e1['mar']:.3f}, DD {e0['dd']}% → {e1['dd']}% → {'ok' if c['C5'] else 'NO'}")
    # C8 confronto a pari drawdown (solo se il DD migliora di almeno 1 punto)
    if mv["dd"] - m0["dd"] >= 1.0:
        grid = []
        for rr in RG:
            x = win(run("BTC", dict(sim=dict(R=(rr, rr))), delay=D), S0["BTC"])
            grid.append(dict(R=rr, dd=x["dd"], cagr=x["cagr"], fin=x["fin"]))
        ii = interp(grid, mv["dd"])
        c["C8"] = bool(ii) and mv["cagr"] > ii["cagr"]
        say(f"- C8 W3.2 con rischio uniforme a pari DD {mv['dd']}%: " +
            (f"R {100 * ii['R']:.1f}% → CAGR {ii['cagr']:.2f}% ({v}: {mv['cagr']:.2f}%)" if ii else "fuori griglia") +
            f" → {'ok' if c['C8'] else 'NO'}")
    else:
        say("- C8: DD non migliorato di almeno 1 punto, non applicabile")
    # C6 placebo
    p = None
    rng = np.random.default_rng(SEED + iv)
    if n_ch > 0 and placebo(v, np.random.default_rng(0), rv, rb) is not None:
        pm = [win(placebo(v, rng, rv, rb), S0["BTC"])["mar"] for _ in range(NPL)]
        PLAC[v] = pm
        p = (1 + sum(x >= mv["mar"] for x in pm)) / (NPL + 1)
        say(f"- C6 placebo ({NPL}): MAR mediano {np.median(pm):.3f}, 5°–95° {np.percentile(pm, 5):.3f}–{np.percentile(pm, 95):.3f}, "
            f"p grezzo {p:.4f}")
    else:
        say("- C6 placebo: non costruibile" + (" (variante identica a W3.2)" if n_ch == 0 else ""))
    RES[v] = dict(c=c, p=p, n=n_ch, n_eth=conta(che), m0=m0, mv=mv)
    save()

# ------------------------------------------------------------------------------------------------ 4. H6 eccesso short fuori campione
say("\n## 4. H6 · eccesso short (A1,5 | B3, 50% all'apertura successiva) su Bitstamp BTC/USD fino al 31/12/2017")
XS = dict(q=0.5, a=1.5, b=3.0)
ST6 = str(F6.index[0].date())
H6 = {}
ev_rows = []
for mode, lab in (("noflow", "P · W3.2 senza flusso (primario)"), ("S", "S · ogni chiusura sotto EMA21w (test diverso, informativo)")):
    w6 = M.bars(F6, mode=mode)
    r0 = M.Sim(F6, bars=w6, start=ST6).run()
    rx = M.Sim(F6, bars=w6, start=ST6, xs=XS).run()
    g0 = {t["signal"]: t for t in r0["trades"]}
    sh = [t for t in rx["trades"] if t["side"] == "short"]
    evs = []
    for t in sh:
        b = g0[t["signal"]]
        d = float(np.log1p(t["pnl"]) - np.log1p(b["pnl"]))
        ev_rows.append(dict(test=mode, ingresso=t["entry"], uscita=t["exit"], motivo=t["reason"], evento=t["part_day"],
                            prezzo_evento=t["part_px"], uscita_px=t["exit_px"], pnl_w32=round(100 * b["pnl"], 2), dlog=d))
        if t["part_done"]:
            evs.append((t, d))
    n_open = int(bool(rx["open"]))
    say(f"\n### {lab}: {len(sh)} short chiusi ({sum(t['side'] == 'long' for t in rx['trades'])} long), {len(evs)} con evento; "
        f"posizione aperta a fine campione {n_open} (esclusa)")
    for t, d in evs:
        say(f"  short {t['entry']} → {t['exit']} ({t['reason']}): evento eseguito {t['part_day']} a {t['part_px']}; uscita "
            f"{t['exit_px']}; Δlog {d:+.4f}")
    dl = np.array([d for _, d in evs])
    days = sorted(pd.Timestamp(t["part_day"]) for t, _ in evs)
    epi = sum(1 for j, x in enumerate(days) if j == 0 or (x - days[j - 1]).days > 30)
    p6 = None
    if len(evs):
        rng = np.random.default_rng(SEED + 100 + (mode == "S"))
        pl = []
        for _ in range(NPL):
            fd = {t["signal"]: int(rng.integers(t["i0"] + 1, max(t["i0"] + 2, t["i1"]))) for t, _ in evs}
            rp = M.Sim(F6, bars=w6, start=ST6, forced_day=fd, forced_q=0.5).run()
            gp = {t["signal"]: t for t in rp["trades"]}
            pl.append(float(np.mean([np.log1p(gp[s]["pnl"]) - np.log1p(g0[s]["pnl"]) for s in fd])))
        PLAC[f"H6_{mode}"] = pl
        p6 = (1 + sum(x >= dl.mean() for x in pl)) / (NPL + 1)
        say(f"- eventi chiusi {len(evs)} · episodi distinti (> 30 giorni) {epi} · Δlog > 0 in {int((dl > 0).sum())}/{len(dl)} · "
            f"media {dl.mean():+.4f} · mediana {np.median(dl):+.4f}")
        say(f"- placebo vendita in un giorno casuale del trade ({NPL}): media mediana {np.median(pl):+.4f}, p grezzo {p6:.4f}")
    for dn, dd_ in (("solo A1,5", dict(q=0.5, a=1.5, b=None)), ("solo B3", dict(q=0.5, a=None, b=3.0))):
        ry = M.Sim(F6, bars=w6, start=ST6, xs=dd_).run()
        dd2 = [float(np.log1p(t["pnl"]) - np.log1p(g0[t["signal"]]["pnl"])) for t in ry["trades"] if t["side"] == "short" and t["part_done"]]
        say(f"- (informativo) {dn}: {len(dd2)} eventi, positivi {sum(x > 0 for x in dd2)}, media "
            f"{(np.mean(dd2) if dd2 else float('nan')):+.4f}")
    m0, mx = win(r0, ST6), win(rx, ST6)
    say(f"- (informativo) curva intera {ST6} → 2017: senza evento {fmt(m0)}\n  {' ' * 46}con evento   {fmt(mx)}")
    H6[mode] = dict(n=len(evs), epi=epi, pos=float((dl > 0).mean()) if len(dl) else None,
                    mean=float(dl.mean()) if len(dl) else None, p=p6)
pd.DataFrame(ev_rows).to_csv(OUTD / "h6_eventi.csv", index=False)
say("\n### In campione (già noto dalla lezione 141, solo per la tabella comparativa)")
XCFG = dict(sim=dict(xs=XS))
for a in FR:
    for st in (S0[a], "2021-01-01"):
        m = win(run(a, XCFG, start=st), st)
        say(f"- {a} da {st} W3.2 + eccesso short: {fmt(m)}")
        row("H6 in campione", f"{a} da {st} W3.2 + eccesso short", m)
save()

# ------------------------------------------------------------------------------------------------ 5. Holm e verdetti
say("\n## 5. Correzione di Holm (m = 6) e verdetti")
praw = {}
for h in ("H1", "H2", "H3", "H4", "H5"):
    sub = [v for v in VAR if IPO[v] == h]
    ps = [RES[v]["p"] for v in sub if RES[v]["p"] is not None]
    praw[h] = min(1.0, len(sub) * min(ps)) if ps else 1.0              # Bonferroni fra le sotto-varianti dell'ipotesi
praw["H6"] = H6["noflow"]["p"] if H6["noflow"]["p"] is not None else 1.0
order = sorted(praw, key=praw.get)
padj, run_max = {}, 0.0
for j, h in enumerate(order):
    run_max = max(run_max, min(1.0, (6 - j) * praw[h]))
    padj[h] = run_max
for h in ("H1", "H2", "H3", "H4", "H5", "H6"):
    say(f"- {h}: p dell'ipotesi {praw[h]:.4f} → Holm {padj[h]:.4f}")
for v, x in RES.items():
    c = dict(x["c"])
    if x["p"] is not None:
        c["C6"] = x["p"] <= 0.05 and padj[IPO[v]] <= 0.05
    falliti = [k for k, ok in sorted(c.items()) if not ok]
    if x["n"] == 0:
        es = "INERTE (identica a W3.2 su BTC)"
    elif falliti:
        es = "RESPINTA (non passa: " + ", ".join(falliti) + ")"
    elif x["n"] < 6:
        es = f"IPOTESI (criteri superati ma solo {x['n']} trade cambiano: < 6)"
    else:
        es = "PASSA" + ("" if x["p"] is not None else " (senza placebo: non costruibile)")
    det = " · ".join(f"{k} {'sì' if ok else 'NO'}" for k, ok in sorted(c.items()))
    say(f"- {v} {VAR[v]['nome']}: {es} · {det} · trade che cambiano BTC {x['n']}, ETH {x['n_eth']}"
        + (f" · p grezzo {x['p']:.4f}" if x["p"] is not None else ""))
    VERD.append(dict(ipotesi=IPO[v], variante=v, criterio=det, esito=es, n_cambiati=x["n"], p_grezzo=x["p"],
                     p_holm=padj[IPO[v]], mar_w32=x["m0"]["mar"], mar_var=x["mv"]["mar"]))
x = H6["noflow"]
if x["n"] < 6 or x["epi"] < 6:
    es = f"CAMPIONE INSUFFICIENTE ({x['n']} eventi chiusi, {x['epi']} episodi: < 6): resta ipotesi"
elif x["pos"] >= 2 / 3 and x["mean"] > 0 and x["p"] <= 0.05 and padj["H6"] <= 0.05:
    es = "CONFERMATA fuori campione (su segnali W3.2 senza flusso)"
else:
    es = "NON CONFERMATA fuori campione"
say(f"- H6 eccesso short (primario P): {es} · eventi {x['n']}, episodi {x['epi']}, positivi {x['pos']}, media {x['mean']}, "
    f"p grezzo {x['p']}, Holm {padj['H6']:.4f}")
y = H6["S"]
say(f"- H6 test S (informativo, non decide): eventi {y['n']}, episodi {y['epi']}, positivi {y['pos']}, media {y['mean']}, p grezzo {y['p']}")
VERD.append(dict(ipotesi="H6", variante="H6 P", criterio="≥ 6 eventi chiusi e ≥ 6 episodi, Δlog > 0 in ≥ 2/3, media > 0, p ≤ 0,05 (Holm)",
                 esito=es, n_cambiati=x["n"], p_grezzo=x["p"], p_holm=padj["H6"]))
pd.DataFrame(VERD).to_csv(OUTD / "verdetti.csv", index=False)
pd.DataFrame(ROWS).to_csv(OUTD / "tabella.csv", index=False)
pd.DataFrame(FIN).to_csv(OUTD / "finestre.csv", index=False)
pd.DataFrame(CAMBI).to_csv(OUTD / "trade_cambiati.csv", index=False)
pd.DataFrame(VIC).to_csv(OUTD / "vicini.csv", index=False)
pd.DataFrame(GRI).to_csv(OUTD / "griglia.csv", index=False)
pd.DataFrame({k: pd.Series(v) for k, v in PLAC.items()}).to_csv(OUTD / "placebo.csv", index=False)
save()
