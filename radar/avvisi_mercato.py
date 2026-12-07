"""Avvisi Telegram INFORMATIVI di mercato (research/avvisi/RISULTATI.md «SOGLIE RACCOMANDATE», Lezione 138; approvati
dall'utente il 06/12/2026). Solo messaggi: W3.2 non cambia (dati, segnali, stop, posizioni, chiavi esistenti di data/state.json).

Tre avvisi, BTC ed ETH, valutati a ogni giro orario (radar/cli.py, dopo W3.2, isolati con _soft):
- formazione_w32 🟠  domenica, primo giro dalle 20:00 UTC con prezzi orari freschi: W3.2 senza posizione (stato «nessuno») e
  preview.outcome(dati fino a sabato, ultima chiusura oraria, 0) = long/short → «Ingresso W3.2 probabile stanotte». Una sola
  valutazione per asset e settimana (regola FD: precisione storica 100%, 4 ore di anticipo).
- stop_vicino 🟠     ultima chiusura oraria dal lato giusto ed entro il 2% dal livello sorvegliato dal controllo orario
  (stessa regola di weekly.check_intraday: trailing del modello o stop del piano, con l'apertura del giorno d'ingresso, e il più
  protettivo con l'ultimo comunicato); nessun avviso se dopo la chiusura giornaliera il livello è già stato toccato (lì parte
  «Stop toccato»). Pausa 12 ore per posizione e livello arrotondato al dollaro.
- movimento_forte ⚪ |rendimento log| dell'ultima ora > K·σ, o delle ultime 4 ore > K·σ·2; σ = deviazione standard dei
  rendimenti log orari delle 720 ore precedenti (ora corrente esclusa, minimo 600), K = 5. Pausa 6 ore per asset e direzione
  (comune a 1h e 4h). Per BTC una riga descrittiva con le liquidazioni reali dell'ultima ora (radar/liqsources.summary, solo file).

Anti-rumore, solo per gli ⚪ (i messaggi 🟠/🔴 partono subito, con suono, come quelli di W3.2):
- notte 23:00–07:00 Europe/Rome: gli ⚪ non partono e si accodano; al primo giro dalle 07:00 escono in UN messaggio riepilogativo;
- tetto: al massimo TETTO avvisi ⚪ singoli per giorno (ora italiana). Scelta: oltre il tetto l'avviso non si perde, entra nella
  coda e arriva nel riepilogo delle 07:00 del giorno dopo (il riepilogo non conta nel tetto). La coda tiene al massimo MAX_CODA
  righe; le eccedenti si contano e il riepilogo lo dice («+N non elencati»). Un ⚪ non confermato da Telegram entra nella coda
  e parte nel riepilogo del giro dopo;
- gli ⚪ (anche il riepilogo) partono con disable_notification=True (notifica silenziosa).

Stato: una sola chiave st["avvisi_mercato"] (formazione, stop, movimento, ultima_ora, giorno, inviati, coda, scartati), salvata
da cli con le altre in modo atomico. Prezzi orari: data-api.binance.vision (raggiungibile dai runner GitHub negli USA; fapi no),
riserva Coinbase Exchange; timeout brevi, solo ore chiuse, mai eccezioni. Dati più vecchi di MAX_ETA_H ore, vuoti o incoerenti
con la chiusura giornaliera di W3.2: nessun avviso per quell'asset (riga nel log), nessun dato inventato.
"""
from __future__ import annotations

import math
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

from . import telegram as tg

KEY = "avvisi_mercato"
ASSETS = ("BTC", "ETH")
SYMBOL = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
COINBASE = {"BTC": "BTC-USD", "ETH": "ETH-USD"}
K = 5.0
SIG_N, SIG_MIN = 720, 600
STOP_X = 0.02
PAUSA_STOP_H, PAUSA_MOV_H = 12, 6
FORMAZIONE_ORA = 20            # domenica, dalle 20:00 UTC
MAX_ETA_H = 2.0                # ultima candela oraria chiusa più vecchia di così: nessun avviso
MAX_SCARTO = 0.01              # chiusura oraria delle 23:00 contro chiusura giornaliera di W3.2: oltre l'1% dati incoerenti
ORE = 760                      # candele orarie richieste (720 per σ + 4h + margine)
TIMEOUT = 10
TETTO = 4                      # avvisi ⚪ singoli al giorno (ora italiana)
MAX_CODA = 20
NOTTE = (23, 7)                # 23:00–07:00 Europe/Rome
ROMA = ZoneInfo("Europe/Rome")
PAUSA_EVAL_MAX = 3             # candele recuperate al massimo dopo un giro saltato (movimento forte)


