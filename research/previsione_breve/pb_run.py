"""Esecuzione dello studio research/previsione_breve (PREREG.md par. 8).

FASE 1 (questo commit): solo `onesta` e `tempi` su dati sintetici; `pb_data.py conteggi` sui dati reali.
FASE 2 (dopo il commit del PREREG): `backtest` e, se qualcosa passa, `vicini` ed `esporta`.

Uso:  python3 -I pb_run.py onesta      test di onestà (passeggiata aleatoria + controllo positivo) -> onesta.txt
      python3 -I pb_run.py tempi       tempi su dati sintetici della stessa lunghezza dei reali
      python3 -I pb_run.py backtest    FASE 2: direzione.csv, calibrazione.csv, cono.csv, conto.csv, verdetti.csv
      python3 -I pb_run.py vicini      FASE 2: vicini.csv (solo per le regole che passano)
      python3 -I pb_run.py esporta     FASE 2: modello.json (solo ciò che passa, coefficienti fino al 30/11/2026)
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pb_core as C  # noqa: E402
import pb_data as D  # noqa: E402

ASSETS = ("BTC", "ETH")
RULES_M = ("M1", "M2", "M3")
RULES_A = RULES_M + ("C",)
DESCR = ("MOM",)


# ════════════════════════════════════ un asset intero ════════════════════════════════════
def funding_events(hb: dict) -> tuple[np.ndarray, np.ndarray]:
    """Pagamenti di funding (t, tasso) ricostruiti dalla serie oraria: ogni cambio di valore all'ora con fine multipla di
    8 h. Per i dati reali si passano direttamente i pagamenti del file (run_asset li riceve)."""
    te = hb["t"] + 60
    m = (te % 480 == 0) & np.isfinite(hb["fund"])
    return te[m], hb["fund"][m]


def run_asset(hb: dict, f_t=None, f_rate=None, alpha=C.ALPHA, step_days=C.STEP_DAYS, q_conf=C.Q_CONF,
              win_m2=C.WIN_M2_DAYS, with_cone=True, with_equity=True, placebo=True, lookback=None) -> dict:
    if f_t is None:
        f_t, f_rate = funding_events(hb)
    F = C.features(hb)
    out = {"A": {}, "B": {}, "E": {}}
    for H in C.HORIZONS_A:
        O = C.outcome(F, H)
        w1 = C.walk_forward_logit(F, O, None, alpha, q_conf, step_days)
        w2 = C.walk_forward_logit(F, O, win_m2, alpha, q_conf, step_days)
        dirs = C.directions(F, O, w1, w2, lookback)
        frz = {}
        for name, win in (("M1", None), ("M2", win_m2)):
            mz = C.fit_until(F, O, C.T_TEST0, win, alpha, q_conf)
            pz = C.predict_model(mz, F["X"])
            pz[~F["core"]] = np.nan
            frz[name] = (mz, pz, np.where(np.isfinite(pz), np.where(pz >= 0.5, 1.0, -1.0), 0.0))
        cell = {}
        for s, (a, b) in C.SAMPLES.items():
            mask = C.in_sample(F, O, a, b)
            res = {}
            for r in RULES_A + DESCR:
                res[r] = C.precision_cell(dirs[r], O, F, mask, placebo=placebo and r != "MOM")
            for r in RULES_M:
                res[f"{r}_vs_C"] = C.paired_vs(dirs[r], dirs["C"], O, F, mask)
            res["brier_M1"] = C.brier_cell(w1["p"], w1["clim"], O, F, mask)
            res["brier_M2"] = C.brier_cell(w2["p"], w2["clim"], O, F, mask)
            if s == "prova":
                for name, (mz, pz, dz) in frz.items():
                    res[f"congelato_{name}"] = C.precision_cell(dz, O, F, mask, placebo=False)
                    res[f"brier_congelato_{name}"] = C.brier_cell(pz, np.full(len(pz), mz["clim"]), O, F, mask)
                Xn = F["X"].copy()
                Xn[:, 4:6] = np.nan                      # dal vivo senza delta taker e OI perp: termini a 0
                pn = C.predict_model(frz["M1"][0], Xn)
                pn[~F["core"]] = np.nan
                dn = np.where(np.isfinite(pn), np.where(pn >= 0.5, 1.0, -1.0), 0.0)
                res["congelato_M1_senza_flusso"] = C.precision_cell(dn, O, F, mask, placebo=False)
                conf = np.abs(frz["M1"][1] - 0.5) >= frz["M1"][0]["tau"]
                res["congelato_M3"] = C.precision_cell(np.where(conf, frz["M1"][2], 0.0), O, F, mask, placebo=False)
            cell[s] = res
        mask_all = C.in_sample(F, O, C.T_DEV0, C.T_END)
        cell["periodi"] = {r: C.precision_cell(dirs[r], O, F, mask_all, placebo=False)["periodi"] for r in RULES_A + DESCR}
        if with_equity:
            eq = {}
            for r in RULES_A + DESCR:
                for pname, (a, b) in (("dal 2021", (C.T_DEV0, C.T_END)), ("sviluppo", C.SAMPLES["sviluppo"]),
                                      ("prova", C.SAMPLES["prova"])):
                    mk = C.in_sample(F, O, a, b)
                    tr = C.trades(dirs[r], F, O, mk, f_t=f_t, f_rate=f_rate)
                    eq[(r, pname)] = C.equity(tr, F, a, b)
            out["E"][H] = eq
        cell["coef_log"] = w1["log"]
        out["A"][H] = cell
    if with_cone:
        for H in C.HORIZONS_B:
            O = C.outcome(F, H)
            cc = {}
            for meth, reg in (("B1", False), ("B2", True)):
                wc = C.walk_forward_cone(F, O, reg, step_days)
                fz = C.cone_fit_until(F, O, C.T_TEST0, reg)
                q, rg = C.cone_apply(fz, F["rho"])
                wfz = {"q": np.where(np.isfinite(F["rho"])[:, None] & F["core"][:, None], q, np.nan), "reg": rg}
                for s, (a, b) in C.SAMPLES.items():
                    mask = C.in_sample(F, O, a, b)
                    cc[(meth, s)] = C.cone_cell(wc, O, F, mask)
                    if s == "prova":
                        cc[(meth, "congelato")] = C.cone_cell(wfz, O, F, mask)
                for pname, (a, b) in (("2021-23", (C.T_DEV0, C.T_SPLIT_ROB)), ("2024-oggi", (C.T_SPLIT_ROB, C.T_END))):
                    cc[(meth, pname)] = C.cone_cell(wc, O, F, C.in_sample(F, O, a, b))
            out["B"][H] = cc
    return out


# ════════════════════════════════════ Holm e verdetti (PREREG par. 4) ════════════════════════════════════
def holm_family(results: dict) -> dict:
    """Famiglia unica delle ipotesi direzionali, separata per campione: (M1, M2, M3, C) > 50% e (M1, M2, M3) > C,
    per H = 1, 4 e per asset. m = 28 con due asset."""
    adj = {}
    for s in C.SAMPLES:
        pv = {}
        for asset, res in results.items():
            for H in C.HORIZONS_A:
                cell = res["A"][H][s]
                for r in RULES_A:
                    pv[(asset, H, r, "prec")] = cell[r]["p"]
                for r in RULES_M:
                    pv[(asset, H, r, "vsC")] = cell[f"{r}_vs_C"]["p"]
        adj[s] = C.holm(pv)
        adj[s]["_m"] = len(pv)
    return adj


def verdicts(results: dict, adj: dict) -> list[dict]:
    rows = []
    for asset, res in results.items():
        for H in C.HORIZONS_A:
            A = res["A"][H]
            ok_rule = {}
            for r in RULES_A:
                absolute = all(C.direction_pass(A[s][r], adj[s][(asset, H, r, "prec")]) for s in C.SAMPLES)
                if r == "C":
                    ok_rule[r] = absolute
                    rows.append({"asset": asset, "H": H, "regola": r, "assoluto": absolute, "batte_C": "",
                                 "calibrato": "", "congelato": "", "passa": absolute})
                    continue
                beats = all(A[s][f"{r}_vs_C"]["delta"] > 0 and adj[s][(asset, H, r, "vsC")] < 0.05 for s in C.SAMPLES)
                bkey = "brier_M2" if r == "M2" else "brier_M1"
                calib = all(C.calibration_ok(A[s][bkey]) for s in C.SAMPLES)
                frozen = A["prova"][f"congelato_{r}"]["prec"] >= 0.53
                ok = absolute and beats and calib and frozen
                ok_rule[r] = ok
                rows.append({"asset": asset, "H": H, "regola": r, "assoluto": absolute, "batte_C": beats,
                             "calibrato": calib, "congelato": frozen, "passa": ok})
            choice = next((r for r in RULES_M if ok_rule[r]), "C" if ok_rule["C"] else None)
            rows.append({"asset": asset, "H": H, "regola": "SCELTA", "assoluto": "", "batte_C": "", "calibrato": "",
                         "congelato": "", "passa": choice or "nessuna"})
        for H in C.HORIZONS_B:
            B = res["B"][H]
            b2 = (all(C.cone_ok(B[("B2", s)], True) for s in C.SAMPLES) and C.cone_ok(B[("B2", "congelato")], True)
                  and all(B[("B2", s)]["pinball"] <= B[("B1", s)]["pinball"] for s in C.SAMPLES))
            b1 = all(C.cone_ok(B[("B1", s)], False) for s in C.SAMPLES) and C.cone_ok(B[("B1", "congelato")], False)
            rows.append({"asset": asset, "H": H, "regola": "CONO", "assoluto": f"B1 {b1} / B2 {b2}", "batte_C": "",
                         "calibrato": "", "congelato": "", "passa": "B2" if b2 else ("B1" if b1 else "nessuno")})
    return rows


# ════════════════════════════════════ test di onestà (PREREG par. 6) ════════════════════════════════════
def honesty_checks(res: dict, positive: bool, lines_info: list | None = None) -> list[tuple[str, bool]]:
    """Controlli del test di onestà. M2 (finestra mobile) su rumore puro dà probabilità troppo sicure: è un'informazione
    sulla variante, non un difetto della procedura, e va in lines_info."""
    chk = []
    lines_info = [] if lines_info is None else lines_info
    for H in C.HORIZONS_A:
        A = res["A"][H]
        for s in C.SAMPLES:
            if not positive:
                for r in RULES_A + DESCR:
                    v = A[s][r]["prec"]
                    chk.append((f"A H={H} {s} {r} precisione {v:.4f} entro 50% ± 2 punti", abs(v - 0.5) <= 0.02))
                    if r != "MOM":
                        chk.append((f"A H={H} {s} {r} non passa il criterio assoluto",
                                    not C.direction_pass(A[s][r], A[s][r]["p"])))
                for key in ("brier_M1", "brier_M2"):
                    br = A[s][key]
                    chk.append((f"A H={H} {s} {key} BSS {br['bss']:+.4f} <= +0,005", br["bss"] <= 0.005))
                    bad = C.bands_out(br)
                    if key == "brier_M1":
                        chk.append((f"A H={H} {s} {key} fasce entro la tolleranza ({len(bad)} fuori)", not bad))
                    else:
                        lines_info.append(f"A H={H} {s} {key} fasce fuori tolleranza: {len(bad)} (informativo)")
            elif H == 1:
                v = A[s]["M1"]["prec"]
                chk.append((f"POS H=1 {s} M1 precisione {v:.4f} >= 53%", v >= 0.53))
                chk.append((f"POS H=1 {s} M1 calibrato (BSS {A[s]['brier_M1']['bss']:+.4f})",
                            C.calibration_ok(A[s]["brier_M1"])))
                chk.append((f"POS H=1 {s} MOM precisione {A[s]['MOM']['prec']:.4f} <= 48%", A[s]["MOM"]["prec"] <= 0.48))
                chk.append((f"POS H=1 {s} M1 passa il criterio assoluto (p grezzo {A[s]['M1']['p']:.4f}, placebo "
                            f"{A[s]['M1']['placebo_p']:.3f}, senza le 3 settimane migliori {A[s]['M1']['senza3']:.4f})",
                            C.direction_pass(A[s]["M1"], A[s]["M1"]["p"])))
        if positive and H == 1:
            b_r1 = np.array([lg[2][1] for lg in A["coef_log"]])
            chk.append((f"POS H=1 coefficiente r1z sempre < 0 (max {b_r1.max():+.3f})", bool((b_r1 < 0).all())))
    if not positive:
        for H in C.HORIZONS_B:
            B = res["B"][H]
            for s in C.SAMPLES:
                for meth, reg in (("B1", False), ("B2", True)):
                    cc = B[(meth, s)]
                    chk.append((f"B H={H} {s} {meth} dentro {cc['dentro']:.3f} sotto10 {cc['sotto10']:.3f} "
                                f"sopra90 {cc['sopra90']:.3f} regimi "
                                f"{[round(r['dentro'], 3) for r in cc['regimi']] if reg else '-'}", C.cone_ok(cc, reg)))
    return chk


def cmd_onesta() -> int:
    lines = ["Test di onestà (PREREG par. 6): passeggiata aleatoria oraria sulla griglia 2020-01 -> 2026-11, semi 1 e 2;",
             "controllo positivo (seme 3, kappa 0,15: il rendimento dell'ora dopo ha media -0,15 x quello appena chiuso)."]
    ok_all = True
    for seed, kappa in ((1, 0.0), (2, 0.0), (3, 0.15)):
        t0 = time.time()
        hb = C.synthetic_hourly(seed=seed, kappa=kappa)
        res = run_asset(hb, with_cone=kappa == 0.0, with_equity=False)
        info: list[str] = []
        chk = honesty_checks(res, positive=kappa > 0, lines_info=info)
        bad = [c for c in chk if not c[1]]
        ok_all &= not bad
        lines.append(f"seme {seed} kappa {kappa}: {len(chk) - len(bad)}/{len(chk)} controlli ok · {time.time() - t0:.0f} s")
        for txt, ok in chk:
            lines.append(f"  {'ok ' if ok else 'NO '} {txt}")
        for txt in info:
            lines.append(f"  inf {txt}")
    lines.append("ESITO: " + ("PASSA" if ok_all else "NON PASSA"))
    with open(os.path.join(HERE, "onesta.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:2] + [l for l in lines[2:] if not l.startswith("  ok")]))
    return 0 if ok_all else 1


def cmd_tempi() -> None:
    hb = C.synthetic_hourly(seed=4)
    t0 = time.time()
    F = C.features(hb)
    t1 = time.time()
    O = C.outcome(F, 1)
    w = C.walk_forward_logit(F, O)
    t2 = time.time()
    run_asset(hb)
    t3 = time.time()
    print(f"ore {len(hb['t'])}: ingressi {t1 - t0:.1f} s, un walk-forward logistico {t2 - t1:.1f} s "
          f"({len(w['log'])} ristime), un asset completo {t3 - t2:.0f} s")


# ════════════════════════════════════ FASE 2 ════════════════════════════════════
def _require_honesty() -> None:
    p = os.path.join(HERE, "onesta.txt")
    if not os.path.exists(p) or "ESITO: PASSA" not in open(p).read():
        raise SystemExit("onesta.txt assente o non PASSA: lanciare prima `pb_run.py onesta`")


def _real_funding(asset: str) -> tuple[np.ndarray, np.ndarray]:
    f = np.load(os.path.join(D.CACHE, "build", f"{D.SYMBOLS[asset]}_funding.npz"))
    return f["t"], f["rate"]


def _fmt(v):
    if isinstance(v, float):
        return f"{v:.6g}"
    return v


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    keys = list(rows[0].keys())
    with open(os.path.join(HERE, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: _fmt(r.get(k, "")) for k in keys})


def cmd_backtest() -> None:
    _require_honesty()
    results = {}
    for asset in ASSETS:
        t0 = time.time()
        ft, fr = _real_funding(asset)
        results[asset] = run_asset(D.load_hourly(asset), ft, fr)
        print(f"{asset}: {time.time() - t0:.0f} s")
    adj = holm_family(results)
    drows, crow, brows, erows = [], [], [], []
    for asset, res in results.items():
        for H in C.HORIZONS_A:
            A = res["A"][H]
            for s in C.SAMPLES:
                for r in RULES_A + DESCR:
                    st = A[s][r]
                    drows.append({"asset": asset, "H": H, "campione": s, "regola": r, "n": st["n"], "n_ind": st["n_ind"],
                                  "precisione": st["prec"], "ic_lo": st["lo"], "ic_hi": st["hi"], "p": st["p"],
                                  "p_holm": adj[s].get((asset, H, r, "prec"), ""), "senza3": st["senza3"],
                                  "placebo_p": st.get("placebo_p", ""), "placebo_mediana": st.get("placebo_med", ""),
                                  "2021-23": A["periodi"][r]["2021-23"][0], "2024-oggi": A["periodi"][r]["2024-oggi"][0]})
                for r in RULES_M:
                    st = A[s][f"{r}_vs_C"]
                    drows.append({"asset": asset, "H": H, "campione": s, "regola": f"{r}-C", "n": st["n"],
                                  "precisione": st["delta"], "p": st["p"], "p_holm": adj[s][(asset, H, r, "vsC")]})
                if s == "prova":
                    for r in RULES_M + ("M1_senza_flusso",):
                        st = A[s][f"congelato_{r}"]
                        drows.append({"asset": asset, "H": H, "campione": s, "regola": f"{r} congelato al 31/12/2024",
                                      "n": st["n"], "n_ind": st["n_ind"], "precisione": st["prec"], "ic_lo": st["lo"],
                                      "ic_hi": st["hi"], "p": st["p"], "senza3": st["senza3"]})
                for key in ("brier_M1", "brier_M2") + (("brier_congelato_M1", "brier_congelato_M2") if s == "prova" else ()):
                    br = A[s][key]
                    for fr in br["fasce"]:
                        crow.append({"asset": asset, "H": H, "campione": s, "modello": key, "brier": br["brier"],
                                     "brier_clim": br["brier_clim"], "bss": br["bss"], **fr})
            for (r, pname), e in res["E"][H].items():
                erows.append({"asset": asset, "H": H, "regola": r, "periodo": pname, **e})
        for H in C.HORIZONS_B:
            for (meth, s), cc in res["B"][H].items():
                brows.append({"asset": asset, "H": H, "metodo": meth, "campione": s, "n_ind": cc["n_ind"],
                              "dentro": cc["dentro"], "ic_lo": cc["dentro_ic"][0], "ic_hi": cc["dentro_ic"][1],
                              "sotto10": cc["sotto10"], "sopra90": cc["sopra90"], "sotto50": cc["sotto50"],
                              "pinball": cc["pinball"],
                              "regimi": " / ".join(f"{r['dentro']:.3f}" for r in cc["regimi"])})
    write_csv("direzione.csv", drows)
    write_csv("calibrazione.csv", crow)
    write_csv("cono.csv", brows)
    write_csv("conto.csv", erows)
    vr = verdicts(results, adj)
    write_csv("verdetti.csv", vr)
    print(f"Holm m = {adj['sviluppo']['_m']} per campione")
    for r in vr:
        print(r)


NEIGHBORS_M = (("alpha 1e-4", {"alpha": 1e-4}), ("alpha 1e-2", {"alpha": 1e-2}),
               ("ristima 1 g", {"step_days": 1}), ("ristima 28 g", {"step_days": 28}))
NEIGHBORS_C = {1: (("ritorno 2 h", {"lookback": 2}), ("ritorno 3 h", {"lookback": 3}), ("ritorno 6 h", {"lookback": 6})),
               4: (("ritorno 2 h", {"lookback": 2}), ("ritorno 8 h", {"lookback": 8}), ("ritorno 12 h", {"lookback": 12}))}


def neighbors_needed(rule: str) -> int:
    return 2 if rule == "C" else 3


def cmd_vicini() -> None:
    """Solo per le regole scelte: M1/M2/M3 4 vicini (α ×0,1 e ×10, ristima ogni 1 e 28 giorni), ne servono >= 3;
    C 3 vicini (ritorno passato su altre finestre), ne servono >= 2. Stesso criterio assoluto con p grezzo < 0,05 in
    entrambi i campioni."""
    _require_honesty()
    vr = list(csv.DictReader(open(os.path.join(HERE, "verdetti.csv"))))
    chosen = [(r["asset"], int(r["H"]), r["passa"]) for r in vr if r["regola"] == "SCELTA" and r["passa"] != "nessuna"]
    rows = []
    for asset, H, rule in chosen:
        ft, fr = _real_funding(asset)
        hb = D.load_hourly(asset)
        for name, kw in (NEIGHBORS_C[H] if rule == "C" else NEIGHBORS_M):
            res = run_asset(hb, ft, fr, with_cone=False, with_equity=False, **kw)
            ok = all(C.direction_pass(res["A"][H][s][rule], res["A"][H][s][rule]["p"]) for s in C.SAMPLES)
            rows.append({"asset": asset, "H": H, "regola": rule, "vicino": name, "passa": ok,
                         **{f"prec_{s}": res["A"][H][s][rule]["prec"] for s in C.SAMPLES}})
    write_csv("vicini.csv", rows)
    for r in rows:
        print(r)


def cmd_esporta() -> None:
    """modello.json con le sole parti che passano (verdetti.csv e, per la direzione, vicini.csv), coefficienti e
    quantili stimati con tutti gli esiti noti al 01/12/2026 00:00 UTC."""
    vr = list(csv.DictReader(open(os.path.join(HERE, "verdetti.csv"))))
    vic = list(csv.DictReader(open(os.path.join(HERE, "vicini.csv")))) if os.path.exists(os.path.join(HERE, "vicini.csv")) else []
    direzione, cono = {}, {}
    for asset in ASSETS:
        hb = D.load_hourly(asset)
        F = C.features(hb)
        direzione[asset], cono[asset] = {}, {}
        for H in C.HORIZONS_A:
            rule = next((r["passa"] for r in vr if r["asset"] == asset and int(r["H"]) == H and r["regola"] == "SCELTA"), "nessuna")
            nv = sum(v["passa"] == "True" for v in vic if v["asset"] == asset and int(v["H"]) == H)
            if rule == "nessuna" or nv < neighbors_needed(rule):
                direzione[asset][f"{H}h"] = None
                continue
            O = C.outcome(F, H)
            m = C.fit_until(F, O, C.T_END, C.WIN_M2_DAYS if rule == "M2" else None) if rule != "C" else None
            direzione[asset][f"{H}h"] = C.export_direction(m, rule)
        for H in C.HORIZONS_B:
            meth = next((r["passa"] for r in vr if r["asset"] == asset and int(r["H"]) == H and r["regola"] == "CONO"), "nessuno")
            if meth == "nessuno":
                cono[asset][f"{H}h"] = None
                continue
            O = C.outcome(F, H)
            cono[asset][f"{H}h"] = C.export_cone(C.cone_fit_until(F, O, C.T_END, meth == "B2"), meth)
    meta = {"studio": "research/previsione_breve", "dati_fino_a": "2026-11-30T23:59Z",
            "creato": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())}
    with open(os.path.join(HERE, "modello.json"), "w") as f:
        f.write(C.model_json(direzione, cono, meta) + "\n")
    print(json.dumps({"direzione": {a: {h: (v or {}).get("regola") for h, v in d.items()} for a, d in direzione.items()},
                      "cono": {a: {h: (v or {}).get("metodo") for h, v in d.items()} for a, d in cono.items()}}))


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "onesta":
        return cmd_onesta()
    if cmd == "tempi":
        cmd_tempi()
        return 0
    if cmd == "backtest":
        cmd_backtest()
        return 0
    if cmd == "vicini":
        cmd_vicini()
        return 0
    if cmd == "esporta":
        cmd_esporta()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
