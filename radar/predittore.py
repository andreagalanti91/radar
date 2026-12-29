"""Predittore dei setup Dwell (27/12/2026, richiesta dell'utente: «crea algoritmo di predizione del prossimo setup», «il modello si deve aggiornare ogni giorno»).

Studio: research/dwell_predittore (ramo di ricerca, lezione 186). Ogni mezzanotte UTC:
1. si cercano i tocchi Dwell del giorno finito su sei monete (livelli del giorno e in memoria), con le stesse regole del pannello, e si seguono fino all'esito;
2. si addestra un modello nuovo su tutti i tocchi già chiusi (archivio dal 2018 in predittore_base.npz più quelli nuovi in data/predittore/tocchi.jsonl);
3. si misura quanto le previsioni passate, fatte prima di conoscere l'esito, hanno sbagliato, e con quello si corregge la previsione.
Previsione = media degli ultimi otto modelli, corretta: risultato atteso in volte il rischio (1 = perdita allo stop). Favorevole se sopra zero.
Dati: 25 di prezzo e volume, 44 di forma (radar/voto_dwell.py) e 4 di memoria degli errori. Open interest, premio, conti long/short, funding, umore, MVRV e volatilità
implicita sono stati provati nello studio e non migliorano: restano fuori.
Si mostra SOLO sui tocchi forti: medi e deboli favorevoli su BTC restano in perdita. IN PROVA: la conferma su sei monete nuove non è passata (favorevoli +0,015R, p 0,33) e su
BTC nel 2024-26 i favorevoli sono andati peggio dei contrari. Informazione, non segnale né filtro: verso, livelli, ordini, stop e obiettivi non cambiano.
L'addestramento usa lightgbm (solo nel passo quotidiano di daily.yml); la previsione solo numpy. Se manca un giorno valgono i modelli di prima, fino a tre giorni.
Fonte: data-api.binance.vision (spot). Nessun ordine, nessun avviso proprio, W3.2 non cambia."""
from __future__ import annotations
import gzip, json, os, sys, time
from functools import lru_cache
from pathlib import Path
import numpy as np
from . import voto_dwell as vd
from .dwell_levels import LevelCfg, dwell_levels
from .dwell_oi import obiettivo, segui
from .infraday import ANTICIPO, CM, CORSA, CT, G, LATO_MIN, M, OB_MIN, RIPOSO, STOP

MONETE, URL, BASE, DIR = ("BTC", "ETH", "BNB", "SOL", "XRP", "LTC"), "https://data-api.binance.vision/api/v3/klines", Path(__file__).with_name("predittore_base.npz"), "predittore"
ULTIMI, MEMORIA, UNISCI, VICINO, GIORNO, STESSO, GIORNI_MAX, VECCHIO = 8, 60, .006, .003, 1440, 180, 3, 3      # modelli in media; giorni di livelli in memoria; ...; minuti; giorni; giorni per giro; giorni
DAL = 20_815      # 28/12/2026: da qui i tocchi contano come «dal vivo»; quelli prima sono giorni rigiocati alla pubblicazione
PAR = dict(objective="l2", learning_rate=.03, num_leaves=8, min_data_in_leaf=200, feature_fraction=.5, bagging_fraction=.7, bagging_freq=1, lambda_l2=20, verbose=-1, num_threads=1, force_col_wise=True)


# ---------------------------------------------------------------- memoria degli errori e correzione (tempi in minuti Unix)
def memorie(p: dict, tutte: tuple, A, grado, l) -> np.ndarray:
    """Per ogni tocco, dagli esiti chiusi prima della mezzanotte: media degli ultimi 5 e 20 dello stesso grado sulla moneta, degli ultimi 20 su tutte le monete, esito dell'ultimo
    tocco dello stesso livello (±0,3%, 180 giorni). 0 se mancano. p: tocchi della moneta in ordine di ingresso (A, fine, R, grado, l); tutte: (fine crescente, R)."""
    A, grado, l = np.asarray(A), np.asarray(grado), np.asarray(l, float); m = A // GIORNO * GIORNO; o = np.zeros((len(A), 4)); cs = np.r_[0, np.cumsum(tutte[1])]; j = np.searchsorted(tutte[0], m, "left"); o[:, 2] = np.where(j >= 20, (cs[j] - cs[np.maximum(j - 20, 0)]) / 20, 0)
    for g in range(3):
        k = p["grado"] == g; f = np.argsort(p["fine"][k], kind="stable"); fi, c = p["fine"][k][f], np.r_[0, np.cumsum(p["R"][k][f])]; q = np.nonzero(grado == g)[0]; j = np.searchsorted(fi, m[q], "left")
        for n, w in ((0, 5), (1, 20)): o[q, n] = np.where(j >= w, (c[j] - c[np.maximum(j - w, 0)]) / w, 0)
    a, b = np.searchsorted(p["A"], m - STESSO * GIORNO, "left"), np.searchsorted(p["A"], m, "left")
    for i in range(len(A)):
        k = np.nonzero((np.abs(p["l"][a[i]:b[i]] / l[i] - 1) <= VICINO) & (p["fine"][a[i]:b[i]] < m[i]))[0]
        if len(k): o[i, 3] = p["R"][a[i] + k[-1]]
    return o


