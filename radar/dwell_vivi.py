"""Livelli Dwell vivi di BTC (25/12/2026, richiesta dell'utente: «tutti i livelli nel grafico» e «alert quando BTC si avvicina»).

Stessa definizione dei Dwell Levels (radar/dwell_levels.py), ma ricalcolata di continuo: ultimi 10 giorni fino all'ultima candela da 15 minuti chiusa
(tipo «nuovo» se il livello non c'era 24 ore prima, se no «attivo») più la memoria di 60 giorni («memoria»): livelli usciti dalla lista e non ancora
sostituiti entro lo 0,6%. I livelli tracciati dall'utente (radar/dwell_miei.json, «tuo») hanno la precedenza. Per ogni livello: ultimo tocco.
Niente voti ai livelli: chi in passato ha respinto spesso non respinge di più al tocco dopo (research/dwell_copertura). Tutto si ricava dalle candele a ogni giro: nessuno stato da conservare. MAPPA, non segnale: nello storico il livello respinge circa come un prezzo a caso (research/dwell_scala).

Avvisi (radar/sentinella.py, ogni ~20 secondi): prezzo a meno dello 0,3% dal livello; di nuovo solo dopo che si è allontanato dell'1% e dopo 24 ore.
Con suono solo per i livelli tuoi o non toccati da almeno 3 giorni. RADAR_DWELL_AVVISI=0 li spegne. Nessun ordine, W3.2 non cambia.
Fonte: data-api.binance.vision (spot, 15 minuti)."""
from __future__ import annotations
import json, os, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from . import telegram as tg
from .dwell_levels import LevelCfg, dwell_levels

URL, MIEI = "https://data-api.binance.vision/api/v3/klines", Path(__file__).with_name("dwell_miei.json")
Q, G = 15 * 60_000, 86_400_000
MEMORIA, UNISCI, TOCCO = 60, .006, .001
VICINO, RIARMO, PAUSA_MS, VECCHIO_G, OGNI_MS = .003, .01, 24 * 3_600_000, 3, 15 * 60_000
SCADUTI_MS = 6 * 3_600_000                               # livelli non ricalcolati da oltre 6 ore: nessun avviso
SPENTI = ("0", "no", "off", "false")


def candele(ora: int, get, giorni: int = MEMORIA + 11) -> np.ndarray:
    """Candele da 15 minuti CHIUSE a `ora` (ms): [apertura ms, massimo, minimo, chiusura, volume $]."""
    fine = ora // Q * Q; t = (fine // G - giorni) * G; out: dict[int, list] = {}
    while t < fine:
        r = get(URL, params={"symbol": "BTCUSDT", "interval": "15m", "startTime": t, "endTime": fine - 1, "limit": 1000}, timeout=15); r.raise_for_status(); x = r.json()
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
    return sorted(({**x, "tocco": ultimo_tocco(c, x["prezzo"], da)} for x in presi), key=lambda x: -x["prezzo"])


def miei() -> list[float]:
    try: return [float(x) for x in json.loads(MIEI.read_text(encoding="utf-8"))["livelli"]]
    except (OSError, ValueError, KeyError, TypeError): return []


def giro(now=None, get=None) -> dict:
    """Blocco per report["dwell_levels"]["vivi"]."""
    if get is None:
        import requests
        get = requests.get
    ora = int(now.timestamp() * 1000) if now is not None else int(time.time() * 1000); c = candele(ora, get); L = calcola(c, miei())
    return {"calcolato": int(c[-1, 0]) + Q, "prezzo": float(c[-1, 3]), "livelli": L}


# ---------------------------------------------------------------- avvisi
def vicino(st: dict, L: list[dict], px: float, ora: int) -> dict | None:
    """Livello da avvisare adesso, o None. st: memoria degli avvisi {chiave: {p, t, armato}}. Se sono vicini in più, il più vicino; gli altri si segnano come visti."""
    m = st.setdefault("dwell", {}); fuori = []
    for x in m.values():
        if not x["armato"] and abs(px / x["p"] - 1) >= RIARMO: x["armato"] = True
    for k in [k for k, x in m.items() if ora - x["t"] > 7 * G]: del m[k]
    for x in L:
        d = abs(px / x["prezzo"] - 1)
        if d > VICINO: continue
        v = next((y for y in m.values() if abs(y["p"] / x["prezzo"] - 1) < UNISCI / 2), None)   # il livello può spostarsi di poco da un calcolo all'altro
        if v and (not v["armato"] or ora - v["t"] < PAUSA_MS): continue
        if v: v.update(p=x["prezzo"], t=ora, armato=False)
        else: m[f"{x['prezzo']:.1f}"] = {"p": x["prezzo"], "t": ora, "armato": False}
        fuori.append((d, x))
    return min(fuori, key=lambda y: y[0])[1] if fuori else None


