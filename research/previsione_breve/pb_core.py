"""Motore dello studio research/previsione_breve (PREREG.md): ingressi, modelli, coni, misure, esportazione.

Funzioni pure su array numpy, griglia oraria completa (indice = ora; t = minuto d'inizio dell'ora, decisione alla CHIUSURA
dell'ora: tdec = t + 60). Nessun accesso ai file: i dati arrivano da pb_data.load_hourly o da synthetic_hourly.

A) Direzione a H = 1 e 4 ore: regressione logistica (M1 finestra espandente, M2 mobile 365 giorni, M3 = M1 solo nelle ore
   più sicure), contrarian ingenuo (C), momentum ingenuo e caso come basi. Ristima ogni 7 giorni SOLO sul passato: una riga
   entra nell'addestramento quando il suo esito è noto (tdec + H ore <= istante della ristima).
B) Cono a H = 1, 4, 24 ore: quantili 10/50/90 del rendimento futuro in σ, incondizionati (B1) o per terzile di regime di
   volatilità (B2), stessa ristima settimanale.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone

import numpy as np

# ════════════════════════════════════ costanti (PREREG par. 2, 4) ════════════════════════════════════
FEATURES = ["r1z", "r4z", "r24z", "pos24", "dtk4", "doi4", "fund"]
N_CORE = 4                              # i primi 4 (solo prezzo) devono esserci; gli altri, se mancano, valgono 0
HORIZONS_A = (1, 4)
HORIZONS_B = (1, 4, 24)
SIG_DAYS, SIG_MIN = 30, 600             # σ1h come radar/breve.py e la lezione 144
CLIP = 5.0
ALPHA = 1e-3                            # L2 sui coefficienti standardizzati (intercetta libera)
STEP_DAYS = 7
WIN_M2_DAYS = 365
Q_CONF = 0.70                           # M3: soglia = 70° percentile di |p − 0,5| nell'addestramento
FILTER_ATR = 0.25
ATR_N = 14
FEE = 0.0005                            # 0,05% per lato
QUANT = (0.10, 0.50, 0.90)
REG_WIN = 24                            # ore del rendimento realizzato per il regime
B_BOOT = 2000
N_PLACEBO = 200
BANDS = [0.0, 0.40, 0.45, 0.48, 0.50, 0.52, 0.55, 0.60, 1.0000001]
MIN_W = 7 * 1440


def _m(y: int, mo: int, d: int) -> int:
    return int(datetime(y, mo, d, tzinfo=timezone.utc).timestamp() // 60)


T_DEV0, T_TEST0, T_END = _m(2021, 1, 1), _m(2025, 1, 1), _m(2026, 12, 1)
T_SPLIT_ROB = _m(2024, 1, 1)            # robustezza descrittiva: 2021–23 / 2024–oggi
SAMPLES = {"sviluppo": (T_DEV0, T_TEST0), "prova": (T_TEST0, T_END)}


def week_of(t_min) -> np.ndarray:
    return (np.asarray(t_min, dtype=np.int64) + 3 * 1440) // MIN_W        # settimane da lunedì


# ════════════════════════════════════ ingressi (PREREG par. 2.1) ════════════════════════════════════
def _lag(a: np.ndarray, k: int) -> np.ndarray:
    out = np.full(len(a), np.nan)
    if k < len(a):
        out[k:] = a[:len(a) - k]
    return out


def _lead(a: np.ndarray, k: int) -> np.ndarray:
    out = np.full(len(a), np.nan)
    if k < len(a):
        out[:len(a) - k] = a[k:]
    return out


def _roll(a: np.ndarray, w: int, fn) -> np.ndarray:
    """fn sulla finestra [i−w+1, i]; nan se la finestra non è completa o contiene nan."""
    out = np.full(len(a), np.nan)
    if len(a) >= w:
        v = np.lib.stride_tricks.sliding_window_view(a, w)
        out[w - 1:] = fn(v, axis=1)
    return out


def sigma_1h(t: np.ndarray, lr: np.ndarray, days: int = SIG_DAYS, min_n: int = SIG_MIN) -> np.ndarray:
    """σ dei rendimenti log orari delle ore che INIZIANO nei `days` giorni UTC prima del giorno UTC d'inizio dell'ora i
    (radar/breve.spinta). Almeno `min_n` rendimenti validi, altrimenti nan."""
    fin = np.isfinite(lr)
    x = np.where(fin, lr, 0.0)
    c1 = np.r_[0.0, np.cumsum(x)]
    c2 = np.r_[0.0, np.cumsum(x * x)]
    cn = np.r_[0, np.cumsum(fin)]
    day0 = (t // 1440) * 1440
    lo = np.searchsorted(t, day0 - days * 1440, side="left")
    hi = np.searchsorted(t, day0, side="left")
    n = (cn[hi] - cn[lo]).astype(float)
    s1, s2 = c1[hi] - c1[lo], c2[hi] - c2[lo]
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (s2 - s1 * s1 / n) / (n - 1)
    sig = np.sqrt(np.maximum(var, 0.0))
    sig[(n < min_n) | ~(sig > 0)] = np.nan
    return sig


def atr_h(h: np.ndarray, l: np.ndarray, c: np.ndarray, H: int, n: int = ATR_N) -> np.ndarray:
    """ATR delle candele da H ore che finiscono all'ora i, i−H, …, i−(n−1)H (media semplice del true range)."""
    hh = _roll(h, H, np.max)
    ll = _roll(l, H, np.min)
    pc = _lag(c, H)
    tr = np.fmax(hh - ll, np.fmax(np.abs(hh - pc), np.abs(ll - pc)))
    tr[~(np.isfinite(hh) & np.isfinite(ll) & np.isfinite(pc))] = np.nan
    acc = np.zeros(len(c))
    for k in range(n):
        acc = acc + _lag(tr, k * H)
    return acc / n


