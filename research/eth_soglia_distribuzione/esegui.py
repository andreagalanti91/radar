"""eth_soglia_distribuzione · diagnosi di rischio della soglia long di distribuzione (FUND_HOT) di W3.2 (PREREG.md).

Nessuna variante da adottare: si misura quanto il risultato di ETH (e di BTC, confronto) dipende dal moltiplicatore m della
soglia long FUND_HOT (soglia short FUND_COLD fissa) e perché.

Ordine fisso: 0) controllo d'identità (m = 1,0 col ricalcolo dei segnali == radar.weekly.simulate; se fallisce: exit 1);
1) M1 curva m = 0,50…2,00 (passo 0,05) per BTC ed ETH, + buy & hold; 2) M2 trade che cambiano (a ogni passo e contro m = 1,0)
e soglie critiche; 3) M3 la stessa curva per finestre 2019–20 / 2021–23 / 2024+ e con ritardi 0 / 8 / 24 h; 4) M4 distribuzione
del funding medio 7 giorni rispetto alla soglia; 5) M5 indice di fragilità.

Motore: research/margini_w32/motore.py (estende research/w33_verifica/motore.py, identità con radar.weekly.simulate già
verificata), segnali con bars(fund=(FUND_HOT·m, FUND_COLD)). Dati: research/w33_verifica/dati (congelati al 07/12/2026).
Output in research/eth_soglia_distribuzione/: risultati.txt, curva.csv, finestre.csv, trade_cambiati.csv, plateau.csv,
soglie_critiche.csv, funding.csv, fragilita.csv.
Uso: python3 research/eth_soglia_distribuzione/esegui.py
Prova su dati sintetici: python3 research/margini_w32/identita.py --sintetici DIR
                         ES_DATI=DIR ES_OUT=DIR/out python3 research/eth_soglia_distribuzione/esegui.py
"""
from __future__ import annotations

