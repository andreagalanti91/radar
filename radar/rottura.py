"""Rottura dei livelli Dwell di BTC, IN PROVA (01/01/2027, richiesta dell'utente: «metti online in infraday questa, proviamo»): conto di carta a parte, accanto a Infraday.

Regola (identica allo studio research/dwell_2026, ramo di ricerca, lezione 195; non si cambia senza un nuovo studio):
- parte da un tocco di un livello del giorno (gli stessi di radar/infraday.py) dopo una corsa di almeno il 2% in 24 ore verso il livello;
- ogni ora dal tocco, per 12 ore: la prima volta che il prezzo è oltre il livello fra lo 0,3% e l'1,5% decide una volta sola. Se negli ultimi 60 minuti si è scambiato più della media
  degli stessi 60 minuti dei 7 giorni prima, si segue la rottura a mercato; se no, niente;
- stop 2,5%; obiettivo 0,1% prima del livello seguente, se dista fra 0,7% e 6%, altrimenti 2%; al massimo 10 giorni; una posizione alla volta; 60.000 $, rischio 0,5%, costi compresi.

Perché «in prova»: con Infraday, a ordini separati, dal 2018 porta 60.000 $ a 101.925 (calo 5,3%) invece di 85.532 (7,7%), ma scelta ogni anno sul solo passato perde, e la stessa ricerca su
livelli a caso trova una regola altrettanto buona 5 volte su 24. Nessun ordine; Infraday e W3.2 non cambiano.
Avviso Telegram (01/01/2027, richiesta dell'utente): uno solo per operazione, all'entrata, dalla sentinella (classe Avvisi); RADAR_ROTTURA_AVVISI=0 lo spegne."""
from __future__ import annotations
import json, os, time
from pathlib import Path
from zoneinfo import ZoneInfo
from . import infraday as I, telegram as tg
from .infraday import CAPITALE, CT, DURATA, G, M, OB, RISCHIO

ROMA, VALE = ZoneInfo("Europe/Rome"), 30 * M      # minuti in cui l'avviso ha ancora senso: entrando 30 minuti dopo, dal 2018, il conto passa da 71.394 a 70.999 $ (research/dwell_2026/ritardo.py)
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


def aggiorna(st: dict, ora: int, get, prima=None):
    """(stato nuovo, candele, prezzo) su una copia: se la rete cade a metà lo stato resta quello di prima."""
    K, px = I.minuti(min(st["visto"], ora // M * M) - 1441 * M, ora, get, prima); s = json.loads(json.dumps(st))
    if ora // M * M > s["avvio"]: avanza(s, K, I._livelli(s, get, ora), lambda t: scambi(t, get))
    return s, K[-1500:], px


# ---------------------------------------------------------------- avviso
def avviso(o: dict, px: float, ora: int, altra: dict | None = None) -> str | None:
    """Il messaggio all'entrata. o: operazione aperta; altra: operazione aperta di Infraday. None se il prezzo è già oltre stop o obiettivo."""
    d, p = o["d"], o["px"]; sl, tp = p * (1 - d * STOP), p * (1 + d * o["ob"]); LS = lambda v: "LONG" if v > 0 else "SHORT"; n = (ora - o["entrata"]) // M
    if (px - sl) * d <= 0 or (tp - px) * d <= 0: return None
    pc = lambda v: f"{'+' if (x := (v / px - 1) * d) >= 0 else '−'}{abs(100 * x):.1f}%".replace(".", ",")
    return "\n".join(x for x in [tg.head(tg.ICON["long" if d > 0 else "short"], "BTC", f"VAI {LS(d)} adesso · Rottura, in prova"),
        f"BTC è a {tg.usd(px)}: entra a mercato" + (f". Il segnale è di {n} minuti fa, da {tg.usd(p)}" if n >= 5 else ""), "",
        f"Stop: <b>{tg.usd(sl)}</b> ({pc(sl)})", f"Obiettivo: <b>{tg.usd(tp)}</b> ({pc(tp)})", "",
        f"Infraday è ancora {LS(altra['d'])} da {tg.usd(altra['px'])}: sono due operazioni separate, ognuna col suo stop\n" if altra and altra["d"] != d else None,
        tg.details(f"BTC ha rotto il livello Dwell {tg.usd(o['livello'])} con scambi {str(round(o['scambi'], 1)).replace('.', ',')} volte il solito",
                   f"Vale fino alle {I.datetime.fromtimestamp((o['entrata'] + VALE) / 1000, ROMA):%H:%M}. Se dopo 10 giorni è ancora aperta, chiudila", f"In prova: nel 2026 {RIF['sola26'][1]} su 100 in utile, conto da {tg.usd(CAPITALE)} a {tg.usd(RIF['sola26'][2])}. Dal vivo non è ancora dimostrata",
                   "Nessun ordine è stato inviato: decidi tu"), tg.foot("palestra", "Infraday")] if x is not None)


class Avvisi:
    """Dentro la sentinella, una volta al minuto. st["rottura"] = {"s": stato, "fatta": entrata già avvisata, "prove": invii tentati}. Si guarda l'operazione aperta, non l'evento:
    se la sentinella era ferma (riavvio ogni 5 ore) l'avviso parte appena torna, purché entro VALE."""
    def __init__(self, get, invia, dati=None, log=print): self.get, self.invia, self.log, self.dati, self.K, self.px, self.attesa = get, invia, log, dati, None, None, 0; self.acceso = os.environ.get("RADAR_ROTTURA_AVVISI", "1").strip().lower() not in I.SPENTI

    def passo(self, st: dict, ora: int) -> bool:
        if not self.acceso or ora < self.attesa: return False
        z = st.setdefault("rottura", {"s": None, "fatta": 0, "prove": 0})
        if self.K is None:                              # avvio: lo stato più avanti fra la cache e quello del giro orario
            f = Path(self.dati) / FILE if self.dati else None; s = json.loads(f.read_text(encoding="utf-8")) if f and f.exists() else None
            if s and (not z["s"] or s["visto"] > z["s"]["visto"]): z["s"] = s
        z["s"] = z["s"] or vuoto()
        if ora // M * M <= z["s"]["avvio"] or ora // M * M - M <= z["s"]["visto"] and self.K is not None: return False
        try: z["s"], self.K, self.px = aggiorna(z["s"], ora, self.get, self.K)
        except Exception as e: self.attesa = ora + 60_000; self.log(f"[rottura] giro non riuscito ({type(e).__name__}: {e})"); return False   # noqa: BLE001
        o = z["s"]["aperta"]
        if not o or o["entrata"] <= z["fatta"] or ora - o["entrata"] > VALE: return False
        t = avviso(o, self.px, ora, ((st.get("infraday") or {}).get("s") or {}).get("aperta"))
        if not t: return False
        ok = bool(self.invia(t)); z["prove"] += 1
        if ok or z["prove"] >= 2: z["fatta"], z["prove"] = o["entrata"], 0          # una sola ripetizione, al minuto dopo
        self.log(f"[rottura] ingresso {'long' if o['d'] > 0 else 'short'} {o['px']:.0f}: avviso {'inviato' if ok else 'non confermato'}"); return ok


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
    try: s, _, px = aggiorna(st, ora, get)
    except Exception as e:  # noqa: BLE001
        print(f"[rottura] dati non aggiornati ({type(e).__name__}: {e})")
        if "px" not in st: raise
        return build(st, st["px"], ora, True)
    s["px"] = px; tmp = f.with_name(FILE + ".tmp"); tmp.write_text(json.dumps(s, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); os.replace(tmp, f)
    return build(s, px, ora)
