"""Avvisi Telegram sui movimenti GRANDI dei wallet seguiti (richiesta dell'utente del 21/12/2026). Gira ogni ora dopo
radar.seguiti e radar.copia_carta (`python -m radar.seguiti_avvisi`, passo «Wallet seguiti» di daily.yml).

Quando avvisa (confronto con la fotografia del giro precedente, data/seguiti/avvisi_stato.json):
- una posizione NUOVA, CHIUSA o GIRATA (da long a short o viceversa) con nozionale ≥ 25% del valore del conto del wallet
  (SOGLIA_CONTO) oppure ≥ 1 M$ (SOGLIA_USD);
- BTC o ETH cambiano lato (apertura da zero, chiusura, giro) a qualunque dimensione sopra la polvere (1% del conto,
  POLVERE_PRINCIPALI: una posizione minuscola non è un cambio di lato).
Aggiunte e riduzioni di una posizione già aperta non avvisano.

Regole anti-rumore
- Al massimo un messaggio per giro per wallet (più movimenti nello stesso messaggio).
- Primo giro per un wallet: solo fotografia, nessun invio (anche per un wallet aggiunto dopo).
- Stesso documento del giro precedente (`aggiornato_ms` invariato): niente da confrontare. Documento più vecchio di 3 ore:
  saltato (posizioni non attuali).
- Invio non riuscito: la fotografia di riferimento resta quella vecchia e il giro dopo riprova; dopo SCADENZA_ORE ore di
  tentativi l'avviso si lascia cadere (solo log) e si riparte dalla fotografia nuova.
- Fra 23 e 07 (Europe/Rome) il messaggio parte senza suono (disable_notification).
- Interruttore RADAR_SEGUITI_AVVISI (predefinito "1"; "0" spegne): spento, la fotografia si aggiorna comunque, così
  riaccendendo non arrivano movimenti vecchi.
- Voci con "seguito": false in elenco.json (Wallet 1 e 2 dal 22/12/2026): solo fotografia, nessun invio.
- MAI messaggi d'errore su Telegram (scelta dell'utente): gli errori vanno solo nel log; nessuna eccezione esce dal modulo.

Se il wallet è copiato sulla carta (radar/copia_carta.py) il messaggio ha una riga «Copia sulla carta: …» con quello che la
copia ha fatto nello stesso giro. Solo osservazione: mai un segnale per W3.2, mai un ordine reale.
Le funzioni di confronto e messaggio sono pure (tests/test_seguiti_avvisi.py; l'invio è una funzione passata).

Modalità veloce (21/12/2026, «i movimenti del Wallet 3 in tempo semi-reale»): `python -m radar.seguiti_avvisi veloce`,
ogni ~90 s nelle attese del ciclo di liqsnap.yml, per i wallet di RADAR_AVVISI_VELOCI (predefinito Wallet 3; "0" nessuno).
Legge l'API pubblica dal vivo e avvisa per: posizione nuova, chiusa o girata ≥ 20.000 $; aggiunta o riduzione ≥ 10% della
posizione e ≥ 50.000 $; ordini nuovi o tolti ≥ 250.000 $ sulla stessa moneta e lato (una riga riassuntiva con l'effetto se
eseguiti). Un messaggio aggregato per passaggio, al massimo uno ogni 3 minuti per wallet (i movimenti si accumulano);
primo passaggio senza stato muto; API in errore: niente messaggi, solo log. Stato in RADAR_AVVISI_VELOCI_STATO (nel ciclo:
cartella temporanea del runner salvata con actions/cache) o data/seguiti/avvisi_veloci.json. Per questi wallet la modalità
oraria aggiorna solo la fotografia e non invia (niente doppioni).

Uso: python3 -m radar.seguiti_avvisi [veloce] [--dati cartella] [--senza-telegram]
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .seguiti import seguito

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "seguiti"
FILE = "avvisi_stato.json"
FILE_COPIA = "copia_carta.json"
VERSIONE = 1
SOGLIA_CONTO = 0.25           # nozionale ≥ 25% del valore del conto del wallet ...
SOGLIA_USD = 1_000_000.0      # ... oppure ≥ 1 M$
PRINCIPALI = ("BTC", "ETH")   # cambio di lato sempre avvisato (sopra la polvere)
POLVERE_PRINCIPALI = 0.01     # 1% del conto
DOC_MAX_ORE = 3.0
SCADENZA_ORE = 6.0
COPIA_RECENTE_ORE = 2.0       # la riga della copia usa l'ultimo giro della copia solo se è di queste ore
MAX_REGISTRO = 100
NOTTE = (23, 7)
ROMA = ZoneInfo("Europe/Rome")
ORA_MS = 3_600_000
VERBI = {"apre": "apre", "chiude": "chiude", "gira": "gira"}


def _f(x, default: float = 0.0) -> float:
    try:
        v = float(x)
        return v if v == v and v not in (float("inf"), float("-inf")) else default
    except (TypeError, ValueError):
        return default


def _iso(ms) -> str | None:
    return None if ms is None else datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ora_ms() -> int:
    return int(datetime.now(timezone.utc).timestamp() * 1000)


def _segno(x: float) -> int:
    return (x > 0) - (x < 0)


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


def acceso(env=None) -> bool:
    env = os.environ if env is None else env
    return str(env.get("RADAR_SEGUITI_AVVISI", "1")).strip().lower() not in ("0", "no", "false", "off")


def notte(ora_ms: int) -> bool:
    h = datetime.fromtimestamp(ora_ms / 1000, tz=ROMA).hour
    return h >= NOTTE[0] or h < NOTTE[1]


# ------------------------------------------------------------------ fotografia e confronto (pure)

def fotografia(doc: dict) -> dict:
    """Posizioni del documento seguiti -> {moneta: {nozionale firmato, monete, ingresso}} + valore del conto."""
    pos = {}
    for p in doc.get("posizioni") or []:
        c = p.get("moneta")
        q = _f(p.get("monete"))
        s = _segno(q) or (1 if p.get("lato") == "long" else -1 if p.get("lato") == "short" else 0)
        if not c or not s:
            continue
        pos[c] = {"nozionale": round(s * abs(_f(p.get("valore"))), 2), "monete": q, "ingresso": p.get("ingresso")}
    return {"doc_ms": doc.get("aggiornato_ms"), "conto": _f((doc.get("conto") or {}).get("valore_totale")) or None,
            "esposizione": _f((doc.get("conto") or {}).get("esposizione")) or None, "posizioni": pos}


def _base(moneta: str) -> str:
    return moneta.split(":", 1)[1] if ":" in moneta else moneta


def confronta(prima: dict, dopo: dict) -> list[dict]:
    """Movimenti da avvisare fra due fotografie: apre / chiude / gira, sopra soglia o BTC/ETH che cambiano lato."""
    conto = dopo.get("conto") or prima.get("conto") or 0.0
    p0, p1 = prima.get("posizioni") or {}, dopo.get("posizioni") or {}
    out = []
    for c in sorted(set(p0) | set(p1)):
        n0 = _f((p0.get(c) or {}).get("nozionale"))
        n1 = _f((p1.get(c) or {}).get("nozionale"))
        s0, s1 = _segno(n0), _segno(n1)
        if s0 == s1:
            continue
        tipo = "apre" if s0 == 0 else "chiude" if s1 == 0 else "gira"
        dim = abs(n1) if tipo == "apre" else abs(n0) if tipo == "chiude" else max(abs(n0), abs(n1))
        grande = dim >= SOGLIA_USD or (conto > 0 and dim >= SOGLIA_CONTO * conto)
        btc_eth = ":" not in c and c in PRINCIPALI and (conto <= 0 or dim >= POLVERE_PRINCIPALI * conto)
        if not (grande or btc_eth):
            continue
        out.append({"moneta": c, "tipo": tipo, "lato_prima": {1: "long", -1: "short"}.get(s0),
                    "lato": {1: "long", -1: "short"}.get(s1), "usd": round(abs(n1) if s1 else abs(n0), 2),
                    "usd_prima": round(abs(n0), 2), "quota_conto_pct": round(dim / conto * 100, 1) if conto > 0 else None,
                    "perche": "grande" if grande else "BTC/ETH cambia lato",
                    "ingresso": (p1.get(c) or {}).get("ingresso")})
    return out


def prezzo_evento(ev: dict, doc: dict, dal_ms: int | None) -> tuple[float | None, float | None]:
    """(prezzo, risultato netto dell'operazione chiusa se noto): ingresso della posizione nuova per apre/gira; per chiude il
    prezzo di uscita dell'ultima operazione chiusa sulla moneta (dopo `dal_ms`), altrimenti il prezzo del documento."""
    c = ev["moneta"]
    if ev["tipo"] in ("apre", "gira") and _f(ev.get("ingresso")) > 0:
        return _f(ev["ingresso"]), None
    if ev["tipo"] == "chiude":
        chiuse = [o for o in ((doc.get("operazioni") or {}).get("chiuse") or []) if o.get("moneta") == c and o.get("chiusa_il")]
        if dal_ms:
            chiuse = [o for o in chiuse if o["chiusa_il"] >= (_iso(dal_ms) or "")]
        if chiuse:
            o = max(chiuse, key=lambda o: o["chiusa_il"])
            if _f(o.get("prezzo_uscita")) > 0:
                return _f(o["prezzo_uscita"]), (_f(o["netto"]) if o.get("netto") is not None else None)
    px = _f((doc.get("prezzi") or {}).get(c))
    return (px or None), None


# ------------------------------------------------------------------ messaggio (puro)

def _usd(x: float) -> str:
    from . import telegram as T
    x = abs(_f(x))
    if x >= 1e6:
        return "$" + T.num(x / 1e6, 2 if x < 1e7 else 1) + "M"
    return T.usd(x)


def _prezzo(x) -> str:
    from . import telegram as T
    x = _f(x)
    if x <= 0:
        return "n.d."
    if x >= 1000:
        return T.usd(x)
    if x >= 1:
        return "$" + T.num(x, 2)
    return "$" + f"{x:.4g}".replace(".", ",")


def nome_moneta(c: str) -> str:
    return f"{_base(c)} ({c.split(':', 1)[0]})" if ":" in c else c


def _azione(ev: dict) -> str:
    if ev["tipo"] == "gira":
        return f"gira da {ev['lato_prima'].upper()} a {ev['lato'].upper()}"
    lato = ev["lato"] if ev["tipo"] == "apre" else ev["lato_prima"]
    return f"{VERBI[ev['tipo']]} {lato.upper()}"


def riga_copia(copia: dict | None, eventi: list[dict], ora_ms: int) -> str | None:
    """«Copia sulla carta: …» con le operazioni della copia nello stesso giro sulle monete dell'avviso."""
    from . import telegram as T
    if not copia or not copia.get("attiva"):
        return None
    ug = copia.get("ultimo_giro") or {}
    try:
        recente = ug.get("il") and (ora_ms - datetime.strptime(ug["il"], "%Y-%m-%dT%H:%M:%SZ")
                                    .replace(tzinfo=timezone.utc).timestamp() * 1000) <= COPIA_RECENTE_ORE * ORA_MS
    except ValueError:
        recente = False
    coda = ""
    if copia.get("equity") is not None and copia.get("rendimento_pct") is not None:
        coda = f" · equity {T.usd_c(_f(copia['equity']))} ({T.pc(_f(copia['rendimento_pct']))})"
    if not recente:
        return f"Copia sulla carta: nessun giro recente della copia{coda}"
    if ug.get("esito") != "operato":
        return f"Copia sulla carta: nessuna operazione in questo giro ({T.esc(ug.get('motivo') or 'non operato')}){coda}"
    ops = {o.get("moneta"): o for o in ug.get("operazioni") or []}
    esclusi = ug.get("esclusi") or {}
    parti = []
    for ev in eventi:
        c = ev["moneta"]
        o = ops.get(c)
        if o:
            verbo = {"apertura": "apre", "chiusura": "chiude", "inversione": "gira a", "aggiunta": "aggiunge a",
                     "riduzione": "riduce"}.get(o.get("tipo"), o.get("tipo"))
            parti.append(f"{T.esc(nome_moneta(c))} {verbo} {str(o.get('lato') or '').upper()} {T.usd_c(_f(o.get('usd')))} "
                         f"a {_prezzo(o.get('prezzo'))}")
        elif c in esclusi or ":" in c:
            parti.append(f"{T.esc(nome_moneta(c))} non copiato ({T.esc(esclusi.get(c) or 'fuori dalle monete ammesse')})")
        else:
            parti.append(f"{T.esc(nome_moneta(c))} nessuna operazione")
    return "Copia sulla carta: " + "; ".join(parti) + coda


def messaggio(nome: str, eventi: list[dict], foto: dict, doc: dict, dal_ms: int | None, copia: dict | None,
              ora_ms: int) -> str:
    from . import telegram as T
    if len(eventi) == 1:
        ev = eventi[0]
        titolo = f"{T.esc(nome)} · {_azione(ev)} {T.esc(nome_moneta(ev['moneta']))}"
    else:
        titolo = f"{T.esc(nome)} · {len(eventi)} movimenti grandi"
    righe = []
    for ev in eventi:
        px, netto = prezzo_evento(ev, doc, dal_ms)
        dim = ev["usd"] if ev["tipo"] != "chiude" else ev["usd_prima"]
        quota = f" ({T.num(ev['quota_conto_pct'], 0)}% del conto)" if ev.get("quota_conto_pct") is not None else ""
        r = f"{T.esc(nome_moneta(ev['moneta']))}: {_azione(ev)} <b>{_usd(dim)}</b>{quota} a {_prezzo(px)}"
        if netto is not None:
            r += f" · risultato {T.susd(netto)}"
        righe.append(r)
    conto, esp = foto.get("conto"), foto.get("esposizione")
    if conto:
        righe.append(f"Conto del wallet: {_usd(conto)}" + (f" · esposizione {T.num(esp / conto, 2)}x" if esp else ""))
    rc = riga_copia(copia, eventi, ora_ms)
    if rc:
        righe.append(rc)
    t = datetime.fromtimestamp((foto.get("doc_ms") or ora_ms) / 1000, tz=timezone.utc)
    det = [f"Fotografia delle {t:%H:%M} UTC del {t:%d/%m}, API pubblica di Hyperliquid; confronto con il giro precedente.",
           "Avviso su posizioni nuove, chiuse o girate sopra il 25% del conto o 1 M$, e su BTC/ETH che cambiano lato.",
           "Solo osservazione: mai un segnale per W3.2, mai un ordine reale."]
    return T.msg(T.head("👛", None, titolo), *righe, T.details(*det), T.foot("seguiti", "CopyTrading"))


# ------------------------------------------------------------------ giro

def esegui(data_dir: Path = DIR, ora_ms: int | None = None, invia=None, env=None, log=print) -> dict | None:
    """Confronta, decide, invia (al massimo un messaggio per wallet) e salva la fotografia. `invia(testo,
    disable_notification=...)` -> valore vero se consegnato (telegram.send). Mai eccezioni: None se il giro non si è chiuso."""
    try:
        ora_ms = ora_ms or _ora_ms()
        data_dir = Path(data_dir)
        on = acceso(env)
        st = leggi_json(data_dir / FILE, None)
        if not isinstance(st, dict) or not isinstance(st.get("wallet"), dict):
            st = {"versione": VERSIONE, "wallet": {}, "registro": []}
        st.setdefault("registro", [])
        elenco = leggi_json(data_dir / "elenco.json", []) or []
        copie = (leggi_json(data_dir / FILE_COPIA, {}) or {}).get("copie") or {}
        veloci = set(indirizzi_veloci(env, log))
        for v in elenco:
            try:
                a = str((v or {}).get("indirizzo", "")).lower()
                if not a:
                    continue
                _uno(st, a, v, data_dir, ora_ms, on and a not in veloci and seguito(v), invia, copie.get(a), log,
                     veloce=a in veloci)
            except Exception as e:  # noqa: BLE001
                log(f"[seguiti_avvisi] {str(v)[:20]}: errore {type(e).__name__}: {e}")
        del st["registro"][:-MAX_REGISTRO]
        st.update(versione=VERSIONE, aggiornato_il=_iso(ora_ms), acceso=on)
        scrivi_atomico(data_dir / FILE, (json.dumps(st, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        return st
    except Exception as e:  # noqa: BLE001
        log(f"[seguiti_avvisi] giro non completato: {type(e).__name__}: {e}")
        return None


def _uno(st: dict, a: str, voce: dict, data_dir: Path, ora_ms: int, on: bool, invia, copia, log, veloce: bool = False) -> None:
    nome = voce.get("nome") or a[:10]
    doc = leggi_json(data_dir / f"{a}.json", None)
    if not isinstance(doc, dict):
        log(f"[seguiti_avvisi] {nome}: documento mancante")
        return
    doc_ms = doc.get("aggiornato_ms")
    if not doc_ms or (ora_ms - int(doc_ms)) / ORA_MS > DOC_MAX_ORE:
        log(f"[seguiti_avvisi] {nome}: documento vecchio o senza data, saltato")
        return
    foto = fotografia(doc)
    foto["il"] = _iso(ora_ms)
    prec = st["wallet"].get(a)
    if not prec:
        st["wallet"][a] = {"nome": nome, **foto}
        log(f"[seguiti_avvisi] {nome}: prima fotografia, nessun invio")
        return
    if int(doc_ms) <= int(prec.get("doc_ms") or 0):
        log(f"[seguiti_avvisi] {nome}: stesso documento del giro precedente")
        return
    eventi = confronta(prec, foto)
    if not eventi:
        st["wallet"][a] = {"nome": nome, **foto}
        return
    attesa = prec.get("in_attesa_dal_ms")
    if attesa and (ora_ms - attesa) / ORA_MS > SCADENZA_ORE:
        log(f"[seguiti_avvisi] {nome}: avviso non consegnato da oltre {SCADENZA_ORE:.0f} ore, lasciato cadere")
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "scaduto", "eventi": eventi})
        st["wallet"][a] = {"nome": nome, **foto}
        return
    if veloce:   # wallet della modalità veloce: avvisa lei, qui solo la fotografia (niente doppioni)
        log(f"[seguiti_avvisi] {nome}: {len(eventi)} movimenti, già avvisati dalla modalità veloce")
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "modalità veloce", "eventi": eventi})
        st["wallet"][a] = {"nome": nome, **foto}
        return
    if not on:
        log(f"[seguiti_avvisi] {nome}: {len(eventi)} movimenti, avvisi spenti (RADAR_SEGUITI_AVVISI=0 o \"seguito\": false)")
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "spento", "eventi": eventi})
        st["wallet"][a] = {"nome": nome, **foto}
        return
    testo = messaggio(nome, eventi, foto, doc, _ms(prec.get("il")), copia, ora_ms)
    ok = False
    if invia is not None:
        try:
            ok = bool(invia(testo, disable_notification=notte(ora_ms)))
        except Exception as e:  # noqa: BLE001
            log(f"[seguiti_avvisi] {nome}: invio non riuscito ({type(e).__name__})")
            ok = False
    else:
        log("[seguiti_avvisi] senza Telegram:\n" + testo)
    if ok:
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "inviato", "eventi": eventi})
        st["wallet"][a] = {"nome": nome, **foto}
        log(f"[seguiti_avvisi] {nome}: avviso inviato ({len(eventi)} movimenti)")
    else:
        prec["in_attesa_dal_ms"] = attesa or ora_ms   # riferimento (posizioni e doc_ms) invariato: il giro dopo riprova
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "non inviato", "eventi": eventi})
        log(f"[seguiti_avvisi] {nome}: avviso non inviato, riprovo al prossimo giro")