# ------------------------------------------------------------------ prezzi orari (solo ore chiuse)

def _frame(rows: list, cols: tuple) -> pd.DataFrame:
    d = pd.DataFrame(rows, columns=list(cols))
    d = d[["t", "open", "high", "low", "close"] + (["quote_volume"] if "quote_volume" in cols else [])]
    return d.set_index("t").astype(float).sort_index()


def _qv(x: list, i: int, mult=None) -> float:
    """Volume in valuta di quotazione dalla riga x (colonna i); NaN se la fonte non lo dà (mai uno zero inventato)."""
    try:
        v = float(x[i])
        return v * float(mult) if mult is not None else v
    except (IndexError, TypeError, ValueError):
        return float("nan")


def _binance(asset: str, get) -> pd.DataFrame:
    r = get("https://data-api.binance.vision/api/v3/klines",
            params={"symbol": SYMBOL[asset], "interval": "1h", "limit": ORE}, timeout=TIMEOUT)
    r.raise_for_status()
    rows = [list(x[:5]) + [_qv(x, 7)] for x in r.json()]            # x[7] = volume in USDT (profilo di volume del Grafico)
    d = _frame(rows, ("t", "open", "high", "low", "close", "quote_volume"))
    d.index = pd.to_datetime(pd.to_numeric(d.index), unit="ms")
    return d


