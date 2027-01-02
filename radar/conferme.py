"""Conferma di esecuzione di W3.2 con promemoria (revisione esterna O-C2, approvato dall'utente il 09/12/2026).

Dopo un messaggio di ingresso o di uscita di W3.2 (BTC ed ETH) inviato con successo, lo stato registra «in attesa di conferma»
(data/state.json, chiave "conferme"). Messaggi che aprono un'attesa:
- w_signal (nuovo segnale o segnale in ritardo) -> conferma d'ingresso: /entrato;
- w_exit_next (uscita decisa per lunedì) e w_exit per stop o trailing -> conferma d'uscita: /uscito (attivi dal 02/01/2027, sì dell'utente;
  USCITE = False li spegne). Il promemoria d'uscita parte solo se nel diario c'è un'operazione vera aperta di quell'asset.
In entrambi i casi /nonentro (radar/journal.py) chiude l'attesa: «non seguo questo segnale / non ero in posizione».

Promemoria: UNO dopo ORE[0] = 8 ore dall'apertura di esecuzione (lunedì 00:00 UTC; per gli stop e per i messaggi partiti in
ritardo, l'ora del messaggio), un secondo e ultimo dopo ORE[1] = 24 ore. Notte silenziosa 23:00–07:00 Europe/Rome (come
radar/avvisi_mercato.py): un promemoria che scade di notte parte al primo giro dalle 07:00. Se per giri saltati sono scaduti
entrambi, parte un solo messaggio (l'ultimo). Il contatore si aggiorna SOLO se Telegram conferma l'invio (stesso schema degli
altri avvisi): un invio fallito si ripropone al giro dopo.

Nessun promemoria (l'attesa si chiude) se: il diario ha l'operazione (ingresso o uscita dello stesso asset dopo il riferimento;
le operazioni di breve termine, strategy "breve", non contano),
c'è un /nonentro dello stesso asset dopo il riferimento, la posizione del modello è già chiusa (ingresso) o il segnale/l'uscita
è stato ritirato. Senza la valutazione dell'asset in questo giro non si decide nulla (nessun invio, nessuna chiusura).
Solo messaggi: segnali, stop, uscite e storico di W3.2 non cambiano.
"""
from __future__ import annotations

from zoneinfo import ZoneInfo

import pandas as pd

from . import telegram as tg

ORE = (8, 24)               # promemoria 1 e 2 (ultimo), ore dopo l'apertura di esecuzione
NOTTE = (23, 7)             # 23:00–07:00 Europe/Rome, come radar/avvisi_mercato.NOTTE
ROMA = ZoneInfo("Europe/Rome")
USCITE = True               # promemoria d'uscita: approvati dall'utente il 02/01/2027
SCADENZA_GIORNI = 7         # attese più vecchie si chiudono senza messaggio
CHIUSE_MAX = 30


def _ts(x) -> pd.Timestamp:
    """Timestamp UTC senza fuso (come cli._now)."""
    t = pd.Timestamp(x)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def notte(now) -> bool:
    h = _ts(now).tz_localize("UTC").tz_convert(ROMA).hour
    return h >= NOTTE[0] or h < NOTTE[1]


def _monday(day) -> pd.Timestamp:
    """Apertura di esecuzione dopo la chiusura della domenica `day`: lunedì 00:00 UTC."""
    return pd.Timestamp(day).normalize() + pd.Timedelta(days=1)


def _store(st: dict) -> dict:
    c = st.setdefault("conferme", {})
    c.setdefault("attese", {})
    c.setdefault("chiuse", [])
    return c


