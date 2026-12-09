"""Scanner · campi informativi e registro sulla carta (dal 09/12/2026). Solo informativo: nessun ordine, nessun avviso, nessun
effetto sulle regole dello scanner né su W3.2. Nessuna fonte nuova: righe di data/scanner.json (lato, ing, sig, px_in, ult, trail,
d_in, evento, uscita, px_out) più le chiusure giornaliere di BTC che radar.cli passa a scanner.giro (f_btc) e la riga BTC.

Campi per riga in posizione (arricchisci):
- rel_btc = rendimento della moneta dall'ingresso (px_in -> ult, nel verso della posizione) meno il rendimento di BTC nello stesso
  verso dallo stesso giorno (chiusura di BTC del giorno prima dell'ingresso, cioè la domenica del segnale = apertura del lunedì,
  fino alla chiusura della domenica dello scanner). Quanto la moneta fa meglio di uno stesso trade su BTC. None se manca il prezzo
  di BTC a quella data (la riga BTC non lo porta: è il riferimento).
- protetto = risultato minimo se scatta lo stop mobile: (trail − px_in)/px_in nel verso della posizione, in %. Positivo = guadagno
  garantito; negativo = perdita massima. Solo con trailing e prezzo d'ingresso (non per gli ingressi del lunedì).
Blocco esposizione (out["esposizione"]): long e short, quota nello stesso verso, rendimento medio non realizzato, impatto di ±10% del
mercato con beta 1 rispetto a BTC (ipotesi semplice, non una stima) sul paniere a pesi uguali, posizioni con lo stop oltre l'ingresso.

Registro sulla carta (data/scanner_registro.json, solo aggiunte; aggiorna):
- una volta per settimana di scanner.json (settimana già elaborata = nessuna modifica: idempotente, nessun duplicato); un risultato
  provvisorio si aspetta fino a 2 giorni dopo la domenica (come scanner.giro), poi si registra com'è;
- ingressi: chiave (moneta, data d'ingresso). Un ingresso nuovo (evento "ingresso") si registra la domenica del segnale con
  ingresso al lunedì e prezzo stimato = chiusura della domenica (px_in_stimato); la settimana dopo la riga porta px_in e lo si
  completa (l'unico campo che cambia su un'operazione oltre a ultimo prezzo, note e uscita);
- uscite: la moneta era in posizione e non lo è più (flat, verso opposto o ingresso diverso). Prezzo = px_out dello scanner (uscita
  dal trailing in settimana) oppure l'ultima chiusura nota, marcata "stimato" (uscite decise la domenica: escono all'apertura del
  lunedì); rendimento % (short invertito) e rendimento di BTC nello stesso intervallo;
- moneta senza dati (lato None) o sparita dalla lista: resta aperta con la nota "dati mancanti", non si chiude;
- partenza: le posizioni già aperte alla prima settimana elaborata si registrano col loro px_in, "aperta prima del registro" (pre),
  e si contano a parte; la curva parte da 100 alla prima settimana e usa solo le operazioni nate dopo (carta) oppure anche quelle
  pre (carta_tutte), con i prezzi della prima settimana come punto di partenza;
- curva a pesi uguali: ogni settimana la media dei rendimenti settimanali delle posizioni tenute (stesso nozionale, ribilanciato
  alla domenica); confronti: BTC buy & hold e W3.2 su BTC (operazioni della riga BTC, nozionale 1x, senza leva né costi).
"""
from __future__ import annotations

import copy
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

FILE = "scanner_registro.json"
VERSIONE = 1
PROVV_FINO_GIORNI = 2      # come scanner.PROVV_FINO_GIORNI
IMPATTO = 10.0             # movimento di mercato ipotetico, in %
AVVISO = ("Solo informativo: registro sulla carta delle operazioni dello scanner (stesso nozionale per posizione, prezzi di "
          "chiusura, senza commissioni né funding). Nessun ordine, nessun capitale.")