def correzione(V, R, fine, mon, moneta: int, m: int) -> tuple[float, float, float] | None:
    """(a, b, scarto): esito = a + b x previsione sui tocchi già previsti e chiusi prima del minuto m, tutte le monete; scarto della moneta attenuato con 200 casi."""
    k = np.isfinite(V) & (fine < m); v, r = V[k], R[k]
    if k.sum() < 500: return None
    b = max(np.polyfit(v, r, 1)[0], 0.); a = r.mean() - b * v.mean(); q = mon[k] == moneta; return float(a), float(b), float((r[q] - a - b * v[q]).sum() / (q.sum() + 200))


# ---------------------------------------------------------------- modello
def addestra(X, R, seme: int) -> list[dict]:
    """Alberi nel formato di voto_dwell: per nodo dato, soglia, figlio sinistro e destro (negativo = foglia −1−k); valori delle foglie."""
    import lightgbm as lgb
    return alberi(lgb.train({**PAR, "seed": int(seme)}, lgb.Dataset(np.asarray(X, float), np.asarray(R, float)), 200))


def alberi(b) -> list[dict]:
    """Da un modello lightgbm agli alberi letti da prevedi()."""
    A = []
    for t in b.dump_model()["tree_info"]:
        N, V = [], []
        def giu(n):
            if "leaf_value" in n: V.append(n["leaf_value"]); return -len(V)
            i = len(N); N.append(None); a = giu(n["left_child"]); N[i] = (n["split_feature"], n["threshold"], a, giu(n["right_child"])); return i
        giu(t["tree_structure"]); A.append(dict(d=[n[0] for n in N], s=[float(f"{n[1]:.8g}") for n in N], a=[n[2] for n in N], b=[n[3] for n in N], v=[float(f"{x:.6g}") for x in V]))
    return A


def prevedi(alberi: list[dict], X) -> np.ndarray:
    X = np.atleast_2d(np.asarray(X, float)); o, r = np.zeros(len(X)), np.arange(len(X))
    for t in alberi:
        v = np.array(t["v"], float)
        if not t["d"]: o += v[0]; continue
        d, s, a, b = np.array(t["d"]), np.array(t["s"], float), np.array(t["a"]), np.array(t["b"]); n = np.zeros(len(X), int)
        while (n >= 0).any(): k = n >= 0; i = n[k]; n[k] = np.where(X[r[k], d[i]] <= s[i], a[i], b[i])
        o += v[-1 - n]
    return o


# ---------------------------------------------------------------- tocchi di un giorno (stesse regole di radar/infraday.py e dello studio)
def del_giorno(c: np.ndarray, h: int, cfg: LevelCfg = LevelCfg()) -> list:
    x = c[(c[:, 0] >= (h - cfg.giorni) * G) & (c[:, 0] < h * G)]; return [float(p) for p in dwell_levels(x[:, 2], x[:, 1], x[:, 4], cfg)] if len(x) >= cfg.min_copertura * cfg.giorni * 96 else []


def livelli(c: np.ndarray, g: int) -> tuple[list, list]:
    """(livelli del giorno g, livelli con la memoria di 60 giorni), crescenti. c: candele da 15 minuti [ms, massimo, minimo, chiusura, volume $, ...]."""
    oggi = del_giorno(c, g); t = list(oggi)
    for h in range(g - 1, g - MEMORIA - 1, -1):
        for x in del_giorno(c, h):
            if all(abs(x / y - 1) >= UNISCI for y in t): t.append(x)
    return sorted(oggi), sorted(t)


