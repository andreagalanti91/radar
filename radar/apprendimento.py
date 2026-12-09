"""Auto-apprendimento CONTROLLATO (09/12/2026). Solo dati: nessun avviso Telegram, nessun effetto su W3.2, sullo scanner o sui
registri che legge; nessuna fonte nuova, nessuna regola generata in automatico.

Tre parti, tutte su file che esistono già in data/ (li legge e basta: non li duplica, li aggrega):

1. Registro unico dei segnali e degli esiti, per strumento, dalla data d'avvio di ogni registro (in avanti, mai i backtest):
   - W3.2 BTC ed ETH: trade del report (report["weekly"], report["weekly_eth"], storia di radar.weekly.evaluate); in avanti =
     segnale dal weekly.ASSET_LIVE_START dell'asset; le posizioni aperte prima dell'avvio si contano a parte («pre»);
     confronto con i limiti del backtest di radar/limiti.py (calo dal massimo, perdite di fila, peggiore operazione);
   - diario reale (data/journal.json, radar/journal.py): slittamento e ritardo medi delle esecuzioni vere contro il modello;
   - scanner sulla carta (data/scanner_registro.json), TRX sulla carta (data/trx_carta.json), emergenti V3 sulla carta
     (data/emergenti_carta.json), uscite sulla carta (data/uscite_carta.json), previsioni esterne (data/previsioni_esterne.csv),
     registro dell'eccesso short (data/eccesso_short.csv).
   Per ognuno: segnali, chiusi, aperti, WR, rendimento medio e cumulato; «dentro» / «fuori dai limiti» quando un backtest o una
   soglia sono dichiarati, altrimenti «non dichiarato». Registro mancante, vuoto o illeggibile = stato con il motivo, mai zeri
   inventati; dati vecchi o incoerenti fra fonti = riga in `controlli`.
2. Revisione settimanale (una volta per settimana, al primo giro dopo la domenica UTC; idempotente): valuta SOLO i candidati scritti
   a mano in data/apprendimento_candidati.json, ognuno con un PREREG o una lezione di RESEARCH.md («resta ipotesi», «da seguire
   dal vivo»), SOLO sui dati arrivati dopo la sua data di registrazione (fuori campione puro) e fino alla domenica della
   revisione. Esito «in raccolta» finché mancano le settimane o gli eventi minimi, poi «proposta» o «respinta». La prima
   decisione resta registrata (non si ridecide a ogni nuovo dato). Una proposta NON si applica mai: compare nei dati per
   l'utente con la motivazione e i numeri.
3. Allarmi di deriva (solo dati): uno strumento fuori dai limiti del suo backtest compare in `allarmi` con il dato.

API: giro(report, data_dir, now) -> riepilogo compatto per report["apprendimento"] (data/apprendimento.json scritto solo se
cambia); riepilogo(data_dir) -> lo stesso riepilogo dal file salvato, per la UI.
"""
from __future__ import annotations

import copy
import csv
import io
import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

FILE = "apprendimento.json"
CANDIDATI = "apprendimento_candidati.json"
VERSIONE = 1
MAX_REVISIONI = 52
# giorni oltre i quali un registro che si aggiorna da solo è «vecchio» (riga nei controlli, nessun numero cambiato)
VECCHIO_GIORNI = {"scanner": 9, "trx": 5, "emergenti": 9}   # settimanali: domenica + 2 giorni d'attesa + 7
NOTA = ("Solo dati: registro dei segnali in avanti e revisione settimanale dei candidati preregistrati. Nessuna proposta si "
        "applica da sola: decide l'utente. Nessun avviso.")
NOMI = {"w32_btc": "W3.2 BTC", "w32_eth": "W3.2 ETH", "diario": "Diario reale (W3.2)", "scanner": "Scanner sulla carta",
        "trx": "TRX sulla carta", "emergenti": "Emergenti V3 sulla carta", "uscite_carta": "Uscite sulla carta",
        "previsioni": "Previsioni esterne", "eccesso_short": "Registro eccesso short"}


# ------------------------------------------------------------------ utilità
def _ok(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _r(x, n: int = 2):
    return round(float(x), n) if _ok(x) else None


def _num(x):
    """Numero da CSV/JSON (stringa vuota = None, mai 0)."""
    if _ok(x):
        return float(x)
    try:
        v = float(str(x).replace(",", ".")) if x not in (None, "") else None
    except ValueError:
        return None
    return v if v is not None and math.isfinite(v) else None


def _ts(now) -> pd.Timestamp:
    t = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz="UTC")
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def _pc(x: float, n: int = 1) -> str:
    return (f"{x:+.{n}f}%" if round(x, n) else f"{0:.{n}f}%").replace(".", ",").replace("-", "−")


