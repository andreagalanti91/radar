"""premi · MERCATI FINTI: falsi positivi e potenza della catena, e dati per la prova completa di `esiti`. Nessun dato reale."""
from __future__ import annotations

import numpy as np
import pandas as pd

import pr_carry as K
import pr_ls as L
import pr_stat as T


def universo(seme: int, eff_f: float = 0.0, eff_p: float = 0.0, N: int = 220, da: str = "2020-01-01", a: str = "2026-11-30") -> tuple[dict, pd.Series]:
    """Mercato finto: fattore comune, beta diversi, code grasse, funding e flusso persistenti, quotazioni scaglionate, delisting con
    crollo. eff_f / eff_p = rendimento annuo (in %) per unità di z del funding basso / del flusso alto del sabato, nella settimana dopo."""
    g = np.random.default_rng(seme); cal = pd.date_range(da, a, freq="D"); T_ = len(cal)
    t4 = lambda *s: g.standard_t(4, s) / np.sqrt(2)
    m = 0.0003 + 0.035 * t4(T_); beta = g.uniform(0.6, 1.6, N); vol = g.uniform(0.03, 0.08, N)
    def ar(rho, s):
        x = np.empty((T_, N)); x[0] = g.standard_normal(N)
        for i in range(1, T_): x[i] = rho * x[i - 1] + np.sqrt(1 - rho * rho) * g.standard_normal(N)
        return x * s
    fz = ar(0.93, 1.0); f = 0.0003 + 0.0006 * fz
    dz = ar(0.30, 1.0); tbs = np.clip(0.49 + 0.02 * dz, 0.05, 0.95)
    r = beta * m[:, None] + vol * t4(T_, N)
    if eff_f or eff_p:
        dow = cal.day_of_week.to_numpy()
        for i in np.flatnonzero(dow == 0):
            if i < 30: continue
            z = lambda x: (x - x.mean()) / x.std()
            zf = z(-f[i - 8:i - 1].mean(0)); fl = (tbs[i - 15:i - 1]).mean(0); zp = z(fl)
            r[i:i + 7] += (eff_f * zf + eff_p * zp) / 100 / 365
    r = np.clip(r, -0.9, 3.0)
    c = 10 * np.cumprod(1 + r, 0); o = np.vstack([np.full(N, 10.0), c[:-1]])
    ini = np.where(np.arange(N) < 60, 0, g.integers(0, T_ - 200, N)); fin = np.where(g.random(N) < 0.35, ini + g.integers(150, 2000, N), T_)
    mask = (np.arange(T_)[:, None] >= ini) & (np.arange(T_)[:, None] < fin)
    liq = np.exp(np.log(3e7) + 1.3 * g.standard_normal(N) + 0.4 * g.standard_normal((T_, N)))
    col = [f"F{i:03d}USDT" for i in range(N)]
    D = lambda x: pd.DataFrame(np.where(mask, x, np.nan), cal, col)
    pn = dict(open=D(o), high=D(np.maximum(o, c) * 1.01), low=D(np.minimum(o, c) * 0.99), close=D(c), quote_volume=D(liq), tbs=D(tbs), f=D(f))
    b = pd.Series(np.cumprod(1 + m), cal)
    return pn, b


def btc_sett(b: pd.Series, lun: pd.DatetimeIndex) -> pd.Series:
    o = b.shift(1).fillna(1.0)
    return (o.shift(-7) / o - 1).reindex(lun)


def ore(seme: int, medio: float = 0.08, sd: float = 0.10, emivita: float = 45.0, da: str = "2020-01-01", a: str = "2026-11-30") -> pd.DataFrame:
    """Spot e perp orari finti; funding annuo AR(1) con media `medio`, deviazione `sd` ed emivita in giorni; base AR(1) di 5 punti base."""
    g = np.random.default_rng(seme); idx = pd.date_range(da, f"{a} 23:00", freq="h"); n = len(idx)
    r = 0.006 * g.standard_t(4, n) / np.sqrt(2); c = 10000 * np.exp(np.cumsum(r)); so = np.r_[10000.0, c[:-1]]
    e = np.empty(n + 1); e[0] = 0; w = g.standard_normal(n) * 0.0002
    for i in range(n): e[i + 1] = 0.97 * e[i] + w[i]
    n8 = n // 8 + 1; rho = 0.5 ** (1 / (3 * emivita)); f = np.empty(n8); f[0] = sd * g.standard_normal()
    z = sd * np.sqrt(1 - rho * rho) * g.standard_normal(n8)
    for i in range(1, n8): f[i] = rho * f[i - 1] + z[i]
    F = np.full(n, np.nan); F[::8] = ((medio + f) / 365 / 3)[:len(F[::8])]
    po = so * (1 + e[:-1]); pc = c * (1 + e[1:])
    return pd.DataFrame(dict(so=so, sc=c, po=po, ph=np.maximum(po, pc) * 1.002, pc=pc, mh=np.maximum(po, pc) * 1.002, f=F), idx)


