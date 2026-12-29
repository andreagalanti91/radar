"""Controllo del 04/12/2026 · Blocco A (stato/controllo/CORREZIONI-PAGINA.md): ogni voce ha qui la prova che riproduce il difetto
trovato dai controllori (rapporti stato/controllo/C1…C4.md) sulla pagina vera (radar.dashboard.render, ?demo=1), senza rete.
Unità (punti contro %), date dei dati, ETH dal vivo o dichiarato alla chiusura, prezzo mancante, origine dei prezzi delle opzioni,
contratti interi sul capitale dell'utente, giorni di calendario, Scanner coerente con la pagina principale."""
import copy
import functools
import http.server
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from radar import dashboard
from tests.test_capitale import FINTO, REPORT, STUB

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()

MACRO = {"updated_utc": "2026-12-04T18:06:25Z", "note": "Contesto: la posizione la decide W3.2.", "flags": [],
         "regime": {"label": "misto", "detail": "Descrittivo: dollaro in salita a 20 giorni (+1,8%)."},
         "assets": [{"key": "btc", "name": "BTC", "close": 52853.16, "d1_pct": -10.32, "d5_pct": -10.98, "d20_pct": -22.63, "above_ma200": False, "date": "2026-12-02", "unita": "%"},
                    {"key": "spx", "name": "S&P 500", "close": 7401.26, "d1_pct": -0.04, "d5_pct": 2.78, "d20_pct": -2.22, "above_ma200": True, "date": "2026-12-02", "unita": "%"},
                    {"key": "usd", "name": "Dollaro (indice)", "close": 123.9881, "d1_pct": -0.09, "d5_pct": 0.37, "d20_pct": 1.76, "above_ma200": True, "date": "2026-11-27", "unita": "%"},
                    {"key": "vix", "name": "VIX", "close": 18.38, "d1_pct": -0.88, "d5_pct": -9.91, "d20_pct": 1.77, "above_ma200": False, "date": "2026-12-02", "unita": "punti"},
                    {"key": "us10y", "name": "Treasury 10 anni", "close": 5.07, "d1_pct": 0.01, "d5_pct": 0.16, "d20_pct": 0.16, "above_ma200": True, "date": "2026-12-02", "unita": "punti"}]}
PREVIEW = {"decision_utc": "2026-12-07 00:00", "week_close_utc": "2026-12-06", "price": 52853.16, "position": "short", "conditions": [],
           "scenarios": [{"lo": None, "hi": 72977.0, "outcome": "hold", "label": "resta short"}, {"lo": 72977.0, "hi": None, "outcome": "exit", "label": "uscita"}],
           "flow": {"value": -0.051, "sign_needed": None, "note": "Flusso attuale (media pf14z 30/11–02/12)."},
           "history": {"side": "short", "wins": 2, "n": 2, "trades": [
               {"entry": "2026-05-25", "px": 76987.9, "drop_from_8w_high_pct": -7.1, "move_pct": 4.8, "adverse_pct": 1.4, "reason": "trailing 2,5 ATR settimanali"},
               {"entry": "2026-11-16", "px": 65285.7, "drop_from_8w_high_pct": -25.3, "move_pct": 19.0, "adverse_pct": 0.6, "reason": "posizione aperta"}]},
           "today": {"items": [{"key": "pf14z", "label": "Flusso perp (pf14z)", "value": "−0,86σ", "read": "perp in vendita"}]}}
LUCE = {"regola": "regola", "w3": False, "stato": "neutro"}
MERCATO = {"data": "2026-12-04", "nota": "Contesto: decide W3.2.", "assets": {"BTC": {"asset": "BTC", "lato": "short", "prezzo": 52853.16, "conteggio": {"favore": 1, "neutro": 1, "contro": 0}, "items": [
    dict(LUCE, key="vix", nome="VIX", valore="18,4", etichetta="normale (15–30)", perche="Tensione in aumento (+1,8 punti in 20 g), sotto la soglia di paura", data="2026-12-02"),
    dict(LUCE, key="flusso", nome="Flusso e funding perp", w3=True, stato="favore", valore="−0,05σ", etichetta="in vendita", perche="flusso perp −0,05σ")]}}}
TOCCATO = {"prezzo": 50855.0, "tipo": "supporto", "cosa": "minimo delle ultime 5 settimane (03/12), non ancora confermato", "fonte": "prezzo", "ruolo": "sotto", "dist": -0.0378,
           "toccato": {"lato": "minimo", "estremo": 49369.0, "da": "2026-12-04 00:00", "a": "2026-12-04 18:06", "fonte": "Binance spot, candele da 5 minuti"}}
NOTA_T = ("Già toccati dopo la chiusura del 03/12 (minimo 49.369 $, massimo 53.638 $ fino alle 18:06 UTC del 04/12, Binance spot, candele da 5 minuti): "
          "supporto 50.855 $. Non sono più fra i livelli da raggiungere e non hanno una probabilità di tocco.")
NOTA_OK = "Livelli dalle candele giornaliere fino al 03/12; dopo (minimo 52.000 $, massimo 53.638 $) il prezzo non ha toccato nessun supporto."
LIVELLI = {"data": "2026-12-03", "prezzo": 52853.16, "orizzonte": 30, "i80": [44719.0, 66830.0], "i50": [49286.0, 60057.0], "zone": [],
           "livelli": [{"prezzo": 58935.0, "tipo": "resistenza", "cosa": "massimo di swing", "fonte": "prezzo", "prob": 40},
                       {"prezzo": 47000.0, "tipo": "supporto", "cosa": "minimo di swing", "fonte": "prezzo", "prob": 55}],
           "toccati": [TOCCATO], "intraday": {"stato": "ok", "candele_fino": "2026-12-03", "min": 49369.0, "max": 53637.54, "toccati": 1}, "nota_intraday": NOTA_T,
           "nota": "I livelli sono contesto.", "nota_liq": "Le liquidazioni sono stime.", "nota_prob": "Probabilità dalla volatilità.", "definizioni": "Definizioni.",
           "serie": {"t0": "2026-09-25", "n": 70, "o": [60000.0] * 70, "h": [61000.0] * 70, "l": [50855.0] * 70, "c": [59000.0] * 69 + [52853.16], "v": [1.0] * 70}}
RICOSTRUITA = ("ricostruita: prezzo d'ingresso dall'apertura del 16/11 del contratto inverso; contratti e spesa ricalcolati sul capitale "
               "di W3.2 su BTC (30.000 $, quota 5% = 1.500 $)")
STORICO = [{"n": 22, "verso": "long", "entra": "2026-08-24", "esce": "2026-11-09", "contratto": "BTC-25SEP26-78000-C", "giorni": 32, "vol_pct": 41, "w32_pct": -4.1, "opzione_pct": 2.5},
           {"n": 23, "verso": "short", "entra": "2026-11-16", "esce": "aperta", "contratto": "BTC-25DEC26-65000-P", "giorni": 39, "vol_pct": 40, "w32_pct": 5.9, "opzione_pct": 3.1}]
BANKS = [{"title": "FOMC · decisione sui tassi", "bank": "Fed", "date": "2026-12-09", "time": "20:00", "note": "tassi", "impact": "alto"}]


def rep(**mod):
    """Report di prova: quello di tests/test_capitale.py più macro, pre-analisi, semafori, livelli, opzione con prezzo dal contratto inverso."""
    r = copy.deepcopy(REPORT)
    r.update(macro=copy.deepcopy(MACRO), preview=copy.deepcopy(PREVIEW), mercato=copy.deepcopy(MERCATO), livelli=copy.deepcopy(LIVELLI), banks=BANKS, calendar=[], news=[])
    P = r["opzioni"]["posizione"]          # valori pubblicati il 04/12 alle 18:06 UTC
    P.update(prezzo_ora=15289.25, prezzo_indicativo=True, prezzo_origine="gemello", valore=8095.41, risultato=6614.47, risultato_pct=22.05, nota=RICOSTRUITA)
    r["opzioni"]["registro"][0]["nota"] = RICOSTRUITA
    r["opzioni"]["storico"] = copy.deepcopy(STORICO)
    for k, v in mod.items():
        if v is None:
            r.pop(k, None)
        else:
            r[k] = v
    return r


def _senza_prezzo_eth():
    r = rep()
    r["weekly_eth"]["price"] = None
    return r


def _opzioni(**mod):
    r = rep()
    for k, v in mod.items():
        if isinstance(v, dict) and isinstance(r["opzioni"].get(k), dict):
            r["opzioni"][k].update(v)
        else:
            r["opzioni"][k] = v
    return r


SC_COND = {"px_sma": -1, "ema20": -1, "sma_dn": True, "ema21": -1, "flow": -0.4, "f1": True, "macd": False, "eta": 3, "regime": "short", "c_long": False, "c_short": False,
           "dsma": -12.0, "fund7": 0.0001, "dist": {"long": False, "short": False}}


def sc_riga(t, rk, **kw):
    r = {"t": t, "n": t.title(), "cl": "valutabile", "rk": rk, "bg": True, "ok": True, "q": None, "lato": "short", "evento": None, "btc": "stesso", "cond": dict(SC_COND),
         "ult": 2.0, "ing": "2026-10-20", "sig": "2026-10-19", "sett": 6, "px_in": 2.4, "trail": 2.6, "mv": 16.7, "du": 30.0, "lev_max": 10.0, "d_stop_in": 25.0, "top100": True}
    r.update(kw)
    return r


def scanner(righe, **kw):
    s = {"settimana": "2026-11-29", "calcolato": "2026-11-30T00:06+00:00", "n": 142, "righe": righe, "conteggi": {"long": 0, "short": len(righe), "flat": 0, "nd": 0},
         "nuovi": [], "uscite": [], "btc": "short", "finestra_giorni": 1000, "dati": {}}
    s.update(kw)
    return s


# BTC ed ETH come lo scanner li ha visti domenica 29/11 (C3 · M2): +8,1% e stop 75.764 contro +19,0% e 70.406 della pagina principale
SC_RIGHE = [sc_riga("BTC", 1, btc=None, ult=60013.02, ing="2026-11-16", sig="2026-11-15", sett=2, px_in=65351.05, trail=75764.0, mv=8.1, du=26.2),
            sc_riga("ETH", 2, ult=1656.21, ing="2026-11-09", sig="2026-11-08", sett=3, px_in=2127.46, trail=2400.0, mv=22.1, du=44.9),
            sc_riga("JST", 80)]
# righe con i campi nuovi di radar/scanner.py (controllo C3 del 04/12): fonte del funding, uscita provvisoria, chiusura di riserva, prezzi minuscoli
def _cond(**kw):
    return dict(SC_COND, **kw)


SC_NUOVE = [sc_riga("BTC", 1, btc=None, ff="binance"),
            sc_riga("DNX", 90, ff="okx", ff_dal="2026-11-01", cond=_cond(fund7=-0.0002)),                     # funding provvisorio da OKX
            sc_riga("MIX", 91, ff="binance+okx", ff_dal="2026-11-19"),
            sc_riga("BEAMX", 92, ff=None, ff_manc=22, ffg=0, cond=_cond(fund7=None)),                         # nessun funding negli ultimi 7 giorni
            sc_riga("PART", 93, ff="binance", ffg=4),                                                         # 4 giorni validi su 7
            sc_riga("OKC", 94, fo="okx", fq="2026-03-01", ff="okx"),                                          # moneta su fonte OKX: funding definitivo
            sc_riga("UPX", 95, lato="flat", evento="uscita", motivo="distribuzione", da="short", ing=None, px_in=None, trail=None, mv=None, du=None,
                    ff="okx", ff_dal="2026-11-01", usc_provv=True, usc_dist="2026-11-30"),
            sc_riga("REO", 96, ff="okx", ff_dal="2026-11-01", usc_provv=True, usc_dist="2026-11-09"),         # riaperta dopo un'uscita provvisoria
            sc_riga("RISX", 97, ff="binance", ris="okx"),                                                     # domenica dal perp OKX
            sc_riga("SHIB", 98, ff="binance", ult=3.6e-07, px_in=4.83516e-07, trail=5.42917e-07),
            sc_riga("XSS", 99, ff="<u>ff", ff_dal="2026-11-01", ris="<u>ris")]                               # revisione · L5: valori del report mai come HTML
NOTA_SC = ("Risultato provvisorio: la domenica non è ancora nell'archivio Binance per 1 monete senza spot (chiusura 1 da OKX). "
           "Si ricalcola quando l'archivio la pubblica.")
