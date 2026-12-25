"""Registro di fiducia (regole: research/fiducia/REGOLE.md, fissate il 22/12/2026, da non cambiare): per ogni strategia dal vivo o sulla carta
la probabilità che il suo vantaggio sia vero. Parte scettica dal test sul passato e si aggiorna con una riga per settimana chiusa, mai riscritta.
Solo dati: nessun ordine, nessun capitale spostato, nessun avviso, W3.2 non cambia. Scrive data/fiducia.json.
"""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

from . import weekly as W
from .apprendimento import ultima_domenica

FILE = "fiducia.json"
SOGLIA = 2.43                    # research/fiducia/riferimento.py: 5% di falsi allarmi guardando ogni settimana dalla 26ª alla 156ª
MIN_GIORNI = 26 * 7
VOL_SETT, VOL_SENZA_TEST = 26, 0.40
# test sul passato fino al giorno d'avvio (research/fiducia/riferimento.json); sconto = parte dello Sharpe che si crede in partenza
BASE = {"conto_unico": {"n": "Conto unico", "sharpe": 1.57, "vol": 0.317, "anni": 6.0, "sconto": 0.5, "app": None},
        "w32_btc": {"n": "W3.2 su BTC", "sharpe": 1.28, "vol": 0.327, "anni": 5.8, "sconto": 0.5, "app": "w32_btc"},
        "w32_eth": {"n": "W3.2 su ETH", "sharpe": 0.87, "vol": 0.324, "anni": 5.9, "sconto": 0.5, "app": "w32_eth"},
        "trx": {"n": "TRX", "sharpe": 0.97, "vol": 0.408, "anni": 6.5, "sconto": 0.25, "app": "trx"},
        "emergenti": {"n": "Monete emergenti", "app": "emergenti"},
        "scanner": {"n": "Scanner", "app": "scanner"}}
SOLO_ULTIMO = ("trx", "emergenti")
REGOLE = [
    "La fiducia è la probabilità che il vantaggio di una strategia sia vero e non fortuna. 50% vuol dire che non si sa.",
    "Si parte scettici: vale solo metà del risultato visto nel test sul passato, un quarto per TRX perché è stata scelta fra molte monete. Scanner e monete emergenti partono dal 50%.",
    "Ogni domenica si aggiunge una riga con il risultato della settimana. Le righe scritte non cambiano.",
    "Nei primi 6 mesi non si danno giudizi. Dopo, una strategia è segnalata se va molto peggio del previsto; se supera i limiti del suo test è segnalata subito.",
    "Il registro non sposta capitale, non cambia W3.2 e non manda avvisi. Decidi tu."]


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _pct(x: float) -> int:
    """Mai 0% né 100%: con questi dati la certezza non c'è."""
    return min(99, max(1, round(100 * x)))


def partenza(b: dict) -> tuple[float, float, float]:
    """(vantaggio atteso, incertezza, volatilità annua) prima dei dati dal vivo."""
    if b.get("sharpe") is None:
        return 0.0, 0.5, VOL_SENZA_TEST
    return b["sconto"] * b["sharpe"], math.sqrt(1 / b["anni"] + 0.25), b["vol"]


def stima(b: dict, righe: list[list]) -> dict:
    """Fiducia, peso dei dati dal vivo e scarto dalle attese dalle righe [giorno, indice]."""
    s0, inc, vol = partenza(b)
    gg = [date.fromisoformat(r[0]) for r in righe]
    dt = [(b_ - a).days / 365.25 for a, b_ in zip(gg, gg[1:])]
    rend = [y[1] / x[1] - 1 for x, y in zip(righe, righe[1:])]
    anni, prec0 = sum(dt), 1 / inc ** 2
    if dt:
        n, viva = anni * 365.25 / 7, sum(r * r / d for r, d in zip(rend, dt)) / len(dt)
        vol = math.sqrt((VOL_SETT * vol ** 2 + n * viva) / (VOL_SETT + n))
    x, prec = sum(rend) / vol, prec0 + anni
    m = (s0 * prec0 + x) / prec
    return {"fid": _phi(m * math.sqrt(prec)), "fid0": _phi(s0 / inc), "peso": anni / prec, "z": (x - s0 * anni) / math.sqrt(anni) if anni else 0.0, "giorni": round(anni * 365.25)}


