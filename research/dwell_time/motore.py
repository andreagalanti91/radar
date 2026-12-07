"""dwell_time · motore della misura (PREREG.md sez. 5–7, 10, 11). Funzioni pure su array orari; non scrive file.

Convenzioni (indici = ore, 0 = prima ora della serie; C, H, L = chiusura, massimo, minimo orari):
- livello del giorno t: matrice lev[giorno, slot] costruita da livelli_fam (dati fino a t-1), fissa per le 24 ore di t;
- rottura all'ora t0: C[t0-1] <= L < C[t0] (s = +1, verso l'alto) oppure C[t0-1] >= L > C[t0] (s = -1);
  freschezza: le H_FRESCO chiusure precedenti (t0-72 … t0-1) tutte dal lato di partenza (<= L se s = +1, >= L se s = -1);
  se nella stessa ora una famiglia ha più livelli attraversati, conta quello più vicino a C[t0-1] (il primo attraversato);
  per famiglia e asset al massimo un evento ogni H_DEDUP ore; nessuna ora mancante in [t0-72, t0+H_DOPO);
- permanenza D1 = numero di chiusure consecutive oltre il livello da t0 compresa (C[t0] è la prima, quindi D1 >= 1);
  rientro all'ora t0 + D1 (prima chiusura non oltre: <= L se s = +1);
- classi della configurazione (h_r, h_a): rifiuto se D1 <= h_r (noto all'ora tc = t0 + D1); accettazione se D1 >= h_a (nota
  all'ora tc = t0 + h_a - 1); altrimenti nessuna classe. Quota Q: q = quota delle chiusure t0+1 … t0+72 oltre il livello;
  accettazione q >= 0,75, rifiuto q <= 0,25, tc = t0 + 72;
- esiti misurati SOLO da tc (nessun dato futuro nella classe): r_g = s * (C[tc + 24 g] / C[tc] - 1), g = 1, 3, 7, 14 giorni;
  barriera simmetrica: da tc+1 a tc+336, tocco di C[tc] + s*ATR (favorevole, high/low) prima di C[tc] - s*ATR (contraria);
  stessa ora = contraria; nessuna delle due = "nessuna". ATR = ATR giornaliero di t-1 del giorno di t0.
  barr_liv (solo descrittiva, solo accettazioni): tocco di L + s*ATR prima di una chiusura di nuovo dal lato di partenza.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

H_FRESCO = 72
H_DEDUP = 24
CONFIG = {"C1": (4, 24), "C2": (12, 24), "C3": (4, 48), "C4": (12, 48)}
PRIMARIA = "C2"
Q_FIN, Q_ACC, Q_RIF = 72, 0.75, 0.25
ORIZZ = (1, 3, 7, 14)
ORIZZ_P = 7
H_BARR = 14 * 24
H_AVANTI = Q_FIN + 1                    # chiusure t0 … t0+72
H_DOPO = H_AVANTI + H_BARR              # ore dopo t0 senza buchi richieste
COSTO_LATO = 0.002                      # 0,1% commissione + 0,1% slippage per lato (come W3.2 spot)
H_TRADE = 7 * 24
K_PLAC = (0.5, 2.0)
SEME = 20261207
N_PLAC, N_PLAC_DESCR = 1000, 200
H_ACC_TEST, ATR_TENUTA = 24, 1.0
FAM_ID = {"L1": 1, "L2": 2, "L3": 3, "L4": 4, "L5": 5, "L6": 6}
INIZIO = "2018-02-01"
PERIODI = {"P1": ("2018-02-01", "2023-01-01"), "P2": ("2023-01-01", "2100-01-01")}           # [da, a)
FINESTRE = {"dal2018": ("2018-02-01", "2100-01-01"), "P1": PERIODI["P1"], "P2": PERIODI["P2"],
            "dal2021": ("2021-01-01", "2100-01-01"), "2021-23": ("2021-01-01", "2024-01-01"),
            "2024+": ("2024-01-01", "2100-01-01")}
MIN_CLASSE = 20


@dataclass
class Serie:
    asset: str
    t: pd.DatetimeIndex
    C: np.ndarray
    H: np.ndarray
    L: np.ndarray
    cm: np.ndarray          # cm[k] = ore mancanti in [0, k)
    di: np.ndarray          # riga di `giorni` del giorno di ogni ora (-1: giorno senza livelli)
    giorni: pd.DatetimeIndex
    atr: np.ndarray         # ATR giornaliero noto all'inizio di ogni giorno di `giorni`


def serie(asset: str, h: pd.DataFrame, G: pd.DataFrame) -> Serie:
    return Serie(asset, h.index, h["close"].to_numpy(float), h["high"].to_numpy(float), h["low"].to_numpy(float),
                 np.r_[0, np.cumsum(h["manca"].to_numpy(bool))], G.index.get_indexer(h.index.normalize()),
                 G.index, G["atr_prev"].to_numpy(float))


def matrice(Lv: pd.DataFrame, fam: str, G: pd.DataFrame):
    """(lev, key, aref): livelli per giorno e slot (NaN = vuoto), chiave del placebo, ATR di riferimento dello spostamento
    (ATR del primo giorno in cui la chiave compare; L3: ATR del giorno stesso, chiave unica)."""
    sub = Lv[Lv["fam"] == fam].reset_index(drop=True)
    n = len(G)
    if sub.empty:
        return np.full((n, 1), np.nan), np.full((n, 1), -1, np.int64), np.full((n, 1), np.nan)
    days = pd.DatetimeIndex(sub["day"])
    r = G.index.get_indexer(days)
    slot = sub.groupby("day").cumcount().to_numpy()
    m = int(slot.max()) + 1
    lev, key, aref = np.full((n, m), np.nan), np.full((n, m), -1, np.int64), np.full((n, m), np.nan)
    lev[r, slot] = sub["value"].to_numpy(float)
    key[r, slot] = sub["key"].to_numpy(np.int64)
    atr = G["atr_prev"]
    if fam == "L3":
        aref[r, slot] = atr.to_numpy(float)[r]
    else:
        prima = pd.DatetimeIndex(sub.groupby("key")["day"].transform("min"))
        aref[r, slot] = atr.reindex(prima).to_numpy(float)
    return lev, key, aref


def sposta(lev, key, aref, rng, k: tuple = K_PLAC):
    """Placebo: ogni chiave spostata di segno casuale × U(k) × ATR di riferimento (fisso per la vita della chiave)."""
    ok = (key >= 0) & np.isfinite(lev)
    uk, inv = np.unique(key[ok], return_inverse=True)
    d = rng.choice(np.array([-1.0, 1.0]), size=len(uk)) * rng.uniform(k[0], k[1], size=len(uk))
    out = lev.copy()
    out[ok] = lev[ok] + d[inv] * aref[ok]
    return out


# ------------------------------------------------------------------------------------------------------------ eventi
def eventi(S: Serie, lev: np.ndarray, modo: str = "rottura") -> pd.DataFrame:
    """modo "rottura": attraversamenti in chiusura (sopra); modo "test": tocchi (high/low raggiunge il livello) da un lato fresco,
    s = verso dell'attacco (+1: resistenza toccata dal basso). Colonne: t0, s, L, atr."""
    N = len(S.C)
    lev_e = np.vstack([lev, np.full((1, lev.shape[1]), np.nan)])
    LH = lev_e[np.where(S.di >= 0, S.di, len(lev))]
    C = S.C
    Cp = np.r_[np.nan, C[:-1]]
    with np.errstate(invalid="ignore"):
        if modo == "rottura":
            su = (Cp[:, None] <= LH) & (C[:, None] > LH)
            giu = (Cp[:, None] >= LH) & (C[:, None] < LH)
        else:
            su = (Cp[:, None] < LH) & (S.H[:, None] >= LH)
            giu = (Cp[:, None] > LH) & (S.L[:, None] <= LH)
    t, j = np.nonzero(su | giu)
    vuoto = pd.DataFrame({"t0": np.zeros(0, int), "s": np.zeros(0, int), "L": np.zeros(0), "atr": np.zeros(0)})
    if len(t) == 0:
        return vuoto
    s = np.where(su[t, j], 1, -1)
    Lv = LH[t, j]
    a = t >= H_FRESCO
    t, s, Lv = t[a], s[a], Lv[a]
    fine = np.minimum(t + H_DOPO, N)
    a = (S.cm[fine] - S.cm[t - H_FRESCO]) == 0
    t, s, Lv = t[a], s[a], Lv[a]
    if len(t) == 0:
        return vuoto
    Wc = swv(C, H_FRESCO)[t - H_FRESCO]
    if modo == "rottura":
        fresco = np.where(s > 0, (Wc <= Lv[:, None]).all(1), (Wc >= Lv[:, None]).all(1))
    else:
        fresco = np.where(s > 0, (Wc < Lv[:, None]).all(1), (Wc > Lv[:, None]).all(1))
    t, s, Lv = t[fresco], s[fresco], Lv[fresco]
    if len(t) == 0:
        return vuoto
    o = np.lexsort((np.abs(Lv - Cp[t]), t))
    t, s, Lv = t[o], s[o], Lv[o]
    primo = np.r_[True, t[1:] != t[:-1]]
    t, s, Lv = t[primo], s[primo], Lv[primo]
    tieni, ultimo = [], -10 ** 9
    for k, tt in enumerate(t):
        if tt >= ultimo + H_DEDUP:
            tieni.append(k)
            ultimo = tt
    t, s, Lv = t[tieni], s[tieni], Lv[tieni]
    return pd.DataFrame({"t0": t, "s": s, "L": Lv, "atr": S.atr[S.di[t]]})