def registra(st: dict, sent: list[dict], now) -> list[str]:
    """Apre un'attesa per ogni messaggio d'ingresso o d'uscita di W3.2 inviato con successo (eventi di weekly.send_events).
    Restituisce le chiavi aperte. Una chiave già aperta o già chiusa non si riapre."""
    now = _ts(now)
    opened = []
    for e in sent or []:
        t, w = e.get("type"), e.get("w") or {}
        a = w.get("asset") or "BTC"
        if t == "w_signal" and w.get("signal_date"):
            kind, sd, side = "ingresso", w["signal_date"], w.get("side")
            t0, rif = (_monday(sd) if w.get("status") == "segnale" else now), pd.Timestamp(sd).normalize()
            extra = {}
        elif t in ("w_exit_next", "w_exit") and not USCITE:
            continue
        elif t == "w_exit_next" and w.get("signal_date") and w.get("exit_date"):
            kind, sd, side = "uscita", w["signal_date"], w.get("side")
            t0, rif = _monday(w["exit_date"]), pd.Timestamp(w["exit_date"]).normalize()
            extra = {"motivo": w.get("reason")}
        elif t == "w_exit" and (e.get("trade") or {}).get("reason") in ("stop", "trail"):
            x = e["trade"]
            kind, sd, side = "uscita", x["signal"], x.get("side")
            t0, rif = now, pd.Timestamp(x["exit"]).normalize()
            extra = {"motivo": x["reason"], "prezzo": x.get("exit_px")}
        else:
            continue
        key = f"{a}:{kind}:{sd}"
        c = _store(st)
        if key in c["attese"] or any(z.get("key") == key for z in c["chiuse"]):
            continue
        t0 = max(t0, now.floor("h"))   # messaggio partito in ritardo: le ore contano da quando l'utente l'ha ricevuto
        c["attese"][key] = {"asset": a, "kind": kind, "signal_date": sd, "side": side, "t0": t0.isoformat(),
                            "rif": rif.isoformat(), "inviati": 0} | extra
        opened.append(key)
        print(f"[conferme] {key}: in attesa di conferma (promemoria dopo {ORE[0]} e {ORE[1]} ore da {t0:%d/%m %H:%M} UTC)")
    return opened


# ---------------------------------------------------------------- verifica

def _after(when, rif: pd.Timestamp) -> bool:
    try:
        return _ts(when) >= rif
    except Exception:  # noqa: BLE001
        return False


def confermata(x: dict, j: dict) -> str | None:
    """Motivo per cui l'attesa è chiusa dal diario (j = journal.load()), oppure None."""
    a, rif = x["asset"], _ts(x["rif"])
    for s in j.get("skips") or []:
        if (s.get("asset") or "BTC") == a and _after(s.get("time"), rif):
            return "/nonentro"
    for t in j.get("trades") or []:
        if t.get("strategy") == "breve" or (t.get("asset") or "BTC") != a:
            continue   # operazioni di breve termine (/entrato … breve): non confermano W3.2
        if x["kind"] == "ingresso":
            e0 = (t.get("entries") or [{}])[0]
            if _after(e0.get("time"), rif) and (not x.get("side") or t.get("side") == x["side"]):
                return "/entrato"
        else:
            if any(_after(f.get("time"), rif) for f in t.get("exits") or []) or \
                    (t.get("exit") and _after(t["exit"].get("time"), rif)):
                return "/uscito"
    return None


def in_posizione(x: dict, j: dict) -> bool:
    """C'è un'operazione vera di W3.2 aperta sull'asset (stesso lato, se noto)? Senza, il promemoria d'uscita non serve."""
    return any(t.get("strategy") != "breve" and (t.get("asset") or "BTC") == x["asset"] and not t.get("exit")
               and (not x.get("side") or t.get("side") == x["side"]) for t in j.get("trades") or [])


def superata(x: dict, cur: dict) -> str | None:
    """Motivo per cui il promemoria non serve più secondo il modello (posizione chiusa, segnale o uscita ritirati), o None."""
    sd = x["signal_date"]
    trades = {t.get("signal"): t for t in (cur.get("history") or {}).get("trades") or []}
    t = trades.get(sd)
    if x["kind"] == "ingresso":
        if t is not None and t.get("reason") != "open":
            return "posizione del modello già chiusa"
        if t is None and not (cur.get("status") == "segnale" and cur.get("signal_date") == sd):
            return "segnale ritirato"
        return None
    if t is not None and t.get("reason") != "open":
        return None                                  # uscita del modello eseguita: si attende la conferma
    if cur.get("status") == "uscita" and cur.get("signal_date") == sd:
        return None                                  # uscita decisa, eseguita all'apertura
    return "uscita ritirata"


# ---------------------------------------------------------------- testo