NOTA_BETA = "Ipotesi semplice: ogni moneta si muove come BTC (beta 1). Non è una stima precisa."
NOTA_MANC = "dati mancanti"
NOTA_PRE = "aperta prima del registro"


def _sg(lato: str) -> int:
    return 1 if lato == "long" else -1


def _ok(x) -> bool:
    return isinstance(x, (int, float)) and x == x and x not in (float("inf"), float("-inf"))


def _r(x, n=2):
    return round(float(x), n) if _ok(x) else None


def _giorno(d: str, delta: int = 0) -> str:
    return str(date.fromisoformat(str(d)[:10]) + timedelta(days=delta))


def btc_chiusura(f_btc: pd.DataFrame | None, giorno: str | None, tolleranza: int = 0) -> float | None:
    """Chiusura di BTC del giorno `giorno` (o, con tolleranza > 0, dell'ultimo giorno disponibile fino a `tolleranza` giorni
    prima). None se f_btc manca o non ha quel giorno."""
    if f_btc is None or giorno is None or not len(f_btc) or "close" not in f_btc:
        return None
    try:
        t = pd.Timestamp(str(giorno)[:10])
        s = f_btc["close"]
        s = s[(s.index <= t) & (s.index >= t - pd.Timedelta(days=tolleranza))].dropna()
        return float(s.iloc[-1]) if len(s) else None
    except Exception:  # noqa: BLE001
        return None


def _btc_fine(out: dict, f_btc: pd.DataFrame | None) -> float | None:
    """Chiusura di BTC alla domenica dello scanner: dalle chiusure di BTC, altrimenti la riga BTC (ult)."""
    v = btc_chiusura(f_btc, out.get("settimana"))
    if v is None:
        b = next((r for r in out.get("righe") or [] if r.get("t") == "BTC"), None)
        v = b.get("ult") if b and _ok(b.get("ult")) else None
    return v


# ------------------------------------------------------------------ campi per riga
def protetto(r: dict) -> float | None:
    """Risultato % se scatta lo stop mobile, dal prezzo d'ingresso e nel verso della posizione (positivo = guadagno garantito)."""
    if r.get("lato") not in ("long", "short") or not _ok(r.get("trail")) or not _ok(r.get("px_in")) or not r["px_in"]:
        return None
    if _ok(r.get("d_in")):   # distanza dello stop calcolata da stato_moneta prima di arrotondare i prezzi
        return _r(-r["d_in"] * 100)
    return _r((r["trail"] / r["px_in"] - 1) * _sg(r["lato"]) * 100)


def rel_btc(r: dict, btc_in: float | None, btc_fin: float | None) -> float | None:
    """Rendimento della moneta dall'ingresso meno quello di BTC nello stesso verso e intervallo, in punti %."""
    if r.get("lato") not in ("long", "short") or r.get("t") == "BTC":
        return None
    if not all(_ok(x) and x > 0 for x in (r.get("px_in"), r.get("ult"), btc_in, btc_fin)):
        return None
    sg = _sg(r["lato"])
    return _r(((r["ult"] / r["px_in"] - 1) - (btc_fin / btc_in - 1)) * sg * 100)


def esposizione(out: dict) -> dict:
    """Esposizione complessiva delle righe in posizione (BTC compreso), paniere a pesi uguali."""
    P = [r for r in out.get("righe") or [] if r.get("lato") in ("long", "short")]
    nl, ns = sum(r["lato"] == "long" for r in P), sum(r["lato"] == "short" for r in P)
    n = nl + ns
    ap = [r for r in P if r.get("evento") != "ingresso" and _ok(r.get("px_in")) and _ok(r.get("ult")) and r["px_in"]]
    mv = [(r["ult"] / r["px_in"] - 1) * _sg(r["lato"]) * 100 for r in ap]
    pr = [protetto(r) for r in P]
    netta = (nl - ns) / n if n else 0.0
    return {"long": nl, "short": ns, "n": n, "nuove": sum(r.get("evento") == "ingresso" for r in P),
            "verso": None if not n or nl == ns else "long" if nl > ns else "short",
            "quota_verso": _r(max(nl, ns) / n * 100, 1) if n else None,
            "media_aperte": _r(sum(mv) / len(mv)) if mv else None, "n_aperte": len(ap),
            "netta": _r(netta * 100, 1),
            "impatto": {"su": _r(netta * IMPATTO), "giu": _r(-netta * IMPATTO), "mossa": IMPATTO},
            "protette": sum(x is not None and x > 0 for x in pr), "con_stop": sum(x is not None for x in pr),
            "nota": NOTA_BETA}


