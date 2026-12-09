"""Registro dei trade reali via Telegram: l'utente scrive al bot cosa ha eseguito (Bybit/OKX), il workflow orario
legge i messaggi nuovi (getUpdates), salva in data/journal.json e risponde con una conferma breve.

Comandi (W3.2 su BTC ed ETH):
  /entrato <prezzo> [quantità] [btc|eth] [long|short] [comm <$>] [importo <$>] · ingresso eseguito
  /aggiungi <prezzo> [quantità] [comm <$>] · un altro pezzo dello stesso ingresso (ordine riempito in più volte)
  /uscito <prezzo> [quantità] [comm <$>] [motivo] · uscita (con una quantità minore di quella aperta: uscita parziale)
  /nonentro [btc|eth] · non segui il segnale (ingresso o uscita) che attende conferma: chiude i promemoria (radar/conferme.py)
  /exchange bybit|okx · /registro · /aiuto
  Asset: scritto (btc/eth) o dedotto dal prezzo (≥ 20.000 $ = BTC, sotto = ETH). Strategia: W3.2, salvo la parola «breve».
Breve termine (09/12/2026): la parola chiave «breve», in qualsiasi posizione dopo il comando, in /entrato, /aggiungi, /uscito e
/registro registra un'operazione di breve termine (strategy "breve") con lo stesso bot. Stop facoltativo solo con «breve»:
/entrato 50549 0,1 btc long breve stop 49500 (rischio in $ e in R). Le operazioni brevi restano fuori da tutto ciò che
riguarda W3.2: confronto col modello (compare, averages, real_vs_model, link), attese di conferma (conferme.confermata),
riferimenti j["ref"]; /uscito … breve chiude l'ultima breve aperta dell'asset e non tocca un W3.2 aperto; /uscito senza
«breve» resta su W3.2 e, se c'è solo una breve aperta, chiede di aggiungere la parola. /registro breve = ultime brevi con
riepilogo; breve_registro(j) dà gli stessi dati alla pagina (report["breve"]["registro"]).
Tolti il 05/12/2026 (stato/BOT-STATI.md, «Da togliere»): la seconda tranche di v2 e la scelta «v2» (strategia spenta dal
12/11/2026; le operazioni v2 già nel registro restano leggibili), i comandi dei wallet osservati (in pausa dal 22/11/2026) e i
post inoltrati del trader seguito con i comandi /trade e /trader (modulo tolto; i post già salvati restano in
data/xinbox/posts.json, non più letti da nessuno). Foto, inoltri e testo libero si ignorano senza risposta.
Si accettano solo i messaggi della chat TELEGRAM_CHAT_ID (gli altri si ignorano senza risposta). Offset di getUpdates in
data/state.json (chiave "tg_offset"). Una risposta che Telegram non conferma resta in data/state.json (chiave "tg_pending") e riparte al giro
dopo (al massimo 3 tentativi, entro 24 ore): il comando è già registrato e non si riesegue. Il confronto col segnale (prezzo, slippage %, ritardo in ore) si completa con
link(report) dopo il calcolo del segnale: i giri di ricerca usano lo slippage reale misurato (RESEARCH.md).
"""
from __future__ import annotations

import json
import os
import re

import pandas as pd
import requests

from .data import DATA_DIR, write_atomic

JOURNAL_FILE = DATA_DIR / "journal.json"
STATE_FILE = DATA_DIR / "state.json"
EXCHANGE = "bybit/okx"
W_V2 = (0.4, 0.6)   # pesi delle due tranche di v2 se la quantità non è indicata

HELP = ("📒 <b>Diario delle operazioni vere · W3.2 su BTC ed ETH</b>\n"
        "/entrato 65150 0,45 btc comm 14,7 · ingresso eseguito: prezzo, quantità (BTC o ETH), commissioni in $\n"
        "/entrato 2150 importo 29000 eth · in alternativa alla quantità, l'importo in $\n"
        "/aggiungi 65300 0,05 comm 1,6 · altro pezzo dello stesso ingresso\n"
        "/uscito 59800 btc comm 13,5 · uscita (con una quantità minore di quella aperta: uscita parziale)\n"
        "/nonentro btc · non segui il segnale (o non eri in posizione all'uscita): niente altri promemoria\n"
        "/registro · ultime operazioni vere contro il modello · /exchange bybit|okx\n"
        "Breve termine: aggiungi «breve» ai comandi, es. /entrato 50549 0,1 btc long breve stop 49500 · "
        "/uscito 51200 btc breve · /registro breve. Stop facoltativo (rischio in $ e in R); resta fuori dal confronto con W3.2.\n"
        "Asset, lato e segnale si deducono se non li scrivi (BTC se il prezzo è ≥ $20.000, altrimenti ETH). "
        "Commissioni: il totale in $ dell'eseguito (funding incluso, se vuoi). Virgola o punto vanno bene.\n"
        "Confronto con il modello e slittamento: al giro dopo, e nella pagina Movimenti («Reale contro modello»).\n"
        "Il bot legge i messaggi a ogni giro orario: la risposta arriva entro un'ora.")
ASSETS = ("BTC", "ETH")
ETH_MAX = 20000.0   # prezzo sotto il quale, senza asset scritto, l'operazione è su ETH
FEE_WORDS = ("comm", "commissione", "commissioni", "fee", "fees")
AMOUNT_WORDS = ("importo", "usd", "usdt", "dollari")
BREVE = "breve"            # strategy delle operazioni di breve termine e parola chiave dei comandi
BREVE_WORDS = ("breve",)
STOP_WORDS = ("stop", "sl")   # solo con «breve» in /entrato e /aggiungi: senza, «stop» resta il motivo dell'uscita


# ---------------------------------------------------------------- file

