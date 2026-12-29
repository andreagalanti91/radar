"""Livelli Dwell vivi di BTC (25/12/2026, richiesta dell'utente: «tutti i livelli nel grafico» e «alert quando BTC si avvicina»).

Stessa definizione dei Dwell Levels (radar/dwell_levels.py), ma ricalcolata di continuo: ultimi 10 giorni fino all'ultima candela da 15 minuti chiusa
(tipo «nuovo» se il livello non c'era 24 ore prima, se no «attivo») più la memoria di 60 giorni («memoria»): livelli usciti dalla lista e non ancora
sostituiti entro lo 0,6%. I livelli tracciati dall'utente (radar/dwell_miei.json, «tuo») hanno la precedenza. Per ogni livello: ultimo tocco.
Niente voti ai livelli: chi in passato ha respinto spesso non respinge di più al tocco dopo (research/dwell_copertura, sul ramo di ricerca). Tutto si ricava dalle candele a ogni giro: nessuno stato da conservare. MAPPA, non segnale: nello storico il livello respinge circa come un prezzo a caso (research/dwell_scala, sul ramo di ricerca).

Avvisi (radar/sentinella.py, ogni ~20 secondi): il prezzo ARRIVA a meno dello 0,3% da un livello da cui era lontano almeno l'1%; di nuovo solo dopo che si
è riallontanato dell'1%: ogni nuovo tocco è un setup dell'utente (25/12/2026: tolta la pausa di 24 ore, nascondeva più di metà dei tocchi). Il lato da cui arriva (da sotto = short, da sopra = long, regola dell'utente) è quello dell'ultima volta in cui era
lontano l'1%, dalle candele: vale anche dopo un riavvio. Un livello nato dove il prezzo sta già fermo non avvisa finché il prezzo non se ne va e ritorna.
Solo i tocchi FORTI mandano un avviso (29/12/2026, richiesta dell'utente: «togli le notifiche che non sono necessarie»): deboli e medi nel passato perdono (setup_dwell.DATI) ed erano
130 avvisi su 135 negli ultimi 14 giorni; restano sulla pagina. Se il grado non si può calcolare, l'avviso parte. RADAR_DWELL_AVVISI=0 li spegne. Nessun ordine, W3.2 non cambia.
Fonte: data-api.binance.vision (spot, 15 minuti)."""
from __future__ import annotations
import json, os, time
from pathlib import Path
import numpy as np
import pandas as pd
from . import telegram as tg
from .dwell_levels import LevelCfg, dwell_levels

URL, MIEI = "https://data-api.binance.vision/api/v3/klines", Path(__file__).with_name("dwell_miei.json")
Q, G = 15 * 60_000, 86_400_000
MEMORIA, UNISCI, TOCCO = 60, .006, .001
VICINO, RIARMO, OGNI_MS = .003, .01, 15 * 60_000
SCADUTI_MS = 6 * 3_600_000                               # livelli non ricalcolati da oltre 6 ore: nessun avviso
SPENTI = ("0", "no", "off", "false")


def candele(ora: int, get, giorni: int = MEMORIA + 11, prima: np.ndarray | None = None) -> np.ndarray:
    """Candele da 15 minuti CHIUSE a `ora` (ms): [apertura ms, massimo, minimo, chiusura, volume $]. Con `prima` (candele già lette) si chiedono solo le nuove."""
    fine = ora // Q * Q; t = da = (fine // G - giorni) * G; out: dict[int, list] = {}
    if prima is not None and len(prima) and prima[0, 0] <= da + G and prima[-1, 0] < fine:
        out = {int(k[0]): list(k) for k in prima if k[0] >= da}; t = max(da, int(prima[-1, 0]) + Q)
    while t < fine:
        r = get(URL, params={"symbol": "BTCUSDT", "interval": "15m", "startTime": t, "endTime": fine - 1, "limit": 1000}, timeout=5); r.raise_for_status(); x = r.json()
        if not x: break
        out |= {int(k[0]): [int(k[0]), float(k[2]), float(k[3]), float(k[4]), float(k[7])] for k in x}; t = int(x[-1][0]) + Q
    c = np.array([out[k] for k in sorted(out) if k < fine], float)
    if len(c) < 20 * 96 or c[-1, 0] < fine - 4 * Q: raise ValueError("candele da 15 minuti non aggiornate")
    return c