# ------------------------------------------------------------------ modalità veloce (semi-reale, ciclo di liqsnap.yml)
# `python -m radar.seguiti_avvisi veloce`: un passaggio ogni ~90 s dentro le attese di liqsnap.yml. Legge l'API pubblica di
# Hyperliquid (nessuna chiave): clearinghouseState (peso 2) sul dex principale e sui dex HIP-3 dove il wallet ha posizioni o
# ordini, frontendOpenOrders (peso 20) sugli stessi dex; ogni GIRO_COMPLETO_MIN minuti tutti i dex di perpDexs (elenco
# tenuto nello stato e rinnovato ogni 6 ore), per scoprire posizioni nuove su dex mai usati. Nessuna esecuzione (fill).
# Peso tipico di un passaggio: ~25–65 su 1.200 al minuto per IP.

WALLET_VELOCI_DEFAULT = ("0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352",)   # «Wallet 3»
FILE_VELOCI = "avvisi_veloci.json"
HL_INFO = "https://api.hyperliquid.xyz/info"
SOGLIA_POS_USD = 20_000.0       # posizione nuova, chiusa o girata
SOGLIA_VAR_PCT = 0.10           # aggiunta o riduzione: ≥ 10% della posizione ...
SOGLIA_VAR_USD = 50_000.0       # ... e ≥ 50.000 $
SOGLIA_ORDINI_USD = 250_000.0   # ordini nuovi o tolti sulla stessa moneta e lato
INTERVALLO_MIN_S = 180          # al massimo un messaggio ogni 3 minuti per wallet
FINESTRA_ORE = 4.0              # senza movimenti da avvisare il riferimento si rinnova dopo 4 ore (accumulo lento)
SCADENZA_VELOCE_MIN = 30        # invio non riuscito per 30 minuti: avviso lasciato cadere (solo log)
GIRO_COMPLETO_MIN = 15
DEX_ORE = 6
TIMEOUT_HTTP = 8
PAGINA = "https://andreagalanti91.github.io/radar/#seguiti"
_SPENTI = ("0", "no", "nessuno", "off", "false")


