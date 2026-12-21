"""uscite_ideali · METRICHE, PROVE E CRITERI (PREREG.md §6–§8). Funzioni pure su array/serie: nessun accesso ai dati.

Equity in dollari da 10.000 $ (serie giornaliera dal giorno d'inizio del campione). Le fette (sviluppo, prova, anni non visti)
sono fette della corsa continua ribasate al valore del giorno prima (lezione 135: mai ripartire da flat).
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

CAP = 10000.0


# ================================================================================================ equity
def fetta(e: pd.Series, a: str | None, b: str | None, cap: float = CAP) -> pd.Series:
    """Fetta [a, b] della corsa continua, ribasata a `cap` al valore del giorno precedente (o al capitale iniziale)."""
    e = e.dropna()
    x = e[(e.index >= pd.Timestamp(a)) if a else slice(None)]
    if b:
        x = x[x.index <= pd.Timestamp(b)]
    prima = e[e.index < x.index[0]] if len(x) else e.iloc[:0]
    v0 = float(prima.iloc[-1]) if len(prima) else cap
    y = pd.concat([pd.Series([v0], index=[x.index[0] - pd.Timedelta(days=1)]), x]) if len(x) else x
    return y / v0 * cap


def met_eq(e: pd.Series, cap: float = CAP) -> dict:
    """Capitale finale (scala 10.000 $), rendimento %, CAGR %, calo massimo giornaliero %, MAR (rendimento / |DD|), CAGR/DD."""
    e = e.dropna()
    yrs = max((e.index[-1] - e.index[0]).days / 365.25, 1e-9)
    fin = float(e.iloc[-1]) / cap * CAP
    dd = float((e / e.cummax() - 1).min())
    cagr = (fin / CAP) ** (1 / yrs) - 1
    return dict(fin=round(fin), rend=round((fin / CAP - 1) * 100, 1), cagr=round(cagr * 100, 1), dd=round(dd * 100, 1),
                mar=round((fin / CAP - 1) / abs(dd), 2) if dd < 0 else np.nan, cd=round(cagr / abs(dd), 3) if dd < 0 else np.nan)


def anni(e: pd.Series) -> dict:
    """Rendimento % per anno solare (dalla fine dell'anno precedente)."""
    e = e.dropna()
    y = e.resample("YE").last()
    prev = pd.concat([pd.Series([float(e.iloc[0])], index=[e.index[0] - pd.Timedelta(days=1)]), y.iloc[:-1]])
    return {str(d.year): round(float(v / p - 1) * 100, 1) for d, v, p in zip(y.index, y.values, prev.values)}


def dd_arr(x: np.ndarray) -> float:
    return float((x / np.maximum.accumulate(x) - 1).min())


# ================================================================================================ operazioni e restituzione
def stat_trade(trades: list) -> dict:
    """Numero, win rate, peggiore (sul capitale del trade), restituzione per operazione come research/uscite
    ((MFE al tocco − movimento realizzato pesato per quota) / MFE, operazioni con MFE ≥ 10%): mediana e media."""
    pn = np.array([t["pnl"] for t in trades]) if trades else np.zeros(0)
    q = [(t["mfe"] - t["real"]) / t["mfe"] * 100 for t in trades if t["mfe"] >= 0.10]
    return dict(n=len(trades), wr=round(float((pn > 0).mean() * 100), 1) if len(pn) else np.nan,
                peggiore=round(float(pn.min() * 100), 1) if len(pn) else np.nan,
                rest_op_med=round(float(np.median(q)), 1) if q else np.nan, rest_op_media=round(float(np.mean(q)), 1) if q else np.nan)


def restituzione_finestre(fin: list, ev: np.ndarray, ew: np.ndarray, t0: int, soglia: float = 0.10) -> list:
    """Restituzione appaiata sulle finestre delle operazioni CHIUSE di W3.2 con miglior chiusura ≥ soglia.
    fin = [(i_a, i_b, guadagno massimo in chiusura di W3.2, data d'ingresso)], ev/ew = equity (variante / W3.2) con indice del
    frame (ev[i] = equity alla chiusura del giorno i; prima di t0 vale 10.000). Per ciascuna:
      quota restituita X = 100 · ((picco_X − fine_X) / inizio_X) / ((picco_W − inizio_W) / inizio_W)
      (guadagno restituito dalla variante in proporzione al guadagno massimo di W3.2 nella stessa finestra; per W3.2 è la
      quota classica), punti restituiti X = 100 · (picco_X − fine_X) / inizio_X (punti di capitale), Δlog della finestra."""
    out = []
    for a, b, g, d in fin:
        if g < soglia:
            continue
        sw = ew[a - 1] if a - 1 >= t0 else CAP
        sv = ev[a - 1] if a - 1 >= t0 else CAP
        pw, pv = float(np.nanmax(ew[a:b + 1])), float(np.nanmax(ev[a:b + 1]))
        gw = (pw - sw) / sw
        if gw <= 1e-9:
            continue
        rw = 100 * ((pw - ew[b]) / sw) / gw
        rv = 100 * ((pv - ev[b]) / sv) / gw
        out.append(dict(a=a, b=b, data=d, rest_w=rw, rest_v=rv, punti_w=100 * (pw - ew[b]) / sw, punti_v=100 * (pv - ev[b]) / sv,
                        dlog=math.log(ev[b] / sv) - math.log(ew[b] / sw)))
    return out


def sintesi_finestre(rows: list) -> dict:
    if not rows:
        return dict(n_fin=0, rest_w=np.nan, rest_v=np.nan, restgain=np.nan, rest_media_w=np.nan, rest_media_v=np.nan,
                    punti_med_w=np.nan, punti_med_v=np.nan, punti_media_w=np.nan, punti_media_v=np.nan)
    rw = np.array([r["rest_w"] for r in rows]); rv = np.array([r["rest_v"] for r in rows])
    pw = np.array([r["punti_w"] for r in rows]); pv = np.array([r["punti_v"] for r in rows])
    return dict(n_fin=len(rows), rest_w=round(float(np.median(rw)), 1), rest_v=round(float(np.median(rv)), 1),
                restgain=round(float(np.median(rw) - np.median(rv)), 1), rest_media_w=round(float(rw.mean()), 1),
                rest_media_v=round(float(rv.mean()), 1), punti_med_w=round(float(np.median(pw)), 1), punti_med_v=round(float(np.median(pv)), 1),
                punti_media_w=round(float(pw.mean()), 1), punti_media_v=round(float(pv.mean()), 1))


# ================================================================================================ indice equipesato delle alt
def indice(eqs: dict) -> pd.Series:
    """Indice equipesato ribilanciato ogni giorno: rendimento del giorno = media dei rendimenti delle alt attive (con equity al
    giorno prima). eqs: ticker → equity (pd.Series). Ritorna l'equity dell'indice da 10.000 $."""
    df = pd.concat(eqs, axis=1).sort_index()
    r = df.pct_change()
    r = r.where(df.shift(1).notna())
    m = r.mean(axis=1, skipna=True).fillna(0.0)
    m.iloc[0] = 0.0
    return CAP * (1 + m).cumprod()


def somma(*eqs: pd.Series) -> pd.Series:
    """Conti separati da 10.000 $ sommati e riportati alla scala di 10.000 $ (BTC + ETH)."""
    e = pd.concat(eqs, axis=1).dropna()
    return e.sum(axis=1) / len(eqs)


# ================================================================================================ prove
def boot_stazionario(rv: np.ndarray, rw: np.ndarray, B: int = 2000, L: float = 91.0, seme: int = 20261221) -> dict:
    """Bootstrap stazionario (Politis–Romano, blocchi di lunghezza media L giorni) dei rendimenti giornalieri APPAIATI di
    variante e W3.2. Ritorna, osservati e ricampionati: Δcd = CAGR/|DD| variante − W3.2 (confronto principale, PREREG §7),
    ΔDD (punti, positivo = calo massimo minore per la variante) e Δlog del capitale; IC 95% e p a una coda per Δ ≤ 0:
    p = (1 + #{Δ* ≤ 0}) / (B + 1)."""
    rv, rw = np.asarray(rv, float), np.asarray(rw, float)
    T = len(rv)
    rng = np.random.default_rng(seme)
    st = rng.integers(0, T, size=(B, T))
    nuovo = rng.random((B, T)) < 1.0 / L
    nuovo[:, 0] = True
    pos = np.empty((B, T), dtype=np.int64)
    pos[:, 0] = st[:, 0]
    for t in range(1, T):
        pos[:, t] = np.where(nuovo[:, t], st[:, t], (pos[:, t - 1] + 1) % T)
    gv, gw = np.cumprod(1 + rv[pos], axis=1), np.cumprod(1 + rw[pos], axis=1)
    ddv = (gv / np.maximum.accumulate(gv, axis=1) - 1).min(axis=1)
    ddw = (gw / np.maximum.accumulate(gw, axis=1) - 1).min(axis=1)
    ddg = (ddv - ddw) * 100
    dl = np.log(gv[:, -1]) - np.log(gw[:, -1])
    yrs = T / 365.25

    def cd(fin, dd):
        return (np.power(fin, 1 / yrs) - 1) / np.maximum(np.abs(dd), 1e-9)
    dcd = cd(gv[:, -1], ddv) - cd(gw[:, -1], ddw)
    ev, ew = np.cumprod(1 + rv), np.cumprod(1 + rw)
    dcd_oss = float(cd(ev[-1], dd_arr(ev)) - cd(ew[-1], dd_arr(ew)))
    return dict(dcd=round(dcd_oss, 4), dcd_ic=(round(float(np.quantile(dcd, 0.025)), 4), round(float(np.quantile(dcd, 0.975)), 4)),
                p_cd=float((1 + (dcd <= 0).sum()) / (B + 1)), se_dcd=round(float(dcd.std(ddof=1)), 4),ddgain=round((dd_arr(ev) - dd_arr(ew)) * 100, 2), ddgain_ic=(round(float(np.quantile(ddg, 0.025)), 2), round(float(np.quantile(ddg, 0.975)), 2)),
                p_dd=float((1 + (ddg <= 0).sum()) / (B + 1)), dlog=round(float(np.log(ev[-1]) - np.log(ew[-1])), 4),
                dlog_ic=(round(float(np.quantile(dl, 0.025)), 4), round(float(np.quantile(dl, 0.975)), 4)),
                p_dlog=float((1 + (dl <= 0).sum()) / (B + 1)), se_ddgain=round(float(ddg.std(ddof=1)), 2))


def boot_cluster(d: np.ndarray, gruppi: np.ndarray, B: int = 2000, seme: int = 20261221, stat=np.mean) -> dict:
    """Bootstrap a grappoli (gruppi = trimestre d'ingresso): si ricampionano i trimestri con reinserimento. d = differenze
    appaiate (positivo = meglio la variante). Ritorna stima, errore standard, IC 95% e p a una coda per stat ≤ 0."""
    d = np.asarray(d, float)
    if not len(d):
        return dict(stima=np.nan, se=np.nan, ic=(np.nan, np.nan), p=1.0, n=0, gruppi=0)
    g = pd.Series(d).groupby(np.asarray(gruppi)).apply(list).tolist()
    rng = np.random.default_rng(seme)
    out = np.empty(B)
    for k in range(B):
        sc = rng.integers(0, len(g), len(g))
        out[k] = stat(np.concatenate([g[j] for j in sc]))
    return dict(stima=round(float(stat(d)), 2), se=round(float(out.std(ddof=1)), 2),
                ic=(round(float(np.quantile(out, 0.025)), 2), round(float(np.quantile(out, 0.975)), 2)),
                p=float((1 + (out <= 0).sum()) / (B + 1)), n=len(d), gruppi=len(g))


def blocchi_trimestre(rv: pd.Series, rw: pd.Series, B: int = 2000, seme: int = 20261221) -> dict:
    """Δlog del capitale per trimestre solare (somma dei log-rendimenti giornalieri variante − W3.2), IC 95% e p a una coda
    ricampionando i trimestri (p e IC per blocchi temporali, lezione 151)."""
    x = (np.log1p(rv) - np.log1p(rw)).groupby(rv.index.to_period("Q")).sum()
    v = x.to_numpy(float)
    rng = np.random.default_rng(seme)
    s = np.array([v[rng.integers(0, len(v), len(v))].sum() for _ in range(B)])
    return dict(dlog=round(float(v.sum()), 4), ic=(round(float(np.quantile(s, 0.025)), 4), round(float(np.quantile(s, 0.975)), 4)),
                p=float((1 + (s <= 0).sum()) / (B + 1)), trimestri=len(v))


def holm(ps: dict, m: int, a: float = 0.05) -> dict:
    """Holm a passi decrescenti su m ipotesi dichiarate (quelle mancanti contano come non respinte)."""
    ordine = sorted(ps, key=ps.get)
    ok, stop = {}, False
    for i, k in enumerate(ordine):
        stop = stop or ps[k] > a / (m - i)
        ok[k] = not stop
    return ok


def n_potenza(sigma: float, delta: float, alpha: float, potenza: float = 0.80, deff: float = 1.0) -> float:
    """Numero di unità per vedere una differenza media `delta` con deviazione standard delle differenze `sigma`, test a una
    coda di livello alpha, con effetto di disegno deff."""
    z = NormalDist().inv_cdf(1 - alpha) + NormalDist().inv_cdf(potenza)
    return deff * (z * sigma / delta) ** 2


def icc_gruppi(x: np.ndarray, g: np.ndarray) -> tuple[float, float]:
    """Correlazione intra-gruppo (ANOVA a una via) e dimensione media dei gruppi."""
    s = pd.Series(np.asarray(x, float)).groupby(np.asarray(g))
    k, n = s.ngroups, len(x)
    if k < 2 or n <= k:
        return 0.0, n / max(k, 1)
    n0 = (n - (s.size() ** 2).sum() / n) / (k - 1)
    msb = (s.size() * (s.mean() - np.mean(x)) ** 2).sum() / (k - 1)
    msw = ((pd.Series(x) - s.transform("mean")) ** 2).sum() / (n - k)
    icc = (msb - msw) / (msb + (n0 - 1) * msw) if msb + (n0 - 1) * msw > 0 else 0.0
    return float(max(icc, 0.0)), float(n / k)


# ================================================================================================ criteri «via di mezzo»
def prot(r: dict) -> bool:
    return (r.get("ddgain", np.nan) >= 3) or (r.get("restgain", np.nan) >= 15)


def non_peggio(r: dict) -> bool:
    rg = r.get("restgain", np.nan)
    return r["ddgain"] >= -1 and (rg != rg or rg >= -5)


def segno_prot(r: dict) -> bool:
    rg = r.get("restgain", np.nan)
    return r["ddgain"] > 0 or (rg == rg and rg > 0)


def giudica(x: dict, vicini: list, senza3: dict, p_plac: float | None, holm_ok: bool, a01: dict, quota_alt: float | None,
            solo_principali: bool) -> dict:
    """x: campione → riga (ratio, ddgain, restgain, cd, fin, ridotto_fin, agisce). Campioni: BTC21, ETH21, BE21, ALT,
    BE21-S, BE21-P, ALT-S, ALT-P, BTC18, BTC18-NV. vicini: [dict campione → riga]. senza3: campione → riga (ALT, BE21).
    Criteri (PREREG §7): a capitale, b protezione, c sviluppo/prova, d anni non visti, e alt per moneta, f vicini,
    g senza i 3 migliori, h placebo, i contro A01, j lezione 101, k Holm. Verdetto: passa = tutti veri (mai per le opzioni, senza
    conferma sulle alt, né per una regola che non agisce mai su BTC/ETH dal 2021); resta ipotesi = a, b, c veri; altrimenti respinta."""
    P = ["BTC21", "ETH21", "BE21"] + ([] if solo_principali else ["ALT"])
    SP = ["BE21-S", "BE21-P"] + ([] if solo_principali else ["ALT-S", "ALT-P"])
    G = ["BE21"] if solo_principali else ["ALT", "BE21"]
    c = {}
    c["a"] = all(x[k]["ratio"] >= 0.90 for k in P)
    c["b"] = (all(prot(x[k]) for k in G if k != "BE21") and (prot(x["BE21"]) or not x["BE21"]["agisce"])
              and all(prot(x[k]) or not x[k]["agisce"] for k in ("BTC21", "ETH21")))
    c["c"] = all(x[k]["ratio"] >= 0.90 and non_peggio(x[k]) for k in SP)
    c["d"] = all((x[k]["ratio"] >= 0.90 and x[k]["ddgain"] >= -1) or not x[k]["agisce"] for k in ("BTC18", "BTC18-NV"))
    c["e"] = None if solo_principali else bool(quota_alt is not None and quota_alt >= 0.60)
    c["f"] = all(all(v[k]["ratio"] >= 0.90 and v[k]["ddgain"] >= -1 and segno_prot(v[k]) for k in (SP + ["BE21"]))
                 for v in vicini)
    c["g"] = all(senza3[k]["ratio"] >= 0.90 and senza3[k]["ddgain"] >= -1 and segno_prot(senza3[k]) for k in G)
    c["h"] = bool(p_plac is not None and p_plac <= 0.05)
    c["i"] = all(x[k]["cd"] >= a01[k]["cd"] for k in G)
    c["j"] = all(x[k]["fin"] > x[k]["ridotto_fin"] for k in P if x[k]["ddgain"] > 0)
    c["k"] = bool(holm_ok)
    c["inerte"] = not x["BE21"]["agisce"]           # non agisce mai su BTC/ETH dal 2021: non cambierebbe W3.2 in uso
    tutti = [v for k, v in c.items() if v is not None and k != "inerte"]
    if all(tutti) and not solo_principali and not c["inerte"]:
        c["verdetto"] = "passa"
    elif c["a"] and c["b"] and c["c"]:
        c["verdetto"] = "resta ipotesi"
    else:
        c["verdetto"] = "respinta"
    return c
