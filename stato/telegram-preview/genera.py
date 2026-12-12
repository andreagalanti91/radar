"""Galleria dei messaggi Telegram di Radar Signal BTC, generata dal codice vero (06/12/2026).

Uso (dalla radice del repository):  python3 stato/telegram-preview/genera.py
Scrive stato/telegram-preview/index.html. Nessun invio: telegram.send e journal._api sono sostituiti da funzioni che falliscono
se chiamate, e TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID vengono tolti dall'ambiente prima di importare i moduli.
Dati d'esempio (BTC ~89.000, ETH ~3.000), nessun dato personale. I testi dei workflow sono estratti da .github/workflows/*.yml.
"""
from __future__ import annotations

import html
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "index.html"
os.environ.pop("TELEGRAM_BOT_TOKEN", None)
os.environ.pop("TELEGRAM_CHAT_ID", None)
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from radar import allarme, cli, coherence, conferme, journal, resoconto, scanner_telegram, telegram, vix, wallets, weekly  # noqa: E402


def _vietato(*a, **k):
    raise RuntimeError("invio vietato nella galleria")


telegram.send = _vietato
journal._api = _vietato


# ---------------------------------------------------------------- dati d'esempio

def ub(side, entry, price, best, trail, atr, ema, expo, cap, pnl, fund7=0.0001, flow=0.4):
    return weekly.exits_block(side, entry, price, best, trail, atr, ema, expo, cap, pnl, fund7, flow)


HIST_BTC = {"m1": {"n": 13, "win_rate": 69.2, "total_pct": 712.8, "max_dd_pct": -21.1}, "final_10k_1x": 81278, "trades": []}
HIST_ETH = {"m1": {"n": 15, "win_rate": 60.0, "total_pct": 410.0, "max_dd_pct": -27.5}, "final_10k_1x": 51040, "trades": []}


def btc(status, **kw):
    """Stato W3.2 di BTC (weekly.evaluate) d'esempio: long dal 23/11 a 86.420, prezzo 89.150."""
    c = {"asset": "BTC", "date": "2026-12-05", "week": "2026-11-29", "price": 89150.0, "regime": "long", "ema21": 84900.0,
         "flow": 0.62, "f1_ok": True, "capital": 30000.0, "atr_w": 3600.0, "status": status, "fund7": 0.00012,
         "history": dict(HIST_BTC)}
    if status in ("segnale", "aperto", "uscita"):
        c.update(side="long", signal_date="2026-11-22")
    if status == "segnale":
        c.update(date="2026-12-06", signal_date="2026-12-06", week="2026-12-06",
                 plan={"entry_est": 89150.0, "market": "spot", "expo": 1.0, "capital": 30000.0, "notional": 30000.0,
                       "qty": 0.3365, "stop": 80150.0, "stop_pct": 10.1, "loss_usd": 3090.0, "trail_dist": 9000.0,
                       "ema21": 84900.0})
    if status in ("aperto", "uscita"):
        c.update(entry="2026-11-23", entry_px=86420.0, market="spot", expo=1.0, stop0=77420.0, trail=82300.0, best=91300.0,
                 move_pct=3.16, pnl_pct=3.05, notional=30000.0, qty=0.3471, dist_now=False)
        c["uscite"] = ub("long", 86420.0, 89150.0, 91300.0, 82300.0, 3600.0, 84900.0, 1.0, 30000.0, 3.05)
    if status == "uscita":
        c.update(reason="ema", exit_date="2026-12-06", price=84200.0, pnl_pct=-2.66, move_pct=-2.57)
    c.update(kw)
    return c


def eth(status, **kw):
    """Stato W3.2 di ETH d'esempio: short dal 16/11 a 3.180, prezzo 3.010 (perp, esposizione 0,97x)."""
    c = {"asset": "ETH", "date": "2026-12-05", "week": "2026-11-29", "price": 3010.0, "regime": "short", "ema21": 3290.0,
         "flow": -0.71, "f1_ok": True, "capital": 30000.0, "atr_w": 190.0, "status": status, "fund7": -0.00004,
         "history": dict(HIST_ETH)}
    if status in ("segnale", "aperto", "uscita"):
        c.update(side="short", signal_date="2026-11-15")
    if status == "segnale":
        c.update(date="2026-12-06", signal_date="2026-12-06",
                 plan={"entry_est": 3010.0, "market": "perp", "expo": 0.97, "capital": 30000.0, "notional": 29100.0,
                       "qty": 9.668, "stop": 3485.0, "stop_pct": 15.8, "loss_usd": 4720.0, "trail_dist": 475.0,
                       "ema21": 3290.0})
    if status in ("aperto", "uscita"):
        c.update(entry="2026-11-16", entry_px=3180.0, market="perp", expo=0.97, stop0=3655.0, trail=3420.0, best=2945.0,
                 move_pct=5.35, pnl_pct=5.08, notional=29100.0, qty=9.151, dist_now=False)
        c["uscite"] = ub("short", 3180.0, 3010.0, 2945.0, 3420.0, 190.0, 3290.0, 0.97, 30000.0, 5.08)
    if status == "uscita":
        c.update(reason="trail", exit_date="2026-12-06")
    c.update(kw)
    return c


def trade(**kw):
    t = {"signal": "2026-11-22", "entry": "2026-11-23", "side": "long", "market": "spot", "expo": 1.0, "entry_px": 86420.0,
         "exit": None, "exit_px": None, "reason": "open", "move_pct": None, "pnl_pct": None}
    t.update(kw)
    return t


PV_TODAY = {"items": [
    {"key": "pf14z", "label": "", "value": "+0,62σ", "read": "terzile alto: perp in acquisto", "reliability": ""},
    {"key": "sf14z", "label": "", "value": "+0,18σ", "read": "terzile medio: spot quasi neutro", "reliability": ""},
    {"key": "funding", "label": "", "value": "0,0110%/giorno · 4,0%/anno", "read": "", "reliability": ""},
    {"key": "oi7", "label": "", "value": "OI · +3,1%", "read": "", "reliability": ""},
    {"key": "liq24h", "label": "", "value": "long 38,2 M$ · short 21,5 M$", "read": "", "reliability": ""}],
    "sr": [{"name": "R1", "lo": 91200.0, "hi": 92400.0}, {"name": "S1", "lo": 86500.0, "hi": 86500.0}],
    "analog": {"label": "pf14z alto · sf14z medio, dal 2021", "n": 64, "p7": 56.0, "p30": 61.0}}

PV_IN = {"price": 89150.0, "week_close_utc": "2026-12-06",
         "position_block": {"side": "long", "entry_date": "2026-11-23", "entry_px": 86420.0, "price": 89150.0,
                            "pnl_pct": 3.05, "pnl_usd": 915.0, "capital_usd": 30000.0, "stop": 82300.0,
                            "exit_ema21_threshold": 84900.0, "dist_rule": "Long: … non attiva."},
         "scenarios": [], "today": PV_TODAY}
PV_OUT = {"price": 89150.0, "week_close_utc": "2026-12-06", "position_block": None,
          "scenarios": [{"lo": None, "hi": 83800.0, "outcome": "short"}, {"lo": 83800.0, "hi": 93500.0, "outcome": "none"},
                        {"lo": 93500.0, "hi": None, "outcome": "long"}],
          "today": PV_TODAY}
MACRO = {"assets": [{"key": "spx", "close": 6852.4, "d1_pct": 0.4, "date": "2026-12-04"},
                    {"key": "ndx", "close": 24130.0, "d1_pct": 0.7, "date": "2026-12-04"},
                    {"key": "gold", "close": 4212.0, "d1_pct": -0.3, "date": "2026-12-04"},
                    {"key": "usd", "close": 99.2, "d1_pct": 0.1, "date": "2026-12-02"},
                    {"key": "vix", "close": 16.8, "d1_pct": -0.6, "date": "2026-12-04"}],
         "flags": ["oro e dollaro salgono insieme da 15 giorni"]}


def vixq(v, closes, live=True, day="2026-12-04"):
    d = pd.Timestamp(day)
    idx = pd.bdate_range(end=d - pd.Timedelta(days=1), periods=len(closes))
    return {"value": v, "time": d + pd.Timedelta(hours=16, minutes=35), "day": d, "live": live,
            "closes": pd.Series(list(closes), index=idx), "prev": closes[-1] if closes else None,
            "source": "Yahoo ^VIX" if live else "FRED VIXCLS"}


def capture(fn, *a, **k):
    out = []
    fn(*a, **k, send=lambda t: out.append(t) or 1)
    return out


def equity(eq, start="2026-11-01"):
    dates = [str(x.date()) for x in pd.date_range(start, periods=len(eq), freq="D")]
    return {"date": dates[-1], "history": {"eq_dates": dates, "eq1": list(eq), "trades": []}}


