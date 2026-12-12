"""Registro delle previsioni di breve termine dal vivo (data/previsioni_breve.json) con l'esito di ciascuna alla scadenza.

Solo registro: nessun avviso Telegram, nessun effetto su W3.2. Serve a sapere se le previsioni di breve «funzionano e sono giuste»
sui dati veri, non sul backtest (lezione 147: il bias dell'ALC indovina circa il 48%). report["previsioni_breve"] = giro(...).

FONTI. Ogni previsione ha un campo `fonte`: oggi "alc" (radar/alc.py, report["alc"]); una fonte nuova si aggiunge con una funzione
in FONTI che legge il report e restituisce le previsioni nello stesso formato (nessun cambio di struttura del file né del
riepilogo). Tipi di previsione e campi propri (oltre a fonte, asset, tipo, oriz, t0, prezzo, atr, scad):
  "direzione"  dir (+1 / −1), soglia (mossa minima in prezzo), p_up e score (facoltativi). Esito alla chiusura della candela che
               finisce a `scad`: «giusta» se la mossa dal prezzo di partenza ha il segno di dir, «sbagliata» se opposto,
               «piatta» se |mossa| < soglia (esclusa dalla percentuale, contata a parte).
  "percorso"   dir, target, inv; sweep, n1, n2 facoltativi (servono solo a ridisegnarlo). Esito: «toccato» se una candela tocca il
               target prima che una tocchi l'invalidazione e prima di `scad`; «invalidato» se l'invalidazione arriva prima (anche
               nella stessa candela del target: regola prudente, come lo stop prima del target del PREREG); «scaduto» altrimenti.
  "cono"       lo, hi (e centro). Esito alla chiusura della candela che finisce a `scad`: «dentro» se lo ≤ chiusura ≤ hi,
               altrimenti «fuori»; con `lati` (fonte "cono_b2") «sopra» se chiusura > hi e «sotto» se chiusura < lo.
  Quando i dati per decidere non ci sono più (buco nelle candele o finestra delle candele passata): «non verificabile», escluso.

REGOLE DELLA FONTE "alc" (PREREG di research/alc, misure P e PA, adattate al giro orario):
- una «finestra» ogni 3 ore per asset: si registra al primo giro con t0 ≥ finestra precedente + 3 ore, qualunque cosa dica l'ALC
  (campionamento fisso come «indici multipli di 12» del PREREG: nessuna scelta dei momenti in base al segnale). Un giro ripetuto
  nella stessa finestra non registra niente (nessun doppione);
- t0 = chiusura dell'ultima candela 15m chiusa dell'ALC, prezzo = la sua chiusura, ATR(14) 15m dell'ALC;
- direzione: solo se Bias ≠ NEUTRAL (|score| ≥ 20, cioè P↑ ≥ 60% o ≤ 40%); orizzonte 12 candele 15m = 3 ore; esito = segno di
  c[i+12] − c[i], «piatta» sotto 0,25 ATR (stessa regola dell'Auto-learn e del PREREG);
- percorso: target del percorso tratteggiato; scadenza = 1,5 × il tempo stimato (min 4 candele, come Engine.paths e il PREREG);
  invalidazione = lo «scenario opposto» del PREREG (stessa distanza del target dall'altra parte) oppure, se il percorso prevede
  prima uno sweep contrario, mezzo ATR oltre lo sweep quando è più lontano;
- cono: il cono disegnato dall'ALC (0,5 ATR × √candele attorno al percorso) a 3 ore: centro = percorso a 12 candele.

NESSUN LOOK-AHEAD: per decidere si usano solo candele 15m chiuse (apertura + 15 min ≤ now) aperte da t0 in poi. Le candele sono
quelle che l'ALC ha già scaricato nel giro (report["alc"]["asset"][A]["candele"], 5 giorni): nessuna fonte nuova.

FILE: solo aggiunte; a ogni giro si scrivono gli esiti nuovi. Oltre GIORNI_TENUTA giorni (o oltre TETTO previsioni) le più vecchie
escono dal file e i loro conteggi passano in "archivio" (il «totale» del riepilogo resta intero). Scrittura atomica.

REGOLE DELLA FONTE "cono_b2" (cono calibrato della lezione 148, radar/cono_breve.py → report["breve"]["cono"]):
- per asset e orizzonte H = 1, 4, 24 ore una previsione ogni H ore (finestra propria per orizzonte, chiave fonte|asset|H): campioni
  che non si sovrappongono, quindi conteggi e intervalli onesti; si registra il cono dell'ultima ora chiusa (t0 = sua chiusura,
  al massimo un'ora prima del giro), qualunque cosa dica;
- lo, centro, hi = prezzo · exp(scarto log del quantile 10/50/90). Prezzo = chiusura della candela 15m dell'ALC che finisce a t0,
  cioè la stessa serie che decide l'esito (perp; il cono di breve è calcolato sulle candele spot e la base fra i due mercati
  sposterebbe la copertura); se manca, la chiusura spot del cono;
- campi propri: regime (0 basso, 1 medio, 2 alto), agitata (ρ oltre il 95° percentile storico o |r1z| ≥ 3), lati = 1;
- riepilogo a parte (riepilogo_cono): copertura totale e per regime (basso, medio, alto, agitata) a 7, 30 e 90 giorni, code sopra e
  sotto, e il campo `revisione` (lezione 148: copertura a 90 giorni fuori da 74–86% o una coda oltre il 14%, nelle celle asset ×
  orizzonte con almeno MIN_REVISIONE esiti). Solo dato: nessun avviso, nessuna modifica ai quantili (servirebbe un nuovo PREREG);
- tenuta corta (GIORNI_TENUTA_FONTE): le previsioni uscite dal file passano nei conteggi per giorno UTC dell'esito ("giorni",
  GIORNI_CONTEGGI giorni) e nell'archivio, così il file resta piccolo anche con 62 previsioni al giorno.

Uso da radar/cli.py, dopo report["alc"] = ...:
  report["previsioni_breve"] = _soft("registro delle previsioni di breve", lambda: mod("previsioni_breve").giro(report, DATA_DIR, now))
"""
from __future__ import annotations

