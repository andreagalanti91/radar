"""Telegram di RadarSignal: formato comune dei messaggi (HTML ammesso da Telegram), riepilogo giornaliero "Oggi" e invio
(TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID).

Formato (approvato il 25/11/2026, stato/telegram-preview/PROPOSTA.md): riga 1 = cosa fare, in grassetto con un'icona di stato
(è l'anteprima della notifica); 3–6 righe "etichetta: valore"; dettagli in un <blockquote expandable>; link alla dashboard in
fondo ai messaggi di trading. Tag usati: b, i, code, a, blockquote expandable. I valori testuali dinamici passano da esc().

Regole di forma comuni a tutti i messaggi (INCOERENZE.md, voci 12–19, 07/12/2026; solo testo, nessun dato cambia):
- dollari: simbolo davanti e punto delle migliaia, «$30.000», «+$2.250», «−$4.745» (usd, susd); i centesimi solo sotto i 100 $
  («$13,40», «+$1,62»: usd_c); milioni «$38,2M»;
- date: «gg/mm»; con l'anno («gg/mm/aaaa») solo se la data dista più di 6 mesi dal giorno del messaggio (storico, backtest:
  data_breve, anni_brevi); senza un giorno di riferimento l'anno resta;
- lato: LONG e SHORT in maiuscolo quando sono il lato di una posizione, di un segnale o di uno scenario (W3.2, diario, registri
  sulla carta); in minuscolo solo come categoria di dati di mercato (liquidazioni long/short, conteggi dello scanner);
- fonti di W3.2 con i nomi di NOMI_FONTI: «prezzi», «futures», «funding», «metriche» (mai «perp» o «spot» come nome di fonte);
- stato senza posizione: «nessuna posizione»;
- lunedì: se il messaggio è di lunedì, «oggi all'apertura (00:00 UTC)» al posto di «lunedì all'apertura» (apertura).
"""
from __future__ import annotations

import html
import os
import re
import time

import pandas as pd
import requests

DASH = "https://andreagalanti91.github.io/radar/"
ICON = {"long": "🟢", "short": "🔴"}
GG = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")


# ---------------------------------------------------------------- formato comune

def esc(x) -> str:
    """Testo dinamico dentro un messaggio HTML di Telegram: escape di <, > e &."""
    return html.escape(str(x), quote=False)


def usd(x: float) -> str:
    return f"${x:,.0f}".replace(",", ".")


_usd = usd


def susd(x: float) -> str:
    """Dollari con segno vero: +$2.250 / −$4.745."""
    return ("+" if x >= 0 else "−") + usd(abs(x))


def usd_c(x: float, sign: bool = False) -> str:
    """Dollari con i centesimi solo sotto i 100 $: «$13,40», «+$1,62», ma «$1.250» e «−$2.024» (regola dei dollari)."""
    if abs(x) >= 100:
        return susd(x) if sign else usd(x)
    v = "$" + f"{abs(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return (("+" if x >= 0 else "−") + v) if sign else (("−" if x < 0 else "") + v)


def musd(text: str) -> str:
    """«38,2 M$» -> «$38,2M»: milioni di dollari scritti come gli altri importi (testi della pre-analisi)."""
    return re.sub(r"(\d[\d.,]*) M\$", r"$\1M", str(text))


NOMI_FONTI = {"spot": "prezzi", "perp": "futures", "funding": "funding", "metrics": "metriche"}


def nome_fonte(k: str) -> str:
    """Nome di una fonte di W3.2 per l'utente: "perp" -> "futures", "eth_spot" -> "ETH prezzi" (come cli.behind_lines); le
    altre restano come sono."""
    eth = str(k).startswith("eth_")
    base = k[4:] if eth else k
    return ("ETH " if eth else "") + NOMI_FONTI.get(base, base)


def pc(x: float, d: int = 2) -> str:
    return f"{x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def sig(x: float) -> str:
    return f"{x:+.2f}σ".replace(".", ",").replace("-", "−")


