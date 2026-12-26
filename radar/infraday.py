"""Infraday (25/12/2026, richiesta dell'utente): strategia Dwell «da livello a livello» su BTC, nello stile dei Dwell Levels di Chento, sulla carta e con avvisi.

Regola (identica allo studio research/dwell_copertura, ramo di ricerca; non si cambia senza un nuovo studio):
- livelli del giorno: picchi di tempo e volume dei 10 giorni chiusi a mezzanotte UTC (radar/dwell_levels.py);
- solo dopo una corsa di almeno il 3% in 24 ore verso il livello: si vende il livello raggiunto salendo, si compra quello raggiunto scendendo;
- ordine limite 0,1% prima del livello; il prezzo deve arrivarci da almeno 60 minuti dallo stesso lato; un livello toccato riposa 24 ore;
- stop 1,5%; obiettivo il livello seguente nel verso dell'operazione, se è fra 0,8% e 6%, altrimenti 2%; al massimo 10 giorni; una posizione alla volta;
- conto di carta 60.000 $, rischio 0,5% a operazione. Costi: 0,02% con ordine limite, 0,07% a mercato, 0,03% al giorno sui long.

Il motore legge solo candele da 1 minuto CHIUSE (Binance spot) ed è deterministico: il giro orario (data/infraday.json, per la pagina) e la sentinella
(stato in cache, per gli avvisi) arrivano agli stessi numeri. Avvisi: ordine da preparare, ingresso, uscita. RADAR_INFRADAY_AVVISI=0 li spegne.
Nessun ordine viene inviato, W3.2 non cambia."""
from __future__ import annotations
import json, os, time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
from . import telegram as tg
from .dwell_levels import LevelCfg
from .dwell_vivi import URL, SPENTI, _finestra, candele

FILE, AVVIO = "infraday.json", "2026-12-26T00:00"
M, G = 60_000, 86_400_000
CAPITALE, RISCHIO, STOP, OB, OB_MIN, OB_MAX = 60_000.0, .005, .015, .02, .008, .06
ANTICIPO, CORSA, DURATA, RIPOSO, LATO_MIN = .001, .03, 14_400, 1_440, 60      # gli ultimi tre in minuti
CM, CT, FU, LEVA = .0002, .0007, .0003, 10
AVVISO, FRESCO_IN, FRESCO_OUT = .008, 15 * M, 6 * 3_600_000                   # avviso d'ordine entro lo 0,8% (81% degli ingressi 2018-26 preceduto da avviso, mediana 30 minuti); ingresso annunciato entro 15 minuti, uscita entro 6 ore
ROMA = ZoneInfo("Europe/Rome")
# storico rigiocato con questo stesso motore (research/dwell_infraday, ramo di ricerca)
RIF = {"n": 528, "vinte": 47, "fine": 84457, "pct": 40.8, "calo": -8.9, "pf": 1.25, "anni": [[2018, 120, 0.9, 559], [2019, 57, 0.8, 489], [2020, 55, 8.6, 5236], [2021, 120, 13.9, 9242], [2022, 57, 2.3, 1726], [2023, 19, -0.1, -41], [2024, 47, 11.1, 8567], [2025, 27, 0.3, 252], [2026, 26, -1.8, -1573]], "vinta": 2.22, "persa": -1.59, "ore": 2.5, "dal": "01/01/2018", "al": "24/12/2026"}


def vuoto(avvio: str = AVVIO) -> dict:
    t = int(datetime.fromisoformat(avvio).replace(tzinfo=timezone.utc).timestamp() * 1000)
    return {"versione": 1, "avvio": t, "visto": t - M, "tocchi": [], "aperta": None, "libera": 0, "chiuse": [], "conto": CAPITALE, "picco": CAPITALE, "calo": 0.0, "livelli": {}}


# ---------------------------------------------------------------- regola (pura)
def obiettivo(lv: list[float], j: int, v: int, p: float) -> float:
    """Distanza dell'obiettivo: il primo livello ad almeno 0,8% nel verso dell'operazione; 2% se manca o è fuori misura. v: +1 se si arriva salendo."""
    k = j - v
    while 0 <= k < len(lv) and abs(lv[k] / lv[j] - 1) < .008: k -= v
    if not 0 <= k < len(lv): return OB
    t = (lv[k] / p - 1) * -v
    return t if OB_MIN <= t <= OB_MAX else OB


def riposa(st: dict, l: float, t: int) -> bool: return any(t - x[0] < RIPOSO * M and abs(l / x[1] - 1) < .005 for x in st["tocchi"])