import datetime as _dt
import json
import math
import os
from pathlib import Path

FILE = "previsioni_breve.json"
VERSIONE = 1
BARRA = 900                    # candele 15m (secondi)
FINESTRA_ALC = 3 * 3600        # una previsione ALC ogni 3 ore per asset
ORIZZONTE_DIR = 12             # candele 15m = 3 ore (PREREG: H = 12)
FILTRO_ATR = 0.25              # mossa minima per giusta/sbagliata (PREREG, learn_min_mv)
SCAD_PERCORSO = 1.5            # target entro 1,5 × il tempo stimato (Engine.paths, PREREG PA)
SWEEP_EXTRA_ATR = 0.5          # invalidazione del percorso con sweep: mezzo ATR oltre lo sweep
MAX_RITARDO = 1800             # ultima candela dell'ALC più vecchia di 30 minuti: niente registrazione (previsione vecchia)
ATTESA_MAX = 5 * 86400         # previsione ancora senza esito 5 giorni dopo la scadenza: non verificabile
GIORNI_TENUTA = 60
TETTO = 6000
N_GRAFICO = 80                 # finestre risolte per asset nel riepilogo per il grafico
Z95 = 1.959963984540054
ESITI_OK = {"direzione": ("giusta",), "percorso": ("toccato",), "cono": ("dentro",)}
ESITI_KO = {"direzione": ("sbagliata",), "percorso": ("invalidato", "scaduto"), "cono": ("fuori", "sopra", "sotto")}
LATI = ("sopra", "sotto")
ORIZZONTI_B2 = (1, 4, 24)      # ore (radar/cono_breve.ORIZZONTI)
GIORNI_TENUTA_FONTE = {"cono_b2": 8}   # oltre: nei conteggi per giorno (5 giorni di attesa massima + 24 ore + margine)
GIORNI_CONTEGGI = 100          # conteggi per giorno tenuti (periodi fino a 90 giorni); i più vecchi restano solo nel totale
PERIODI = (("7g", 7), ("30g", 30), ("90g", 90))
REGIMI = ("basso", "medio", "alto")
CATEGORIE = ("tutti",) + REGIMI + ("agitata",)
MIN_REVISIONE = 50             # esiti a 90 giorni per cella asset × orizzonte prima di valutare la soglia di revisione
REVISIONE_DENTRO = (74.0, 86.0)
REVISIONE_CODA = 14.0
NV = "non verificabile"
PIATTA = "piatta"


# ════════════════════════════════════ utilità ════════════════════════════════════
def _secondi(now) -> int:
    """now (None, secondi o ms, datetime o pd.Timestamp; senza fuso = UTC) → secondi UTC."""
    if now is None:
        return int(_dt.datetime.now(_dt.timezone.utc).timestamp())
    if isinstance(now, (int, float)):
        return int(now / 1000) if now > 1e11 else int(now)
    if isinstance(now, _dt.datetime) and now.tzinfo is None:   # anche pd.Timestamp senza fuso (cli._now)
        now = now.replace(tzinfo=_dt.timezone.utc)
    return int(now.timestamp())