def dm(day) -> str:
    """'2026-11-16' -> '16/11'."""
    try:
        return pd.Timestamp(day).strftime("%d/%m")
    except Exception:  # noqa: BLE001
        return "—"


MESI_SENZA_ANNO = 183   # oltre ~6 mesi dal giorno del messaggio la data porta l'anno


def data_breve(day, rif=None) -> str:
    """Data con la regola unica: «gg/mm» se dista al massimo 6 mesi da `rif` (giorno del messaggio), altrimenti «gg/mm/aaaa».
    Senza `rif` l'anno resta (non si sa di quando è il messaggio)."""
    try:
        t = pd.Timestamp(day)
    except Exception:  # noqa: BLE001
        return str(day)
    try:
        vicino = rif is not None and abs((t.normalize() - pd.Timestamp(rif).normalize()).days) <= MESI_SENZA_ANNO
    except Exception:  # noqa: BLE001
        vicino = False
    return t.strftime("%d/%m" if vicino else "%d/%m/%Y")


def anni_brevi(text: str, rif=None) -> str:
    """Applica data_breve alle date «gg/mm/aaaa» già scritte in un testo (righe composte da guard.py e limiti.py)."""
    if rif is None:
        return str(text)

    def f(m):
        try:
            return data_breve(pd.Timestamp(int(m.group(3)), int(m.group(2)), int(m.group(1))), rif)
        except Exception:  # noqa: BLE001
            return m.group(0)
    return re.sub(r"\b(\d{2})/(\d{2})/(\d{4})\b", f, str(text))


def lunedi(day) -> bool:
    try:
        return pd.Timestamp(day).dayofweek == 0
    except Exception:  # noqa: BLE001
        return False


BANDA_ATR = 0.5   # banda di ricalcolo all'ingresso di W3.2 (revisione O-C3): ±0,5 ATR settimanali dalla chiusura del segnale.
                  # Solo testo dei messaggi (weekly._band): nessun effetto su segnali, esposizione e storico


def ora_italia(t) -> str:
    """Istante UTC -> «00:00 UTC = 01:00 in Italia» (ora solare o legale secondo la data, Europe/Rome). Revisione O-C3: chi legge
    in Italia non deve convertire a mente l'apertura del lunedì (00:00 UTC = 01:00 d'inverno, 02:00 d'estate)."""
    from zoneinfo import ZoneInfo
    u = pd.Timestamp(t)
    u = u.tz_localize("UTC") if u.tzinfo is None else u.tz_convert("UTC")
    return f"{u:%H:%M} UTC = {u.tz_convert(ZoneInfo('Europe/Rome')):%H:%M} in Italia"


def apertura(day=None, ora: bool = True) -> str:
    """Quando si esegue un ingresso o un'uscita decisi alla chiusura di domenica: «lunedì all'apertura», oppure, se il messaggio
    è già di lunedì (`day`), «oggi all'apertura (00:00 UTC)» (INCOERENZE.md, voce 2)."""
    if lunedi(day):
        return "oggi all'apertura" + (" (00:00 UTC)" if ora else "")
    return "lunedì all'apertura"


def gdm(day) -> str:
    """'2026-11-16' -> 'lun 16/11'."""
    try:
        t = pd.Timestamp(day)
        return f"{GG[t.dayofweek]} {t.strftime('%d/%m')}"
    except Exception:  # noqa: BLE001
        return "—"


def head(icon: str, asset: str | None, text: str) -> str:
    """Riga 1: '<icona> <b>ASSET · azione</b>'."""
    return f"{icon} <b>{asset + ' · ' if asset else ''}{text}</b>"


def details(*lines: str | None) -> str:
    """Dettagli secondari in una citazione espandibile (Telegram la mostra chiusa su ~3 righe)."""
    body = "\n".join(x for x in lines if x)
    return f"<blockquote expandable>{body}</blockquote>" if body else ""