def permanenza(S: Serie, ev: pd.DataFrame):
    """(D1, rientro_noto, oltre[n, 73], valido[n, 73])."""
    N = len(S.C)
    t0, s, L = ev["t0"].to_numpy(), ev["s"].to_numpy(), ev["L"].to_numpy(float)
    idx = t0[:, None] + np.arange(H_AVANTI)[None, :]
    valido = idx < N
    F = S.C[np.minimum(idx, N - 1)]
    oltre = (s[:, None] * (F - L[:, None]) > 0) & valido
    stop = ~oltre
    ff = np.where(stop.any(1), stop.argmax(1), H_AVANTI)
    rientro_noto = (ff < H_AVANTI) & valido[np.arange(len(ff)), np.minimum(ff, H_AVANTI - 1)]
    return ff, rientro_noto, oltre, valido


def classifica(S: Serie, ev: pd.DataFrame, configs=tuple(CONFIG) + ("Q",)) -> dict:
    """{config: (classe array di 'A'/'R'/'', tc array, -1 se nessuna classe)}."""
    t0 = ev["t0"].to_numpy()
    D1, noto, oltre, valido = permanenza(S, ev)
    out = {}
    for c in configs:
        cls = np.full(len(t0), "", dtype=object)
        tc = np.full(len(t0), -1, dtype=np.int64)
        if c == "Q":
            ok = valido[:, -1]
            q = oltre[:, 1:].mean(1)
            a, r = ok & (q >= Q_ACC), ok & (q <= Q_RIF)
            tc[a | r] = t0[a | r] + Q_FIN
        else:
            hr, ha = CONFIG[c]
            r = noto & (D1 <= hr)
            a = D1 >= ha
            tc[r] = t0[r] + D1[r]
            tc[a] = t0[a] + ha - 1
        cls[a], cls[r] = "A", "R"
        out[c] = (cls, tc)
    return out


