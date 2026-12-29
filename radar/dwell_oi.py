"""Registro silenzioso (27/12/2026, richiesta dell'utente): open interest a ogni tocco forte di BTC, per giudicare su casi nuovi la pista di research/dwell_posizioni
(ramo di ricerca, lezione 185): i tocchi forti renderebbero di più quando l'open interest è SCESO nelle 24 ore prima. Nello studio non è confermata.

Regola congelata il 26/12/2026, non si cambia:
- tocco forte: livello del giorno, corsa di almeno il 3% in 24 ore verso il livello, ordine 0,1% prima, 60 minuti dallo stesso lato, riposo di 24 ore (come radar/infraday.py);
- piano della pagina con un ordine solo: stop 1,5% oltre il livello, obiettivo 0,1% prima del livello dopo se dista fra 0,8% e 6%, altrimenti 2%, al massimo 10 giorni;
- open interest: contratti BTCUSDT di Binance, valore noto 10 minuti prima del tocco contro quello di 24 ore prima. Dato mancante = null, il caso non conta.
Ogni tocco è un caso a sé, anche se un altro è ancora aperto. Il giudizio si dà una volta sola, a 100 casi chiusi con il dato (circa 60 l'anno).
Fonti: candele Binance spot; open interest dall'archivio data.binance.vision, che pubblica un giorno al mattino dopo: il registro avanza di un giorno intero per volta.
Non manda avvisi, non compare nella pagina, non cambia Infraday né W3.2. File: data/dwell_oi.json."""
from __future__ import annotations
import json, os, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from .dwell_levels import LevelCfg
from .dwell_vivi import _finestra, candele
from .infraday import ANTICIPO, CM, CORSA, CT, DURATA, FU, G, LATO_MIN, M, OB, OB_MAX, OB_MIN, RIPOSO, STOP, minuti, riposa

FILE, AVVIO, RITARDO, PASSO, BUCO, GIORNI_MAX = "dwell_oi.json", "2026-12-27", 10, 5, 36, 3      # minuti, minuti, passi da 5 minuti, giorni per giro


