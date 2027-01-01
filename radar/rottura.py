"""Rottura dei livelli Dwell di BTC, IN PROVA (01/01/2027, richiesta dell'utente: «metti online in infraday questa, proviamo»): conto di carta a parte, accanto a Infraday.

Regola (identica allo studio research/dwell_2026, ramo di ricerca, lezione 195; non si cambia senza un nuovo studio):
- parte da un tocco di un livello del giorno (gli stessi di radar/infraday.py) dopo una corsa di almeno il 2% in 24 ore verso il livello;
- ogni ora dal tocco, per 12 ore: la prima volta che il prezzo è oltre il livello fra lo 0,3% e l'1,5% decide una volta sola. Se negli ultimi 60 minuti si è scambiato più della media
  degli stessi 60 minuti dei 7 giorni prima, si segue la rottura a mercato; se no, niente;
- stop 2,5%; obiettivo 0,1% prima del livello seguente, se dista fra 0,7% e 6%, altrimenti 2%; al massimo 10 giorni; una posizione alla volta; 60.000 $, rischio 0,5%, costi compresi.

Perché «in prova»: con Infraday, a ordini separati, dal 2018 porta 60.000 $ a 101.925 (calo 5,3%) invece di 85.532 (7,7%), ma scelta ogni anno sul solo passato perde, e la stessa ricerca su
livelli a caso trova una regola altrettanto buona 5 volte su 24. Gira solo nel giro orario: nessun avviso, nessun ordine; Infraday e W3.2 non cambiano."""
from __future__ import annotations
import json, os, time
from pathlib import Path
from . import infraday as I
from .infraday import CAPITALE, CT, DURATA, G, M, OB, RISCHIO

FILE, AVVIO = "rottura.json", "2027-01-02T00:00"
CORSA, STOP, ORE, DA, A, PRIMA, OB_MIN, OB_MAX = .02, .025, 12, .003, .015, .001, .007, .06
RIF = {"sola": [343, 65, 71394, 5.4], "infraday": [528, 50, 85532, 7.7], "insieme": [871, 56, 101925, 5.3], "sola26": [23, 61, 60267, 2.5], "infraday26": [26, 50, 59977, 3.3], "insieme26": [49, 55, 60254, 3.4], "al": "31/12/2026"}      # operazioni, in utile %, conto da 60.000 $, calo %


def vuoto(avvio: str = AVVIO) -> dict: return I.vuoto(avvio) | {"attesa": []}


def obiettivo(oltre: float, d: int, p: float) -> float:
    t = (oltre / p - 1) * d - PRIMA if oltre else 0
    return t if OB_MIN <= t <= OB_MAX else OB


def _oltre(lv: list[float], j: int, v: int) -> float:
    k = j + v
    while 0 <= k < len(lv) and abs(lv[k] / lv[j] - 1) < .008: k += v
    return lv[k] if 0 <= k < len(lv) else 0


def avanza(st: dict, K, livelli, volumi) -> list[dict]:
    """Candele al minuto chiuse come in infraday.avanza. volumi(t) -> (scambi dei 60 minuti prima di t, media degli stessi minuti dei 7 giorni prima); chiesto solo quando serve."""
    i0 = int((K[:, 0] <= st["visto"]).sum())
    if i0 >= len(K): return []
    if i0 < 1441 or K[-1, 0] - K[0, 0] != (len(K) - 1) * M: raise ValueError("candele al minuto incomplete")
    R, C, ev, g, lv = K.tolist(), K[:, 4].tolist(), [], -1, []
    for i in range(i0, len(R)):
        k = R[i]; t = int(k[0])
        if t // G != g: g = t // G; lv = [float(x) for x in livelli(g)]
        if st["aperta"] and (e := I._segui(st, k)): ev.append(e)
        for x in list(st["attesa"]):
            q, r = divmod(t - x["t"], 60 * M)
            if r or not q: continue
            if DA <= (C[i - 1] / x["l"] - 1) * x["d"] <= A:
                st["attesa"].remove(x); ora, media = volumi(t)
                if not ora > media or st["aperta"] or t <= st["libera"]: continue
                p = k[1]; st["aperta"] = {"d": x["d"], "entrata": t, "px": p, "livello": x["l"], "stop": STOP, "ob": obiettivo(x["oltre"], x["d"], p), "corsa": x["corsa"], "scambi": round(ora / media, 2), "quota": min(1.0, RISCHIO / (STOP + 2 * CT)), "cassa": -CT, "peggio": -CT, "ora": k[4]}
                ev.append({"tipo": "ingresso", **st["aperta"]})
                if e := I._segui(st, k): ev.append(e)
            elif q >= ORE: st["attesa"].remove(x)
        for j, l, v, _, corsa in I.toccati(st, R, C, i, lv):
            if corsa >= CORSA: st["attesa"].append({"t": t, "l": l, "d": v, "oltre": _oltre(lv, j, v), "corsa": round(corsa, 4)})
        st["visto"] = t
    return ev