# scadenze delle opzioni pubblicate il 04/12 alle 17:49 UTC (solo i campi che la pagina legge)
OPEX = {"max_pain": 66000.0, "put_call": 0.78, "notional": 9965744723, "call_wall": 80000.0, "put_wall": 50000.0, "dist_pct": 31.33, "exp": "2026-12-25T08:00:00+00:00",
        "kind": "trimestrale", "price": 50253.77, "ts": "2026-12-04T17:49:31+00:00", "src": "deribit", "src_name": "Deribit (API pubblica)", "share": 47.2, "days": 20.58,
        "status": "Scadenza venerdì 25/12 · tra 21 g", "side": "short", "frase": "Massimo dolore 66.000 $: sopra il prezzo", "note": "contesto, non cambia W3.2",
        "calendar": [{"exp": "2026-12-11T08:00:00+00:00", "kind": "settimanale", "notional": 1264203940, "put_call": 1.12, "max_pain": 59000.0, "call_wall": 59000.0,
                      "put_wall": 40000.0, "iv_atm": 91.4, "mov_atteso_pct": 12.3, "skew": 31.0, "fut": 50240.94},
                     {"exp": "2026-12-25T08:00:00+00:00", "kind": "trimestrale", "notional": 9965744723, "put_call": 0.78, "max_pain": 66000.0, "call_wall": 80000.0,
                      "put_wall": 50000.0, "iv_atm": 80.0, "mov_atteso_pct": 19.0, "skew": 20.0, "fut": 50300.0}]}
def mercato_opzioni():
    """radar/opzioni_mercato.py su un libro finto alle 17:49 UTC del 04/12, prezzo 50.253,77."""
    from radar import opzioni_mercato as M
    from datetime import datetime, timezone
    now = datetime(2026, 12, 4, 17, 49, tzinfo=timezone.utc)
    cs = [{"exp": datetime(2026, m, d, 8, tzinfo=timezone.utc), "strike": float(k), "type": t, "oi": 100.0, "vol": 5.0, "usd": 900.0, "iv": 80.0, "und": 50300.0}
          for m, d in ((12, 11), (12, 25)) for k in range(35000, 85000, 5000) for t in "CP"]
    return {"BTC": M.mercato(cs, 50253.77, now) | {"ts": "2026-12-04T17:49+00:00", "vecchio": False, "costo": None}}


def _zero_chiuse():
    """Storico con la sola operazione aperta (revisione · L7): nessuna percentuale di vinte da scrivere."""
    r = rep()
    H = r["weekly"]["history"]
    H["trades"] = [t for t in H["trades"] if t["reason"] == "open"]
    return r


def _riga_chiusa(segnale, contratti, risultato):
    """Operazione chiusa dell'esempio: 1.500 $ di budget spesi tutti, quindi costo per contratto = 1.500 / contratti."""
    return {"chiave": segnale + "|long", "verso": "long", "segnale": segnale, "entra": segnale, "capitale": 30000.0, "quota": 0.05, "stato": "venduta", "id": "BTC-USD_UM-260925-78000-C",
            "tipo": "call", "strike": 78000.0, "scadenza": "2026-09-25", "prezzo_in": 150000.0 / contratti, "contratti": contratti, "btc": contratti / 100, "spesa": 1500.0,
            "chiusa": segnale, "prezzo_out": 3500.0, "incasso": 1500.0 + risultato, "risultato": risultato, "risultato_pct": round(risultato / 300, 2)}


def _registro_esclusa():
    """Revisione · M3: tre chiuse nell'esempio su 30.000 $ (50 contratti +300, 6 contratti +60, 3 contratti −700 = −340) più l'aperta.
    Con 7.000 $ su BTC il budget è 350 $: 11 contratti da 30 $ (+66), 1 contratto da 250 $ (+10), nessun contratto da 500 $ (esclusa)."""
    r = rep()
    O = r["opzioni"]
    O["registro"] = [_riga_chiusa("2026-03-01", 50, 300.0), _riga_chiusa("2026-05-24", 6, 60.0), _riga_chiusa("2026-08-23", 3, -700.0)] + O["registro"]
    O["ultima"] = dict(O["registro"][2])
    return r


def _proposta():
    """Nessuna opzione aperta: proposta da comprare (38 contratti da 38,79 $) e due operazioni chiuse nel registro."""
    r = _opzioni(azione="compra", posizione=None)
    O = r["opzioni"]
    O["registro"] = [dict(O["registro"][0], stato="venduta", chiusa="2026-11-20", prezzo_in_origine="gemello", prezzo_out=5000.0, prezzo_out_origine="teorico",
                          incasso=2600.0, risultato=1119.06, risultato_pct=3.73),
                     {"chiave": "2026-08-23|long", "verso": "long", "segnale": "2026-08-23", "entra": "2026-08-24", "capitale": 30000.0, "quota": 0.05, "stato": "scaduta",
                      "id": "BTC-USD_UM-260925-78000-C", "tipo": "call", "strike": 78000.0, "scadenza": "2026-09-25", "prezzo_in": 3000.0, "contratti": 50, "btc": 0.5,
                      "spesa": 1500.0, "chiusa": "2026-09-25", "regolamento_indicativo": True, "risultato": -1500.0, "risultato_pct": -5.0}]
    O["proposta"] = {"contratto": {"id": "BTC-USD_UM-261225-52000-P", "tipo": "put", "strike": 52000.0, "scadenza": "2026-12-25", "scadenza_ora_utc": "08:00", "giorni": 21.0,
                                   "denaro": 3105.0, "lettera": 3864.0, "lettera_origine": "gemello", "vol_pct": 70},
                     "quantita": {"contratti": 38, "btc": 0.38, "controvalore": 19760, "spesa": 1474.0, "quota": 0.05, "costo_contratto": 38.79, "commissioni": 5.9,
                                  "perdita_massima": 1474.0, "perdita_massima_pct": 4.91, "pareggio": 48121, "pareggio_pct": -7.5, "differenziale_pct": 21.8},
                     "scenari": [{"btc": 41600.0, "mossa_pct": -20, "valore": 3952.0, "risultato": 2478.0, "sul_capitale_pct": 8.26}]}
    return r


def _sc_chiusa():
    """Revisione · L2: W3.2 su BTC senza posizione (lo Scanner di domenica la dà short), su ETH in uscita lunedì."""
    r = rep(scanner=scanner(copy.deepcopy(SC_RIGHE)))
    W = r["weekly"]
    for k in ("side", "signal_date", "entry", "entry_px", "market", "expo", "stop0", "trail", "best", "move_pct", "pnl_pct", "notional", "qty", "dist_now", "trail_usd", "btc", "uscite"):
        W.pop(k, None)
    W["status"] = "nessuno"
    W["history"]["trades"][-1].update(exit="2026-11-30", exit_px=60013.0, reason="trail")
    r["weekly_eth"].update(status="uscita", reason="ema", exit_date="2026-11-29")
    return r


def _sc_diversa():
    """Revisione · L2: BTC long per lo Scanner e short per W3.2; ETH senza prezzo nel report."""
    righe = copy.deepcopy(SC_RIGHE)
    righe[0]["lato"] = "long"
    r = rep(scanner=scanner(righe))
    r["weekly_eth"]["price"] = None
    return r


XSS = "<i class=xss>x</i>"


def _marcatura():
    """R1 · L9: valori del report con marcatura HTML nei punti che la pagina inseriva senza protezione."""
    r = _proposta()
    r["weekly_eth"].update(status="flat", regime=XSS)
    r["weekly"]["history"]["trades"][0]["reason"] = XSS
    r["opzioni"]["storico"][0].update(n=XSS, giorni=XSS, vol_pct=XSS)
    r["opzioni"]["proposta"]["contratto"]["vol_pct"] = XSS
    return r


def _sc_testi():
    """R2 · L4, L6, L7: BTC «con BTC», moneta non operabile con leva massima sotto 2x e stop a 47% (la liquidazione a 2x è al 50%),
    stop già oltre l'ingresso (d_stop_in negativo), ingresso di lunedì senza prezzo."""
    righe = copy.deepcopy(SC_RIGHE)
    righe[0]["btc"] = "stesso"
    righe += [sc_riga("SHIB", 30, bg=False, ok=False, lev_max=1.9, d_stop_in=47.0), sc_riga("RUNE", 31, lev_max=1.6, d_stop_in=57.5),
              sc_riga("DOGE", 32, lev_max=10.0, d_stop_in=-25.0, trail=2.1, du=5.0),
              sc_riga("PEPE", 40, evento="ingresso", ing=None, sett=None, px_in=None, trail=None, mv=None, du=None, lev_max=None, d_stop_in=None)]
    return rep(scanner=scanner(righe))


def _sc_date():
    """R1 · M1 e verifica del sito: W3.2 su BTC alla chiusura del 04/12 (entrata il 16/11: 18 giorni) con lo Scanner di domenica 29/11 (2 chiusure);
    ETH a −33,449% dal prezzo d'ingresso, con move_pct già arrotondato a 33,45 dal report."""
    r = _date_diverse()
    r["scanner"] = scanner(copy.deepcopy(SC_RIGHE))
    E = r["weekly_eth"]
    E.update(price=E["entry_px"] * (1 - .33449), move_pct=33.45)
    return r


def _sc_flat():
    """R2 · M3: W3.2 short aperta su BTC, lo Scanner di domenica la dà flat (la riga diceva «moneta di W3.2 · flat», senza spiegazione)."""
    righe = copy.deepcopy(SC_RIGHE)
    righe[0].update(lato="flat", ing=None, sig=None, sett=None, px_in=None, trail=None, mv=None, du=None, lev_max=None, d_stop_in=None)
    return rep(scanner=scanner(righe))


def _date_diverse():
    """R1 · M1: report del 03/12 (R.date, R.price) con W3.2 su BTC già alla chiusura del 04/12 (weekly.date, weekly.price), senza mappa delle liquidazioni.
    Equity giornaliera fino al 04/12: 9 volte il capitale il 03/12, 10 volte il 04/12."""
    r = rep()
    W = r["weekly"]
    W.update(date="2026-12-04", price=45500.0)
    W["uscite"].update(price=45500.0)
    W["uscite"]["calc"].update(px0=45500.0)
    W["history"].update(eq_dates=["2021-01-01", "2026-05-25", "2026-08-20", "2026-08-24", "2026-11-09", "2026-11-16", "2026-12-03", "2026-12-04"],
                        eq1=[1.0, 1.0, 1.0573, 1.0573, 1.014, 1.014, 9.0, 10.0])
    return r


VARIANTI = {"on": rep, "noeth": lambda: rep(weekly_eth=None), "nopx": _senza_prezzo_eth,
            "late": lambda: _opzioni(dati={"ritardo": True, "aggiornati": "2026-12-03", "nota": "OKX non raggiungibile: prezzi dell'ultima catena salvata (2026-12-03); registro non aggiornato in questo giro."}),
            "late0": lambda: _opzioni(dati={"ritardo": True, "aggiornati": None, "nota": "OKX non raggiungibile e nessuna catena salvata: prezzi non disponibili in questo giro."}),
            "teo": lambda: _opzioni(posizione={"prezzo_origine": "teorico"}),
            "intr": lambda: _opzioni(posizione={"prezzo_origine": "intrinseco"}),
            "nv": lambda: _opzioni(posizione={"prezzo_origine": "non verificato"}),
            "den": lambda: _opzioni(posizione={"prezzo_origine": "denaro", "prezzo_indicativo": False}),
            "ok": lambda: rep(livelli=dict(copy.deepcopy(LIVELLI), toccati=[], nota_intraday=NOTA_OK, intraday={"stato": "ok", "candele_fino": "2026-12-03", "toccati": 0})),
            "sc": lambda: rep(scanner=scanner(copy.deepcopy(SC_RIGHE))), "ox": lambda: rep(opex=copy.deepcopy(OPEX), opzioni_mercato=mercato_opzioni()),
            "zc": _zero_chiuse, "regz": _registro_esclusa, "scn": _sc_chiusa, "scl": _sc_diversa, "nobtc": lambda: rep(weekly=None), "m1": _date_diverse, "nodata": lambda: rep(weekly={k: v for k, v in rep()["weekly"].items() if k != "date"}), "sct": _sc_testi, "xss": _marcatura, "scd": _sc_date, "scf": _sc_flat, "ethflat": lambda: rep(weekly_eth=dict(rep()["weekly_eth"], status="flat")), "prop": _proposta,
            "sc2": lambda: rep(scanner=scanner(copy.deepcopy(SC_NUOVE), provvisorio=True, uscite=["UPX"], conteggi={"long": 0, "short": 6, "flat": 1, "nd": 0},
                                               dati={"ritardo": False, "nota": NOTA_SC, "attesa": ["RISXUSDT"], "riserva": {"okx": 1}, "fermi": []}))}


