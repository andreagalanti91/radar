"""Conto unico sulla carta: W3.2 su BTC ed ETH + opzioni su BTC + un sesto a TRX (regole: research/conto_unico/REGOLE.md, fissate il
22/12/2026, da non cambiare). Legge il motore di W3.2 e i registri già esistenti (data/opzioni_carta.json, data/trx_carta.json) e
aggiunge a data/conto_unico.json una riga per giorno chiuso, mai riscritta. Nessun ordine, nessun capitale, nessun avviso.

BTC: 95% a W3.2 e 5% riservato al premio; la quota di W3.2 si fissa ai suoi ingressi (come research/w32_unita/wu.conto_opzioni).
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from . import weekly as W

AVVIO = "2026-12-21"             # il conto vale CAPITALE alla chiusura di questo giorno
CAPITALE = 10000.0
PESI = {"btc": 5 / 12, "eth": 5 / 12, "trx": 1 / 6}
QUOTA_OPZ = 0.05
TRX_AVVIO = 10064.0              # capitale del registro TRX alla chiusura del 21/12/2026
CALO_MAX = -30.0
FILE = "conto_unico.json"
NOTA = "sulla carta: nessun capitale, nessun ordine"
VALUTAZIONI = [("2027-05-31", "prima verifica"), ("2027-11-30", "verifica a 12 mesi")]
RIF = {"dal": "2021-01-01", "al": "2026-12-21", "finale": 146015, "calo": -20.4, "w32_finale": 72236, "w32_calo": -20.2}   # research/conto_unico/riferimento.py
REGOLE = [
    "10.000 $ alla chiusura del 21/12/2026: 5/12 a BTC, 5/12 a ETH, 1/6 a TRX. Nessuno spostamento fra i tre conti.",
    "BTC ed ETH seguono W3.2 senza modifiche. Le posizioni già aperte entrano al prezzo del 21/12/2026.",
    "A ogni nuovo segnale di W3.2 su BTC si compra un'opzione con il 5% del conto BTC. Il resto lavora con W3.2.",
    "TRX segue le regole di W3.2 ed entra solo se W3.2 su BTC è nello stesso verso.",
    "Una riga per ogni giorno chiuso. Il passato non si riscrive.",
    "Verifiche il 31/05/2027 e il 30/11/2027. Se il calo supera il 30% il conto si rivede subito."]


def _vuoto() -> dict:
    c = {k: CAPITALE * p for k, p in PESI.items()}
    return {"avvio": AVVIO, "capitale": CAPITALE, "fino": AVVIO, "btc_w3": c["btc"] * (1 - QUOTA_OPZ), "btc_cassa": c["btc"] * QUOTA_OPZ, "eth": c["eth"],
            "trx": c["trx"], "opzione": None, "opz_viste": [], "opz_utile": 0.0, "ingressi": {}, "w32_btc": CAPITALE / 2, "w32_eth": CAPITALE / 2,
            "righe": [[AVVIO, CAPITALE, CAPITALE]], "movimenti": [], "versi": {}}


def _btc(reg: dict) -> float:
    return reg["btc_w3"] + reg["btc_cassa"] + (reg["opzione"]["valore"] if reg["opzione"] else 0.0)


def _totale(reg: dict) -> float:
    return _btc(reg) + reg["eth"] + reg["trx"]


def _trades(o: dict) -> list[dict]:
    return o["trades"] + ([o["open"]] if o["open"] else [])


def _versi(sb: dict, se: dict, trx: dict) -> dict:
    v = {"btc": (sb["open"] or {}).get("side"), "eth": (se["open"] or {}).get("side"), "trx": (trx.get("stato") or {}).get("lato")}
    return {k: x if x in ("long", "short") else None for k, x in v.items()}


def _opzioni(reg: dict, registro: list[dict], pos: dict | None, giorno: str) -> None:
    """Porta nel conto acquisti, valore e incassi del registro opzioni fino a `giorno`. Contano solo gli ingressi dopo l'avvio."""
    for r in registro:
        k = r.get("chiave")
        if not r.get("spesa") or r["entra"] <= reg["avvio"] or r["entra"] > giorno or r["entra"] not in reg["ingressi"]:
            continue
        nome = f"{'Call' if r['tipo'] == 'call' else 'Put'} ${r['strike']:,.0f}".replace(",", ".")
        if k not in reg["opz_viste"] and reg["opzione"]:
            continue                        # la vecchia non è ancora chiusa nel registro: la nuova aspetta, mai due insieme
        if k not in reg["opz_viste"]:       # premio: 5% del conto BTC al giorno d'ingresso, meno quello che i contratti interi lasciano
            scala = reg["ingressi"][r["entra"]] * QUOTA_OPZ / (r["capitale"] * r["quota"])
            spesa = scala * r["spesa"]
            reg["btc_cassa"] -= spesa
            reg["opzione"] = {"chiave": k, "nome": nome, "scala": scala, "spesa": spesa, "valore": spesa, "scadenza": r["scadenza"]}
            reg["opz_viste"].append(k)
            reg["movimenti"].append({"d": r["entra"], "c": "Opzione", "t": f"compra {nome}", "usd": round(-spesa, 2)})
        o = reg["opzione"]
        if not o or o["chiave"] != k:
            continue
        if r.get("incasso") is not None and r.get("chiusa") and r["chiusa"] <= giorno:
            inc = o["scala"] * r["incasso"]
            reg["btc_cassa"] += inc
            reg["opz_utile"] += inc - o["spesa"]
            reg["opzione"] = None
            reg["movimenti"].append({"d": r["chiusa"], "c": "Opzione", "t": f"{'scade' if r['stato'] == 'scaduta' else 'vende'} {nome}", "ris": round(inc - o["spesa"], 2)})
        elif r["stato"] == "aperta" and pos and pos.get("chiave") == k and pos.get("valore") is not None:
            o["valore"] = o["scala"] * pos["valore"]