def foot(vista: str | None = None, nome: str | None = None) -> str:
    """Link in fondo ai messaggi: «Apri la dashboard»; con `vista` porta alla sezione (#scanner) e la nomina («· Scanner»)."""
    if not vista:
        return f'<a href="{DASH}">Apri la dashboard</a>'
    return f'<a href="{DASH}#{vista}">Apri la dashboard · {esc(nome or vista)}</a>'


def msg(*parts: str | None) -> str:
    return "\n".join(p for p in parts if p)


def money(pct: float, usd_: float) -> str:
    """'<b>+7,50%</b> (+$2.250)': % sul capitale dell'asset e dollari."""
    return f"<b>{pc(pct)}</b> ({susd(usd_)})"


def money_cap(cap: float, pct: float) -> str:
    return money(pct, (cap or 0) * pct / 100)


def side_up(side: str | None) -> str:
    return (side or "").upper()


def art(side: str | None, prep: str = "") -> str:
    """Articolo davanti a LONG/SHORT: 'il LONG', 'lo SHORT', 'dal LONG', 'dallo SHORT'."""
    a = ("dallo" if side == "short" else "dal") if prep == "da" else ("lo" if side == "short" else "il")
    return f"{a} {side_up(side)}"


def health_line(data_until: str | None, problems: list[str] | None, next_dec: str | None,
                behind: list[str] | None = None) -> str:
    """Riga di salute in fondo al riepilogo "Oggi" (il messaggio di salute separato parte solo con problemi). `data_until` è la
    data dei prezzi di W3.2, la stessa di «Prezzi alla chiusura del …»; `behind` nomina le fonti ferme a un giorno prima
    ("metriche fino al 03/12"): con una fonte indietro la data si dichiara dei prezzi, non di tutti i dati."""
    if problems:
        n = len(problems)
        return f"⚠️ {n} problem{'a' if n == 1 else 'i'} tecnic{'o' if n == 1 else 'i'}: " + esc("; ".join(problems))
    quando = (f" · {'prezzi' if behind else 'dati'} fino al {dm(data_until)}" if data_until else "")
    return ("✅ Sistema ok" + quando + "".join(f" · {esc(x)}" for x in behind or [])
            + (f" · decisione {gdm(next_dec)}" if next_dec else ""))


# ---------------------------------------------------------------- riepilogo giornaliero "Oggi"

def _signal_band(sc: list[dict], side: str) -> str | None:
    """Fasce di chiusura settimanale che darebbero il segnale `side` (scenari della pre-analisi), in parole."""
    out = []
    for b in sc or []:
        if b.get("outcome") != side:
            continue
        lo, hi = b.get("lo"), b.get("hi")
        out.append(f"sotto {_usd(hi)}" if lo is None and hi is not None else f"sopra {_usd(lo)}" if hi is None and lo is not None
                   else f"fra {_usd(lo)} e {_usd(hi)}" if lo is not None else "a qualsiasi prezzo")
    return " o ".join(out) if out else None


def _levels_line(pv: dict) -> str | None:
    """R1 e S1 della mappa unica dei livelli (un prezzo se lo = hi, altrimenti la fascia)."""
    out = []
    for z in (pv.get("today") or {}).get("sr") or []:
        if z.get("name") in ("R1", "S1") and z.get("lo") is not None and z.get("hi") is not None:
            out.append(f"{z['name']} {usd(z['lo'])}" if z["lo"] == z["hi"] else f"{z['name']} {usd(z['lo'])}–{usd(z['hi'])}")
    return ("Livelli: " + " · ".join(out)) if out else None