def _iso(s: int) -> str:
    return _dt.datetime.fromtimestamp(s, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _num(x) -> float | None:
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _nd(asset: str) -> int:
    return 1 if asset == "BTC" else 2


def _r(x, nd):
    return None if x is None else round(float(x), nd)


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float] | None:
    """Intervallo di Wilson al 95% della proporzione k/n, in percento (None se n = 0)."""
    if n <= 0:
        return None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(100 * max(0.0, c - h), 1), round(100 * min(1.0, c + h), 1)


def _ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * x)


def percorso_a(c, pdir, prim, sw, n1, n2, t):
    """Prezzo del percorso tratteggiato dopo t candele: stessa curva di alc.path_price_at (copiata qui per non importare il
    motore; test che le confronta in tests/test_previsioni_breve.py)."""
    if sw is not None and n1 > 0:
        if t <= n1:
            return c + (sw - c) * _ease(t / n1)
        c, t = sw, t - n1
    return prim if t >= n2 else c + (prim - c) * _ease(t / n2)


# ════════════════════════════════════ file ════════════════════════════════════
def _vuoto() -> dict:
    return {"versione": VERSIONE, "previsioni": [], "finestre": {}, "archivio": {}, "giorni": {}}


def carica(data_dir: Path) -> dict:
    """Legge il registro. File mancante: registro vuoto. File illeggibile: messo da parte (.illeggibile) e registro vuoto."""
    p = Path(data_dir) / FILE
    if not p.exists():
        return _vuoto()
    try:
        reg = json.loads(p.read_text())
        if not isinstance(reg, dict) or not isinstance(reg.get("previsioni"), list):
            raise ValueError("struttura")
    except (ValueError, OSError) as e:
        print(f"[previsioni_breve] registro illeggibile ({e!r}): messo da parte")
        try:
            os.replace(p, p.with_name(FILE + ".illeggibile"))
        except OSError:
            pass
        return _vuoto()
    for k, v in _vuoto().items():
        reg.setdefault(k, v)
    return reg


def salva(reg: dict, data_dir: Path) -> None:
    """Scrittura atomica, una previsione per riga (diff piccoli nel repository)."""
    p = Path(data_dir) / FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    d = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"), sort_keys=True)  # noqa: E731
    righe = ",\n".join(d(x) for x in reg["previsioni"])
    txt = (f'{{"versione":{VERSIONE},\n"finestre":{d(reg["finestre"])},\n"archivio":{d(reg["archivio"])},\n'
           f'"giorni":{d(reg.get("giorni") or {})},\n"previsioni":[\n{righe}\n]}}\n')
    tmp = p.with_name(FILE + ".tmp")
    tmp.write_text(txt)
    os.replace(tmp, p)


# ════════════════════════════════════ fonti ════════════════════════════════════
def _id(r: dict) -> str:
    return f'{r["fonte"]}|{r["asset"]}|{r["tipo"]}|{r["oriz"]}|{r["t0"]}'


def _gruppo(r: dict) -> str:
    return f'{r["fonte"]}|{r["asset"]}|{r["tipo"]}|{r["oriz"]}'


def da_alc(report: dict, now_s: int) -> list[dict]:
    """Finestre candidate della fonte "alc": [{"asset", "t0", "finestra", "previsioni": [...]}], una per asset calcolato."""
    alc = (report or {}).get("alc") or {}
    out = []
    for a, X in (alc.get("asset") or {}).items():
        if not isinstance(X, dict) or not X.get("ok"):
            continue
        t, c, atr = _num(X.get("t")), _num(X.get("close")), _num(X.get("atr"))
        if t is None or c is None or not atr or atr <= 0 or c <= 0:
            continue
        t0, nd = int(t) + BARRA, _nd(a)
        if t0 > now_s + 60 or now_s - t0 > MAX_RITARDO:
            continue
        base = {"fonte": "alc", "asset": a, "t0": t0, "prezzo": c, "atr": round(atr, nd + 2)}
        prev = []
        b = X.get("bias") or {}
        if b.get("dir") in (1, -1):
            prev.append(dict(base, tipo="direzione", oriz="3h", scad=t0 + ORIZZONTE_DIR * BARRA, dir=int(b["dir"]),
                             soglia=_r(FILTRO_ATR * atr, nd + 2), p_up=_num(b.get("p_up")), score=_num(b.get("score"))))
        P = X.get("percorso") or {}
        pdir, tg = P.get("dir"), _num(P.get("target"))
        n1, n2 = int(P.get("n1") or 0), int(P.get("n2") or 0)
        if pdir in (1, -1) and tg is not None and n1 + n2 > 0:
            sw = _num(P.get("sweep"))
            dist = abs(tg - c)
            oltre = abs(sw - c) + SWEEP_EXTRA_ATR * atr if sw is not None else 0.0
            inv = c - pdir * max(dist, oltre)
            prev.append(dict(base, tipo="percorso", oriz="stima", dir=int(pdir), target=tg, inv=_r(inv, nd), sweep=sw, n1=n1, n2=n2,
                             scad=t0 + max(4, int(round(SCAD_PERCORSO * (n1 + n2)))) * BARRA, fino=t0 - BARRA))
            cen = percorso_a(c, pdir, tg, sw, n1, n2, ORIZZONTE_DIR)
            k = float(alc.get("cone_k") or 0.5)
            mezzo = k * atr * math.sqrt(ORIZZONTE_DIR)
            prev.append(dict(base, tipo="cono", oriz="3h", scad=t0 + ORIZZONTE_DIR * BARRA, centro=_r(cen, nd),
                             lo=_r(cen - mezzo, nd), hi=_r(cen + mezzo, nd)))
        out.append({"asset": a, "t0": t0, "finestra": FINESTRA_ALC, "previsioni": prev})
    return out