def yml_text(path: str, marker: str, args: list[str]) -> str:
    """Testo dell'avviso di un workflow: la stringa di printf che segue `marker`, con i %s riempiti da `args`."""
    src = (ROOT / path).read_text()
    i = src.index(marker)
    m = re.search(r"text=\$\(printf '(.*?)' ", src[i:])
    fmt = m.group(1)
    for x in args:
        fmt = fmt.replace("%s", html.escape(x), 1)
    return fmt.replace("\\n", "\n")


CMD = {"aiuto": "/aiuto", "exchange": "/exchange bybit", "entrato": "/entrato 89310 0,30 btc comm 13,4",
       "aggiungi": "/aggiungi 89380 0,0365 comm 1,6", "parziale": "/uscito 95480 0,15 btc comm 7,2",
       "uscito": "/uscito 95420 btc comm 7,1 trailing", "registro": "/registro", "err_vuoto": "/registro",
       "err_prezzo": "/entrato", "err_lato": "/entrato 89310 0,30", "err_aperto": "/uscito 95420", "err_ignoto": "/ciao",
       "nonentro": "/nonentro", "nonentro_ambiguo": "/nonentro",
       "b_entrato": "/entrato 50549 0,1 btc long breve stop 49500 comm 2", "b_entrato_senza": "/entrato 2100 0,5 eth short breve",
       "b_aggiungi": "/aggiungi 50400 0,05 breve comm 1", "b_ambiguo": "/uscito 2150 eth",
       "b_parziale": "/uscito 51000 0,05 btc breve comm 1", "b_uscito": "/uscito 51200 btc breve comm 2 target",
       "b_uscito_senza": "/uscito 2050 eth breve comm 1,5", "b_registro": "/registro breve", "b_vuoto": "/registro breve",
       "err_eccezione": None}


# ---------------------------------------------------------------- registro trade (journal.handle, senza file né rete)

def journal_replies() -> dict[str, str]:
    st = {"weekly": {"status": "segnale", "side": "long", "signal_date": "2026-12-06"}}
    j = {"exchange": "bybit", "trades": [],
         "ref": {"w2": {"signal_date": "2026-12-06", "entry": 89210.0, "entry_time": "2026-12-07 00:00:00"}}}
    r = {}
    r["aiuto"] = journal.handle("/aiuto", "2026-12-07 06:10:00", j, st)
    r["exchange"] = journal.handle("/exchange bybit", "2026-12-07 06:11:00", j, st)
    r["entrato"] = journal.handle("/entrato 89310 0,30 btc comm 13,4", "2026-12-07 06:12:00", j, st)
    r["aggiungi"] = journal.handle("/aggiungi 89380 0,0365 comm 1,6", "2026-12-07 06:40:00", j, st)
    j["trades"][0]["signal"].update(exit=95600.0, exit_time="2027-01-11 00:00:00")
    r["parziale"] = journal.handle("/uscito 95480 0,15 btc comm 7,2", "2027-01-11 07:02:00", j, st)
    r["uscito"] = journal.handle("/uscito 95420 btc comm 7,1 trailing", "2027-01-11 07:30:00", j, st)
    r["registro"] = journal.handle("/registro", "2027-01-11 08:00:00", j, st)
    e = {"exchange": "bybit", "trades": [], "ref": {}}
    r["err_prezzo"] = journal.handle("/entrato", "2026-12-07 06:12:00", e, {})
    r["err_lato"] = journal.handle("/entrato 89310 0,30", "2026-12-07 06:12:00", e, {})
    r["err_aperto"] = journal.handle("/uscito 95420", "2026-12-07 06:12:00", {"exchange": "bybit", "trades": [], "ref": {}}, {})
    r["err_ignoto"] = journal.handle("/ciao", "2026-12-07 06:12:00", e, {})
    r["err_eccezione"] = journal.errore_comando("ValueError")   # testo di journal.poll
    r["err_vuoto"] = journal.summary({"trades": []})
    att = {"conferme": {"attese": {"BTC:ingresso:2026-12-06": {"asset": "BTC", "kind": "ingresso", "signal_date": "2026-12-06"}}}}
    r["nonentro"] = journal.handle("/nonentro", "2026-12-07 08:30:00", {"trades": []}, att)
    att2 = {"conferme": {"attese": dict(att["conferme"]["attese"], **{"ETH:uscita:2026-11-15": {"asset": "ETH", "kind": "uscita"}})}}
    r["nonentro_ambiguo"] = journal.handle("/nonentro", "2026-12-07 08:30:00", {"trades": []}, att2)
    # breve termine (parola chiave «breve», 09/12/2026): stesso bot, registro separato da W3.2
    b = {"exchange": "bybit", "trades": [], "ref": {}}
    r["b_vuoto"] = journal.handle(CMD["b_vuoto"], "2026-12-09 09:00:00", b, {})
    r["b_entrato"] = journal.handle(CMD["b_entrato"], "2026-12-09 09:10:00", b, {})
    r["b_entrato_senza"] = journal.handle(CMD["b_entrato_senza"], "2026-12-09 09:20:00", b, {})
    r["b_ambiguo"] = journal.handle(CMD["b_ambiguo"], "2026-12-09 10:00:00", b, {})
    r["b_aggiungi"] = journal.handle(CMD["b_aggiungi"], "2026-12-09 10:30:00", b, {})
    r["b_parziale"] = journal.handle(CMD["b_parziale"], "2026-12-09 11:00:00", b, {})
    r["b_uscito"] = journal.handle(CMD["b_uscito"], "2026-12-09 12:00:00", b, {})
    r["b_uscito_senza"] = journal.handle(CMD["b_uscito_senza"], "2026-12-09 12:30:00", b, {})
    r["b_registro"] = journal.handle(CMD["b_registro"], "2026-12-09 13:00:00", b, {})
    return r


# ---------------------------------------------------------------- catalogo

FAM = [("w32", "Strategia W3.2"), ("allarme", "Allarme"), ("riepiloghi", "Riepiloghi"), ("contesto", "Contesto di mercato"),
       ("wallet", "Wallet"), ("registro", "Registro trade"), ("tecnici", "Tecnici")]
PRI = {"alta": ("🔴", "Alta: azione sul capitale"), "media": ("🟠", "Media: da leggere oggi"),
       "bassa": ("⚪", "Bassa: informativo")}


