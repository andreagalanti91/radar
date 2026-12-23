"""W3.2 + opzioni BTC, la strategia su cui l'utente opera (23/12/2026; research/versione_unica/RISULTATI.md, R2): un conto suo da 60.000 $,
metà BTC e metà ETH, mai riequilibrati. Motore e regole delle opzioni di radar/conto_unico.py, senza TRX. Una riga per giorno chiuso in
data/conto_opzioni.json, mai riscritta. Sulla carta: nessun ordine, nessun avviso, i segnali di W3.2 non cambiano.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from . import conto_unico as C
from . import weekly as W

CAPITALE = 60000.0               # capitale dell'utente per ogni strategia (23/12/2026)
LIMITE = -10.0                   # calo massimo voluto dall'utente
FILE = "conto_opzioni.json"
SENZA_TRX = {"dati_fino": "9999-12-31", "capitale_ora": 0.0}
VERIFICHE = [("2027-06-30", "prima verifica"), ("2027-12-31", "verifica a 12 mesi")]
# test sul passato dal 01/01/2021 al 21/12/2026 a capitale pieno, in % (research/versione_unica, radar/confronto)
RIF = {"dal": "2021-01-01", "al": "2026-12-21", "sotto10": 26, "righe": [
    {"n": "W3.2 + opzioni BTC", "tot": 1486.4, "anno": 58.9, "calo": -21.7, "anni": [127.0, 17.9, 43.8, 95.7, 7.5, 96.0]},
    {"n": "Solo W3.2", "tot": 622.4, "anno": 39.3, "calo": -20.2, "anni": [98.1, 7.4, 34.9, 71.6, 7.7, 36.3]}]}
REGOLE = [
    "La strategia ha un capitale tutto suo: 60.000 $, metà su BTC e metà su ETH. Le due metà non si mescolano.",
    "BTC ed ETH seguono W3.2 senza modifiche: long in spot, short in perp, stop e uscite di W3.2.",
    "A ogni nuovo segnale su BTC si compra un'opzione con il 5% della metà BTC: call se W3.2 va long, put se va short. Il resto lavora con W3.2.",
    "L'opzione si vende quando W3.2 esce, oppure si tiene fino alla scadenza. La perdita massima è il premio pagato.",
    "Le posizioni già aperte all'avvio entrano al prezzo di quel giorno. L'opzione arriva con il prossimo segnale su BTC.",
    "Una riga per ogni giorno chiuso. Il passato non si riscrive."]


def _vuoto(avvio: str) -> dict:
    m = CAPITALE / 2
    return {"avvio": avvio, "capitale": CAPITALE, "fino": avvio, "btc_w3": m * (1 - C.QUOTA_OPZ), "btc_cassa": m * C.QUOTA_OPZ, "eth": m, "trx": 0.0,
            "opzione": None, "opz_viste": [], "opz_utile": 0.0, "ingressi": {}, "w32_btc": m, "w32_eth": m, "righe": [[avvio, CAPITALE, CAPITALE]],
            "movimenti": [], "versi": {}}


def build(reg: dict, now: datetime) -> dict:
    """Sezione per la dashboard: tutto in % del capitale della strategia; i dollari sono un di più."""
    c0, m, oz, ver = reg["capitale"], reg["capitale"] / 2, reg["opzione"], reg["versi"]
    tot, v, w = C._totale(reg), [r[1] for r in reg["righe"]], [r[2] for r in reg["righe"]]
    opz = reg["opz_utile"] + (oz["valore"] - oz["spesa"] if oz else 0.0)
    pc = lambda x: round(100 * x / c0, 4)  # noqa: E731
    nota = f"{oz['nome']}, scadenza {oz['scadenza'][8:]}/{oz['scadenza'][5:7]}" if oz else "nessuna aperta: la prossima al nuovo segnale di W3.2 su BTC"
    calo = C._calo(v)
    return {"avvio": reg["avvio"], "fino": reg["fino"], "capitale": c0, "valore": round(tot, 2), "pct": pc(tot - c0), "calo": calo, "oltre": calo <= LIMITE,
            "w32_pct": pc(w[-1] - c0), "w32_calo": C._calo(w), "giorni": len(v) - 1,
            "parti": [{"n": "BTC", "verso": ver.get("btc"), "pct": pc(C._btc(reg) - opz - m)}, {"n": "Opzioni su BTC", "verso": None, "nota": nota, "pct": pc(opz)},
                      {"n": "ETH", "verso": ver.get("eth"), "pct": pc(reg["eth"] - m)}],
            "righe": [r for r in reg["righe"][:-90] if date.fromisoformat(r[0]).weekday() == 6 or r[0] == reg["avvio"]] + reg["righe"][-90:],
            "movimenti": [x | ({"pct": pc(x["ris"])} if "ris" in x else {"pct_spesa": pc(-x["usd"])} if "usd" in x else {}) for x in reg["movimenti"]],
            "regole": REGOLE, "rif": RIF, "ritardo": (now.date() - date.fromisoformat(reg["fino"])).days > 2,
            "valutazioni": [{"data": d, "cosa": k, "giorni": (date.fromisoformat(d) - now.date()).days} for d, k in VERIFICHE]}


def giro(f_btc: pd.DataFrame, f_eth: pd.DataFrame | None, data_dir: Path, now: datetime, posizione: dict | None = None) -> dict | None:
    """Un giro orario. Al primo giro il conto parte dall'ultimo giorno chiuso; poi una riga per ogni giorno chiuso nuovo."""
    path = Path(data_dir) / FILE
    reg = json.loads(path.read_text()) if path.exists() else None   # un file illeggibile è un errore: mai ripartire da capo
    if f_eth is None:                        # ETH non letto in questo giro: conto fermo all'ultima riga
        return build(reg, now) if reg else None
    sb, se = W.simulate(f_btc), W.simulate(f_eth)
    nuovo = reg is None
    if nuovo:
        fine = [str(s["equity"].dropna().index[-1].date()) for s in (sb, se)]
        reg = _vuoto(min(fine)) | {"versi": C._versi(sb, se, {})}
    if C.avanza(reg, sb, se, SENZA_TRX, json.loads((Path(data_dir) / "opzioni_carta.json").read_text()), posizione) or nuovo:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
        tmp.replace(path)
        print(f"[radar] W3.2 + opzioni BTC: {100 * (C._totale(reg) / CAPITALE - 1):+.2f}% al {reg['fino']}")
    return build(reg, now)
