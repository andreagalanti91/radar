"""Esecuzione dello studio scalping_squeeze (PREREG.md). FASE 2 soltanto.

  python3 -I sq_run.py --sintetico [--perm 200]   dati sintetici, output nella scratchpad (prova di codice e tempi)
  python3 -I sq_run.py --fase2                    dati reali (dopo il commit del PREREG), output in questa cartella
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import time
from dataclasses import replace
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sq_data  # noqa: E402
import sq_engine as E  # noqa: E402

SCRATCH = "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad"


def dn(s: str) -> int:
    return (date.fromisoformat(s) - date(1970, 1, 1)).days


def ds(d: int) -> str:
    return str(np.datetime64(int(d), "D"))


END = dn("2026-11-30")
DEV_END, TEST_START = dn("2024-12-31"), dn("2025-01-01")
START = {  # inizio per periodo e asset (PREREG par. 4)
    "oi": {"BTCUSDT": dn("2020-09-01"), "ETHUSDT": dn("2021-12-01")},
    "nooi": {"BTCUSDT": dn("2020-02-01"), "ETHUSDT": dn("2020-02-01")},
}
SAMPLES = {  # nome: (da, a); "da" None = inizio del periodo per asset
    "sviluppo": (None, DEV_END),
    "prova": (TEST_START, END),
    "dal2021": (dn("2021-01-01"), END),
    "2021-23": (dn("2021-01-01"), dn("2023-12-31")),
    "2024-oggi": (dn("2024-01-01"), END),
}
BASE_SLIP, STRESS_SLIP = 0.0002, 0.0005
DELAYS = (0, 1, 5)
PRIMARY_DELAY = 1

VARIANTS = {
    "V1": (E.Cfg(side=-1, use_oi=True, use_fund=True), "oi"),
    "V2": (E.Cfg(side=+1, use_oi=True, use_fund=True), "oi"),
    "V3": (E.Cfg(side=-1, use_oi=False, use_fund=True), "nooi"),
    "V4": (E.Cfg(side=+1, use_oi=False, use_fund=True), "nooi"),
    "V5": (E.Cfg(side=-1, use_oi=False, use_fund=False), "oi"),
    "V6": (E.Cfg(side=+1, use_oi=False, use_fund=False), "oi"),
}
EXTRA_PERIOD = {"V5": "nooi", "V6": "nooi"}           # controlli riportati anche dal 2020
MECH = {"V1": ("V5", "oi"), "V2": ("V6", "oi"), "V3": ("V5", "nooi"), "V4": ("V6", "nooi")}
NEIGHBORS = {
    "k1.5": dict(k=1.5), "k2.5": dict(k=2.5), "N2h": dict(N=120), "N8h": dict(N=480),
    "stop1.0": dict(stop_mult=1.0), "stop2.0": dict(stop_mult=2.0), "oi+1%": dict(oi_thr=0.01),
    "target2R": dict(target_R=2.0), "flip": dict(fund_mode="flip"),
}


def sample_bounds(period: str, sample: str, sym: str) -> tuple[int, int]:
    a, b = SAMPLES[sample]
    s = START[period][sym]
    return (s if a is None else max(a, s)), b


def in_sample(trades, period, sample, syms):
    out = []
    for t in trades:
        if t["asset"] not in syms:
            continue
        a, b = sample_bounds(period, sample, t["asset"])
        if a <= t["day"] <= b:
            out.append(t)
    return out


def acct_metrics(trades, period, sample, syms):
    tr = in_sample(trades, period, sample, syms)
    lo = min(sample_bounds(period, sample, s)[0] for s in syms)
    hi = SAMPLES[sample][1]
    return E.metrics(tr, lo, hi), tr, lo, hi


def fmt(m):
    return (f"n {m['n']:4d} | fin {m['final']:9.0f} | ret {m['ret']*100:7.2f}% | DD {m['dd']*100:6.2f}% | "
            f"WR {m['wr']*100 if m['n'] else float('nan'):5.1f}% | PF {m['pf']:5.2f} | R {m['meanR']:+.3f} | "
            f"MAR {m['mar']:6.2f} | cap {m['capped']}")


def buy_hold(a: E.Asset, d0: int, d1: int):
    i = np.arange(d0 - a.day0, d1 - a.day0 + 1)
    cl = a.C[a.last_valid[i * E.DAY + E.DAY - 1]]
    eq = 10_000 * cl / cl[0]
    dd = E.max_dd(eq)[0]
    yrs = (d1 - d0 + 1) / 365.25
    cagr = (eq[-1] / 1e4) ** (1 / yrs) - 1
    return dict(final=eq[-1], ret=eq[-1] / 1e4 - 1, dd=dd, cagr=cagr, mar=cagr / -dd)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--fase2", action="store_true")
    g.add_argument("--sintetico", action="store_true")
    ap.add_argument("--perm", type=int, default=2000)
    args = ap.parse_args()
    t0 = time.time()
    syms = ["BTCUSDT", "ETHUSDT"]
    if args.sintetico:
        out = os.path.join(SCRATCH, "sq_sint")
        nd = END - dn("2020-01-01") + 1
        rng = np.random.default_rng(7)
        assets = {s: E.synthetic_asset(s, days=nd, seed=i + 11, start_day=dn("2020-01-01"),
                                       squeeze_days=tuple(sorted(rng.choice(np.arange(40, nd), 120, replace=False))))
                  for i, s in enumerate(syms)}
        for s in syms:                                     # OI sintetico solo dalle date reali
            a = assets[s]
            keep = a.oi_t >= START["oi"][s] * E.DAY
            a.oi_t, a.oi = a.oi_t[keep], a.oi[keep]
    else:
        out = HERE
        bd = os.path.join(sq_data.CACHE, "build")
        assets = {s: E.load_asset(s, bd) for s in syms}
    os.makedirs(out, exist_ok=True)
    lines = [f"scalping_squeeze · {'SINTETICO' if args.sintetico else 'dati reali Binance UM'} · "
             f"fine dati {ds(END)} · permutazioni {args.perm}"]
    print(f"caricamento {time.time()-t0:.0f} s", flush=True)

    # --- trade di tutte le varianti, ritardi e costi
    full = {}   # (var, period, delay, slip) -> trades
    def trades_for(cfg, period):
        tr = []
        for s in syms:
            a = assets[s]
            days = E.eligible(a, START[period][s], END)
            tr += E.run_trades(a, cfg, days)
        return sorted(tr, key=lambda t: t["t_in"])
    for v, (cfg, per) in VARIANTS.items():
        for p in [per] + ([EXTRA_PERIOD[v]] if v in EXTRA_PERIOD else []):
            for d in DELAYS:
                for sl in (BASE_SLIP, STRESS_SLIP):
                    full[(v, p, d, sl)] = trades_for(replace(cfg, delay=d, slip=sl), p)
    print(f"trade {time.time()-t0:.0f} s", flush=True)

    rows = []
    for (v, p, d, sl), tr in full.items():
        for acct, ss in (("BTC+ETH", syms), ("BTC", ["BTCUSDT"]), ("ETH", ["ETHUSDT"])):
            for smp in SAMPLES:
                m, _, lo, hi = acct_metrics(tr, p, smp, ss)
                rows.append(dict(var=v, periodo=p, ritardo=d, slip=sl, conto=acct, campione=smp,
                                 da=ds(lo), a=ds(hi), **{k: m[k] for k in
                                 ("n", "final", "ret", "cagr", "dd", "mar", "wr", "pf", "meanR", "capped",
                                  "stops", "fundR", "costR")}))
    with open(os.path.join(out, "varianti.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def get(v, p, d, sl, smp, acct="BTC+ETH"):
        for r in rows:
            if (r["var"], r["periodo"], r["ritardo"], r["slip"], r["campione"], r["conto"]) == (v, p, d, sl, smp, acct):
                return r
        raise KeyError

    # --- placebo (a) e (b)
    plac = {}
    prow = []
    for v, (cfg, per) in VARIANTS.items():
        c1 = replace(cfg, delay=PRIMARY_DELAY, slip=BASE_SLIP)
        for smp in ("prova", "sviluppo"):
            tr = in_sample(full[(v, per, PRIMARY_DELAY, BASE_SLIP)], per, smp, syms)
            elig = {s: E.eligible(assets[s], *sample_bounds(per, smp, s)) for s in syms}
            obs, p, st = E.placebo_random_days(assets, tr, elig, c1, B=args.perm)
            plac[(v, smp)] = p
            pb = float("nan")
            if v in MECH:
                cv, cp = MECH[v]
                ctr = in_sample(full[(cv, cp, PRIMARY_DELAY, BASE_SLIP)], cp, smp, syms)
                tr_b = in_sample(full[(v, per, PRIMARY_DELAY, BASE_SLIP)], per, smp, syms)
                _, pb, _ = E.placebo_subset(tr_b, ctr, B=args.perm)
            plac[(v, smp, "b")] = pb
            prow.append(dict(var=v, campione=smp, n=len(tr), R_oss=obs, p_a=p,
                             mediana_placebo=float(np.nanmedian(st)) if len(st) else float("nan"), p_b=pb))
        print(f"placebo {v} {time.time()-t0:.0f} s", flush=True)
    hp = E.holm({v: plac[(v, "prova")] for v in VARIANTS})
    for r in prow:
        r["p_a_holm"] = hp[r["var"]] if r["campione"] == "prova" else float("nan")
    with open(os.path.join(out, "placebo.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(prow[0]))
        w.writeheader()
        w.writerows(prow)

    # --- senza i 3 migliori, anni, vicini, verdetti
    vic_rows, year_rows, verd_rows = [], [], []
    for v, (cfg, per) in VARIANTS.items():
        tr1 = full[(v, per, PRIMARY_DELAY, BASE_SLIP)]
        wb = {}
        for smp in ("sviluppo", "prova"):
            sub = in_sample(tr1, per, smp, syms)
            lo = min(sample_bounds(per, smp, s)[0] for s in syms)
            wb[smp], top = E.without_best(sub, lo, SAMPLES[smp][1], k=3)
            wb[smp + "_1"], _ = E.without_best(sub, lo, SAMPLES[smp][1], k=1)
        lo_all = min(START[per][s] for s in syms)
        allt = [t for t in tr1 if t["day"] >= START[per][t["asset"]]]
        yt = E.year_table(allt, lo_all, END)
        for y, r in yt.items():
            year_rows.append(dict(var=v, anno=y, n=r["n"], ret=r["ret"], dd=r["dd"]))
        yr = [r["ret"] for r in yt.values()]
        comp_wo_best = float(np.prod([1 + x for x in sorted(yr)[:-1]]) - 1) if len(yr) > 1 else float("nan")
        mfull = E.metrics(allt, lo_all, END)
        # trade nel DD massimo (il piu' negativo)
        dd_tr = [t for t in allt if mfull["dd_from"] <= t["day"] <= mfull["dd_to"]]
        worst = min(dd_tr, key=lambda t: t["R"]) if dd_tr else None
        # vicini
        main_sign = np.sign(get(v, per, PRIMARY_DELAY, BASE_SLIP, "prova")["ret"])
        coh, app = 0, 0
        for nb, kw in NEIGHBORS.items():
            if ("oi_thr" in kw and not cfg.use_oi) or ("fund_mode" in kw and not cfg.use_fund):
                continue
            app += 1
            c = replace(cfg, delay=PRIMARY_DELAY, slip=BASE_SLIP, **kw)
            trn = trades_for(c, per)
            res = {}
            for smp in ("sviluppo", "prova"):
                m, *_ = acct_metrics(trn, per, smp, syms)
                res[smp] = m
            coh += int(np.sign(res["prova"]["ret"]) == main_sign)
            vic_rows.append(dict(var=v, vicino=nb, n_svil=res["sviluppo"]["n"], ret_svil=res["sviluppo"]["ret"],
                                 pf_svil=res["sviluppo"]["pf"], n_prova=res["prova"]["n"],
                                 ret_prova=res["prova"]["ret"], pf_prova=res["prova"]["pf"]))
        coherent = coh >= math.ceil(0.75 * app)
        # criteri
        r = {(smp, d): get(v, per, d, BASE_SLIP, smp) for smp in ("sviluppo", "prova") for d in DELAYS}
        stress = get(v, per, PRIMARY_DELAY, STRESS_SLIP, "prova")
        C1 = all(r[k]["ret"] > 0 for k in r) and stress["ret"] > 0
        C2 = r[("prova", PRIMARY_DELAY)]["n"] >= 50
        C3 = hp[v] < 0.05
        C4 = wb["sviluppo"]["ret"] > 0 and wb["prova"]["ret"] > 0
        C5 = all(r[(smp, PRIMARY_DELAY)]["pf"] >= 1.2 for smp in ("sviluppo", "prova"))
        C6 = comp_wo_best > 0
        mech = (plac[(v, "prova", "b")] < 0.05) if v in MECH else None
        pos = all(r[(smp, PRIMARY_DELAY)]["ret"] > 0 and r[(smp, PRIMARY_DELAY)]["pf"] >= 1.2
                  for smp in ("sviluppo", "prova"))
        if C1 and C2 and C3 and C4 and C5 and C6 and mech in (True, None):
            verdict = "passa"
        elif pos and C1 and C4 and C5 and C6:
            verdict = "resta ipotesi"       # fallisce solo per potenza (C2/C3) o per il meccanismo (b)
        else:
            verdict = "respinta"
        verd_rows.append(dict(var=v, C1=C1, C2=C2, C3=C3, C4=C4, C5=C5, C6=C6, meccanismo=mech,
                              vicini_coerenti=f"{coh}/{app}", coerenza=coherent, verdetto=verdict,
                              senza3_svil=wb["sviluppo"]["ret"], senza3_prova=wb["prova"]["ret"],
                              dd_senza_migliore_prova=wb["prova_1"]["dd"], anni_senza_migliore=comp_wo_best,
                              trade_dd=(f"{ds(worst['day'])} {worst['asset']} R {worst['R']:+.2f}" if worst else ""),
                              dd_da=ds(mfull["dd_from"]), dd_a=ds(mfull["dd_to"])))
        print(f"vicini/criteri {v} {time.time()-t0:.0f} s", flush=True)
    for name, rr in (("vicini.csv", vic_rows), ("anni.csv", year_rows), ("verdetti.csv", verd_rows)):
        with open(os.path.join(out, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0]))
            w.writeheader()
            w.writerows(rr)
    for v, (cfg, per) in VARIANTS.items():
        tr1 = full[(v, per, PRIMARY_DELAY, BASE_SLIP)]
        keys = ["asset", "day", "tod", "side", "reason", "entry", "exit", "R", "fees", "funding", "capped"]
        with open(os.path.join(out, f"trade_{v}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["data", "ora_decisione"] + keys[2:])
            for t in tr1:
                w.writerow([t["asset"] + " " + ds(t["day"]), f"{t['tod']//60:02d}:{t['tod']%60:02d}"] +
                           [round(t[k], 6) if isinstance(t[k], float) else t[k] for k in keys[2:]])

    # --- testo
    lines.append("\n== Tabella standard dal 01/01/2021 (10.000 $, 1x/rischio 1%, BTC+ETH, ritardo 1, costi base)")
    for v, (cfg, per) in VARIANTS.items():
        lines.append(f"{v} [{per}] " + fmt(get(v, per, PRIMARY_DELAY, BASE_SLIP, "dal2021")))
    for s in syms:
        b = buy_hold(assets[s], dn("2021-01-01"), END)
        lines.append(f"B&H {s} dal 2021: fin {b['final']:.0f} ret {b['ret']*100:.1f}% DD {b['dd']*100:.1f}% MAR {b['mar']:.2f}")
    lines.append("W3.2 in uso dal 2021 (RESEARCH.md, non ricalcolata): 78.474 $, DD -21,1%")
    for smp in ("sviluppo", "prova", "2021-23", "2024-oggi"):
        lines.append(f"\n== {smp} · ritardi 0/1/5 base e 1 stress (BTC+ETH)")
        for v, (cfg, per) in VARIANTS.items():
            for d in DELAYS:
                lines.append(f"{v} d{d} " + fmt(get(v, per, d, BASE_SLIP, smp)))
            lines.append(f"{v} d1 stress " + fmt(get(v, per, PRIMARY_DELAY, STRESS_SLIP, smp)))
    lines.append("\n== Controlli V5/V6 dal 2020 (periodo senza OI), ritardo 1 base")
    for v in EXTRA_PERIOD:
        for smp in ("sviluppo", "prova"):
            lines.append(f"{v} {smp} " + fmt(get(v, "nooi", PRIMARY_DELAY, BASE_SLIP, smp)))
    lines.append("\n== Per asset, prova, ritardo 1 base")
    for v, (cfg, per) in VARIANTS.items():
        for acct in ("BTC", "ETH"):
            lines.append(f"{v} {acct} " + fmt(get(v, per, PRIMARY_DELAY, BASE_SLIP, "prova", acct)))
    lines.append("\n== Placebo (Holm m = 6 sulla prova)")
    for r in prow:
        lines.append(f"{r['var']} {r['campione']}: n {r['n']} R {r['R_oss']:+.3f} p_a {r['p_a']:.4f} "
                     f"holm {r['p_a_holm']:.4f} p_b {r['p_b']:.4f}")
    lines.append("\n== Verdetti")
    for r in verd_rows:
        lines.append(" | ".join(f"{k} {r[k]}" for k in r))
    lines.append(f"\ntempo totale {time.time()-t0:.0f} s")
    txt = "\n".join(lines)
    with open(os.path.join(out, "risultati.txt"), "w") as f:
        f.write(txt + "\n")
    if args.sintetico:
        print(f"[sintetico] file scritti in {out}; tempo {time.time()-t0:.0f} s")
    else:
        print(txt)


if __name__ == "__main__":
    main()
