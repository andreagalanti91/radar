"""Avviso Telegram settimanale dello scanner (richiesta dell'utente del 09/12/2026: «Anche le posizioni aperte sullo scanner devono
passare dalla notifica telegram, sennò non mi accorgo»). SOLO INFORMATIVO, come lo scanner (scanner.AVVISO): nessun ordine, nessun
effetto su scanner, registro sulla carta e W3.2.

Quando: un messaggio per settimana dello scanner (data/scanner.json, chiave "settimana" = domenica UTC), al primo giro in cui il
risultato è definitivo. Un risultato provvisorio si aspetta fino a PROVV_FINO_GIORNI giorni dopo la domenica (come scanner.giro,
che fino ad allora ricalcola); oltre la finestra parte com'è, con la nota «provvisorio». Una settimana più vecchia di
MAX_RITARDO_GIORNI giorni non si annuncia più (superata dalla successiva). Notte silenziosa 23:00–07:00 Europe/Rome (come
radar/avvisi_mercato.py e radar/conferme.py): il risultato pronto di notte (lunedì ~01:06 in Italia) parte al primo giro dalle 07:00.

Dedupe: st["scanner_telegram"]["settimane"][<domenica>] scritto SOLO se Telegram conferma l'invio; un invio fallito si ripropone al
giro dopo, un giro ripetuto non manda un secondo messaggio.

Contenuto: titolo (📋 riepilogo) con la data della settimana; nuove posizioni (moneta, lato, prezzo d'ingresso = apertura del lunedì
quando già nota, altrimenti stimato con la chiusura della domenica e marcato «~», stop e sua distanza, leva massima compatibile, e
dal 14/12/2026 «500 $ = X unità · stop −Y $» con l'importo per posizione di radar.scanner.IMPORTO_POSIZIONE); uscite (moneta, lato, risultato %, «stimato» con
il prezzo della domenica); aperte (conteggio long/short, media non realizzata, protette, impatto ±10% con beta 1); le 3 aperte migliori
e peggiori; link alla sezione Scanner; riga finale «Solo informativo». Settimana senza nuove né uscite: riepilogo breve, una riga per
sezione. Elenchi lunghi troncati con «e altre N»; il testo resta sotto il limite di Telegram (LIMITE caratteri).
Controlli: risultato assente, senza righe o senza la settimana = nessun messaggio (riga nel log); nessun dato inventato (risultato di
un'uscita senza prezzi = «risultato n.d.»).
"""
from __future__ import annotations

import math
from datetime import date, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from . import telegram as tg

KEY = "scanner_telegram"
PROVV_FINO_GIORNI = 2          # come scanner.PROVV_FINO_GIORNI
MAX_RITARDO_GIORNI = 7         # oltre: settimana superata, nessun messaggio
NOTTE = (23, 7)                # 23:00–07:00 Europe/Rome, come avvisi_mercato.NOTTE e conferme.NOTTE
ROMA = ZoneInfo("Europe/Rome")
MAX_RIGHE = 8                  # righe per elenco prima di «e altre N»
TOP = 3                        # aperte migliori e peggiori
LIMITE = 3900                  # Telegram: 4096 caratteri dopo il parsing; margine per le entità
TENUTE = 12                    # settimane ricordate nello stato
SOLO_INFO = "Solo informativo: non è un segnale per mettere capitale."
MOTIVO = {"trailing": "uscita automatica", "trail": "uscita automatica", "stop iniziale": "stop iniziale", "stop": "stop iniziale",
          "oltre la EMA 21": "media a 21 settimane", "ema": "media a 21 settimane", "distribuzione": "distribuzione",
          "dist": "distribuzione"}