def _chiudi(st: dict, o: dict, t: int, x: float, costo: float, perche: str) -> dict:
    o = {**o, "uscita": t, "perche": perche, "px_uscita": round(o["px"] * (1 + o["d"] * x), 1), "r": o["cassa"] + x - costo}
    o["peggio"] = min(o["peggio"], o["r"]); q, e = o["quota"], st["conto"]
    st["calo"] = max(st["calo"], 1 - e * (1 + q * o["peggio"]) / st["picco"]); st["conto"] = e * (1 + q * o["r"]); st["picco"] = max(st["picco"], st["conto"]); st["calo"] = max(st["calo"], 1 - st["conto"] / st["picco"])
    o["utile"] = st["conto"] - e; o.pop("cassa"); st["chiuse"].append(o); st["aperta"] = None; st["libera"] = t
    return {"tipo": "uscita", **o}


def _segui(st: dict, k) -> dict | None:
    """Un minuto dell'operazione aperta. Stop prima dell'obiettivo; nel minuto d'ingresso vale solo lo stop."""
    o = st["aperta"]; t, op, hi, lo, c = int(k[0]), k[1], k[2], k[3], k[4]; d, p = o["d"], o["px"]; primo = t == o["entrata"]
    if t >= o["entrata"] + DURATA * M: return _chiudi(st, o, t, (c / p - 1) * d, CT, "tempo")
    a, b = ((hi if d > 0 else lo) / p - 1) * d, ((lo if d > 0 else hi) / p - 1) * d
    if d > 0: o["cassa"] -= FU / 1440
    if b <= -STOP: return _chiudi(st, o, t, min(-STOP, 0.0 if primo else (op / p - 1) * d), CT, "stop")
    o["peggio"] = min(o["peggio"], o["cassa"] + b); o["ora"] = c
    return _chiudi(st, o, t, o["ob"], CM, "obiettivo") if a >= o["ob"] and not primo else None


def avanza(st: dict, K: np.ndarray, livelli) -> list[dict]:
    """Porta avanti lo stato sulle candele al minuto chiuse e continue K [apertura ms, apertura, massimo, minimo, chiusura] dopo st["visto"]. Servono 1.441
    minuti prima. livelli(giorno) -> prezzi crescenti. Ritorna gli eventi."""
    i0 = int(np.searchsorted(K[:, 0], st["visto"], "right"))
    if i0 >= len(K): return []
    if i0 < 1441 or K[-1, 0] - K[0, 0] != (len(K) - 1) * M: raise ValueError("candele al minuto incomplete")
    R, C, ev, g, lv = K.tolist(), K[:, 4].tolist(), [], -1, []
    for i in range(i0, len(R)):
        k = R[i]; t = int(k[0]); hi, lo, pc = k[2], k[3], C[i - 1]
        if t // G != g: g = t // G; lv = [float(x) for x in livelli(g)]
        if st["aperta"] and (e := _segui(st, k)): ev.append(e)
        for j, l in enumerate(lv):
            if hi < l * .9985 or lo > l * 1.0015: continue
            v = 1 if pc < l * .999 else -1 if pc > l * 1.001 else 0; p = l * (1 - v * ANTICIPO)
            if not v or not (hi >= p * 1.0002 if v > 0 else lo <= p * .9998) or any((p - x) * v <= 0 for x in C[i - LATO_MIN:i]) or riposa(st, l, t): continue
            st["tocchi"] = [x for x in st["tocchi"] if t - x[0] < RIPOSO * M] + [[t, l]]
            corsa = (pc / C[i - 1441] - 1) * v
            if corsa < CORSA or st["aperta"] or t <= st["libera"]: continue
            st["aperta"] = {"d": -v, "entrata": t, "px": p, "livello": l, "ob": obiettivo(lv, j, v, p), "corsa": corsa * v, "quota": min(1.0, RISCHIO / (STOP + CM + CT)), "cassa": -CM, "peggio": -CM, "ora": k[4]}
            ev.append({"tipo": "ingresso", **st["aperta"], "conto": st["conto"]})
            if e := _segui(st, k): ev.append(e)
        st["visto"] = t
    return ev