def features(hb: dict) -> dict:
    """Ingressi alla chiusura di ogni ora (solo dati fino a quell'ora compresa). Ritorna un dict di array."""
    t = np.asarray(hb["t"], dtype=np.int64)
    if len(t) > 1 and not np.all(np.diff(t) == 60):
        raise ValueError("serve una griglia oraria completa (ore mancanti = nan, non righe tolte)")
    c, h, l = (np.asarray(hb[k], float) for k in ("c", "h", "l"))
    qv, tbq = np.asarray(hb["qv"], float), np.asarray(hb["tbq"], float)
    oi, fund = np.asarray(hb["oi"], float), np.asarray(hb["fund"], float)
    with np.errstate(invalid="ignore", divide="ignore"):
        lc = np.log(c)
        lr = lc - _lag(lc, 1)
        sig = sigma_1h(t, lr)
        r1z = lr / sig
        r4z = (lc - _lag(lc, 4)) / (sig * 2.0)
        r24z = (lc - _lag(lc, 24)) / (sig * math.sqrt(24))
        hh, ll = _roll(h, 24, np.max), _roll(l, 24, np.min)
        rng = hh - ll
        pos24 = np.where(rng > 0, (c - ll) / rng, 0.5)
        pos24[~(np.isfinite(rng) & np.isfinite(c))] = np.nan
        sq, st = _roll(qv, 4, np.sum), _roll(tbq, 4, np.sum)
        dtk4 = np.where(sq > 0, (2.0 * st - sq) / sq, np.nan)
        loi = np.where(oi > 0, np.log(oi), np.nan)
        doi4 = loi - _lag(loi, 4)
        fbps = fund * 1e4
        rv24 = np.sqrt(_roll(lr * lr, REG_WIN, np.mean))
        rho = rv24 / sig
    X = np.column_stack([r1z, r4z, r24z, pos24, dtk4, doi4, fbps])
    core = np.all(np.isfinite(X[:, :N_CORE]), axis=1) & np.isfinite(sig)
    return {"t": t, "tdec": t + 60, "c": c, "h": h, "l": l, "sig": sig, "X": X, "core": core, "rho": rho,
            "fund": fund, "atr": {H: atr_h(h, l, c, H) for H in HORIZONS_B}}


def outcome(F: dict, H: int) -> dict:
    """Esito a H ore: rendimento log, y = 1 su / 0 giù / nan se pari o mancante, filtro |mossa| >= 0,25 ATR_H (ATR della
    decisione, nessun dato futuro), z = rendimento / (σ1h·√H) per il cono."""
    c = F["c"]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.log(_lead(c, H) / c)
        mv = _lead(c, H) - c
        y = np.where(ret > 0, 1.0, np.where(ret < 0, 0.0, np.nan))
        big = np.abs(mv) >= FILTER_ATR * F["atr"][H]
        z = ret / (F["sig"] * math.sqrt(H))
    y[~np.isfinite(ret)] = np.nan
    big &= np.isfinite(y)
    return {"H": H, "ret": ret, "y": y, "big": big, "z": z}


