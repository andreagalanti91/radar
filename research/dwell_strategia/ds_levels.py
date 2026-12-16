"""Dwell strategia · fonti di livelli (PREREG.md par. 4). FUNZIONI PURE, solo numpy.

- L10: i livelli a 10 giorni di research/dwell_levels/dl_levels.py (importati, non copiati: stessa definizione del Grafico).
- LS (zone storiche): per fascia logaritmica fissa dell'1% (k = floor(ln p / ln 1,01), come radar/dwell_levels.zone_storiche),
  numero di giorni in cui un livello L10 della fascia era nella lista del giorno, contando i giorni da inizio dati fino al
  giorno PRECEDENTE a quello in cui la zona vale (d' < d). Prezzo della zona = mediana dei prezzi giornalieri dei livelli della
  fascia (mediana pesata per giorni, stessa regola di zone_storiche: primo prezzo ordinato con 2·cumulata ≥ n). Zone candidate =
  fasce con n ≥ soglia (20/40/80). Unione per la strategia: per n decrescente (a parità, prezzo più basso prima) si tiene una
  zona se il suo prezzo dista almeno `distanza` (1%) in log da tutte quelle già tenute.
- Livelli casuali (placebo a): stesso numero di livelli del giorno, uniformi in log-prezzo sull'intervallo [minimo, massimo]
  della finestra della fonte (L10: le candele 15m dei 10 giorni prima del giorno; LS: tutte le candele 15m da inizio dati fino
  al giorno precedente), con la stessa distanza minima della fonte (1%): distribuzione uniforme sulle configurazioni con
  distanza minima (n uniformi su un intervallo ridotto di (n − 1)·gap, ordinati, più i·gap). Estrazione indipendente per giorno.
"""
from __future__ import annotations

import bisect
import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ZoneCfg:
    soglia: int = 40              # giorni minimi in lista per una zona (LS40; vicini LS20, LS80)
    fascia: float = 0.01          # ampiezza della fascia logaritmica (1%)
    distanza: float = 0.01        # distanza minima fra le zone tenute per la strategia (1%)

    def chiave(self) -> str:
        return f"LS{self.soglia}_f{self.fascia:g}_d{self.distanza:g}"