def tocchi(K: np.ndarray, lv: list, riposo: list) -> list[tuple]:
    """(indice minuto, posto del livello, verso della corsa) dei tocchi validi. K: minuti [ms, O, H, L, C], i primi 1.441 solo passato. riposo [[ms, livello]] si aggiorna."""
    H, L, C, t = K[:, 2], K[:, 3], K[:, 4], K[:, 0]; q = []
    for j, l in enumerate(lv): i = np.nonzero((H[1441:] >= l * .9985) & (L[1441:] <= l * 1.0015))[0] + 1441; q += [(int(a), j) for a in i]
    out = []
    for i, j in sorted(q):
        l = lv[j]; pc = C[i - 1]; v = 1 if pc < l * .999 else -1 if pc > l * 1.001 else 0; p = l * (1 - v * ANTICIPO)
        if not v or not (H[i] >= p * 1.0002 if v > 0 else L[i] <= p * .9998) or ((p - C[i - LATO_MIN:i]) * v <= 0).any() or any(t[i] - a < RIPOSO * M and abs(l / b - 1) < .005 for a, b in riposo): continue
        riposo.append([int(t[i]), l]); out.append((i, j, v))
    riposo[:] = [x for x in riposo if t[-1] + M - x[0] < RIPOSO * M]; return out