def arricchisci(out: dict | None, f_btc: pd.DataFrame | None) -> bool:
    """rel_btc e protetto sulle righe in posizione, esposizione sul risultato. Un rel_btc già calcolato non si cancella quando
    mancano le chiusure di BTC (giro senza f_btc). True se qualcosa è cambiato."""
    if not out or not out.get("righe"):
        return False
    fin, cambiato = _btc_fine(out, f_btc), False
    for r in out["righe"]:
        if r.get("lato") not in ("long", "short"):
            continue
        nuovo = {"protetto": protetto(r)}
        rb = rel_btc(r, btc_chiusura(f_btc, _giorno(r["ing"], -1)) if r.get("ing") else None, fin)
        if rb is not None or "rel_btc" not in r:
            nuovo["rel_btc"] = rb
        for k, v in nuovo.items():
            if r.get(k, "∅") != v:
                r[k] = v
                cambiato = True
    e = esposizione(out)
    if out.get("esposizione") != e:
        out["esposizione"] = e
        cambiato = True
    return cambiato


# ------------------------------------------------------------------ registro sulla carta
def vuoto() -> dict:
    return {"versione": VERSIONE, "inizio": None, "settimane": [], "operazioni": [], "aggiornato": None}


def carica(path: Path) -> dict:
    try:
        reg = json.loads(Path(path).read_text()) if Path(path).exists() else None
    except Exception:  # noqa: BLE001
        reg = None
    return reg if isinstance(reg, dict) and isinstance(reg.get("operazioni"), list) else vuoto()


def _da_registrare(out: dict, now: datetime) -> bool:
    if not out or not out.get("settimana") or not out.get("righe") or (out.get("dati") or {}).get("ritardo"):
        return False
    if out.get("provvisorio"):   # come scanner.giro: si aspetta l'archivio fino a 2 giorni dopo la domenica
        return pd.Timestamp(now).date() > date.fromisoformat(out["settimana"]) + timedelta(days=PROVV_FINO_GIORNI)
    return True


def _rend(o: dict, px_out: float | None) -> float | None:
    if not (_ok(px_out) and _ok(o.get("px_in")) and o["px_in"]):
        return None
    return _r((px_out / o["px_in"] - 1) * _sg(o["lato"]) * 100)