def esiti(S: Serie, tc: np.ndarray, s: np.ndarray, L: np.ndarray, atr: np.ndarray) -> dict:
    N = len(S.C)
    C = S.C
    out = {}
    for g in ORIZZ:
        k = tc + 24 * g
        out[f"r{g}"] = np.where(k < N, s * (C[np.minimum(k, N - 1)] / C[tc] - 1), np.nan)
    win = tc[:, None] + 1 + np.arange(H_BARR)[None, :]
    ok = win[:, -1] < N
    wc = np.minimum(win, N - 1)
    Hw, Lw, Cw = S.H[wc], S.L[wc], C[wc]
    su = (s > 0)[:, None]

    def primo(m):
        return np.where(m.any(1), m.argmax(1), H_BARR)

    fav, adv = (C[tc] + s * atr)[:, None], (C[tc] - s * atr)[:, None]
    kf = primo(np.where(su, Hw >= fav, Lw <= fav))
    ka = primo(np.where(su, Lw <= adv, Hw >= adv))
    out["barr"] = np.where(~ok, np.nan, np.where((kf < H_BARR) & (kf < ka), 1.0, np.where(ka < H_BARR, 0.0, -1.0)))
    fl = (L + s * atr)[:, None]
    kf2 = primo(np.where(su, Hw >= fl, Lw <= fl))
    ka2 = primo(np.where(su, Cw <= L[:, None], Cw >= L[:, None]))
    out["barr_liv"] = np.where(~ok, np.nan, np.where((kf2 < H_BARR) & (kf2 < ka2), 1.0, np.where(ka2 < H_BARR, 0.0, -1.0)))
    return out