def _d(x) -> str | None:
    return str(x)[:10] if x else None


def ultima_domenica(now) -> str:
    """Ultima domenica UTC già chiusa (la domenica stessa non è ancora chiusa: vale la precedente)."""
    d = _ts(now).date()
    off = (d.weekday() - 6) % 7 or 7
    return str(d - timedelta(days=off))


def _leggi_json(path: Path):
    """(oggetto, stato): stato = ok | assente | vuoto | illeggibile."""
    if not path.exists():
        return None, "assente"
    try:
        txt = path.read_text()
    except OSError:
        return None, "illeggibile"
    if not txt.strip():
        return None, "vuoto"
    try:
        return json.loads(txt), "ok"
    except ValueError:
        return None, "illeggibile"


def _leggi_csv(path: Path):
    if not path.exists():
        return None, "assente"
    try:
        rows = list(csv.DictReader(io.StringIO(path.read_text())))
    except (OSError, csv.Error):
        return None, "illeggibile"
    return (rows, "ok") if rows else ([], "vuoto")


def _stat(chiusi: list[float]) -> dict:
    """WR, medio e cumulato (composto, in sequenza) dei risultati % chiusi; None se non ce ne sono."""
    v = [float(x) for x in chiusi if _ok(x)]
    if not v:
        return {"wr": None, "medio_pct": None, "cumulato_pct": None}
    cum = 1.0
    for x in v:
        cum *= 1 + x / 100
    return {"wr": round(sum(x > 0 for x in v) / len(v) * 100, 1), "medio_pct": round(sum(v) / len(v), 2),
            "cumulato_pct": round((cum - 1) * 100, 2)}


def _assente(sid: str, stato: str, motivo: str | None = None) -> dict:
    return {"nome": NOMI.get(sid, sid), "stato": stato, "motivo": motivo or f"registro {stato}", "n_segnali": None,
            "chiusi": None, "aperti": None, "wr": None, "medio_pct": None, "cumulato_pct": None,
            "limiti": {"stato": "non valutabile"}}


def _vecchio(controlli: list, sid: str, giorno: str | None, now: pd.Timestamp) -> None:
    if not giorno:
        return
    try:
        eta = (now.normalize() - pd.Timestamp(giorno[:10])).days
    except ValueError:
        return
    if eta > VECCHIO_GIORNI[sid]:
        controlli.append(f"{NOMI[sid]}: dati fermi al {giorno[:10]} ({eta} giorni)")


# ------------------------------------------------------------------ strumenti
def _diario_asset(journal: dict | None, asset: str) -> dict:
    """Esecuzioni vere W3.2 di un asset contro i prezzi del modello (journal.compare: slittamento %, ritardo in ore)."""
    from . import journal as J
    tr = [t for t in (journal or {}).get("trades") or [] if t.get("strategy") in ("w2", "w3") and J.asset_of(t) == asset]
    if not tr:
        return {"n": 0, "stato": "nessuna operazione vera registrata"}
    cs, res = [], []
    for t in tr:
        try:
            c = t.get("compare") or J.compare(copy.deepcopy(t)).get("compare") or {}
        except Exception:  # noqa: BLE001   operazione scritta a metà: si salta, non si inventa
            c = {}
        cs.append(c)
        if t.get("exit") and _ok(t.get("result_pct")):
            res.append(t["result_pct"])

    def m(k):
        v = [c[k] for c in cs if _ok(c.get(k))]
        return round(sum(v) / len(v), 3) if v else None
    return {"n": len(tr), "chiusi": sum(bool(t.get("exit")) for t in tr), "risultati": _stat(res),
            "slip_ingresso_pct": m("slip_entry_pct"), "slip_uscita_pct": m("slip_exit_pct"),
            "ritardo_ingresso_h": m("delay_entry_h"), "ritardo_uscita_h": m("delay_exit_h"),
            "effetto_usd": _r(sum(c["effect_usd"] for c in cs if _ok(c.get("effect_usd")))) if any(
                _ok(c.get("effect_usd")) for c in cs) else None}


