"""Mercati (29/12/2026, richiesta dell'utente): screener orario, scheda «Mercati» dello Scanner: le 45 crypto più scambiate, le principali, 12 fra azioni, indici e oro, più le monete dello Scanner. Regole nostre; studio e criteri in research/mercati/ (PREREG.md, RISULTATI.md).

Per ogni mercato, da candele CHIUSE: variazioni vere a 24 ore, 7 e 30 giorni, tendenza di fondo, fase, range, ritracciamento, forza contro BTC, livelli vicini e fascia probabile.
Impara da solo: ogni mezzanotte UTC fotografa le misure, controlla com'è andata dopo 1 e 7 giorni e aggiorna le frequenze («su 100 casi così, quante volte è salito»). Una misura
conta solo se negli ultimi 12 mesi le sue previsioni, fatte prima dell'esito, hanno sbagliato meno della frequenza media; se no la pagina scrive che non aiuta.
INFORMAZIONE, non segnale: nessun ordine, nessun avviso, W3.2 e Infraday non cambiano. Un dato che manca resta None e la pagina lo dice; un mercato non letto compare fra gli errori.
Fonte: data-api.binance.vision (spot). Azioni, indici e oro sono i token quotati su Binance: seguono il titolo, ma non sono il titolo."""
from __future__ import annotations
import json, os, re, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from . import diario_range