def periodo_di(ts: pd.DatetimeIndex) -> np.ndarray:
    p = np.full(len(ts), "", dtype=object)
    for nome, (da, a) in PERIODI.items():
        p[(ts >= pd.Timestamp(da)) & (ts < pd.Timestamp(a))] = nome
    return p


def misura(S: Serie, ev: pd.DataFrame, fam: str, configs=tuple(CONFIG) + ("Q",)) -> pd.DataFrame:
    """Una riga per (evento, configurazione) classificato. Eventi con t0 prima di INIZIO esclusi."""
    ev = ev[S.t[ev["t0"].to_numpy()] >= pd.Timestamp(INIZIO)].reset_index(drop=True) if len(ev) else ev
    if len(ev) == 0:
        return pd.DataFrame()
    D1, noto, _, _ = permanenza(S, ev)
    cl = classifica(S, ev, configs)
    parti = []
    for c, (cls, tc) in cl.items():
        m = cls != ""
        if not m.any():
            continue
        e = ev[m].reset_index(drop=True)
        x = esiti(S, tc[m], e["s"].to_numpy(), e["L"].to_numpy(float), e["atr"].to_numpy(float))
        df = pd.DataFrame({"asset": S.asset, "fam": fam, "config": c, "t0": e["t0"], "tc": tc[m],
                           "ora_t0": S.t[e["t0"].to_numpy()], "ora_tc": S.t[tc[m]], "s": e["s"], "L": e["L"],
                           "atr": e["atr"], "D1": D1[m], "rientro_noto": noto[m], "cls": cls[m], **x})
        df["periodo"] = periodo_di(pd.DatetimeIndex(df["ora_t0"]))
        parti.append(df)
    return pd.concat(parti, ignore_index=True) if parti else pd.DataFrame()


# ------------------------------------------------------------------------------------------------------------ statistiche
def tabella_delta(M: pd.DataFrame) -> pd.DataFrame:
    """Per asset, famiglia, configurazione, periodo (P1, P2, tutto): n e medie per classe, delta A - R, barriera."""
    righe = []
    if M.empty:
        return pd.DataFrame()
    for (asset, fam, c), g in M.groupby(["asset", "fam", "config"]):
        for per in ("P1", "P2", "tutto"):
            x = g if per == "tutto" else g[g["periodo"] == per]
            A, R = x[x["cls"] == "A"], x[x["cls"] == "R"]
            r = {"asset": asset, "fam": fam, "config": c, "periodo": per}
            for o in ORIZZ:
                a, b = A[f"r{o}"].dropna(), R[f"r{o}"].dropna()
                r[f"nA{o}"], r[f"nR{o}"] = len(a), len(b)
                r[f"A{o}"], r[f"R{o}"] = (a.mean() if len(a) else np.nan), (b.mean() if len(b) else np.nan)
                r[f"delta{o}"] = r[f"A{o}"] - r[f"R{o}"]
            for cl, X in (("A", A), ("R", R)):
                b = X["barr"].dropna()
                r[f"barr_{cl}"] = float((b == 1).mean()) if len(b) else np.nan
            bl = A["barr_liv"].dropna()
            r["barr_liv_A"] = float((bl == 1).mean()) if len(bl) else np.nan
            righe.append(r)
    return pd.DataFrame(righe)