class Pagina(unittest.TestCase):
    """Base comune: una pagina per variante del report, un solo Chromium."""

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        cls.tmp = tempfile.TemporaryDirectory()
        with mock.patch.object(dashboard, "supabase_config", return_value=FINTO):
            for k, f in VARIANTI.items():
                dashboard.render(f(), Path(cls.tmp.name) / k / "index.html")

        class Q(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=cls.tmp.name))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        try:
            cls.p = sync_playwright().start()
            cls.b = cls.p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            cls.srv.shutdown()
            cls.srv.server_close()
            raise unittest.SkipTest(f"chromium non disponibile: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.p.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def pagina(self, var="on", vista="oggi", w=400, init="", ora=None, **ctx_kw):
        ctx = self.b.new_context(viewport={"width": w, "height": 860}, **ctx_kw)
        ctx.add_init_script(STUB)
        if init:
            ctx.add_init_script(init)
        pg = ctx.new_page()
        if ora:
            pg.clock.set_fixed_time(ora)
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/{var}/index.html?demo=1#{vista}")
        pg.wait_for_selector("#posLine .k-list", state="attached")
        self.addCleanup(ctx.close)
        return pg

    def popup(self, pg, sel):
        if sel in ("#kPreM", "#kConeM"):                                              # pre-analisi e 30 giorni: solo in Posizioni dal 22/12/2026
            pg.evaluate("location.hash = '#posizioni'")
            pg.wait_for_selector(sel, state="visible")
        elif sel.startswith("#kMpL"):
            pg.evaluate("location.hash = '#oggi'")
            pg.wait_for_selector(sel, state="visible")
        pg.click(sel)
        pg.wait_for_selector("#sheet[open]")
        return pg.inner_text("#sheetB")

    def visibile(self, pg, sel):
        """Testo di un elemento davvero a schermo: inner_text restituisce il testo anche degli elementi nascosti."""
        self.assertTrue(pg.locator(sel).first.is_visible(), sel + " non è visibile")
        return pg.locator(sel).first.inner_text()

    def a_posto(self, pg):
        sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertLessEqual(sw, cw)                                                 # nessuno scorrimento orizzontale
        self.assertEqual(self.errs, [])


class Mercati(Pagina):
    def tabella(self, pg):
        self.popup(pg, "#kPreM")
        pg.evaluate("document.querySelectorAll('#sheetB details').forEach(d => d.open = true)")
        righe = pg.evaluate("[...document.querySelectorAll('#sheetB .pvMac .mr:not(.hd)')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())")
        return {r.split(" ")[0]: r for r in righe}, pg.inner_text("#sheetB .pvMac")

    def test_a1_vix_e_treasury_in_punti(self):
        """C4 · G1: VIX −0,88 · −9,91 · +1,77 e Treasury +0,01 · +0,16 · +0,16 sono punti, non percentuali."""
        R, box = self.tabella(self.pagina())
        self.assertNotIn("%", R["VIX"])
        self.assertNotIn("%", R["Treasury"])
        for x in ("−0,88", "−9,91", "+1,77"):
            self.assertIn(x, R["VIX"])
        self.assertIn("+0,16", R["Treasury"])
        self.assertIn(" 0,0%", R["S&P"])                                              # gli altri restano percentuali
        self.assertIn("+2,8%", R["S&P"])
        self.assertRegex(box, r"VIX e Treasury 10 anni: variazioni in punti")
        self.a_posto(self.pagina(w=360))

    def test_a10_date_delle_chiusure(self):
        """C4 · M4: dollaro del 27/11 fra chiusure del 02/12, sotto il titolo "Chiusura di ieri"."""
        pg = self.pagina()
        R, box = self.tabella(pg)
        self.assertIn("27/11", R["Dollaro"])                                          # data sulla riga diversa dalla maggioranza
        self.assertNotIn("/", R["S&P"])
        self.assertNotIn("/", R["VIX"])
        self.assertNotIn("Chiusura di ieri", box)
        self.assertIn("Ultime chiusure · 02/12", box.replace("\n", " "))
        self.assertNotIn("Chiusura di ieri", T)
        self.a_posto(pg)

    def test_a17_due_indici_del_dollaro(self):
        """C4 · L1: "dollaro in salita" (indice ampio della Fed) accanto al semaforo sul DXY: i due indici vanno dichiarati."""
        _, box = self.tabella(self.pagina())
        self.assertIn("indice ampio della Fed", box)
        self.assertIn("DXY", box)

    def test_a8_vix_con_la_data(self):
        """C4 · M1: "18,4 oggi" per la chiusura di due sedute prima."""
        pg = self.pagina(ora="2026-12-04T15:00:00Z")
        txt = self.popup(pg, '#kMpL button[data-k="vix"]')
        self.assertIn("chiusura del 02/12", pg.inner_text("#sheetB .kLH"))
        barra = pg.inner_text("#sheetB .k-bar") + pg.inner_text("#sheetB .k-legend")
        self.assertNotIn("oggi", barra)
        self.assertIn("02/12", barra)
        self.assertIn("chiusura del 02/12", pg.get_attribute("#sheetB .k-bar", "aria-label"))
        self.assertIn("+1,8 punti", txt)
        pg.evaluate("closeSheet()")
        tutti = self.popup(pg, "#qMpM")
        self.assertIn("VIX 18,4 normale · chiusura del 02/12", tutti)
        self.a_posto(pg)
        # il dato del giorno resta "oggi"
        pg = self.pagina(ora="2026-12-02T22:30:00Z")
        self.popup(pg, '#kMpL button[data-k="vix"]')
        self.assertIn("oggi", pg.inner_text("#sheetB .k-bar"))
        self.assertNotIn("02/12", pg.inner_text("#sheetB .kLH"))


class Notizie(Pagina):
    def riunione(self, ora):
        pg = self.pagina(vista="notizie", ora=ora)
        pg.wait_for_selector("#banks .bk", state="attached")
        return pg.text_content("#banks .bk .cd"), pg.text_content("#agSub")

    def test_a9_giorni_di_calendario(self):
        """C4 · M2: Math.ceil su frazioni di giorno: "tra 6 g" a 5 giorni, "tra 2 g" il giorno prima, "domani" il giorno stesso."""
        self.assertEqual(self.riunione("2026-12-04T14:28:00Z")[0], "tra 5 g")         # semaforo: "tra 5 g"
        self.assertEqual(self.riunione("2026-12-08T13:00:00Z")[0], "domani")
        self.assertEqual(self.riunione("2026-12-09T09:00:00Z")[0], "oggi")
        self.assertEqual(self.riunione("2026-12-07T23:30:00Z")[0], "domani")          # in Italia è già l'8 dicembre
        # chiusura settimanale = lunedì 7 alle 00:00 UTC (revisione · L8): ore vere all'istante della chiusura, non giorni di calendario
        self.assertIn("fra 2 giorni", self.riunione("2026-12-04T14:28:00Z")[1])         # 57 ore e mezza
        self.assertIn("fra 3 giorni", self.riunione("2026-12-03T10:00:00Z")[1])         # 86 ore
        self.assertIn("fra 38 ore", self.riunione("2026-12-05T10:00:00Z")[1])
        sub = self.riunione("2026-12-05T23:20:00Z")[1]                                  # in Italia è domenica 6, 00:20: mancano più di 24 ore
        self.assertIn("fra 25 ore", sub)
        self.assertNotIn("domani", sub)
        self.assertIn("chiusura dom 6 dic", sub)
        self.assertIn("fra 14 ore", self.riunione("2026-12-06T10:00:00Z")[1])
        self.assertIn("fra 1 ora", self.riunione("2026-12-06T23:10:00Z")[1])
        self.assertIn("fra meno di un'ora", self.riunione("2026-12-06T23:45:00Z")[1])
        self.assertNotIn("Math.ceil((d - now) / 864e5)", T)


class Eth(Pagina):
    LEGGI = "(() => ({ t: posTotQ(), e: capAt(R.weekly_eth, R.weekly_eth.price), oggi: $('posLine').innerText, sum: $('kSum').innerText, eth: $('ethCard').innerText }))()"

    def test_a2_eth_alla_chiusura_dichiarato(self):
        """C1 · M1: senza prezzo dal vivo ETH è alla chiusura del 03/12 sommato a BTC dal vivo, senza dirlo."""
        pg = self.pagina()
        pg.evaluate("setLive(52083.26, 0, 'coinbase')")
        A = pg.evaluate(self.LEGGI)
        riga = pg.locator("#posLine .k-row").nth(1).inner_text()
        self.assertIn("alla chiusura del 03/12", riga)
        self.assertIn("ETH alla chiusura del 03/12", pg.inner_text("#posLine .k-stat"))  # anche sul totale
        self.assertNotIn("chiusura del", pg.locator("#posLine .k-row").nth(0).inner_text())
        self.assertIn("chiusura del 03/12", pg.get_attribute("#posLine .k-row:nth-child(2) svg.k-spark", "aria-label"))
        self.assertNotIn("prezzo di oggi", pg.get_attribute("#posLine .k-row:nth-child(2) svg.k-spark", "aria-label"))
        self.assertIn("al 03/12", A["eth"])                                           # Posizioni: il grafico porta la data
        self.assertIn("ETH al 03/12", A["sum"])
        self.a_posto(pg)

    def test_a2_eth_dal_vivo(self):
        """Prezzo dal vivo anche per ETH, stessa catena di fonti di BTC: cifra ETH e totale al prezzo dal vivo, senza la scritta."""
        pg = self.pagina()
        E = REPORT["weekly_eth"]
        A = pg.evaluate(self.LEGGI)
        pg.evaluate("setLive(52083.26, 0, 'coinbase'); setLiveE(1588.98, 0, 'coinbase')")
        pg.wait_for_function("document.getElementById('ethCard').innerText.includes('1.589')")
        B = pg.evaluate("(() => ({ t: posTotQ(), e: capAt(R.weekly_eth, 1588.98), oggi: $('posLine').innerText, sum: $('kSum').innerText, eth: $('ethCard').innerText }))()")
        atteso = 30000 * (E["pnl_pct"] / 100 + E["expo"] * (E["price"] - 1588.98) / E["entry_px"])   # C1: circa +6.184 $ (+20,6%)
        self.assertAlmostEqual(B["e"]["usd"], atteso, places=4)
        self.assertGreater(B["t"]["usd"], A["t"]["usd"] + 250)                        # il totale usa ETH dal vivo
        self.assertIn("+$6.184", B["oggi"])
        self.assertNotIn("chiusura del", B["oggi"])
        self.assertNotIn("ETH al", B["sum"])
        self.assertIn("ora", B["eth"])
        self.assertNotIn("al 03/12", B["eth"])
        self.assertIn("+25,2%", B["eth"])                                             # (1 − 1.588,98 / 2.125,33): movimento dall'ingresso
        for x in ('startLive("BTC", setLive)', 'startLive("ETH", setLiveE)', "usdt@miniTicker", "-USD/stats"):
            self.assertIn(x, T)                                                       # stessa funzione, simbolo ETH
        self.a_posto(pg)

    def test_a14_ora_solo_dal_vivo(self):
        """C1 · L4: senza rete Posizioni scriveva "$52.853 ora" per una chiusura."""
        pg = self.pagina(vista="posizioni")
        self.assertNotRegex(pg.inner_text("#wkHero .kLp"), r"\bora\b")
        self.assertIn("al 03/12", pg.inner_text("#wkHero .kLp"))
        pg.evaluate("setLive(52083.26, 0, 'coinbase')")
        pg.wait_for_function("document.getElementById('wkHero').innerText.includes('52.083')")
        self.assertRegex(pg.inner_text("#wkHero .kLp"), r"\bora\b")

    def test_a3_eth_assente_dichiarato(self):
        """C1 · M2: senza il blocco ETH il totale si dimezzava in silenzio."""
        pg = self.pagina("noeth")
        oggi = pg.inner_text("#posLine")
        self.assertIn("Ethereum", oggi)
        self.assertIn("dati non disponibili", oggi)
        self.assertIn("non compreso nel totale", oggi)
        self.assertIn("senza ETH", pg.inner_text("#kSum"))
        pg = self.pagina("noeth", vista="posizioni")
        self.assertFalse(pg.evaluate("$('ethCard').hidden"))
        self.assertIn("ETH: dati non disponibili, non compreso nel totale", pg.inner_text("#ethCard"))
        self.a_posto(pg)
        self.assertNotIn("dati non disponibili", self.pagina().inner_text("#posLine"))  # con ETH presente nessuna riga in più

    def test_a4_prezzo_assente(self):
        """C1 · rischio: con weekly_eth.price nullo Posizioni mostrava "+100,0% · +$24.390 sull'esposizione" e "varrebbe +$24.419"."""
        pg = self.pagina("nopx", vista="posizioni")
        eth = pg.inner_text("#ethCard")
        self.assertNotIn("100,0%", eth)
        self.assertNotIn("24.390", eth)
        self.assertIn("prezzo dal vivo non disponibile", eth)                        # revisione · L4: il dato della chiusura resta, dichiarato
        self.assertEqual(pg.inner_text("#ethCard .k-stat .v").strip(), "+19,6%")     # 05/12: il numero di Oggi (pnl_pct del report)
        self.assertIn("prezzo: +24,0% dall'ingresso", eth)
        pg.evaluate("window.wkDlgOpen(R.weekly_eth, 'ETH', false)")
        dlg = pg.inner_text("#wkDlg")
        self.assertNotIn("Valore di oggi", dlg)
        self.assertNotIn("NaN", dlg)
        self.assertNotIn("Infinity", dlg)
        pg.evaluate("$('wkDlg').close()")
        pg.goto(pg.url.replace("#posizioni", "#oggi"))
        txt = self.popup(pg, "#kPreM")
        eth = pg.text_content('#sheetB .kExP[data-a="ETH"]')
        self.assertNotIn("varrebbe", eth)
        self.assertIn("Uscite non disponibili: manca il prezzo", eth)
        self.assertNotIn("Infinity", pg.inner_text("#v-oggi") + txt)
        self.assertNotIn("NaN", pg.inner_text("#v-oggi") + txt)
        self.assertIn("ETH", pg.inner_text("#pvQ"))
        self.assertIn("non disponibile", pg.inner_text("#pvQ"))                       # la pre-analisi dichiara il prezzo mancante
        self.assertIsNone(pg.evaluate("qxAt(R.weekly_eth.uscite, null).usd"))
        self.assertEqual(self.errs, [])
        # appena arriva il prezzo dal vivo i numeri tornano
        pg.evaluate("setLiveE(1588.98, 0, 'coinbase')")
        pg.wait_for_function("document.getElementById('ethCard').innerText.includes('+25,2%')")


class Opzioni(Pagina):
    def test_a5_riga_in_oggi_con_dato_vecchio(self):
        """C2 · D5: con OKX fermo la riga in Oggi mostrava il risultato d'archivio come attuale."""
        self.assertIn("dato del 03/12", self.pagina("late").inner_text("#opLine"))
        pg = self.pagina("late0")
        self.assertIn("dato non aggiornato", pg.inner_text("#opLine"))
        self.assertNotIn("dato del", self.pagina().inner_text("#opLine"))
        self.a_posto(pg)

    def test_a6_storico_senza_la_riga_aperta(self):
        """C2 · D4: la riga 23 è l'operazione del registro, ferma al 24/11 su un altro contratto, e contava nei totali."""
        pg = self.pagina(vista="opzioni")
        txt = self.popup(pg, "#opRegM")
        pg.evaluate("document.querySelectorAll('#sheetB details').forEach(d => d.open = true)")
        txt = pg.inner_text("#sheetB")
        self.assertIn("1 opzione chiusa", txt)
        self.assertNotIn("BTC-25DEC26-65000-P", txt)                                  # il contratto dello studio non è quello del registro
        self.assertIn("Call $78.000", txt)
        self.assertIn("+1,3%", txt)                                                   # 23/12: sul conto intero, metà di +2,5% sulla metà BTC
        self.assertIn("non è in questo storico", txt)
        self.assertNotIn("l'ultima operazione è ancora aperta", T)
        # la tabella scorre nel suo riquadro: il popup non si sposta di lato (a 400 px era largo 742 px)
        self.assertLessEqual(pg.evaluate("document.getElementById('sheet').scrollWidth"), 400)

    def test_a7_origine_del_prezzo(self):
        """C2 · L1: "dal contratto inverso" anche per l'intrinseco; in modalità indicativa spariva il valore totale."""
        attese = {"on": "prezzo indicativo dal contratto inverso", "teo": "prezzo indicativo: valore teorico", "intr": "prezzo indicativo: valore intrinseco",
                  "nv": "prezzo non verificabile"}
        for var, frase in attese.items():
            pg = self.pagina(var, vista="opzioni")
            txt = self.popup(pg, "#opPosM")
            self.assertIn(frase, txt, var)
            self.assertIn("valore $8.095", txt, var)                                  # il valore totale resta
            for altra in set(attese.values()) - {frase}:
                self.assertNotIn(altra, txt, var)
        txt = self.popup(self.pagina("den", vista="opzioni"), "#opPosM")
        self.assertIn("Vale ora (denaro)", txt)
        self.assertNotIn("indicativo", txt)
        for x in ("lettera_origine", "prezzo_in_origine", "prezzo_out_origine", "regolamento_indicativo"):
            self.assertIn(x, T)

    def test_a7_registro_e_proposta(self):
        pg = self.pagina("prop", vista="opzioni")
        txt = self.popup(pg, "#opPosM")
        self.assertIn("prezzo indicativo dal contratto inverso", txt)                 # la lettera della proposta
        pg.evaluate("closeSheet()")
        reg = self.popup(pg, "#opRegM")
        self.assertIn("comprata a $2.775 (prezzo indicativo dal contratto inverso)", reg)
        self.assertIn("chiusa a $5.000 (prezzo indicativo: valore teorico)", reg)
        self.assertIn("regolamento indicativo", reg)
        self.assertEqual(self.errs, [])

    def test_a15_percentuale_del_capitale(self):
        """C2 · L4: "+22,1%" in Oggi senza dire di che cosa."""
        self.assertIn("+22,1% del capitale", self.pagina().inner_text("#opLine").replace("\n", " "))

    def test_a21_contratti_interi_sul_capitale_dell_utente(self):
        """10.000 $ al 70% su BTC: 12 contratti (53 × 7/30 per difetto) costano 12 × 1.480,94/53 = 335 $, non 1.480,94 × 7/30 = 346 $."""
        P = rep()["opzioni"]["posizione"]
        pg = self.pagina(vista="opzioni")
        pg.evaluate("window.CapU.set({ cap: 10000, btc: 70 })")
        spesa, valore = P["spesa"] * 12 / 53, P["valore"] * 12 / 53
        self.assertEqual((round(spesa), round(valore), round(valore - spesa)), (335, 1833, 1498))
        card = pg.inner_text("#opPosB")
        self.assertIn("12 contratti", card)
        self.assertIn("$335", card)                                                   # perdita massima = spesa dei 12 contratti
        self.assertIn("+$1.498", card)
        self.assertIn("+21,4%", card)                                                 # 1.498 / 7.000: coerente con gli importi
        self.assertNotIn("$346", card)
        self.assertNotIn("+22,1%", card)                                              # la % del report vale per 53 contratti su 30.000 $
        self.assertIn("+$1.498", pg.inner_text("#opRegB"))
        txt = self.popup(pg, "#opPosM")
        self.assertIn("valore $1.833", txt)
        self.assertIn("12 contratti (0,12 BTC)", txt)
        self.assertIn("$335", txt)
        self.assertIn("4,8% di $7.000", txt)                                          # 335 / 7.000, non il 5,0% nominale
        self.assertNotIn("$346", txt)
        pg.evaluate("closeSheet()")
        pg.goto(pg.url.replace("#opzioni", "#oggi"))                                  # la riga in Oggi, a schermo (prima era letta da nascosta)
        riga = self.visibile(pg, "#opLine").replace("\n", " ")
        self.assertIn("+$1.498", riga)
        self.assertIn("+21,4% del capitale", riga)
        self.assertEqual(self.errs, [])

    def test_a22_nota_ricostruita_dichiarata_esempio(self):
        """La nota cita "30.000 $, quota 5% = 1.500 $" anche con il capitale dell'utente impostato."""
        pg = self.pagina(vista="opzioni")
        self.assertIn("Nota: ricostruita", self.popup(pg, "#opPosM"))
        pg.evaluate("closeSheet(); window.CapU.set({ cap: 10000, btc: 70 })")
        txt = self.popup(pg, "#opPosM")
        # O1 (verifica del sito 05/12): con il capitale impostato la nota usa il capitale dell'utente, non l'esempio
        self.assertIn("ricalcolati sul tuo capitale su BTC (7.000 $, quota 5% = 350 $)", txt)
        self.assertNotIn("30.000", txt)
        self.assertNotIn("nell'esempio", txt)


class Livelli(Pagina):
    def test_a20_livelli_gia_toccati(self):
        """C4 · M3: il supporto 50.855 già attraversato in giornata; la mappa lo dichiara in nota_intraday."""
        pg = self.pagina()
        self.assertIn("Già toccati dopo la chiusura del 03/12", self.popup(pg, "#kConeM"))
        note = pg.locator("#sheetB .k-note").all_inner_texts()
        self.assertTrue(note[0].startswith("Probabilità dalla volatilità"))           # dopo la nota esistente
        self.assertTrue(note[1].startswith("Già toccati"))
        self.a_posto(pg)
        pg = self.pagina(vista="grafico")
        pg.wait_for_function("document.getElementById('gxNotes').children.length > 0")
        self.assertTrue(pg.locator("#gxNotes > p").first.inner_text().startswith("Già toccati dopo la chiusura del 03/12"))
        # tabella "Tutti i livelli": riga del toccato senza probabilità
        riga = pg.locator("#gxTbl .lvL.tc").inner_text().replace("\n", " ")
        self.assertIn("$50.855", riga)
        self.assertIn("toccato", riga)
        self.assertNotIn("%", riga.split("toccato")[-1])
        fuori = pg.evaluate("[...document.querySelectorAll('#gxTbl .lvL.tc *')].filter(e => e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0).length")
        self.assertEqual(fuori, 0)                                                    # nessun testo tagliato nella riga (a 400 px "toccato" usciva dalla colonna)
        self.assertEqual(self.errs, [])

    def test_a20_senza_toccati_il_popup_resta_com_era(self):
        pg = self.pagina("ok")
        self.assertNotIn("candele giornaliere fino al", self.popup(pg, "#kConeM"))
        pg = self.pagina("ok", vista="grafico")
        pg.wait_for_function("document.getElementById('gxNotes').children.length > 0")
        self.assertIn("non ha toccato", pg.locator("#gxNotes > p").first.inner_text())  # nel Grafico la nota c'è sempre
        self.assertEqual(pg.locator("#gxTbl .lvL.tc").count(), 0)


class ScannerInUso(Pagina):
    def test_a11_btc_ed_eth_come_la_pagina_principale(self):
        """C3 · M2: "in uso, con capitale" con +8,1% e stop 75.764 di domenica contro +19,0% e 70.406 della pagina principale."""
        pg = self.pagina("sc", vista="scanner/monete")
        pg.wait_for_selector("#scPosB .scRowB")
        btc = pg.locator('#scPosB .scRowB[data-t="BTC"]').inner_text().replace("\n", " ")
        eth = pg.locator('#scPosB .scRowB[data-t="ETH"]').inner_text().replace("\n", " ")
        self.assertIn("+19,0%", btc)
        self.assertNotIn("+8,1%", btc)
        self.assertIn("al 03/12", btc)                                                # data del dato sulla riga
        self.assertIn("+24,0%", eth)
        riga = pg.locator('#scPosB .scRowB[data-t="JST"]').inner_text().replace("\n", " ")
        self.assertIn("al 29/11", riga)                                               # le altre monete: chiusura di domenica
        self.assertEqual(pg.evaluate("""[...document.querySelectorAll('#scPosB .scRowB .t small i')].filter(i => i.getClientRects().length > 1).length"""), 0)   # la data non si spezza su due righe
        self.assertGreater(pg.locator('#scPosB .scRowB .t small i').count(), 0)
        self.assertIn("al 03/12", pg.locator('#scPosB .scRowB[data-t="BTC"]').inner_text())
        pg.click('#scPosB .scRowB[data-t="BTC"]')
        pg.wait_for_selector("#sheet[open]")
        txt = pg.inner_text("#sheetB")
        self.assertIn("$70.406", txt)                                                 # stop della pagina principale
        self.assertNotIn("75.764", txt)
        self.assertIn("Chiusura 03/12", txt)
        self.assertIn("$52.853", txt)
        self.a_posto(pg)


class ScannerFonti(Pagina):
    """Voci aggiunte dopo la correzione di radar/scanner.py: fonte del funding, uscite provvisorie, chiusura di riserva, prezzi minuscoli."""

    def moneta(self, pg, t):
        pg.evaluate("document.getElementById('sheet').open && closeSheet()")
        pg.evaluate("location.hash = '#scanner/monete'"); pg.wait_for_selector("#scPosB .scRowB")                                                      # lista unica nella scheda Monete (21/12/2026)
        pg.click(f'#scPosB .scRowB[data-t="{t}"]')
        pg.wait_for_selector(f'#sheetB .scCoin[data-t="{t}"]')
        pg.evaluate("document.querySelectorAll('#sheetB details').forEach(d => d.open = true)")
        return pg.inner_text("#sheetB").replace("\n", " ")

    def scanner(self, var="sc2", w=400):
        pg = self.pagina(var, vista="scanner/monete", w=w)
        pg.wait_for_selector("#scPosB .scRowB")
        pg.evaluate("document.getElementById('pzAll') && document.getElementById('pzAll').click()")
        return pg

    def test_a23_fonte_del_funding(self):
        pg = self.scanner()
        self.assertIn("funding da OKX dal 01/11, provvisorio", self.moneta(pg, "DNX"))
        self.assertIn("funding da Binance + OKX dal 19/11, provvisorio", self.moneta(pg, "MIX"))
        txt = self.moneta(pg, "BEAMX")                                                # fund7 nullo, ffg 0: n.d. con il motivo
        self.assertIn("Funding n.d.", txt)
        self.assertIn("nessun dato negli ultimi 7 giorni", txt)
        self.assertIn("22 giorni senza funding dopo l'archivio", txt)
        self.assertNotIn("% al giorno", txt)
        self.assertNotIn("nessuna distribuzione", txt)
        self.assertIn("4 giorni validi su 7", self.moneta(pg, "PART"))
        txt = self.moneta(pg, "OKC")                                                  # fonte OKX: il funding OKX è il dato definitivo
        self.assertIn("funding da OKX", txt)
        self.assertNotIn("provvisorio", txt)
        txt = self.moneta(pg, "BTC")                                                  # archivio Binance: nessuna fonte da dichiarare
        self.assertNotIn("funding da", txt)
        self.assertIn("nessuna distribuzione", txt)
        self.a_posto(pg)
        pg = self.scanner("sc")                                                       # report senza i campi nuovi: come prima
        txt = self.moneta(pg, "JST")
        self.assertIn("Funding medio 7 giorni 0,010% al giorno", txt)
        self.assertNotIn("funding da", txt)
        self.assertEqual(self.errs, [])

    def test_a24_uscita_per_distribuzione_provvisoria(self):
        pg = self.scanner()
        SPIEGA = "decisa con il funding di un altro exchange: può cambiare quando arriva l'archivio"
        pg.click("#scTb-movimenti")
        usc = pg.inner_text('#scUscB .mvR[data-t="UPX"]').replace("\n", " ")          # Uscite: motivo in parole, dichiarata provvisoria
        self.assertIn("futures affollati (distribuzione) (provvisoria)", usc)
        self.assertIn("decisa con il funding di un altro exchange: può cambiare quando arriva l'archivio", pg.inner_text("#scUscB"))
        txt = self.moneta(pg, "REO")                                                  # posizione riaperta dopo quell'uscita
        self.assertIn("Uscita per distribuzione del 09/11 provvisoria", txt)
        self.assertIn(SPIEGA, txt)
        self.assertNotIn("provvisoria", self.moneta(pg, "BTC"))
        det = self.moneta(pg, "UPX")                                                  # riga flat nella lista unica, dettaglio nel popup
        self.assertIn("provvisoria", self.visibile(pg, '#scPosB .scRowB[data-t="UPX"]'))
        self.assertIn("Uscita per distribuzione del 30/11 provvisoria", det)
        self.assertIn(SPIEGA, det)
        self.assertEqual(self.errs, [])

    def test_a25_chiusura_di_domenica_da_fonte_di_riserva(self):
        for w in (400, 1280):
            pg = self.scanner(w=w)
            self.assertIn(NOTA_SC, pg.inner_text("#v-scanner"))                       # la frase intera, in vista
            self.assertLessEqual(pg.evaluate("Math.max(...[...document.querySelectorAll('#v-scanner .scTop *, #scProvN')].map(e => e.getBoundingClientRect().right))"), w)
            self.a_posto(pg)
        txt = self.moneta(pg, "RISX")
        self.assertIn("chiusura di domenica da OKX, provvisoria", txt)
        self.assertNotIn("chiusura di domenica da", self.moneta(pg, "BTC"))
        pg.evaluate("closeSheet()")
        pg.click("#scTb-guida")                                                       # fonti nella scheda Guida (21/12/2026)
        pg.evaluate("document.querySelectorAll('#scFonB details').forEach(d => d.open = true)")
        fonti = self.visibile(pg, "#scFonB")
        self.assertIn("chiusura di domenica da OKX per 1 moneta senza spot", fonti)
        self.assertEqual(self.errs, [])

    def test_a26_prezzi_minuscoli_a_tre_cifre_significative(self):
        pg = self.scanner()
        txt = self.moneta(pg, "SHIB")
        for x in ("0,000000360", "0,000000484", "0,000000543"):                      # prima: 0,00000036 · 0,00000048 · 0,00000054
            self.assertIn(x, txt)
        self.assertEqual(pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), True)
        ov = pg.evaluate("""[...document.querySelectorAll('#sheetB .k-bar')].some(b => { const L = [...b.querySelectorAll('.lb')].map(l => l.getBoundingClientRect());
            return L.some((a, i) => L.some((c, j) => j > i && a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1)); })""")
        self.assertFalse(ov)                                                          # etichette della traccia senza sovrapposizioni
        self.assertIn("$2,0000", self.moneta(pg, "DNX"))                              # gli altri prezzi come prima
        self.assertEqual(self.errs, [])


