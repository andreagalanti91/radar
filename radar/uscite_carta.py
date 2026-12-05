"""Registro SULLA CARTA di tre regole di uscita (decisione B2 dell'utente, 05/12/2026): nessuna regola viene applicata.

W3.2 (radar/weekly.py) non cambia e non legge questo modulo; nessun avviso Telegram. Per ogni posizione W3.2 di BTC ed ETH
aperta dal REGISTRO_DAL in poi (aperta o già chiusa) il modulo ricalcola, giorno per giorno sulle candele giornaliere chiuse,
che cosa avrebbe fatto ciascuna regola fino all'ultimo giorno disponibile, e confronta l'esito sulla carta con W3.2 reale.
Definizioni ed esecuzione: research/uscite/PREREG.md §4 e research/uscite/regole.py (motore `simula`), controllo a calendario
research/uscite/revisione/r2/p3b.py (`ritardo`, N = 30). Lo studio: research/uscite/README.md (0/14 regole passano).

Le tre regole (percentuali sul prezzo d'ingresso eseguito; long e short a specchio; quote della quantità iniziale):
  F3-M50   = regole.F3(0.50, 0.5): dopo che la miglior chiusura ha raggiunto +15%, METÀ esce (una volta) se il prezzo tocca il
             livello che conserva il 50% del guadagno massimo in chiusura; livello aggiornato a ogni nuova miglior chiusura,
             valido dal giorno dopo, eseguito al tocco (livello, o apertura se apre oltre) con slittamento 0,1%. Include F0.
  F4-FLOW  = regole.F4("FLOW"): dopo +15% di miglior chiusura, METÀ esce all'apertura del giorno dopo che il flusso perp
             (media di 3 giorni ritardata di un giorno, come W3.2) è contro la posizione da 14 giorni consecutivi. Include F0.
  META-30G = controllo a calendario (p3b, N 30, senza F0): METÀ esce all'apertura del giorno dopo il 30° giorno successivo
             alla prima CHIUSURA a +15% (nessun dato di mercato).
  F0       = stop a −20% dal prezzo d'ingresso (parte di F3-M50 e F4-FLOW come nel PREREG): chiude tutto ciò che resta.
La parte che resta segue W3.2 reale (trailing, uscite della domenica). Dopo un'uscita totale per F0 il registro di quella regola
si ferma (il rientro non si simula).

Differenza dichiarata dallo studio: il flusso di F4-FLOW nello studio è l'aggregato Binance + Bybit + OKX (Coinalyze, file di
ricerca congelato); nel giro orario quella serie storica non c'è (data/cz_daily.csv ha un mese e solo BTC), quindi si usa la
riserva prevista dalla stessa definizione: il pf14z del perp Binance delle feature (weekly.live_flow). Lo si scrive in `fonte_flusso`.

Registro persistente data/uscite_carta.json, SOLO IN AGGIUNTA: un evento già scritto (attivazione, uscita della metà, stop −20%,
chiusura di W3.2) non si modifica né si cancella; se un ricalcolo successivo (dati rivisti) dà un valore diverso vale quello
registrato e la differenza va in `controlli`. Gli eventi con data precedente alla registrazione sono marcati `ricostruito`
(calcolati a posteriori, non osservati in tempo reale).

Esiti: movimento di prezzo pesato per quota (punti %), senza commissioni né funding; la parte aperta vale all'ultima chiusura.
Senza dati sufficienti (file mancanti, candele ferme, posizione diversa da quella del giro) lo stato è «non disponibile» con il
motivo: nessun numero inventato. Informativo, non è una consulenza finanziaria.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from . import weekly as W

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FILE = "uscite_carta.json"
PREFIX = {"BTC": "", "ETH": "eth_"}

REGISTRO_DAL = "2026-11-01"   # posizioni W3.2 con ingresso da questa data (le due aperte al 05/12 e tutte le successive)
ATT = 0.15                    # attivazione di F3-M50, F4-FLOW e del controllo a calendario (regole.ATT)
Z_M50 = 0.50                  # F3-M50: restituzione del 50% del guadagno massimo in chiusura
QUOTA = 0.5                   # metà della quantità iniziale, una volta
SL = 0.20                     # F0 (regole.SL)
FLOW_GIORNI = 14              # F4-FLOW (regole.F4_PAR["FLOW"])
CAL_GIORNI = 30               # controllo a calendario (p3b, N 30)
MAX_AGE_D = 3                 # candele giornaliere più vecchie di così rispetto al giro: non disponibile
TOLL_PX = 1e-4                # scarto relativo oltre cui un ricalcolo «diverso» dal registro si segnala

REGOLE = {
    "F3-M50": "metà se il prezzo restituisce il 50% del guadagno massimo in chiusura, dopo una chiusura a +15% (con stop −20%)",
    "F4-FLOW": "metà all'apertura dopo 14 giorni di flusso perp contro, dopo una chiusura a +15% (con stop −20%)",
    "META-30G": "metà all'apertura del 31° giorno dopo la prima chiusura a +15% (controllo a calendario, senza stop −20%)",
}
NOTA = ("Registro sulla carta: nessuna di queste regole è applicata, W3.2 non cambia (studio research/uscite: 0/14 regole "
        "passano). Esiti in punti di movimento del prezzo, senza commissioni né funding. Informativo, non è una consulenza finanziaria.")
NON_DISPONIBILE = "non disponibile"


# ------------------------------------------------------------------------------------------------ funzioni pure
def _r(x, n=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else round(x, n)


def _d(ts) -> str:
    return str(pd.Timestamp(ts).date())


def segnali_flow(f: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """(contro il long, contro lo short, flusso usato): regole._segnali("FLOW") con la riserva pf14z (aggregato assente nel giro).
    Il flusso è weekly.live_flow (media di 3 giorni di pf14z ritardata di un giorno); contro per FLOW_GIORNI giorni consecutivi.
    Dato mancante = nessun segnale (la striscia riparte)."""
    lf = W.live_flow(f)
    n = FLOW_GIORNI
    sl_ = ((lf < 0).astype(int).rolling(n).sum() == n).fillna(False)
    ss_ = ((lf > 0).astype(int).rolling(n).sum() == n).fillna(False)
    return sl_, ss_, lf


def percorso(f: pd.DataFrame, pos: dict, sig: tuple | None = None) -> dict:
    """Le tre regole su UNA posizione di W3.2. f = feature giornaliere (open/high/low/close, pf14z) con candele chiuse;
    pos = operazione di weekly.simulate (side, entry, entry_px; se chiusa exit, exit_px, reason e stop = livello del giorno
    d'uscita). sig = (contro long, contro short) di segnali_flow (None = calcolati da f).
    Ritorna {regola: {"eventi": [...], "stato": ..., ...}} più "w32" (esito reale) e "ultimo" (ultimo giorno usato)."""
    f = f[f["close"].notna()]
    idx = f.index
    O, H, Lo, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    s = 1 if pos["side"] == "long" else -1
    px0 = float(pos["entry_px"])
    i0 = int(idx.get_loc(pd.Timestamp(pos["entry"])))
    chiusa = pos.get("exit") is not None
    if chiusa:
        i_ex = int(idx.get_loc(pd.Timestamp(pos["exit"])))
        intraday = pos.get("reason") in ("trail", "stop")
        i_last = i_ex if intraday else i_ex - 1
        lvl_w = float(pos["stop"]) if intraday and pos.get("stop") is not None else None
    else:
        i_ex, intraday, i_last, lvl_w = None, False, len(idx) - 1, None
    if sig is None:
        a, b, _ = segnali_flow(f)
        sig = (a, b)
    sg = sig[0 if s > 0 else 1].reindex(idx, fill_value=False).to_numpy(bool)
    SLIP = W.SLIP

    mondi = {k: dict(quota=1.0, eventi=[], fatta=False, pend=None, pav=None, att=None, chiuso=False) for k in REGOLE}
    best = O[i0]               # come W3.2 e regole.simula: miglior chiusura a partire dall'apertura d'ingresso
    best_c, i_att_c = None, None   # p3b: solo chiusure, dal giorno d'ingresso

    def esci(m, quota, px, i, tipo, extra=None):
        q = min(quota, m["quota"])
        m["quota"] -= q
        ev = dict(tipo=tipo, data=_d(idx[i]), prezzo=round(px, 2), quota=round(q, 4),
                  movimento_pct=round((px / px0 - 1) * s * 100, 2))
        if extra:
            ev.update(extra)
        m["eventi"].append(ev)
        if m["quota"] <= 1e-9:
            m["chiuso"] = True

    for i in range(i0, i_last + 1):
        # apertura: uscite in sospeso (F4-FLOW, META-30G), all'apertura con slittamento
        for k, m in mondi.items():
            if m["pend"] is not None and not m["chiuso"]:
                esci(m, QUOTA, O[i] * (1 - SLIP * s), i, "uscita_meta", {"segnale_del": m["pend"]})
                m["fatta"], m["pend"] = True, None
        # dentro la candela: ordini di stop dal più protettivo (long: livello più alto; short: più basso)
        for k, m in mondi.items():
            if m["chiuso"]:
                continue
            ordini = []
            if lvl_w is not None and i == i_ex:
                ordini.append((lvl_w, None, "w32"))
            if k in ("F3-M50", "F4-FLOW"):
                ordini.append((px0 * (1 - SL * s), 1.0, "stop_20"))
            if k == "F3-M50" and m["pav"] is not None and not m["fatta"]:
                ordini.append((m["pav"], QUOTA, "uscita_meta"))
            ordini.sort(key=lambda o: -s * o[0])
            for lvl, quota, tipo in ordini:
                if m["chiuso"]:
                    break
                if (s > 0 and Lo[i] <= lvl) or (s < 0 and H[i] >= lvl):
                    if tipo == "w32":
                        break          # W3.2 chiude il resto (esito reale): gli ordini dopo non si eseguono
                    px = (min(O[i], lvl) if s > 0 else max(O[i], lvl)) * (1 - SLIP * s)
                    extra = {"livello": round(lvl, 2)}
                    if tipo == "uscita_meta":
                        m["fatta"] = True
                        esci(m, quota, px, i, tipo, extra)
                    else:
                        esci(m, m["quota"], px, i, tipo, extra)
        if chiusa and intraday and i == i_ex:
            break                      # W3.2 è uscita nel giorno: nessun livello o segnale nuovo
        # chiusura: miglior chiusura, livello M50 (valido da domani), segnali (esecuzione all'apertura di domani)
        best = max(best, C[i]) if s > 0 else min(best, C[i])
        g = (best / px0 - 1) * s
        best_c = C[i] if best_c is None else (max(best_c, C[i]) if s > 0 else min(best_c, C[i]))
        if i_att_c is None and (best_c / px0 - 1) * s >= ATT - 1e-12:
            i_att_c = i
        for k, m in mondi.items():
            if m["chiuso"]:
                continue
            if k != "META-30G" and m["att"] is None and g >= ATT - 1e-12:
                m["att"] = i
                m["eventi"].append(dict(tipo="attivazione", data=_d(idx[i]), prezzo=round(C[i], 2),
                                        movimento_pct=round(g * 100, 2)))
            if k == "META-30G" and m["att"] is None and i_att_c is not None:
                m["att"] = i_att_c
                m["eventi"].append(dict(tipo="attivazione", data=_d(idx[i_att_c]), prezzo=round(C[i_att_c], 2),
                                        movimento_pct=round((C[i_att_c] / px0 - 1) * s * 100, 2)))
            if m["fatta"]:
                continue
            if k == "F3-M50" and g >= ATT - 1e-12:
                lvl = px0 * (1 + (1 - Z_M50) * g * s)
                m["pav"] = lvl if m["pav"] is None else (max(m["pav"], lvl) if s > 0 else min(m["pav"], lvl))
            if k == "F4-FLOW" and g >= ATT - 1e-12 and sg[i]:
                m["pend"] = _d(idx[i])
            if k == "META-30G" and i_att_c is not None and i == i_att_c + CAL_GIORNI and g >= ATT - 1e-12:
                m["pend"] = _d(idx[i])

    ultimo = i_last if not chiusa else i_ex
    w_px = float(pos["exit_px"]) if chiusa else float(C[len(idx) - 1])
    w32 = dict(chiusa=chiusa, data=_d(idx[ultimo]) if chiusa else _d(idx[-1]), prezzo=round(w_px, 2),
               motivo=pos.get("reason") if chiusa else "aperta", movimento_pct=round((w_px / px0 - 1) * s * 100, 2))
    out = {"w32": w32, "ultimo": _d(idx[-1]), "best_close": round(best, 2), "best_pct": round((best / px0 - 1) * s * 100, 2)}
    for k, m in mondi.items():
        out[k] = dict(eventi=m["eventi"], in_sospeso=m["pend"], livello=_r(m["pav"]) if k == "F3-M50" and not m["fatta"] else None,
                      attivazione_i=m["att"])
    return out


def striscia_flow(lf: pd.Series, side: str) -> int | None:
    """Giorni consecutivi, fino all'ultimo, con il flusso (live_flow) contro la posizione; None se l'ultimo dato manca."""
    x = lf.dropna()
    if not len(x) or pd.isna(lf.iloc[-1]):
        return None
    contro = (lf < 0) if side == "long" else (lf > 0)
    n = 0
    for v in reversed(contro.to_numpy(bool)):
        if not v:
            break
        n += 1
    return n


def esito(eventi: list, w32: dict) -> dict:
    """Movimento pesato per quota: uscite della regola + resto con W3.2 (uscita reale o ultima chiusura)."""
    uscite = [e for e in eventi if e["tipo"] in ("uscita_meta", "stop_20")]
    q = sum(e["quota"] for e in uscite)
    resto = max(0.0, 1.0 - q)
    mv = sum(e["quota"] * e["movimento_pct"] for e in uscite) + resto * w32["movimento_pct"]
    return dict(carta_pct=round(mv, 2), w32_pct=w32["movimento_pct"], differenza_punti=round(mv - w32["movimento_pct"], 2),
                quota_uscita=round(q, 4), quota_con_w32=round(resto, 4))


# ------------------------------------------------------------------------------------------------ registro (solo aggiunte)
def _chiave(asset, entry, regola, tipo) -> str:
    return f"{asset}|{entry}|{regola}|{tipo}"


def carica_registro(path: Path) -> dict:
    if not path.exists():
        return {"nota": "Registro sulla carta (radar/uscite_carta.py): solo aggiunte, gli eventi scritti non si modificano.",
                "eventi": []}
    reg = json.loads(path.read_text())
    if not isinstance(reg.get("eventi"), list):
        raise ValueError("registro senza elenco «eventi»")
    return reg


def riconcilia(reg: dict, asset: str, pos: dict, regola: str, eventi: list, now, controlli: list) -> tuple[list, list]:
    """Eventi calcolati contro registro: quelli nuovi si aggiungono (con registrato_il), quelli già scritti vincono sempre.
    Ritorna (eventi finali della regola, eventi nuovi da aggiungere)."""
    gia = {e["chiave"]: e for e in reg["eventi"]}
    finali, nuovi = [], []
    viste = set()
    for e in eventi:
        k = _chiave(asset, pos["entry"], regola, e["tipo"])
        viste.add(k)
        if k in gia:
            old = gia[k]
            diverso = old.get("data") != e.get("data") or (
                e.get("prezzo") is not None and old.get("prezzo") is not None
                and abs(old["prezzo"] / e["prezzo"] - 1) > TOLL_PX)
            if diverso:
                controlli.append(f"{asset} {regola} {e['tipo']}: il ricalcolo dà {e.get('data')} a {e.get('prezzo')}, "
                                 f"il registro {old.get('data')} a {old.get('prezzo')}: vale il registro")
            finali.append({x: old[x] for x in old if x not in ("chiave", "asset", "ingresso", "lato", "prezzo_ingresso", "regola")})
        else:
            rec = dict(chiave=k, asset=asset, ingresso=pos["entry"], lato=pos["side"], prezzo_ingresso=float(pos["entry_px"]),
                       regola=regola, **e, registrato_il=_d(now))
            rec["ricostruito"] = pd.Timestamp(e["data"]) < pd.Timestamp(now).normalize() - pd.Timedelta(days=1)
            nuovi.append(rec)
            finali.append({x: rec[x] for x in rec if x not in ("chiave", "asset", "ingresso", "lato", "prezzo_ingresso", "regola")})
    for k, old in gia.items():   # evento registrato che il ricalcolo non trova più: resta, con un controllo
        if old.get("asset") == asset and old.get("ingresso") == pos["entry"] and old.get("regola") == regola and k not in viste:
            controlli.append(f"{asset} {regola} {old.get('tipo')} del {old.get('data')} è nel registro ma il ricalcolo non lo trova: "
                             "vale il registro")
            finali.append({x: old[x] for x in old if x not in ("chiave", "asset", "ingresso", "lato", "prezzo_ingresso", "regola")})
    ordine = {"attivazione": 0, "uscita_meta": 1, "stop_20": 2, "chiusura": 3}
    finali.sort(key=lambda e: (e.get("data") or "", ordine.get(e.get("tipo"), 9)))
    return finali, nuovi


def _stato(regola: str, eventi: list, sosp, chiusa: bool) -> str:
    tipi = {e["tipo"] for e in eventi}
    if "stop_20" in tipi:
        return "chiusa dallo stop −20%"
    if "uscita_meta" in tipi:
        return "scattata"
    if sosp:
        return "segnale: metà all'apertura successiva"
    if "attivazione" in tipi:
        return "attiva, non scattata" + (" (W3.2 chiusa prima)" if chiusa else "")
    return "non attiva (mai una chiusura a +15%)"


def valuta_asset(asset: str, f: pd.DataFrame, trades: list, reg: dict, now, controlli: list) -> tuple[list, list]:
    """Posizioni del registro (ingresso ≥ REGISTRO_DAL) per un asset: (posizioni per il report, eventi nuovi)."""
    sl_, ss_, lf = segnali_flow(f)
    pos_out, nuovi = [], []
    for t in trades:
        if t["entry"] < REGISTRO_DAL:
            continue
        p = percorso(f, t, (sl_, ss_))
        chiusa = t.get("exit") is not None
        px0 = float(t["entry_px"])
        s = 1 if t["side"] == "long" else -1
        regole = {}
        for k in REGOLE:
            ev, nv = riconcilia(reg, asset, t, k, p[k]["eventi"], now, controlli)
            nuovi += nv
            r = dict(stato=_stato(k, ev, p[k]["in_sospeso"], chiusa), eventi=ev, **esito(ev, p["w32"]))
            if k == "F3-M50" and p[k]["livello"] is not None and not chiusa:
                r["livello_meta"] = p[k]["livello"]
                r["livello_pct"] = round((p[k]["livello"] / px0 - 1) * s * 100, 2)
            if k == "F4-FLOW":
                r["fonte_flusso"] = "pf14z perp Binance (weekly.live_flow); lo studio usava l'aggregato dei 3 exchange"
                if not chiusa:
                    r["giorni_flusso_contro"] = striscia_flow(lf, t["side"])
                    r["giorni_richiesti"] = FLOW_GIORNI
                    if r["giorni_flusso_contro"] is None:
                        controlli.append(f"{asset} F4-FLOW: flusso perp mancante all'ultimo giorno (nessun segnale possibile)")
            if k == "META-30G" and p[k]["attivazione_i"] is not None and not any(e["tipo"] == "uscita_meta" for e in ev):
                d0 = f[f["close"].notna()].index[p[k]["attivazione_i"]]
                r["uscita_prevista"] = _d(d0 + pd.Timedelta(days=CAL_GIORNI + 1))
            if p[k]["in_sospeso"]:
                r["segnale_del"] = p[k]["in_sospeso"]
            regole[k] = r
        if chiusa:
            ch = dict(tipo="chiusura", data=t["exit"], prezzo=round(float(t["exit_px"]), 2), motivo=t.get("reason"),
                      movimento_pct=p["w32"]["movimento_pct"])
            _, nv = riconcilia(reg, asset, t, "W3.2", [ch], now, controlli)
            nuovi += nv
        pos_out.append(dict(lato=t["side"], ingresso=t["entry"], segnale=t.get("signal"), prezzo_ingresso=round(px0, 2),
                            stato_w32="chiusa" if chiusa else "aperta", w32=p["w32"], dati_fino_al=p["ultimo"],
                            miglior_chiusura=p["best_close"], miglior_chiusura_pct=p["best_pct"],
                            stop_w32=_r(t.get("trail")) if not chiusa else None,
                            stop_20=round(px0 * (1 - SL * s), 2), regole=regole))
    return pos_out, nuovi


# ------------------------------------------------------------------------------------------------ file e giro
def _csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, index_col=0, parse_dates=True)


def load(asset: str, data_dir=DATA_DIR) -> pd.DataFrame | str:
    """Feature giornaliere dai file di data/ (come funding_ctx.load e il giro). Ritorna il frame o il motivo dell'errore."""
    from .features import build_features
    data_dir, px = Path(data_dir), PREFIX[asset]
    need = {k: data_dir / f"{px}{k}.csv" for k in ("spot", "perp", "funding", "metrics")}
    miss = [p.name for p in need.values() if not p.exists()]
    if miss:
        return "mancano " + ", ".join(miss)
    d = {k: _csv(p) for k, p in need.items()}
    fng = data_dir / "fng.csv"
    d["fng"] = _csv(fng) if fng.exists() else pd.DataFrame(columns=["fng"])
    if "fng" not in d["fng"]:
        d["fng"] = pd.DataFrame(columns=["fng"])
    f = build_features(d)
    f = f[f["close"].notna()]
    if not len(f):
        return "candele giornaliere vuote"
    return f


def _trades(f: pd.DataFrame) -> list:
    """Operazioni di W3.2 come le calcola weekly.evaluate (weekly.simulate sulle stesse feature, sola lettura)."""
    r = W.simulate(f)
    return list(r["trades"]) + ([r["open"]] if r["open"] else [])


def non_disponibile(asset: str, motivo: str) -> dict:
    return {"asset": asset, "disponibile": False, "stato": NON_DISPONIBILE, "motivo": motivo, "posizioni": []}


def _coerenza(asset: str, trades: list, cur: dict | None) -> str | None:
    """Confronto con lo stato di W3.2 del giro (weekly.evaluate): motivo dell'incoerenza o None."""
    if cur is None:
        return None
    aperta = next((t for t in trades if t.get("exit") is None), None)
    st = cur.get("status")
    if st in ("aperto", "uscita"):
        if aperta is None:
            return f"il giro dà una posizione {cur.get('side')} aperta dal {cur.get('entry')}, i file nessuna"
        if aperta["entry"] != cur.get("entry") or aperta["side"] != cur.get("side") or \
                abs(float(aperta["entry_px"]) / float(cur.get("entry_px")) - 1) > 1e-3:
            return (f"posizione diversa dal giro: file {aperta['side']} {aperta['entry']} a {aperta['entry_px']}, "
                    f"giro {cur.get('side')} {cur.get('entry')} a {cur.get('entry_px')}")
    elif aperta is not None:
        return f"i file danno una posizione {aperta['side']} aperta dal {aperta['entry']}, il giro nessuna (stato {st})"
    return None


def aggiorna(data_dir, fonti: dict, now, weekly: dict | None = None, scrivi: bool = True) -> dict:
    """Nucleo di build() senza lettura dei CSV: fonti = {asset: frame delle feature | motivo (str)}.
    weekly = {asset: stato W3.2 del giro} (None = non confrontato). Scrive il registro solo se ci sono eventi nuovi."""
    path = Path(data_dir) / FILE
    now = pd.Timestamp(now)
    out = {"nota": NOTA, "regole": dict(REGOLE), "registro_dal": REGISTRO_DAL, "giro": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "controlli": []}
    try:
        reg = carica_registro(path)
    except Exception as e:  # noqa: BLE001
        msg = f"registro {FILE} illeggibile ({type(e).__name__}): non si riscrive"
        out["controlli"].append(msg)
        for a in fonti:
            out[a] = non_disponibile(a, msg)
        out["registro"] = {"file": FILE, "eventi": None, "nuovi": 0}
        print(f"[uscite_carta] {msg}")
        return out
    tutti_nuovi = []
    for a, f in fonti.items():
        ctl: list = []
        try:
            if isinstance(f, str):
                out[a] = non_disponibile(a, f)
                continue
            ultimo = f.index[-1]
            eta = (now.normalize() - pd.Timestamp(ultimo).normalize()).days
            if eta > MAX_AGE_D:
                out[a] = non_disponibile(a, f"candele giornaliere ferme al {_d(ultimo)} ({eta} giorni)")
                continue
            if "pf14z" not in f:
                out[a] = non_disponibile(a, "manca il flusso perp (pf14z) nelle feature")
                continue
            trades = _trades(f)
            cur = (weekly or {}).get(a) if weekly is not None else None
            if weekly is not None and cur is None:
                ctl.append(f"{a}: stato W3.2 del giro assente, posizioni ricostruite dai file")
            inc = _coerenza(a, trades, cur)
            if inc:
                out[a] = non_disponibile(a, inc)
                continue
            pos, nuovi = valuta_asset(a, f, trades, reg, now, ctl)
            tutti_nuovi += nuovi
            out[a] = {"asset": a, "disponibile": True, "stato": "aperta" if any(p["stato_w32"] == "aperta" for p in pos)
                      else ("nessuna posizione dal " + REGISTRO_DAL if not pos else "nessuna posizione aperta"),
                      "dati_fino_al": _d(ultimo), "posizioni": pos, "controlli": ctl}
        except Exception as e:  # noqa: BLE001
            out[a] = non_disponibile(a, f"calcolo non riuscito ({type(e).__name__}: {str(e)[:80]})")
        finally:
            out["controlli"] += ctl
    if tutti_nuovi and scrivi:
        reg["eventi"] = reg["eventi"] + tutti_nuovi
        from .data import write_atomic
        write_atomic(path, json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
    out["registro"] = {"file": FILE, "eventi": len(reg["eventi"]) + (0 if scrivi else len(tutti_nuovi)), "nuovi": len(tutti_nuovi)}
    return out


def build(data_dir=DATA_DIR, now=None, weekly: dict | None = None, assets=("BTC", "ETH"), verbose: bool = True) -> dict:
    """Campo `uscite_carta` del report. weekly = {"BTC": wcur, "ETH": ecur} dal giro (controllo di coerenza delle posizioni;
    None = solo file). now = ora del giro (UTC). Errori di un asset = «non disponibile» per quell'asset."""
    now = pd.Timestamp.now(tz="UTC").tz_localize(None).floor("min") if now is None else pd.Timestamp(now)
    fonti = {}
    for a in assets:
        try:
            fonti[a] = load(a, data_dir)
        except Exception as e:  # noqa: BLE001
            fonti[a] = f"file non leggibili ({type(e).__name__}: {str(e)[:80]})"
    out = aggiorna(data_dir, fonti, now, weekly=weekly)
    if verbose:
        for a in assets:
            r = out.get(a) or {}
            if not r.get("disponibile"):
                print(f"[uscite_carta] {a}: non disponibile ({r.get('motivo')})")
                continue
            for p in r["posizioni"]:
                if p["stato_w32"] != "aperta":
                    continue
                print(f"[uscite_carta] {a} {p['lato']} dal {p['ingresso']}: "
                      + " · ".join(f"{k} {v['stato']} ({v['differenza_punti']:+.2f} punti)" for k, v in p["regole"].items()))
        print(f"[uscite_carta] registro: {out['registro']['eventi']} eventi, {out['registro']['nuovi']} nuovi"
              + (f" · controlli: {'; '.join(out['controlli'])}" if out["controlli"] else ""))
    return out
