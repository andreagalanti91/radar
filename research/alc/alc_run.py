"""Studio ALC Ultimate (research/alc/PREREG.md): test di onestà, tempi, backtest, lift, vicini.

FASE 1 (questa consegna): solo `onesta` e `tempi` (dati sintetici) e `python3 -I alc_data.py conteggi`.
FASE 2 (dopo il commit del PREREG e del codice): `backtest`, `lift`, poi `vicini` solo per le celle che passano.

  python3 -I alc_run.py onesta            # passeggiata aleatoria: deve passare prima di tutto (PREREG par. 7)
  python3 -I alc_run.py tempi             # µs per candela su dati sintetici e stima dei tempi
  python3 -I alc_run.py backtest          # FASE 2: 8 varianti × BTC, ETH × 5m, 15m
  python3 -I alc_run.py lift              # FASE 2: lift sulle liquidazioni reali Hyperliquid (solo BTC)
  python3 -I alc_run.py vicini            # FASE 2: parametri vicini delle celle che passano
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # -I toglie la cartella dello script dal path
import alc_data as D  # noqa: E402
import alc_engine as A  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(D.CACHE, "alc_runs")


def _m(y, mo, d):
    return int(datetime(y, mo, d, tzinfo=timezone.utc).timestamp() // 60)


T_START = _m(2020, 1, 1)                 # inizio del calcolo (riscaldamento di un anno, nessuna misura)
SAMPLES = {"sviluppo": (_m(2021, 1, 1), _m(2025, 1, 1)), "prova": (_m(2025, 1, 1), _m(2026, 12, 1))}
ASSETS = ["BTCUSDT", "ETHUSDT"]
TFS = [5, 15]
VARS = list(A.VARIANTS)
HOLM_M = 8                                # varianti preregistrate (par. 5)
HOLM_M_DELTA = 7                          # confronti con V0
B_BOOT = 2000
NEIGHBORS = {                             # par. 6: vicini, giudicati con lo stesso criterio
    "P": [{"bias_thr": 10}, {"bias_thr": 30}, {"learn_h": 6}, {"learn_h": 24}],
    "R": [{"bias_thr": 10}, {"bias_thr": 30}, {"learn_h": 6}, {"learn_h": 24}],
    "PA": [{"path_speed": 0.25}, {"path_speed": 0.50}, {"sweep_max_atr": 3.0}, {"sweep_max_atr": 5.0}],
    "B": [{"bounce_atr": 0.35}, {"bounce_atr": 0.75}, {"horizon": 3}, {"horizon": 8}],
}
LIFT_X = [0.05, 0.03, 0.10]               # finestra principale ±5%, vicini ±3% e ±10%
LIFT_LAGS = [1, 2, 3, 4, 5, 6, 7]         # placebo: fasce di L giorni prima, in distanza relativa
LIFT_WARM = _m(2026, 9, 1)


# ════════════════════════════════════ esecuzione con cache ════════════════════════════════════
def _code_hash() -> str:
    h = hashlib.sha256()
    for f in ("alc_engine.py", os.path.join("originale", "verifica_alc.py")):
        h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()[:12]


def _data_sig(sym: str, tf: int) -> str:
    p = os.path.join(D.BUILD, f"{sym}_{tf}m.npz")
    st = os.stat(p)
    return f"{st.st_size}-{int(st.st_mtime)}"


def run_cached(job: tuple) -> str:
    """job = (sym, tf, variant, extra kwargs as tuple). La chiave contiene TUTTI i parametri (lezione 145)."""
    sym, tf, variant, extra = job
    key = hashlib.sha256(repr((sym, tf, variant, sorted(extra), T_START, _code_hash(), _data_sig(sym, tf))).encode()).hexdigest()[:20]
    path = os.path.join(RUNS, f"{sym}_{tf}_{variant}_{key}.pkl")
    if os.path.exists(path):
        return path
    bars = D.load_bars(sym, tf, T_START, None)
    t0 = time.time()
    res = A.run_engine(bars, variant, tf, **dict(extra))
    res["secs"] = time.time() - t0
    os.makedirs(RUNS, exist_ok=True)
    with open(path + ".part", "wb") as f:
        pickle.dump(res, f, protocol=5)
    os.replace(path + ".part", path)
    return path


def load(path: str) -> dict:
    with open(path, "rb") as f:
        return pickle.load(f)


def bar_range(res: dict, sample) -> tuple[int, int]:
    a, b = SAMPLES[sample] if isinstance(sample, str) else sample
    t = res["t"]
    return int(np.searchsorted(t, a)), int(np.searchsorted(t, b))


# ════════════════════════════════════ statistiche per settimana ════════════════════════════════════
def week_table(vals: np.ndarray, weeks: np.ndarray, U: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    idx = np.searchsorted(U, weeks)
    return (np.bincount(idx, weights=vals, minlength=len(U)), np.bincount(idx, minlength=len(U)).astype(float))


def boot_ratio(s: np.ndarray, n: np.ndarray, picks: np.ndarray) -> np.ndarray:
    num, den = s[picks].sum(axis=1), n[picks].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return num / den


def picks_for(nU: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, nU, (B_BOOT, nU))


def p_one(theta, boots, null=0.0):
    b = boots[np.isfinite(boots)]
    sh = b - b.mean() + null
    return float((1 + np.sum(sh >= theta)) / (len(sh) + 1))


def p_two(theta, boots, null=0.0):
    b = boots[np.isfinite(boots)]
    sh = b - b.mean() + null
    return float(min(1.0, 2 * min((1 + np.sum(sh >= theta)) / (len(sh) + 1), (1 + np.sum(sh <= theta)) / (len(sh) + 1))))


def without_top_weeks(vals, weeks, null=0.0, sign=1.0, k=3) -> float:
    U = np.unique(weeks)
    s, n = week_table(vals, weeks, U)
    contrib = sign * (s - null * n)
    keep = np.ones(len(U), bool)
    keep[np.argsort(-contrib)[:k]] = False
    return float(s[keep].sum() / n[keep].sum()) if n[keep].sum() > 0 else float("nan")


# ════════════════════════════════════ misure per una cella ════════════════════════════════════
_MEMO: dict = {}


def items(res: dict, sample, measure: str) -> dict:
    """Elementi per settimana di una misura (memorizzati per esecuzione, campione e misura)."""
    key = (id(res), sample if isinstance(sample, str) else tuple(sample), measure)
    if key not in _MEMO:
        _MEMO[key] = _items(res, sample, measure)
    return _MEMO[key]


def _items(res: dict, sample, measure: str) -> dict:
    """Elementi per settimana di una misura: valori (ok / R / hit−mir / BR−base), settimane, e il resto."""
    i0, i1 = bar_range(res, sample)
    t = res["t"]
    if measure == "P":
        p = A.precision_nonoverlap(res, i0, i1)
        return {"vals": p["ok"], "weeks": A.week_of(t[p["idx"]]), "null": 0.5, "extra": p}
    if measure == "R":
        rr = A.projection_r(res, i0, i1)
        return {"vals": rr["R"], "weeks": A.week_of(t[rr["born"]]), "null": 0.0, "extra": rr}
    if measure == "PA":
        ps = A.path_stats(res, i0, i1)
        if ps["n"] == 0:
            return {"vals": np.array([]), "weeks": np.array([], np.int64), "null": 0.0, "extra": ps}
        return {"vals": ps["diff"].astype(float), "weeks": A.week_of(t[ps["born"]]), "null": 0.0, "extra": ps}
    if measure == "B":
        bs = A.bounce_stats(res, i0, i1)
        if bs["n"] == 0:
            return {"vals": np.array([]), "weeks": np.array([], np.int64), "null": 0.0, "extra": bs}
        return {"vals": bs["diff"], "weeks": A.week_of(t[bs["born"]]), "null": 0.0, "extra": bs}
    raise ValueError(measure)


def cell_stats(res: dict, sample, measure: str, seed: int = 3) -> dict:
    it = items(res, sample, measure)
    v, w, null = it["vals"], it["weeks"], it["null"]
    n = int(len(v))
    out = {"n": n}
    if n == 0:
        return out | {"theta": np.nan, "p": 1.0, "no3": np.nan, "lo": np.nan, "hi": np.nan}
    theta = float(v.mean())
    U = np.unique(w)
    s, cnt = week_table(v, w, U)
    boots = boot_ratio(s, cnt, picks_for(len(U), seed))
    out.update(theta=theta, lo=float(np.nanpercentile(boots, 2.5)), hi=float(np.nanpercentile(boots, 97.5)), weeks=len(U),
               p_two=p_two(theta, boots, null))
    if measure == "P":
        k = int(v.sum())
        out["p"] = A.binom_p_greater(k, n)
        out["lo"], out["hi"] = A.wilson(k, n)
        out["no3"] = without_top_weeks(v, w, null=0.5)
    elif measure == "R":
        out["p"] = p_one(theta, boots)
        out["no3"] = float(np.sort(v)[:-3].mean()) if n > 3 else np.nan
        rr = it["extra"]
        mir = A.mirror_r(res, rr)
        ok = np.isfinite(mir)
        rng = np.random.default_rng(seed + 100)
        draws = np.array([np.where(rng.random(ok.sum()) < 0.5, v[ok], mir[ok]).mean() for _ in range(1000)])
        out["p_placebo"] = float((1 + np.sum(draws >= v[ok].mean())) / 1001)
        out["R_gross"] = float(rr["Rg"].mean())
        out["hit"] = float((rr["result"] == 1).mean())
        out["stuck"] = rr["stuck"]
    elif measure == "PA":
        out["p"] = p_one(theta, boots)
        out["no3"] = without_top_weeks(v, w)
        ps = it["extra"]
        out.update(hit=ps["hit"], mir=ps["mir"], n_sweep=ps["n_sweep"],
                   in_order=float(ps["in_order"].mean()) if len(ps["in_order"]) else np.nan)
    elif measure == "B":
        out["p"] = p_two(theta, boots)
        out["no3"] = without_top_weeks(v, w, sign=1.0 if theta >= 0 else -1.0)
        bs = it["extra"]
        out.update(br=bs["br"], base=bs["base"], n_no_base=bs["n_no_base"])
    return out


def criterion(measure: str, st: dict, p_adj: float) -> bool:
    """Soglie del file (mossa 3) + correzioni delle lezioni 144/145 (PREREG par. 6)."""
    n, th, no3 = st["n"], st.get("theta", np.nan), st.get("no3", np.nan)
    if n < 100 or not np.isfinite(th):
        return False
    if measure == "P":
        return th >= 0.53 and p_adj < 0.05 and no3 >= 0.53
    if measure == "R":
        return th > 0 and p_adj < 0.05 and no3 > 0 and st.get("p_placebo", 1.0) < 0.05
    if measure == "PA":
        return th >= 0.05 and p_adj < 0.05 and no3 >= 0.05
    if measure == "B":
        return abs(th) >= 0.05 and p_adj < 0.05 and abs(no3) >= 0.05 and np.sign(no3) == np.sign(th)
    raise ValueError(measure)


def holm_m(pvals: dict, m: int) -> dict:
    """Holm con m fisso (≥ numero di p presenti): p_(r) · (m − r), monotono."""
    items_ = sorted(pvals.items(), key=lambda kv: kv[1])
    out, run = {}, 0.0
    for r, (k, p) in enumerate(items_):
        run = max(run, min(1.0, (m - r) * p))
        out[k] = run
    return out


def delta_stats(res_v: dict, res_0: dict, sample, measure: str, seed: int = 9) -> dict:
    """Δ = misura(variante) − misura(V0) sugli stessi dati, bootstrap appaiato per settimane."""
    a, b = items(res_v, sample, measure), items(res_0, sample, measure)
    if len(a["vals"]) == 0 or len(b["vals"]) == 0:
        return {"delta": np.nan, "p": 1.0}
    U = np.union1d(np.unique(a["weeks"]), np.unique(b["weeks"]))
    sa, na = week_table(a["vals"], a["weeks"], U)
    sb, nb = week_table(b["vals"], b["weeks"], U)
    pk = picks_for(len(U), seed)
    boots = boot_ratio(sa, na, pk) - boot_ratio(sb, nb, pk)
    d = float(a["vals"].mean() - b["vals"].mean())
    return {"delta": d, "p": p_two(d, boots), "lo": float(np.nanpercentile(boots, 2.5)), "hi": float(np.nanpercentile(boots, 97.5))}


# ════════════════════════════════════ FASE 2: backtest ════════════════════════════════════
def cmd_backtest(workers: int) -> None:
    jobs = [(s, tf, v, ()) for s in ASSETS for tf in TFS for v in VARS]
    t0 = time.time()
    with ProcessPoolExecutor(workers) as ex:
        paths = dict(zip(jobs, ex.map(run_cached, jobs)))
    print(f"esecuzioni pronte in {time.time() - t0:.0f} s")
    rows, deltas, eq_rows = [], [], []
    for s in ASSETS:
        for tf in TFS:
            _MEMO.clear()
            res = {v: load(paths[(s, tf, v, ())]) for v in VARS}
            for smp in SAMPLES:
                for M in ("P", "R", "PA", "B"):
                    vs = [v for v in VARS if M in A.MEASURES[v]]
                    st = {v: cell_stats(res[v], smp, M) for v in vs}
                    adj = holm_m({v: st[v]["p"] for v in vs}, HOLM_M)
                    for v in vs:
                        rows.append({"asset": s, "tf": tf, "campione": smp, "misura": M, "variante": v,
                                     **{k: x for k, x in st[v].items()}, "p_holm": adj[v],
                                     "passa": criterion(M, st[v], adj[v])})
                    dv = {v: delta_stats(res[v], res["V0"], smp, M) for v in vs if v != "V0"}
                    dadj = holm_m({v: dv[v]["p"] for v in dv}, HOLM_M_DELTA)
                    for v in dv:
                        deltas.append({"asset": s, "tf": tf, "campione": smp, "misura": M, "variante": v, **dv[v],
                                       "p_holm": dadj[v]})
            for v in VARS:
                r = res[v]
                for smp, (a, b) in list(SAMPLES.items()) + [("tutto", (SAMPLES["sviluppo"][0], SAMPLES["prova"][1]))]:
                    i0, i1 = bar_range(r, (a, b))
                    rr = A.projection_r(r, i0, i1)
                    eq = A.equity_1x(r, rr, i0, i1)
                    eq_rows.append({"asset": s, "tf": tf, "variante": v, "periodo": smp, **eq})
    write_csv(os.path.join(HERE, "risultati.csv"), rows)
    write_csv(os.path.join(HERE, "confronti.csv"), deltas)
    write_csv(os.path.join(HERE, "equity.csv"), eq_rows)
    verdicts(rows, deltas)


def verdicts(rows: list, deltas: list) -> None:
    """Verdetto per blocco, asset e timeframe (PREREG par. 6)."""
    ok = {(r["asset"], r["tf"], r["misura"], r["variante"], r["campione"]): r["passa"] for r in rows}
    dl = {(d["asset"], d["tf"], d["misura"], d["variante"], d["campione"]): d for d in deltas}
    out = []
    for s in ASSETS:
        for tf in TFS:
            for M in ("P", "R", "PA", "B"):
                v0 = ok.get((s, tf, M, "V0", "sviluppo"), False) and ok.get((s, tf, M, "V0", "prova"), False)
                for v in VARS:
                    if M not in A.MEASURES[v]:
                        continue
                    both = ok.get((s, tf, M, v, "sviluppo"), False) and ok.get((s, tf, M, v, "prova"), False)
                    if v == "V0":
                        verdict = "vantaggio" if both else "nessun vantaggio"
                    else:
                        d1, d2 = dl.get((s, tf, M, v, "sviluppo")), dl.get((s, tf, M, v, "prova"))
                        sig = lambda d, sgn: d is not None and d["p_holm"] < 0.05 and np.sign(d["delta"]) == sgn
                        if v.startswith("A"):
                            if v0 and sig(d1, -1) and sig(d2, -1):
                                verdict = "tenere (il blocco conta)"
                            elif sig(d1, 1) and sig(d2, 1):
                                verdict = "correggere (toglierlo migliora)"
                            else:
                                verdict = "scartare come segnale (contesto visivo)"
                        else:
                            if sig(d1, 1) and sig(d2, 1):
                                verdict = "dati migliori" + (" e vantaggio" if both else ", senza vantaggio")
                            elif sig(d1, -1) and sig(d2, -1):
                                verdict = "peggiora"
                            else:
                                verdict = "nessuna differenza" + (" (ma vantaggio)" if both else "")
                    out.append({"asset": s, "tf": tf, "misura": M, "variante": v, "passa_entrambi": both, "verdetto": verdict})
    write_csv(os.path.join(HERE, "verdetti.csv"), out)


def write_csv(path: str, rows: list) -> None:
    if not rows:
        return
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{x:.6g}" if isinstance(x, float) else x) for k, x in r.items()})


# ════════════════════════════════════ FASE 2: vicini ════════════════════════════════════
def cmd_vicini(workers: int) -> None:
    """Solo per le celle (variante, misura, asset, tf) che passano in sviluppo E prova: ogni vicino deve passare lo
    stesso criterio (p grezzo < 0,05 al posto di Holm) in entrambi i campioni; servono ≥ 3 vicini su 4."""
    path = os.path.join(HERE, "verdetti.csv")
    cells = [r for r in csv.DictReader(open(path)) if r["passa_entrambi"] == "True"]
    if not cells:
        print("nessuna cella passa: vicini non necessari")
        return
    jobs = sorted({(c["asset"], int(c["tf"]), c["variante"], tuple(sorted(nb.items())))
                   for c in cells for nb in NEIGHBORS[c["misura"]]})
    with ProcessPoolExecutor(workers) as ex:
        paths = dict(zip(jobs, ex.map(run_cached, jobs)))
    rows = []
    for c in cells:
        M = c["misura"]
        n_ok = 0
        for nb in NEIGHBORS[M]:
            _MEMO.clear()
            res = load(paths[(c["asset"], int(c["tf"]), c["variante"], tuple(sorted(nb.items())))])
            both = True
            for smp in SAMPLES:
                st = cell_stats(res, smp, M)
                good = criterion(M, st, st["p"])
                both &= good
                rows.append({**c, "vicino": repr(nb), "campione": smp, **st, "passa": good})
            n_ok += both
        rows.append({**c, "vicino": "TOTALE", "campione": "", "passa": n_ok >= 3, "n_ok": n_ok})
    write_csv(os.path.join(HERE, "vicini.csv"), rows)


# ════════════════════════════════════ FASE 2: lift sulle liquidazioni reali ════════════════════════════════════
def lift_run(job):
    """Esegue l'Engine su BTC dal 01/09/2026 e registra le fasce alla chiusura dell'ultima candela prima di ogni
    fotografia (entro 60 minuti). Ritorna minuti, coperture e nozionali (A.snap_arrays) delle fotografie comuni."""
    variant, tf, prefix = job
    bars = D.load_bars("BTCUSDT", tf, LIFT_WARM, None)
    snaps = D.load_liqsnap(prefix)
    close = bars["t"] + tf
    rec = {}
    for m in sorted(snaps):
        i = int(np.searchsorted(close, m, side="right")) - 1
        if i >= 0 and m - close[i] <= 60:
            rec[i] = m
    res = A.run_engine(bars, variant, tf, record_at=rec)
    keys = sorted(res["snaps"])
    cov = np.zeros((len(keys), 2, 4, A.LIFT_NK))
    nott = np.zeros((len(keys), 2, A.LIFT_NK))
    for q, m in enumerate(keys):
        cov[q], nott[q] = A.snap_arrays(res["snaps"][m], snaps[m]["bins"])
    return job, np.array(keys, dtype=np.int64), cov, nott


def lift_table(keys: np.ndarray, cov: np.ndarray, nott: np.ndarray, X: float, side, group: int, lag_days: int = 0) -> dict:
    """Lift aggregato (Σ catturato / Σ atteso) con IC al 95% a blocchi giornalieri. Placebo: le fasce di lag_days
    giorni prima (fotografia entro ±30 minuti), in distanza relativa dal prezzo di allora, contro il nozionale di oggi."""
    sides = (0, 1) if side is None else ((0,) if side == 1 else (1,))
    caps, exps, days = [], [], []
    for q, m in enumerate(keys.tolist()):
        src = q
        if lag_days:
            target = m - lag_days * 1440
            j = int(np.searchsorted(keys, target))
            cands = [x for x in (j - 1, j) if 0 <= x < len(keys)]
            if not cands:
                continue
            src = min(cands, key=lambda x: abs(int(keys[x]) - target))
            if abs(int(keys[src]) - target) > 30:
                continue
        cap, ex_ = A.lift_parts(cov[src], nott[q], X, sides, group)
        caps.append(cap); exps.append(ex_); days.append(m // 1440)
    if not caps:
        return {"lift": np.nan, "lo": np.nan, "hi": np.nan, "hours": 0, "days": 0}
    return A.lift_aggregate(np.array(caps), np.array(exps), np.array(days))


def cmd_lift(workers: int) -> None:
    jobs = [(v, tf, pre) for v in ("V0", "D1", "D3") for tf in TFS for pre in ("hl", "lighter")]
    rows = []
    with ProcessPoolExecutor(workers) as ex:
        for (variant, tf, pre), keys, cov, nott in ex.map(lift_run, jobs):
            for X in LIFT_X:
                for side in (None, 1, -1):
                    for g, lev in enumerate(("tutte", "25x", "50x", "100x")):
                        r = lift_table(keys, cov, nott, X, side, g)
                        pl = np.array([lift_table(keys, cov, nott, X, side, g, L)["lift"] for L in LIFT_LAGS], float)
                        fin = np.isfinite(pl).any()
                        rows.append({"fonte": pre, "variante": variant, "tf": tf, "finestra": X,
                                     "lato": {None: "entrambi", 1: "long", -1: "short"}[side], "leva": lev, **r,
                                     "placebo_mediana": float(np.nanmedian(pl)) if fin else np.nan,
                                     "placebo_max": float(np.nanmax(pl)) if fin else np.nan,
                                     "passa": bool(r["lift"] >= 1.5 and r["lo"] > 1.0 and fin and r["lift"] > np.nanmax(pl))})
    write_csv(os.path.join(HERE, "lift.csv"), rows)


# ════════════════════════════════════ test di onestà e tempi (dati sintetici) ════════════════════════════════════
HONESTY = {"n_bars": 200_000, "seeds": (1, 2), "variants": ("V0", "D1", "D2"), "warm": 10_000}


def honesty_check(res: dict, warm: int) -> dict:
    """Criteri del par. 7 su una passeggiata aleatoria."""
    span = (int(res["t"][warm]), int(res["t"][-1]) + 1)
    out = {}
    P = cell_stats(res, span, "P")
    n, k = P["n"], int(round(P["theta"] * P["n"])) if P["n"] else 0
    p2 = 2 * min(A.binom_p_greater(k, n), A.binom_p_greater(n - k, n)) if n else 1.0
    out["P"] = (P["theta"], n, min(1.0, p2), abs(P["theta"] - 0.5) <= 0.02 and p2 >= 0.001)
    i0, i1 = bar_range(res, span)
    rr = A.projection_r(res, i0, i1)
    U = np.unique(A.week_of(res["t"][rr["born"]]))
    s, c = week_table(rr["Rg"], A.week_of(res["t"][rr["born"]]), U)
    boots = boot_ratio(s, c, picks_for(len(U), 1))
    rg = float(rr["Rg"].mean())
    out["R"] = (rg, rr["n"], p_one(rg, boots), -0.20 <= rg <= 0.05 and p_one(rg, boots) >= 0.01)
    PA = cell_stats(res, span, "PA")
    out["PA"] = (PA["theta"], PA["n"], PA["p_two"], abs(PA["theta"]) <= 0.02 or PA["p_two"] >= 0.01)
    B = cell_stats(res, span, "B")
    out["B"] = (B["theta"], B["n"], B["p"], abs(B["theta"]) <= 0.03 or B["p"] >= 0.01)
    return out


def cmd_onesta() -> int:
    lines, all_ok = [], True
    for seed in HONESTY["seeds"]:
        bars = A.synthetic_bars(HONESTY["n_bars"], 5, seed)
        for v in HONESTY["variants"]:
            t0 = time.time()
            res = A.run_engine(bars, v, 5)
            chk = honesty_check(res, HONESTY["warm"])
            ok = all(x[3] for x in chk.values())
            all_ok &= ok
            lines.append(f"seme {seed} {v}: " + " · ".join(
                f"{k} {x[0]:+.4f} (n {x[1]}{'' if x[2] is None else f', p {x[2]:.3f}'}) {'ok' if x[3] else 'NO'}"
                for k, x in chk.items()) + f" · {time.time() - t0:.0f} s")
            print(lines[-1], flush=True)
    lines.append("ESITO: " + ("PASSA" if all_ok else "NON PASSA: fermarsi e cercare l'errore"))
    print(lines[-1])
    with open(os.path.join(HERE, "onesta.txt"), "w") as f:
        f.write("Test di onestà su passeggiata aleatoria (PREREG par. 7), 5m sintetiche, "
                f"{HONESTY['n_bars']} candele, riscaldamento {HONESTY['warm']}\n")
        f.write("P = precisione (deve essere 0,5), R = aspettativa lorda in R, PA = target − opposto, B = BR − base\n")
        f.write("\n".join(lines) + "\n")
    return 0 if all_ok else 1


def cmd_tempi() -> None:
    n = 50_000
    bars = A.synthetic_bars(n, 5, 3)
    lines = []
    for v in ("V0", "D1", "D2"):
        t0 = time.time()
        res = A.run_engine(bars, v, 5)
        us = 1e6 * (time.time() - t0) / n
        t1 = time.time()
        i0, i1 = 5000, n
        A.bounce_stats(res, i0, i1)
        bsec = time.time() - t1
        lines.append(f"{v}: {us:.0f} µs/candela; bounce+base {bsec:.1f} s su {len(res['events'])} sweep")
    n5 = (_m(2026, 12, 1) - T_START) // 5
    n15 = n5 // 3
    lines.append(f"candele dal 2020-01-01: 5m {n5}, 15m {n15}")
    print("\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["onesta", "tempi", "backtest", "lift", "vicini"])
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.cmd == "onesta":
        return cmd_onesta()
    if a.cmd == "tempi":
        cmd_tempi()
        return 0
    if a.cmd in ("backtest", "lift", "vicini"):
        if not os.path.exists(os.path.join(HERE, "onesta.txt")) or "PASSA\n" not in open(os.path.join(HERE, "onesta.txt")).read():
            print("Test di onestà assente o non superato: esegui prima `onesta` (PREREG par. 7).")
            return 1
        {"backtest": cmd_backtest, "lift": cmd_lift, "vicini": cmd_vicini}[a.cmd](a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
