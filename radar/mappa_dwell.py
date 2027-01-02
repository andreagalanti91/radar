"""Mappa dei livelli Dwell di BTC (01/01/2027, richiesta dell'utente: «cerca formula e poi creami su infraday tool apposito»). MAPPA, non segnale.

Formula (studio research/dwell_formula, ramo di ricerca, lezione 197): candele giornaliere, gli ultimi 1.500 giorni TRANNE gli ultimi 90 (la visita in corso sposta i livelli). Per ogni
fascia di prezzo dello 0,05%: tempo = giorni che la coprono, ombre = giorni in cui il prezzo è nell'ombra e non nel corpo; punteggio = radice di tempo x ombre, lisciato (0,1%).
Livello = picco del punteggio, distante almeno l'1,2% dai più forti; forza = punteggio diviso la media fra -3% e +3%: 3 da 1,2 in su, 2 da 1,0, 1 sotto.
Scelta fra 84 formule perché ritrova le linee tracciate a mano da chi ha inventato il metodo: 8 su 8 entro lo 0,5% (a caso 4,5). Usata come segnale PERDE (RIF): Infraday e Rottura
tengono i loro livelli a 10 giorni, W3.2 non cambia, nessun avviso."""
from __future__ import annotations
import json, os, time
from datetime import timezone
from pathlib import Path
import numpy as np
from .dwell_vivi import G, MIEI, URL

FILE, GIORNI, SALTA, B, AMPIO, DIST, FORTE, MEDIO = "mappa_dwell.json", 1500, 90, .0005, .2, .012, 1.2, 1.0
# operazioni, in utile %, conto da 60.000 $, calo %: le regole di Infraday con questi livelli e con quelli a 10 giorni (sito.py)
RIF = {"mappa": [1306, 45, 33476, 46.4], "mappa26": [121, 42, 54704, 11.1], "oggi": [528, 50, 85532, 7.7], "oggi26": [26, 50, 59977, 3.3], "trovate": [8, 8, 4.5], "al": "31/12/2026"}


def _liscia(x, s: float):
    n = int(4 * s / B); w = np.exp(-.5 * (np.arange(-n, n + 1) * B / s) ** 2); return np.convolve(x, w / w.sum(), "same")


def _coperte(a, b, k0: int, n: int):
    """quante candele coprono ogni fascia, da ln a fino a ln b"""
    d = np.zeros(n + 1); np.add.at(d, np.clip(np.floor(a / B).astype(int) - k0, 0, n), 1); np.add.at(d, np.clip(np.floor(b / B).astype(int) - k0 + 1, 0, n), -1); return np.cumsum(d)[:n]


def forza(V, lo: float, hi: float):
    """V: candele giornaliere (apertura, massimo, minimo, chiusura). Ritorna (prezzi, forza) da lo a hi; griglia fissa: spostare lo e hi non sposta i livelli."""
    m = .08; k0 = int(np.floor((np.log(lo) - m) / B)); n = int(np.ceil((np.log(hi) + m) / B)) - k0; o, h, l, c = np.log(np.asarray(V, float)).T
    t = _coperte(l, h, k0, n); u, g = np.maximum(o, c), np.minimum(o, c); s = _liscia(np.sqrt((_coperte(u, h, k0, n) + _coperte(l, g, k0, n)) * t), .001)
    q = int(.03 / B); med = np.convolve(s, np.ones(2 * q + 1) / (2 * q + 1), "same"); r = np.where(med > 1e-9, s / np.maximum(med, 1e-9), 0); p = np.exp((k0 + np.arange(n) + .5) * B); return p, r


def livelli(p, r, lo: float, hi: float) -> list[tuple[float, float]]:
    """Picchi dal più forte, distanza minima DIST; si sceglie su tutta la griglia e si mostra fra lo e hi."""
    i = np.flatnonzero((r[1:-1] >= r[:-2]) & (r[1:-1] > r[2:]) & (r[1:-1] > 0)) + 1; out: list[tuple[float, float]] = []
    for j in i[np.argsort(-r[i], kind="stable")]:
        if all(abs(np.log(p[j] / x)) >= DIST for x, _ in out): out.append((float(p[j]), float(r[j])))
    return sorted((x for x in out if lo <= x[0] <= hi))