def _serie(sid: str, report: dict, dd: Path) -> tuple[str, dict[str, float]] | None:
    """(giorno d'avvio, {giorno: valore}) dalla fonte della strategia; None se non c'è."""
    leggi = lambda n: json.loads((dd / n).read_text())  # noqa: E731
    if sid in ("w32_btc", "w32_eth"):
        h = ((report or {}).get("weekly" if sid == "w32_btc" else "weekly_eth") or {}).get("history") or {}
        v = {str(d)[:10]: float(x) for d, x in zip(h.get("eq_dates") or [], h.get("eq1") or []) if x is not None}
        return (W.ASSET_LIVE_START["BTC" if sid == "w32_btc" else "ETH"], v) if v else None
    if sid == "conto_unico":
        r = leggi("conto_unico.json")
        return r["avvio"], {x[0]: float(x[1]) for x in r["righe"]}
    if sid == "trx":
        r = leggi("trx_carta.json")
        return r["inizio"], {r["inizio"]: float(r["capitale"]), r["dati_fino"]: float(r["capitale_ora"])}
    if sid == "emergenti":
        r = leggi("emergenti_carta.json")
        return r["inizio"], {r["inizio"]: 100.0, r["dati_fino"]: 100.0 + float(r["rendimento"])}
    r = leggi("scanner_registro.json")
    return r["inizio"], {x["settimana"]: float(x["carta"]) for x in r["settimane"]}


def aggiungi(righe: list[list], serie: dict[str, float], dom: str) -> bool:
    """Una riga per ogni domenica chiusa nuova; chi pubblica solo l'ultimo valore ha la riga al giorno dei suoi dati. Il passato non si tocca:
    l'indice va avanti con il rapporto fra due valori della stessa serie, anche se la serie intera è stata ricalcolata."""
    nuovo = False
    for g in sorted(serie):
        u = righe[-1][0]
        if g <= u:
            continue
        prossima = date.fromisoformat(u) + timedelta(days=1)
        prossima += timedelta(days=(6 - prossima.weekday()) % 7)
        if g < prossima.isoformat() or prossima.isoformat() > dom or (date.fromisoformat(g).weekday() != 6 and g != max(serie)):
            continue
        prima = [d for d in serie if d <= u]
        if not prima or serie[max(prima)] <= 0 or not math.isfinite(serie[g]) or serie[g] <= 0:
            continue
        righe.append([g, round(righe[-1][1] * serie[g] / serie[max(prima)], 6)])
        nuovo = True
    return nuovo


def build(reg: dict, now: datetime, strumenti: dict | None = None) -> dict:
    """Sezione per la dashboard."""
    out = []
    for sid, b in BASE.items():
        righe = (reg["strategie"].get(sid) or {}).get("righe")
        if not righe:
            continue
        s = stima(b, righe)
        fuori = (((strumenti or {}).get(b["app"]) or {}).get("limiti") or {}).get("stato") == "fuori dai limiti"
        stato = "fuori" if fuori else "raccolta" if s["giorni"] < MIN_GIORNI else "sotto" if s["z"] <= -SOGLIA else "sopra" if s["z"] >= SOGLIA else "linea"
        out.append({"id": sid, "n": b["n"], "fid": _pct(s["fid"]), "fid0": _pct(s["fid0"]), "prec": _pct(stima(b, righe[:-1])["fid"]) if len(righe) > 2 else None,
                    "peso": round(100 * s["peso"]), "sett": s["giorni"] // 7, "pct": round(100 * (righe[-1][1] / righe[0][1] - 1), 1), "stato": stato, "avvio": righe[0][0], "fino": righe[-1][0],
                    "giudizio": (date.fromisoformat(righe[0][0]) + timedelta(days=MIN_GIORNI)).isoformat(), "test": b.get("sharpe") is not None,
                    "ritardo": (now.date() - date.fromisoformat(righe[-1][0])).days > 16})
    return {"strategie": out, "regole": REGOLE, "aggiornato": max((x["fino"] for x in out), default=None)}


def giro(report: dict | None, data_dir, now: datetime) -> dict | None:
    """Un giro orario: legge i registri esistenti, aggiunge le righe delle domeniche nuove, scrive solo se cambia qualcosa."""
    dd = Path(data_dir)
    path = dd / FILE
    reg = json.loads(path.read_text()) if path.exists() else {"versione": 1, "strategie": {}}   # file illeggibile = errore: mai ripartire da capo
    dom, cambia = ultima_domenica(now), False
    for sid in BASE:
        try:
            s = _serie(sid, report or {}, dd)
        except (OSError, KeyError, TypeError, ValueError) as e:      # la fonte manca in questo giro: le sue righe restano com'erano
            print(f"[radar] registro di fiducia, {sid}: fonte non leggibile ({type(e).__name__})")
            continue
        if not s:
            continue
        if sid not in reg["strategie"]:
            reg["strategie"][sid] = {"righe": [[s[0], 1.0]]}
            cambia = True
        righe, serie = reg["strategie"][sid]["righe"], dict(s[1])
        if sid in SOLO_ULTIMO:             # la fonte dà solo il valore di oggi: il punto prima è quello già registrato, non l'avvio
            serie[righe[-1][0]] = righe[-1][1] * serie[s[0]]
        cambia |= aggiungi(righe, serie, dom)
    if cambia:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
        tmp.replace(path)
    out = build(reg, now, ((report or {}).get("apprendimento") or {}).get("strumenti"))
    if cambia:
        print("[radar] registro di fiducia: " + " · ".join(f"{x['n']} {x['fid']}%" for x in out["strategie"]))
    return out if out["strategie"] else None