class Lievi(Pagina):
    def test_a12_conteggi_delle_operazioni(self):
        """C1 · L1, C4 · L4: "14 trade, WR 92,9%" nel popup e "win 93%" nel pannello a importo contro "13 chiuse + 1 aperta, 92,3% delle chiuse"."""
        pg = self.pagina(vista="simulatore")                                          # nel report di prova: 2 chiuse (1 in guadagno) + 1 aperta
        self.assertIn("2 chiuse + 1 aperta", pg.text_content("#wkStatSub"))
        out = pg.text_content("#simOut")
        self.assertIn("2 + 1 aperta", out)
        self.assertIn("50%", out)
        self.assertNotIn("67%", out)                                                  # 2 su 3 contando l'aperta
        self.assertIn("2 chiuse + 1 aperta", pg.text_content("#wkTrMN"))
        self.assertIn("2 chiuse + 1 aperta", pg.text_content("#ethTrMN"))
        pg.evaluate("window.wkDlgOpen(R.weekly, 'BTC', true)")
        self.assertEqual(pg.text_content("#wkTrN"), "BTC · 2 chiuse + 1 aperta")
        nota = pg.text_content("#wkNote")
        self.assertIn("2 chiuse + 1 aperta", nota)
        self.assertIn("50% delle chiuse in guadagno", nota)
        self.assertNotIn("14 trade", nota)
        self.assertNotIn("92,9", nota)
        self.assertEqual(self.errs, [])

    def test_a13_due_misure_del_flusso(self):
        """C1 · L2, C4 · L3: −0,05σ (media di 3 giorni, regola di W3.2) e −0,86σ (ultimo giorno) con la stessa etichetta; "oggi" per una media."""
        pg = self.pagina()
        self.popup(pg, "#kPreM")
        self.assertIn("Flusso perp (pf14z) · ultimo giorno", pg.text_content("#sheetB"))
        pg.evaluate("closeSheet()")
        self.popup(pg, '#kMpL button[data-k="flusso"]')
        barra = pg.inner_text("#sheetB .k-bar") + pg.inner_text("#sheetB .k-legend")
        self.assertNotIn("oggi", barra)
        self.assertIn("media di 3 giorni", barra)
        pg.evaluate("closeSheet(); window.wkDlgOpen(R.weekly, 'BTC', true)")
        self.assertIn("pf14z, media di 3 giorni", pg.text_content("#wkConds"))

    def test_a14_simili_con_la_data(self):
        """C1 · L5: "+19,0% ora" nelle operazioni simili è il movimento alla chiusura del 03/12."""
        pg = self.pagina()
        self.popup(pg, "#kPreM")
        simili = pg.inner_text("#sheetB .qSim")
        self.assertIn("03/12", simili)
        self.assertNotRegex(simili, r"\bora\b")

    def test_a14_scadenze_niente_ora_su_una_chiusura(self):
        """Stesso difetto di C1 · L4 nella pagina Opzioni: "ora 50.166" accanto alla banda quando 50.166 è l'ultima chiusura, non il prezzo dal vivo."""
        pg = self.pagina("ox", vista="opzioni", ora="2026-12-04T18:10:00Z")
        pg.wait_for_selector("#sxList .kFn")
        txt = pg.inner_text("#sxList").replace("\n", " ")
        self.assertNotRegex(txt, r"\bora\b")                                          # 22/12/2026: il ventaglio parte dal prezzo delle opzioni, con la loro ora
        self.assertIn("UTC", pg.inner_text("#opUpd"))
        self.a_posto(pg)

    def test_a16_scanner_titolo_leva_giorni(self):
        """C3 · L1–L3: "200 crypto" con 142 monete; leva riferita all'ingresso senza dirlo; giorni contati fino a ora."""
        pg = self.pagina("sc", vista="scanner/monete", ora="2026-12-04T12:00:00Z")
        pg.wait_for_selector("#scPosB .scRowB")
        self.assertNotIn("200 crypto", T)
        self.assertIn("142 della top 200", pg.inner_text("#scPosP"))
        pg.click('#scPosB .scRowB[data-t="JST"]')
        pg.wait_for_selector("#sheet[open]")
        txt = pg.inner_text("#sheetB").replace("\n", " ")
        self.assertIn("calcolata sul prezzo d'ingresso", txt)
        self.assertIn("40 giorni", txt)                                               # dal 20/10 alla chiusura del 29/11, non a oggi (45)
        self.assertNotIn("45 giorni", txt)
        self.assertIn("al 29/11", txt)
        self.a_posto(pg)

    def test_a18_date_in_utc(self):
        """C1 · rischio: con il fuso di New York "ingresso lunedì 15 nov" e "chiusura del 2 dicembre"."""
        pg = self.pagina(vista="posizioni", timezone_id="America/New_York")
        self.assertIn("3 dicembre", pg.text_content("#sub"))
        self.assertIn("3 dic", pg.evaluate("REF.lab"))
        pg.evaluate("window.wkDlgOpen(R.weekly, 'BTC', true)")
        perche = pg.text_content("#wkWhy")
        self.assertIn("15 nov 26", perche)                                            # segnale
        self.assertIn("lunedì 16 nov 26", perche)                                     # ingresso
        self.assertNotIn("14 nov", perche)
        self.assertIn("16 nov 26", pg.text_content("#wkTrAll"))



