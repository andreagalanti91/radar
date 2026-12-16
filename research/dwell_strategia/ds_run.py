"""Dwell strategia · esecuzione (PREREG.md).

  python3 -I research/dwell_strategia/ds_run.py --sintetico        potenza e tempi su mercati sintetici (con e senza effetto)
  python3 -I research/dwell_strategia/ds_run.py --prova-pipeline   tutta la fase 2 su dati sintetici (uscite nello scratchpad)
  python3 -I research/dwell_strategia/ds_run.py --conteggio        dati reali: SOLO conteggi (nessuna uscita simulata, nessun esito)
  python3 -I research/dwell_strategia/ds_run.py --fase2            tutto; si rifiuta di partire se PREREG o codice non sono
                                                                   committati e invariati (git)

Dati (sola lettura): DS_CACHE (predefinita: la cache Binance della sessione; build/{SYM}_abs_perp.npz, _funding.npz, _oi.npz;
dl_build/ con i livelli L10 già calcolati dallo studio research/dwell_levels, letti e mai riscritti). Livelli non presenti in
dl_build: calcolati e salvati in DS_SCRATCH/ds_build (chiave = simbolo + LevelCfg.chiave() + impronta del file dei dati + hash
di dl_levels.py, come dl_run). Tendenza W3.2: data/spot.csv e data/eth_spot.csv del repo (chiusure fino al 30/11/2026).
W3.2 per il confronto: radar.weekly.simulate sui dati di data/ (sola lettura, nessuna modifica a radar/).
Processi paralleli: DS_PROC (predefinito 4).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import multiprocessing as mp
import os
import statistics
import subprocess
import sys
import time
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import ds_engine as D  # noqa: E402
import ds_levels as Z  # noqa: E402

E, dlv = D.E, D.dlv
SCRATCH = os.environ.get("DS_SCRATCH", "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad")
CACHE = os.environ.get("DS_CACHE", os.path.join(SCRATCH, "cache_binance"))
BUILD = os.path.join(CACHE, "build")
DL_BUILD = os.path.join(CACHE, "dl_build")          # sola lettura
DS_BUILD = os.path.join(SCRATCH, "ds_build")
NPROC = int(os.environ.get("DS_PROC", "4"))
SYMS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
SPOT_CSV = {"BTC": os.path.join(ROOT, "data", "spot.csv"), "ETH": os.path.join(ROOT, "data", "eth_spot.csv")}
FINE = "2026-11-30"
FILES_PREREG = [os.path.join(HERE, f) for f in ("PREREG.md", "ds_levels.py", "ds_engine.py", "ds_run.py", "test_ds.py")] + \
    [os.path.join(ROOT, "research", "dwell_levels", f) for f in ("dl_levels.py", "dl_engine.py")]
OUT = HERE


def day(s: str) -> int:
    return int(np.datetime64(s, "D").astype(int))


CAMPIONI = {"sviluppo": (day("2020-02-01"), day("2024-12-31")), "prova": (day("2025-01-01"), day(FINE)),
            "dal2021": (day("2021-01-01"), day(FINE)), "2021-23": (day("2021-01-01"), day("2023-12-31")),
            "2024-oggi": (day("2024-01-01"), day(FINE)), "tutto": (day("2020-02-01"), day(FINE))}

LV0 = dlv.LevelCfg()
FONTI = {"L10": (LV0, None), "LS40": (LV0, Z.ZoneCfg(soglia=40))}
INGRESSI = {"Ro": D.DsCfg(ingresso="ord"), "Rc": D.DsCfg(ingresso="conf"), "B": D.DsCfg(ingresso="rott")}
FILTRI = {"0": None, "T": "T", "F": "F"}
VARIANTI = {f"{s}-{e}-{f}": (s, replace(c, filtro=fv)) for s in FONTI for e, c in INGRESSI.items() for f, fv in FILTRI.items()}
DELAYS = (0, 1, 5)
D_PRIM = 1
SLIP_STRESS = 0.0005
PEN_STRESS = 0.0005
B_A = 500           # placebo (a), livelli casuali
B_B = 1000          # placebo (b), ingressi casuali
SEED = 20261216
GAP = 0.01          # distanza minima dei livelli casuali (= distanza minima di L10 e unione di LS)

# vicini di livello: (nome, fonte primaria interessata, LevelCfg, ZoneCfg o None, modifiche a DsCfg)
VICINI_LIVELLI = [
    ("W5", "L10", replace(LV0, giorni=5), None, {}),
    ("W30", "L10", replace(LV0, giorni=30), None, {}),
    ("dist2", "L10", replace(LV0, distanza=0.02), None, {"dist_livello": 0.02}),
    ("LS20", "LS40", LV0, Z.ZoneCfg(soglia=20), {}),
    ("LS80", "LS40", LV0, Z.ZoneCfg(soglia=80), {}),
    ("LSd2", "LS40", LV0, Z.ZoneCfg(soglia=40, distanza=0.02), {"dist_livello": 0.02}),
]
# vicini d'ingresso: (nome, ingresso, modifiche, indipendente?)
VICINI_INGRESSO = [
    ("tol0.2", "Ro", {"tol_ord": 0.002}, True),
    ("k2", "Ro", {"k_stop": 2.0}, False),
    ("k5", "Ro", {"k_stop": 5.0}, False),
    ("tol0.2", "Rc", {"tol_conf": 0.002}, True),
    ("rifiuto2", "Rc", {"candele_rifiuto": 2}, True),
    ("avvic8", "Rc", {"avvicinamento": 8}, True),
    ("x0.5", "B", {"x_atr": 0.5}, True),
    ("x2", "B", {"x_atr": 2.0}, True),
    ("avvic8", "B", {"avv_rott": 8}, True),
]


# ----------------------------------------------------------------------------------------------------------- utilità
def impronta(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 22), b""):
            h.update(blk)
    return f"{os.path.getsize(path)}_{h.hexdigest()[:16]}"


def codice_livelli() -> str:
    with open(os.path.join(ROOT, "research", "dwell_levels", "dl_levels.py"), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def _leggi_npz(f: str) -> dict:
    z = np.load(f)
    return {int(d): z["v"][a:b] for d, a, b in zip(z["d"], z["a"], z["b"])}


def livelli_L10(m: E.Market, cfg: dlv.LevelCfg, stamp: str) -> dict:
    """Livelli L10: dalla cache dello studio precedente (sola lettura) se c'è, altrimenti calcolati e salvati in ds_build."""
    if stamp.startswith("sint"):                       # dati sintetici: mai in cache
        return E.livelli_mercato(m, cfg)
    nome = f"{m.sym}_{cfg.chiave()}_{stamp}_{codice_livelli()}.npz"
    for d in (DL_BUILD, DS_BUILD):
        f = os.path.join(d, nome)
        if os.path.exists(f):
            return _leggi_npz(f)
    lv = E.livelli_mercato(m, cfg)
    os.makedirs(DS_BUILD, exist_ok=True)
    ds = sorted(lv)
    lens = [len(lv[d]) for d in ds]
    a = np.r_[0, np.cumsum(lens)[:-1]].astype(int) if ds else np.array([], int)
    np.savez(os.path.join(DS_BUILD, nome), d=np.array(ds, int), a=a, b=a + np.array(lens, int),
             v=np.concatenate([lv[d] for d in ds]) if ds else np.array([]))
    return lv


