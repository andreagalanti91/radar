"""Quando arriva il prezzo a un livello Dwell e se sarà un tocco forte (29/12/2026, richiesta dell'utente: «migliora algoritmo di predizione setup dwell»).

Studio: research/dwell_predittore2 (ramo di ricerca, lezione 190), BTC 2021-26 previsto anno per anno col solo passato. Contro la tabella di radar/setup_dwell.py (ARRIVO) l'errore di Brier
scende da 0,1806 a 0,1734 (tocco entro 24 e 72 ore); per il tocco forte da 0,0361 (stima semplice) a 0,0320. Vale per i tre livelli più vicini per lato entro il 12%: dal quarto in
poi la tabella resta migliore e si usa quella. Dice quale livello e quando; non rende più redditizio il singolo tocco. Livelli, verso, ordini, avvisi e W3.2 non cambiano.

Ogni giorno (daily.yml, dopo radar/predittore.py): si aggiungono gli istanti del giorno finito da tre giorni, quando l'esito a 72 ore è noto, e si riaddestrano tre modelli (24 ore, 72 ore,
forte) su tutto l'archivio dal 2018 (arrivo_base.npz più data/predittore/arrivo.jsonl). lightgbm serve solo lì; la pagina usa solo numpy. Fonte: data-api.binance.vision (spot)."""
from __future__ import annotations
import gzip, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from . import predittore as P
from .infraday import CORSA, G, M

BASE, DIR = Path(__file__).with_name("arrivo_base.npz"), P.DIR
D1, F72, VICINO, LONTANO, PER_LATO, GIORNI_MAX, VECCHIO = 1440, 4320, .003, .12, 3, 5, 30      # minuti; distanza minima e massima; livelli per lato; giorni per giro; giorni di vita del modello
PASSO = {"BTC": 240}      # minuti fra un istante e l'altro; le altre monete 480
MONO = [-1] * 4 + [0] * 17
PAR = dict(objective="binary", learning_rate=.1, num_leaves=8, min_data_in_leaf=500, feature_fraction=.6, bagging_fraction=.5, bagging_freq=1, lambda_l2=20, verbose=-1, seed=0, num_threads=1, monotone_constraints=MONO, force_col_wise=True)
GRIGLIA = [round(x * .005, 3) for x in range(-10, 11)]      # prezzi per cui la pagina riceve la previsione: ±5% a passi di mezzo punto


def vol30(gg) -> float:
    """Volatilità giornaliera delle ultime 30 variazioni, fra 0,8 e 15%. gg: chiusure dei giorni finiti."""
    return float(np.clip(np.diff(np.log(np.asarray(gg, float)[-31:])).std(ddof=1), .008, .15))