def catalog() -> list[dict]:
    w_open = btc("aperto")
    w_open_trade = btc("aperto", history=dict(HIST_BTC, trades=[trade()]))
    e_open = eth("aperto")
    x_win = {"signal": "2026-11-15", "entry": "2026-11-16", "side": "short", "market": "perp", "expo": 0.97,
             "entry_px": 3180.0, "exit": "2026-12-07", "exit_px": 2985.0, "reason": "trail", "move_pct": 6.13, "pnl_pct": 5.71}
    x_loss = trade(exit="2026-12-07", exit_px=84150.0, reason="ema", move_pct=-2.63, pnl_pct=-2.78)
    x_pari = trade(exit="2026-12-07", exit_px=86520.0, reason="ema", move_pct=0.12, pnl_pct=0.0)
    x_quick = trade(entry="2026-11-23", exit="2026-11-25", exit_px=81900.0, reason="stop", move_pct=-5.23, pnl_pct=-5.41)
    J = journal_replies()

    al1 = capture(allarme.update, {"BTC": equity([100, 112, 94.5])}, {}, None)
    al2 = capture(allarme.update, {"BTC": equity([100, 112, 86])}, {}, None)

    # coerenza: buco reale nelle fonti (coherence.update) + storico riscritto
    idx = pd.date_range("2026-10-06", "2026-12-05", freq="D")
    gap = idx.drop([pd.Timestamp("2026-12-02"), pd.Timestamp("2026-12-03")])
    d = {"spot": pd.DataFrame({"x": 1.0}, index=idx), "perp": pd.DataFrame({"x": 1.0}, index=gap),
         "funding": pd.DataFrame({"x": 1.0}, index=idx), "metrics": pd.DataFrame({"x": 1.0}, index=idx)}
    st_coh = {"coherence": {"trades": {"2026-11-22": ["long", "2026-11-23", None, None],
                                       "2025-03-09": ["short", "2025-03-10", "2025-04-21", "trail"]}}}
    w_coh = btc("aperto", history=dict(HIST_BTC, trades=[trade(), {"signal": "2025-03-09", "side": "short",
                                                                    "entry": "2025-03-10", "exit": "2025-04-28",
                                                                    "reason": "ema"}]))
    coh = capture(coherence.update, d, w_coh, {"last": [{"date": "2026-11-29", "changed": True, "decision_p": "tieni il long",
                                                          "decision_d": "chiudi il long"}]}, st_coh)

    probs = cli.source_lines({"perp": "HTTPError: 503 Server Error"}, {"eth_spot": "2026-12-03"})
    hb = weekly.format_heartbeat(w_open, "2026-12-05", "06/12 07:07 UTC", probs, "2026-12-06", {"ETH": e_open},
                                 "Segnali calcolati sui dati fino al 05/12: decisioni possibili in ritardo.")
    hb_eth = weekly.format_heartbeat(w_open, "2026-12-05", "06/12 03:07 UTC", [cli.ETH_KO + cli.ETH_KO_STOP], "2026-12-06",
                                     {"ETH": None})

    oggi_in = telegram.today_brief({"preview": PV_IN, "weekly": btc("aperto"), "weekly_eth": e_open, "macro": MACRO},
                                   "2026-12-06", cli.health("2026-12-05", [], pd.Timestamp("2026-12-06 00:07")))
    oggi_out = telegram.today_brief(
        {"preview": PV_OUT, "weekly": btc("nessuno"), "weekly_eth": eth("nessuno"), "macro": MACRO}, "2026-12-06",
        cli.health("2026-12-05", [], pd.Timestamp("2026-12-06 00:07"), {"perp": "HTTPError: 503 Server Error"}, {}))
    oggi_uscita = telegram.today_brief({"weekly": btc("uscita"), "weekly_eth": eth("segnale"), "macro": MACRO}, "2026-12-07",
                                       cli.health("2026-12-06", [], pd.Timestamp("2026-12-07 00:07"),
                                                  behind=["metriche fino al 05/12"]))

    rep = {"weekly": btc("aperto", date="2026-12-06"), "weekly_eth": eth("aperto", date="2026-12-06"),
           "scanner": {"settimana": "2026-12-06", "conteggi": {"long": 9, "short": 34, "flat": 50},
                       "nuovi": ["SUI", "TAO"], "uscite": ["XLM"], "provvisorio": False},
           "scommesse": {"operazioni": [{"stato": "aperta", "pnl_usd": 4.12}, {"stato": "chiusa", "pnl_usd": -2.5}]},
           "emergenti_carta": {"rendimento": 1.8, "posizioni": [{"t": "AAA"}, {"t": "BBB"}], "n_chiuse": 1},
           "trx_carta": {"capitale": 10000.0, "capitale_ora": 10120.0, "stato": {"lato": "long"}}}
    reso = resoconto.build(rep, "2026-12-07")

    # wallet (spenti): testi ancora nel codice ma non inviati
    old = {"pos": {"BTC": {"szi": 12.0, "ntl": 1069800.0, "entry": 88900.0}}, "ord": {}}
    new = {"pos": {"BTC": {"szi": 20.0, "ntl": 1783000.0, "entry": 89020.0},
                   "ETH": {"szi": -300.0, "ntl": 903000.0, "entry": 3012.0}},
           "ord": {"o1": {"coin": "BTC", "side": "sell", "ntl": 450000.0, "px": 92500.0, "tpsl": True, "type": "Take Profit",
                          "ro": True}}}
    sent_txt = "\n".join(wallets.diff("Principale", old, new))
    cand = {"address": "0x" + "ab12" * 10, "id": "ab12", "name": "Balena ab12", "slot": 3, "vs_name": "Simile 2",
            "reason": "rendimento 1 anno più alto con calo minore", "score": 74, "vs_score": 61,
            "metrics": {"ret_1y": 0.84, "dd": 0.18, "r2": 0.91, "pos": 0.71, "fund_pnl": 0.04, "value": 4.2e6,
                        "ret_30d": 0.06, "fills_day": 38, "lev": 2.1},
            "vs_metrics": {"ret_1y": 0.41, "dd": 0.29, "r2": 0.77, "pos": 0.63, "fund_pnl": 0.09, "value": 2.6e6,
                           "ret_30d": -0.02, "fills_day": 112, "lev": 3.4}}
    cand_txt = wallets.candidate_text(cand)

    run_url = "https://github.com/OWNER/radar/actions/runs/123456789"
    wf_push = yml_text(".github/workflows/daily.yml", "name: Avviso push fallito", [run_url])
    wf_test = yml_text(".github/workflows/daily.yml", "name: Avviso test falliti", [run_url])
    wf_giro = yml_text(".github/workflows/daily.yml", "name: Avviso workflow fallito",
                       ["calcolo del giro (dati, segnali, avvisi)", run_url])
    wf_liq = yml_text(".github/workflows/liqsnap.yml", "name: Avviso workflow fallito", [run_url])

    V = lambda t, label=None, time="07:12", cmd=None: {"text": t, "label": label, "time": time, "cmd": cmd}  # noqa: E731
    E = weekly.format_event
    C = []

    def add(fam, name, when, rep_, src, pri, variants, note=None):
        C.append({"fam": fam, "name": name, "when": when, "rep": rep_, "src": src, "pri": pri, "v": variants, "note": note})

    # ---- Strategia W3.2
    add("w32", "Nuovo segnale (entra lunedì all'apertura)",
        "Domenica, primo giro dopo la chiusura settimanale UTC con un segnale W3.2 (circa 2 l'anno per asset).",
        "Una volta per segnale e asset (st.weekly.notified); se Telegram non conferma si riprova al giro dopo.",
        "radar/weekly.py: format_event · w_signal (status segnale)", "alta",
        [V(E({"type": "w_signal", "w": btc("segnale")}), "BTC long", "00:09"),
         V(E({"type": "w_signal", "w": eth("segnale")}), "ETH short", "00:11")])
    add("w32", "Segnale in ritardo (posizione già aperta)",
        "Raro: i giri durante il segnale sono saltati e la posizione risulta già aperta senza annuncio.",
        "Una volta per segnale (stessa chiave del nuovo segnale).",
        "radar/weekly.py: format_event · w_signal (status aperto)", "alta",
        [V(E({"type": "w_signal", "w": w_open_trade}), None, "09:07")])
    add("w32", "Ingresso eseguito (prezzo reale)",
        "Lunedì, primo giro dopo l'apertura: il trade del modello è entrato.",
        "Una volta per trade (st.weekly.entered). Se nello stesso giro l'uscita automatica si sposta, il dato entra qui e non parte un secondo messaggio.",
        "radar/weekly.py: format_event · w_entry", "alta",
        [V(E({"type": "w_entry", "trade": trade(), "w": w_open_trade}), "normale", "01:07"),
         V(E({"type": "w_entry", "trade": x_quick, "w": btc("nessuno")}), "variante: aperto e già chiuso (giri saltati)", "09:07")])
    add("w32", "Posizione in corso al primo avvio",
        "Primo giro in cui il radar segue un asset (es. ETH dal 22/11) con una posizione già aperta.",
        "Una volta (marcatore dell'asset in state.json).", "radar/weekly.py: format_event · w_info", "media",
        [V(E({"type": "w_info", "w": e_open}), "ETH", "10:07"),
         V(E({"type": "w_info", "w": btc("aperto", trail=88000.0)}), "BTC, uscita automatica già in profitto (icona neutra)", "10:07")])
    add("w32", "Uscita automatica spostata (trailing)",
        "Quando il livello migliora di almeno lo 0,5% del prezzo (alla chiusura giornaliera).",
        "Al massimo una volta al giorno (st.weekly.trail_notified); assorbito dall'ingresso nel giorno d'ingresso.",
        "radar/weekly.py: format_event · w_trail", "media",
        [V(E({"type": "w_trail", "w": w_open, "old": 81450.0}), None, "00:08")])
    add("w32", "Possibile uscita per distribuzione",
        "Posizione aperta e regola di distribuzione attiva in settimana (funding medio 7g e flusso dei futures contrari).",
        "Una volta per settimana (st.weekly.dist_week).", "radar/weekly.py: format_event · w_dist", "media",
        [V(E({"type": "w_dist", "w": btc("aperto", fund7=0.00102, flow=-0.41, date="2026-12-03")}), None, "00:08")])
    add("w32", "Uscita decisa: chiudi lunedì all'apertura",
        "Domenica dopo la chiusura settimanale, se scatta un'uscita (media a 21 settimane o distribuzione).",
        "Una volta per uscita (chiave separata da quella eseguita).", "radar/weekly.py: format_event · w_exit_next", "alta",
        [V(E({"type": "w_exit_next", "w": btc("uscita")}), "BTC, stima in perdita", "00:09"),
         V(E({"type": "w_exit_next", "w": eth("uscita", reason="dist", pnl_pct=5.08)}), "ETH, stima in profitto", "00:10")])
    add("w32", "Uscita eseguita (profitto / perdita / pari)",
        "Dopo l'uscita del modello (lunedì all'apertura o al tocco dell'uscita automatica).",
        "Una volta per trade.", "radar/weekly.py: format_event · w_exit", "alta",
        [V(E({"type": "w_exit", "trade": x_win, "w": eth("nessuno")}), "profitto (ETH short)", "01:07"),
         V(E({"type": "w_exit", "trade": x_loss, "w": btc("nessuno")}), "perdita (BTC long)", "01:07"),
         V(E({"type": "w_exit", "trade": x_pari, "w": btc("nessuno")}), "in pari", "01:07")])
    pr_in = {"asset": "BTC", "kind": "ingresso", "signal_date": "2026-12-06", "side": "long", "t0": "2026-12-07T00:00:00",
             "rif": "2026-12-06T00:00:00"}
    pr_out = {"asset": "ETH", "kind": "uscita", "signal_date": "2026-11-15", "side": "short", "t0": "2026-12-07T00:00:00",
              "rif": "2026-12-06T00:00:00", "motivo": "ema"}
    add("w32", "Promemoria di conferma dell'esecuzione (ingresso / uscita)",
        "Dopo un messaggio d'ingresso (nuovo segnale) o d'uscita (uscita decisa, uscita per stop o trailing): se nel diario non "
        "arriva /entrato, /uscito o /nonentro, il primo 8 ore dopo l'apertura di esecuzione (lunedì 00:00 UTC; per gli stop "
        "l'ora del messaggio), il secondo e ultimo dopo 24 ore. Notte 23–07 ora italiana: parte alle 07:00. "
        "Attivo solo per l'ingresso: il promemoria d'uscita è pronto ma spento (conferme.USCITE = False) finché l'utente non lo approva.",
        "Al massimo 2 per segnale (st.conferme, contatore solo a invio confermato); nessuno se la posizione del modello è già "
        "chiusa o il segnale/l'uscita è ritirato.", "radar/conferme.py: update → format_promemoria", "media",
        [V(conferme.format_promemoria(pr_in, 1), "ingresso, primo (8 ore)", "08:07"),
         V(conferme.format_promemoria(pr_in, 2), "ingresso, ultimo (24 ore, dopo la notte)", "06:07"),
         V(conferme.format_promemoria(pr_out, 1), "uscita (ETH short) · SPENTO, da approvare", "08:07")])
    add("w32", "Stop toccato (controllo orario)",
        "Ogni giro orario: il prezzo delle candele orarie tocca il livello più protettivo fra modello e ultimo comunicato.",
        "Una volta per livello (st.weekly_intraday_keys).", "radar/weekly.py: format_intraday (chiamato da cli.weekly_alerts)",
        "alta",
        [V(weekly.format_intraday([{"level": 82300.0, "model": 82300.0, "told": 81450.0, "which": "modello", "side": "long",
                                     "asset": "BTC", "last": 82180.0, "time": "14:07 UTC"}], w_open), None, "14:07")])
    add("w32", "Segnale annullato (dati rivisti)",
        "Raro, fra domenica e lunedì: con i dati definitivi il segnale annunciato non c'è più.",
        "Una volta per segnale.", "radar/weekly.py: format_event · w_retract (signal)", "alta",
        [V(E({"type": "w_retract", "kind": "signal", "w": btc("nessuno"), "key": "2026-12-06", "side": "long",
              "why": "con i dati definitivi il flusso dei futures è sceso a −0,08σ"}), None, "06:07")])
    add("w32", "Uscita annullata (dati rivisti)",
        "Raro: l'uscita annunciata per lunedì non è più confermata dai dati definitivi.",
        "Una volta per uscita.", "radar/weekly.py: format_event · w_retract (exit)", "alta",
        [V(E({"type": "w_retract", "kind": "exit", "w": w_open, "key": "2026-12-06", "side": "long",
              "why": "la chiusura definitiva è sopra la media a 21 settimane"}), None, "06:07")])
    add("w32", "Avvisi ripristinati",
        "Lo stato degli avvisi in data/state.json manca o è illeggibile: ricostruito dalla simulazione.",
        "Una volta per ripristino.", "radar/weekly.py: format_event · w_restore", "media",
        [V(E({"type": "w_restore", "w": w_open, "last": x_loss}), None, "11:07")])

    # ---- Allarme
    add("allarme", "Allarme strategia · livello 1 «attenzione»",
        "Conto del modello −15% dal massimo dal vivo o 2 stop di fila in perdita (radar/guard.py).",
        "Una volta per evento e asset (st.guard / st.guard_eth); marcatori solo con invio confermato.",
        "radar/allarme.py: update → format_alarm", "media", [V(al1[0], "BTC", "07:07")])
    add("allarme", "Allarme strategia · livello 2 «fuori dal backtest»",
        "Calo, perdite di fila o singola operazione oltre il peggiore dello storico (radar/limiti.py), sul modello o sul diario.",
        "Una volta per evento (st.limiti); chi è già fuori non torna ad «attenzione».",
        "radar/allarme.py: update → format_alarm", "alta", [V(al2[0], "BTC", "07:07")])

    # ---- Riepiloghi
    add("riepiloghi", "Riepilogo «Oggi»",
        "Una volta al giorno: primo giro dopo le 00:00 UTC con i dati fino a ieri, o dalle 06:00 UTC comunque.",
        "st.daily_brief = giorno; spento con RADAR_DAILY_BRIEF=0.", "radar/telegram.py: today_brief (cli.daily_brief)", "bassa",
        [V(oggi_in, "in posizione, sistema ok", "00:07"),
         V(oggi_out, "fuori dal mercato, con un problema tecnico", "00:07"),
         V(oggi_uscita, "uscita e nuovo segnale (senza pre-analisi)", "00:07")])
    sc_righe = [
        {"t": "BTC", "lato": "short", "ing": "2026-11-16", "px_in": 98420.0, "ult": 89150.0, "trail": 95300.0, "mv": 9.4,
         "d_in": -0.0317, "d_stop_in": -3.2, "lev_max": 10.0},
        {"t": "SOL", "lato": "short", "ing": "2026-11-09", "px_in": 182.4, "ult": 151.3, "trail": 176.9, "mv": 17.1,
         "d_in": -0.0302, "d_stop_in": -3.0, "lev_max": 10.0},
        {"t": "LINK", "lato": "short", "ing": "2026-11-16", "px_in": 16.92, "ult": 14.85, "trail": 18.4, "mv": 12.2,
         "d_in": 0.0875, "d_stop_in": 8.7, "lev_max": 7.0},
        {"t": "TAO", "lato": "long", "ing": "2026-11-23", "px_in": 412.0, "ult": 389.5, "trail": 331.0, "mv": -5.5,
         "d_in": 0.1966, "d_stop_in": 19.7, "lev_max": 4.0},
        {"t": "DOGE", "lato": "short", "ing": "2026-10-26", "px_in": 0.1912, "ult": 0.1488, "trail": 0.1795, "mv": 22.2,
         "d_in": -0.0612, "d_stop_in": -6.1, "lev_max": 10.0}]
    sc_nov = [{"t": "SUI", "lato": "long", "evento": "ingresso", "ult": 3.412, "d0": 0.218, "d_stop_in": 21.8, "lev_max": 3.5},
              {"t": "ENA", "lato": "short", "evento": "ingresso", "ult": 0.4127, "d0": 0.312, "d_stop_in": 31.2, "lev_max": 2.5},
              {"t": "XLM", "lato": "flat", "evento": "uscita", "da": "short", "motivo": "distribuzione", "px_in": 0.3105,
               "ult": 0.2641},
              {"t": "ARB", "lato": "flat", "evento": "uscita", "da": "long", "motivo": "trailing", "uscita": "2026-12-03",
               "px_in": 0.512, "px_out": 0.468, "ult": 0.455}]

    def sc_out(righe):
        from radar.scanner_registro import esposizione
        o = {"settimana": "2026-12-06", "provvisorio": False, "righe": righe}
        o["esposizione"] = esposizione(o)
        return o
    add("riepiloghi", "Scanner · posizioni della settimana (solo informativo)",
        "Una volta a settimana, al primo giro con il risultato dello scanner definitivo (lunedì dopo la chiusura della domenica "
        "UTC; se resta provvisorio, dopo 2 giorni con la nota «provvisorio»). Notte 23–07 ora italiana: parte alle 07:00.",
        "Una volta per settimana (st.scanner_telegram.settimane, scritto solo a invio confermato: un invio fallito si riprova "
        "al giro dopo). Notifica normale.", "radar/scanner_telegram.py: update → testo (format_scanner)", "bassa",
        [V(scanner_telegram.testo(sc_out(sc_righe + sc_nov), "2026-12-07 06:07"), "con nuove posizioni e uscite", "07:07"),
         V(scanner_telegram.testo(sc_out(sc_righe), "2026-12-07 06:07"), "settimana senza novità", "07:07")])
    add("riepiloghi", "Resoconto del lunedì",
        "Lunedì 08:41 ora italiana, attività pianificata fuori dal repository (python3 -m radar.resoconto --invia).",
        "Una volta a settimana (lo decide l'attività pianificata, nessun marcatore nel codice).",
        "radar/resoconto.py: build / main", "bassa", [V(reso, None, "07:41")])

    # ---- Contesto di mercato
    add("contesto", "VIX sopra 30 · paura alta sulle borse",
        "Controllo ogni 4 ore (primo giro delle fasce 00/04/08/12/16/20 UTC): VIX > 30.",
        "Isteresi: si riarma solo dopo un ritorno sotto 25 (st.vix.armato_alto).", "radar/vix.py: format_buy", "bassa",
        [V(vix.format_buy(vixq(31.4, (24.2, 26.8, 28.9))), None, "16:41")])
    add("contesto", "VIX sotto 15 · borse tranquille",
        "Controllo ogni 4 ore: VIX < 15.", "Isteresi: si riarma dopo un ritorno sopra 17 (st.vix.armato_basso).",
        "radar/vix.py: format_sell", "bassa", [V(vix.format_sell(vixq(14.6, (15.9, 15.4, 15.2))), None, "16:41")])
    add("contesto", "VIX primo avvio (condizione attuale)",
        "Solo al primo controllo, se st.vix manca (o dopo un ripristino dello stato).", "Una volta.",
        "radar/vix.py: format_first", "bassa", [V(vix.format_first(vixq(16.8, (17.4, 17.1, 16.9))), None, "16:41")],
        note="La riga «Mercati: …» (radar/macro.py: telegram_lines) non è un messaggio a sé: sta nei dettagli del riepilogo «Oggi».")

    # ---- Registro trade
    add("registro", "Guida dei comandi (/aiuto, /start, /diario)", "Risposta a un comando dell'utente: circa ogni 2 minuti (fino a ~10 a cavallo dei giri orari) dal ciclo di liqsnap.yml; "
        "se la catena è ferma, al giro orario dopo (entro un'ora).",
        "Una risposta per comando; se non consegnata riparte (max 3 tentativi in 24 h, data/tg_state.json: tg_pending).",
        "radar/journal.py: handle → HELP", "bassa", [V(J["aiuto"], None, "07:07", cmd=CMD["aiuto"])])
    add("registro", "Ingresso registrato (/entrato)", "Risposta al comando /entrato.", "Una risposta per comando.",
        "radar/journal.py: handle (entrato)", "bassa", [V(J["entrato"], None, "07:07", cmd=CMD["entrato"])])
    add("registro", "Pezzo aggiunto (/aggiungi)", "Risposta al comando /aggiungi.", "Una risposta per comando.",
        "radar/journal.py: handle (aggiungi)", "bassa", [V(J["aggiungi"], None, "07:07", cmd=CMD["aggiungi"])])
    add("registro", "Uscita parziale (/uscito con quantità minore)", "Risposta a /uscito con quantità minore di quella aperta.",
        "Una risposta per comando.", "radar/journal.py: handle (uscito)", "bassa", [V(J["parziale"], None, "08:07", cmd=CMD["parziale"])])
    add("registro", "Uscita registrata (/uscito)", "Risposta a /uscito che chiude il trade.", "Una risposta per comando.",
        "radar/journal.py: handle (uscito)", "bassa", [V(J["uscito"], None, "08:07", cmd=CMD["uscito"])])
    add("registro", "Diario delle operazioni (/registro)", "Risposta al comando /registro.", "Una risposta per comando.",
        "radar/journal.py: summary", "bassa", [V(J["registro"], "con operazioni", "09:07", cmd=CMD["registro"]),
                                                V(J["err_vuoto"], "registro vuoto", "09:07", cmd=CMD["err_vuoto"])])
    add("registro", "Non seguo il segnale (/nonentro)", "Risposta a /nonentro [btc|eth]: chiude i promemoria di conferma.",
        "Una risposta per comando.", "radar/journal.py: handle (nonentro)", "bassa",
        [V(J["nonentro"], "asset dedotto dall'unica attesa", "08:07", cmd=CMD["nonentro"]),
         V(J["nonentro_ambiguo"], "due attese: chiede l'asset", "08:07", cmd=CMD["nonentro_ambiguo"])])
    add("registro", "Breve termine · ingresso (/entrato … breve)", "Risposta a /entrato con la parola «breve» (stop facoltativo).",
        "Una risposta per comando.", "radar/journal.py: _handle_breve (entrato)", "bassa",
        [V(J["b_entrato"], "con stop: rischio in $ e in % del capitale", "10:07", cmd=CMD["b_entrato"]),
         V(J["b_entrato_senza"], "senza stop né commissioni", "10:07", cmd=CMD["b_entrato_senza"])])
    add("registro", "Breve termine · pezzo aggiunto (/aggiungi … breve)", "Risposta a /aggiungi con «breve».",
        "Una risposta per comando.", "radar/journal.py: _handle_breve (aggiungi)", "bassa",
        [V(J["b_aggiungi"], None, "11:07", cmd=CMD["b_aggiungi"])])
    add("registro", "Breve termine · uscita (/uscito … breve)", "Risposta a /uscito con «breve»: chiude l'ultima breve aperta dell'asset.",
        "Una risposta per comando.", "radar/journal.py: _handle_breve (uscito)", "bassa",
        [V(J["b_parziale"], "uscita parziale", "12:07", cmd=CMD["b_parziale"]),
         V(J["b_uscito"], "con stop: risultato in $, % e R", "13:07", cmd=CMD["b_uscito"]),
         V(J["b_uscito_senza"], "senza stop: niente R", "13:07", cmd=CMD["b_uscito_senza"])])
    add("registro", "Breve termine · diario (/registro breve)", "Risposta a /registro breve.", "Una risposta per comando.",
        "radar/journal.py: summary_breve", "bassa",
        [V(J["b_registro"], "con operazioni e riepilogo", "14:07", cmd=CMD["b_registro"]),
         V(J["b_vuoto"], "nessuna operazione breve", "10:07", cmd=CMD["b_vuoto"])])
    add("registro", "Exchange impostato (/exchange)", "Risposta a /exchange bybit|okx.", "Una risposta per comando.",
        "radar/journal.py: handle (exchange)", "bassa", [V(J["exchange"], None, "07:07", cmd=CMD["exchange"])])
    add("registro", "Errori di comando", "Comando incompleto, ambiguo o sconosciuto.", "Una risposta per comando.",
        "radar/journal.py: handle / poll", "bassa",
        [V(J["err_prezzo"], "prezzo mancante", "07:07", cmd=CMD["err_prezzo"]), V(J["err_lato"], "nessun segnale attivo", "07:07", cmd=CMD["err_lato"]),
         V(J["err_aperto"], "nessun trade aperto", "07:07", cmd=CMD["err_aperto"]), V(J["err_ignoto"], "comando sconosciuto", "07:07", cmd=CMD["err_ignoto"]),
         V(J["err_eccezione"], "comando che va in errore", "07:07", cmd=CMD["err_eccezione"]),
         V(J["b_ambiguo"], "/uscito senza «breve» con solo una breve aperta", "11:07", cmd=CMD["b_ambiguo"])])

    # ---- Tecnici
    add("tecnici", "Problemi tecnici del giro (salute)",
        "Con problemi: al primo giro dopo le 07:00 UTC; subito al primo giro con una fonte critica ferma, dati oltre 36 ore o ETH non calcolato.",
        "Una volta al giorno per tipo (st.heartbeat, source_alert, stale_alert, eth_error_alert). Senza problemi nessun messaggio.",
        "radar/weekly.py: format_heartbeat (cli.heartbeat)", "media",
        [V(hb, "fonti e dati vecchi", "07:07"), V(hb_eth, "ETH non calcolato", "03:07")])
    add("tecnici", "Dati da verificare (coerenza)",
        "Ogni giro: buchi nelle fonti negli ultimi 60 giorni, storico W3.2 riscritto, decisione domenicale cambiata coi dati definitivi.",
        "Una volta per evento (st.coherence / coherence_eth; giorni mancanti per fonte).",
        "radar/coherence.py: update → format_alert", "media", [V(coh[0], "BTC", "09:07")])
    add("tecnici", "Giro interrotto (nessun dato W3.2)",
        "Nessuna fonte di W3.2 con dati né cache: il giro si ferma.",
        "Una volta per fascia di 6 ore UTC (st.run_stopped_alert).", "radar/telegram.py: format_run_stopped (cli.run_stopped_alert)",
        "media", [V(telegram.format_run_stopped("ConnectionError"), None, "13:07")])
    add("tecnici", "Segnale non calcolato (BTC)",
        "weekly.evaluate di BTC va in errore.", "Una volta al giorno (st.w3_error_alert).",
        "radar/telegram.py: format_w3_error (cli.daily)", "media",
        [V(telegram.format_w3_error("KeyError: 'close'", "BTC", True), "con una posizione aperta (stop non sorvegliato)", "03:07"),
         V(telegram.format_w3_error("KeyError: 'close'"), "senza posizione", "03:07")])
    add("tecnici", "Workflow · salvataggio (push) fallito",
        "daily.yml: 5 tentativi di push falliti.", "Una volta per fascia di 6 ore (cache .avvisi/push).",
        ".github/workflows/daily.yml: passo «Avviso push fallito»", "media", [V(wf_push, None, "05:12")])
    add("tecnici", "Workflow · test falliti",
        "daily.yml: python -m radar.cli test fallisce (gli avvisi partono comunque).",
        "Una volta per fascia di 6 ore (cache .avvisi/test).", ".github/workflows/daily.yml: passo «Avviso test falliti»",
        "bassa", [V(wf_test, None, "05:12")])
    add("tecnici", "Workflow · giro orario non completato (daily)",
        "daily.yml: un passo qualunque fallisce (failure()).",
        "Una volta per fascia di 6 ore e per causa (passo Python / altro passo).",
        ".github/workflows/daily.yml: passo «Avviso workflow fallito»", "media", [V(wf_giro, None, "05:12")])
    add("tecnici", "Workflow · catena oraria non completata (liqsnap)",
        "liqsnap.yml: il job orario (fotografia on-chain e orologio del radar) fallisce.",
        "Una volta per fascia di 6 ore (cache .avvisi/liqsnap).",
        ".github/workflows/liqsnap.yml: passo «Avviso workflow fallito»", "media", [V(wf_liq, None, "05:20")])
    add("tecnici", "Test di connessione",
        "Solo a mano: python -m radar.cli test-telegram.", "Nessuna (comando manuale).",
        "radar/telegram.py: format_test (cli.py, comando test-telegram)", "bassa", [V(telegram.format_test(), None, "12:00")])

    spenti = [
        {"name": "Sentinella wallet (cambi di posizione)", "src": "radar/wallets.py: diff (run)",
         "why": "Non parte: messaggio tolto il 05/12/2026; i cambi vanno solo nel log. Workflow wallets.yml senza schedule, "
                "RADAR_WALLETS=0.", "v": [V(sent_txt, "testo ancora nel codice", "—")]},
        {"name": "Nuovo candidato dello scout", "src": "radar/wallets.py: candidate_text (scout.run)",
         "why": "Non parte: invio tolto il 05/12/2026, il testo si stampa solo con --no-telegram.",
         "v": [V(cand_txt, "testo ancora nel codice", "—")]},
        {"name": "Comandi wallet (/osservati, /candidati, /sostituisci, /conferma, /scarta)", "src": "radar/wallets.py: command",
         "why": "Non raggiungibili: journal.handle non li chiama più (05/12/2026); il testo «in pausa» resta nel modulo.",
         "v": [V(wallets.PAUSED, "risposta «in pausa» (morta)", "—")]},
    ]
    return C, spenti