def _finestra(c: np.ndarray, T: int, cfg: LevelCfg) -> list[float]:
    x = c[(c[:, 0] >= T - cfg.giorni * G) & (c[:, 0] < T)]
    return [round(float(p), 1) for p in dwell_levels(x[:, 2], x[:, 1], x[:, 4], cfg)] if len(x) >= cfg.min_copertura * cfg.giorni * 96 else []


def ultimo_tocco(c: np.ndarray, p: float, da: int) -> int | None:
    """Apertura (ms) dell'ultima candela, da `da` in poi, arrivata a meno dello 0,1% dal livello."""
    i = np.flatnonzero((c[:, 2] <= p * (1 + TOCCO)) & (c[:, 1] >= p * (1 - TOCCO)) & (c[:, 0] >= da))
    return int(c[i[-1], 0]) if len(i) else None


def arrivo(c: np.ndarray, p: float) -> tuple[str | None, bool]:
    """(lato, gia): lato da cui il prezzo guarda il livello = dov'era l'ultima volta che ne era lontano almeno l'1%, massimi e minimi compresi (None se
    mai). gia = da allora è già stato a meno dello 0,3% più di un'ora fa: non sta arrivando, ci sta già. L'ultima ora non conta: un arrivo durante un
    riavvio non si perde."""
    giu, su = c[:, 2] <= p * (1 - RIARMO), c[:, 1] >= p * (1 + RIARMO); i = np.flatnonzero(giu | su)
    if not len(i): return None, True
    k = i[-1]; x = c[k + 1:]; x = x[x[:, 0] < c[-1, 0] - 3 * Q]
    return ("sotto" if (c[k, 3] < p if giu[k] and su[k] else giu[k]) else "sopra"), bool(((x[:, 2] <= p * (1 + VICINO)) & (x[:, 1] >= p * (1 - VICINO))).any())


def calcola(c: np.ndarray, miei=(), cfg: LevelCfg = LevelCfg()) -> list[dict]:
    """Elenco unico dei livelli, prezzo decrescente. c: candele chiuse."""
    fine = int(c[-1, 0]) + Q; g = fine // G; presi: list[dict] = []
    def metti(p, tipo, visto):
        if all(abs(p / x["prezzo"] - 1) >= UNISCI for x in presi): presi.append({"prezzo": float(p), "tipo": tipo, "visto": visto})
    for p in miei: metti(p, "tuo", fine)
    ieri = _finestra(c, fine - G, cfg)
    for p in _finestra(c, fine, cfg): metti(p, "attivo" if any(abs(p / x - 1) < UNISCI for x in ieri) else "nuovo", fine)
    for k in range(MEMORIA + 1):
        for p in _finestra(c, (g - k) * G, cfg): metti(p, "memoria", (g - k) * G)
    da = fine - MEMORIA * G
    oggi = _finestra(c, g * G, cfg)                       # livelli del giorno, gli stessi di Infraday (radar/setup_dwell.py: solo questi danno tocchi «forti»)
    for x in presi: x["lato"], x["gia"] = arrivo(c, x["prezzo"]); x["giorno"] = any(abs(x["prezzo"] / p - 1) < .003 for p in oggi)
    return sorted(({**x, "tocco": ultimo_tocco(c, x["prezzo"], da)} for x in presi), key=lambda x: -x["prezzo"])


def miei() -> list[float]:
    try: return [float(x) for x in json.loads(MIEI.read_text(encoding="utf-8"))["livelli"]]
    except (OSError, ValueError, KeyError, TypeError): return []