def livelli_fonte(m: E.Market, lvcfg, zcfg, stamp: str, memo: dict) -> dict:
    k = (m.sym, lvcfg)
    if k not in memo:
        memo[k] = livelli_L10(m, lvcfg, stamp)
    lv10 = memo[k]
    if zcfg is None:
        return lv10
    k2 = (m.sym, lvcfg, zcfg)
    if k2 not in memo:
        memo[k2] = Z.zone_giornaliere(lv10, m.giorni(), zcfg)
    return memo[k2]


def intervalli(m: E.Market, zcfg, lvcfg) -> dict:
    return Z.intervalli_finestra(m.day0, m.Lb, m.Hb, m.giorni(), E.BPD, None if zcfg is not None else lvcfg.giorni)


def carica_reali() -> tuple[dict, dict]:
    import pandas as pd
    mk, st = {}, {}
    for a, s in SYMS.items():
        m = D.load_market(s, BUILD, a)
        sp = pd.read_csv(SPOT_CSV[a], index_col=0, parse_dates=True)
        sp = sp[sp.index <= FINE]
        m.regime = D.regime_settimanale(sp.index, sp["close"].to_numpy(float))
        mk[a] = m
        st[a] = impronta(os.path.join(BUILD, f"{s}_abs_perp.npz"))
        st[a + "_extra"] = {f: impronta(os.path.join(BUILD, f"{s}_{f}.npz")) for f in ("funding", "oi")} | \
            {"spot_csv": impronta(SPOT_CSV[a])}
    return mk, st


def tutti(tr: dict) -> list:
    return [t for x in tr.values() for t in x]


def fmt(x, pct=False, d=2):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "inf" if isinstance(x, float) and math.isinf(x) else "n.d."
    return f"{100 * x:+.1f}%" if pct else f"{x:.{d}f}"


# ----------------------------------------------------------------------------------------------------------- git
def controlla_commit(files=None) -> None:
    """Esce con errore se uno dei file non è tracciato da git o ha modifiche non committate (lezione 132)."""
    for f in files or FILES_PREREG:
        d, b = os.path.dirname(f), os.path.basename(f)
        tracked = subprocess.run(["git", "-C", d, "ls-files", "--error-unmatch", b], capture_output=True).returncode == 0
        dirty = subprocess.run(["git", "-C", d, "status", "--porcelain", "--", b], capture_output=True,
                               text=True).stdout.strip()
        if not tracked or dirty:
            sys.exit(f"--fase2 rifiutato: {f} non è committato o è modificato (lezione 132)")


# ----------------------------------------------------------------------------------------------------------- esecuzione
G: dict = {}        # stato condiviso con i processi figli (fork)


def esegui(mk: dict, lv: dict, cfg: D.DsCfg, memo_c: dict | None = None, chiave=None) -> dict:
    """{asset: trade} per una configurazione; candidati riusati fra filtri con la stessa chiave."""
    out = {}
    for a in mk:
        k = (chiave, a, D.chiave_candidati(cfg))
        if memo_c is not None and k in memo_c:
            c = memo_c[k]
        else:
            c = D.candidati(mk[a], lv[a], cfg)
            if memo_c is not None:
                memo_c[k] = c
        out[a] = D.run(mk[a], lv[a], c, cfg)[0]
    return out