# ---------------------------------------------------------------- nuovi avvisi informativi (radar/avvisi_mercato.py)

def nuovi() -> list[dict]:
    """Avvisi informativi di mercato (Lezione 138, research/avvisi/RISULTATI.md): testi dalle funzioni vere del modulo con
    eventi d'esempio, nessun invio."""
    from radar import avvisi_mercato as AM
    V = lambda t, label=None, time="07:12": {"text": t, "label": label, "time": time, "cmd": None}  # noqa: E731
    fm_btc = {"tipo": "formazione_w32", "asset": "BTC", "side": "long", "price": 93850.0, "t": "2026-12-06 20:00:00",
              "stop": 84850.0, "stop_pct": 9.59, "fascia": "sopra $93.500"}
    fm_eth = {"tipo": "formazione_w32", "asset": "ETH", "side": "short", "price": 2840.0, "t": "2026-12-06 20:00:00",
              "stop": 3315.0, "stop_pct": 16.73, "fascia": "sotto $2.905"}
    sv = {"tipo": "stop_vicino", "asset": "BTC", "side": "long", "level": 82300.0, "price": 83650.0,
          "dist": (83650.0 - 82300.0) / 83650.0, "t": "2026-12-05 14:00:00", "entry": "2026-11-23", "entry_px": 86420.0}
    sv_eth = {"tipo": "stop_vicino", "asset": "ETH", "side": "short", "level": 3420.0, "price": 3368.0,
              "dist": (3420.0 - 3368.0) / 3368.0, "t": "2026-12-05 09:00:00", "entry": "2026-11-16", "entry_px": 3180.0}
    liq = {"stale": False, "total": {"1h": {"long_usd": 48_600_000.0, "short_usd": 2_900_000.0, "n": 1840}},
           "per_exchange": {x: {"1h": {"n": 300}} for x in ("okx", "gate", "deribit", "kraken", "binance", "bybit")}}
    mv = {"tipo": "movimento_forte", "asset": "BTC", "dir": -1, "ore": 1, "pct": -3.42, "sigma": 6.1, "price": 86100.0,
          "t": "2026-12-05 14:00:00"}
    mv4 = {"tipo": "movimento_forte", "asset": "ETH", "dir": 1, "ore": 4, "pct": 6.85, "sigma": 11.3, "price": 3215.0,
           "t": "2026-12-05 18:00:00"}
    notte = [dict(mv, t="2026-12-05 01:00:00", pct=-3.9, price=85400.0), dict(mv, asset="ETH", t="2026-12-05 01:00:00",
                                                                                  pct=-5.1, price=2930.0),
             dict(mv, t="2026-12-05 04:00:00", dir=1, pct=2.8, sigma=5.4, price=87810.0)]
    q = [{"t": e["t"], "riga": AM.riga_movimento(e), "motivo": "notte"} for e in notte]
    tt = dict(mv, t="2026-12-04 21:00:00", pct=-2.9, price=84200.0)
    q_tetto = [{"t": tt["t"], "riga": AM.riga_movimento(tt), "motivo": "tetto"}]
    pausa = f"Pausa {AM.PAUSA_MOV_H} ore per asset e direzione (st.avvisi_mercato.movimento)"
    return [
        {"name": "Ingresso W3.2 probabile stanotte", "pri": "media",
         "when": "Domenica, primo giro orario dalle 20:00 UTC: W3.2 senza posizione e la pre-analisi (preview.outcome con l'ultima "
                 "chiusura oraria) dice che con la settimana chiusa ora scatterebbe un ingresso. Circa 0,2 al mese per asset.",
         "rep": "Una valutazione per asset e settimana (st.avvisi_mercato.formazione); se Telegram non conferma si riprova al giro dopo.",
         "src": "radar/avvisi_mercato.py: formazione → format_formazione",
         "v": [V(AM.format_formazione(fm_btc), "BTC long", "20:07"), V(AM.format_formazione(fm_eth), "ETH short", "20:07")]},
        {"name": "Stop vicino (entro il 2%)", "pri": "media",
         "when": "Ogni giro orario: chiusura oraria entro il 2% dal livello del controllo orario (lo stesso di «Stop toccato»), "
                 "non ancora toccato. Raro: circa 1 l'anno su BTC.",
         "rep": f"Pausa {AM.PAUSA_STOP_H} ore per posizione e livello (st.avvisi_mercato.stop). Notifica normale, anche di notte.",
         "src": "radar/avvisi_mercato.py: stop_vicino → format_stop_vicino",
         "v": [V(AM.format_stop_vicino(sv, btc("aperto")), "BTC long, con esito al livello", "14:07"),
               V(AM.format_stop_vicino(sv_eth, eth("aperto")), "ETH short", "09:07")]},
        {"name": "Movimento forte (oltre 5σ)", "pri": "bassa",
         "when": "Ogni giro orario: rendimento dell'ultima ora oltre 5σ o delle ultime 4 ore oltre 10σ (σ sulle 720 ore precedenti). "
                 "Circa 3 al mese per asset.",
         "rep": pausa + ". Notifica silenziosa; di notte e oltre 4 al giorno va nel riepilogo.",
         "src": "radar/avvisi_mercato.py: movimenti → format_movimento",
         "v": [V(AM.format_movimento(mv, AM.liq_riga(liq, None)), "BTC 1 ora, con liquidazioni reali", "14:07"),
               V(AM.format_movimento(mv4), "ETH 4 ore", "18:07")]},
        {"name": "Riepilogo degli avvisi informativi", "pri": "bassa",
         "when": "Primo giro dalle 07:00 ora italiana se nella notte (23:00–07:00) o oltre il tetto di 4 al giorno ci sono avvisi ⚪ in coda.",
         "rep": "Un messaggio; la coda si svuota solo se Telegram conferma (st.avvisi_mercato.coda). Notifica silenziosa.",
         "src": "radar/avvisi_mercato.py: format_riepilogo",
         "v": [V(AM.format_riepilogo(q), "notte", "07:07"), V(AM.format_riepilogo(q + q_tetto, 2), "notte e tetto, coda piena", "07:07")]},
    ]