def da_cono_b2(report: dict, now_s: int) -> list[dict]:
    """Finestre candidate della fonte "cono_b2" (report["breve"]["cono"], radar/cono_breve.py): una per asset e orizzonte, con
    finestra di H ore e chiave propria (le tre scadenze non si consumano a vicenda)."""
    C = (((report or {}).get("breve") or {}).get("cono") or {}).get("asset") or {}
    perp = candele_giro(report)
    out = []
    for a, X in C.items():
        if not isinstance(X, dict):
            continue
        t0, p_spot = _num(X.get("t0_s")), _num(X.get("prezzo"))
        if t0 is None or p_spot is None or p_spot <= 0:
            continue
        t0 = int(t0)
        if t0 > now_s + 60 or now_s - t0 > 3600:          # solo il cono dell'ultima ora chiusa
            continue
        k = perp.get(a, {}).get(t0 - BARRA)
        prezzo, ancora = (k[3], "alc") if k and k[3] > 0 else (p_spot, "breve")
        nd = _nd(a)
        for H in ORIZZONTI_B2:
            o = (X.get("oriz") or {}).get(f"{H}h") or {}
            q = o.get("log")
            if not isinstance(q, list) or len(q) != 3 or any(_num(v) is None for v in q):
                continue
            lo, ce, hi = (prezzo * math.exp(float(v)) for v in q)
            out.append({"asset": a, "t0": t0, "finestra": H * 3600, "chiave": f"{H}h", "previsioni": [
                {"tipo": "cono", "oriz": f"{H}h", "prezzo": prezzo, "ancora": ancora, "scad": t0 + H * 3600, "lo": _r(lo, nd),
                 "centro": _r(ce, nd), "hi": _r(hi, nd), "regime": X.get("regime"), "agitata": bool(X.get("agitata")), "lati": 1}]})
    return out


# fonte → funzione(report, now_s) che restituisce le finestre candidate (vedi da_alc). Una fonte nuova si aggiunge qui.
FONTI = {"alc": da_alc, "cono_b2": da_cono_b2}


def candele_giro(report: dict) -> dict:
    """{asset: {apertura (s): (o, h, l, c)}} dalle candele 15m chiuse già scaricate nel giro (ALC)."""
    out = {}
    for a, X in (((report or {}).get("alc") or {}).get("asset") or {}).items():
        if not isinstance(X, dict) or not X.get("ok"):
            continue
        m = {}
        for k in X.get("candele") or []:
            try:
                t, o, h, l, c = int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4])
            except (TypeError, ValueError, IndexError):
                continue
            if all(math.isfinite(v) for v in (o, h, l, c)):
                m[t] = (o, h, l, c)
        if m:
            out[a] = m
    return out


# ════════════════════════════════════ esiti ════════════════════════════════════
def _chiuse(m: dict, now_s: int) -> dict:
    """Solo candele chiuse a now (nessun look-ahead)."""
    return {t: v for t, v in m.items() if t + BARRA <= now_s}


def _decidi(r: dict, esito: str, t: int | None, p: float | None) -> None:
    r["esito"], r["t_esito"], r["p_esito"] = esito, t, p


