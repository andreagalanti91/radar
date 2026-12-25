"""Dwell Levels di BTC per il Grafico (report["dwell_levels"], richiesta dell'utente del 14/12/2026). SOLO MAPPA: nessun segnale,
W3.2 non cambia. Qui nessun avviso Telegram: «BTC vicino a un livello» parte da radar/dwell_vivi.py (25/12/2026).

Definizione = studio research/dwell_levels (PREREG.md par. 4, dl_levels.py, commit abd202ec). Le funzioni pure sotto sono una COPIA
di dl_levels.py (nessun import da research/ a runtime); tests/test_dwell_levels.py controlla che diano lo stesso risultato.
- Finestra: candele 15m perp CHIUSE con apertura in [T − 10 giorni, T), T = mezzanotte UTC del giorno: i livelli si calcolano una
  volta al giorno e restano fissi fino alla mezzanotte dopo. Copertura minima 90% (864 candele su 960), altrimenti nessun livello.
- Griglia logaritmica fissa a fasce dello 0,1%; TPO = candele che toccano la fascia; VP = quote volume (USDT) ripartito sulla parte
  dell'intervallo (in log) che cade nella fascia. Profilo = 0,5·TPO normalizzato + 0,5·VP normalizzato (solo TPO se VP = 0).
- Picco: massimo su ±5 fasce (0,5%), non piatto, strettamente sopra il 70° percentile del profilo della finestra.
- Scelta: per altezza decrescente, distanza minima 1% (10 fasce) dai livelli già tenuti; nessun tetto nella definizione.
- Nel Grafico si mostrano TUTTI i livelli della definizione (PER_LATO = None, richiesta dell'utente del 14/12/2026: «crea tutti i
  livelli dwell»); per_lato = n limita ai n più vicini per lato.
Fonti (nessuna nuova): candele perp Binance fapi (quote volume, come lo studio); riserva candele swap OKX (volCcyQuote in USDT),
la stessa riserva del tool (radar/alc.py), dichiarata nel report ("fonte" e "nota_dati"). I runner negli USA non raggiungono fapi:
lì i livelli vengono dalla riserva OKX.
Zone storiche (richiesta dell'utente del 16/12/2026: «all'attivazione del selettore, apparire tutti i livelli dwell»): `zone_storiche`
somma, per fascia logaritmica fissa dell'1% (k = floor(ln p / ln 1,01)), i giorni in lista di tutti i segmenti dello storico fino al
giorno dato (nessun dato futuro); tiene le fasce con almeno 20 giorni. Prezzo della zona = mediana dei prezzi dei segmenti della fascia
PESATA per i giorni (un livello rimasto 60 giorni conta più di uno di un giorno). report["dwell_levels"]["zone"], solo mappa.
Lezione 140: i livelli di tempo e volume al prezzo hanno tenuto quanto livelli casuali.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

ASSET = "BTC"
BARRA_MS = 15 * 60_000
BARRE_GIORNO = 96
PER_LATO = None                      # nessun tetto: tutti i livelli della definizione (14/12/2026)
TIMEOUT = 20
NOTA = ("Livelli dove il prezzo è rimasto più a lungo (10 giorni). Mappa, non segnale: nei test (lezione 140) i livelli di tempo e "
        "volume al prezzo hanno tenuto quanto livelli casuali. Studio della strategia \"da livello a livello\" in corso.")


# ------------------------------------------------------------------ copia di research/dwell_levels/dl_levels.py (funzioni pure)
@dataclass(frozen=True)
class LevelCfg:
    giorni: int = 10              # finestra mobile in giorni di candele 15m
    passo: float = 0.001          # ampiezza della fascia logaritmica (0,1%)
    fonte: str = "TPO+VP"         # "TPO+VP", "TPO", "VP"
    raggio: float = 0.005         # picco locale: massimo su +/- raggio
    distanza: float = 0.01        # distanza minima fra due livelli
    percentile: float = 70.0      # soglia del picco sul profilo della finestra
    min_copertura: float = 0.90   # quota minima di candele presenti nella finestra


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
# ------------------------------------------------------------------ fine della copia


def calcola(c: pd.DataFrame, now, cfg: LevelCfg = LevelCfg(), per_lato: int | None = PER_LATO) -> dict:
    """Livelli del giorno UTC di `now` da candele 15m perp (indice = apertura UTC naive; colonne high, low, close, quote_volume).
    T = mezzanotte UTC: entrano solo le candele con apertura in [T − 10 giorni, T), quindi chiuse prima di T (nessun dato
    futuro, livelli fissi per tutto il giorno). Copertura sotto il 90%: ValueError."""
    T = pd.Timestamp(now).floor("D")
    x = c[["high", "low", "close", "quote_volume"]].dropna(subset=["high", "low", "close"])
    x = x[(x["low"] > 0) & (x["high"] >= x["low"])]
    t_ms = np.asarray((x.index - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1), np.int64)   # indipendente dall'unità dell'indice
    m = finestra(t_ms, int((T - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1)), cfg)
    if m is None:
        n = int(((x.index >= T - pd.Timedelta(days=cfg.giorni)) & (x.index < T)).sum())
        raise ValueError(f"copertura insufficiente: {n} candele 15m su {cfg.giorni * BARRE_GIORNO}")
    w = x[m]
    lv = dwell_levels(w["low"].to_numpy(), w["high"].to_numpy(), w["quote_volume"].to_numpy(), cfg)
    px = float(w["close"].iloc[-1])
    righe = [{"prezzo": round(float(v), 1), "lato": "sopra" if v > px else "sotto", "dist_pct": round(float(v / px - 1) * 100, 2)} for v in lv]
    vicini = lambda lato: sorted((o for o in righe if o["lato"] == lato), key=lambda o: abs(o["prezzo"] - px))[:per_lato]  # noqa: E731
    return {"prezzo": round(px, 2), "dal": w.index[0].strftime("%Y-%m-%d %H:%M"), "al": T.strftime("%Y-%m-%d %H:%M"),
            "valido_per": T.strftime("%Y-%m-%d"), "n_candele": int(len(w)), "n_definizione": len(righe),
            "con_volume": bool(np.nansum(w["quote_volume"].to_numpy()) > 0),
            "livelli": sorted(vicini("sopra") + vicini("sotto"), key=lambda o: -o["prezzo"]), "_tutti": [o["prezzo"] for o in righe]}


# ------------------------------------------------------------------ dati e giro orario
def _df(righe: list[tuple]) -> pd.DataFrame | None:
    if not righe:
        return None
    d = pd.DataFrame(righe, columns=["t", "high", "low", "close", "quote_volume"])
    d.index = pd.to_datetime(d.pop("t"), unit="ms")
    return d


def candele_binance(end_ms: int, get, n: int) -> pd.DataFrame | None:
    """Candele perp 15m CHIUSE (apertura + 15m ≤ end_ms) da Binance fapi, con quote volume (USDT)."""
    from .alc import FAPI, SYMBOL, _json
    righe: dict[int, tuple] = {}
    end = end_ms - BARRA_MS
    for _ in range(3):
        js = _json(get, FAPI + "/fapi/v1/klines", {"symbol": SYMBOL[ASSET], "interval": "15m", "limit": 1500, "endTime": end})
        if not isinstance(js, list) or not js:
            break
        for q in js:
            t = int(q[0])
            if t + BARRA_MS <= end_ms:
                righe[t] = (t, float(q[2]), float(q[3]), float(q[4]), float(q[7]))
        if len(righe) >= n:
            break
        end = min(int(q[0]) for q in js) - 1
    return _df(sorted(righe.values())[-n:])


def candele_okx(end_ms: int, get, n: int) -> pd.DataFrame | None:
    """Candele swap 15m CONFERMATE da OKX (history-candles, 300 per pagina), con volCcyQuote (USDT). Riserva di Binance."""
    from .alc import OKX, OKX_INST, OKX_PAUSA, _json, _sleep
    righe: dict[int, tuple] = {}
    after = end_ms - BARRA_MS + 1
    for _ in range(6):
        d = (_json(get, OKX + "/market/history-candles", {"instId": OKX_INST[ASSET], "bar": "15m", "limit": 300, "after": after})
             .get("data") or [])
        if not d:
            break
        for k in d:
            t = int(k[0])
            if t + BARRA_MS <= end_ms and str(k[8]) == "1":
                righe[t] = (t, float(k[2]), float(k[3]), float(k[4]), float(k[7]))
        if len(righe) >= n:
            break
        after = min(int(k[0]) for k in d)
        _sleep(OKX_PAUSA)
    return _df(sorted(righe.values())[-n:])


def candele(T: pd.Timestamp, get, n: int) -> tuple[pd.DataFrame | None, str | None]:
    """(candele 15m perp chiuse prima di T, fonte): Binance perp, riserva OKX swap. (None, None) senza fonti. Mai eccezioni."""
    end_ms = int((T - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1))
    for nome, f in (("Binance perp", candele_binance), ("OKX swap", candele_okx)):
        try:
            d = f(end_ms, get, n)
            if d is not None and len(d):
                return d, nome
        except Exception as e:  # noqa: BLE001
            print(f"[dwell_levels] candele 15m {nome} non lette ({type(e).__name__})")
    return None, None


# ------------------------------------------------------------------ storico (richiesta dell'utente del 15/12/2026: «tutti i livelli, anche passati»)
# data/dwell_storico.json = {"segmenti": [[prezzo, dal, al], ...], "ultimo": giorno}: giorni UTC dall'epoca (int). Un segmento è un livello
# rimasto nella lista del giorno per giorni consecutivi, entro ±TOLL_STORICO in log (una fascia della griglia 0,1%, con margine): il
# prezzo del segmento è quello dell'ultimo giorno. Livelli di giorni senza calcolo (copertura bassa, fonti giù) mancano: il segmento si
# interrompe. Fonte fino al 30/11/2026: cache dello studio (Binance perp, research/dwell_levels); dopo: il giro (Binance, riserva OKX).
STORICO = "dwell_storico.json"
TOLL_STORICO = 0.0011


def unisci_giorno(segmenti: list, giorno: int, livelli, toll: float = TOLL_STORICO) -> list:
    """Aggiunge i livelli di `giorno` ai segmenti (in place e restituiti). Un livello prolunga il segmento più vicino che finiva il giorno
    prima (entro toll in log, ciascun segmento al massimo una volta); gli altri aprono un segmento nuovo. Idempotente per giorni già
    presenti (≤ ultimo giorno dei segmenti): nessuna modifica."""
    if segmenti and giorno <= max(q[2] for q in segmenti):
        return segmenti
    aperti = [i for i, q in enumerate(segmenti) if q[2] == giorno - 1]
    usati: set[int] = set()
    for p in sorted(float(x) for x in livelli):
        cand = [(abs(math.log(p / segmenti[i][0])), i) for i in aperti if i not in usati and abs(math.log(p / segmenti[i][0])) <= toll]
        if cand:
            i = min(cand)[1]
            usati.add(i)
            segmenti[i][0], segmenti[i][2] = round(p, 1), giorno
        else:
            segmenti.append([round(p, 1), giorno, giorno])
    return segmenti


def leggi_storico(path) -> dict:
    import json
    from pathlib import Path
    try:
        d = json.loads(Path(path).read_text())
        if isinstance(d, dict) and isinstance(d.get("segmenti"), list):
            return d
    except (OSError, ValueError):
        pass
    return {"segmenti": [], "ultimo": None}


def aggiorna_storico(path, giorno: int, livelli) -> dict:
    """Unisce i livelli del giorno allo storico su disco (scrittura atomica, solo se il giorno è nuovo). Mai eccezioni verso il giro."""
    import json
    import os
    from pathlib import Path
    d = leggi_storico(path)
    if d.get("ultimo") is not None and giorno <= int(d["ultimo"]):
        return d
    unisci_giorno(d["segmenti"], giorno, livelli)
    d["ultimo"] = giorno
    d.setdefault("definizione", "research/dwell_levels PREREG par. 4; segmenti: radar/dwell_levels.py, unisci_giorno")
    try:
        tmp = Path(str(path) + ".tmp")
        tmp.write_text(json.dumps(d, separators=(",", ":")))
        os.replace(tmp, path)
    except OSError as e:
        print(f"[dwell_levels] storico non salvato ({type(e).__name__})")
    return d


ZONA_FASCIA = 0.01
ZONA_MIN_GIORNI = 20


def zone_storiche(segmenti, fino_a_giorno: int, fascia: float = ZONA_FASCIA, min_giorni: int = ZONA_MIN_GIORNI) -> list[dict]:
    """Zone storiche dai segmenti [prezzo, dal, al] (giorni UTC dall'epoca): per ogni fascia logaritmica fissa di ampiezza `fascia`
    (k = floor(ln p / ln(1 + fascia))) somma i giorni in lista dei segmenti con dal ≤ fino_a_giorno, contati solo fino a fino_a_giorno
    (nessun dato futuro). Restituisce [{prezzo, giorni, volte, ultimo}] delle fasce con giorni ≥ min_giorni, per prezzo crescente:
    prezzo = mediana pesata per giorni dei prezzi dei segmenti della fascia, volte = numero di segmenti, ultimo = ultimo giorno in lista.
    Dati non validi: righe ignorate; mai eccezioni (lista vuota)."""
    try:
        b = math.log1p(fascia)
        g = int(fino_a_giorno)
        F: dict[int, list] = {}
        for q in segmenti or []:
            try:
                p, d0, d1 = float(q[0]), int(q[1]), int(q[2])
            except (TypeError, ValueError, IndexError):
                continue
            if not (p > 0 and math.isfinite(p)) or d0 > d1 or d0 > g:
                continue
            fine = min(d1, g)
            F.setdefault(int(math.floor(math.log(p) / b)), []).append((p, fine - d0 + 1, fine))
        out = []
        for k, v in F.items():
            n = sum(x[1] for x in v)
            if n < min_giorni:
                continue
            acc, med = 0, None
            for p, gg, _ in sorted(v):
                acc += gg
                if acc * 2 >= n:
                    med = p
                    break
            out.append({"prezzo": round(med, 1), "giorni": int(n), "volte": len(v), "ultimo": max(x[2] for x in v)})
        return sorted(out, key=lambda o: o["prezzo"])
    except Exception as e:  # noqa: BLE001
        print(f"[dwell_levels] zone storiche non calcolate ({type(e).__name__})")
        return []


def giro(now=None, get=None, cfg: LevelCfg = LevelCfg(), data_dir=None) -> dict:
    """report["dwell_levels"]: livelli del giorno UTC di `now` (candele chiuse prima della mezzanotte). Mai eccezioni: senza
    candele o con copertura bassa, livelli vuoti e il motivo in "nota_dati". Con data_dir: aggiorna data_dir/dwell_storico.json con i
    livelli del giorno (tutti, non solo quelli mostrati) e mette i segmenti passati in "storico" (per il Grafico)."""
    if get is None:
        import requests
        get = requests.get
    t = pd.Timestamp.now("UTC") if now is None else pd.Timestamp(now)
    t = t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t
    T = t.floor("D")
    out = {"asset": ASSET, "nome": "Dwell Levels", "calcolato_al": t.strftime("%Y-%m-%d %H:%M UTC"), "valido_per": T.strftime("%Y-%m-%d"),
           "giorni": cfg.giorni, "definizione": "research/dwell_levels PREREG par. 4", "nota": NOTA, "fonte": None, "livelli": [],
           "nota_dati": None}
    c, fonte = candele(T, get, cfg.giorni * BARRE_GIORNO)
    out["fonte"] = fonte
    if c is None:
        out["nota_dati"] = "Candele 15m perp non disponibili (Binance e OKX): livelli non calcolati oggi."
        return out
    try:
        out.update(calcola(c, t, cfg))
    except Exception as e:  # noqa: BLE001
        out["nota_dati"] = f"Livelli non calcolati ({e})." if isinstance(e, ValueError) else f"Livelli non calcolati ({type(e).__name__})."
        return out
    if fonte != "Binance perp":
        out["nota_dati"] = f"Candele da {fonte} (riserva: lo studio usa il perp Binance)."
    if data_dir is not None:
        try:
            from pathlib import Path
            g = int((T - pd.Timestamp(0)) // pd.Timedelta(days=1))
            tutti = out.pop("_tutti", None)
            st = aggiorna_storico(Path(data_dir) / STORICO, g, tutti if tutti is not None else [o["prezzo"] for o in out["livelli"]])
            out["storico"] = [q for q in st["segmenti"] if q[2] < g]       # passati: quelli di oggi sono già le linee intere
            out["zone"] = zone_storiche(st["segmenti"], g)                 # oggi compreso: i livelli del giorno usano candele chiuse prima di T
        except Exception as e:  # noqa: BLE001
            print(f"[dwell_levels] storico non aggiornato ({type(e).__name__})")
    out.pop("_tutti", None)
    print(f"[dwell_levels] BTC livelli del {out['valido_per']} ({fonte}, {out['n_candele']} candele 15m): "
          f"{out['n_definizione']} in tutto, mostrati {len(out['livelli'])}")
    return out


if __name__ == "__main__":   # prova manuale: python3 -m radar.dwell_levels
    import json
    t0 = time.time()
    print(json.dumps(giro(), indent=1, ensure_ascii=False))
    print(f"{time.time() - t0:.1f} s")