def giro(now=None, get=None) -> dict:
    """Blocco per report["dwell_levels"]["vivi"]."""
    if get is None:
        import requests
        get = requests.get
    ora = int(pd.Timestamp(now).value // 10**6) if now is not None else int(time.time() * 1000); c = candele(ora, get); L = calcola(c, miei())
    return {"calcolato": int(c[-1, 0]) + Q, "prezzo": float(c[-1, 3]), "livelli": L}


# ---------------------------------------------------------------- avvisi
def vicino(st: dict, L: list[dict], px: float, ora: int, prima: float | None = None, vale=lambda x: True) -> dict | None:
    """Livello da avvisare adesso, o None. st: memoria degli avvisi {chiave: {p, t, armato}}. Se sono vicini in più, il più vicino; gli altri si segnano come visti.
    prima: prezzo della lettura precedente; un livello attraversato di corsa fra due letture vale come toccato.
    vale: quali livelli meritano un avviso; gli altri si segnano come visti e basta."""
    m = st.setdefault("dwell", {}); fuori = []
    for x in L:                                          # fra un ricalcolo e l'altro: lontano l'1% = da qui può di nuovo arrivare
        if abs(px / x["prezzo"] - 1) >= RIARMO: x["gia"], x["lato"] = False, "sotto" if px < x["prezzo"] else "sopra"
    for x in m.values():
        if not x["armato"] and abs(px / x["p"] - 1) >= RIARMO: x["armato"] = True
    for k in [k for k, x in m.items() if ora - x["t"] > 7 * G]: del m[k]
    for x in L:
        d = abs(px / x["prezzo"] - 1)
        if d > VICINO and not (prima and d < RIARMO and (prima - x["prezzo"]) * (px - x["prezzo"]) < 0): continue
        if x["gia"] or not x["lato"]: continue
        # il livello può spostarsi di poco da un calcolo all'altro: entro lo 0,6% (la distanza minima fra due livelli) è lo stesso
        v = min((y for y in m.values() if abs(y["p"] / x["prezzo"] - 1) < UNISCI), key=lambda y: abs(y["p"] / x["prezzo"] - 1), default=None)
        if v and not v["armato"]: continue
        if v: v.update(p=x["prezzo"], t=ora, armato=False)
        else: m[f"{x['prezzo']:.1f}"] = {"p": x["prezzo"], "t": ora, "armato": False}
        if vale(x): fuori.append((d, x))
    return min(fuori, key=lambda y: y[0])[1] if fuori else None


def _eta(ms: int | None, ora: int) -> str:
    if ms is None: return "mai negli ultimi 60 giorni"
    h = (ora - ms) / 3_600_000
    return "adesso" if h < 1 else "un'ora fa" if h < 1.5 else f"{h:.0f} ore fa" if h < 47.5 else f"{h / 24:.0f} giorni fa"


def _pc(x: float) -> str: return f"{'+' if x >= 0 else '−'}{abs(100 * x):.1f}%".replace(".", ",")


def messaggio(x: dict, L: list[dict], px: float, ora: int, c=None) -> str:
    """Formato comune (radar/telegram.py): riga 1 = verso e prezzo, poi il piano un dato per riga, il resto nei dettagli da aprire. Il colore indica solo il verso."""
    from . import setup_dwell as sd
    p = x["prezzo"]; short = x["lato"] == "sotto"; oltre = (px / p - 1) * (1 if short else -1); nome = {"tuo": "tracciato da te", "nuovo": "nato nelle ultime 24 ore", "attivo": "degli ultimi 10 giorni", "memoria": "in memoria"}[x["tipo"]]
    g, vista, det = sd.righe(x, L, c, ora)
    a = [y["prezzo"] for y in L if y["prezzo"] > max(p, px) * 1.001]; b = [y["prezzo"] for y in L if y["prezzo"] < min(p, px) * .999]
    v = [f"{n} {tg.usd(q)} ({_pc(q / px - 1)})" for n, q in (("sopra", min(a, default=None)), ("sotto", max(b, default=None))) if q]
    return "\n".join([tg.head(tg.ICON["short" if short else "long"], "BTC", f"{'SHORT' if short else 'LONG'} a {tg.usd(p)}" + (f" · tocco {g}" if g else "")),
                      f"Prezzo ora: {tg.usd(px)}, " + (f"livello superato {sd.quanto(oltre, 'de')}" if oltre >= .0005 else f"manca {sd.quanto(p / px - 1)}" if oltre <= -.0005 else "sul livello"), *vista,
                      tg.details(*det, f"Livello {nome}, ultimo tocco {_eta(x['tocco'], ora)}", "Livelli dopo: " + ", ".join(v) if v else None,
                                 "In generale, dopo un tocco BTC torna indietro dell'1% circa 49 volte su 100", "È un avviso: nessun ordine è stato inviato"), tg.foot("palestra", "Infraday")])


class Vivi:
    """Livelli ricalcolati ogni 15 minuti dentro la sentinella e avviso quando il prezzo si avvicina."""
    def __init__(self, get, invia, log=print): self.get, self.invia, self.log, self.L, self.t, self.prova = get, invia, log, [], 0, 0; self.c = None; self.fallito = self.attesa = 0; self.px = None; self.acceso = os.environ.get("RADAR_DWELL_AVVISI", "1").strip().lower() not in SPENTI

    def grado(self, x: dict, ora: int) -> str | None:
        try:
            from . import setup_dwell as sd
            r = sd.corsa24(self.c, x["prezzo"], -1 if x["lato"] == "sotto" else 1, ora); return sd.grado(x, r, ora) if r is not None else None
        except Exception as e: self.log(f"[dwell] grado non calcolabile ({type(e).__name__})"); return None   # noqa: BLE001

    def _vale(self, x: dict, px: float, ora: int) -> bool:
        g = self.grado(x, ora)
        if g in (None, "forte"): return True
        self.log(f"[dwell] BTC {px:.0f} vicino a {x['prezzo']:.0f} ({x['tipo']}) · {g} · nessun avviso"); return False

    def passo(self, st: dict, px: float, ora: int) -> str | None:
        if not self.acceso: return None
        if ora - self.t >= OGNI_MS and ora - self.prova >= 120_000:       # se la rete non risponde si riprova dopo 2 minuti con i livelli di prima
            self.prova = ora
            try: self.c = candele(ora, self.get, prima=self.c); self.L, self.t = calcola(self.c, miei()), ora
            except Exception as e: self.log(f"[dwell] livelli non ricalcolati ({type(e).__name__})")   # noqa: BLE001
        if not self.L or ora - self.t > SCADUTI_MS or ora < self.attesa: return None
        stato = json.dumps(st.get("dwell", {})); x = vicino(st, self.L, px, ora, self.px, lambda y: self._vale(y, px, ora)); prima, self.px = self.px, px
        if x is None: return None
        g = self.grado(x, ora)
        try:                                      # previsione: solo per un tocco forte e solo adesso; se la rete non risponde l'avviso parte senza
            from . import predittore, voto_dwell
            if g == "forte": predittore.voti(self.L, *voto_dwell.leggi(ora, self.get), px, ora, raggio=.03)
        except Exception as e: self.log(f"[dwell] previsione non disponibile ({type(e).__name__})")   # noqa: BLE001
        testo = messaggio(x, self.L, px, ora, self.c); ok = bool(self.invia(testo))
        # non confermato: una sola ripetizione dopo un minuto (dopo un timeout il messaggio potrebbe essere già arrivato)
        if not ok and not self.fallito: st["dwell"] = json.loads(stato); self.fallito, self.attesa, self.px = 1, ora + 60_000, prima
        else: self.fallito = 0
        self.log(f"[dwell] BTC {px:.0f} vicino a {x['prezzo']:.0f} ({x['tipo']}) · {g or 'grado sconosciuto'} · inviato {ok}"); return testo


if __name__ == "__main__":
    r = giro(); adesso = int(time.time() * 1000); print(f"BTC {r['prezzo']:.0f}")
    for y in r["livelli"]: print(f"{y['prezzo']:9.1f} {y['prezzo'] / r['prezzo'] * 100 - 100:+6.1f}%  {y['tipo']:8s} tocco {_eta(y['tocco'], adesso):28s} dal lato {y['lato']}{', già lì' if y['gia'] else ''}")
