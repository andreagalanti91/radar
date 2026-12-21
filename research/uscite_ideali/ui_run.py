"""uscite_ideali · esecuzione (PREREG.md §9).

  python3 -I research/uscite_ideali/ui_run.py --verifica        frame reali: W3.2 e motori precedenti riprodotti (solo scarti)
  python3 -I research/uscite_ideali/ui_run.py --conteggio       frame reali: SOLO conteggi (universo, operazioni, finestre, azioni
                                                                per variante, potenza) — nessun capitale, DD o restituzione di variante
  python3 -I research/uscite_ideali/ui_run.py --sintetico       potenza e falsi positivi su universi sintetici (con e senza effetto)
  python3 -I research/uscite_ideali/ui_run.py --prova-pipeline  tutta la fase 2 su un universo sintetico (uscite in UI_OUT)
  python3 -I research/uscite_ideali/ui_run.py --fase2           tutta la fase 2 sui dati reali, una sola volta; rifiuta di partire se
                                                                PREREG.md o il codice non sono committati e invariati (git)
Variabili: UI_PROC (processi paralleli, predefinito 4), UI_OUT (uscite di --sintetico/--prova-pipeline; predefinito lo scratchpad).
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import os
import subprocess
import sys
import time
from dataclasses import replace

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import ui_dati as D  # noqa: E402
import ui_engine as E  # noqa: E402
import ui_stat as S  # noqa: E402
import ui_varianti as V  # noqa: E402

FILES_PREREG = [os.path.join(HERE, f) for f in ("PREREG.md", "ui_dati.py", "ui_engine.py", "ui_stat.py", "ui_varianti.py",
                                                  "ui_sintetico.py", "ui_run.py", "test_ui.py")]
SCRATCH = "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad"
PROC = int(os.environ.get("UI_PROC", "4"))
SEME = 20261221
PAR_FASE2 = dict(B=2000, L=91.0, plac_alt=200, plac_princ=1000)
END = D.END
FINE_S, INIZIO_P = D.S_FINE, D.P_INIZIO
R_GRIGLIA = [round(0.25 - 0.01 * k, 2) for k in range(21)]          # 0,25 → 0,05 (lezione 101)

# campioni: nome → (corse che lo compongono, inizio, fine, tipo di aggregazione)
def campioni_def(alt: list) -> dict:
    c = {"BTC18": (["BTC18"], None, None), "BTC18-NV": (["BTC18"], D.NV[0], D.NV[1]),
         "BTC21": (["BTC21"], None, None), "BTC21-S": (["BTC21"], None, FINE_S), "BTC21-P": (["BTC21"], INIZIO_P, None),
         "ETH21": (["ETH21"], None, None), "ETH21-S": (["ETH21"], None, FINE_S), "ETH21-P": (["ETH21"], INIZIO_P, None),
         "BE21": (["BTC21", "ETH21"], None, None), "BE21-S": (["BTC21", "ETH21"], None, FINE_S), "BE21-P": (["BTC21", "ETH21"], INIZIO_P, None)}
    if alt:
        c.update({"ALT": (alt, None, None), "ALT-S": (alt, None, FINE_S), "ALT-P": (alt, INIZIO_P, None)})
    return c


PRINCIPALI_CAMP = ["BTC18", "BTC21", "ETH21", "BE21", "ALT"]

G: dict = {}        # stato condiviso con i processi figli (fork): ctx, base, finestre


# ================================================================================================ git
def controlla_commit(files=None) -> None:
    """Esce con errore se uno dei file non è tracciato da git o ha modifiche non committate (lezione 132)."""
    for f in files or FILES_PREREG:
        d, b = os.path.dirname(f), os.path.basename(f)
        tracked = subprocess.run(["git", "-C", d, "ls-files", "--error-unmatch", b], capture_output=True).returncode == 0
        dirty = subprocess.run(["git", "-C", d, "status", "--porcelain", "--", b], capture_output=True, text=True).stdout.strip()
        if not tracked or dirty:
            sys.exit(f"--fase2 rifiutato: {f} non è committato o è modificato (lezione 132)")


# ================================================================================================ contesti
def carica_reali(tipo: str = "scanner") -> dict:
    ctx = {}
    for nm, (a, lg, st) in D.PRINCIPALI.items():
        ctx[nm] = E.contesto(D.frame_principale(nm), st, a, nm)
    u = D.universo(tipo)
    for r in u[u["incluso"]].itertuples():
        ctx[f"ALT:{r.ticker}"] = E.contesto(D.frame_alt(r.ticker), r.inizio, None, r.ticker)
    return ctx


def carica_sintetici(n_alt: int, seme: int, effetto: bool = False) -> dict:
    import ui_sintetico as SY
    return {k: E.contesto(f, st, None, k, dvol=dv) for k, (f, st, dv) in SY.universo(n_alt, seme, effetto).items()}


def carica_extra() -> dict:
    """Alt dell'universo «tutte» (anche delistate) non presenti nello scanner, stessi filtri (sensibilità finale)."""
    u, sc = D.universo("tutte"), set(D.universo("scanner")["ticker"])
    return {f"ALT:{r.ticker}": E.contesto(D.frame_alt(r.ticker), r.inizio, None, r.ticker)
            for r in u[u["incluso"] & ~u["ticker"].isin(sc)].itertuples()}


def alt_di(ctx: dict) -> list:
    return [k for k in ctx if k.startswith("ALT:")]


# ================================================================================================ corse
def compatta(r: dict, cx: dict) -> dict:
    n, t0 = len(cx["idx"]), cx["t0"]
    eq = np.full(n, np.nan)
    eq[t0:] = r["equity"].to_numpy(float)
    tr = []
    for t in E.tutte(r):
        acq = [o[0] for o in t.get("opz", []) if o[1] == "acquisto"]
        tr.append(dict(i_entry=t["i_entry"], i_exit=t["i_exit"], chiusa=t["reason"] != "aperta", side=1 if t["side"] == "long" else -1,
                       pnl=t["pnl"], mfe=t["mfe"], real=t["real"], best=t["best"], px0=t["px0"], stop0=t["stop0"], entry=t["entry"],
                       uscite=[(u[0], u[2], u[3]) for u in t["uscite"] if u[3] in E.ADDED], acquisti=acq))
    return dict(eq=eq, t0=t0, trades=tr)


def _lavoro(task):
    nome, rg, forz, forz_opz, rr, slip = task
    cx = G["ctx"][nome]
    fin = G["fin_n"].get(nome) if rg.rientro == "N" else None
    return nome, compatta(E.simula(cx, rg, forz=forz, forz_opz=forz_opz, finestre=fin, r_rischio=rr, slip=slip), cx)