# ════════════════════════════════════ regressione logistica ════════════════════════════════════
def standardize_fit(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mu = np.zeros(X.shape[1])
    sd = np.ones(X.shape[1])
    for j in range(X.shape[1]):
        col = X[:, j]
        col = col[np.isfinite(col)]
        if len(col) >= 2:
            mu[j] = float(col.mean())
            s = float(col.std(ddof=0))
            sd[j] = s if s > 0 else 1.0
    return mu, sd


def standardize_apply(X: np.ndarray, mu: np.ndarray, sd: np.ndarray, clip: float = CLIP) -> np.ndarray:
    Z = (np.asarray(X, float) - mu) / sd
    Z = np.clip(Z, -clip, clip)
    Z[~np.isfinite(Z)] = 0.0                       # ingresso mancante = valore medio
    return Z


def _sigmoid(u: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.tanh(0.5 * u))


def logit_fit(Z: np.ndarray, y: np.ndarray, alpha: float = ALPHA, max_iter: int = 50, tol: float = 1e-9) -> np.ndarray:
    """Newton–Raphson su −loglik medio + α/2·‖β‖² (intercetta non penalizzata). Ritorna [b0, b1..bk]."""
    n, k = Z.shape
    A = np.column_stack([np.ones(n), Z])
    b = np.zeros(k + 1)
    pen = np.full(k + 1, alpha)
    pen[0] = 0.0
    for _ in range(max_iter):
        p = _sigmoid(A @ b)
        g = A.T @ (p - y) / n + pen * b
        w = p * (1 - p)
        Hm = (A * w[:, None]).T @ A / n + np.diag(pen) + 1e-12 * np.eye(k + 1)
        step = np.linalg.solve(Hm, g)
        b = b - step
        if np.max(np.abs(step)) < tol:
            break
    return b


def logit_predict(b: np.ndarray, Z: np.ndarray) -> np.ndarray:
    return _sigmoid(b[0] + Z @ b[1:])


def fit_model(X: np.ndarray, y: np.ndarray, alpha: float = ALPHA, q_conf: float = Q_CONF) -> dict:
    mu, sd = standardize_fit(X)
    Z = standardize_apply(X, mu, sd)
    b = logit_fit(Z, y, alpha)
    p_in = logit_predict(b, Z)
    return {"b": b, "mu": mu, "sd": sd, "tau": float(np.quantile(np.abs(p_in - 0.5), q_conf)),
            "clim": float(y.mean()), "n": int(len(y))}


def predict_model(m: dict, X: np.ndarray) -> np.ndarray:
    return logit_predict(m["b"], standardize_apply(X, m["mu"], m["sd"]))


def retrain_times(t_from: int = T_DEV0, t_to: int = T_END, step_days: int = STEP_DAYS) -> np.ndarray:
    return np.arange(t_from, t_to, step_days * 1440, dtype=np.int64)


def walk_forward_logit(F: dict, O: dict, window_days: int | None = None, alpha: float = ALPHA, q_conf: float = Q_CONF,
                       step_days: int = STEP_DAYS, t_from: int = T_DEV0, t_to: int = T_END) -> dict:
    """Ristima ogni step_days. Addestramento: righe con ingressi validi, esito noto (tdec + H·60 <= T) e, per la finestra
    mobile, tdec >= T − window. Previsione per le decisioni con tdec in [T, T + step)."""
    H, td = O["H"], F["tdec"]
    n = len(td)
    p = np.full(n, np.nan)
    tau = np.full(n, np.nan)
    clim = np.full(n, np.nan)
    trainable = F["core"] & np.isfinite(O["y"])
    log = []
    for T in retrain_times(t_from, t_to, step_days):
        tr = trainable & (td + 60 * H <= T)
        if window_days is not None:
            tr &= td >= T - window_days * 1440
        pr = F["core"] & (td >= T) & (td < T + step_days * 1440)
        if tr.sum() < 500 or not pr.any():
            continue
        m = fit_model(F["X"][tr], O["y"][tr], alpha, q_conf)
        p[pr] = predict_model(m, F["X"][pr])
        tau[pr] = m["tau"]
        clim[pr] = m["clim"]
        log.append((int(T), m["n"], m["b"].tolist(), m["tau"]))
    return {"p": p, "tau": tau, "clim": clim, "log": log}


def fit_until(F: dict, O: dict, T: int, window_days: int | None = None, alpha: float = ALPHA,
              q_conf: float = Q_CONF) -> dict:
    """Un solo modello con le righe il cui esito è noto entro T (modello «congelato» e modello finale da esportare)."""
    td = F["tdec"]
    tr = F["core"] & np.isfinite(O["y"]) & (td + 60 * O["H"] <= T)
    if window_days is not None:
        tr &= td >= T - window_days * 1440
    return fit_model(F["X"][tr], O["y"][tr], alpha, q_conf)


# ════════════════════════════════════ regole di direzione (PREREG par. 2.2) ════════════════════════════════════
def directions(F: dict, O: dict, wf_m1: dict, wf_m2: dict, lookback: int | None = None) -> dict:
    """+1 su, −1 giù, 0 nessuna previsione. Momentum/contrarian: segno di c[i] − c[i−L], L = H salvo i vicini."""
    H = O["H"]
    c = F["c"]
    mom = np.sign(c - _lag(c, lookback or H))
    mom[~np.isfinite(mom)] = 0.0
    out = {}
    for name, wf in (("M1", wf_m1), ("M2", wf_m2)):
        d = np.where(wf["p"] >= 0.5, 1.0, -1.0)
        d[~np.isfinite(wf["p"])] = 0.0
        out[name] = d
    conf = np.abs(wf_m1["p"] - 0.5) >= wf_m1["tau"]
    out["M3"] = np.where(conf, out["M1"], 0.0)
    has_model = np.isfinite(wf_m1["p"])
    out["MOM"] = np.where(has_model & F["core"], mom, 0.0)
    out["C"] = -out["MOM"]
    return out


# ════════════════════════════════════ statistiche ════════════════════════════════════
def wilson_p(p: float, n: float, z: float = 1.96) -> tuple[float, float]:
    if not n > 0 or not np.isfinite(p):
        return (float("nan"), float("nan"))
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return mid - half, mid + half


def holm(pvals: dict) -> dict:
    """Holm step-down: {chiave: p} -> {chiave: p corretto}; m = numero di chiavi."""
    items = sorted(pvals.items(), key=lambda kv: (np.nan_to_num(kv[1], nan=1.0)))
    m = len(items)
    out, run = {}, 0.0
    for r, (k, p) in enumerate(items):
        p = 1.0 if not np.isfinite(p) else p
        run = max(run, min(1.0, (m - r) * p))
        out[k] = run
    return out


def week_table(vals: np.ndarray, weeks: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    U, inv = np.unique(weeks, return_inverse=True)
    return U, np.bincount(inv, weights=vals, minlength=len(U)), np.bincount(inv, minlength=len(U)).astype(float)


def boot_ratio(vals: np.ndarray, weeks: np.ndarray, B: int = B_BOOT, seed: int = 7) -> np.ndarray:
    """Bootstrap a blocchi settimanali della media di vals (somma / conteggio sulle settimane estratte)."""
    _, s, n = week_table(vals, weeks)
    if len(s) == 0:
        return np.full(B, np.nan)
    picks = np.random.default_rng(seed).integers(0, len(s), (B, len(s)))
    with np.errstate(invalid="ignore", divide="ignore"):
        return s[picks].sum(axis=1) / n[picks].sum(axis=1)


def p_one(theta: float, boots: np.ndarray, null: float = 0.0) -> float:
    """p unilaterale H0: θ <= null (distribuzione bootstrap traslata sul nullo)."""
    b = boots[np.isfinite(boots)]
    if not len(b) or not np.isfinite(theta):
        return float("nan")
    sh = b - b.mean() + null
    return float((1 + np.sum(sh >= theta)) / (len(sh) + 1))


def without_top_weeks(vals: np.ndarray, weeks: np.ndarray, null: float = 0.5, k: int = 3) -> float:
    U, s, n = week_table(vals, weeks)
    if len(U) <= k:
        return float("nan")
    keep = np.ones(len(U), bool)
    keep[np.argsort(-(s - null * n))[:k]] = False
    return float(s[keep].sum() / n[keep].sum())


def in_sample(F: dict, O: dict, a: int, b: int) -> np.ndarray:
    """Decisioni con tdec in [a, b) il cui esito cade entro la fine dei dati."""
    td = F["tdec"]
    return (td >= a) & (td < b) & (td + 60 * O["H"] <= T_END) & np.isfinite(O["ret"])


def precision_cell(d: np.ndarray, O: dict, F: dict, mask: np.ndarray, seed: int = 7, placebo: bool = True) -> dict:
    """Precisione sulle decisioni con direzione != 0, esito non pari e mossa >= 0,25 ATR_H. n_ind = n / H."""
    H = O["H"]
    sel = mask & (d != 0) & O["big"]
    ok = ((d[sel] > 0) == (O["y"][sel] == 1)).astype(float)
    wk = week_of(F["tdec"][sel])
    n = len(ok)
    prec = float(ok.mean()) if n else float("nan")
    n_ind = n / H
    lo, hi = wilson_p(prec, n_ind)
    boots = boot_ratio(ok, wk, seed=seed)
    out = {"n": n, "n_ind": n_ind, "prec": prec, "lo": lo, "hi": hi, "p": p_one(prec, boots, 0.5),
           "senza3": without_top_weeks(ok, wk, 0.5) if n else float("nan")}
    sub = {}
    for name, (a, b) in (("2021-23", (T_DEV0, T_SPLIT_ROB)), ("2024-oggi", (T_SPLIT_ROB, T_END))):
        m2 = (F["tdec"][sel] >= a) & (F["tdec"][sel] < b)
        sub[name] = (float(ok[m2].mean()) if m2.any() else float("nan"), int(m2.sum()))
    out["periodi"] = sub
    if placebo:
        out["placebo_p"], out["placebo_med"] = placebo_shift(d, O, mask, prec, seed=seed + 100)
    return out


def placebo_shift(d: np.ndarray, O: dict, mask: np.ndarray, observed: float, n_shift: int = N_PLACEBO,
                  seed: int = 107) -> tuple[float, float]:
    """Placebo: esiti (y e filtro) spostati circolarmente di k settimane intere DENTRO il campione (k fra 4 e N−4
    settimane): stesse direzioni, stessa frequenza di «su», nessun legame temporale. p = quota con precisione >= osservata."""
    idx = np.flatnonzero(mask)
    if len(idx) < 4 * 168 * 3 or not np.isfinite(observed):
        return float("nan"), float("nan")
    i0, i1 = idx[0], idx[-1] + 1                      # blocco contiguo di ore del campione
    yy, bb, dd = O["y"][i0:i1], O["big"][i0:i1], d[i0:i1]
    mm = mask[i0:i1]
    L = i1 - i0
    nw = L // 168
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_shift):
        k = int(rng.integers(4, max(5, nw - 4))) * 168
        ys, bs, ms = np.roll(yy, k), np.roll(bb, k), np.roll(mm, k)
        sel = mm & ms & (dd != 0) & bs
        if sel.sum() == 0:
            continue
        vals.append(float(((dd[sel] > 0) == (ys[sel] == 1)).mean()))
    v = np.array(vals)
    return float((1 + np.sum(v >= observed)) / (len(v) + 1)), float(np.median(v))


def paired_vs(d_a: np.ndarray, d_b: np.ndarray, O: dict, F: dict, mask: np.ndarray, seed: int = 9) -> dict:
    """Δ precisione (a − b) sulle stesse decisioni (entrambe con direzione, esito filtrato). p unilaterale Δ > 0."""
    sel = mask & (d_a != 0) & (d_b != 0) & O["big"]
    up = O["y"][sel] == 1
    diff = ((d_a[sel] > 0) == up).astype(float) - ((d_b[sel] > 0) == up).astype(float)
    wk = week_of(F["tdec"][sel])
    delta = float(diff.mean()) if len(diff) else float("nan")
    boots = boot_ratio(diff, wk, seed=seed)
    return {"n": int(len(diff)), "delta": delta, "p": p_one(delta, boots, 0.0)}


def brier_cell(p: np.ndarray, clim: np.ndarray, O: dict, F: dict, mask: np.ndarray) -> dict:
    """Brier su TUTTE le decisioni con esito non pari (nessun filtro ATR) contro la frequenza storica (climatologia) e 0,5.
    Tabella per fasce di probabilità: n, n_ind, media prevista, frequenza osservata."""
    H = O["H"]
    sel = mask & np.isfinite(p) & np.isfinite(O["y"])
    y, pp, cl = O["y"][sel], p[sel], clim[sel]
    bs = float(np.mean((pp - y) ** 2)) if len(y) else float("nan")
    bc = float(np.mean((cl - y) ** 2)) if len(y) else float("nan")
    rows = []
    for a, b in zip(BANDS[:-1], BANDS[1:]):
        m = (pp >= a) & (pp < b)
        rows.append({"fascia": f"{a:.2f}-{min(b, 1.0):.2f}", "n": int(m.sum()), "n_ind": m.sum() / H,
                     "prevista": float(pp[m].mean()) if m.any() else float("nan"),
                     "osservata": float(y[m].mean()) if m.any() else float("nan")})
    return {"n": int(len(y)), "brier": bs, "brier_clim": bc, "brier_05": float(np.mean((0.5 - y) ** 2)) if len(y) else float("nan"),
            "bss": 1 - bs / bc if bc > 0 else float("nan"), "fasce": rows}


def band_tolerance(n_ind: float, tol: float = 0.03, k_se: float = 3.0) -> float:
    """Scarto ammesso fra frequenza osservata e probabilità media di una fascia: 3 punti o 3 errori standard
    (sqrt(0,25 / n_ind)), il maggiore: con poche previsioni indipendenti 3 punti sono sotto il rumore di campionamento."""
    return max(tol, k_se * math.sqrt(0.25 / n_ind)) if n_ind > 0 else float("inf")


def bands_out(br: dict, min_ind: float = 100) -> list[dict]:
    return [r for r in br["fasce"] if r["n_ind"] >= min_ind
            and abs(r["osservata"] - r["prevista"]) > band_tolerance(r["n_ind"])]


def calibration_ok(br: dict, min_ind: float = 100) -> bool:
    """Brier non peggiore della frequenza storica (BSS >= 0) e ogni fascia con >= 100 indipendenti entro la tolleranza."""
    return bool(br["bss"] >= 0) and not bands_out(br, min_ind)


# ════════════════════════════════════ conto descrittivo (PREREG par. 4.6) ════════════════════════════════════
def trades(d: np.ndarray, F: dict, O: dict, mask: np.ndarray, fee: float = FEE, f_t: np.ndarray | None = None,
           f_rate: np.ndarray | None = None) -> dict:
    """Un'operazione ogni H ore alle ore allineate (UTC multiplo di H), nella direzione d, 1x, ingresso e uscita alle
    chiusure, commissioni per lato, funding a ogni pagamento in (ingresso, uscita] (il long paga il tasso positivo)."""
    H = O["H"]
    td = F["tdec"]
    sel = np.flatnonzero(mask & (d != 0) & ((td // 60) % H == 0) & np.isfinite(O["ret"]))
    c = F["c"]
    e, x = c[sel], c[sel + H]
    dd = d[sel]
    gross = dd * (x / e - 1.0)
    fund = np.zeros(len(sel))
    if f_t is not None and len(f_t):
        f_t = np.asarray(f_t, np.int64)
        cs = np.r_[0.0, np.cumsum(np.asarray(f_rate, float))]
        a = np.searchsorted(f_t, td[sel], side="right")
        b = np.searchsorted(f_t, td[sel] + 60 * H, side="right")
        fund = dd * (cs[b] - cs[a])
    net = gross - fee * (1.0 + x / e) - fund
    atr = F["atr"][H][sel]
    with np.errstate(invalid="ignore", divide="ignore"):
        r_gross = dd * (x - e) / atr
        r_net = r_gross - (fee * (e + x) + fund * e) / atr
    return {"idx": sel, "texit": td[sel] + 60 * H, "net": net, "gross": gross, "r_gross": r_gross, "r_net": r_net}


def equity(tr: dict, F: dict, a: int, b: int, cap0: float = 10000.0) -> dict:
    """10.000 $ composti, uno alla volta; DD sul capitale di fine giornata UTC (le uscite allineate cadono sui confini)."""
    net = tr["net"]
    eq = cap0 * np.cumprod(1.0 + net) if len(net) else np.array([cap0])
    day = (tr["texit"] - 1) // 1440 if len(net) else np.array([a // 1440])
    last = np.r_[np.flatnonzero(np.diff(day)), len(day) - 1]
    deq = np.r_[cap0, eq[last]]
    dd = float((deq / np.maximum.accumulate(deq) - 1).min())
    years = (b - a) / (365.25 * 1440)
    cagr = (eq[-1] / cap0) ** (1 / years) - 1 if years > 0 and eq[-1] > 0 else float("nan")
    c = F["c"]
    td = F["tdec"]
    ii = np.flatnonzero((td >= a) & (td <= b) & ((td % 1440) == 0) & np.isfinite(c))
    bh = c[ii] / c[ii[0]] if len(ii) else np.array([1.0])
    rg = tr["r_net"][np.isfinite(tr["r_net"])]
    srt = np.sort(net)[::-1]
    return {"finale": float(eq[-1]), "rend": float(eq[-1] / cap0 - 1), "dd": dd, "trade": int(len(net)),
            "wr": float((net > 0).mean()) if len(net) else float("nan"),
            "mar": cagr / abs(dd) if dd < 0 and np.isfinite(cagr) else float("nan"),
            "r_lordo": float(np.nanmean(tr["r_gross"])) if len(net) else float("nan"),
            "r_netto": float(rg.mean()) if len(rg) else float("nan"),
            "netto_medio_pct": float(net.mean() * 100) if len(net) else float("nan"),
            "netto_senza3_pct": float(srt[3:].mean() * 100) if len(net) > 3 else float("nan"),
            "bh_finale": float(cap0 * bh[-1]), "bh_dd": float((bh / np.maximum.accumulate(bh) - 1).min())}


# ════════════════════════════════════ cono (PREREG par. 2.3) ════════════════════════════════════
def cone_fit(z: np.ndarray, rho: np.ndarray | None) -> dict:
    """Quantili 10/50/90 di z; con rho: soglie dei terzili di rho e quantili per terzile (basso, medio, alto)."""
    if rho is None:
        return {"cuts": None, "q": [np.quantile(z, QUANT).tolist()]}
    cuts = np.quantile(rho, [1 / 3, 2 / 3])
    reg = np.searchsorted(cuts, rho, side="right")
    q = [np.quantile(z[reg == r], QUANT).tolist() if np.sum(reg == r) >= 50 else np.quantile(z, QUANT).tolist()
         for r in range(3)]
    return {"cuts": cuts.tolist(), "q": q}


def cone_apply(m: dict, rho: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ritorna (quantili n×3, regime n) per i valori di rho dati."""
    rho = np.asarray(rho, float)
    if m["cuts"] is None:
        reg = np.zeros(len(rho), int)
    else:
        reg = np.searchsorted(np.asarray(m["cuts"]), rho, side="right")
    return np.asarray(m["q"])[reg], reg


def walk_forward_cone(F: dict, O: dict, regime: bool, step_days: int = STEP_DAYS, t_from: int = T_DEV0,
                      t_to: int = T_END) -> dict:
    H, td = O["H"], F["tdec"]
    n = len(td)
    q = np.full((n, 3), np.nan)
    reg = np.full(n, -1)
    ok = F["core"] & np.isfinite(O["z"]) & np.isfinite(F["rho"])
    usable = F["core"] & np.isfinite(F["rho"])
    for T in retrain_times(t_from, t_to, step_days):
        tr = ok & (td + 60 * H <= T)
        pr = usable & (td >= T) & (td < T + step_days * 1440)
        if tr.sum() < 500 or not pr.any():
            continue
        m = cone_fit(O["z"][tr], F["rho"][tr] if regime else None)
        q[pr], reg[pr] = cone_apply(m, F["rho"][pr])
    return {"q": q, "reg": reg}


def cone_fit_until(F: dict, O: dict, T: int, regime: bool) -> dict:
    td = F["tdec"]
    tr = F["core"] & np.isfinite(O["z"]) & np.isfinite(F["rho"]) & (td + 60 * O["H"] <= T)
    return cone_fit(O["z"][tr], F["rho"][tr] if regime else None)


def cone_cell(wc: dict, O: dict, F: dict, mask: np.ndarray, seed: int = 5) -> dict:
    H = O["H"]
    sel = mask & np.isfinite(wc["q"][:, 0]) & np.isfinite(O["z"])
    z, q, reg = O["z"][sel], wc["q"][sel], wc["reg"][sel]
    below, above = (z < q[:, 0]).astype(float), (z > q[:, 2]).astype(float)
    inside = 1.0 - below - above
    wk = week_of(F["tdec"][sel])
    bo = boot_ratio(inside, wk, seed=seed)

    def pinball(tau, qq):
        u = z - qq
        return np.mean(np.maximum(tau * u, (tau - 1) * u))

    out = {"n": int(len(z)), "n_ind": len(z) / H, "dentro": float(inside.mean()) if len(z) else float("nan"),
           "dentro_ic": (float(np.nanquantile(bo, 0.025)), float(np.nanquantile(bo, 0.975))) if len(z) else (np.nan, np.nan),
           "sotto10": float(below.mean()) if len(z) else float("nan"),
           "sopra90": float(above.mean()) if len(z) else float("nan"),
           "sotto50": float((z < q[:, 1]).mean()) if len(z) else float("nan"),
           "pinball": float(np.mean([pinball(t, q[:, j]) for j, t in enumerate(QUANT)])) if len(z) else float("nan"),
           "regimi": []}
    for r in range(3):
        m = reg == r
        out["regimi"].append({"regime": r, "n_ind": m.sum() / H, "dentro": float(inside[m].mean()) if m.any() else float("nan")})
    return out


def cone_ok(cc: dict, regime: bool) -> bool:
    if not (cc["n_ind"] >= 300 and 0.76 <= cc["dentro"] <= 0.84 and 0.07 <= cc["sotto10"] <= 0.13
            and 0.07 <= cc["sopra90"] <= 0.13):
        return False
    if regime:
        for r in cc["regimi"]:
            if r["n_ind"] >= 100 and not (0.74 <= r["dentro"] <= 0.86):
                return False
    return True


# ════════════════════════════════════ criteri (PREREG par. 4) ════════════════════════════════════
def direction_pass(st: dict, p_holm: float) -> bool:
    """Criterio assoluto per UN campione (il verdetto lo chiede in sviluppo E in prova)."""
    return bool(st["n_ind"] >= 300 and st["prec"] >= 0.53 and p_holm < 0.05 and st["senza3"] >= 0.53
                and np.isfinite(st.get("placebo_p", np.nan)) and st["placebo_p"] < 0.05)


# ════════════════════════════════════ esportazione e uso dal vivo (PREREG par. 5) ════════════════════════════════════
def export_direction(m: dict | None, rule: str | None, extra: dict | None = None) -> dict | None:
    if rule is None:
        return None
    if rule == "C":
        return {"regola": "contrarian", **(extra or {})}
    return {"regola": rule, "intercetta": float(m["b"][0]),
            "coef": {f: float(v) for f, v in zip(FEATURES, m["b"][1:])},
            "media": {f: float(v) for f, v in zip(FEATURES, m["mu"])},
            "scala": {f: float(v) for f, v in zip(FEATURES, m["sd"])},
            "clip": CLIP, "soglia_fiducia": float(m["tau"]) if rule == "M3" else None, **(extra or {})}


def export_cone(m: dict | None, method: str | None, extra: dict | None = None) -> dict | None:
    if method is None:
        return None
    return {"metodo": method, "soglie_regime": m["cuts"], "quantili": m["q"], "unita": "sigma1h*sqrt(H)",
            **(extra or {})}


def model_json(direzione: dict, cono: dict, meta: dict) -> str:
    doc = {"versione": 1, **meta, "ingressi": FEATURES,
           "definizioni": {
               "decisione": "alla chiusura di ogni ora UTC, solo candele chiuse",
               "sigma1h": f"dev. standard (ddof=1) dei rendimenti log orari delle ore che iniziano nei {SIG_DAYS} giorni UTC "
                          f"prima del giorno UTC d'inizio dell'ultima ora chiusa; almeno {SIG_MIN} rendimenti",
               "r1z": "ln(C_t/C_t-1h)/sigma1h", "r4z": "ln(C_t/C_t-4h)/(sigma1h*2)",
               "r24z": "ln(C_t/C_t-24h)/(sigma1h*sqrt(24))",
               "pos24": "(C_t - min24)/(max24 - min24) sui massimi/minimi delle ultime 24 ore (0,5 se max = min)",
               "dtk4": "(2*sum taker_buy_quote - sum quote_volume)/sum quote_volume, ultime 4 ore, perp Binance",
               "doi4": "ln(OI_t/OI_t-4h), OI perp Binance in moneta alla fine dell'ora",
               "fund": "ultimo funding Binance pagato, in punti base (frazione * 1e4)",
               "rho": f"sqrt(media dei rendimenti log orari al quadrato delle ultime {REG_WIN} ore)/sigma1h",
               "probabilita": "1/(1+exp(-(intercetta + somma coef_j * clip((x_j - media_j)/scala_j, -clip, clip)))); "
                              "ingresso mancante = termine 0",
               "cono": "prezzo * exp(q * sigma1h * sqrt(H)); regime = numero di soglie_regime <= rho (0 basso, 1 medio, 2 alto)",
           },
           "direzione": direzione, "cono": cono}
    return json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=False)


def apply_direction(spec: dict, x: dict) -> float | None:
    """Uso dal vivo: probabilità che il prezzo fra H ore sia più alto. x = {ingresso: valore o None}."""
    if spec is None or spec.get("regola") == "contrarian":
        return None
    u = spec["intercetta"]
    for f, b in spec["coef"].items():
        v = x.get(f)
        if v is None or not np.isfinite(v):
            continue
        zz = (float(v) - spec["media"][f]) / spec["scala"][f]
        u += b * max(-spec["clip"], min(spec["clip"], zz))
    return float(0.5 * (1.0 + math.tanh(0.5 * u)))


def apply_cone(spec: dict, price: float, sigma1h: float, rho: float | None, H: int) -> dict | None:
    if spec is None:
        return None
    if spec["soglie_regime"] is None:
        r = 0
    else:
        if rho is None or not np.isfinite(rho):
            return None
        r = int(np.searchsorted(np.asarray(spec["soglie_regime"]), rho, side="right"))
    q = spec["quantili"][r]
    s = sigma1h * math.sqrt(H)
    return {"regime": r, "p10": price * math.exp(q[0] * s), "p50": price * math.exp(q[1] * s), "p90": price * math.exp(q[2] * s)}


# ════════════════════════════════════ dati sintetici (test di onestà, par. 6) ════════════════════════════════════
def synthetic_hourly(seed: int = 1, kappa: float = 0.0, t0: int = _m(2020, 1, 1), t_end: int = T_END,
                     p0: float = 30000.0) -> dict:
    """Passeggiata aleatoria oraria sulla stessa griglia dei dati veri. Volatilità a regimi (log-σ AR(1) lento più
    raffiche), prezzo martingala (correzione −σ²/2), massimo e minimo dell'ora dal ponte browniano, flusso taker, OI e
    funding persistenti ma SENZA legame con il futuro. kappa > 0 pianta un segnale (controllo positivo): il rendimento
    dell'ora successiva ha media −kappa·(rendimento dell'ora appena chiusa)."""
    rng = np.random.default_rng(seed)
    t = np.arange(t0, t_end, 60, dtype=np.int64)
    n = len(t)
    ls = np.empty(n)
    ls[0] = 0.0
    eta = rng.normal(0, 0.06, n)
    for i in range(1, n):
        ls[i] = 0.995 * ls[i - 1] + eta[i]
    sig = 0.006 * np.exp(np.clip(ls, -1.5, 1.5))
    eps = rng.normal(0, 1, n)
    x = np.empty(n)
    prev = 0.0
    for i in range(n):
        mean = -kappa * prev
        x[i] = mean + sig[i] * eps[i] - 0.5 * sig[i] ** 2
        prev = x[i]
    lp = math.log(p0) + np.cumsum(x)
    c = np.exp(lp)
    o = np.r_[p0, c[:-1]]
    up = 0.5 * (x + np.sqrt(x ** 2 - 2 * sig ** 2 * np.log(rng.random(n))))
    dn = 0.5 * (x - np.sqrt(x ** 2 - 2 * sig ** 2 * np.log(rng.random(n))))
    h, l = o * np.exp(up), o * np.exp(dn)
    qv = 1e8 * rng.lognormal(0, 0.4, n) * (1 + 50 * np.abs(x))
    a = np.empty(n)
    a[0] = 0.0
    e2 = rng.normal(0, 0.03, n)
    for i in range(1, n):
        a[i] = 0.7 * a[i - 1] + e2[i]
    tbq = qv * np.clip(0.5 + 0.5 * a, 0.05, 0.95)
    oi = 50000.0 * np.exp(np.cumsum(rng.normal(0, 0.003, n)))
    f8 = np.empty(n // 8 + 1)
    f8[0] = 1e-4
    e3 = rng.normal(0, 3e-5, len(f8))
    for i in range(1, len(f8)):
        f8[i] = 1e-4 + 0.9 * (f8[i - 1] - 1e-4) + e3[i]
    fund = f8[((t + 60) // 480 - (t[0] + 60) // 480).clip(0, len(f8) - 1)]
    return {"t": t, "o": o, "h": h, "l": l, "c": c, "qv": qv, "tbq": tbq, "oi": oi, "fund": fund,
            "n5": np.full(n, 12)}