import importlib.util
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
QUI = Path(__file__).resolve().parent
RES = QUI.parent
_spec = importlib.util.spec_from_file_location("motore_mw", RES / "margini_w32" / "motore.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
W = M.W

DATI = Path(os.environ.get("ES_DATI", RES / "w33_verifica" / "dati"))
OUTD = Path(os.environ.get("ES_OUT", QUI))
OUTD.mkdir(parents=True, exist_ok=True)
CAP = 10000.0
GRID = [round(0.50 + 0.05 * k, 2) for k in range(31)]                 # 0,50 … 2,00
NEAR = [m for m in GRID if 0.80 <= m <= 1.20 + 1e-9]                  # 9 punti dell'indice di fragilità
DELAYS = (0, 8, 24)
WIN = {"2019–20": ("2019-01-01", "2020-12-31"), "2021–23": ("2021-01-01", "2023-12-31"), "2024+": ("2024-01-01", None)}
MREP = (0.5, 0.75, 0.8, 0.9, 1.0, 1.1, 1.2, 1.25, 1.5, 2.0)          # soglie riportate in M4
KEYS = ("signal", "entry", "exit", "entry_px", "exit_px", "reason")
OUT: list[str] = []


def say(*a) -> None:
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


def save() -> None:
    (OUTD / "risultati.txt").write_text("\n".join(OUT) + "\n")


def rd(n: str) -> pd.DataFrame:
    x = pd.read_csv(DATI / f"{n}.csv.gz", index_col=0, parse_dates=True)
    return x[x["close"].notna()]


def rh(n: str) -> pd.DataFrame:
    x = pd.read_csv(DATI / f"{n}_1h.csv.gz", index_col=0)
    x.index = pd.to_datetime(x.index, format="mixed")
    return x


def same(a: dict, b: dict) -> list[str]:
    """Come research/margini_w32/identita.same."""
    err = []
    ta, tb = a["trades"], b["trades"]
    if len(ta) != len(tb):
        err.append(f"numero di trade diverso ({len(ta)} / {len(tb)})")
    for x, y in zip(ta, tb):
        for k in KEYS:
            if x[k] != y[k]:
                err.append(f"{x['entry']} {k} diverso")
        if abs(x["pnl"] - y["pnl"]) > 1e-9:
            err.append(f"{x['entry']} pnl diverso")
    ea, eb = a["equity"], b["equity"]
    if not ea.index.equals(eb.index) or float((ea - eb).abs().max()) >= 0.005:
        err.append("equity diversa")
    oa, ob = a["open"], b["open"]
    if (oa is None) != (ob is None) or (oa and (oa["entry"] != ob["entry"] or abs(oa["pnl_close"] - ob["pnl_close"]) > 1e-9)):
        err.append("posizione aperta diversa")
    return err


# ------------------------------------------------------------------------------------------------ dati
FR = {"BTC": M.prep(rd("btc")), "ETH": M.prep(rd("eth"))}
HG = {a: M.hourly_grid(rh(a.lower()), FR[a].index) for a in FR}
S0 = {"BTC": "2018-01-01", "ETH": str(FR["ETH"].index[0].date())}
say("# eth_soglia_distribuzione · risultati (PREREG.md)")
say(f"Dati: {DATI} · BTC {FR['BTC'].index[0].date()} → {FR['BTC'].index[-1].date()}, "
    f"ETH {FR['ETH'].index[0].date()} → {FR['ETH'].index[-1].date()} · ore mancanti BTC {HG['BTC']['miss']}, ETH {HG['ETH']['miss']}")
say(f"FUND_HOT {W.FUND_HOT} · FUND_COLD {W.FUND_COLD} (fissa) · griglia m {GRID[0]}…{GRID[-1]} ({len(GRID)} punti)")

# ------------------------------------------------------------------------------------------------ 0. identità
say("\n## 0. Controllo d'identità (m = 1,0 con segnali ricalcolati contro radar.weekly.simulate)")
bad = 0
for a in FR:
    for st in (S0[a], "2021-01-01"):
        ref = W.simulate(FR[a], start=st)
        mine = M.Sim(FR[a], bars=M.bars(FR[a], fund=(W.FUND_HOT * 1.0, W.FUND_COLD)), start=st).run()
        e = same(ref, mine)
        say(f"- {a} da {st}: {'identico' if not e else 'DIVERSO: ' + '; '.join(e[:4])}")
        bad += bool(e)
if bad:
    say("CONTROLLO D'IDENTITÀ FALLITO: esecuzione fermata (PREREG sez. 3).")
    save()
    sys.exit(1)

# ------------------------------------------------------------------------------------------------ motore con cache
_B: dict = {}
_R: dict = {}


def barre(a: str, m: float) -> pd.DataFrame:
    if (a, m) not in _B:
        _B[(a, m)] = M.bars(FR[a], fund=(W.FUND_HOT * m, W.FUND_COLD))
    return _B[(a, m)]


def run(a: str, m: float, delay: int = 0, start: str | None = None) -> dict:
    k = (a, m, delay, start or S0[a])
    if k not in _R:
        kw = dict(bars=barre(a, m), start=start or S0[a], delay=delay)
        if delay:
            kw["hg"] = HG[a]
        _R[k] = M.Sim(FR[a], **kw).run()
    return _R[k]


def tl(r: dict) -> list[dict]:
    return list(r["trades"]) + ([dict(r["open"], pnl=r["open"]["pnl_close"], exit=None, reason="open")] if r["open"] else [])


def win(r: dict, s: str, e: str | None = None) -> dict:
    """Come research/margini_w32/esegui.win: finestra della curva continua rinormalizzata a 10.000 $; MAR = CAGR / |DD
    giornaliero|; posizione aperta chiusa all'ultima chiusura con la commissione. In più: date di picco e minimo del DD."""
    eq = r["equity"]
    prev = eq[eq.index < pd.Timestamp(s)]
    b0 = float(prev.iloc[-1]) if len(prev) else CAP
    x = eq[(eq.index >= pd.Timestamp(s)) & ((eq.index <= pd.Timestamp(e)) if e else True)] / b0 * CAP
    ends_last = x.index[-1] == eq.index[-1]
    adj = ((1 + r["open"]["pnl_close"]) / (1 + r["open"]["pnl"])) if (ends_last and r["open"]) else 1.0
    fin = float(x.iloc[-1]) * adj
    xs = pd.concat([pd.Series([CAP], index=[x.index[0] - pd.Timedelta(days=1)]), x])
    ddser = xs / xs.cummax() - 1
    dd = float(ddser.min())
    low = ddser.idxmin()
    peak = xs[:low].idxmax()
    yrs = (x.index[-1] - x.index[0] + pd.Timedelta(days=1)).days / 365.25
    cagr = (fin / CAP) ** (1 / yrs) - 1
    lo, hi = pd.Timestamp(s), (pd.Timestamp(e) if e else eq.index[-1])
    tr = [t for t in r["trades"] if lo <= pd.Timestamp(t["exit"]) <= hi]
    if ends_last and r["open"]:
        tr.append(dict(r["open"], pnl=r["open"]["pnl_close"]))
    pn = np.array([t["pnl"] for t in tr]) if tr else np.zeros(0)
    return dict(fin=round(fin), ret=round(100 * (fin / CAP - 1), 1), cagr=round(100 * cagr, 2), dd=round(100 * dd, 1),
                mar=round(cagr / abs(dd), 3) if dd < 0 else float("inf"), n=len(pn),
                wr=round(100 * float((pn > 0).mean()), 1) if len(pn) else None,
                n_dist=sum(t.get("reason") == "dist" and t["side"] == "long" for t in tr),
                dd_picco=str(peak.date()), dd_minimo=str(low.date()))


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
    return (f"{m['fin']:>9,} $ · {m['ret']:+8.1f}% · DD {m['dd']:6.1f}% · MAR {m['mar']:.3f} · trade {m['n']} · "
            f"WR {m['wr']}%").replace(",", ".")


def firma(r: dict) -> tuple:
    return tuple((t["signal"], t["entry"], t.get("exit"), t.get("reason"), round(float(t["pnl"]), 9)) for t in tl(r))


def tkey(t: dict) -> tuple:
    return (t["signal"], t["entry"], t.get("exit"), t.get("reason"), t["side"])


def cambi(r0: dict, rv: dict) -> list[dict]:
    """Come research/margini_w32/esegui.cambi: trade di r0 senza un gemello identico in rv (cambiato/sparito) + trade di rv
    con un segnale che r0 non ha (sostituto se si sovrappone a un trade di r0 già contato, altrimenti nuovo)."""
    a, b = tl(r0), tl(rv)
    kb, sb, sa = {tkey(t): t for t in b}, {t["signal"]: t for t in b}, {t["signal"] for t in a}
    f = lambda t, p: {f"{p}_ingresso": t["entry"], f"{p}_uscita": t.get("exit"), f"{p}_motivo": t.get("reason"),  # noqa: E731
                      f"{p}_pnl": round(100 * float(t["pnl"]), 2)}
    rows = []
    for t in a:
        m = kb.get(tkey(t))
        if m is not None and abs(m["pnl"] - t["pnl"]) < 1e-9:
            continue
        v = sb.get(t["signal"])
        rows.append(dict(tipo="cambiato" if v else "sparito", segnale=t["signal"], lato=t["side"], **f(t, "da"),
                         **(f(v, "a") if v else {})))
    iv = [(pd.Timestamp(t["entry"]), pd.Timestamp(t.get("exit") or "2100-01-01")) for t in a
          if any(x["segnale"] == t["signal"] for x in rows)]
    for t in b:
        if t["signal"] not in sa:
            lo, hi = pd.Timestamp(t["entry"]), pd.Timestamp(t.get("exit") or "2100-01-01")
            sost = any(lo <= y and x <= hi for x, y in iv)
            rows.append(dict(tipo="sostituto" if sost else "nuovo", segnale=t["signal"], lato=t["side"], **f(t, "a")))
    return rows


def conta(rows: list[dict]) -> int:
    return sum(x["tipo"] != "sostituto" for x in rows)


def it(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


# ------------------------------------------------------------------------------------------------ 1. M1 curva
say("\n## 1. M1 · curva per moltiplicatore della soglia long (ritardo 0; soglia short fissa)")
CURVA, FIN = [], []
for a in FR:
    for st, lab in ((S0[a], "intero"), ("2021-01-01", "dal 2021")):
        b = bh(FR[a], st)
        say(f"- {a} buy & hold {lab} (da {st}): {fmt(b)}")
        CURVA.append(dict(asset=a, periodo=lab, ritardo=0, m="B&H", **b))
for a in FR:
    for lab, st in (("intero", None), ("dal 2021", "2021-01-01")):
        say(f"\n### {a} · {lab} (da {st or S0[a]})")
        for m in GRID:
            x = win(run(a, m, 0, st), st or S0[a])
            CURVA.append(dict(asset=a, periodo=lab, ritardo=0, m=m, **x))
            say(f"- ×{it(m)}: {fmt(x)} · uscite dist long {x['n_dist']} · DD {x['dd_picco']}→{x['dd_minimo']}"
                + ("   ← W3.2" if m == 1.0 else ""))

# ------------------------------------------------------------------------------------------------ 2. M2 trade che cambiano
say("\n## 2. M2 · trade che cambiano (ritardo 0, periodo intero)")
CAMBI, PLAT = [], []
for a in FR:
    r1 = run(a, 1.0)
    say(f"\n### {a}")
    # plateau: moltiplicatori consecutivi con lo stesso elenco di trade
    cur = None
    for m in GRID:
        fz = firma(run(a, m))
        if cur is None or fz != cur["firma"]:
            cur = dict(firma=fz, da=m, a=m)
            PLAT.append(dict(asset=a, ritardo=0, **{k: v for k, v in cur.items()}))
        PLAT[-1]["a"] = m
    for p in [p for p in PLAT if p["asset"] == a]:
        x = win(run(a, p["da"]), S0[a])
        n1 = conta(cambi(r1, run(a, p["da"])))
        p.update(mar=x["mar"], dd=x["dd"], fin=x["fin"], trade_diversi_da_1=n1)
        say(f"- plateau ×{it(p['da'])}–×{it(p['a'])}: MAR {x['mar']:.3f} · DD {x['dd']}% · {x['fin']} $ · trade diversi da ×1,0: {n1}")
    for k in range(1, len(GRID)):
        m0, m = GRID[k - 1], GRID[k]
        rows = cambi(run(a, m0), run(a, m))
        if not rows:
            continue
        x0, x = win(run(a, m0), S0[a]), win(run(a, m), S0[a])
        say(f"- passo ×{it(m0)} → ×{it(m)}: {conta(rows)} trade · MAR {x0['mar']:.3f} → {x['mar']:.3f} · DD {x0['dd']} → {x['dd']}%")
        for rw in rows:
            CAMBI.append(dict(asset=a, confronto="passo", m_da=m0, m_a=m, **rw))
            say(f"    {rw['tipo']} {rw['lato']} segnale {rw['segnale']}: "
                + (f"{rw.get('da_ingresso')}→{rw.get('da_uscita')} {rw.get('da_motivo')} {rw.get('da_pnl')}%" if 'da_pnl' in rw else "–")
                + " ⇒ "
                + (f"{rw.get('a_ingresso')}→{rw.get('a_uscita')} {rw.get('a_motivo')} {rw.get('a_pnl')}%" if 'a_pnl' in rw else "–"))
    for m in GRID:
        if m == 1.0:
            continue
        for rw in cambi(r1, run(a, m)):
            CAMBI.append(dict(asset=a, confronto="contro ×1,0", m_da=1.0, m_a=m, **rw))
    for lo, hi in ((0.80, 1.20), (0.75, 1.50), (0.50, 2.00)):
        sig = {rw["segnale"] for rw in CAMBI if rw["asset"] == a and rw["confronto"] == "contro ×1,0"
               and lo - 1e-9 <= rw["m_a"] <= hi + 1e-9 and rw["tipo"] != "sostituto"}
        say(f"- trade di W3.2 (o nuovi) che cambiano per qualche m in [{it(lo)}, {it(hi)}]: {len(sig)} · {sorted(sig)}")

# soglie critiche sul percorso di W3.2 (m = 1,0)
say("\n### Soglie critiche (percorso di W3.2 a ×1,0): rapporto c = fund7 / FUND_HOT nelle domeniche in long con flusso < 0")
say("  c_giu = max c nelle domeniche PRIMA dell'uscita: abbassando m sotto c_giu il long esce prima per distribuzione;")
say("  c_su = c della domenica d'uscita (solo uscite 'dist'): alzando m a c_su o oltre il long non esce più lì.")
CRIT = []


def valido(a: str) -> pd.Series:
    """Domeniche con 7 giorni di funding reale (prima del funding la regola vede zeri: la soglia non può scattare)."""
    v = FR[a]["funding"].notna().rolling(7).sum() == 7
    return v.resample("W-SUN").last().fillna(False).astype(bool)


for a in FR:
    r1, w = run(a, 1.0), barre(a, 1.0)
    vw = valido(a).reindex(w.index).fillna(False).astype(bool)
    for t in tl(r1):
        if t["side"] != "long":
            continue
        lo = pd.Timestamp(t["signal"])
        ex_sun = pd.Timestamp(t["exit"]) - pd.Timedelta(days=1) if t.get("exit") else None
        hi = ex_sun if ex_sun is not None else w.index[-1]
        sub = w[(w.index > lo) & (w.index <= hi)]
        okf = vw.reindex(sub.index).fillna(False).astype(bool)
        neg = sub[(sub["flow"] < 0) & okf]
        is_dist = t.get("reason") == "dist" and ex_sun is not None and ex_sun in w.index
        prima = neg[neg.index < ex_sun] if is_dist else neg
        c_giu = float((prima["fund7"] / W.FUND_HOT).max()) if len(prima) else None
        c_su = float(w.loc[ex_sun, "fund7"] / W.FUND_HOT) if is_dist else None
        CRIT.append(dict(asset=a, segnale=t["signal"], ingresso=t["entry"], uscita=t.get("exit"), motivo=t.get("reason"),
                         pnl=round(100 * float(t["pnl"]), 2), domeniche=len(sub), funding_valido=int(okf.sum()),
                         dom_flusso_neg=len(neg), c_giu=None if c_giu is None else round(c_giu, 3),
                         data_c_giu=str((prima["fund7"]).idxmax().date()) if len(prima) else None,
                         c_su=None if c_su is None else round(c_su, 3)))
        x = CRIT[-1]
        if x["funding_valido"] == 0:
            say(f"- {a} long {t['entry']}→{t.get('exit')} ({t.get('reason')}, {x['pnl']}%): funding assente, soglia non applicabile")
        else:
            say(f"- {a} long {t['entry']}→{t.get('exit')} ({t.get('reason')}, {x['pnl']}%): domeniche {len(sub)}, con funding "
                f"{x['funding_valido']}, con flusso<0 {len(neg)} · c_giu {x['c_giu']} ({x['data_c_giu']}) · c_su {x['c_su']}")
    # coerenza: il primo gradino sotto e sopra ×1,0 deve cadere dove lo prevedono c_giu e c_su
    cg = [x["c_giu"] for x in CRIT if x["asset"] == a and x["c_giu"] is not None and x["c_giu"] <= 1.0]
    cs = [x["c_su"] for x in CRIT if x["asset"] == a and x["c_su"] is not None]
    pred_giu = max((m for m in GRID if m < 1.0 and cg and m < max(cg)), default=None)
    pred_su = min((m for m in GRID if m > 1.0 and cs and m >= min(cs)), default=None)
    f1 = firma(r1)
    oss_giu = max((m for m in GRID if m < 1.0 and firma(run(a, m)) != f1), default=None)
    oss_su = min((m for m in GRID if m > 1.0 and firma(run(a, m)) != f1), default=None)
    say(f"- {a} · coerenza: primo gradino sotto ×1,0 previsto {pred_giu}, osservato {oss_giu}; sopra previsto {pred_su}, "
        f"osservato {oss_su} → {'coerente' if (pred_giu, pred_su) == (oss_giu, oss_su) else 'NON coerente'}")

# ------------------------------------------------------------------------------------------------ 3. M3 finestre e ritardi
say("\n## 3. M3 · finestre (curva continua) e ritardi 0 / 8 / 24 h")
for a in FR:
    for d in DELAYS:
        rows = []
        for m in GRID:
            r = run(a, m, d)
            x = win(r, S0[a])
            FIN.append(dict(asset=a, ritardo=d, periodo="intero", m=m, **x))
            rows.append((m, x))
            for lab, (s, e) in WIN.items():
                if pd.Timestamp(s) < pd.Timestamp(S0[a]) and lab != "2019–20":
                    continue
                s2 = max(pd.Timestamp(s), pd.Timestamp(S0[a])).strftime("%Y-%m-%d")
                FIN.append(dict(asset=a, ritardo=d, periodo=lab, m=m, **win(r, s2, e)))
        say(f"\n### {a} · ritardo {d} h · MAR periodo intero per m")
        say("  " + " · ".join(f"×{it(m)} {x['mar']:.2f}" for m, x in rows))
    for lab in WIN:
        say(f"### {a} · finestra {lab} · ritardo 0 · MAR (DD%) per m")
        say("  " + " · ".join(f"×{it(x['m'])} {x['mar']:.2f} ({x['dd']})" for x in FIN
                             if x["asset"] == a and x["ritardo"] == 0 and x["periodo"] == lab))

# ------------------------------------------------------------------------------------------------ 4. M4 funding
say("\n## 4. M4 · funding medio 7 giorni (domeniche, come la regola) rispetto a FUND_HOT")
FUN = []
for a in FR:
    w, r1 = barre(a, 1.0), run(a, 1.0)
    vw = valido(a).reindex(w.index).fillna(False).astype(bool)          # 7 giorni di funding reale (niente zeri finti)
    w = w[vw & (w.index >= pd.Timestamp(S0[a]))]
    inlong = pd.Series(False, index=w.index)
    for t in tl(r1):
        if t["side"] == "long":
            lo = pd.Timestamp(t["signal"])
            hi = pd.Timestamp(t["exit"]) - pd.Timedelta(days=1) if t.get("exit") else w.index[-1] + pd.Timedelta(days=1)
            inlong |= (w.index > lo) & (w.index <= hi)
    rat = w["fund7"] / W.FUND_HOT
    sets = {"tutte": rat, "flusso<0": rat[w["flow"] < 0], "in long W3.2": rat[inlong],
            "in long W3.2 e flusso<0": rat[inlong & (w["flow"] < 0)]}
    say(f"\n### {a}: {len(rat)} domeniche con funding valido ({w.index[0].date() if len(w) else '–'} → "
        f"{w.index[-1].date() if len(w) else '–'})")
    for lab, s in sets.items():
        q = s.quantile([0.5, 0.75, 0.9, 0.95, 0.99]).round(3).tolist() if len(s) else [None] * 5
        quote = {f">{it(m)}": round(100 * float((s > m).mean()), 1) if len(s) else None for m in MREP}
        FUN.append(dict(asset=a, insieme=lab, n=len(s), p50=q[0], p75=q[1], p90=q[2], p95=q[3], p99=q[4],
                        max=round(float(s.max()), 3) if len(s) else None, **{f"quota_sopra_x{m}": v for m, v in zip(MREP, quote.values())}))
        say(f"- {lab} (n {len(s)}): rapporto fund7/soglia p50 {q[0]} · p75 {q[1]} · p90 {q[2]} · p95 {q[3]} · p99 {q[4]} · "
            f"max {FUN[-1]['max']} · % domeniche sopra " + " ".join(f"{k} {v}" for k, v in quote.items()))
    # episodi sopra la soglia (settimane consecutive con rapporto > 1)
    above = (rat > 1.0).astype(int)
    ep = int(((above.diff() == 1) | ((above == 1) & (np.arange(len(above)) == 0))).sum())
    say(f"- episodi (settimane consecutive) sopra ×1,0: {ep}; per anno: "
        + ", ".join(f"{y} {int((rat[rat.index.year == y] > 1).sum())}/{int((rat.index.year == y).sum())}"
                    for y in sorted(set(rat.index.year))))
    FUN.append(dict(asset=a, insieme="episodi sopra ×1,0", n=ep))

# ------------------------------------------------------------------------------------------------ 5. M5 fragilità
say("\n## 5. M5 · indice di fragilità IF = quota dei 9 moltiplicatori in [0,80; 1,20] con MAR ≥ 90% del MAR a ×1,0")


def classe(k: int) -> str:
    return "robusta" if k >= 7 else ("sensibile" if k >= 4 else "fragile")


FRAG = []
for a in FR:
    for d in DELAYS:
        for lab in ("intero",) + tuple(WIN):
            xs = {x["m"]: x for x in FIN if x["asset"] == a and x["ritardo"] == d and x["periodo"] == lab}
            if not xs or 1.0 not in xs:
                continue
            ref = xs[1.0]["mar"]
            if not ref > 0:
                FRAG.append(dict(asset=a, ritardo=d, periodo=lab, mar_1=ref, IF="n.d.", classe="n.d. (MAR ×1,0 ≤ 0)"))
                say(f"- {a} · ritardo {d} h · {lab}: MAR ×1,0 {ref:.3f} ≤ 0 → indice non definito")
                continue
            ok = [m for m in NEAR if xs[m]["mar"] >= 0.9 * ref]
            k = len(ok)
            okall = sum(xs[m]["mar"] >= 0.9 * ref for m in GRID)
            # larghezza del tratto contiguo attorno a 1,0 con MAR ≥ 90%
            i1 = GRID.index(1.0)
            lo = hi = i1
            while lo - 1 >= 0 and xs[GRID[lo - 1]]["mar"] >= 0.9 * ref:
                lo -= 1
            while hi + 1 < len(GRID) and xs[GRID[hi + 1]]["mar"] >= 0.9 * ref:
                hi += 1
            best = max(GRID, key=lambda m: xs[m]["mar"])
            FRAG.append(dict(asset=a, ritardo=d, periodo=lab, mar_1=ref, IF=f"{k}/9", IF_k=k, classe=classe(k),
                             IF_griglia=f"{okall}/31", tratto_da=GRID[lo], tratto_a=GRID[hi], m_migliore=best,
                             mar_migliore=xs[best]["mar"]))
            say(f"- {a} · ritardo {d} h · {lab}: MAR ×1,0 {ref:.3f} · IF {k}/9 ({classe(k)}) · griglia {okall}/31 · "
                f"tratto contiguo ×{it(GRID[lo])}–×{it(GRID[hi])} · massimo ×{it(best)} ({xs[best]['mar']:.3f})")

# ------------------------------------------------------------------------------------------------ salvataggi
pd.DataFrame(CURVA).to_csv(OUTD / "curva.csv", index=False)
pd.DataFrame(FIN).to_csv(OUTD / "finestre.csv", index=False)
pd.DataFrame(CAMBI).to_csv(OUTD / "trade_cambiati.csv", index=False)
pd.DataFrame([{k: v for k, v in p.items() if k != "firma"} for p in PLAT]).to_csv(OUTD / "plateau.csv", index=False)
pd.DataFrame(CRIT).to_csv(OUTD / "soglie_critiche.csv", index=False)
pd.DataFrame(FUN).to_csv(OUTD / "funding.csv", index=False)
pd.DataFrame(FRAG).to_csv(OUTD / "fragilita.csv", index=False)
say(f"\nSimulazioni eseguite: {len(_R)}")
save()
