"""Cono calibrato «B2» della vista Breve (lezione 148, research/previsione_breve): report["breve"]["cono"].

Solo una fascia di probabilità, nessuna direzione e nessun segnale: lo studio ha respinto ogni previsione di direzione a 1–4 ore
(lezione 148) e il cono dice QUANTO può muoversi il prezzo, non dove. Nessun avviso, W3.2 non cambia.

Regole (le stesse dello studio, coefficienti congelati in radar/cono_breve_modello.json, copia di research/previsione_breve/
modello.json controllata da tests/test_cono_breve.py; il codice di produzione non legge research/):
- decisione alla CHIUSURA dell'ultima ora chiusa t (candele orarie di breve.giro, solo ore chiuse);
- σ1h = breve.sigma_1h (come la spinta: rendimenti log orari delle ore dei 30 giorni UTC prima del giorno di t, almeno 600);
- ρ = √(media dei rendimenti log orari al quadrato delle ultime 24 ore) / σ1h, con 24 rendimenti orari consecutivi validi
  (25 chiusure consecutive): senza, il cono non c'è (None), mai un regime inventato;
- regime = numero di soglie_regime ≤ ρ (0 basso, 1 medio, 2 alto); quantili 10/50/90 del regime in σ1h·√H;
  prezzo_H = prezzo · exp(q · σ1h · √H) per H = 1, 4, 24 ore: circa 80% dentro, 10% sotto, 10% sopra;
- «ora agitata» se ρ > 95° percentile storico dell'asset (soglia fissa nel json, con la data) oppure |r1z| ≥ 3, r1z = rendimento
  dell'ultima ora / σ1h: lì il cono contiene circa 2 volte su 3 (revisione indipendente della lezione 148, punto 7).
"""
from __future__ import annotations

import json
import math
from bisect import bisect_right
from pathlib import Path

import numpy as np
import pandas as pd

MODELLO = Path(__file__).with_name("cono_breve_modello.json")
ORIZZONTI = (1, 4, 24)
REG_ORE = 24
NOMI_REGIME = ("basso", "medio", "alto")
LEZIONE = 148
_CACHE: dict = {}


def modello(path: Path | None = None) -> dict:
    """Coefficienti congelati (letti una volta per percorso)."""
    p = Path(path or MODELLO)
    if p not in _CACHE:
        _CACHE[p] = json.loads(p.read_text(encoding="utf-8"))
    return _CACHE[p]


def regime(soglie, rho: float) -> int:
    """Numero di soglie ≤ rho: come np.searchsorted(soglie, rho, side="right") di pb_core.apply_cone."""
    return bisect_right(list(soglie), rho)


def applica(spec: dict, prezzo: float, sigma1h: float, rho: float | None, H: int) -> dict | None:
    """Stessa aritmetica di research/previsione_breve/pb_core.apply_cone (stesso ordine delle operazioni: valori identici)."""
    if spec is None:
        return None
    if spec["soglie_regime"] is None:
        r = 0
    else:
        if rho is None or not math.isfinite(rho):
            return None
        r = regime(spec["soglie_regime"], rho)
    q = spec["quantili"][r]
    s = sigma1h * math.sqrt(H)
    return {"regime": r, "p10": prezzo * math.exp(q[0] * s), "p50": prezzo * math.exp(q[1] * s), "p90": prezzo * math.exp(q[2] * s)}