def _w32(report: dict, asset: str, journal: dict | None, controlli: list) -> dict:
    from . import weekly
    sid = "w32_btc" if asset == "BTC" else "w32_eth"
    w = (report or {}).get("weekly" if asset == "BTC" else "weekly_eth")
    h = (w or {}).get("history") or {}
    if not w or not isinstance(h.get("trades"), list):
        return _assente(sid, "assente", f"W3.2 {asset} non presente nel report di questo giro")
    live = weekly.ASSET_LIVE_START.get(asset, weekly.LIVE_START)
    trades = h["trades"]
    avanti = [t for t in trades if (t.get("signal") or "") >= live]
    pre = [t for t in trades if (t.get("signal") or "") < live and (t.get("reason") == "open" or (t.get("exit") or "") >= live)]
    chiusi = [t for t in avanti if t.get("reason") != "open" and t.get("exit")]
    aperti = [t for t in avanti if t.get("reason") == "open"]
    out = {"nome": NOMI[sid], "stato": "ok", "avvio": live, "n_segnali": len(avanti), "chiusi": len(chiusi),
           "aperti": len(aperti), **_stat([t.get("pnl_pct") for t in chiusi]),
           "aperti_pnl_pct": [_r(t.get("pnl_pct")) for t in aperti],
           "pre": {"n": len(pre), "aperte": sum(t.get("reason") == "open" for t in pre),
                   "nota": "posizioni nate prima dell'avvio dal vivo: non contano nei segnali in avanti"},
           "unita": "% sul capitale dell'asset (modello, 1x)"}
    try:
        from . import limiti
        g = limiti.compute(w, asset, journal)
        out["limiti"] = {"stato": "dentro" if g["inside"] else "fuori dai limiti",
                         "dato": limiti.page_line(g), "riferimento": dict(g["limits"]), "fonte": "radar/limiti.py"}
    except Exception as e:  # noqa: BLE001
        out["limiti"] = {"stato": "non valutabile", "dato": f"calcolo non riuscito ({type(e).__name__})"}
    out["diario"] = _diario_asset(journal, asset)
    # coerenza fra fonti: segnale del diario (ref) contro la posizione del modello
    ref = ((journal or {}).get("ref") or {}).get("w2" if asset == "BTC" else "w2_eth") or {}
    if w.get("status") in ("aperto", "uscita") and ref.get("signal_date") and ref["signal_date"] != w.get("signal_date"):
        controlli.append(f"W3.2 {asset}: il diario punta al segnale del {ref['signal_date']}, il modello al "
                         f"{w.get('signal_date')} (fonti incoerenti)")
    return out


def _diario(journal: dict | None, stato: str) -> dict:
    if stato != "ok":
        return _assente("diario", stato)
    a = {k: _diario_asset(journal, k) for k in ("BTC", "ETH")}
    n = sum(x["n"] for x in a.values())
    return {"nome": NOMI["diario"], "stato": "ok" if n else "vuoto", "motivo": None if n else "nessuna operazione vera registrata",
            "n_segnali": n, "chiusi": sum(x.get("chiusi", 0) for x in a.values()),
            "aperti": n - sum(x.get("chiusi", 0) for x in a.values()), "per_asset": a,
            "limiti": {"stato": "vedi W3.2 (limiti.real_check)"}}


def _scanner(dd: Path, now: pd.Timestamp, controlli: list) -> dict:
    reg, st = _leggi_json(dd / "scanner_registro.json")
    if st != "ok" or not isinstance(reg, dict) or not isinstance(reg.get("operazioni"), list):
        return _assente("scanner", st if st != "ok" else "illeggibile")
    ops = reg["operazioni"]
    avanti = [o for o in ops if not o.get("pre")]
    ch = [o for o in avanti if o.get("usc")]
    S = reg.get("settimane") or []
    _vecchio(controlli, "scanner", S[-1].get("settimana") if S else None, now)
    curva = _num(S[-1].get("carta")) if S else None
    out = {"nome": NOMI["scanner"], "stato": "ok" if ops else "vuoto", "avvio": reg.get("inizio"), "n_segnali": len(avanti),
           "chiusi": len(ch), "aperti": len(avanti) - len(ch), **_stat([o.get("rend") for o in ch]),
           "stimati": sum(bool(o.get("stimato")) for o in ch), "pre": sum(bool(o.get("pre")) for o in ops),
           "unita": "% sul prezzo per operazione; cumulato = curva a pesi uguali (base 100)",
           "limiti": {"stato": "non dichiarato", "dato": "nessun backtest dichiarato per il registro dello scanner"}}
    out["cumulato_pct"] = _r(curva - 100) if curva is not None else None
    return out


