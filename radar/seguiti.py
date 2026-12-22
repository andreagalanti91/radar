"""Wallet seguiti: raccolta dati da Hyperliquid e ricostruzione delle operazioni (research/wallet_seguiti/CRITERI.md, Parte 1).

Fonte: solo l'API pubblica POST https://api.hyperliquid.xyz/info, con la classe Api di radar/scout.py (budget di peso al
minuto e attesa sui 429). Nessuna lettura di Hyperdash, nessun avviso Telegram: qui si scrivono soltanto file dati.

Operazione = da posizione zero a posizione zero sulla stessa moneta. La ricostruzione (funzioni pure, senza rete) si fonda
su `startPosition` e sul lato di ogni esecuzione, non sul testo di `dir`:
  - posizione che passa per lo zero nella stessa esecuzione (long → short) = chiusura + nuova apertura, con commissione
    divisa in proporzione alla quantità e risultato tutto sulla parte che chiude;
  - prima esecuzione disponibile con posizione già aperta = operazione con "inizio non visibile";
  - posizione di partenza diversa da quella attesa = esecuzioni mancanti: si conta il salto e si riparte dal dato dell'API.

File scritti da aggiorna() per ogni indirizzo di data/seguiti/elenco.json:
  data/seguiti/<indirizzo>.json           documento compatto per l'interfaccia e per l'analisi
  data/seguiti/<indirizzo>_fills.csv.gz   esecuzioni grezze normalizzate (lo storico cresce a ogni giro, senza duplicati)
e, dopo i singoli wallet, data/seguiti/confronto.json (metriche principali e correlazioni: radar/seguiti_metriche.py).

Uso: python3 -m radar.seguiti [--csv percorso.csv]
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import seguiti_metriche as M
from .scout import DAY, Api

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "seguiti"
ELENCO = "elenco.json"
CONFRONTO = "confronto.json"
VERSIONE = 1
PAGINA_FILL = 2000          # userFillsByTime: al massimo 2.000 esecuzioni per risposta
PAGINA_FUNDING = 500        # userFunding: al massimo 500 voci per risposta
MAX_PAGINE_FILL = 60
MAX_PAGINE_FUNDING = 600    # per giro: se non basta, il giro dopo riprende da `funding.fino_a`
MAX_EVENTI = 24             # eventi per operazione nel JSON (oltre, si fondono eventi vicini dello stesso tipo)
COLONNE = ["time", "tid", "coin", "side", "px", "sz", "dir", "start", "pnl", "fee", "feeToken", "oid", "crossed", "liq"]
TIPI = {"a": "apre", "+": "aggiunge", "-": "riduce", "c": "chiude"}
_ADDR = re.compile(r"^0x[0-9a-f]{40}$")
_EVM = "0x2000000000000000000000000000000000000000"   # indirizzo di sistema: USDC spot inviati a HyperEVM
SOGLIA_POLVERE = 100.0      # $: sotto questa esposizione massima un'operazione è un residuo (di solito di un'inversione)
PUNTI_MINIATURA = 30        # punti della serie corta nel riepilogo di elenco.json


# ------------------------------------------------------------------ utilità
def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _iso(ms: int | None) -> str | None:
    return None if ms is None else datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _giorno(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d")


def _r(x, d: int = 2):
    return None if x is None else round(float(x), d)


def _sig(x, n: int = 6):
    """Arrotonda a n cifre significative (prezzi e quantità hanno scale molto diverse fra le monete)."""
    if x is None:
        return None
    x = float(x)
    return 0.0 if x == 0 else float(f"{x:.{n}g}")


def dex_di(coin: str) -> str:
    """'' = dex principale; 'xyz' per 'xyz:SILVER'."""
    return coin.split(":", 1)[0] if ":" in coin else ""


def mercato(coin: str) -> str:
    """'perp' o 'spot' (le coppie spot arrivano come '@107' o 'PURR/USDC')."""
    return "spot" if coin.startswith("@") or "/" in coin else "perp"


def _zero(x: float, scala: float) -> bool:
    return abs(x) <= 1e-9 * max(1.0, abs(scala))


# ------------------------------------------------------------------ esecuzioni: normalizzazione, unione, file
def normalizza(f: dict, indirizzo: str = "") -> dict:
    """Esecuzione dell'API → riga normalizzata (stringhe come le dà l'API, così il file non cambia per arrotondamenti).
    liq: 0 = nessuna liquidazione, 1 = liquidato questo wallet, 2 = liquidata la controparte (il wallet ha solo fatto da
    controparte a una liquidazione altrui)."""
    liq = f.get("liq", 0)
    if isinstance(f.get("liquidation"), dict):
        chi = str(f["liquidation"].get("liquidatedUser", "")).lower()
        liq = 1 if (not indirizzo or chi == indirizzo.lower()) else 2
    return {"time": int(f["time"]), "tid": int(f["tid"]), "coin": str(f["coin"]), "side": str(f["side"]), "px": str(f["px"]),
            "sz": str(f["sz"]), "dir": str(f.get("dir") or ""), "start": str(f.get("startPosition", f.get("start", "0"))),
            "pnl": str(f.get("closedPnl", f.get("pnl", "0"))), "fee": str(f.get("fee", "0")),
            "feeToken": str(f.get("feeToken") or "USDC"), "oid": int(f.get("oid") or 0),
            "crossed": 1 if f.get("crossed") in (True, 1, "1", "True") else 0,
            "liq": int(liq or 0)}


def _arrivo(f: dict) -> float:
    return _f(f["start"]) + (_f(f["sz"]) if f["side"] == "B" else -_f(f["sz"]))


def ordina(fills: list[dict]) -> list[dict]:
    """Ordine cronologico; fra esecuzioni della stessa moneta nello stesso millisecondo si segue la catena delle posizioni
    (la posizione di partenza di una è quella d'arrivo della precedente), che l'identificativo `tid` non garantisce."""
    base = sorted(fills, key=lambda f: (f["time"], f["coin"], f["tid"]))
    out, i, pos = [], 0, {}
    while i < len(base):
        j = i + 1
        while j < len(base) and base[j]["time"] == base[i]["time"] and base[j]["coin"] == base[i]["coin"]:
            j += 1
        gruppo = base[i:j]
        if len(gruppo) > 1:
            gruppo = _catena(gruppo, pos.get(base[i]["coin"]))
        out += gruppo
        pos[base[i]["coin"]] = _arrivo(gruppo[-1])
        i = j
    return out


def _catena(g: list[dict], prima: float | None) -> list[dict]:
    """Ordina un gruppo dello stesso istante: parte dall'esecuzione che comincia dalla posizione lasciata da quella
    precedente (se nota), altrimenti da quella la cui partenza non è l'arrivo di nessun'altra."""
    resto = list(g)
    primo = next((f for f in resto if prima is not None and _zero(_f(f["start"]) - prima, prima)), None)
    if primo is None:
        primo = next((f for f in resto if not any(_zero(_f(f["start"]) - _arrivo(x), _arrivo(x)) for x in resto if x is not f)), resto[0])
    out = [primo]
    resto.remove(primo)
    while resto:
        pos = _arrivo(out[-1])
        nxt = next((f for f in resto if _zero(_f(f["start"]) - pos, pos)), resto[0])
        out.append(nxt)
        resto.remove(nxt)
    return out


def unisci(vecchie: list[dict], nuove: list[dict]) -> list[dict]:
    """Unione senza duplicati (chiave `tid`, unica per esecuzione), in ordine cronologico."""
    per_tid = {int(f["tid"]): f for f in vecchie}
    for f in nuove:
        per_tid[int(f["tid"])] = f
    return ordina(list(per_tid.values()))


def leggi_fills(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with gzip.open(p, "rt", encoding="utf-8", newline="") as fh:
        out = []
        for r in csv.DictReader(fh):
            for k in ("time", "tid", "oid", "crossed", "liq"):
                r[k] = int(r[k] or 0)
            out.append(r)
    return out


def scrivi_atomico(p: Path, dati: bytes) -> None:
    """Scrittura in un file temporaneo accanto e sostituzione in un passo: un giro interrotto (limite di tempo del workflow)
    lascia la versione precedente intera, mai un file a metà."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_bytes(dati)
    os.replace(tmp, p)


def _csv_gz(fills: list[dict], intestazione: bool) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLONNE, lineterminator="\n")
    if intestazione:
        w.writeheader()
    for f in fills:
        w.writerow({k: f[k] for k in COLONNE})
    return gzip.compress(buf.getvalue().encode("utf-8"), mtime=0)   # mtime=0: file identico a parità di dati