def indirizzi_veloci(env=None, log=print) -> list[str]:
    """RADAR_AVVISI_VELOCI: indirizzi separati da virgola o spazio; vuoto = Wallet 3; "0"/"nessuno" = nessuno."""
    import re
    env = os.environ if env is None else env
    v = str(env.get("RADAR_AVVISI_VELOCI") or "").strip().lower()
    if v in _SPENTI:
        return []
    out = []
    for x in re.split(r"[,\s;]+", v):
        if re.fullmatch(r"0x[0-9a-f]{40}", x):
            out.append(x) if x not in out else None
        elif x:
            log(f"[seguiti_avvisi] RADAR_AVVISI_VELOCI: «{x}» non è un indirizzo, ignorato")
    return out or list(WALLET_VELOCI_DEFAULT)


def post_http(body: dict):
    """POST pubblico a /info: timeout corto, una sola attesa breve su 429, poi errore (il passaggio dopo riprova)."""
    import time
    import requests
    for k in range(2):
        r = requests.post(HL_INFO, json=body, timeout=TIMEOUT_HTTP)
        if r.status_code == 429 and k == 0:
            time.sleep(3)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("Hyperliquid: 429")


def _dex(moneta: str) -> str:
    return moneta.split(":", 1)[0] if ":" in moneta else ""


