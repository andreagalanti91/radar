"""Uso:
  python -m radar.cli daily        aggiorna dati, calcola segnale, invia alert, genera dashboard
  python -m radar.cli backtest     stampa le statistiche del backtest
  python -m radar.cli test-telegram  invia un messaggio di prova
"""
from __future__ import annotations

import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")

from . import telegram  # noqa: E402
from .backtest import run, summary  # noqa: E402
from .dashboard import render  # noqa: E402
from .data import ASSET_NEEDED, ASSET_SOURCES, CRITICAL, STALE_HOURS, cache_name, is_critical, load_all, stale_sources, update_all, update_asset, write_atomic  # noqa: E402
from .features import build_features  # noqa: E402
from .live import BACKTEST_START, evaluate, save_state  # noqa: E402
from .news import fetch_calendar, fetch_central_banks, fetch_news  # noqa: E402
from . import paper  # noqa: E402
from . import lab  # noqa: E402
from . import weekly  # noqa: E402
from . import arresto  # noqa: E402
from . import journal  # noqa: E402
import pandas as pd  # noqa: E402
from .liquidations import collect as collect_liquidations  # noqa: E402
import json  # noqa: E402
from .live import STATE_FILE  # noqa: E402
from .strategy import Params  # noqa: E402


def _now() -> pd.Timestamp:
    return pd.Timestamp.utcnow().tz_localize(None)


def _load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    except Exception as e:  # noqa: BLE001
        print(f"[radar] state.json non leggibile ({e!r}): si riparte da uno stato vuoto")
        return {}


# chiavi di moduli tolti (avvisi intraday sulle altre monete, materie prime, intraday di v2): nessuno le legge né le scrive
# più, ma pesavano 68 KB su 92 ed erano riscritte a ogni giro (controllo del 04/12/2026, stato/controllo/C5.md · L4)
CHIAVI_MORTE = ("intra", "commod", "intraday_keys")


def _save_state(st: dict) -> None:
    for k in CHIAVI_MORTE:
        st.pop(k, None)
    if journal.TG_STATE_FILE.exists():   # offset e risposte in sospeso di Telegram stanno in data/tg_state.json (12/12/2026)
        for k in journal.TG_KEYS:
            st.pop(k, None)
    write_atomic(STATE_FILE, json.dumps(st, indent=2, default=str))   # mai un file a metà (giro interrotto durante la scrittura)


def state_key(asset: str = "BTC") -> str:
    """Chiave dello stato degli avvisi W3.2 in data/state.json: "weekly" per BTC, "weekly_eth" per ETH."""
    return "weekly" if asset == "BTC" else f"weekly_{asset.lower()}"


AVVISI_KO = "avvisi W3.2 "              # problemi del giro detti subito, una volta al giorno (heartbeat), come ETH_KO
STOP_KO = "controllo dello stop di "


def avvisi_ko_line(asset: str) -> str:
    """Problema «avvisi di W3.2 in errore»: ingressi, uscite e livelli nuovi non partono."""
    return f"{AVVISI_KO}{asset} in errore: ingressi e uscite di {asset} non inviati finché dura"


def stop_ko_line(cur: dict | None, asset: str) -> str:
    """Problema «controllo orario dello stop in errore», con la conseguenza solo se c'è uno stop da sorvegliare."""
    return f"{STOP_KO}{asset} in errore" + (f": stop di {asset} non sorvegliato finché dura"
                                            if (cur or {}).get("status") in ("aperto", "segnale") else "")


def weekly_alerts(cur: dict, st: dict, send=None, h=None, problemi: list | None = None) -> list[dict]:
    """Eventi W3 + controllo orario dello stop dell'asset di `cur` (cur["asset"], BTC se assente). Ogni evento si marca in
    st["weekly"] (st["weekly_eth"] per ETH) SOLO se send() conferma (message_id o True); i falliti si ripropongono al giro
    dopo. Il controllo orario guarda il più protettivo tra lo stop del modello e l'ultimo comunicato. Restituisce gli eventi
    inviati. Le due parti sono isolate: un errore negli eventi non ferma il controllo dello stop e viceversa; l'errore va nel
    log e in `problemi` (messaggio di salute), mai solo nel log (difetto A3, research/revisione_dic22). Asset aggiunti dopo
    BTC: il primo giro conta come primo avvio (posizione "in corso"), dal secondo uno stato
    mancante è uno stato perso (marker st["weekly_eth_since"])."""
    send = send or telegram.send
    a = weekly.asset_of(cur)
    k = state_key(a)
    problemi = [] if problemi is None else problemi
    lost = None if a == "BTC" else bool(st.get(f"{k}_since"))
    sent, ok, errori = [], False, []
    try:
        sent, st[k] = weekly.send_events(cur, st.get(k), send, lost=lost, errori=errori)
        ok = True
        if errori:   # un singolo messaggio che non si compone: gli altri sono partiti, questo si riprova
            problemi.append(avvisi_ko_line(a))
    except Exception as e:  # noqa: BLE001
        print(f"[radar] eventi settimanali {a} non inviati: {e!r}")
        problemi.append(avvisi_ko_line(a))
    if sent:   # ingresso/uscita inviati: «in attesa di conferma» (radar/conferme.py); un errore qui non tocca gli avvisi
        try:
            from . import conferme
            conferme.registra(st, sent, _now())
        except Exception as e:  # noqa: BLE001
            print(f"[radar] attesa di conferma {a} non registrata: {e!r}")
    if a != "BTC" and ok:   # con gli eventi in errore il primo avvio non è ancora avvenuto
        st.setdefault(f"{k}_since", cur["date"])
    try:
        ik = f"{k}_intraday_keys"
        hev, new_keys = weekly.check_intraday(cur, st.get(ik, []), h, told=weekly.told_level(st.get(k), cur))
        if hev:
            if send(weekly.format_intraday(hev, cur)):
                st[ik] = new_keys
            else:
                print(f"[radar] allerta stop W3 {a} non confermata da Telegram: si riprova al prossimo giro")
    except Exception as e:  # noqa: BLE001
        print(f"[radar] controllo orario dello stop {a} non riuscito: {e!r}")
        problemi.append(stop_ko_line(cur, a))
    if (st.get(k) or {}).get("orfano"):   # operazione annullata dai dati rivisti: lo stop di chi è entrato resta controllato
        try:
            hev, new_keys = weekly.check_orfano(st[k], cur, [t for t in arresto.vere(journal.load(), a) if not t.get("exit")],
                                                st.get(f"{k}_intraday_keys", []), h)
            if hev and send(weekly.format_intraday(hev)):
                st[f"{k}_intraday_keys"] = new_keys
        except Exception as e:  # noqa: BLE001
            print(f"[radar] controllo dello stop dell'operazione annullata {a} non riuscito: {e!r}")
            problemi.append(f"{STOP_KO}{a} in errore: stop dell'operazione annullata non sorvegliato finché dura")
    return sent


