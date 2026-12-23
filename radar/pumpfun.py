"""Trader di pump.fun mostrati in CopyTrading (23/12/2026, utente: «Ok pubblica nei wallet da seguire», Devetronix).

Legge solo le operazioni pubbliche del profilo (frontend-api-v3.pump.fun/user-trades, nessuna chiave, nessun ordine) e solo quelle nuove:
il conto già fatto sta in data/seguiti/<indirizzo>_stato.json (monete aperte, ultima operazione vista), il documento per la pagina in
data/seguiti/<indirizzo>.json. L'elenco è data/seguiti/pump.json, separato da elenco.json: avvisi, copia e Notizie di Hyperliquid non lo
leggono. Se una lettura fallisce i file restano quelli del giro prima.

Conto: costo medio per moneta; un'operazione va dal primo acquisto a quando resta meno di 0,50 $. Costi stimati: 1,43% degli acquisti e
1,21% delle vendite (260 transazioni lette dalla blockchain il 23/12/2026). Un «acquisto» a valore zero è l'incasso di una vendita pagato in un'altra
moneta: costa quanto vale alla prima vendita. Le vendite senza acquisto visibile stanno a parte, fuori dal guadagno."""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "data" / "seguiti"
ELENCO = "pump.json"
API = "https://frontend-api-v3.pump.fun/user-trades/"
UA = {"User-Agent": "RadarSignal/1.0", "Accept": "application/json"}   # identità onesta, come il resto del progetto
C_ACQ, C_VEN = .0143, .0121
RESIDUO = .5             # $: sotto, l'operazione è chiusa
ABBANDONO = 7 * 86400    # s: moneta ferma da tanto, contata come persa
MAX_PAGINE = 100
ATTESA = 60              # s: le operazioni appena fatte si leggono al giro dopo (l'elenco può ancora riordinarsi)
N_ULTIME, N_GRANDI, N_MIGLIORI = 60, 40, 20
FASCE = (("perdita", lambda r: r <= 0), ("sotto_doppio", lambda r: r < 1), ("doppio", lambda r: True))
DURATE = ((3.5, "3m"), (15, "15m"), (60, "1h"), (float("inf"), "oltre"))