def avanza(reg: dict, sb: dict, se: dict, trx: dict, registro: list[dict], pos: dict | None) -> bool:
    """Aggiunge al conto il giorno chiuso comune a BTC, ETH e TRX. True se c'è una riga nuova. `reg` cambia sul posto."""
    eb, ee = sb["equity"].dropna(), se["equity"].dropna()
    giorno = min(str(eb.index[-1].date()), str(ee.index[-1].date()), trx.get("dati_fino") or "")
    if giorno <= reg["fino"]:
        return False
    ing = {t["entry"] for t in _trades(sb)}
    rb, re_ = eb.pct_change(fill_method=None), ee.pct_change(fill_method=None)
    prima = reg["fino"]
    for g in eb.index[(eb.index > pd.Timestamp(prima)) & (eb.index <= pd.Timestamp(giorno))]:
        d = str(g.date())
        if d in ing:                        # nuovo ingresso di W3.2: la sua quota si rifà sul conto BTC di adesso
            _opzioni(reg, registro, pos, d)   # prima l'opzione vecchia, venduta con l'uscita di W3.2
            tot, val = _btc(reg), reg["opzione"]["valore"] if reg["opzione"] else 0.0
            reg["btc_w3"] = (1 - QUOTA_OPZ) * tot
            reg["btc_cassa"] = tot - reg["btc_w3"] - val
            reg["ingressi"][d] = tot
        reg["btc_w3"] *= 1 + float(rb[g])
        reg["w32_btc"] *= 1 + float(rb[g])
        reg["eth"] *= 1 + float(re_[g])
        reg["w32_eth"] *= 1 + float(re_[g])
        _opzioni(reg, registro, pos, d)
    reg["trx"] = CAPITALE * PESI["trx"] * trx["capitale_ora"] / TRX_AVVIO
    for nome, o in (("BTC", sb), ("ETH", se)):
        for t in _trades(o):
            if prima < t["entry"] <= giorno:
                reg["movimenti"].append({"d": t["entry"], "c": nome, "t": f"apre {t['side']}", "px": t["entry_px"]})
            if t.get("exit") and prima < t["exit"] <= giorno:
                reg["movimenti"].append({"d": t["exit"], "c": nome, "t": f"chiude {t['side']}", "px": t["exit_px"], "pct": round(t["pnl"] * 100, 2)})
    for r in trx.get("operazioni", []):
        if prima < r["ingresso"] <= giorno:
            reg["movimenti"].append({"d": r["ingresso"], "c": "TRX", "t": f"apre {r['verso']}", "px": r["prezzo_in"]})
        if r.get("uscita") and prima < r["uscita"] <= giorno:
            reg["movimenti"].append({"d": r["uscita"], "c": "TRX", "t": f"chiude {r['verso']}", "px": r["prezzo_out"], "pct": r["pnl_pct"]})
    reg["movimenti"].sort(key=lambda m: m["d"])
    reg["righe"].append([giorno, round(_totale(reg), 2), round(reg["w32_btc"] + reg["w32_eth"], 2)])
    reg["fino"], reg["versi"] = giorno, _versi(sb, se, trx)
    return True