def asset_round(asset: str, d: dict, st: dict, now: pd.Timestamp, errors: dict, send=None, fetch=None) -> dict | None:
    """W3.2 di un asset diverso da BTC (oggi ETH), dopo il giro di BTC e isolato da esso: dati (stesse fonti di BTC, cache in
    data/), feature, valutazione e avvisi. Ritorna {"cur", "d", "f", "stale", "problemi"} o None se i dati mancano (errori in `errors` con il
    prefisso dell'asset: li segnala il messaggio di salute, cli.heartbeat). Un errore qui non ferma mai il giro di BTC."""
    fetch = fetch or update_asset
    da = fetch(asset, errors)
    if da is None:
        return None
    da = dict(da, fng=d.get("fng") if d.get("fng") is not None else pd.DataFrame(columns=["fng"]))
    f = build_features(da)
    cur = arresto.evaluate(f, asset, journal.load(), st)   # W3.2 invariata, importi sul saldo vero (radar/arresto.py)
    stale = {cache_name(k, asset): v for k, v in stale_sources(da, now, names=ASSET_NEEDED).items()}
    problemi: list[str] = []
    sent = weekly_alerts(cur, st, send, problemi=problemi)
    print(f"[radar] W3 {asset} {cur['status']} · eventi inviati: {[e['type'] for e in sent]}")
    return {"cur": cur, "d": da, "f": f, "stale": stale, "problemi": problemi}


def avvisi_mercato(st: dict, wcur: dict | None, f, ecur: dict | None, f_eth) -> dict | None:
    """Giro degli avvisi informativi (radar/avvisi_mercato.update) con lo stato di W3.2 in sola lettura: livello comunicato
    (weekly.told_level) e liquidazioni reali dell'ultima ora (liqsources.summary, solo file)."""
    from importlib import import_module
    am = import_module(".avvisi_mercato", __package__)
    told = {a: weekly.told_level(st.get(state_key(a)), c) for a, c in (("BTC", wcur), ("ETH", ecur)) if c}
    return am.update(st, _now(), {"BTC": (wcur, f), "ETH": (ecur, f_eth)}, told=told,
                     liq=lambda: import_module(".liqsources", __package__).summary())


def _src(k: str) -> str:
    """Nome di una fonte per l'utente, uguale in tutti i messaggi (telegram.NOMI_FONTI): "perp" -> "futures",
    "eth_funding" -> "ETH funding" (INCOERENZE.md, voce 15)."""
    return telegram.nome_fonte(k)


def source_lines(errors: dict, stale: dict) -> list[str]:
    """Problemi delle fonti per il messaggio di salute: fonti non scaricate (si usa l'ultima cache) e dati fermi."""
    return ([f"fonte {_src(k)} non disponibile ({str(v)[:60]})" for k, v in (errors or {}).items()]
            + [f"fonte {_src(k)} ferma al {telegram.dm(v)}" for k, v in (stale or {}).items()])


# Da dove viene ogni numero di W3.2 (features.build_features, weekly.weekly_bars e simulate): prezzo, ingresso, stop, uscita
# automatica, ATR e medie dalle candele `spot`; costo del funding e regola di distribuzione da `funding`; flusso da `perp`, con
# `metrics` solo per stimare gli acquisti aggressivi dei giorni non ancora in archivio, e ritardato di un giorno
# (weekly.live_flow): con i prezzi al giorno D il flusso usa i dati fino a D−1. `metrics` dà anche OI e long/short del contesto.
PRICE_SOURCE = "spot"
NOMI_FONTI = telegram.NOMI_FONTI   # nomi delle fonti per l'utente, gli stessi in tutti i messaggi


def source_dates(d: dict, asset: str = "BTC", names=None) -> dict[str, str]:
    """Ultimo giorno di ogni fonte di W3.2 di un asset (chiavi come le cache: "metrics", "eth_metrics"); le fonti vuote mancano."""
    names = names or (CRITICAL if asset == "BTC" else ASSET_SOURCES)
    out = {}
    for k in names:
        df = d.get(k)
        if df is not None and len(df):
            out[cache_name(k, asset)] = str(df.index.max().date())
    return out


def data_until_of(dates: dict) -> str:
    """Giorno fino al quale TUTTE le fonti di W3.2 su BTC hanno i dati: è la data che decide quando parte il riepilogo
    (brief_due) e quella del messaggio di salute separato."""
    return min(dates[k] for k in CRITICAL)


def behind_lines(dates: dict, ref: str) -> list[str]:
    """Fonti ferme a un giorno precedente a `ref` (la data dei prezzi), per la riga di salute: "metriche fino al 03/12". Una
    fonte di ETH indietro come la stessa di BTC non si ripete."""
    out = []
    for k, v in dates.items():
        if v >= ref:
            continue
        eth = k.startswith("eth_")
        base = k[4:] if eth else k
        if eth and dates.get(base) == v:
            continue
        out.append(f"{'ETH ' if eth else ''}{NOMI_FONTI.get(base, base)} fino al {telegram.dm(v)}")
    return out


def brief_enabled() -> bool:
    return os.environ.get("RADAR_DAILY_BRIEF", "1") == "1"


ETH_KO = "W3.2 ETH non calcolato"   # problema del giro: W3.2 su ETH non valutata
ETH_KO_STOP = ": stop di ETH non sorvegliato finché dura"


def stop_scoperto(st: dict | None, asset: str = "BTC") -> bool:
    """Dall'ultimo stato salvato c'è uno stop da sorvegliare (posizione aperta o ingresso in arrivo)? Senza la valutazione di
    W3.2 il controllo orario dello stop non gira (sta in weekly_alerts, chiamato solo dopo weekly.evaluate). Sola lettura."""
    w = (st or {}).get(state_key(asset)) or {}
    return w.get("status") in ("aperto", "segnale")


def w3_ko_line(st: dict | None, asset: str = "BTC") -> str:
    """Riga del problema «W3.2 <asset> non calcolato», con la conseguenza sullo stop solo se vera (stop_scoperto). Stessa forma
    per BTC ed ETH (INCOERENZE.md, voce 6)."""
    return f"W3.2 {asset} non calcolato" + (f": stop di {asset} non sorvegliato finché dura" if stop_scoperto(st, asset) else "")


def stop_orario_line(cur: dict | None) -> str | None:
    """Riga del problema «stop non sorvegliato» quando in QUESTO giro il controllo orario dello stop di W3.2 doveva girare
    (posizione aperta o ingresso in arrivo) ma nessuna fonte di candele orarie ha risposto (radar/intraday.ESITI: Binance due
    volte e la riserva Coinbase). None altrimenti. Solo testo nella salute: nessun messaggio nuovo, W3.2 non cambia."""
    if not cur or cur.get("status") not in ("aperto", "segnale"):
        return None
    from .data import ASSETS
    from .intraday import ESITI
    a = weekly.asset_of(cur)
    if (ESITI.get(ASSETS[a]["symbol"]) or {}).get("ok") is False:
        return f"candele orarie di {a} non disponibili: stop di {a} non sorvegliato finché dura"
    return None