def scrivi_fills(p: Path, fills: list[dict], vecchie: list[dict] | None = None) -> str:
    """Scrive il file delle esecuzioni. Caso normale del giro orario: le esecuzioni già salvate (`vecchie`, lette da `p`) sono
    l'inizio di quelle nuove, e allora si AGGIUNGE in coda un membro gzip con le sole righe nuove (i byte già scritti non
    cambiano: il file nel repository cresce di poco a ogni commit invece di essere riscritto da 750 KB). Se l'ordine delle
    righe già salvate cambia (esecuzioni dello stesso millisecondo riordinate) il file si riscrive intero.
    Ritorna 'invariato', 'aggiunte' o 'riscritto'."""
    if vecchie and p.exists():
        n = len(vecchie)
        if [f["tid"] for f in fills[:n]] == [f["tid"] for f in vecchie]:
            if len(fills) == n:
                return "invariato"
            scrivi_atomico(p, p.read_bytes() + _csv_gz(fills[n:], intestazione=False))
            return "aggiunte"
    scrivi_atomico(p, _csv_gz(fills, intestazione=True))
    return "riscritto"


# ------------------------------------------------------------------ ricostruzione pura: esecuzioni → operazioni
def _nuova(coin: str, lato: int, t: int, visibile: bool, pos0: float = 0.0) -> dict:
    return {"coin": coin, "lato": lato, "t0": t, "t1": None, "visibile": visibile, "q0": abs(pos0), "pos": pos0,
            "in_q": 0.0, "in_n": 0.0, "out_q": 0.0, "out_n": 0.0, "pnl": 0.0, "fee": 0.0, "max_q": abs(pos0), "max_usd": 0.0,
            "n_fill": 0, "liq": False, "salti": 0, "fine_visibile": True, "gr": [], "costo1": None, "px0": None}


def _evento(op: dict, t: int, entra: bool, q: float, px: float, oid: int, segno: str) -> None:
    """Raggruppa le esecuzioni consecutive dello stesso ordine e dello stesso verso in un solo evento."""
    g = op["gr"][-1] if op["gr"] else None
    if g and g["oid"] == oid and g["entra"] == entra and oid:
        g["q"] += q
        g["n"] += q * px
        g["t1"] = t
        if segno in ("a", "c"):
            g["tipo"] = segno
        return
    op["gr"].append({"t": t, "t1": t, "entra": entra, "q": q, "n": q * px, "oid": oid, "tipo": segno})


def _applica(op: dict, f: dict, q: float, px: float, entra: bool, pnl: float, fee: float, dopo: float, segno: str) -> None:
    if entra:
        op["in_q"] += q
        op["in_n"] += q * px
    else:
        if op["costo1"] is None and q > 0:   # prezzo di carico al momento della prima riduzione (serve se l'inizio non si vede)
            op["costo1"] = (px - op["lato"] * pnl / q, op["in_q"], op["in_n"])
        op["out_q"] += q
        op["out_n"] += q * px
    op["pnl"] += pnl
    op["fee"] += fee
    op["pos"] = dopo
    op["max_q"] = max(op["max_q"], abs(dopo))
    op["max_usd"] = max(op["max_usd"], abs(dopo) * px)
    op["n_fill"] += 1
    if int(f.get("liq") or 0) == 1:
        op["liq"] = True
        op["liq_pnl"] = op.get("liq_pnl", 0.0) + pnl
    op["regolamento"] = op.get("regolamento") or f.get("dir") == "Settlement"
    _evento(op, f["time"], entra, q, px, int(f.get("oid") or 0), segno)


def ricostruisci(fills: list[dict]) -> list[dict]:
    """Esecuzioni normalizzate (solo perp) → operazioni, in ordine di apertura. Nessuna rete.

    Ogni operazione ha: id, moneta, dex, lato, stato, inizio_visibile, aperta_il, chiusa_il, durata_ore, n_esecuzioni,
    n_aggiunte, n_riduzioni, max_monete, max_usd, prezzo_ingresso, prezzo_uscita, realizzato, commissioni, funding (0 finché
    non si chiama attribuisci_funding), netto, netto_pct, residuo (monete ancora aperte, col segno), eventi."""
    per_coin: dict[str, list[dict]] = {}
    for f in ordina([f for f in fills if mercato(f["coin"]) == "perp"]):
        per_coin.setdefault(f["coin"], []).append(f)
    ops = []
    for coin, righe in per_coin.items():
        cur = None
        for f in righe:
            start, sz, px = _f(f["start"]), _f(f["sz"]), _f(f["px"])
            d = sz if f["side"] == "B" else -sz
            dopo = start + d
            if _zero(dopo, max(abs(start), sz)):
                dopo = 0.0
            pnl, fee = _f(f["pnl"]), (_f(f["fee"]) if f.get("feeToken", "USDC") == "USDC" else 0.0)
            if cur is not None and not _zero(start - cur["pos"], max(abs(start), abs(cur["pos"]))):
                # esecuzioni mancanti fra le due: la posizione dell'API non è quella attesa
                cur["salti"] += 1
                if _zero(start, cur["max_q"]) or (start > 0) != (cur["lato"] > 0):
                    cur["t1"], cur["fine_visibile"] = f["time"], False
                    ops.append(cur)
                    cur = None
                else:
                    cur["pos"] = start
                    cur["max_q"] = max(cur["max_q"], abs(start))
            if cur is None and not _zero(start, sz):
                cur = _nuova(coin, 1 if start > 0 else -1, f["time"], False, start)
                cur["max_usd"], cur["px0"] = abs(start) * px, px
            if cur is None:
                if sz <= 0:
                    continue
                cur = _nuova(coin, 1 if d > 0 else -1, f["time"], True)
                _applica(cur, f, sz, px, True, pnl, fee, dopo, "a")
            elif (d > 0) == (cur["lato"] > 0):
                _applica(cur, f, sz, px, True, pnl, fee, dopo, "+")
            elif dopo == 0.0 or (dopo > 0) == (cur["lato"] > 0):
                _applica(cur, f, sz, px, False, pnl, fee, dopo, "c" if dopo == 0.0 else "-")
            else:   # inversione: chiude tutta la posizione e ne apre una di segno opposto con il resto
                q_chiude, q_apre = abs(start), abs(dopo)
                _applica(cur, f, q_chiude, px, False, pnl, fee * q_chiude / sz, 0.0, "c")
                cur["t1"] = f["time"]
                ops.append(cur)
                cur = _nuova(coin, 1 if dopo > 0 else -1, f["time"], True)
                _applica(cur, f, q_apre, px, True, 0.0, fee * q_apre / sz, dopo, "a")
                continue
            if cur["pos"] == 0.0:
                cur["t1"] = f["time"]
                ops.append(cur)
                cur = None
        if cur is not None:
            ops.append(cur)
    return [_chiudi(o) for o in sorted(ops, key=lambda o: (o["t0"], o["coin"]))]


def _ingresso(o: dict, costo_stato: float | None = None) -> tuple[float | None, bool, float | None]:
    """Prezzo medio d'ingresso. Se l'inizio non si vede, il prezzo della parte già aperta si ricava dal prezzo di carico
    implicito nella prima riduzione (px ∓ closedPnl/quantità) o, per le aperte mai ridotte, da quello di clearinghouseState."""
    if o["visibile"]:
        return (o["in_n"] / o["in_q"] if o["in_q"] > 0 else None), False, None
    q0 = o["q0"]
    if o["costo1"] is not None:
        costo, in_q, in_n = o["costo1"]
    elif costo_stato:
        costo, in_q, in_n = costo_stato, o["in_q"], o["in_n"]
    else:
        return None, True, None
    if q0 <= 0:
        return None, True, None
    e0 = (costo * (q0 + in_q) - in_n) / q0   # prezzo di carico della parte già aperta
    return (e0 * q0 + o["in_n"]) / (q0 + o["in_q"]), True, e0