def _btc_lines(pv: dict, wk: dict, day=None) -> tuple[list[str], str | None]:
    """Righe di BTC (posizione dalla pre-analisi, altrimenti dallo stato di W3.2) e stato per l'azione del giorno. `day` = giorno
    del messaggio: di lunedì ingresso e uscita decisi domenica si dicono «oggi all'apertura (00:00 UTC)» (apertura)."""
    pb = pv.get("position_block")
    sun = pv.get("week_close_utc")
    st = wk.get("status")
    if pb and pb.get("entry_px") is not None:
        side = pb["side"]
        # dollari = capitale per la percentuale mostrata, come negli eventi (money_cap): la pre-analisi li calcola dalla
        # percentuale non arrotondata e poteva dare un dollaro di scarto (+$8.884 contro +$8.883)
        cap = wk.get("capital") or pb.get("capital_usd")   # quello di W3.2, come gli eventi; la pre-analisi lo arrotonda
        pnl = cap * (pb.get("pnl_pct") or 0) / 100 if cap else pb.get("pnl_usd") or 0
        px = pb.get("price") or pv.get("price") or wk.get("price")
        out = [f"{ICON.get(side, '⚪')} <b>BTC {side_up(side)}</b> · {money(pb['pnl_pct'], pnl)}",
               f"da {usd(pb['entry_px'])} ({dm(pb['entry_date'])})" + (f" · ora {usd(px)}" if px else "")]
        l3 = f"uscita {usd(pb['stop'])}"
        if pb.get("exit_ema21_threshold") is not None:
            l3 += f" · o domenica {'sotto' if side == 'long' else 'sopra'} {usd(pb['exit_ema21_threshold'])}"
        if "ATTIVA" in (pb.get("dist_rule") or ""):
            l3 += " · distribuzione attiva"
        return out + [l3], "aperto"
    if pb:   # segnale di domenica: ingresso all'apertura di lunedì, prezzo non ancora noto
        side = pb["side"]
        return [f"{ICON.get(side, '⚪')} <b>BTC</b>: nuovo {side_up(side)}, entrata {apertura(day)}",
                f"uscita in perdita {usd(pb['stop'])}"], "segnale"
    if st == "uscita":
        side = wk["side"]
        out = [f"{ICON.get(side, '⚪')} <b>BTC {side_up(side)}</b> · {money_cap(wk.get('capital') or 0, wk['pnl_pct'])}",
               f"da {usd(wk['entry_px'])} ({dm(wk['entry'])}) · ora {usd(wk['price'])}",
               f"<b>Chiusura {apertura(day)}</b> ({esc(_reason(wk.get('reason'), side))})"]
        return out, "uscita"
    if st == "aperto":
        side = wk["side"]
        return [f"{ICON.get(side, '⚪')} <b>BTC {side_up(side)}</b> · {money_cap(wk.get('capital') or 0, wk['pnl_pct'])}",
                f"da {usd(wk['entry_px'])} ({dm(wk['entry'])}) · ora {usd(wk['price'])}",
                f"uscita {usd(wk['trail'])}"], "aperto"
    if st == "segnale":
        return [f"{ICON.get(wk['side'], '⚪')} <b>BTC</b>: nuovo {side_up(wk['side'])}, entrata {apertura(day)}"], "segnale"
    if not pv and not st:
        return ["⚪ <b>BTC</b>: segnale non calcolato in questo giro"], None
    px = pv.get("price") or wk.get("price")
    out = ["⚪ <b>BTC</b>: nessuna posizione" + (f" · {usd(px)}" if px else "")]
    if pv:
        sc = pv.get("scenarios") or []
        sh, lg = _signal_band(sc, "short"), _signal_band(sc, "long")
        if sh or lg:
            out.append(f"Dom {dm(sun)}: " + " · ".join(
                x for x in ((f"SHORT se chiude {sh}" if sh else None), (f"LONG se chiude {lg}" if lg else None)) if x))
        else:
            out.append(f"Dom {dm(sun)}: nessuna chiusura dà un segnale con il flusso attuale")
    return out, "nessuno"


def _reason(r: str | None, side: str | None) -> str:
    if r == "ema":
        return f"settimana chiusa {'sotto' if side == 'long' else 'sopra'} la media a 21 settimane"
    return {"trail": "uscita automatica", "stop": "stop iniziale",
            "dist": "distribuzione (funding e flusso dei futures)"}.get(r, r or "")