def stop_perp_line(cur: dict | None) -> str | None:
    """Short aperto (o in ingresso) senza candele del perpetuo in questo giro: lo stop si controlla solo sullo spot, mentre
    l'ordine sta sul perpetuo (A4). Solo nella riga di salute del riepilogo, nessun messaggio separato."""
    if not cur or cur.get("status") not in ("aperto", "segnale") or cur.get("side") != "short":
        return None
    from .data import ASSETS
    from .intraday import ESITI
    a = weekly.asset_of(cur)
    if (ESITI.get(ASSETS[a]["okx"]) or {}).get("ok") is False:
        return f"futures di {a} non letti: stop dello short controllato solo sullo spot"
    return None


def eth_ko_line(st: dict | None) -> str:
    """Riga del problema «W3.2 ETH non calcolato» (w3_ko_line di ETH): la conseguenza sullo stop si scrive solo quando
    dall'ultimo stato salvato risulta uno stop da sorvegliare, cioè una posizione aperta o un ingresso in arrivo."""
    return w3_ko_line(st, "ETH")


def heartbeat_due(st: dict, now: pd.Timestamp) -> bool:
    """Un controllo di salute al giorno (UTC), al primo giro dopo le 07:00 UTC."""
    return os.environ.get("RADAR_HEARTBEAT", "1") == "1" and now.hour >= 7 and st.get("heartbeat") != str(now.date())


def heartbeat(cur: dict | None, st: dict, now: pd.Timestamp, data_until: str, problems: list[str], send=None,
              others: dict | None = None, errors: dict | None = None, stale: dict | None = None,
              price_until: str | None = None, behind: list[str] | None = None) -> bool:
    """Messaggio di salute: parte solo con problemi (il vecchio «tutto ok» a riepilogo spento è stato tolto il 05/12/2026: senza
    problemi lo dice la riga «✅ Sistema ok» del riepilogo "Oggi"). `price_until` e `behind` (data dei prezzi e fonti ferme a un giorno prima, come nella riga di salute
    del riepilogo) fanno scrivere «Prezzi fino al … · metriche fino al …» al posto del minimo di tutte le fonti. Con problemi: al primo giro dopo le 07:00 UTC (marker
    st["heartbeat"]) e, come gli avvisi sulle fonti di prima, al primo giro del giorno con una fonte di W3.2 non scaricata
    (st["source_alert"]) o con dati fermi da oltre STALE_HOURS ore (st["stale_alert"]): gli avvisi sulle fonti stanno solo qui.
    «W3.2 ETH non calcolato» si dice al primo giro in cui compare, a qualunque ora, una volta al giorno (st["eth_error_alert"]),
    come l'avviso di BTC (st["w3_error_alert"]); se è l'unico problema ed è già stato detto oggi, il controllo delle 07:00 non lo
    ripete (ricontrollo del 05/12/2026, R3 · L1). Stessa regola per gli avvisi di W3.2 o il controllo dello stop in errore
    (AVVISI_KO, STOP_KO; difetto A3), riga per riga in st["avvisi_error_alert"]. Ogni marker si scrive solo se Telegram conferma."""
    send = send or telegram.send
    today = str(now.date())
    errors, stale = errors or {}, stale or {}
    crit = {k: v for k, v in errors.items() if is_critical(k)}
    due = heartbeat_due(st, now)
    src_due = bool(crit and st.get("source_alert") != today) or bool(stale and st.get("stale_alert") != today)
    eth_ko = any(str(p).startswith(ETH_KO) for p in problems or [])
    eth_said = eth_ko and st.get("eth_error_alert") == today
    urgenti = [str(p) for p in problems or [] if str(p).startswith((AVVISI_KO, STOP_KO))]
    detti = st.get("avvisi_error_alert") or {}
    detti = list(detti.get("righe") or []) if detti.get("giorno") == today else []
    src_due = src_due or (eth_ko and not eth_said) or any(p not in detti for p in urgenti)
    allp = source_lines(errors, stale) + list(problems or [])
    if not allp:   # tutto ok: nessun messaggio
        if due:
            st["heartbeat"] = today
        return False
    elif not (due or src_due):
        return False
    elif not src_due and all(p in detti or (eth_said and str(p).startswith(ETH_KO)) for p in allp):   # 07:00, tutto già detto oggi
        st["heartbeat"] = today
        return False
    note = (f"Segnali calcolati sui dati fino al {telegram.dm(data_until)}: decisioni possibili in ritardo."
            if (crit or stale) and data_until else None)
    if not send(weekly.format_heartbeat(cur, (price_until if behind else None) or data_until, now.strftime("%d/%m %H:%M UTC"),
                                        allp, today, others, note, behind=behind if price_until else None)):
        return False
    if due:
        st["heartbeat"] = today
    if crit:
        st["source_alert"] = today
    if stale:
        st["stale_alert"] = today
    if eth_ko:
        st["eth_error_alert"] = today
    if urgenti:
        st["avvisi_error_alert"] = {"giorno": today, "righe": sorted(set(detti) | set(urgenti))}
    return True


def health(data_until: str | None, problems: list[str], now: pd.Timestamp, errors: dict | None = None,
           stale: dict | None = None, behind: list[str] | None = None) -> str:
    """Riga di salute del riepilogo "Oggi". `data_until` = data dei prezzi di W3.2 (la stessa di «Prezzi alla chiusura del …»
    nel riepilogo); `behind` = fonti ferme a un giorno prima (behind_lines), nominate a parte."""
    return telegram.health_line(data_until, source_lines(errors or {}, stale or {}) + list(problems or []),
                                weekly.next_decision(str(now.date())), behind)


BRIEF_WAIT_H = 6   # se alle 06:00 UTC i dati non arrivano ancora a ieri, il riepilogo parte comunque (con la data dei dati)


def brief_due(st: dict, now: pd.Timestamp, data_until: str | None) -> bool:
    """Riepilogo giornaliero "Oggi": una volta al giorno (UTC), al primo giro dopo le 00:00 che ha i dati fino a ieri (candela
    giornaliera chiusa), oppure dalle BRIEF_WAIT_H UTC anche senza. Dipende dallo stato (st["daily_brief"]) e non dal cron:
    il cron delle 00:30 di daily.yml non partiva mai. RADAR_DAILY_BRIEF=0 lo spegne."""
    if not brief_enabled() or st.get("daily_brief") == str(now.date()):
        return False
    yesterday = str((now - pd.Timedelta(days=1)).date())
    return bool(data_until and data_until >= yesterday) or now.hour >= BRIEF_WAIT_H