def _ls(seme: int, ep: float) -> dict:
    """Alfa del solo prezzo (il funding incassato di P2 è un rendimento vero anche nel mercato finto)."""
    pn, b = universo(seme, 0.0, ep); S = L.settimane(pn); seg = L.segnali(pn); u = L.U(); amm = L.ammesse(S, u); F = L.fattori(S, amm, btc_sett(b, S["lun"]))
    out = {}
    for t in ("P2", "P3"):
        W = L.matrice_pesi(seg[t].reindex(S["sab"]).to_numpy(float), S, amm, u); sel = L.attive(W)
        out[t] = T.alfa(L.corri(W, S)["prezzo"][sel], F, 8.0, B=600, seme=seme)
    return out


def main(n0: int = 400, n1: int = 150, n2: int = 400) -> None:
    from pr_run import Uscita, _lista
    o = Uscita(); o("MERCATI FINTI (nessun dato reale). Quota di prove con p ≤ α, una coda.")
    est = lambda x: (np.array([q["p"] for q in x]), np.array([q["alfa"] for q in x]), np.array([q["es"] for q in x]))
    x = _lista(_ls, [(1000 + i, 0.0) for i in range(n0)])
    for t in ("P2", "P3"):
        p, a, e = est([q[t] for q in x])
        o(f"{t} (solo prezzo) senza effetto, {n0} universi: α 0,05 → {(p <= .05).mean():.3f}; α 0,0125 → {(p <= .0125).mean():.3f}; alfa medio {a.mean():+.2f}; "
          f"deviazione vera dell'alfa {a.std():.2f}, ES mediano {np.median(e):.2f}")
    for eff in (10.0, 20.0, 30.0):
        y = _lista(_ls, [(5000 + i, eff) for i in range(n1)]); p, a, e = est([q["P3"] for q in y]); d = y[0]["P3"]["df"]
        o(f"P3 con effetto vero, {n1} universi: alfa medio {a.mean():+.1f} punti l'anno, ES mediano {np.median(e):.1f} → potenza {(p <= .05).mean():.2f} a α 0,05 "
          f"(MDE teorico {T.mde(np.median(e), d, .05):.1f}); {(p <= .0125).mean():.2f} a α 0,0125 (MDE {T.mde(np.median(e), d, .0125):.1f})")
    for em in (45.0, 120.0):
        x = _lista(_p1, [(100 + i, 0.03 / 0.75, em) for i in range(n2)]); p, a, e = (np.array([q[k] for q in x]) for k in range(3))
        o(f"P1 sempre attiva, premio medio vero = pareggio con la liquidità, emivita del funding {em:.0f} giorni, {n2} mercati: α 0,05 → {(p <= .05).mean():.3f}; "
          f"α 0,0125 → {(p <= .0125).mean():.3f}; alfa medio {a.mean():+.2f}; deviazione vera {a.std():.2f}, ES mediano {np.median(e):.2f}")
        p = np.array([q[5] for q in x]); o(f"   stesse serie, sole ultime 152 settimane (il campione primario di P1): α 0,05 → {(p <= .05).mean():.3f}; α 0,0125 → {(p <= .0125).mean():.3f}")
        p, a = (np.array([q[k] for q in x]) for k in (3, 4))
        o(f"   regola sugli stessi mercati (può guadagnare davvero: il funding finto è persistente): eccesso medio {a.mean():+.2f}, p ≤ 0,05 {(p <= .05).mean():.2f}")
    o.salva("sintetico.txt")


def _p1(seme: int, medio: float, emivita: float) -> tuple:
    from dataclasses import replace
    from pr_run import L_P1, P0, corsa_p1
    rf = pd.Series(0.03, pd.date_range("2020-01-01", "2026-12-31")); h = ore(seme, medio, emivita=emivita)
    y = K.eccesso_settimanale(corsa_p1(h, rf, replace(P0, sempre=True))[0])
    a = T.alfa(y, None, L_P1, B=800, seme=seme); c = T.alfa(y.iloc[-152:], None, L_P1, B=800, seme=seme)
    b = T.alfa(K.eccesso_settimanale(corsa_p1(h, rf, P0)[0]), None, L_P1, B=800, seme=seme)
    return a["p"], a["alfa"], a["es"], b["p"], b["alfa"], c["p"]


def dati_finti(seme: int = 7) -> tuple:
    """Pacchetto completo per provare `pr_run.esiti` senza toccare i dati reali."""
    pn, b = universo(seme, N=120); S = L.settimane(pn)
    h = {"BTC": ore(seme, 0.12), "ETH": ore(seme + 1, 0.03)}
    cal = pd.date_range("2014-01-01", "2026-11-24"); g = np.random.default_rng(seme)
    c = 700 * np.exp(np.cumsum(0.0008 + 0.035 * g.standard_normal(len(cal))))
    fl = pd.DataFrame(dict(open=np.r_[700, c[:-1]], close=c), cal)
    rf = pd.Series(0.03, pd.date_range("2013-12-01", "2026-12-31"))
    return pn, S, btc_sett(b, S["lun"]), h, rf, fl
