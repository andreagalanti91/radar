"""Saldo vero di W3.2 e stop generale della strategia (scelte dell'utente del 02/01/2027, research/revisione_gen27/PUNTI-CRITICI.md).

Capitale assegnato: 36.000 $ (18.000 BTC + 18.000 ETH, weekly.asset_capital); il resto dei 60.000 $ resta fermo.
- saldo(asset): capitale assegnato + risultati delle operazioni VERE di W3.2 chiuse nel diario (data/journal.json). È il capitale su cui i
  messaggi calcolano gli importi: dopo una perdita l'importo scende, dopo un guadagno sale, il rischio allo stop resta il 25% del saldo.
  Le operazioni del modello e quelle «breve» non contano; una chiusa senza quantità non ha un risultato in $ e si segnala.
- stop generale: conto vero BTC + ETH, posizioni vere aperte valutate alla chiusura giornaliera; a −35% dal massimo parte UN messaggio
  (marcatore in st["arresto"] solo se Telegram conferma) e i segnali successivi lo ricordano. Senza operazioni vere non parte mai.
Solo messaggi e dollari: segnali, stop, uscite e percentuali dello storico di W3.2 non cambiano.
"""
from __future__ import annotations

from . import telegram as tg
from . import weekly

SOGLIA = -35.0              # % dal massimo del conto vero (10% di falsi arresti in 3 anni se W3.2 funziona, 75% di arresti se non vale più)
STATE_KEY = "arresto"


def vere(j: dict | None, asset: str | None = None) -> list[dict]:
    """Operazioni vere di W3.2 del diario (le «breve» e le v2 restano fuori)."""
    return [t for t in (j or {}).get("trades") or [] if t.get("strategy") in ("w2", "w3")
            and (asset is None or (t.get("asset") or "BTC") == asset)]


def saldo(asset: str, j: dict | None) -> float:
    """Dollari di W3.2 sull'asset adesso: capitale assegnato + risultati delle operazioni vere chiuse, mai sotto zero."""
    return max(0.0, weekly.asset_capital(asset) + sum(t["pnl_usd"] for t in vere(j, asset)
                                                      if t.get("exit") and t.get("pnl_usd") is not None))


def senza_importo(j: dict | None, asset: str) -> int:
    """Operazioni vere chiuse senza quantità: il loro risultato in $ non è noto e non entra nel saldo."""
    return sum(1 for t in vere(j, asset) if t.get("exit") and t.get("pnl_usd") is None)


def evaluate(f, asset: str, j: dict | None, st: dict | None = None) -> dict:
    """weekly.evaluate con gli importi sul saldo vero. Aggiunge solo chiavi descrittive per i messaggi."""
    w = weekly.evaluate(f, capital=saldo(asset, j), asset=asset)
    base = weekly.asset_capital(asset)
    w["saldo"] = {"assegnato": round(base, 2), "ora": round(saldo(asset, j), 2), "senza_importo": senza_importo(j, asset)}
    if ((st or {}).get(STATE_KEY) or {}).get("scattato"):
        w["fermo"] = st[STATE_KEY]["scattato"]
    return w


def _aperta(t: dict, px: float) -> float | None:
    """Risultato in $ di un'operazione vera aperta al prezzo `px` (pezzi già usciti compresi); None senza quantità."""
    q = t.get("qty")
    if not q:
        return None
    sg = 1 if t["side"] == "long" else -1
    fuori = [x for x in t.get("exits") or [] if x.get("qty")]
    qo = sum(x["qty"] for x in fuori)
    return (sum(sg * x["qty"] * (x["price"] - t["avg"]) for x in fuori) + sg * max(0.0, q - qo) * (px - t["avg"])
            - (t.get("fees") or 0))


def calcola(j: dict | None, curs: dict, st: dict) -> dict | None:
    """Conto vero, massimo e calo. None se un'operazione aperta non si può valutare in questo giro (nessuna decisione)."""
    base = sum(weekly.asset_capital(a) for a in weekly.ASSET_LIST)
    chiuse = sorted((t for t in vere(j) if t.get("exit") and t.get("pnl_usd") is not None), key=lambda t: str(t["exit"].get("time") or ""))
    s = st.get(STATE_KEY) or {}
    ris, picco = 0.0, max(0.0, float(s.get("picco") or 0))   # picco in $ di risultato: se il capitale assegnato cambia resta valido
    for t in chiuse:
        ris += t["pnl_usd"]
        picco = max(picco, ris)
    manca = 0
    for t in vere(j):
        if t.get("exit"):
            continue
        cur = (curs or {}).get(t.get("asset") or "BTC")
        if not cur or cur.get("price") is None:
            return None
        p = _aperta(t, float(cur["price"]))
        manca += p is None
        ris += p or 0.0
    picco = max(picco, ris)
    return {"assegnato": round(base, 2), "conto": round(base + ris, 2), "massimo": round(base + picco, 2), "picco": round(picco, 2),
            "calo": round((ris - picco) / (base + picco) * 100, 2), "soglia": SOGLIA, "ferma_sotto": round((base + picco) * (1 + SOGLIA / 100), 2),
            "operazioni": len(vere(j)), "senza_quantita": manca + sum(senza_importo(j, a) for a in weekly.ASSET_LIST),
            "scattato": s.get("scattato")}


def format_stop(g: dict) -> str:
    return tg.msg(
        tg.head("🚨", None, "Stop generale di W3.2: fermati"),
        f"Conto vero BTC + ETH: <b>{tg.usd(g['conto'])}</b>, {tg.pc(g['calo'], 1)} dal massimo di {tg.usd(g['massimo'])}.",
        f"La soglia che hai scelto è {tg.pc(SOGLIA, 0)}.",
        "<b>Cosa fare</b>: chiudi le posizioni di W3.2, cancella gli ordini di stop rimasti e non entrare sui prossimi segnali finché non "
        "riesaminiamo la strategia.",
        tg.details("Calcolato sulle operazioni del diario (/entrato, /uscito); quelle aperte valgono la chiusura giornaliera.",
                   "Con W3.2 ancora valida questa soglia scatta per sbaglio in circa 1 caso su 10 in tre anni; se il vantaggio è finito, in 3 su 4.",
                   "Nessun ordine automatico: decidi tu. I segnali continuano ad arrivare, con il promemoria dello stop generale."),
        tg.foot())


def update(j: dict | None, curs: dict, st: dict, send=None) -> dict | None:
    """Giro orario: aggiorna il massimo e invia lo stop generale una volta sola. Scrive solo st["arresto"]."""
    g = calcola(j, curs, st)
    if g is None:
        print("[arresto] un'operazione vera è aperta su un asset non calcolato in questo giro: nessuna decisione")
        return None
    s = st.setdefault(STATE_KEY, {})
    s["picco"] = g["picco"]
    print(f"[arresto] conto vero {g['conto']:.0f} $, calo {g['calo']:+.1f}% (stop generale {SOGLIA:.0f}%)")
    if g["operazioni"] and g["calo"] <= SOGLIA and not s.get("scattato"):
        if (send or tg.send)(format_stop(g)):
            s["scattato"] = g["scattato"] = str((curs.get("BTC") or curs.get("ETH") or {}).get("date"))
        else:
            print("[arresto] stop generale non confermato da Telegram: si riprova al prossimo giro")
    return g