def stat_celle(per_asset: dict, conteggi: dict | None = None, rng=None) -> tuple[float, dict]:
    """Statistica del test primario: media dei delta a ORIZZ_P giorni (A - R) delle 4 celle BTC/ETH × P1/P2, configurazione
    primaria. per_asset[asset] = DataFrame di misura(primaria). Con `conteggi` (placebo) ogni classe di ogni cella è
    ricampionata senza rimpiazzo al numero di eventi reali quando ne ha di più."""
    d, n = {}, {}
    for asset, M in per_asset.items():
        for per in ("P1", "P2"):
            x = M[(M["periodo"] == per)] if len(M) else M
            vals = {}
            for cl in ("A", "R"):
                v = x.loc[x["cls"] == cl, f"r{ORIZZ_P}"].dropna().to_numpy() if len(x) else np.zeros(0)
                if conteggi is not None:
                    k = conteggi[(asset, per, cl)]
                    if len(v) > k:
                        v = rng.choice(v, size=k, replace=False)
                vals[cl] = v
                n[(asset, per, cl)] = len(v)
            d[(asset, per)] = (vals["A"].mean() - vals["R"].mean()) if len(vals["A"]) and len(vals["R"]) else np.nan
    vv = list(d.values())
    return (float(np.mean(vv)) if all(np.isfinite(vv)) else np.nan), {"delta": d, "n": n}


def placebo_famiglia(serie_: dict, mat: dict, fam: str, conteggi: dict, n: int = N_PLAC) -> np.ndarray:
    """n ripetizioni: livelli della famiglia spostati (sposta), stessi eventi/classi/esiti, statistica stat_celle."""
    out = np.full(n, np.nan)
    for rep in range(n):
        rng = np.random.default_rng([SEME, FAM_ID[fam], rep])
        per_asset = {}
        for asset, S in serie_.items():
            lev, key, aref = mat[asset]
            ev = eventi(S, sposta(lev, key, aref, rng), "rottura")
            per_asset[asset] = misura(S, ev, fam, configs=(PRIMARIA,))
        out[rep] = stat_celle(per_asset, conteggi, rng)[0]
    return out


def holm(p: dict) -> dict:
    """p corretti di Holm (passo discendente, monotoni, al massimo 1)."""
    k = sorted(p, key=lambda x: p[x])
    m, adj, cur = len(k), {}, 0.0
    for i, f in enumerate(k):
        cur = max(cur, min(1.0, (m - i) * p[f]))
        adj[f] = cur
    return adj


# ------------------------------------------------------------------------------------------------------------ test descrittivi
def tenute(S: Serie, lev: np.ndarray, fam: str) -> pd.DataFrame:
    """Tocchi freschi del livello (modo "test") ed esito entro 14 giorni: tenuta (il prezzo si allontana di 1 ATR dal lato di
    partenza prima che una rottura sia accettata: 24 chiusure orarie consecutive oltre), falsa rottura (tenuta dopo almeno
    una chiusura oltre), rottura accettata, indecisa (nessuna delle due). Pari nella stessa ora: accettata."""
    ev = eventi(S, lev, "test")
    if len(ev):
        ev = ev[S.t[ev["t0"].to_numpy()] >= pd.Timestamp(INIZIO)].reset_index(drop=True)
    if len(ev) == 0:
        return pd.DataFrame()
    N = len(S.C)
    t, s, L, atr = ev["t0"].to_numpy(), ev["s"].to_numpy(), ev["L"].to_numpy(float), ev["atr"].to_numpy(float)
    win = t[:, None] + np.arange(H_BARR + 1)[None, :]
    ok = win[:, -1] < N
    wc = np.minimum(win, N - 1)
    oltre = (s[:, None] * (S.C[wc] - L[:, None])) > 0
    cs = np.concatenate([np.zeros((len(t), 1)), np.cumsum(oltre, axis=1)], axis=1)
    run = cs[:, H_ACC_TEST:] - cs[:, :-H_ACC_TEST]             # run[:, m] = chiusure oltre in [m, m+24)
    piena = run >= H_ACC_TEST
    k_acc = np.where(piena.any(1), piena.argmax(1) + H_ACC_TEST - 1, 10 ** 6)
    orig = -s
    target = (L + orig * atr)[:, None]
    Hw, Lw = S.H[wc], S.L[wc]
    hit = np.where((orig > 0)[:, None], Hw >= target, Lw <= target)
    hit[:, 0] = False                                            # l'ora del tocco non conta (ordine interno ignoto)
    k_hold = np.where(hit.any(1), hit.argmax(1), 10 ** 6)
    esito = np.where(k_hold < k_acc, "tenuta", np.where(k_acc < 10 ** 6, "accettata", "indecisa")).astype(object)
    prima = np.array([oltre[i, :k_hold[i]].any() if k_hold[i] < 10 ** 6 else False for i in range(len(t))])
    esito[(esito == "tenuta") & prima] = "falsa_rottura"
    esito[~ok] = ""
    df = pd.DataFrame({"asset": S.asset, "fam": fam, "ora": S.t[t], "s": s, "L": L, "esito": esito})
    df["periodo"] = periodo_di(pd.DatetimeIndex(df["ora"]))
    return df[df["esito"] != ""].reset_index(drop=True)


