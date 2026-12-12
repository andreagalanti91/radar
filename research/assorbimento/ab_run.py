"""Esecuzione dello studio assorbimento (PREREG.md).

  python3 -I ab_run.py --sintetico [--perm 200] [--effetto 0.01]   dati sintetici, output nella scratchpad
  python3 -I ab_run.py --conteggio     dati reali: SOLO numero di eventi e di ordini eseguiti (nessuna uscita simulata,
                                       nessun rendimento); scrive conteggio_eventi.txt
  python3 -I ab_run.py --fase2         dati reali, solo con PREREG e codice committati e invariati
"""
from __future__ import annotations

import argparse
import csv
import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
from dataclasses import replace
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ab_engine as E  # noqa: E402

SCRATCH = "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad"
CACHE = os.environ.get("SQ_CACHE", os.path.join(SCRATCH, "cache_binance"))
SYMS = ["BTCUSDT", "ETHUSDT"]
CODE_FILES = ["PREREG.md", "ab_data.py", "ab_engine.py", "ab_run.py", "test_ab_engine.py", "test_ab_data.py"]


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
DELAYS = (0, 1, 5)
PRIMARY_DELAY = 1

LONG, SHORT = E.SigCfg(side=1), E.SigCfg(side=-1)
A, B = E.TradeCfg(entry="A"), E.TradeCfg(entry="B")
# famiglia di Holm: m = 6 (PREREG par. 8)
VARIANTS = {
    "V1": (LONG, A),                                   # assorbimento, rottura del massimo (regola dell'autore)
    "V2": (LONG, B),                                   # assorbimento, ingresso subito
    "V3": (LONG, replace(A, spot="pos")),              # assorbimento + conferma spot, rottura del massimo
    "V4": (SHORT, A),                                  # speculare short
    "V5": (replace(LONG, absorbed=False), A),          # controllo: sweep senza assorbimento, rottura
    "V6": (replace(LONG, absorbed=False), B),          # controllo: sweep senza assorbimento, subito
}
# controlli fuori dalla famiglia (solo per i placebo del meccanismo)
CONTROLS = {
    "K3": (LONG, replace(A, spot="neg")),              # assorbimento con delta spot <= 0 (complemento di V3)
    "K4": (replace(SHORT, absorbed=False), A),         # short: sweep del massimo senza assorbimento
}
MECH = {"V1": "V5", "V2": "V6", "V3": "K3", "V4": "K4"}   # placebo (b); per V3 è il placebo (c)
# vicini: ("sig" | "trade", campi). I primi contano per C7, quelli di sola uscita no.
NEIGHBORS = {
    "k2.5": ("sig", dict(k=2.5)), "k3.5": ("sig", dict(k=3.5)),
    "sweep12h": ("sig", dict(sweep_h=12)), "sweep48h": ("sig", dict(sweep_h=48)),
    "W30": ("sig", dict(W=30)), "W120": ("sig", dict(W=120)),
    "frac0.25": ("sig", dict(frac=0.25)), "frac0.75": ("sig", dict(frac=0.75)),
    "misura_clv": ("sig", dict(measure="clv")), "griglia5": ("sig", dict(grid=5)),
    "M2h": ("trade", dict(M_h=2)), "M8h": ("trade", dict(M_h=8)),
    "S60": ("trade", dict(S=60)),
}
EXIT_NEIGHBORS = {
    "T12h": dict(T_h=12), "T48h": dict(T_h=48), "target1.5R": dict(target_R=1.5), "target3R": dict(target_R=3.0),
    "buffer0.25": dict(buf_atr=0.25),
}


def applicable(nb: str, tc: E.TradeCfg) -> bool:
    if nb in ("M2h", "M8h"):
        return tc.entry == "A"
    if nb == "S60":
        return tc.spot is not None
    return True


def git_clean() -> bool:
    try:
        for f in CODE_FILES:
            if subprocess.run(["git", "-C", HERE, "log", "-1", "--format=%h", "--", f],
                              capture_output=True, text=True).stdout.strip() == "":
                return False
        r = subprocess.run(["git", "-C", HERE, "status", "--porcelain", "--"] + CODE_FILES,
                           capture_output=True, text=True)
        return r.stdout.strip() == ""
    except Exception:
        return False