def _eta(ms: int | None, ora: int) -> str:
    if ms is None: return "mai negli ultimi 60 giorni"
    h = (ora - ms) / 3_600_000
    return "adesso" if h < 1 else "un'ora fa" if h < 1.5 else f"{h:.0f} ore fa" if h < 47.5 else f"{h / 24:.0f} giorni fa"


def _pc(x: float) -> str: return f"{'+' if x >= 0 else '−'}{abs(100 * x):.1f}%".replace(".", ",")


def sonoro(x: dict, ora: int) -> bool: return x["tipo"] == "tuo" or x["tocco"] is None or ora - x["tocco"] >= VECCHIO_G * G


def messaggio(x: dict, L: list[dict], px: float, ora: int) -> str:
    p = x["prezzo"]; su = p >= px; nome = {"tuo": "tracciato da te", "nuovo": "nuovo, nato nelle ultime 24 ore", "attivo": "attivo, ultimi 10 giorni", "memoria": "in memoria"}[x["tipo"]]
    R = [f"🎯 <b>BTC vicino a un livello Dwell: {tg.usd(p)}</b>", f"Prezzo: {tg.usd(px)}, livello {'sopra' if su else 'sotto'} ({_pc(p / px - 1)})", f"Tipo: {nome} · ultimo tocco {_eta(x['tocco'], ora)}"]
    R.append(f"La tua regola al tocco: {'SHORT, il prezzo arriva da sotto' if su else 'LONG, il prezzo arriva da sopra'}")
    a = [y["prezzo"] for y in L if y["prezzo"] > max(p, px) * 1.001]; b = [y["prezzo"] for y in L if y["prezzo"] < min(p, px) * .999]
    v = [f"sopra {tg.usd(min(a))} ({_pc(min(a) / px - 1)})"] * bool(a) + [f"sotto {tg.usd(max(b))} ({_pc(max(b) / px - 1)})"] * bool(b)
    if v: R.append("Livelli dopo: " + ", ".join(v))
    return "\n".join(R + ["<i>È un avviso, non un ingresso: nello storico il prezzo torna indietro dell'1% circa 49 volte su 100.</i>"])


class Vivi:
    """Livelli ricalcolati ogni 15 minuti dentro la sentinella e avviso quando il prezzo si avvicina."""
    def __init__(self, get, invia, log=print): self.get, self.invia, self.log, self.L, self.t, self.prova = get, invia, log, [], 0, 0; self.acceso = os.environ.get("RADAR_DWELL_AVVISI", "1").strip().lower() not in SPENTI

    def passo(self, st: dict, px: float, ora: int) -> str | None:
        if not self.acceso: return None
        if ora - self.t >= OGNI_MS and ora - self.prova >= 60_000:
            self.prova = ora
            try: self.L, self.t = calcola(candele(ora, self.get), miei()), ora
            except Exception as e: self.log(f"[dwell] livelli non ricalcolati ({type(e).__name__})")   # noqa: BLE001 — si riprova al minuto dopo con i livelli di prima
        if not self.L or ora - self.t > SCADUTI_MS: return None
        x = vicino(st, self.L, px, ora)
        if x is None: return None
        testo = messaggio(x, self.L, px, ora); ok = bool(self.invia(testo, disable_notification=not sonoro(x, ora))); self.log(f"[dwell] BTC {px:.0f} vicino a {x['prezzo']:.0f} ({x['tipo']}) · inviato {ok}"); return testo


if __name__ == "__main__":
    r = giro(datetime.now(timezone.utc)); ora = int(time.time() * 1000); print(f"BTC {r['prezzo']:.0f}")
    for x in r["livelli"]: print(f"{x['prezzo']:9.1f} {x['prezzo'] / r['prezzo'] * 100 - 100:+6.1f}%  {x['tipo']:8s} tocco {_eta(x['tocco'], ora):28s} respinto {x['respinti']} rotto {x['rotti']}")
