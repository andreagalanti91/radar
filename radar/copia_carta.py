"""Copia SOLO SULLA CARTA dei wallet seguiti (decisione dell'utente del 21/12/2026): nessun ordine reale, nessuna chiave, nessuna
chiamata autenticata. Gira ogni ora dopo radar.seguiti (`python -m radar.copia_carta`, passo «Wallet seguiti» di daily.yml) e
scrive data/seguiti/copia_carta.json.

Che cosa copia
- La POSIZIONE del wallet, non i singoli ordini. Per ogni moneta ammessa l'esposizione obiettivo è
  (nozionale firmato del wallet / valore del conto del wallet) × equity della copia; la somma delle esposizioni assolute resta
  ≤ 1× l'equity della copia (TETTO_LEVA): se la supera, tutte le esposizioni si scalano nella stessa proporzione.
- Wallet: RADAR_COPIA_WALLET (indirizzi separati da virgola o spazio; predefinito «Wallet 3», WALLET_DEFAULT). Capitale
  iniziale di ciascuna copia: RADAR_COPIA_CAPITALE (predefinito 10.000 $; «10.000», «10,000» e «10000» valgono 10.000). Il
  capitale vale all'avvio: una copia già avviata non cambia capitale se cambia la variabile (resta annotato).
- Primo giro: apre in scala le posizioni che il wallet ha in quel momento (quello che farebbe chi attiva la copia oggi) e
  registra il giorno di avvio; le operazioni di quel giro hanno motivo «avvio».
- Monete ammesse: solo il dex principale (niente mercati HIP-3 «xyz:», «para:» e simili) e volume 24 h ≥ 50 M$ (VOLUME_MIN)
  letto da una sola chiamata pubblica `metaAndAssetCtxs` per giro; una moneta già in copia resta ammessa finché il volume non
  scende sotto 25 M$ (VOLUME_TENUTA, isteresi: niente apri/chiudi a cavallo della soglia). Se la chiamata non riesce, lista fissa
  LISTA_FISSA. Le monete escluse e il motivo stanno in `ultimo_giro.esclusi`.
- Ribilancia solo se |Δ| ≥ 10% dell'obiettivo e ≥ 1% dell'equity, oppure se apre, chiude o gira la posizione; mai ordini sotto
  10 $ (MIN_ORDINE, il minimo di Hyperliquid).
- Esecuzione: mid del giro (metaAndAssetCtxs; senza, il prezzo del documento seguiti) ± slittamento 0,05%, commissione taker
  0,045% sul nozionale. Funding: tasso orario di metaAndAssetCtxs (o `funding_orario` del documento se un giorno ci sarà) ×
  ore trascorse dal giro precedente × nozionale della posizione tenuta in quelle ore (tasso positivo: i long pagano).
- Contabilità: `contanti` (capitale ± compravendite, commissioni, funding) + Σ monete × mid = equity.

Confronto con il wallet (stesso periodo): rendimento della copia = equity / capitale − 1; rendimento del wallet ponderato nel
tempo dal giorno di avvio, concatenando r = Δrisultato / valore precedente fra un giro e l'altro (ultimo punto di
`serie.conto` del documento seguiti: depositi e prelievi non contano). Il criterio usa la FEDELTÀ (decisione della sessione principale, 21/12/2026): `scarto_punti` = rendimento della copia −
`rendimento_wallet_copiabile_pct`, il rendimento del wallet sulle sole monete ammesse dalla copia (r = scala del tetto 1x ×
Σ ΔP&L delle monete ammesse / valore precedente del conto; P&L per moneta = netto delle operazioni + non realizzato del
documento seguiti; approssimazioni in `nota_copiabile`). `scarto_intero_wallet_punti` (copia − intero wallet) resta come
informazione, con `quota_esposizione_wallet_copiabile_pct` (ultimo valore e media nel tempo).
`ritardo_medio_ore`: per le operazioni dopo l'avvio, ore fra il primo evento del wallet sulla moneta dopo il giro precedente
e l'esecuzione della copia; `costo_ritardo_medio_bp`: quanto peggio (punti base, positivo = peggio) del prezzo medio di quegli
eventi ha pagato la copia, slittamento escluso.

Criteri per passare al reale (solo indicazione, il modulo non valuta né esegue il reale; campo `criteri`, esito
true / false / "in_corso"):
1. almeno 8 settimane di copia;
2. |scarto| ≤ 3 punti a fine periodo, sulle sole monete copiate;
3. calo massimo della copia ≤ 20% (oltre: false subito);
4. non più di 3 interruzioni oltre 6 ore consecutive senza giri operati (oltre: false subito).
Informativo, non bloccante: `copertura`, quota media dell'esposizione del wallet copiabile ≥ 50% (sotto, la copia
rappresenta solo una parte minoritaria del wallet).

Robustezza: documento del wallet mancante o più vecchio di 3 ore (DOC_MAX_ORE) → il giro non opera e lo annota; nessuna
eccezione esce dal modulo (main ritorna sempre 0, gli errori vanno nel log). File scritto in modo atomico.
Le funzioni di calcolo sono pure (tests/test_copia_carta.py, documenti sintetici, niente rete).

Uso: python3 -m radar.copia_carta [--dati cartella]
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "seguiti"
FILE = "copia_carta.json"
VERSIONE = 1

WALLET_DEFAULT = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"   # «Wallet 3»
CAPITALE_DEFAULT = 10_000.0
CAPITALE_MIN = 100.0
TETTO_LEVA = 1.0            # somma delle esposizioni assolute ≤ 1× equity
SOGLIA_REL = 0.10           # ribilancia se |Δ| ≥ 10% dell'obiettivo ...
SOGLIA_EQUITY = 0.01        # ... e ≥ 1% dell'equity
MIN_ORDINE = 10.0           # $: ordine minimo di Hyperliquid
SLITTAMENTO = 0.0005        # 0,05% dal mid
COMMISSIONE = 0.00045       # taker 0,045%
VOLUME_MIN = 50e6           # $ di volume 24 h per ammettere una moneta nuova
VOLUME_TENUTA = 25e6        # una moneta già in copia resta ammessa sopra questo volume
LISTA_FISSA = ("BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "HYPE", "ADA", "AVAX", "LINK", "SUI")
DOC_MAX_ORE = 3.0
MAX_PUNTI = 2000            # serie: punti orari; oltre, i punti più vecchi di GIORNI_ORARI diventano giornalieri
GIORNI_ORARI = 30
MAX_OPERAZIONI = 3000
MAX_NOTE = 60
ORA_MS = 3_600_000
GIORNO_MS = 24 * ORA_MS

CRITERI = {"settimane_min": 8, "scarto_max_punti": 3.0, "calo_max_pct": 20.0, "buco_ore": 6.0, "buchi_max": 3,
           "copertura_min_pct": 50.0}
_ADDR = re.compile(r"^0x[0-9a-f]{40}$")


# ------------------------------------------------------------------ utilità

def _f(x, default: float = 0.0) -> float:
    try:
        v = float(x)
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _iso(ms: int | float | None) -> str | None:
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ora_ms() -> int:
    return int(datetime.now(timezone.utc).timestamp() * 1000)


def _segno(x: float) -> int:
    return (x > 0) - (x < 0)


def _r(x, d: int = 2):
    return None if x is None else round(float(x), d)


def leggi_json(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def scrivi_atomico(p: Path, dati: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_bytes(dati)
    os.replace(tmp, p)


def leggi_capitale(s: str | None) -> float | None:
    """«10.000», «10,000», «10000», «12500,50», «$10.000» -> float; None se non leggibile o sotto CAPITALE_MIN."""
    if s is None:
        return None
    t = str(s).strip().replace("$", "").replace(" ", "").replace("_", "")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):        # separatori delle migliaia
        v = float(re.sub(r"[.,]", "", t))
    elif re.fullmatch(r"\d+([.,]\d+)?", t):
        v = float(t.replace(",", "."))
    else:
        return None
    return v if v >= CAPITALE_MIN else None


def parametri(env=None, log=print) -> tuple[list[str], float]:
    """(indirizzi da copiare, capitale iniziale) da RADAR_COPIA_WALLET e RADAR_COPIA_CAPITALE."""
    env = os.environ if env is None else env
    grezzi = [x.strip().lower() for x in re.split(r"[,\s;]+", env.get("RADAR_COPIA_WALLET") or "") if x.strip()]
    wallet = []
    for a in grezzi:
        if _ADDR.match(a):
            if a not in wallet:
                wallet.append(a)
        else:
            log(f"[copia_carta] RADAR_COPIA_WALLET: «{a}» non è un indirizzo, ignorato")
    if not wallet:
        wallet = [WALLET_DEFAULT]
    cap = leggi_capitale(env.get("RADAR_COPIA_CAPITALE"))
    if env.get("RADAR_COPIA_CAPITALE") not in (None, "") and cap is None:
        log(f"[copia_carta] RADAR_COPIA_CAPITALE non leggibile o sotto {CAPITALE_MIN:.0f} $: uso {CAPITALE_DEFAULT:.0f} $")
    return wallet, (cap if cap is not None else CAPITALE_DEFAULT)


# ------------------------------------------------------------------ mercato

def mercato_da_risposta(risp) -> dict:
    """Risposta di `metaAndAssetCtxs` -> {moneta: {mid, mark, funding, volume}} (solo dex principale, senza i ritirati)."""
    meta, ctxs = risp[0], risp[1]
    out = {}
    for u, c in zip(meta.get("universe") or [], ctxs or []):
        nome = u.get("name")
        if not nome or u.get("isDelisted"):
            continue
        out[nome] = {"mid": _f(c.get("midPx")) or None, "mark": _f(c.get("markPx")) or None,
                     "funding": _f(c.get("funding"), None) if c.get("funding") is not None else None,
                     "volume": _f(c.get("dayNtlVlm"), None) if c.get("dayNtlVlm") is not None else None}
    return out


def mercato_da_api(api=None, log=print) -> dict | None:
    """Una chiamata pubblica `metaAndAssetCtxs` (peso 20, con attesa sui 429 di scout.Api). None se non riesce."""
    try:
        if api is None:
            from .scout import Api
            api = Api()
        return mercato_da_risposta(api.post({"type": "metaAndAssetCtxs"}, 20))
    except Exception as e:  # noqa: BLE001
        log(f"[copia_carta] metaAndAssetCtxs non riuscito ({type(e).__name__}): lista fissa, prezzi del documento")
        return None


def principale(moneta: str) -> bool:
    """Dex principale: niente «xyz:SP500», «para:…» e simili; niente spot «@107»."""
    return bool(moneta) and ":" not in moneta and not moneta.startswith("@")


def ammessa(moneta: str, mercato: dict | None, in_copia: bool = False) -> tuple[bool, str | None]:
    """(ammessa, motivo dell'esclusione)."""
    if not principale(moneta):
        return False, "mercato fuori dal dex principale (HIP-3)"
    if mercato:
        m = mercato.get(moneta)
        if m is None:
            return False, "non quotata sul dex principale"
        vol = m.get("volume")
        if vol is not None:
            soglia = VOLUME_TENUTA if in_copia else VOLUME_MIN
            if vol < soglia:
                return False, f"volume 24 h {vol / 1e6:.1f} M$ sotto {soglia / 1e6:.0f} M$".replace(".", ",")
            return True, None
    if moneta in LISTA_FISSA:
        return True, None
    return False, "fuori dalla lista fissa (volume non disponibile)"


def prezzo(moneta: str, mercato: dict | None, doc: dict | None) -> float | None:
    m = (mercato or {}).get(moneta) or {}
    for v in (m.get("mid"), ((doc or {}).get("prezzi") or {}).get(moneta), m.get("mark")):
        if _f(v) > 0:
            return _f(v)
    return None


def tasso_funding(moneta: str, mercato: dict | None, doc: dict | None) -> float | None:
    m = (mercato or {}).get(moneta) or {}
    if m.get("funding") is not None:
        return _f(m["funding"])
    v = ((doc or {}).get("funding_orario") or {}).get(moneta)
    return _f(v) if v is not None else None


# ------------------------------------------------------------------ obiettivi e ribilanciamento (pure)

def nozionale_wallet(p: dict) -> float:
    """Nozionale firmato di una posizione del documento seguiti (`valore` è assoluto, il segno viene da `monete`/`lato`)."""
    v = abs(_f(p.get("valore")))
    s = _segno(_f(p.get("monete"))) or (1 if p.get("lato") == "long" else -1 if p.get("lato") == "short" else 0)
    return s * v


def obiettivi(doc: dict, equity: float, mercato: dict | None, in_copia=()) -> tuple[dict, dict, float]:
    """({moneta: nozionale obiettivo firmato}, {moneta esclusa: motivo}, scala applicata dal tetto 1x)."""
    valore = _f((doc.get("conto") or {}).get("valore_totale"))
    if valore <= 0 or equity <= 0:
        return {}, {}, 1.0
    grezzi, esclusi = {}, {}
    for p in doc.get("posizioni") or []:
        c = p.get("moneta")
        n = nozionale_wallet(p)
        if not c or n == 0:
            continue
        ok, motivo = ammessa(c, mercato, c in in_copia)
        if not ok:
            esclusi[c] = motivo
            continue
        grezzi[c] = grezzi.get(c, 0.0) + n / valore * equity
    tot = sum(abs(v) for v in grezzi.values())
    # tetto calcolato sull'equity che resta dopo i costi di esecuzione: aprire da zero T costa T × (slittamento +
    # commissione), quindi T ≤ equity / (1 + costi) tiene la leva ≤ 1x anche a operazioni eseguite
    limite = TETTO_LEVA * equity / (1 + TETTO_LEVA * (SLITTAMENTO + COMMISSIONE))
    scala = min(1.0, limite / tot) if tot > 0 else 1.0
    return {c: v * scala for c, v in grezzi.items()}, esclusi, scala


def tipo_operazione(attuale: float, obiettivo: float) -> str | None:
    if attuale == 0 and obiettivo == 0:
        return None
    if attuale == 0:
        return "apertura"
    if obiettivo == 0:
        return "chiusura"
    if _segno(attuale) != _segno(obiettivo):
        return "inversione"
    return "aggiunta" if abs(obiettivo) > abs(attuale) else "riduzione"


def da_eseguire(attuale: float, obiettivo: float, equity: float) -> str | None:
    """Tipo dell'operazione se il giro deve eseguirla, None se resta com'è."""
    if abs(obiettivo) < MIN_ORDINE:
        obiettivo = 0.0
    t = tipo_operazione(attuale, obiettivo)
    if t in (None, "apertura", "chiusura", "inversione"):
        return t
    d = abs(obiettivo - attuale)
    if d >= SOGLIA_REL * abs(obiettivo) and d >= SOGLIA_EQUITY * equity and d >= MIN_ORDINE:
        return t
    return None


def esegui_operazione(copia: dict, moneta: str, monete_nuove: float, mid: float, ora_ms: int, tipo: str,
                      motivo: str) -> dict:
    """Porta la posizione di `moneta` a `monete_nuove` al mid ± slittamento, con commissione: aggiorna contanti, ingresso,
    totali; ritorna la voce dell'operazione."""
    pos = copia["posizioni"].get(moneta) or {"monete": 0.0, "ingresso": None, "funding": 0.0, "aperta_il": None}
    q0 = _f(pos.get("monete"))
    dq = monete_nuove - q0
    px = mid * (1 + SLITTAMENTO * _segno(dq))
    nozionale = abs(dq) * px
    comm = nozionale * COMMISSIONE
    slit = abs(dq) * mid * SLITTAMENTO
    copia["contanti"] = _f(copia.get("contanti")) - dq * px - comm
    realizzato = 0.0
    e0 = pos.get("ingresso")
    if q0 != 0 and _segno(dq) != _segno(q0):                 # riduce, chiude o gira
        chiuse = min(abs(dq), abs(q0))
        realizzato = chiuse * (px - _f(e0)) * _segno(q0)
    if monete_nuove == 0:
        copia["posizioni"].pop(moneta, None)
    else:
        if q0 == 0 or _segno(monete_nuove) != _segno(q0):    # apertura o inversione: ingresso nuovo
            pos.update(ingresso=px, aperta_il=_iso(ora_ms), funding=0.0)
        elif abs(monete_nuove) > abs(q0):                    # aggiunta: prezzo medio
            pos["ingresso"] = (abs(q0) * _f(e0) + abs(dq) * px) / abs(monete_nuove)
        pos["monete"] = monete_nuove
        copia["posizioni"][moneta] = pos
    tot = copia["totali"]
    tot["commissioni"] = _f(tot.get("commissioni")) + comm
    tot["slittamento"] = _f(tot.get("slittamento")) + slit
    tot["realizzato"] = _f(tot.get("realizzato")) + realizzato
    tot["n_operazioni"] = int(tot.get("n_operazioni") or 0) + 1
    lato = "long" if (monete_nuove if monete_nuove != 0 else q0) > 0 else "short"
    return {"il": _iso(ora_ms), "moneta": moneta, "tipo": tipo, "lato": lato, "monete": _sig(dq), "usd": _r(nozionale),
            "mid": _sig(mid), "prezzo": _sig(px), "commissione": _r(comm, 4), "slittamento": _r(slit, 4),
            "costo": _r(comm + slit, 4), "realizzato": _r(realizzato, 4), "motivo": motivo}


def _sig(x: float, n: int = 8):
    if not x:
        return 0.0
    return float(f"{x:.{n}g}")


def eventi_wallet(doc: dict, moneta: str, dal_ms: int, al_ms: int) -> list[tuple[int, float, float]]:
    """Eventi del wallet (ms, quantità, prezzo) sulla moneta fra dal_ms (escluso) e al_ms (incluso), da `operazioni`."""
    ops = (doc.get("operazioni") or {})
    out = []
    for o in (ops.get("aperte") or []) + (ops.get("chiuse") or []):
        if o.get("moneta") != moneta:
            continue
        for ev in o.get("eventi") or []:
            try:
                t = int(ev[0]) * 1000
                if dal_ms < t <= al_ms:
                    out.append((t, abs(_f(ev[2])), _f(ev[3])))
            except (TypeError, ValueError, IndexError):
                continue
    return sorted(out)


def misura_ritardo(op: dict, doc: dict, dal_ms: int | None, ora_ms: int) -> None:
    """Aggiunge a `op` ritardo_ore e costo_ritardo_bp se il wallet ha eventi sulla moneta dopo il giro precedente."""
    if dal_ms is None:
        return
    al = int(doc.get("aggiornato_ms") or ora_ms)
    ev = eventi_wallet(doc, op["moneta"], dal_ms, al)
    if not ev:
        return
    op["ritardo_ore"] = round((ora_ms - ev[0][0]) / ORA_MS, 2)
    q = sum(e[1] for e in ev)
    if q > 0:
        pw = sum(e[1] * e[2] for e in ev) / q
        if pw > 0:
            verso = _segno(_f(op.get("monete")))
            op["prezzo_wallet"] = _sig(pw)
            op["costo_ritardo_bp"] = round((_f(op["mid"]) - pw) / pw * 1e4 * verso, 1)


# ------------------------------------------------------------------ confronto, serie, criteri (pure)

def foto_wallet(doc: dict) -> dict | None:
    """Ultimo punto di serie.conto: {giorno, valore, risultato} (None se manca)."""
    s = doc.get("serie") or {}
    col = s.get("colonne_conto") or ["giorno", "valore_totale", "risultato_totale"]
    righe = s.get("conto") or []
    try:
        iv, ir = col.index("valore_totale"), col.index("risultato_totale")
    except ValueError:
        return None
    for r in reversed(righe):
        try:
            if r[iv] is not None and r[ir] is not None and _f(r[iv]) > 0:
                return {"giorno": r[0], "valore": _f(r[iv]), "risultato": _f(r[ir])}
        except (IndexError, TypeError):
            continue
    return None


def pnl_per_moneta(doc: dict) -> dict[str, float]:
    """P&L cumulato del wallet per moneta dal documento seguiti: Σ netto delle operazioni (realizzato − commissioni + funding,
    chiuse e aperte) + non realizzato delle posizioni attuali. La differenza fra due giri è il P&L della moneta nell'intervallo."""
    out: dict[str, float] = {}
    ops = doc.get("operazioni") or {}
    for o in (ops.get("chiuse") or []) + (ops.get("aperte") or []):
        c = o.get("moneta")
        if not c:
            continue
        netto = o.get("netto")
        if netto is None:
            netto = _f(o.get("realizzato")) - _f(o.get("commissioni")) + _f(o.get("funding"))
        out[c] = out.get(c, 0.0) + _f(netto)
    for p in doc.get("posizioni") or []:
        c = p.get("moneta")
        if c:
            out[c] = out.get(c, 0.0) + _f(p.get("non_realizzato"))
    return out


NOTA_COPIABILE = (
    "Rendimento del wallet sulle sole monete ammesse dalla copia, ponderato nel tempo: a ogni giro r = scala del tetto 1x del "
    "giro precedente × Σ ΔP&L delle monete ammesse (prima o adesso) / valore del conto del wallet al giro precedente. Il P&L per "
    "moneta viene dal documento seguiti (netto delle operazioni + non realizzato delle posizioni). Approssimazioni: il non "
    "realizzato è al prezzo del documento (minuti prima del mid della copia); se seguiti ricalcola le operazioni passate la "
    "differenza entra nel giro in cui accade; le monete già escluse restano fuori anche per il tratto prima dell'esclusione.")


def compatta_serie(punti: list[list], ora_ms: int, massimo: int = MAX_PUNTI, giorni_orari: int = GIORNI_ORARI) -> list[list]:
    """Oltre `massimo` punti: quelli più vecchi di `giorni_orari` giorni diventano uno al giorno (l'ultimo del giorno)."""
    if len(punti) <= massimo:
        return punti
    limite = _iso(ora_ms - giorni_orari * GIORNO_MS)[:16] + "Z"
    vecchi, recenti = [p for p in punti if p[0] < limite], [p for p in punti if p[0] >= limite]
    per_giorno: dict[str, list] = {}
    for p in vecchi:
        per_giorno[p[0][:10]] = p
    out = [per_giorno[g] for g in sorted(per_giorno)] + recenti
    return out[-massimo:]


def valuta_criteri(copia: dict, ora_ms: int) -> dict:
    settimane = (ora_ms - int(copia.get("avvio_ms") or ora_ms)) / (7 * GIORNO_MS)
    finito = settimane >= CRITERI["settimane_min"]
    conf = copia.get("confronto") or {}
    scarto = conf.get("scarto_punti")
    copertura = conf.get("quota_esposizione_wallet_copiabile_media_pct")
    calo = _f(copia.get("calo_max_pct"))
    g = copia.get("giri") or {}
    buchi = len(g.get("buchi_oltre_6h") or []) + (1 if _f(g.get("buco_in_corso_ore")) > CRITERI["buco_ore"] else 0)

    def esito(ok: bool, subito_falso: bool = False):
        if subito_falso:
            return False
        return ok if finito else "in_corso"

    c = {
        "durata": {"regola": f"almeno {CRITERI['settimane_min']} settimane di copia", "valore": round(settimane, 2),
                   "esito": True if finito else "in_corso"},
        "scarto": {"regola": f"|scarto| ≤ {CRITERI['scarto_max_punti']:.0f} punti fra la copia e il wallet sulle sole "
                             "monete copiate (fedeltà della copia)",
                   "valore": scarto, "esito": esito(scarto is not None and abs(scarto) <= CRITERI["scarto_max_punti"])},
        "calo": {"regola": f"calo massimo della copia ≤ {CRITERI['calo_max_pct']:.0f}%", "valore": round(calo, 2),
                 "esito": esito(True, calo > CRITERI["calo_max_pct"])},
        "continuita": {"regola": f"al massimo {CRITERI['buchi_max']} interruzioni oltre {CRITERI['buco_ore']:.0f} ore "
                                 "consecutive senza giri operati", "valore": buchi,
                       "esito": esito(True, buchi > CRITERI["buchi_max"])},
    }
    c["soddisfatti"] = all(v["esito"] is True for v in c.values() if isinstance(v, dict))
    # informativo, non bloccante: quanto del wallet la copia rappresenta
    c["copertura"] = {"regola": f"quota media dell'esposizione del wallet copiabile ≥ {CRITERI['copertura_min_pct']:.0f}%",
                      "valore": copertura, "esito": None if copertura is None else copertura >= CRITERI["copertura_min_pct"],
                      "bloccante": False,
                      "nota": "Solo informativo: sotto il 50% la copia segue una parte minoritaria del wallet."}
    c["nota"] = ("Solo indicazione: il passaggio al reale lo decide l'utente; questo modulo non lo valuta né lo esegue "
                 "(nessun ordine reale, nessuna chiave).")
    return c


# ------------------------------------------------------------------ giro di una copia (puro: nessuna rete, nessun file)

def nuova_copia(indirizzo: str, nome: str, capitale: float, ora_ms: int) -> dict:
    return {"indirizzo": indirizzo, "nome": nome, "attiva": True, "avvio_ms": ora_ms, "avvio_il": _iso(ora_ms),
            "capitale_iniziale": capitale, "contanti": capitale, "equity": capitale, "rendimento_pct": 0.0,
            "posizioni": {}, "esposizione": 0.0, "leva": 0.0,
            "totali": {"commissioni": 0.0, "slittamento": 0.0, "funding": 0.0, "realizzato": 0.0, "n_operazioni": 0},
            "picco_equity": capitale, "calo_max_pct": 0.0, "calo_attuale_pct": 0.0,
            "wallet": {"fattore": 1.0, "rif": None},
            "confronto": {}, "giri": {"n_operati": 0, "n_non_operati": 0, "ultimo_operato_ms": None, "ultimo_operato_il": None,
                                       "buchi_oltre_6h": [], "buco_in_corso_ore": 0.0},
            "ultimo_giro": None, "serie": {"colonne": ["t", "equity", "rend_copia_pct", "rend_wallet_pct"], "punti": []},
            "operazioni": [], "note": [], "criteri": {}}


def _nota(copia: dict, ora_ms: int, testo: str) -> None:
    note = copia.setdefault("note", [])
    note.append({"il": _iso(ora_ms), "testo": testo})
    del note[:-MAX_NOTE]


def _non_opera(copia: dict, ora_ms: int, motivo: str) -> dict:
    g = copia["giri"]
    g["n_non_operati"] = int(g.get("n_non_operati") or 0) + 1
    ult = g.get("ultimo_operato_ms")
    g["buco_in_corso_ore"] = round((ora_ms - ult) / ORA_MS, 2) if ult else 0.0
    copia["ultimo_giro"] = {"il": _iso(ora_ms), "esito": "non operato", "motivo": motivo, "operazioni": [], "esclusi": {}}
    _nota(copia, ora_ms, f"giro non operato: {motivo}")
    copia["criteri"] = valuta_criteri(copia, ora_ms)
    return copia


def giro(copia: dict | None, indirizzo: str, doc: dict | None, mercato: dict | None, capitale: float, ora_ms: int,
         nome: str | None = None) -> dict:
    """Un giro orario della copia. `copia` None = avvio. Non solleva eccezioni per dati mancanti: annota e non opera."""
    nome = nome or (doc or {}).get("nome") or indirizzo[:10]
    if copia is None:
        copia = nuova_copia(indirizzo, nome, capitale, ora_ms)
        copia["avvio_ms"] = copia["avvio_il"] = None     # l'avvio è il primo giro OPERATO, non il primo tentativo
    avvio = copia.get("avvio_ms") is None
    copia["nome"], copia["attiva"] = nome, True

    if doc is None:
        return _non_opera(copia, ora_ms, "documento del wallet mancante")
    doc_ms = doc.get("aggiornato_ms")
    if not doc_ms:
        return _non_opera(copia, ora_ms, "documento del wallet senza data")
    eta = (ora_ms - int(doc_ms)) / ORA_MS
    if eta > DOC_MAX_ORE:
        return _non_opera(copia, ora_ms, f"documento del wallet vecchio di {eta:.1f} ore (massimo {DOC_MAX_ORE:.0f})")
    valore_w = _f((doc.get("conto") or {}).get("valore_totale"))
    if valore_w <= 0:
        return _non_opera(copia, ora_ms, "valore del conto del wallet non disponibile")

    if avvio:
        copia.update(avvio_ms=ora_ms, avvio_il=_iso(ora_ms))
    g = copia["giri"]
    prec_ms = None if avvio else g.get("ultimo_operato_ms")
    # eventi del wallet da confrontare: quelli dopo il documento usato al giro precedente (non dopo l'ora del giro)
    dal_eventi = None if avvio else (g.get("ultimo_documento_ms") or prec_ms)

    # 1) prezzi delle monete tenute; funding maturato nelle ore dal giro precedente, sulle posizioni tenute
    prezzi = {}
    for c, pos in copia["posizioni"].items():
        px = prezzo(c, mercato, doc)
        if px is None:
            px = _f(pos.get("prezzo")) or None
            _nota(copia, ora_ms, f"{c}: prezzo non disponibile, uso l'ultimo noto")
        prezzi[c] = px
    if prec_ms:
        ore = max(0.0, (ora_ms - prec_ms) / ORA_MS)
        for c, pos in copia["posizioni"].items():
            tasso = tasso_funding(c, mercato, doc)
            if tasso is None or prezzi.get(c) is None:
                _nota(copia, ora_ms, f"{c}: tasso di funding non disponibile, funding non maturato in questo giro")
                continue
            pagato = _f(pos["monete"]) * prezzi[c] * tasso * ore       # positivo = la copia paga
            copia["contanti"] = _f(copia["contanti"]) - pagato
            pos["funding"] = _f(pos.get("funding")) - pagato
            copia["totali"]["funding"] = _f(copia["totali"].get("funding")) - pagato

    def equity() -> float:
        return _f(copia["contanti"]) + sum(_f(p["monete"]) * _f(prezzi.get(c)) for c, p in copia["posizioni"].items())

    eq = equity()
    # 2) obiettivi e operazioni
    target, esclusi, scala = obiettivi(doc, eq, mercato, set(copia["posizioni"]))
    operazioni = []
    for c in sorted(set(target) | set(copia["posizioni"])):
        px = prezzi.get(c) or prezzo(c, mercato, doc)
        if px is None:
            _nota(copia, ora_ms, f"{c}: nessun prezzo, nessuna operazione")
            continue
        prezzi[c] = px
        q0 = _f((copia["posizioni"].get(c) or {}).get("monete"))
        att, obj = q0 * px, target.get(c, 0.0)
        if c in esclusi and q0 != 0:
            obj = 0.0                                 # moneta non più ammessa: si chiude
        tipo = da_eseguire(att, obj, eq)
        if tipo is None:
            continue
        q1 = 0.0 if tipo == "chiusura" or abs(obj) < MIN_ORDINE else obj / px
        motivo = "avvio" if avvio else ("moneta esclusa: " + esclusi[c]) if c in esclusi else "wallet"
        op = esegui_operazione(copia, c, q1, px, ora_ms, tipo, motivo)
        if not avvio:
            misura_ritardo(op, doc, dal_eventi, ora_ms)
        operazioni.append(op)
    copia["operazioni"].extend(operazioni)
    del copia["operazioni"][:-MAX_OPERAZIONI]

    # 3) stato dopo le operazioni
    eq = equity()
    for c, pos in copia["posizioni"].items():
        pos["prezzo"] = _sig(prezzi[c])
        pos["valore"] = _r(_f(pos["monete"]) * prezzi[c])
        pos["quota_pct"] = _r(_f(pos["monete"]) * prezzi[c] / eq * 100) if eq > 0 else None
        pos["non_realizzato"] = _r((prezzi[c] - _f(pos.get("ingresso"))) * _f(pos["monete"]))
        pos["funding"] = _r(_f(pos.get("funding")), 4)
        pos["ingresso"] = _sig(_f(pos.get("ingresso")))
    esp = sum(abs(_f(p["monete"]) * prezzi[c]) for c, p in copia["posizioni"].items())
    copia["equity"], copia["esposizione"] = _r(eq), _r(esp)
    copia["leva"] = _r(esp / eq, 3) if eq > 0 else None
    copia["contanti"] = round(_f(copia["contanti"]), 6)
    cap = _f(copia.get("capitale_iniziale")) or capitale
    copia["rendimento_pct"] = _r((eq / cap - 1) * 100, 3)
    copia["picco_equity"] = max(_f(copia.get("picco_equity")) or cap, eq)
    copia["calo_attuale_pct"] = _r((copia["picco_equity"] - eq) / copia["picco_equity"] * 100, 3)
    copia["calo_max_pct"] = max(_f(copia.get("calo_max_pct")), copia["calo_attuale_pct"])
    for k in ("commissioni", "slittamento", "funding", "realizzato"):
        copia["totali"][k] = round(_f(copia["totali"].get(k)), 4)

    # 4) rendimento ponderato del wallet: r = Δrisultato / valore precedente, concatenato da un giro operato all'altro
    w = copia["wallet"]
    fw = foto_wallet(doc)
    if fw is None:
        _nota(copia, ora_ms, "serie del conto del wallet non disponibile: rendimento del wallet invariato")
    else:
        rif = w.get("rif")
        if rif and _f(rif.get("valore")) > 0:
            w["fattore"] = _f(w.get("fattore"), 1.0) * (1 + (fw["risultato"] - _f(rif["risultato"])) / _f(rif["valore"]))
        w["rif"] = fw
    rend_w = (_f(w.get("fattore"), 1.0) - 1) * 100
    w["rendimento_pct"] = _r(rend_w, 3)

    # 4b) rendimento del wallet sulle sole monete copiate (fedeltà): r = scala_prec × Σ ΔP&L ammesse / valore precedente
    cum = pnl_per_moneta(doc)
    amm_prec = set(w.get("ammesse") or [])
    ammesse_ora = {c for c in set(cum) | set(w.get("pnl") or {})
                   if ammessa(c, mercato, c in amm_prec or c in copia["posizioni"])[0]}
    if not avvio and w.get("pnl") is not None and _f(w.get("valore_prec")) > 0:
        prima = w["pnl"]
        d = sum(cum.get(c, 0.0) - _f(prima.get(c)) for c in amm_prec | ammesse_ora)
        w["fattore_copiabile"] = _f(w.get("fattore_copiabile"), 1.0) * (
            1 + _f(w.get("scala_prec"), 1.0) * d / _f(w["valore_prec"]))
    w.setdefault("fattore_copiabile", 1.0)
    w.update(pnl={c: round(v, 2) for c, v in cum.items()}, ammesse=sorted(ammesse_ora), valore_prec=valore_w,
             scala_prec=scala)
    rend_wc = (_f(w.get("fattore_copiabile"), 1.0) - 1) * 100
    w["rendimento_copiabile_pct"] = _r(rend_wc, 3)

    # 5) giri, buchi oltre 6 ore, serie
    if prec_ms and (ora_ms - prec_ms) / ORA_MS > CRITERI["buco_ore"]:
        g.setdefault("buchi_oltre_6h", []).append({"dal": _iso(prec_ms), "al": _iso(ora_ms),
                                                    "ore": round((ora_ms - prec_ms) / ORA_MS, 2)})
    g["n_operati"] = int(g.get("n_operati") or 0) + 1
    g["ultimo_operato_ms"], g["ultimo_operato_il"], g["buco_in_corso_ore"] = ora_ms, _iso(ora_ms), 0.0
    g["ultimo_documento_ms"] = int(doc_ms)
    s = copia["serie"]
    s["colonne"] = ["t", "equity", "rend_copia_pct", "rend_wallet_pct", "rend_wallet_copiabile_pct"]
    s["punti"].append([_iso(ora_ms)[:16] + "Z", _r(eq), copia["rendimento_pct"], _r(rend_w, 3), _r(rend_wc, 3)])
    s["punti"] = compatta_serie(s["punti"], ora_ms)

    # 6) confronto e criteri
    tutte = copia["operazioni"]
    rit = [o["ritardo_ore"] for o in tutte if o.get("ritardo_ore") is not None]
    crit = [o["costo_ritardo_bp"] for o in tutte if o.get("costo_ritardo_bp") is not None]
    esp_w = sum(abs(nozionale_wallet(p)) for p in doc.get("posizioni") or [])
    esp_amm = sum(abs(nozionale_wallet(p)) for p in doc.get("posizioni") or [] if p.get("moneta") not in esclusi)
    quota = esp_amm / esp_w * 100 if esp_w > 0 else None
    if quota is not None:
        w["quota_somma"] = _f(w.get("quota_somma")) + quota
        w["quota_n"] = int(w.get("quota_n") or 0) + 1
    quota_media = w["quota_somma"] / w["quota_n"] if w.get("quota_n") else None
    copia["confronto"] = {
        "dal": copia["avvio_il"], "giorni": round((ora_ms - copia["avvio_ms"]) / GIORNO_MS, 2),
        "rendimento_copia_pct": copia["rendimento_pct"], "rendimento_wallet_copiabile_pct": _r(rend_wc, 3),
        "rendimento_wallet_pct": _r(rend_w, 3),
        "scarto_punti": _r(copia["rendimento_pct"] - rend_wc, 3),
        "scarto_intero_wallet_punti": _r(copia["rendimento_pct"] - rend_w, 3),
        "nota_copiabile": NOTA_COPIABILE, "calo_max_copia_pct": _r(copia["calo_max_pct"], 3),
        "ritardo_medio_ore": _r(sum(rit) / len(rit)) if rit else None, "n_ritardi_misurati": len(rit),
        "costo_ritardo_medio_bp": _r(sum(crit) / len(crit), 1) if crit else None,
        "quota_esposizione_wallet_copiabile_pct": _r(quota, 1),
        "quota_esposizione_wallet_copiabile_media_pct": _r(quota_media, 1),
        "leva_wallet": _r(esp_w / valore_w, 3), "scala_tetto": _r(scala, 4),
    }
    copia["ultimo_giro"] = {"il": _iso(ora_ms), "esito": "operato", "motivo": "avvio" if avvio else None,
                            "documento_il": doc.get("aggiornato_il"), "operazioni": operazioni,
                            "esclusi": esclusi, "scala_tetto": _r(scala, 4),
                            "obiettivi": {c: _r(v) for c, v in sorted(target.items())}}
    if avvio:
        _nota(copia, ora_ms, f"avvio della copia sulla carta con {cap:,.0f} $: aperte {len(operazioni)} posizioni del wallet in scala")
    copia["criteri"] = valuta_criteri(copia, ora_ms)
    return copia


# ------------------------------------------------------------------ documento e giro completo

REGOLE = {
    "solo_carta": True,
    "copia": "posizione del wallet (non i singoli ordini): nozionale firmato / valore del conto del wallet × equity della copia",
    "tetto_leva": TETTO_LEVA, "soglia_ribilancio_obiettivo": SOGLIA_REL, "soglia_ribilancio_equity": SOGLIA_EQUITY,
    "ordine_minimo_usd": MIN_ORDINE, "slittamento": SLITTAMENTO, "commissione_taker": COMMISSIONE,
    "volume_min_24h_usd": VOLUME_MIN, "volume_tenuta_24h_usd": VOLUME_TENUTA, "lista_fissa": list(LISTA_FISSA),
    "mercati": "solo dex principale (niente HIP-3 come xyz:, para:)", "documento_max_ore": DOC_MAX_ORE,
    "funding": "tasso orario di metaAndAssetCtxs × ore dal giro precedente × nozionale tenuto (positivo: i long pagano)",
}
CRITERI_REALE = {
    "settimane_min": CRITERI["settimane_min"], "scarto_max_punti": CRITERI["scarto_max_punti"],
    "calo_max_pct": CRITERI["calo_max_pct"], "interruzione_ore": CRITERI["buco_ore"], "interruzioni_max": CRITERI["buchi_max"],
    "copertura_min_pct": CRITERI["copertura_min_pct"],
    "testo": ("Per passare al reale: almeno 8 settimane di copia, |scarto| ≤ 3 punti fra la copia e il wallet sulle sole "
              "monete copiate (fedeltà), calo massimo della copia ≤ 20%, al massimo 3 interruzioni oltre 6 ore consecutive "
              "senza giri. Informativo, non bloccante: copertura media ≥ 50% dell'esposizione del wallet. Solo indicazione: "
              "il modulo non valuta né esegue il reale."),
}


def esegui(data_dir: Path = DIR, ora_ms: int | None = None, mercato_fn=None, env=None, log=print) -> dict | None:
    """Giro completo: legge i documenti seguiti, aggiorna ogni copia, scrive copia_carta.json. `mercato_fn()` -> dict o None
    (chiamata solo se almeno una copia ha un documento da usare). Mai eccezioni: None se non è stato possibile scrivere."""
    try:
        ora_ms = ora_ms or _ora_ms()
        wallet, capitale = parametri(env, log)
        p = Path(data_dir) / FILE
        prec = leggi_json(p, None)
        if not isinstance(prec, dict) or not isinstance(prec.get("copie"), dict):
            prec = {"copie": {}}
        elenco = {str(v.get("indirizzo", "")).lower(): v for v in (leggi_json(Path(data_dir) / "elenco.json", []) or [])
                  if isinstance(v, dict)}
        mercato, chiesto = None, False
        copie = dict(prec["copie"])
        for a in wallet:
            try:
                doc = leggi_json(Path(data_dir) / f"{a}.json", None)
                doc = doc if isinstance(doc, dict) else None
                if doc is not None and not chiesto:
                    chiesto = True
                    try:
                        mercato = mercato_fn() if mercato_fn else mercato_da_api(log=log)
                    except Exception as e:  # noqa: BLE001
                        log(f"[copia_carta] dati di mercato non disponibili ({type(e).__name__}): lista fissa")
                        mercato = None
                nome = (elenco.get(a) or {}).get("nome") or (doc or {}).get("nome")
                vecchia = copie.get(a)
                if vecchia and _f(vecchia.get("capitale_iniziale")) != capitale and vecchia.get("avvio_ms"):
                    testo = (f"RADAR_COPIA_CAPITALE = {capitale:,.0f} $ ignorato: la copia è avviata con "
                             f"{_f(vecchia.get('capitale_iniziale')):,.0f} $")
                    if not any(n.get("testo") == testo for n in vecchia.get("note") or []):
                        _nota(vecchia, ora_ms, testo)
                copie[a] = giro(vecchia, a, doc, mercato, capitale, ora_ms, nome)
                c = copie[a]
                ug = c.get("ultimo_giro") or {}
                log(f"[copia_carta] {c['nome']}: {ug.get('esito')}"
                    + (f" ({ug.get('motivo')})" if ug.get("motivo") else "")
                    + f" · equity {c['equity']:,.2f} $ ({c['rendimento_pct']:+.2f}%) · operazioni {len(ug.get('operazioni') or [])}"
                    + (f" · scarto {c['confronto'].get('scarto_punti'):+.2f} punti" if (c.get("confronto") or {}).get("scarto_punti") is not None else ""))
            except Exception as e:  # noqa: BLE001
                log(f"[copia_carta] {a[:10]}: errore {type(e).__name__}: {e}")
        for a, c in copie.items():
            if a not in wallet and isinstance(c, dict):
                c["attiva"] = False
        doc_out = {"versione": VERSIONE, "aggiornato_il": _iso(ora_ms), "solo_carta": True,
                   "avvertenza": "Copia simulata sulla carta: nessun ordine reale, nessuna chiave, nessuna chiamata autenticata.",
                   "regole": REGOLE, "criteri_reale": CRITERI_REALE, "copie": copie}
        scrivi_atomico(p, (json.dumps(doc_out, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        return doc_out
    except Exception as e:  # noqa: BLE001
        log(f"[copia_carta] giro non completato: {type(e).__name__}: {e}")
        return None


def main(argv: list[str] | None = None) -> int:
    try:
        argv = sys.argv[1:] if argv is None else argv
        dati = Path(argv[argv.index("--dati") + 1]) if "--dati" in argv else DIR
        esegui(dati)
    except Exception as e:  # noqa: BLE001
        print(f"[copia_carta] errore: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
