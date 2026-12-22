"""esame_w32 · esecuzione (PREREG.md §8).

  python3 -I research/esame_w32/es_run.py --verifica        W3.2 ufficiale riprodotta, candele a 1 minuto coerenti: SOLO scarti
  python3 -I research/esame_w32/es_run.py --conteggio       SOLO conteggi (prove del progetto, operazioni, blocchi, uscite)
  python3 -I research/esame_w32/es_run.py --sintetico       falsi positivi e potenza di D1–D7 su mercati sintetici
  python3 -I research/esame_w32/es_run.py --prova-pipeline  tutta la fase 2 su un universo sintetico (uscite nello scratchpad)
  python3 -I research/esame_w32/es_run.py --fase2           dati reali, UNA sola volta: rifiuta se un file del PREREG non è
                                                            committato, se esistono già risultati o se mancano le candele a 1 minuto
Variabili: ES_PROC (processi, predefinito 4), ES_OUT (uscite di prova), ES_CACHE (cartella delle candele a 1 minuto)."""
from __future__ import annotations

import argparse
import math
import multiprocessing as mp
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import es_conteggio as EC  # noqa: E402
import es_dati as ED  # noqa: E402
import es_motore as M  # noqa: E402
import es_sintetico as SY  # noqa: E402
import es_stat as S  # noqa: E402

W = ED.W
FILES = [os.path.join(HERE, f) for f in ("PREREG.md", "es_conteggio.csv", "es_conteggio.py", "es_dati.py", "es_motore.py", "es_stat.py",
                                         "es_sintetico.py", "es_run.py", "test_es.py")]
ESITI = ("risultati.txt", "fase2.log", "decisioni.csv")
PROC = int(os.environ.get("ES_PROC", "4"))
SEME = 20261221
M_TEST = 5                                     # prove che decidono: D1, D4, D5, D6, D7 (D2 e D3 sono stime: senza potenza, PREREG §7)
PAR = dict(B_flusso=1000, blocchi=(8, 4, 13), B_flusso_sens=300, B_boot=10000, B_ep=5000, B_pari=5000, L=91.0)
ANNI = (1, 3, 5)
N_CENTRALE = EC.totali(EC.leggi())["centrale"]
PRIN = ("BTC21", "ETH21")
META = {"BTC21": "2024-01-01", "ETH21": "2024-01-01", "BTC18": "2021-01-01"}   # seconda metà per la tenuta della classifica
G: dict = {}