def aggiorna(reg: dict, out: dict, f_btc: pd.DataFrame | None, now: datetime | None = None) -> bool:
    """Registra la settimana di `out` se è nuova. True se il registro è cambiato."""
    now = now or datetime.now(timezone.utc)
    if not _da_registrare(out, now):
        return False
    dom = out["settimana"]
    fatte = [s["settimana"] for s in reg["settimane"]]
    if dom in fatte or (fatte and dom < max(fatte)):
        return False
    primo = not fatte
    if primo:
        reg["inizio"] = dom
    lun = _giorno(dom, 1)
    righe = {r["t"]: r for r in out["righe"] if r.get("t")}
    btc_dom = _btc_fine(out, f_btc)
    ret = {}   # rendimento della settimana per operazione (chiave t|ing), in frazione

    for o in reg["operazioni"]:
        if o.get("usc"):
            continue
        r, sg, k = righe.get(o["t"]), _sg(o["lato"]), f'{o["t"]}|{o["ing"]}'
        if r is None or r.get("lato") is None:   # senza dati: resta aperta, nessun rendimento questa settimana
            o["nota"] = NOTA_MANC
            ret[k] = 0.0
            continue
        o.pop("nota", None)
        if r["lato"] == o["lato"] and (r.get("ing") or lun) == o["ing"]:
            if o.get("px_in_stimato") and _ok(r.get("px_in")):
                o["px_in"], o["mark"] = r["px_in"], r["px_in"]
                o.pop("px_in_stimato")
            if _ok(r.get("ult")):
                ret[k] = (r["ult"] / o["mark"] - 1) * sg if o.get("mark") else 0.0
                o["mark"] = o["ult"] = r["ult"]
            o["ult_sett"], o["trail"] = dom, r.get("trail")
            continue
        # uscita: px_out dello scanner (trailing in settimana) per la stessa operazione, altrimenti l'ultima chiusura (stimato)
        stessa = r.get("evento") == "uscita" and r.get("da") == o["lato"]
        px = r.get("px_out") if stessa and _ok(r.get("px_out")) else None
        stimato = px is None
        if stimato:
            px = r.get("ult") if _ok(r.get("ult")) else o.get("ult")
        if o.get("px_in_stimato") and stessa and _ok(r.get("px_in")):
            o["px_in"] = r["px_in"]
            o.pop("px_in_stimato")
        usc = r.get("uscita") if stessa and r.get("uscita") else lun
        btc_out = btc_dom if usc == lun else btc_chiusura(f_btc, _giorno(usc, -1), 3)
        ret[k] = (px / o["mark"] - 1) * sg if _ok(px) and o.get("mark") else 0.0
        o.update(usc=usc, sett_usc=dom, px_out=px, stimato=stimato, motivo=r.get("motivo") if stessa else
                 ("verso opposto" if r["lato"] in ("long", "short") else "uscita non vista dallo scanner"),
                 rend=_rend(o, px), btc_out=btc_out,
                 btc_rend=_r((btc_out / o["btc_in"] - 1) * 100) if _ok(btc_out) and _ok(o.get("btc_in")) and o["btc_in"] else None)
        o["mark"] = px

    aperte = {(o["t"], o["ing"]) for o in reg["operazioni"] if not o.get("usc")}
    tutte = {(o["t"], o["ing"]) for o in reg["operazioni"]}
    for r in out["righe"]:
        if r.get("lato") not in ("long", "short"):
            continue
        nuova = r.get("evento") == "ingresso"
        ing = lun if nuova else r.get("ing")
        if not ing or (r["t"], ing) in aperte or (r["t"], ing) in tutte:
            continue
        o = {"t": r["t"], "lato": r["lato"], "ing": ing, "sett_reg": dom, "pre": ing <= reg["inizio"]}
        if nuova:   # prezzo d'ingresso stimato con la chiusura della domenica; px_in vero la settimana dopo
            o.update(px_in=r.get("ult"), px_in_stimato=True, btc_in=btc_dom, mark=r.get("ult"))
        else:
            if not _ok(r.get("px_in")):
                continue
            o.update(px_in=r["px_in"], btc_in=btc_chiusura(f_btc, _giorno(ing, -1), 3), mark=r.get("ult"), ult=r.get("ult"),
                     ult_sett=dom, trail=r.get("trail"))
            if o["pre"]:
                o["nota_pre"] = NOTA_PRE
            elif not primo:
                o["nota_pre"] = "registrata in ritardo"
        reg["operazioni"].append(o)

    # punto della curva (indici a 100 alla prima settimana)
    prev = reg["settimane"][-1] if reg["settimane"] else None
    ops = {f'{o["t"]}|{o["ing"]}': o for o in reg["operazioni"]}
    media = lambda xs: sum(xs) / len(xs) if xs else 0.0  # noqa: E731
    r_av = [v for k, v in ret.items() if not ops[k]["pre"]]
    r_all = list(ret.values())
    r_w32 = [v for k, v in ret.items() if ops[k]["t"] == "BTC"]
    pt = {"settimana": dom, "btc": _r(btc_dom, 2),
          "carta": 100.0 if not prev else _r(prev["carta"] * (1 + media(r_av)), 4),
          "carta_tutte": 100.0 if not prev else _r(prev["carta_tutte"] * (1 + media(r_all)), 4),
          "btc_idx": 100.0 if not prev else _r(prev["btc_idx"] * btc_dom / prev["btc"], 4) if _ok(btc_dom) and prev.get("btc")
          else prev["btc_idx"],   # prezzo di BTC mancante: indice fermo
          "w32": 100.0 if not prev else _r(prev["w32"] * (1 + media(r_w32)), 4),
          "n": sum(not o.get("usc") and not o["pre"] for o in reg["operazioni"]),
          "n_pre": sum(not o.get("usc") and o["pre"] for o in reg["operazioni"])}
    reg["settimane"].append(pt)
    reg["aggiornato"] = pd.Timestamp(now).isoformat(timespec="minutes")
    return True


