"""Voto dei setup Dwell di BTC (25/12/2026, studio research/dwell_schemi sul ramo di ricerca): quanto somiglia un tocco a quelli che nel passato sono andati bene.

Media di 10 modelli ad alberi (radar/voto_dwell.json) addestrati su circa 55.000 tocchi di sei monete, 2018 - 24/12/2026: 25 dati di contesto e la forma del prezzo negli
ultimi 5 giorni, girati nel verso dell'operazione. Il voto è il risultato medio atteso in R (1R = perdita allo stop). Si mostra SOLO accanto ai tocchi
forti: su sei monete insieme separa i buoni dai cattivi (p 0,0003), su BTC da solo aggiunge poco (p 0,39). Informazione, mai segnale: nessuna regola lo usa.
Qui solo numpy: nessuna libreria di apprendimento a runtime. Le candele da 15 minuti al posto di quelle al minuto cambiano poco i voti (controllo nello studio)."""
from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path
import numpy as np

FILE, Q, G = Path(__file__).with_name("voto_dwell.json"), 900_000, 86_400_000


@lru_cache(maxsize=1)
def modello() -> list:
    """Per ogni albero: [dato, soglia, figlio sinistro, figlio destro] per nodo (figlio negativo = foglia −1−k) e valori delle foglie, già divisi per i modelli."""
    J = json.loads(FILE.read_text(encoding="utf-8")); return [(np.array(a["d"]), np.array(a["s"], float), np.array(a["a"]), np.array(a["b"]), np.array(a["v"], float) / J["modelli"]) for a in J["alberi"]]


def valuta(x: np.ndarray, m=None) -> float:
    t = 0.0
    for d, s, a, b, v in m or modello():
        n = 0
        while n >= 0: n = int(a[n] if x[d[n]] <= s[n] else b[n])
        t += v[-1 - n]
    return float(t)


def dati(c: np.ndarray, gg: np.ndarray, l: float, d: int, giorno: bool, dopo: float, oltre: float, px: float | None = None) -> np.ndarray:
    """c: candele da 15 minuti CHIUSE [ms, massimo, minimo, chiusura, volume $, acquisti a mercato $], almeno dal primo del mese e 8 giorni; gg: chiusure giornaliere
    fino a ieri (almeno 201). l: livello, d: +1 long, -1 short; dopo e oltre: livello successivo nel verso e livello alle spalle (0 = manca). px: prezzo al tocco."""
    p = px or l * (1 + d * .0015); C, n = c[:, 3], len(c); ora = int(c[-1, 0]) + Q; pr = lambda m: C[n - 1 - round(m / 15)]; r = lambda m: (p / pr(m) - 1) * -d
    vo = float(np.clip(np.diff(np.log(gg[-31:])).std(ddof=1), .008, .15)); ex = lambda k: (max(c[-k:, 1].max(), p), min(c[-k:, 2].min(), p)); (H1, L1), (H7, L7) = ex(96), ex(672); po = lambda H, L: ((p - L) if d < 0 else (H - p)) / max(H - L, 1e-9)
    lon = lambda y: min(abs(y / l - 1), .15) if y > 0 else .15; v, b = c[:, 4], c[:, 5]; base = max(v[-672:].sum() / 10080, 1e-9); vr = lambda k: np.log(max(v[-k:].sum() / (15 * k), 1e-9) / base); tf = lambda k: (2 * b[-k:].sum() / max(v[-k:].sum(), 1e-9) - 1) * -d
    t = np.datetime64(ora, "ms"); k = c[:, 0] >= t.astype("datetime64[M]").astype("datetime64[ms]").astype(np.int64); vm = (c[k, 1:4].mean(1) * v[k]).sum() / max(v[k].sum(), 1e-9) if k.any() else p; ps = 10 ** np.floor(np.log10(l)) / 10
    X = [r(60), r(240), r(1440), r(4320), r(10080), r(60) / vo, r(1440) / vo, r(10080) / vo, H1 / L1 - 1, vo, (p / vm - 1) * -d, np.sign(gg[-1] - gg[-200:].mean()) * -d, po(H1, L1), po(H7, L7), lon(dopo), lon(oltre), vr(4), vr(96), tf(4), tf(96), float(giorno),
         abs(l / (np.round(l / ps) * ps) - 1), ora // 3_600_000 % 24, (ora // G + 3) % 7, d]
    F = [np.clip((pr(60 * h) / l - 1) * -d / vo, -6, 6) for h in [*range(24, 0, -1), *range(120, 0, -6)]]
    return np.array([*X, *F], float)


def leggi(ora: int, get) -> tuple[np.ndarray, np.ndarray]:
    """Candele da 15 minuti di 33 giorni con gli acquisti a mercato e chiusure giornaliere fino a ieri (stessa fonte dei livelli)."""
    from .dwell_vivi import URL
    fine = ora // Q * Q; t = fine - 33 * G; out = []
    while t < fine:
        r = get(URL, params={"symbol": "BTCUSDT", "interval": "15m", "startTime": t, "endTime": fine - 1, "limit": 1000}, timeout=5); r.raise_for_status(); x = r.json()
        if not x: break
        out += x; t = int(x[-1][0]) + Q
    c = np.array([[k[0], k[2], k[3], k[4], k[7], k[10]] for k in out], float); r = get(URL, params={"symbol": "BTCUSDT", "interval": "1d", "endTime": fine // G * G - 1, "limit": 260}, timeout=5); r.raise_for_status(); gg = np.array([float(k[4]) for k in r.json()])
    if len(c) < 33 * 96 - 4 or c[-1, 0] != fine - Q or len(gg) < 201: raise ValueError("candele per il voto incomplete")
    return c, gg


def voti(L: list[dict], c: np.ndarray, gg: np.ndarray, px: float, raggio: float = .15) -> None:
    """Aggiunge x["voto"] ai livelli vicini: il voto che avrebbe il tocco se avvenisse adesso."""
    for x in L:
        l = x["prezzo"]
        if abs(l / px - 1) > raggio: continue
        d = (-1 if x["lato"] == "sotto" else 1) if abs(px / l - 1) < .01 and x.get("lato") else (-1 if px < l else 1); v = [y["prezzo"] for y in L if (y.get("giorno") or not x.get("giorno")) and abs(y["prezzo"] / l - 1) >= .008]
        su, giu = min((p for p in v if p > l), default=0), max((p for p in v if p < l), default=0); x["voto"] = round(valuta(dati(c, gg, l, d, bool(x.get("giorno")), *((su, giu) if d > 0 else (giu, su)))), 3)
