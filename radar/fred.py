"""FRED (St. Louis Fed): API ufficiale con la chiave dell'utente (Secret FRED_API_KEY, 21/12/2026).

Dal runner di GitHub il grafico pubblico fredgraph.csv risponde 403 (le condizioni di FRED chiedono la chiave per l'uso
automatico). `csv_o_api(sid, start, get_csv)` usa l'API se la chiave c'è e restituisce lo stesso testo CSV del grafico
(colonne observation_date,<sid>), così i moduli che già leggono fredgraph non cambiano il loro parsing; senza chiave chiama
`get_csv()` come prima. La chiave non viene mai stampata né scritta.
"""
from __future__ import annotations

import os

API = "https://api.stlouisfed.org/fred/series/observations"
UA = {"User-Agent": "RadarSignal/1.0 (+https://github.com/andreagalanti91/radar)"}


def chiave() -> str:
    return os.environ.get("FRED_API_KEY", "").strip()


def osservazioni_csv(sid: str, start: str, key: str, get=None, timeout: float = 20) -> str:
    """Osservazioni dall'API ufficiale, nello stesso formato CSV di fredgraph ("." per i valori mancanti)."""
    import requests
    r = (get or requests.get)(API, params={"series_id": sid, "api_key": key, "file_type": "json",
                                           "observation_start": start}, headers=UA, timeout=timeout)
    r.raise_for_status()
    obs = r.json().get("observations") or []
    righe = [f"observation_date,{sid}"] + [f"{o.get('date')},{o.get('value', '.')}" for o in obs]
    return "\n".join(righe) + "\n"


def csv_o_api(sid: str, start: str, get_csv, get=None) -> str:
    key = chiave()
    if key:
        return osservazioni_csv(sid, start, key, get=get)
    return get_csv()