def _read(path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def load() -> dict:
    j = _read(JOURNAL_FILE, {})
    j.setdefault("exchange", EXCHANGE)
    j.setdefault("trades", [])
    j.setdefault("ref", {})
    return j


def save(j: dict) -> None:
    write_atomic(JOURNAL_FILE, json.dumps(j, indent=1, default=str))


# ---------------------------------------------------------------- parsing

def num(s: str, price: bool = True) -> float | None:
    """'67.500' / '67,500' / '67500,5' / '67.500,5' -> float. Con un solo separatore seguito da 3 cifre, per i prezzi
    è il separatore delle migliaia (67.500 = 67500); per le quantità è sempre il decimale (0,015)."""
    s = s.strip().replace("$", "").replace("'", "").replace(" ", "")
    if not re.fullmatch(r"\d[\d.,]*", s):
        return None
    if "." in s and "," in s:   # l'ultimo separatore è il decimale
        dec = "." if s.rfind(".") > s.rfind(",") else ","
        s = s.replace("," if dec == "." else ".", "").replace(dec, ".")
    elif s.count(".") + s.count(",") > 1:   # 1.234.567: solo migliaia
        s = s.replace(".", "").replace(",", "")
    elif "." in s or "," in s:
        a, b = re.split(r"[.,]", s)
        s = a + b if (price and len(b) == 3 and a != "0") else a + "." + b
    try:
        return float(s)
    except ValueError:
        return None


def parse(text: str) -> tuple[str, dict]:
    """Testo del messaggio -> (comando, argomenti): prezzo, quantità, strategia, lato, asset, commissioni e importo in $."""
    parts = text.strip().split()
    if not parts or not parts[0].startswith("/"):
        return "", {}
    cmd = parts[0][1:].split("@")[0].lower()
    args = {"nums": [], "strategy": None, "side": None, "asset": None, "fee": None, "amount": None, "words": []}
    breve = any(p.lower().rstrip(":") in BREVE_WORDS for p in parts[1:])
    stop_ok = breve and cmd in ("entrato", "aggiungi")   # senza «breve» tutto come prima (anche «stop» come motivo)
    key = None
    for p in parts[1:]:
        w = p.lower().rstrip(":")
        if key:   # valore di "comm" / "importo" / "stop"
            v = num(w)
            if v is not None:
                args[key] = v
                key = None
                continue
            if key == "stop":   # «stop» senza prezzo: resta una parola (nota o motivo)
                args["words"].append("stop")
            key = None
        if w in BREVE_WORDS:
            continue
        if stop_ok and w in STOP_WORDS:
            key = "stop"
        elif w in FEE_WORDS:
            key = "fee"
        elif w in AMOUNT_WORDS:
            key = "amount"
        elif w in ("v2", "w2", "w3", "w32", "w3.2", "w3,2"):
            args["strategy"] = "w2"   # "w2" = chiave storica di W3.2 nel registro; «v2» non sceglie più un'altra strategia
        elif w in ("long", "short"):
            args["side"] = w
        elif w in ("btc", "eth"):
            args["asset"] = w.upper()
        elif w == "x":
            continue
        elif num(w) is not None and len(args["nums"]) < 2:
            args["nums"].append(w)
        else:
            args["words"].append(p)
    if key == "stop":
        args["words"].append("stop")
    raw = args.pop("nums")
    if breve:
        args["breve"] = True
        args["strategy"] = BREVE
    args["price"] = num(raw[0]) if raw else None
    args["qty"] = num(raw[1], price=False) if len(raw) > 1 else None
    if args["qty"] is None and args["amount"] and args["price"]:
        args["qty"] = round(args["amount"] / args["price"], 6)
    return cmd, args


# ---------------------------------------------------------------- calcoli

def _usd(x: float | None) -> str:
    return "–" if x is None else f"${x:,.0f}".replace(",", ".")


def _px(x: float | None) -> str:
    """Prezzo: senza decimali da 10.000 $ in su (BTC), con due sotto (ETH)."""
    if x is None:
        return "–"
    return _usd(x) if abs(x) >= 10000 else _usd2(x)


def _usd2(x: float) -> str:
    return f"${x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _sdusd(x: float | None) -> str:
    return "–" if x is None else ("+" if x >= 0 else "−") + _usd(abs(x))


def asset_of(t: dict) -> str:
    return t.get("asset") or "BTC"   # trade registrati prima di ETH: BTC


def label(t: dict) -> str:
    if t.get("strategy") == BREVE:
        return "Breve termine"
    return "W3.2" if t.get("strategy") in ("w2", "w3") else str(t.get("strategy", "")).upper()


def is_breve(t: dict) -> bool:
    return t.get("strategy") == BREVE


def _avg(t: dict) -> float:
    e = t["entries"]
    if all(x.get("qty") for x in e):
        w = [x["qty"] for x in e]
    elif t["strategy"] == "v2" and len(e) == 2:
        w = list(W_V2)
    else:
        w = [1.0] * len(e)
    return sum(x["price"] * k for x, k in zip(e, w)) / sum(w)


def qty_in(t: dict) -> float | None:
    """Quantità entrata (None se un pezzo non ha la quantità)."""
    q = [x.get("qty") for x in t["entries"]]
    return round(sum(q), 8) if q and all(q) else None


def qty_out(t: dict) -> float:
    return round(sum(x.get("qty") or 0 for x in t.get("exits") or []), 8)


def fees(t: dict) -> float:
    return round(sum(x.get("fee") or 0 for x in t["entries"] + (t.get("exits") or [])), 2)


def _hours(a: str | None, b: str | None) -> float | None:
    if not a or not b:
        return None
    return round((pd.Timestamp(a) - pd.Timestamp(b)).total_seconds() / 3600, 1)


def _slip(real: float, sig: float | None, side: str, entry: bool) -> float | None:
    """Slippage in % rispetto al segnale: positivo = peggio del segnale (long: comprato più caro / venduto più basso)."""
    if not sig:
        return None
    s = (real - sig) / sig * 100 * (1 if side == "long" else -1) * (1 if entry else -1)
    return round(s, 3)


def _exit_avg(t: dict) -> float | None:
    xs = t.get("exits") or []
    if not xs:
        return None
    if all(x.get("qty") for x in xs):
        return sum(x["price"] * x["qty"] for x in xs) / sum(x["qty"] for x in xs)
    return xs[-1]["price"]


def model_fee_rate(t: dict) -> float:
    """Commissione per lato del modello: long in spot (0,1%), short in perp (0,05%) (radar/weekly.py)."""
    from .weekly import FEE_PERP, FEE_SPOT
    mk = (t.get("signal") or {}).get("market")
    return FEE_SPOT if (mk == "spot" or (mk is None and t["side"] == "long")) else FEE_PERP


def compare(t: dict) -> dict:
    """Ricalcola medio, risultato % sul prezzo, risultato in $ (con quantità e commissioni) e confronto col segnale
    (slippage %, ritardo in ore). Per W3.2: lo stesso risultato col prezzo del modello e la stessa quantità ("model_usd")
    e l'effetto dell'esecuzione reale (real − modello): positivo = l'esecuzione ha aggiunto."""
    t.setdefault("exits", [t["exit"]] if t.get("exit") else [])
    sig = t.get("signal") or {}
    sg = 1 if t["side"] == "long" else -1
    t["avg"] = round(_avg(t), 2)
    t["qty"] = qty_in(t)
    t["fees"] = fees(t)
    e0 = t["entries"][0]
    c = {"slip_entry_pct": _slip(t["avg"] if t["strategy"] != "v2" else e0["price"], sig.get("entry"), t["side"], True),
         "delay_entry_h": _hours(e0["time"], sig.get("entry_time"))}
    lim = next((x for x in t["entries"][1:] if x.get("kind") == "limit"), None)
    if lim and sig.get("limit"):
        c["slip_limit_pct"] = _slip(lim["price"], sig["limit"], t["side"], True)
    q, fr = t["qty"], model_fee_rate(t)
    if q and sig.get("entry"):
        c["entry_effect_usd"] = round(sg * q * (sig["entry"] - t["avg"]) - (sum(x.get("fee") or 0 for x in t["entries"])
                                                                              - q * sig["entry"] * fr), 2)
    xa = _exit_avg(t)
    if xa is not None:
        qo = qty_out(t) if all(x.get("qty") for x in t["exits"]) else q
        t["exit_avg"] = round(xa, 2)
        if qo:
            t["pnl_usd"] = round(sg * qo * (xa - t["avg"]) - t["fees"], 2)
    if t.get("exit"):
        x = t["exit"]
        t["result_pct"] = round((xa / t["avg"] - 1) * 100 * sg, 2)
        c["slip_exit_pct"] = _slip(xa, sig.get("exit"), t["side"], False)
        c["delay_exit_h"] = _hours(x["time"], sig.get("exit_time"))
        if sig.get("result_pct") is not None:
            c["result_vs_signal_pct"] = round(t["result_pct"] - sig["result_pct"], 2)
        if q and sig.get("entry") and sig.get("exit"):
            m = sg * q * (sig["exit"] - sig["entry"]) - q * (sig["entry"] + sig["exit"]) * fr
            t["model_usd"] = round(m, 2)
            if t.get("pnl_usd") is not None:
                c["effect_usd"] = round(t["pnl_usd"] - m, 2)
    t["compare"] = c
    return t


def averages(j: dict) -> dict:
    """Slippage e ritardo medi sui trade reali (None se non ci sono dati). Le operazioni di breve termine non contano."""
    trades = [t for t in j["trades"] if not is_breve(t)]

    def m(k):
        v = [t["compare"][k] for t in trades if t.get("compare", {}).get(k) is not None]
        return round(sum(v) / len(v), 3) if v else None
    slips = [t["compare"][k] for t in trades for k in ("slip_entry_pct", "slip_limit_pct", "slip_exit_pct")
             if t.get("compare", {}).get(k) is not None]
    return {"n": len(trades), "closed": sum(1 for t in trades if t.get("exit")),
            "slip_pct": round(sum(slips) / len(slips), 3) if slips else None,
            "slip_entry_pct": m("slip_entry_pct"), "slip_exit_pct": m("slip_exit_pct"),
            "delay_entry_h": m("delay_entry_h"), "delay_exit_h": m("delay_exit_h")}


def capital_of(asset: str) -> float:
    from .weekly import asset_capital
    return asset_capital(asset)


def real_vs_model(j: dict) -> dict:
    """Vista "Reale contro modello" (pagina Movimenti): per ogni operazione vera di W3.2 prezzo e data del segnale contro
    l'eseguito, slittamento, risultato reale contro quello del modello alla stessa quantità, effetto dell'esecuzione; totale
    in $ e in % del capitale dell'asset. Le aperte contano solo per l'ingresso (l'uscita non c'è ancora)."""
    rows, tot, tot_c, n_eff = [], 0.0, 0.0, 0
    for t in j.get("trades", []):
        if t.get("strategy") not in ("w2", "w3"):
            continue
        sig, c, a = t.get("signal") or {}, t.get("compare") or {}, asset_of(t)
        cap = capital_of(a)
        closed = bool(t.get("exit"))
        eff = c.get("effect_usd") if closed else c.get("entry_effect_usd")
        fr = model_fee_rate(t) * 100
        model_pct = (round((sig["exit"] / sig["entry"] - 1) * 100 * (1 if t["side"] == "long" else -1) - 2 * fr, 2)
                     if closed and sig.get("entry") and sig.get("exit") else None)
        notional = (t.get("qty") or 0) * t["avg"]
        real_pct = (round(t["pnl_usd"] / notional * 100, 2) if closed and t.get("pnl_usd") is not None and notional
                    else (t.get("result_pct") if closed else None))
        r = {"id": t["id"], "asset": a, "side": t["side"], "signal_date": t.get("signal_date"), "closed": closed,
             "model_entry": sig.get("entry"), "model_entry_time": sig.get("entry_time"),
             "real_entry": t["avg"], "real_entry_time": t["entries"][0]["time"], "slip_entry_pct": c.get("slip_entry_pct"),
             "model_exit": sig.get("exit"), "model_exit_time": sig.get("exit_time"),
             "real_exit": t.get("exit_avg") if closed else None, "real_exit_time": (t.get("exit") or {}).get("time"),
             "slip_exit_pct": c.get("slip_exit_pct"), "qty": t.get("qty"), "fees": t.get("fees"),
             "real_pct": real_pct, "model_pct": model_pct, "real_usd": t.get("pnl_usd") if closed else None,
             "model_usd": t.get("model_usd") if closed else None, "effect_usd": eff,
             "partial_out": qty_out(t) if (not closed and t.get("exits")) else None,
             "real_cap_pct": round(t["pnl_usd"] / cap * 100, 2) if closed and t.get("pnl_usd") is not None and cap else None}
        rows.append(r)
        if eff is not None:
            tot += eff
            tot_c += eff / cap * 100 if cap else 0
            n_eff += 1
    return {"rows": rows, "n": len(rows), "closed": sum(1 for r in rows if r["closed"]), "n_effect": n_eff,
            "effect_usd": round(tot, 2) if n_eff else None, "effect_cap_pct": round(tot_c, 3) if n_eff else None,
            "help": "/entrato 65150 0,45 btc comm 14,7 · /uscito 59800 btc comm 13,5 · /registro"}


# ---------------------------------------------------------------- segnale attivo

def _active(state: dict) -> dict:
    """Segnali attivi da data/state.json: {'v2': (lato, data), 'w2': (lato, data) di BTC, 'w2_eth': (...) di ETH}."""
    out = {}
    v = state.get("v2") or {}
    if v.get("status") in ("conferma", "ingresso", "aperto") and v.get("side"):
        out["v2"] = (v["side"], v.get("signal_date"))
    for a in ASSETS:
        w = state.get(_wkey(a)) or {}
        if w.get("status") in ("segnale", "aperto", "uscita") and w.get("side"):
            out[_rkey("w2", a)] = (w["side"], w.get("signal_date"))
    return out


def _wkey(asset: str) -> str:
    return "weekly" if asset == "BTC" else f"weekly_{asset.lower()}"


def _rkey(strategy: str, asset: str) -> str:
    """Chiave del riferimento in j["ref"]: "v2", "w2" (W3.2 BTC, chiave storica), "w2_eth"."""
    return strategy if strategy == "v2" or asset == "BTC" else f"{strategy}_{asset.lower()}"


def _guess_asset(a: dict) -> str:
    if a.get("asset"):
        return a["asset"]
    return "ETH" if a.get("price") and a["price"] < ETH_MAX else "BTC"


def _open(j: dict, strategy: str | None, asset: str | None = None) -> list[dict]:
    return [t for t in j["trades"] if not t.get("exit") and (strategy is None or t["strategy"] == strategy)
            and (asset is None or asset_of(t) == asset)]


def _pct(x: float | None, d: int = 2) -> str:
    return "–" if x is None else f"{x:+.{d}f}%".replace(".", ",").replace("-", "−")


def _h(x: float | None) -> str:
    return "–" if x is None else f"{x:.1f}".replace(".", ",")


def _q(x: float | None) -> str:
    return "" if not x else f"{x:.6f}".rstrip("0").rstrip(".").replace(".", ",")


def _n(n: int, uno: str, molti: str) -> str:
    """«1 operazione», «2 operazioni» (come il resoconto del lunedì)."""
    return f"{n} {uno if n == 1 else molti}"


def _S(side: str | None) -> str:
    """Lato in maiuscolo, come negli altri messaggi (LONG/SHORT)."""
    return (side or "").upper()


def _art_da(side: str | None) -> str:
    """«dal LONG» / «dallo SHORT» (telegram.art)."""
    from .telegram import art
    return art(side, "da")


def _fee_line(fee: float | None, exchange: str) -> str:
    """«Commissioni: $13,40 · bybit» (centesimi solo sotto i 100 $, telegram.usd_c); senza commissioni solo l'exchange."""
    from .telegram import esc, usd_c
    return (f"Commissioni: {usd_c(fee)} · {esc(exchange)}" if fee else f"Exchange: {esc(exchange)}")


def errore_comando(nome: str) -> str:
    """Risposta a un comando che va in errore (poll): il comando non è registrato."""
    from .telegram import esc
    return _reply_text("❔", None, "Comando non registrato", f"Errore: {esc(nome)}. Scrivi /aiuto per il formato.")


def _reply_text(icon: str, asset: str | None, title: str, *lines: str | None) -> str:
    """Risposta del diario nel formato comune dei messaggi: riga 1 in grassetto con icona e asset, poi una riga per fatto."""
    from .telegram import head, msg
    return msg(head(icon, asset, title), *lines)


def _cmp_text(t: dict) -> str:
    """Riga del confronto col modello (o col segnale, per le operazioni v2 già nel registro)."""
    c, sig = t.get("compare", {}), t.get("signal") or {}
    w3 = t.get("strategy") in ("w2", "w3")
    lab = "modello" if w3 else "Segnale"
    if c.get("slip_exit_pct") is not None or c.get("delay_exit_h") is not None:
        out = (f"{'Uscita del modello' if w3 else 'Segnale uscita'} {_px(sig.get('exit'))} · slittamento "
               f"{_pct(c.get('slip_exit_pct'), 3)} · ritardo {_h(c.get('delay_exit_h'))} h")
        if c.get("effect_usd") is not None:
            out += (f"\nRisultato {_sdusd(t.get('pnl_usd'))} contro {_sdusd(t.get('model_usd'))} del modello alla stessa "
                    f"quantità: l'esecuzione ha {'aggiunto' if c['effect_usd'] >= 0 else 'tolto'} {_usd(abs(c['effect_usd']))}")
        return out
    if c.get("slip_entry_pct") is not None:
        return (f"{'Ingresso del modello' if w3 else lab + ' ingresso'} {_px(sig.get('entry'))} · slittamento "
                f"{_pct(c['slip_entry_pct'], 3)} · ritardo {_h(c.get('delay_entry_h'))} h")
    return "Confronto col modello al prossimo giro orario (dopo l'apertura del lunedì)." if w3 else \
        "Confronto col segnale al prossimo giro orario."


def _fill(a: dict, when: str, kind: str) -> dict:
    return {"price": a["price"], "qty": a["qty"], "fee": a.get("fee"), "time": when, "kind": kind}


# ---------------------------------------------------------------- comandi

def handle(text: str, when: str, j: dict, state: dict) -> str:
    """Esegue un comando sul registro j (modificato sul posto) e restituisce la risposta (HTML di Telegram)."""
    from .telegram import esc
    E = lambda title, *lines: _reply_text("❔", None, title, *lines)   # noqa: E731   errori: stesso formato, icona ❔
    cmd, a = parse(text)
    if cmd in ("aiuto", "help", "start", "diario"):
        return HELP
    if cmd == "exchange":
        ex = next((w.lower() for w in a["words"] if w.lower() in ("bybit", "okx")), None)
        if not ex:
            return E("Exchange non indicato", "Scrivi /exchange bybit oppure /exchange okx.")
        j["exchange"] = ex
        for t in _open(j, None):
            t["exchange"] = ex
        return _reply_text("✅", None, f"Exchange impostato: {esc(ex)}", "Vale per i trade aperti e per i prossimi.")
    if cmd == "registro":
        return summary_breve(j) if a.get("breve") else summary(j)
    if cmd in ("nonentro", "non_entro"):
        return _non_entro(a, when, j, state)
    if a.get("breve") and cmd in ("entrato", "aggiungi", "uscito"):
        return _handle_breve(cmd, a, when, j)
    if cmd == "entrato":
        if not a["price"]:
            return E("Manca il prezzo", "Esempio: /entrato 65150 0,45 btc comm 14,7")
        act = _active(state)
        strat = "w2"   # sempre W3.2 ("w2" = chiave storica nel registro)
        asset = _guess_asset(a)
        rk = _rkey(strat, asset)
        side = a["side"] or (act.get(rk) or (None,))[0]
        if not side:
            return E(f"Nessun segnale {label({'strategy': strat})} {asset} attivo: specifica il lato",
                     f"Esempio: /entrato {a['price']:.0f} {asset.lower()} long")
        sd = act[rk][1] if rk in act and act[rk][0] == side else None
        ref = j["ref"].get(rk) or {}
        sig = {k: ref.get(k) for k in ("entry", "entry_time", "limit", "market")} if ref.get("signal_date") == sd and sd else {}
        n = sum(1 for t in j["trades"] if t["id"].startswith(when[:10])) + 1
        t = {"id": f"{when[:10]}-{n}", "strategy": strat, "asset": asset, "side": side, "exchange": j["exchange"],
             "signal_date": sd, "entries": [_fill(a, when, "ingresso")], "exits": [], "exit": None,
             "result_pct": None, "signal": sig, "note": " ".join(a["words"]) or None}
        j["trades"].append(compare(t))
        # risposta nel formato comune (INCOERENZE.md, voce 20): riga 1 in grassetto, poi righe «etichetta: valore»
        return _reply_text("✅", asset, f"Ingresso {_S(side)} registrato a {_px(a['price'])}",
                           f"Quantità: {_q(a['qty'])} {asset} = {_usd(a['qty'] * a['price'])}" if a["qty"] else None,
                           _fee_line(a.get("fee"), t["exchange"]),
                           _cmp_text(t),
                           None if sd else "Nessun segnale W3.2 attivo con questo lato: registrata, senza confronto col modello.",
                           f"{label(t)} · id {t['id']}")
    if cmd in ("aggiungi", "uscito"):
        if not a["price"]:
            return E("Manca il prezzo", f"Esempio: /{cmd} 59800" + (" [quantità] [comm 13,5] [motivo]" if cmd == "uscito" else " [quantità]"))
        asset = a["asset"] or _guess_asset(a)   # parse non dà mai «v2» (05/12/2026): ramo v2 tolto (INCOERENZE.md, voce 9)
        op_all = [t for t in _open(j, a["strategy"]) if not is_breve(t)]   # senza «breve»: solo W3.2
        op = [t for t in op_all if asset is None or t["strategy"] == "v2" or asset_of(t) == asset]
        brv = [t for t in _open(j, BREVE) if asset_of(t) == asset] or ([] if op_all else _open(j, BREVE))
        if not op and brv:   # c'è solo un'operazione breve: non si indovina, si chiede la parola chiave
            b = brv[-1]
            return E("Operazione di breve termine aperta: aggiungi «breve»",
                     f"Aperta: Breve termine {asset_of(b)} {_S(b['side'])} · id {b['id']}",
                     f"Esempio: /{cmd} {a['price']:.0f} {asset_of(b).lower()} breve")
        if not op_all:
            return E("Nessun trade reale aperto", "Registra prima l'ingresso con /entrato.")
        if not op:
            return E(f"Nessun trade {asset} aperto",
                     f"Aperti: {', '.join(label(t) + ' ' + asset_of(t) for t in op_all)}",
                     f"Controlla il prezzo o scrivi l'asset, es. /{cmd} {a['price']:.0f} {asset_of(op_all[0]).lower()}")
        if len(op) > 1:
            return E("Più trade aperti: specifica l'asset", f"Aperti: {', '.join(label(t) + ' ' + asset_of(t) for t in op)}",
                     f"Esempio: /{cmd} {a['price']:.0f} eth")
        t = op[0]
        if cmd == "aggiungi":
            t["entries"].append(_fill(a, when, "aggiunta"))
            compare(t)
            return _reply_text("✅", asset_of(t), f"Pezzo aggiunto all'ingresso {_S(t['side'])} a {_px(a['price'])}",
                               f"Medio: {_px(t['avg'])}" + (f" · totale {_q(t['qty'])} {asset_of(t)}" if t.get("qty") else ""),
                               f"{label(t)} · id {t['id']}")
        fill = _fill(a, when, "uscita")
        fill["reason"] = " ".join(a["words"]) or None
        t.setdefault("exits", []).append(fill)
        qi, left = t.get("qty"), None
        if qi and a["qty"] and all(x.get("qty") for x in t["exits"]):
            left = round(qi - qty_out(t), 8)
        if left is not None and left > qi * 1e-4:
            compare(t)
            return _reply_text("✅", asset_of(t), f"Uscita parziale {_art_da(t['side'])} a {_px(a['price'])}",
                               f"Uscita: {_q(a['qty'])} {asset_of(t)} · restano aperti {_q(left)} {asset_of(t)}",
                               f"Per chiudere: /uscito &lt;prezzo&gt; {_q(left)} {asset_of(t).lower()}",
                               f"{label(t)} · id {t['id']}")
        t["exit"] = {"price": round(_exit_avg(t), 2), "time": when, "reason": fill["reason"]}
        compare(t)
        cap = capital_of(asset_of(t)) if t["strategy"] != "v2" else None
        res = (f"Risultato: {_sdusd(t['pnl_usd'])}" + (f" ({_pct(t['pnl_usd'] / cap * 100)} sul capitale {asset_of(t)})" if cap else "")
               if t.get("pnl_usd") is not None else None)
        return _reply_text("✅", asset_of(t) if t["strategy"] != "v2" else None,
                           f"Uscita {_art_da(t['side'])} registrata a {_px(t['exit']['price'])}",
                           f"Medio d'ingresso: {_px(t['avg'])} · {_pct(t['result_pct'])} sul prezzo",
                           res, _cmp_text(t), f"{label(t)} · id {t['id']}")
    return E("Comando non riconosciuto", "Scrivi /aiuto per l'elenco.")


# ---------------------------------------------------------------- breve termine

BREVE_NOTA = "Breve termine: fuori dal confronto con W3.2 e dai promemoria di conferma."


def _cap_breve(asset: str) -> float | None:
    """Capitale dell'asset (lo stesso del risultato W3.2 nel diario, weekly.asset_capital); None se non è noto."""
    try:
        c = float(capital_of(asset))
    except Exception:  # noqa: BLE001
        return None
    return c if c > 0 else None


def _r(x: float | None) -> str:
    """«+1,25 R» / «−1,00 R»."""
    return "–" if x is None else f"{x:+.2f} R".replace(".", ",").replace("-", "−")


def calc_breve(t: dict) -> dict:
    """Conti di un'operazione breve: medio, quantità, commissioni, uscita media, risultato in $ (commissioni tolte), in % sul
    prezzo e sul nozionale, rischio allo stop in $ e in % del prezzo, R (risultato / rischio). Nessun confronto col modello."""
    t.setdefault("exits", [])
    sg = 1 if t["side"] == "long" else -1
    t["avg"] = round(_avg(t), 2)
    t["qty"] = qty_in(t)
    t["fees"] = fees(t)
    stop, q = t.get("stop"), t["qty"]
    t["risk_pct"] = round(abs(t["avg"] - stop) / t["avg"] * 100, 3) if stop else None
    t["risk_usd"] = round(q * abs(t["avg"] - stop), 2) if stop and q else None
    xa = _exit_avg(t)
    t["pnl_usd"] = t["result_pct"] = t["pnl_pct"] = t["r"] = None
    if xa is not None:
        t["exit_avg"] = round(xa, 2)
        qo = qty_out(t) if all(x.get("qty") for x in t["exits"]) else q
        if qo:
            t["pnl_usd"] = round(sg * qo * (xa - t["avg"]) - t["fees"], 2)
    if t.get("exit"):
        t["result_pct"] = round((xa / t["avg"] - 1) * 100 * sg, 2)
        if t["pnl_usd"] is not None and q:
            t["pnl_pct"] = round(t["pnl_usd"] / (q * t["avg"]) * 100, 2)
        if t["risk_usd"] and t["pnl_usd"] is not None:
            t["r"] = round(t["pnl_usd"] / t["risk_usd"], 2)
        elif t["risk_pct"]:   # senza quantità: R sul prezzo (commissioni non note in %)
            t["r"] = round(t["result_pct"] / t["risk_pct"], 2)
    return t


def _risk_line(t: dict) -> str | None:
    if not t.get("stop"):
        return None
    cap = _cap_breve(asset_of(t))
    out = f"Stop: {_px(t['stop'])} ({_pct(-t['risk_pct'])} dal medio)"
    if t.get("risk_usd") is not None:
        out += f" · rischio {_usd(t['risk_usd'])}" + (f" ({_pct(t['risk_usd'] / cap * 100).lstrip('+')} del capitale "
                                                      f"{asset_of(t)})" if cap else "")
    return out


def _handle_breve(cmd: str, a: dict, when: str, j: dict) -> str:
    """/entrato, /aggiungi, /uscito con la parola «breve»: registro di breve termine, separato da W3.2."""
    E = lambda title, *lines: _reply_text("❔", None, title, *lines)   # noqa: E731
    if not a["price"]:
        return E("Manca il prezzo", f"Esempio: /{cmd} 50549 0,1 btc long breve" if cmd == "entrato" else
                 f"Esempio: /{cmd} 51200 btc breve")
    asset = _guess_asset(a)
    if cmd == "entrato":
        if not a["side"]:
            return E("Breve termine: specifica il lato", f"Esempio: /entrato {a['price']:.0f} {asset.lower()} long breve")
        st = a.get("stop")
        if st and ((a["side"] == "long" and st >= a["price"]) or (a["side"] == "short" and st <= a["price"])):
            return E("Stop dal lato sbagliato", f"Con un {_S(a['side'])} lo stop va {'sotto' if a['side'] == 'long' else 'sopra'} "
                     f"l'ingresso ({_px(a['price'])}). Operazione non registrata.")
        n = sum(1 for t in j["trades"] if t["id"].startswith(when[:10])) + 1
        t = {"id": f"{when[:10]}-{n}", "strategy": BREVE, "asset": asset, "side": a["side"], "exchange": j["exchange"],
             "signal_date": None, "entries": [_fill(a, when, "ingresso")], "exits": [], "exit": None, "stop": st,
             "result_pct": None, "signal": {}, "note": " ".join(a["words"]) or None}
        j["trades"].append(calc_breve(t))
        return _reply_text("✅", asset, f"Breve termine · Ingresso {_S(t['side'])} registrato a {_px(a['price'])}",
                           f"Quantità: {_q(a['qty'])} {asset} = {_usd(a['qty'] * a['price'])}" if a["qty"] else None,
                           _risk_line(t) or "Stop: non indicato (senza stop niente R)",
                           _fee_line(a.get("fee"), t["exchange"]),
                           BREVE_NOTA, f"{label(t)} · id {t['id']}")
    op = [t for t in _open(j, BREVE) if asset_of(t) == asset]
    if not op:
        altri = _open(j, BREVE)
        return E(f"Nessuna operazione di breve termine {asset} aperta",
                 f"Aperte: {', '.join('Breve termine ' + asset_of(t) for t in altri)}" if altri else
                 "Registra prima l'ingresso con /entrato … breve.",
                 f"Scrivi l'asset, es. /{cmd} {a['price']:.0f} {asset_of(altri[-1]).lower()} breve" if altri else None)
    t = op[-1]   # l'ultima aperta di quell'asset
    if cmd == "aggiungi":
        t["entries"].append(_fill(a, when, "aggiunta"))
        if a.get("stop"):
            t["stop"] = a["stop"]
        calc_breve(t)
        return _reply_text("✅", asset_of(t), f"Breve termine · Pezzo aggiunto all'ingresso {_S(t['side'])} a {_px(a['price'])}",
                           f"Medio: {_px(t['avg'])}" + (f" · totale {_q(t['qty'])} {asset_of(t)}" if t.get("qty") else ""),
                           _risk_line(t), f"{label(t)} · id {t['id']}")
    fill = _fill(a, when, "uscita")
    fill["reason"] = " ".join(a["words"]) or None
    t["exits"].append(fill)
    qi, left = t.get("qty"), None
    if qi and a["qty"] and all(x.get("qty") for x in t["exits"]):
        left = round(qi - qty_out(t), 8)
    if left is not None and left > qi * 1e-4:
        calc_breve(t)
        return _reply_text("✅", asset_of(t), f"Breve termine · Uscita parziale {_art_da(t['side'])} a {_px(a['price'])}",
                           f"Uscita: {_q(a['qty'])} {asset_of(t)} · restano aperti {_q(left)} {asset_of(t)}",
                           f"Per chiudere: /uscito &lt;prezzo&gt; {_q(left)} {asset_of(t).lower()} breve",
                           f"{label(t)} · id {t['id']}")
    t["exit"] = {"price": round(_exit_avg(t), 2), "time": when, "reason": fill["reason"]}
    calc_breve(t)
    cap = _cap_breve(asset_of(t))
    res = None
    if t.get("pnl_usd") is not None:
        res = (f"Risultato: {_sdusd(t['pnl_usd'])} ({_pct(t['pnl_pct'])} sull'importo"
               + (f" · {_pct(t['pnl_usd'] / cap * 100)} sul capitale {asset_of(t)}" if cap else "") + ")"
               + (f" · {_r(t['r'])}" if t.get("r") is not None else ""))
    elif t.get("r") is not None:
        res = f"Risultato: {_r(t['r'])} (sul prezzo: senza quantità niente $)"
    else:
        res = "Risultato in $: non calcolato (manca la quantità)"
    return _reply_text("✅", asset_of(t), f"Breve termine · Uscita {_art_da(t['side'])} registrata a {_px(t['exit']['price'])}",
                       f"Medio d'ingresso: {_px(t['avg'])} · {_pct(t['result_pct'])} sul prezzo",
                       res, None if t.get("stop") else "Senza stop: niente R.",
                       _fee_line(t.get("fees"), t.get("exchange") or j["exchange"]),
                       f"{label(t)} · id {t['id']}")


def breve_registro(j: dict, n: int = 20) -> dict:
    """Operazioni di breve termine (le ultime n, dalla più recente) e riepilogo sulle chiuse: numero, vinte e WR, risultato
    in $, R medio (sulle chiuse con stop). Per la pagina: report["breve"]["registro"]. Nessun dato inventato: un valore che
    manca (quantità, stop) resta None."""
    tr = [calc_breve(dict(t)) for t in (j or {}).get("trades") or [] if is_breve(t)]
    ch = [t for t in tr if t.get("exit")]
    esito = [(t["pnl_usd"] if t.get("pnl_usd") is not None else t.get("result_pct")) for t in ch]
    esito = [x for x in esito if x is not None]
    pnl = [t["pnl_usd"] for t in ch if t.get("pnl_usd") is not None]
    rr = [t["r"] for t in ch if t.get("r") is not None]
    rows = [{"id": t["id"], "asset": asset_of(t), "side": t["side"], "exchange": t.get("exchange"),
             "entry": t["avg"], "entry_time": t["entries"][0]["time"], "qty": t.get("qty"), "stop": t.get("stop"),
             "risk_usd": t.get("risk_usd"), "risk_pct": t.get("risk_pct"), "closed": bool(t.get("exit")),
             "exit": t.get("exit_avg") if t.get("exit") else None, "exit_time": (t.get("exit") or {}).get("time"),
             "partial_out": qty_out(t) if (not t.get("exit") and t.get("exits")) else None, "fees": t.get("fees"),
             "pnl_usd": t.get("pnl_usd") if t.get("exit") else None, "result_pct": t.get("result_pct"),
             "pnl_pct": t.get("pnl_pct"), "r": t.get("r"), "note": t.get("note"),
             "reason": (t.get("exit") or {}).get("reason")} for t in tr[-n:][::-1]]
    return {"rows": rows,
            "riepilogo": {"n": len(tr), "chiuse": len(ch), "aperte": len(tr) - len(ch),
                          "vinte": sum(1 for x in esito if x > 0), "n_esito": len(esito),
                          "wr_pct": round(sum(1 for x in esito if x > 0) / len(esito) * 100, 1) if esito else None,
                          "pnl_usd": round(sum(pnl), 2) if pnl else None, "n_pnl": len(pnl),
                          "r_medio": round(sum(rr) / len(rr), 2) if rr else None, "n_r": len(rr)},
            "help": "/entrato 50549 0,1 btc long breve stop 49500 · /uscito 51200 btc breve · /registro breve"}


def summary_breve(j: dict, n: int = 5) -> str:
    """/registro breve: ultime operazioni di breve termine e riepilogo (numero, WR, risultato, R medio)."""
    b = breve_registro(j, n)
    if not b["rows"]:
        return _reply_text("📒", None, "Breve termine: nessuna operazione",
                           "Registra con la parola «breve», es. /entrato 50549 0,1 btc long breve stop 49500.")
    lines = ["📒 <b>Breve termine · diario delle operazioni</b>"]
    for r in b["rows"]:
        if r["closed"]:
            st = (f"uscita {_px(r['exit'])} · {_pct(r['result_pct'])}" + (f" · {_sdusd(r['pnl_usd'])}" if r["pnl_usd"] is not None else "")
                  + (f" · {_r(r['r'])}" if r["r"] is not None else ""))
        else:
            st = "aperta" + (f" · stop {_px(r['stop'])}" if r["stop"] else "")
        lines.append(f"{r['id']} · {r['asset']} {_S(r['side'])} · medio {_px(r['entry'])} · {st}")
    s = b["riepilogo"]
    parts = [f"{_n(s['n'], 'operazione', 'operazioni')} ({_n(s['chiuse'], 'chiusa', 'chiuse')})"]
    if s["wr_pct"] is not None:
        wr = f"{s['wr_pct']:.0f}%"
        parts.append(f"vinte {s['vinte']} su {s['n_esito']} (WR {wr})")
    if s["pnl_usd"] is not None:
        parts.append(f"risultato {_sdusd(s['pnl_usd'])}"
                     + (f" (su {s['n_pnl']} con quantità)" if s["n_pnl"] < s["chiuse"] else ""))
    if s["r_medio"] is not None:
        parts.append(f"R medio {_r(s['r_medio'])} (su {_n(s['n_r'], 'chiusa', 'chiuse')} con stop)")
    lines.append("Riepilogo: " + " · ".join(parts))
    lines.append("Commissioni incluse nel risultato. Fuori dal confronto con W3.2.")
    return "\n".join(lines)


SKIPS_MAX = 50


def _non_entro(a: dict, when: str, j: dict, state: dict) -> str:
    """/nonentro [btc|eth]: l'utente non segue il segnale W3.2 in attesa di conferma (ingresso, o uscita senza posizione).
    Si registra in j["skips"] (radar/conferme.py lo legge e chiude l'attesa: nessun altro promemoria). Nessun effetto sul
    modello. Asset: scritto, oppure l'unico con un'attesa di conferma, oppure l'unico con un segnale o un'uscita in corso."""
    attese = list(((state.get("conferme") or {}).get("attese") or {}).values())
    asset = a.get("asset")
    if not asset:
        cand = sorted({x.get("asset") or "BTC" for x in attese})
        if not cand:
            cand = sorted({x for x in ASSETS if (state.get(_wkey(x)) or {}).get("status") in ("segnale", "uscita")})
        if len(cand) != 1:
            return _reply_text("❔", None, "Specifica l'asset", "Scrivi /nonentro btc oppure /nonentro eth.")
        asset = cand[0]
    mine = [x for x in attese if (x.get("asset") or "BTC") == asset]
    kind = mine[0].get("kind") if mine else None
    sd = mine[0].get("signal_date") if mine else None
    j.setdefault("skips", []).append({"asset": asset, "time": when, "kind": kind, "signal_date": sd})
    j["skips"] = j["skips"][-SKIPS_MAX:]
    what = ("l'ingresso" if kind == "ingresso" else "l'uscita" if kind == "uscita" else "il segnale in corso")
    return _reply_text("✅", asset, "Registrato: non segui questo segnale",
                       f"Riguarda {what} W3.2" + (f" del segnale del {sd[8:10]}/{sd[5:7]}" if sd else "") + ".",
                       "Nessun altro promemoria. Il modello W3.2 continua e i suoi avvisi restano.",
                       "Se poi entri o esci, registra comunque con /entrato o /uscito.")


def summary(j: dict, n: int = 5) -> str:
    """/registro: operazioni W3.2 contro il modello. Le brevi hanno /registro breve (qui solo una riga che lo ricorda)."""
    trades = [t for t in j["trades"] if not is_breve(t)]
    nb = len(j["trades"]) - len(trades)
    if not trades:
        return _reply_text("📒", None, "Diario delle operazioni vere: vuoto", "Nessun trade reale. Scrivi /aiuto per i comandi.",
                           f"Breve termine: {_n(nb, 'operazione', 'operazioni')} · /registro breve" if nb else None)
    lines = ["📒 <b>Diario delle operazioni vere</b>"]
    for t in trades[-n:][::-1]:
        c = t.get("compare", {})
        st = (f"uscita {_px(t['exit']['price'])} · {_pct(t['result_pct'])}" + (f" · {_sdusd(t['pnl_usd'])}" if t.get("pnl_usd") is not None else "")
              if t.get("exit") else "aperto")
        lines.append(f"{t['id']} · {label(t)} {asset_of(t)} {_S(t['side'])} · medio {_px(t['avg'])} · {st} · "
                     f"slittamento ingresso {_pct(c.get('slip_entry_pct'), 3)}, ritardo {_h(c.get('delay_entry_h'))} h"
                     + (f" · esecuzione {_sdusd(c['effect_usd'])}" if c.get("effect_usd") is not None else ""))
    m = averages(j)
    lines.append(f"Medie su {_n(m['n'], 'operazione', 'operazioni')} ({_n(m['closed'], 'chiusa', 'chiuse')}): slittamento "
                 f"{_pct(m['slip_pct'], 3)} · ritardo ingresso {_h(m['delay_entry_h'])} h "
                 "(slittamento positivo = peggio del modello)")
    rv = real_vs_model(j)
    if rv["effect_usd"] is not None:
        lines.append(f"Esecuzione reale contro modello (W3.2, {_n(rv['n_effect'], 'operazione', 'operazioni')}): "
                     f"{_sdusd(rv['effect_usd'])}")
    if nb:
        lines.append(f"Breve termine: {_n(nb, 'operazione', 'operazioni')} · /registro breve")
    return "\n".join(lines)


# ---------------------------------------------------------------- Telegram

def _api(method: str, **kw) -> dict:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    r = requests.post(f"https://api.telegram.org/bot{token}/{method}", json=kw, timeout=20)
    return r.json() if r.ok else {"ok": False, "description": r.text}


PENDING_MAX = 10      # risposte non consegnate tenute per il giro dopo (le più recenti)
PENDING_TRIES = 3     # tentativi falliti dopo i quali una risposta in sospeso si scarta
PENDING_HOURS = 24    # età oltre la quale una risposta in sospeso si scarta senza inviarla (non serve più)


def _reply(chat: str, text: str, to) -> bool:
    """Invia una risposta e ne controlla l'esito. Un solo invio per giro: su eccezione (un timeout può arrivare dopo una consegna
    riuscita) non si ritenta subito, per non mandare due volte la stessa risposta. Solo se Telegram rifiuta l'HTML (risposta
    ok: False con «can't parse entities») si riprova una volta come testo semplice."""
    try:
        r = _api("sendMessage", chat_id=chat, text=text, reply_to_message_id=to, parse_mode="HTML")
        if r.get("ok"):
            return True
        if "can't parse entities" not in str(r.get("description") or ""):
            print(f"[journal] risposta non inviata: {str(r.get('description'))[:120]}")
            return False
        return bool(_api("sendMessage", chat_id=chat, text=text, reply_to_message_id=to).get("ok"))
    except Exception as e:  # noqa: BLE001
        print(f"[journal] risposta non inviata: {e!r}")
        return False


def _retry_pending(chat: str, old: list[dict], now: pd.Timestamp) -> list[dict]:
    """Rimanda le risposte in sospeso; restituisce quelle ancora da consegnare. Una voce si scarta dopo PENDING_HOURS ore
    (senza inviarla) o dopo PENDING_TRIES tentativi falliti; le voci senza data (forma precedente) valgono da questo giro."""
    keep = []
    for p in old:
        try:
            since = pd.Timestamp(p["since"]) if p.get("since") else now
        except Exception:  # noqa: BLE001
            since = now
        if (now - since).total_seconds() > PENDING_HOURS * 3600:
            print(f"[journal] risposta in sospeso dal {since} scartata: più vecchia di {PENDING_HOURS} ore")
            continue
        if _reply(chat, p.get("text", ""), p.get("to")):
            continue
        tries = int(p.get("tries") or 0) + 1
        if tries >= PENDING_TRIES:
            print(f"[journal] risposta in sospeso scartata dopo {tries} tentativi falliti")
            continue
        keep.append({"text": p.get("text", ""), "to": p.get("to"), "since": since.isoformat(timespec="seconds"), "tries": tries})
    return keep


def poll() -> int:
    """Legge i messaggi nuovi del bot, esegue i comandi della chat TELEGRAM_CHAT_ID e risponde. Restituisce il numero di
    comandi eseguiti. Senza token/chat non fa nulla. Le risposte che Telegram non conferma si salvano in state["tg_pending"]
    (testo, messaggio a cui rispondere, data di creazione, tentativi) e ripartono al giro dopo, prima dei comandi nuovi: il
    comando è già nel registro e non si riesegue."""
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return 0
    state = _read(STATE_FILE, {})
    now = pd.Timestamp.now("UTC").tz_localize(None)
    old = list(state.get("tg_pending") or [])
    pending = _retry_pending(chat, old, now)
    res = _api("getUpdates", offset=state.get("tg_offset", 0), timeout=2, allowed_updates=["message"])
    ups = res.get("result", []) if res.get("ok") else []
    if not res.get("ok"):
        print(f"[journal] getUpdates non riuscito: {res.get('description')}")
    j, done = load(), 0
    for u in ups:
        m = u.get("message") or {}
        if str((m.get("chat") or {}).get("id")) != str(chat):
            continue   # altre chat: ignorate, nessuna risposta
        if not m.get("text", "").startswith("/"):
            continue   # testo libero, foto, inoltri: ignorati, nessuna risposta
        when = str(pd.Timestamp(m.get("date", 0), unit="s"))
        try:
            reply = handle(m["text"], when, j, state)
        except Exception as e:  # noqa: BLE001  un comando malformato non deve bloccare l'offset
            reply = errore_comando(type(e).__name__)
        if not _reply(chat, reply, m.get("message_id")):
            print("[journal] risposta non confermata da Telegram: riparte al prossimo giro")
            pending.append({"text": reply, "to": m.get("message_id"), "since": now.isoformat(timespec="seconds"), "tries": 1})
        done += 1
    if done:
        save(j)
    if not ups and not old:
        return 0
    state = _read(STATE_FILE, {})   # rilettura: lo stato potrebbe essere cambiato
    if ups:
        state["tg_offset"] = max(u["update_id"] for u in ups) + 1
    state["tg_pending"] = pending[-PENDING_MAX:]
    write_atomic(STATE_FILE, json.dumps(state, indent=2, default=str))
    return done


# ---------------------------------------------------------------- confronto col segnale

MATCH_DAYS = 7   # senza data del segnale: si aggancia l'operazione del modello con lo stesso lato entrata entro 7 giorni


def _w3_sig(x: dict) -> dict:
    """Riferimento del modello da un trade dello storico di W3.2 (weekly.evaluate: history.trades)."""
    s = {"entry": x.get("entry_px"), "entry_time": x.get("entry"), "market": x.get("market"), "expo": x.get("expo")}
    if x.get("reason") != "open" and x.get("exit_px"):
        s.update(exit=x["exit_px"], exit_time=x.get("exit"), exit_kind=x.get("reason"), result_pct=x.get("move_pct"),
                 pnl_cap_pct=x.get("pnl_pct"))
    return s


def link(report: dict) -> None:
    """Dopo il calcolo del segnale: salva il riferimento attuale (v2, W3.2 BTC ed ETH) e completa il confronto dei trade
    reali con i prezzi e gli orari del modello (ingresso, limit, uscita, risultato)."""
    j = load()
    ref = {}
    v = report.get("v2") or {}
    if v.get("status") in ("conferma", "ingresso", "aperto"):
        p = v.get("plan") or {}
        ref["v2"] = {"signal_date": v.get("signal_date"), "side": v.get("side"),
                     "entry": v.get("entry") or v.get("entry_est") or p.get("entry"), "entry_time": v.get("entry_time"),
                     "limit": (v.get("levels") or [None, p.get("limit")])[1]}
    hist = {}
    for a, k in (("BTC", "weekly"), ("ETH", "weekly_eth")):
        w = report.get(k) or {}
        if w.get("status") in ("aperto", "uscita"):
            ref[_rkey("w2", a)] = {"signal_date": w.get("signal_date"), "side": w.get("side"), "entry": w.get("entry_px"),
                                   "entry_time": w.get("entry"), "limit": None, "market": w.get("market")}
        hist[a] = (w.get("history") or {}).get("trades") or []
    j["ref"] = ref
    v2 = {t["signal_date"]: t for t in (report.get("trades") or {}).get("futures", [])}
    for t in j["trades"]:
        if is_breve(t):   # breve termine: nessun modello a cui agganciarsi
            continue
        sd, s = t.get("signal_date"), dict(t.get("signal") or {})
        if t["strategy"] in ("w2", "w3"):
            h = hist.get(asset_of(t)) or []
            x = next((x for x in h if sd and x.get("signal") == sd), None)
            if x is None and not sd and h:   # registrata senza segnale attivo: operazione del modello più vicina, stesso lato
                e0 = pd.Timestamp(t["entries"][0]["time"])
                near = [x for x in h if x.get("side") == t["side"] and x.get("entry")
                        and abs((pd.Timestamp(x["entry"]) - e0).days) <= MATCH_DAYS]
                x = min(near, key=lambda x: abs(pd.Timestamp(x["entry"]) - e0), default=None)
                if x is not None:
                    t["signal_date"] = x["signal"]
            if x is not None:
                s.update(_w3_sig(x))
            elif sd and sd == (ref.get(_rkey("w2", asset_of(t))) or {}).get("signal_date"):
                s.update({k: ref[_rkey("w2", asset_of(t))][k] for k in ("entry", "entry_time", "market")})
            if not h and not s:
                continue
        elif not sd:
            continue
        elif t["strategy"] == "v2" and sd in v2:
            x = v2[sd]
            s.update(entry=x.get("entry"), entry_time=x.get("entry_time"), limit=(x.get("levels") or [None, None])[1])
            if x.get("exit") != "open":
                s.update(exit=x.get("exit_px"), exit_time=x.get("exit_time") or x.get("exit_date"), exit_kind=x.get("exit"),
                         result_pct=x.get("pnl_pct_invested"))
        elif sd == (ref.get(t["strategy"]) or {}).get("signal_date"):
            s.update({k: ref[t["strategy"]][k] for k in ("entry", "entry_time", "limit")})
        t["signal"] = s
        compare(t)
    save(j)