def _tipo_ordine(o: dict) -> str:
    t = str(o.get("orderType") or "").lower()
    if "take profit" in t:
        return "take profit"
    if "stop" in t:
        return "stop"
    return "limite"


def leggi_stato_api(post, a: str, dex: list[str]) -> dict:
    """Fotografia dal vivo: posizioni (monete firmate, ingresso, valore, prezzo, non realizzato) e ordini per oid.
    Un errore su un dex qualsiasi fa fallire tutto il passaggio: una posizione non letta sembrerebbe chiusa."""
    pos, ordini, valore = {}, {}, 0.0
    for d in dex:
        arg = {"dex": d} if d else {}
        cs = post({"type": "clearinghouseState", "user": a, **arg}) or {}
        valore += _f((cs.get("marginSummary") or {}).get("accountValue"))
        for ap in cs.get("assetPositions") or []:
            p = ap.get("position") or {}
            q = _f(p.get("szi"))
            if not q:
                continue
            v = abs(_f(p.get("positionValue")))
            pos[p["coin"]] = {"monete": q, "ingresso": _f(p.get("entryPx")) or None, "valore": round(v, 2),
                              "prezzo": (v / abs(q)) if v else None, "non_realizzato": round(_f(p.get("unrealizedPnl")), 2)}
        for o in post({"type": "frontendOpenOrders", "user": a, **arg}) or []:
            trig = bool(o.get("isTrigger"))
            px = _f(o.get("triggerPx")) if trig and _f(o.get("triggerPx")) else _f(o.get("limitPx"))
            ordini[str(o.get("oid"))] = {"moneta": o.get("coin"), "lato": "compra" if o.get("side") == "B" else "vende",
                                         "prezzo": px, "quantita": _f(o.get("sz")), "tipo": _tipo_ordine(o),
                                         "riduce_solo": bool(o.get("reduceOnly"))}
    return {"posizioni": pos, "ordini": ordini, "dex": sorted(set(dex)), "valore_dex_letti": round(valore, 2)}