def risolvi(r: dict, m: dict, now_s: int) -> bool:
    """Scrive l'esito di una previsione aperta se le candele chiuse lo permettono. m = {apertura: (o, h, l, c)} già filtrate
    con _chiuse. True se il record è cambiato."""
    if r.get("esito"):
        return False
    scad, t0 = int(r["scad"]), int(r["t0"])
    nd = _nd(r["asset"])
    if not m:
        if now_s > scad + ATTESA_MAX:
            _decidi(r, NV, None, None)
            return True
        return False
    primo, ultimo = min(m), max(m)
    if r["tipo"] in ("direzione", "cono"):
        k = scad - BARRA
        if k + BARRA > now_s:
            return False
        if k not in m:
            if k < primo or k < ultimo or now_s > scad + ATTESA_MAX:   # finestra passata o candela mancante fra altre
                _decidi(r, NV, None, None)
                return True
            return False
        c = m[k][3]
        if r["tipo"] == "direzione":
            mossa = c - float(r["prezzo"])
            es = PIATTA if abs(mossa) < float(r["soglia"]) else "giusta" if (mossa > 0) == (r["dir"] > 0) else "sbagliata"
        elif float(r["lo"]) <= c <= float(r["hi"]):
            es = "dentro"
        elif r.get("lati"):
            es = "sopra" if c > float(r["hi"]) else "sotto"
        else:
            es = "fuori"
        _decidi(r, es, scad, _r(c, nd))
        return True
    if r["tipo"] == "percorso":
        d, tg, inv = r["dir"], float(r["target"]), float(r["inv"])
        fino0 = int(r.get("fino", t0 - BARRA))
        nxt, cambiato = fino0 + BARRA, False
        while nxt <= scad - BARRA and nxt + BARRA <= now_s:
            if nxt not in m:
                if nxt < primo or nxt < ultimo or now_s > scad + ATTESA_MAX:
                    _decidi(r, NV, None, None)
                    return True
                break
            _o, h, l, _c = m[nxt]
            colpo_inv = l <= inv if d > 0 else h >= inv
            colpo_tg = h >= tg if d > 0 else l <= tg
            if colpo_inv:
                _decidi(r, "invalidato", nxt + BARRA, _r(inv, nd))
                return True
            if colpo_tg:
                _decidi(r, "toccato", nxt + BARRA, _r(tg, nd))
                return True
            r["fino"], cambiato = nxt, True
            nxt += BARRA
        if nxt > scad - BARRA:
            _decidi(r, "scaduto", scad, _r(m[scad - BARRA][3], nd) if (scad - BARRA) in m else None)
            return True
        if now_s > scad + ATTESA_MAX:
            _decidi(r, NV, None, None)
            return True
        return cambiato
    return False


# ════════════════════════════════════ registro ════════════════════════════════════
def _conta(acc: dict, r: dict) -> None:
    es, ti = r.get("esito"), r["tipo"]
    if es in ESITI_OK.get(ti, ()):
        acc["ok"] = acc.get("ok", 0) + 1
    elif es in ESITI_KO.get(ti, ()):
        acc["ko"] = acc.get("ko", 0) + 1
        if es in LATI:
            acc[es] = acc.get(es, 0) + 1
    elif es == PIATTA:
        acc["piatte"] = acc.get("piatte", 0) + 1
    elif es == NV:
        acc["nv"] = acc.get("nv", 0) + 1


def registra(reg: dict, cand: dict, fonte: str, now_s: int) -> int:
    """Registra una finestra candidata se è la prima della sua finestra per fonte e asset. Ritorna quante previsioni aggiunge."""
    chiave = f'{fonte}|{cand["asset"]}' + (f'|{cand["chiave"]}' if cand.get("chiave") else "")
    ult = reg["finestre"].get(chiave)
    t0 = int(cand["t0"])
    if ult is not None and t0 < int(ult) + int(cand.get("finestra") or FINESTRA_ALC):
        return 0
    reg["finestre"][chiave] = t0
    ids = {x["id"] for x in reg["previsioni"]}
    n = 0
    for r in cand.get("previsioni") or []:
        r = dict(r, fonte=fonte, asset=cand["asset"], t0=t0, esito=None, t_esito=None, p_esito=None, registrata=now_s)
        r["id"] = _id(r)
        if r["id"] in ids:
            continue
        reg["previsioni"].append(r)
        ids.add(r["id"])
        n += 1
    return n


