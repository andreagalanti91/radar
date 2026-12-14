"""Candele del grafico della vista Breve (BTC ed ETH, 15m e 1h): report["grafico_breve"], file a parte grafico_breve.json.

Dal 14/12/2026 sostituisce radar/alc.py nel giro: l'indicatore ALC è stato tolto (lezione 147, nessun vantaggio verificato) e del
suo blocco restano solo le candele per il grafico e le liquidazioni REALI di Hyperliquid. Nessun calcolo di stime, nessun segnale,
nessun avviso; W3.2 non cambia.

Contenuto per asset (ogni asset isolato: un errore lascia {"ok": False, "note": [...]}):
  candele    ultime N_15M candele perp 15m CHIUSE [t (s), o, h, l, c] (5 giorni: servono anche agli esiti del registro
             radar/previsioni_breve.py, che aspetta fino a 5 giorni dopo la scadenza);
  candele_1h ultime N_1H candele perp 1h CHIUSE, stesso formato (vista 1h del grafico, ~12 giorni);
  t, close   apertura (s) e chiusura dell'ultima candela 15m chiusa;
  hl         cluster di liquidazione REALI Hyperliquid (radar/alc.hl_reali: posizioni on-chain di data/liqsnap, sola lettura).

Fonti (nell'ordine): Binance fapi perp (bloccata dagli USA, dove girano i runner), poi OKX swap. Scarico: radar/alc.candele_binance
e candele_okx (stesse funzioni, nessuna logica duplicata). Tempo di rete: 2 richieste Binance o ~3 OKX per asset, contro i ~45 s
dell'ALC (OI e flusso taker non servono più).

Uso da radar/cli.py: report["grafico_breve"] = _soft("candele del grafico breve", lambda: mod("grafico_breve").giro(now))
"""
from __future__ import annotations

import time
from pathlib import Path

from . import alc

ASSETS = ("BTC", "ETH")
N_15M = 480                  # 5 giorni a 15 minuti
N_1H = 300                   # ~12 giorni a 1 ora
MIN_15M = 96                 # sotto un giorno di candele 15m: si prova la fonte successiva
BUDGET_S = 30.0              # tempo massimo di rete per asset
NOTA = "Candele perp per il grafico della vista Breve e liquidazioni reali Hyperliquid. Nessuna stima, nessun segnale."


def _riga(k, nd: int) -> list:
    return [int(k[0] // 1000), alc._r(k[1], nd), alc._r(k[2], nd), alc._r(k[3], nd), alc._r(k[4], nd)]


def asset_giro(asset: str, end_ms: int, get, data_dir: Path) -> dict:
    """Un asset: candele 15m e 1h dalla stessa fonte (Binance perp → OKX), poi le liquidazioni reali Hyperliquid."""
    deadline = time.monotonic() + BUDGET_S
    note, ex, m15, h1 = [], None, [], []
    for nome, fn in (("Binance", alc.candele_binance), ("OKX", alc.candele_okx)):
        try:
            m15 = fn(asset, end_ms, get, n=N_15M, deadline=deadline)
        except Exception as e:  # noqa: BLE001
            note.append(f"candele {nome} non lette ({type(e).__name__})")
            m15 = []
        if len(m15) >= MIN_15M:
            ex = nome
            try:
                h1 = fn(asset, end_ms, get, n=N_1H, deadline=deadline, iv="1h")
            except Exception as e:  # noqa: BLE001
                note.append(f"candele orarie {nome} non lette ({type(e).__name__})")
                h1 = []
            break
        if m15:
            note.append(f"candele {nome}: storico troppo corto ({len(m15)})")
    if not ex:
        return {"ok": False, "note": note}
    nd = 1 if asset == "BTC" else 2
    hl = None
    try:
        hl = alc.hl_reali(asset, m15[-1][4], data_dir, end_ms / 1000)
    except Exception as e:  # noqa: BLE001
        note.append(f"liquidazioni Hyperliquid non lette ({type(e).__name__})")
    return {"ok": True, "exchange": ex, "fonte": f"{ex} perp", "t": int(m15[-1][0] // 1000), "close": alc._r(m15[-1][4], nd),
            "candele": [_riga(k, nd) for k in m15], "candele_1h": [_riga(k, nd) for k in h1], "hl": hl, "note": note}


def giro(now=None, get=None, data_dir: Path | None = None, assets=ASSETS) -> dict:
    """report["grafico_breve"]: {versione, ts, nota, asset: {BTC: {...}, ETH: {...}}}. Mai eccezioni."""
    if get is None:
        import requests
        get = requests.get
    if data_dir is None:
        from .data import DATA_DIR
        data_dir = DATA_DIR
    end_ms = alc._ms(now)
    out = {"versione": 1, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(end_ms / 1000)), "nota": NOTA, "asset": {}}
    for a in assets:
        try:
            out["asset"][a] = asset_giro(a, end_ms, get, Path(data_dir))
        except Exception as e:  # noqa: BLE001
            print(f"[grafico_breve] {a} non calcolato: {e!r}")
            out["asset"][a] = {"ok": False, "note": [f"scarico non riuscito ({type(e).__name__})"]}
    return out