def _lato(q: float) -> str | None:
    return "long" if q > 0 else "short" if q < 0 else None


def confronta_veloce(rif: dict, ora: dict) -> list[dict]:
    """Movimenti fra il riferimento (fotografia dell'ultimo invio) e adesso, con le soglie della modalità veloce."""
    out = []
    p0, p1 = rif.get("posizioni") or {}, ora.get("posizioni") or {}
    for c in sorted(set(p0) | set(p1)):
        a0, a1 = p0.get(c) or {}, p1.get(c) or {}
        q0, q1 = _f(a0.get("monete")), _f(a1.get("monete"))
        px = _f(a1.get("prezzo")) or _f(a0.get("prezzo"))
        base = {"moneta": c, "prima": q0, "dopo": q1, "prezzo": px or None, "ingresso": a1.get("ingresso"),
                "non_realizzato": a1.get("non_realizzato"), "lato_prima": _lato(q0), "lato": _lato(q1)}
        if _segno(q0) != _segno(q1):
            tipo = "apre" if not q0 else "chiude" if not q1 else "gira"
            usd = (abs(q1) if tipo == "apre" else abs(q0) if tipo == "chiude" else max(abs(q0), abs(q1))) * px
            if usd >= SOGLIA_POS_USD:
                out.append({**base, "tipo": tipo, "usd": round(usd, 2)})
        elif q0:
            dq = q1 - q0
            usd = abs(dq) * px
            if abs(dq) >= SOGLIA_VAR_PCT * abs(q0) and usd >= SOGLIA_VAR_USD:
                out.append({**base, "tipo": "aggiunge" if abs(q1) > abs(q0) else "riduce", "usd": round(usd, 2)})
    o0, o1 = rif.get("ordini") or {}, ora.get("ordini") or {}
    gruppi: dict[tuple, list] = {}
    for oid, o in o1.items():
        if oid not in o0:
            gruppi.setdefault((o["moneta"], o["lato"], "nuovi"), []).append(o)
    for oid, o in o0.items():
        if oid not in o1:
            gruppi.setdefault((o["moneta"], o["lato"], "tolti"), []).append(o)
    for (c, lato, stato), oo in sorted(gruppi.items()):
        tot = sum(_f(o["prezzo"]) * _f(o["quantita"]) for o in oo)
        if tot < SOGLIA_ORDINI_USD:
            continue
        out.append({"moneta": c, "tipo": "ordini", "stato": stato, "lato_ordini": lato, "usd": round(tot, 2), "n": len(oo),
                    "prezzo_min": min(_f(o["prezzo"]) for o in oo), "prezzo_max": max(_f(o["prezzo"]) for o in oo),
                    "tipi": sorted({o["tipo"] for o in oo}), "quantita": sum(_f(o["quantita"]) for o in oo),
                    "riduce_solo": all(o.get("riduce_solo") for o in oo),
                    "posizione": _f((p1.get(c) or {}).get("monete")),
                    "prezzo": _f((p1.get(c) or {}).get("prezzo")) or None})
    return out