def _stat(ch: list[dict]) -> dict:
    r = [o["rend"] for o in ch if _ok(o.get("rend"))]
    b = [o["btc_rend"] for o in ch if _ok(o.get("btc_rend"))]
    return {"n": len(ch), "media": _r(sum(r) / len(r)) if r else None, "media_btc": _r(sum(b) / len(b)) if b else None,
            "wr": _r(sum(x > 0 for x in r) / len(r) * 100, 0) if r else None, "stimati": sum(bool(o.get("stimato")) for o in ch)}


def riepilogo(reg: dict, max_chiuse: int = 40) -> dict:
    """Dati compatti per la pagina: curva, chiuse (in avanti e pre a parte), aperte, stato."""
    ops = reg.get("operazioni") or []
    ch = [o for o in ops if o.get("usc")]
    av, pre = [o for o in ch if not o.get("pre")], [o for o in ch if o.get("pre")]
    ap = [o for o in ops if not o.get("usc")]
    campi = ("t", "lato", "ing", "px_in", "usc", "px_out", "stimato", "rend", "btc_rend", "motivo", "pre", "px_in_stimato")
    S = reg.get("settimane") or []
    return {"inizio": reg.get("inizio"), "settimane": len(S), "aggiornato": reg.get("aggiornato"),
            "stato": "in raccolta" if not av else "attivo",
            "curva": [{"s": p["settimana"], "carta": p["carta"], "tutte": p["carta_tutte"], "btc": p["btc_idx"], "w32": p["w32"]} for p in S],
            "aperte": {"n": sum(not o.get("pre") for o in ap), "pre": sum(bool(o.get("pre")) for o in ap),
                       "manc": sorted(o["t"] for o in ap if o.get("nota") == NOTA_MANC),
                       "stimate": sum(bool(o.get("px_in_stimato")) for o in ap)},
            "chiuse": [{k: o.get(k) for k in campi if o.get(k) is not None} for o in sorted(ch, key=lambda o: (o["usc"], o["t"]), reverse=True)[:max_chiuse]],
            "stat": {"avanti": _stat(av), "pre": _stat(pre)},
            "avviso": AVVISO}


def giro(out: dict | None, data_dir: Path, f_btc: pd.DataFrame | None = None, now: datetime | None = None) -> dict | None:
    """Registra la settimana di `out` (se nuova) in data/scanner_registro.json e restituisce il riepilogo per la pagina.
    Errori: nessun effetto sullo scanner (None)."""
    try:
        path = Path(data_dir) / FILE
        reg = carica(path)
        nuovo = copy.deepcopy(reg)
        if out and aggiorna(nuovo, out, f_btc, now):
            Path(data_dir).mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(nuovo, ensure_ascii=False, indent=1, default=str))
            tmp.replace(path)
            reg = nuovo
        return riepilogo(reg) if reg.get("settimane") else None
    except Exception as e:  # noqa: BLE001
        print(f"[radar] scanner: registro sulla carta non aggiornato ({e!r})")
        return None