def _trx(dd: Path, now: pd.Timestamp, controlli: list) -> dict:
    reg, st = _leggi_json(dd / "trx_carta.json")
    if st != "ok" or not isinstance(reg, dict) or not isinstance(reg.get("operazioni"), list):
        return _assente("trx", st if st != "ok" else "illeggibile")
    ini = reg.get("inizio") or ""
    ops = [o for o in reg["operazioni"] if (o.get("ingresso") or "") >= ini]
    ch = [o for o in ops if o.get("stato") == "chiusa"]
    cap0 = _num(reg.get("capitale")) or 10000.0
    _vecchio(controlli, "trx", reg.get("dati_fino"), now)
    # calo del conto sulla carta, operazione per operazione (le chiuse in sequenza, poi l'aperta al prezzo corrente)
    eq, picco, dd_min = cap0, cap0, 0.0
    for o in ch + [o for o in ops if o.get("stato") == "aperta"]:
        p = _num(o.get("pnl_pct"))
        if p is None:
            continue
        eq *= 1 + p / 100
        picco = max(picco, eq)
        dd_min = min(dd_min, eq / picco - 1)
    out = {"nome": NOMI["trx"], "stato": "ok", "avvio": ini, "n_segnali": len(ops), "chiusi": len(ch),
           "aperti": len(ops) - len(ch), **_stat([o.get("pnl_pct") for o in ch]), "calo_pct": round(dd_min * 100, 2),
           "unita": "% sul capitale di carta (10.000 $)"}
    if _ok(_num(reg.get("capitale_chiuse"))):
        out["cumulato_pct"] = round((_num(reg["capitale_chiuse"]) / cap0 - 1) * 100, 2)
    rif = None
    try:
        from .scanner import TRX_RIF
        rif = TRX_RIF
    except Exception:  # noqa: BLE001
        pass
    if rif and _ok(rif.get("dd")):
        fuori = dd_min * 100 < rif["dd"]
        out["limiti"] = {"stato": "fuori dai limiti" if fuori else "dentro",
                         "dato": f"calo {_pc(out['calo_pct'], 2)} operazione per operazione (backtest dal 06/2020: {_pc(rif['dd'])}, "
                                 "giornaliero)",
                         "riferimento": {"dd_pct": rif["dd"], "wr": rif.get("wr"), "n": rif.get("n")},
                         "fonte": "radar/scanner.py TRX_RIF (OSSERVAZIONE-TRX.md)"}
    else:
        out["limiti"] = {"stato": "non valutabile", "dato": "riferimento del backtest non leggibile"}
    return out


def _emergenti(dd: Path, now: pd.Timestamp, controlli: list) -> dict:
    reg, st = _leggi_json(dd / "emergenti_carta.json")
    if st != "ok" or not isinstance(reg, dict):
        return _assente("emergenti", st)
    ini = reg.get("inizio") or ""
    ch = [c for c in reg.get("chiuse") or [] if (c.get("ing") or "") >= ini]
    ap = reg.get("posizioni") or []
    _vecchio(controlli, "emergenti", reg.get("dati_fino"), now)
    dd_ = _num(reg.get("dd"))
    lim = _num((reg.get("soglie") or {}).get("dd_min"))
    out = {"nome": NOMI["emergenti"], "stato": "ok", "avvio": ini, "n_segnali": len(ch) + len(ap) + len(reg.get("esclusi") or []),
           "chiusi": len(ch), "aperti": len(ap), "esclusi": len(reg.get("esclusi") or []),
           **_stat([c.get("pnl") for c in ch]), "unita": "% sul margine per operazione; cumulato = budget di carta"}
    out["cumulato_pct"] = _r(_num(reg.get("rendimento")))
    out["calo_pct"] = _r(dd_)
    if dd_ is not None and lim is not None:
        out["limiti"] = {"stato": "fuori dai limiti" if dd_ < lim else "dentro",
                         "dato": f"DD giornaliero del budget {_pc(dd_, 2)} (soglia del PREREG in avanti {_pc(lim, 0)})",
                         "riferimento": {"dd_pct": lim}, "fonte": "research/emergenti/PREREG-AVANTI-V3.md"}
    else:
        out["limiti"] = {"stato": "non valutabile", "dato": "DD o soglia mancanti nel registro"}
    return out


