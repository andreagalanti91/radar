"""Wallet seguiti: validità giornaliera e proposte di sostituzione (research/wallet_seguiti/CRITERI.md, Parte 4).

Legge i file scritti da radar/seguiti.py (data/seguiti/<indirizzo>.json e <indirizzo>_fills.csv.gz), misura ogni wallet
(rendimento e calo time-weighted, variazione del conto scomposta in risultato e flussi, inattività, stile, liquidazioni),
assegna lo stato con isteresi e scrive data/seguiti/validita.json. Nessuna sostituzione automatica: se un wallet è «non
più valido» si propongono fino a 3 candidati, decide l'utente.

Rete: solo API pubblica di Hyperliquid, con la classe Api di radar/scout.py (budget di peso e attesa sui 429). Le misure
usano i file di seguiti.py; si legge `portfolio` (una chiamata) solo per un wallet il cui file ha più di 36 ore.
Le funzioni di misura, stato, proposta e messaggio sono pure (tests/test_seguiti_check.py, dati sintetici).

Uso: python3 -m radar.seguiti_check [--senza-telegram] [--dati cartella]
"""
from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import seguiti as SG
from .scout import DAY, index_of, max_dd

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "seguiti"
FILE = "validita.json"
VERSIONE = 1
ROMA = ZoneInfo("Europe/Rome")

# ------------------------------------------------------------------ soglie (CRITERI.md, Parte 4, fissate il 09/12/2026)
STALE_ORE = 36               # 4.1: file più vecchio = una lettura di `portfolio`; se manca ancora, giorno senza dati
CONTO_MIN = 250_000.0        # filtro 1 della Parte 2
R30_OSS, R90_OSS = -0.05, 0.0
R30_INV, R90_INV = -0.15, -0.10
DD_INV_X, DD_INV_MIN = 1.5, 0.25
DD_GRAVE_X, DD_GRAVE_MIN = 2.0, 0.40
PRELIEVO_OSS = 0.50          # prelievi netti a 7 giorni rispetto al conto di 7 giorni prima
INATT_OSS, INATT_INV = 30, 60
POS_MIN = 0.01               # posizione aperta = esposizione ≥ 1% del conto
LEVA_X, LEVA_PIU, LEVA_MAX = 3.0, 1.0, 3.0
APERT_X, APERT_PIU, APERT_MAX = 3.0, 5.0, 30.0
DUR_MIN_G, DUR_FRAZ, DUR_MIN_OPS = 2.0, 0.25, 3
BTCETH_SCARTO, BTCETH_PREF, BTCETH_BASSA = 0.40, 0.30, 0.15
LIQ_GRAVE = 0.10
GIORNI_ISTERESI = 3
GIORNI_LEVA = 7              # mediana della leva sugli ultimi 7 controlli
STORIA_MAX = 60              # giorni tenuti nella storia di ogni wallet
PROPOSTA_GIORNI = 7
COOLDOWN_GIORNI = 30
N_PROPOSTE = 3
NOTTE = (23, 7)              # 23:00–07:00 Europe/Rome: nessun invio

VALIDO, OSSERVARE, NON_VALIDO = "valido", "da osservare", "non più valido"
LIVELLI = ("valido", "osservare", "invalida", "grave")
_RANGO = {k: i for i, k in enumerate(LIVELLI)}

# 4.2 · profilo di scelta (ricerca del 04/12/2026, simili/profili.csv). Un wallet nuovo porta `profilo_scelta` in elenco.json.
PROFILI_SCELTA = {
    "0x2fcb6898d5a0623de19c3691904927685014c4d8": {"calo": 0.152, "aperture_mese": 2.33, "durata_g": 98.4, "leva": 0.037,
                                                   "btc_eth": 0.352, "nota": "calo degli ultimi 365 giorni"},
    "0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f": {"calo": 0.2446, "aperture_mese": 5.67, "durata_g": 3.89, "leva": 0.157,
                                                   "btc_eth": 0.0},
    "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352": {"calo": 0.2489, "aperture_mese": 6.0, "durata_g": 11.1, "leva": 1.538,
                                                   "btc_eth": 0.674},
}


# ------------------------------------------------------------------ utilità
def giorno_roma(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, ROMA).strftime("%Y-%m-%d")


def ora_roma(ms: int) -> int:
    return datetime.fromtimestamp(ms / 1000, ROMA).hour