def _ok(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _ts(x) -> pd.Timestamp:
    t = pd.Timestamp(x)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def notte(now) -> bool:
    h = _ts(now).tz_localize("UTC").tz_convert(ROMA).hour
    return h >= NOTTE[0] or h < NOTTE[1]


# ---------------------------------------------------------------- formato

def prezzo(x) -> str:
    """Prezzo di una moneta: regola dei dollari (punto delle migliaia, centesimi solo sotto 100 $), con 4 cifre significative
    sotto 1 $ («$0,1236», «$0,00000352»)."""
    if not _ok(x) or x <= 0:
        return "n.d."
    if x >= 100:
        return tg.usd(x)
    if x >= 1:
        return tg.usd_c(x)
    n = max(2, 3 - math.floor(math.log10(x)))
    s = f"{x:.{n}f}".rstrip("0")
    if len(s.split(".")[1]) < 2:
        s = f"{x:.2f}"
    return "$" + s.replace(".", ",")


def _pc1(x: float) -> str:
    return tg.pc(x, 1)


def _leva(x) -> str:
    if not _ok(x):
        return "leva n.d."
    v = f"{x:.1f}".replace(".", ",").removesuffix(",0")
    return f"leva max {v}x"


def _sg(lato: str) -> int:
    return 1 if lato == "long" else -1


def _rend_aperta(r: dict) -> float | None:
    """Rendimento non realizzato % di una posizione aperta (non nuova): mv dello scanner o dai prezzi."""
    if r.get("evento") == "ingresso":
        return None
    if _ok(r.get("mv")):
        return float(r["mv"])
    if _ok(r.get("px_in")) and _ok(r.get("ult")) and r["px_in"] > 0:
        return (r["ult"] / r["px_in"] - 1) * _sg(r["lato"]) * 100
    return None


def _migliaia(x: float, d: int) -> str:
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def quantita(importo: float, px: float) -> str:
    """Unità comprate con `importo` $ a leva 1x: «512,3», «1.234», «103.412.000»; sotto 10 unità 3 decimali."""
    q = importo / px
    return _migliaia(q, 0 if q >= 1000 else 1 if q >= 10 else 3)


def dollari(x: float) -> str:
    """Dollari come «335 $» (sopra 100 $ senza centesimi) o «12,40 $»."""
    return _migliaia(abs(x), 0 if abs(x) >= 100 else 2) + " $"


def riga_nuova(r: dict, importo: float | None = None) -> str:
    """«🟢 ALGO LONG · $0,1236 · stop $0,0692 (44,0%) · leva max 2x» e, con `importo`, «500 $ = 4.044 unità · stop −220 $».
    Ingresso del lunedì: prezzo e stop esatti (senza «~») quando px_fonte = «apertura lunedì» (apertura vera, radar/scanner.py
    prezzi_ingressi); «~» se stimati con la chiusura della domenica (px_fonte «chiusura domenica», o riga senza px_in: ult e
    d_stop_in dello stop stimato). Perdita allo stop = importo × distanza dello stop dall'ingresso (leva 1x)."""
    lato = r["lato"]
    nuovo = r.get("evento") == "ingresso"
    noto = _ok(r.get("px_in")) and r["px_in"] > 0 and (not nuovo or bool(r.get("px_fonte")))   # prezzo d'ingresso calcolato
    vero = noto and (not nuovo or r.get("px_fonte") == "apertura lunedì")
    px_in, stima = (r["px_in"], "" if vero else "~") if noto else (r.get("ult"), "~")
    ok_px = _ok(px_in) and px_in > 0
    d = r.get("d_stop_in")
    if _ok(d) and ok_px:
        lv = r["trail"] if noto and _ok(r.get("trail")) else px_in * (1 - _sg(lato) * d / 100)
        st = f"stop {stima}{prezzo(lv)} ({tg.num(abs(d), 1)}%)"
    else:
        st = "stop n.d."
    ing = f"{stima}{prezzo(px_in)}" if ok_px else "ingresso n.d."
    out = f"{tg.ICON.get(lato, '⚪')} <b>{tg.esc(r['t'])}</b> {tg.side_up(lato)} · {ing} · {st} · {_leva(r.get('lev_max'))}"
    if importo and ok_px:
        perdita = f"stop {stima}{'−' if d >= 0 else '+'}{dollari(importo * d / 100)}" if _ok(d) else "stop n.d."
        out += f"\n    {tg.num(importo, 0)} $ = {stima}{quantita(importo, px_in)} unità · {perdita}"
    return out


def esito_uscita(r: dict, chiuse: list[dict] | None = None) -> tuple[float | None, bool]:
    """(risultato %, stimato) di un'uscita: prezzo d'uscita dello scanner (px_out, uscita in settimana) o chiusura della domenica
    (uscita decisa la domenica, esegue lunedì: stimato); senza prezzo d'ingresso, il registro sulla carta se ha l'operazione."""
    lato, px_in = r.get("da"), r.get("px_in")
    if lato in ("long", "short") and _ok(px_in) and px_in > 0:
        if _ok(r.get("px_out")):
            return (r["px_out"] / px_in - 1) * _sg(lato) * 100, False
        if _ok(r.get("ult")):
            return (r["ult"] / px_in - 1) * _sg(lato) * 100, True
    for o in chiuse or []:
        if o.get("t") == r.get("t") and o.get("lato") == lato and _ok(o.get("rend")) and \
                (not r.get("uscita") or o.get("usc") == r.get("uscita")):
            return float(o["rend"]), bool(o.get("stimato"))
    return None, False


def riga_uscita(r: dict, chiuse: list[dict] | None = None) -> str:
    lato = r.get("da")
    v, stimato = esito_uscita(r, chiuse)
    ic = "⚪" if v is None else "🎯" if v > 0 else "🛑"
    mot = MOTIVO.get(r.get("motivo"), r.get("motivo"))
    quando = f" {tg.dm(r['uscita'])}" if r.get("uscita") else ""
    ris = "risultato n.d." if v is None else _pc1(v) + (" (stimato)" if stimato else "")
    return (f"{ic} <b>{tg.esc(r['t'])}</b> {tg.side_up(lato)} · {ris}"
            + (f" · {tg.esc(mot)}{quando}" if mot else quando))


def _elenco(righe: list[str], n_max: int) -> list[str]:
    """Al massimo n_max righe; con più di n_max + 1 le restanti diventano «e altre N» (mai «e altre 1»)."""
    if len(righe) <= n_max + 1:
        return righe
    return righe[:n_max] + [f"e altre {len(righe) - n_max}"]


def _esposizione(out: dict) -> dict:
    e = out.get("esposizione")
    if isinstance(e, dict) and "n" in e:
        return e
    from .scanner_registro import esposizione   # risultato salvato prima del 09/12/2026: stesso calcolo
    return esposizione(out)


def _importo(out: dict) -> float:
    """Importo per posizione (out["importo"], costante radar.scanner.IMPORTO_POSIZIONE)."""
    x = out.get("importo")
    if _ok(x) and x > 0:
        return float(x)
    from .scanner import IMPORTO_POSIZIONE
    return IMPORTO_POSIZIONE


def _top(pos: list[dict], n: int = TOP) -> tuple[list, list]:
    rr = [(r["t"], v) for r in pos if (v := _rend_aperta(r)) is not None]
    best = sorted(rr, key=lambda x: -x[1])[:n]
    presi = {t for t, _ in best}
    worst = [x for x in sorted(rr, key=lambda x: x[1]) if x[0] not in presi][:n]   # con poche aperte nessuna in entrambe
    return best, worst


def _tops(xs) -> str:
    return " · ".join(f"{tg.esc(t)} {_pc1(v)}" for t, v in xs)


def format_scanner(out: dict, now=None, n_max: int = MAX_RIGHE, provvisorio: bool | None = None) -> str:
    """Testo del messaggio settimanale. `provvisorio` (predefinito: out["provvisorio"]) aggiunge la nota nel titolo e una riga."""
    now = _ts(now) if now is not None else None
    rif = now.normalize() if now is not None else None
    righe = out.get("righe") or []
    dom = out["settimana"]
    lun = str(date.fromisoformat(dom) + timedelta(days=1))
    provv = bool(out.get("provvisorio")) if provvisorio is None else provvisorio
    nuove = [r for r in righe if r.get("evento") == "ingresso" and r.get("lato") in ("long", "short")]
    uscite = [r for r in righe if r.get("evento") == "uscita"]
    pos = [r for r in righe if r.get("lato") in ("long", "short")]
    chiuse = (out.get("registro_carta") or {}).get("chiuse") or []
    e = _esposizione(out)
    importo = _importo(out)
    best, worst = _top(pos)
    novita = bool(nuove or uscite)
    sett = tg.data_breve(dom, rif)
    if novita:
        parti = ([f"{len(nuove)} nuov{'a' if len(nuove) == 1 else 'e'}"] if nuove else []) + \
            ([f"{len(uscite)} uscit{'a' if len(uscite) == 1 else 'e'}"] if uscite else [])
        tit = f"Scanner · settimana del {sett} · " + ", ".join(parti)
    else:
        tit = f"Scanner · settimana del {sett} · nessuna novità"
    if provv:
        tit += " (provvisorio)"
    L = [tg.head("📋", None, tit)]
    if provv:
        L.append("⏳ Risultato provvisorio: dati della domenica non ancora completi nell'archivio, può cambiare.")
    imp = e.get("impatto") or {}
    n_ap = e.get("n") or 0
    conto = f"{n_ap} ({e.get('long', 0)} long · {e.get('short', 0)} short)" if n_ap else "nessuna"
    media = f"media {_pc1(e['media_aperte'])} su {e.get('n_aperte')}" if _ok(e.get("media_aperte")) else "media n.d."
    prot = f"protette {e.get('protette', 0)} su {e.get('con_stop', 0)}"
    mossa = tg.num(imp.get("mossa") or 10, 0)
    impatto = (f"mercato +{mossa}% → {_pc1(imp['su'])} · −{mossa}% → {_pc1(imp['giu'])}") if _ok(imp.get("su")) and _ok(imp.get("giu")) else None
    if novita:
        if nuove:
            quando = ("oggi all'apertura (00:00 UTC)" if now is not None and str(now.date()) == lun
                      else f"{tg.gdm(lun)} all'apertura")   # regola del lunedì di telegram.py
            L.append(f"<b>Nuove posizioni</b> · ingresso {quando}")
            L += _elenco([riga_nuova(r, importo) for r in nuove], n_max)
        else:
            L.append("<b>Nuove posizioni</b>: nessuna")
        if uscite:
            L.append("<b>Uscite</b>")
            L += _elenco([riga_uscita(r, chiuse) for r in uscite], n_max)
        else:
            L.append("<b>Uscite</b>: nessuna")
        L.append(f"<b>Aperte</b>: {conto}" + (f", di cui {e['nuove']} nuove" if e.get("nuove") else ""))
        if n_ap:
            L.append(f"Non realizzato: {media} · {prot}")
            if impatto:
                L.append(f"Impatto: {impatto}")
            if best:
                L.append(f"Migliori: {_tops(best)}")
            if worst:
                L.append(f"Peggiori: {_tops(worst)}")
    else:
        L.append("<b>Nuove posizioni</b>: nessuna")
        L.append("<b>Uscite</b>: nessuna")
        L.append(f"<b>Aperte</b>: {conto}" + (f" · {media} · {prot}" if n_ap else ""))
        if n_ap and (impatto or best):
            L.append(" · ".join(x for x in (f"Impatto: {impatto}" if impatto else None,
                                            f"migliore {_tops(best[:1])}" if best else None,
                                            f"peggiore {_tops(worst[:1])}" if worst else None) if x))
    det = []
    if nuove:
        det.append("Ingresso all'apertura del lunedì (00:00 UTC = 01:00 in Italia): prezzo con lo 0,1% di slittamento, stop "
                   "iniziale di W3.2. «~» = stimato con la chiusura della domenica (apertura non ancora disponibile). "
                   f"{tg.num(importo, 0)} $ a leva 1x: unità = {tg.num(importo, 0)} $ / prezzo d'ingresso, perdita allo stop = "
                   f"{tg.num(importo, 0)} $ × distanza dello stop. Leva massima compatibile con lo stop: 1/(distanza + 5%), tetto 10x.")
    if any(esito_uscita(r, chiuse)[1] for r in uscite):
        det.append("Uscite decise la domenica: eseguite all'apertura del lunedì, risultato stimato con la chiusura della domenica.")
    det.append("Media e protette (stop oltre l'ingresso) sulle aperte prima di questa settimana. "
               + tg.esc(e.get("nota") or "Impatto con beta 1 rispetto a BTC, paniere a pesi uguali."))
    L += [tg.details(*det), tg.foot("scanner", "Scanner"), SOLO_INFO]
    return tg.msg(*L)


def testo(out: dict, now=None, provvisorio: bool | None = None) -> str:
    """format_scanner sotto il limite di Telegram: riduce le righe degli elenchi finché il testo ci sta."""
    for n in range(MAX_RIGHE, -1, -1):
        t = format_scanner(out, now, n, provvisorio)
        if len(t) <= LIMITE:
            return t
    return t[:LIMITE - 1] + "…"   # non dovrebbe servire: titolo e riepilogo sono corti


# ---------------------------------------------------------------- giro

def pronto(out: dict | None, now) -> tuple[bool, str]:
    """(si può inviare, motivo) per il risultato `out` all'ora `now`, senza guardare notte né dedupe."""
    if not out or not out.get("settimana"):
        return False, "nessun risultato dello scanner"
    if not out.get("righe"):
        return False, f"settimana {out['settimana']} senza righe"
    try:
        dom = date.fromisoformat(str(out["settimana"])[:10])
    except ValueError:
        return False, f"settimana non leggibile ({out['settimana']!r})"
    oggi = _ts(now).date()
    if oggi <= dom:
        return False, f"settimana {dom} non ancora chiusa"
    if (oggi - dom).days > MAX_RITARDO_GIORNI:
        return False, f"settimana {dom} superata ({(oggi - dom).days} giorni fa): nessun messaggio"
    if out.get("provvisorio") and oggi <= dom + timedelta(days=PROVV_FINO_GIORNI):
        return False, f"settimana {dom} provvisoria: si aspetta il risultato definitivo (fino al {dom + timedelta(days=PROVV_FINO_GIORNI)})"
    return True, "provvisorio oltre la finestra" if out.get("provvisorio") else "definitivo"


def update(st: dict, out: dict | None, now, send=None) -> bool:
    """Giro orario: invia il messaggio della settimana se è pronto, non già inviato e non è notte. True se inviato.
    Scrive solo st["scanner_telegram"] e solo a invio confermato."""
    send = send or tg.send
    now = _ts(now)
    ok, why = pronto(out, now)
    if not ok:
        print(f"[scanner-tg] {why}")
        return False
    dom = str(out["settimana"])[:10]
    s = st.setdefault(KEY, {})
    fatte = s.setdefault("settimane", {})
    if dom in fatte:
        return False
    if notte(now):
        print(f"[scanner-tg] settimana {dom} pronta: in attesa della fine della notte silenziosa (07:00 in Italia)")
        return False
    provv = bool(out.get("provvisorio"))
    n_nuove = sum(r.get("evento") == "ingresso" for r in out["righe"])
    n_usc = sum(r.get("evento") == "uscita" for r in out["righe"])
    if n_nuove != len(out.get("nuovi") or []) or n_usc != len(out.get("uscite") or []):
        print(f"[scanner-tg] attenzione: elenchi nuovi/uscite diversi dalle righe ({len(out.get('nuovi') or [])}/"
              f"{len(out.get('uscite') or [])} contro {n_nuove}/{n_usc}): il messaggio usa le righe")
    try:
        t = testo(out, now)
        mid = send(t)
    except Exception as e:  # noqa: BLE001
        print(f"[scanner-tg] settimana {dom}: messaggio non inviato ({e!r}), si riprova al prossimo giro")
        return False
    if not mid:
        print(f"[scanner-tg] settimana {dom}: invio non confermato da Telegram, si riprova al prossimo giro")
        return False
    fatte[dom] = {"inviato": now.isoformat(timespec="minutes"), "provvisorio": provv, "nuove": n_nuove, "uscite": n_usc}
    for k in sorted(fatte)[:-TENUTE]:
        fatte.pop(k)
    print(f"[scanner-tg] settimana {dom}: messaggio inviato ({n_nuove} nuove, {n_usc} uscite"
          + (", provvisorio" if provv else "") + ")")
    return True