def _uscite(dd: Path) -> dict:
    reg, st = _leggi_json(dd / "uscite_carta.json")
    if st != "ok" or not isinstance(reg, dict) or not isinstance(reg.get("eventi"), list):
        return _assente("uscite_carta", st if st != "ok" else "illeggibile")
    ev = reg["eventi"]
    pos: dict = {}
    for e in ev:
        pos.setdefault((e.get("asset"), e.get("ingresso")), []).append(e)
    regole = sorted({e.get("regola") for e in ev if e.get("regola") and e.get("regola") != "W3.2"})
    per = {}
    for k in regole:
        res, diff, aperti = [], [], 0
        for (a, ing), es in pos.items():
            w = next((e for e in es if e.get("regola") == "W3.2" and e.get("tipo") == "chiusura"), None)
            mine = [e for e in es if e.get("regola") == k and e.get("tipo") in ("uscita_meta", "stop_20")]
            q = sum(_num(e.get("quota")) or 0 for e in mine)
            if w is None and q < 1 - 1e-9:
                aperti += 1
                continue
            w_mv = _num(w.get("movimento_pct")) if w else 0.0
            mv = sum((_num(e.get("quota")) or 0) * (_num(e.get("movimento_pct")) or 0) for e in mine) + max(0.0, 1 - q) * (w_mv or 0)
            res.append(round(mv, 2))
            if w is not None:
                diff.append(round(mv - (w_mv or 0), 2))
        per[k] = {"chiusi": len(res), "aperti": aperti, **_stat(res),
                  "differenza_media_punti": round(sum(diff) / len(diff), 2) if diff else None,
                  "meglio_di_w32": sum(x > 0 for x in diff)}
    return {"nome": NOMI["uscite_carta"], "stato": "ok" if ev else "vuoto", "avvio": "2026-11-01", "n_segnali": len(pos),
            "chiusi": sum(1 for es in pos.values() if any(e.get("regola") == "W3.2" and e.get("tipo") == "chiusura" for e in es)),
            "aperti": sum(1 for es in pos.values() if not any(e.get("regola") == "W3.2" and e.get("tipo") == "chiusura" for e in es)),
            "wr": None, "medio_pct": None, "cumulato_pct": None, "per_regola": per,
            "ricostruiti": sum(bool(e.get("ricostruito")) for e in ev),
            "unita": "punti % di movimento del prezzo pesati per quota (senza costi)",
            "limiti": {"stato": "non dichiarato", "dato": "lo studio (lezione 135) non dichiara limiti per regola"}}


def _previsioni(dd: Path) -> dict:
    rows, st = _leggi_csv(dd / "previsioni_esterne.csv")
    if st != "ok":
        return _assente("previsioni", st)
    c = {s: sum((r.get("stato") or "") == s for r in rows) for s in ("aperta", "parziale", "riuscita", "fallita", "scaduta")}
    dec = c["riuscita"] + c["fallita"]
    return {"nome": NOMI["previsioni"], "stato": "ok", "avvio": min((r.get("data") or "") for r in rows) or None,
            "n_segnali": len(rows), "chiusi": c["riuscita"] + c["fallita"] + c["scaduta"], "aperti": c["aperta"] + c["parziale"],
            "wr": round(c["riuscita"] / dec * 100, 1) if dec else None, "medio_pct": None, "cumulato_pct": None, "esiti": c,
            "unita": "WR = riuscite / (riuscite + fallite); le scadute non contano",
            "limiti": {"stato": "non applicabile", "dato": "previsioni di terzi, nessun backtest"}}


def _eccesso(dd: Path) -> dict:
    rows, st = _leggi_csv(dd / "eccesso_short.csv")
    if st != "ok":
        return _assente("eccesso_short", st)
    ch = [r for r in rows if _num(r.get("dlog")) is not None]
    v = [_num(r["dlog"]) for r in ch]
    return {"nome": NOMI["eccesso_short"], "stato": "ok", "avvio": "2026-11-01", "n_segnali": len(rows), "chiusi": len(ch),
            "aperti": len(rows) - len(ch), "wr": round(sum(x > 0 for x in v) / len(v) * 100, 1) if v else None,
            "medio_pct": None, "cumulato_pct": None, "dlog_medio": round(sum(v) / len(v), 4) if v else None,
            "unita": "Δlog sul capitale del trade (vendere metà all'evento contro W3.2)",
            "limiti": {"stato": "non applicabile", "dato": "ipotesi (lezione 141): si valuta come candidato"}}