def vuoto(avvio: str = AVVIO) -> dict:
    t = int(datetime.fromisoformat(avvio).replace(tzinfo=timezone.utc).timestamp() * 1000)
    return {"versione": 1, "avvio": t, "giorno": t // G - 1, "tocchi": [], "casi": []}      # si parte dal giorno prima, per sapere quali livelli riposano


# ---------------------------------------------------------------- regola (pura)
def obiettivo(lv: list[float], j: int, d: int, p: float) -> float:
    """Prezzo obiettivo: 0,1% prima del primo livello ad almeno 0,8% nel verso d (+1 long); 2% se manca o è fuori misura."""
    v = [x for x in lv if (x / lv[j] - 1) * d >= OB_MIN]; t = min(v, key=lambda x: x * d) * (1 - d * ANTICIPO) if v else 0
    return t if v and OB_MIN - ANTICIPO <= (t / p - 1) * d <= OB_MAX else p * (1 + d * OB)


def segui(c: dict, k) -> None:
    """Un minuto di un caso aperto. Stop prima dell'obiettivo; nel minuto d'ingresso vale solo lo stop."""
    t, op, hi, lo, cl = int(k[0]), k[1], k[2], k[3], k[4]; d, p = c["d"], c["px"]; primo = t == c["t"]
    fine = lambda x, costo, perche: c.update(uscita=t, perche=perche, px_uscita=x, r=c["cassa"] + (x / p - 1) * d - costo)
    if t >= c["t"] + DURATA * M: return fine(cl, CT, "tempo")
    if d > 0: c["cassa"] -= FU / 1440
    if ((lo if d > 0 else hi) - c["sl"]) * d <= 0: return fine(op if not primo and (op - c["sl"]) * d < 0 else c["sl"], CT, "stop")
    if not primo and ((hi if d > 0 else lo) - c["tp"]) * d >= 0: fine(c["tp"], CM, "obiettivo")


def variazione(oi: dict[int, float], t: int) -> float | None:
    """Variazione di 24 ore dell'open interest nota RITARDO minuti prima di t (ms). oi: {ms: contratti}; un buco vale l'ultimo valore, fino a 3 ore."""
    P = PASSO * M; i = (t - RITARDO * M) // P * P; v = lambda q: next((oi[q - n * P] for n in range(BUCO + 1) if q - n * P in oi), None); a, b = v(i), v(i - G)
    return a / b - 1 if a and b else None


def giornata(st: dict, K: np.ndarray, lv: list[float], oi: dict[int, float]) -> None:
    """Porta avanti il registro sulle candele al minuto K (continue; le prime 1.441 servono solo da passato). lv: livelli del giorno, crescenti."""
    R, C = K.tolist(), K[:, 4].tolist()
    for i in range(1441, len(R)):
        k = R[i]; t = int(k[0]); hi, lo, pc = k[2], k[3], C[i - 1]
        for c in st["casi"]:
            if c["r"] is None: segui(c, k)
        for j, l in enumerate(lv):
            if hi < l * .9985 or lo > l * 1.0015: continue
            v = 1 if pc < l * .999 else -1 if pc > l * 1.001 else 0; p = l * (1 - v * ANTICIPO)
            if not v or not (hi >= p * 1.0002 if v > 0 else lo <= p * .9998) or any((p - x) * v <= 0 for x in C[i - LATO_MIN:i]) or riposa(st, l, t): continue
            st["tocchi"] = [x for x in st["tocchi"] if t - x[0] < RIPOSO * M] + [[t, l]]; corsa = pc / C[i - 1441] - 1
            if corsa * v < CORSA or t < st["avvio"]: continue
            c = {"t": t, "d": -v, "livello": l, "px": p, "sl": l * (1 + v * STOP), "tp": obiettivo(lv, j, -v, p), "corsa": corsa, "oi24": variazione(oi, t), "cassa": -CM, "uscita": None, "perche": None, "px_uscita": None, "r": None}
            st["casi"].append(c); segui(c, k)


def riepilogo(st: dict) -> dict:
    """Casi chiusi con il dato: numero e guadagno medio in volte il rischio (1 = perdita allo stop), con open interest in calo e no."""
    x = [(c["oi24"] < 0, c["r"] / ((c["px"] - c["sl"]) * c["d"] / c["px"] + CM + CT)) for c in st["casi"] if c["r"] is not None and c["oi24"] is not None]; f = lambda q: {"n": len(q), "R": round(sum(q) / len(q), 3) if q else None}
    return {"in_calo": f([r for s, r in x if s]), "altri": f([r for s, r in x if not s]), "aperti": sum(c["r"] is None for c in st["casi"]), "senza_dato": sum(c["oi24"] is None for c in st["casi"]), "giudizio_a": 100}


# ---------------------------------------------------------------- fonti e giro
def archivio(giorno: int) -> dict[int, float] | None:
    """Open interest ogni 5 minuti di un giorno; None se l'archivio non l'ha ancora pubblicato."""
    import pandas as pd
    from .data import ARCHIVE, _zip_csv
    d = datetime.fromtimestamp(giorno * 86_400, timezone.utc); x = _zip_csv(f"{ARCHIVE}/daily/metrics/BTCUSDT/BTCUSDT-metrics-{d:%Y-%m-%d}.zip", "create_time")
    if x is None or not len(x): return None
    P = PASSO * M; t = pd.to_datetime(x["create_time"], utc=True).map(lambda q: int(q.timestamp() * 1000) // P * P); o = pd.to_numeric(x["sum_open_interest"], errors="coerce")
    return {int(a): float(b) for a, b in zip(t, o) if b > 0}


def giro(data_dir, now=None, get=None, metriche=archivio) -> dict:
    """Aggiunge i giorni completi e già pubblicati. Se una fonte manca il registro resta com'era e riprova al giro dopo."""
    if get is None:
        import requests
        get = requests.get
    f = Path(data_dir) / FILE; st = json.loads(f.read_text(encoding="utf-8")) if f.exists() else vuoto(); ora = int((now if now.tzinfo else now.replace(tzinfo=timezone.utc)).timestamp() * 1000) if now is not None else int(time.time() * 1000)
    for _ in range(GIORNI_MAX):
        g = st["giorno"]
        if g >= ora // G: break
        oggi = metriche(g)
        if not oggi: break
        oi = (metriche(g - 2) or {}) | (metriche(g - 1) or {}) | oggi; lv = _finestra(candele(g * G, get, giorni=22), g * G, LevelCfg())
        if not lv: raise ValueError("livelli del giorno non calcolabili")
        K, _ = minuti(g * G - 1441 * M, (g + 1) * G, get)
        if int(K[-1, 0]) != (g + 1) * G - M: raise ValueError("candele al minuto incomplete")
        s = json.loads(json.dumps(st)); giornata(s, K, lv, oi); s["giorno"] = g + 1; s["riepilogo"] = riepilogo(s); st = s
        tmp = f.with_name(FILE + ".tmp"); tmp.write_text(json.dumps(st, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); os.replace(tmp, f)
    return st