def esegui(tasks: list) -> list:
    if PROC <= 1 or len(tasks) < 4:
        return [_lavoro(t) for t in tasks]
    with mp.get_context("fork").Pool(PROC) as p:
        return list(p.imap(_lavoro, tasks, chunksize=max(1, len(tasks) // (PROC * 8))))


def corse(rg: E.Regola, nomi: list, rr: float | None = None, slip: float | None = None) -> dict:
    return dict(esegui([(n, rg, None, None, rr, slip) for n in nomi]))


def serie(c: dict, nome: str) -> pd.Series:
    cx = G["ctx"][nome]
    return pd.Series(c["eq"][c["t0"]:], cx["idx"][c["t0"]:])


def prepara_base(ctx: dict) -> None:
    G["ctx"] = ctx
    G["base"] = corse(E.W32, list(ctx))
    G["fin_n"] = {k: [(t["i_entry"], t["i_exit"]) for t in v["trades"]] for k, v in G["base"].items()}
    G["fin_r"] = {k: [(t["i_entry"], t["i_exit"], (t["best"] / t["px0"] - 1) * t["side"], t["entry"]) for t in v["trades"] if t["chiusa"]]
                  for k, v in G["base"].items()}
    G["alt"] = alt_di(ctx)
    G["camp"] = campioni_def(G["alt"])


# ================================================================================================ campioni e righe
def eq_campione(runs: dict, camp: str) -> pd.Series:
    nomi, a, b = G["camp"][camp]
    if camp.startswith("ALT"):
        e = S.indice({n: serie(runs[n], n) for n in nomi})
    elif len(nomi) == 2:
        e = S.somma(serie(runs[nomi[0]], nomi[0]), serie(runs[nomi[1]], nomi[1]))
    else:
        e = serie(runs[nomi[0]], nomi[0])
    return S.fetta(e, a, b)


def _in(d: str, a, b) -> bool:
    return (a is None or d >= a) and (b is None or d <= b)


def finestre_campione(runs: dict, camp: str, escludi: set | None = None) -> list:
    nomi, a, b = G["camp"][camp]
    out = []
    for n in nomi:
        cx = G["ctx"][n]
        fin = [w for w in G["fin_r"][n] if _in(w[3], a, b) and not (escludi and (n, w[0]) in escludi)]
        for r in S.restituzione_finestre(fin, runs[n]["eq"], G["base"][n]["eq"], cx["t0"]):
            r["nome"] = n
            out.append(r)
    return out


def azioni(c: dict, nome: str, a=None, b=None) -> int:
    idx = G["ctx"][nome]["idx"]
    k = 0
    for t in c["trades"]:
        for i in [u[0] for u in t["uscite"]] + list(t["acquisti"]):
            if _in(str(idx[i].date()), a, b):
                k += 1
    return k


def riga(runs: dict, camp: str, rgrid: dict | None = None) -> dict:
    ev, ew = eq_campione(runs, camp), eq_campione(G["base"], camp)
    mv, mw = S.met_eq(ev), S.met_eq(ew)
    nomi, a, b = G["camp"][camp]
    tv = [t for n in nomi for t in runs[n]["trades"] if _in(t["entry"], a, b)]
    tw = [t for n in nomi for t in G["base"][n]["trades"] if _in(t["entry"], a, b)]
    sv, sw = S.stat_trade(tv), S.stat_trade(tw)
    fs = S.sintesi_finestre(finestre_campione(runs, camp))
    nz = sum(azioni(runs[n], n, a, b) for n in nomi)
    r = dict(campione=camp, **mv, **{f"w_{k}": v for k, v in mw.items()}, ratio=round(mv["fin"] / mw["fin"], 4),
             ddgain=round(mv["dd"] - mw["dd"], 1), **sv, **{f"w_{k}": v for k, v in sw.items()}, **fs, azioni=nz, agisce=nz > 0)
    r["ridotto_r"], r["ridotto_fin"] = np.nan, np.nan
    if rgrid is not None and camp in rgrid and r["ddgain"] > 0:
        r["ridotto_r"], r["ridotto_fin"] = ridotto(rgrid[camp], mv["dd"])
    return r


def righe(runs: dict, rgrid: dict | None = None) -> dict:
    return {c: riga(runs, c, rgrid) for c in G["camp"]}


# ---------------------------------------------------------------- lezione 101: W3.2 a rischio ridotto allo stesso calo massimo
def griglia_rischio() -> dict:
    out = {c: [] for c in PRINCIPALI_CAMP if c in G["camp"]}
    for rr in R_GRIGLIA:
        runs = corse(E.W32, list(G["ctx"]), rr=rr)
        for c in out:
            m = S.met_eq(eq_campione(runs, c))
            out[c].append((rr, m["fin"], m["dd"]))
    return out


def ridotto(gr: list, dd_obj: float) -> tuple:
    """Il rischio più alto della griglia il cui calo massimo non supera dd_obj (interpolato in DD con il gradino precedente)."""
    prev = None
    for rr, fin, dd in gr:
        if dd >= dd_obj:
            if prev is None or prev[2] == dd:
                return rr, fin
            w = (dd_obj - prev[2]) / (dd - prev[2])
            return round(prev[0] + w * (rr - prev[0]), 4), round(prev[1] + w * (fin - prev[1]))
        prev = (rr, fin, dd)
    return np.nan, np.nan


# ================================================================================================ prove
def _rend(e: pd.Series) -> np.ndarray:
    return e.pct_change().fillna(0.0).to_numpy(float)


def prove(runs: dict, camp: str, par: dict) -> dict:
    ev, ew = eq_campione(runs, camp), eq_campione(G["base"], camp)
    bs = S.boot_stazionario(_rend(ev), _rend(ew), B=par["B"], L=par["L"], seme=SEME)
    fw = finestre_campione(runs, camp)
    d = np.array([r["rest_w"] - r["rest_v"] for r in fw])
    q = np.array([str(pd.Timestamp(r["data"]).to_period("Q")) for r in fw])
    bc = S.boot_cluster(d, q, B=par["B"], seme=SEME)
    dl = np.array([r["dlog"] for r in fw])
    bl = S.blocchi_trimestre(ev.pct_change().fillna(0), ew.pct_change().fillna(0), B=par["B"], seme=SEME)
    return dict(campione=camp, dcd=bs["dcd"], dcd_ic=bs["dcd_ic"], se_dcd=bs["se_dcd"], p_cd=bs["p_cd"], ddgain=bs["ddgain"], ddgain_ic=bs["ddgain_ic"], se_ddgain=bs["se_ddgain"], p_dd=bs["p_dd"],
                restgain_media=bc["stima"], restgain_se=bc["se"], restgain_ic=bc["ic"], p_rest=bc["p"], n_finestre=bc["n"],
                trimestri_finestre=bc["gruppi"], p_main=bs["p_cd"],
                dlog_finestra_media=round(float(dl.mean()), 4) if len(dl) else np.nan,
                dlog_finestra_se=round(float(dl.std(ddof=1) / np.sqrt(len(dl))), 4) if len(dl) > 1 else np.nan,
                dlog_trim=bl["dlog"], dlog_trim_ic=bl["ic"], p_dlog_trim=bl["p"])


def senza3(runs: dict, camp: str) -> dict:
    """Senza le 3 finestre con il Δlog più alto a favore della variante (tutte le finestre, aperte incluse) e, per BTC/ETH, senza
    la finestra che contiene (o precede) il minimo del calo massimo di W3.2: rendimenti azzerati in entrambe le corse."""
    nomi, a, b = G["camp"][camp]
    cand = []
    for n in nomi:
        ev, ew, t0 = runs[n]["eq"], G["base"][n]["eq"], G["ctx"][n]["t0"]
        for (ia, ib) in G["fin_n"][n]:
            sv = ev[ia - 1] if ia - 1 >= t0 else S.CAP
            sw = ew[ia - 1] if ia - 1 >= t0 else S.CAP
            cand.append((np.log(ev[ib] / sv) - np.log(ew[ib] / sw), n, ia, ib))
    cand.sort(reverse=True)
    togli = [(n, ia, ib) for dl, n, ia, ib in cand[:3] if dl > 0]
    if not camp.startswith("ALT"):
        for n in nomi:
            ew = pd.Series(G["base"][n]["eq"])
            dd = ew / ew.cummax() - 1
            it = int(dd.idxmin())
            fin = [w for w in G["fin_n"][n] if w[0] <= it]
            if fin:
                w = max(fin, key=lambda x: x[0])
                if (n, w[0], w[1]) not in togli:
                    togli.append((n, w[0], w[1]))

    def azzera(c: dict, n: str) -> dict:
        e = c["eq"].copy()
        t0 = G["ctx"][n]["t0"]
        r = np.zeros(len(e))
        r[t0] = e[t0] / S.CAP - 1
        r[t0 + 1:] = e[t0 + 1:] / e[t0:-1] - 1
        for (m, ia, ib) in togli:
            if m == n:
                r[ia:ib + 1] = 0.0
        out = np.full(len(e), np.nan)
        out[t0:] = S.CAP * np.cumprod(1 + r[t0:])
        return dict(c, eq=out)

    rv = {n: azzera(runs[n], n) if any(m == n for m, _, _ in togli) else runs[n] for n in nomi}
    rw = {n: azzera(G["base"][n], n) if any(m == n for m, _, _ in togli) else G["base"][n] for n in nomi}
    ev, ew = eq_campione(rv, camp), eq_campione(rw, camp)
    mv, mw = S.met_eq(ev), S.met_eq(ew)
    escl = {(m, ia) for m, ia, _ in togli}
    fw = []
    for n in nomi:
        fin = [w for w in G["fin_r"][n] if _in(w[3], a, b) and (n, w[0]) not in escl]
        fw += S.restituzione_finestre(fin, rv[n]["eq"], rw[n]["eq"], G["ctx"][n]["t0"])
    fs = S.sintesi_finestre(fw)
    return dict(campione=camp, tolte=";".join(f"{m}@{str(G['ctx'][m]['idx'][ia].date())}" for m, ia, _ in togli),
                ratio=round(mv["fin"] / mw["fin"], 4), ddgain=round(mv["dd"] - mw["dd"], 1), restgain=fs["restgain"], cd=mv["cd"], w_cd=mw["cd"])


def per_moneta(runs: dict) -> list:
    out = []
    for n in G["alt"]:
        ev, ew = S.fetta(serie(runs[n], n), None, None), S.fetta(serie(G["base"][n], n), None, None)
        mv, mw = S.met_eq(ev), S.met_eq(ew)
        cx = G["ctx"][n]
        fs = S.sintesi_finestre(S.restituzione_finestre(G["fin_r"][n], runs[n]["eq"], G["base"][n]["eq"], cx["t0"]))
        out.append(dict(moneta=n[4:], ratio=round(mv["fin"] / mw["fin"], 4), ddgain=round(mv["dd"] - mw["dd"], 1),
                        restgain=fs["restgain"], n_fin=fs["n_fin"], azioni=azioni(runs[n], n), operazioni=len(G["base"][n]["trades"])))
    return out


def quota_alt(pm: list, metrica: str) -> float | None:
    x = [r for r in pm if r["azioni"] > 0 and r["operazioni"] > 0 and (metrica == "ddgain" or r["n_fin"] > 0)]
    if not x:
        return None
    return float(np.mean([r[metrica] > 0 for r in x]))


# ---------------------------------------------------------------- placebo: uscite casuali alla stessa frequenza
def _att_giorno(cx: dict, t: dict, att) -> int | None:
    """Primo giorno dell'operazione di W3.2 con miglior chiusura ≥ attivazione (frazione o ("R", m))."""
    s, px0 = t["side"], t["px0"]
    soglia = att[1] * abs(px0 - t["stop0"]) / px0 if isinstance(att, tuple) else float(att)
    if soglia <= 0:
        return t["i_entry"]
    best = cx["O"][t["i_entry"]]
    for i in range(t["i_entry"], t["i_exit"] + 1):
        best = max(best, cx["C"][i]) if s > 0 else min(best, cx["C"][i])
        if (best / px0 - 1) * s >= soglia - 1e-12:
            return i
    return None


def schema_placebo(runs: dict, k: str, nomi: list) -> tuple[dict, int, int]:
    """Per ogni corsa: finestre di W3.2 con le quote delle uscite aggiunte della variante (o il numero di primi acquisti
    d'opzione), i giorni ammessi (dall'attivazione + 1 al giorno prima dell'uscita di W3.2) e la settimana solare di ogni azione
    della variante (per il placebo a blocchi). Ritorna lo schema, le azioni collocate e quelle scartate (fuori finestra o senza
    giorni ammessi)."""
    v = V.PRIMARIE[k]
    opz = v["regola"].opz is not None
    sch, ok, scart = {}, 0, 0
    for n in nomi:
        cx = G["ctx"][n]
        bt = G["base"][n]["trades"]
        az = [(t["acquisti"][0], 1.0) for t in runs[n]["trades"] if t["acquisti"]] if opz else \
             [(i, q) for t in runs[n]["trades"] for (i, q, m) in t["uscite"]]
        if not az:
            continue
        lst = []
        for t in bt:
            dentro = [(i, q) for (i, q) in sorted(az) if t["i_entry"] <= i <= t["i_exit"]]
            qs = [q for i, q in dentro]
            if not qs:
                continue
            sett = [str(cx["idx"][i].to_period("W")) for i, q in dentro]
            ia = _att_giorno(cx, t, v["att"])
            giorni = np.arange(ia + 1, t["i_exit"]) if ia is not None else np.arange(0)
            if len(giorni) >= len(qs):
                lst.append((giorni, qs, sett)); ok += len(qs)
            else:
                scart += len(qs)
        scart += len(az) - sum(1 for (i, q) in az if any(t["i_entry"] <= i <= t["i_exit"] for t in bt))
        if lst:
            sch[n] = lst
    return sch, ok, scart


def _giorni_blocchi(giorni: np.ndarray, sett: list, u: dict) -> np.ndarray:
    """Placebo a blocchi: le azioni della stessa settimana solare (in tutte le monete) usano lo stesso numero casuale u, cioè
    la stessa posizione relativa nella propria finestra; così le uscite simultanee della variante restano simultanee."""
    m = len(giorni)
    pos = sorted(min(int(u[g] * m), m - 1) for g in sett)
    for j in range(1, len(pos)):
        if pos[j] <= pos[j - 1]:
            pos[j] = pos[j - 1] + 1
    if pos[-1] > m - 1:
        pos = [p - (pos[-1] - (m - 1)) for p in pos]
    return giorni[np.array(pos)]


def placebo(runs: dict, k: str, camp: str, n_draw: int, modo: str = "indip") -> dict:
    """Uscite (o acquisti d'opzione) casuali alla stessa frequenza, nelle stesse finestre di W3.2 dopo la stessa attivazione.
    modo "indip": giorno uniforme indipendente per ogni azione; "blocchi": un numero casuale per settimana solare condiviso fra
    monete e finestre (le azioni raggruppate nel tempo restano raggruppate, lezione 151). Statistica: CAGR/DD del campione."""
    v = V.PRIMARIE[k]
    nomi = G["camp"][camp][0]
    sch, ok, scart = schema_placebo(runs, k, nomi)
    cd_var = S.met_eq(eq_campione(runs, camp))["cd"]
    if not sch:
        return dict(campione=camp, modo=modo, p=np.nan, cd_var=cd_var, cd_plac_med=np.nan, n=0, azioni=ok, scartate=scart)
    rp = V.regola_placebo(k)
    opz = v["regola"].opz is not None
    rng = np.random.default_rng(SEME + int(k[1:]) + (1000 if k[0] == "B" else 2000 if k[0] == "C" else 0) + (500 if modo == "blocchi" else 0))
    mw = S.met_eq(eq_campione(G["base"], camp))
    cds, rat, ddg = [], [], []
    LOTTO = 20                                         # estrazioni per lotto (memoria: si tiene solo l'equity del lotto)
    for d0 in range(0, n_draw, LOTTO):
        tasks, chiavi = [], []
        for d in range(d0, min(n_draw, d0 + LOTTO)):
            u = {g: rng.random() for g in sorted({g for lst in sch.values() for _, _, st in lst for g in st})} if modo == "blocchi" else None
            for n, lst in sch.items():
                L = len(G["ctx"][n]["idx"])
                fz, fo = np.zeros(L), np.zeros(L, bool)
                for giorni, qs, st in lst:
                    gg = _giorni_blocchi(giorni, st, u) if u is not None else np.sort(rng.choice(giorni, size=len(qs), replace=False))
                    if opz:
                        fo[gg] = True
                    else:
                        fz[gg] = qs
                tasks.append((n, rp, None, fo, None, None) if opz else (n, rp, fz, None, None, None))
                chiavi.append(d)
        per = {}
        for d, (n, c) in zip(chiavi, esegui(tasks)):
            per.setdefault(d, {})[n] = c
        for d in sorted(per):
            rr = {n: per[d].get(n, G["base"][n]) for n in nomi}
            m = S.met_eq(eq_campione(rr, camp))
            cds.append(m["cd"]); rat.append(m["fin"] / mw["fin"]); ddg.append(m["dd"] - mw["dd"])
    cds = np.array(cds, float)
    return dict(campione=camp, modo=modo, p=float((1 + (cds >= cd_var).sum()) / (n_draw + 1)), cd_var=cd_var,
                cd_plac_med=round(float(np.median(cds)), 3), ratio_plac_med=round(float(np.median(rat)), 3),
                ddgain_plac_med=round(float(np.median(ddg)), 1), n=n_draw, azioni=ok, scartate=scart)


# ================================================================================================ fase 2 (anche su dati sintetici)
def esegui_studio(out_dir: str, par: dict, log=print, extra_alt=None) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    t_start = time.time()
    tempi = {}
    nomi = list(G["ctx"])
    alt = G["alt"]
    t = time.time(); rgrid = griglia_rischio(); tempi["griglia rischio"] = time.time() - t
    log(f"griglia di rischio: {tempi['griglia rischio']:.0f} s")
    tutte_righe, verd, prv, pms, anni_rows = [], [], [], [], []
    # buy & hold e W3.2
    bh = {}
    for n in nomi:
        cx = G["ctx"][n]
        c0 = cx["f"]["close"].iloc[cx["t0"]:]
        e = c0 / (cx["O"][cx["t0"]] * (1 + E.W.SLIP)) * (1 - E.W.FEE_SPOT) * (1 - E.W.FEE_SPOT) * S.CAP
        eq = np.full(len(cx["idx"]), np.nan); eq[cx["t0"]:] = e.to_numpy(float)
        bh[n] = dict(eq=eq, t0=cx["t0"], trades=[])
    for c in G["camp"]:
        mb, mw = S.met_eq(eq_campione(bh, c)), S.met_eq(eq_campione(G["base"], c))
        tutte_righe.append(dict(id="BH", ruolo="buy & hold", nome="Buy & hold", campione=c, **mb))
        tutte_righe.append(dict(id="W32", ruolo="riferimento", nome="W3.2", campione=c, **mw, **S.stat_trade(
            [t for n in G["camp"][c][0] for t in G["base"][n]["trades"] if _in(t["entry"], G["camp"][c][1], G["camp"][c][2])])))
    for c in ("BTC18", "BTC21", "ETH21") + (("ALT",) if alt else ()):
        anni_rows.append(dict(id="W32", campione=c, **S.anni(eq_campione(G["base"], c))))
    righe_var, sens_rows = {}, []
    t = time.time()
    for k, v in V.PRIMARIE.items():
        sub = [n for n in nomi if not (v["solo_principali"] and n.startswith("ALT:"))]
        runs = corse(v["regola"], sub)
        runs.update({n: G["base"][n] for n in nomi if n not in runs})
        x = righe(runs, rgrid)
        righe_var[k] = (x, runs)
        for c, r in x.items():
            tutte_righe.append(dict(id=k, ruolo="variante", nome=v["nome"], **r))
        for c in ("BTC18", "BTC21", "ETH21") + (("ALT",) if alt and not v["solo_principali"] else ()):
            anni_rows.append(dict(id=k, campione=c, **S.anni(eq_campione(runs, c))))
        vic = []
        for j, rv in enumerate(v["vicini"]):
            rr = corse(rv, sub); rr.update({n: G["base"][n] for n in nomi if n not in rr})
            xv = righe(rr)
            vic.append(xv)
            for c, r in xv.items():
                tutte_righe.append(dict(id=k, ruolo=f"vicino {j + 1}", nome=rv.nome, **r))
        righe_var[k] = (x, runs, vic)
        for rs in V.sensibilita().get(k, []):
            rr = corse(rs, sub); rr.update({n: G["base"][n] for n in nomi if n not in rr})
            for c, r in righe(rr).items():
                if c in PRINCIPALI_CAMP:
                    sens_rows.append(dict(id=k, ruolo="sensibilità", nome=rs.nome, **r))
        log(f"{k}: corse, vicini e sensibilità ({time.time() - t:.0f} s)")
    tempi["varianti, vicini, sensibilità"] = time.time() - t
    # prove, senza 3, per moneta, placebo
    t = time.time()
    ps = {}
    for k, v in V.PRIMARIE.items():
        x, runs, vic = righe_var[k]
        cp = "BE21" if v["solo_principali"] or not alt else "ALT"
        pr = {c: prove(runs, c, par) for c in ((cp, "BE21", "ALT-S", "ALT-P") if cp == "ALT" else ("BE21", "BE21-S", "BE21-P"))}
        ps[k] = pr[cp]["p_main"]
        s3 = {c: senza3(runs, c) for c in (("ALT", "BE21") if cp == "ALT" else ("BE21",))}
        pm = per_moneta(runs) if cp == "ALT" else []
        for r in pm:
            pms.append(dict(id=k, **r))
        tp = time.time()
        nd = par["plac_alt"] if cp == "ALT" else par["plac_princ"]
        pi, pb = placebo(runs, k, cp, nd, "indip"), placebo(runs, k, cp, nd, "blocchi")
        pl = dict({f"indip_{a}": b for a, b in pi.items()}, **{f"blocchi_{a}": b for a, b in pb.items()},
                  p=max(pi["p"], pb["p"]) if pi["p"] == pi["p"] and pb["p"] == pb["p"] else np.nan)
        righe_var[k] = (x, runs, vic, pr, s3, pm, pl)
        for c, p in pr.items():
            prv.append(dict(id=k, nome=v["nome"], principale=c == cp, **p, **({f"plac_{a}": b for a, b in pl.items()} if c == cp else {}),
                            **({f"senza3_{a}": b for a, b in s3[c].items()} if c in s3 else {})))
        log(f"{k}: prove e placebo ({time.time() - tp:.0f} s)")
    tempi["prove e placebo"] = time.time() - t
    ok = S.holm(ps, V.M_HOLM)
    cpk = {k: ("BE21" if v["solo_principali"] or not alt else "ALT") for k, v in V.PRIMARIE.items()}
    ok_s = S.holm({k: righe_var[k][3][cpk[k] + "-S"]["p_main"] for k in V.PRIMARIE}, V.M_HOLM)     # Holm anche in sviluppo (descrittivo)
    ok_p = S.holm({k: righe_var[k][3][cpk[k] + "-P"]["p_main"] for k in V.PRIMARIE}, V.M_HOLM)
    a01 = righe_var["A01"][0]
    for k, v in V.PRIMARIE.items():
        x, runs, vic, pr, s3, pm, pl = righe_var[k]
        cp = "BE21" if v["solo_principali"] or not alt else "ALT"
        if cp == "ALT":
            met = "ddgain" if x["ALT"]["ddgain"] >= 3 else ("restgain" if x["ALT"]["restgain"] >= 15 else "ddgain")
            qa = quota_alt(pm, met)
        else:
            qa = None
        stabile = pr[cp + "-S"]["dcd"] > 0 and pr[cp + "-P"]["dcd"] > 0          # k: Δ(CAGR/DD) > 0 in sviluppo e in prova
        g = S.giudica(x, vic, s3, pl["p"], ok[k] and stabile, a01, qa, v["solo_principali"] or not alt)
        verd.append(dict(id=k, nome=v["nome"], fam=v["fam"], p_main=round(ps[k], 4), holm=ok[k], dcd_S=pr[cp + "-S"]["dcd"],
                         dcd_P=pr[cp + "-P"]["dcd"], p_S=pr[cp + "-S"]["p_main"], holm_S=ok_s[k], p_P=pr[cp + "-P"]["p_main"], holm_P=ok_p[k],
                         p_plac=pl["p"], quota_alt=qa, **g))
    # sensibilità finali (solo per le varianti «passa» o «resta ipotesi» con le alt): slittamento 0,5% sulle alt (anche W3.2) e
    # universo «tutte» (anche delistate); descrittive, non cambiano il verdetto (PREREG §8)
    t = time.time()
    cand = [v["id"] for v in verd if v["verdetto"] in ("passa", "resta ipotesi") and not V.PRIMARIE[v["id"]]["solo_principali"]]
    if cand and alt:
        base0 = G["base"]
        bs = corse(E.W32, alt, slip=0.005)
        G["base"] = dict(base0, **bs)
        for k in cand:
            rr = dict(righe_var[k][1], **corse(V.PRIMARIE[k]["regola"], alt, slip=0.005))
            for c in ("ALT", "ALT-S", "ALT-P"):
                sens_rows.append(dict(id=k, ruolo="sensibilità", nome=V.PRIMARIE[k]["nome"] + " · slittamento 0,5% sulle alt", **riga(rr, c)))
        G["base"] = base0
        if extra_alt is not None:
            ex = extra_alt()
            G["ctx"].update(ex)
            bx = corse(E.W32, list(ex))
            G["base"].update(bx)
            for n, c in bx.items():
                G["fin_n"][n] = [(t_["i_entry"], t_["i_exit"]) for t_ in c["trades"]]
                G["fin_r"][n] = [(t_["i_entry"], t_["i_exit"], (t_["best"] / t_["px0"] - 1) * t_["side"], t_["entry"]) for t_ in c["trades"] if t_["chiusa"]]
            G["camp"]["ALT-T"] = (alt + list(ex), None, None)
            for k in cand:
                rr = dict(righe_var[k][1], **corse(V.PRIMARIE[k]["regola"], list(ex)))
                sens_rows.append(dict(id=k, ruolo="sensibilità", nome=V.PRIMARIE[k]["nome"] + " · universo «tutte» (anche delistate)", **riga(rr, "ALT-T")))
    tempi["sensibilità finali"] = time.time() - t
    pd.DataFrame(tutte_righe + sens_rows).to_csv(os.path.join(out_dir, "righe.csv"), index=False)
    pd.DataFrame(prv).to_csv(os.path.join(out_dir, "prove.csv"), index=False)
    pd.DataFrame(pms).to_csv(os.path.join(out_dir, "per_moneta.csv"), index=False)
    pd.DataFrame(verd).to_csv(os.path.join(out_dir, "verdetti.csv"), index=False)
    pd.DataFrame(anni_rows).to_csv(os.path.join(out_dir, "anni.csv"), index=False)
    pd.DataFrame([dict(campione=c, r=a, fin=b, dd=d) for c, gr in rgrid.items() for a, b, d in gr]).to_csv(os.path.join(out_dir, "griglia_rischio.csv"), index=False)
    tempi["totale"] = time.time() - t_start
    scrivi_sintesi(out_dir, tutte_righe, verd, prv, tempi)
    return dict(verdetti=verd, tempi=tempi)


def scrivi_sintesi(out_dir: str, rows: list, verd: list, prv: list, tempi: dict) -> None:
    df = pd.DataFrame(rows)
    L = ["uscite_ideali · sintesi (generata da ui_run.py; i numeri sono in righe.csv, prove.csv, verdetti.csv)", ""]
    for c in [x for x in ("BTC21", "ETH21", "BE21", "ALT", "BTC18") if x in set(df["campione"])]:
        L.append(f"== {c} · capitale finale da 10.000 $ (calo massimo %), rapporto con W3.2, Δ calo massimo, Δ restituzione mediana")
        for _, r in df[(df["campione"] == c) & (df["ruolo"].isin(["buy & hold", "riferimento", "variante"]))].iterrows():
            if r["ruolo"] == "variante":
                L.append(f"  {r['nome'][:70]:70s} {r['fin']:>10,.0f} ({r['dd']:6.1f}) ×{r['ratio']:.3f} ΔDD {r['ddgain']:+5.1f} Δrest {r['restgain']:+6.1f} WR {r['wr']:5.1f} n {r['n']:.0f}")
            else:
                L.append(f"  {r['nome'][:70]:70s} {r['fin']:>10,.0f} ({r['dd']:6.1f})")
        L.append("")
    L.append("== verdetti (Holm m = %d)" % V.M_HOLM)
    for v in verd:
        crit = "".join(k if v.get(k) else ("·" if v.get(k) is None else "-") for k in "abcdefghijk")
        L.append(f"  {v['nome'][:70]:70s} p {v['p_main']:.4f} Holm {'sì' if v['holm'] else 'no'} placebo {v['p_plac']} criteri {crit} → {v['verdetto']}")
    L.append("")
    L.append("tempi (s): " + ", ".join(f"{k} {v:.0f}" for k, v in tempi.items()))
    with open(os.path.join(out_dir, "risultati.txt"), "w") as f:
        f.write("\n".join(L) + "\n")


# ================================================================================================ modalità
def verifica() -> None:
    """Frame reali: (1) motore vuoto = radar.weekly.simulate su BTC/ETH e su ogni alt inclusa; (2) regole già usate = motori di
    research/uscite (regole.simula: F1-G1, F2, F3-M50, F4-FLOW) e research/tp_capitolazione (eccesso). Stampa solo scarti."""
    import regole as R
    sys.path.insert(0, os.path.join(D.ROOT, "research", "tp_capitolazione"))
    import tp_cap_engine as TC
    out = ["uscite_ideali · verifica del motore sui frame reali (solo scarti; nessun rendimento di variante)"]
    ctx = carica_reali("scanner")
    peg, ntr = 0.0, 0
    for k, cx in ctx.items():
        ref = E.W.simulate(cx["f"], start=cx["start"])
        mio = E.simula(cx)
        dd = float((ref["equity"] - mio["equity"]).abs().max())
        peg = max(peg, dd)
        ntr += len(ref["trades"]) + bool(ref["open"])
        if k in D.PRINCIPALI:
            out.append(f"{k}: radar.weekly {ref['equity'].iloc[-1]:,.0f} $ · motore {mio['equity'].iloc[-1]:,.0f} $ · riferimento "
                       f"{D.RIF_W32[k]:,} $ · scarto massimo dell'equity {dd:.2e} $")
    out.append(f"alt incluse {len(alt_di(ctx))}: scarto massimo dell'equity su tutte le corse {peg:.2e} $ · operazioni {ntr}")
    # (2) confronto con regole.simula (stessi frame: BTC 2018/2021, ETH 2021)
    cmp = [("F1-G1", R.F1("G1", sl=None), E.Regola(tp=((0.10, 1 / 3), (0.20, 1 / 3)))),
           ("F2 +30/−10", R.F2(0.30, 0.10, sl=None), E.Regola(scal=(0.30, 0.10, 0.10))),
           ("F3-M50", R.F3(0.50, 0.5), V.PRIMARIE["A07"]["regola"]),
           ("F3-T50", R.F3(0.50, 1.0), E.Regola(sl=0.20, tetto=(((0.15, 0.5),), 1.0))),
           ("F4-FLOW", R.F4("FLOW"), V.PRIMARIE["A09"]["regola"]),
           ("F0", R.F0(), E.Regola(sl=0.20))]
    per = {"BTC18": ("BTC", "2018"), "BTC21": ("BTC", "2021"), "ETH21": ("ETH", "2021")}
    for nm, rr, mine in cmp:
        sc = 0.0
        for k, (a, p) in per.items():
            x = R.simula(R.contesto(a, p), rr)["equity"]
            y = E.simula(ctx[k], mine)["equity"]
            sc = max(sc, float((x - y).abs().max()))
        out.append(f"{nm}: scarto massimo dell'equity contro research/uscite/regole.simula {sc:.2e} $")
    for nm, ev, mine in (("eccesso A2 (vendi 50%)", ("A", 2.0), E.Regola(ecc=("LS", 2.0, 99.0, 0.5))),
                         ("eccesso B4 (vendi 50%)", ("B", 4.0), E.Regola(ecc=("LS", 99.0, 4.0, 0.5)))):
        sc = 0.0
        for k in per:
            x = TC.simulate(ctx[k]["f"], start=ctx[k]["start"], rule={"ev": ev, "act": ("sell", 0.5)})["equity"]
            y = E.simula(ctx[k], mine)["equity"]
            sc = max(sc, float((x - y).abs().max()))
        out.append(f"{nm}: scarto massimo dell'equity contro research/tp_capitolazione/tp_cap_engine {sc:.2e} $")
    # (3) segnali F4-FLOW uguali a regole.segnali
    for k, (a, p) in per.items():
        l1, s1 = R.segnali(a, R.PERIODI[(a, p)][0], "FLOW")
        l2, s2 = D.segnali_flow(ctx[k]["f"], a)
        ix = ctx[k]["idx"]
        d = int((l1.reindex(ix, fill_value=False).to_numpy(bool) != l2).sum() + (s1.reindex(ix, fill_value=False).to_numpy(bool) != s2).sum())
        out.append(f"segnali F4-FLOW {k}: giorni diversi da regole.segnali {d}")
    txt = "\n".join(out)
    print(txt)
    with open(os.path.join(HERE, "verifica.txt"), "w") as f:
        f.write(txt + "\n")


def conteggio() -> None:
    """Dati reali, SOLO conteggi: universo, operazioni e finestre di W3.2, azioni per variante (quante finestre tocca), potenza
    (deviazione standard della restituzione di W3.2 per finestra, correlazione intra-trimestre, W3.2 a rischio 0,225 come
    calibratore del rumore del calo massimo). Nessun capitale, calo massimo o restituzione di alcuna variante."""
    out = ["uscite_ideali · CONTEGGI sui dati reali (fase 1; nessun esito di variante)", ""]
    u = D.universo("scanner"); ut = D.universo("tutte")
    out.append(f"universo scanner: {len(u)} alt (BTC/ETH esclusi) · incluse {int(u.incluso.sum())} · escluse: "
               + ", ".join(f"{m} {c}" for m, c in u[~u.incluso].motivo.value_counts().items()))
    out.append(f"sensibilità «tutte» (anche delistate): {len(ut)} alt · incluse {int(ut.incluso.sum())}")
    x = u[u.incluso]
    out.append(f"inizio del test: {x.inizio.min()} → {x.inizio.max()} (mediana {sorted(x.inizio)[len(x) // 2]}); giorni mediani {int(x.giorni.median())}; "
               f"liquidità mediana {x.liq_musd.median():.0f} M$/giorno")
    out.append("incluse: " + " ".join(f"{r.ticker}({r.inizio[:7]})" for r in x.itertuples()))
    ctx = carica_reali("scanner")
    prepara_base(ctx)
    out.append("")
    out.append("OPERAZIONI DI W3.2 (chiuse + aperta) e FINESTRE CHIUSE per miglior chiusura")
    for c, (nomi, a, b) in G["camp"].items():
        tr = [t for n in nomi for t in G["base"][n]["trades"] if _in(t["entry"], a, b)]
        fr = [w for n in nomi for w in G["fin_r"][n] if _in(w[3], a, b)]
        out.append(f"  {c:9s} operazioni {len(tr):4d} (long {sum(t['side'] > 0 for t in tr)}, short {sum(t['side'] < 0 for t in tr)}) · finestre chiuse "
                   f"{len(fr):4d}: ≥10% {sum(w[2] >= 0.10 for w in fr)}, ≥20% {sum(w[2] >= 0.20 for w in fr)}, ≥30% {sum(w[2] >= 0.30 for w in fr)}, ≥50% {sum(w[2] >= 0.50 for w in fr)}")
    # potenza: restituzione di W3.2 per finestra (quota classica), ICC per trimestre d'ingresso
    fw = [r for r in finestre_campione(G["base"], "ALT")]
    rw = np.array([r["rest_w"] for r in fw]); q = np.array([str(pd.Timestamp(r["data"]).to_period("Q")) for r in fw])
    icc, mbar = S.icc_gruppi(rw, q)
    deff = 1 + (mbar - 1) * icc
    sd = float(rw.std(ddof=1))
    a1 = 0.05 / V.M_HOLM
    out.append("")
    out.append(f"POTENZA · restituzione di W3.2 per finestra (alt, MFE in chiusura ≥ 10%): n {len(rw)}, deviazione standard {sd:.1f} punti, "
               f"ICC per trimestre {icc:.3f}, finestre per trimestre {mbar:.1f}, effetto di disegno {deff:.2f}")
    for dlt in (10, 15):
        for rho, lab in ((0.5, "ρ 0,5 (σ_d = σ)"), (0.75, "ρ 0,75")):
            sdd = sd * np.sqrt(2 * (1 - rho))
            out.append(f"  per vedere {dlt} punti ({lab}, potenza 80%): α 0,05/{V.M_HOLM} → {S.n_potenza(sdd, dlt, a1, deff=deff):.0f} finestre; "
                       f"α 0,05 → {S.n_potenza(sdd, dlt, 0.05, deff=deff):.0f}")
    fb = [r for r in finestre_campione(G["base"], "BE21")]
    out.append(f"  BTC+ETH dal 2021: {len(fb)} finestre con MFE ≥ 10% → da sole non bastano per 10 punti (servono le alt)")
    # calo massimo: W3.2 a rischio 0,225 come calibratore (non è una variante d'uscita)
    rr = corse(E.W32, list(ctx), rr=0.225)
    for c in ("ALT", "BE21"):
        ev, ew = eq_campione(rr, c), eq_campione(G["base"], c)
        bs = S.boot_stazionario(_rend(ev), _rend(ew), B=1000, L=91.0, seme=SEME)
        z = S.NormalDist().inv_cdf(1 - a1) + S.NormalDist().inv_cdf(0.8)
        out.append(f"  calo massimo {c}: errore standard del ΔDD (bootstrap stazionario, blocchi 91 g) per W3.2 a rischio 0,225 contro 0,25 = "
                   f"{bs['se_ddgain']:.2f} punti → effetto minimo rilevabile ≈ {z * bs['se_ddgain']:.1f} punti con α 0,05/{V.M_HOLM}, potenza 80%")
    # azioni per variante (quante finestre di W3.2 tocca): conteggi, nessun rendimento
    out.append("")
    out.append("AZIONI PER VARIANTE PRIMARIA (finestre di W3.2 toccate / azioni aggiunte) · ALT · BTC dal 2021 · ETH dal 2021 · BTC 2018–20")
    for k, v in V.PRIMARIE.items():
        sub = [n for n in ctx if not (v["solo_principali"] and n.startswith("ALT:"))]
        runs = corse(v["regola"], sub)
        def tocc(nomi, a=None, b=None):
            ft, na = 0, 0
            for n in nomi:
                if n not in runs:
                    continue
                idx = ctx[n]["idx"]
                ii = [i for t in runs[n]["trades"] for i in [u[0] for u in t["uscite"]] + list(t["acquisti"]) if _in(str(idx[i].date()), a, b)]
                na += len(ii)
                ft += sum(1 for (ia, ib) in G["fin_n"][n] if any(ia <= i <= ib for i in ii))
            return f"{ft}/{na}"
        out.append(f"  {v['nome'][:72]:72s} ALT {tocc(G['alt']) if not v['solo_principali'] else '—':>9s} · BTC21 {tocc(['BTC21']):>6s} · "
                   f"ETH21 {tocc(['ETH21']):>6s} · BTC18-NV {tocc(['BTC18'], *D.NV):>6s}")
    txt = "\n".join(out)
    print(txt)
    with open(os.path.join(HERE, "conteggio.txt"), "w") as f:
        f.write(txt + "\n")


def sintetico(n_univ: int = 10, n_alt: int = 60) -> None:
    """Potenza e falsi positivi del confronto principale (p Holm) su universi sintetici: effetto=False (nessuna struttura negli
    eccessi) ed effetto=True (gli eccessi a 60 giorni rientrano). Regole: A01, B02, B09. B = 2000 come in fase 2."""
    od = os.environ.get("UI_OUT", os.path.join(SCRATCH, "sintetico"))
    os.makedirs(od, exist_ok=True)
    par = dict(B=2000, L=91.0)
    righe_s = []
    t0 = time.time()
    for eff in (False, True):
        for s in range(n_univ):
            prepara_base(carica_sintetici(n_alt, 100 + s, eff))
            for k in ("A01", "B02", "B09"):
                runs = corse(V.PRIMARIE[k]["regola"], list(G["ctx"]))
                x = riga(runs, "ALT")
                p = prove(runs, "ALT", par)
                righe_s.append(dict(effetto=eff, universo=s, id=k, ratio=x["ratio"], ddgain=x["ddgain"], restgain=x["restgain"],
                                    dcd=p["dcd"], p_dd=p["p_dd"], p_rest=p["p_rest"], p_main=p["p_main"]))
            print(f"effetto {eff} universo {s}: {time.time() - t0:.0f} s", flush=True)
    df = pd.DataFrame(righe_s)
    df.to_csv(os.path.join(od, "sintetico.csv"), index=False)
    L = [f"uscite_ideali · prova sintetica ({n_univ} universi × {n_alt} alt per mondo; B = 2000; tempo {time.time() - t0:.0f} s)"]
    for (eff, k), g in df.groupby(["effetto", "id"]):
        L.append(f"effetto {eff!s:5s} {k}: ratio mediano {g.ratio.median():.3f} · ΔDD mediano {g.ddgain.median():+.1f} · Δrest mediano "
                 f"{g.restgain.median():+.1f} · Δcd mediano {g.dcd.median():+.3f} · quota p_cd ≤ 0,05/38 {np.mean(g.p_main <= 0.05 / 38):.2f} · "
                 f"≤ 0,05 {np.mean(g.p_main <= 0.05):.2f} · (meccanici: p_rest ≤ 0,05 {np.mean(g.p_rest <= 0.05):.2f}, p_DD ≤ 0,05 {np.mean(g.p_dd <= 0.05):.2f})")
    txt = "\n".join(L)
    print(txt)
    with open(os.path.join(od, "sintetico.txt"), "w") as f:
        f.write(txt + "\n")


def prova_pipeline() -> None:
    """Tutta la fase 2 su un universo sintetico. Predefinito: 20 alt, B 200, placebo 10/20 (prova rapida). UI_PIPE_PIENA=1:
    94 alt e i parametri della fase 2 (B 2000, placebo 200/1000) per misurare i tempi reali."""
    piena = os.environ.get("UI_PIPE_PIENA") == "1"
    od = os.environ.get("UI_OUT", os.path.join(SCRATCH, "pipeline_piena" if piena else "pipeline"))
    t = time.time()
    prepara_base(carica_sintetici(94 if piena else 20, 7, False))
    print(f"base sintetica ({len(G['ctx'])} corse): {time.time() - t:.1f} s", flush=True)
    par = PAR_FASE2 if piena else dict(B=200, L=91.0, plac_alt=10, plac_princ=20)
    def extra():
        return {k.replace("ALT:S", "ALT:X"): v for k, v in carica_sintetici(5, 99, False).items() if k.startswith("ALT:")}
    r = esegui_studio(od, par, log=lambda s: print(s, flush=True), extra_alt=extra)
    print("verdetti:", pd.DataFrame(r["verdetti"])["verdetto"].value_counts().to_dict())
    print("tempi:", {k: round(v) for k, v in r["tempi"].items()}, "→", od)


def fase2() -> None:
    controlla_commit()
    if os.path.exists(os.path.join(HERE, "risultati.txt")):
        sys.exit("--fase2 rifiutato: risultati.txt esiste già (la fase 2 si esegue una sola volta)")
    head = subprocess.run(["git", "-C", HERE, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    t = time.time()
    prepara_base(carica_reali("scanner"))
    log_path = os.path.join(HERE, "fase2.log")
    with open(log_path, "w") as lg:
        def log(s):
            lg.write(s + "\n"); lg.flush(); print(s, flush=True)
        log(f"fase 2 · commit {head} · {time.strftime('%Y-%m-%d %H:%M:%S')} · corse {len(G['ctx'])} · base {time.time() - t:.0f} s")
        esegui_studio(HERE, PAR_FASE2, log=log, extra_alt=carica_extra)
        log(f"fine · {time.time() - t:.0f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for o in ("--verifica", "--conteggio", "--sintetico", "--prova-pipeline", "--fase2"):
        g.add_argument(o, action="store_true")
    a = ap.parse_args()
    if a.verifica:
        verifica()
    elif a.conteggio:
        conteggio()
    elif a.sintetico:
        sintetico()
    elif a.prova_pipeline:
        prova_pipeline()
    else:
        fase2()
