"""Esecuzione dello studio failed_breakout (PREREG.md).

  python3 -I fb_run.py --sintetico [--perm 200]   dati sintetici (effetto piantato su "BTC" short), output nella scratchpad
  python3 -I fb_run.py --conteggio                dati reali: SOLO numero di setup per anno (nessuna simulazione, nessun rendimento)
  python3 -I fb_run.py --fase2                    dati reali, solo con PREREG e codice committati e invariati
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import subprocess
import sys
import time
from dataclasses import replace
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fb_engine as E  # noqa: E402

SCRATCH = "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad"
CACHE = os.environ.get("SQ_CACHE", os.path.join(SCRATCH, "cache_binance"))   # stessa cache di scalping_squeeze
SYMS = ["BTCUSDT", "ETHUSDT"]


def dn(s: str) -> int:
    return (date.fromisoformat(s) - date(1970, 1, 1)).days


def ds(d: int) -> str:
    return str(np.datetime64(int(d), "D"))


END = dn("2026-11-30")
SAMPLES = {
    "sviluppo": (dn("2020-02-01"), dn("2024-12-31")),
    "prova": (dn("2025-01-01"), END),
    "dal2021": (dn("2021-01-01"), END),
    "2021-23": (dn("2021-01-01"), dn("2023-12-31")),
    "2024-oggi": (dn("2024-01-01"), END),
}
BASE_SLIP, STRESS_SLIP = 0.0002, 0.0005
DELAYS = (0, 5, 15)
PRIMARY_DELAY = 5

VARIANTS = {
    "V1": E.Cfg(side=-1, floor_R=2.5),     # regola dell'autore (short)
    "V2": E.Cfg(side=+1, floor_R=2.5),     # speculare long (failed breakdown)
    "V3": E.Cfg(side=-1, floor_R=None),    # controllo: short senza filtro del floor
    "V4": E.Cfg(side=+1, floor_R=None),    # controllo: long senza filtro
}
FILTER_CTRL = {"V1": "V3", "V2": "V4"}
NEIGHBORS = {
    "N18": dict(N=18), "N42": dict(N=42), "giorno_prec": dict(level="pdh"), "settimana_prec": dict(level="pwh"),
    "conferma2": dict(confirm=2), "K6": dict(K=6), "K18": dict(K=18),
    "floor2.0": dict(floor_R=2.0), "floor3.0": dict(floor_R=3.0),
}


def git_clean() -> bool:
    files = ["PREREG.md", "fb_engine.py", "fb_run.py", "test_fb_engine.py"]
    try:
        for f in files:
            if subprocess.run(["git", "-C", HERE, "log", "-1", "--format=%h", "--", f],
                              capture_output=True, text=True).stdout.strip() == "":
                return False
        r = subprocess.run(["git", "-C", HERE, "status", "--porcelain", "--"] + files, capture_output=True, text=True)
        return r.stdout.strip() == ""
    except Exception:
        return False


def fmt(m):
    return (f"n {m['n']:4d} ({m['per_anno']:5.1f}/anno) | fin {m['final']:8.0f} | ret {m['ret']*100:7.2f}% | "
            f"DD {m['dd']*100:6.2f}% | MAR {m['mar']:5.2f} | WR {m['wr']*100 if m['n'] else float('nan'):5.1f}% | "
            f"PF {m['pf']:5.2f} | R {m['meanR']:+.3f} | target {m['target']*100 if m['n'] else float('nan'):4.1f}%")


def buy_hold(m: E.Market, d0: int, d1: int):
    i = np.arange(d0 - m.day0, d1 - m.day0 + 1)
    cl = m.C[m.last_valid[i * E.DAY + E.DAY - 1]]
    eq = 10_000 * cl / cl[0]
    dd = E.max_dd(eq)[0]
    yrs = (d1 - d0 + 1) / 365.25
    cagr = (eq[-1] / 1e4) ** (1 / yrs) - 1
    return dict(final=eq[-1], ret=eq[-1] / 1e4 - 1, dd=dd, cagr=cagr, mar=cagr / -dd)


def load(args):
    if args.sintetico:
        nd = END - dn("2020-01-01") + 1
        t0 = time.time()
        mk = {"BTCUSDT": E.synthetic_market("BTCUSDT", days=nd, seed=11, start_day=dn("2020-01-01"),
                                            effect=args.effetto, eff_side=-1),
              "ETHUSDT": E.synthetic_market("ETHUSDT", days=nd, seed=12, start_day=dn("2020-01-01"))}
        print(f"sintetico costruito in {time.time()-t0:.0f} s (effetto {args.effetto} ATR sugli short di BTC)", flush=True)
        return mk
    bd = os.path.join(CACHE, "build")
    return {s: E.load_market(s, bd) for s in SYMS}


def conteggio(markets):
    """Solo eventi: sweep (armed), setup confermati, setup che passano il filtro. Nessun prezzo d'uscita."""
    lines = ["Conteggio degli eventi sui dati reali (nessuna simulazione, nessun rendimento), livello primario N=30",
             "anno | asset | lato | sweep armati | confermati | con filtro floor 2,5R | confermati entro 2 candele"]
    for s in SYMS:
        m = markets[s]
        for side in (-1, 1):
            B = m.B(side)
            cfg = E.Cfg(side=side)
            armed = {}
            for t in range(cfg.N + 2, B.nb - 2):
                lev = E.level_at(B, t, cfg)
                if lev is not None and B.H[t] > lev and B.C[t] < lev:
                    y = int(ds(m.bar_day[t])[:4]); armed[y] = armed.get(y, 0) + 1
            S1 = E.find_setups(B, cfg)
            S2 = E.find_setups(B, replace(cfg, confirm=2))
            yrs = sorted(set(armed))
            for y in yrs:
                c1 = sum(1 for x in S1 if int(ds(m.bar_day[x["e"]])[:4]) == y)
                f1 = sum(1 for x in S1 if x["filt_ok"] and int(ds(m.bar_day[x["e"]])[:4]) == y)
                c2 = sum(1 for x in S2 if int(ds(m.bar_day[x["e"]])[:4]) == y)
                lines.append(f"{y} | {s} | {'short' if side < 0 else 'long'} | {armed[y]} | {c1} | {f1} | {c2}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--fase2", action="store_true")
    g.add_argument("--sintetico", action="store_true")
    g.add_argument("--conteggio", action="store_true")
    ap.add_argument("--perm", type=int, default=2000)
    ap.add_argument("--effetto", type=float, default=1.0)
    args = ap.parse_args()
    t0 = time.time()
    if args.fase2 and not git_clean():
        sys.exit("fase 2 bloccata: PREREG.md e codice devono essere committati e invariati")
    markets = load(args)
    print(f"caricamento {time.time()-t0:.0f} s", flush=True)
    if args.conteggio:
        txt = conteggio(markets)
        print(txt)
        with open(os.path.join(HERE, "conteggio_eventi.txt"), "w") as f:
            f.write(txt + "\n")
        return
    out = os.path.join(SCRATCH, "fb_sint") if args.sintetico else HERE
    os.makedirs(out, exist_ok=True)
    lines = [f"failed_breakout · {'SINTETICO' if args.sintetico else 'dati reali Binance UM'} · fine dati {ds(END)} · "
             f"permutazioni {args.perm} · ritardo primario {PRIMARY_DELAY} min"]

    setup_cache = {}

    def trades_for(cfg, d0=SAMPLES["sviluppo"][0], d1=END):
        tr = []
        for s in SYMS:
            m = markets[s]
            key = (s, cfg.side, cfg.level, cfg.N, cfg.confirm, cfg.buf_atr)
            if key not in setup_cache:
                setup_cache[key] = E.find_setups(m.B(cfg.side), cfg)
            tr += E.run_trades(m, cfg, d0, d1, setups=setup_cache[key])
        return sorted(tr, key=lambda t: t["t_in"])

    def sub(tr, smp, syms=SYMS):
        a, b = SAMPLES[smp]
        return [t for t in tr if a <= t["day"] <= b and t["asset"] in syms]

    def met(tr, smp, syms=SYMS):
        return E.metrics(sub(tr, smp, syms), *SAMPLES[smp])

    full = {}
    for v, cfg in VARIANTS.items():
        for d in DELAYS:
            for sl in (BASE_SLIP, STRESS_SLIP):
                full[(v, d, sl)] = trades_for(replace(cfg, delay=d, slip=sl))
    print(f"trade {time.time()-t0:.0f} s", flush=True)

    rows = []
    for (v, d, sl), tr in full.items():
        for acct, ss in (("BTC+ETH", SYMS), ("BTC", ["BTCUSDT"]), ("ETH", ["ETHUSDT"])):
            for smp in SAMPLES:
                m = met(tr, smp, ss)
                rows.append(dict(var=v, ritardo=d, slip=sl, conto=acct, campione=smp, **{k: m[k] for k in (
                    "n", "per_anno", "final", "ret", "cagr", "dd", "mar", "wr", "pf", "meanR", "target", "stop",
                    "tempo", "capped", "fundR", "costR")}))
    with open(os.path.join(out, "varianti.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    def get(v, d, sl, smp, acct="BTC+ETH"):
        for r in rows:
            if (r["var"], r["ritardo"], r["slip"], r["campione"], r["conto"]) == (v, d, sl, smp, acct):
                return r
        raise KeyError((v, d, sl, smp, acct))

    # --- placebo (a) ingressi casuali, (b) il filtro aggiunge?
    plac, prow = {}, []
    for v, cfg in VARIANTS.items():
        c1 = replace(cfg, delay=PRIMARY_DELAY, slip=BASE_SLIP)
        for smp in ("sviluppo", "prova"):
            tr = sub(full[(v, PRIMARY_DELAY, BASE_SLIP)], smp)
            cand = {s: E.entry_bars(markets[s], *SAMPLES[smp]) for s in SYMS}
            obs, p, st = E.placebo_random_entries(markets, tr, cand, {cfg.side: c1}, B=args.perm)
            plac[(v, smp)] = p
            pb = float("nan")
            if v in FILTER_CTRL:
                ctr = sub(full[(FILTER_CTRL[v], PRIMARY_DELAY, BASE_SLIP)], smp)
                _, pb, _ = E.placebo_subset(tr, ctr, B=args.perm)
            prow.append(dict(var=v, campione=smp, n=len(tr), R_oss=obs, p_a=p,
                             mediana_placebo=float(np.nanmedian(st)) if len(st) else float("nan"), p_b_filtro=pb))
        print(f"placebo {v} {time.time()-t0:.0f} s", flush=True)
    hp = {smp: E.holm({v: plac[(v, smp)] for v in VARIANTS}) for smp in ("sviluppo", "prova")}
    for r in prow:
        r["p_a_holm"] = hp[r["campione"]][r["var"]]
    with open(os.path.join(out, "placebo.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(prow[0])); w.writeheader(); w.writerows(prow)

    # --- senza i migliori, anni, vicini, verdetti
    vic_rows, year_rows, verd_rows = [], [], []
    for v, cfg in VARIANTS.items():
        tr1 = full[(v, PRIMARY_DELAY, BASE_SLIP)]
        wb = {}
        for smp in ("sviluppo", "prova", "dal2021"):
            wb[smp], _ = E.without_best(sub(tr1, smp), *SAMPLES[smp], k=3)
            wb[smp + "_1"], _ = E.without_best(sub(tr1, smp), *SAMPLES[smp], k=1)
        a0 = SAMPLES["sviluppo"][0]
        yt = E.year_table(tr1, a0, END)
        for y, r in yt.items():
            year_rows.append(dict(var=v, anno=y, n=r["n"], ret=r["ret"], dd=r["dd"]))
        yr = [r["ret"] for r in yt.values()]
        comp_wo_best = float(np.prod([1 + x for x in sorted(yr)[:-1]]) - 1) if len(yr) > 1 else float("nan")
        mfull = E.metrics(tr1, a0, END)
        main_sign = np.sign(get(v, PRIMARY_DELAY, BASE_SLIP, "prova")["ret"])
        coh, app = 0, 0
        for nb, kw in NEIGHBORS.items():
            if "floor_R" in kw and cfg.floor_R is None:
                continue
            app += 1
            trn = trades_for(replace(cfg, delay=PRIMARY_DELAY, slip=BASE_SLIP, **kw))
            res = {smp: met(trn, smp) for smp in ("sviluppo", "prova", "dal2021")}
            coh += int(np.sign(res["prova"]["ret"]) == main_sign)
            vic_rows.append(dict(var=v, vicino=nb, **{f"{k}_{smp}": res[smp][k] for smp in res
                                                       for k in ("n", "ret", "dd", "pf", "meanR")}))
        coherent = coh >= math.ceil(0.75 * app)
        r = {(smp, d): get(v, d, BASE_SLIP, smp) for smp in ("sviluppo", "prova") for d in DELAYS}
        stress = get(v, PRIMARY_DELAY, STRESS_SLIP, "prova")
        C1 = all(r[k]["ret"] > 0 for k in r) and stress["ret"] > 0
        C2 = r[("prova", PRIMARY_DELAY)]["n"] >= 50
        C3 = hp["prova"][v] < 0.05 and hp["sviluppo"][v] < 0.05
        C4 = wb["sviluppo"]["ret"] > 0 and wb["prova"]["ret"] > 0
        C5 = all(r[(smp, PRIMARY_DELAY)]["pf"] >= 1.2 for smp in ("sviluppo", "prova"))
        C6 = comp_wo_best > 0
        pos = all(r[(smp, PRIMARY_DELAY)]["ret"] > 0 and r[(smp, PRIMARY_DELAY)]["pf"] >= 1.2
                  for smp in ("sviluppo", "prova"))
        C7 = coherent
        if C1 and C2 and C3 and C4 and C5 and C6 and C7:
            verdict = "passa"
        elif pos and C1 and C4 and C5 and C6:
            verdict = "resta ipotesi"      # fallisce solo per potenza (C2 o C3) o per i vicini (C7)
        else:
            verdict = "respinta"
        dd_tr = [t for t in tr1 if mfull["dd_from"] <= t["day"] <= mfull["dd_to"]]
        worst = min(dd_tr, key=lambda t: t["R"]) if dd_tr else None
        verd_rows.append(dict(var=v, C1=C1, C2=C2, C3=C3, C4=C4, C5=C5, C6=C6, C7=C7, vicini_coerenti=f"{coh}/{app}",
                              coerenza=coherent, verdetto=verdict, senza3_svil=wb["sviluppo"]["ret"],
                              senza3_prova=wb["prova"]["ret"], senza1_dal2021=wb["dal2021_1"]["ret"],
                              dd_senza1_dal2021=wb["dal2021_1"]["dd"], anni_senza_migliore=comp_wo_best,
                              dd_da=ds(mfull["dd_from"]), dd_a=ds(mfull["dd_to"]),
                              trade_peggiore_nel_dd=(f"{ds(worst['day'])} {worst['asset']} R {worst['R']:+.2f}"
                                                     if worst else "")))
        print(f"vicini/criteri {v} {time.time()-t0:.0f} s", flush=True)
    for name, rr in (("vicini.csv", vic_rows), ("anni.csv", year_rows), ("verdetti.csv", verd_rows)):
        with open(os.path.join(out, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
    keys = ["asset", "side", "reason", "entry", "stop", "target", "exit", "R", "fees", "funding", "room_R", "d_atr", "capped"]
    for v in VARIANTS:
        with open(os.path.join(out, f"trade_{v}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["ingresso_utc", "uscita_utc"] + keys)
            for t in full[(v, PRIMARY_DELAY, BASE_SLIP)]:
                w.writerow([str(np.datetime64(t["t_in"], "m")), str(np.datetime64(t["t_out"], "m"))] +
                           [round(t[k], 6) if isinstance(t[k], float) else t[k] for k in keys])

    # --- testo
    lines.append(f"\n== Tabella standard dal 01/01/2021 (10.000 $, rischio 1%, BTC+ETH, ritardo {PRIMARY_DELAY}, costi base)")
    for v in VARIANTS:
        lines.append(f"{v} " + fmt(get(v, PRIMARY_DELAY, BASE_SLIP, "dal2021")))
    for s in SYMS:
        b = buy_hold(markets[s], dn("2021-01-01"), END)
        lines.append(f"B&H {s} dal 2021: fin {b['final']:.0f} ret {b['ret']*100:.1f}% DD {b['dd']*100:.1f}% MAR {b['mar']:.2f}")
    lines.append("W3.2 in uso dal 2021 (RESEARCH.md, non ricalcolata): 78.474 $, DD -21,1%, WR 92%")
    for smp in ("sviluppo", "prova", "2021-23", "2024-oggi"):
        lines.append(f"\n== {smp} · ritardi {DELAYS} costi base, e ritardo {PRIMARY_DELAY} stress (BTC+ETH)")
        for v in VARIANTS:
            for d in DELAYS:
                lines.append(f"{v} d{d:<2} " + fmt(get(v, d, BASE_SLIP, smp)))
            lines.append(f"{v} d{PRIMARY_DELAY} stress " + fmt(get(v, PRIMARY_DELAY, STRESS_SLIP, smp)))
    lines.append(f"\n== Per asset (stessi parametri), ritardo {PRIMARY_DELAY} base")
    for smp in ("sviluppo", "prova"):
        for v in VARIANTS:
            for acct in ("BTC", "ETH"):
                lines.append(f"{smp} {v} {acct} " + fmt(get(v, PRIMARY_DELAY, BASE_SLIP, smp, acct)))
    lines.append("\n== Placebo (a) ingressi casuali, Holm m = 4 per campione; (b) filtro contro senza filtro")
    for r in prow:
        lines.append(f"{r['var']} {r['campione']}: n {r['n']} R {r['R_oss']:+.3f} mediana placebo "
                     f"{r['mediana_placebo']:+.3f} p_a {r['p_a']:.4f} holm {r['p_a_holm']:.4f} p_b {r['p_b_filtro']:.4f}")
    lines.append("\n== Verdetti")
    for r in verd_rows:
        lines.append(" | ".join(f"{k} {r[k]}" for k in r))
    lines.append(f"\ntempo totale {time.time()-t0:.0f} s")
    txt = "\n".join(lines)
    with open(os.path.join(out, "risultati.txt"), "w") as f:
        f.write(txt + "\n")
    print(txt if not args.sintetico else f"[sintetico] file in {out}\n" + txt)


if __name__ == "__main__":
    main()