def giornaliere(ora: int, get) -> np.ndarray:
    """[apertura ms, o, h, l, c] dei giorni chiusi, tutti quelli che servono; un buco o un giorno mancante = errore."""
    fine = ora // G * G; da = fine - GIORNI * G; out = {}; t = da
    while t < fine:
        r = get(URL, params={"symbol": "BTCUSDT", "interval": "1d", "startTime": t, "endTime": fine - 1, "limit": 1000}, timeout=8); r.raise_for_status(); x = r.json()
        if not x: break
        out |= {int(k[0]): [int(k[0]), *(float(v) for v in k[1:5])] for k in x}; t = int(x[-1][0]) + G
    c = np.array([out[k] for k in sorted(out) if k < fine], float)
    if len(c) != GIORNI or c[0, 0] != da: raise ValueError(f"candele giornaliere incomplete ({len(c)} su {GIORNI})")
    return c


def soggiorno(c, p: float) -> dict:
    """Giorni passati sul prezzo e ultimo periodo (giorni separati da meno di 45)."""
    k = (c[:, 3] <= p) & (c[:, 2] >= p); t = c[k, 0]
    if not len(t): return {"giorni": 0, "da": None, "a": None}
    i = len(t) - 1
    while i and t[i] - t[i - 1] < 45 * G: i -= 1
    return {"giorni": int(len(t)), "da": int(t[i]), "a": int(t[-1])}


def build(c, prezzo: float, ora: int, miei=()) -> dict:
    m = c[c[:, 0] < ora // G * G - SALTA * G]; lo, hi = prezzo * (1 - AMPIO), prezzo * (1 + AMPIO); p, r = forza(m[:, 1:], lo, hi); L = livelli(p, r, lo, hi); k = (p >= lo) & (p <= hi)
    liv = [{"p": round(x), "f": 3 if f >= FORTE else 2 if f >= MEDIO else 1, **soggiorno(m, x)} for x, f in L]; n = int(k.sum()) // 4 * 4; a = np.flatnonzero(k)[0]; prof = r[a:a + n].reshape(-1, 4).mean(1)
    tue = [{"tua": x, "p": min(liv, key=lambda y: abs(y["p"] - x))["p"]} for x in miei if lo < x < hi] if liv else []
    return {"giorno": ora // G, "prezzo": prezzo, "da": int(m[0, 0]), "a": int(m[-1, 0]), "livelli": liv, "k0": round(float(np.log(p[a]) + 1.5 * B), 6), "passo": 4 * B, "profilo": [round(float(x), 2) for x in prof], "tue": tue, "rif": RIF}


def giro(data_dir, now=None, prezzo: float | None = None, get=None) -> dict:
    """Una volta al giorno (i livelli non cambiano in giornata); se la fonte non risponde restano quelli dell'ultimo giorno riuscito."""
    if get is None:
        import requests
        get = requests.get
    f = Path(data_dir) / FILE; ora = int((now if now.tzinfo else now.replace(tzinfo=timezone.utc)).timestamp() * 1000) if now is not None else int(time.time() * 1000); s = None
    if f.exists():
        try: s = json.loads(f.read_text(encoding="utf-8"))
        except ValueError: s = None                                   # si ricalcola tutto dalle candele: nessuno stato da perdere
    if not s or s["giorno"] != ora // G or s["rif"] != RIF:
        try:
            c = giornaliere(ora, get); s = build(c, prezzo or float(c[-1, 4]), ora, json.loads(MIEI.read_text(encoding="utf-8"))["livelli"]); tmp = f.with_name(FILE + ".tmp"); tmp.write_text(json.dumps(s, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); os.replace(tmp, f)
        except Exception as e:  # noqa: BLE001
            print(f"[mappa dwell] non aggiornata ({type(e).__name__}: {e})")
            if not s: raise
    return {**s, "prezzo": prezzo or s["prezzo"]}