def pulisci(reg: dict, now_s: int) -> int:
    """Toglie le previsioni oltre GIORNI_TENUTA giorni e, oltre TETTO, le più vecchie già risolte; i conteggi vanno in archivio."""
    tieni, via = [], []
    for r in reg["previsioni"]:
        lim = now_s - GIORNI_TENUTA_FONTE.get(r["fonte"], GIORNI_TENUTA) * 86400
        (via if int(r["t0"]) < lim else tieni).append(r)
    if len(tieni) > TETTO:
        ris = sorted((r for r in tieni if r.get("esito")), key=lambda r: r["t0"])
        togli = {id(r) for r in ris[:len(tieni) - TETTO]}
        via += [r for r in tieni if id(r) in togli]
        tieni = [r for r in tieni if id(r) not in togli]
    G = reg.setdefault("giorni", {})
    for r in via:
        if not r.get("esito"):
            _decidi(r, NV, None, None)
        _conta(reg["archivio"].setdefault(_gruppo(r), {}), r)
        if r["fonte"] in GIORNI_TENUTA_FONTE:           # tenuta corta: conteggi per giorno UTC dell'esito (periodi a 7/30/90 giorni)
            g = G.setdefault(_gruppo(r), {}).setdefault(_giorno(_t_esito(r)), {})
            for cat in _categorie(r):
                _conta(g.setdefault(cat, {}), r)
    vecchio = _giorno(now_s - GIORNI_CONTEGGI * 86400)
    for k in list(G):
        for d in [d for d in G[k] if d < vecchio]:
            del G[k][d]
        if not G[k]:
            del G[k]
    reg["previsioni"] = tieni
    return len(via)


def _t_esito(r: dict) -> int:
    return int(r.get("t_esito") or r["scad"])


def _giorno(s: int) -> str:
    return _dt.datetime.fromtimestamp(s, _dt.timezone.utc).strftime("%Y-%m-%d")


def _giorno_fine(d: str) -> int:
    return int(_dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=_dt.timezone.utc).timestamp()) + 86400


def _categorie(r: dict) -> list[str]:
    """Categorie del riepilogo del cono: tutti, il regime (basso/medio/alto) e «agitata» se l'ora lo era (si sovrappone)."""
    out = ["tutti"]
    rg = r.get("regime")
    if isinstance(rg, int) and 0 <= rg < len(REGIMI):
        out.append(REGIMI[rg])
    if r.get("agitata"):
        out.append("agitata")
    return out


def _stat(acc: dict) -> dict:
    ok, ko = acc.get("ok", 0), acc.get("ko", 0)
    n = ok + ko
    return {"n": n, "ok": ok, "pct": round(100 * ok / n, 1) if n else None, "ic": list(wilson(ok, n)) if n else None,
            "piatte": acc.get("piatte", 0), "nv": acc.get("nv", 0)}


def riepilogo(reg: dict, now_s: int) -> dict:
    """{fonte: {asset: {tipo: {oriz: {"7g", "30g", "tot": {n, ok, pct, ic, piatte, nv}, "aperte"}}}}}: periodi sulla scadenza."""
    acc = {}
    nuovo = lambda: {"7g": {}, "30g": {}, "90g": {}, "tot": {}, "aperte": 0}  # noqa: E731
    for r in reg["previsioni"]:
        g = acc.setdefault(_gruppo(r), nuovo())
        if not r.get("esito"):
            g["aperte"] += 1
            continue
        _conta(g["tot"], r)
        for k, gg in PERIODI:
            if _t_esito(r) > now_s - gg * 86400:
                _conta(g[k], r)
    for k, a in reg["archivio"].items():
        g = acc.setdefault(k, nuovo())
        _somma(g["tot"], a)
    for k, giorni in (reg.get("giorni") or {}).items():   # previsioni già uscite dal file (tenuta corta): solo nei periodi
        g = acc.setdefault(k, nuovo())
        for d, cats in giorni.items():
            for p, gg in PERIODI:
                if _giorno_fine(d) > now_s - gg * 86400:
                    _somma(g[p], cats.get("tutti") or {})
    out = {}
    for k, g in sorted(acc.items()):
        f, a, ti, oz = k.split("|")
        out.setdefault(f, {}).setdefault(a, {}).setdefault(ti, {})[oz] = {
            "7g": _stat(g["7g"]), "30g": _stat(g["30g"]), "90g": _stat(g["90g"]), "tot": _stat(g["tot"]), "aperte": g["aperte"]}
    return out


def _somma(acc: dict, b: dict) -> None:
    for q, v in b.items():
        acc[q] = acc.get(q, 0) + v