def stato(h: pd.DataFrame | None) -> dict | None:
    """σ1h, ρ e r1z alla chiusura dell'ultima ora di `h` (candele orarie chiuse, indice = apertura). None senza σ1h.
    rho e r1z sono None quando mancano i rendimenti necessari."""
    from .breve import griglia_oraria, sigma_1h
    if h is None or len(h) < REG_ORE + 2:
        return None
    t = h.index[-1]
    full = griglia_oraria(h)
    if not (np.isfinite(full[t]) and full[t] > 0):
        return None
    lr = np.log(full).diff()
    sg = sigma_1h(lr, t)
    if sg is None:
        return None
    s1, n = sg
    w = lr.iloc[-REG_ORE:]                      # rendimenti delle ore t−23 … t (griglia completa: ore consecutive)
    rho = None
    if len(w) == REG_ORE and w.index[0] == t - pd.Timedelta(hours=REG_ORE - 1) and bool(np.isfinite(w.to_numpy()).all()):
        rho = math.sqrt(float(np.mean(w.to_numpy() ** 2))) / s1
    r1 = float(lr.iloc[-1])
    return {"t": t, "prezzo": float(full[t]), "sigma1h": s1, "n_sigma": n, "rho": rho,
            "r1z": r1 / s1 if math.isfinite(r1) else None}


def agitata(asset: str, rho: float | None, r1z: float | None, M: dict | None = None) -> tuple[bool, list[str]]:
    """(ora agitata, motivi): ρ oltre il 95° percentile storico dell'asset o |r1z| ≥ 3."""
    A = (M or modello())["agitata"]
    mot = []
    p95 = A["rho_p95"].get(asset)
    if rho is not None and p95 is not None and rho > p95:
        mot.append("rho")
    if r1z is not None and abs(r1z) >= A["r1z_abs"]:
        mot.append("r1z")
    return bool(mot), mot


def _r(x, nd):
    return None if x is None or not math.isfinite(x) else round(float(x), nd)


def calcola(h: pd.DataFrame | None, asset: str, M: dict | None = None) -> dict | None:
    """Cono B2 dell'asset alla chiusura dell'ultima ora di `h`. None se σ1h o ρ mancano (la pagina non lo disegna)."""
    M = M or modello()
    spec = (M.get("cono") or {}).get(asset)
    S = stato(h)
    if not spec or S is None or S["rho"] is None:
        return None
    nd = 2 if asset == "BTC" else 3
    oriz, reg = {}, None
    for H in ORIZZONTI:
        c = applica(spec[f"{H}h"], S["prezzo"], S["sigma1h"], S["rho"], H)
        if c is None:
            return None
        q = spec[f"{H}h"]["quantili"][c["regime"]]
        s = S["sigma1h"] * math.sqrt(H)
        oriz[f"{H}h"] = {"p10": _r(c["p10"], nd), "p50": _r(c["p50"], nd), "p90": _r(c["p90"], nd),
                         "log": [round(q[0] * s, 7), round(q[1] * s, 7), round(q[2] * s, 7)]}   # scarti log dal prezzo (la pagina li riancora)
        reg = c["regime"] if reg is None else reg
    ag, mot = agitata(asset, S["rho"], S["r1z"], M)
    t0 = S["t"] + pd.Timedelta(hours=1)
    return {"t0": t0.strftime("%Y-%m-%dT%H:%M:%SZ"), "t0_s": int(t0.tz_localize("UTC").timestamp()) if t0.tzinfo is None else int(t0.timestamp()),
            "prezzo": _r(S["prezzo"], 2), "sigma1h_pct": _r(S["sigma1h"] * 100, 4), "rho": _r(S["rho"], 4), "r1z": _r(S["r1z"], 3),
            "regime": reg, "regime_nome": NOMI_REGIME[reg], "agitata": ag, "agitata_motivi": mot, "oriz": oriz}


def blocco(coni: dict, M: dict | None = None) -> dict:
    """report["breve"]["cono"]: {metodo, lezione, soglie dell'ora agitata con la data, asset: {A: cono o None}}."""
    M = M or modello()
    A = M.get("agitata") or {}
    return {"metodo": "B2", "lezione": LEZIONE, "copertura_pct": 80, "dentro_agitata": "circa 2 volte su 3",
            "rho_p95": A.get("rho_p95"), "r1z_abs": A.get("r1z_abs"), "soglia_calcolata": A.get("calcolato"),
            "modello_dati_fino_a": M.get("dati_fino_a"), "asset": coni}
