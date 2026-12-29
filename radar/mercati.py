"""Mercati (29/12/2026, richiesta dell'utente): screener orario di circa 55 mercati, voce «Mercati». Regole nostre; studio e criteri in research/mercati/ (PREREG.md, RISULTATI.md).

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

B, FILE, SEME, ORA, G = "https://data-api.binance.vision/api/v3/", "mercati.json", Path(__file__).with_name("mercati_seme.json"), 3_600_000, 86_400_000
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