def _t(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def vuoto() -> dict:
    return {"ultimo": None, "dal": None, "n": 0, "aperture": 0, "aperte": {}, "giorni": {}, "fasce": {k: [0, 0.0] for k, _ in FASCE},
            "durate": {k: [0, 0.0] for _, k in DURATE}, "ultime": [], "grandi": [], "migliori": [], "senza": 0.0}


def _chiudi(st: dict, mint: str, p: dict, t: float) -> None:
    del st["aperte"][mint]
    u, m = p["inc"] - p["sp"], (t - p["t0"]) / 60
    r, vera = (p["inc"] / p["sp"] - 1 if p["sp"] > 0 else 1.0), p["sp"] >= 1      # sotto 1 $ contano i dollari, non il numero
    f = st["fasce"][next(k for k, ok in FASCE if ok(r))]
    d = st["durate"][next(k for lim, k in DURATE if m <= lim)]
    for x in (f, d):
        x[0] += vera
        x[1] += u
    if not vera:
        return
    g = st["giorni"].setdefault(_iso(t)[:10], [0, 0, 0.0, 0.0])
    g[1] += 1
    riga = {"m": mint, "s": p.get("s"), "da": int(p["t0"]), "a": int(t), "sp": round(p["sp"], 2), "inc": round(p["inc"], 2), "u": round(u, 2)}
    st["ultime"] = (st["ultime"] + [riga])[-N_ULTIME:]
    if r >= 1:
        st["grandi"] = (st["grandi"] + [riga])[-N_GRANDI:]
    st["migliori"] = sorted(st["migliori"] + [riga], key=lambda x: -x["u"])[:N_MIGLIORI]


def applica(st: dict, ops: list[dict], nomi: dict | None = None) -> dict:
    """Aggiunge le operazioni (già in ordine di tempo, tutte successive a st["ultimo"]) al conto. Modifica e ritorna st."""
    nomi = nomi or {}
    vendite = {o["tx"]: o["amountUsd"] for o in ops if not o["isBuy"] and o["amountUsd"] > 0}
    for o in ops:
        t, m, q, v = _t(o["timestamp"]), o["mint"], float(o["baseAmount"]), float(o["amountUsd"])
        st["dal"] = st["dal"] or _iso(t)
        st["n"] += 1
        g = st["giorni"].setdefault(_iso(t)[:10], [0, 0, 0.0, 0.0])
        g[0] += 1
        p = st["aperte"].get(m)
        if o["isBuy"]:
            if p is None:
                p = st["aperte"][m] = {"t0": t, "q": 0.0, "qz": 0.0, "c": 0.0, "sp": 0.0, "inc": 0.0}
                st["aperture"] += 1
            if v > 0:
                p["c"] += v
                p["sp"] += v * (1 + C_ACQ)
            elif o["tx"] in vendite:
                p["qz"] += q
            p["q"] += q
            p["t"] = t
        elif p is None or p["q"] <= 0:
            st["senza"] += v
        else:
            px = float(o.get("priceUsd") or 0)
            if p["qz"] and px:
                z = p["qz"] * px
                p["c"], p["sp"], p["qz"] = p["c"] + z, p["sp"] + z, 0.0
            parte = min(q, p["q"])
            av, c = (v * parte / q if q else 0.0), p["c"] * parte / p["q"]
            st["senza"] += v - av
            g[2] += av - c
            g[3] += av * (1 - C_VEN) - c * (1 + C_ACQ)
            p["inc"] += av * (1 - C_VEN)
            p["c"] -= c
            p["q"] -= parte
            p["t"] = t
            if nomi.get(m):
                p["s"] = nomi[m]
            if p["q"] * px < RESIDUO:
                _chiudi(st, m, p, t)
        if m in st["aperte"] and nomi.get(m):
            st["aperte"][m]["s"] = nomi[m]
        st["ultimo"] = [o["timestamp"], o["slotIndexId"]]
    return st


def abbandonate(st: dict, ora: float) -> None:
    for m, p in list(st["aperte"].items()):
        if ora - p["t"] > ABBANDONO:
            g = st["giorni"].setdefault(_iso(p["t"])[:10], [0, 0, 0.0, 0.0])
            g[2] -= p["c"]
            g[3] -= p["c"] * (1 + C_ACQ)
            _chiudi(st, m, p, p["t"])


def documento(st: dict, voce: dict, ora: float) -> dict:
    ap = sorted(({"m": m, "s": p.get("s"), "da": int(p["t0"]), "sp": round(p["sp"], 2), "inc": round(p["inc"], 2)} for m, p in st["aperte"].items() if p["sp"] >= 1),
                key=lambda x: -x["da"])
    tondo = lambda d: {k: [v[0], round(v[1], 2)] for k, v in d.items()}
    return {"tipo": "pump", "indirizzo": voce["indirizzo"], "nome": voce.get("nome"), "aggiornato_il": _iso(ora), "dal": st["dal"],
            "ultima": st["ultimo"][0] if st["ultimo"] else None, "n_operazioni": st["n"], "n_aperture": st["aperture"],
            "giorni": [[k, *(v if isinstance(v, int) else round(v, 2) for v in st["giorni"][k])] for k in sorted(st["giorni"])],
            "fasce": tondo(st["fasce"]), "durate": tondo(st["durate"]), "ultime": st["ultime"][::-1], "grandi": st["grandi"][::-1],
            "migliori": st["migliori"], "aperte": ap[:20], "n_aperte": len(ap), "vendite_senza_acquisto": round(st["senza"], 2),
            "costi_stimati": {"acquisti": C_ACQ, "vendite": C_VEN}}


def scarica(utente: str, cursore: str | None = None) -> dict:
    u = f"{API}{urllib.parse.quote(utente)}?limit=200" + (f"&cursor={urllib.parse.quote(cursore, safe='')}" if cursore else "")
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if k == 2 or getattr(e, "code", None) in (401, 403):   # rifiuto del sito: non si insiste
                raise
            time.sleep(2 * (k + 1))
    raise RuntimeError("non raggiunto")


def nuove(utente: str, ultimo: list, ora: float, leggi=scarica) -> tuple[list[dict], dict]:
    """Operazioni dopo `ultimo`, dalla più vecchia, e simboli delle monete. Se non si arriva a `ultimo` è un buco: errore, non dati a metà."""
    out, nomi, cur = {}, {}, None
    for _ in range(MAX_PAGINE):
        r = leggi(utente, cur) or {}
        L = r.get("trades") or []
        for c in r.get("coins") or []:
            nomi[c.get("mint")] = str(c.get("symbol") or c.get("name") or "")[:24]
        fine = False
        for o in L:
            k = [o["timestamp"], o["slotIndexId"]]
            if k <= ultimo:
                fine = True
            elif ora - _t(o["timestamp"]) >= ATTESA:
                out[(o["tx"], o["slotIndexId"])] = o
        cur = r.get("nextCursor") or (r.get("pagination") or {}).get("nextCursor")
        if fine:
            return sorted(out.values(), key=lambda o: (o["timestamp"], o["slotIndexId"])), nomi
        if not L or not cur:
            break
    raise RuntimeError(f"operazioni fra {ultimo[0]} e ora non lette per intero")


def _leggi(p: Path, alt):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return alt


def _scrivi(p: Path, d) -> None:
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    t.replace(p)


def aggiorna(data_dir: Path = DIR, ora: float | None = None, leggi=scarica, log=print) -> int:
    """Aggiorna tutti i trader dell'elenco; ritorna quanti sono andati in errore."""
    ora, errori = ora or time.time(), 0
    for v in _leggi(data_dir / ELENCO, []):
        try:
            a = v["indirizzo"]
            st = _leggi(data_dir / f"{a}_stato.json", None)
            if not st or not st.get("ultimo"):
                raise RuntimeError("manca lo stato iniziale")
            ops, nomi = nuove(v["utente"], st["ultimo"], ora, leggi)
            applica(st, ops, nomi)
            abbandonate(st, ora)
            doc = documento(st, v, ora)
            _scrivi(data_dir / f"{a}_stato.json", st)
            _scrivi(data_dir / f"{a}.json", doc)
            log(f"[pumpfun] {v.get('nome')}: {len(ops)} operazioni nuove, {st['n']} in tutto, {len(st['aperte'])} monete aperte")
        except Exception as e:  # noqa: BLE001 - un errore non ferma il giro: restano i file di prima
            errori += 1
            log(f"[pumpfun] {(v or {}).get('nome')}: errore {type(e).__name__}: {e}")
    return errori


if __name__ == "__main__":
    sys.exit(1 if aggiorna() else 0)