def _qta(x: float) -> str:
    from . import telegram as T
    x = abs(x)
    if x >= 10:
        return f"{x:,.0f}".replace(",", ".")
    if x >= 1:
        return T.num(x, 2)
    return f"{x:.4g}".replace(".", ",")


def _prezzo_nudo(x) -> str:
    return _prezzo(x)[1:] if _prezzo(x).startswith("$") else _prezzo(x)


def effetto_ordini(ev: dict) -> str:
    """«se eseguiti chiude lo short e va long ~74 BTC» e simili, dalla posizione attuale e dagli ordini nuovi."""
    q, s = ev["posizione"], 1 if ev["lato_ordini"] == "compra" else -1
    sz = ev["quantita"]
    sim = _base(ev["moneta"])
    if ev["riduce_solo"]:
        if not q or _segno(q) == s:
            return "solo riduzione, nessuna posizione da ridurre"
        dopo = _segno(q) * max(0.0, abs(q) - sz)
    else:
        dopo = q + s * sz
    if not q:
        return f"se eseguiti apre un {_lato(dopo)} di ~{_qta(dopo)} {sim}"
    if _segno(q) == s:
        return f"se eseguiti porta il {_lato(q)} a ~{_qta(dopo)} {sim}"
    if abs(dopo) <= 0.01 * abs(q):
        return f"se eseguiti chiude lo {_lato(q)}" if _lato(q) == "short" else f"se eseguiti chiude il {_lato(q)}"
    art = "lo" if _lato(q) == "short" else "il"
    if _segno(dopo) == _segno(q):
        return f"se eseguiti riduce {art} {_lato(q)} a ~{_qta(dopo)} {sim}"
    return f"se eseguiti chiude {art} {_lato(q)} e va {_lato(dopo)} ~{_qta(dopo)} {sim}"


def riga_veloce(ev: dict) -> str:
    from . import telegram as T
    nm = T.esc(nome_moneta(ev["moneta"]))
    sim = T.esc(_base(ev["moneta"]))
    coda = []
    if ev.get("prezzo"):
        coda.append(f"prezzo {_prezzo(ev['prezzo'])}")
    if ev.get("non_realizzato") is not None and ev["tipo"] not in ("chiude", "ordini"):
        coda.append(f"non realizzato {T.usd_c(_f(ev['non_realizzato']), sign=True)}")
    t = ev["tipo"]
    if t == "ordini":
        cosa = ("acquisti" if ev["lato_ordini"] == "compra" else "vendite") + " " + (ev["tipi"][0] if len(ev["tipi"]) == 1
                                                                                  else "(" + " e ".join(ev["tipi"]) + ")")
        fascia = (_prezzo_nudo(ev["prezzo_min"]) if ev["prezzo_min"] == ev["prezzo_max"]
                  else f"{_prezzo_nudo(ev['prezzo_min'])}–{_prezzo_nudo(ev['prezzo_max'])}")
        r = f"{nm}: {'nuovi' if ev['stato'] == 'nuovi' else 'tolti (cancellati o eseguiti)'} {cosa} {fascia} per <b>{_usd(ev['usd'])}</b>"
        r += f" ({ev['n']} ordin{'e' if ev['n'] == 1 else 'i'})"
        if ev["stato"] == "nuovi":
            r += f": {effetto_ordini(ev)}"
        return r + (f" · {coda[0]}" if coda else "")
    if t in ("apre", "chiude"):
        lato = (ev["lato"] if t == "apre" else ev["lato_prima"]).upper()
        q = ev["dopo"] if t == "apre" else ev["prima"]
        r = f"{nm}: {t} {lato} <b>{_usd(ev['usd'])}</b> ({_qta(q)} {sim})"
        if t == "apre" and ev.get("ingresso"):
            r += f" a {_prezzo(ev['ingresso'])}"
    elif t == "gira":
        r = (f"{nm}: gira da {ev['lato_prima'].upper()} a {ev['lato'].upper()} <b>{_usd(abs(ev['dopo']) * _f(ev['prezzo']))}</b> "
             f"({_qta(ev['dopo'])} {sim})" + (f" a {_prezzo(ev['ingresso'])}" if ev.get("ingresso") else ""))
    else:
        segno = "+" if t == "aggiunge" else "−"
        art = ("allo" if ev["lato"] == "short" else "al") if t == "aggiunge" else ("lo" if ev["lato"] == "short" else "il")
        px = _f(ev["prezzo"])
        r = (f"{nm}: {t} {art} {ev['lato'].upper()} <b>{segno}{_usd(ev['usd'])}</b>: {_qta(ev['prima'])} → {_qta(ev['dopo'])} {sim} "
             f"({_usd(abs(ev['prima']) * px)} → {_usd(abs(ev['dopo']) * px)})"
             + (f", prezzo medio {_prezzo(ev['ingresso'])}" if ev.get("ingresso") else ""))
    return r + (" · " + " · ".join(coda) if coda else "")