def _asset_lines(w: dict, day=None) -> tuple[list[str], str | None]:
    """Righe di un asset di W3.2 diverso da BTC (oggi ETH), dal suo stato e sul suo capitale (`day` come in _btc_lines)."""
    a = w.get("asset") or "ETH"
    st = w.get("status")
    if st in ("aperto", "uscita"):
        side = w["side"]
        out = [f"{ICON.get(side, '⚪')} <b>{a} {side_up(side)}</b> · {money_cap(w.get('capital') or 0, w.get('pnl_pct') or 0)}",
               f"da {usd(w['entry_px'])} ({dm(w['entry'])}) · ora {usd(w['price'])}"]
        why = esc(_reason(w.get("reason"), side)) if st == "uscita" else ""   # come BTC: l'uscita dice il motivo
        out.append(f"<b>Chiusura {apertura(day)}</b>" + (f" ({why})" if why else "") if st == "uscita"
                   else f"uscita {usd(w['trail'])}")
        return out, st
    if st == "segnale":
        return [f"{ICON.get(w['side'], '⚪')} <b>{a}</b>: nuovo {side_up(w['side'])}, entrata {apertura(day)}"], st
    return [f"⚪ <b>{a}</b>: nessuna posizione" + (f" · {usd(w['price'])}" if w.get("price") else "")], "nessuno"


def _todo(states: list[tuple[str, str | None, str | None]], day=None) -> str:
    """Azione del giorno per la riga 1 del riepilogo: [(asset, stato, lato)]. Di lunedì (`day`) «oggi all'apertura»."""
    oggi = lunedi(day)
    quando = "" if oggi else " lunedì"
    acts = [f"entra {side_up(sd)} su {a}{quando}" if st == "segnale" else f"chiudi {a}{quando}"
            for a, st, sd in states if st in ("segnale", "uscita")]
    if acts:
        return "; ".join(acts) + (" all'apertura di oggi" if oggi else "")
    if any(st == "aperto" for _, st, _ in states):
        return "nessuna azione"
    return "nessuna posizione, nessuna azione" if states and all(st == "nessuno" for _, st, _ in states) else "nessuna azione"


def today_brief(report: dict, day: str | None = None, health: str | None = None) -> str:
    """Riepilogo giornaliero "Oggi": riga 1 con l'azione del giorno, 2–3 righe per asset di W3.2 (BTC, poi ETH), contesto della
    pre-analisi e mercati (radar/macro.py) nei dettagli, riga di salute (`health`, telegram.health_line) e link. Mai eccezioni."""
    report = report or {}
    pv, wk = report.get("preview") or {}, report.get("weekly") or {}
    eth = report.get("weekly_eth")
    states: list = []
    try:
        lines, st = _btc_lines(pv, wk, day)
        side = (pv.get("position_block") or {}).get("side") or wk.get("side")
        states.append(("BTC", st, side))
    except Exception as e:  # noqa: BLE001
        print(f"[telegram] riepilogo incompleto: {e!r}")
        lines = ["Dati del riepilogo incompleti in questo giro."]
    if eth:
        try:   # altri asset di W3.2 (report["weekly_eth"]): subito dopo BTC
            el, est = _asset_lines(eth, day)
            lines += el
            states.append((eth.get("asset") or "ETH", est, eth.get("side")))
        except Exception as e:  # noqa: BLE001
            print(f"[telegram] righe ETH non composte: {e!r}")
    else:   # ETH non valutato in questo giro: lo dice una riga sua, non solo la riga di salute in fondo
        lines.append("⚪ <b>ETH</b>: non calcolato in questo giro")
    ctx: list[str] = []
    try:
        ctx = [esc(x) for x in _ctx_lines(pv.get("today"))]
    except Exception as e:  # noqa: BLE001
        print(f"[telegram] contesto non composto: {e!r}")
    try:   # chiusura multi-asset (radar/macro.py): una riga "Mercati: …" e al massimo 2 flag da rivedere
        from .macro import telegram_lines
        mk = [esc(x) for x in telegram_lines(report.get("macro"), giorno=wk.get("date") or report.get("date"))]   # i valori di un altro giorno portano la data
    except Exception as e:  # noqa: BLE001
        print(f"[telegram] riga mercati non composta: {e!r}")
        mk = []
    try:
        lv = _levels_line(pv)
    except Exception:  # noqa: BLE001
        lv = None
    data_day = wk.get("date") or report.get("date")
    note = (f"Prezzi alla chiusura del {dm(data_day)}. " if data_day else "") + "Contesto, non segnale: decide W3.2."
    top = head("📋", None, f"Oggi {dm(day)} · {_todo(states, day)}" if day else f"Oggi · {_todo(states)}")
    return msg(top, *lines, details(*ctx, *mk, lv, note), health, foot())