def fmt(m):
    nn = m["n"]
    return (f"n {nn:4d} ({m['per_anno']:5.1f}/anno) | fin {m['final']:8.0f} | ret {m['ret']*100:7.2f}% | "
            f"DD {m['dd']*100:6.2f}% | MAR {m['mar']:5.2f} | WR {m['wr']*100 if nn else float('nan'):5.1f}% | "
            f"PF {m['pf']:5.2f} | R {m['meanR']:+.3f} | target {m['target']*100 if nn else float('nan'):4.1f}% "
            f"tempo {m['tempo']*100 if nn else float('nan'):4.1f}%")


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
                                            n_abs=250, n_prop=250, effect=args.effetto),
              "ETHUSDT": E.synthetic_market("ETHUSDT", days=nd, seed=12, start_day=dn("2020-01-01"),
                                            n_abs=250, n_prop=250, effect=args.effetto)}
        print(f"sintetico costruito in {time.time()-t0:.0f} s (deriva {args.effetto} dopo gli assorbimenti piantati)",
              flush=True)
        return mk
    bd = os.path.join(CACHE, "build")
    return {s: E.load_market(s, bd) for s in SYMS}


def year_of(m, i):
    return int(ds((m.m0 + i) // E.DAY)[:4])


def conteggio(markets) -> str:
    """Solo eventi ed esiti dell'ORDINE D'INGRESSO (eseguito, annullato, scaduto...). Nessuna uscita, nessun prezzo
    dopo il minuto d'ingresso, nessun rendimento."""
    L = ["Conteggio degli eventi sui dati reali (nessuna uscita simulata, nessun rendimento). Definizione primaria.",
         "Episodio = primo evento di un grappolo (almeno W = 60 minuti dall'evento precedente).",
         "Esiti dell'ordine calcolati sugli episodi, senza la regola «una posizione per asset» (stima per eccesso).", ""]
    yrs = list(range(2020, 2027))
    L.append("== Punti della griglia (15 min) per asset e lato, tutto il periodo")
    for s in SYMS:
        for side in (1, -1):
            sc = E.scan(markets[s], E.SigCfg(side=side))
            L.append(f"{s} {'long' if side > 0 else 'short'}: delta oltre 3 sigma {sc['n_delta']} | + sweep 24 h "
                     f"{len(sc['i'])} | assorbiti {int((sc['absorbed'] == 1).sum())} | non assorbiti "
                     f"{int((sc['absorbed'] == 0).sum())} | misura non definita {int((sc['absorbed'] == -1).sum())}")
    L.append("")
    L.append("== Episodi ed ordini eseguiti per anno, BTC + ETH (ritardo 1 minuto)")
    L.append("variante | " + " | ".join(str(y) for y in yrs) + " | sviluppo (02/2020-2024) | prova (2025-11/2026)")
    allv = {**VARIANTS, **CONTROLS}
    for v, (sc, tc) in allv.items():
        ep_y = {y: 0 for y in yrs}
        in_y = {y: 0 for y in yrs}
        st = {}
        for s in SYMS:
            m = markets[s]
            for ev in E.episodes(E.events(m, sc), sc.W):
                y = year_of(m, ev["i"])
                if (m.m0 + ev["i"]) // E.DAY < SAMPLES["sviluppo"][0]:
                    continue
                ep_y[y] += 1
                a = E.attempt_entry(m, ev, tc)
                st[a["stato"]] = st.get(a["stato"], 0) + 1
                if a["stato"] == "ingresso":
                    in_y[y] += 1
        dev = sum(in_y[y] for y in yrs if y <= 2024)
        tst = sum(in_y[y] for y in yrs if y >= 2025)
        L.append(f"{v} episodi | " + " | ".join(str(ep_y[y]) for y in yrs) +
                 f" | {sum(ep_y[y] for y in yrs if y <= 2024)} | {sum(ep_y[y] for y in yrs if y >= 2025)}")
        L.append(f"{v} ordini eseguiti | " + " | ".join(str(in_y[y]) for y in yrs) + f" | {dev} | {tst}")
        L.append(f"{v} esiti: " + ", ".join(f"{k} {n}" for k, n in sorted(st.items())))
    L.append("")
    L.append("== Episodi per asset (long assorbiti / short assorbiti), sviluppo e prova")
    for s in SYMS:
        m = markets[s]
        for side in (1, -1):
            ep = E.episodes(E.events(m, E.SigCfg(side=side)), 60)
            d = [(m.m0 + e["i"]) // E.DAY for e in ep]
            L.append(f"{s} {'long' if side > 0 else 'short'}: sviluppo "
                     f"{sum(SAMPLES['sviluppo'][0] <= x <= SAMPLES['sviluppo'][1] for x in d)}, prova "
                     f"{sum(SAMPLES['prova'][0] <= x <= SAMPLES['prova'][1] for x in d)}")
    L.append("")
    L.append("== Vicini del segnale: episodi long assorbiti BTC + ETH (sviluppo / prova)")
    for nb, (kind, kw) in NEIGHBORS.items():
        if kind != "sig":
            continue
        sc = replace(LONG, **kw)
        a = b = 0
        for s in SYMS:
            m = markets[s]
            d = [(m.m0 + e["i"]) // E.DAY for e in E.episodes(E.events(m, sc), sc.W)]
            a += sum(SAMPLES["sviluppo"][0] <= x <= SAMPLES["sviluppo"][1] for x in d)
            b += sum(SAMPLES["prova"][0] <= x <= SAMPLES["prova"][1] for x in d)
        L.append(f"{nb}: {a} / {b}")
    return "\n".join(L)


_MK = None


def _placebo_job(job):
    v, smp, trades, tc, perm, seed = job
    cand = {s: E.entry_candidates(_MK[s], *SAMPLES[smp], 15, tc.delay) for s in SYMS}
    obs, p, st = E.placebo_random_entries(_MK, trades, cand, tc, B=perm, seed=seed, match=True)
    _, p_lib, st_lib = E.placebo_random_entries(_MK, trades, cand, tc, B=perm, seed=seed + 5, match=False)
    med = (lambda x: float(np.nanmedian(x)) if len(trades) else float("nan"))
    return v, smp, obs, p, med(st), p_lib, med(st_lib)


def main():
    global _MK
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--fase2", action="store_true")
    g.add_argument("--sintetico", action="store_true")
    g.add_argument("--conteggio", action="store_true")
    ap.add_argument("--perm", type=int, default=2000)
    ap.add_argument("--effetto", type=float, default=0.01)
    ap.add_argument("--proc", type=int, default=4)
    args = ap.parse_args()
    t0 = time.time()
    if args.fase2 and not git_clean():
        sys.exit("fase 2 bloccata: PREREG.md e codice devono essere committati e invariati")
    if args.fase2 and args.perm < 2000:
        sys.exit("fase 2: servono almeno 2.000 permutazioni")
    markets = load(args)
    _MK = markets
    print(f"caricamento {time.time()-t0:.0f} s", flush=True)
    if args.conteggio:
        txt = conteggio(markets)
        print(txt)
        with open(os.path.join(HERE, "conteggio_eventi.txt"), "w") as f:
            f.write(txt + "\n")
        return
    out = os.path.join(SCRATCH, "ab_sint") if args.sintetico else HERE
    os.makedirs(out, exist_ok=True)
    lines = [f"assorbimento · {'SINTETICO' if args.sintetico else 'dati reali Binance (perp UM + spot)'} · fine dati "
             f"{ds(END)} · permutazioni {args.perm} · ritardo primario {PRIMARY_DELAY} min"]

    def trades_for(sc, tc):
        tr, cnt = [], {}
        for s in SYMS:
            t, c = E.run_variant(markets[s], sc, tc)     # eventi in cache con chiave (asset, SigCfg intero)
            tr += t
            for k, n in c.items():
                cnt[k] = cnt.get(k, 0) + n
        return sorted(tr, key=lambda t: t["t_in"]), cnt

    def sub(tr, smp, syms=SYMS):
        a, b = SAMPLES[smp]
        return [t for t in tr if a <= t["day"] <= b and t["asset"] in syms]

    def met(tr, smp, syms=SYMS):
        return E.metrics(sub(tr, smp, syms), *SAMPLES[smp])

    allv = {**VARIANTS, **CONTROLS}
    full, esiti = {}, {}
    for v, (sc, tc) in allv.items():
        for d in DELAYS:
            for sl in (BASE_SLIP, STRESS_SLIP):
                full[(v, d, sl)], c = trades_for(sc, replace(tc, delay=d, slip=sl))
                if d == PRIMARY_DELAY and sl == BASE_SLIP:
                    esiti[v] = c
    print(f"trade {time.time()-t0:.0f} s", flush=True)

    rows = []
    for (v, d, sl), tr in full.items():
        for acct, ss in (("BTC+ETH", SYMS), ("BTC", ["BTCUSDT"]), ("ETH", ["ETHUSDT"])):
            for smp in SAMPLES:
                m = met(tr, smp, ss)
                rows.append(dict(var=v, ritardo=d, slip=sl, conto=acct, campione=smp, **{k: m[k] for k in (
                    "n", "per_anno", "final", "ret", "cagr", "dd", "mar", "wr", "pf", "meanR", "target", "stop",
                    "tempo", "capped", "fundR", "costR", "dist")}))
    with open(os.path.join(out, "varianti.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    idx = {(r["var"], r["ritardo"], r["slip"], r["campione"], r["conto"]): r for r in rows}

    def get(v, d, sl, smp, acct="BTC+ETH"):
        return idx[(v, d, sl, smp, acct)]

    # --- placebo (a) ingressi casuali (in parallelo, semi fissi); (b)/(c) la condizione aggiunge?
    jobs = []
    for n, v in enumerate(VARIANTS):
        tc1 = replace(VARIANTS[v][1], delay=PRIMARY_DELAY, slip=BASE_SLIP)
        for k, smp in enumerate(("sviluppo", "prova")):
            jobs.append((v, smp, sub(full[(v, PRIMARY_DELAY, BASE_SLIP)], smp), tc1, args.perm, 20261212 + 10 * n + k))
    jobs.sort(key=lambda j: -len(j[2]))
    if args.proc > 1:
        with mp.get_context("fork").Pool(args.proc) as pool:
            res = pool.map(_placebo_job, jobs, chunksize=1)
    else:
        res = [_placebo_job(j) for j in jobs]
    plac = {(v, smp): (obs, p, med, pl, ml) for v, smp, obs, p, med, pl, ml in res}
    print(f"placebo (a) {time.time()-t0:.0f} s", flush=True)
    hp = {smp: E.holm({v: plac[(v, smp)][1] for v in VARIANTS}) for smp in ("sviluppo", "prova")}
    prow, pmech = [], {}
    for v in VARIANTS:
        for smp in ("sviluppo", "prova"):
            tr = sub(full[(v, PRIMARY_DELAY, BASE_SLIP)], smp)
            diff = pb = float("nan")
            nctl = 0
            if v in MECH:
                ctl = sub(full[(MECH[v], PRIMARY_DELAY, BASE_SLIP)], smp)
                nctl = len(ctl)
                diff, pb, _ = E.placebo_labels(tr, ctl, B=args.perm)
            pmech[(v, smp)] = pb
            obs, p, med, p_lib, med_lib = plac[(v, smp)]
            prow.append(dict(var=v, campione=smp, n=len(tr), R_oss=obs, mediana_placebo=med, p_a=p,
                             p_a_holm=hp[smp][v], mediana_placebo_libero=med_lib, p_a_libero=p_lib, controllo=MECH.get(v, ""), n_controllo=nctl,
                             diff_R_controllo=diff, p_meccanismo=pb))
    with open(os.path.join(out, "placebo.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(prow[0])); w.writeheader(); w.writerows(prow)

    # --- senza i migliori, anni, vicini, verdetti
    vic_rows, year_rows, verd_rows = [], [], []
    a0 = SAMPLES["sviluppo"][0]
    for v, (sc, tc) in VARIANTS.items():
        tr1 = full[(v, PRIMARY_DELAY, BASE_SLIP)]
        wb = {}
        for smp in ("sviluppo", "prova", "dal2021"):
            wb[smp], _ = E.without_best(sub(tr1, smp), *SAMPLES[smp], k=3)
            wb[smp + "_1"], _ = E.without_best(sub(tr1, smp), *SAMPLES[smp], k=1)
        yt = E.year_table(tr1, a0, END)
        for y, r in yt.items():
            year_rows.append(dict(var=v, anno=y, n=r["n"], ret=r["ret"], dd=r["dd"]))
        yr = [r["ret"] for r in yt.values()]
        comp_wo_best = float(np.prod([1 + x for x in sorted(yr)[:-1]]) - 1) if len(yr) > 1 else float("nan")
        mfull = E.metrics(tr1, a0, END)
        okn, app = 0, 0
        tc1 = replace(tc, delay=PRIMARY_DELAY, slip=BASE_SLIP)
        for nb, (kind, kw) in NEIGHBORS.items():
            if not applicable(nb, tc):
                continue
            app += 1
            trn, _ = trades_for(replace(sc, **kw), tc1) if kind == "sig" else trades_for(sc, replace(tc1, **kw))
            res = {smp: met(trn, smp) for smp in ("sviluppo", "prova", "dal2021")}
            good = all(res[smp]["ret"] > 0 and res[smp]["pf"] >= 1.2 for smp in ("sviluppo", "prova"))
            okn += int(good)
            vic_rows.append(dict(var=v, vicino=nb, conta_per_C7=True, buono=good,
                                 **{f"{k}_{smp}": res[smp][k] for smp in res for k in ("n", "ret", "dd", "pf", "meanR")}))
        for nb, kw in EXIT_NEIGHBORS.items():
            trn, _ = trades_for(sc, replace(tc1, **kw))
            res = {smp: met(trn, smp) for smp in ("sviluppo", "prova", "dal2021")}
            good = all(res[smp]["ret"] > 0 and res[smp]["pf"] >= 1.2 for smp in ("sviluppo", "prova"))
            vic_rows.append(dict(var=v, vicino=nb, conta_per_C7=False, buono=good,
                                 **{f"{k}_{smp}": res[smp][k] for smp in res for k in ("n", "ret", "dd", "pf", "meanR")}))
        r = {(smp, d): get(v, d, BASE_SLIP, smp) for smp in ("sviluppo", "prova") for d in DELAYS}
        stress = get(v, PRIMARY_DELAY, STRESS_SLIP, "prova")
        C1 = all(r[k]["ret"] > 0 for k in r) and stress["ret"] > 0
        C2 = r[("prova", PRIMARY_DELAY)]["n"] >= 50
        C3 = hp["prova"][v] < 0.05 and hp["sviluppo"][v] < 0.05
        C4 = wb["sviluppo"]["ret"] > 0 and wb["prova"]["ret"] > 0
        C5 = all(r[(smp, PRIMARY_DELAY)]["ret"] > 0 and r[(smp, PRIMARY_DELAY)]["pf"] >= 1.2
                 for smp in ("sviluppo", "prova"))
        C6 = comp_wo_best > 0
        C7 = okn >= math.ceil(0.75 * app)
        C8 = all(get(v, PRIMARY_DELAY, BASE_SLIP, smp, acct)["ret"] > 0
                 for smp in ("sviluppo", "prova") for acct in ("BTC", "ETH"))
        mech = (all(pmech[(v, smp)] < 0.05 for smp in ("sviluppo", "prova")) if v in MECH else None)
        if C1 and C2 and C3 and C4 and C5 and C6 and C7 and C8 and mech is not False:
            verdict = "passa" if v in MECH else "passa (controllo: non è l'assorbimento)"
        elif C1 and C4 and C5 and C6 and C8:
            verdict = "resta ipotesi"      # manca solo potenza (C2, C3), vicini (C7) o meccanismo
        else:
            verdict = "respinta"
        dd_tr = [t for t in tr1 if mfull["dd_from"] <= t["day"] <= mfull["dd_to"]]
        worst = min(dd_tr, key=lambda t: t["R"]) if dd_tr else None
        verd_rows.append(dict(var=v, C1=C1, C2=C2, C3=C3, C4=C4, C5=C5, C6=C6, C7=C7, C8=C8, meccanismo=mech,
                              vicini_buoni=f"{okn}/{app}", verdetto=verdict,
                              holm_svil=hp["sviluppo"][v], holm_prova=hp["prova"][v],
                              senza3_svil=wb["sviluppo"]["ret"], senza3_prova=wb["prova"]["ret"],
                              senza1_dal2021=wb["dal2021_1"]["ret"], dd_senza1_dal2021=wb["dal2021_1"]["dd"],
                              anni_senza_migliore=comp_wo_best, dd_da=ds(mfull["dd_from"]), dd_a=ds(mfull["dd_to"]),
                              trade_peggiore_nel_dd=(f"{ds(worst['day'])} {worst['asset']} R {worst['R']:+.2f}"
                                                     if worst else "")))
        print(f"vicini/criteri {v} {time.time()-t0:.0f} s", flush=True)
    for name, rr in (("vicini.csv", vic_rows), ("anni.csv", year_rows), ("verdetti.csv", verd_rows)):
        with open(os.path.join(out, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
    keys = ["asset", "side", "reason", "entry", "stop", "target", "exit", "R", "fees", "funding", "z", "r_win",
            "r_att", "d_atr", "dist_pct", "capped"]
    for v in allv:
        with open(os.path.join(out, f"trade_{v}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["evento_utc", "ingresso_utc", "uscita_utc"] + keys)
            for t in full[(v, PRIMARY_DELAY, BASE_SLIP)]:
                w.writerow([str(np.datetime64(t["t_ev"], "m")), str(np.datetime64(t["t_in"], "m")),
                            str(np.datetime64(t["t_out"], "m"))] +
                           [round(t[k], 6) if isinstance(t[k], float) else t[k] for k in keys])

    # --- testo
    lines.append(f"\n== Tabella standard dal 01/01/2021 (10.000 $, rischio 1%, BTC+ETH, ritardo {PRIMARY_DELAY}, costi base)")
    for v in allv:
        lines.append(f"{v} " + fmt(get(v, PRIMARY_DELAY, BASE_SLIP, "dal2021")))
    for s in SYMS:
        b = buy_hold(markets[s], dn("2021-01-01"), END)
        lines.append(f"B&H {s} dal 2021: fin {b['final']:.0f} ret {b['ret']*100:.1f}% DD {b['dd']*100:.1f}% MAR {b['mar']:.2f}")
    lines.append("W3.2 in uso dal 2021 (RESEARCH.md, non ricalcolata): 78.474 $, DD -21,1%, WR 92%")
    lines.append("Lezione 144, V2 squeeze ride: sviluppo +15% PF 1,28, prova +1% PF 1,04 (respinta). "
                 "Lezione 145, V3 failed breakout short: dal 2021 12.073 $ (+20,7%), DD -4,9%, 76 trade (resta ipotesi).")
    for smp in ("sviluppo", "prova", "2021-23", "2024-oggi"):
        lines.append(f"\n== {smp} · ritardi {DELAYS} costi base, e ritardo {PRIMARY_DELAY} stress (BTC+ETH)")
        for v in allv:
            for d in DELAYS:
                lines.append(f"{v} d{d:<2} " + fmt(get(v, d, BASE_SLIP, smp)))
            lines.append(f"{v} d{PRIMARY_DELAY} stress " + fmt(get(v, PRIMARY_DELAY, STRESS_SLIP, smp)))
    lines.append(f"\n== Per asset (stessi parametri), ritardo {PRIMARY_DELAY} base")
    for smp in ("sviluppo", "prova", "dal2021"):
        for v in allv:
            for acct in ("BTC", "ETH"):
                lines.append(f"{smp} {v} {acct} " + fmt(get(v, PRIMARY_DELAY, BASE_SLIP, smp, acct)))
    lines.append("\n== Esiti degli eventi (tutto il periodo, ritardo 1, costi base)")
    for v in allv:
        lines.append(f"{v}: " + ", ".join(f"{k} {n}" for k, n in sorted(esiti[v].items())))
    lines.append(f"\n== Placebo (a) ingressi casuali a pari volatilità, Holm m = {len(VARIANTS)} per campione; meccanismo (b)/(c) contro il controllo")
    for r in prow:
        lines.append(f"{r['var']} {r['campione']}: n {r['n']} R {r['R_oss']:+.3f} mediana placebo "
                     f"{r['mediana_placebo']:+.3f} p_a {r['p_a']:.4f} holm {r['p_a_holm']:.4f} (senza pari volatilità: mediana "
                     f"{r['mediana_placebo_libero']:+.3f} p {r['p_a_libero']:.4f}) | contro "
                     f"{r['controllo'] or '-'} (n {r['n_controllo']}): diff R {r['diff_R_controllo']:+.3f} "
                     f"p {r['p_meccanismo']:.4f}")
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