def scambi(t: int, get) -> tuple[float, float]:
    def ora(a: int) -> float:
        r = get(I.URL, params={"symbol": "BTCUSDT", "interval": "1m", "startTime": a - 60 * M, "endTime": a - 1, "limit": 60}, timeout=6); r.raise_for_status(); x = r.json()
        if len(x) < 55: raise ValueError("scambi dell'ora incompleti")
        return sum(float(k[7]) for k in x)
    return ora(t), sum(ora(t - i * G) for i in range(1, 8)) / 7


def build(st: dict, px: float, ora: int, ritardo: bool = False) -> dict:
    o, C = st["aperta"], st["chiuse"]; ap = None
    if o: r = o["cassa"] + (px / o["px"] - 1) * o["d"] - CT; ap = {"d": o["d"], "entrata": o["entrata"], "livello": o["livello"], "px": o["px"], "sl": o["px"] * (1 - o["d"] * STOP), "tp": o["px"] * (1 + o["d"] * o["ob"]), "scambi": o["scambi"], "fine": o["entrata"] + DURATA * M, "utile": round(st["conto"] * o["quota"] * r, 2)}
    val = st["conto"] + (ap["utile"] if ap else 0); pros = lambda x: x["t"] + 60 * M * max(1, (st["visto"] - x["t"]) // (60 * M) + 1)
    att = [] if o else [{"livello": x["l"], "d": x["d"], "da": x["l"] * (1 + x["d"] * DA), "a": x["l"] * (1 + x["d"] * A), "prossima": pros(x), "fine": x["t"] + ORE * 60 * M} for x in st["attesa"] if pros(x) <= x["t"] + ORE * 60 * M]
    return {"avvio": st["avvio"], "aggiornato": st["visto"] + M, "ritardo": ritardo, "prezzo": px, "aperta": ap, "attesa": att, "n": len(C), "vinte": sum(x["r"] > 0 for x in C), "valore": round(val, 2), "pct": round(100 * (val / CAPITALE - 1), 2), "calo": round(100 * max(st["calo"], 1 - val / st["picco"]), 1),
            "chiuse": [{k: x[k] for k in ("d", "entrata", "uscita", "px", "px_uscita", "perche")} | {"pct": round(100 * x["r"], 2)} for x in C[-10:][::-1]], "rif": RIF}


def giro(data_dir, now=None, get=None) -> dict:
    """Giro orario: stato in data/rottura.json e blocco report["rottura"]. Se la rete cade lo stato resta quello di prima e si riprende al giro dopo."""
    if get is None:
        import requests
        get = requests.get
    f = Path(data_dir) / FILE; ora = int((now if now.tzinfo else now.replace(tzinfo=I.timezone.utc)).timestamp() * 1000) if now is not None else int(time.time() * 1000)
    st = json.loads(f.read_text(encoding="utf-8")) if f.exists() else vuoto()                       # file illeggibile = errore: mai ripartire da capo
    try:
        K, px = I.minuti(min(st["visto"], ora // M * M) - 1441 * M, ora, get); s = json.loads(json.dumps(st))
        if ora // M * M > s["avvio"]: avanza(s, K, I._livelli(s, get, ora), lambda t: scambi(t, get))
    except Exception as e:  # noqa: BLE001
        print(f"[rottura] dati non aggiornati ({type(e).__name__}: {e})")
        if "px" not in st: raise
        return build(st, st["px"], ora, True)
    s["px"] = px; tmp = f.with_name(FILE + ".tmp"); tmp.write_text(json.dumps(s, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); os.replace(tmp, f)
    return build(s, px, ora)