def _ctx_lines(td: dict | None) -> list[str]:
    """2–3 righe di contesto dalla sezione Oggi della pre-analisi."""
    if not td:
        return []
    it = {x["key"]: x for x in td.get("items") or []}
    out = []
    # nomi delle fonti come nel resto dei messaggi (NOMI_FONTI): «futures» e «spot» per i due flussi; la lettura della
    # pre-analisi comincia con il nome tecnico («perp in acquisto»), che si toglie
    fl = [f"{lab} {it[k]['value']} ({it[k]['read'].split(': ', 1)[-1].split(';')[0].removeprefix(tec + ' ')})"
          for k, lab, tec in (("pf14z", "futures", "perp"), ("sf14z", "spot", "spot")) if k in it]
    if fl:
        out.append("Flussi: " + " · ".join(fl))
    dv = [f"{lab} {it[k]['value'].split(' · ')[-1]}" for k, lab in (("funding", "funding"), ("oi7", "OI 7g")) if k in it]
    if "liq24h" in it:
        dv.append(f"liquidazioni 24h {musd(it['liq24h']['value']).replace(' · ', ' / ')}")
    if dv:
        out.append("Derivati: " + " · ".join(dv))
    an = td.get("analog")
    if an:
        out.append(f"Storico simile ({an['label'].split(',')[0]}, {an['n']} casi): {an['p7']:.0f}% di rialzo a 7 g, "
                   f"{an['p30']:.0f}% a 30 g · non significativo")
    return out[:3]


# ---------------------------------------------------------------- avvisi tecnici del giro (radar/cli.py)

def format_run_stopped(err: str) -> str:
    """Nessuna fonte di W3.2 con dati né cache: il giro si ferma."""
    return msg(head("⚠️", None, "Radar · giro interrotto"),
               f"Dati di W3.2 assenti ({esc(err)}): nessun segnale calcolato in questo giro.")


def format_w3_error(err: str, asset: str = "BTC", stop_scoperto: bool = False) -> str:
    """Errore nel calcolo di W3.2 di un asset. `stop_scoperto` (dall'ultimo stato salvato: posizione aperta o ingresso in arrivo):
    senza il calcolo il controllo orario dello stop non gira, e il messaggio lo dice con la stessa frase della riga di salute
    di ETH (cli.w3_ko_line; INCOERENZE.md, voce 6). Solo testo: quando parte non cambia."""
    return msg(head("⚠️", asset, "Segnale non calcolato in questo giro"), f"<code>{esc(err)}</code>",
               "Il prossimo giro riprova; posizione e livelli comunicati restano validi.",
               f"Stop di {esc(asset)} non sorvegliato finché dura: il controllo orario dello stop non gira senza il segnale."
               if stop_scoperto else None)


def format_test() -> str:
    return head("✅", None, "Radar · connessione riuscita")