def vicini(d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Posti dei tre livelli più vicini sopra e sotto. d: distanze con segno."""
    su, giu = np.nonzero((d >= VICINO) & (d <= LONTANO))[0], np.nonzero((d <= -VICINO) & (d >= -LONTANO))[0]
    return su[np.argsort(d[su], kind="stable")][:PER_LATO], giu[np.argsort(-d[giu], kind="stable")][:PER_LATO]


def dati(C, H, L, e: int, s: float, lv, giorno, t: int, c: float | None = None) -> tuple[list, list]:
    """(righe da 21 dati, [(posto del livello, verso della corsa)]) all'istante e: si vedono solo i minuti prima di e. c: prezzo ipotetico al posto dell'ultimo. t: istante in minuti Unix."""
    c = float(C[e - 1]) if c is None else c; q = np.diff(np.log(C[e - 7 * D1 - 1:e])) ** 2; rv = [float(np.sqrt(q[-w:].sum() * D1 / w)) / s for w in (60, 240, D1, 7 * D1)]
    lv = np.asarray(lv, float); d = lv / c - 1; su, giu = vicini(d); hh, ll = max(H[e - D1:e].max(), c), min(L[e - D1:e].min(), c); pos = (c - ll) / max(hh - ll, 1e-9); o = 2 * np.pi * (t % D1) / D1; gs = (t // D1 + 3) % 7; X, Q = [], []
    for v, A, B in ((1, su, giu), (-1, giu, su)):
        for j, i in enumerate(A):
            a = abs(d[i]); X.append([a, a / s, a / (rv[2] * s + 1e-4), a / (rv[3] * s + 1e-4), *rv, s, *((c / C[e - 1 - w] - 1) * v for w in (60, 240, D1, F72)), (lv[i] / C[e - 1 - D1] - 1) * v, pos if v > 0 else 1 - pos, float(giorno[i]), j, abs(d[B[0]]) if len(B) else LONTANO, np.sin(o), np.cos(o), gs]); Q.append((int(i), v))
    return X, Q


def esito(C, H, L, e: int, l: float, v: int, oggi: dict) -> list[int]:
    """[toccato in 24 ore, in 72 ore, in 72 ore con un tocco forte]. oggi: minuto di inizio giorno (indice) -> livelli del giorno."""
    k = np.nonzero(H[e:e + F72] >= l * .999 if v > 0 else L[e:e + F72] <= l * 1.001)[0]
    if not len(k): return [0, 0, 0]
    i = e + int(k[0]); u = np.asarray(oggi[i // D1 * D1], float); return [int(k[0] < D1), 1, int(len(u) > 0 and np.abs(u / l - 1).min() < .002 and (C[i - 1] / C[i - 1 - D1] - 1) * v >= CORSA)]


def giornata(get, sym: str, g: int) -> list[list]:
    """Righe [minuto, moneta, 21 dati, 3 esiti] degli istanti del giorno g (finito da almeno tre giorni)."""
    da, a = (g - 8) * G, (g + 4) * G; c15 = P.scarica(get, sym, "15m", (g - P.MEMORIA - 11) * G, a)[:, [0, 2, 3, 4, 5, 6]]; K = P.continui(P.scarica(get, sym, "1m", da, a), da, a); gg = P.scarica(get, sym, "1d", (g - 31) * G, g * G)[:, 4]
    if len(gg) < 31: raise ValueError("chiusure giornaliere incomplete")
    H, L, C = K[:, 2], K[:, 3], K[:, 4]; s = vol30(gg); lv = P.livelli(c15, g); lv, og = np.array(lv[1]), lv[0]
    oggi = {(8 + h) * D1: og if not h else P.del_giorno(c15, g + h) for h in range(4)}; fl = [bool(og) and min(abs(y / l - 1) for y in og) < 1e-6 for l in lv]; out = []
    for e in range(8 * D1, 9 * D1, PASSO.get(sym, 480)):
        X, Q = dati(C, H, L, e, s, lv, fl, (da // M) + e); out += [[da // M + e, P.MONETE.index(sym), [float(f"{x:.4g}") for x in r], esito(C, H, L, e, float(lv[i]), v, oggi)] for r, (i, v) in zip(X, Q)]
    return out


def addestra(X, Y) -> list[list[dict]]:
    import lightgbm as lgb
    X = np.asarray(X, float); return [P.alberi(lgb.train(PAR, lgb.Dataset(X, Y[:, j]), 100)) for j in range(3)]


def archivio(cart: Path) -> tuple[np.ndarray, np.ndarray]:
    z = np.load(BASE); X, Y = z["X"], z["Y"]; f = cart / "arrivo.jsonl"; N = [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines() if r.strip()] if f.exists() else []
    return (np.concatenate([X, np.array([r[2] for r in N], X.dtype)]), np.concatenate([Y, np.array([r[3] for r in N], Y.dtype)])) if N else (X, Y)


def _stato(cart: Path) -> dict | None:
    f = cart / "arrivo.json.gz"; return json.loads(gzip.decompress(f.read_bytes())) if f.exists() else None


def primo_giorno() -> int: return int(np.load(BASE)["fino"])
def prossimo(cart: Path) -> int: st = _stato(cart); return st["giorno"] + 1 if st else primo_giorno()


def serve(cart: Path, ora: int) -> bool: return prossimo(cart) <= ora // G - 4


def giro(data_dir, ora: int | None = None, get=None, impara=addestra, log=print) -> dict | None:
    """Aggiunge i giorni con l'esito completo e riaddestra una volta. Si salva solo se è riuscito tutto; altrimenti si riprova al giro dopo."""
    if get is None:
        import requests
        get = requests.get
    cart = Path(data_dir) / DIR; ora = ora or int(time.time() * 1000); g = prossimo(cart); fine = min(g + GIORNI_MAX - 1, ora // G - 4)
    if g > fine: return None
    with ThreadPoolExecutor(len(P.MONETE)) as p: N = [r for q in p.map(lambda x: giornata(get, x[1], x[0]), [(h, a) for h in range(g, fine + 1) for a in P.MONETE]) for r in q]      # quasi tutto il tempo è rete
    f = cart / "arrivo.jsonl"; vecchi = f.read_text(encoding="utf-8") if f.exists() else ""
    # dopo un giro interrotto fra i due file le righe dei giorni non ancora nel modello si riscrivono, non si raddoppiano
    vecchi = "".join(r + "\n" for r in vecchi.splitlines() if r.strip() and json.loads(r)[0] < g * D1); cart.mkdir(parents=True, exist_ok=True)
    P._scrivi(f, (vecchi + "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in N)).encode()); X, Y = archivio(cart); st = {"giorno": fine, "righe": len(X), "alberi": impara(X, Y)}
    P._scrivi(cart / "arrivo.json.gz", gzip.compress(json.dumps(st, separators=(",", ":")).encode(), 9, mtime=0)); log(f"[arrivo] fino al {P._giorno(fine)}: {len(N)} casi nuovi, modello su {len(X)}"); return st


# ---------------------------------------------------------------- previsione dal vivo (solo numpy)
def probabilita(alberi: list[list[dict]], X) -> np.ndarray: return np.stack([1 / (1 + np.exp(-P.prevedi(a, X))) for a in alberi], 1)


def tabella(alberi, K: np.ndarray, gg, L: list[dict], ora: int) -> dict:
    """Per ogni prezzo della griglia, i livelli previsti: {"prezzo", "griglia", "righe": [{posto in L: [24 ore, 72 ore, forte]}]}. K: minuti chiusi [ms, O, H, L, C], almeno 7 giorni."""
    H, Lo, C = K[:, 2], K[:, 3], K[:, 4]; e, s, px, t = len(K), vol30(gg), float(C[-1]), ora // M; lv, gi = [x["prezzo"] for x in L], [bool(x.get("giorno")) for x in L]; X, Q = [], []
    for n, y in enumerate(GRIGLIA): x, q = dati(C, H, Lo, e, s, lv, gi, t, px * (1 + y)); X += x; Q += [(n, i) for i, _ in q]
    R = [{} for _ in GRIGLIA]
    if X:
        p = probabilita(alberi, X); p[:, 1] = np.maximum(p[:, 1], p[:, 0]); p[:, 2] = np.minimum(p[:, 2], p[:, 1])      # modelli separati: chi è toccato in 24 ore lo è anche in 72, chi è forte è toccato
        for (n, i), v in zip(Q, p): R[n][str(i)] = [round(float(z), 3) for z in v]
    return {"prezzo": px, "griglia": GRIGLIA, "righe": R}


def previsioni(L: list[dict], ora: int, get, data_dir=None) -> dict | None:
    """Blocco report["setup_dwell"]["tocchi"], coi posti riferiti a L; None se il modello manca o è vecchio (la pagina torna alla tabella)."""
    if data_dir is None: from .data import DATA_DIR as data_dir
    st = _stato(Path(data_dir) / DIR)
    if st is None or ora // G - st["giorno"] > VECCHIO: return None
    a = ora // M * M; g = ora // G; da = a - (7 * D1 + 60) * M; K = P.continui(P.scarica(get, "BTC", "1m", da, a), da, a); gg = P.scarica(get, "BTC", "1d", (g - 31) * G, g * G)[:, 4]
    if len(gg) < 31: raise ValueError("chiusure giornaliere incomplete")
    return {**tabella(st["alberi"], K, gg, L, ora), "fino": st["giorno"], "casi": st["righe"]}


if __name__ == "__main__":
    from .data import DATA_DIR
    adesso = int(time.time() * 1000)
    if sys.argv[1:] == ["serve"]: sys.exit(0 if serve(Path(DATA_DIR) / DIR, adesso) else 1)
    giro(DATA_DIR, adesso)
