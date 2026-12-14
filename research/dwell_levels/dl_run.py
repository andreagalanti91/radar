"""Dwell Levels · esecuzione (PREREG.md).

  python3 -I dl_run.py --sintetico     pipeline completa su due mercati sintetici (con e senza effetto): tempi e potenza
  python3 -I dl_run.py --conteggio     dati reali: SOLO conteggi di livelli e segnali (nessuna uscita simulata, nessun esito)
  python3 -I dl_run.py --prova-pipeline  la pipeline della fase 2 su dati sintetici (uscite nello scratchpad)
  python3 -I dl_run.py --fase2         tutto (si rifiuta di partire se PREREG e codice non sono committati e invariati)

Cache dei dati (sola lettura): DL_CACHE (predefinita: la cache Binance della sessione, build/{SYM}_abs_perp.npz e
build/{SYM}_funding.npz). Cache dei livelli calcolati: DL_CACHE/dl_build/, chiave = simbolo + LevelCfg.chiave() + impronta
del file dei dati (dimensione e sha256 dell'intero file) + versione del codice dei livelli (sha256 di dl_levels.py).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import os
import subprocess
import sys
import time
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dl_engine as E  # noqa: E402
import dl_levels as dlv  # noqa: E402

CACHE = os.environ.get("DL_CACHE",
                       "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache_binance")
BUILD = os.path.join(CACHE, "build")
LVBUILD = os.path.join(CACHE, "dl_build")
SYMS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
FILES_PREREG = ["PREREG.md", "dl_levels.py", "dl_engine.py", "dl_run.py", "test_dl.py"]
OUT = HERE                 # cartella delle uscite (la prova della pipeline la sposta nello scratchpad)


def day(s: str) -> int:
    return int(np.datetime64(s, "D").astype(int))


CAMPIONI = {"sviluppo": (day("2020-02-01"), day("2024-12-31")), "prova": (day("2025-01-01"), day("2026-11-30")),
            "dal2021": (day("2021-01-01"), day("2026-11-30")), "2021-23": (day("2021-01-01"), day("2023-12-31")),
            "2024-oggi": (day("2024-01-01"), day("2026-11-30")), "tutto": (day("2020-02-01"), day("2026-11-30"))}

LV0 = dlv.LevelCfg()
SC0 = E.SigCfg()
TC0 = E.TradeCfg()
VARIANTI = {
    "V1": replace(TC0),                                                 # long e short, target L1, filtro L1 >= 1,5R
    "V2": replace(TC0, lati=(-1,)),                                     # solo short
    "V3": replace(TC0, lati=(1,)),                                      # solo long
    "V4": replace(TC0, uscita="scalini"),                               # stessi ingressi di V1, metà a L1 e metà a L2
    "V5": replace(TC0, uscita="scalini", rr_su="L2"),                   # come l'esempio: filtro su L2 >= 1,5R
    "V6": replace(TC0, rr_su=None),                                     # controllo: nessun filtro
}
DELAYS = (0, 1, 5)
D_PRIM = 1
SLIP_STRESS = 0.0005
B_A = 500          # placebo (a), livelli spostati
B_B = 2000         # placebo (b), ingressi casuali
SEED = 20261214
RHO = 0.99          # solo sintetico: probabilità di riflessione ai livelli nascosti

# vicini: (nome, LevelCfg, SigCfg, modifica di TradeCfg, indipendente?)
VICINI = [
    ("W5", replace(LV0, giorni=5), SC0, {}, True),
    ("W30", replace(LV0, giorni=30), SC0, {}, True),
    ("passo0.05", replace(LV0, passo=0.0005), SC0, {}, True),
    ("passo0.2", replace(LV0, passo=0.002), SC0, {}, True),
    ("soloTPO", replace(LV0, fonte="TPO"), SC0, {}, True),
    ("soloVP", replace(LV0, fonte="VP"), SC0, {}, True),
    ("q50", replace(LV0, percentile=50.0), SC0, {}, True),
    ("q85", replace(LV0, percentile=85.0), SC0, {}, True),
    ("dist0.5", replace(LV0, distanza=0.005), SC0, {"dist_livello": 0.005}, True),
    ("dist2", replace(LV0, distanza=0.02), SC0, {"dist_livello": 0.02}, True),
    ("tol0.2", LV0, replace(SC0, tol=0.002), {}, True),
    ("rifiuto2", LV0, replace(SC0, candele_rifiuto=2), {}, True),
    ("avvic8", LV0, replace(SC0, avvicinamento=8), {}, True),
    ("rr2", LV0, SC0, {"rr_min": 2.0}, True),                          # solo per le varianti con filtro
    ("K96", LV0, SC0, {"K": 96}, False),
    ("K384", LV0, SC0, {"K": 384}, False),
    ("margine0.25", LV0, SC0, {"margine_atr": 0.25}, False),
]


# ----------------------------------------------------------------------------------------------------------- utilità
def impronta(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 22), b""):
            h.update(blk)
    return f"{os.path.getsize(path)}_{h.hexdigest()[:16]}"


def codice_livelli() -> str:
    with open(os.path.join(HERE, "dl_levels.py"), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def livelli_cache(m: E.Market, cfg: dlv.LevelCfg, stamp: str) -> dict[int, np.ndarray]:
    os.makedirs(LVBUILD, exist_ok=True)
    f = os.path.join(LVBUILD, f"{m.sym}_{cfg.chiave()}_{stamp}_{codice_livelli()}.npz")
    if os.path.exists(f):
        z = np.load(f)
        return {int(d): z["v"][a:b] for d, a, b in zip(z["d"], z["a"], z["b"])}
    lv = E.livelli_mercato(m, cfg)
    ds = sorted(lv)
    lens = [len(lv[d]) for d in ds]
    a = np.r_[0, np.cumsum(lens)[:-1]].astype(int) if ds else np.array([], int)
    np.savez(f, d=np.array(ds, int), a=a, b=a + np.array(lens, int),
             v=np.concatenate([lv[d] for d in ds]) if ds else np.array([]))
    return lv


def carica_reali() -> tuple[dict, dict]:
    mk, st = {}, {}
    for a, s in SYMS.items():
        p = os.path.join(BUILD, f"{s}_abs_perp.npz")
        mk[a] = E.load_market(s, BUILD, a)
        st[a] = impronta(p)
    return mk, st


def tutti(tr: dict, assets=None) -> list:
    return [t for a, x in tr.items() if assets is None or a in assets for t in x]


def fmt(x, pct=False, d=2):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "n.d." if not (isinstance(x, float) and math.isinf(x)) else "inf"
    return f"{100 * x:+.1f}%" if pct else f"{x:.{d}f}"


# ----------------------------------------------------------------------------------------------------------- git
def controlla_commit() -> None:
    os.chdir(HERE)
    for f in FILES_PREREG:
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", f], capture_output=True).returncode == 0
        dirty = subprocess.run(["git", "status", "--porcelain", "--", f], capture_output=True, text=True).stdout.strip()
        if not tracked or dirty:
            sys.exit(f"--fase2 rifiutato: {f} non è committato o è modificato (lezione 132)")


# ----------------------------------------------------------------------------------------------------------- esecuzione
def esegui_varianti(mk: dict, lv: dict, cands: dict, varianti: dict, **mod) -> dict:
    """{variante: {asset: trade}} con le modifiche `mod` a TradeCfg."""
    out = {}
    for v, tc in varianti.items():
        tc = replace(tc, **mod)
        out[v] = {a: E.run_variant(mk[a], lv[a], cands[a], tc)[0] for a in mk}
    return out


def misura(tr: list, camp: str) -> dict:
    a, b = CAMPIONI[camp]
    return E.metrics(tr, a, b)


def placebo_a(mk: dict, lv: dict, B: int, varianti: dict, log=print) -> dict:
    """{variante: {campione: array di R medi}} su B ripetizioni con livelli spostati (stessi spostamenti per tutte le
    varianti dentro una ripetizione)."""
    rng = np.random.default_rng(SEED)
    res = {v: {c: np.full(B, np.nan) for c in ("sviluppo", "prova")} for v in varianti}
    t0 = time.time()
    for k in range(B):
        lvp = {a: E.sposta_livelli(lv[a], rng, LV0.giorni) for a in mk}
        cp = {a: E.scan(mk[a], lvp[a], SC0) for a in mk}
        for v, tc in varianti.items():
            tr = tutti({a: E.run_variant(mk[a], lvp[a], cp[a], tc)[0] for a in mk})
            for c in ("sviluppo", "prova"):
                lo, hi = CAMPIONI[c]
                R = [t["R"] for t in tr if lo <= t["day"] <= hi]
                res[v][c][k] = np.mean(R) if R else np.nan
        if k in (0, 9) or (k + 1) % 100 == 0:
            log(f"  placebo (a) {k + 1}/{B}  {time.time() - t0:.0f} s")
    return res


def bh(m: E.Market, lo: int, hi: int) -> dict:
    """Buy & hold 1x senza costi sulle chiusure giornaliere del perp (riferimento)."""
    d0, d1 = lo - m.day0, hi - m.day0
    cl = np.array([m.C[m.last_valid[(d + 1) * E.DAY - 1]] for d in range(d0 - 1, d1 + 1)])
    bal = 10_000 * cl[1:] / cl[0]
    yrs = (hi - lo + 1) / 365.25
    dd = E.max_dd(np.r_[10_000, bal])[0]
    cagr = (bal[-1] / 10_000) ** (1 / yrs) - 1
    return dict(final=float(bal[-1]), ret=float(bal[-1] / 1e4 - 1), dd=dd, mar=cagr / -dd)


def criteri(nome: str, r: dict) -> dict:
    """r: dizionario dei risultati della variante (vedi fase2). Ritorna C1..C8 e verdetto (PREREG par. 10)."""
    s, p = r["m"][(D_PRIM, "base", "sviluppo")], r["m"][(D_PRIM, "base", "prova")]
    C = {}
    C["C1"] = all(r["m"][(d, "base", c)]["ret"] > 0 for d in DELAYS for c in ("sviluppo", "prova")) and \
        r["m"][(D_PRIM, "stress", "prova")]["ret"] > 0
    C["C2"] = p["n"] >= 50
    C["C3"] = all(r["holm"][(pl, c)] < 0.05 for pl in ("a", "b") for c in ("sviluppo", "prova"))
    C["C4"] = r["wb3"]["sviluppo"]["ret"] > 0 and r["wb3"]["prova"]["ret"] > 0
    C["C5"] = s["pf"] >= 1.2 and p["pf"] >= 1.2
    C["C6"] = r["senza_anno"] > 0
    C["C7"] = all(r["asset"][(a, c)]["ret"] > 0 and r["asset"][(a, c)]["pf"] >= 1.1 for a in SYMS
                  for c in ("sviluppo", "prova"))
    C["C8"] = r["vicini_ok"] >= 0.75
    base = s["ret"] > 0 and p["ret"] > 0 and s["pf"] >= 1.2 and p["pf"] >= 1.2
    if all(C.values()):
        v = "passa"
    elif base and C["C1"] and C["C4"] and C["C6"] and C["C7"]:
        v = "resta ipotesi"
    else:
        v = "respinta"
    C["verdetto"] = v
    return C


def fase2() -> None:
    controlla_commit()
    T0 = time.time()
    mk, stamp = carica_reali()
    print(f"dati caricati {time.time() - T0:.0f} s; impronte {stamp}")
    pipeline(mk, stamp)


def prova_pipeline() -> None:
    """Tutta la pipeline della fase 2 (varianti, ritardi, placebo, Holm, vicini, criteri, file) su due mercati SINTETICI di
    500 giorni, con poche ripetizioni e campioni accorciati; uscite nello scratchpad, mai nella cartella dello studio."""
    global OUT, CAMPIONI, B_A, B_B
    OUT = os.path.join(CACHE, "dl_prova_pipeline")
    os.makedirs(OUT, exist_ok=True)
    d0 = 18262
    CAMPIONI = {"sviluppo": (d0 + 31, d0 + 299), "prova": (d0 + 300, d0 + 499), "dal2021": (d0 + 100, d0 + 499),
                "2021-23": (d0 + 100, d0 + 299), "2024-oggi": (d0 + 300, d0 + 499), "tutto": (d0 + 31, d0 + 499)}
    B_A, B_B = 5, 20
    mk = {"BTC": E.synthetic_market("BTC", 500, seed=21, rho=RHO, sticky=0.4),
          "ETH": E.synthetic_market("ETH", 500, seed=22)}
    pipeline(mk, {"BTC": "sint21", "ETH": "sint22"})


def pipeline(mk: dict, stamp: dict) -> None:
    T0 = time.time()
    out = []
    log = lambda s: (print(s), out.append(s))
    log(f"impronte dei dati {stamp}; B_A {B_A}, B_B {B_B}")
    lv = {a: livelli_cache(mk[a], LV0, stamp[a]) for a in mk}
    cands = {a: E.scan(mk[a], lv[a], SC0) for a in mk}
    log(f"livelli e segnali {time.time() - T0:.0f} s")
    R = {v: dict(m={}, asset={}, trades=None) for v in VARIANTI}
    for d in DELAYS:
        for costo, mod in (("base", {}), ("stress", {"slip": SLIP_STRESS})):
            if costo == "stress" and d != D_PRIM:
                continue
            trv = esegui_varianti(mk, lv, cands, VARIANTI, delay=d, **mod)
            for v, tr in trv.items():
                for c in CAMPIONI:
                    R[v]["m"][(d, costo, c)] = misura(tutti(tr), c)
                if d == D_PRIM and costo == "base":
                    R[v]["trades"] = tr
                    for a in SYMS:
                        for c in CAMPIONI:
                            R[v]["asset"][(a, c)] = misura(tr[a], c)
    for v in VARIANTI:
        tr = tutti(R[v]["trades"])
        R[v]["wb3"] = {c: E.without_best(tr, *CAMPIONI[c], k=3) for c in CAMPIONI}
        R[v]["wb1"] = {c: E.without_best(tr, *CAMPIONI[c], k=1) for c in CAMPIONI}
        R[v]["anni"] = E.year_table(tr, *CAMPIONI["tutto"])
        R[v]["senza_anno"] = E.senza_anno_migliore(R[v]["anni"])
    log(f"varianti {time.time() - T0:.0f} s")
    # placebo (b)
    for v, tc in VARIANTI.items():
        R[v]["pb"] = {}
        for c in ("sviluppo", "prova"):
            lo, hi = CAMPIONI[c]
            cand = {a: E.entry_candidates(mk[a], lo, hi) for a in mk}
            tr = [t for t in tutti(R[v]["trades"]) if lo <= t["day"] <= hi]
            obs, p, st = E.placebo_ingressi(mk, tr, cand, tc, B=B_B, seed=SEED + 1)
            R[v]["pb"][c] = (obs, p, float(np.nanmedian(st)) if len(st) else float("nan"))
    log(f"placebo (b) {time.time() - T0:.0f} s")
    pa = placebo_a(mk, lv, B_A, VARIANTI, log)
    for v in VARIANTI:
        R[v]["pa"] = {}
        for c in ("sviluppo", "prova"):
            obs = R[v]["m"][(D_PRIM, "base", c)]["meanR"]
            R[v]["pa"][c] = (obs, E.p_placebo(obs, pa[v][c]), float(np.nanmedian(pa[v][c])))
    log(f"placebo (a) {time.time() - T0:.0f} s")
    for pl in ("a", "b"):
        for c in ("sviluppo", "prova"):
            h = E.holm({v: R[v]["p" + pl][c][1] for v in VARIANTI})
            for v in VARIANTI:
                R[v].setdefault("holm", {})[(pl, c)] = h[v]
    # vicini
    vic_rows = []
    cache_sc = {}
    for nome, lc, sc, mod, indip in VICINI:
        lvn = {a: livelli_cache(mk[a], lc, stamp[a]) for a in mk}
        key = (lc, sc)
        if key not in cache_sc:
            cache_sc[key] = {a: E.scan(mk[a], lvn[a], sc) for a in mk}
        for v, tc in VARIANTI.items():
            if nome == "rr2" and tc.rr_su is None:
                continue
            tr = tutti({a: E.run_variant(mk[a], lvn[a], cache_sc[key][a], replace(tc, **mod))[0] for a in mk})
            ms, mp = misura(tr, "sviluppo"), misura(tr, "prova")
            ok = ms["ret"] > 0 and mp["ret"] > 0 and ms["pf"] >= 1.1 and mp["pf"] >= 1.1
            vic_rows.append(dict(variante=v, vicino=nome, indipendente=indip, n_svil=ms["n"], ret_svil=ms["ret"],
                                 pf_svil=ms["pf"], n_prova=mp["n"], ret_prova=mp["ret"], pf_prova=mp["pf"], ok=ok))
        log(f"  vicino {nome} {time.time() - T0:.0f} s")
    for v in VARIANTI:
        rows = [r for r in vic_rows if r["variante"] == v and r["indipendente"]]
        R[v]["vicini_ok"] = sum(r["ok"] for r in rows) / len(rows) if rows else float("nan")
        R[v]["crit"] = criteri(v, R[v])
    scrivi(R, vic_rows, mk, log)
    log(f"fine {time.time() - T0:.0f} s")
    with open(os.path.join(OUT, "risultati.txt"), "w") as f:
        f.write("\n".join(out) + "\n")


def scrivi(R: dict, vic_rows: list, mk: dict, log) -> None:
    with open(os.path.join(OUT, "varianti.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "ritardo", "costi", "campione", "trade", "finale", "rend", "cagr", "dd", "mar", "wr", "pf",
                    "R_netto", "R_lordo", "quota_T1", "stop", "tempo", "costiR", "fundingR", "dist_stop"])
        for v in R:
            for (d, c, cp), x in sorted(R[v]["m"].items()):
                w.writerow([v, d, c, cp, x["n"], round(x["final"], 2), x["ret"], x["cagr"], x["dd"], x["mar"], x["wr"],
                            x["pf"], x["meanR"], x["lordoR"], x["t1"], x["stop"], x["tempo"], x["costR"], x["fundR"],
                            x["dist"]])
            for (a, cp), x in sorted(R[v]["asset"].items()):
                w.writerow([v + "_" + a, D_PRIM, "base", cp, x["n"], round(x["final"], 2), x["ret"], x["cagr"], x["dd"],
                            x["mar"], x["wr"], x["pf"], x["meanR"], x["lordoR"], x["t1"], x["stop"], x["tempo"],
                            x["costR"], x["fundR"], x["dist"]])
    with open(os.path.join(OUT, "anni.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "anno", "rend", "trade", "dd"])
        for v in R:
            for y, x in R[v]["anni"].items():
                w.writerow([v, y, x["ret"], x["n"], x["dd"]])
    with open(os.path.join(OUT, "placebo.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "placebo", "campione", "R_oss", "p", "p_holm", "mediana_placebo"])
        for v in R:
            for pl in ("a", "b"):
                for c in ("sviluppo", "prova"):
                    o, p, med = R[v]["p" + pl][c]
                    w.writerow([v, pl, c, o, p, R[v]["holm"][(pl, c)], med])
    with open(os.path.join(OUT, "vicini.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(vic_rows[0]))
        w.writeheader()
        w.writerows(vic_rows)
    with open(os.path.join(OUT, "verdetti.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "vicini_ok", "senza3_svil", "senza3_prova",
                    "senza_anno_migliore", "verdetto"])
        for v in R:
            c = R[v]["crit"]
            w.writerow([v] + [c[k] for k in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8")] +
                       [R[v]["vicini_ok"], R[v]["wb3"]["sviluppo"]["ret"], R[v]["wb3"]["prova"]["ret"],
                        R[v]["senza_anno"], c["verdetto"]])
    for v in R:
        with open(os.path.join(OUT, f"trade_{v}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            cols = ["asset", "t_in", "t_out", "side", "level", "entry", "stop", "targets", "rr1", "rr2", "reason", "R",
                    "R_lordo", "fees", "funding", "capped"]
            w.writerow(cols)
            for t in sorted(tutti(R[v]["trades"]), key=lambda x: x["t_in"]):
                w.writerow([t[c] if c not in ("t_in", "t_out") else str(np.datetime64(int(t[c]), "m")) for c in cols])
    lo, hi = CAMPIONI["dal2021"]
    log("\nDal 01/01/2021 al 30/11/2026, 10.000 $, rischio 1%, ritardo 1, costi base:")
    log("| | Capitale finale | Rendimento | DD giornaliero | MAR | Trade | WR | PF | R netto | R lordo |")
    for v in R:
        x = R[v]["m"][(D_PRIM, "base", "dal2021")]
        log(f"| {v} | {x['final']:,.0f} $ | {fmt(x['ret'], True)} | {fmt(x['dd'], True)} | {fmt(x['mar'])} | {x['n']} | "
            f"{fmt(x['wr'], True)} | {fmt(x['pf'])} | {fmt(x['meanR'])} | {fmt(x['lordoR'])} |")
    for a in mk:
        b = bh(mk[a], lo, hi)
        log(f"| B&H {a} | {b['final']:,.0f} $ | {fmt(b['ret'], True)} | {fmt(b['dd'], True)} | {fmt(b['mar'])} | | | | | |")
    log("| W3.2 (RESEARCH.md, non ricalcolata) | 78.474 $ | +684,7% | −21,1% | | 13 | 92% | | | |")
    log("\nVerdetti: " + ", ".join(f"{v} {R[v]['crit']['verdetto']}" for v in R))


# ----------------------------------------------------------------------------------------------------------- sintetico
def sintetico(B_a: int = 100, B_b: int = 500, days: int = 700) -> None:
    """Due mercati sintetici: 'BTC' con livelli nascosti appiccicosi e riflettenti (effetto), 'ETH' passeggiata casuale.
    Stessa pipeline della fase 2 (varianti, placebo a e b, Holm) su campioni ridotti; stampa tempi e risultati SINTETICI."""
    T0 = time.time()
    mk = {"BTC": E.synthetic_market("BTC", days, seed=11, rho=RHO, sticky=0.4),
          "ETH": E.synthetic_market("ETH", days, seed=12)}
    print(f"generazione {time.time() - T0:.1f} s")
    t = time.time()
    lv = {a: E.livelli_mercato(mk[a], LV0) for a in mk}
    print(f"livelli primari {time.time() - t:.1f} s ({days} giorni per asset)")
    t = time.time()
    cands = {a: E.scan(mk[a], lv[a], SC0) for a in mk}
    print(f"scansione {time.time() - t:.2f} s, candidati {[len(c) for c in cands.values()]}")
    d0 = min(m.day0 for m in mk.values())
    meta = d0 + days // 2
    camp = {"sviluppo": (d0 + 11, meta - 1), "prova": (meta, d0 + days - 1)}
    t = time.time()
    trv = esegui_varianti(mk, lv, cands, VARIANTI)
    print(f"6 varianti {time.time() - t:.2f} s")
    for v, tr in trv.items():
        for a in mk:
            x = E.metrics(tr[a], d0 + 11, d0 + days - 1)
            print(f"  {v} {a}: trade {x['n']}, R netto {fmt(x['meanR'])}, lordo {fmt(x['lordoR'])}, quota T1 "
                  f"{fmt(x['t1'], True)}, a tempo {fmt(x['tempo'], True)}")
    t = time.time()
    res = {(a, v): {c: np.full(B_a, np.nan) for c in camp} for a in mk for v in VARIANTI}
    rng = np.random.default_rng(SEED)
    for k in range(B_a):
        lvp = {a: E.sposta_livelli(lv[a], rng, LV0.giorni) for a in mk}
        cp = {a: E.scan(mk[a], lvp[a], SC0) for a in mk}
        for v, tc in VARIANTI.items():
            for a in mk:
                tr = E.run_variant(mk[a], lvp[a], cp[a], tc)[0]
                for c, (lo, hi) in camp.items():
                    Rr = [x["R"] for x in tr if lo <= x["day"] <= hi]
                    res[(a, v)][c][k] = np.mean(Rr) if Rr else np.nan
    ta = (time.time() - t) / B_a / len(mk)
    print(f"placebo (a): {ta:.2f} s per ripetizione e asset ({days} giorni)")
    t = time.time()
    for a, nome in (("BTC", "con effetto"), ("ETH", "senza effetto")):
        pv = {}
        for c, (lo, hi) in camp.items():
            cand = {a: E.entry_candidates(mk[a], lo, hi)}
            for v, tc in VARIANTI.items():
                tr = [x for x in trv[v][a] if lo <= x["day"] <= hi]
                obs_b, p_b, _ = E.placebo_ingressi({a: mk[a]}, tr, cand, tc, B=B_b, seed=SEED + 1)
                obs_a = float(np.mean([x["R"] for x in tr])) if tr else float("nan")
                pv[(v, c)] = (len(tr), obs_a, E.p_placebo(obs_a, res[(a, v)][c]), p_b)
        for c in camp:
            ha = E.holm({v: pv[(v, c)][2] for v in VARIANTI})
            hb = E.holm({v: pv[(v, c)][3] for v in VARIANTI})
            for v in VARIANTI:
                n, o, pa, pb = pv[(v, c)]
                print(f"  {a} sintetico ({nome}) {c} {v}: n {n}, R {fmt(o)}, p(a) {fmt(pa, d=3)} Holm {fmt(ha[v], d=3)}, "
                      f"p(b) {fmt(pb, d=3)} Holm {fmt(hb[v], d=3)}")
    tb = time.time() - t
    print(f"placebo (b): {tb:.1f} s per {B_b} ripetizioni x 6 varianti x 2 campioni x 2 asset")
    nd_real = 2526
    print(f"stima fase 2 (2 asset x {nd_real} giorni): placebo (a) {B_A} rip. ~{ta * 2 * nd_real / days * B_A / 60:.0f} min")
    print(f"totale {time.time() - T0:.0f} s")


# ----------------------------------------------------------------------------------------------------------- conteggio
def conteggio() -> None:
    """Dati reali: livelli per giorno, distanze, segnali di rifiuto e filtri geometrici. NESSUNA uscita simulata, nessun
    prezzo successivo alla decisione letto (niente ingresso, niente esito)."""
    T0 = time.time()
    mk, stamp = carica_reali()
    righe = [f"Conteggio eventi Dwell Levels (dati reali, nessun esito), dati {stamp}", ""]
    tl = time.time()
    lv = {a: livelli_cache(mk[a], LV0, stamp[a]) for a in mk}
    righe.append(f"livelli primari: {time.time() - tl:.0f} s (BTC + ETH, dalla cache se già calcolati)")
    for a in mk:
        m = mk[a]
        ds = sorted(lv[a])
        nl = np.array([len(lv[a][d]) for d in ds])
        gaps = np.concatenate([np.diff(np.log(lv[a][d])) for d in ds if len(lv[a][d]) > 1])
        righe.append(f"{a}: giorni con livelli {len(ds)}, livelli/giorno mediana {np.median(nl):.0f} "
                     f"(10°–90° {np.percentile(nl, 10):.0f}–{np.percentile(nl, 90):.0f}), distanza fra livelli adiacenti "
                     f"mediana {100 * np.expm1(np.median(gaps)):.2f}% (10°–90° {100 * np.expm1(np.percentile(gaps, 10)):.2f}–"
                     f"{100 * np.expm1(np.percentile(gaps, 90)):.2f}%)")
        righe.append(f"{a}: minuti presenti {int((~np.isnan(m.C)).sum())} su {m.n}; barre 15m valide "
                     f"{int((~np.isnan(m.Cb)).sum())} su {m.nb}")
        c = E.scan(m, lv[a], SC0)
        anni: dict = {}
        dist_stop, rr1s = [], []
        for x in c:
            y = int(np.datetime64(int(x["day"]), "D").astype("datetime64[Y]").astype(int)) + 1970
            r = anni.setdefault(y, dict(short=0, long=0, amb=0, geo=0, rr1=0, rr2=0, rr1_s=0, rr1_l=0))
            if x["ambiguo"]:
                r["amb"] += 1
                continue
            r["short" if x["side"] < 0 else "long"] += 1
            b = x["b_dec"]
            g = E.geometria(lv[a][x["day"]], x["level"], x["side"], float(m.Cb[b]), float(m.atr15[b]), TC0.margine_atr)
            if not (np.isfinite(g["stop"]) and np.isfinite(g["t1"]) and x["side"] * (x["reach"] - g["stop"]) > 0):
                continue
            r["geo"] += 1
            dist_stop.append(x["side"] * (float(m.Cb[b]) - g["stop"]) / float(m.Cb[b]))
            rr1s.append(g["rr1"])
            if g["rr1"] >= 1.5:
                r["rr1"] += 1
                r["rr1_s" if x["side"] < 0 else "rr1_l"] += 1
            if np.isfinite(g["rr2"]) and g["rr2"] >= 1.5:
                r["rr2"] += 1
        if dist_stop:
            ds_, rr_ = np.array(dist_stop), np.array(rr1s)
            righe.append(f"{a}: alla decisione (rifiuti con stop e target) distanza dello stop dalla chiusura mediana "
                         f"{100 * np.median(ds_):.2f}% (10°–90° {100 * np.percentile(ds_, 10):.2f}–"
                         f"{100 * np.percentile(ds_, 90):.2f}%), RR(L1) mediano {np.median(rr_):.2f}, costo di un giro "
                         f"(0,14% del nozionale) circa {0.0014 / np.median(ds_):.3f} R")
        righe.append(f"{a} per anno: rifiuti short / long / ambigui | con stop e target | RR(L1) >= 1,5 (short/long) | "
                     f"RR(L2) >= 1,5")
        for y in sorted(anni):
            r = anni[y]
            righe.append(f"  {y}: {r['short']} / {r['long']} / {r['amb']} | {r['geo']} | {r['rr1']} ({r['rr1_s']}/"
                         f"{r['rr1_l']}) | {r['rr2']}")
    righe.append(f"tempo totale {time.time() - T0:.0f} s")
    print("\n".join(righe))
    with open(os.path.join(HERE, "conteggio_eventi.txt"), "w") as f:
        f.write("\n".join(righe) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sintetico", action="store_true")
    g.add_argument("--conteggio", action="store_true")
    g.add_argument("--fase2", action="store_true")
    g.add_argument("--prova-pipeline", action="store_true")
    a = ap.parse_args()
    if a.sintetico:
        sintetico()
    elif a.prova_pipeline:
        prova_pipeline()
    elif a.conteggio:
        conteggio()
    else:
        fase2()