B, ORA, G = "https://data-api.binance.vision/api/v3/", 3_600_000, 86_400_000
DATI = Path(__file__).resolve().parents[1] / "data"
STATO, VISTA, DIARIO, STORIA, SEME = "mercati.json", "mercati_ora.json", "mercati_diario.json", Path(__file__).with_name("mercati_diario_storia.json"), Path(__file__).with_name("mercati_seme.json")   # stato: ciò che ha imparato, una volta al giorno; vista: la fotografia oraria per il sito, fuori dal repository
FISSE = ("BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "SUI", "HYPE", "XLM")
AZIONI = {"SPYB": "S&P 500", "QQQB": "Nasdaq 100", "NVDAB": "Nvidia", "TSLAB": "Tesla", "AAPLB": "Apple", "METAB": "Meta", "MSFTB": "Microsoft", "GOOGLB": "Alphabet", "AMZNB": "Amazon", "MSTRB": "Strategy", "COINB": "Coinbase", "PAXG": "Oro"}
QUANTE, ETA, VOL_MIN = 45, 200, .006                       # crypto in elenco; giorni minimi di storia; volatilità giornaliera sotto cui è una moneta stabile
STABILI = re.compile(r"^(USD|EUR|GBP|AUD|TRY|BRL|DAI|TUSD|FDUSD|PAX$|PAXG|XAUT|BUSD|SUSD|RLUSD|XUSD|RWUSD|BFUSD|AEUR|EURI|UST$|USTC|FRAX$|U$|WBTC|WBETH|BNSOL|BETH|WSTETH|CDCETH)")
CON_B = {"AMB", "ARB", "BB", "BNB", "BOB", "CKB", "DGB", "MOB", "PHB", "SHIB", "TRB", "VIB", "YB"}   # crypto che finiscono per B; le altre sono azioni in versione token
FINESTRE, RITARDO, BORDO = (336, 240, 168, 120, 72), 12, .10    # range: ore, la più lunga che regge; le ultime 12 ore stanno fuori, così una rottura si vede
MISURE = {"tendenza": ("su", "incerta", "giu"), "fase": ("su", "giu", "passaggio", "laterale"), "range": ("sopra", "alto", "centro", "basso", "sotto", "nessuno"),
          "ritracciamento": ("su_lieve", "su_medio", "su_profondo", "giu_lieve", "giu_medio", "giu_profondo", "nessuno"), "forza": ("forte", "media", "debole")}
ORIZZONTI, FASCE, LAMBDA, FRENO = (1, 7), (7, 30), .5 ** (1 / 365), 1000      # giorni; dimezzamento del peso in un anno; casi «medi» aggiunti a ogni classe
PASSO, LARGO, RECUPERO, PAGELLA, CASI_MIN = .1, 8.0, 6, 365, 300              # istogramma dei movimenti in volte la volatilità; giorni recuperabili; giorni della pagella


# ---------------------------------------------------------------- misure (pure). h: candele orarie chiuse, d: giornaliere chiuse; righe [ms, apertura, massimo, minimo, chiusura, volume $]
def var(h, ore: int) -> float | None:
    """Variazione vera su `ore` ore: chiusura di adesso contro la chiusura di `ore` ore fa, solo se le candele ci sono tutte."""
    return float(h[-1, 4] / h[-1 - ore, 4] - 1) if len(h) > ore and h[-1, 0] - h[-1 - ore, 0] == ore * ORA else None


def tendenza(d, px: float) -> dict:
    """Come il regime di W3.2: prezzo contro EMA 21 e SMA 40 delle settimane chiuse (domenica UTC)."""
    c = d[(d[:, 0] // G + 4) % 7 == 0, 4]
    if len(c) < 41: return {"v": None, "ema21": None, "sma40": None}
    e = c[:21].mean()
    for x in c[21:]: e += (x - e) * 2 / 22
    s = c[-40:].mean(); return {"v": "su" if px > max(e, s) else "giu" if px < min(e, s) else "incerta", "ema21": float(e), "sma40": float(s)}


def fase(d, n: int = 14) -> dict:
    """ADX e linee direzionali di Wilder a 14 giorni, con le soglie dei manuali: 25 e 20."""
    if len(d) < 4 * n: return {"v": None, "adx": None}
    H, L, C = d[-250:, 2], d[-250:, 3], d[-250:, 4]; pc = C[:-1]; tr = np.maximum(H[1:], pc) - np.minimum(L[1:], pc); su, giu = np.diff(H), -np.diff(L)
    x = np.c_[tr, np.where((su > giu) & (su > 0), su, 0), np.where((giu > su) & (giu > 0), giu, 0)]; s = x[:n].sum(0); dx = []
    for i in range(n - 1, len(x)):
        if i >= n: s = s - s / n + x[i]
        p, m = s[1], s[2]; dx.append(100 * abs(p - m) / max(p + m, 1e-12))
    a = float(np.mean(dx[:n]))
    for y in dx[n:]: a += (y - a) / n
    return {"v": ("su" if p > m else "giu") if a >= 25 else "laterale" if a < 20 else "passaggio", "adx": round(a, 1)}


def _visite(x) -> int:
    """Volte distinte in cui la condizione è vera, a distanza di almeno 12 ore."""
    n, u = 0, -99
    for i in np.flatnonzero(x):
        if i - u >= 12: n += 1
        u = i
    return n


def range_(h, px: float) -> dict:
    """La finestra più lunga (3-14 giorni) in cui il prezzo è rimbalzato fra due bordi. Bordi: 97° percentile dei massimi e 3° dei minimi. Servono due visite distinte per bordo,
    quattro passaggi dal centro, poca pendenza e ampiezza fra 4 volte l'escursione oraria e il 30%."""
    for n in FINESTRE:
        w = h[-n - RITARDO:-RITARDO]
        if len(w) < n: continue
        t, b = np.quantile(w[:, 2], .97), np.quantile(w[:, 3], .03); a = t - b; C = w[:, 4]
        if not 4 * (w[:, 2] - w[:, 3]).mean() <= a <= .30 * b or abs(C[-n // 3:].mean() - C[:n // 3].mean()) > .35 * a: continue
        if (np.diff(np.sign(C - (t + b) / 2)) != 0).sum() < 4 or _visite(w[:, 2] >= t - BORDO * a) < 2 or _visite(w[:, 3] <= b + BORDO * a) < 2: continue
        q = float((px - b) / a)
        return {"v": "sopra" if q > 1 else "sotto" if q < 0 else "alto" if q > .75 else "basso" if q < .25 else "centro", "alto": float(t), "basso": float(b), "pos": round(q, 3), "ore": n, "dal": int(w[0, 0])}
    return {"v": "nessuno"}


def ritracciamento(h, px: float) -> dict:
    """Quanto del movimento di 30 giorni è stato ripreso, nel verso della media a 200 candele da 4 ore."""
    if len(h) < 800: return {"v": None}
    d = 1 if px > h[-800:, 4][3::4].mean() else -1; w = h[-720:]; i = int(np.argmin(w[:, 3]) if d > 0 else np.argmax(w[:, 2])); z = w[i:]
    da = float(w[i, 3] if d > 0 else w[i, 2]); a = float(z[:, 2].max() if d > 0 else z[:, 3].min()); m = (a - da) * d; esc = (w[:, 2] - w[:, 3]).mean()
    if m < 12 * esc: return {"v": "nessuno"}
    q = float((a - px) * d / m); return {"v": ("su_" if d > 0 else "giu_") + ("lieve" if q < .382 else "medio" if q < .618 else "profondo"), "da": da, "a": a, "quota": round(q, 3)}


def volatilita(d) -> float | None:
    """Volatilità giornaliera, come radar/cone.py: metà ultimi 30 giorni, metà ultimo anno (almeno 180 giorni)."""
    r = np.diff(np.log(d[-366:, 4])) ** 2; return float(np.sqrt(.5 * r[-30:].mean() + .5 * r.mean())) if len(r) >= 180 else None


def misura(h, d) -> dict | None:
    """Tutte le misure di un mercato alla chiusura dell'ultima ora; `forza` si aggiunge con tutto l'elenco (forze)."""
    if len(h) < 100: return None
    px = float(h[-1, 4]); return {"px": px, "g1": var(h, 24), "g7": var(h, 168), "g30": var(h, 720), "tendenza": tendenza(d, px), "fase": fase(d), "range": range_(h, px), "ritracciamento": ritracciamento(h, px), "vol": volatilita(d), "scambi": float(h[-24:, 5].sum())}


def forze(M: dict) -> None:
    """Rendimento a 7 giorni contro BTC, in tre gruppi uguali. Solo crypto; BTC non si confronta con sé stesso."""
    b = (M.get("BTC") or {}).get("g7"); r = {a: m["g7"] - b for a, m in M.items() if a != "BTC" and a not in AZIONI and m["g7"] is not None} if b is not None else {}; o = sorted(r, key=lambda a: -r[a]); n = len(o)
    for a, m in M.items(): m["forza"] = {"v": None if a not in r else "forte" if o.index(a) < n / 3 else "debole" if o.index(a) >= 2 * n / 3 else "media", "contro_btc": r.get(a)}


def forze_altre(X: dict, M: dict) -> None:
    """Forza delle monete fuori elenco: il posto che avrebbero fra quelle dell'elenco, che non cambiano."""
    b = (M.get("BTC") or {}).get("g7"); L = [m["forza"]["contro_btc"] for m in M.values() if m["forza"]["contro_btc"] is not None]; n = len(L)
    for m in X.values():
        x = m["g7"] - b if b is not None and m["g7"] is not None else None; i = sum(y > x for y in L) if x is not None else 0
        m["forza"] = {"v": None if x is None or not n else "forte" if i < n / 3 else "debole" if i >= 2 * n / 3 else "media", "contro_btc": x}


# ---------------------------------------------------------------- apprendimento (puro, un giorno alla volta)
def vuoto() -> dict:
    nb = round(2 * LARGO / PASSO)
    return {"versione": 1, "giorno": None, "conti": {f"{m}|{o}": {c: [0.0, 0.0] for c in v} for m, v in MISURE.items() for o in ORIZZONTI}, "base": {str(o): [0.0, 0.0] for o in ORIZZONTI},
            "mosse": {str(o): [0.0] * nb for o in FASCE}, "foto": {}, "pagella": {f"{m}|{o}": [] for m in MISURE for o in ORIZZONTI}, "coperture": {str(o): [] for o in FASCE}}


def media(st: dict, o: int) -> float: u, n = st["base"][str(o)]; return (u + 50) / (n + 100)


def prob(st: dict, m: str, c: str | None, o: int) -> float:
    """Frequenza di salita per la classe, tirata verso la media finché i casi sono pochi."""
    p = media(st, o)
    if c is None: return p
    u, n = st["conti"][f"{m}|{o}"][c]; return (u + FRENO * p) / (n + FRENO)


def quantile(st: dict, o: int, q: float) -> float | None:
    """Quantile dei movimenti a `o` giorni in volte la volatilità, dall'istogramma."""
    v = np.array(st["mosse"][str(o)]); s = v.sum()
    if s < CASI_MIN: return None
    c = np.cumsum(v) / s; i = int(np.searchsorted(c, q)); a = c[i - 1] if i else 0.0
    return float(-LARGO + PASSO * (i + (q - a) / max(c[i] - a, 1e-12)))


def fascia(st: dict, px: float, vol: float | None, o: int) -> list[float] | None:
    q = [quantile(st, o, x) for x in (.1, .9)]
    return None if vol is None or q[0] is None else [px * float(np.exp(x * vol * o ** .5)) for x in q]


def matura(st: dict, g: int, prezzi: dict) -> None:
    """Alla mezzanotte del giorno g: chiude le previsioni di 1, 7 e 30 giorni fa. Prima si dà il voto (con le frequenze di allora, salvate nella foto), poi si impara."""
    for t in (*st["conti"].values(), st["base"]):
        for c in t: t[c] = [x * LAMBDA for x in t[c]]
    for o in FASCE: st["mosse"][str(o)] = [x * LAMBDA for x in st["mosse"][str(o)]]
    for o in ORIZZONTI:
        f = st["foto"].get(str(g - o))
        if not f: continue
        es = [(r, float(prezzi[a] > r["px"])) for a, r in f["m"].items() if prezzi.get(a)]
        if not es: continue
        for m in MISURE:
            k = f"{m}|{o}"; p0 = f["p"][k][""]; v = [(p0 - y) ** 2 - (f["p"][k].get(r[m] or "", p0) - y) ** 2 for r, y in es]; st["pagella"][k] = (st["pagella"][k] + [[g, float(np.mean(v))]])[-PAGELLA:]
            for r, y in es:
                if r[m]: c = st["conti"][k][r[m]]; c[0] += y; c[1] += 1
        b = st["base"][str(o)]; b[0] += sum(y for _, y in es); b[1] += len(es)
    for o in FASCE:
        f = st["foto"].get(str(g - o)); es = [(r, float(np.log(prezzi[a] / r["px"])) / (r["vol"] * o ** .5)) for a, r in f["m"].items() if prezzi.get(a) and r["vol"]] if f else []
        if not es: continue
        q = f["q"][str(o)]
        if q: st["coperture"][str(o)] = (st["coperture"][str(o)] + [[g, sum(q[0] <= z <= q[1] for _, z in es), len(es)]])[-PAGELLA:]
        for _, z in es: st["mosse"][str(o)][min(max(int((z + LARGO) / PASSO), 0), len(st["mosse"][str(o)]) - 1)] += 1


def fotografa(st: dict, g: int, M: dict) -> None:
    """Misure delle crypto alla mezzanotte del giorno g e frequenze note in quel momento."""
    st["foto"][str(g)] = {"m": {a: {"px": x["px"], "vol": x["vol"], **{m: x[m]["v"] for m in MISURE}} for a, x in M.items() if a not in AZIONI},
                          "p": {f"{m}|{o}": {"": media(st, o), **{c: prob(st, m, c, o) for c in v}} for m, v in MISURE.items() for o in ORIZZONTI},
                          "q": {str(o): [quantile(st, o, .1), quantile(st, o, .9)] if quantile(st, o, .1) is not None else None for o in FASCE}}
    st["foto"] = {k: v for k, v in st["foto"].items() if int(k) > g - max(FASCE) - 1}; st["giorno"] = g


def voto(righe: list, blocco: int = 28, giri: int = 2000) -> dict:
    """Pagella di una misura: guadagno medio sulla frequenza media (errore di Brier) e quota di ricampionamenti a blocchi in cui resta positivo. Aiuta solo con almeno 180 giorni e il 99%."""
    v = np.array([x[1] for x in righe], float); n = len(v)
    if n < 180: return {"giorni": n, "guadagno": None, "sicuro": None, "aiuta": False}
    r = np.random.default_rng(7); i = (r.integers(0, n, (giri, -(-n // blocco)))[:, :, None] + np.arange(blocco)).reshape(giri, -1)[:, :n] % n; s = float((v[i].mean(1) > 0).mean())
    return {"giorni": n, "guadagno": float(v.mean()), "sicuro": round(s, 3), "aiuta": bool(v.mean() > 0 and s >= .99)}


# ---------------------------------------------------------------- dal vivo
def esclusa(b: str) -> bool:
    """Monete stabili, copie di altre monete, token a leva e azioni: fuori dall'elenco delle crypto."""
    return bool(STABILI.match(b)) or (b.endswith(("UP", "DOWN", "BULL", "BEAR")) and b not in ("JUP", "SYRUP")) or (b.endswith("B") and b not in CON_B)


def leggi(s, via: str, **p):
    for k in range(4):
        r = s.get(B + via, params=p, timeout=20)
        if r.status_code not in (418, 429): break
        time.sleep(min(int(r.headers.get("Retry-After", 5)), 20))
    r.raise_for_status(); return r.json()


def candele(s, a: str, iv: str, ora: int):
    """Ultime candele CHIUSE, al massimo 1000."""
    x = np.array([[float(k[i]) for i in (0, 1, 2, 3, 4, 7)] for k in leggi(s, "klines", symbol=a + "USDT", interval=iv, limit=1000)], float).reshape(-1, 6)
    return x[x[:, 0] + (ORA if iv == "1h" else G) <= ora]


def scambiate(D: dict, g: int) -> list[str]:
    """Le 45 crypto con più scambi nei 30 giorni prima del giorno g, come nello studio."""
    v = {}
    for a, d in D.items():
        d = d[d[:, 0] < g * G]; u = d[d[:, 0] >= (g - 30) * G]
        if len(d) >= ETA and len(u) >= 26 and np.diff(np.log(u[:, 4])).std(ddof=1) > VOL_MIN: v[a] = u[:, 5].mean()
    return sorted(v, key=lambda a: -v[a])[:QUANTE]


def dello_scanner(cart: Path, s, ora: int, gia) -> tuple[dict, dict]:
    """Monete dello Scanner settimanale (data/scanner.json) fuori dall'elenco: (misure, candele orarie). Si leggono e si descrivono, NON entrano in ciò che si impara.
    Una sigla può indicare due monete diverse: si tiene solo se la chiusura di domenica coincide (1%). Chi non ha una coppia attiva resta con il prezzo di domenica, dichiarato in pagina."""
    try:
        sc = json.loads((cart / "scanner.json").read_text(encoding="utf-8")); sc = sc.get("scanner", sc); dom = int((np.datetime64(sc["settimana"]) - np.datetime64("1970-01-01")).astype(int)); ult = {r["t"]: r.get("ult") for r in sc["righe"]}
        c = {x["symbol"] for x in leggi(s, "ticker/price")}; nomi = [a for a, p in ult.items() if p and a not in gia and a + "USDT" in c and not esclusa(a)]
    except Exception as e:  # noqa: BLE001
        print(f"[mercati] monete dello Scanner non lette: {e!r}"); return {}, {}
    D, _ = tutte(lambda a: candele(s, a, "1d", ora), nomi); D = {a: d for a, d in D.items() if len(x := d[d[:, 0] == dom * G, 4]) and abs(x[0] / ult[a] - 1) <= .01}
    H, _ = tutte(lambda a: candele(s, a, "1h", ora), D); H = {a: h for a, h in H.items() if len(h) and h[-1, 0] == ora // ORA * ORA - ORA}
    return {a: m for a in H if (m := misura(H[a], D[a]))}, H


def tutte(f, nomi, n: int = 8) -> tuple[dict, list]:
    """f su ogni nome, in parallelo: (riusciti, falliti). Un mercato che non risponde non ferma gli altri."""
    def g(a):
        try: return a, f(a)
        except Exception as e:  # noqa: BLE001
            print(f"[mercati] {a}: {e!r}"); return a, None
    with ThreadPoolExecutor(n) as ex: r = dict(ex.map(g, nomi))
    return {a: x for a, x in r.items() if x is not None}, [a for a, x in r.items() if x is None]


def impara(st: dict, oggi: int, H: dict, D: dict, altre) -> int:
    """Porta l'apprendimento alla mezzanotte di oggi, recuperando fino a RECUPERO giorni saltati. `altre(nomi)` dà le giornaliere delle monete uscite dall'elenco. Restituisce i giorni persi."""
    da = max(st["giorno"] + 1, oggi - RECUPERO + 1); persi = da - st["giorno"] - 1; gg = range(da, oggi + 1)
    if not gg: return 0
    manca = {a for g in gg for o in (*ORIZZONTI, *FASCE) for a in st["foto"].get(str(g - o), {"m": {}})["m"]} - set(D); X = {**D, **(altre(sorted(manca)) if manca else {})}
    for g in gg:
        pr = {a: float(d[i, 4]) for a, d in X.items() if (i := int(np.searchsorted(d[:, 0], (g - 1) * G))) < len(d) and d[i, 0] == (g - 1) * G}
        M = {}
        for a in st["lista"]["monete"]:
            h, d = (x[a][x[a][:, 0] < g * G] if a in x else None for x in (H, D))
            if h is not None and d is not None and len(h) and h[-1, 0] == g * G - ORA and (m := misura(h, d)): M[a] = m
        forze(M); matura(st, g, pr); fotografa(st, g, M)
    st["persi"] = st.get("persi", 0) + persi; return persi


def _tondo(x, n: int = 6):
    if isinstance(x, dict): return {k: _tondo(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [_tondo(v, n) for v in x]
    return float(f"{x:.{n}g}") if isinstance(x, (float, np.floating)) else int(x) if isinstance(x, np.integer) else x


def vista(st: dict, M: dict, H: dict, ora: int, errori: list) -> dict:
    """Quello che serve alla pagina. La fascia e le frequenze valgono solo per le crypto: sulle azioni non sono state verificate."""
    R = []
    for a, m in M.items():
        z, w = a in AZIONI, H[a][-720:]
        R.append({"a": a, "nome": AZIONI.get(a), "azione": z, "elenco": a in st["lista"]["monete"], **m, "fascia": {str(o): None if z else fascia(st, m["px"], m["vol"], o) for o in FASCE},
                  "max30": float(w[:, 2].max()) if len(w) == 720 else None, "min30": float(w[:, 3].min()) if len(w) == 720 else None})
    R.sort(key=lambda r: (r["azione"], -r["scambi"])); o = {str(k): v[-PAGELLA:] for k, v in st["coperture"].items()}
    return _tondo({"aggiornato": ora // ORA * ORA, "mercati": R, "errori": sorted(errori), "lista": st["lista"]["lunedi"], "avvio": st["avvio"], "giorno": st["giorno"], "persi": st.get("persi", 0),
                   "media": {str(k): media(st, k) for k in ORIZZONTI}, "classi": {f"{m}|{k}": {c: [prob(st, m, c, k), st["conti"][f"{m}|{k}"][c][1]] for c in v} for m, v in MISURE.items() for k in ORIZZONTI},
                   "voti": {k: voto(v[-PAGELLA:]) for k, v in st["pagella"].items()}, "coperture": {k: [sum(x[1] for x in v) / max(sum(x[2] for x in v), 1), len(v)] for k, v in o.items()},
                   "dal_vivo": sum(1 for x in st["pagella"]["tendenza|1"] if x[0] > st["avvio"]), "grafici": {a: H[a][-720:, 4][3::4].tolist() for a in M}})


def salva(o: dict, f: Path) -> None:
    t = f.with_name(f.name + ".tmp"); t.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); os.replace(t, f)


def diario(cart: Path, H: dict, elenco: list, ora: int, leggi_h) -> dict | None:
    """Diario dei range (radar/diario_range.py): legge, aggiorna e salva data/mercati_diario.json. Se non riesce la pagina lo dichiara e il resto va avanti."""
    try:
        f = cart / DIARIO; prima = f.read_text(encoding="utf-8") if f.exists() else "{}"; st = diario_range.aggiorna(json.loads(prima), H, ora // ORA * ORA, range_, set(elenco), leggi_h); salva(_tondo(st, 8), f)
        return _tondo(diario_range.vista(st, ora, json.loads(STORIA.read_text(encoding="utf-8")) if STORIA.exists() else None))
    except Exception as e:  # noqa: BLE001
        print(f"[mercati] diario dei range non aggiornato: {e!r}"); return None


def main(cart: Path = DATI, ora: int | None = None, s=None) -> int:
    if s is None:
        import requests
        s = requests.Session(); s.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=8))
    ora = ora or int(time.time() * 1000); oggi = ora // G; f = cart / STATO; st = json.loads((f if f.exists() else SEME).read_text(encoding="utf-8")); prima = (st["giorno"], st["lista"]["lunedi"])
    giorni = lambda nomi: tutte(lambda a: candele(s, a, "1d", ora), nomi)[0]
    D, lun = {}, oggi - (oggi + 3) % 7                      # lunedì UTC di questa settimana
    if st["lista"]["lunedi"] < lun:
        vive = {x["baseAsset"] for x in leggi(s, "exchangeInfo", permissions="SPOT")["symbols"] if x["quoteAsset"] == "USDT" and x["status"] == "TRADING"}
        v = sorted(((float(x["quoteVolume"]), x["symbol"][:-4]) for x in leggi(s, "ticker/24hr") if x["symbol"].endswith("USDT") and x["symbol"][:-4] in vive and not esclusa(x["symbol"][:-4])), reverse=True)
        D = giorni(sorted({a for _, a in v[:110]} | (set(st["lista"]["monete"]) & vive))); L = scambiate(D, lun)
        if len(L) == QUANTE: st["lista"] = {"lunedi": lun, "monete": L}
    nomi = list(dict.fromkeys([*st["lista"]["monete"], *FISSE, *AZIONI])); D.update(giorni([a for a in nomi if a not in D])); H, _ = tutte(lambda a: candele(s, a, "1h", ora), nomi)
    persi = impara(st, oggi, H, D, giorni); M = {}
    for a in nomi:
        if a in H and a in D and len(H[a]) and H[a][-1, 0] == ora // ORA * ORA - ORA and (m := misura(H[a], D[a])): M[a] = m
    if "BTC" not in M or len(M) < len(nomi) / 2: print(f"[mercati] solo {len(M)} mercati su {len(nomi)}: tengo lo stato di prima"); return 1
    forze(M)
    if (st["giorno"], st["lista"]["lunedi"]) != prima: salva(_tondo(st, 7), f)
    X, HX = dello_scanner(cart, s, ora, nomi); forze_altre(X, M)
    v = vista(st, {**M, **X}, {**H, **HX}, ora, [a for a in nomi if a not in M]); v["diario"] = diario(cart, {a: h for a, h in {**H, **HX}.items() if a in M or a in X}, st["lista"]["monete"], ora, lambda n: tutte(lambda a: candele(s, a, "1h", ora), n)[0])
    salva(v, cart / VISTA)
    print(f"[mercati] {len(M)} mercati su {len(nomi)}, più {len(X)} monete dello Scanner, imparato fino al giorno {st['giorno']}, giorni persi {persi}"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