def misura(tr: list, camp: str) -> dict:
    return D.metrics(tr, *CAMPIONI[camp])


def _placebo_a_rip(k: int) -> np.ndarray:
    """Una ripetizione del placebo (a): livelli casuali per fonte e asset, tutte le 18 varianti a ritardo 1, costi base.
    Ritorna R netto medio [variante, campione]."""
    mk, lvp0, inter = G["mk"], G["lv"], G["inter"]
    rng = np.random.default_rng([SEED, k])
    res = np.full((len(VARIANTI), 2), np.nan)
    rl = {s: {a: Z.placebo_livelli(lvp0[s][a], inter[s][a], rng, GAP) for a in mk} for s in FONTI}
    memo: dict = {}
    for i, (v, (s, cfg)) in enumerate(VARIANTI.items()):
        tr = tutti(esegui(mk, rl[s], cfg, memo, s))
        for j, c in enumerate(("sviluppo", "prova")):
            lo, hi = CAMPIONI[c]
            R = [t["R"] for t in tr if lo <= t["day"] <= hi]
            res[i, j] = np.mean(R) if R else np.nan
    return res


def _placebo_b_task(arg) -> tuple:
    v, c = arg
    s, cfg = VARIANTI[v]
    mk = G["mk"]
    lo, hi = CAMPIONI[c]
    tipo = "rott" if cfg.ingresso == "rott" else "ord"
    pools = {(a, side): D.bacini(mk[a], lo, hi, side, cfg.filtro, tipo) for a in mk for side in (1, -1)}
    tr = [t for t in tutti(G["trades"][v]) if lo <= t["day"] <= hi]
    obs, p, st = D.placebo_ingressi(mk, tr, pools, cfg, B=G["B_B"], seed=SEED + 1)
    return v, c, obs, p, (float(np.nanmedian(st)) if np.isfinite(st).any() else float("nan")), \
        D.placebo_ingressi.durata_h


def bh(m: E.Market, lo: int, hi: int) -> dict:
    """Buy & hold 1x senza costi sulle chiusure giornaliere del perp (riferimento, come dl_run)."""
    d0, d1 = lo - m.day0, hi - m.day0
    cl = np.array([m.C[m.last_valid[(d + 1) * E.DAY - 1]] for d in range(d0 - 1, d1 + 1)])
    bal = 10_000 * cl[1:] / cl[0]
    yrs = (hi - lo + 1) / 365.25
    dd = E.max_dd(np.r_[10_000, bal])[0]
    cagr = (bal[-1] / 10_000) ** (1 / yrs) - 1
    return dict(final=float(bal[-1]), ret=float(bal[-1] / 1e4 - 1), dd=dd, mar=cagr / -dd, bal=bal)


def w32_equity() -> dict:
    """W3.2 dal 01/01/2021 (10.000 $ per asset) con radar.weekly.simulate sui dati di data/ fino al 30/11/2026, più il
    confronto con l'equity ufficiale committata (research/w32_ufficiale/equity_dal2021.csv, BTC, fino al 24/11/2026)."""
    import pandas as pd
    sys.path.insert(0, ROOT)
    from radar import data as RD
    from radar import weekly as W
    from radar.features import build_features
    out = {}
    for a in SYMS:
        d = RD.load_all() if a == "BTC" else RD.load_asset(a)
        f = build_features(d)
        f = f[f.index <= FINE]
        r = W.simulate(f, start="2021-01-01")
        out[a] = r["equity"]
        out[a + "_n"] = len(r["trades"]) + (1 if r["open"] else 0)
    uff = pd.read_csv(os.path.join(ROOT, "research", "w32_ufficiale", "equity_dal2021.csv"), index_col=0,
                      parse_dates=True)["w32_dal2021"]
    c = uff.index.intersection(out["BTC"].index)
    out["scarto_ufficiale"] = float((uff[c] - out["BTC"][c]).abs().max())
    return out


def serie_stats(bal: np.ndarray, lo: int, hi: int) -> dict:
    yrs = (hi - lo + 1) / 365.25
    dd = E.max_dd(np.r_[10_000, bal])[0]
    cagr = (bal[-1] / 10_000) ** (1 / yrs) - 1 if bal[-1] > 0 else -1.0
    return dict(final=float(bal[-1]), ret=float(bal[-1] / 1e4 - 1), dd=dd, mar=cagr / -dd if dd < 0 else math.inf)


def criteri(r: dict) -> dict:
    """C1–C9 e verdetto (PREREG par. 10)."""
    s, p = r["m"][(D_PRIM, "base", "sviluppo")], r["m"][(D_PRIM, "base", "prova")]
    C = {}
    C["C1"] = all(r["m"][(d, "base", c)]["ret"] > 0 for d in DELAYS for c in ("sviluppo", "prova")) and \
        r["m"][(D_PRIM, "stress", "prova")]["ret"] > 0
    C["C2"] = p["n"] >= 50
    C["C3"] = all(r["holm"][(pl, c)] < 0.05 for pl in ("a", "b") for c in ("sviluppo", "prova"))
    C["C4"] = r["wb3"]["sviluppo"]["ret"] > 0 and r["wb3"]["prova"]["ret"] > 0
    C["C5"] = s["pf"] >= 1.1 and p["pf"] >= 1.1
    C["C6"] = r["senza_anno"] > 0
    C["C7"] = all(r["asset"][(a, c)]["ret"] > 0 and r["asset"][(a, c)]["pf"] >= 1.1 for a in SYMS
                  for c in ("sviluppo", "prova"))
    C["C8"] = r["vicini_ok"] >= 0.75
    C["C9"] = p["seR"] <= 0.10
    base = s["ret"] > 0 and p["ret"] > 0 and s["pf"] >= 1.1 and p["pf"] >= 1.1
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
    print(f"dati caricati {time.time() - T0:.0f} s")
    pipeline(mk, stamp, reale=True)