def pronto(st: dict, K: np.ndarray, px: float, lv: list[float], ora: int, entro: float = AVVISO) -> dict | None:
    """Ordine da preparare: il prezzo px è a meno di `entro` dal prezzo d'ingresso e la regola lo prenderebbe se ci arrivasse adesso (corsa di 24 ore misurata al prezzo d'ingresso). K: candele chiuse."""
    if st["aperta"] or len(K) < 1441: return None
    C, fuori = K[:, 4], []
    for j, l in enumerate(lv):
        v = 1 if px < l else -1; p = l * (1 - v * ANTICIPO); dist = (p - px) * v / p
        if not 0 < dist <= entro or (p / C[-1441] - 1) * v < CORSA or ((p - C[-LATO_MIN:]) * v <= 0).any() or riposa(st, l, ora): continue
        fuori.append((dist, {"d": -v, "px": p, "livello": l, "ob": obiettivo(lv, j, v, p), "corsa": p / C[-1441] - 1}))
    return min(fuori, key=lambda x: x[0])[1] if fuori else None


# ---------------------------------------------------------------- fonti
def minuti(da: int, ora: int, get, prima: np.ndarray | None = None) -> tuple[np.ndarray, float]:
    """(candele al minuto CHIUSE da `da`, continue; prezzo di adesso). Con `prima` si chiedono solo le nuove. Un minuto senza scambi vale il prezzo precedente."""
    fine = ora // M * M; out: dict[int, list] = {}; t = da = da // M * M; px = None
    if prima is not None and len(prima) and prima[0, 0] <= da and prima[-1, 0] < fine: out = {int(k[0]): k for k in prima.tolist() if k[0] >= da}; t = int(prima[-1, 0]) + M
    while t <= fine:
        r = get(URL, params={"symbol": "BTCUSDT", "interval": "1m", "startTime": t, "limit": 1000}, timeout=6); r.raise_for_status(); x = r.json()
        if not x: break
        for k in x: out[int(k[0])] = [int(k[0]), *(float(y) for y in k[1:5])]; px = float(k[4])
        t = int(x[-1][0]) + M
        if len(x) < 1000: break
    k = sorted(q for q in out if q < fine)
    if not k or k[0] > da or k[-1] < fine - 5 * M: raise ValueError("candele al minuto non aggiornate")
    righe, u = [], None
    for q in range(da, k[-1] + M, M): u = out.get(q) or [q] + [u[4]] * 4; righe.append(u)
    return np.array(righe, float), px if px is not None else righe[-1][4]