def daily_brief(report: dict, st: dict, now: pd.Timestamp, data_until: str | None, send=None,
                health: str | None = None) -> bool:
    """Invia il riepilogo "Oggi" (W3 + contesto della pre-analisi, telegram.today_brief, con la riga di salute `health`) se
    dovuto; il marker del giorno si scrive solo se Telegram conferma (si riprova al giro dopo)."""
    send = send or telegram.send
    if not brief_due(st, now, data_until):
        return False
    if send(telegram.today_brief(report, str(now.date()), health)):
        st["daily_brief"] = str(now.date())
        return True
    print("[radar] riepilogo giornaliero non confermato da Telegram: si riprova al prossimo giro")
    return False


def wallets_enabled() -> bool:
    """Sezione Wallet (scout balene, sentinella, comandi Telegram): in pausa dal 22/11/2026, RADAR_WALLETS=1 la riaccende."""
    return os.environ.get("RADAR_WALLETS", "0") == "1"


def run_stopped_alert(err: str, now: pd.Timestamp, send=None) -> bool:
    """Avviso «Radar · giro interrotto» al massimo una volta per fascia di 6 ore UTC (marcatore st["run_stopped_alert"],
    scritto solo se Telegram conferma). Nel dubbio l'avviso parte: stato assente o illeggibile (e allora non lo si riscrive),
    marcatore di un'altra fascia, salvataggio non riuscito. Il marcatore arriva al giro dopo solo se il workflow salva lo stato
    anche dopo un giro fallito (daily.yml, passo «Salva cache dati e stato»)."""
    send = send or telegram.send
    fascia = f"{now.date()}-{now.hour // 6}"
    st = _load_state()
    if st.get("run_stopped_alert") == fascia:
        print(f"[radar] giro interrotto ({err}): avviso già inviato nella fascia {fascia}")
        return False
    if not send(telegram.format_run_stopped(err)):
        return False
    if st:
        try:
            st["run_stopped_alert"] = fascia
            _save_state(st)
        except Exception as e:  # noqa: BLE001
            print(f"[radar] marcatore dell'avviso «giro interrotto» non salvato ({e!r}): l'avviso può ripetersi")
    return True


def _soft(label: str, fn, *a, **k):
    """Fonte o modulo non essenziale per W3: un errore si registra e non ferma il giro."""
    try:
        return fn(*a, **k)
    except Exception as e:  # noqa: BLE001
        print(f"[radar] {label} non disponibile: {e!r}")
        return None


def _soft_salute(righe: list, riga: str, label: str, fn):
    """Come _soft, ma un controllo che si rompe lascia `riga` nella riga di salute del riepilogo (nessun messaggio in più):
    un controllo fermo non può risultare «Sistema ok» (difetto A3, 22/12/2026)."""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        print(f"[radar] {label} non disponibile: {e!r}")
        righe.append(riga)
        return None


def diario_giro() -> int | None:
    """Comandi Telegram del diario nel giro completo. Un solo lettore alla volta (radar/journal.py, «Diario in tempo reale»):
    con la catena oraria di liqsnap.yml viva li legge il suo ciclo ogni ~90 s e qui si usa data/journal.json com'è (già
    aggiornato dal ramo); con la catena ferma li legge questo giro, come prima. Stato della catena non noto: nessuna lettura.
    Restituisce i comandi eseguiti, None se il giro non legge."""
    viva = journal.catena_viva()
    if viva is not False:
        print("[radar] registro reale: comandi Telegram letti dal ciclo di liqsnap.yml, qui il diario com'è" if viva else
              "[radar] registro reale: stato della catena non noto, comandi Telegram non letti in questo giro")
        return None
    return journal.poll()