def giornata(st: dict, K: np.ndarray, c: np.ndarray, gg: np.ndarray, g: int) -> list[dict]:
    """Un giorno di una moneta: segue i casi aperti in st["aperti"], aggiunge i nuovi, restituisce i nuovi. st: {"g": riposo, "m": riposo, "aperti": []}."""
    oggi, mem = livelli(c, g); nuovi = []; C = K[:, 4]
    if not oggi: raise ValueError("livelli del giorno non calcolabili")
    for lv, nome in ((oggi, "g"), (mem, "m")):
        for i, j, v in tocchi(K, lv, st[nome]):
            l = lv[j]
            if nome == "m" and min(abs(y / l - 1) for y in oggi) < UNISCI: continue
            d = -v; p = l * (1 - v * ANTICIPO); t = int(K[i, 0]); q = c[c[:, 0] < t // vd.Q * vd.Q][-3100:]; su = lambda s: next((y for y in (lv if s > 0 else lv[::-1]) if (y / l - 1) * s >= OB_MIN), 0); corsa = (C[i - 1] / C[i - 1441] - 1) * v
            nuovi.append({"t": t, "d": d, "l": l, "px": p, "sl": l * (1 + v * STOP), "tp": obiettivo(lv, j, d, p), "grado": 0 if corsa < CORSA else 2 if nome == "g" else 1, "cassa": -CM, "r": None, "x": vd.dati(q, gg, l, d, nome == "g", su(d), su(v)).tolist()})
    nuovi.sort(key=lambda x: x["t"]); righe = K[1441:].tolist()
    for x in st["aperti"] + nuovi:
        for k in righe:
            if x["r"] is not None: break
            if k[0] >= x["t"]: segui(x, k)
    st["aperti"] = st["aperti"] + nuovi; return nuovi


def esito(x: dict) -> float: return float(np.clip(x["r"] / ((x["px"] - x["sl"]) * x["d"] / x["px"] + CM + CT), -1.5, 4))


# ---------------------------------------------------------------- fonti, archivio, giro quotidiano
def scarica(get, sym: str, iv: str, da: int, a: int) -> np.ndarray:
    """Candele chiuse in [da, a): [ms, O, H, L, C, volume $, acquisti a mercato $]."""
    out, t = [], da
    while t < a:
        r = get(URL, params={"symbol": sym + "USDT", "interval": iv, "startTime": t, "endTime": a - 1, "limit": 1000}, timeout=10); r.raise_for_status(); x = r.json()
        if not x: break
        out += [[float(k[i]) for i in (0, 1, 2, 3, 4, 7, 10)] for k in x]; t = int(x[-1][0]) + 1
    return np.array(out, float).reshape(-1, 7)


def continui(K: np.ndarray, da: int, a: int) -> np.ndarray:
    """Un minuto senza scambi vale la chiusura precedente."""
    n = (a - da) // M; o = np.full((n, 5), np.nan); i = ((K[:, 0] - da) // M).astype(int); o[i] = K[:, :5]; o[:, 0] = da + np.arange(n) * M; u = np.maximum.accumulate(np.where(np.isfinite(o[:, 4]), np.arange(n), 0)); c = o[u, 4]
    if not np.isfinite(c).all() or len(K) < .9 * n or K[-1, 0] < a - 10 * M: raise ValueError("candele al minuto incomplete")
    for j in range(1, 5): o[:, j] = np.where(np.isfinite(o[:, j]), o[:, j], c)
    return o


def archivio(cart: Path) -> dict:
    """Archivio dello studio più i tocchi nuovi chiusi: X, A, fine, R, V (previsione fatta prima dell'esito), mon, grado, l."""
    z = np.load(BASE); D = {k: z[k] for k in ("X", "A", "fine", "R", "V", "mon", "grado", "l")}; f = cart / "tocchi.jsonl"
    N = [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines() if r.strip()] if f.exists() else []
    if N: D = {k: np.concatenate([D[k], np.array([np.nan if r[k] is None else r[k] for r in N], D[k].dtype)]) for k in D}
    return D


def divisi(D: dict, moneta: int) -> tuple[dict, tuple]:
    k = np.nonzero(D["mon"] == moneta)[0]; k = k[np.argsort(D["A"][k], kind="stable")]; f = np.argsort(D["fine"], kind="stable"); return {c: D[c][k] for c in ("A", "fine", "R", "grado", "l")}, (D["fine"][f], D["R"][f].astype(float))


def _scrivi(f: Path, testo: bytes): t = f.with_name(f.name + ".tmp"); t.write_bytes(testo); os.replace(t, f)
def _giorno(g: int) -> str: return str(np.datetime64(g, "D"))


def modelli(cart: Path, g: int) -> dict[int, list]:
    """Modelli nati nei giorni g-7 ... g, quelli che ci sono."""
    o = {}
    for h in range(g - ULTIMI + 1, g + 1):
        f = cart / f"modello-{_giorno(h)}.json.gz"
        if f.exists(): o[h] = _leggi(str(f), f.stat().st_mtime_ns)
    return o


@lru_cache(maxsize=12)
def _leggi(f: str, _: int) -> list: return json.loads(gzip.decompress(Path(f).read_bytes()))["alberi"]


def serve(cart: Path, ora: int) -> bool:
    f = cart / "stato.json"; return not f.exists() or json.loads(f.read_text(encoding="utf-8"))["giorno"] < ora // G


def dal_vivo(N: list[dict]) -> dict:
    """Tocchi forti di BTC nati dopo la pubblicazione e già chiusi: quanti e guadagno medio (volte il rischio), favorevoli e contrari."""
    f = lambda s: [r["R"] for r in N if r["mon"] == 0 and r["grado"] == 2 and r["A"] >= DAL * GIORNO and r.get("C") is not None and (r["C"] > 0) == s]; g = lambda v: [len(v), sum(x > 0 for x in v), round(sum(v) / len(v), 3) if v else None]; return {"si": g(f(True)), "no": g(f(False))}


def giro(data_dir, ora: int | None = None, get=None, impara=addestra, log=print) -> dict | None:
    """Porta avanti il predittore di uno o più giorni completi. Ogni giorno si salva solo se è riuscito tutto; altrimenti si riprova al giro dopo."""
    if get is None:
        import requests
        get = requests.get
    cart = Path(data_dir) / DIR; ora = ora or int(time.time() * 1000); st = json.loads((cart / "stato.json").read_text(encoding="utf-8"))
    for _ in range(GIORNI_MAX):
        g = st["giorno"]
        if g >= ora // G: break
        st = json.loads(json.dumps(st)); D = archivio(cart); mo = modelli(cart, g); chiusi = []
        for i, a in enumerate(MONETE):
            s = st["monete"][a]; c = scarica(get, a, "15m", (g - MEMORIA - 11) * G, (g + 1) * G)[:, [0, 2, 3, 4, 5, 6]]; K = continui(scarica(get, a, "1m", g * G - 1441 * M, (g + 1) * G), g * G - 1441 * M, (g + 1) * G); gg = scarica(get, a, "1d", (g - 260) * G, g * G)[:, 4]
            if len(gg) < 201: raise ValueError("chiusure giornaliere incomplete")
            nuovi = giornata(s, K, c, gg, g)
            if nuovi:
                p, tu = divisi(D, i); A = np.array([x["t"] // M for x in nuovi]); me = memorie(p, tu, A, [x["grado"] for x in nuovi], [x["l"] for x in nuovi]); X = np.c_[[x["x"] for x in nuovi], me]; v = np.mean([prevedi(m, X) for m in mo.values()], 0) if len(mo) == ULTIMI else [None] * len(X); k = correzione(D["V"], D["R"], D["fine"], D["mon"], i, g * GIORNO)
                for x, r, y in zip(nuovi, X, v): x["x"] = [float(f"{u:.5g}") for u in r]; x["V"] = None if y is None else float(y); x["C"] = None if y is None or not k else k[0] + k[1] * float(y) + k[2]
            for x in s["aperti"]:
                if x["r"] is not None: chiusi.append({"A": x["t"] // M, "fine": x["uscita"] // M, "mon": i, "grado": x["grado"], "l": x["l"], "d": x["d"], "R": round(esito(x), 5), "V": x["V"], "C": x["C"], "X": x["x"]})
            s["aperti"] = [x for x in s["aperti"] if x["r"] is None]
        f = cart / "tocchi.jsonl"; vecchi = f.read_text(encoding="utf-8") if f.exists() else ""; chiusi.sort(key=lambda r: (r["fine"], r["A"])); testo = vecchi + "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in chiusi)
        if chiusi: D = {k: np.concatenate([D[k], np.array([np.nan if r[k] is None else r[k] for r in chiusi], D[k].dtype)]) for k in D}
        g += 1; k = D["fine"] < g * GIORNO; al = impara(D["X"][k], D["R"][k], g % 9973); st.update(giorno=g, tocchi=int(k.sum()), **riassunto(D, g), dal_vivo=dal_vivo([json.loads(r) for r in testo.splitlines()]))
        _scrivi(cart / f"modello-{_giorno(g)}.json.gz", gzip.compress(json.dumps({"giorno": _giorno(g), "tocchi": int(k.sum()), "alberi": al}, separators=(",", ":")).encode(), 9, mtime=0)); _scrivi(f, testo.encode()); _scrivi(cart / "stato.json", json.dumps(st, separators=(",", ":")).encode())
        for x in cart.glob("modello-*.json.gz"):
            if x.name < f"modello-{_giorno(g - ULTIMI)}": x.unlink()
        log(f"[predittore] {_giorno(g)}: {len(chiusi)} tocchi chiusi, modello su {int(k.sum())} tocchi")
    return st


def riassunto(D: dict, g: int) -> dict:
    """Quello che serve alla previsione dal vivo su BTC per tutto il giorno g: correzione e memoria degli errori a mezzanotte."""
    m = g * GIORNO; p, tu = divisi(D, 0); k = correzione(D["V"], D["R"], D["fine"], D["mon"], 0, m); q = memorie(p, tu, [m] * 3, [0, 1, 2], [1.] * 3); r = (p["A"] >= m - STESSO * GIORNO) & (p["A"] < m) & (p["fine"] < m)
    return {"corr": k and [round(x, 6) for x in k], "gradi": q[:, :2].round(5).tolist(), "tutte": round(float(q[0, 2]), 5), "livelli": [[round(float(a), 1), round(float(b), 3)] for a, b in zip(p["l"][r], p["R"][r])]}


# ---------------------------------------------------------------- previsione dal vivo (solo numpy)
def carica(data_dir, ora: int) -> tuple[dict, list] | None:
    """(stato, modelli) se aggiornati da non più di tre giorni; altrimenti None."""
    cart = Path(data_dir) / DIR; f = cart / "stato.json"
    if not f.exists(): return None
    st = json.loads(f.read_text(encoding="utf-8")); mo = modelli(cart, st["giorno"]); return (st, list(mo.values())) if len(mo) == ULTIMI and st.get("corr") and ora // G - st["giorno"] <= VECCHIO else None


def previsione(P: tuple, x69: np.ndarray, l: float, giorno: bool) -> float:
    st, mo = P; g = 0 if x69[2] < CORSA else 2 if giorno else 1; u = [r for y, r in st["livelli"] if abs(y / l - 1) <= VICINO]; X = np.r_[x69, st["gradi"][g], st["tutte"], u[-1] if u else 0.]; a, b, s = st["corr"]; return a + b * float(np.mean([prevedi(m, X)[0] for m in mo])) + s


def voti(L: list[dict], c: np.ndarray, gg: np.ndarray, px: float, ora: int, data_dir=None, raggio: float = .15) -> dict | None:
    """Aggiunge x["voto"] (previsione corretta, in volte il rischio) ai livelli vicini: il risultato atteso se il tocco avvenisse adesso. Senza modelli recenti: nessun voto e None.
    Restituisce che cosa mostrare in pagina: giorno del modello, tocchi usati, esiti dal vivo."""
    if data_dir is None: from .data import DATA_DIR as data_dir
    P = carica(data_dir, ora)
    if P is None: return None
    vd.voti(L, c, gg, px, raggio, lambda x, l, giorno: previsione(P, x, l, giorno)); return {k: P[0].get(k) for k in ("giorno", "tocchi", "dal_vivo")}


if __name__ == "__main__":
    from .data import DATA_DIR
    adesso = int(time.time() * 1000)
    if sys.argv[1:] == ["serve"]: sys.exit(0 if serve(Path(DATA_DIR) / DIR, adesso) else 1)
    giro(DATA_DIR, adesso)