def registro(report: dict | None, data_dir, now=None) -> tuple[dict, list[str]]:
    """(strumenti, controlli). Ogni fonte in try: una rotta non ferma le altre."""
    dd, now, controlli = Path(data_dir), _ts(now), []
    journal, jst = _leggi_json(dd / "journal.json")
    if jst not in ("ok", "assente"):
        controlli.append(f"diario data/journal.json {jst}: confronto reale/modello non disponibile")
    journal = journal if isinstance(journal, dict) else None
    passi = {"w32_btc": lambda: _w32(report or {}, "BTC", journal, controlli),
             "w32_eth": lambda: _w32(report or {}, "ETH", journal, controlli),
             "diario": lambda: _diario(journal, "ok" if journal is not None else (jst if jst != "ok" else "illeggibile")),
             "scanner": lambda: _scanner(dd, now, controlli), "trx": lambda: _trx(dd, now, controlli),
             "emergenti": lambda: _emergenti(dd, now, controlli), "uscite_carta": lambda: _uscite(dd),
             "previsioni": lambda: _previsioni(dd), "eccesso_short": lambda: _eccesso(dd)}
    out = {}
    for sid, fn in passi.items():
        try:
            out[sid] = fn()
        except Exception as e:  # noqa: BLE001
            out[sid] = _assente(sid, "errore", f"calcolo non riuscito ({type(e).__name__}: {str(e)[:80]})")
            controlli.append(f"{NOMI[sid]}: calcolo non riuscito ({type(e).__name__})")
    return out, controlli


def allarmi(strumenti: dict) -> list[dict]:
    """Deriva: strumenti fuori dai limiti del loro backtest (solo dati, nessun avviso)."""
    return [{"strumento": sid, "nome": s.get("nome"), "stato": "fuori dai limiti", "dato": (s.get("limiti") or {}).get("dato")}
            for sid, s in strumenti.items() if (s.get("limiti") or {}).get("stato") == "fuori dai limiti"]


# ------------------------------------------------------------------ candidati e revisione settimanale
def _ev_eccesso(c: dict, dd: Path, reg: str, dom: str) -> dict:
    rows, st = _leggi_csv(dd / (c.get("file") or "eccesso_short.csv"))
    if st not in ("ok", "vuoto"):
        return {"fonte": st}
    oos = [r for r in rows or [] if (r.get("evento") or "") > reg and (r.get("evento") or "") <= dom]
    ch = [r for r in oos if _num(r.get("dlog")) is not None and (r.get("uscita") or "") <= dom]
    pos = sum(_num(r["dlog"]) > 0 for r in ch)
    S = c.get("soglia") or {}
    num, den = int(S.get("positivi_num", 2)), int(S.get("positivi_den", 3))   # frazione esatta: 2/3, niente arrotondamenti
    return {"fonte": "ok", "eventi": len(ch),
            "numeri": {"eventi_fuori_campione": len(oos), "chiusi": len(ch), "positivi": pos,
                       "dlog_medio": round(sum(_num(r["dlog"]) for r in ch) / len(ch), 4) if ch else None,
                       "esclusi_prima_della_registrazione": sum((r.get("evento") or "") <= reg for r in rows or [])},
            "passa": bool(ch) and pos * den >= num * len(ch),
            "perche": f"{pos}/{len(ch)} eventi chiusi con Δlog > 0 (soglia: almeno {num}/{den})"}


def _ev_emergenti(c: dict, dd: Path, reg: str, dom: str) -> dict:
    obj, st = _leggi_json(dd / (c.get("file") or "emergenti_carta.json"))
    if st != "ok" or not isinstance(obj, dict):
        return {"fonte": st}
    ch = [x for x in obj.get("chiuse") or [] if (x.get("ing") or "") >= reg and (x.get("usc") or "") <= dom]
    n = len(ch)
    wr = round(sum((_num(x.get("pnl")) or 0) > 0 for x in ch) / n * 100, 1) if n else None
    S = c.get("soglia") or {}
    rend, dd_ = _num(obj.get("rendimento")), _num(obj.get("dd"))
    fase = ((obj.get("verifica") or {}).get("fase_btc_long") or {}).get("ok")
    cond = {"wr": wr is not None and wr >= S.get("wr_min", 50),
            "rendimento": rend is not None and rend > S.get("rendimento_min", 0),
            "dd": dd_ is not None and dd_ >= S.get("dd_min", -25),
            "fase_btc_long": bool(fase) if S.get("fase_btc_long", True) else True}
    no = [k for k, v in cond.items() if not v]
    return {"fonte": "ok", "eventi": n, "numeri": {"chiuse": n, "wr": wr, "rendimento_pct": rend, "dd_pct": dd_,
                                                     "fase_btc_long_ok": bool(fase), "condizioni": cond},
            "passa": not no, "perche": "tutte le condizioni del PREREG valgono" if not no else "non valgono: " + ", ".join(no)}