def _stat_cono(acc: dict) -> dict:
    """Copertura del cono: dentro, sopra, sotto su n verificate (non verificabili a parte), percentuali e Wilson sul dentro."""
    ok, so, st = acc.get("ok", 0), acc.get("sopra", 0), acc.get("sotto", 0)
    n = ok + so + st
    pc = lambda k: round(100 * k / n, 1) if n else None  # noqa: E731
    return {"n": n, "dentro": ok, "sopra": so, "sotto": st, "pct": pc(ok), "pct_sopra": pc(so), "pct_sotto": pc(st),
            "ic": list(wilson(ok, n)) if n else None, "nv": acc.get("nv", 0)}


def revisione_cono(celle: dict) -> dict:
    """Soglia di revisione della lezione 148 sulle celle asset × orizzonte a 90 giorni: copertura fuori da 74–86% o una coda oltre
    il 14%, valutata solo con almeno MIN_REVISIONE esiti. Solo dato (nessun avviso, nessuna modifica ai quantili)."""
    mot = []
    for nome, z in sorted(celle.items()):
        if not z or z["n"] < MIN_REVISIONE:
            continue
        lo, hi = REVISIONE_DENTRO
        if not lo <= z["pct"] <= hi:
            mot.append(f"{nome}: dentro {z['pct']:.1f}% a 90 giorni, fuori da {lo:.0f}–{hi:.0f}% ({z['n']} esiti)")
        for lato in LATI:
            if z["pct_" + lato] > REVISIONE_CODA:
                mot.append(f"{nome}: coda {lato} {z['pct_' + lato]:.1f}% a 90 giorni, oltre il {REVISIONE_CODA:.0f}% ({z['n']} esiti)")
    valutate = sorted(k for k, z in celle.items() if z and z["n"] >= MIN_REVISIONE)
    return {"revisione": bool(mot), "motivo": "; ".join(mot) if mot else None, "celle_valutate": valutate,
            "regola": f"copertura a 90 giorni fuori da {REVISIONE_DENTRO[0]:.0f}–{REVISIONE_DENTRO[1]:.0f}% o una coda oltre il "
                      f"{REVISIONE_CODA:.0f}%, per asset e orizzonte, con almeno {MIN_REVISIONE} esiti (lezione 148)"}


def riepilogo_cono(reg: dict, now_s: int, fonte: str = "cono_b2") -> dict:
    """{"asset": {A: {categoria: {"7g", "30g", "90g": stat}, "oriz": {H: {"7g", "30g", "90g"}}, "aperte"}}, "revisione": {...}}.
    Categorie: tutti, basso, medio, alto (i tre regimi sommano a tutti), agitata (sottoinsieme che si sovrappone ai regimi).
    Periodi sul momento dell'esito; le previsioni già uscite dal file contano per giorno UTC intero."""
    acc, aperte = {}, {}
    for r in reg["previsioni"]:
        if r["fonte"] != fonte or r["tipo"] != "cono":
            continue
        if not r.get("esito"):
            aperte[r["asset"]] = aperte.get(r["asset"], 0) + 1
            continue
        for p, gg in PERIODI:
            if _t_esito(r) > now_s - gg * 86400:
                for cat in _categorie(r):
                    _conta(acc.setdefault((r["asset"], cat, None, p), {}), r)
                _conta(acc.setdefault((r["asset"], "tutti", r["oriz"], p), {}), r)
    for k, giorni in (reg.get("giorni") or {}).items():
        f, a, ti, oz = k.split("|")
        if f != fonte or ti != "cono":
            continue
        for d, cats in giorni.items():
            for p, gg in PERIODI:
                if _giorno_fine(d) <= now_s - gg * 86400:
                    continue
                for cat, v in cats.items():
                    _somma(acc.setdefault((a, cat, None, p), {}), v)
                _somma(acc.setdefault((a, "tutti", oz, p), {}), cats.get("tutti") or {})
    out = {}
    for a in sorted({k[0] for k in acc} | set(aperte)):
        A = out[a] = {cat: {p: _stat_cono(acc.get((a, cat, None, p), {})) for p, _ in PERIODI} for cat in CATEGORIE}
        A["oriz"] = {f"{H}h": {p: _stat_cono(acc.get((a, "tutti", f"{H}h", p), {})) for p, _ in PERIODI} for H in ORIZZONTI_B2}
        A["aperte"] = aperte.get(a, 0)
    celle = {f"{a} {oz}": out[a]["oriz"][oz]["90g"] for a in out for oz in out[a]["oriz"]}
    return {"asset": out, "revisione": revisione_cono(celle), "minimo_lettura": 20}


# campi per il grafico (solo ciò che si disegna: direzione e percorso; il cono passato non si disegna, resta nelle percentuali)
CAMPI_GRAFICO = {"direzione": ("tipo", "oriz", "t0", "prezzo", "scad", "dir", "esito", "p_esito"),
                 "percorso": ("tipo", "t0", "prezzo", "scad", "dir", "esito", "t_esito", "target", "sweep", "n1", "n2")}


