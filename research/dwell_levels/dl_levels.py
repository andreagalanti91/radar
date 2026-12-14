"""Dwell Levels · definizione dei livelli (PREREG.md par. 4). FUNZIONI PURE, riusabili dal Grafico.

Nessuna dipendenza dal motore del backtest, dai dati del progetto o dalla rete: entrano array di candele, escono prezzi.
Definizione (parametri primari fra parentesi, tutti in `LevelCfg`):

1. Finestra: le candele 15m con apertura in [T - giorni, T), dove T è l'istante di calcolo (nel backtest la mezzanotte UTC
   del giorno in cui i livelli valgono; nel Grafico l'apertura della candela 15m in corso). Solo candele CHIUSE. Se le
   candele presenti sono meno del 90% di quelle attese (giorni * 96) non si calcola nulla.
2. Griglia logaritmica fissa: fascia k = [exp(k*b), exp((k+1)*b)), con b = ln(1 + passo) (passo 0,1%). Centro della fascia
   = exp((k + 0,5) * b). La griglia è la stessa per ogni asset e ogni giorno (scala con il prezzo, nessun parametro per asset).
3. TPO (tempo al prezzo): per fascia, il numero di candele il cui intervallo [minimo, massimo] la tocca (sovrapposizione > 0).
   VP (volume al prezzo): il volume in USDT (quote volume) di ogni candela ripartito sulle fasce in proporzione alla parte del
   suo intervallo, in scala logaritmica, che cade in ciascuna. Candela con minimo = massimo: tutto nella sua fascia.
4. Profilo usato (fonte "TPO+VP"): P = 0,5 * TPO / somma(TPO) + 0,5 * VP / somma(VP), sulle fasce dalla fascia del minimo
   a quella del massimo della finestra (fonte "TPO" o "VP": solo quella, normalizzata). Se somma(VP) = 0, solo TPO.
5. Picco locale: fascia i con P[i] = massimo di P su [i - r, i + r] (r = round(ln(1 + raggio) / b) fasce; raggio 0,5%:
   r = 5) e P[i] STRETTAMENTE maggiore del percentile `percentile` (70) di P sulle fasce della finestra (np.percentile,
   interpolazione lineare), e P[i] > minimo di P sulle fasce della finestra in [i - r, i + r] + 1e-9 * max(P) (un tratto
   piatto non è un picco; la tolleranza assorbe l'arrotondamento).
6. Distanza minima: i picchi si scorrono per P decrescente (a parità, fascia più bassa prima); un picco si tiene se dista
   almeno d = round(ln(1 + distanza) / b) fasce (distanza 1%: d = 10) da tutti quelli già tenuti. Nessun tetto al numero.
7. Livelli = centri delle fasce tenute, in ordine crescente di prezzo.

Funzioni: `griglia`, `fascia`, `centro`, `profili`, `profilo_usato`, `picchi`, `dwell_levels` (una finestra),
`finestra` (selezione delle candele), `livelli_giornalieri` (tutto lo storico, un ricalcolo al giorno, solo dati passati).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

BARRA_MS = 15 * 60_000
BARRE_GIORNO = 96


@dataclass(frozen=True)
class LevelCfg:
    giorni: int = 10              # finestra mobile in giorni di candele 15m
    passo: float = 0.001          # ampiezza della fascia logaritmica (0,1%)
    fonte: str = "TPO+VP"         # "TPO+VP", "TPO", "VP"
    raggio: float = 0.005         # picco locale: massimo su +/- raggio
    distanza: float = 0.01        # distanza minima fra due livelli
    percentile: float = 70.0      # soglia del picco sul profilo della finestra
    min_copertura: float = 0.90   # quota minima di candele presenti nella finestra

    def chiave(self) -> str:
        return (f"g{self.giorni}_p{self.passo:g}_{self.fonte}_r{self.raggio:g}_d{self.distanza:g}_q{self.percentile:g}"
                f"_c{self.min_copertura:g}")


def griglia(passo: float) -> float:
    """b = ln(1 + passo): larghezza della fascia in log-prezzo."""
    return math.log1p(passo)


def fascia(prezzo, b: float):
    """Indice della fascia che contiene il prezzo."""
    return np.floor(np.log(np.asarray(prezzo, float)) / b).astype(np.int64)


def centro(k, b: float):
    return np.exp((np.asarray(k, float) + 0.5) * b)


def n_fasce(frazione: float, b: float) -> int:
    return max(1, int(round(math.log1p(frazione) / b)))


def profili(lo, hi, vol, b: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(k, tpo, vp) sulle fasce dalla fascia del minimo a quella del massimo delle candele date."""
    lo, hi, vol = (np.asarray(x, float) for x in (lo, hi, vol))
    vol = np.where(np.isfinite(vol) & (vol > 0), vol, 0.0)
    ll, lh = np.log(lo), np.log(hi)
    k0, k1 = int(np.floor(ll.min() / b)), int(np.floor(lh.max() / b))
    k = np.arange(k0, k1 + 1)
    e0, e1 = k * b, (k + 1) * b
    ov = np.clip(np.minimum(lh[:, None], e1[None, :]) - np.maximum(ll[:, None], e0[None, :]), 0.0, None)
    span = lh - ll
    piatta = span <= 0
    w = ov / np.where(piatta, 1.0, span)[:, None]
    tocca = ov > 0
    if piatta.any():
        i = np.nonzero(piatta)[0]
        kc = np.clip(np.floor(ll[i] / b).astype(np.int64) - k0, 0, len(k) - 1)
        w[i] = 0.0
        tocca[i] = False
        w[i, kc] = 1.0
        tocca[i, kc] = True
    return k, tocca.sum(axis=0).astype(float), (w * vol[:, None]).sum(axis=0)