def quote_tenute(T: pd.DataFrame) -> dict:
    n = len(T)
    if n == 0:
        return {"test": 0}
    q = T["esito"].value_counts()
    f = lambda k: round(100 * float(q.get(k, 0)) / n, 1)
    return {"test": n, "tenute_pct": round(f("tenuta") + f("falsa_rottura"), 1), "di_cui_false_rotture_pct": f("falsa_rottura"),
            "rotture_accettate_pct": f("accettata"), "indecise_pct": f("indecisa")}


# ------------------------------------------------------------------------------------------------------------ trade di controllo
def sim_trade(S: Serie, M: pd.DataFrame, da: str, a: str, costo: float = COSTO_LATO, cap0: float = 10000.0) -> dict:
    """Controllo dei costi (non una strategia candidata): configurazione primaria; accettazione -> posizione nel verso della
    rottura, rifiuto -> verso opposto, ingresso alla chiusura di tc, uscita alla chiusura di tc + 168 ore, 1x, un trade alla volta
    (eventi durante un trade ignorati), costo per lato, equity oraria -> DD sulle chiusure giornaliere."""
    N = len(S.C)
    i0, i1 = S.t.searchsorted(pd.Timestamp(da)), min(S.t.searchsorted(pd.Timestamp(a)), N)
    x = M[(M["config"] == PRIMARIA)].sort_values("tc") if len(M) else M
    eq = np.full(i1 - i0, np.nan)
    cap, libero, rets = cap0, i0, []
    for e, s, cl in (zip(x["tc"], x["s"], x["cls"]) if len(x) else []):
        e = int(e)
        u = e + H_TRADE
        if e < libero or e < i0 or u >= i1:
            continue
        eq[libero - i0:e - i0] = cap
        d = s if cl == "A" else -s
        path = cap * (1 - costo) * (1 + d * (S.C[e:u + 1] / S.C[e] - 1))
        path[-1] *= (1 - costo)
        eq[e - i0:u + 1 - i0] = path
        rets.append(path[-1] / cap - 1)
        cap, libero = float(path[-1]), u + 1
    eq[libero - i0:] = cap
    return {**metriche(pd.Series(eq, S.t[i0:i1]), cap0, rets)}


def metriche(eq: pd.Series, cap0: float, rets: list) -> dict:
    g = eq.resample("1D").last().dropna()
    g = pd.concat([pd.Series([cap0], [g.index[0] - pd.Timedelta(days=1)]), g]) if len(g) else pd.Series([cap0])
    dd = float((g / g.cummax() - 1).min())
    fin = float(g.iloc[-1])
    r = np.array(rets)
    senza = cap0 * float(np.prod(np.delete(1 + r, np.argmax(r)))) if len(r) else cap0
    tot = fin / cap0 - 1
    return {"finale": round(fin, 0), "rend_pct": round(100 * tot, 1), "dd_pct": round(100 * dd, 1), "trade": len(r),
            "wr_pct": round(100 * float((r > 0).mean()), 1) if len(r) else np.nan,
            "mar": round(tot / abs(dd), 2) if dd < 0 else np.nan, "finale_senza_migliore": round(senza, 0)}


def buy_hold(S: Serie, da: str, a: str, cap0: float = 10000.0) -> dict:
    N = len(S.C)
    i0, i1 = S.t.searchsorted(pd.Timestamp(da)), min(S.t.searchsorted(pd.Timestamp(a)), N)
    eq = pd.Series(cap0 * S.C[i0:i1] / S.C[i0], S.t[i0:i1])
    m = metriche(eq, cap0, [])
    m.update(trade=1, wr_pct=np.nan, finale_senza_migliore=np.nan)
    return m