def _calo(v: list[float]) -> float:
    s = pd.Series(v)
    return round(float((s / s.cummax() - 1).min()) * 100, 1)


def build(reg: dict, now: datetime) -> dict:
    """Sezione per la dashboard: valore, confronto con W3.2, parti, movimenti e verifiche."""
    R = reg["righe"]
    c0, tot, oz = reg["capitale"], _totale(reg), reg["opzione"]
    v, w = [r[1] for r in R], [r[2] for r in R]
    vecchie, ultime = R[:-90], R[-90:]
    parte = lambda n, x, base, verso, nota=None: {"n": n, "v": round(x, 2), "ris": round(x - base, 2), "verso": verso, "nota": nota}  # noqa: E731
    opz = reg["opz_utile"] + (oz["valore"] - oz["spesa"] if oz else 0.0)
    ver = reg["versi"]
    return {"nota": NOTA, "avvio": reg["avvio"], "fino": reg["fino"], "capitale": c0, "valore": round(tot, 2), "ris": round(tot - c0, 2),
            "pct": round((tot / c0 - 1) * 100, 2), "calo": _calo(v), "w32": round(w[-1], 2), "w32_pct": round((w[-1] / c0 - 1) * 100, 2), "w32_calo": _calo(w),
            "rivedere": _calo(v) <= CALO_MAX, "giorni": len(R) - 1,
            "parti": [parte("BTC", _btc(reg) - opz, c0 * PESI["btc"], ver.get("btc")),
                      {"n": "Opzioni su BTC", "v": round(oz["valore"], 2) if oz else 0.0, "ris": round(opz, 2), "verso": None,
                       "nota": f"{oz['nome']}, scadenza {oz['scadenza'][8:]}/{oz['scadenza'][5:7]}" if oz else "nessuna aperta: la prossima al nuovo segnale di W3.2 su BTC"},
                      parte("ETH", reg["eth"], c0 * PESI["eth"], ver.get("eth")),
                      parte("TRX", reg["trx"], c0 * PESI["trx"], ver.get("trx"))],
            "righe": [r for r in vecchie if date.fromisoformat(r[0]).weekday() == 6 or r[0] == reg["avvio"]] + ultime, "movimenti": reg["movimenti"],
            "regole": REGOLE, "rif": RIF, "valutazioni": [{"data": d, "cosa": k, "giorni": (date.fromisoformat(d) - now.date()).days} for d, k in VALUTAZIONI],
            "ritardo": (now.date() - date.fromisoformat(reg["fino"])).days > 2}


def giro(f_btc: pd.DataFrame, f_eth: pd.DataFrame | None, data_dir: Path, now: datetime, posizione: dict | None = None) -> dict | None:
    """Un giro orario: riga nuova solo a giorno chiuso nuovo per tutti; altrimenti il conto com'è. `posizione` = opzione aperta (report)."""
    data_dir = Path(data_dir)
    path, leggi = data_dir / FILE, lambda n: json.loads((data_dir / n).read_text())  # noqa: E731
    reg = json.loads(path.read_text()) if path.exists() else None   # un file illeggibile è un errore: mai ripartire da capo
    if f_eth is None:                        # ETH non letto in questo giro: conto fermo all'ultima riga
        return build(reg, now) if reg else None
    trx, opz = leggi("trx_carta.json"), leggi("opzioni_carta.json")
    sb, se = W.simulate(f_btc), W.simulate(f_eth)
    nuovo = reg is None
    if nuovo:
        reg = _vuoto() | {"versi": _versi(sb, se, trx)}
    if avanza(reg, sb, se, trx, opz, posizione) or nuovo:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
        tmp.replace(path)
        print(f"[radar] conto unico sulla carta: {_totale(reg):.2f} $ al {reg['fino']} · W3.2 {reg['w32_btc'] + reg['w32_eth']:.2f} $")
    return build(reg, now)