def _eventi(gr: list[dict], massimo: int = MAX_EVENTI) -> tuple[list[list], bool]:
    """Eventi compatti [secondi, tipo, quantità, prezzo medio]; oltre `massimo` si fondono eventi vicini dello stesso verso
    (finestre via via più larghe), lasciando separati l'apertura e la chiusura."""
    ev = [dict(g) for g in gr]
    fusi = False
    for finestra in (3600_000, 6 * 3600_000, DAY, 3 * DAY, 7 * DAY, 30 * DAY, 10 ** 15):
        if len(ev) <= massimo:
            break
        out = []
        for g in ev:
            p = out[-1] if out else None
            if p and p["entra"] == g["entra"] and p["tipo"] in "+-" and g["tipo"] in "+-" and g["t"] - p["t"] <= finestra:
                p["q"] += g["q"]
                p["n"] += g["n"]
                p["t1"] = g["t1"]
                fusi = True
            else:
                out.append(dict(g))
        ev = out
    return [[g["t"] // 1000, g["tipo"], _sig(g["q"]), _sig(g["n"] / g["q"] if g["q"] else 0)] for g in ev], fusi


def _chiudi(o: dict) -> dict:
    ingresso, stimato, e0 = _ingresso(o)
    if e0:   # inizio non visibile: l'esposizione di partenza si valuta al prezzo di carico ricavato
        o["max_usd"] = max(o["max_usd"], o["q0"] * e0)
    eventi, fusi = _eventi(o["gr"])
    aperta = o["t1"] is None
    op = {"id": f"{o['coin']}|{o['t0']}", "moneta": o["coin"], "dex": dex_di(o["coin"]), "lato": "long" if o["lato"] > 0 else "short",
          "stato": "aperta" if aperta else "chiusa", "inizio_visibile": o["visibile"],
          "aperta_il": _iso(o["t0"]), "chiusa_il": _iso(o["t1"]), "aperta_ms": o["t0"], "chiusa_ms": o["t1"],
          "durata_ore": None if aperta else round((o["t1"] - o["t0"]) / 3600_000, 2),
          "n_esecuzioni": o["n_fill"],
          "n_aggiunte": sum(1 for g in o["gr"] if g["tipo"] == "+"), "n_riduzioni": sum(1 for g in o["gr"] if g["tipo"] == "-"),
          "max_monete": _sig(o["max_q"], 8), "max_usd": round(o["max_usd"], 2),
          "prezzo_ingresso": _sig(ingresso, 7), "prezzo_uscita": _sig(o["out_n"] / o["out_q"], 7) if o["out_q"] > 0 else None,
          "realizzato": round(o["pnl"], 2), "commissioni": round(o["fee"], 2), "funding": 0.0,
          "residuo": _sig(o["pos"], 8) if aperta else 0.0, "eventi": eventi}
    if stimato:
        op["ingresso_stimato"] = True
    if fusi:
        op["eventi_fusi"] = True
    if o["liq"]:
        op["liquidazione"] = True
        if o.get("liq_pnl", 0.0) > 0:   # "liquidato" ma in guadagno: non è una liquidazione per margine insufficiente
            op["liquidazione_incerta"] = True
    forzata = "regolamento" if o.get("regolamento") else ("incerta" if o.get("liq_pnl", 0.0) > 0 else "liquidazione") if o["liq"] else None
    if forzata:
        # regolamento = contratto ritirato dal listino; liquidazione = liquidato questo wallet, in perdita; incerta = l'API
        # segna il wallet come liquidato ma le esecuzioni sono in guadagno (chiusura forzata di tipo non determinabile)
        op["chiusura_forzata"] = forzata
        if o["liq"]:
            op["risultato_esecuzioni_forzate"] = round(o.get("liq_pnl", 0.0), 2)
    if o.get("regolamento"):
        op["regolamento"] = True   # chiusa d'ufficio (contratto ritirato dal listino)
    if o["salti"]:
        op["salti"] = o["salti"]
    if not o["fine_visibile"]:
        op["fine_visibile"] = False
    op["_grezzo"] = {"q0": o["q0"], "in_q": o["in_q"], "in_n": o["in_n"], "costo1": o["costo1"], "visibile": o["visibile"],
                     "px0": o["px0"], "e0": e0, "segno": o["lato"]}
    return _netto(op)


def _netto(op: dict) -> dict:
    """Risultato netto = realizzato − commissioni + funding (+ non realizzato per le aperte, tenuto a parte)."""
    op["netto"] = round(op["realizzato"] - op["commissioni"] + op["funding"], 2)
    op["netto_pct"] = round(100 * op["netto"] / op["max_usd"], 2) if op["max_usd"] > 0 else None
    return op


def attribuisci_funding(ops: list[dict], voci: list[tuple], gia: dict[str, float] | None = None) -> float:
    """Somma a ogni operazione il funding della sua moneta nel periodo in cui era aperta.
    voci = [(ms, moneta, usdc, durata_ms)] con usdc negativo se pagato; durata 0 (o assente) per le voci orarie, un giorno
    per quelle che l'API ha già aggregato (una voce per moneta e per giorno, datata a inizio giorno): la voce va
    all'operazione della stessa moneta che copre la parte più lunga del suo intervallo. Il funding che precede la prima
    esecuzione di un'operazione con inizio non visibile va a quell'operazione. gia = funding già attribuito nei giri
    precedenti, per id. Ritorna il funding che non cade in nessuna operazione."""
    per_coin: dict[str, list[dict]] = {}
    for o in ops:
        o["funding"] = float((gia or {}).get(o["id"], 0.0))
        per_coin.setdefault(o["moneta"], []).append(o)
    fuori = 0.0
    for v in voci:
        t, coin, usdc, dur = v[0], v[1], v[2], (v[3] if len(v) > 3 else 0)
        scelta, meglio = None, -1.0
        for k, o in enumerate(per_coin.get(coin, [])):
            da = float("-inf") if (k == 0 and not o["inizio_visibile"]) else o["aperta_ms"]
            a = float("inf") if o["chiusa_ms"] is None else o["chiusa_ms"]
            comune = min(t + dur, a) - max(t, da)
            if comune >= 0 and comune > meglio:
                scelta, meglio = o, comune
        if scelta is None:
            fuori += usdc
        else:
            scelta["funding"] += usdc
    for o in ops:
        o["funding"] = round(o["funding"], 2)
        _netto(o)
    return round(fuori, 2)


def completa_aperte(ops: list[dict], posizioni: list[dict]) -> None:
    """Per le operazioni aperte: risultato non realizzato, prezzo di liquidazione e valore attuale da clearinghouseState;
    per quelle con inizio non visibile e mai ridotte, il prezzo d'ingresso si ricava dal prezzo di carico dello stato."""
    per = {p["moneta"]: p for p in posizioni}
    for o in ops:
        if o["stato"] != "aperta":
            continue
        p = per.get(o["moneta"])
        if not p:
            continue
        o["non_realizzato"], o["prezzo_liq"], o["valore_ora"] = p["non_realizzato"], p["prezzo_liq"], p["valore"]
        o["netto_con_aperto"] = round(o["netto"] + (p["non_realizzato"] or 0.0), 2)
        g = o.get("_grezzo") or {}
        if o["prezzo_ingresso"] is None and not g.get("visibile", True) and p.get("ingresso"):
            ing, _, e0 = _ingresso({"visibile": False, "q0": g["q0"], "in_q": g["in_q"], "in_n": g["in_n"], "costo1": None}, p["ingresso"])
            o["prezzo_ingresso"] = _sig(ing, 7)
            if e0:
                g["e0"] = e0
                o["max_usd"] = round(max(o["max_usd"], g["q0"] * e0), 2)
                _netto(o)


def aggiungi_senza_esecuzioni(ops: list[dict], posizioni: list[dict], monete_con_esecuzioni: set[str]) -> list[dict]:
    """Posizioni di clearinghouseState su monete che non hanno NESSUNA esecuzione disponibile: aperte prima della copertura
    e mai toccate dopo. Diventano operazioni aperte senza eventi (`senza_esecuzioni`), con ingresso e quantità dello stato."""
    out = list(ops)
    for p in posizioni:
        if p["moneta"] in monete_con_esecuzioni or not p["monete"]:
            continue
        q, ing = abs(p["monete"]), p.get("ingresso") or 0.0
        out.append(_netto({
            "id": f"{p['moneta']}|0", "moneta": p["moneta"], "dex": p["dex"], "lato": p["lato"], "stato": "aperta", "inizio_visibile": False,
            "senza_esecuzioni": True, "aperta_il": None, "chiusa_il": None, "aperta_ms": 0, "chiusa_ms": None, "durata_ore": None,
            "n_esecuzioni": 0, "n_aggiunte": 0, "n_riduzioni": 0, "max_monete": _sig(q, 8), "max_usd": round(q * ing, 2),
            "prezzo_ingresso": _sig(ing, 7) if ing else None, "prezzo_uscita": None, "realizzato": 0.0, "commissioni": 0.0, "funding": 0.0,
            "residuo": p["monete"], "eventi": []}))
    return out


def non_realizzato_iniziale(ops: list[dict]) -> tuple[float, int]:
    """Stima del risultato non realizzato che le operazioni con inizio non visibile avevano alla loro prima esecuzione
    disponibile: (prezzo della prima esecuzione − prezzo di carico ricavato) × quantità già aperta. Ritorna (stima, quante
    operazioni restano senza stima)."""
    tot, senza = 0.0, 0
    for o in ops:
        if o["inizio_visibile"]:
            continue
        g = o.get("_grezzo") or {}
        if g.get("e0") and g.get("px0"):
            tot += g["segno"] * (g["px0"] - g["e0"]) * g["q0"]
        else:
            senza += 1
    return round(tot, 2), senza


def marca_polvere(ops: list[dict], soglia: float = SOGLIA_POLVERE) -> int:
    """Segna `polvere: true` sulle operazioni con esposizione massima sotto la soglia (residui di pochi dollari, di solito
    lasciati da un'inversione): restano nell'elenco e nelle somme, ma percentuali e conteggi su di esse non hanno senso.
    Ritorna quante sono."""
    n = 0
    for o in ops:
        if o["max_usd"] < soglia:
            o["polvere"] = True
            n += 1
        else:
            o.pop("polvere", None)
    return n


def posizioni_finali(ops: list[dict]) -> dict[str, float]:
    """Posizione ricostruita per moneta (solo le operazioni ancora aperte), per la quadratura con clearinghouseState."""
    return {o["moneta"]: o["residuo"] for o in ops if o["stato"] == "aperta"}


def quadra_posizioni(ops: list[dict], posizioni: list[dict]) -> dict:
    """Confronto moneta per moneta fra posizione ricostruita e posizione di clearinghouseState."""
    ric = {o["moneta"]: o["residuo"] for o in ops if o["stato"] == "aperta" and not o.get("senza_esecuzioni")}
    stato = {p["moneta"]: p["monete"] for p in posizioni}
    senza = sorted(o["moneta"] for o in ops if o.get("senza_esecuzioni"))
    diff = []
    for c in sorted((set(ric) | set(stato)) - set(senza)):
        a, b = ric.get(c, 0.0), stato.get(c, 0.0)
        if abs(a - b) > 1e-6 * max(1.0, abs(a), abs(b)):
            diff.append({"moneta": c, "ricostruita": a, "stato": b})
    return {"monete_confrontate": len(set(ric) | set(stato)), "coincidono": len((set(ric) | set(stato)) - set(senza)) - len(diff),
            "differenze": diff, "senza_esecuzioni": senza, "ok": not diff}


def realizzato_giornaliero(fills: list[dict], funding_g: dict[str, float]) -> list[list]:
    """[giorno, risultato chiuso, commissioni, funding, esecuzioni] per giorno UTC (solo perp)."""
    g: dict[str, list[float]] = {}
    for f in fills:
        if mercato(f["coin"]) != "perp":
            continue
        r = g.setdefault(_giorno(f["time"]), [0.0, 0.0, 0.0, 0])
        r[0] += _f(f["pnl"])
        r[1] += _f(f["fee"]) if f.get("feeToken", "USDC") == "USDC" else 0.0
        r[3] += 1
    for d, v in funding_g.items():
        g.setdefault(d, [0.0, 0.0, 0.0, 0])[2] += v
    return [[d, round(v[0], 2), round(v[1], 2), round(v[2], 2), v[3]] for d, v in sorted(g.items())]


# ------------------------------------------------------------------ altre trasformazioni pure
def serie_giornaliera(port, precedente: list[list] | None = None) -> list[list]:
    """`portfolio` → [giorno, valore totale, risultato totale, valore perp, risultato perp], un punto per giorno UTC
    (l'ultimo del giorno). La storia dell'API è rada oltre il mese: i punti dei giri precedenti restano e la serie
    diventa giornaliera da quando si segue il wallet."""
    w = {k: v for k, v in (port or [])}
    righe: dict[str, list] = {r[0]: list(r) for r in (precedente or [])}

    def metti(finestre, i_val, i_pnl):
        per_ms: dict[int, list] = {}
        for nome in finestre:
            win = w.get(nome) or {}
            for t, v in win.get("accountValueHistory") or []:
                per_ms.setdefault(int(t), [None, None])[0] = _f(v)
            for t, v in win.get("pnlHistory") or []:
                per_ms.setdefault(int(t), [None, None])[1] = _f(v)
        for t in sorted(per_ms):
            av, pnl = per_ms[t]
            r = righe.setdefault(_giorno(t), [_giorno(t), None, None, None, None])
            if av is not None:
                r[i_val] = round(av, 2)
            if pnl is not None:
                r[i_pnl] = round(pnl, 2)

    # il risultato delle finestre brevi parte da zero a inizio finestra: si usa solo quello di allTime (cumulato)
    for nomi, i_val, i_pnl in ((("allTime",), 1, 2), (("perpAllTime",), 3, 4)):
        metti(nomi, i_val, i_pnl)
    for breve, lungo, i_val, i_pnl in (("month", "allTime", 1, 2), ("week", "allTime", 1, 2), ("day", "allTime", 1, 2),
                                       ("perpMonth", "perpAllTime", 3, 4), ("perpWeek", "perpAllTime", 3, 4), ("perpDay", "perpAllTime", 3, 4)):
        win, tot = w.get(breve) or {}, w.get(lungo) or {}
        pnl_b, pnl_t = win.get("pnlHistory") or [], tot.get("pnlHistory") or []
        base = (_f(pnl_t[-1][1]) - _f(pnl_b[-1][1])) if pnl_b and pnl_t else None   # cumulato a inizio finestra
        for (t, v) in win.get("accountValueHistory") or []:
            r = righe.setdefault(_giorno(int(t)), [_giorno(int(t)), None, None, None, None])
            r[i_val] = round(_f(v), 2)
        if base is not None:
            for (t, v) in pnl_b:
                r = righe.setdefault(_giorno(int(t)), [_giorno(int(t)), None, None, None, None])
                r[i_pnl] = round(base + _f(v), 2)
    return [righe[d] for d in sorted(righe)]


def flusso(e: dict, indirizzo: str) -> dict:
    """Voce di userNonFundingLedgerUpdates → {t, giorno, tipo, usd (col segno: + entra nel conto), classe, ...}.
    classe: 'esterno' (deposito, prelievo, trasferimento da/verso un altro indirizzo o verso HyperEVM), 'interno'
    (fra spot e perp o fra dex dello stesso conto), 'altro' (staking, genesi di token, premi).
    Per gli esterni anche `sottoclasse`: deposito, prelievo, ricevuto_da_indirizzo, inviato_a_indirizzo, inviato_hyperevm,
    ricevuto_hyperevm."""
    d = e.get("delta") or {}
    tipo, a = d.get("type", ""), indirizzo.lower()
    out = {"t": int(e["time"]), "giorno": _giorno(int(e["time"])), "tipo": tipo, "usd": 0.0, "classe": "altro"}
    if tipo == "deposit":
        out.update(usd=_f(d.get("usdc")), classe="esterno")
    elif tipo == "withdraw":
        out.update(usd=-(_f(d.get("usdc")) + _f(d.get("fee"))), classe="esterno")
    elif tipo == "accountClassTransfer":
        out.update(usd=_f(d.get("usdc")), classe="interno", verso="perp" if d.get("toPerp") else "spot")
    elif tipo in ("internalTransfer", "spotTransfer", "send", "subAccountTransfer"):
        val = _f(d.get("usdcValue", d.get("usdc")))
        da, verso = str(d.get("user", "")).lower(), str(d.get("destination", "")).lower()
        if d.get("token"):
            out.update(token=d["token"], quantita=_sig(_f(d.get("amount")), 10))
        if tipo == "subAccountTransfer":
            out.update(usd=val if d.get("isDeposit") is False else -val, classe="esterno", controparte="sub-account")
        elif da == a and verso == a:
            out.update(usd=val, classe="interno", verso=f"{d.get('sourceDex') or 'perp'}→{d.get('destinationDex') or 'perp'}")
        elif da == a:
            out.update(usd=-val, classe="esterno", controparte="HyperEVM" if verso == _EVM else verso)
        else:
            out.update(usd=val, classe="esterno", controparte="HyperEVM" if da == _EVM else da)
    elif tipo in ("vaultDeposit", "vaultCreate"):
        out.update(usd=-_f(d.get("usdc")), classe="interno", verso="vault")
    elif tipo == "vaultWithdraw":
        out.update(usd=_f(d.get("netWithdrawnUsd", d.get("usdc"))), classe="interno", verso="vault")
    else:
        if d.get("token"):
            out.update(token=d["token"], quantita=_sig(_f(d.get("amount")), 10))
        if d.get("usdc") is not None:
            out["usd"] = _f(d.get("usdc"))
    out["usd"] = round(out["usd"], 2)
    if out["classe"] == "esterno":
        evm = out.get("controparte") == "HyperEVM"
        if tipo in ("deposit", "withdraw"):
            out["sottoclasse"] = "deposito" if tipo == "deposit" else "prelievo"
        elif out["usd"] >= 0:
            out["sottoclasse"] = "ricevuto_hyperevm" if evm else "ricevuto_da_indirizzo"
        else:
            out["sottoclasse"] = "inviato_hyperevm" if evm else "inviato_a_indirizzo"
    return out


def riepilogo_flussi(flussi: list[dict]) -> dict:
    """Somme dei flussi esterni per sottoclasse: depositi e prelievi veri (ponte) separati da quanto è arrivato da altri
    indirizzi di Hyperliquid e da quanto è stato inviato verso HyperEVM o verso altri indirizzi."""
    def somma(sc):
        return round(sum(x["usd"] for x in flussi if x.get("sottoclasse") == sc), 2)
    return {"depositi_esterni": somma("deposito"), "ricevuti_da_indirizzi": somma("ricevuto_da_indirizzo"),
            "ricevuti_hyperevm": somma("ricevuto_hyperevm"), "prelievi_esterni": somma("prelievo"),
            "inviati_hyperevm": somma("inviato_hyperevm"), "inviati_a_indirizzi": somma("inviato_a_indirizzo")}


def ordine(o: dict) -> dict:
    """Voce di frontendOpenOrders → ordine in attesa: tipo 'limite', 'stop' o 'presa di profitto'."""
    testo = str(o.get("orderType") or "Limit")
    trigger = bool(o.get("isTrigger"))
    tipo = "limite"
    if trigger or "Stop" in testo or "Take" in testo:
        tipo = "presa di profitto" if "Take" in testo else "stop"
    px_lim, px_tr = _f(o.get("limitPx")), _f(o.get("triggerPx"))
    px = (px_tr or px_lim) if trigger else px_lim
    q, q0 = _f(o.get("sz")), _f(o.get("origSz") or o.get("sz"))
    out = {"moneta": o["coin"], "dex": dex_di(o["coin"]), "lato": "compra" if o.get("side") == "B" else "vende", "tipo": tipo,
           "prezzo": _sig(px, 8), "quantita": _sig(q or q0, 8), "valore": round((q or q0) * px, 2),
           "riduce_solo": bool(o.get("reduceOnly")), "inserito_il": _iso(int(o["timestamp"])) if o.get("timestamp") else None,
           "oid": o.get("oid")}
    if trigger:
        out["trigger"] = _sig(px_tr, 8)
        out["a_mercato"] = "Market" in testo
        if px_lim and "Market" not in testo:
            out["limite"] = _sig(px_lim, 8)
        if o.get("triggerCondition") and o["triggerCondition"] != "N/A":
            out["condizione"] = o["triggerCondition"]
    if o.get("isPositionTpsl"):
        out["su_tutta_la_posizione"] = True
    if q0 and q and abs(q0 - q) > 1e-12:
        out["quantita_iniziale"] = _sig(q0, 8)
    return out


def applica_prezzo(o: dict, prezzi: dict[str, float]) -> dict:
    """Aggiunge a un ordine il prezzo corrente della moneta e la distanza in % del prezzo dell'ordine da quello corrente
    (positiva = l'ordine sta sopra il prezzo)."""
    px = prezzi.get(o["moneta"])
    if px and o.get("prezzo"):
        o["prezzo_ora"] = px
        o["distanza_pct"] = round(100 * (o["prezzo"] / px - 1), 2)
    return o


AZIONI = ("apre_long", "aumenta_long", "riduce_long", "chiude_long", "chiude_long_apre_short",
          "apre_short", "aumenta_short", "riduce_short", "chiude_short", "chiude_short_apre_long", "nessun_effetto")


def _azione(prima: float, dopo: float) -> str:
    """Effetto di un ordine sulla posizione (in monete, + long / − short) che passa da `prima` a `dopo`."""
    eps = 1e-12
    if abs(dopo - prima) <= eps:
        return "nessun_effetto"
    if abs(prima) <= eps:
        return "apre_long" if dopo > 0 else "apre_short"
    lp = "long" if prima > 0 else "short"
    if prima * dopo > 0 and abs(dopo) > abs(prima):
        return "aumenta_" + lp
    if abs(dopo) <= eps:
        return "chiude_" + lp
    if prima * dopo > 0:
        return "riduce_" + lp
    return "chiude_long_apre_short" if lp == "long" else "chiude_short_apre_long"


def azioni_ordini(ordini: list[dict], posizioni: list[dict]) -> list[dict]:
    """Aggiunge a ogni ordine in attesa cosa farebbe alla posizione della stessa moneta se fosse eseguito:
    `azione` (una di AZIONI), `posizione_dopo` (monete, + long / − short), `quota_posizione_pct` (parte della posizione di quel
    momento che riduce o chiude) e, per gli stop e le prese di profitto che riducono, `ruolo` 'stop_loss' o 'take_profit'.
    Gli ordini si eseguono nell'ordine in cui il prezzo li incontra: per moneta e verso (sopra o sotto il prezzo di ora), acquisti e
    vendite insieme, si sommano dal più vicino al più lontano. Così tre vendite da 4 sopra il prezzo su un long da 10 sono
    «riduce» (40%), «riduce» (67% di quanto resta), «chiude e apre short»; e uno stop sotto il prezzo dopo un acquisto più vicino
    riduce la posizione già aumentata. Sopra e sotto si leggono ognuno dalla posizione di ora (il prezzo non va da tutte e due le
    parti insieme). `riduce_solo` (o stop/presa di profitto su tutta la posizione) non può invertire: al massimo chiude."""
    pos = {p["moneta"]: _f(p.get("monete")) for p in posizioni}
    gruppi: dict[tuple, list[dict]] = {}
    for o in ordini:
        d = o.get("distanza_pct")
        verso = "?" if d is None else ("sopra" if d >= 0 else "sotto")
        k = (o["moneta"], verso) if verso != "?" else (o["moneta"], "?", id(o))
        gruppi.setdefault(k, []).append(o)
    for k, L in gruppi.items():
        cur = pos.get(k[0], 0.0)
        for o in sorted(L, key=lambda o: abs(o.get("distanza_pct") or 0)):
            q = _f(o.get("quantita"))
            segno = 1 if o["lato"] == "compra" else -1
            solo = bool(o.get("riduce_solo") or o.get("su_tutta_la_posizione"))
            if solo:
                riducibile = abs(cur) if cur * segno < 0 else 0.0   # si riduce solo una posizione di verso opposto all'ordine
                q = riducibile if (o.get("su_tutta_la_posizione") or not q) else min(q, riducibile)
            dopo = cur + segno * q
            a = _azione(cur, dopo)
            o["azione"], o["posizione_dopo"] = a, _sig(dopo, 10)
            if a.startswith(("riduce", "chiude")):
                o["quota_posizione_pct"] = round(100 * min(abs(cur), q) / abs(cur), 1)
            if o.get("tipo") in ("stop", "presa di profitto") and a.startswith(("riduce", "chiude")) and not a.endswith(("apre_short", "apre_long")):
                o["ruolo"] = "stop_loss" if o["tipo"] == "stop" else "take_profit"
            cur = dopo
    return ordini


def posizione(p: dict) -> dict:
    """Voce `position` di clearinghouseState → posizione aperta."""
    szi = _f(p["szi"])
    lev = p.get("leverage") or {}
    return {"moneta": p["coin"], "dex": dex_di(p["coin"]), "lato": "long" if szi > 0 else "short", "monete": szi,
            "valore": round(abs(_f(p.get("positionValue"))), 2), "ingresso": _sig(_f(p.get("entryPx")), 8) if p.get("entryPx") else None,
            "prezzo_liq": _sig(_f(p["liquidationPx"]), 8) if p.get("liquidationPx") else None,
            "non_realizzato": round(_f(p.get("unrealizedPnl")), 2), "leva": lev.get("value"), "margine": lev.get("type"),
            "margine_usato": round(_f(p.get("marginUsed")), 2),
            "funding_da_apertura": round(-_f((p.get("cumFunding") or {}).get("sinceOpen")), 2)}


# ------------------------------------------------------------------ rete
def raccogli_fills(api: Api, a: str, da_ms: int = 0, max_pagine: int = MAX_PAGINE_FILL, log=lambda *_: None) -> tuple[list[dict], bool]:
    """userFillsByTime in avanti da `da_ms` (compreso), 2.000 esecuzioni per pagina; la pagina dopo riparte dall'ultimo
    istante letto e i doppioni si tolgono per `tid`. Ritorna (esecuzioni normalizzate, completo)."""
    out: dict[int, dict] = {}
    start = da_ms
    for n in range(max_pagine):
        righe = api.post({"type": "userFillsByTime", "user": a, "startTime": start}, 20) or []
        api.log.append((time.time(), len(righe) // 20))   # peso extra: 1 ogni 20 voci
        prima = len(out)
        for f in righe:
            out[int(f["tid"])] = normalizza(f, a)
        log(f"  esecuzioni: pagina {n + 1}, {len(righe)} voci, totale {len(out)}")
        if len(righe) < PAGINA_FILL:
            return list(out.values()), True
        ultimo = max(int(f["time"]) for f in righe)
        start = ultimo if (ultimo > start and len(out) > prima) else ultimo + 1
    return list(out.values()), False


def raccogli_funding(api: Api, a: str, da_ms: int, max_pagine: int = MAX_PAGINE_FUNDING,
                     log=lambda *_: None) -> tuple[list[tuple[int, str, float, int]], int, bool]:
    """userFunding in avanti da `da_ms` (compreso), 500 voci per pagina. Le voci recenti sono una per moneta e per ora; quelle
    vecchie l'API le dà già aggregate, una per moneta e per giorno (`nSamples` = ore comprese), datate a inizio giorno. Se le
    pagine non bastano si tiene il tratto letto, senza l'ultimo istante (forse parziale).
    Ritorna (voci (ms, moneta, usdc, durata_ms), letto fino a ms escluso, completo)."""
    visti, out, start = set(), [], da_ms
    for n in range(max_pagine):
        righe = api.post({"type": "userFunding", "user": a, "startTime": start}, 20) or []
        api.log.append((time.time(), len(righe) // 20))
        for e in righe:
            d = e.get("delta") or {}
            k = (int(e["time"]), d.get("coin"))
            if k not in visti:
                visti.add(k)
                out.append((int(e["time"]), str(d.get("coin")), _f(d.get("usdc")), DAY if d.get("nSamples") is not None else 0))
        if n % 20 == 19:
            log(f"  funding: pagina {n + 1}, {len(out)} voci, fino al {_giorno(out[-1][0]) if out else '-'}")
        if len(righe) < PAGINA_FUNDING:
            return out, (max(v[0] for v in out) + 1 if out else da_ms), True
        ultimo = max(int(e["time"]) for e in righe)
        start = ultimo if ultimo > start else ultimo + 1
    return [v for v in out if v[0] < start], start, False


def raccogli_stato(api: Api, a: str, dexes: list[str]) -> dict:
    """Stato attuale su tutti i dex: conto, posizioni, ordini in attesa, saldi spot, tipo di conto."""
    per_dex, pos, ordini = [], [], []
    for d in dexes:
        arg = {"dex": d} if d else {}
        cs = api.post({"type": "clearinghouseState", "user": a, **arg}, 2) or {}
        ms = cs.get("marginSummary") or {}
        if _f(ms.get("accountValue")) or cs.get("assetPositions"):
            per_dex.append({"dex": d, "valore": round(_f(ms.get("accountValue")), 2), "esposizione": round(_f(ms.get("totalNtlPos")), 2),
                            "margine_usato": round(_f(ms.get("totalMarginUsed")), 2), "prelevabile": round(_f(cs.get("withdrawable")), 2)})
        for ap in cs.get("assetPositions") or []:
            if _f(ap["position"]["szi"]):
                pos.append(posizione(ap["position"]))
        for o in api.post({"type": "frontendOpenOrders", "user": a, **arg}, 20) or []:
            ordini.append(ordine(o))
    spot = api.post({"type": "spotClearinghouseState", "user": a}, 2) or {}
    saldi = [{"token": b["coin"], "totale": _sig(_f(b["total"]), 10), "impegnato": _sig(_f(b.get("hold")), 10)}
             for b in spot.get("balances") or [] if _f(b.get("total")) > 1e-6]
    try:
        tipo_conto = api.post({"type": "userAbstraction", "user": a}, 2)
    except Exception:
        tipo_conto = None
    try:
        staking = _f((api.post({"type": "delegatorSummary", "user": a}, 2) or {}).get("delegated"))
    except Exception:
        staking = None
    visti, unici = set(), []
    for o in ordini:   # un ordine può comparire sotto più dex: si tiene una volta sola
        if o["oid"] not in visti:
            visti.add(o["oid"])
            unici.append(o)
    # prezzo corrente (medio fra denaro e lettera) delle monete in posizione o con ordini: allMids del dex giusto,
    # richiesta senza indirizzo
    monete, prezzi = {p["moneta"] for p in pos} | {o["moneta"] for o in unici}, {}
    for d in sorted({dex_di(c) for c in monete}):
        try:
            mids = api.post({"type": "allMids", **({"dex": d} if d else {})}, 2) or {}
        except Exception:
            mids = {}
        for c in monete:
            if dex_di(c) == d and _f(mids.get(c)) > 0:
                prezzi[c] = _sig(_f(mids[c]), 8)
    for o in unici:
        applica_prezzo(o, prezzi)
    azioni_ordini(unici, pos)
    return {"per_dex": per_dex, "posizioni": sorted(pos, key=lambda p: -p["valore"]),
            "ordini": sorted(unici, key=lambda o: (o["moneta"], -o["prezzo"])), "saldi_spot": saldi, "tipo_conto": tipo_conto,
            "staking_hype": staking, "prezzi": dict(sorted(prezzi.items()))}


# ------------------------------------------------------------------ documento
LIMITI = [
    "Le esecuzioni sono quelle servite dall'API pubblica: prima di `copertura_dal` non si vede nulla (né esecuzioni né operazioni chiuse).",
    "Le operazioni già aperte alla prima esecuzione disponibile hanno `inizio_visibile: false`: data di apertura, durata e dimensione massima valgono solo per il tratto visibile; il prezzo d'ingresso è ricavato (`ingresso_stimato`).",
    "Solo contratti perpetui (dex principale e altri dex, es. 'xyz:'): le compravendite spot non sono operazioni e stanno nel riepilogo `spot`.",
    "Il funding è attribuito all'operazione della stessa moneta aperta in quell'ora; per i mesi passati l'API lo dà già sommato per giorno e la voce va all'operazione che copre la parte più lunga del giorno (se in un giorno si chiude un'operazione e se ne apre un'altra sulla stessa moneta, la ripartizione fra le due è approssimata). Il resto finisce in `funding.non_attribuito`.",
    "Posizioni aperte prima di `copertura_dal` e mai toccate dopo: compaiono come operazioni aperte `senza_esecuzioni` (quantità e ingresso dallo stato del conto, data di apertura ignota).",
    "`chiusura_forzata`: 'regolamento' (contratto ritirato), 'liquidazione' (liquidato questo wallet, in perdita) o 'incerta' (l'API segna il wallet come liquidato ma le esecuzioni sono in guadagno: tipo di chiusura non determinabile; `liquidazione_incerta: true`).",
    "`polvere: true`: operazioni con esposizione massima sotto 100 $ (residui di inversioni); restano nelle somme, ma `netto_pct` su di esse non ha significato. `n_chiuse_senza_polvere` e `n_aperte_senza_polvere` le escludono.",
    "`flussi.depositi` e `flussi.prelievi` sommano tutti i flussi esterni; i depositi e i prelievi veri sono `depositi_esterni` e `prelievi_esterni`, separati da `ricevuti_da_indirizzi`, `inviati_hyperevm`, `inviati_a_indirizzi`.",
    "`liquidazione: true` solo se è stato liquidato questo wallet; le esecuzioni in cui ha fatto da controparte a liquidazioni altrui hanno liq=2 nel file delle esecuzioni e non segnano l'operazione.",
    "`realizzato` è il closedPnl dell'API, al lordo delle commissioni; `netto` = realizzato − commissioni + funding (per le aperte il non realizzato è a parte).",
    "`netto_pct` è sul valore massimo dell'esposizione dell'operazione (prezzo dell'esecuzione × posizione), non sul margine né sul conto.",
    "Trasferimenti: si vedono depositi, prelievi e invii da/verso altri indirizzi; quello che accade fuori da Hyperliquid (HyperEVM, altri conti dello stesso proprietario, sub-account e vault altrui) non si vede.",
    "La storia del conto (`portfolio`) è rada oltre l'ultimo mese (un punto ogni alcuni giorni): la serie diventa giornaliera da quando il wallet è seguito.",
    "Eventi: le esecuzioni dello stesso ordine sono un solo evento; oltre 24 eventi quelli vicini dello stesso verso sono fusi (`eventi_fusi`).",
]


def _carica(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _pulisci(op: dict) -> dict:
    return {k: v for k, v in op.items() if k not in ("_grezzo", "aperta_ms", "chiusa_ms")}


def _metrica(nome: str, fn, log=print):
    """Una metrica che fallisce non ferma il giro: la chiave vale null e il motivo va nel log."""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        log(f"metrica {nome} non calcolata: {type(e).__name__}: {e}")
        return None


def componi(indirizzo: str, voce: dict, fills: list[dict], stato: dict, flussi_api: list[dict], port, funding: dict,
            nuove_funding: list[tuple], prec: dict, ora_ms: int, fills_completo: bool = True, contesto: dict | None = None,
            log=print) -> dict:
    """Mette insieme il documento (funzione pura: tutto quello che serve arriva già raccolto). contesto = lati e storico di
    W3.2 (seguiti_metriche.carica_contesto); senza, le parti di `w32` che ne dipendono restano null."""
    perp = [f for f in fills if mercato(f["coin"]) == "perp"]
    spot = [f for f in fills if mercato(f["coin"]) == "spot"]
    ops = aggiungi_senza_esecuzioni(ricostruisci(perp), stato["posizioni"], {f["coin"] for f in perp})
    gia = {o["id"]: o.get("funding", 0.0) for o in (prec.get("operazioni") or {}).get("chiuse", []) + (prec.get("operazioni") or {}).get("aperte", [])} \
        if funding.get("incrementale") else {}
    fuori = attribuisci_funding(ops, nuove_funding, gia)
    completa_aperte(ops, stato["posizioni"])
    marca_polvere(ops)
    quad = quadra_posizioni(ops, stato["posizioni"])

    fund_g = dict(funding.get("giornaliero_prec") or {})
    for v in nuove_funding:
        fund_g[_giorno(v[0])] = fund_g.get(_giorno(v[0]), 0.0) + v[2]
    fund_g = {d: round(v, 2) for d, v in sorted(fund_g.items())}
    fund_tot = round(sum(fund_g.values()), 2)
    fuori_tot = round(float(funding.get("non_attribuito_prec") or 0.0) + fuori, 2)

    somma_fill, somma_ops = sum(_f(f["pnl"]) for f in perp), sum(o["realizzato"] for o in ops)
    fee_fill, fee_ops = sum(_f(f["fee"]) for f in perp if f.get("feeToken", "USDC") == "USDC"), sum(o["commissioni"] for o in ops)
    fund_ops = round(sum(o["funding"] for o in ops), 2)
    non_real = round(sum(p["non_realizzato"] for p in stato["posizioni"]), 2)
    serie = serie_giornaliera(port, (prec.get("serie") or {}).get("conto"))
    w = {k: v for k, v in (port or [])}

    def ultimo(nome, campo):
        h = (w.get(nome) or {}).get(campo) or []
        return _f(h[-1][1]) if h else None

    def a_inizio(nome):   # risultato cumulato della storia del conto alla prima esecuzione (interpolato fra i punti dell'API)
        if not perp:
            return None
        t0 = perp[0]["time"]
        pts = [(int(t), _f(v)) for t, v in (w.get(nome) or {}).get("pnlHistory") or []]
        prima, dopo = [p for p in pts if p[0] <= t0], [p for p in pts if p[0] > t0]
        if not prima or not dopo:
            return None
        (ta, va), (tb, vb) = prima[-1], dopo[0]
        return va + (vb - va) * (t0 - ta) / (tb - ta)

    pnl_perp_ora, base_perp = ultimo("perpAllTime", "pnlHistory"), a_inizio("perpAllTime")
    u_inizio, u_senza = non_realizzato_iniziale(ops)
    ricostruito = round(somma_fill - fee_fill + fund_tot, 2)
    conto_perp = round(pnl_perp_ora - base_perp, 2) if pnl_perp_ora is not None and base_perp is not None else None
    valore_perp = round(sum(d["valore"] for d in stato["per_dex"]), 2)
    espo = round(sum(p["valore"] for p in stato["posizioni"]), 2)
    usdc_spot = next((s["totale"] for s in stato["saldi_spot"] if s["token"] == "USDC"), 0.0)
    valore_tot = ultimo("allTime", "accountValueHistory")
    unificato = stato.get("tipo_conto") in ("unifiedAccount", "portfolioMargin")
    base_leva = valore_tot if (unificato and valore_tot) else valore_perp
    flussi = [flusso(e, indirizzo) for e in flussi_api]
    est = [x for x in flussi if x["classe"] == "esterno"]

    chiuse = [_pulisci(o) for o in ops if o["stato"] == "chiusa"]
    aperte = [_pulisci(o) for o in ops if o["stato"] == "aperta"]
    volumi: dict[str, float] = {}
    for f in perp:
        volumi[f["coin"]] = volumi.get(f["coin"], 0.0) + _f(f["px"]) * _f(f["sz"])
    oggi = _giorno(ora_ms)
    metriche = {
        "rendimento": _metrica("rendimento", lambda: M.rendimento_con_seguito(serie, voce.get("aggiunto")), log),
        "qualita": _metrica("qualita", lambda: M.qualita(chiuse, aperte, ora_ms, volumi), log),
        "scenario_ordini": _metrica("scenario_ordini", lambda: M.scenario_ordini(stato["ordini"], stato["posizioni"], stato.get("prezzi") or {}, base_leva), log),
        "w32": _metrica("w32", lambda: M.w32(stato["posizioni"], chiuse + aperte, contesto, oggi, _iso(perp[0]["time"]) if perp else None), log),
    }
    return {
        "versione": VERSIONE, "indirizzo": indirizzo, "nome": voce.get("nome"), "origine": voce.get("origine"),
        "aggiornato_il": _iso(ora_ms), "aggiornato_ms": ora_ms,
        "copertura_dal": _iso(fills[0]["time"]) if fills else None, "copertura_al": _iso(fills[-1]["time"]) if fills else None,
        "n_esecuzioni": len(perp), "n_esecuzioni_spot": len(spot), "esecuzioni_complete": fills_completo,
        "conto": {"valore_totale": _r(valore_tot), "valore_perp": valore_perp, "usdc_spot": _r(usdc_spot), "tipo_conto": stato.get("tipo_conto"),
                  "esposizione": espo, "leva_effettiva": round(espo / base_leva, 3) if base_leva else None,
                  "leva_su_valore_perp": round(espo / valore_perp, 3) if valore_perp else None,
                  "margine_usato": round(sum(d["margine_usato"] for d in stato["per_dex"]), 2),
                  "prelevabile": round(sum(d["prelevabile"] for d in stato["per_dex"]), 2),
                  "non_realizzato": non_real, "per_dex": stato["per_dex"], "saldi_spot": stato["saldi_spot"],
                  "staking_hype": _r(stato.get("staking_hype"), 4),
                  "nota": ("Conto unificato: la garanzia dei perp è il saldo USDC spot, la cui parte `impegnato` è la quota assegnata ai dex perp "
                           "(`valore_perp`): le due cifre non si sommano. `valore_totale` (ultimo punto di portfolio, comprende spot e staking) "
                           "è la base di `leva_effettiva`." if unificato else
                           "`valore_perp` è la somma dei dex perp; `valore_totale` (da portfolio) comprende lo spot.")},
        "posizioni": stato["posizioni"],
        "ordini": stato["ordini"],
        "prezzi": stato.get("prezzi") or {},
        "operazioni": {"legenda_eventi": {"formato": ["secondi_unix", "tipo", "quantita", "prezzo_medio"], "tipi": TIPI},
                       "n_chiuse": len(chiuse), "n_aperte": len(aperte),
                       "soglia_polvere_usd": SOGLIA_POLVERE, "n_polvere": sum(1 for o in ops if o.get("polvere")),
                       "n_chiuse_senza_polvere": sum(1 for o in chiuse if not o.get("polvere")),
                       "n_aperte_senza_polvere": sum(1 for o in aperte if not o.get("polvere")),
                       "aperte": aperte, "chiuse": chiuse},
        "flussi": {"depositi": round(sum(x["usd"] for x in est if x["usd"] > 0), 2), "prelievi": round(sum(x["usd"] for x in est if x["usd"] < 0), 2),
                   "netto_esterno": round(sum(x["usd"] for x in est), 2), **riepilogo_flussi(flussi), "voci": flussi},
        "serie": {"colonne_conto": ["giorno", "valore_totale", "risultato_totale", "valore_perp", "risultato_perp"], "conto": serie,
                  "colonne_realizzato": ["giorno", "risultato_chiuso", "commissioni", "funding", "esecuzioni"],
                  "realizzato": realizzato_giornaliero(perp, fund_g)},
        "funding": {"dal": funding.get("dal"), "fino_a_ms": funding.get("fino_a_ms"), "completo": funding.get("completo"),
                    "totale": fund_tot, "attribuito": fund_ops, "non_attribuito": fuori_tot, "giornaliero": fund_g},
        "spot": {"n_esecuzioni": len(spot), "volume": round(sum(_f(f["px"]) * _f(f["sz"]) for f in spot), 2),
                 "risultato_chiuso": round(sum(_f(f["pnl"]) for f in spot), 2), "monete": sorted({f["coin"] for f in spot})},
        "quadratura": {
            "posizioni": quad,
            "realizzato": {"somma_esecuzioni": round(somma_fill, 2), "somma_operazioni": round(somma_ops, 2), "scarto": round(somma_ops - somma_fill, 2)},
            "commissioni": {"somma_esecuzioni": round(fee_fill, 2), "somma_operazioni": round(fee_ops, 2), "scarto": round(fee_ops - fee_fill, 2)},
            "funding": {"totale": fund_tot, "nelle_operazioni": fund_ops, "non_attribuito": fuori_tot, "scarto": round(fund_ops + fuori_tot - fund_tot, 2)},
            "storia_conto": {"ricostruito_netto": ricostruito, "non_realizzato_ora": non_real,
                             "ricostruito_con_aperto": round(ricostruito + non_real, 2),
                             "portfolio_perp_dal_periodo": conto_perp, "portfolio_perp_inizio_stimato": _r(base_perp),
                             "portfolio_perp_totale": _r(pnl_perp_ora), "portfolio_totale": _r(ultimo("allTime", "pnlHistory")),
                             "scarto": round(ricostruito + non_real - conto_perp, 2) if conto_perp is not None else None,
                             "non_realizzato_inizio_stimato": u_inizio, "operazioni_senza_stima_iniziale": u_senza,
                             "scarto_residuo": round(ricostruito + non_real - u_inizio - conto_perp, 2) if conto_perp is not None else None,
                             "volume_esecuzioni": round(sum(_f(f["px"]) * _f(f["sz"]) for f in perp), 2),
                             "volume_portfolio_perp": _r(_f((w.get("perpAllTime") or {}).get("vlm"))) if w.get("perpAllTime") else None},
            "salti": sum(o.get("salti", 0) for o in ops)},
        **metriche,
        "limiti": LIMITI,
    }


def aggiorna_uno(api: Api, voce: dict, dexes: list[str], data_dir: Path = DIR, ora_ms: int | None = None, log=print,
                 contesto: dict | None = None) -> dict:
    a = voce["indirizzo"].lower()
    ora_ms = ora_ms or int(time.time() * 1000)
    p_json, p_fills = data_dir / f"{a}.json", data_dir / f"{a}_fills.csv.gz"
    prec = _carica(p_json, {})
    vecchie = leggi_fills(p_fills)
    # esecuzioni: si riparte dall'ultima salvata (compresa: stesso millisecondo), i doppioni cadono per tid
    nuove, completo = raccogli_fills(api, a, vecchie[-1]["time"] if vecchie else 0, log=log)
    fills = unisci(vecchie, nuove)
    perp = [f for f in fills if mercato(f["coin"]) == "perp"]
    # funding: dal primo giorno coperto; nei giri successivi solo le voci nuove (il resto è già nelle operazioni salvate)
    pf = prec.get("funding") or {}
    incrementale = bool(vecchie and pf.get("fino_a_ms") and prec.get("copertura_dal") == (_iso(fills[0]["time"]) if fills else None)
                        and prec.get("versione") == VERSIONE)
    da = pf["fino_a_ms"] if incrementale else (perp[0]["time"] if perp else ora_ms)
    voci, fino_a, f_completo = raccogli_funding(api, a, da, log=log)
    funding = {"incrementale": incrementale, "dal": pf.get("dal") if incrementale else _iso(da), "fino_a_ms": fino_a, "completo": f_completo,
               "giornaliero_prec": pf.get("giornaliero") if incrementale else {}, "non_attribuito_prec": pf.get("non_attribuito") if incrementale else 0.0}
    stato = raccogli_stato(api, a, dexes)
    flussi = api.post({"type": "userNonFundingLedgerUpdates", "user": a, "startTime": 0}, 20) or []
    port = api.post({"type": "portfolio", "user": a}, 20)
    doc = componi(a, voce, fills, stato, flussi, port, funding, voci, prec, ora_ms, completo, contesto=contesto, log=log)
    data_dir.mkdir(parents=True, exist_ok=True)
    scrivi_fills(p_fills, fills, vecchie)
    scrivi_atomico(p_json, (json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
    q = doc["quadratura"]
    log(f"{voce.get('nome') or a}: {len(fills)} esecuzioni (+{len(fills) - len(vecchie)}), {doc['operazioni']['n_chiuse']} operazioni chiuse, "
        f"{doc['operazioni']['n_aperte']} aperte, posizioni {'ok' if q['posizioni']['ok'] else 'DIVERSE'}, {api.calls} richieste")
    return doc


def riepilogo(doc: dict) -> dict:
    """Riepilogo compatto di un wallet per l'elenco (interfaccia con più wallet): circa 1 KB."""
    c, sc = doc.get("conto") or {}, (doc.get("quadratura") or {}).get("storia_conto") or {}
    ops = doc.get("operazioni") or {}
    punti = [[r[0], r[1]] for r in (doc.get("serie") or {}).get("conto") or [] if r[1] is not None][-PUNTI_MINIATURA:]
    rend, q = doc.get("rendimento") or {}, doc.get("qualita") or {}
    return {"aggiornato_il": doc.get("aggiornato_il"), "copertura_dal": doc.get("copertura_dal"),
            "valore_conto": c.get("valore_totale"), "valore_perp": c.get("valore_perp"), "esposizione": c.get("esposizione"),
            "leva_effettiva": c.get("leva_effettiva"),
            "risultato_visibile": sc.get("ricostruito_con_aperto"), "realizzato_netto": sc.get("ricostruito_netto"),
            "non_realizzato": c.get("non_realizzato"),
            "n_posizioni": len(doc.get("posizioni") or []), "n_ordini": len(doc.get("ordini") or []),
            "n_operazioni_chiuse": ops.get("n_chiuse_senza_polvere"), "n_operazioni_aperte": ops.get("n_aperte_senza_polvere"),
            "quadratura_ok": bool(((doc.get("quadratura") or {}).get("posizioni") or {}).get("ok")),
            "twr": rend.get("twr"), "annuo": rend.get("annuo"), "dd_max": rend.get("dd_max"),
            "twr_dal_seguito": (rend.get("dal_seguito") or {}).get("twr"), "vinte_corretta": q.get("vinte_corretta"),
            "w32": {k: (v or {}).get("etichetta") for k, v in (doc.get("w32") or {}).items()} or None,
            "serie_valore": punti}


def aggiorna_elenco(esiti: dict, data_dir: Path = DIR) -> bool:
    """Scrive in elenco.json il `riepilogo` dei wallet aggiornati in questo giro; le altre chiavi e le altre voci restano
    come sono. I wallet andati in errore tengono il riepilogo precedente. Ritorna True se il file è stato riscritto."""
    p = data_dir / ELENCO
    elenco = _carica(p, None)
    if not isinstance(elenco, list):
        return False
    cambiato = False
    for v in elenco:
        doc = esiti.get(str(v.get("indirizzo", "")).lower()) if isinstance(v, dict) else None
        if doc and "errore" not in doc:
            v["riepilogo"] = riepilogo(doc)
            cambiato = True
    if cambiato:
        righe = ",\n".join("  " + json.dumps(v, ensure_ascii=False, separators=(", ", ": ")) for v in elenco)
        scrivi_atomico(p, ("[\n" + righe + "\n]\n").encode("utf-8"))
    return cambiato


def seguito(voce: dict) -> bool:
    """False per una voce con "seguito": false in elenco.json (22/12/2026: solo Wallet 3 è seguito): i dati si raccolgono ancora,
    ma niente avvisi Telegram, proposte e Notizie."""
    return (voce or {}).get("seguito") is not False


def leggi_elenco(data_dir: Path = DIR) -> list[dict]:
    return [v for v in _carica(data_dir / ELENCO, []) if isinstance(v, dict) and _ADDR.match(str(v.get("indirizzo", "")).lower())]


def aggiorna(indirizzi: list | None = None, data_dir: Path = DIR, api: Api | None = None, ora_ms: int | None = None, log=print) -> dict:
    """Aggiorna i file dati dei wallet seguiti (pensata per girare ogni ora). indirizzi = elenco di indirizzi o di voci
    {"indirizzo", "nome", ...}; se manca si legge data/seguiti/elenco.json. Un errore su un wallet non ferma gli altri.
    Ritorna {indirizzo: documento | {"errore": testo}}."""
    voci = leggi_elenco(data_dir) if indirizzi is None else [v if isinstance(v, dict) else {"indirizzo": v} for v in indirizzi]
    api = api or Api()
    dexes = [""] + [d["name"] for d in (api.post({"type": "perpDexs"}, 20) or []) if d] if voci else []
    out = {}
    # W3.2 (stato e storico) e chiusure di BTC dai file di data/ accanto a data/seguiti/: una volta per giro, mai un'eccezione
    contesto = _metrica("contesto W3.2", lambda: M.carica_contesto(data_dir.parent, log), log) if voci else None
    for v in voci:
        a = str(v.get("indirizzo", "")).lower()
        if not _ADDR.match(a):
            out[a] = {"errore": "indirizzo non valido"}
            continue
        try:
            out[a] = aggiorna_uno(api, {**v, "indirizzo": a}, dexes, data_dir, ora_ms, log, contesto)
        except Exception as e:   # rete o risposta inattesa: i file del giro precedente restano com'erano
            log(f"{a}: errore {type(e).__name__}: {e}")
            out[a] = {"errore": f"{type(e).__name__}: {e}"}
    aggiorna_elenco(out, data_dir)
    if voci:
        scrivi_confronto(out, data_dir, contesto, ora_ms, log)
    return out


def scrivi_confronto(esiti: dict, data_dir: Path, contesto: dict | None, ora_ms: int | None = None, log=print) -> dict | None:
    """data/seguiti/confronto.json: metriche principali dei wallet seguiti e correlazione dei rendimenti settimanali. I wallet
    andati in errore in questo giro entrano con il documento del giro precedente (se c'è). Un errore qui non ferma nulla."""
    try:
        docs = []
        for a, d in esiti.items():
            if "errore" in d:
                d = _carica(data_dir / f"{a}.json", None)
            if isinstance(d, dict) and d.get("indirizzo"):
                docs.append(d)
        conf = M.confronto(docs, (contesto or {}).get("btc_chiusure"), _iso(ora_ms or int(time.time() * 1000)))
        scrivi_atomico(data_dir / CONFRONTO, (json.dumps(conf, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
        return conf
    except Exception as e:  # noqa: BLE001
        log(f"confronto non scritto: {type(e).__name__}: {e}")
        return None


CSV_OPERAZIONI = ["id", "moneta", "dex", "lato", "stato", "inizio_visibile", "aperta_il", "chiusa_il", "durata_ore", "n_esecuzioni",
                  "n_aggiunte", "n_riduzioni", "max_monete", "max_usd", "prezzo_ingresso", "prezzo_uscita", "realizzato", "commissioni",
                  "funding", "netto", "netto_pct", "non_realizzato", "prezzo_liq", "residuo",
                  "regolamento", "liquidazione", "liquidazione_incerta", "chiusura_forzata", "polvere", "senza_esecuzioni", "ingresso_stimato"]


def scrivi_csv_operazioni(doc: dict, p: Path) -> int:
    """Tabella delle operazioni (chiuse e aperte) in CSV, per l'analisi."""
    ops = sorted(doc["operazioni"]["chiuse"] + doc["operazioni"]["aperte"], key=lambda o: o["aperta_il"] or "")
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_OPERAZIONI, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(ops)
    return len(ops)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out = aggiorna()
    if "--csv" in argv and len(out) == 1:
        doc = next(iter(out.values()))
        if "errore" not in doc:
            print(f"{scrivi_csv_operazioni(doc, Path(argv[argv.index('--csv') + 1]))} operazioni in {argv[argv.index('--csv') + 1]}")
    return 1 if any("errore" in d for d in out.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