# Riprova dell'invio (send): solo quando è certo che il messaggio NON è stato consegnato. Un timeout di lettura o una
# connessione caduta dopo l'invio della richiesta non si ripetono: Telegram potrebbe averlo già consegnato (duplicato).
TENTATIVI = 3
ATTESE = (2.0, 5.0)            # secondi prima del 2° e del 3° tentativo (429: retry_after di Telegram, se più lungo)
RETRY_AFTER_MAX = 30.0         # tetto all'attesa chiesta da Telegram con il 429
TEMPO_MAX = 45.0               # tempo totale massimo di un invio, attese comprese: il giro orario non si allunga oltre
TIMEOUT = (10, 20)             # (connessione, lettura)
_sleep, _clock = time.sleep, time.monotonic   # sostituibili nei test


def _mai_partito(e: Exception) -> bool:
    """Errore di rete avvenuto PRIMA che la richiesta arrivasse a Telegram (connessione non aperta, DNS, timeout di
    connessione): ripetere non può dare un doppione. Tutto il resto (timeout di lettura, connessione chiusa a metà) no."""
    if isinstance(e, requests.exceptions.ConnectTimeout):
        return True
    if isinstance(e, requests.ConnectionError) and not isinstance(e, requests.exceptions.Timeout):
        try:
            from urllib3.exceptions import ConnectTimeoutError, NewConnectionError
        except Exception:  # noqa: BLE001
            return False
        reason = getattr(e.args[0] if e.args else None, "reason", None)   # MaxRetryError(reason=NewConnectionError…)
        return isinstance(reason, (NewConnectionError, ConnectTimeoutError))
    return False


def _retry_after(r) -> float | None:
    try:
        v = float(((r.json() or {}).get("parameters") or {}).get("retry_after"))
        return v if v >= 0 else None
    except Exception:  # noqa: BLE001
        return None


def send(text: str, disable_notification: bool = False):
    """Invia un messaggio. Restituisce il message_id di Telegram (o True) se l'invio è confermato, False altrimenti:
    chi chiama marca l'evento come inviato SOLO con un valore vero. Mai eccezioni (rete, timeout): False.
    disable_notification=True: notifica silenziosa (avvisi informativi ⚪, radar/avvisi_mercato.py); predefinito come prima.
    Fino a TENTATIVI tentativi, solo se il messaggio di certo non è stato consegnato: connessione non aperta (_mai_partito),
    HTTP 429 (attesa = parameters.retry_after, al massimo RETRY_AFTER_MAX s) o 5xx; attese ATTESE, in tutto al massimo
    TEMPO_MAX s. Timeout di lettura, altri 4xx e risposte non ok: nessuna ripetizione, False."""
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[telegram] TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID non impostati, messaggio non inviato:\n" + text)
        return False
    payload = {"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if disable_notification:
        payload["disable_notification"] = True
    t0 = _clock()
    for n in range(1, TENTATIVI + 1):
        wait = None
        try:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=payload, timeout=TIMEOUT)
        except requests.RequestException as e:   # il messaggio d'errore non contiene l'URL con il token
            if not _mai_partito(e):
                print(f"[telegram] errore di rete: {type(e).__name__} (non ripetuto: il messaggio potrebbe essere già arrivato)")
                return False
            print(f"[telegram] errore di rete prima dell'invio: {type(e).__name__} (tentativo {n}/{TENTATIVI})")
        else:
            if r.ok:
                break
            if r.status_code == 429:
                ra = _retry_after(r)
                wait = min(ra, RETRY_AFTER_MAX) if ra is not None else None
                print(f"[telegram] errore 429 (troppe richieste, retry_after={ra}) (tentativo {n}/{TENTATIVI})")
            elif 500 <= r.status_code < 600:
                print(f"[telegram] errore {r.status_code} del server (tentativo {n}/{TENTATIVI})")
            else:
                print(f"[telegram] errore {r.status_code}: {r.text[:300]}")
                return False
        if n == TENTATIVI:
            print("[telegram] messaggio non inviato: tentativi esauriti")
            return False
        wait = max(wait if wait is not None else 0.0, ATTESE[min(n - 1, len(ATTESE) - 1)])
        if _clock() - t0 + wait > TEMPO_MAX:
            print(f"[telegram] messaggio non inviato: un'altra attesa di {wait:.0f} s supererebbe {TEMPO_MAX:.0f} s")
            return False
        _sleep(wait)
    try:
        body = r.json()
    except ValueError:
        body = {}
    if body.get("ok") is False:
        print(f"[telegram] risposta non ok: {str(body)[:300]}")
        return False
    mid = (body.get("result") or {}).get("message_id")
    print(f"[telegram] ok id={mid}")
    return mid or True