def daily() -> None:
    try:   # registro dei trade reali: comandi Telegram (ciclo di liqsnap.yml se la catena è viva, altrimenti questo giro)
        n = diario_giro()
        if n:
            print(f"[radar] registro reale: {n} comandi Telegram eseguiti")
    except Exception as e:  # noqa: BLE001
        print(f"[radar] registro reale non letto: {e!r}")
    errors: dict = {}
    # derivati Binance/Bybit/OKX (Coinalyze) PRIMA dei dati: il funding esatto dei giorni non archiviati entra già in questo giro
    cz_summary = _soft("derivati Binance/Bybit (Coinalyze)", lambda: __import__("radar.coinalyze", fromlist=["x"]).update())
    try:
        d = update_all(errors=errors)
    except Exception as e:  # noqa: BLE001   fonte W3 senza dati né cache: niente da valutare
        _soft("avviso di giro interrotto", lambda: run_stopped_alert(type(e).__name__, _now()))
        raise
    f = build_features(d)
    now = _now()
    stale = stale_sources(d, now)
    dates = source_dates(d)
    data_until = data_until_of(dates)   # tutte le fonti: decide quando parte il riepilogo (brief_due) e va nel messaggio di salute
    problems: list[str] = []   # problemi del giro diversi dalle fonti (le fonti: errors e stale, cli.source_lines)
    # ---- W3 per primo: valutazione e alert prima di tutto il resto (fonti accessorie, v2, dashboard)
    st = _load_state()
    wcur = None
    _soft("esiti delle candele orarie", lambda: __import__("radar.intraday", fromlist=["x"]).ESITI.clear())   # solo questo giro
    try:
        wcur = arresto.evaluate(f, "BTC", journal.load(), st)   # W3.2 invariata, importi sul saldo vero (radar/arresto.py)
    except Exception as e:  # noqa: BLE001
        print(f"[radar] settimanale W3 non calcolato: {e!r}")
        problems.append(w3_ko_line(st, "BTC"))   # come ETH: dice se lo stop resta senza sorveglianza (solo testo)
        if st.get("w3_error_alert") != str(now.date()) and telegram.send(
                telegram.format_w3_error(f"{type(e).__name__}: {str(e)[:200]}", "BTC", stop_scoperto(st, "BTC"))):
            st["w3_error_alert"] = str(now.date())
    if wcur:
        try:
            sent = weekly_alerts(wcur, st, problemi=problems)
            print(f"[radar] W3 {wcur['status']} · eventi inviati: {[e['type'] for e in sent]}")
        except Exception as e:  # noqa: BLE001   un errore di BTC non ferma mai il giro di ETH
            print(f"[radar] avvisi settimanali BTC non riusciti: {e!r}")
            problems += [avvisi_ko_line("BTC"), stop_ko_line(wcur, "BTC")]
        so = _soft("controllo delle candele orarie BTC", stop_orario_line, wcur)
        if so:
            problems.append(so)
    # ---- W3.2 ETH (dal 22/11/2026, capitale separato RADAR_ETH_CAPITAL): dopo BTC e isolato, dati ETH mancanti non bloccano nulla
    eth = None
    eth_ko = eth_ko_line(st)   # prima del giro di ETH: dice se dall'ultimo stato salvato c'è uno stop di ETH da sorvegliare
    try:
        eth = asset_round("ETH", d, st, now, errors)
    except Exception as e:  # noqa: BLE001
        print(f"[radar] {ETH_KO}: {e!r}")
    ecur = (eth or {}).get("cur")
    if eth:
        problems += eth.get("problemi") or []
        so = _soft("controllo delle candele orarie ETH", stop_orario_line, ecur)
        if so:
            problems.append(so)
        stale.update(eth["stale"])
        dates.update(source_dates(eth["d"], "ETH"))
    else:
        problems.append(eth_ko)
    # promemoria di conferma dell'esecuzione (radar/conferme.py, revisione O-C2): unico avviso nuovo, 8 e 24 ore dopo l'apertura
    # di esecuzione senza /entrato, /uscito o /nonentro nel diario; notte silenziosa; contatore solo a invio confermato
    _soft("promemoria di conferma", lambda: __import__("radar.conferme", fromlist=["x"]).update(st, now, journal.load(), {"BTC": wcur, "ETH": ecur}))
    # gli avvisi di W3.2 appena inviati si salvano subito: se il giro si ferma più avanti (errore, limite di tempo) non si ripetono
    _soft("stato dopo gli avvisi di W3.2", _save_state, st)
    # avvisi informativi di mercato (radar/avvisi_mercato.py, Lezione 138): ingresso W3.2 probabile la domenica sera, stop vicino,
    # movimento forte. Solo messaggi, chiave st["avvisi_mercato"]: W3.2 non cambia; prezzi orari vecchi = nessun avviso
    _soft("avvisi di mercato", avvisi_mercato, st, wcur, f, ecur, (eth or {}).get("f"))
    _soft("stato dopo gli avvisi di mercato", _save_state, st)
    # registro "provvisori vs definitivi" della decisione domenicale e soglie d'allarme: solo registro e avviso, W3 non cambia
    from importlib import import_module as _im   # import isolato: un modulo rotto non ferma il giro
    from .data import DATA_DIR as _ddir
    provlog_out = _soft("registro provvisori/definitivi", lambda: _im(".provlog", __package__).update(f, d, wcur, _ddir))
    # registro delle previsioni esterne (Grains, Chento, Reaper) eliminato il 15/12/2026 su richiesta dell'utente
    # allarme strategia (radar/allarme.py): un solo messaggio a due livelli, «attenzione» (soglie di radar/guard.py: −15% dal
    # massimo, 2 stop di fila) e «fuori dal backtest» (limiti storici di radar/limiti.py); un avviso per evento, marcatori
    # st["guard"], st["guard_eth"] e st["limiti"] solo a invio riuscito
    salute: list[str] = [x for x in (_soft("candele del perpetuo", stop_perp_line, c) for c in (wcur, ecur)) if x]   # solo nel riepilogo
    al = _soft_salute(salute, "allarme strategia non calcolato", "allarme strategia", lambda: _im(".allarme", __package__).update({"BTC": wcur, "ETH": ecur}, st, journal.load())) or {}
    # stop generale di W3.2 (radar/arresto.py, scelta dell'utente del 02/01/2027): −35% dal massimo del conto vero, un solo messaggio
    arresto_out = _soft_salute(salute, "stop generale non calcolato", "stop generale", lambda: arresto.update(journal.load(), {"BTC": wcur, "ETH": ecur}, st))
    guard_out, guard_eth, limiti_out = al.get("guard"), al.get("guard_eth"), al.get("limiti") or None
    salute += [f"allarme strategia non calcolato ({x})" for x in al.get("errori") or []]
    # avviso VIX (condizione di mercato, non W3.2): controllo ogni 4 ore, avviso solo all'attraversamento di 30/15 con riarmo
    _soft("avviso VIX", lambda: _im(".vix", __package__).update(st, now))
    # controlli di coerenza orari (buchi nei dati, storico riscritto, decisione cambiata con i definitivi): solo avviso
    # i problemi di coerenza hanno già il loro avviso (una volta per evento): entrano nella riga di salute del riepilogo, non
    # nel messaggio di salute separato, che prima li ripeteva (stesso problema annunciato tre volte)
    coh = _soft_salute(salute, "controlli di coerenza di BTC non eseguiti", "controlli di coerenza", lambda: _im(".coherence", __package__).update(d, wcur, provlog_out, st))
    coh_problems = [x.split(" (")[0] for x in (coh or {}).get("problems", [])]
    if eth:
        coh_eth = _soft_salute(salute, "controlli di coerenza di ETH non eseguiti", "controlli di coerenza ETH", lambda: _im(".coherence", __package__).update(eth["d"], ecur, None, st, asset="ETH"))
        coh_problems += ["ETH " + x.split(" (")[0] for x in (coh_eth or {}).get("problems", [])]
    # salute: messaggio separato solo con problemi (fonti incluse); tutto ok = riga in fondo al riepilogo "Oggi"
    # data dei prezzi di W3.2 (la stessa di «Prezzi alla chiusura del …») e, a parte, le fonti ferme a un giorno prima (metrics
    # arriva alle 07–09 UTC): prima il minimo di tutte le fonti contraddiceva il messaggio. Vale per il messaggio di salute
    # separato e per la riga di salute del riepilogo
    price_until = dates.get(PRICE_SOURCE) or data_until
    behind = behind_lines(dates, price_until)
    _soft("heartbeat", heartbeat, wcur, st, now, data_until, problems, others={"ETH": ecur}, errors=errors, stale=stale,
          price_until=price_until, behind=behind)
    hl = _soft("riga di salute", health, price_until, problems + salute + coh_problems, now, errors, stale, behind)
    _save_state(st)
    # ---- v2, moduli accessori e dashboard: ognuno isolato
    _soft("liquidazioni", collect_liquidations)
    try:
        report = evaluate(f)
    except Exception as e:  # noqa: BLE001
        print(f"[radar] v2 non calcolato, dashboard non generata: {e!r}")
        st = _load_state()
        if wcur:   # il riepilogo "Oggi" non dipende da v2: parte con W3 e la pre-analisi
            from .preview import build as _pv
            from .data import DATA_DIR as _dd

            def _mb():   # import isolato: un errore del modulo non ferma il riepilogo
                from .macro import build
                return build(_dd, weekly=wcur)
            _soft("riepilogo giornaliero", daily_brief, {"weekly": wcur, "weekly_eth": ecur, "preview": _soft("pre-analisi W3", _pv, f),
                                                         "macro": _soft("chiusura multi-asset", _mb)},
                  st, _now(), data_until, health=hl)
        st["last_run"] = _now().isoformat(timespec="seconds")
        _save_state(st)
        return
    report["giro"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")   # ora del giro (UTC): il Profilo la mostra nell'ora del dispositivo
    if wcur:
        report["weekly"] = wcur          # BTC: chiave storica, invariata per compatibilità
    if ecur:
        report["weekly_eth"] = ecur      # ETH: stessa struttura (asset = "ETH")
    for k, v in (("provlog", provlog_out), ("guard", guard_out), ("guard_eth", guard_eth), ("limiti", limiti_out), ("arresto", arresto_out)):
        if v is not None:
            report[k] = v
    from importlib import import_module
    from .data import DATA_DIR

    def mod(name: str):   # import isolato: un modulo accessorio rotto non ferma il giro
        return import_module(f".{name}", __package__)
    report["levels"] = _soft("supporti e resistenze", lambda: mod("levels").compute(f))
    _soft("modulo su carta", paper.update, f)
    # mappa delle liquidazioni vicine e balene Hyperliquid (radar/liqmap.py)
    report["liqmap"] = _soft("mappa delle liquidazioni", lambda: mod("liqmap").update(report.get("levels"), DATA_DIR))
    # card "Fra 30 giorni": cono di probabilità dalla volatilità, non dalla direzione; solo lettura, nessun effetto su W3.2 (radar/cone.py)
    report["cone"] = _soft("cono a 30 giorni", lambda: mod("cone").build(f, report, DATA_DIR))
    # mappa unica dei livelli (supporti, resistenze, medie, Fibonacci, liquidazioni, zone) con probabilità di tocco dal cono:
    # contesto, non segnale; nessun effetto su W3.2 (radar/livelli.py, card "Livelli e probabilità a 30 giorni"). intraday():
    # minimo e massimo dopo l'ultima chiusura giornaliera (candele spot Binance, riserva OKX e Coinbase; mai eccezioni): un
    # livello già attraversato oggi va in "toccati" e non resta primo supporto / prima resistenza; fonte giù = mappa delle chiusure
    report["livelli"] = _soft("mappa dei livelli", lambda: mod("livelli").compute(f, report, DATA_DIR, intraday=mod("livelli").intraday(f)))
    # famiglie di livelli L1–L6 dello studio research/dwell_time per il selettore del Grafico (radar/livelli_famiglie.py), con
    # l'affidabilità storica (nessuna batte i livelli casuali). Solo informativo: nessun avviso, W3.2 non cambia. Orario riusato
    # dagli avvisi di mercato dello stesso giro (avvisi_mercato.hourly_giro); orario assente = L5/L6 senza livelli, col motivo
    report["livelli_famiglie"] = _soft("famiglie di livelli (Grafico)", lambda: mod("livelli_famiglie").build(f, now=_now()))
    # Dwell Levels (radar/dwell_levels.py, definizione di research/dwell_levels PREREG par. 4): candele 15m perp chiuse prima della
    # mezzanotte UTC, livelli fissi per il giorno, linee del Grafico con interruttore. Solo mappa (lezione 140): nessun avviso, W3.2 non cambia
    report["dwell_levels"] = _soft("Dwell Levels (Grafico)", lambda: mod("dwell_levels").giro(now, data_dir=DATA_DIR))
    # tutti i livelli di adesso, memoria di 60 giorni e livelli dell'utente compresi (radar/dwell_vivi.py, 25/12/2026)
    if isinstance(report["dwell_levels"], dict) and "livelli" in report["dwell_levels"]:
        report["dwell_levels"]["vivi"] = _soft("Dwell vivi (Grafico)", lambda: mod("dwell_vivi").giro(now))
    report["derivati"] = cz_summary
    # pre-analisi della prossima decisione W3 (chiusura della domenica) con i dati di oggi: solo lettura (radar/preview.py)
    report["preview"] = _soft("pre-analisi W3", lambda: mod("preview").build(f, report)) if wcur else None
    report["liqsources"] = _soft("liquidazioni multi-exchange", lambda: mod("liqsources").summary())
    # ultima cascata di liquidazioni (24 ore) e prossime fasce dense: solo contesto (radar/liqcascade.py, lezione 92)
    report["cascade"] = _soft("cascata di liquidazioni", lambda: mod("liqcascade").update(report, DATA_DIR))
    # scout balene Hyperliquid: una volta al giorno (≥ 20 ore dall'ultimo giro) (radar/scout.py).
    # In pausa dal 22/11/2026 (richiesta dell'utente): gira solo con RADAR_WALLETS=1 (radar/wallets.enabled)
    if wallets_enabled():
        try:   # come prima: None = scout non rifatto oggi; assente = errore (la dashboard legge l'ultimo file)
            report["scout"] = mod("scout").daily(DATA_DIR)
        except Exception as e:  # noqa: BLE001
            print(f"[radar] scout balene non disponibile: {e!r}")
    else:
        print("[radar] scout balene e wallet in pausa (RADAR_WALLETS=0)")
    # motore del book: foto, controlli, previsione 1h/4h (radar/orderbook.py)
    report["orderbook"] = _soft("book", lambda: mod("orderbook").update(DATA_DIR))
    report["news"] = _soft("notizie", fetch_news) or []
    report["calendar"] = _soft("calendario", fetch_calendar) or []
    report["banks"] = _soft("banche centrali", fetch_central_banks) or []   # prossime riunioni Fed (FOMC) e BCE
    # esito per fonte dell'ultimo giro delle notizie (riga "Fonti" della pagina Notizie)
    report["news_fonti"] = _soft("stato delle fonti delle notizie", lambda: _im(".news", __package__).status())
    # eventi e notizie sulle azioni seguite (radar/eventi_azioni.py, richiesta dell'utente del 21/12/2026): wallet seguiti, mercati
    # TradFi di Hyperliquid e lista fissa; ingressi/uscite dagli indici, trimestrali, lockup, notizie 72 h. Cache data/eventi_azioni.json,
    # al massimo 60 s di rete; fonte giù = ultimo dato buono e stato in "fonti" (mai su Telegram). Solo informativo, W3.2 non cambia
    report["eventi_azioni"] = _soft("eventi e notizie sulle azioni", lambda: mod("eventi_azioni").giro(DATA_DIR, now=_now()))
    if report.get("eventi_azioni") is None:
        report.pop("eventi_azioni", None)
    # riquadro "Contesto" (regime di mercato, Fed, CPI, VIX, FOMC): descrizione senza probabilità, nessun effetto su W3.2 (radar/context.py)
    report["context"] = _soft("contesto di mercato e politica economica", lambda: mod("context").build(DATA_DIR, banks=report.get("banks")))
    # chiusura multi-asset (S&P, Nasdaq, oro, argento, dollaro, VIX, Treasury 10 anni): solo contesto (radar/macro.py)
    _soft("funding Binance dal vivo (CoinGecko)", lambda: __import__("radar.data", fromlist=["x"]).record_live_funding("BTC"))
    # card "Funding e flussi dei futures" (radar/funding_ctx.py, E2 variante A): quanto è lontana domenica la regola di
    # distribuzione del lato aperto di BTC ed ETH, dai file di data/ appena scritti (cz_funding_8h, funding_live, cz_daily).
    # Solo contesto: nessun avviso Telegram, nessun effetto su W3.2; file mancanti o vecchi = "non disponibile" per l'asset
    report["funding_ctx"] = _soft("funding e flussi (contesto)", lambda: mod("funding_ctx").build(
        DATA_DIR, sides={"BTC": mod("onchain").side_of(wcur), "ETH": mod("onchain").side_of(ecur)},
        now=now))
    # registro dell'eccesso short (Lezioni 139 e 141): solo annotazione in data/eccesso_short.csv, nessun avviso, W3.2 non cambia
    report["eccesso_short"] = _soft("registro eccesso short", lambda: mod("eccesso_short").update(
        {"BTC": f, "ETH": (eth or {}).get("f")}, now=now.tz_localize("UTC")))
    report["uscite_carta"] = _soft("uscite sulla carta", lambda: mod("uscite_carta").build(DATA_DIR, now=now, weekly={"BTC": wcur, "ETH": ecur}))
    report["macro"] = _soft("chiusura multi-asset", lambda: mod("macro").build(DATA_DIR, weekly=report.get("weekly")))
    # scheda "Ciclo on-chain" nella posizione di BTC (radar/onchain.py): MVRV di CoinMetrics una volta al giorno (data/mvrv.csv),
    # zone dello studio research/utxo_pl; solo contesto (lezione 125), nessun avviso e nessun effetto su W3.2; rete giù = ultimo dato
    report["onchain"] = _soft("ciclo on-chain (MVRV)", lambda: mod("onchain").build(DATA_DIR, side=mod("onchain").side_of(wcur)))
    # scheda "Dollaro" nella posizione di BTC (radar/dollaro.py): DXY giornaliero da Yahoo una volta al giorno (data/dollaro.csv),
    # ripiego FRED DTWEXBGS e ultimo file; divergenza come research/dxy_divergenza. Solo contesto: nessun avviso, W3.2 non cambia
    report["dollaro"] = _soft("dollaro (DXY)", lambda: mod("dollaro").build(DATA_DIR, side=mod("dollaro").side_of(wcur)))
    # scheda "OPEX" nella posizione di BTC (radar/opex.py): scadenze delle opzioni da Deribit (ripiego OKX, poi ultimo file
    # data/opex/ultimo.json) una volta al giorno e ogni 4 ore nelle ultime 48 ore; snapshot in data/opex/snap.jsonl per verificare
    # in futuro la "calamita" del massimo dolore. Solo contesto (studio research/opex): nessun avviso, W3.2 non cambia
    report["opex"] = _soft("scadenze delle opzioni (OPEX)", lambda: mod("opex").build(DATA_DIR, side=mod("opex").side_of(wcur)))
    # "Mercato power" in Oggi e Posizioni (radar/mercato.py): sei semafori di contesto (on-chain, dollaro, OPEX, VIX, Fed, flusso e
    # funding perp) a favore/neutro/contro la posizione aperta di BTC ed ETH, registro data/mercato_power.csv. Nessun punteggio unico,
    # nessun avviso: non entra in W3.2 (decide W3.2)
    report["mercato"] = _soft("mercato power", lambda: mod("mercato").build(report, DATA_DIR))
    # mercato delle opzioni BTC ed ETH da Deribit (radar/opzioni_mercato.py, pagina Opzioni): costo, scambi 24 ore, tutte le scadenze.
    # Solo informazioni: nessun segnale, nessun avviso
    report["opzioni_mercato"] = _soft("mercato delle opzioni", lambda: mod("opzioni_mercato").giro(DATA_DIR))
    # opzioni su BTC "sulla carta" con i segnali di W3.2 (radar/opzioni.py, pagina Opzioni): catena OKX, registro
    # data/opzioni_carta.json, archivio data/opzioni/. Legge solo W3.2, non invia ordini; OKX giù = ultimo dato, giro intatto
    report["opzioni"] = _soft("opzioni su carta", lambda: mod("opzioni").giro(wcur, DATA_DIR)) if wcur else None
    # pagina Scanner, solo informativa (radar/scanner.py): TRX sulla carta con il cancello di BTC (registro data/trx_carta.json dal
    # 25/11/2026, ricalcolo a giorno nuovo) e stato settimanale di W3.2 sulle crypto dello studio w32_asset2 (data/scanner.json,
    # ricalcolo solo a settimana nuova; dati grezzi in .scanner-cache/, fuori da git). Nessun ordine né avviso, nessun effetto su
    # W3.2 di BTC ed ETH; rete giù = ultimo risultato con l'avviso
    report["trx_carta"] = _soft("TRX sulla carta", lambda: mod("scanner").trx_giro(f, DATA_DIR))
    # conto unico sulla carta (radar/conto_unico.py, research/conto_unico/REGOLE.md): W3.2 su BTC ed ETH + opzioni + un sesto a TRX, dal
    # 21/12/2026; una riga per giorno chiuso, mai riscritta. Legge i registri appena aggiornati; nessun ordine né avviso, W3.2 non cambia
    report["conto_unico"] = _soft("conto unico sulla carta", lambda: mod("conto_unico").giro(
        f, (eth or {}).get("f"), DATA_DIR, now, (report.get("opzioni") or {}).get("posizione")))
    # W3.2 + opzioni BTC (radar/conto_opzioni.py, scelta dell'utente del 23/12/2026): la strategia su cui opera, conto suo da 60.000 $ letto
    # in %. Prende il posto del conto unico in Posizioni; quello continua solo come registro (data/conto_unico.json, letto da fiducia)
    report["conto_opzioni"] = _soft("W3.2 + opzioni BTC", lambda: mod("conto_opzioni").giro(
        f, (eth or {}).get("f"), DATA_DIR, now, (report.get("opzioni") or {}).get("posizione")))
    report["scanner"] = (_soft("scanner settimanale", lambda: mod("scanner").giro(f, DATA_DIR))
                         or _soft("scanner (ultimo salvato)", lambda: mod("scanner").ultimo(DATA_DIR)))
    # flussi e deflussi spot delle monete dello Scanner (radar/flussi.py, richiesta dell'utente del 22/12/2026): una lettura al giorno,
    # solo contesto (lezione 157), nessun effetto su W3.2 né avvisi
    report["flussi"] = _soft("flussi spot delle crypto", lambda: mod("flussi").giro(report.get("scanner"), DATA_DIR))
    # registro "scommesse" sulla carta (radar/scommesse.py, research/w32_asset2/REGISTRO-SCOMMESSE.md): ingressi nuovi dello
    # scanner nel verso di BTC dal 29/11/2026, 100 $ fissi; aperte rivalutate una volta al giorno. Nessun ordine né avviso
    report["scommesse"] = _soft("scommesse sulla carta", lambda: mod("scommesse").giro(report.get("scanner"), DATA_DIR))
    # registro V3 sulla carta (radar/emergenti_carta.py, research/emergenti/PREREG-AVANTI-V3.md): solo short di W3.2 sulle monete
    # 101–200 della lista d'inizio anno, dal 30/11/2026, budget di carta 10.000 $, ricalcolo a settimana nuova. Nessun ordine né avviso
    report["emergenti_carta"] = _soft("emergenti sulla carta (V3)", lambda: mod("emergenti_carta").giro(f, DATA_DIR))
    # auto-apprendimento controllato (radar/apprendimento.py): registro unico in avanti, revisione settimanale dei candidati
    # preregistrati, deriva dai limiti del backtest. Solo dati: nessun avviso, nessuna proposta applicata, W3.2 non cambia
    report["apprendimento"] = _soft("apprendimento", lambda: mod("apprendimento").giro(report, DATA_DIR, now))
    # registro di fiducia (radar/fiducia.py, research/fiducia/REGOLE.md): quanto è probabile che il vantaggio di ogni strategia sia vero.
    # Solo dati, una riga per settimana: nessun ordine, nessun avviso, W3.2 non cambia
    report["fiducia"] = _soft("registro di fiducia", lambda: mod("fiducia").giro(report, DATA_DIR, now))
    # palestra giornaliera sulla carta (radar/palestra.py, research/palestra): dieci regole con TP ≤ 15% e SL ≤ 10% che imparano ogni
    # giorno; operano solo le titolari, in un conto di carta a parte. Nessun ordine, nessun avviso, W3.2 non cambia
    report["palestra"] = _soft("palestra giornaliera", lambda: mod("palestra").giro(report, DATA_DIR, now))
    # Infraday sulla carta (radar/infraday.py, 25/12/2026): Dwell da livello a livello su BTC, conto di carta 60.000 $; gli avvisi partono dalla
    # sentinella. Nessun ordine, W3.2 non cambia
    report["infraday"] = _soft("Infraday", lambda: mod("infraday").giro(DATA_DIR, now))
    # rottura dei livelli Dwell (radar/rottura.py, 01/01/2027, richiesta dell'utente: «mettila online, proviamo»): in prova, conto di carta a parte, nessun avviso né ordine
    report["rottura"] = _soft("rottura Dwell", lambda: mod("rottura").giro(DATA_DIR, now))
    # diario delle operazioni Dwell (radar/diario_dwell.py, 01/01/2027, richiesta dell'utente): legge i due registri appena aggiornati, non scrive e non decide
    report["diario_dwell"] = _soft("diario Dwell", lambda: mod("diario_dwell").giro(DATA_DIR))
    # mappa dei livelli Dwell dalla formula «ombre x tempo» (radar/mappa_dwell.py, 01/01/2027, richiesta dell'utente): solo pagina, non è un segnale e nessuna decisione la legge
    report["mappa_dwell"] = _soft("mappa dei livelli Dwell", lambda: mod("mappa_dwell").giro(DATA_DIR, now, (report.get("rottura") or report.get("infraday") or {}).get("prezzo")))
    # registro silenzioso dell'open interest ai tocchi forti Dwell (radar/dwell_oi.py, 27/12/2026): un giorno intero per volta, solo dati, niente pagina né avvisi
    _soft("registro open interest dei tocchi Dwell", lambda: mod("dwell_oi").giro(DATA_DIR, now))
    # prossimi setup Dwell con ordini, stop e obiettivo, per chi opera a mano (radar/setup_dwell.py): solo pagina, nessun ordine
    report["setup_dwell"] = _soft("setup Dwell", lambda: mod("setup_dwell").giro(now))
    # guerre, rischio geopolitico e VIX accanto ai setup (radar/geopolitica.py, 29/12/2026): solo un avviso, nessuna decisione li legge
    if report["setup_dwell"]: report["setup_dwell"]["pesano"] = _soft("notizie che pesano", lambda: mod("geopolitica").pesano(report.get("news"), report.get("macro"), DATA_DIR, int(time.time() * 1000)))
    for k in ("levels", "liqmap", "orderbook", "preview", "cone", "livelli", "livelli_famiglie", "opzioni", "opzioni_mercato", "trx_carta", "conto_unico", "conto_opzioni", "scanner", "scommesse", "emergenti_carta", "apprendimento", "fiducia", "setup_dwell", "infraday", "rottura", "diario_dwell", "mappa_dwell", "palestra", "mercato", "opex", "onchain", "dollaro"):
        if report.get(k) is None:
            report.pop(k, None)
    # v2: solo stato e storico per la dashboard (messaggi Telegram di v2 eliminati il 25/11/2026; il calcolo degli eventi, mai
    # inviati, tolto il 05/12/2026)
    save_state(report)
    st = _load_state()
    # avviso Telegram settimanale dello scanner (radar/scanner_telegram.py, richiesta dell'utente del 09/12/2026): solo
    # informativo, al risultato definitivo (provvisorio oltre 2 giorni), notte 23–07 in attesa, st["scanner_telegram"] a invio confermato
    if report.get("scanner"):
        _soft("avviso Telegram dello scanner", lambda: mod("scanner_telegram").update(st, report["scanner"], _now()))
        _soft("stato dopo l'avviso dello scanner", _save_state, st)
    # avviso «la sera prima» sugli eventi delle azioni seguite (radar/eventi_azioni.avviso_sera): 20:00–20:59 di Roma, al massimo
    # un messaggio al giorno (st["eventi_azioni"]["sera"] a invio confermato), interruttore RADAR_EVENTI_AVVISI
    if report.get("eventi_azioni"):
        _soft("avviso Telegram degli eventi sulle azioni", lambda: mod("eventi_azioni").avviso_sera(report, _now(), st))
        # promemoria degli sblocchi pesanti di ANT, 5 e 2 giorni di borsa prima (richiesta dell'utente del 29/12/2026)
        _soft("promemoria Telegram degli sblocchi", lambda: mod("eventi_azioni").avviso_sblocchi(report, _now(), st))
        _soft("stato dopo l'avviso degli eventi sulle azioni", _save_state, st)
    # riepilogo giornaliero "Oggi" (W3 + contesto + riga di salute), interruttore RADAR_DAILY_BRIEF
    _soft("riepilogo giornaliero", daily_brief, report, st, _now(), data_until, health=hl)
    # nome visualizzato del bot «RadarSignal» (rebrand del 21/12/2026): al massimo una volta al giorno, mai messaggi in chat
    _soft("nome del bot Telegram", telegram.allinea_nome_bot, st)
    # fine del giro pesante: lo legge il controllo del workflow (daily.yml) per saltare un secondo giro entro 25 minuti
    st["last_run"] = _now().isoformat(timespec="seconds")
    _save_state(st)
    _soft("registro reale (collegamento al segnale)", journal.link, report)   # prezzi e orari di v2 e W3
    _soft("laboratorio", lab.build, report)
    out = render(report)
    print(f"[radar] {report['date']} score {report['score']:+.2f} · dashboard: {out}")


def backtest() -> None:
    f = build_features(load_all())
    p = Params()
    for mk in ("futures", "spot"):
        t = run(f, p, mk, BACKTEST_START)
        print(f"\n== {mk}\n{summary(t)}")
        print(t.drop(columns=[c for c in ("pending_entries", "next_tps", "mtm") if c in t]).to_string())


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if cmd == "daily":
        daily()
    elif cmd == "backtest":
        backtest()
    elif cmd == "test":
        import unittest
        r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover("tests"))
        sys.exit(0 if r.wasSuccessful() else 1)
    elif cmd == "test-telegram":
        ok = telegram.send(telegram.format_test())
        sys.exit(0 if ok else 1)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