def _compatto(r: dict) -> dict:
    o = {"f": r["fonte"]}
    for k in CAMPI_GRAFICO.get(r["tipo"], ("tipo", "oriz", "t0", "prezzo", "scad", "esito")):
        if r.get(k) is not None:
            o[k] = r[k]
    return o


def grafico(reg: dict, n: int = N_GRAFICO) -> dict:
    """Per asset: previsioni delle ultime n finestre (fonte, t0) con almeno un esito e tutte le aperte, compatte."""
    out = {}
    for a in sorted({r["asset"] for r in reg["previsioni"]}):
        R = [r for r in reg["previsioni"] if r["asset"] == a]
        fin = sorted({(r["fonte"], r["t0"]) for r in R if r.get("esito") and r["esito"] != NV and r["tipo"] in CAMPI_GRAFICO},
                     key=lambda x: x[1])[-n:]   # solo i tipi disegnati: le 62 previsioni al giorno del cono B2 non tolgono posto all'ALC
        fs = set(fin)
        out[a] = {"risolte": [_compatto(r) for r in sorted(R, key=lambda r: r["t0"]) if (r["fonte"], r["t0"]) in fs and r.get("esito")
                              and r["esito"] != NV and r["tipo"] in CAMPI_GRAFICO],
                  "aperte": [_compatto(r) for r in sorted(R, key=lambda r: r["t0"]) if not r.get("esito")]}
    return out


REGOLE = {
    "direzione": "Una previsione ogni 3 ore per asset (finestra fissa, qualunque cosa dica l'ALC), solo con Bias non neutrale. "
                 "Giusta se dopo 3 ore (12 candele da 15 minuti) il prezzo si è mosso nel verso del Bias; piatta, ed esclusa, se "
                 "si è mosso meno di 0,25 ATR (regola della ricerca ALC).",
    "percorso": "Target toccato prima dell'invalidazione entro 1,5 volte il tempo stimato. Invalidazione: lo scenario opposto "
                "alla stessa distanza, o mezzo ATR oltre lo sweep previsto se più lontano; se nella stessa candela tocca entrambi "
                "conta come invalidato.",
    "cono": "Chiusura dopo 3 ore dentro il cono disegnato dall'ALC (0,5 ATR × √candele attorno al percorso).",
    "cono_b2": "Cono calibrato (lezione 148): una previsione ogni ora a 1 ora, ogni 4 ore a 4 ore e ogni giorno a 24 ore, per asset. "
               "Dentro se la chiusura alla scadenza sta fra il 10° e il 90° percentile del cono, altrimenti sopra o sotto. Atteso "
               "circa 80% dentro; nelle ore agitate circa 2 volte su 3.",
    "dati": "Solo candele da 15 minuti chiuse dopo la previsione, le stesse che l'ALC scarica a ogni giro.",
}


def giro(report: dict, data_dir: Path | None = None, now=None) -> dict:
    """Un giro orario: esiti delle previsioni aperte, registrazione delle nuove (una per finestra), pulizia, riepilogo."""
    if data_dir is None:
        from .data import DATA_DIR
        data_dir = DATA_DIR
    now_s = _secondi(now)
    reg = carica(data_dir)
    note = []
    cand = {a: _chiuse(m, now_s) for a, m in candele_giro(report).items()}
    cambiato = False
    for r in reg["previsioni"]:
        if not r.get("esito"):
            cambiato |= risolvi(r, cand.get(r["asset"], {}), now_s)
    nuove, prima = 0, dict(reg["finestre"])
    for fonte, fn in FONTI.items():
        try:
            for c in fn(report, now_s):
                nuove += registra(reg, c, fonte, now_s)
        except Exception as e:  # noqa: BLE001 - una fonte rotta non ferma le altre né il registro
            note.append(f"fonte {fonte} non letta ({type(e).__name__})")
    if not cand:
        note.append("candele del giro non disponibili: esiti rimandati")
    cambiato |= nuove > 0 or reg["finestre"] != prima   # anche una finestra senza previsioni (Bias neutrale) va ricordata
    cambiato |= pulisci(reg, now_s) > 0
    if cambiato:
        salva(reg, data_dir)
    return {"versione": VERSIONE, "ts": _iso(now_s), "nuove": nuove, "riepilogo": riepilogo(reg, now_s), "grafico": grafico(reg),
            "cono_b2": riepilogo_cono(reg, now_s), "regole": REGOLE, "minimo_lettura": 20, "note": note}