def profilo_usato(tpo: np.ndarray, vp: np.ndarray, fonte: str = "TPO+VP") -> np.ndarray:
    st, sv = float(np.sum(tpo)), float(np.sum(vp))
    t = tpo / st if st > 0 else np.zeros_like(tpo)
    v = vp / sv if sv > 0 else np.zeros_like(vp)
    if fonte == "TPO":
        return t
    if fonte == "VP":
        return v
    if fonte != "TPO+VP":
        raise ValueError(fonte)
    return 0.5 * t + 0.5 * v if sv > 0 else t


def picchi(P: np.ndarray, r: int, d: int, percentile: float) -> list[int]:
    """Indici (crescenti) dei picchi tenuti: massimo locale su +/- r non piatto, sopra il percentile, distanza minima d (greedy)."""
    P = np.asarray(P, float)
    if not len(P) or not np.isfinite(P).all() or P.max() <= 0:
        return []
    soglia = float(np.percentile(P, percentile))
    pad = np.r_[np.full(r, -np.inf), P, np.full(r, -np.inf)]
    mx = np.lib.stride_tricks.sliding_window_view(pad, 2 * r + 1).max(axis=1)
    pmin = np.r_[np.full(r, np.inf), P, np.full(r, np.inf)]
    mn = np.lib.stride_tricks.sliding_window_view(pmin, 2 * r + 1).min(axis=1)
    eps = 1e-9 * float(P.max())                     # rumore di arrotondamento: un tratto piatto resta piatto
    cand = np.nonzero((P >= mx) & (P > mn + eps) & (P > soglia))[0]
    ordine = sorted(cand.tolist(), key=lambda i: (-P[i], i))
    tenuti: list[int] = []
    for i in ordine:
        if all(abs(i - j) >= d for j in tenuti):
            tenuti.append(i)
    return sorted(tenuti)


def dwell_levels(lo, hi, vol, cfg: LevelCfg = LevelCfg()) -> np.ndarray:
    """Livelli (prezzi crescenti) da una finestra di candele già selezionata (vedi `finestra`)."""
    lo = np.asarray(lo, float)
    if len(lo) == 0:
        return np.array([])
    b = griglia(cfg.passo)
    k, tpo, vp = profili(lo, hi, vol, b)
    P = profilo_usato(tpo, vp, cfg.fonte)
    idx = picchi(P, n_fasce(cfg.raggio, b), n_fasce(cfg.distanza, b), cfg.percentile)
    return centro(k[idx], b) if idx else np.array([])


def finestra(t_ms, T_ms: int, cfg: LevelCfg = LevelCfg()) -> np.ndarray | None:
    """Maschera delle candele 15m (tempi d'apertura in ms) con apertura in [T - giorni, T); None se la copertura è bassa."""
    t_ms = np.asarray(t_ms, np.int64)
    m = (t_ms >= T_ms - cfg.giorni * 86_400_000) & (t_ms < T_ms)
    if m.sum() < cfg.min_copertura * cfg.giorni * BARRE_GIORNO:
        return None
    return m


def livelli_giornalieri(t_ms, lo, hi, vol, giorni_utc, cfg: LevelCfg = LevelCfg()) -> dict[int, np.ndarray]:
    """{giorno UTC (giorni dall'epoca): livelli validi per tutto quel giorno}, calcolati con le sole candele chiuse prima
    della sua mezzanotte. t_ms crescente. Candele con prezzi non finiti escluse (non contano nella copertura)."""
    t_ms = np.asarray(t_ms, np.int64)
    lo, hi, vol = (np.asarray(x, float) for x in (lo, hi, vol))
    ok = np.isfinite(lo) & np.isfinite(hi) & (lo > 0) & (hi >= lo)
    t_ms, lo, hi, vol = t_ms[ok], lo[ok], hi[ok], vol[ok]
    out: dict[int, np.ndarray] = {}
    W = cfg.giorni * 86_400_000
    for g in giorni_utc:
        T = int(g) * 86_400_000
        a, z = np.searchsorted(t_ms, T - W), np.searchsorted(t_ms, T)
        if z - a < cfg.min_copertura * cfg.giorni * BARRE_GIORNO:
            continue
        out[int(g)] = dwell_levels(lo[a:z], hi[a:z], vol[a:z], cfg)
    return out