def _titolo_veloce(eventi: list[dict]) -> str:
    if len(eventi) > 1:
        return f"{len(eventi)} movimenti"
    ev = eventi[0]
    nm = nome_moneta(ev["moneta"])
    t = ev["tipo"]
    if t == "ordini":
        return (f"{'nuovi' if ev['stato'] == 'nuovi' else 'tolti'} ordini di "
                f"{'acquisto' if ev['lato_ordini'] == 'compra' else 'vendita'} {nm}")
    if t == "gira":
        return f"gira {nm} da {ev['lato_prima'].upper()} a {ev['lato'].upper()}"
    if t in ("apre", "chiude"):
        return f"{t} {(ev['lato'] if t == 'apre' else ev['lato_prima']).upper()} {nm}"
    return f"{'aumenta' if t == 'aggiunge' else 'riduce'} {ev['lato'].upper()} {nm}"


def messaggio_veloce(nome: str, eventi: list[dict], ora_ms: int, copiato: bool = False) -> str:
    from . import telegram as T
    t = datetime.fromtimestamp(ora_ms / 1000, tz=timezone.utc)
    righe = [T.head("👛", None, f"{T.esc(nome)} · {T.esc(_titolo_veloce(eventi))}"),
             f"{t:%d/%m %H:%M} UTC · {t.astimezone(ROMA):%H:%M} in Italia"]
    righe += [riga_veloce(ev) for ev in eventi]
    if copiato and any(ev["tipo"] != "ordini" for ev in eventi):
        righe.append("Copia sulla carta: si allinea al prossimo giro orario.")
    righe.append(T.details("API pubblica di Hyperliquid, controllo ogni ~90 s; confronto con l'ultimo avviso. "
                           "Solo osservazione: mai un segnale per W3.2, mai un ordine reale."))
    righe.append(f'<a href="{PAGINA}">Apri la pagina · CopyTrading</a>')
    return T.msg(*righe)


def percorso_veloci(data_dir: Path, env=None) -> Path:
    env = os.environ if env is None else env
    p = str(env.get("RADAR_AVVISI_VELOCI_STATO") or "").strip()
    return Path(p) if p else Path(data_dir) / FILE_VELOCI