def _livelli(st: dict, get, ora: int):
    """Funzione giorno -> livelli, calcolati una volta al giorno e conservati nello stato."""
    memo: dict = {}
    def f(g: int) -> list[float]:
        if str(g) not in st["livelli"]:
            if "c" not in memo: memo["c"] = candele(ora, get, giorni=max(22, ora // G - g + 11))
            if not (memo["c"][:, 0] == g * G - 15 * M).any(): raise ValueError("ultima candela di ieri non ancora pubblicata")      # se no livelli incompleti per tutto il giorno
            x = _finestra(memo["c"], g * G, LevelCfg())
            if not x: raise ValueError("livelli del giorno non calcolabili")
            st["livelli"] = {k: y for k, y in st["livelli"].items() if int(k) >= g - 2} | {str(g): x}
        return st["livelli"][str(g)]
    return f


def aggiorna(st: dict, ora: int, get, prima: np.ndarray | None = None) -> tuple[list[dict], np.ndarray, float]:
    """Un passo completo su una copia: se la rete cade a metà lo stato resta quello di prima."""
    K, px = minuti(min(st["visto"], ora // M * M) - 1441 * M, ora, get, prima); s = json.loads(json.dumps(st)); f = _livelli(s, get, ora); ev = avanza(s, K, f); f(ora // G); st.clear(); st.update(s)
    return ev, K[-1500:], px


# ---------------------------------------------------------------- messaggi
def _pc(x: float, n: int = 1) -> str: return f"{'+' if x >= 0 else '−'}{abs(100 * x):.{n}f}%".replace(".", ",")
def _sg(x: float) -> str: return ("+" if x >= 0 else "−") + tg.usd(abs(x))
def _ora(t: int) -> str: return f"{datetime.fromtimestamp(t / 1000, ROMA):%H:%M}"
def nozionale(conto: float) -> float: return conto * min(1.0, RISCHIO / (STOP + CM + CT))


def messaggio(e: dict, conto: float) -> str:
    """Formato comune (radar/telegram.py). «prepara» è per chi opera a mano: stesso piano della pagina e dell'avviso al livello (radar/setup_dwell.py). Ingresso e uscita
    raccontano la prova su carta, che usa un ordine solo: si chiamano sempre «Prova su carta» e arrivano senza suono."""
    v = "LONG" if e.get("d", 0) > 0 else "SHORT"; d, p = e["d"], e["px"]
    if e["tipo"] == "pronto":
        from . import setup_dwell as sd
        f = sd.DATI["forte"]["scala0"]; P = sd.piano({"prezzo": e["livello"], "giorno": True}, d, [{"prezzo": x, "giorno": True} for x in e["lv"]])
        return "\n".join([tg.head("⏳", "BTC", f"prepara {'uno' if d < 0 else 'un'} {v} a {tg.usd(e['livello'])}"), f"Prezzo ora: {tg.usd(e['adesso'])}, manca {sd.quanto(e['livello'] / e['adesso'] - 1)}", "Tocco forte. " + sd.storia(f), *sd.ordini(P),
                          tg.details(f"Perché forte: livello del giorno, corsa {_pc(e['corsa'])} in 24 ore", *sd.dettagli(P, f), "Sono ordini limite: se il prezzo non li tocca non si entra", "È un avviso: nessun ordine è stato inviato"), tg.foot("palestra", "Infraday")])
    if e["tipo"] == "ingresso":
        n = nozionale(conto); return "\n".join([tg.head("📝", None, f"Prova su carta · {v} BTC a {tg.usd(p)}"), f"Aperta alle {_ora(e['entrata'])}, conto simulato", "", f"Stop: {tg.usd(p * (1 - d * STOP))} ({_sg(-n * (STOP + CM + CT))})", f"Obiettivo: {tg.usd(p * (1 + d * e['ob']))} ({_sg(n * (e['ob'] - 2 * CM))})", "",
                                                 tg.details("Serve a misurare la strategia: nessun ordine è stato inviato", "Usa un ordine solo, con stop e obiettivo suoi: per operare vale il piano dell'avviso al livello", f"Conto {tg.usd(conto)}, posizione {tg.usd(n)}, margine {tg.usd(n / LEVA)} a x{LEVA}")])
    n = {"stop": "stop raggiunto", "obiettivo": "obiettivo raggiunto", "tempo": "chiusa dopo 10 giorni"}[e["perche"]]
    return "\n".join([tg.head("🎯" if e["utile"] > 0 else "🛑", None, f"Prova su carta · {v} BTC chiuso: {_sg(e['utile'])}"), f"Alle {_ora(e['uscita'])}, {n}", "", f"Da {tg.usd(p)} a {tg.usd(e['px_uscita'])} ({_pc(e['px_uscita'] / p - 1)})", f"Conto simulato: {tg.usd(conto)}", "",
                      tg.details("Serve a misurare la strategia: nessun ordine è stato inviato", f"Rendimento {_pc(e['r'], 2)} sul prezzo, costi compresi; {_pc(e['r'] * LEVA)} sul margine a x{LEVA}")])


class Avvisi:
    """Dentro la sentinella: motore a ogni giro (~20 secondi) e messaggi. st["infraday"] = {"s": stato, "pronti": [[ms, livello]]}."""
    def __init__(self, get, invia, dati: Path | None = None, log=print): self.get, self.invia, self.log, self.dati, self.K, self.attesa = get, invia, log, dati, None, 0; self.acceso = os.environ.get("RADAR_INFRADAY_AVVISI", "1").strip().lower() not in SPENTI; self.coda: list = []

    def _manda(self, testo: str, suono: bool = True) -> None:
        if not self.invia(testo, disable_notification=not suono): self.coda.append([testo, suono])

    def _ripeti(self) -> None:                          # una sola ripetizione, con lo stesso suono
        vecchi, self.coda = self.coda, []
        for t, suono in vecchi: self.invia(t, disable_notification=not suono)

    def passo(self, st: dict, ora: int) -> list[dict]:
        if not self.acceso or ora < self.attesa: return []
        z = st.setdefault("infraday", {"s": None, "pronti": []})
        if self.K is None:                              # avvio: lo stato più avanti fra la cache e quello del giro orario
            s = leggi(self.dati) if self.dati else None
            if s and (not z["s"] or s["visto"] > z["s"]["visto"]): z["s"] = s
        z["s"] = z["s"] or vuoto()
        if ora // M * M <= z["s"]["avvio"]: return []
        try: ev, self.K, px = aggiorna(z["s"], ora, self.get, self.K)
        except Exception as e: self.attesa = ora + 60_000; self.log(f"[infraday] giro non riuscito ({type(e).__name__}: {e})"); return []   # noqa: BLE001
        s, fatti = z["s"], []; self._ripeti()
        for e in ev:
            if ora - e["uscita" if e["tipo"] == "uscita" else "entrata"] <= (FRESCO_OUT if e["tipo"] == "uscita" else FRESCO_IN): self._manda(messaggio(e, s["conto"] if e["tipo"] == "uscita" else e["conto"]), suono=False); fatti.append(e)
        z["pronti"] = [x for x in z["pronti"] if ora - x[0] < RIPOSO * M]; p = pronto(s, self.K, px, s["livelli"].get(str(ora // G), []), ora)
        if p and not any(abs(p["livello"] / x[1] - 1) < .005 for x in z["pronti"]): e = {"tipo": "pronto", **p, "adesso": px, "lv": s["livelli"][str(ora // G)]}; self._manda(messaggio(e, s["conto"])); z["pronti"].append([ora, p["livello"]]); fatti.append(e)
        for e in fatti: self.log(f"[infraday] {e['tipo']} {'long' if e['d'] > 0 else 'short'} {e['px']:.0f}")
        return fatti


# ---------------------------------------------------------------- giro orario e pagina
def leggi(dd: Path) -> dict | None:
    f = Path(dd) / FILE
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None          # file illeggibile = errore: mai ripartire da capo


def build(st: dict, px: float, corsa: float, ora: int, ritardo: bool = False) -> dict:
    o, C = st["aperta"], st["chiuse"]; lv = st["livelli"].get(str(ora // G)) or (st["livelli"][max(st["livelli"])] if st["livelli"] else [])
    ris = lambda x: {k: x[k] for k in ("d", "entrata", "uscita", "px", "px_uscita", "perche")} | {"pct": round(100 * x["r"], 2), "margine": round(1000 * x["r"], 1), "utile": round(x["utile"], 2)}
    ap = None
    if o: r = o["cassa"] + (px / o["px"] - 1) * o["d"] - CT; ap = {"d": o["d"], "entrata": o["entrata"], "px": o["px"], "sl": o["px"] * (1 - o["d"] * STOP), "tp": o["px"] * (1 + o["d"] * o["ob"]), "ora": px, "utile": round(st["conto"] * o["quota"] * r, 2), "margine": round(1000 * r, 1)}
    val = st["conto"] + (ap["utile"] if ap else 0); n = nozionale(st["conto"]); piani = []
    for j, l in enumerate(lv):
        v = 1 if l > px else -1; p = l * (1 - v * ANTICIPO); piani.append({"livello": l, "d": -v, "px": p, "sl": p * (1 + v * STOP), "tp": p * (1 - v * obiettivo(lv, j, v, p)), "ob": round(100 * obiettivo(lv, j, v, p), 1), "riposa": riposa(st, l, ora)})
    su, giu = [x for x in piani if x["d"] < 0][:3], [x for x in piani if x["d"] > 0][::-1][:3]
    return {"avvio": st["avvio"], "iniziata": ora > st["avvio"], "capitale": CAPITALE, "valore": round(val, 2), "ris": round(val - CAPITALE, 2), "pct": round(100 * (val / CAPITALE - 1), 2), "calo": round(-100 * max(st["calo"], 1 - val / st["picco"]), 1) + 0.0, "n": len(C), "vinte": sum(x["r"] > 0 for x in C),
            "aperta": ap, "chiuse": [ris(x) for x in C[-15:][::-1]], "prezzo": px, "corsa": round(100 * corsa, 1), "serve": 100 * CORSA, "su": su, "giu": giu, "nozionale": round(n), "margine": round(n / LEVA), "leva": LEVA, "aggiornato": st["visto"] + M, "ritardo": ritardo, "rif": RIF}


def giro(data_dir, now=None, get=None) -> dict:
    """Giro orario: stato in data/infraday.json e blocco report["infraday"]. Se la fonte non risponde la pagina mostra l'ultimo stato."""
    if get is None:
        import requests
        get = requests.get
    dd = Path(data_dir); ora = int((now if now.tzinfo else now.replace(tzinfo=timezone.utc)).timestamp() * 1000) if now is not None else int(time.time() * 1000); st = leggi(dd) or vuoto()
    try:
        if ora // M * M <= st["avvio"]: K, px = minuti(ora - 1442 * M, ora, get); _livelli(st, get, ora)(ora // G)      # non ancora partita: solo i livelli
        else: _, K, px = aggiorna(st, ora, get)
        corsa, rit = px / K[-1441, 4] - 1, False
    except Exception as e:  # noqa: BLE001
        print(f"[infraday] dati non aggiornati ({type(e).__name__}: {e})")
        if not (dd / FILE).exists(): raise
        px, corsa, rit = st.get("px") or st["livelli"][max(st["livelli"])][0], 0.0, True
        return build(st, px, corsa, ora, rit)
    st["px"] = px; f = dd / FILE; tmp = f.with_name(FILE + ".tmp"); tmp.write_text(json.dumps(st, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); os.replace(tmp, f)
    return build(st, px, corsa, ora)