def _mediana_pesata(prezzi_ordinati: list[float]) -> float:
    """Primo prezzo (ordinato) con 2·cumulata ≥ n: la mediana pesata per giorni di radar/dwell_levels.zone_storiche."""
    n = len(prezzi_ordinati)
    return float(prezzi_ordinati[(n + 1) // 2 - 1])


def unisci(prezzi: list[float], pesi: list[int], distanza: float) -> np.ndarray:
    """Greedy per peso decrescente (a parità, prezzo più basso prima): tiene un prezzo se dista ≥ ln(1 + distanza) da tutti
    quelli tenuti. Ritorna i prezzi tenuti in ordine crescente."""
    g = math.log1p(distanza) - 1e-12
    ordine = sorted(range(len(prezzi)), key=lambda i: (-pesi[i], prezzi[i]))
    tenuti: list[float] = []
    for i in ordine:
        lp = math.log(prezzi[i])
        if all(abs(lp - math.log(q)) >= g for q in tenuti):
            tenuti.append(prezzi[i])
    return np.array(sorted(tenuti))


def conteggi_fasce(lv10: dict[int, np.ndarray], fino_a: int, fascia: float = 0.01) -> dict[int, list[float]]:
    """{fascia: prezzi ordinati dei livelli L10 dei giorni d' < fino_a}. Funzione di controllo (lenta, per i test)."""
    b = math.log1p(fascia)
    F: dict[int, list[float]] = {}
    for d in sorted(lv10):
        if d >= fino_a:
            break
        for p in lv10[d]:
            bisect.insort(F.setdefault(int(math.floor(math.log(float(p)) / b)), []), float(p))
    return F


def zone_giornaliere(lv10: dict[int, np.ndarray], giorni, cfg: ZoneCfg = ZoneCfg(), con_candidati: bool = False):
    """{giorno: zone LS (prezzi crescenti, dopo l'unione)} per ogni giorno di `giorni`, con i soli livelli L10 dei giorni
    precedenti. Giorni senza L10 (copertura bassa) non aggiungono nulla ma hanno comunque le zone della storia.
    con_candidati=True ritorna anche {giorno: [(prezzo, n), ...]} delle fasce con n ≥ soglia, prima dell'unione."""
    b = math.log1p(cfg.fascia)
    F: dict[int, list[float]] = {}
    giorni = sorted(int(g) for g in giorni)
    src = sorted(lv10)
    j = 0
    out: dict[int, np.ndarray] = {}
    cand_out: dict[int, list] = {}
    for d in giorni:
        while j < len(src) and src[j] < d:                     # aggiunge i livelli dei giorni < d
            for p in lv10[src[j]]:
                bisect.insort(F.setdefault(int(math.floor(math.log(float(p)) / b)), []), float(p))
            j += 1
        cand = [(_mediana_pesata(v), len(v)) for k, v in F.items() if len(v) >= cfg.soglia]
        out[d] = unisci([c[0] for c in cand], [c[1] for c in cand], cfg.distanza) if cand else np.array([])
        if con_candidati:
            cand_out[d] = sorted(cand)
    return (out, cand_out) if con_candidati else out


# ----------------------------------------------------------------------------------------------------------- livelli casuali
def livelli_casuali(rng: np.random.Generator, lo: float, hi: float, n: int, gap: float) -> np.ndarray:
    """n prezzi uniformi in log su [lo, hi] con distanza minima ln(1 + gap) (uniforme sulle configurazioni ammesse).
    Se l'intervallo non ne contiene n, ne estrae il massimo possibile."""
    if n <= 0 or not (hi > lo > 0):
        return np.array([])
    a, z = math.log(lo), math.log(hi)
    g = math.log1p(gap)
    W = z - a
    n = min(n, int(math.floor(W / g)) + 1) if g > 0 else n
    libero = W - (n - 1) * g
    u = np.sort(rng.uniform(0.0, max(libero, 0.0), n))
    return np.exp(a + u + g * np.arange(n))


def placebo_livelli(levels: dict[int, np.ndarray], intervalli: dict[int, tuple[float, float]], rng: np.random.Generator,
                    gap: float) -> dict[int, np.ndarray]:
    """Placebo (a): per ogni giorno con livelli, stesso numero di livelli casuali sull'intervallo del giorno."""
    out = {}
    for d in sorted(levels):
        n = len(levels[d])
        if d not in intervalli or n == 0:
            out[d] = np.array([])
            continue
        lo, hi = intervalli[d]
        out[d] = livelli_casuali(rng, lo, hi, n, gap)
    return out


def intervalli_finestra(day0: int, Lb: np.ndarray, Hb: np.ndarray, giorni, bpd: int, finestra: int | None) -> dict:
    """{giorno: (minimo, massimo)} delle barre 15m valide: finestra = n giorni prima del giorno (L10) o None = tutta la
    storia da inizio dati fino al giorno precedente (LS). Solo barre chiuse prima della mezzanotte del giorno."""
    ok = np.isfinite(Lb) & np.isfinite(Hb)
    lo_d = np.full(len(Lb) // bpd, np.nan)
    hi_d = np.full(len(Lb) // bpd, np.nan)
    L2 = np.where(ok, Lb, np.inf)[: len(lo_d) * bpd].reshape(-1, bpd).min(axis=1)
    H2 = np.where(ok, Hb, -np.inf)[: len(hi_d) * bpd].reshape(-1, bpd).max(axis=1)
    lo_d[np.isfinite(L2)] = L2[np.isfinite(L2)]
    hi_d[np.isfinite(H2)] = H2[np.isfinite(H2)]
    out = {}
    if finestra is None:
        cl = np.fmin.accumulate(np.where(np.isnan(lo_d), np.inf, lo_d))
        ch = np.fmax.accumulate(np.where(np.isnan(hi_d), -np.inf, hi_d))
    for g in giorni:
        i = int(g) - day0
        if i <= 0 or i > len(lo_d):
            continue
        if finestra is None:
            lo, hi = cl[i - 1], ch[i - 1]
        else:
            a = max(0, i - finestra)
            with np.errstate(all="ignore"):
                lo, hi = np.nanmin(lo_d[a:i]), np.nanmax(hi_d[a:i])
        if np.isfinite(lo) and np.isfinite(hi) and hi > lo:
            out[int(g)] = (float(lo), float(hi))
    return out