def esegui_veloce(data_dir: Path = DIR, ora_ms: int | None = None, post=None, invia=None, env=None, log=print) -> dict | None:
    """Un passaggio della modalità veloce. `post(body)` -> JSON dell'API (predefinito post_http); `invia(testo,
    disable_notification=...)` -> vero se consegnato. Errori dell'API: solo log, stato invariato, nessun messaggio."""
    try:
        ora_ms = ora_ms or _ora_ms()
        env = os.environ if env is None else env
        post = post or post_http
        p = percorso_veloci(data_dir, env)
        st = leggi_json(p, None)
        if not isinstance(st, dict) or not isinstance(st.get("wallet"), dict):
            st = {"versione": VERSIONE, "wallet": {}, "registro": []}
        st.setdefault("registro", [])
        wallet = indirizzi_veloci(env, log)
        if not wallet:
            return st
        on = acceso(env)
        voci = [v for v in (leggi_json(Path(data_dir) / "elenco.json", []) or []) if isinstance(v, dict)]
        nomi = {str(v.get("indirizzo", "")).lower(): v.get("nome") for v in voci}
        spenti = {str(v.get("indirizzo", "")).lower() for v in voci if not seguito(v)}
        wallet = [a for a in wallet if a not in spenti]
        copiati = set()
        try:
            from .copia_carta import parametri
            copiati = set(parametri(env, lambda *_: None)[0])
        except Exception:  # noqa: BLE001
            pass
        # elenco dei dex (perpDexs), tenuto nello stato e rinnovato ogni DEX_ORE ore
        tutti = st.get("dex") or []
        if not tutti or ora_ms - int(st.get("dex_ms") or 0) > DEX_ORE * ORA_MS:
            try:
                tutti = [""] + [d["name"] for d in (post({"type": "perpDexs"}) or []) if isinstance(d, dict) and d.get("name")]
                st.update(dex=tutti, dex_ms=ora_ms)
            except Exception as e:  # noqa: BLE001
                log(f"[seguiti_avvisi veloce] perpDexs non riuscito ({type(e).__name__}): uso l'elenco noto")
                tutti = tutti or [""]
        for a in wallet:
            try:
                _veloce_uno(st, a, nomi.get(a) or a[:10], tutti, ora_ms, post, invia, on, a in copiati, log)
            except Exception as e:  # noqa: BLE001
                log(f"[seguiti_avvisi veloce] {a[:10]}: errore {type(e).__name__}: {e}")
        del st["registro"][:-MAX_REGISTRO]
        st.update(versione=VERSIONE, aggiornato_il=_iso(ora_ms), acceso=on)
        scrivi_atomico(p, (json.dumps(st, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        return st
    except Exception as e:  # noqa: BLE001
        log(f"[seguiti_avvisi veloce] passaggio non completato: {type(e).__name__}: {e}")
        return None


def _veloce_uno(st: dict, a: str, nome: str, tutti: list[str], ora_ms: int, post, invia, on: bool, copiato: bool, log) -> None:
    w = st["wallet"].setdefault(a, {})
    w["nome"] = nome
    rif = w.get("riferimento")
    completo = not rif or ora_ms - int(w.get("ultimo_completo_ms") or 0) > GIRO_COMPLETO_MIN * 60_000
    if completo:
        dex = list(tutti)
    else:
        noti = {_dex(c) for c in (rif.get("posizioni") or {})} | {_dex(o["moneta"]) for o in (rif.get("ordini") or {}).values()}
        dex = sorted({""} | noti | set(w.get("dex_attivi") or []))
    try:
        ora = leggi_stato_api(post, a, dex)
    except Exception as e:  # noqa: BLE001
        w["ultimo_errore"] = {"il": _iso(ora_ms), "errore": type(e).__name__}
        log(f"[seguiti_avvisi veloce] {nome}: API non riuscita ({type(e).__name__}), nessun messaggio; riprovo al passaggio dopo")
        return
    ora["il"] = _iso(ora_ms)
    w["ultimo_passaggio_ms"] = ora_ms
    w["dex_attivi"] = sorted({_dex(c) for c in ora["posizioni"]} | {_dex(o["moneta"]) for o in ora["ordini"].values()} - {""})
    if completo:
        w["ultimo_completo_ms"] = ora_ms
    if not rif:
        w["riferimento"], w["riferimento_ms"] = ora, ora_ms
        log(f"[seguiti_avvisi veloce] {nome}: prima fotografia ({len(ora['posizioni'])} posizioni, {len(ora['ordini'])} ordini), "
            "nessun invio")
        return
    eventi = confronta_veloce(rif, ora)
    if not eventi:
        if ora_ms - int(w.get("riferimento_ms") or 0) > FINESTRA_ORE * ORA_MS:
            w["riferimento"], w["riferimento_ms"] = ora, ora_ms
        w.pop("in_attesa_dal_ms", None)
        return
    if ora_ms - int(w.get("ultimo_invio_ms") or 0) < INTERVALLO_MIN_S * 1000:
        log(f"[seguiti_avvisi veloce] {nome}: {len(eventi)} movimenti in coda (un messaggio ogni {INTERVALLO_MIN_S // 60} minuti)")
        return
    if not on:
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "spento", "eventi": eventi})
        w["riferimento"], w["riferimento_ms"] = ora, ora_ms
        log(f"[seguiti_avvisi veloce] {nome}: {len(eventi)} movimenti, avvisi spenti (RADAR_SEGUITI_AVVISI=0)")
        return
    attesa = w.get("in_attesa_dal_ms")
    if attesa and ora_ms - attesa > SCADENZA_VELOCE_MIN * 60_000:
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "scaduto", "eventi": eventi})
        w["riferimento"], w["riferimento_ms"] = ora, ora_ms
        w.pop("in_attesa_dal_ms", None)
        log(f"[seguiti_avvisi veloce] {nome}: avviso non consegnato da oltre {SCADENZA_VELOCE_MIN} minuti, lasciato cadere")
        return
    testo = messaggio_veloce(nome, eventi, ora_ms, copiato)
    ok = False
    if invia is not None:
        try:
            ok = bool(invia(testo, disable_notification=notte(ora_ms)))
        except Exception as e:  # noqa: BLE001
            log(f"[seguiti_avvisi veloce] {nome}: invio non riuscito ({type(e).__name__})")
    else:
        log("[seguiti_avvisi veloce] senza Telegram:\n" + testo)
    if ok:
        st["registro"].append({"il": _iso(ora_ms), "wallet": a, "esito": "inviato", "eventi": eventi})
        w.update(riferimento=ora, riferimento_ms=ora_ms, ultimo_invio_ms=ora_ms, ultimo_invio_il=_iso(ora_ms))
        w.pop("in_attesa_dal_ms", None)
        log(f"[seguiti_avvisi veloce] {nome}: avviso inviato ({len(eventi)} movimenti)")
    else:
        w["in_attesa_dal_ms"] = attesa or ora_ms
        log(f"[seguiti_avvisi veloce] {nome}: avviso non inviato, riprovo al passaggio dopo")


def _ms(iso: str | None) -> int | None:
    try:
        return int(datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)
    except (TypeError, ValueError):
        return None


def main(argv: list[str] | None = None) -> int:
    try:
        argv = sys.argv[1:] if argv is None else argv
        dati = Path(argv[argv.index("--dati") + 1]) if "--dati" in argv else DIR
        invia = None
        if "--senza-telegram" not in argv:
            from . import telegram as T
            invia = T.send
        if "veloce" in argv:
            esegui_veloce(dati, invia=invia)
        else:
            esegui(dati, invia=invia)
    except Exception as e:  # noqa: BLE001
        print(f"[seguiti_avvisi] errore: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