# ================================================================================================ contesti
def prepara(fr: dict, alt: dict, vol: dict, minuti) -> dict:
    """fr: frame dei principali; alt: ticker → (frame, inizio); vol: ticker → volume in dollari; minuti(asset, mercato) → dict."""
    cx = {k: M.contesto(fr[k], ED.START[k]) for k in ED.START}
    for t, (f, st) in alt.items():
        cx["ALT:" + t] = M.contesto(f, st)
    for c in cx.values():
        c["cd"] = M.condizioni(c)
        c["sett"] = np.array([(d - pd.Timestamp("2016-01-03")).days // 7 for d in c["w"].index[c["ok"]]])
        c["vivi"] = (c["dj"] >= c["t0"] - 1) & np.isfinite(c["flow"])
        c["date"] = c["idx"][c["t0"]:]
        c["base"] = M.corsa(c, c["cd"], M.segnali(c["cd"], c["flow"], c["flow"]), stato=True)
    al = [k for k in cx if k.startswith("ALT:")]
    ctx = dict(cx=cx, alt=al, minuti=minuti, fr=fr)
    if al:
        cal = pd.date_range(min(cx[k]["date"][0] for k in al), max(cx[k]["date"][-1] for k in al), freq="D")
        att = pd.DataFrame(False, index=cal, columns=al)
        for k in al:
            att.loc[(cal >= cx[k]["date"][0]) & (cal <= cx[k]["date"][-1]), k] = True
        v = pd.DataFrame({k: vol[k[4:]] for k in al})
        v = v.reindex(pd.date_range(min(v.index[0], cal[0]), cal[-1], freq="D"))
        med = v.rolling(90, min_periods=30).median().shift(1).reindex(cal)
        ctx.update(cal=cal, att=att.to_numpy(bool), fasce=ED.fasce(v, att).to_numpy(int), liq5=(med >= ED.D.LIQ_MIN_USD).to_numpy(bool))
    return ctx


def reali() -> dict:
    u = ED.alt_incluse()
    alt = {r.ticker: (ED.D.frame_alt(r.ticker), r.inizio) for r in u.itertuples()}
    return prepara(ED.principali(), alt, {t: ED.volume_usd(t) for t in alt}, ED.minuti)


def sintetici(seme: int, n_alt: int, trend: float, info: float, barre: int = 24) -> dict:
    u = SY.universo(seme, n_alt, trend, info)
    rng = np.random.default_rng([seme, 5])
    vol = {t: pd.Series(np.exp(rng.normal(17, 1.2) + np.cumsum(rng.normal(0, 0.03, len(f)))), index=f.index) for t, (f, _) in u["ALT"].items()}
    mn = {a: SY.minuti_finti(u[k], rng, barre) for a, k in (("BTC", "BTC21"), ("ETH", "ETH21"))}
    return prepara({k: u[k] for k in ED.START}, u["ALT"], vol, lambda a, m: mn[a])


def appaia(ctx: dict, eqs: dict | None = None) -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
    """Rendimenti giornalieri di BTC21 ed ETH21 sulle date comuni (dal 11/01/2021)."""
    a, b = (ctx["cx"][k] for k in PRIN)
    ea, eb = (eqs or {k: ctx["cx"][k]["base"]["eq"] for k in PRIN})["BTC21"], (eqs or {k: ctx["cx"][k]["base"]["eq"] for k in PRIN})["ETH21"]
    ra, rb = pd.Series(S.rend(ea), a["date"]), pd.Series(S.rend(eb), b["date"])
    d = ra.index.intersection(rb.index)
    return d, ra[d].to_numpy(), rb[d].to_numpy()


def eq_insieme(ra: np.ndarray, rb: np.ndarray) -> np.ndarray:
    return (np.cumprod(1 + ra) + np.cumprod(1 + rb)) / 2


# ================================================================================================ Q1
def q1(ctx: dict) -> dict:
    tot = EC.totali(EC.leggi())
    out = dict(tot=tot, righe=[], dsr=[], famiglia=[])
    for k in ("BTC21", "BTC18", "ETH21"):
        cx = ctx["cx"][k]
        X, K, iw = M.pannello(cx)
        t0 = cx["t0"]
        r = np.r_[0.0, np.diff(cx["Cn"]) / cx["Cn"][:-1]][t0:]
        ms = S.max_spostamento(X, K, r, cx["FUn"][t0:], iw)
        R = X * r - np.minimum(X, 0) * cx["FUn"][t0:] - K
        ok = R.std(axis=1) > 0
        Z = np.corrcoef(R[ok])
        rho = float((Z.sum() - len(Z)) / (len(Z) * (len(Z) - 1)))
        e = np.r_[1.0, cx["base"]["eq"]]
        rs = e[7::7] / e[:-7:7] - 1 if len(e) > 7 else S.rend(e)
        anni = len(cx["base"]["eq"]) / 365.25
        sr = S.sharpe(rs, 365.25 / 7)
        sdp, sd0 = float(np.std(ms["sr_conf"][ok], ddof=1)), 1 / math.sqrt(anni)
        pn = np.array([t["pnl"] for t in cx["base"]["trades"]])
        z = (rs - rs.mean()) / rs.std()
        out["righe"].append(dict(campione=k, sharpe_sett=round(sr, 2), sharpe_giorn=round(S.sharpe(S.rend(cx["base"]["eq"])), 2), settimane=len(rs),
                                 asimm=round(float((z ** 3).mean()), 2), curtosi=round(float((z ** 4).mean()), 2), rho=round(rho, 2),
                                 sd_prove=round(sdp, 3), sd_caso=round(sd0, 3), p_max=round(ms["p"], 4), p_solo=round(ms["p_solo"], 4),
                                 rango=f"{ms['rango']}/{ms['n_conf']}", max_caso_med=round(ms["max_med"], 2), max_caso_95=round(ms["max95"], 2),
                                 sr_appr=round(ms["oss"], 2), spostamenti=ms["n_sh"]))
        for nome, N in (("1", 1), ("10", 10), ("basso", tot["basso"]), ("centrale", tot["centrale"]), ("alto", tot["alto"])):
            for corr, Ne in (("tutte distinte", N), ("corrette per correlazione", S.n_effettivo(N, rho))):
                for var, sd in (("fra le prove ricostruite", sdp), ("prove indipendenti senza abilità", sd0)):
                    s0 = S.max_atteso(Ne, sd)
                    out["dsr"].append(dict(campione=k, prove=nome, N=N, conteggio=corr, N_usato=round(Ne, 1), varianza=var, sharpe_caso=round(s0, 2),
                                           sharpe_netto=round(sr - s0, 2), DSR_settimane=round(S.psr(rs, s0, 365.25 / 7), 3),
                                           DSR_operazioni=round(S.psr(pn, s0, len(pn) / anni), 3)))
        meta = int(cx["date"].searchsorted(pd.Timestamp(META[k])))
        rg = S.restringi(X, K, r, cx["FUn"][t0:], iw, slice(0, len(M.griglia_w())), meta)
        out["famiglia"].append(dict(campione=k, meta_dal=META[k]) | {a: round(b, 2) for a, b in rg.items()})
        out[k] = dict(p=ms["p"], sr=sr, taglio=rg["taglio"], taglio_duro=max(0.0, S.max_atteso(tot["centrale"], sdp)),
                      dsr=S.psr(rs, S.max_atteso(tot["centrale"], sdp), 365.25 / 7))
    return out


# ================================================================================================ Q2
MODI = ("ingresso", "uscita", "entrambi")


def _flussi_modo(flow, finto, modo):
    return (finto if modo != "uscita" else flow), (finto if modo != "ingresso" else flow)


def _indici_alt(ctx: dict, eqs: dict) -> dict:
    """log-capitale dell'indice equipesato delle alt (tutte, fasce 0/1/2, solo monete con mediana ≥ 5 M$ alla data)."""
    cal, al = ctx["cal"], ctx["alt"]
    R = np.zeros((len(cal), len(al)))
    for j, k in enumerate(al):
        a = cal.get_loc(ctx["cx"][k]["date"][0])
        r = S.rend(eqs[k])
        R[a:a + len(r), j] = r
    o = {}
    for nome, m in (("ALT", ctx["att"]), ("bassa", ctx["att"] & (ctx["fasce"] == 0)), ("media", ctx["att"] & (ctx["fasce"] == 1)),
                    ("alta", ctx["att"] & (ctx["fasce"] == 2)), ("≥5M$", ctx["att"] & ctx["liq5"])):
        n = m.sum(axis=1)
        o[nome] = np.where(n > 0, (R * m).sum(axis=1) / np.maximum(n, 1), 0.0)
    return o


def _finale(ctx: dict, eqs: dict, alt: bool, principali: bool = True) -> dict:
    o = {}
    if principali:
        o = {k: math.log(eqs[k][-1]) for k in PRIN}
        o["BTC+ETH"] = math.log((eqs["BTC21"][-1] + eqs["ETH21"][-1]) / 2)
    if alt:
        o |= {k: float(np.log1p(v).sum()) for k, v in _indici_alt(ctx, eqs).items()}
    return o


def _estrazione(task):
    d, blocco, modi, alt, prin = task
    ctx = G["ctx"]
    rng = np.random.default_rng([SEME, blocco, d])
    sc, ch = M.ordine_blocchi(700, blocco, rng)
    out = {}
    nomi = (list(PRIN) if prin else []) + (ctx["alt"] if alt else [])
    fin = {k: M.rimescola(ctx["cx"][k]["flow"], ctx["cx"][k]["sett"], ctx["cx"][k]["vivi"], blocco, sc, ch) for k in nomi}
    for m in modi:
        eqs = {}
        for k in nomi:
            c = ctx["cx"][k]
            a, b = _flussi_modo(c["flow"], fin[k], m)
            eqs[k] = M.corsa(c, c["cd"], M.segnali(c["cd"], a, b))["eq"]
        out[m] = _finale(ctx, eqs, alt, prin)
    return out


def estrazioni(ctx: dict, B: int, blocco: int, modi=MODI, alt: bool = True, prin: bool = True, proc: int | None = None) -> dict:
    G["ctx"] = ctx
    tk = [(d, blocco, modi, alt, prin) for d in range(B)]
    if (proc or PROC) > 1:
        with mp.get_context("fork").Pool(proc or PROC) as p:
            rs = p.map(_estrazione, tk, chunksize=max(1, B // 64))
    else:
        rs = [_estrazione(t) for t in tk]
    return {m: {k: np.array([r[m][k] for r in rs]) for k in rs[0][m]} for m in modi}


def versioni_flusso(ctx: dict, alt: bool = True) -> dict:
    """W3.2 vera, senza filtro d'ingresso, senza uscita per distribuzione, distribuzione col solo funding, senza flusso del tutto."""
    v = {}
    for nome, fi, us in (("W3.2", True, "vero"), ("senza filtro all'ingresso", False, "vero"), ("senza distribuzione", True, "nessuna"),
                         ("distribuzione col solo funding", True, "solo_funding"), ("senza flusso (né ingresso né uscita)", False, "nessuna")):
        eqs = {}
        for k in list(PRIN) + ["BTC18"] + (ctx["alt"] if alt else []):
            c = ctx["cx"][k]
            eqs[k] = M.corsa(c, c["cd"], M.segnali(c["cd"], c["flow"] if fi else None, c["flow"], us))["eq"]
        o = {k: S.met(eqs[k]) | dict(log=math.log(eqs[k][-1])) for k in ("BTC21", "ETH21", "BTC18")}
        d, ra, rb = appaia(ctx, eqs)
        e = eq_insieme(ra, rb)
        o["BTC+ETH"] = S.met(e) | dict(log=math.log((eqs["BTC21"][-1] + eqs["ETH21"][-1]) / 2))
        if alt:
            for k, r in _indici_alt(ctx, eqs).items():
                e = np.cumprod(1 + r)
                o[k] = S.met(e) | dict(log=math.log(e[-1]))
        v[nome] = o
    return v


def q2(ctx: dict, par: dict, log=print) -> dict:
    alt = bool(ctx["alt"])
    v = versioni_flusso(ctx, alt)
    out = dict(versioni=v, prove=[], p={})
    for ib, bl in enumerate(par["blocchi"]):
        t = time.time()
        es = estrazioni(ctx, par["B_flusso"] if ib == 0 else par["B_flusso_sens"], bl, alt=alt)
        for m in MODI:
            conf = {"ingresso": "senza filtro all'ingresso", "uscita": "senza distribuzione", "entrambi": "senza flusso (né ingresso né uscita)"}[m]
            for k, x in es[m].items():
                vero, senza = v["W3.2"][k]["log"], v[conf][k]["log"]
                p = S.p_mc(vero, x)
                out["prove"].append(dict(blocco_sett=bl, estrazioni=len(x), uso=m, campione=k, vero=round(math.exp(vero) * 10000),
                                         finto_mediano=round(math.exp(np.median(x)) * 10000), finto_p5=round(math.exp(np.quantile(x, 0.05)) * 10000),
                                         finto_p95=round(math.exp(np.quantile(x, 0.95)) * 10000), senza=round(math.exp(senza) * 10000), p=round(p, 4),
                                         meglio_di_senza=bool(vero > senza)))
                if ib == 0:
                    out["p"][(m, k)] = p
        log(f"  Q2 blocchi di {bl} settimane: {time.time() - t:.0f} s")
    return out


# ================================================================================================ Q3
def q3(ctx: dict, par: dict) -> dict:
    out = dict(righe=[], sintesi=[], quote={})
    eq = {}
    for k in ("BTC21", "BTC18", "ETH21"):
        for g in range(7):
            r = M.corsa_giorno(ctx["fr"][k], ED.START[k], g)
            eq[(k, g)] = (r["equity"] / 10000.0, r["trades"] + ([r["open"]] if r["open"] else []))
    d = appaia(ctx)[0]
    for g in range(7):
        a, b = eq[("BTC21", g)][0], eq[("ETH21", g)][0]
        ea, eb = a.reindex(d), b.reindex(d)
        pa = a.shift(1).reindex(d).iloc[0]
        eq[("BTC+ETH", g)] = ((ea / (pa if pa == pa else 1.0) + eb) / 2, eq[("BTC21", g)][1] + eq[("ETH21", g)][1])
    for k in ("BTC21", "ETH21", "BTC+ETH", "BTC18"):
        E = pd.DataFrame({g: eq[(k, g)][0] for g in range(7)})
        for g in range(7):
            tr = eq[(k, g)][1]
            out["righe"].append(dict(campione=k, giorno=M.GIORNI[g]) | S.met(E[g].to_numpy()) | dict(operazioni=len(tr), vinte=round(100 * np.mean([t["pnl"] > 0 for t in tr])) if tr else None))
        q = E.mean(axis=1).to_numpy()
        m7, md = S.met(q), S.met(E[6].to_numpy())
        out["righe"].append(dict(campione=k, giorno="7 quote") | m7 | dict(operazioni=sum(len(eq[(k, g)][1]) for g in range(7)), vinte=None))
        out["quote"][k] = q
        y = len(q) / 365.25
        fin = E.iloc[-1].to_numpy()
        R = np.array([S.rend(E[g].to_numpy()) for g in range(7)])
        rng = np.random.default_rng([SEME, 3])
        ps = S.pos_stazionario(R.shape[1], R.shape[1], min(par["B_boot"], 2000), par["L"], rng)
        Fb = np.array([np.exp(np.log1p(R[g])[ps].sum(axis=1)) for g in range(7)])
        dc = Fb[6] ** (1 / y) - Fb.mean(axis=0) ** (1 / y)
        out["sintesi"].append(dict(campione=k, rango_domenica=int((fin > fin[6]).sum()) + 1, cagr_domenica=md["cagr"], cagr_7quote=m7["cagr"],
                                   fortuna_punti=round(md["cagr"] - m7["cagr"], 1), ic_basso=round(100 * float(np.quantile(dc, 0.025)), 1),
                                   ic_alto=round(100 * float(np.quantile(dc, 0.975)), 1), cagr_min=round(100 * (fin.min() ** (1 / y) - 1), 1),
                                   cagr_mediano=round(100 * (float(np.median(fin)) ** (1 / y) - 1), 1), dd_domenica=md["dd"], dd_7quote=m7["dd"],
                                   p_domenica_prima=round(float((Fb.argmax(axis=0) == 6).mean()), 2)))
    return out


# ================================================================================================ Q4
def _azzera(cx: dict, togli: set) -> np.ndarray:
    r = S.rend(cx["base"]["eq"]).copy()
    for k, t in enumerate(cx["base"]["trades"]):
        if k in togli:
            r[t["i0"] - cx["t0"]:t["i1"] - cx["t0"] + 1] = 0.0
    return r


def _migliori(ctx: dict, nomi, n: int) -> dict:
    v = sorted(((t["pnl"], k, i) for k in nomi for i, t in enumerate(ctx["cx"][k]["base"]["trades"])), reverse=True)[:n]
    return {k: {i for _, kk, i in v if kk == k} for k in nomi}


def q4(ctx: dict, par: dict, r1: dict) -> dict:
    out = dict(righe=[], osservato=[])
    d = appaia(ctx)[0]
    for camp, nomi in (("BTC21", ("BTC21",)), ("BTC18", ("BTC18",)), ("ETH21", ("ETH21",)), ("BTC+ETH", PRIN)):
        for scen, togli, taglio in (("com'è", 0, None), ("senza la migliore", 1, None), ("senza le 2 migliori", 2, None), ("senza le 3 migliori", 3, None),
                                    ("CENTRALE: verso la mediana della famiglia", 0, "taglio"), ("DURO: meno il massimo atteso dal caso", 0, "taglio_duro")):
            mg = _migliori(ctx, nomi, togli)
            ser, att = [], []
            for k in nomi:
                cx = ctx["cx"][k]
                r = _azzera(cx, mg[k])
                s = pd.Series(r, cx["date"])
                a = pd.Series(cx["base"]["Q"][cx["t0"]:] != 0, cx["date"])
                if len(nomi) > 1:
                    s, a = s[d], a[d]
                ser.append(s.to_numpy()); att.append(a.to_numpy(bool))
            if taglio:
                ser = [S.taglia_sharpe(r, a, r1[k][taglio]) for k, r, a in zip(nomi, ser, att)]
            e = sum(np.cumprod(1 + r) for r in ser) / len(ser)
            out["osservato"].append(dict(campione=camp, scenario=scen) | S.met(e))
            for an in ANNI:
                H = int(round(an * 365.25))
                x, Bt = [], 2500
                for b in range(0, par["B_boot"], Bt):
                    rng = np.random.default_rng([SEME, 4, an, b])
                    ps = S.pos_stazionario(len(ser[0]), H, min(Bt, par["B_boot"] - b), par["L"], rng)
                    Gm = sum(S.curve(r[ps]) for r in ser) / len(ser)
                    x.append((Gm[:, -1], S.dd_righe(Gm)))
                f, dv = (np.concatenate([q[i] for q in x]) for i in (0, 1))
                out["righe"].append(dict(campione=camp, scenario=scen, metodo="blocchi 91 g", anni=an) | S.sintesi(f, dv, an))
                if len(nomi) == 1 and not taglio:
                    cx = ctx["cx"][nomi[0]]
                    ep = S.episodi(S.rend(cx["base"]["eq"]), cx["base"]["trades"], cx["t0"], togli)
                    out["righe"].append(dict(campione=camp, scenario=scen, metodo="operazioni", anni=an)
                                        | S.boot_episodi(ep, H, par["B_ep"], np.random.default_rng([SEME, 5, an])))
    return out


# ================================================================================================ Q5
def _giorno_riga(cx: dict, g: np.ndarray) -> np.ndarray:
    """riga del frame per ogni giorno intero (−1 se fuori)."""
    gi = ED.giorni_int(cx["idx"])
    mappa = np.full(gi[-1] - gi[0] + 1, -1, dtype=np.int64)
    mappa[gi - gi[0]] = np.arange(len(gi))
    k = g - gi[0]
    return np.where((k >= 0) & (k < len(mappa)), mappa[np.clip(k, 0, len(mappa) - 1)], -1)


def calo_dentro(cx: dict, r: dict, g: np.ndarray, o: np.ndarray, h: np.ndarray, l: np.ndarray, c: np.ndarray) -> dict:
    """Calo massimo di W3.2 con le candele date (1 minuto o giornaliere): minimo di ogni candela contro (a) il massimo delle
    chiusure giornaliere precedenti, (b) il massimo assoluto dentro la giornata. Nel giorno dello stop, dal tocco in poi vale
    l'equity realizzata. Serie: equity per candela (min, max, fine) solo per i giorni dal t0."""
    i = _giorno_riga(cx, g)
    k = i >= cx["t0"]
    i, o, h, l, c = i[k], o[k], h[k], l[k], c[k]
    Q, CA, CO, PX, ST = (r[x] for x in ("Q", "CASH", "COST", "PXU", "STOP"))
    q = Q[i]
    eqg = np.full(cx["n"], np.nan)
    eqg[cx["t0"]:] = r["eq"]
    lo = CA[i] + q * np.where(q >= 0, l, h) - CO[i]
    hi = CA[i] + q * np.where(q >= 0, h, l) - CO[i]
    fi = CA[i] + q * c - CO[i]
    us = np.isfinite(PX[i])
    if us.any():
        tocca = us & np.where(q >= 0, l <= ST[i], h >= ST[i])
        gg = np.flatnonzero(np.isfinite(PX))
        for d in gg:
            m = np.flatnonzero(i == d)
            if not len(m):
                continue
            tt = np.flatnonzero(tocca[m])
            a = m[tt[0]] if len(tt) else m[-1]
            sel = m[m >= a]
            lo[sel] = eqg[d]
            hi[a] = CA[d] + q[a] * o[a] - CO[d]
            hi[sel[1:]] = eqg[d]
            fi[sel] = eqg[d]
    ultimo = np.r_[i[1:] != i[:-1], True]
    pc = np.maximum.accumulate(np.where(ultimo, eqg[i], 0.0))
    pk_ch = np.maximum(np.r_[1.0, pc[:-1]], 1.0)
    pk_in = np.maximum(np.r_[1.0, np.maximum.accumulate(hi)[:-1]], 1.0)
    dda, ddb = lo / pk_ch - 1, lo / pk_in - 1
    ja, jb = int(dda.argmin()), int(ddb.argmin())
    return dict(dd_su_chiusure=float(dda[ja]), giorno_a=str(cx["idx"][i[ja]].date()), dd_assoluto=float(ddb[jb]), giorno_b=str(cx["idx"][i[jb]].date()),
                i=i, lo=lo, hi=hi, fi=fi)


def _slitta(mi: dict, a: int, livello: float, side: int) -> dict:
    """Prezzi dopo il tocco del livello alla candela a: scarto a sfavore (positivo = peggio) in % del livello."""
    f = lambda px: float(side * (livello - px) / livello * 100)  # noqa: E731
    peg = mi["l"] if side > 0 else mi["h"]
    t = mi["t"]
    z = {}
    for nome, mn in (("chiusura_1m", 0), ("5m", 5), ("15m", 15), ("60m", 60)):
        b = int(np.searchsorted(t, t[a] + mn * 60000, side="right")) - 1
        z[nome] = f(mi["c"][max(a, b)])
    b = int(np.searchsorted(t, t[a] + 5 * 60000, side="right"))
    z["peggiore_5m"] = f(peg[a:max(b, a + 1)].min() if side > 0 else peg[a:max(b, a + 1)].max())
    hh = (t[a] // 3_600_000 + 1) * 3_600_000                    # giro orario successivo più 10 minuti per agire a mano
    b = int(np.searchsorted(t, hh + 10 * 60000, side="right")) - 1
    z["avviso_orario"] = f(mi["c"][max(a, b)])
    return z


def q5(ctx: dict) -> dict:
    out = dict(calo=[], stop_veri=[], stop_finti=[], stress=[], congiunta=[], insieme_giorno=[])
    mi = {a: ctx["minuti"](a, "spot") for a in ("BTC", "ETH")}
    perp = {a: ctx["minuti"](a, "perp") for a in ("BTC", "ETH")}
    serie = {}
    for k, a in (("BTC21", "BTC"), ("ETH21", "ETH"), ("BTC18", "BTC")):
        cx, r = ctx["cx"][k], ctx["cx"][k]["base"]
        gd = ED.giorni_int(cx["idx"])
        z = calo_dentro(cx, r, gd, *(np.array(cx[c]) for c in ("O", "H", "L", "C")))
        out["calo"].append(dict(campione=k, fonte="estremi giornalieri", chiusure=round(100 * S.dd(r["eq"]), 1), dentro=round(100 * z["dd_su_chiusure"], 1), giorno=z["giorno_a"],
                                dentro_da_massimo_assoluto=round(100 * z["dd_assoluto"], 1), giorno_b=z["giorno_b"]))
        if k != "BTC18":
            z = calo_dentro(cx, r, mi[a]["g"], *(mi[a][c] for c in "ohlc"))
            serie[k] = z
            out["calo"].append(dict(campione=k, fonte="1 minuto spot", chiusure=round(100 * S.dd(r["eq"]), 1), dentro=round(100 * z["dd_su_chiusure"], 1), giorno=z["giorno_a"],
                                    dentro_da_massimo_assoluto=round(100 * z["dd_assoluto"], 1), giorno_b=z["giorno_b"]))
    # insieme BTC+ETH: candele comuni (stesso minuto)
    d = appaia(ctx)[0]
    tt = {}
    for k, a in (("BTC21", "BTC"), ("ETH21", "ETH")):
        cx, z = ctx["cx"][k], serie[k]
        sel = _giorno_riga(cx, mi[a]["g"]) >= cx["t0"]
        base = 1.0
        if k == "BTC21":
            j = int(cx["idx"].searchsorted(d[0])) - 1 - cx["t0"]
            base = cx["base"]["eq"][j] if j >= 0 else 1.0
        tt[k] = dict(t=mi[a]["t"][sel], lo=z["lo"] / base, hi=z["hi"] / base)
    tc, ia, ib = np.intersect1d(tt["BTC21"]["t"], tt["ETH21"]["t"], assume_unique=False, return_indices=True)
    lo = (tt["BTC21"]["lo"][ia] + tt["ETH21"]["lo"][ib]) / 2
    hi = (tt["BTC21"]["hi"][ia] + tt["ETH21"]["hi"][ib]) / 2
    ra, rb = appaia(ctx)[1:]
    e = eq_insieme(ra, rb)
    gc = tc // 86_400_000
    g0 = (d[0] - pd.Timestamp(0)).days
    pk = np.maximum(np.r_[1.0, np.maximum.accumulate(e)], 1.0)
    dda = lo / pk[np.clip(gc - g0, 0, len(e) - 1)] - 1
    ddb = lo / np.maximum(np.r_[1.0, np.maximum.accumulate(hi)[:-1]], 1.0) - 1
    giorno = lambda j: str((pd.Timestamp(0) + pd.Timedelta(days=int(gc[j]))).date())  # noqa: E731
    out["calo"].append(dict(campione="BTC+ETH", fonte="1 minuto spot", chiusure=round(100 * S.dd(e), 1), dentro=round(100 * float(dda.min()), 1), giorno=giorno(int(dda.argmin())),
                            dentro_da_massimo_assoluto=round(100 * float(ddb.min()), 1), giorno_b=giorno(int(ddb.argmin()))))
    # stop veri e livelli finti toccati
    for k, a in (("BTC21", "BTC"), ("ETH21", "ETH")):
        cx = ctx["cx"][k]
        for t in cx["base"]["trades"]:
            if t["reason"] in ("stop", "trail"):
                m = mi[a] if t["side"] > 0 else perp[a]
                gg = ED.giorni_int(cx["idx"][[t["i1"]]])[0]
                s0, s1 = np.searchsorted(m["g"], [gg, gg + 1])
                hit = np.flatnonzero(m["l"][s0:s1] <= t["stop"]) if t["side"] > 0 else np.flatnonzero(m["h"][s0:s1] >= t["stop"])
                if len(hit):
                    out["stop_veri"].append(dict(asset=a, giorno=str(cx["idx"][t["i1"]].date()), lato="long" if t["side"] > 0 else "short", motivo=t["reason"],
                                                 livello=round(t["stop"], 2)) | {q: round(v, 2) for q, v in _slitta(m, s0 + int(hit[0]), t["stop"], t["side"]).items()})
                else:
                    out["stop_veri"].append(dict(asset=a, giorno=str(cx["idx"][t["i1"]].date()), lato="long" if t["side"] > 0 else "short", motivo=t["reason"], livello=round(t["stop"], 2)))
    finti = {}
    tocchi = {}
    for a in ("BTC", "ETH"):
        for side in (1, -1):
            m = mi[a] if side > 0 else perp[a]
            gi, s0 = np.unique(m["g"], return_index=True)
            s1 = np.r_[s0[1:], len(m["g"])]
            if side < 0:                       # perp solo dal 2021: il 13/03/2020 ha un massimo del 170% sopra lo spot (ETH)
                k = gi >= (pd.Timestamp("2021-01-01") - pd.Timestamp(0)).days
                gi, s0, s1 = gi[k], s0[k], s1[k]
            for x in (0.05, 0.08, 0.10, 0.15):
                ev = []
                for g_, p, q in zip(gi, s0, s1):
                    lv = m["o"][p] * (1 - side * x)
                    if (m["l"][p:q].min() if side > 0 else m["h"][p:q].max()) * side <= lv * side:
                        hit = int(np.argmax(m["l"][p:q] <= lv) if side > 0 else np.argmax(m["h"][p:q] >= lv))
                        ev.append(_slitta(m, p + hit, lv, side))
                        tocchi[(a, side, x, int(g_))] = int(m["t"][p + hit])
                if ev:
                    df = pd.DataFrame(ev)
                    finti[(a, side, x)] = df
                    for col in ("chiusura_1m", "peggiore_5m", "avviso_orario", "60m"):
                        v = df[col].to_numpy()
                        out["stop_finti"].append(dict(asset=a, lato="long" if side > 0 else "short", livello_pct=round(100 * x), misura=col, giorni=len(v), mediana=round(float(np.median(v)), 2),
                                                      p95=round(float(np.quantile(v, 0.95)), 2), p99=round(float(np.quantile(v, 0.99)), 2), massimo=round(float(v.max()), 2)))
    # stress: ogni uscita per stop/trailing di W3.2 eseguita peggio
    tutto = {c: np.concatenate([df[c].to_numpy() for (a, s, x), df in finti.items() if x == 0.08]) if any(x == 0.08 for (_, _, x) in finti) else np.zeros(1)
             for c in ("chiusura_1m", "peggiore_5m", "avviso_orario")}
    for nome, extra in (("base (0,1%)", 0.0), ("mediana dell'avviso orario", float(np.median(tutto["avviso_orario"]))), ("95° percentile, peggiore 5 minuti", float(np.quantile(tutto["peggiore_5m"], 0.95))),
                        ("95° percentile, avviso orario", float(np.quantile(tutto["avviso_orario"], 0.95))), ("massimo, avviso orario", float(tutto["avviso_orario"].max()))):
        ex = max(extra, 0.0) / 100
        eqs = {}
        for k in PRIN + ("BTC18",):
            cx, r = ctx["cx"][k], ctx["cx"][k]["base"]
            f = np.ones(cx["n"])
            for t in r["trades"]:
                if t["reason"] in ("stop", "trail"):
                    j = t["i1"]
                    f[j:] *= 1 - abs(r["Q"][j]) * r["PXU"][j] * ex / r["eq"][j - cx["t0"]]
            eqs[k] = r["eq"] * f[cx["t0"]:]
        _, xa, xb = appaia(ctx, eqs)
        for k, ee in list(eqs.items()) + [("BTC+ETH", eq_insieme(xa, xb))]:
            out["stress"].append(dict(scenario=nome, scarto_pct=round(ex * 100, 2), campione=k) | S.met(ee))
    # perdita congiunta se gli stop di BTC ed ETH scattano insieme (livelli in vigore quel giorno, conti separati uguali)
    A, B = (ctx["cx"][k] for k in PRIN)
    rows = []
    for g_ in d[1:]:
        ia_, ib_ = A["idx"].get_loc(g_), B["idx"].get_loc(g_)
        v = []
        for cx, i in ((A, ia_), (B, ib_)):
            r = cx["base"]
            e0 = r["eq"][i - 1 - cx["t0"]]
            if r["Q"][i] == 0:
                v.append((0.0, 0.0, 0, e0))
                continue
            sd = 1 if r["Q"][i] > 0 else -1
            fee = (W.FEE_SPOT if sd > 0 else W.FEE_PERP)
            P = []
            for sl in (W.SLIP, W.SLIP + max(float(np.quantile(tutto["avviso_orario"], 0.95)), 0) / 100):
                px = r["STOP"][i] * (1 - sl * sd)
                P.append((r["CASH"][i] + r["Q"][i] * px - r["COST"][i] - abs(r["Q"][i]) * px * fee) / e0 - 1)
            v.append((P[0], P[1], sd, e0))
        rows.append(dict(giorno=g_, due=v[0][2] != 0 and v[1][2] != 0, stesso=v[0][2] * v[1][2] > 0, perdita=0.5 * v[0][0] + 0.5 * v[1][0], perdita_salto=0.5 * v[0][1] + 0.5 * v[1][1]))
    J = pd.DataFrame(rows)
    due = J[J["due"]]
    for nome, x in (("tutti i giorni", J), ("entrambi in posizione", due), ("entrambi nello stesso verso", due[due["stesso"]])):
        if len(x):
            out["congiunta"].append(dict(gruppo=nome, giorni=len(x), quota=round(len(x) / len(J), 2), mediana=round(100 * x["perdita"].median(), 1), p10=round(100 * x["perdita"].quantile(0.10), 1),
                                         peggiore=round(100 * x["perdita"].min(), 1), giorno_peggiore=str(x.loc[x["perdita"].idxmin(), "giorno"].date()),
                                         peggiore_con_salto=round(100 * x["perdita_salto"].min(), 1)))
    pu = {k: {str(ctx["cx"][k]["idx"][t["i1"]].date()) for t in ctx["cx"][k]["base"]["trades"] if t["reason"] in ("stop", "trail")} for k in PRIN}
    vic = sum(any(abs((pd.Timestamp(x) - pd.Timestamp(y)).days) <= 7 for y in pu["ETH21"]) for x in pu["BTC21"])
    out["stop_vicini"] = dict(BTC=len(pu["BTC21"]), ETH=len(pu["ETH21"]), stesso_giorno=len(pu["BTC21"] & pu["ETH21"]), entro_7_giorni=vic)
    for side in (1, -1):
        for x in (0.05, 0.08, 0.10):
            gb = {g_: t for (a, s, xx, g_), t in tocchi.items() if a == "BTC" and s == side and xx == x}
            ge = {g_: t for (a, s, xx, g_), t in tocchi.items() if a == "ETH" and s == side and xx == x}
            if gb:
                ins = [g_ for g_ in gb if g_ in ge]
                out["insieme_giorno"].append(dict(verso="ribasso" if side > 0 else "rialzo", soglia_pct=round(100 * x), giorni_BTC=len(gb), giorni_ETH=len(ge), anche_ETH=round(len(ins) / len(gb), 2),
                                                  entro_60m=round(sum(abs(gb[g_] - ge[g_]) <= 3_600_000 for g_ in ins) / len(gb), 2)))
    return out


# ================================================================================================ Q6
def rend_semplici(cx: dict) -> dict:
    """Rendimenti giornalieri (spot, costi di W3.2) di compra-e-tieni e di «long sopra la SMA 40 settimane, altrimenti liquidità»."""
    t0, n = cx["t0"], cx["n"]
    O, C = np.array(cx["O"]), cx["Cn"]
    cst = W.FEE_SPOT + W.SLIP
    w = cx["w"]
    st = (w["close"] > w["close"].rolling(W.SMA).mean()).to_numpy(bool)[cx["ok"]]
    x = np.zeros(n, bool)
    for j, d in enumerate(cx["dj"]):
        x[d + 1:] = st[j]
    x[:t0] = False
    if t0 > cx["dj"][0]:                                       # come W3.2: da flat il primo giorno, si entra dopo la prima domenica
        x[t0:cx["dj"][np.searchsorted(cx["dj"], t0)] + 1] = False
    r = np.zeros(n)
    for i in range(t0, n):
        a, b = x[i], x[i - 1] if i > t0 else False
        if a and b:
            r[i] = C[i] / C[i - 1] - 1
        elif a:
            r[i] = C[i] / O[i] * (1 - cst) - 1
        elif b:
            r[i] = O[i] / C[i - 1] * (1 - cst) - 1
    bh = np.r_[C[t0] / O[t0] * (1 - cst) - 1, C[t0 + 1:] / C[t0:-1] - 1]
    return {"compra e tieni": bh, "tendenza SMA40": r[t0:], "_cambi": int((np.diff(np.r_[False, x[t0:]].astype(int)) != 0).sum())}


def q6(ctx: dict, par: dict, r1: dict) -> dict:
    out = dict(righe=[], prove=[], p={})
    d = appaia(ctx)[0]
    sr = {k: rend_semplici(ctx["cx"][k]) for k in ("BTC21", "ETH21", "BTC18")}
    for k in ("BTC21", "ETH21", "BTC18", "BTC+ETH"):
        cor = {z: S.taglia_sharpe(S.rend(ctx["cx"][z]["base"]["eq"]), ctx["cx"][z]["base"]["Q"][ctx["cx"][z]["t0"]:] != 0, r1[z]["taglio"]) for z in (PRIN if k == "BTC+ETH" else (k,))}
        if k == "BTC+ETH":
            _, a, b = appaia(ctx)
            ra = S.rend(eq_insieme(a, b))
            rc = S.rend(eq_insieme(*[pd.Series(cor[z], ctx["cx"][z]["date"])[d].to_numpy() for z in PRIN]))
            ser = {}
            for q in ("compra e tieni", "tendenza SMA40"):
                x = [pd.Series(sr[z][q], ctx["cx"][z]["date"])[d].to_numpy() for z in PRIN]
                ser[q] = S.rend(eq_insieme(*x))
        else:
            ra, ser = S.rend(ctx["cx"][k]["base"]["eq"]), {q: sr[k][q] for q in ("compra e tieni", "tendenza SMA40")}
            rc = cor[k]
        out["righe"].append(dict(campione=k, regola="W3.2", quota=1.0) | S.met(np.cumprod(1 + ra)))
        out["righe"].append(dict(campione=k, regola="W3.2 corretta (CENTRALE)", quota=1.0) | S.met(np.cumprod(1 + rc)))
        for q, rb in ser.items():
            zc = S.confronto_pari_dd(rc, rb, par["B_pari"], par["L"], np.random.default_rng([SEME, 6]))
            z = S.confronto_pari_dd(ra, rb, par["B_pari"], par["L"], np.random.default_rng([SEME, 6]))
            out["righe"].append(dict(campione=k, regola=q, quota=1.0) | S.met(np.cumprod(1 + rb)))
            out["righe"].append(dict(campione=k, regola=q + " a pari calo", quota=round(z["w"], 2)) | S.met(np.cumprod(1 + z["w"] * rb)))
            out["prove"].append(dict(campione=k, contro=q, vantaggio_punti=round(100 * z["delta"], 1), ic_basso=round(100 * z["ic"][0], 1), ic_alto=round(100 * z["ic"][1], 1), p=round(z["p"], 4),
                                     vantaggio_corretto=round(100 * zc["delta"], 1), ic_basso_c=round(100 * zc["ic"][0], 1), ic_alto_c=round(100 * zc["ic"][1], 1)))
            out["p"][(k, q)] = z["p"]
    return out


# ================================================================================================ decisioni e letture (PREREG §6)
def decisioni(r1: dict, r2: dict, r6: dict) -> dict:
    p = {"D1 ricerca multipla (BTC)": r1["BTC21"]["p"]}
    if ("ingresso", "ALT") in r2["p"]:
        p |= {"D4 flusso all'ingresso (alt)": r2["p"][("ingresso", "ALT")], "D5 flusso all'uscita (alt)": r2["p"][("uscita", "ALT")]}
    p |= {"D6 contro tendenza SMA40 (BTC+ETH)": r6["p"][("BTC+ETH", "tendenza SMA40")], "D7 contro compra e tieni (BTC+ETH)": r6["p"][("BTC+ETH", "compra e tieni")]}
    return S.holm(p, M_TEST)


def letture(R: dict) -> list:
    dc, r1, r2, r3, r4, r5 = R["dec"], R["q1"], R["q2"], R["q3"], R["q4"], R["q5"]
    o = []
    ok1, ok2 = dc["D1 ricerca multipla (BTC)"]["passa"], r1["BTC21"]["dsr"] >= 0.95
    o.append("Q1: " + ("il vantaggio di tempismo di W3.2 su BTC regge alla correzione per le prove" if ok1 and ok2 else
                       "risultato FRAGILE: una sola delle due correzioni regge" if ok1 or ok2 else
                       "dopo la correzione per le prove il rendimento di W3.2 su BTC NON è distinguibile da quello della migliore fra tante regole senza abilità")
             + f" (massimo spostato p Holm {dc['D1 ricerca multipla (BTC)']['p_holm']:.3f}; DSR con {r1['tot']['centrale']} prove {r1['BTC21']['dsr']:.3f}).")
    for uso in ("ingresso", "uscita"):
        x = next(z for z in r2["prove"] if z["uso"] == uso and z["campione"] == "BTC+ETH" and z["blocco_sett"] == PAR["blocchi"][0])
        o.append(f"Q2 {uso} · BTC+ETH (stima, non decide): " + ("indizio a favore del flusso, non una prova" if x["p"] <= 0.05 and x["meglio_di_senza"] else
                 "indizio contrario al flusso, non una prova" if x["p"] >= 0.95 else "NON RISPONDIBILE con così poche operazioni") + f" (p grezzo {x['p']:.3f}).")
    for d, uso, camp in (("D4 flusso all'ingresso (alt)", "ingresso", "ALT"), ("D5 flusso all'uscita (alt)", "uscita", "ALT")):
        if d not in dc:
            continue
        x = next(z for z in r2["prove"] if z["uso"] == uso and z["campione"] == camp and z["blocco_sett"] == PAR["blocchi"][0])
        o.append(f"Q2 {uso} · {camp}: " + ("contributo DIMOSTRATO (meglio del flusso rimescolato e dell'assenza del flusso)" if dc[d]["passa"] and x["meglio_di_senza"] else
                 "il flusso batte il flusso casuale ma non l'assenza del flusso: non serve a guadagnare di più" if dc[d]["passa"] else
                 "flusso DANNOSO rispetto a un flusso casuale" if x["p"] >= 0.975 else "contributo NON dimostrato") + f" (p Holm {dc[d]['p_holm']:.3f}).")
    for z in r3["sintesi"]:
        if z["campione"] in ("BTC21", "ETH21", "BTC+ETH"):
            g = z["fortuna_punti"]
            o.append(f"Q3 {z['campione']}: la domenica dà {g:+.1f} punti di CAGR rispetto alle 7 quote: " + ("la scelta del giorno NON gonfia il risultato" if g <= 3 else
                     "una parte del risultato è fortuna di calendario" if g <= 10 else "una parte GRANDE del risultato è fortuna di calendario") + "; l'attesa parte dalle 7 quote.")
    for camp in ("BTC21", "ETH21", "BTC+ETH"):
        f = lambda s, a=3: next(z for z in r4["righe"] if z["campione"] == camp and z["scenario"].startswith(s) and z["metodo"].startswith("blocchi") and z["anni"] == a)  # noqa: E731,B023
        a, b, c = f("com'è"), f("CENTRALE"), f("senza le 3")
        o.append(f"Q4 {camp}: a 3 anni CAGR mediano {a['cagr_p50']}% com'è, {b['cagr_p50']}% nello scenario CENTRALE, {c['cagr_p50']}% senza le 3 migliori: "
                 + ("il risultato DIPENDE da poche operazioni" if c["cagr_p50"] < 0.5 * a["cagr_p50"] else "non dipende solo da 3 operazioni")
                 + f"; probabilità di perdita {100 * b['p_perdita']:.0f}% " + ("(da mettere in conto)" if b["p_perdita"] >= 0.10 else "(bassa)")
                 + f", di calo oltre il 40% {100 * b['p_dd40']:.0f}% " + ("(da mettere in conto)" if b["p_dd40"] >= 0.10 else "(bassa)") + ".")
    for z in r5["calo"]:
        if z["fonte"].startswith("1 minuto"):
            g = z["chiusure"] - z["dentro_da_massimo_assoluto"]
            o.append(f"Q5 {z['campione']}: calo massimo {z['chiusure']}% sulle chiusure, {z['dentro_da_massimo_assoluto']}% dentro la giornata: " + ("differenza da comunicare" if g >= 3 else "differenza piccola") + ".")
    for d, q in (("D6 contro tendenza SMA40 (BTC+ETH)", "la tendenza SMA40"), ("D7 contro compra e tieni (BTC+ETH)", "il compra-e-tieni")):
        z = next(x for x in R["q6"]["prove"] if x["campione"] == "BTC+ETH" and x["contro"] == ("tendenza SMA40" if d.startswith("D6") else "compra e tieni"))
        o.append("Q6: a pari calo massimo W3.2 " + ("BATTE " if dc[d]["passa"] and z["vantaggio_corretto"] > 0 else "batte solo PRIMA della correzione per le prove " if dc[d]["passa"] else "non dimostra di battere ") + q
                 + f" (p Holm {dc[d]['p_holm']:.3f}; vantaggio {z['vantaggio_punti']:+.1f} punti di CAGR, {z['vantaggio_corretto']:+.1f} dopo la correzione).")
    return o


def attesa(R: dict) -> list:
    """Regola fissata nel PREREG §6: a 3 anni, CAGR atteso = il più basso fra la mediana dello scenario CENTRALE (Sharpe corretto) e il
    CAGR storico delle 7 quote (CENTRALE = Sharpe riportato verso la mediana della famiglia di quanto la classifica non dura); intervallo = 10°–90° percentile dello scenario CENTRALE; calo atteso = mediana e 10° percentile dei
    cali dello scenario CENTRALE, più lo scarto dentro la giornata misurato in Q5. Limite inferiore prudente: scenario senza le 3 migliori."""
    o = []
    for camp in ("BTC21", "ETH21", "BTC+ETH"):
        f = lambda s, a=3: next(z for z in R["q4"]["righe"] if z["campione"] == camp and z["scenario"].startswith(s) and z["metodo"].startswith("blocchi") and z["anni"] == a)  # noqa: E731,B023
        c, tre, com, duro = f("CENTRALE"), f("senza le 3"), f("com'è"), f("DURO")
        q7 = next(z for z in R["q3"]["sintesi"] if z["campione"] == camp)["cagr_7quote"]
        x = next(z for z in R["q5"]["calo"] if z["campione"] == camp and z["fonte"].startswith("1 minuto"))
        ex = min(x["dentro_da_massimo_assoluto"] - x["chiusure"], 0.0)
        o.append(dict(campione=camp, cagr_facciata=next(z for z in R["q4"]["osservato"] if z["campione"] == camp and z["scenario"] == "com'è")["cagr"], cagr_boot_mediano=com["cagr_p50"], cagr_7quote=q7,
                      cagr_atteso=round(min(c["cagr_p50"], q7), 1), cagr_p10=c["cagr_p10"], cagr_p90=c["cagr_p90"], cagr_senza3=tre["cagr_p50"], cagr_duro=duro["cagr_p50"],
                      calo_atteso=round(c["dd_p50"] + ex, 1), calo_p10=round(c["dd_p10"] + ex, 1), p_perdita=c["p_perdita"], p_dd25=c["p_dd25"], p_dd40=c["p_dd40"], p_dd50=c["p_dd50"]))
    return o


# ================================================================================================ studio completo
def tab(rows) -> str:
    if isinstance(rows, dict):
        rows = [rows]
    return pd.DataFrame(rows).to_string(index=False) if len(rows) else "(vuoto)"


def studio(ctx: dict, dove: str, par: dict, log=print) -> dict:
    R, tempi = {}, {}
    for nome, f in (("q1", lambda: q1(ctx)), ("q2", lambda: q2(ctx, par, log)), ("q3", lambda: q3(ctx, par)), ("q4", lambda: q4(ctx, par, R["q1"])),
                    ("q5", lambda: q5(ctx)), ("q6", lambda: q6(ctx, par, R["q1"]))):
        t = time.time()
        R[nome] = f()
        log(f"{nome}: {time.time() - t:.0f} s")
    R["dec"] = decisioni(R["q1"], R["q2"], R["q6"])
    R["att"] = attesa(R)
    let = letture(R)
    dec = [dict(prova=k) | {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()} for k, v in R["dec"].items()]
    pd.DataFrame(dec).to_csv(os.path.join(dove, "decisioni.csv"), index=False)
    ver = [dict(versione=v, campione=c) | m for v, x in R["q2"]["versioni"].items() for c, m in x.items()]
    blocchi = [("DECISIONI (Holm, m = 5)", dec), ("LETTURE", None), ("ATTESA A 3 ANNI (regola del PREREG §6)", R["att"]),
               ("Q1 prova del massimo", R["q1"]["righe"]), ("Q1 tenuta della famiglia fra le due metà", R["q1"]["famiglia"]), ("Q1 Sharpe corretto (DSR)", R["q1"]["dsr"]), ("Q2 versioni", ver), ("Q2 flusso rimescolato", R["q2"]["prove"]),
               ("Q3 giorni", R["q3"]["righe"]), ("Q3 sintesi", R["q3"]["sintesi"]), ("Q4 storico per scenario", R["q4"]["osservato"]), ("Q4 distribuzioni", R["q4"]["righe"]),
               ("Q5 calo dentro la giornata", R["q5"]["calo"]), ("Q5 stop veri (scarto % oltre il livello)", R["q5"]["stop_veri"]), ("Q5 livelli finti toccati", R["q5"]["stop_finti"]),
               ("Q5 stress delle uscite", R["q5"]["stress"]), ("Q5 perdita congiunta (% del capitale totale)", R["q5"]["congiunta"]), ("Q5 stop vicini nel tempo", R["q5"]["stop_vicini"]),
               ("Q5 stesso giorno BTC ed ETH", R["q5"]["insieme_giorno"]), ("Q6 regole semplici", R["q6"]["righe"]), ("Q6 prove a pari calo", R["q6"]["prove"])]
    with open(os.path.join(dove, "risultati.txt"), "w", encoding="utf-8") as fh:
        for nome, x in blocchi:
            fh.write(f"## {nome}\n" + ("\n".join(let) if x is None else tab(x)) + "\n\n")
            if x is not None and nome.startswith("Q"):
                pd.DataFrame([x] if isinstance(x, dict) else x).to_csv(os.path.join(dove, "".join(c if c.isalnum() else "_" for c in nome.split("(")[0].strip()).lower() + ".csv"), index=False)
    return R


# ================================================================================================ comandi
def verifica() -> None:
    out = ["esame_w32 · verifica sui frame reali (solo scarti: nessun esito nuovo)"]
    for k, f in ED.principali().items():
        cx = M.contesto(f, ED.START[k])
        r = M.w32(cx, stato=True)
        o = W.simulate(f, start=ED.START[k])
        e = o["equity"].to_numpy()
        g = M.corsa_giorno(f, ED.START[k], 6)["equity"].to_numpy()
        tr = o["trades"] + ([o["open"]] if o["open"] else [])
        ok = [str(cx["idx"][t["i0"]].date()) for t in r["trades"]] == [t["entry"] for t in tr]
        out.append(f"{k}: riferimento {ED.RIF[k]} $ · radar.weekly {e[-1]:.2f} $ · motore veloce, scarto massimo dell'equity {np.abs(r['eq'] * 1e4 - e).max():.1e} $ · "
                   f"giorno = domenica, scarto {np.abs(g - e).max():.1e} $ · stessi ingressi: {ok}")
    u = ED.alt_incluse()
    mx = 0.0
    for r in u.itertuples():
        f = ED.D.frame_alt(r.ticker)
        mx = max(mx, float(np.abs(M.w32(M.contesto(f, r.inizio))["eq"] * 1e4 - W.simulate(f, start=r.inizio)["equity"].to_numpy()).max()))
    out.append(f"alt incluse {len(u)}: scarto massimo dell'equity {mx:.1e} $")
    err = ED.minuti_ok()
    out.append("candele a 1 minuto: " + ("impronte a posto" if not err else "; ".join(err)))
    if not err:
        fr = ED.principali()
        for a, k in (("BTC", "BTC21"), ("ETH", "ETH21")):
            for mk in ("spot", "perp"):
                m = ED.minuti(a, mk)
                df = pd.DataFrame(dict(g=m["g"], h=m["h"], l=m["l"], c=m["c"])).groupby("g").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("h", "size"))
                df.index = pd.Timestamp(0) + pd.to_timedelta(df.index, unit="D")
                f = fr[k].reindex(df.index).loc["2021-01-01":]
                df = df.loc["2021-01-01":]
                sc = {c: (df[x] / f[c] - 1).abs() * 100 for c, x in (("high", "h"), ("low", "l"), ("close", "c"))}
                out.append(f"  {a} {mk}: {len(df)} giorni dal 2021, {int((df['n'] < 1440).sum())} con minuti mancanti · scarto dal frame giornaliero, mediana/massimo %: "
                           + ", ".join(f"{c} {v.median():.3f}/{v.max():.2f}" for c, v in sc.items()))
    open(os.path.join(HERE, "verifica.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


def conteggio() -> None:
    ctx = reali()
    out = ["esame_w32 · conteggi sui dati reali (nessun esito)"]
    t = EC.totali(EC.leggi())
    out.append(f"configurazioni provate prima di W3.2: basso {t['basso']} · centrale {t['centrale']} · alto {t['alto']} (conteggio_prove.txt)")
    out.append(f"regole ricostruite per la prova del massimo: {len(M.griglia_w())} della famiglia W + {len(M.griglia_semplici())} semplici")
    for k in ("BTC18", "BTC21", "ETH21"):
        c = ctx["cx"][k]
        tr = c["base"]["trades"]
        us = pd.Series([x["reason"] for x in tr]).value_counts().to_dict()
        gi = c["n"] - c["t0"]
        out.append(f"{k}: {gi} giorni, {int(c['vivi'].sum())} settimane con flusso, {int(c['vivi'].sum()) // 8} blocchi da 8 settimane, {len(tr)} operazioni, uscite {us}, spostamenti {len([s for s in range(7, gi, 7) if 420 <= s <= gi - 420])}")
    al = [x for k in ctx["alt"] for x in ctx["cx"][k]["base"]["trades"]]
    out.append(f"alt: {len(ctx['alt'])} monete, {len(al)} operazioni, uscite {pd.Series([x['reason'] for x in al]).value_counts().to_dict()}")
    fa = ctx["fasce"]
    out.append("alt per fascia di liquidità (monete-giorno): " + ", ".join(f"{n} {int((fa == i).sum())}" for i, n in enumerate(("bassa", "media", "alta"))) + f"; senza fascia {int(((fa < 0) & ctx['att']).sum())}; "
               f"monete-giorno con mediana ≥ 5 M$ alla data: {int((ctx['liq5'] & ctx['att']).sum())} su {int(ctx['att'].sum())}")
    open(os.path.join(HERE, "conteggio.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


def _uni_sint(task):
    """Un universo sintetico: p dei test D1–D7 (flusso con meno estrazioni). In D1 «selezionata» = la migliore del pannello."""
    seme, trend, info, n_alt, B = task
    ctx = sintetici(seme, n_alt, trend, info)
    cx = ctx["cx"]["BTC21"]
    X, K, iw = M.pannello(cx)
    t0 = cx["t0"]
    r = np.r_[0.0, np.diff(cx["Cn"]) / cx["Cn"][:-1]][t0:]
    ms = S.max_spostamento(X, K, r, cx["FUn"][t0:], iw)
    sdp = float(np.std(ms["sr_conf"], ddof=1))
    e = np.r_[1.0, cx["base"]["eq"]]
    rs = e[7::7] / e[:-7:7] - 1
    o = dict(D1_scelta=ms["p_mig"], D1_W32=ms["p"], sr=ms["oss"], sr_mig=float(ms["sr_conf"].max()), dsr=1 - S.psr(rs, S.max_atteso(N_CENTRALE, sdp), 365.25 / 7) if rs.std() > 0 else 1.0)
    v = versioni_flusso(ctx, bool(n_alt))
    es = estrazioni(ctx, B, 8, ("ingresso", "uscita"), bool(n_alt), True, proc=1)
    for nm, m, k in (("D2", "ingresso", "BTC+ETH"), ("D3", "uscita", "BTC+ETH")) + ((("D4", "ingresso", "ALT"), ("D5", "uscita", "ALT")) if n_alt else ()):
        o[nm] = S.p_mc(v["W3.2"][k]["log"], es[m][k])
    d, a, b = appaia(ctx)
    ra = S.rend(eq_insieme(a, b))
    sr = {k: rend_semplici(ctx["cx"][k]) for k in PRIN}
    for nm, q in (("D6", "tendenza SMA40"), ("D7", "compra e tieni")):
        rb = S.rend(eq_insieme(*[pd.Series(sr[z][q], ctx["cx"][z]["date"])[d].to_numpy() for z in PRIN]))
        o[nm] = S.confronto_pari_dd(ra, rb, 300, 91.0, np.random.default_rng([seme, 6]))["p"]
    return o


def _pari_nullo(task):
    """Falsi positivi di D6/D7: due serie con lo stesso Sharpe vero, correlazione 0,5, code grasse, volatilità diverse."""
    seme, dsr = task
    rng = np.random.default_rng([seme, 9])
    T = 2143
    z = rng.standard_t(4, (2, T)) / np.sqrt(2)
    c = z[0] * 0.5 + z[1] * math.sqrt(0.75)
    va, vb = 0.32 / math.sqrt(365), 0.45 / math.sqrt(365)
    ra, rb = va * z[0] + va * (0.8 + dsr) / math.sqrt(365), vb * c + vb * 0.8 / math.sqrt(365)
    return S.confronto_pari_dd(ra, rb, 300, 91.0, rng)["p"]


def sintetico() -> None:
    dove = os.environ.get("ES_OUT", str(ED.SCRATCH / "esame"))
    os.makedirs(dove, exist_ok=True)
    n0, n1, nalt, B = (int(os.environ.get(k, v)) for k, v in (("ES_N0", 200), ("ES_N1", 60), ("ES_NALT", 30), ("ES_B", 199)))
    casi = [("senza tendenze, flusso muto (nullo di tutti)", n0, 0.0, 0.0), ("tendenze moderate, flusso muto (nullo di D2–D5)", n0, 0.6, 0.0),
            ("tendenze forti, flusso muto", n1, 1.2, 0.0), ("tendenze moderate, flusso informato debole", n1, 0.6, 0.35), ("tendenze moderate, flusso informato", n1, 0.6, 0.7),
            ("tendenze moderate, flusso molto informato", n1, 0.6, 1.4)]
    out, t = [f"esame_w32 · mercati sintetici · {nalt} alt, {B} estrazioni del flusso, D1_scelta = regola migliore del pannello scelta a posteriori, D1_W32 = W3.2 contro il massimo, dsr = 1 − DSR con le prove del conteggio centrale"], time.time()
    with mp.get_context("fork").Pool(PROC) as p:
        for nome, n, tr, inf in casi:
            df = pd.DataFrame(p.map(_uni_sint, [(1000 * int(10 * tr + 100 * inf) + s, tr, inf, nalt, B) for s in range(n)], chunksize=2))
            q = {c: f"{(df[c] <= 0.05).mean():.3f}/{(df[c] <= 0.05 / M_TEST).mean():.3f}" for c in df if c not in ("sr", "sr_mig")}
            out.append(f"{nome} (n = {n}; Sharpe W3.2 mediano {df['sr'].median():.2f}, migliore del pannello {df['sr_mig'].median():.2f}): quota p ≤ 0,05 / p ≤ 0,05/{M_TEST} → " + ", ".join(f"{k} {v}" for k, v in q.items()))
            print(out[-1], f"[{time.time() - t:.0f} s]", flush=True)
        for ds in (0.0, 0.3, 0.6, 0.9):
            v = np.array(p.map(_pari_nullo, [(s, ds) for s in range(400)], chunksize=10))
            out.append(f"pari calo, vantaggio di Sharpe vero {ds}: quota p ≤ 0,05 {(v <= 0.05).mean():.3f}, p ≤ 0,05/7 {(v <= 0.05 / 7).mean():.3f}")
            print(out[-1], flush=True)
    out.append(f"tempo {time.time() - t:.0f} s")
    open(os.path.join(HERE, "sintetico.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")


def prova_pipeline() -> None:
    dove = os.environ.get("ES_OUT", str(ED.SCRATCH / "esame" / "pipeline"))
    os.makedirs(dove, exist_ok=True)
    pr = dict(PAR)
    if os.environ.get("ES_RAPIDA"):
        pr.update(B_flusso=40, B_flusso_sens=10, B_boot=500, B_ep=200, B_pari=200)
    t = time.time()
    studio(sintetici(1, int(os.environ.get("ES_NALT", "94")), 0.6, 0.0, int(os.environ.get("ES_BARRE", "1440"))), dove, pr)
    print(f"prova completa in {time.time() - t:.0f} s: {dove}")


def controlla(files=None, dove: str = HERE) -> str | None:
    """Motivo del rifiuto della fase 2 (None = si può partire)."""
    for f in files or FILES:
        d, b = os.path.dirname(f), os.path.basename(f)
        if subprocess.run(["git", "-C", d, "ls-files", "--error-unmatch", b], capture_output=True).returncode != 0:
            return f"{b} non è committato"
        if subprocess.run(["git", "-C", d, "status", "--porcelain", "--", b], capture_output=True, text=True).stdout.strip():
            return f"{b} ha modifiche non committate"
    for e in ESITI:
        if os.path.exists(os.path.join(dove, e)):
            return f"{e} esiste già: la fase 2 si esegue una sola volta"
    return None


def fase2() -> None:
    m = controlla()
    if m:
        sys.exit(f"--fase2 rifiutata: {m}")
    err = ED.minuti_ok()
    if err:
        sys.exit("--fase2 rifiutata: " + "; ".join(err))
    head = subprocess.run(["git", "-C", HERE, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    t = time.time()
    with open(os.path.join(HERE, "fase2.log"), "w", encoding="utf-8") as fh:
        def log(s):
            fh.write(s + "\n"); fh.flush(); print(s, flush=True)
        log(f"fase 2 · commit {head} · {time.strftime('%Y-%m-%d %H:%M:%S')}")
        studio(reali(), HERE, PAR, log)
        log(f"fine · {time.time() - t:.0f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for o in ("--verifica", "--conteggio", "--sintetico", "--prova-pipeline", "--fase2"):
        g.add_argument(o, action="store_true")
    a = ap.parse_args()
    (verifica if a.verifica else conteggio if a.conteggio else sintetico if a.sintetico else prova_pipeline if a.prova_pipeline else fase2)()