class Revisione(Pagina):
    """Ritocchi chiesti dalla revisione indipendente del Blocco A (05/12/2026): M2, M3, L1–L8 e le prove che mancavano."""

    def test_m2_medio_e_vinte_dichiarano_la_base(self):
        """"57,1% delle chiuse in guadagno, medio +12,1%": la percentuale è sulle chiuse, medio e operazioni l'anno (history.m1) contano l'aperta."""
        pg = self.pagina(vista="simulatore")
        pg.evaluate("window.wkDlgOpen(R.weekly, 'BTC', true)")
        nota = pg.text_content("#wkNote")
        self.assertIn("2 chiuse + 1 aperta, 50% delle chiuse in guadagno; con l'aperta 2,37 l'anno e medio +18,4%", nota)
        self.assertNotIn("in guadagno, medio", nota)
        self.assertIn("Medio per trade (con l'aperta)", pg.text_content("#wkSum"))
        out = pg.text_content("#simOut")
        self.assertIn("2 + 1 aperta", out)                                            # come "Trade 2 + 1 aperta" e "Vinti 50% delle chiuse" dello Storico
        self.assertIn("50% delle chiuse", out)
        self.assertNotIn("Trade · win", out)
        self.assertIn("50% delle chiuse", pg.text_content("#wkSumM"))
        self.assertIn("con l'aperta", pg.text_content("#simNote"))                    # trade l'anno e guadagno medio contano l'aperta
        self.a_posto(pg)
        # senza operazione aperta la precisazione non serve
        pg.evaluate("$('wkDlg').close(); R.weekly.history.trades = R.weekly.history.trades.filter(t => t.reason !== 'open'); window.wkDlgOpen(R.weekly, 'BTC', true)")
        nota = pg.text_content("#wkNote")
        self.assertIn("2 chiuse, 50% delle chiuse in guadagno; 2,37 l'anno e medio +18,4%", nota)
        self.assertNotIn("aperta", nota)

    def test_l7_nessuna_operazione_chiusa(self):
        """Con zero chiuse la pagina scriveva "–% delle chiuse in guadagno"."""
        pg = self.pagina("zc", vista="simulatore")
        pg.evaluate("window.wkDlgOpen(R.weekly, 'BTC', true)")
        nota = pg.text_content("#wkNote")
        self.assertIn("nessuna operazione chiusa", nota)
        self.assertNotIn("–%", nota)
        self.assertNotIn("0 chiuse", nota)
        viste = pg.evaluate("[...document.querySelectorAll('.view, dialog')].map(v => v.textContent).join(' ')")
        self.assertNotIn("–%", viste)
        self.assertEqual(self.errs, [])

    def test_m3_operazione_sotto_un_contratto_esclusa(self):
        """10.000 $ con il 70% su BTC: la chiusa da 3 contratti e −700 $ diventava "spesa $0 · 0 contratti · $0 · 0,0% del capitale" e spariva dal totale senza dirlo."""
        pg = self.pagina("regz", vista="opzioni")
        self.assertIn("3 chiuse · −$340", pg.inner_text("#opRegB").replace("\n", " "))   # esempio: numeri del report
        reg = self.popup(pg, "#opRegM")
        self.assertIn("3 contratti", reg)
        self.assertIn("−$700", reg)
        self.assertNotIn("meno di 1 contratto", pg.inner_text("#v-opzioni") + reg)
        pg.evaluate("closeSheet(); window.CapU.set({ cap: 10000, btc: 70 })")
        testa = pg.inner_text("#opRegB").replace("\n", " ")
        self.assertIn("3 chiuse · +$76, +0,8% del conto · 1 esclusa: meno di 1 contratto", testa)        # 300 × 11/50 + 60 × 1/6 (R1 · M3: contratti dal budget di 350 $)
        self.assertIn("Ultima: Call $78.000 · scad. 25/09, venduta il 23/08 · meno di 1 contratto con il tuo capitale", testa)
        righe = [r.replace("\n", " ") for r in (self.popup(pg, "#opRegM"), pg.locator("#sheetB .opRegL .k-row").all_inner_texts())[1]]
        esclusa = [r for r in righe if r.startswith("23/08/2026")][0]
        self.assertIn("meno di 1 contratto con il tuo capitale", esclusa)
        for x in ("$0", "0 contratti", "0,0%", "700"):
            self.assertNotIn(x, esclusa)
        una = [r for r in righe if r.startswith("24/05/2026")][0]
        self.assertIn("1 contratto", una)                                             # revisione · L7: era "1 contratti"
        self.assertNotRegex(una, r"\b1 contratti")
        self.assertIn("+$10", una)
        self.assertIn("11 contratti", [r for r in righe if r.startswith("01/03/2026")][0])
        self.assertNotRegex(pg.inner_text("#sheetB"), r"\b1 contratti")
        self.a_posto(pg)

    def test_m3_l7_capitale_sotto_un_contratto(self):
        """Con 500 $ su BTC l'opzione aperta scende a 0 contratti: "–% di $500" nella riga della spesa; le chiuse che restano calcolabili contano."""
        pg = self.pagina("regz", vista="opzioni")
        pg.evaluate("window.CapU.set({ cap: 500, btc: 100 })")
        txt = self.popup(pg, "#opPosM")
        self.assertNotIn("–%", txt)
        self.assertNotIn("–%", pg.inner_text("#opPosB"))
        self.assertIn("Capitale insufficiente per un contratto", pg.inner_text("#opPosB"))
        self.assertIn("3 chiuse · 3 escluse: meno di 1 contratto", pg.inner_text("#opRegB").replace("\n", " "))   # budget 25 $, il contratto meno caro ne costa 30
        self.assertEqual(self.errs, [])

    def test_l1_origine_accanto_al_risultato(self):
        """C2 · L1 (A7): fuori dal popup il risultato era verde senza avviso anche con un prezzo stimato."""
        for var, parola in (("on", "indicativo"), ("teo", "indicativo"), ("nv", "non verificabile")):
            pg = self.pagina(var)
            self.assertIn(parola, pg.inner_text("#opLine .rv"), var)
            pg = self.pagina(var, vista="opzioni", w=360)
            self.assertIn(parola, pg.inner_text("#opPosB .k-stat"), var)
            self.a_posto(pg)
        pg = self.pagina("den")
        self.assertNotIn("indicativo", pg.inner_text("#opLine"))
        self.assertNotIn("verificabile", pg.inner_text("#opLine"))
        self.assertNotIn("indicativo", self.pagina("den", vista="opzioni").inner_text("#opPosB"))
        pg = self.pagina("nv", w=360)                                                 # la riga in Oggi resta dentro il telefono
        self.assertLessEqual(pg.evaluate("document.querySelector('#opLine .rv').getBoundingClientRect().right"), 360)
        self.a_posto(pg)

    def riga_sc(self, var, t):
        pg = self.pagina(var, vista="scanner/monete")
        pg.wait_for_selector("#scPosB .scRowB")
        return pg, {t: pg.locator(f'#scPosB .scRowB[data-t="{t}"]').inner_text().replace("\n", " ") for t in ("BTC", "ETH")}

    def test_l2_in_uso_solo_con_posizione_aperta_e_stesso_lato(self):
        """C3 · M2 (A11): con W3.2 chiusa, in uscita o di lato diverso la riga restava "in uso, con capitale · short +8,1% · al 29/11"."""
        _, R = self.riga_sc("sc", None)
        for t in ("BTC", "ETH"):
            self.assertIn("segnale W3.2 aperto", R[t])
        pg, R = self.riga_sc("scn", None)                                             # BTC: W3.2 senza posizione · ETH: esce lunedì
        self.assertNotIn("in uso", R["BTC"])
        self.assertIn("W3.2 senza posizione", R["BTC"])
        self.assertIn("+8,1%", R["BTC"])                                              # resta la riga dello Scanner, con la sua data
        self.assertIn("al 29/11", R["BTC"])
        self.assertIn("W3.2, esce lunedì", R["ETH"])
        self.assertNotIn("segnale W3.2 aperto", R["ETH"])
        self.assertIn("+24,0%", R["ETH"])
        self.assertIn("al 03/12", R["ETH"])
        self.a_posto(pg)
        pg, R = self.riga_sc("scl", None)                                             # BTC di lato diverso · ETH senza prezzo
        for t, mv in (("BTC", "+8,1%"), ("ETH", "+22,1%")):
            self.assertNotIn("in uso", R[t])
            self.assertIn(mv, R[t])
            self.assertIn("al 29/11", R[t])
        self.assertEqual(self.errs, [])

    def test_l3_btc_assente_dichiarato(self):
        """A3 rovesciata: senza il blocco BTC il totale era il solo ETH, senza dirlo."""
        pg = self.pagina("nobtc")
        oggi = pg.inner_text("#posLine")
        self.assertIn("Bitcoin · dati non disponibili", oggi.replace("\n", " "))
        self.assertIn("non compreso nel totale", oggi)
        self.assertIn("BTC non compreso", pg.inner_text("#posLine .k-stat"))
        self.assertLess(oggi.index("Bitcoin"), oggi.index("Ethereum"))                # stesso ordine di sempre
        self.assertIn("senza BTC", pg.inner_text("#kSum"))
        self.a_posto(pg)
        pg = self.pagina("nobtc", vista="posizioni")
        # R1 · M2: la sezione restava nascosta (renderWeekly usciva prima di mostrarla) e questo test leggeva il testo di elementi non visibili
        self.assertIn("BTC: dati non disponibili, non compreso nel totale", self.visibile(pg, "#wkHero"))
        self.assertIn("+24,0%", self.visibile(pg, "#ethCard"))                        # ETH resta com'è
        self.assertIn("chiusura settimanale del 29 nov 26", self.visibile(pg, "#wkSub"))   # R1 · L4: "settimanale"
        pg.click("#ethMore")                                                          # il bottone Dettagli di ETH funziona anche senza BTC
        pg.wait_for_selector("#wkDlg[open]")
        self.assertIn("ETH", self.visibile(pg, "#wkDlgT"))
        self.assertIn("In perdita se", self.visibile(pg, "#wkQxD"))
        pg.evaluate("$('wkDlg').close()")
        pg.evaluate("setLiveE(1588.98, 0, 'coinbase')")                               # e segue il prezzo dal vivo anche senza BTC
        pg.wait_for_function("document.getElementById('ethCard').innerText.includes('+25,2%')")
        self.a_posto(pg)
        pg = self.pagina("nobtc", vista="simulatore")                                 # nessun errore nelle altre viste
        self.assertEqual(self.errs, [])

    def test_l4_prezzo_assente_stessa_frase_in_oggi_e_posizioni(self):
        """A4: Oggi "+$5.892 +19,6% · alla chiusura del 03/12" (pnl_pct del report) e Posizioni "prezzo non disponibile" per la stessa posizione."""
        pg = self.pagina("nopx")
        riga = pg.locator("#posLine .k-row").nth(1).inner_text().replace("\n", " ")
        self.assertIn("+$5.892", riga)
        self.assertIn("alla chiusura del 03/12", riga)
        pg = self.pagina("nopx", vista="posizioni")
        eth = pg.inner_text("#ethCard").replace("\n", " ")
        self.assertIn("alla chiusura del 03/12", eth)
        self.assertIn("prezzo dal vivo non disponibile", eth)
        self.assertEqual(pg.inner_text("#ethCard .k-stat .v").strip(), "+19,6%")     # 05/12: stesso numero grande di Oggi
        self.assertIn("prezzo: +24,0% dall'ingresso", eth)                            # move_pct del report: lo stesso dato della chiusura
        self.a_posto(pg)

    def test_l5_valori_dello_scanner_mai_come_html(self):
        pg = ScannerFonti.scanner(self)
        txt = ScannerFonti.moneta(self, pg, "XSS")
        self.assertIn("funding da <u>ff", txt)
        self.assertIn("chiusura di domenica da <u>ris, provvisoria", txt)
        self.assertEqual(pg.locator("#sheetB u").count(), 0)
        for x in ("${FN(r.ff)}", "${FN(r.ris)}", "map(FN)"):
            self.assertNotIn(x, T)
        self.assertEqual(self.errs, [])

    def test_l6_regola_delle_icone_senza_effetto(self):
        """symbol>.i{stroke-linejoin:miter} perdeva contro symbol>g:not([stroke]) (specificità più alta): le icone non cambiano togliendola."""
        self.assertNotIn("symbol>.i{", T)
        pg = self.pagina()
        self.assertEqual(pg.evaluate("[...document.querySelectorAll('symbol > g:not([stroke])')].map(g => getComputedStyle(g).strokeLinejoin).filter(x => x !== 'round').length"), 0)

    def test_l7_testi(self):
        pg = self.pagina(vista="posizioni")
        pg.evaluate("window.wkDlgOpen(R.weekly_eth, 'ETH', false)")
        dlg = pg.inner_text("#wkDlg")
        self.assertIn("Valore alla chiusura del 03/12", dlg)                          # era "Valore alla chiusura 03/12"
        pg = ScannerFonti.scanner(self)
        pg.click("#scTb-movimenti")
        txt = pg.inner_text("#scUscB").replace("\n", " ")
        self.assertIn("Uscita provvisoria, decisa con il funding di un altro exchange: può cambiare quando arriva l'archivio.", txt)
        self.assertNotIn("Provvisoria: decisa", T)                                    # due volte i due punti nella stessa frase

    def test_l7_chiusura_oraria_con_delle_e_il_giorno(self):
        """ "chiusura 19:00" → "chiusura delle 19:00", con il giorno quando non è oggi."""
        LQ = {"price": 51000.0, "sources": {"okx": {"ok": True, "as_of": "2026-12-04 18:00"}}}
        with mock.patch.object(dashboard, "supabase_config", return_value=FINTO):
            dashboard.render(rep(liqmap=LQ), Path(self.tmp.name) / "lq" / "index.html")
        pg = self.pagina("lq", w=360, ora="2026-12-04T18:30:00Z", timezone_id="Europe/Rome")
        self.assertIn("chiusura delle 19:00", pg.inner_text("#kSum"))
        self.assertNotIn("del 04/12", pg.inner_text("#kSum"))
        self.a_posto(pg)
        pg = self.pagina("lq", vista="posizioni", w=360, ora="2026-12-05T09:00:00Z", timezone_id="Europe/Rome")
        self.assertIn("chiusura delle 19:00 del 04/12", pg.get_attribute("#wkHero .kLp svg", "aria-label"))
        self.assertIn("al 04/12", pg.inner_text("#wkHero .kLp").replace("\n", " "))
        fuori = pg.evaluate("""(() => {
            return [...document.querySelectorAll('#wkHero .kLp .kLb')].filter(l => { const r = l.getBoundingClientRect(); return r.left < 0 || r.right > 360; }).length; })()""")
        self.assertEqual(fuori, 0)
        pg.evaluate("window.wkDlgOpen(R.weekly, 'BTC', true)")
        self.assertIn("Valore alla chiusura delle 19:00 del 04/12", pg.inner_text("#wkDlg"))
        pg.evaluate("$('wkDlg').close()")
        pg.goto(pg.url.replace("#posizioni", "#oggi"))
        self.assertIn("chiusura delle 19:00 del 04/12", pg.inner_text("#kSum"))
        self.a_posto(pg)

    def test_barra_delle_uscite_con_estremi_vicini(self):
        """Trovato nei render del 05/12 (report pubblicato): ETH con stop in utile a 2.105 e uscita a 2.159, le due etichette una sopra l'altra."""
        pg = self.pagina(vista="posizioni", w=360)
        X = "{ uscite: { side: 'short', trail: { level: %s, esito: 'profitto' }, ema21: { level: 2159, esito: 'perdita' } } }"
        SOVRA = """(() => { const b = document.querySelector('#v-posizioni .kX .k-bar'), B = b.getBoundingClientRect(), L = [...b.querySelectorAll('.lb')].map(l => l.getBoundingClientRect());
            return { sovrapposte: L.some((a, i) => L.some((c, j) => j > i && a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1)),
                     fuori: L.filter(r => r.left < B.left - 3 || r.right > B.right + 3 || r.top < B.top - 1).length, su: b.querySelectorAll('.lb.up').length, testo: b.innerText }; })()"""
        pg.evaluate("document.querySelector('#v-posizioni .kX').outerHTML = qExitBar('ETH', %s, 1414)" % (X % 2105))
        A = pg.evaluate(SOVRA)
        self.assertFalse(A["sovrapposte"], A)
        self.assertEqual(A["fuori"], 0, A)
        for x in ("2.105", "stop in utile · +49%", "2.159", "uscita · +53%"):
            self.assertIn(x, A["testo"])                                              # nessun dato tolto
        self.assertRegex(A["testo"], r"2\.105\s+stop in utile")                       # sulla stessa riga, staccati
        pg.evaluate("document.querySelector('#v-posizioni .kX').outerHTML = qExitBar('ETH', %s, 1414)" % (X % 1700))
        A = pg.evaluate(SOVRA)                                                        # estremi lontani: tutte e due sotto, come prima
        self.assertEqual((A["su"], A["sovrapposte"], A["fuori"]), (0, False, 0), A)
        self.a_posto(pg)

    def test_eth_dal_vivo_con_btc_fermo_alla_chiusura(self):
        """Prova mancante: ETH al prezzo dal vivo sommato a BTC alla chiusura del 03/12: il totale lo dichiara, come nel caso opposto (A2)."""
        pg = self.pagina()
        E, B = REPORT["weekly_eth"], REPORT["weekly"]
        pg.evaluate("setLiveE(1588.98, 0, 'coinbase')")
        pg.wait_for_function("document.getElementById('posLine').innerText.includes('+$6.184')")
        A = pg.evaluate(Eth.LEGGI)
        eth = 30000 * (E["pnl_pct"] / 100 + E["expo"] * (E["price"] - 1588.98) / E["entry_px"])
        self.assertAlmostEqual(A["t"]["usd"], 30000 * B["pnl_pct"] / 100 + eth, places=2)   # BTC resta al risultato della chiusura
        self.assertFalse(pg.evaluate("REF.live"))
        self.assertNotIn("chiusura del", pg.locator("#posLine .k-row").nth(1).inner_text())
        self.assertIn("BTC alla chiusura del 03/12", pg.inner_text("#posLine .k-stat"))
        self.assertNotIn("ETH al", pg.inner_text("#posLine .k-stat"))
        self.assertIn("BTC al 03/12", A["sum"])
        self.assertIn("ora", A["eth"])
        pg.goto(pg.url.replace("#oggi", "#posizioni"))
        self.assertIn("al 03/12", pg.inner_text("#wkHero .kLp"))
        pg.goto(pg.url.replace("#posizioni", "#oggi"))
        pg.evaluate("setLive(52083.26, 0, 'coinbase')")                               # arriva anche BTC: nessuna nota
        pg.wait_for_function("!document.getElementById('posLine').innerText.includes('alla chiusura')")
        self.assertNotIn("BTC al", pg.inner_text("#kSum"))
        self.a_posto(pg)