METRICHE = {"eccesso_short_dlog": _ev_eccesso, "emergenti_v3": _ev_emergenti}


def valuta(c: dict, data_dir, dom: str) -> dict:
    """Esito di un candidato alla domenica `dom`, solo sui dati dopo la sua registrazione."""
    base = {"id": c.get("id"), "descrizione": c.get("descrizione"), "fonte": c.get("fonte"), "registrato": c.get("registrato")}
    if "PREREG" not in str(c.get("fonte") or "") and "ezione" not in str(c.get("fonte") or ""):
        return base | {"esito": "non valutabile", "motivazione": "senza PREREG né lezione: non si valuta"}
    fn = METRICHE.get(c.get("metrica"))
    reg = _d(c.get("registrato"))
    if fn is None or not reg:
        return base | {"esito": "non valutabile", "motivazione": "metrica sconosciuta o data di registrazione mancante"}
    sett = max(0, (date.fromisoformat(dom) - date.fromisoformat(reg)).days // 7)
    smin, emin = int(c.get("settimane_minime") or 0), int(c.get("eventi_minimi") or 0)
    v = fn(c, Path(data_dir), reg, dom)
    out = base | {"settimane": sett, "settimane_minime": smin, "eventi_minimi": emin, "eventi": v.get("eventi", 0),
                  "numeri": v.get("numeri")}
    if v.get("fonte") != "ok":
        return out | {"esito": "in raccolta", "motivazione": f"fonte {v.get('fonte')}: nessun dato fuori campione"}
    if sett < smin or out["eventi"] < emin:
        parti = ([f"{sett}/{smin} settimane"] if smin else []) + [f"{out['eventi']}/{emin} eventi fuori campione"]
        return out | {"esito": "in raccolta", "motivazione": ", ".join(parti)}
    return out | {"esito": "proposta" if v["passa"] else "respinta", "motivazione": v["perche"]}


def carica_candidati(data_dir) -> tuple[list, str | None]:
    obj, st = _leggi_json(Path(data_dir) / CANDIDATI)
    if st != "ok":
        return [], f"elenco dei candidati {st}"
    lst = obj.get("candidati") if isinstance(obj, dict) else obj
    return (lst, None) if isinstance(lst, list) else ([], "elenco dei candidati senza lista «candidati»")


def revisione(stato: dict, data_dir, now) -> bool:
    """Revisione della settimana chiusa (ultima domenica UTC), una sola volta: True se è stata fatta ora."""
    dom = ultima_domenica(now)
    revs = stato.setdefault("revisioni", [])
    if any(r.get("settimana") == dom for r in revs):
        return False
    dec = stato.setdefault("decisioni", {})
    cands, err = carica_candidati(data_dir)
    righe = []
    for c in cands:
        try:
            e = valuta(c, data_dir, dom)
        except Exception as ex:  # noqa: BLE001
            e = {"id": c.get("id"), "esito": "non valutabile", "motivazione": f"errore ({type(ex).__name__})"}
        k = e.get("id")
        if k in dec:   # una decisione presa resta: si riportano i numeri di oggi accanto
            e = e | {"esito": dec[k]["esito"], "motivazione": dec[k]["motivazione"], "decisa_il": dec[k]["settimana"],
                     "numeri_alla_decisione": dec[k]["numeri"]}
        elif e["esito"] in ("proposta", "respinta"):
            dec[k] = {"esito": e["esito"], "settimana": dom, "numeri": e.get("numeri"), "motivazione": e["motivazione"]}
            e["decisa_il"] = dom
        righe.append(e)
    revs.append({"settimana": dom, "eseguita": _ts(now).strftime("%Y-%m-%dT%H:%MZ"), "candidati": righe,
                 **({"errore": err} if err else {})})
    stato["revisioni"] = revs[-MAX_REVISIONI:]
    return True


# ------------------------------------------------------------------ giro, file e riepilogo
VOLATILI = ("aperti_pnl_pct",)   # cambiano a ogni giro: nel riepilogo del giro sì, nel file no (niente riscritture orarie)


def _per_file(stato: dict) -> dict:
    s = copy.deepcopy(stato)
    for x in (s.get("strumenti") or {}).values():
        for k in VOLATILI:
            x.pop(k, None)
        if (x.get("limiti") or {}).get("stato") == "dentro":
            x["limiti"].pop("dato", None)   # il calo di oggi cambia ogni ora; fuori dai limiti il dato resta
    s.pop("aggiornato", None)
    return s


def compatto(stato: dict) -> dict:
    rev = (stato.get("revisioni") or [None])[-1] or {}
    cand = rev.get("candidati") or []
    strum = {}
    for sid, s in (stato.get("strumenti") or {}).items():
        strum[sid] = {k: s.get(k) for k in ("nome", "stato", "motivo", "avvio", "n_segnali", "chiusi", "aperti", "wr",
                                             "medio_pct", "cumulato_pct", "unita") if s.get(k) is not None}
        strum[sid]["limiti"] = {k: v for k, v in (s.get("limiti") or {}).items() if k in ("stato", "dato")}
        for k in ("aperti_pnl_pct", "calo_pct", "per_regola", "esiti", "dlog_medio"):
            if s.get(k) is not None:
                strum[sid][k] = s[k]
        if s.get("diario"):
            d = s["diario"]
            strum[sid]["diario"] = {k: d.get(k) for k in ("n", "chiusi", "slip_ingresso_pct", "slip_uscita_pct",
                                                          "ritardo_ingresso_h", "ritardo_uscita_h", "stato") if d.get(k) is not None}
    return {"versione": VERSIONE, "aggiornato": stato.get("aggiornato"), "strumenti": strum,
            "allarmi": stato.get("allarmi") or [], "controlli": stato.get("controlli") or [],
            "revisione": {"settimana": rev.get("settimana"), "eseguita": rev.get("eseguita"),
                          "candidati": [{k: c.get(k) for k in ("id", "descrizione", "fonte", "esito", "motivazione", "settimane",
                                                               "settimane_minime", "eventi", "eventi_minimi", "numeri", "decisa_il")
                                         if c.get(k) is not None} for c in cand]} if rev else None,
            "proposte": [{"id": c.get("id"), "motivazione": c.get("motivazione"), "numeri": c.get("numeri")}
                         for c in cand if c.get("esito") == "proposta"],
            "nota": NOTA}


def carica(data_dir) -> dict:
    obj, _ = _leggi_json(Path(data_dir) / FILE)
    return obj if isinstance(obj, dict) else {}


def giro(report: dict | None, data_dir, now=None) -> dict:
    """Un giro: registro, allarmi, revisione settimanale (se dovuta). Salva data/apprendimento.json solo se cambia.
    Ritorna il riepilogo compatto per report["apprendimento"]."""
    dd, now = Path(data_dir), _ts(now)
    prev = carica(dd)
    strumenti, controlli = registro(report, dd, now)
    stato = {"versione": VERSIONE, "strumenti": strumenti, "allarmi": allarmi(strumenti), "controlli": controlli,
             "revisioni": copy.deepcopy(prev.get("revisioni") or []), "decisioni": copy.deepcopy(prev.get("decisioni") or {})}
    fatta = revisione(stato, dd, now)
    nuovo = _per_file(stato)
    if nuovo != _per_file(prev):
        from .data import write_atomic
        nuovo["aggiornato"] = now.strftime("%Y-%m-%dT%H:%MZ")
        dd.mkdir(parents=True, exist_ok=True)
        write_atomic(dd / FILE, json.dumps(nuovo, ensure_ascii=False, indent=1, default=str) + "\n")
        stato["aggiornato"] = nuovo["aggiornato"]
    else:
        stato["aggiornato"] = prev.get("aggiornato")
    out = compatto(stato)
    for a in out["allarmi"]:
        print(f"[apprendimento] fuori dai limiti: {a['nome']} · {a['dato']}")
    for c in controlli:
        print(f"[apprendimento] controllo: {c}")
    if fatta:
        r = stato["revisioni"][-1]
        print(f"[apprendimento] revisione della settimana {r['settimana']}: "
              + (", ".join(f"{c.get('id')} {c.get('esito')}" for c in r["candidati"]) or "nessun candidato"))
    return out


def riepilogo(data_dir) -> dict | None:
    """Riepilogo per la UI dal file salvato (senza i campi che cambiano a ogni giro); None se il file non c'è."""
    s = carica(data_dir)
    return compatto(s) if s else None
