"""Livelli di BTC: supporti, resistenze, medie, Fibonacci, liquidazioni e zone di coincidenza (report["livelli"]).

Portato da research/livelli_import/livelli.py (studio LIVELLI_BTC.md): definizioni e costanti invariate, cambia solo l'interfaccia
(liquidazioni da più fonti, probabilità di tocco dal cono, giro orario). È l'UNICA mappa dei livelli (motore unico): Oggi (card
"Livelli e probabilità a 30 giorni", forbice), Grafico (linee, fasce e tabella completa), Pre-analisi (radar/preview.py) e riepilogo
Telegram "Oggi" leggono solo report["livelli"]; il browser ricalcola distanze e probabilità sul prezzo live con "tocco" (cone.touch_grid). Ingresso: giornaliero con indice di date e colonne
open, high, low, close fino all'ultima chiusura COMPLETA (data/spot.csv tramite i caricatori del radar).

Definizioni (identiche allo studio LIVELLI_BTC.md):
- supporto = minimo di swing settimanale: il minimo della settimana è il più basso delle K settimane prima e dopo; è noto
  (confermato) K settimane dopo; resta attivo LIFE giorni e finché una chiusura giornaliera non scende sotto;
- resistenza = massimo di swing settimanale, specchiato;
- in più: minimo delle ultime 5 settimane (non ancora confermato), medie a 50/200 giorni e 40/200 settimane, ritracciamenti
  di Fibonacci 50/61,8/78,6% fra il minimo del ciclo (giugno 2022 – marzo 2023) e il massimo storico, livello storico 69.000 $
  (massimo del 2021, superato nel 2024: riferimento, NON resistenza attiva);
- zona = livelli consecutivi a meno di GAP l'uno dall'altro, almeno due.
I livelli sono CONTESTO, non segnali: nei test non danno un vantaggio d'ingresso. Nessun effetto su W3.2.

Giornata in corso (controllo del 04/12/2026, M3): i livelli nascono dalle candele giornaliere COMPLETE, quindi fino a ieri. Il giro
aggiunge minimo e massimo dall'ultima chiusura a ora (intraday(): candele da 1–5 minuti di radar/orderbook.price_range, Binance
spot via data-api, riserva OKX spot e Coinbase: tutte raggiungibili dai runner USA). Un livello di prezzo (TOCCABILI) già
attraversato da quel minimo o massimo esce da "livelli" e finisce in "toccati" con estremo, intervallo e fonte, senza probabilità
di tocco: non è più il "primo supporto" o la "prima resistenza", lo diventa il successivo ancora intatto (per Oggi, Grafico,
Pre-analisi e Telegram, che leggono solo "livelli"). Toccato non vuol dire rotto: a rompere un livello è solo una chiusura
giornaliera, e la mappa del giorno dopo lo ripropone se ha tenuto. Senza dato intraday la mappa resta quella delle chiusure e
"intraday" lo dichiara ("stato" diverso da "ok", "candele_fino").

Liquidazioni (stime tranne le on-chain): cluster significativi della mappa stimata del tool (radar/liqmap.py, clusters),
livelli reali on-chain di Hyperliquid/Lighter (report["liqmap"]["onchain"], radar/liqsnap.py) e il file facoltativo
data/coinglass_levels.json compilato a mano (schema nel README; più vecchio di COINGLASS_MAX_DAYS giorni = ignorato e dichiarato).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

K, LIFE, GAP = 5, 365 * 3, 0.032
CICLO_MIN = ("2022-06-01", "2023-03-01")
STORICI = [(69000.0, "massimo del ciclo 2021, superato a marzo 2024: livello storico, non una resistenza attiva")]
CANDELE = 365                     # grafico dei Dettagli: ultimo anno
PER_LATO = 3                      # fasce di liquidazione per lato e per fonte (le più vicine al prezzo: la scala resta leggibile)
COINGLASS_FILE = "coinglass_levels.json"
COINGLASS_MAX_DAYS = 7            # oltre: il file è ignorato (la card lo dice)
FONTE_STIMA = "stima Radar (OI Binance+OKX)"
FONTE_ONCHAIN = "on-chain Hyperliquid/Lighter, reale"
# numeri misurati sui supporti di STRUTTURA (quelli della mappa, struttura()) da research/preview/rotture_struttura.py
# (rotture_struttura.json; metodo di research/livelli_import/LIVELLI_BTC.md sezione 4, un caso per giorno, finestre non sovrapposte)
NOTA = ("I livelli sono contesto, non un segnale: dopo una chiusura sotto un supporto di struttura (63 casi dal 2020) il prezzo è "
        "sceso ancora di circa il 7% nel punto peggiore dei 14 giorni successivi (mediana), non più che dopo un qualsiasi calo "
        "giornaliero oltre il 6% (circa il 9%), e in 33 casi su 63 è rientrato sopra il livello entro 5 giorni.")
NOTA_LIQ = "Le liquidazioni sono stime (mappa del tool, Coinglass), tranne quelle on-chain di Hyperliquid e Lighter, che sono posizioni reali."
NOTA_PROB = ("Probabilità di toccare il livello almeno una volta entro 30 giorni, calcolate dalla volatilità attuale e non dalla "
             "direzione: il tool non sa prevedere se BTC salirà o scenderà.")
# livelli di prezzo che l'intraday può dichiarare "toccati": non le liquidazioni (mappe rifatte a ogni giro: quello che resta è
# ancora aperto) né il trailing (lo sorveglia il controllo orario di W3.2, radar/weekly.check_intraday)
TOCCABILI = ("supporto", "resistenza", "media", "fibonacci", "storico")
INTRADAY_MAX_H = 72               # candele giornaliere ferme da più di così: niente intraday (lo dicono i controlli sulle fonti)
INTRADAY_TOL = 0.01               # l'intervallo deve contenere l'ultima chiusura (±1%: fonti di riserva in USD e non in USDT)
FONTI_INTRADAY = {"binance_spot": "Binance spot", "okx_spot": "OKX spot", "coinbase": "Coinbase"}
DEF = ("Supporti e resistenze: minimi e massimi di swing settimanali (estremo delle 5 settimane prima e dopo, noti 5 settimane "
       "dopo), attivi per 3 anni e finché una chiusura giornaliera non li rompe; più il minimo delle ultime 5 settimane, non "
       "ancora confermato. Medie mobili e Fibonacci sono riportati perché molto seguiti, non perché testati.")
# struttura (05/12/2026, «sotto 38 k non c'è più niente»): la mappa del giro orario non usa solo gli swing "attivi" dello studio
# (3 anni di vita, eliminati alla prima chiusura oltre il livello: dopo un crollo sotto il prezzo non resta quasi nulla e sopra
# nessuna resistenza, perché i supporti rotti spariscono invece di diventare resistenze). Usa tutti i minimi e massimi di swing
# settimanali della storia (SR_K settimane per lato, come radar/levels.py), riuniti in fasce larghe al massimo GAP; il ruolo
# (supporto/resistenza) dipende solo dalla posizione rispetto al prezzo. Per lato: quelli entro ±SR_RAGGIO, almeno SR_MIN anche
# oltre se la storia li ha, al massimo SR_MAX. build(struttura=False) resta lo studio (oggi.json) per i test di riferimento.
SR_K, SR_RAGGIO, SR_MIN, SR_MAX = 4, 0.40, 3, 6
DEF_SR = ("Supporti e resistenze: minimi e massimi di swing settimanali di tutta la storia dal 2019 (estremo delle 4 settimane "
          "prima e dopo), riuniti in fasce larghe al massimo il 3,2%; i tocchi sono gli swing nella fascia e il livello è quello "
          "più recente. Sotto il prezzo sono supporti, sopra resistenze (un supporto rotto diventa resistenza); fino a 6 per lato "
          "entro ±40%, almeno 3 anche oltre. In più il minimo delle ultime 5 settimane, non ancora confermato. Medie mobili e "
          "Fibonacci sono riportati perché molto seguiti, non perché testati.")


# ------------------------------------------------------------------ calcolo (funzioni pure, dallo studio)
def weekly(d: pd.DataFrame) -> pd.DataFrame:
    """Candele settimanali chiuse la domenica (solo settimane complete)."""
    w = d.resample("W-SUN").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    return w[w.index <= d.index[-1]]


def swings(d: pd.DataFrame, k: int = K) -> list[dict]:
    """Massimi e minimi di swing settimanali con la data da cui sono noti."""
    w = weekly(d)
    hi, lo = w["high"].to_numpy(), w["low"].to_numpy()
    out = []
    for j in range(k, len(w) - k):
        conf = w.index[j + k] + pd.Timedelta(days=1)
        if lo[j] == lo[j - k:j + k + 1].min():
            out.append({"tipo": "supporto", "prezzo": float(lo[j]), "formato": w.index[j], "confermato": conf})
        if hi[j] == hi[j - k:j + k + 1].max():
            out.append({"tipo": "resistenza", "prezzo": float(hi[j]), "formato": w.index[j], "confermato": conf})
    return out


def attivi(d: pd.DataFrame, k: int = K, life: int = LIFE) -> list[dict]:
    """Supporti e resistenze di swing confermati, non scaduti e non ancora rotti da una chiusura giornaliera."""
    last, out = d.index[-1], []
    for s in swings(d, k):
        if s["confermato"] > last or s["confermato"] + pd.Timedelta(days=life) < last:
            continue
        seg = d.loc[s["confermato"]:, "close"]
        rotto = (seg < s["prezzo"]).any() if s["tipo"] == "supporto" else (seg > s["prezzo"]).any()
        if not rotto:
            out.append(s)
    return out


def struttura(d: pd.DataFrame, px: float, k: int = SR_K, gap: float = GAP, raggio: float = SR_RAGGIO,
              minimo: int = SR_MIN, massimo: int = SR_MAX) -> list[dict]:
    """Supporti e resistenze di struttura sul prezzo px: pivot settimanali (minimo o massimo delle k settimane prima e dopo,
    solo settimane complete: noto k settimane dopo) di tutta la storia di d, in fasce larghe al massimo gap dal primo punto.
    Per fascia: prezzo e data dello swing più recente, tocchi = swing nella fascia, fascia [min, max]. Ruolo dalla posizione
    rispetto a px (sotto o uguale = supporto). Per lato i più vicini: tutti quelli entro ±raggio, almeno `minimo` anche oltre,
    al massimo `massimo`. Nessun prezzo inventato: ogni livello è un minimo o massimo settimanale realmente segnato."""
    w = weekly(d)
    hi, lo, idx = w["high"].to_numpy(float), w["low"].to_numpy(float), w.index
    pts = []
    for j in range(k, len(w) - k):
        if lo[j] == lo[j - k:j + k + 1].min():
            pts.append((idx[j], float(lo[j]), "minimo"))
        if hi[j] == hi[j - k:j + k + 1].max():
            pts.append((idx[j], float(hi[j]), "massimo"))
    pts.sort(key=lambda q: (q[1], q[0]))
    fasce: list[list[tuple]] = []
    for q in pts:
        if fasce and q[1] <= fasce[-1][0][1] * (1 + gap):
            fasce[-1].append(q)
        else:
            fasce.append([q])
    lv = []
    for fa in fasce:
        t, p, kind = max(fa, key=lambda q: q[0])
        n, a, b, dal = len(fa), fa[0][1], fa[-1][1], min(q[0] for q in fa)
        cosa = f"{kind} di swing settimanale del {t.strftime('%m/%Y')}, " + (
            f"{n} tocchi dal {dal.strftime('%m/%Y')} (fascia {_usd(a)} – {_usd(b)})" if n > 1 else "1 tocco")
        lv.append({"prezzo": p, "tipo": "resistenza" if p > px else "supporto", "cosa": cosa, "fonte": "prezzo", "struttura": True,
                   "tocchi": n, "fascia": [round(a, 2), round(b, 2)], "formato": str(t.date())})
    pick = lambda xs: [x for i, x in enumerate(xs) if i < minimo or abs(x["prezzo"] / px - 1) <= raggio][:massimo]
    return (pick(sorted((x for x in lv if x["prezzo"] > px), key=lambda x: x["prezzo"]))
            + pick(sorted((x for x in lv if x["prezzo"] <= px), key=lambda x: -x["prezzo"])))


def _sma(s: pd.Series, n: int) -> float:
    return float(s.rolling(n).mean().iloc[-1])


def atr(d: pd.DataFrame, n: int = 14) -> float:
    c = d["close"]
    tr = pd.concat([d["high"] - d["low"], (d["high"] - c.shift()).abs(), (d["low"] - c.shift()).abs()], axis=1).max(axis=1)
    return float(tr.ewm(alpha=1 / n, adjust=False).mean().iloc[-1])


def zone(livelli: list[dict], prezzo: float, gap: float = GAP) -> list[dict]:
    out, cur = [], []
    for x in sorted(livelli, key=lambda q: q["prezzo"]):
        if cur and x["prezzo"] / cur[-1]["prezzo"] - 1 > gap:
            if len(cur) >= 2:
                out.append(cur)
            cur = []
        cur.append(x)
    if len(cur) >= 2:
        out.append(cur)
    res = []
    for z in out:
        per: dict[str, float] = {}
        for q in z:
            if q.get("usd"):
                per[q["fonte"]] = round(per.get(q["fonte"], 0.0) + q["usd"], 4)
        res.append({"da": z[0]["prezzo"], "a": z[-1]["prezzo"], "n": len(z),
                    "ruolo": "sopra" if z[0]["prezzo"] > prezzo else "sotto" if z[-1]["prezzo"] < prezzo else "a cavallo",
                    "tipi": sorted({q["tipo"] for q in z}), "liq": round(sum(q.get("usd", 0.0) for q in z), 2), "liq_fonti": per})
    return res


def _mld(b: float) -> str:
    """0,72 miliardi $ / 39 milioni $."""
    return f"{b:.2f} miliardi $".replace(".", ",") if b >= 0.1 else f"{max(1, round(b * 1000))} milioni $"


def build(d: pd.DataFrame, liq_long: list[tuple] | None = None, liq_short: list[tuple] | None = None, liq_fonte: str = "",
          ciclo_min: tuple[str, str] | None = CICLO_MIN, storici: list[tuple] | None = None,
          raggio: tuple[float, float] = (0.6, 1.6), candele: int = 420, liq: list[dict] | None = None, sr_struttura: bool = False) -> dict:
    """d: giornaliero fino all'ultima chiusura COMPLETA. liq_long / liq_short: [(prezzo, miliardi di $), ...] di una sola fonte
    (liq_fonte, stime); liq: righe di più fonti {"tipo": "liq_long"|"liq_short", "prezzo", "mld", "fonte", "reale"}.
    storici: [(prezzo, descrizione), ...] livelli di riferimento già superati. Ritorna prezzo, ATR, livelli ordinati dal più
    alto, zone e le ultime candele per il grafico. sr_struttura=True (giro orario, compute): supporti e resistenze da struttura()
    al posto dei soli swing attivi dello studio; le loro distanze non passano dal filtro `raggio` (lo hanno già)."""
    d = d[["open", "high", "low", "close"]].dropna().sort_index()
    c, px, last = d["close"], float(d["close"].iloc[-1]), d.index[-1]
    wc = weekly(d)["close"]
    lv = [{"prezzo": s["prezzo"], "tipo": s["tipo"],
           "cosa": f"{'minimo' if s['tipo'] == 'supporto' else 'massimo'} di swing settimanale del {s['formato'].strftime('%m/%Y')}",
           "fonte": "prezzo", "confermato": str(s["confermato"].date())}
          for s in attivi(d)] if not sr_struttura else struttura(d, px)
    rec = d.iloc[-35:]
    pv = {"prezzo": float(rec["low"].min()), "tipo": "supporto", "provvisorio": True,
          "cosa": f"minimo delle ultime 5 settimane ({rec['low'].idxmin().strftime('%d/%m')}), non ancora confermato", "fonte": "prezzo"}
    gemello = next((x for x in lv if x.get("struttura") and abs(x["prezzo"] / pv["prezzo"] - 1) <= 0.005), None)
    if gemello:     # stesso prezzo (±0,5%) di un livello di struttura: una riga sola, con entrambe le descrizioni
        gemello["cosa"] += f"; anche {pv['cosa']}"
    else:
        lv.append(pv)
    if ciclo_min:
        ath, lo_c = float(d["high"].max()), float(d.loc[ciclo_min[0]:ciclo_min[1], "low"].min())
        for f_, nm in ((0.5, "50%"), (0.618, "61,8%"), (0.786, "78,6%")):
            lv.append({"prezzo": ath - f_ * (ath - lo_c), "tipo": "fibonacci",
                       "cosa": f"ritracciamento di Fibonacci {nm} dal minimo del ciclo al massimo storico", "fonte": "prezzo"})
    for nm, v in (("SMA 200 settimane", _sma(wc, 200)), ("SMA 40 settimane", _sma(wc, 40)), ("SMA 200 giorni", _sma(c, 200)), ("SMA 50 giorni", _sma(c, 50))):
        if np.isfinite(v):
            lv.append({"prezzo": v, "tipo": "media", "cosa": nm, "fonte": "prezzo"})
    for p, cosa in storici or []:
        lv.append({"prezzo": float(p), "tipo": "storico", "cosa": cosa, "fonte": "prezzo"})
    rows = [{"tipo": "liq_long", "prezzo": p, "mld": b, "fonte": liq_fonte, "reale": False} for p, b in liq_long or []]
    rows += [{"tipo": "liq_short", "prezzo": p, "mld": b, "fonte": liq_fonte, "reale": False} for p, b in liq_short or []]
    for r in rows + list(liq or []):
        b, lato = float(r["mld"]), "long" if r["tipo"] == "liq_long" else "short"
        lv.append({"prezzo": float(r["prezzo"]), "tipo": r["tipo"], "fonte": r["fonte"], "usd": b, "reale": bool(r.get("reale")),
                   "cosa": f"liquidazioni di {lato} {'reali' if r.get('reale') else 'stimate'}: {_mld(b)}"})
    lv = [x for x in lv if x.get("struttura") or px * raggio[0] <= x["prezzo"] <= px * raggio[1]]
    for x in lv:
        x["ruolo"], x["dist"] = ("sopra" if x["prezzo"] > px else "sotto"), x["prezzo"] / px - 1
    lv.sort(key=lambda x: -x["prezzo"])
    return {"data": str(last.date()), "prezzo": px, "atr": atr(d), "livelli": lv, "zone": zone(lv, px), "liq_fonte": liq_fonte,
            "candele": [{"d": str(t.date()), "o": round(r.open), "h": round(r.high), "l": round(r.low), "c": round(r.close)}
                        for t, r in d.iloc[-candele:].iterrows()]}


# ------------------------------------------------------------------ giornata in corso: minimo e massimo dopo l'ultima chiusura
def intraday(f: pd.DataFrame, now: pd.Timestamp | None = None, range_fn=None) -> dict:
    """Minimo e massimo del prezzo spot dalla mezzanotte UTC dopo l'ultima candela giornaliera completa di `f` fino a `now`
    (UTC). range_fn(inizio, fine) → {"low", "high", "close", "src", "n"} o None: di default radar/orderbook.price_range.
    Ritorna sempre un dizionario con "stato" e "candele_fino": "ok" (da, a, min, max, ultimo, n, fonte), "assente" (nessuna fonte,
    rete giù, candele giornaliere ferme) o "incoerente" (numeri scartati), con il "motivo". Mai eccezioni, mai numeri inventati."""
    out: dict = {"stato": "assente"}
    try:
        d = f[["open", "high", "low", "close"]].dropna().sort_index()
        last, px = pd.Timestamp(d.index[-1]).normalize(), float(d["close"].iloc[-1])
        out["candele_fino"] = str(last.date())
        now = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz="UTC").tz_localize(None)
        start = last + pd.Timedelta(days=1)
        ore = (now - start) / pd.Timedelta(hours=1)
        if ore <= 0:
            return {**out, "motivo": "nessuna ora dopo l'ultima chiusura"}
        if ore > INTRADAY_MAX_H:
            return _no_intraday({**out, "motivo": f"candele giornaliere ferme da {ore / 24:.1f} giorni"})
        if range_fn is None:
            from .orderbook import price_range as range_fn
        r = range_fn(start, now)
        if not r:
            return _no_intraday({**out, "motivo": "nessuna fonte ha coperto l'intervallo"})
        lo, hi, cl = float(r["low"]), float(r["high"]), float(r.get("close", np.nan))
        if not (np.isfinite(lo) and np.isfinite(hi) and 0 < lo <= hi):
            return _no_intraday({**out, "stato": "incoerente", "motivo": f"minimo {lo} e massimo {hi} non validi ({r.get('src')})"})
        if lo > px * (1 + INTRADAY_TOL) or hi < px * (1 - INTRADAY_TOL):
            return _no_intraday({**out, "stato": "incoerente", "motivo": f"l'intervallo {_usd(lo)} – {_usd(hi)} ({r.get('src')}) non contiene "
                                                                         f"l'ultima chiusura {_usd(px)}"})
        nome, _, passo = str(r.get("src") or "").rpartition("_")
        fonte = FONTI_INTRADAY.get(nome, nome or "candele") + {"1m": ", candele da 1 minuto", "5m": ", candele da 5 minuti"}.get(passo, "")
        out = {"stato": "ok", "candele_fino": out["candele_fino"], "da": start.strftime("%Y-%m-%d %H:%M"), "a": now.strftime("%Y-%m-%d %H:%M"),
               "min": lo, "max": hi, "ultimo": cl if np.isfinite(cl) else None, "n": int(r.get("n") or 0), "fonte": fonte}
        print(f"[livelli] dopo la chiusura del {out['candele_fino']}: minimo {_usd(lo)}, massimo {_usd(hi)} fino alle {out['a']} UTC ({fonte})")
        return out
    except Exception as e:  # noqa: BLE001
        return _no_intraday({**out, "stato": "assente", "motivo": f"errore {type(e).__name__}"})


def _usd(v: float) -> str:
    return f"{v:,.0f} $".replace(",", ".")


def _gm(t) -> str:
    """AAAA-MM-GG[ HH:MM] → GG/MM."""
    return pd.Timestamp(t).strftime("%d/%m")


def _no_intraday(o: dict) -> dict:
    print(f"[livelli] minimo e massimo dopo la chiusura del {o.get('candele_fino', '?')} non usati ({o.get('motivo')}): "
          "i livelli restano quelli delle chiusure giornaliere")
    return o


def separa_toccati(out: dict, intr: dict | None) -> dict:
    """Sposta da out["livelli"] a out["toccati"] i livelli di prezzo (TOCCABILI) già attraversati dopo l'ultima chiusura: sotto
    il prezzo con minimo ≤ livello, sopra con massimo ≥ livello. Ogni toccato porta "toccato" = lato, estremo, intervallo e
    fonte; le zone si rifanno sui soli livelli rimasti. out["intraday"] dichiara sempre stato e ultima candela usata; un dato
    assente, non valido o calcolato su un'altra ultima candela lascia la mappa com'è. out["nota_intraday"]: la stessa cosa in
    una frase per la pagina (fin dove arrivano le candele, intervallo delle ore dopo, livelli già toccati)."""
    intr = dict(intr) if isinstance(intr, dict) else {"stato": "assente"}
    if intr.get("stato") == "ok" and intr.get("candele_fino") != out["data"]:
        intr = {"stato": "incoerente", "motivo": f"intraday calcolato dopo il {intr.get('candele_fino')}, candele fino al {out['data']}"}
    out["toccati"], out["intraday"] = [], {**intr, "candele_fino": out["data"], "toccati": 0}
    out["nota_intraday"] = (f"Livelli calcolati sulle candele giornaliere fino al {_gm(out['data'])}: minimo e massimo delle ore successive "
                            "non disponibili, un livello può essere già stato toccato.")
    try:
        lo, hi = float(intr["min"]), float(intr["max"])
        ok = intr.get("stato") == "ok" and 0 < lo <= hi
    except (KeyError, TypeError, ValueError):
        ok = False
    if not ok:
        if out["intraday"]["stato"] == "ok":
            out["intraday"].update(stato="incoerente", motivo="minimo o massimo mancanti")
        return out
    fino = f"fino alle {pd.Timestamp(intr['a']).strftime('%H:%M')} UTC del {_gm(intr['a'])}" if intr.get("a") else "nelle ore successive"
    rng = f"minimo {_usd(lo)}, massimo {_usd(hi)} {fino}" + (f", {intr['fonte']}" if intr.get("fonte") else "")
    px, keep = out["prezzo"], []
    for x in out["livelli"]:
        sotto = x["prezzo"] <= px
        if x["tipo"] in TOCCABILI and (lo <= x["prezzo"] if sotto else hi >= x["prezzo"]):
            out["toccati"].append({**x, "toccato": {"lato": "minimo" if sotto else "massimo", "estremo": lo if sotto else hi,
                                                    "da": intr.get("da"), "a": intr.get("a"), "fonte": intr.get("fonte")}})
        else:
            keep.append(x)
    if out["toccati"]:
        out["livelli"], out["zone"] = keep, zone(keep, px)
        # ruolo nella frase rispetto all'ultimo prezzo intraday (se c'è), non alla chiusura: 42.000 toccato con BTC a 41.300 è una resistenza
        try:
            ult = float(intr.get("ultimo") or "nan")
        except (TypeError, ValueError):
            ult = float("nan")
        ruolo = lambda x: (("resistenza" if x["prezzo"] > ult else "supporto") if x["tipo"] in ("supporto", "resistenza") and ult > 0
                           else x["tipo"])
        chi = ", ".join(f"{x['cosa'] if x['tipo'] == 'media' else ruolo(x)} {_usd(x['prezzo'])}" for x in out["toccati"])
        print(f"[livelli] già toccati dopo l'ultima chiusura (fuori dalla mappa, senza probabilità): {chi}")
        out["nota_intraday"] = (f"Già toccati dopo la chiusura del {_gm(out['data'])} ({rng}): {chi}. Non sono più fra i livelli da "
                                "raggiungere e non hanno una probabilità di tocco; un livello è rotto solo se la chiusura giornaliera lo supera.")
    else:
        out["nota_intraday"] = (f"Livelli dalle candele giornaliere fino al {_gm(out['data'])}; dopo ({rng}) il prezzo non ha toccato "
                                "nessun supporto, resistenza, media o livello di Fibonacci della mappa.")
    out["intraday"]["toccati"] = len(out["toccati"])
    return out


# ------------------------------------------------------------------ candele per il grafico (sezione Grafico della dashboard)
def serie(f: pd.DataFrame) -> dict:
    """Giornaliero completo in forma compatta: t0 (prima data) + array o/h/l/c (dollari interi) e v (volume spot in BTC, intero).
    Date consecutive dal t0; se mancano giorni c'è anche l'array d delle date. 1D dal giornaliero, 1W e 1M aggregati nel browser."""
    d = f[["open", "high", "low", "close"]].dropna()
    vol = f["spot_vol"].reindex(d.index) if "spot_vol" in f else pd.Series(np.nan, index=d.index)
    full = pd.date_range(d.index[0], d.index[-1], freq="D")
    out = {"t0": str(d.index[0].date()), "n": int(len(d)),
           "o": [round(x) for x in d["open"]], "h": [round(x) for x in d["high"]], "l": [round(x) for x in d["low"]],
           "c": [round(x) for x in d["close"]], "v": [None if v != v else round(float(v)) for v in vol]}
    if len(full) != len(d):
        out["d"] = [str(t.date()) for t in d.index]
    return out


# ------------------------------------------------------------------ fonti delle liquidazioni
def coinglass(path: Path, now: pd.Timestamp | None = None, max_days: int = COINGLASS_MAX_DAYS) -> tuple[list[dict], dict]:
    """File facoltativo compilato a mano: {"data": "AAAA-MM-GG HH:MM", "long": [[prezzo, miliardi], ...], "short": [...]}.
    Ritorna (righe, stato). Stato: assente / valido / vecchio (oltre max_days: righe ignorate) / illeggibile. Mai eccezioni."""
    path = Path(path)
    if not path.is_file():
        return [], {"stato": "assente"}
    try:
        j = json.loads(path.read_text(encoding="utf-8"))
        t = pd.Timestamp(str(j["data"]))
        fonte = f"Coinglass, {t.strftime('%d/%m/%Y %H:%M')}"
        rows = [{"tipo": tipo, "prezzo": float(p), "mld": float(b), "fonte": fonte, "reale": False}
                for key, tipo in (("long", "liq_long"), ("short", "liq_short")) for p, b in j.get(key) or []
                if float(p) > 0 and float(b) > 0]
    except Exception as e:  # noqa: BLE001
        print(f"[livelli] {path.name} illeggibile, ignorato: {e!r}")
        return [], {"stato": "illeggibile"}
    now = now if now is not None else pd.Timestamp.now(tz="Europe/Rome").tz_localize(None)
    age = (now - t) / pd.Timedelta(days=1)
    st = {"data": t.strftime("%Y-%m-%d %H:%M"), "fonte": fonte, "giorni": round(age, 1), "n": len(rows)}
    if age > max_days:
        return [], {**st, "stato": "vecchio"}
    return rows, {**st, "stato": "valido"}


def liq_inputs(report: dict | None, data_dir: Path | None = None, now: pd.Timestamp | None = None) -> tuple[list[dict], list[dict], dict]:
    """(righe per build, fonti presenti, stato del file Coinglass). Prima la mappa stimata del tool (cluster significativi
    di radar/liqmap.clusters, già nel report), poi i livelli reali on-chain, poi il file Coinglass."""
    lm = (report or {}).get("liqmap") or {}
    rows: list[dict] = []
    oc = lm.get("onchain") or {}
    for src, fonte, reale in ((lm, FONTE_STIMA, False), (oc, FONTE_ONCHAIN, True)):
        for key, tipo in (("below", "liq_long"), ("above", "liq_short")):
            cl = [o for o in src.get(key) or [] if isinstance(o, dict) and o.get("price") and o.get("usd") and (reale or o.get("sig"))]
            for o in sorted(cl, key=lambda o: abs(float(o["price"]) - float(src.get("price") or src.get("mid") or o["price"])))[:PER_LATO]:   # le più vicine
                rows.append({"tipo": tipo, "prezzo": float(o["price"]), "mld": float(o["usd"]) / 1e9, "fonte": fonte, "reale": reale})
    cg_rows, cg = coinglass(Path(data_dir) / COINGLASS_FILE, now) if data_dir is not None else ([], {"stato": "assente"})
    rows += cg_rows
    fonti = []
    for f in dict.fromkeys(r["fonte"] for r in rows):
        rr = [r for r in rows if r["fonte"] == f]
        when = cg.get("data") if f == cg.get("fonte") else lm.get("ts") if f == FONTE_STIMA else oc.get("letto_da") or oc.get("ts")
        fonti.append({"fonte": f, "reale": rr[0]["reale"], "n": len(rr), "agg": when})
        ao = ((lm.get("as_of") or {}).get("binance") or {}) if f == FONTE_STIMA else {}
        if ao.get("estimated_h"):   # ore di Binance ricostruite da OKX: dichiarate accanto alla fonte
            fonti[-1]["ricostruite_h"] = int(ao["estimated_h"])
    return rows, fonti, cg


# ------------------------------------------------------------------ unione con il cono (probabilità di tocco a 30 giorni)
def add_probs(out: dict, probs: list[float], weekly: dict | None = None, trail_prob: float | None = None) -> dict:
    """Probabilità (0–100) per livello e per zona (bordo più vicino; 100 se la zona contiene il prezzo) e riga del trailing W3.2."""
    lv = out["livelli"]
    for x, p in zip(lv, probs):
        x["prob"] = None if p is None or p != p else round(p * 100)
    by = {x["prezzo"]: x.get("prob") for x in lv}
    for z in out["zone"]:
        z["prob"] = 100 if z["ruolo"] == "a cavallo" else by.get(z["da"] if z["ruolo"] == "sopra" else z["a"])
    w = weekly or {}
    if w.get("status") == "aperto" and (w.get("trail") or w.get("stop0")):
        tp, px = float(w.get("trail") or w.get("stop0")), out["prezzo"]
        lato = "short" if w.get("side") == "short" else "long"
        lv.append({"prezzo": tp, "tipo": "trailing", "fonte": "W3.2", "ruolo": "sopra" if tp > px else "sotto", "dist": tp / px - 1,
                   "cosa": f"{'trailing' if w.get('trail') else 'stop'} della posizione {lato} aperta, controllo orario",
                   "prob": None if trail_prob is None or trail_prob != trail_prob else round(trail_prob * 100)})
        lv.sort(key=lambda x: -x["prezzo"])
    return out


def compute(f: pd.DataFrame, report: dict | None = None, data_dir: Path | None = None, now: pd.Timestamp | None = None,
            n_paths: int | None = None, intraday: dict | None = None) -> dict:
    """report["livelli"]: mappa dei livelli con fonti delle liquidazioni e probabilità di tocco dal cono (stessi cammini).
    intraday: risultato di intraday(f) (minimo e massimo dopo l'ultima chiusura); i livelli già attraversati vanno in "toccati"
    (separa_toccati) e non ricevono probabilità. None = mappa delle sole chiusure, dichiarato in out["intraday"]."""
    from . import cone
    report = report or {}
    d = f[["open", "high", "low", "close"]].dropna()
    rows, fonti, cg = liq_inputs(report, data_dir, now)
    out = separa_toccati(build(d, liq=rows, storici=STORICI, candele=CANDELE, sr_struttura=True), intraday)
    sr = [x for x in out["livelli"] + out["toccati"] if x.get("struttura")]
    px0 = out["prezzo"]
    print(f"[livelli] struttura: {sum(x['prezzo'] > px0 for x in sr)} resistenze e {sum(x['prezzo'] <= px0 for x in sr)} supporti "
          f"sul prezzo {_usd(px0)} (fino a {SR_MAX} per lato, entro ±{SR_RAGGIO:.0%} o almeno {SR_MIN})")
    for lato, n in (("resistenze", sum(x["prezzo"] > px0 for x in sr)), ("supporti", sum(x["prezzo"] <= px0 for x in sr))):
        if n < SR_MIN:
            print(f"[livelli] ATTENZIONE: solo {n} {lato} di struttura (la storia non ne ha altri su quel lato)")
    w = report.get("weekly") or {}
    tp = float(w.get("trail") or w.get("stop0") or 0) if w.get("status") == "aperto" else 0.0
    prices = [x["prezzo"] for x in out["livelli"]] + ([tp] if tp > 0 else [])
    # probabilità di tocco dai quantili dei cammini del cono (cone.touch_grid): gli stessi numeri che la dashboard ricalcola sul
    # prezzo live con la stessa funzione in JS; alla chiusura coincidono con il calcolo del server
    grid = cone.touch_grid(cone.history(f), **({"n_paths": n_paths} if n_paths else {}))
    pr = [cone.grid_touch_prob(grid, out["prezzo"], x) for x in prices]
    add_probs(out, pr[:len(out["livelli"])], w, pr[-1] if tp > 0 else None)
    i80, i50 = cone.grid_interval(grid, out["prezzo"], 0.8), cone.grid_interval(grid, out["prezzo"], 0.5)
    for x in out["livelli"] + out["toccati"]:
        x["prezzo"], x["dist"] = round(x["prezzo"], 2), round(x["dist"], 5)
    for z in out["zone"]:
        z["da"], z["a"] = round(z["da"], 2), round(z["a"], 2)
    out.update({"atr": round(out["atr"], 1), "fonti_liq": fonti, "coinglass": cg, "nota": NOTA, "nota_liq": NOTA_LIQ, "definizioni": DEF_SR,
                "orizzonte": cone.H, "tocco": grid, "i80": [round(i80[0]), round(i80[1])], "i50": [round(i50[0]), round(i50[1])],
                "nota_prob": NOTA_PROB, "serie": serie(f)})
    out.pop("liq_fonte", None)
    out.pop("candele", None)          # il grafico usa "serie" (tutto il giornaliero con i volumi)
    return out


if __name__ == "__main__":      # prova: python -m radar.livelli
    from .data import DATA_DIR, load_all
    from .features import build_features
    _f = build_features(load_all())
    o = compute(_f, {}, DATA_DIR, intraday=intraday(_f))
    print(json.dumps({k: v for k, v in o.items() if k not in ("serie", "tocco")}, ensure_ascii=False, indent=1)[:3000])