# ---------------------------------------------------------------- HTML

def tg_html(t: str) -> str:
    """HTML di Telegram -> HTML della bolla: blockquote espandibile, niente righe vuote attorno ai blocchi."""
    t = t.replace("<blockquote expandable>", '<blockquote class="exp">')
    t = re.sub(r"\n?(<blockquote[^>]*>|<pre>)", r"\1", t)
    t = re.sub(r"(</blockquote>|</pre>)\n?", r"\1", t)
    return t


def commands(t: str) -> str:
    """Come Telegram: i comandi del bot (/aiuto) nel testo sono cliccabili; non dentro <a>, <code> e <pre>."""
    out, skip = [], 0
    for part in re.split(r"(<[^>]+>)", t):
        if part.startswith("<"):
            tag = re.match(r"</?([a-z]+)", part)
            if tag and tag.group(1) in ("a", "code", "pre"):
                skip += -1 if part.startswith("</") else 1
            out.append(part)
        else:
            out.append(part if skip else re.sub(r"(?<![^\s(«])(/[a-z][a-z_]*)", r'<span class="cmd">\1</span>', part))
    return "".join(out)


def first_line(t: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", t.split("\n")[0]))


def bubble(v: dict) -> str:
    lab = f'<div class="vlabel">{html.escape(v["label"])}</div>' if v.get("label") else ""
    n = len(v["text"])
    out = f'<div class="out"><div>{html.escape(v["cmd"])}</div></div>' if v.get("cmd") else ""
    return (f'<div class="variant">{lab}'
            f'<div class="notif"><div class="ic">R</div><div class="nt"><div class="nh"><b>CryptoRadarGalaBot</b><span>ora</span>'
            f'</div><div class="nb">{html.escape(first_line(v["text"]))}</div></div></div>'
            f'<div class="chat">{out}<div class="bubble"><div class="msg">{commands(tg_html(v["text"]))}</div>'
            f'<span class="time">{v["time"]}</span></div></div>'
            f'<div class="meta">{n} caratteri</div></div>')


def page(C, spenti) -> str:
    fams = dict(FAM)
    num = 0
    for c in C:
        num += 1
        c["n"] = num
    rows, secs, toc = [], [], []
    for key, name in FAM:
        items = [c for c in C if c["fam"] == key]
        n_sp = len(spenti) if key == "wallet" else 0
        toc.append(f'<a href="#f-{key}">{html.escape(name)} <span>{len(items)}</span></a>')
        body = []
        rows.append(f'<tr class="grp"><td colspan="6">{html.escape(name)}</td></tr>')
        for c in items:
            ic, pl = PRI[c["pri"]]
            rows.append(f'<tr><td>{c["n"]}</td><td>{html.escape(fams[c["fam"]])}</td><td><a href="#m{c["n"]:02d}">'
                        f'{html.escape(c["name"])}</a></td><td>{html.escape(c["when"])}<br><span class="mut">{html.escape(c["rep"])}'
                        f'</span></td><td><code>{html.escape(c["src"])}</code></td><td class="pri">{ic} {pl.split(":")[0]}</td></tr>')
            note = f'<p class="when"><b>Nota</b>: {html.escape(c["note"])}</p>' if c.get("note") else ""
            body.append(
                f'<article class="state" id="m{c["n"]:02d}"><h3><span class="num">{c["n"]:02d}</span>{html.escape(c["name"])}'
                f'<span class="badge p-{c["pri"]}">{ic} {pl.split(":")[0]}</span></h3>'
                f'<p class="when"><b>Quando parte</b>: {html.escape(c["when"])}</p>'
                f'<p class="when"><b>Anti-ripetizione</b>: {html.escape(c["rep"])}</p>'
                f'<p class="fn"><b>Sorgente</b>: <code>{html.escape(c["src"])}</code></p>{note}'
                f'<div class="variants">{"".join(bubble(v) for v in c["v"])}</div></article>')
        if key == "wallet":
            body.append('<p class="empty">Nessun messaggio Wallet parte oggi. Sotto, per completezza, i testi rimasti nel codice '
                        '(non contati nel totale).</p>')
            for s in spenti:
                rows.append(f'<tr class="off"><td>—</td><td>Wallet</td><td>{html.escape(s["name"])}</td>'
                            f'<td>{html.escape(s["why"])}</td><td><code>{html.escape(s["src"])}</code></td><td class="pri">spento</td></tr>')
                body.append(f'<article class="state off"><h3><span class="num">—</span>{html.escape(s["name"])}'
                            f'<span class="badge p-off">spento</span></h3><p class="when">{html.escape(s["why"])}</p>'
                            f'<p class="fn"><b>Sorgente</b>: <code>{html.escape(s["src"])}</code></p>'
                            f'<div class="variants">{"".join(bubble(v) for v in s["v"])}</div></article>')
        secs.append(f'<section class="fam" id="f-{key}"><h2>{html.escape(name)} <span class="cnt">{len(items)}'
                    f'{" + " + str(n_sp) + " spenti" if n_sp else ""}</span></h2>{"".join(body)}</section>')
    total = len(C)
    n_var = sum(len(c["v"]) for c in C)
    nv = []
    for i, c in enumerate(nuovi(), 1):
        ic, pl = PRI[c["pri"]]
        nv.append(f'<article class="state" id="n{i:02d}"><h3><span class="num">N{i}</span>{html.escape(c["name"])}'
                  f'<span class="badge p-{c["pri"]}">{ic} {pl.split(":")[0]}</span></h3>'
                  f'<p class="when"><b>Quando parte</b>: {html.escape(c["when"])}</p>'
                  f'<p class="when"><b>Anti-ripetizione</b>: {html.escape(c["rep"])}</p>'
                  f'<p class="fn"><b>Sorgente</b>: <code>{html.escape(c["src"])}</code></p>'
                  f'<div class="variants">{"".join(bubble(v) for v in c["v"])}</div></article>')
    return TEMPLATE.format(total=total, n_var=n_var, toc="".join(toc), rows="".join(rows), secs="".join(secs), nuovi="".join(nv))


TEMPLATE = """<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Messaggi Telegram · inventario 06/12/2026</title>
<style>
:root {{ --bg:#f4f5f7; --fg:#1d232b; --mut:#5d6773; --card:#ffffff; --line:#dde2e8; --acc:#2481cc;
  --chat:#cfdcbf; --bub:#ffffff; --btx:#000000; --blink:#2481cc; --btime:#8e9ba6; --qbar:#2481cc; --qbg:rgba(36,129,204,.08);
  --code:rgba(0,0,0,.06); --nbg:#ffffff; --nfg:#111; --nmut:#6b7280; --obub:#effdde;
  --hi:#c0392b; --md:#b9770e; --lo:#6b7280; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0b1016; --fg:#e6ebf0; --mut:#93a1b0; --card:#121a23;
  --line:#223040; --acc:#6ab2f2; --chat:#0e1621; --bub:#182533; --btx:#eef2f6; --blink:#6ab2f2; --btime:#6d8296;
  --qbar:#6ab2f2; --qbg:rgba(106,178,242,.12); --code:rgba(255,255,255,.08); --nbg:#2c3038; --nfg:#f2f4f7; --nmut:#a2abb6; --obub:#2b5278;
  --hi:#ff6b5e; --md:#f0b44c; --lo:#93a1b0; }} }}
:root[data-theme="dark"] {{ --bg:#0b1016; --fg:#e6ebf0; --mut:#93a1b0; --card:#121a23; --line:#223040; --acc:#6ab2f2;
  --chat:#0e1621; --bub:#182533; --btx:#eef2f6; --blink:#6ab2f2; --btime:#6d8296; --qbar:#6ab2f2; --qbg:rgba(106,178,242,.12);
  --code:rgba(255,255,255,.08); --nbg:#2c3038; --nfg:#f2f4f7; --nmut:#a2abb6; --obub:#2b5278; --hi:#ff6b5e; --md:#f0b44c; --lo:#93a1b0; }}
* {{ box-sizing:border-box; }}
html {{ -webkit-text-size-adjust:100%; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 -apple-system, "Segoe UI", Roboto, Inter, sans-serif; }}
.wrap {{ max-width:1200px; margin:0 auto; padding:20px 14px 48px; }}
header h1 {{ font-size:22px; margin:0 0 6px; }}
header p {{ margin:4px 0; color:var(--mut); }}
.bar {{ display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin:12px 0; }}
.bar button, .bar label {{ font:inherit; font-size:13px; border:1px solid var(--line); background:var(--card); color:var(--fg);
  border-radius:8px; padding:6px 10px; cursor:pointer; }}
.toc {{ display:flex; flex-wrap:wrap; gap:6px; margin:10px 0 4px; }}
.toc a {{ color:var(--fg); text-decoration:none; font-size:13px; background:var(--card); border:1px solid var(--line);
  border-radius:999px; padding:4px 10px; }}
.toc a span {{ color:var(--mut); margin-left:4px; }}
.inv {{ background:var(--card); border:1px solid var(--line); border-radius:14px; margin:16px 0; }}
.inv summary {{ cursor:pointer; padding:12px 14px; font-weight:600; }}
.tw {{ overflow-x:auto; padding:0 6px 10px; }}
table {{ border-collapse:collapse; width:100%; font-size:12.5px; min-width:760px; }}
th, td {{ text-align:left; vertical-align:top; padding:6px 8px; border-top:1px solid var(--line); }}
th {{ color:var(--mut); font-weight:600; position:sticky; top:0; background:var(--card); }}
td a {{ color:var(--acc); text-decoration:none; }}
td code {{ font-size:11.5px; word-break:break-word; }}
td.pri {{ white-space:nowrap; }}
tr.off td {{ color:var(--mut); }}
tr.grp {{ display:none; }}
.mut {{ color:var(--mut); }}
.fam h2 {{ font-size:19px; margin:30px 0 4px; padding-bottom:6px; border-bottom:2px solid var(--line); }}
.cnt {{ font-size:13px; color:var(--mut); font-weight:500; margin-left:6px; }}
.state {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:14px; margin:14px 0; min-width:0; }}
.state.off {{ opacity:.78; border-style:dashed; }}
.state h3 {{ font-size:16px; margin:0 0 6px; line-height:1.45; }}
.num {{ color:var(--acc); font-variant-numeric:tabular-nums; margin-right:8px; }}
.badge {{ display:inline-block; vertical-align:2px; margin-left:8px; font-size:11.5px; font-weight:600; line-height:1.5;
  border:1px solid var(--line); border-radius:999px; padding:0 8px; white-space:nowrap; }}
.out {{ display:flex; justify-content:flex-end; margin-bottom:6px; }}
.out div {{ background:var(--obub); color:var(--btx); border-radius:14px 14px 4px 14px; padding:6px 10px; font-size:15px;
  max-width:85%; overflow-wrap:anywhere; box-shadow:0 1px 1px rgba(0,0,0,.12); }}
.msg .cmd {{ color:var(--blink); }}
.p-alta {{ color:var(--hi); }} .p-media {{ color:var(--md); }} .p-bassa, .p-off {{ color:var(--lo); }}
.when, .fn {{ margin:2px 0; font-size:13px; color:var(--mut); }}
.fn code {{ font-size:12px; word-break:break-word; }}
.empty {{ color:var(--mut); font-size:14px; }}
.variants {{ display:flex; gap:16px; margin-top:10px; flex-wrap:wrap; align-items:flex-start; }}
.variant {{ flex:1 1 360px; max-width:420px; min-width:0; }}
.vlabel {{ font-size:12px; font-weight:600; letter-spacing:.04em; text-transform:uppercase; color:var(--mut); margin-bottom:5px; }}
.notif {{ display:flex; gap:10px; align-items:center; background:var(--nbg); color:var(--nfg); border-radius:14px;
  padding:8px 11px; margin-bottom:8px; box-shadow:0 1px 3px rgba(0,0,0,.18); }}
.notif .ic {{ flex:0 0 32px; height:32px; border-radius:50%; background:linear-gradient(135deg,#37aee2,#1e96c8); color:#fff;
  display:flex; align-items:center; justify-content:center; font-weight:700; }}
.nt {{ min-width:0; flex:1; }}
.nh {{ display:flex; justify-content:space-between; font-size:13px; gap:8px; }}
.nh span {{ color:var(--nmut); font-size:12px; }}
.nb {{ font-size:13.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.chat {{ background:var(--chat); border-radius:12px; padding:10px 8px; }}
.bubble {{ position:relative; background:var(--bub); color:var(--btx); border-radius:14px 14px 14px 4px; padding:7px 10px 18px;
  max-width:100%; font:15px/1.38 -apple-system, Roboto, "Segoe UI", Inter, sans-serif; box-shadow:0 1px 1px rgba(0,0,0,.12); }}
.msg {{ white-space:pre-wrap; overflow-wrap:anywhere; }}
.msg a {{ color:var(--blink); text-decoration:none; }}
.msg b {{ font-weight:600; }}
.msg code {{ font-family:Menlo, Consolas, monospace; font-size:.86em; background:var(--code); border-radius:4px; padding:0 3px; }}
.msg pre {{ font-family:Menlo, Consolas, monospace; font-size:.78em; background:var(--code); border-radius:6px; padding:6px 8px;
  margin:4px 0; white-space:pre; overflow-x:auto; }}
.msg blockquote {{ margin:5px 0; padding:3px 22px 3px 9px; border-left:3px solid var(--qbar); background:var(--qbg);
  border-radius:4px 6px 6px 4px; position:relative; font-size:14px; }}
.msg blockquote.exp {{ max-height:calc(3 * 1.38em + 6px); overflow:hidden; }}
.msg blockquote.exp::after {{ content:"⌄"; position:absolute; right:6px; bottom:0; color:var(--qbar); font-weight:700; }}
html.open .msg blockquote.exp {{ max-height:none; }}
html.open .msg blockquote.exp::after {{ content:"⌃"; }}
.time {{ position:absolute; right:10px; bottom:3px; font-size:11.5px; color:var(--btime); }}
.meta {{ font-size:12px; color:var(--mut); margin-top:4px; }}
#nuovi {{ border:2px dashed var(--line); border-radius:14px; padding:14px; margin-top:34px; }}
#nuovi h2 {{ border:0; margin:0 0 6px; padding:0; }}
@media (max-width:640px) {{ table {{ min-width:0; }} thead {{ display:none; }}
  tr {{ display:grid; grid-template-columns:28px 1fr auto; gap:2px 8px; padding:8px 4px; border-top:1px solid var(--line); }}
  td {{ border:0; padding:0; }} td:nth-child(1) {{ grid-column:1; grid-row:1; color:var(--mut); }}
  td:nth-child(3) {{ grid-column:2; grid-row:1; font-weight:600; }} td:nth-child(6) {{ grid-column:3; grid-row:1; }}
  td:nth-child(2) {{ display:none; }}
  tr.grp {{ display:block; padding:12px 4px 4px; }} tr.grp td {{ font-weight:700; font-size:13.5px; color:var(--fg); }} td:nth-child(4), td:nth-child(5) {{ grid-column:2 / 4; }} }}
@media (max-width:520px) {{ .wrap {{ padding:14px 10px 40px; }} .state {{ padding:12px 10px; }} .variant {{ flex-basis:100%; }} }}
</style></head>
<body><div class="wrap">
<header>
  <h1>Messaggi Telegram · inventario completo</h1>
  <p><b>{total} tipi di messaggio</b> che il sistema può inviare oggi ({n_var} anteprime con le varianti), più i testi Wallet
  rimasti nel codice ma spenti. Testi generati dalle funzioni vere del repository con dati d'esempio (BTC ~89.000, ETH ~3.000),
  stato del codice al 06/12/2026; i testi dei workflow sono estratti dai file yml. Nessun messaggio inviato.
  Generatore: <code>stato/telegram-preview/genera.py</code>.</p>
  <p class="mut">Priorità: 🔴 alta (azione sul capitale) · 🟠 media (da leggere in giornata) · ⚪ bassa (informativo).
  È una classificazione di lettura: i messaggi qui sopra partono tutti con la stessa notifica sonora; solo i nuovi avvisi
  informativi ⚪ in fondo partono silenziosi (<code>disable_notification</code>). La riga grigia sopra ogni chat è l'anteprima della notifica; le citazioni con ⌄ sono
  espandibili (chiuse su 3 righe, si aprono con un tocco).</p>
  <div class="bar">
    <button onclick="setTheme('dark')">Tema scuro</button><button onclick="setTheme('light')">Tema chiaro</button>
    <button onclick="setTheme('')">Tema del sistema</button>
    <label><input type="checkbox" id="openq" onchange="document.documentElement.classList.toggle('open', this.checked)"> Apri le citazioni</label>
  </div>
  <nav class="toc">{toc}<a href="#nuovi">Nuovi avvisi informativi <span>4</span></a></nav>
</header>
<details class="inv" open><summary>Tabella inventario</summary><div class="tw"><table>
<thead><tr><th>n°</th><th>Famiglia</th><th>Nome</th><th>Quando parte · anti-ripetizione</th><th>Sorgente</th><th>Priorità</th></tr></thead>
<tbody>{rows}</tbody></table></div></details>
{secs}
<section class="fam" id="nuovi"><h2>Nuovi avvisi informativi <span class="cnt">4 · radar/avvisi_mercato.py</span></h2>
<p class="when">Approvati il 06/12/2026 (Lezione 138, soglie in research/avvisi/RISULTATI.md). Solo messaggi: W3.2 non cambia.
Gli ⚪ partono con notifica silenziosa, di notte (23:00–07:00 ora italiana) si accodano nel riepilogo delle 07:00, al massimo 4 al
giorno; i 🟠 partono subito con notifica normale.</p>{nuovi}</section>
</div>
<script>
function setTheme(t) {{ if (t) document.documentElement.setAttribute('data-theme', t); else document.documentElement.removeAttribute('data-theme'); }}
const q = new URLSearchParams(location.search);
if (q.get('theme')) setTheme(q.get('theme'));
if (q.get('open') === '1') {{ document.documentElement.classList.add('open'); document.getElementById('openq').checked = true; }}
</script>
</body></html>
"""


if __name__ == "__main__":
    C, sp = catalog()
    OUT.write_text(page(C, sp))
    print(f"scritto {OUT} · {len(C)} tipi · {sum(len(c['v']) for c in C)} varianti · {len(sp)} spenti")