def dol(x):
    """Importo con il segno come lo scrive la pagina: +$1.001, −$802."""
    return ("+" if x >= 0 else "−") + "$" + f"{abs(round(x)):,}".replace(",", ".")


class Ricontrollo(Pagina):
    """Ricontrollo indipendente del 05/12/2026 (stato/controllo/R1.md, R2.md) sul template 39eb213."""
    CAP = "window.CapU.set({ cap: 10000, btc: 70 })"                                  # 7.000 $ su BTC, 3.000 $ su ETH (esempio: 30.000 $ ciascuno)
    IMPORTI = """(() => { const d = [...document.querySelectorAll('dialog[open]')];
        d.forEach(x => { x.querySelectorAll('details').forEach(y => y.open = true); x.querySelectorAll('.kExP[hidden]').forEach(y => y.hidden = false); });
        return d.map(x => x.innerText).join(' ').match(/[+−]\\$[\\d.]+/g) || []; })()"""

    def test_g1_quando_esce_sul_capitale_dell_utente(self):
        """R1 · G1: con 10.000 $ al 70% i popup delle uscite restavano sull'esempio da 30.000 $ (qxAt, out() di qxParts, exitList di qPreSheet)."""
        pg = self.pagina(vista="posizioni")
        pg.evaluate(self.CAP)
        for tag, nodo, bottone, k in (("BTC", "weekly", "#wkMore", 7 / 30), ("ETH", "weekly_eth", "#ethMore", 3 / 30)):
            U = REPORT[nodo]["uscite"]
            scheda = pg.inner_text("#wkPos" if tag == "BTC" else "#ethPos")
            dist = pg.evaluate(f"qxAt(R.{nodo}.uscite, R.{nodo}.price).usd")
            pg.click(bottone)
            qx = pg.inner_text("#wkQxD")
            for v in (U["trail"]["usd"], U["ema21"]["usd"]):
                self.assertIn(dol(v * k), qx, tag)                                    # −$534 e −$802 per BTC, −$207 e −$39 per ETH
                self.assertIn(dol(v * k), scheda, tag)                                # gli stessi della scheda Posizioni
                self.assertNotIn(dol(v), qx, tag)                                     # mai l'importo dell'esempio
            self.assertIn(dol(dist * k), qx, tag)
            self.assertNotIn(dol(dist), qx, tag)
            pg.evaluate("$('wkDlg').close()")
        pg.goto(pg.url.replace("#posizioni", "#oggi"))
        self.popup(pg, "#kPreM")
        for tag, nodo, k in (("BTC", "weekly", 7 / 30), ("ETH", "weekly_eth", 3 / 30)):
            U = REPORT[nodo]["uscite"]
            txt = pg.text_content(f'#sheetB .kExP[data-a="{tag}"]')
            dist = pg.evaluate(f"qxAt(R.{nodo}.uscite, R.{nodo}.price).usd")
            for v in (U["trail"]["usd"], U["ema21"]["usd"], dist):
                self.assertIn(dol(v * k), txt, tag)
                self.assertNotIn(dol(v), txt, tag)
        self.assertEqual(self.errs, [])

    def test_g1_asset_fuori_dal_capitale_niente_importi(self):
        for btc, tag, bottone in ((0, "BTC", "#wkMore"), (100, "ETH", "#ethMore")):
            pg = self.pagina(vista="posizioni")
            pg.evaluate("window.CapU.set({ cap: 10000, btc: %d })" % btc)
            pg.click(bottone)
            qx = pg.inner_text("#wkQxD")
            self.assertNotRegex(qx, r"[+−]\$\d|da ~\$0", tag)                           # prezzi sì ("Trailing a $70.406"), importi no
            self.assertIn("in perdita", qx, tag)
            pg.evaluate("$('wkDlg').close()")
            pg.goto(pg.url.replace("#posizioni", "#oggi"))
            self.popup(pg, "#kPreM")
            txt = pg.text_content(f'#sheetB .kExP[data-a="{tag}"]')
            self.assertNotRegex(txt, r"[+−]\$\d", tag)
            self.assertNotIn("varrebbe", txt, tag)
            self.assertEqual(self.errs, [])

    def test_g1_nessun_importo_dell_esempio_nei_popup(self):
        """Ogni popup aperto senza capitale e con 10.000 $ al 70%: nessun importo con il segno resta quello dell'esempio.
        Fuori dal confronto, perché non dipendono dal capitale di W3.2: registri sulla carta dello Scanner (capitale proprio) e operazioni reali del diario."""
        POPUP = [("posizioni", "#kPreM"), ("posizioni", "#kConeM"), ("oggi", "#qMpM"), ("posizioni", "#wkMore"), ("posizioni", "#ethMore"),
                 ("opzioni", "#opNowM"), ("opzioni", "#opPosM"), ("opzioni", "#opRegM")]
        visti = 0
        for vista, sel in POPUP:
            letti = []
            for cap in (False, True):
                pg = self.pagina("regz", vista=vista)
                if cap:
                    pg.evaluate(self.CAP)
                pg.click(sel)
                pg.wait_for_selector("dialog[open]")
                letti.append(set(pg.evaluate(self.IMPORTI)))
                self.assertEqual(self.errs, [], sel)
                if cap:                                                               # il capitale dell'esempio (30.000 $ per asset) solo dove è dichiarato come esempio
                    testo = pg.evaluate("[...document.querySelectorAll('dialog[open], .view:not([hidden])')].map(x => x.innerText).join('\\n')")
                    self.assertEqual([r for r in testo.split("\n") if ("30.000" in r or "60.000" in r) and "esempio" not in r], [], sel)
            esempio, mio = letti
            visti += len(esempio)
            self.assertEqual((esempio & mio) - {"+$0", "−$0"}, set(), sel)
        self.assertGreater(visti, 15)                                                 # il confronto non è a vuoto


    def test_m1_btc_alla_data_di_w32(self):
        """R1 · M1, R2 · M4: R.date (03/12) usato per BTC al posto di weekly.date (04/12)."""
        pg = self.pagina("m1")
        self.assertEqual(pg.evaluate("REF.px"), 45500)                                # senza prezzo dal vivo né mappa: la chiusura di W3.2, non R.price
        self.assertIn("4 dic", pg.evaluate("REF.lab"))
        self.assertIn("chiusura del 4 dic", pg.inner_text("#kSum"))
        self.assertIn("segnali sulla chiusura del 4 dicembre", self.visibile(self.pagina("m1", w=1280), "#sub"))   # sottotitolo: solo su desktop
        pg.evaluate("setLiveE(1588.98, 0, 'coinbase')")                               # ETH dal vivo, BTC no: il totale lo dice con la data giusta
        pg.wait_for_function("document.getElementById('posLine').innerText.includes('BTC alla chiusura')")
        self.assertIn("BTC alla chiusura del 04/12", pg.inner_text("#posLine .k-stat"))
        pg = self.pagina("m1", vista="posizioni")
        self.assertIn("al 04/12", pg.inner_text("#wkHero .kLp"))
        self.assertIn("da 3 settimane", pg.inner_text("#wkHero .k-pills"))
        pg = self.pagina("m1", vista="simulatore")
        pg.wait_for_function("document.getElementById('simOut').textContent.includes('$')")
        self.assertIn("· 3 sett.", pg.locator("#wkTrM button").first.text_content())  # stessa durata della scheda Posizioni (era "2 sett.")
        self.assertIn("$100.000", pg.text_content("#simOut"))                         # Capitale oggi: 10.000 $ × 10
        riga = pg.locator("#simTrades tr").nth(1).text_content()                      # la posizione aperta, prima riga
        self.assertIn("$100.000", riga)                                               # era $90.000: l'equity del 03/12
        self.assertIn("4 dic 26", riga)
        nota = pg.text_content("#simNote")
        self.assertIn("al 4 dic 2026", nota)
        self.assertNotIn("3 dic", nota)
        self.assertEqual(pg.get_attribute("#simStart", "max"), "2026-12-04")
        self.assertEqual(self.errs, [])


    def test_m3_contratti_dal_budget_dell_utente(self):
        """R1 · M3: i contratti erano quelli dell'esempio riscalati (53 × k per difetto), non quelli che il budget dell'utente compra."""
        P = rep()["opzioni"]["posizione"]
        costo = P["spesa"] / P["contratti"]                                           # 27,94 $ a contratto
        self.assertEqual((int(50000 // costo), int(53 * 1000000 / 30000)), (1789, 1766))
        pg = self.pagina(vista="opzioni")
        pg.evaluate("window.CapU.set({ cap: 1000000, btc: 100 })")                    # budget: 5% di 1.000.000 $ = 50.000 $
        card = self.visibile(pg, "#opPosB")
        self.assertIn("1.789 contratti", card)
        self.assertNotIn("1.766", card)
        self.assertIn("$49.989", card)                                                # spesa = 1.789 × 27,94: dentro il budget
        self.assertIn(dol(P["risultato"] * 1789 / 53), card)
        self.assertIn("1.789 contratti (17,89 BTC)", self.popup(pg, "#opPosM"))
        # proposta: 38 contratti da 38,79 $ nell'esempio; con 350 $ di budget 9 (38 × 7/30 = 8,87 dava 8)
        pg = self.pagina("prop", vista="opzioni")
        pg.evaluate(self.CAP)
        card = self.visibile(pg, "#opPosB")
        self.assertRegex(card, r"Contratti\s+9\b")
        self.assertIn("$349", card)                                                   # 1.474 × 9/38
        self.assertIn("9 contratti", self.popup(pg, "#opPosM"))
        # senza capitale: i numeri del report, senza ricalcoli
        pg = self.pagina("prop", vista="opzioni")
        self.assertRegex(self.visibile(pg, "#opPosB"), r"Contratti\s+38\b")
        self.assertEqual(self.errs, [])


    def test_m4_percentuale_sul_capitale_totale(self):
        """R1 · M4: con una sola posizione aperta la «% sul capitale» era sul capitale di quell'asset (+$933 = +18,7% con 10.000 $),
        con due sul totale. Una sola base: tutto il capitale in strategia (dell'utente, oppure BTC + ETH dell'esempio)."""
        import re
        num = lambda t: float(re.search(r"([+−])\$([\d.]+)", t).group(0).replace("−", "-").replace("+", "").replace("$", "").replace(".", ""))
        perc = lambda t: float(re.search(r"([+−][\d,]+)%(?:\s*[+−]\$[\d.]+)?\s+sul capitale", t).group(1).replace("−", "-").replace(",", "."))
        for var, n in (("ethflat", 1), ("on", 2)):
            for cap, tot in ((None, 60000), (10000, 10000)):                           # esempio: 30.000 $ per asset
                with self.subTest(var=var, cap=cap):
                    pg = self.pagina(var)
                    if cap:
                        pg.evaluate("window.CapU.set({ cap: 10000, btc: 50 })")
                    for sel in ("#qPos", "#kSum"):
                        txt = self.visibile(pg, sel)
                        self.assertAlmostEqual(perc(txt), num(txt) / tot * 100, delta=.06, msg=(sel, txt[:160]))
                    self.assertIn("Risultato in tutto" if n > 1 else "Risultato della posizione aperta", pg.inner_text("#qPos"))
                    self.assertIn("del capitale BTC", self.visibile(pg, "#opLine"))        # l'opzione è sul solo capitale BTC: detto
        self.assertEqual(self.errs, [])


    def test_r2_m3_scanner_diverso_da_w32_lo_dice(self):
        """R2 · M3: se BTC o ETH nello Scanner hanno lato o stato diversi da W3.2 la riga lo dice e rimanda a W3.2."""
        for var, w32, sc in (("scf", "W3.2 short dal 16/11", "Scanner flat"), ("scl", "W3.2 short dal 16/11", "Scanner long"), ("scn", "W3.2 senza posizione", "Scanner short")):
            with self.subTest(var=var):
                pg = self.pagina(var, vista="scanner/monete")
                pg.wait_for_selector("#scPosB .scRowB")
                riga = self.visibile(pg, '#scPosB .scRowB[data-t="BTC"]').replace("\n", " ")
                self.assertIn("diverso da W3.2", riga)
                self.assertIn(w32, riga)
                self.assertIn(sc, riga)
                self.assertNotIn("moneta di W3.2", riga)
                pg.click('#scPosB .scRowB[data-t="BTC"]')
                pg.wait_for_selector("#sheet[open]")
                txt = self.visibile(pg, "#sheetB").replace("\n", " ")
                self.assertIn("Diverso da W3.2", txt)
                self.assertIn("vale W3.2", txt)
                self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 400)
        pg = self.pagina("scl", vista="scanner/monete")                                      # anche nell'elenco delle monete in posizione
        pg.wait_for_selector("#scPosB .scRowB")
        self.assertIn("diverso da W3.2", self.visibile(pg, '#scPosB .scRowB[data-t="BTC"]'))
        pg = self.pagina("sc", vista="scanner/monete")                                       # lato e stato uguali: nessun avviso
        pg.wait_for_selector("#scPosB .scRowB")
        self.assertNotIn("iverso da W3.2", pg.inner_text("#v-scanner"))
        self.assertEqual(self.errs, [])


    def test_m1_durata_e_movimento_uguali_in_scanner_posizioni_simulatore(self):
        """R1 · M1 e sito pubblicato: «da 3 settimane» in Posizioni e «2 sett.» in Scanner e Simulatore; ETH «+33,5%» nello Scanner e
        «+33,4%» in Posizioni (33,449 arrotondato due volte). Stessa durata e un solo arrotondamento dal valore pieno."""
        self.assertEqual(rep()["weekly_eth"]["side"], "short")
        pg = self.pagina("scd", vista="scanner/monete")
        pg.wait_for_selector("#scPosB .scRowB")
        btc = self.visibile(pg, '#scPosB .scRowB[data-t="BTC"]').replace("\n", " ")
        eth = self.visibile(pg, '#scPosB .scRowB[data-t="ETH"]').replace("\n", " ")
        self.assertIn("dal 16/11 · 3 sett.", btc)
        self.assertIn("+33,4%", eth)
        self.assertNotIn("+33,5%", eth)
        pg.click('#scPosB .scRowB[data-t="BTC"]')                                    # popup della moneta: stessa durata
        pg.wait_for_selector("#sheet[open]")
        self.assertIn("· 3 settimane", self.visibile(pg, "#sheetB"))               # non «3 chiusure settimanali»: dal 16/11 al 04/12 le chiusure sono 2
        pg = self.pagina("scd", vista="posizioni")
        self.assertIn("da 3 settimane", self.visibile(pg, "#wkHero"))
        self.assertIn("+33,4%", self.visibile(pg, "#ethCard"))
        pg = self.pagina("scd", vista="simulatore")
        self.assertIn("3 sett.", self.visibile(pg, "#wkTrM button"))
        self.assertEqual(self.errs, [])


    def test_l8_capitale_salvato_non_valido_ignorato(self):
        """R1 · L8: `radarCapS` con `btc` non numerico dava «NaN contratti», con `cap` 1e400 importi infiniti."""
        for salvato in ('{"cap":10000,"btc":"abc"}', '{"cap":1e400,"btc":70}', '{"cap":"abc"}', '{"cap":-5}', '[1,2]', 'null', '{'):
            with self.subTest(salvato=salvato):
                pg = self.pagina(vista="opzioni", init=f"try {{ localStorage.setItem('radarCapS', {salvato!r}); }} catch (e) {{}}")
                self.assertIsNone(pg.evaluate("window.CapU.get()"))
                testo = pg.evaluate("[...document.querySelectorAll('.view')].map(x => x.textContent).join(' ')")
                self.assertNotRegex(testo, r"NaN|Infinity|∞|undefined")
                self.assertIn("53 contratti", self.visibile(pg, "#opPosB"))             # l'esempio del report
                self.assertEqual(self.errs, [])
        pg = self.pagina(vista="opzioni", init="""try { localStorage.setItem('radarCapS', '{"cap":"10000","btc":"70"}'); } catch (e) {}""")
        self.assertEqual(pg.evaluate("window.CapU.get()"), {"cap": 10000, "btc": 70})   # numeri scritti come testo: validi

    def test_l9_valori_del_report_senza_marcatura(self):
        """R1 · L9: `X.regime`, `t.reason`, `giorni`, `vol_pct`, `n` entravano nella pagina come HTML."""
        for vista, sel, clic in (("posizioni", "#ethCard", None), ("posizioni", "#wkDlg", "#wkMore"), ("simulatore", "#wkTrM", None),
                                 ("simulatore", "#sheetB", "#wkTrM button:last-child"), ("opzioni", "#sheetB", "#opPosM"), ("opzioni", "#sheetB", "#opRegM")):
            with self.subTest(vista=vista, clic=clic):
                pg = self.pagina("xss", vista=vista)
                if clic:
                    pg.click(clic)
                    pg.wait_for_selector("dialog[open]")
                self.assertEqual(pg.locator(".xss").count(), 0)
                if clic != "#wkTrM button:last-child" and sel != "#wkTrM":
                    self.assertIn(XSS, pg.text_content(sel))                           # il valore resta leggibile, come testo
                self.assertEqual(self.errs, [])


    def test_l5_asset_fuori_dal_capitale_frasi_coerenti(self):
        """R1 · L5: con BTC fuori dal capitale restavano «nessuna posizione aperta», «meno di 1 contratto», «–» seguito da «indicativo»."""
        fuori = "window.CapU.set({ cap: 10000, btc: 0 })"
        pg = self.pagina("ethflat")                                                   # BTC aperta ma fuori dal capitale, ETH senza posizione
        pg.evaluate(fuori)
        tessera = self.visibile(pg, "#kSum")
        self.assertNotIn("nessuna posizione aperta", tessera)
        self.assertIn("non nel tuo capitale", tessera)
        riga = self.visibile(pg, "#opLine").replace("\n", " ")
        self.assertNotIn("indicativo", riga)
        pg = self.pagina(vista="opzioni")
        pg.evaluate(fuori)
        for sel, clic in (("#opPosB", None), ("#opRegB", None), ("#sheetB", "#opPosM"), ("#sheetB", "#opRegM")):
            with self.subTest(sel=sel, clic=clic):
                if clic:
                    pg.evaluate("document.querySelector('#sheet').close()")
                    pg.click(clic)
                    pg.wait_for_selector("#sheet[open]")
                txt = self.visibile(pg, sel)
                self.assertNotIn("meno di 1 contratto", txt)
                self.assertNotIn("0 contratti", txt)
                self.assertNotRegex(txt, r"–\s*\n?\s*indicativo|valore –|aperta –")
        self.assertIn("non nel tuo capitale", self.visibile(pg, "#sheetB"))
        self.assertEqual(self.errs, [])

    def test_l6_vale_ora_parole_coerenti(self):
        """R1 · L6: «Vale ora (indicativo)» accanto a «prezzo non verificabile»; valore al netto della commissione senza dirlo."""
        txt = self.popup(self.pagina("nv", vista="opzioni"), "#opPosM")
        self.assertIn("Vale ora (non verificabile)", txt)
        self.assertNotIn("Vale ora (indicativo)", txt)
        txt = self.popup(self.pagina(vista="opzioni"), "#opPosM")
        self.assertIn("Vale ora (indicativo)", txt)
        self.assertRegex(txt, r"valore \$[\d.]+ tolta la commissione")
        self.assertEqual(self.errs, [])

    def test_l7_simulatore_importo_e_periodo_fuori_limiti(self):
        """R1 · L7: importo fuori limiti corretto senza dirlo; «0 trade» con rendimento annuo su «0,0 anni»; «(RADAR_ETH_CAPITAL)» a schermo."""
        pg = self.pagina(vista="simulatore")
        pg.click("#simDetOpen")
        pg.click("#sheet button.wkMore >> nth=0")
        pg.wait_for_selector("#simCap", state="visible")
        pg.fill("#simCap", "5")
        pg.dispatch_event("#simCap", "change")
        nota = self.visibile(pg, "#simNote")
        self.assertIn("Importo non valido (minimo $100): calcolato su $100.", nota)
        self.assertIn("$100", pg.inner_text("#simOut") + nota)
        pg.fill("#simCap", "10000")
        pg.dispatch_event("#simCap", "change")
        self.assertNotIn("Importo non valido", pg.inner_text("#simNote"))
        pg.fill("#simStart", pg.evaluate("SD"))                                       # parte dall'ultima chiusura: nessun trade, nessun rendimento annuo
        pg.dispatch_event("#simStart", "change")
        nota = self.visibile(pg, "#simNote")
        self.assertIn("nessun trade nel periodo", nota)
        self.assertNotRegex(nota, r"0,0 anni|l'anno composto|trade l'anno")
        self.assertNotIn("RADAR_ETH_CAPITAL", pg.evaluate("document.body.textContent.replace(document.querySelector('script:not([src])').textContent, '')"))
        self.assertEqual(self.errs, [])

    def test_l2_l1_l10_testi(self):
        """R1 · L2: «alle 01:03» senza UTC · L1: barre «Short simili» senza dire che cosa misurano · L10: righe +$79 e +$68, totale +$148."""
        pg = self.pagina("ox", vista="opzioni", ora="2026-12-04T18:10:00Z")   # orologio fisso: dal 25/12 il contratto di prova è scaduto e l'ora non si mostra più
        import re
        ore = [r for r in self.visibile(pg, "#v-opzioni").split("\n") if re.search(r"\b\d\d:\d\d\b", r)]
        self.assertGreaterEqual(len(ore), 1, ore)                                     # 22/12/2026: l'ora del dato sta nel titolo della pagina
        for riga in ore:
            self.assertIn("UTC", riga)
            self.assertNotIn("UTC UTC", riga)
        txt = self.popup(self.pagina(), "#kPreM")
        self.assertIn("Barre: movimento del prezzo a favore", txt)
        pg = self.pagina()
        pg.evaluate("window.CapU.set({ cap: 500, btc: 50 })")
        testo = self.visibile(pg, "#qPos")
        self.assertRegex(testo, r"(Guadagno protetto|Perdita massima) allo stop: BTC [+−]\d+,\d% \([+−]\$\d+\) · ETH")   # B3: nota a parte
        testo = re.split(r"Guadagno protetto|Perdita massima", testo)[0]           # le righe e il totale, senza la nota B3
        v = [int(x.replace("−", "-").replace("+", "").replace("$", "").replace(".", "")) for x in re.findall(r"[+−]\$[\d.]+", testo)]
        self.assertEqual(len(v), 3, testo)
        self.assertEqual(v[0], v[1] + v[2])                                           # il totale è la somma delle righe a schermo
        self.assertEqual(self.errs, [])

    def test_r2_l4_l6_l7_testi_dello_scanner(self):
        """R2 · L4: «la liquidazione arriva prima dello stop» anche con lo stop al 47% (a 2x la liquidazione è al 50%) · L6: «appena aperta»
        giorni dopo · L7: «con BTC» su BTC, «operabile: non operabile», «stop a −25,0% dall'ingresso» senza dire che è in guadagno."""
        pg = self.pagina("sct", vista="scanner/monete")
        pg.wait_for_selector("#scPosB .scRowB")
        self.assertNotIn("con BTC", self.visibile(pg, '#scPosB .scRowB[data-t="BTC"]'))
        apri = lambda t: (pg.evaluate("document.querySelector('#sheet').close()"), pg.click(f'#scPosB .scRowB[data-t="{t}"]'), pg.wait_for_selector("#sheet[open]"),
                          self.visibile(pg, "#sheetB").replace("\n", " "))[-1]
        shib = apri("SHIB")
        self.assertIn("margine di sicurezza", shib)
        self.assertNotIn("la liquidazione arriva prima dello stop", shib)
        self.assertNotIn("operabile: non operabile", shib)
        self.assertIn("non operabile", shib)
        self.assertIn("la liquidazione arriva prima dello stop", apri("RUNE"))        # stop al 57,5%: a 2x è vero
        doge = apri("DOGE")
        self.assertNotIn("−25,0% dall'ingresso", doge)
        self.assertIn("stop già in guadagno", doge)
        pepe = apri("PEPE")
        self.assertNotIn("appena aperta", pepe)
        self.assertEqual(self.errs, [])


    def test_m1_blocco_w32_senza_data(self):
        """R1 · M1, ripiego: un report con il blocco W3.2 senza `date` (forma vecchia) usa R.date e non si ferma («Invalid time value»)."""
        pg = self.pagina("nodata", vista="simulatore")
        self.assertEqual(self.errs, [])
        self.assertEqual(pg.evaluate("SD"), rep()["date"])
        self.assertIn("chiusura del 3 dic", pg.evaluate("REF.lab"))
        self.assertIn("segnali sulla chiusura del 3 dicembre", self.visibile(self.pagina("nodata", w=1280), "#sub"))
        self.assertEqual(self.errs, [])


if __name__ == "__main__":
    unittest.main()