# Nome visualizzato del bot (rebrand del 21/12/2026: «RadarSignal», non solo BTC). L'username @CryptoRadarGalaBot non si può
# cambiare via API; nome e descrizione breve sì (setMyName, setMyShortDescription). Controllo al massimo una volta al giorno
# (marcatore st[BOT_NOME_KEY] = giorno UTC), una sola richiesta per chiamata senza ripetizioni, timeout brevi, nessun messaggio
# inviato in chat e nessuna eccezione: il giro orario non si ferma né si allunga per questo.
BOT_NOME = "RadarSignal"
BOT_DESCRIZIONE_BREVE = "Segnali e analisi su crypto e mercati"
BOT_NOME_KEY = "bot_nome"
BOT_TIMEOUT = (5, 10)


def _bot_api(token: str, metodo: str, dati: dict | None = None) -> dict | None:
    """Chiamata all'API del bot: il campo result se ok, altrimenti None (errori stampati senza il token)."""
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/{metodo}", json=dati or {}, timeout=BOT_TIMEOUT)
        body = r.json() if r.content else {}
    except Exception as e:  # noqa: BLE001 - rete, JSON: nessuna eccezione verso il giro
        print(f"[telegram] {metodo}: {type(e).__name__}")
        return None
    if not r.ok or not body.get("ok"):
        print(f"[telegram] {metodo}: errore {r.status_code} {str(body.get('description') or '')[:120]}")
        return None
    return {"result": body.get("result")}


def allinea_nome_bot(st: dict, oggi: str | None = None) -> str | None:
    """Porta nome visualizzato e descrizione breve del bot a BOT_NOME e BOT_DESCRIZIONE_BREVE, se diversi.
    Idempotente: con i valori già giusti fa solo le due letture (getMyName, getMyShortDescription). Al massimo una volta al
    giorno: con st[BOT_NOME_KEY] == oggi non chiama nulla. Senza TELEGRAM_BOT_TOKEN non fa nulla e non segna il giorno.
    Restituisce "fatto" (almeno una modifica confermata), "ok" (già allineato), "errore" (lettura o scrittura fallita;
    si riprova il giorno dopo) o None (saltato). Mai eccezioni, mai messaggi in chat."""
    try:
        oggi = oggi or time.strftime("%Y-%m-%d", time.gmtime())
        if st.get(BOT_NOME_KEY) == oggi:
            return None
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not token:
            return None
        st[BOT_NOME_KEY] = oggi   # segnato prima delle chiamate: anche con errori (429 compresi) si riprova solo domani
        esito, fatto = "ok", False
        for leggi, scrivi, campo, voluto in (("getMyName", "setMyName", "name", BOT_NOME),
                                             ("getMyShortDescription", "setMyShortDescription", "short_description",
                                              BOT_DESCRIZIONE_BREVE)):
            cur = _bot_api(token, leggi)
            if cur is None:
                esito = "errore"
                continue
            if ((cur["result"] or {}).get(campo) or "") == voluto:
                continue
            if _bot_api(token, scrivi, {campo: voluto}) is None:
                esito = "errore"
            else:
                fatto = True
                print(f"[telegram] {campo} del bot impostato a «{voluto}»")
        return "fatto" if fatto and esito == "ok" else esito
    except Exception as e:  # noqa: BLE001
        print(f"[telegram] allineamento del nome del bot non riuscito: {type(e).__name__}")
        return "errore"