def _coinbase(asset: str, get, now: pd.Timestamp) -> pd.DataFrame:
    """Riserva: Coinbase Exchange, 300 candele per chiamata ([time, low, high, open, close, volume], secondi)."""
    rows, end = [], now.floor("h")
    for _ in range(math.ceil(ORE / 300)):
        start = end - pd.Timedelta(hours=300)
        r = get(f"https://api.exchange.coinbase.com/products/{COINBASE[asset]}/candles",
                params={"granularity": 3600, "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "end": end.strftime("%Y-%m-%dT%H:%M:%SZ")}, timeout=TIMEOUT)
        r.raise_for_status()
        rows += [[x[0], x[3], x[2], x[1], x[4], _qv(x, 5, x[4] if len(x) > 4 else None)] for x in r.json()]  # BTC × chiusura ≈ USD
        end = start
    d = _frame(rows, ("t", "open", "high", "low", "close", "quote_volume"))
    d.index = pd.to_datetime(pd.to_numeric(d.index), unit="s")
    return d[~d.index.duplicated(keep="last")]


_ULTIMO: dict = {}             # {asset: (ora del giro arrotondata, candele, fonte)}: le riusa hourly_giro nello stesso giro


def hourly_giro(asset: str, now: pd.Timestamp, get=None) -> tuple[pd.DataFrame | None, str | None]:
    """Come hourly(), ma riusa le candele già scaricate in questo giro (stessa ora UTC): il Grafico (radar/livelli_famiglie.py)
    non scarica una seconda volta le 760 ore degli avvisi. Se gli avvisi non le hanno lette, prova a scaricarle ora."""
    c = _ULTIMO.get(asset)
    if c and c[0] == now.floor("h") and c[1] is not None:
        return c[1].copy(), c[2]
    return hourly(asset, now, get)


def hourly(asset: str, now: pd.Timestamp, get=None) -> tuple[pd.DataFrame | None, str | None]:
    """Candele orarie chiuse (indice = apertura, UTC senza fuso) e nome della fonte; (None, None) se nessuna fonte risponde.
    Colonne open/high/low/close e quote_volume (USDT da Binance; da Coinbase volume in BTC × chiusura, NaN se assente)."""
    d, name = _hourly(asset, now, get)
    _ULTIMO[asset] = (now.floor("h"), d, name)
    return d, name


def _hourly(asset: str, now: pd.Timestamp, get=None) -> tuple[pd.DataFrame | None, str | None]:
    get = get or requests.get
    for name, fn in (("Binance spot", lambda: _binance(asset, get)), ("Coinbase", lambda: _coinbase(asset, get, now))):
        try:
            d = fn()
        except Exception as e:  # noqa: BLE001
            print(f"[avvisi] {asset} candele orarie {name} non lette ({type(e).__name__})")
            continue
        d = d[d.index + pd.Timedelta(hours=1) <= now]            # solo ore chiuse
        d = d[(d[["open", "high", "low", "close"]] > 0).all(axis=1)]
        if len(d):
            return d, name
        print(f"[avvisi] {asset} candele orarie {name} vuote")
    return None, None


def quality(asset: str, h: pd.DataFrame | None, now: pd.Timestamp, cur: dict | None = None) -> dict:
    """Controlli del giro: dati presenti e freschi (≤ MAX_ETA_H ore), buchi, coerenza con la chiusura giornaliera di W3.2.
    {"ok": prezzi utilizzabili, "coerente": livelli W3.2 confrontabili, "eta_h", "buchi", "nota"}."""
    out = {"ok": False, "coerente": False, "eta_h": None, "buchi": 0, "nota": None}
    if h is None or not len(h):
        out["nota"] = "candele orarie assenti"
        return out
    eta = (now - (h.index[-1] + pd.Timedelta(hours=1))) / pd.Timedelta(hours=1)
    out["eta_h"] = round(float(eta), 2)
    full = pd.date_range(h.index[0], h.index[-1], freq="h")
    out["buchi"] = int(len(full) - len(h))
    if eta > MAX_ETA_H:
        out["nota"] = f"candele orarie vecchie di {eta:.1f} ore (ultima {h.index[-1]:%d/%m %H:%M} UTC)"
        return out
    out["ok"] = True
    out["coerente"] = True
    if cur and cur.get("date") and cur.get("price"):
        t23 = pd.Timestamp(cur["date"]) + pd.Timedelta(hours=23)
        if t23 in h.index:
            sc = abs(float(h.loc[t23, "close"]) / float(cur["price"]) - 1)
            if sc > MAX_SCARTO:
                out["coerente"] = False
                out["nota"] = (f"chiusura oraria delle 23:00 del {tg.dm(cur['date'])} diversa dalla giornaliera di W3.2 del "
                               f"{sc * 100:.1f}%")
    return out


# ------------------------------------------------------------------ avviso 1: ingresso W3.2 in formazione

def formazione(asset: str, cur: dict | None, f: pd.DataFrame | None, h: pd.DataFrame, now: pd.Timestamp, am: dict) -> dict | None:
    """Domenica dalle 20:00 UTC, una sola valutazione per asset e settimana. None = niente da valutare (o già fatto);
    {"valutato": True, "evento": None} = valutato senza segnale; altrimenti evento con lato, prezzo, stop e fascia."""
    sun = str(now.date())
    if now.day_of_week != 6 or now.hour < FORMAZIONE_ORA or (am.get("formazione") or {}).get(asset) == sun:
        return None
    if not cur or f is None or not len(f):
        return None
    sat = now.normalize() - pd.Timedelta(days=1)
    ff = f[f["close"].notna()]
    if ff.index[-1].normalize() != sat or str(cur.get("date")) != str(sat.date()):
        print(f"[avvisi] {asset} formazione W3.2: dati giornalieri non fino a sabato (ultimo {ff.index[-1].date()}), non valutata")
        return None
    if cur.get("status") != "nessuno":           # posizione aperta, ingresso o uscita in sospeso
        return {"valutato": True, "evento": None}
    from . import preview, weekly
    C = float(h["close"].iloc[-1])
    out = preview.outcome(ff, C, 0)
    if out not in ("long", "short"):
        return {"valutato": True, "evento": None}
    sg = 1 if out == "long" else -1
    ev = {"tipo": "formazione_w32", "asset": asset, "side": out, "price": C,
          "t": str(h.index[-1] + pd.Timedelta(hours=1)), "stop": None, "stop_pct": None, "fascia": None}
    try:
        bar = preview.proj_bar(ff, C)
        p = weekly.plan(sg, C, float(bar["atr"]), float(bar["ema21"]), float(cur.get("capital") or 0) or 1.0, asset)
        ev["stop"], ev["stop_pct"] = p["stop"], p["stop_pct"]
    except Exception as e:  # noqa: BLE001
        print(f"[avvisi] {asset} stop previsto non calcolato: {e!r}")
    try:
        sc = preview.scenarios(ff, 0, preview.current_flow(ff), preview.thresholds(weekly.weekly_bars(ff)))
        ev["fascia"] = tg._signal_band(sc, out)
    except Exception as e:  # noqa: BLE001
        print(f"[avvisi] {asset} fascia di chiusura non calcolata: {e!r}")
    return {"valutato": True, "evento": ev}


def format_formazione(ev: dict) -> str:
    a, side = ev["asset"], ev["side"]
    S = tg.side_up(side)
    stop = (f"🛑 Stop previsto: ~{tg.usd(ev['stop'])} ({'−' if side == 'long' else '+'}{tg.num(ev['stop_pct'], 1)}% dal prezzo)"
            if ev.get("stop") is not None else None)
    return tg.msg(
        tg.head("🟠", a, f"Ingresso W3.2 probabile stanotte: {S}"),
        f"Prezzo: <b>{tg.usd(ev['price'])}</b> (chiusura oraria delle {pd.Timestamp(ev['t']):%H:%M} UTC)",
        f"Se la settimana chiudesse a questo prezzo scatterebbe {tg.art(side)}"
        + (f" ({side} se chiude {ev['fascia']})." if ev.get("fascia") else "."),
        stop,
        "La conferma arriva con il messaggio «Nuovo segnale» dopo la chiusura delle 00:00 UTC.",
        tg.details("Avviso informativo: decide solo la chiusura settimanale di domenica (UTC); fino ad allora il prezzo può "
                   "cambiare l'esito. Nessuna azione ora, W3.2 non cambia.",
                   "Controllo della domenica alle 20:00 UTC: dal 2021 sempre confermato dalla chiusura (BTC 14 su 14, ETH 13 "
                   "su 13), ma solo 4 ore di anticipo."),
        tg.foot())


# ------------------------------------------------------------------ avviso 2: stop vicino

def livello_stop(cur: dict | None, h: pd.DataFrame | None, told: float | None = None) -> float | None:
    """Livello sorvegliato dal controllo orario, con la stessa regola di weekly.check_intraday (h = ore dopo la chiusura
    giornaliera di cur["date"]); None senza posizione né ingresso in sospeso ("uscita" compresa, come check_intraday)."""
    if not cur or h is None or not len(h):
        return None
    if cur.get("status") == "aperto":
        model = float(cur["trail"])
    elif cur.get("status") == "segnale":
        model = float(cur["plan"]["stop"])
    else:
        return None
    sg = 1 if cur.get("side") == "long" else -1
    if cur["status"] == "segnale" and cur["plan"].get("trail_dist") is not None:
        tl = float(h["open"].iloc[0]) - sg * float(cur["plan"]["trail_dist"])
        model = max(model, tl) if sg > 0 else min(model, tl)
    return model if told is None else (max(model, told) if sg > 0 else min(model, told))


def stop_vicino(asset: str, cur: dict | None, h: pd.DataFrame, told: float | None, am: dict) -> dict | None:
    if not cur or cur.get("status") not in ("aperto", "segnale"):
        return None
    hs = h[h.index >= pd.Timestamp(cur["date"]) + pd.Timedelta(days=1)]
    L = livello_stop(cur, hs, told)
    if L is None:
        return None
    sg = 1 if cur["side"] == "long" else -1
    toccato = float(hs["low"].min()) <= L if sg > 0 else float(hs["high"].max()) >= L
    if toccato:                                   # già toccato: è il caso di «Stop toccato» (weekly.check_intraday)
        return None
    C = float(hs["close"].iloc[-1])
    dist = (C - L) / C * sg
    if not (0 < dist <= STOP_X):
        return None
    T = hs.index[-1] + pd.Timedelta(hours=1)
    key = f"{asset}:{cur.get('signal_date')}:{L:.0f}"
    last = (am.get("stop") or {}).get(key)
    if last and T - pd.Timestamp(last) < pd.Timedelta(hours=PAUSA_STOP_H):
        return None
    return {"tipo": "stop_vicino", "asset": asset, "side": cur["side"], "level": L, "price": C, "dist": dist, "t": str(T),
            "key": key, "status": cur["status"], "entry": cur.get("entry"), "entry_px": cur.get("entry_px")}


def format_stop_vicino(ev: dict, w: dict | None = None) -> str:
    from .weekly import exit_at
    a, side = ev["asset"], ev["side"]
    res = exit_at(w, ev["level"]) if w and w.get("status") == "aperto" and w.get("side") == side else None
    pos = (f"{tg.side_up(side)} dal {tg.dm(ev['entry'])} a {tg.usd(ev['entry_px'])}" if ev.get("entry") and ev.get("entry_px")
           else f"{tg.side_up(side)} in ingresso all'apertura")
    return tg.msg(
        tg.head("🟠", a, f"Stop vicino: prezzo a {tg.num(ev['dist'] * 100, 1)}% dal livello"),
        f"Livello: <b>{tg.usd(ev['level'])}</b> · prezzo {tg.usd(ev['price'])} (chiusura oraria delle "
        f"{pd.Timestamp(ev['t']):%H:%M} UTC)",
        f"Posizione: {pos}",
        f"Esito a questo livello: {tg.money(*res)}" if res else None,
        "Nessuna azione ora: se il livello viene toccato arriva subito l'avviso «Stop toccato».",
        tg.details("Livello = quello del controllo orario (il più protettivo fra l'uscita automatica del modello e l'ultima "
                   "comunicata). Avviso informativo alla distanza del 2%: dal 2021 raro (circa 1 l'anno su BTC) e gli stop "
                   "di W3.2 scattano spesso su crolli improvvisi, senza preavviso."),
        tg.foot())


# ------------------------------------------------------------------ avviso 3: movimento forte

def movimenti(asset: str, h: pd.DataFrame, am: dict, k: float = K) -> tuple[list[dict], str | None]:
    """Movimenti forti sulle candele chiuse non ancora valutate (al massimo PAUSA_EVAL_MAX, la sola ultima al primo giro).
    Restituisce (eventi, apertura dell'ultima candela valutata)."""
    full = h["close"].reindex(pd.date_range(h.index[0], h.index[-1], freq="h"))
    lr = np.log(full).diff()
    sig = lr.rolling(SIG_N, min_periods=SIG_MIN).std().shift(1)
    r4 = np.log(full / full.shift(4))
    prev = (am.get("ultima_ora") or {}).get(asset)
    idx = [t for t in h.index[-PAUSA_EVAL_MAX:] if prev is None or t > pd.Timestamp(prev)]
    if prev is None:
        idx = idx[-1:]
    last = dict((am.get("movimento") or {}))
    out = []
    for t in idx:
        s = sig.get(t)
        if s is None or not np.isfinite(s) or s <= 0:
            continue
        e1 = bool(abs(lr[t]) > k * s) if np.isfinite(lr[t]) else False
        e4 = bool(abs(r4[t]) > k * s * 2.0) if np.isfinite(r4[t]) else False
        if not (e1 or e4):
            continue
        ret, win = (float(lr[t]), 1) if e1 else (float(r4[t]), 4)
        d = 1 if ret > 0 else -1
        T = t + pd.Timedelta(hours=1)
        key = f"{asset}:{'+' if d > 0 else '-'}"
        if key in last and T - pd.Timestamp(last[key]) < pd.Timedelta(hours=PAUSA_MOV_H):
            continue
        last[key] = str(T)
        out.append({"tipo": "movimento_forte", "asset": asset, "dir": d, "ore": win, "pct": (math.exp(ret) - 1) * 100,
                    "sigma": abs(ret) / s, "price": float(full[t]), "t": str(T), "key": key})
    return out, (str(idx[-1]) if idx else prev)


def liq_riga(liq: dict | None, now: pd.Timestamp) -> str | None:
    """Liquidazioni reali di BTC dell'ultima ora (liqsources.summary), solo descrittive; None se assenti o ferme."""
    if not liq or liq.get("stale"):
        return None
    t = (liq.get("total") or {}).get("1h") or {}
    if not t.get("n"):
        return None
    nx = sum(1 for p in (liq.get("per_exchange") or {}).values() if (p.get("1h") or {}).get("n"))
    return (f"Liquidazioni reali dell'ultima ora: long {tg.num(t['long_usd'] / 1e6, 1)} M$ · short "
            f"{tg.num(t['short_usd'] / 1e6, 1)} M$ ({nx} exchange)")


def _finestra(n: int) -> str:
    return "1 ora" if n == 1 else f"{n} ore"


def riga_movimento(ev: dict) -> str:
    """Riga breve per il riepilogo: '05/12 02:00 UTC · BTC −4,20% in 1 ora · $86.300'."""
    return (f"{pd.Timestamp(ev['t']):%d/%m %H:%M} UTC · {ev['asset']} {tg.pc(ev['pct'])} in {_finestra(ev['ore'])} · "
            f"{tg.usd(ev['price'])}")


def format_movimento(ev: dict, liq: str | None = None) -> str:
    return tg.msg(
        tg.head("⚪", ev["asset"], f"Movimento forte: {tg.pc(ev['pct'])} in {_finestra(ev['ore'])}"),
        f"Prezzo: <b>{tg.usd(ev['price'])}</b> (chiusura oraria delle {pd.Timestamp(ev['t']):%H:%M} UTC)",
        f"Ampiezza: {tg.num(ev['sigma'], 1)} volte la volatilità oraria dei 30 giorni precedenti (soglia "
        f"{tg.num(K * (2 if ev['ore'] == 4 else 1), 0)})",
        tg.esc(liq) if liq else None,
        tg.details(f"Soglia: {tg.num(K, 0)} volte la deviazione standard dei rendimenti orari delle 720 ore precedenti "
                   f"({tg.num(2 * K, 0)} volte sulla finestra di 4 ore); circa 3 avvisi al mese per asset dal 2021.",
                   "Solo descrittivo: non è un segnale, W3.2 non cambia."))


# ------------------------------------------------------------------ anti-rumore e riepilogo

def roma(now: pd.Timestamp) -> pd.Timestamp:
    return pd.Timestamp(now).tz_localize("UTC").tz_convert(ROMA)


def notte(now: pd.Timestamp) -> bool:
    h = roma(now).hour
    return h >= NOTTE[0] or h < NOTTE[1]


def consegna(now: pd.Timestamp, motivo: str) -> str:
    """Giorno (ora italiana) del riepilogo che porterà una riga accodata: la mattina dopo per la notte dalle 23 e per il tetto."""
    r = roma(now)
    if motivo == "tetto" or r.hour >= NOTTE[0]:
        return str((r + pd.Timedelta(days=1)).date())
    return str(r.date())


def accoda(am: dict, ev: dict, riga: str, now: pd.Timestamp, motivo: str) -> None:
    q = am.setdefault("coda", [])
    if len(q) >= MAX_CODA:
        am["scartati"] = int(am.get("scartati") or 0) + 1
        return
    q.append({"t": ev["t"], "tipo": ev["tipo"], "asset": ev["asset"], "riga": riga, "motivo": motivo,
              "consegna": consegna(now, motivo)})


def format_riepilogo(items: list[dict], scartati: int = 0) -> str:
    items = sorted(items, key=lambda x: str(x.get("t") or ""))      # in ordine di tempo (notte e tetto mescolati)
    n = len(items) + scartati
    notturni = any(x.get("motivo") == "notte" for x in items)
    tetto = any(x.get("motivo") == "tetto" for x in items)
    titolo = "Avvisi di mercato della notte" if notturni and not tetto else "Avvisi di mercato in attesa"
    why = []
    if notturni:
        why.append("fra le 23:00 e le 07:00 (ora italiana) gli avvisi informativi non partono e si raccolgono qui")
    if tetto:
        why.append(f"oltre {TETTO} avvisi informativi in un giorno i successivi arrivano la mattina dopo")
    if any(x.get("motivo") == "invio" for x in items):
        why.append("un avviso non consegnato al primo tentativo è riproposto qui")
    return tg.msg(
        tg.head("⚪", None, f"{titolo} · {n}"),
        *[f"• {tg.esc(x['riga'])}" for x in items],
        f"• +{scartati} non elencati" if scartati else None,
        tg.details(*(s[:1].upper() + s[1:] + "." for s in why), "Solo descrittivi: W3.2 non cambia."))


def _gc(am: dict, now: pd.Timestamp) -> None:
    """Pulizia: pause scadute, formazione delle settimane passate."""
    lim = now - pd.Timedelta(days=2)
    for k in ("stop", "movimento"):
        am[k] = {x: v for x, v in (am.get(k) or {}).items() if pd.Timestamp(v) >= lim}
    am["formazione"] = {a: d for a, d in (am.get("formazione") or {}).items() if pd.Timestamp(d) >= now - pd.Timedelta(days=8)}


def _send(send, text: str, silenzioso: bool):
    return send(text, disable_notification=True) if silenzioso else send(text)


# ------------------------------------------------------------------ giro

def update(st: dict, now: pd.Timestamp, assets: dict, send=None, get=None, liq=None, told=None) -> dict:
    """Giro orario. assets = {"BTC": (cur, f), "ETH": (cur, f)} (cur = weekly.evaluate, f = feature giornaliere; None se non
    calcolati). Scrive solo st["avvisi_mercato"]; `told` = {asset: ultimo stop comunicato} (weekly.told_level, sola lettura).
    `liq` = funzione che restituisce liqsources.summary() (solo per BTC). Restituisce un riepilogo per il log."""
    send = send or tg.send
    am = st.setdefault(KEY, {})
    rk = str(roma(now).date())
    if am.get("giorno") != rk:
        am["giorno"], am["inviati"] = rk, 0
    log = {"inviati": [], "accodati": [], "riepilogo": 0, "note": []}

    # 1) riepilogo della coda (notte, tetto, invii falliti) al primo giro fuori dalla notte
    q = am.get("coda") or []
    due = [x for x in q if x.get("consegna", rk) <= rk]
    if not notte(now) and due:
        items = due
        if _send(send, format_riepilogo(items, int(am.get("scartati") or 0)), True):
            am["coda"] = [x for x in q if x not in items]
            am["scartati"] = 0
            log["riepilogo"] = len(items)
        else:
            print("[avvisi] riepilogo non confermato da Telegram: si riprova al prossimo giro")

    liq_txt = None
    for a in ASSETS:
        cur, f = (assets or {}).get(a) or (None, None)
        h, src = hourly(a, now, get)
        qc = quality(a, h, now, cur)
        if not qc["ok"]:
            log["note"].append(f"{a}: {qc['nota']}")
            print(f"[avvisi] {a}: nessun avviso ({qc['nota']})")
            continue
        if qc["buchi"]:
            print(f"[avvisi] {a}: {qc['buchi']} ore mancanti nelle candele orarie ({src})")
        oranges = []
        if qc["coerente"]:
            fm = formazione(a, cur, f, h, now, am)
            if fm and fm["evento"]:
                oranges.append((fm["evento"], format_formazione(fm["evento"]), "formazione"))
            elif fm:
                am.setdefault("formazione", {})[a] = str(now.date())
            sv = stop_vicino(a, cur, h, (told or {}).get(a), am)
            if sv:
                oranges.append((sv, format_stop_vicino(sv, cur), "stop"))
        else:
            log["note"].append(f"{a}: {qc['nota']}")
            print(f"[avvisi] {a}: formazione e stop vicino non valutati ({qc['nota']})")
        for ev, text, kind in oranges:   # 🟠: subito, con suono, a qualunque ora e fuori dal tetto
            if _send(send, text, False):
                if kind == "formazione":
                    am.setdefault("formazione", {})[a] = str(now.date())
                else:
                    am.setdefault("stop", {})[ev["key"]] = ev["t"]
                log["inviati"].append(ev["tipo"] + ":" + a)
            else:
                print(f"[avvisi] {a} {ev['tipo']} non confermato da Telegram: si riprova al prossimo giro")
        mv, ultima = movimenti(a, h, am)
        am.setdefault("ultima_ora", {})[a] = ultima
        for ev in mv:                   # ⚪: notte e tetto
            am.setdefault("movimento", {})[ev["key"]] = ev["t"]
            if a == "BTC" and liq_txt is None and liq is not None:
                try:
                    liq_txt = liq_riga(liq(), now) or ""
                except Exception as e:  # noqa: BLE001
                    print(f"[avvisi] liquidazioni dell'ultima ora non lette: {e!r}")
                    liq_txt = ""
            recente = now - pd.Timestamp(ev["t"]) <= pd.Timedelta(hours=1)
            text = format_movimento(ev, liq_txt if (a == "BTC" and recente) else None)
            if notte(now):
                accoda(am, ev, riga_movimento(ev), now, "notte")
                log["accodati"].append(ev["tipo"] + ":" + a)
            elif int(am.get("inviati") or 0) >= TETTO:
                accoda(am, ev, riga_movimento(ev), now, "tetto")
                log["accodati"].append(ev["tipo"] + ":" + a)
            elif _send(send, text, True):
                am["inviati"] = int(am.get("inviati") or 0) + 1
                log["inviati"].append(ev["tipo"] + ":" + a)
            else:
                print(f"[avvisi] {a} movimento forte non confermato da Telegram: entra nel riepilogo del prossimo giro")
                accoda(am, ev, riga_movimento(ev), now, "invio")
                log["accodati"].append(ev["tipo"] + ":" + a)
    _gc(am, now)
    print(f"[avvisi] inviati {log['inviati']} · accodati {log['accodati']} · riepilogo {log['riepilogo']} · "
          f"oggi {am.get('inviati', 0)}/{TETTO} informativi")
    return log