def format_promemoria(x: dict, n: int) -> str:
    a, S = x["asset"], tg.side_up(x.get("side"))
    low = a.lower()
    ultimo = n >= len(ORE)
    t0 = pd.Timestamp(x["t0"])
    if x["kind"] == "ingresso":
        sd = x["signal_date"]
        quando = (f"entrata a mercato {tg.gdm(_monday(sd))} {tg.ora_italia(_monday(sd))}"
                  if t0 <= _monday(sd) + pd.Timedelta(hours=1) else f"messaggio del {tg.dm(t0)} {tg.ora_italia(t0)}")
        righe = [tg.head("⏳", a, f"Sei entrato nel {S}? Conferma nel diario"),
                 f"Segnale del {tg.dm(sd)}: {quando}.",
                 f"Se sei entrato: /entrato &lt;prezzo&gt; [quantità] {low}",
                 f"Se non entri: /nonentro {low}"]
    else:
        mot = tg.esc(tg._reason(x.get("motivo"), x.get("side"))) if x.get("motivo") else None
        quando = (f"a mercato {tg.gdm(_monday(x['rif']))} {tg.ora_italia(_monday(x['rif']))}"
                  if x.get("motivo") in ("ema", "dist") else tg.gdm(x["rif"]))   # settimanale: lunedì; stop: giorno del tocco
        righe = [tg.head("⏳", a, f"Sei uscito {tg.art(x.get('side'), 'da')}? Conferma nel diario"),
                 f"Uscita del modello: {quando}" + (f" ({mot})" if mot else "") + ".",
                 f"Se sei uscito: /uscito &lt;prezzo&gt; [quantità] {low}",
                 f"Se non eri in posizione: /nonentro {low}"]
    righe.append(f"Promemoria {min(n, len(ORE))} di {len(ORE)}" + (" · ultimo, non ne arriveranno altri." if ultimo else "."))
    righe.append(tg.details("Senza conferma il diario non sa se sei in posizione: allarmi e confronto con il modello restano "
                            "sul modello. Nessun effetto su W3.2."))
    return tg.msg(*righe)


# ---------------------------------------------------------------- giro

def update(st: dict, now, j: dict, curs: dict, send=None) -> list[str]:
    """Giro orario: chiude le attese confermate o superate e invia i promemoria scaduti. curs = {asset: weekly.evaluate o None}.
    Restituisce le chiavi a cui è partito un promemoria. Scrive solo st["conferme"]."""
    send = send or tg.send
    now = _ts(now)
    c = _store(st)
    out = []

    def chiudi(key: str, why: str) -> None:
        c["attese"].pop(key, None)
        c["chiuse"] = (c["chiuse"] + [{"key": key, "quando": now.isoformat(), "perché": why}])[-CHIUSE_MAX:]
        print(f"[conferme] {key}: attesa chiusa ({why})")

    for key, x in list(c["attese"].items()):
        why = confermata(x, j)
        if why:
            chiudi(key, why)
            continue
        cur = curs.get(x["asset"])
        if not cur:
            print(f"[conferme] {key}: {x['asset']} non calcolato in questo giro, nessuna decisione")
            continue
        why = superata(x, cur)
        if why:
            chiudi(key, why)
            continue
        if x["kind"] == "uscita" and not in_posizione(x, j):
            chiudi(key, "nessuna operazione aperta nel diario")
            continue
        el = (now - _ts(x["t0"])) / pd.Timedelta(hours=1)
        if el > SCADENZA_GIORNI * 24:
            chiudi(key, "scaduta senza risposta")
            continue
        due = sum(1 for h in ORE if el >= h)
        if due <= int(x.get("inviati") or 0):
            continue
        if notte(now):
            print(f"[conferme] {key}: promemoria {due} in attesa della fine della notte silenziosa (07:00 in Italia)")
            continue
        try:
            ok = send(format_promemoria(x, due))
        except Exception as e:  # noqa: BLE001
            print(f"[conferme] {key}: promemoria non inviato ({e!r})")
            ok = False
        if not ok:
            print(f"[conferme] {key}: promemoria non confermato da Telegram, si riprova al prossimo giro")
            continue
        x["inviati"] = due
        out.append(key)
        if due >= len(ORE):
            chiudi(key, "ultimo promemoria inviato")
    return out