def prova_pipeline() -> None:
    """Tutta la pipeline della fase 2 su due mercati SINTETICI di 420 giorni con poche ripetizioni e campioni accorciati;
    uscite nello scratchpad, mai nella cartella dello studio. W3.2 non si calcola (serve data/)."""
    global OUT, CAMPIONI, B_A, B_B
    OUT = os.path.join(SCRATCH, "ds_prova_pipeline")
    os.makedirs(OUT, exist_ok=True)
    d0 = 18262
    CAMPIONI = {"sviluppo": (d0 + 31, d0 + 299), "prova": (d0 + 300, d0 + 419), "dal2021": (d0 + 100, d0 + 419),
                "2021-23": (d0 + 100, d0 + 299), "2024-oggi": (d0 + 300, d0 + 419), "tutto": (d0 + 31, d0 + 419)}
    B_A, B_B = 4, 20
    mk = {"BTC": D.mercato_sintetico("BTC", 420, seed=31, rho=0.99, sticky=0.4),
          "ETH": D.mercato_sintetico("ETH", 420, seed=32)}
    pipeline(mk, {"BTC": "sint31", "ETH": "sint32"}, reale=False)


def pipeline(mk: dict, stamp: dict, reale: bool) -> None:
    T0 = time.time()
    out = []
    log = lambda s: (print(s, flush=True), out.append(s))  # noqa: E731
    log(f"impronte dei dati {stamp}; B_A {B_A}, B_B {B_B}; processi {NPROC}")
    memo_l: dict = {}
    lv = {s: {a: livelli_fonte(mk[a], lc, zc, stamp[a], memo_l) for a in mk} for s, (lc, zc) in FONTI.items()}
    inter = {s: {a: intervalli(mk[a], zc, lc) for a in mk} for s, (lc, zc) in FONTI.items()}
    log(f"livelli {time.time() - T0:.0f} s")
    R = {v: dict(m={}, asset={}, trades=None) for v in VARIANTI}
    memo_c: dict = {}
    for d in DELAYS:
        for costo in ("base", "stress", "1x"):
            if costo != "base" and d != D_PRIM:
                continue
            mod = {"delay": d}
            if costo == "stress":
                mod |= {"slip": SLIP_STRESS}
            if costo == "1x":
                mod |= {"lev_cap": 1.0}
            for v, (s, cfg) in VARIANTI.items():
                c2 = replace(cfg, **mod)
                if costo == "stress" and c2.ingresso == "ord":
                    c2 = replace(c2, penetrazione=PEN_STRESS)
                tr = esegui(mk, lv[s], c2, memo_c, s)
                for cp in CAMPIONI:
                    R[v]["m"][(d, costo, cp)] = misura(tutti(tr), cp)
                if d == D_PRIM and costo == "base":
                    R[v]["trades"] = tr
                    for a in mk:
                        for cp in CAMPIONI:
                            R[v]["asset"][(a, cp)] = misura(tr[a], cp)
        log(f"  ritardo {d} {time.time() - T0:.0f} s")
    for v in VARIANTI:
        tr = tutti(R[v]["trades"])
        R[v]["wb3"] = {c: D.without_best(tr, *CAMPIONI[c], k=3) for c in CAMPIONI}
        R[v]["wb1"] = {c: D.without_best(tr, *CAMPIONI[c], k=1) for c in CAMPIONI}
        R[v]["anni"] = E.year_table(tr, *CAMPIONI["tutto"])
        R[v]["senza_anno"] = E.senza_anno_migliore(R[v]["anni"])
    log(f"varianti {time.time() - T0:.0f} s")
    # placebo: processi figli (fork) con lo stato in G
    G.update(mk=mk, lv=lv, inter=inter, trades={v: R[v]["trades"] for v in VARIANTI}, B_B=B_B)
    ctx = mp.get_context("fork")
    with ctx.Pool(NPROC) as pool:
        for v, c, obs, p, med, dur in pool.map(_placebo_b_task, [(v, c) for v in VARIANTI for c in ("sviluppo", "prova")]):
            R[v].setdefault("pb", {})[c] = (obs, p, med, dur)
        log(f"placebo (b) {time.time() - T0:.0f} s")
        res = np.full((B_A, len(VARIANTI), 2), np.nan)
        for k, r in enumerate(pool.imap(_placebo_a_rip, range(B_A), chunksize=max(1, B_A // (8 * NPROC)))):
            res[k] = r
            if k in (0, 9) or (k + 1) % 100 == 0:
                log(f"  placebo (a) {k + 1}/{B_A}  {time.time() - T0:.0f} s")
    for i, v in enumerate(VARIANTI):
        R[v]["pa"] = {}
        for j, c in enumerate(("sviluppo", "prova")):
            obs = R[v]["m"][(D_PRIM, "base", c)]["meanR"]
            col = res[:, i, j]
            med = float(np.nanmedian(col)) if np.isfinite(col).any() else float("nan")
            R[v]["pa"][c] = (obs, E.p_placebo(obs, col), med, float("nan"))
    log(f"placebo (a) {time.time() - T0:.0f} s")
    for pl in ("a", "b"):
        for c in ("sviluppo", "prova"):
            h = E.holm({v: R[v]["p" + pl][c][1] for v in VARIANTI})
            for v in VARIANTI:
                R[v].setdefault("holm", {})[(pl, c)] = h[v]
    # vicini
    vic_rows = []
    def vicino(nome, v, lvn, cfg, indip):  # noqa: E306
        tr = tutti(esegui(mk, lvn, cfg))
        ms, mp_ = misura(tr, "sviluppo"), misura(tr, "prova")
        ok = ms["ret"] > 0 and mp_["ret"] > 0 and ms["pf"] >= 1.1 and mp_["pf"] >= 1.1
        vic_rows.append(dict(variante=v, vicino=nome, indipendente=indip, n_svil=ms["n"], ret_svil=ms["ret"],
                             pf_svil=ms["pf"], R_svil=ms["meanR"], n_prova=mp_["n"], ret_prova=mp_["ret"],
                             pf_prova=mp_["pf"], R_prova=mp_["meanR"], ok=ok))
    for nome, src, lc, zc, mod in VICINI_LIVELLI:
        lvn = {a: livelli_fonte(mk[a], lc, zc, stamp[a], memo_l) for a in mk}
        for v, (s, cfg) in VARIANTI.items():
            if s == src:
                vicino(nome, v, lvn, replace(cfg, **mod), True)
        log(f"  vicino {nome} {time.time() - T0:.0f} s")
    for nome, ing, mod, indip in VICINI_INGRESSO:
        for v, (s, cfg) in VARIANTI.items():
            if v.split("-")[1] == ing:
                vicino(nome, v, lv[s], replace(cfg, **mod), indip)
        log(f"  vicino {ing} {nome} {time.time() - T0:.0f} s")
    for v in VARIANTI:
        rows = [r for r in vic_rows if r["variante"] == v and r["indipendente"]]
        R[v]["vicini_ok"] = sum(r["ok"] for r in rows) / len(rows) if rows else float("nan")
        R[v]["crit"] = criteri(R[v])
    conf = confronti(R, mk, reale, log)
    scrivi(R, vic_rows, conf, log)
    log(f"fine {time.time() - T0:.0f} s")
    with open(os.path.join(OUT, "risultati.txt"), "w") as f:
        f.write("\n".join(out) + "\n")


def confronti(R: dict, mk: dict, reale: bool, log) -> dict:
    """Buy & hold, W3.2, correlazione dei rendimenti giornalieri con W3.2 BTC e combinazione 50/50 (dal 01/01/2021)."""
    import pandas as pd
    lo, hi = CAMPIONI["dal2021"]
    idx = pd.DatetimeIndex(np.arange(lo, hi + 1).astype("datetime64[D]"))
    conf = {"bh": {a: bh(mk[a], lo, hi) for a in mk}}
    w = None
    if reale:
        w = w32_equity()
        conf["w32"] = {}
        for a in SYMS:
            s = w[a].reindex(idx).ffill().to_numpy(float)
            conf["w32"][a] = serie_stats(s, lo, hi) | dict(n=w[a + "_n"], bal=s)
        both = 0.5 * conf["w32"]["BTC"]["bal"] + 0.5 * conf["w32"]["ETH"]["bal"]
        conf["w32"]["BTC+ETH 50/50"] = serie_stats(both, lo, hi) | dict(n=w["BTC_n"] + w["ETH_n"], bal=both)
        conf["scarto_ufficiale"] = w["scarto_ufficiale"]
    righe = []
    for v in R:
        bal = D.equity_giornaliera(tutti(R[v]["trades"]), lo, hi)
        x = dict(variante=v)
        if w is not None:
            wb = conf["w32"]["BTC"]["bal"]
            rv, rw = np.diff(np.r_[10_000, bal]) / np.r_[10_000, bal][:-1], np.diff(np.r_[10_000, wb]) / np.r_[10_000, wb][:-1]
            x["corr_giornaliera"] = float(np.corrcoef(rv, rw)[0, 1]) if rv.std() > 0 else float("nan")
            wk = lambda b: pd.Series(b, idx).resample("W-SUN").last().pct_change().dropna().to_numpy()  # noqa: E731
            a1, a2 = wk(bal), wk(wb)
            x["corr_settimanale"] = float(np.corrcoef(a1, a2)[0, 1]) if a1.std() > 0 else float("nan")
            comb = serie_stats(0.5 * bal + 0.5 * wb, lo, hi)
            x |= {f"comb_{k}": comb[k] for k in ("final", "ret", "dd", "mar")}
        righe.append(x)
    conf["righe"] = righe
    return conf


def aggiunte(R: dict) -> list:
    """T, F e LS «aggiungono» solo se battono il confronto per R netto e rendimento in sviluppo E in prova."""
    out = []
    def batte(a, b):  # noqa: E306
        return all(R[a]["m"][(D_PRIM, "base", c)][k] > R[b]["m"][(D_PRIM, "base", c)][k]
                   for c in ("sviluppo", "prova") for k in ("meanR", "ret"))
    for s in FONTI:
        for e in INGRESSI:
            for f in ("T", "F"):
                out.append(dict(confronto=f"{s}-{e}: {f} contro nessun filtro", aggiunge=batte(f"{s}-{e}-{f}", f"{s}-{e}-0")))
    for e in INGRESSI:
        for f in FILTRI:
            out.append(dict(confronto=f"{e}-{f}: LS40 contro L10", aggiunge=batte(f"LS40-{e}-{f}", f"L10-{e}-{f}")))
    return out


def scrivi(R: dict, vic_rows: list, conf: dict, log) -> None:
    cols = ["n", "final", "ret", "cagr", "dd", "mar", "wr", "pf", "meanR", "seR", "sdR", "lordoR", "t1", "stop", "tempo",
            "rientro", "dur_h", "costR", "fundR", "dist", "capped"]
    with open(os.path.join(OUT, "varianti.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "ritardo", "costi", "campione"] + cols)
        for v in R:
            for (d, c, cp), x in sorted(R[v]["m"].items()):
                w.writerow([v, d, c, cp] + [x[k] for k in cols])
            for (a, cp), x in sorted(R[v]["asset"].items()):
                w.writerow([v + "_" + a, D_PRIM, "base", cp] + [x[k] for k in cols])
            for c in ("sviluppo", "prova", "dal2021"):
                for k, lab in (("wb3", "senza3"), ("wb1", "senza1")):
                    x = R[v][k][c]
                    w.writerow([v, D_PRIM, lab, c] + [x[q] for q in cols])
    with open(os.path.join(OUT, "anni.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "anno", "rend", "trade", "dd"])
        for v in R:
            for y, x in R[v]["anni"].items():
                w.writerow([v, y, x["ret"], x["n"], x["dd"]])
    with open(os.path.join(OUT, "placebo.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "placebo", "campione", "R_oss", "p", "p_holm", "mediana_placebo", "durata_placebo_h"])
        for v in R:
            for pl in ("a", "b"):
                for c in ("sviluppo", "prova"):
                    o, p, med, dur = R[v]["p" + pl][c]
                    w.writerow([v, pl, c, o, p, R[v]["holm"][(pl, c)], med, dur])
    with open(os.path.join(OUT, "vicini.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(vic_rows[0]))
        w.writeheader()
        w.writerows(vic_rows)
    with open(os.path.join(OUT, "verdetti.csv"), "w", newline="") as f:
        w = csv.writer(f)
        ks = [f"C{i}" for i in range(1, 10)]
        w.writerow(["variante"] + ks + ["vicini_ok", "senza3_svil", "senza3_prova", "senza_anno_migliore", "seR_prova",
                                        "verdetto"])
        for v in R:
            c = R[v]["crit"]
            w.writerow([v] + [c[k] for k in ks] + [R[v]["vicini_ok"], R[v]["wb3"]["sviluppo"]["ret"],
                                                   R[v]["wb3"]["prova"]["ret"], R[v]["senza_anno"],
                                                   R[v]["m"][(D_PRIM, "base", "prova")]["seR"], c["verdetto"]])
    with open(os.path.join(OUT, "aggiunte.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["confronto", "aggiunge"])
        w.writeheader()
        w.writerows(aggiunte(R))
    with open(os.path.join(OUT, "confronti.csv"), "w", newline="") as f:
        rows = conf["righe"]
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for v in R:
        with open(os.path.join(OUT, f"trade_{v}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            cc = ["asset", "t_in", "t_out", "side", "level", "entry", "stop", "targets", "reason", "R", "R_lordo", "fees",
                  "funding", "capped"]
            w.writerow(cc)
            for t in sorted(tutti(R[v]["trades"]), key=lambda x: x["t_in"]):
                w.writerow([t[c] if c not in ("t_in", "t_out") else str(np.datetime64(int(t[c]), "m")) for c in cc])
    lo, hi = CAMPIONI["dal2021"]
    log("\nDal 01/01/2021 al 30/11/2026, 10.000 $, rischio 1% (nozionale ≤ 3x), ritardo 1, costi base:")
    log("| | Capitale finale | Rendimento | DD giornaliero | MAR | Trade | WR | PF | R netto ± es | R lordo | a 1x |")
    for v in R:
        x, y = R[v]["m"][(D_PRIM, "base", "dal2021")], R[v]["m"][(D_PRIM, "1x", "dal2021")]
        log(f"| {v} | {x['final']:,.0f} $ | {fmt(x['ret'], True)} | {fmt(x['dd'], True)} | {fmt(x['mar'])} | {x['n']} | "
            f"{fmt(x['wr'], True)} | {fmt(x['pf'])} | {fmt(x['meanR'])} ± {fmt(x['seR'])} | {fmt(x['lordoR'])} | "
            f"{y['final']:,.0f} $ |")
    for a in conf["bh"]:
        b = conf["bh"][a]
        log(f"| B&H {a} | {b['final']:,.0f} $ | {fmt(b['ret'], True)} | {fmt(b['dd'], True)} | {fmt(b['mar'])} | | | | | | |")
    for a, b in conf.get("w32", {}).items():
        log(f"| W3.2 {a} | {b['final']:,.0f} $ | {fmt(b['ret'], True)} | {fmt(b['dd'], True)} | {fmt(b['mar'])} | {b['n']} |"
            f" | | | | |")
    if "scarto_ufficiale" in conf:
        log(f"W3.2 BTC ricostruita contro l'equity ufficiale (fino al 24/11/2026): scarto massimo {conf['scarto_ufficiale']:.0f} $")
    log("\nVerdetti: " + ", ".join(f"{v} {R[v]['crit']['verdetto']}" for v in R))


# ----------------------------------------------------------------------------------------------------------- sintetico
def sintetico(days: int = 700, B_a: int = 40, B_b: int = 200) -> None:
    """Potenza e tempi. Mercato NULLO (passeggiata casuale senza stoppini indipendenti: E.WICK = 0) e mercato CON EFFETTO
    (livelli nascosti ogni 3% appiccicosi e riflettenti, probabilità 0,99). Per ogni ingresso: deviazione standard dell'R per
    trade sul nullo -> trade necessari per distinguere ±0,1R e ±0,2R (unilaterale, Holm m = 18: alfa 0,05/18, potenza 80%);
    p dei placebo (a) e (b) sul nullo e sull'effetto (B ridotti); tempi per stimare la fase 2."""
    E.WICK = 0.0
    T0 = time.time()
    nd = statistics.NormalDist()
    z_a, z_b = nd.inv_cdf(1 - 0.05 / len(VARIANTI)), nd.inv_cdf(0.80)
    mercati = {"nullo": {"BTC": D.mercato_sintetico("BTC", days, seed=41), "ETH": D.mercato_sintetico("ETH", days, seed=42)},
               "effetto": {"BTC": D.mercato_sintetico("BTC", days, seed=43, rho=0.99, sticky=0.4),
                           "ETH": D.mercato_sintetico("ETH", days, seed=44, rho=0.99, sticky=0.4)}}
    print(f"generazione {time.time() - T0:.0f} s ({days} giorni per asset, 4 mercati)")
    d0 = 18262
    camp = {"sviluppo": (d0 + 31, d0 + days // 2), "prova": (d0 + days // 2 + 1, d0 + days - 1)}
    for nome, mk in mercati.items():
        t = time.time()
        memo_l: dict = {}
        lv = {s: {a: livelli_fonte(mk[a], lc, zc, f"sint_{nome}_{a}", memo_l) for a in mk} for s, (lc, zc) in FONTI.items()}
        inter = {s: {a: intervalli(mk[a], zc, lc) for a in mk} for s, (lc, zc) in FONTI.items()}
        print(f"[{nome}] livelli {time.time() - t:.1f} s; zone LS40 per giorno (mediana, BTC) "
              f"{np.median([len(x) for x in lv['LS40']['BTC'].values()]):.0f}")
        t = time.time()
        memo_c: dict = {}
        trs = {v: tutti(esegui(mk, lv[s], cfg, memo_c, s)) for v, (s, cfg) in VARIANTI.items()}
        tv = time.time() - t
        print(f"[{nome}] 18 varianti {tv:.1f} s")
        for v, tr in trs.items():
            x = D.metrics(tr, d0 + 31, d0 + days - 1)
            sd = x["sdR"]
            n1 = ((z_a + z_b) * sd / 0.1) ** 2 if np.isfinite(sd) else float("nan")
            n2 = ((z_a + z_b) * sd / 0.2) ** 2 if np.isfinite(sd) else float("nan")
            print(f"  {nome} {v}: trade {x['n']}, R netto {fmt(x['meanR'])} ± {fmt(x['seR'])}, lordo {fmt(x['lordoR'])}, "
                  f"sd {fmt(sd)}, WR {fmt(x['wr'], True)}, durata {fmt(x['dur_h'], d=1)} h -> trade per ±0,1R {n1:,.0f}, "
                  f"per ±0,2R {n2:,.0f}")
        # placebo (a) e (b) ridotti
        G.update(mk=mk, lv=lv, inter=inter)
        global CAMPIONI
        save = CAMPIONI
        CAMPIONI = dict(save) | camp
        t = time.time()
        res = np.array([_placebo_a_rip(k) for k in range(B_a)])
        ta = (time.time() - t) / B_a
        t = time.time()
        pv = {}
        for v, (s, cfg) in VARIANTI.items():
            for j, c in enumerate(("sviluppo", "prova")):
                lo, hi = camp[c]
                tipo = "rott" if cfg.ingresso == "rott" else "ord"
                pools = {(a, side): D.bacini(mk[a], lo, hi, side, cfg.filtro, tipo) for a in mk for side in (1, -1)}
                tr = [x for x in trs[v] if lo <= x["day"] <= hi]
                obs, pb, _ = D.placebo_ingressi(mk, tr, pools, cfg, B=B_b, seed=SEED + 1)
                pv[(v, c)] = (len(tr), obs, E.p_placebo(obs, res[:, list(VARIANTI).index(v), j]), pb)
        tb = time.time() - t
        CAMPIONI = save
        for c in ("sviluppo", "prova"):
            ha = E.holm({v: pv[(v, c)][2] for v in VARIANTI})
            hb = E.holm({v: pv[(v, c)][3] for v in VARIANTI})
            for v in VARIANTI:
                n, o, pa, pb = pv[(v, c)]
                print(f"  {nome} {c} {v}: n {n}, R {fmt(o)}, p(a) {fmt(pa, d=3)} Holm {fmt(ha[v], d=3)}, "
                      f"p(b) {fmt(pb, d=3)} Holm {fmt(hb[v], d=3)}")
        nreal = 2526
        scala = 2 * nreal / (2 * days)
        print(f"[{nome}] placebo (a) {ta:.1f} s per ripetizione (2 asset x {days} giorni); placebo (b) {tb:.0f} s per "
              f"{B_b} ripetizioni x 18 varianti x 2 campioni")
        print(f"[{nome}] stima fase 2 (2 x {nreal} giorni, {NPROC} processi): placebo (a) {B_A} rip. ~"
              f"{ta * scala * B_A / NPROC / 60:.0f} min; placebo (b) {B_B} rip. ~{tb * scala * B_B / B_b / NPROC / 60:.0f} "
              f"min; varianti e vicini ~{tv * scala * (5 + 120 / 18) / 60:.0f} min")
    print(f"totale {time.time() - T0:.0f} s")


# ----------------------------------------------------------------------------------------------------------- conteggio
def conteggio() -> None:
    """Dati reali, SOLO conteggi: livelli e zone per giorno, tendenza W3.2 e affollamento per anno, candidati per ingresso
    e quota che passa i filtri. Nessuna uscita simulata, nessun esito, nessun rendimento."""
    T0 = time.time()
    mk, stamp = carica_reali()
    righe = [f"Conteggio Dwell strategia (dati reali, nessun esito), dati {stamp}", ""]
    memo_l: dict = {}
    anno = lambda d: int(np.datetime64(int(d), "D").astype("datetime64[Y]").astype(int)) + 1970  # noqa: E731
    for a in mk:
        m = mk[a]
        lv = {s: livelli_fonte(m, lc, zc, stamp[a], memo_l) for s, (lc, zc) in FONTI.items()}
        for zs in (20, 80):
            lv[f"LS{zs}"] = livelli_fonte(m, LV0, Z.ZoneCfg(soglia=zs), stamp[a], memo_l)
        for s, L in lv.items():
            ds = sorted(d for d in L if CAMPIONI["tutto"][0] <= d <= CAMPIONI["tutto"][1])
            nl = np.array([len(L[d]) for d in ds])
            gaps = np.concatenate([np.diff(np.log(L[d])) for d in ds if len(L[d]) > 1] or [np.array([])])
            # quante volte il prezzo di fine giorno precedente ha un livello sopra e uno sotto (celle utilizzabili)
            cell = 0
            for d in ds:
                j = (d - m.day0) * E.DAY - 1
                if j >= 0 and m.last_valid[j] >= 0 and len(L[d]):
                    p = m.C[m.last_valid[j]]
                    cell += int((L[d] < p).any() and (L[d] > p).any())
            righe.append(f"{a} {s}: giorni {len(ds)}, livelli/giorno mediana {np.median(nl):.0f} (10°–90° "
                         f"{np.percentile(nl, 10):.0f}–{np.percentile(nl, 90):.0f}), distanza fra adiacenti mediana "
                         f"{100 * np.expm1(np.median(gaps)) if len(gaps) else float('nan'):.2f}%, giorni con un livello sopra e "
                         f"uno sotto il prezzo {cell}")
        reg = {}
        for d in range(*CAMPIONI["tutto"]):
            reg.setdefault(anno(d), []).append(m.regime.get(d, 0))
        righe.append(f"{a} tendenza W3.2 per anno (quota giorni rialzista/ribassista/neutra): " + "; ".join(
            f"{y} {np.mean(np.array(v) == 1):.2f}/{np.mean(np.array(v) == -1):.2f}/{np.mean(np.array(v) == 0):.2f}"
            for y, v in sorted(reg.items())))
        tt = m.m0 + np.arange(0, m.n, 60)
        f = D.folla(m, tt)
        yy = (tt // E.DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
        righe.append(f"{a} affollamento (campioni orari, quota +1/-1/0/sconosciuto): " + "; ".join(
            f"{y} {np.mean(f[yy == y] == 1):.2f}/{np.mean(f[yy == y] == -1):.2f}/{np.mean(f[yy == y] == 0):.2f}/"
            f"{np.mean(~np.isfinite(f[yy == y])):.2f}" for y in np.unique(yy)))
        for s in FONTI:
            for e, cfg in INGRESSI.items():
                c = [x for x in D.candidati(m, lv[s], cfg) if not x["ambiguo"]]
                t_abs = np.array([m.m0 + (x["j"] if e == "Ro" else (x["b_dec"] + 1) * E.BAR) for x in c], np.int64)
                sides = np.array([x["side"] for x in c], int)
                okT = D.filtro_vettoriale(m, sides, t_abs, "T", cfg.ingresso)
                okF = D.filtro_vettoriale(m, sides, t_abs, "F", cfg.ingresso)
                ys = np.array([anno(x["day"]) for x in c])
                righe.append(f"{a} {s}-{e} candidati non ambigui per anno (tutti / con T / con F): " + "; ".join(
                    f"{y} {int((ys == y).sum())}/{int(okT[ys == y].sum())}/{int(okF[ys == y].sum())}" for y in np.unique(ys)))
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