def ms_giorno(g: str) -> int:
    """Fine del giorno UTC `g` (i punti della serie sono l'ultimo valore del giorno)."""
    return int(datetime.strptime(g, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000) + DAY - 1


def _ms_iso(s: str | None) -> int | None:
    if not s:
        return None
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def _pct(x: float | None, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:+.{d}f}%".replace(".", ",").replace("-", "−")


def _pct0(x: float | None, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%".replace(".", ",")


def _num(x: float | None, d: int = 1) -> str:
    return "—" if x is None else f"{x:.{d}f}".replace(".", ",")


def _usd(x: float | None) -> str:
    if x is None:
        return "—"
    s = "−" if x < 0 else ""
    a = abs(x)
    if a >= 1e6:
        return f"{s}${a / 1e6:.2f}M".replace(".", ",")
    return f"{s}${a:,.0f}".replace(",", ".")


# ------------------------------------------------------------------ misure (pure)
def punti(serie_conto: list[list]) -> list[tuple[int, float, float]]:
    """serie.conto [giorno, valore_totale, risultato_totale, ...] → [(ms, valore, risultato)] senza buchi."""
    out = []
    for r in serie_conto or []:
        if len(r) >= 3 and r[1] is not None and r[2] is not None:
            out.append((ms_giorno(r[0]), float(r[1]), float(r[2])))
    out.sort()
    return out


def _da(pts: list, t0: int) -> int:
    """Indice dell'ultimo punto ≤ t0 (0 se la serie comincia dopo)."""
    i0 = 0
    for i, p in enumerate(pts):
        if p[0] <= t0:
            i0 = i
    return i0


def twr(pts: list, ora_ms: int, giorni: int) -> dict:
    """M1/M2: rendimento e calo massimo time-weighted (Modified Dietz concatenato) sugli ultimi `giorni`."""
    seg = pts[_da(pts, ora_ms - giorni * DAY):] if pts else []
    if len(seg) < 2:
        return {"rendimento": None, "calo": None, "copertura_g": 0.0, "n_punti": len(seg)}
    idx = index_of(seg)
    return {"rendimento": idx[-1] - 1, "calo": max_dd(idx), "copertura_g": round((seg[-1][0] - seg[0][0]) / DAY, 1),
            "n_punti": len(seg)}


def scomponi(pts: list, voci: list[dict] | None, ora_ms: int, giorni: int = 7) -> dict | None:
    """M3: Δvalore del conto = risultato + flussi esterni. Flussi dal registro (`flussi.voci`, classe «esterno») se c'è,
    altrimenti Δvalore − Δrisultato."""
    if len(pts) < 2:
        return None
    a, b = pts[_da(pts, ora_ms - giorni * DAY)], pts[-1]
    dv, dr = b[1] - a[1], b[2] - a[2]
    if voci is not None:
        g0, g1 = datetime.fromtimestamp(a[0] / 1000, timezone.utc).strftime("%Y-%m-%d"), \
            datetime.fromtimestamp(b[0] / 1000, timezone.utc).strftime("%Y-%m-%d")
        fl = sum(float(v.get("usd") or 0) for v in voci if v.get("classe") == "esterno" and g0 < str(v.get("giorno", "")) <= g1)
        fonte = "registro"
    else:
        fl, fonte = dv - dr, "differenza"
    return {"dal": datetime.fromtimestamp(a[0] / 1000, timezone.utc).strftime("%Y-%m-%d"), "valore_inizio": round(a[1], 2),
            "valore_fine": round(b[1], 2), "variazione": round(dv, 2), "risultato": round(dr, 2), "flussi": round(fl, 2),
            "prelievi_netti": round(max(0.0, -fl), 2), "altro": round(dv - dr - fl, 2), "fonte_flussi": fonte}


def _perp(fills: list[dict]) -> list[dict]:
    return [f for f in fills if SG.mercato(str(f.get("coin", ""))) == "perp"]


def ultima_esecuzione(fills: list[dict], realizzato: list[list] | None = None) -> int | None:
    """M4: ms dell'ultima esecuzione perp (dalle esecuzioni; in mancanza dalla serie giornaliera `realizzato`)."""
    ts = [int(f["time"]) for f in _perp(fills)]
    if ts:
        return max(ts)
    giorni = [r[0] for r in realizzato or [] if len(r) >= 5 and (r[4] or 0) > 0]
    return ms_giorno(max(giorni)) if giorni else None


def quota_btc_eth(fills: list[dict], ora_ms: int, giorni: int = 90) -> float | None:
    vol = tot = 0.0
    for f in _perp(fills):
        if int(f["time"]) < ora_ms - giorni * DAY:
            continue
        v = abs(float(f["px"]) * float(f["sz"]))
        tot += v
        if f["coin"] in ("BTC", "ETH"):
            vol += v
    return vol / tot if tot > 0 else None


def liquidato(fills: list[dict], ora_ms: int, giorni: int = 7) -> float:
    """M6: valore delle esecuzioni in cui è stato liquidato questo wallet (liq = 1)."""
    return sum(abs(float(f["px"]) * float(f["sz"])) for f in _perp(fills)
               if int(f.get("liq") or 0) == 1 and int(f["time"]) >= ora_ms - giorni * DAY)


def ritmo(ops: dict, ora_ms: int, copertura_dal_ms: int | None, giorni: int = 90) -> dict:
    """M5: aperture al mese (aperture visibili, non polvere) e durata mediana delle chiuse negli ultimi `giorni`.
    Se le esecuzioni coprono meno di `giorni`, le aperture si riportano a 30 giorni sul tratto coperto."""
    t0 = ora_ms - giorni * DAY
    tutte = list((ops or {}).get("chiuse") or []) + list((ops or {}).get("aperte") or [])
    vere = [o for o in tutte if not o.get("polvere")]
    aperture = [o for o in vere if o.get("inizio_visibile") and (_ms_iso(o.get("aperta_il")) or 0) >= t0]
    coperti = giorni if copertura_dal_ms is None else max(0.0, min(giorni, (ora_ms - max(copertura_dal_ms, t0)) / DAY))
    chiuse = [o for o in vere if o.get("stato") == "chiusa" and (_ms_iso(o.get("chiusa_il")) or 0) >= t0
              and o.get("durata_ore") is not None]
    dur = statistics.median(o["durata_ore"] / 24 for o in chiuse) if chiuse else None
    return {"aperture_mese": round(len(aperture) / coperti * 30, 2) if coperti >= 7 else None, "n_aperture": len(aperture),
            "giorni_coperti": round(coperti, 1), "durata_mediana_g": None if dur is None else round(dur, 2), "n_chiuse": len(chiuse)}


def misura(doc: dict, fills: list[dict], ora_ms: int, leve_prec: list[float] | None = None) -> dict:
    """Tutte le misure di un wallet per oggi (4.1). `leve_prec` = leve dei controlli precedenti (per la mediana)."""
    conto = doc.get("conto") or {}
    pts = punti((doc.get("serie") or {}).get("conto"))
    valore = conto.get("valore_totale")
    if valore is None and pts:
        valore = pts[-1][1]
    esposizione = float(conto.get("esposizione") or 0)
    leva = conto.get("leva_effettiva")
    if leva is None and valore:
        leva = esposizione / valore
    leve = [x for x in (leve_prec or [])[-(GIORNI_LEVA - 1):] + ([leva] if leva is not None else []) if x is not None]
    ult = ultima_esecuzione(fills, (doc.get("serie") or {}).get("realizzato"))
    voci = (doc.get("flussi") or {}).get("voci")
    return {
        "valore_conto": valore, "esposizione": esposizione, "leva": leva,
        "leva_mediana_7": round(statistics.median(leve), 3) if leve else None,
        "twr_30": twr(pts, ora_ms, 30), "twr_90": twr(pts, ora_ms, 90),
        "variazione_7g": scomponi(pts, voci, ora_ms),
        "giorni_senza_esecuzioni": None if ult is None else round((ora_ms - ult) / DAY, 1),
        "posizione_aperta": bool(valore) and esposizione >= POS_MIN * valore,
        "ritmo": ritmo(doc.get("operazioni") or {}, ora_ms, _ms_iso(doc.get("copertura_dal"))),
        "quota_btc_eth": quota_btc_eth(fills, ora_ms),
        "liquidato_7g": round(liquidato(fills, ora_ms), 2),
    }


# ------------------------------------------------------------------ condizioni (4.3, pure)
def _c(codice: str, livello: str, motivo: str) -> dict:
    return {"codice": codice, "livello": livello, "motivo": motivo}


def stile_fuori(m: dict, p: dict) -> list[str]:
    """Dimensioni di stile fuori dal profilo di scelta (M5); una dimensione senza dati non conta."""
    out = []
    lv, pl = m.get("leva_mediana_7"), p.get("leva")
    if lv is not None and pl is not None and (lv > max(LEVA_X * pl, pl + LEVA_PIU) or lv > LEVA_MAX):
        out.append(f"leva {_num(lv, 2)} (profilo {_num(pl, 2)})")
    r = m.get("ritmo") or {}
    am, pa = r.get("aperture_mese"), p.get("aperture_mese")
    if am is not None and pa is not None and (am > max(APERT_X * pa, pa + APERT_PIU) or am > APERT_MAX):
        out.append(f"{_num(am)} aperture al mese (profilo {_num(pa)})")
    dm, pd_ = r.get("durata_mediana_g"), p.get("durata_g")
    if dm is not None and (r.get("n_chiuse") or 0) >= DUR_MIN_OPS and dm < max(DUR_MIN_G, (pd_ or 0) * DUR_FRAZ):
        out.append(f"durata mediana {_num(dm)} g (profilo {_num(pd_)} g)")
    q, pq = m.get("quota_btc_eth"), p.get("btc_eth")
    if q is not None and pq is not None and (abs(q - pq) >= BTCETH_SCARTO or (pq >= BTCETH_PREF and q < BTCETH_BASSA)):
        out.append(f"quota BTC/ETH {_pct0(q, 0)} (profilo {_pct0(pq, 0)})")
    return out


def condizioni(m: dict, p: dict) -> list[dict]:
    """Condizioni del giorno con livello osservare / invalida / grave (tabella 4.3)."""
    out: list[dict] = []
    r30, r90 = (m.get("twr_30") or {}).get("rendimento"), (m.get("twr_90") or {}).get("rendimento")
    if (r90 is not None and r90 <= R90_INV) or (r30 is not None and r30 <= R30_INV):
        out.append(_c("rendimento", "invalida", f"rendimento 30 g {_pct(r30)}, 90 g {_pct(r90)}"))
    elif (r30 is not None and r30 < R30_OSS) or (r90 is not None and r90 < R90_OSS):
        out.append(_c("rendimento", "osservare", f"rendimento 30 g {_pct(r30)}, 90 g {_pct(r90)}"))
    dd, rif = (m.get("twr_90") or {}).get("calo"), p.get("calo")
    if dd is not None and rif is not None:
        txt = f"calo 90 g {_pct0(dd)} (riferimento {_pct0(rif)})"
        if dd >= max(DD_GRAVE_X * rif, DD_GRAVE_MIN):
            out.append(_c("calo", "grave", txt))
        elif dd >= max(DD_INV_X * rif, DD_INV_MIN):
            out.append(_c("calo", "invalida", txt))
        elif dd >= rif:
            out.append(_c("calo", "osservare", txt))
    v, var = m.get("valore_conto"), m.get("variazione_7g") or {}
    prel = var.get("prelievi_netti") or 0.0
    if v is not None and v < CONTO_MIN:
        if v + prel >= CONTO_MIN:
            out.append(_c("conto", "grave", f"conto {_usd(v)} sotto {_usd(CONTO_MIN)} dopo prelievi per {_usd(prel)} in 7 g"))
        else:
            out.append(_c("conto", "invalida", f"conto {_usd(v)} sotto {_usd(CONTO_MIN)}"))
    elif var.get("valore_inizio") and prel >= PRELIEVO_OSS * var["valore_inizio"]:
        out.append(_c("prelievo", "osservare", f"prelievi netti {_usd(prel)} in 7 g ({_pct0(prel / var['valore_inizio'], 0)} del conto)"))
    g = m.get("giorni_senza_esecuzioni")
    if g is not None and g >= INATT_INV and not m.get("posizione_aperta"):
        out.append(_c("inattivita", "invalida", f"nessuna esecuzione da {g:.0f} giorni e nessuna posizione aperta"))
    elif g is not None and g >= INATT_OSS:
        out.append(_c("inattivita", "osservare", f"nessuna esecuzione da {g:.0f} giorni"))
    fuori = stile_fuori(m, p)
    if fuori:
        out.append(_c("stile", "invalida" if len(fuori) >= 2 else "osservare", "stile fuori profilo: " + "; ".join(fuori)))
    liq = m.get("liquidato_7g") or 0.0
    if liq > 0 and v:
        out.append(_c("liquidazione", "grave" if liq >= LIQ_GRAVE * v else "osservare",
                      f"liquidazioni per {_usd(liq)} in 7 g ({_pct0(liq / v, 0)} del conto)"))
    out.sort(key=lambda c: -_RANGO[c["livello"]])
    return out


def livello(conds: list[dict]) -> str:
    return max((c["livello"] for c in conds), key=lambda k: _RANGO[k], default="valido")


# ------------------------------------------------------------------ stato con isteresi (4.4, pure)
def decidi(prec: str | None, misurati: list[str]) -> str:
    """Stato pubblicato da quello precedente e dai livelli dei giorni misurati (in ordine, l'ultimo è oggi)."""
    if not misurati:
        return prec or VALIDO
    oggi, ult = misurati[-1], misurati[-GIORNI_ISTERESI:]
    pieni = len(ult) == GIORNI_ISTERESI
    if oggi == "grave" or (pieni and all(x in ("invalida", "grave") for x in ult)):
        return NON_VALIDO
    if prec == NON_VALIDO:
        if pieni and all(x in ("valido", "osservare") for x in ult):
            return VALIDO if all(x == "valido" for x in ult) else OSSERVARE
        return NON_VALIDO
    if oggi in ("osservare", "invalida"):
        return OSSERVARE
    if prec == OSSERVARE and not (pieni and all(x == "valido" for x in ult)):
        return OSSERVARE
    return VALIDO


def aggiorna_wallet(prec: dict | None, giorno: str, m: dict | None, conds: list[dict] | None) -> dict:
    """Voce del wallet in validita.json dopo il controllo di oggi. m=None = dati non aggiornati: stato invariato e
    giorno che non conta per l'isteresi. Più controlli nello stesso giorno: vale l'ultimo."""
    prec = prec or {}
    storia = [s for s in prec.get("storia") or [] if s.get("giorno") != giorno]
    if m is None:
        storia.append({"giorno": giorno, "livello": None})
    else:
        storia.append({"giorno": giorno, "livello": livello(conds or []), "leva": m.get("leva")})
    storia = storia[-STORIA_MAX:]
    # stato di partenza = quello prima di oggi (un secondo giro nello stesso giorno ricalcola, non accumula)
    stesso = prec.get("giorno") == giorno
    base = prec.get("stato_ieri") if stesso else prec.get("stato")
    base_dal = prec.get("dal_ieri") if stesso else prec.get("dal")
    misurati = [s["livello"] for s in storia if s["livello"] is not None]
    stato = decidi(base, misurati) if m is not None else (base or VALIDO)
    dal = base_dal if (stato == base and base_dal) else giorno
    out = {"stato": stato, "dal": dal, "giorno": giorno, "stato_ieri": base, "dal_ieri": base_dal,
           "dati_aggiornati": m is not None, "storia": storia}
    if m is None:
        out.update({k: prec[k] for k in ("livello_oggi", "condizioni", "misure") if k in prec})
        motivo = str(prec.get("motivo") or "stato invariato")
        out["motivo"] = motivo if motivo.startswith("dati non aggiornati") else "dati non aggiornati: " + motivo
    else:
        conds = conds or []
        lv = livello(conds)
        out.update(livello_oggi=lv, condizioni=conds, misure=m,
                   motivo="; ".join(c["motivo"] for c in conds) if conds else "nessuna condizione")
        if stato == NON_VALIDO and lv in ("valido", "osservare"):
            out["motivo"] += f"; per uscire servono {GIORNI_ISTERESI} giorni consecutivi senza condizioni invalida o grave"
        elif stato == OSSERVARE and lv == "valido":
            out["motivo"] = f"nessuna condizione oggi; torna valido dopo {GIORNI_ISTERESI} giorni consecutivi senza condizioni"
    return out


# ------------------------------------------------------------------ proposte (4.5, pure)
def filtri(r: dict) -> dict[str, bool]:
    """I 10 filtri delle Parti 2 e 3 su una riga con le misure di cerca.py (fase 1 + fase 2)."""
    v, pnl = r.get("value") or 0.0, r.get("pnl_all") or 0.0
    p30, perp = r.get("pnl_30d"), r.get("perp_pnl_all")
    return {
        "f1_valore": v >= CONTO_MIN,
        "f2_storia": (r.get("history_days") or 0) >= 180,
        "f3_risultato": pnl > 0 and p30 is not None and p30 >= -0.05 * v,
        "f4_calo": r.get("dd_pct") is not None and r["dd_pct"] <= 0.25,
        "f5_poche_mosse": (r.get("n_ops_active") or 0) > 0 and r.get("openings_month") is not None and r["openings_month"] <= 30
                          and r.get("dur_median_days") is not None and r["dur_median_days"] >= 2,
        "f6_volume": r.get("turnover") is not None and r["turnover"] <= 20,
        "f7_leva": r.get("lev") is not None and r["lev"] <= 3,
        "f8_vault_collegato": not r.get("is_vault") and not r.get("collegato"),
        "f9_perp": perp is not None and perp > 0 and pnl > 0 and perp >= 0.5 * pnl,
        "f10_operazioni": (r.get("n_ops_closed") or 0) >= 5,
    }


def pool(righe: list[dict], seguiti: set[str]) -> list[dict]:
    """Conti da riverificare (4.5): passavano tutti i filtri o ne mancava uno solo fra 3, 5 e 7; non seguiti."""
    out = []
    for r in righe:
        if r.get("address") in seguiti:
            continue
        ko = [k for k, ok in filtri(r).items() if not ok]
        if not ko or (len(ko) == 1 and ko[0] in ("f3_risultato", "f5_poche_mosse", "f7_leva")):
            out.append(r)
    out.sort(key=lambda r: (-(r.get("ratio") or 0), -(r.get("history_days") or 0)))
    return out


def esclusi_cooldown(storico: dict[str, str], oggi: str, giorni: int = COOLDOWN_GIORNI) -> set[str]:
    """Candidati proposti negli ultimi `giorni` (e non scelti: chi è stato scelto è fra i seguiti)."""
    t = datetime.strptime(oggi, "%Y-%m-%d")
    return {a for a, g in storico.items() if (t - datetime.strptime(g, "%Y-%m-%d")).days < giorni}


def confronto(c: dict, m_sost: dict | None) -> dict:
    m = m_sost or {}
    r = m.get("ritmo") or {}
    return {
        "conto": [c.get("value"), m.get("valore_conto")],
        "rendimento_30": [c.get("ret_30d"), (m.get("twr_30") or {}).get("rendimento")],
        "rendimento_90": [c.get("ret_90d"), (m.get("twr_90") or {}).get("rendimento")],
        "calo": [c.get("dd_pct"), (m.get("twr_90") or {}).get("calo")],
        "aperture_mese": [c.get("openings_month"), r.get("aperture_mese")],
        "durata_mediana_g": [c.get("dur_median_days"), r.get("durata_mediana_g")],
        "leva": [c.get("lev_total", c.get("lev")), m.get("leva")],
        "quota_btc_eth": [c.get("btc_eth_share"), m.get("quota_btc_eth")],
    }


def proponi(righe: list[dict], sostituito: str, profilo: dict, m_sost: dict | None, seguiti: set[str], esclusi: set[str],
            n: int = N_PROPOSTE) -> list[dict]:
    """Primi `n` candidati che passano i 10 filtri, in ordine di classifica della Parte 2; per un wallet scelto anche per
    BTC/ETH (profilo ≥ 30%) prima chi ha quota BTC/ETH ≥ 30% con operazioni long e short."""
    ok = [r for r in righe if r.get("address") not in seguiti and r.get("address") not in esclusi and r.get("address") != sostituito
          and all(filtri(r).values())]
    ok.sort(key=lambda r: (-(r.get("ratio") or 0), -(r.get("history_days") or 0)))

    def pref(r):
        return (r.get("btc_eth_share") or 0) >= BTCETH_PREF and (r.get("btc_eth_ops_long") or 0) > 0 and (r.get("btc_eth_ops_short") or 0) > 0

    if (profilo.get("btc_eth") or 0) >= BTCETH_PREF:
        ok = [r for r in ok if pref(r)] + [r for r in ok if not pref(r)]
    out = []
    for i, r in enumerate(ok[:n]):
        out.append({"indirizzo": r["address"], "posto": i + 1, "rapporto": r.get("ratio"), "preferenza_btc_eth": pref(r),
                    "confronto": confronto(r, m_sost)})
    return out


def serve_proposta(w: dict, proposte: list[dict], oggi: str) -> bool:
    """Una proposta nuova serve se il wallet è «non più valido» e non ha una proposta attiva (meno di 7 giorni)."""
    if w.get("stato") != NON_VALIDO or not SG.seguito(w):
        return False
    t = datetime.strptime(oggi, "%Y-%m-%d")
    return not any(p.get("per") == w.get("indirizzo") and (t - datetime.strptime(p["giorno"], "%Y-%m-%d")).days < PROPOSTA_GIORNI
                   for p in proposte)


# ------------------------------------------------------------------ Telegram (4.6, pure tranne invia)
def da_avvisare(doc: dict, prec: dict | None, ora_ms: int) -> dict:
    """Decide l'invio: {"invia": bool, "perche": testo, "cambi": [...], "proposte": [...]}."""
    if prec is None:
        return {"invia": False, "perche": "primo avvio: stati registrati in silenzio", "cambi": [], "proposte": []}
    tg = prec.get("telegram") or {}
    avvisati = tg.get("stati_avvisati") or {a: w.get("stato") for a, w in (prec.get("wallet") or {}).items()}
    gia = set(tg.get("proposte_avvisate") or [])
    ws = {a: w for a, w in doc["wallet"].items() if SG.seguito(w)}   # i non seguiti restano nel file, senza avvisi
    muti = set(doc["wallet"]) - set(ws)
    cambi = [a for a, w in ws.items()
             if (a in avvisati and w.get("stato") != avvisati[a]) or (a not in avvisati and w.get("stato") != VALIDO)]
    nuove = [p["id"] for p in doc.get("proposte") or [] if p["id"] not in gia and p.get("per") not in muti]
    if not cambi and not nuove:
        return {"invia": False, "perche": "nessun cambio", "cambi": [], "proposte": []}
    oggi = giorno_roma(ora_ms)
    if tg.get("ultimo_invio") == oggi:
        return {"invia": False, "perche": "già un avviso oggi", "cambi": cambi, "proposte": nuove}
    h = ora_roma(ora_ms)
    if h >= NOTTE[0] or h < NOTTE[1]:
        return {"invia": False, "perche": "notte (23–07 Europe/Rome): in attesa", "cambi": cambi, "proposte": nuove}
    return {"invia": True, "perche": "cambio di stato" if cambi else "proposta nuova", "cambi": cambi, "proposte": nuove}


def messaggio(doc: dict, cambi: list[str], nuove: list[str], avvisati: dict) -> str:
    from . import telegram as T
    ws = doc["wallet"]
    npv = [a for a in cambi if ws[a]["stato"] == NON_VALIDO]
    titolo = ("CopyTrading · " + (f"{len(npv)} non più valid{'o' if len(npv) == 1 else 'i'}" if npv else "cambio di stato")
              + (" · proposte di sostituzione" if nuove else ""))
    righe = []
    for a in cambi:
        w = ws[a]
        prima = avvisati.get(a)
        righe.append(f"{T.esc(w.get('nome') or a[:6])}: <b>{T.esc(w['stato'])}</b>" + (f" (prima {T.esc(prima)})" if prima else ""))
    det = []
    for a in cambi:
        w = ws[a]
        det.append(f"{T.esc(w.get('nome') or a[:6])} · {T.esc(w.get('motivo') or '')}")
        v = ((w.get("misure") or {}).get("variazione_7g")) or {}
        if v:
            det.append(f"conto 7 g {T.esc(_usd(v.get('variazione')))}: risultato {T.esc(_usd(v.get('risultato')))}, "
                       f"flussi {T.esc(_usd(v.get('flussi')))}")
    for p in doc.get("proposte") or []:
        if p["id"] in nuove:
            nome = ws.get(p["per"], {}).get("nome") or p["per"][:6]
            cand = ", ".join(f"<code>{T.esc(c['indirizzo'][:10])}…</code>" for c in p["candidati"]) or "nessun candidato"
            righe.append(f"Proposte per {T.esc(nome)}: {cand}")
    det.append("Nessuna sostituzione automatica: decidi tu. Contesto, mai segnale per W3.2.")
    icona = "⚠️" if npv else "ℹ️"
    return T.msg(T.head(icona, None, titolo), *righe, T.details(*det), T.foot("seguiti", "CopyTrading"))


# ------------------------------------------------------------------ file e rete
def _carica(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def profilo_di(voce: dict) -> dict | None:
    return voce.get("profilo_scelta") or PROFILI_SCELTA.get(str(voce.get("indirizzo", "")).lower())


def leggi_portfolio(api, a: str, doc: dict) -> dict:
    """Una sola chiamata `portfolio` (peso 20) per un file vecchio: aggiorna la serie del conto in memoria."""
    port = api.post({"type": "portfolio", "user": a}, 20)
    serie = dict(doc.get("serie") or {})
    serie["conto"] = SG.serie_giornaliera(port, serie.get("conto"))
    return {**doc, "serie": serie, "conto": {**(doc.get("conto") or {}), "valore_totale": serie["conto"][-1][1] if serie["conto"] else None}}


# ------------------------------------------------------------------ candidati con i dati del giorno (4.5, rete)
SIMILI = ROOT / "research" / "wallet_seguiti" / "simili"
N_POOL = 40                  # 4.5: al massimo 40 conti riverificati
TEMPO_RICERCA = 100.0        # secondi: il passo del workflow ha 4 minuti, divisi con radar.seguiti


def _cerca():
    """research/wallet_seguiti/simili/cerca.py come libreria (port_metrics, fill_metrics, slim_fill: funzioni pure)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("simili_cerca", SIMILI / "cerca.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def righe_ricerca(dati: Path = SIMILI / "dati") -> list[dict]:
    """Righe della ricerca più recente: fase 1 (portfolio) + fase 2 (esecuzioni, posizioni) per i conti della fase 2."""
    f1, f2 = _carica(dati / "fase1.json", {}), _carica(dati / "fase2.json", {})
    return [{**f1[a], **r} for a, r in f2.items() if a in f1]


def misura_candidato(api, cerca, a: str, dexes: list[str], ora_ms: int, base: dict) -> dict:
    """Misure del giorno di un candidato con le funzioni di cerca.py: portfolio (20), userFills (20), clearinghouseState
    (2 per dex). Le esecuzioni sono solo le ultime 2.000: se non coprono 90 giorni il ritmo vale sul tratto coperto (A5)."""
    port = api.post({"type": "portfolio", "user": a}, 20)
    pm = cerca.port_metrics(port, ora_ms)
    if not pm.get("ok"):
        return {"address": a, "ok": False}
    rows = api.post({"type": "userFills", "user": a}, 20) or []
    fills = sorted((cerca.slim_fill(f) for f in rows), key=lambda f: (f[0], f[9] or 0))
    completo = len(rows) < 2000 or (fills and fills[0][0] <= ora_ms - 90 * DAY)
    av = ntl = 0.0
    monete = set()
    for dx in dexes:
        cs = api.post({"type": "clearinghouseState", "user": a, **({"dex": dx} if dx else {})}, 2) or {}
        av += float((cs.get("marginSummary") or {}).get("accountValue") or 0)
        for x in cs.get("assetPositions") or []:
            ntl += abs(float(x["position"]["positionValue"]))
            monete.add(x["position"]["coin"])
    fm = cerca.fill_metrics({"complete_90d": bool(completo), "fills": fills}, ora_ms, monete)
    pts = punti(SG.serie_giornaliera(port))
    return {**pm, **fm, "address": a, "ok": True, "perp_value": av, "exposure": ntl,
            "lev": ntl / av if av > 0 else (0.0 if ntl == 0 else float("inf")), "lev_total": ntl / pm["value"] if pm["value"] > 0 else None,
            "is_vault": bool(base.get("is_vault")), "ret_30d": twr(pts, ora_ms, 30)["rendimento"],
            "ret_90d": twr(pts, ora_ms, 90)["rendimento"], "misurato_il": giorno_roma(ora_ms)}


def collegato(api, a: str, seguiti: set[str]) -> bool:
    """Filtro 8 per un candidato da proporre: vault o sub-account di un seguito (userRole, 60), oppure scambi diretti con
    un wallet seguito nel registro di depositi e trasferimenti (userNonFundingLedgerUpdates, 20)."""
    ruolo = api.post({"type": "userRole", "user": a}, 60) or {}
    if ruolo.get("role") == "vault":
        return True
    if ruolo.get("role") == "subAccount" and str((ruolo.get("data") or {}).get("master", "")).lower() in seguiti:
        return True
    for e in api.post({"type": "userNonFundingLedgerUpdates", "user": a, "startTime": 0}, 20) or []:
        d = e.get("delta") or {}
        if {str(d.get("user", "")).lower(), str(d.get("destination", "")).lower()} & seguiti:
            return True
    return False


def cerca_candidati(api, seguiti: set[str], ora_ms: int, righe_base: list[dict] | None = None, n_max: int = N_POOL,
                    tempo_max: float = TEMPO_RICERCA, orologio=None, log=print) -> dict:
    """4.5: riverifica con i dati del giorno i conti del pool, in ordine di classifica, entro `tempo_max` secondi."""
    import time
    orologio = orologio or time.monotonic
    t0 = orologio()
    cerca = _cerca()
    base = pool(righe_base if righe_base is not None else righe_ricerca(), seguiti)[:n_max]
    dexes = [""] + [d["name"] for d in (api.post({"type": "perpDexs"}, 20) or []) if d]
    out, errori = [], 0
    for r in base:
        if orologio() - t0 > tempo_max:
            break
        try:
            m = misura_candidato(api, cerca, r["address"], dexes, ora_ms, r)
        except Exception as e:  # noqa: BLE001 - un candidato non letto non ferma gli altri
            errori += 1
            log(f"candidato {r['address'][:10]}: {type(e).__name__}")
            continue
        if m.get("ok"):
            out.append(m)
    info = {"pool": len(base), "misurati": len(out), "errori": errori, "completo": len(out) + errori == len(base),
            "secondi": round(orologio() - t0, 1)}
    log(f"candidati: {info}")
    return {"righe": out, "info": info}


_LEGAMI: dict[str, bool] = {}


def _collegato(verifica, api, a: str, seguiti: set[str], log) -> bool:
    if a not in _LEGAMI:
        try:
            _LEGAMI[a] = bool(verifica(api, a, seguiti))
        except Exception as e:  # noqa: BLE001 - non verificabile: si propone, con la verifica mancante nel log
            log(f"filtro 8 non verificato per {a[:10]}: {type(e).__name__}")
            _LEGAMI[a] = False
    return _LEGAMI[a]


def controlla(data_dir: Path = DIR, ora_ms: int | None = None, api=None, cerca_righe=None, log=print, verifica=None) -> dict:
    """Un giro: misure, stati, proposte. `cerca_righe(api, seguiti)` = funzione che restituisce le righe dei candidati
    con le misure del giorno (4.5); se manca, nessuna proposta. Ritorna (documento nuovo, documento precedente)."""
    ora_ms = ora_ms or int(datetime.now(timezone.utc).timestamp() * 1000)
    oggi = giorno_roma(ora_ms)
    prec = _carica(data_dir / FILE, None)
    pw = (prec or {}).get("wallet") or {}
    elenco = SG.leggi_elenco(data_dir)
    seguiti = {str(v["indirizzo"]).lower() for v in elenco}
    out_w = {}
    for v in elenco:
        a = str(v["indirizzo"]).lower()
        doc = _carica(data_dir / f"{a}.json", None)
        profilo = profilo_di(v)
        m = conds = None
        if doc is not None:
            t = _ms_iso(doc.get("aggiornato_il")) or 0
            if ora_ms - t > STALE_ORE * 3600_000 and api is not None:
                try:
                    doc = leggi_portfolio(api, a, doc)
                    t = ora_ms
                except Exception as e:  # noqa: BLE001 - rete: il giorno resta senza dati
                    log(f"{a}: portfolio non letto ({type(e).__name__})")
            if ora_ms - t <= STALE_ORE * 3600_000 and profilo is not None:
                fills = SG.leggi_fills(data_dir / f"{a}_fills.csv.gz")
                leve = [s.get("leva") for s in (pw.get(a) or {}).get("storia") or [] if s.get("giorno") != oggi]
                m = misura(doc, fills, ora_ms, leve)
                conds = condizioni(m, profilo)
        w = aggiorna_wallet(pw.get(a), oggi, m, conds)
        w.update(indirizzo=a, nome=v.get("nome") or a[:6], seguito=SG.seguito(v), profilo=profilo, aggiornato_dati=(doc or {}).get("aggiornato_il"))
        out_w[a] = w
    proposte = [p for p in (prec or {}).get("proposte") or [] if p.get("per") in seguiti
                and (datetime.strptime(oggi, "%Y-%m-%d") - datetime.strptime(p["giorno"], "%Y-%m-%d")).days < PROPOSTA_GIORNI]
    storico = dict((prec or {}).get("proposti_storico") or {})
    ricerca = None   # una sola ricerca per giro, anche con più wallet da sostituire
    for a, w in out_w.items():
        if not serve_proposta(w, proposte, oggi) or cerca_righe is None:
            continue
        try:
            if ricerca is None:
                ricerca = cerca_righe(api, seguiti)
                if isinstance(ricerca, list):
                    ricerca = {"righe": ricerca, "info": {}}
        except Exception as e:  # noqa: BLE001
            log(f"ricerca candidati non riuscita ({type(e).__name__}: {e})")
            break
        esclusi = esclusi_cooldown(storico, oggi)
        while True:
            cand = proponi(ricerca["righe"], a, w.get("profilo") or {}, w.get("misure"), seguiti, esclusi)
            legati = [c["indirizzo"] for c in cand if verifica is not None and _collegato(verifica, api, c["indirizzo"], seguiti, log)]
            if not legati:
                break
            esclusi |= set(legati)
        proposte.append({"id": f"{a[:10]}-{oggi}", "per": a, "giorno": oggi, "candidati": cand,
                         "ricerca": ricerca.get("info") or {}, "esclusi_collegati": sorted(esclusi - esclusi_cooldown(storico, oggi))})
        for c in cand:
            storico[c["indirizzo"]] = oggi
    nuovo = {"versione": VERSIONE, "aggiornato_il": datetime.fromtimestamp(ora_ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "giorno": oggi, "criteri": "research/wallet_seguiti/CRITERI.md, Parte 4", "wallet": out_w, "proposte": proposte,
             "proposti_storico": storico, "telegram": dict((prec or {}).get("telegram") or {})}
    return nuovo, prec


def scrivi(doc: dict, data_dir: Path = DIR) -> None:
    SG.scrivi_atomico(data_dir / FILE, (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


def esegui(data_dir: Path = DIR, ora_ms: int | None = None, api=None, cerca_righe=None, invia=None, log=print, verifica=None) -> dict:
    """controlla + decisione Telegram + scrittura. `invia(testo)` → valore vero se consegnato (telegram.send)."""
    ora_ms = ora_ms or int(datetime.now(timezone.utc).timestamp() * 1000)
    doc, prec = controlla(data_dir, ora_ms, api, cerca_righe, log, verifica)
    tg = doc["telegram"]
    if prec is None:
        tg.update(stati_avvisati={a: w["stato"] for a, w in doc["wallet"].items()},
                  proposte_avvisate=[p["id"] for p in doc["proposte"]])
    dec = da_avvisare(doc, prec, ora_ms)
    tg["ultima_decisione"] = dec["perche"]
    if dec["invia"] and invia is not None:
        avv = tg.get("stati_avvisati") or {}
        if invia(messaggio(doc, dec["cambi"], dec["proposte"], avv)):
            tg["ultimo_invio"] = giorno_roma(ora_ms)
            tg["stati_avvisati"] = {**avv, **{a: doc["wallet"][a]["stato"] for a in doc["wallet"]}}
            tg["proposte_avvisate"] = sorted(set(tg.get("proposte_avvisate") or []) | set(dec["proposte"]))
    scrivi(doc, data_dir)
    for a, w in doc["wallet"].items():
        log(f"{w['nome']} {a[:10]}: {w['stato']} · {w['motivo']}")
    return doc


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    from .scout import Api
    invia = None
    if "--senza-telegram" not in argv:
        from . import telegram as T
        invia = T.send
    dati = Path(argv[argv.index("--dati") + 1]) if "--dati" in argv else DIR
    ora = int(datetime.now(timezone.utc).timestamp() * 1000)
    esegui(dati, ora, api=Api(), invia=invia, verifica=collegato,
           cerca_righe=lambda api, seguiti: cerca_candidati(api, seguiti, ora))
    return 0


if __name__ == "__main__":
    sys.exit(main())
