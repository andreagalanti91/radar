"""Controlli di coerenza orari sui dati e sullo storico di W3.2 (solo avviso: non cambiano dati, segnali né posizione).

A ogni giro (radar.cli.daily, dopo la valutazione di W3.2 e prima del messaggio di salute):
- buchi: giorni mancanti negli ultimi GAP_DAYS giorni delle fonti giornaliere di W3.2 (data.CRITICAL). L'avviso "dati vecchi"
  guarda solo l'ultimo giorno; un buco in mezzo falsa medie e flusso senza che nessuno lo veda. Dal 02/01/2027 conta come
  mancante anche un giorno presente ma VUOTO (prezzo, funding o acquisti aggressivi senza stima): spegne i segnali lo stesso;
- storico riscritto: un trade della simulazione W3.2 già visto in un giro precedente (per data del segnale) che sparisce, cambia
  lato o ingresso, oppure, se era chiuso, cambia uscita o motivo. Succede quando i dati provvisori (OKX) vengono sostituiti da
  quelli definitivi (archivio Binance) e una decisione passata non è più la stessa;
- decisione cambiata: riga del registro domenicale provvisori/definitivi (radar/provlog.py) con "changed" vero.
Un solo messaggio Telegram per evento: marker in data/state.json (chiave "coherence"), scritti solo se Telegram conferma.
Nomi delle fonti e date con le regole comuni dei messaggi (radar/telegram.py: «futures», anno solo oltre 6 mesi).
I problemi in corso entrano anche nella riga di salute del riepilogo «Oggi», non nel messaggio di salute separato (dal
05/12/2026, radar/cli.py). Le soglie d'allarme sul conto del modello sono in radar/guard.py (messaggio in radar/allarme.py).
"""
from __future__ import annotations

import pandas as pd

from .data import CRITICAL

GAP_DAYS = 60
VUOTI_DA = 2                # gli ultimi 2 giorni possono essere ancora in arrivo (archivio Binance del giorno dopo): non si segnalano
COLONNE = {"spot": ("open", "high", "low", "close"), "perp": ("volume",), "funding": ("funding",)}   # valori usati da W3.2


def _g(day, rif=None) -> str:
    """'2026-11-12' -> '12/11/2026'. Con `rif` (giorno del messaggio) la regola comune delle date (telegram.data_breve): l'anno
    solo se la data dista più di 6 mesi (i trade dello storico possono essere di anni fa); senza `rif` sempre con l'anno."""
    from .telegram import data_breve
    return data_breve(day, rif)


def _gm(day) -> str:
    try:
        return pd.Timestamp(day).strftime("%d/%m")
    except Exception:  # noqa: BLE001
        return str(day)


def _why(r) -> str:
    from .telegram import _reason
    return {"ema": "media a 21 settimane"}.get(r) or _reason(r, None) or str(r)


def _vuoti(d: dict, k: str) -> pd.DatetimeIndex:
    """Giorni presenti ma senza i valori che servono a W3.2. Per il perpetuo gli acquisti aggressivi mancanti non contano se le
    metriche li stimano (stessa regola di features.build_features). Gli ultimi VUOTI_DA giorni sono esclusi."""
    df = d[k]
    no = pd.Series(False, index=df.index)
    for c in COLONNE.get(k, ()):
        if c in df:
            no |= df[c].isna()
    if k == "perp" and "taker_buy_volume" in df:
        m = d.get("metrics")
        stima = m["taker_buy_share"].reindex(df.index) if m is not None and "taker_buy_share" in m else pd.Series(float("nan"), index=df.index)
        no |= df["taker_buy_volume"].isna() & stima.isna()
    ix = pd.DatetimeIndex(df.index[no.to_numpy()]).normalize()
    return ix[ix <= pd.DatetimeIndex(df.index).normalize().max() - pd.Timedelta(days=VUOTI_DA)]


def _conseguenza(k: str, giorni: list[str]) -> str:
    if k == "spot" and any(pd.Timestamp(x).dayofweek == 6 for x in giorni):
        return ": manca una domenica, la decisione di quella settimana può essere saltata"
    return ": finché manca, i segnali di W3.2 possono restare spenti" if k in ("perp", "funding") else ""


def gaps(d: dict, names=CRITICAL, days: int = GAP_DAYS) -> dict[str, list[str]]:
    """{fonte: [giorni mancanti o vuoti]} negli ultimi `days` giorni fino all'ultimo giorno presente. Fonte assente o vuota: niente
    (la segnalano gli avvisi "fonte non disponibile" e "dati vecchi")."""
    out = {}
    for k in names:
        df = (d or {}).get(k)
        if df is None or not len(df):
            continue
        ix = pd.DatetimeIndex(df.index).normalize()
        last = ix.max()
        want = pd.date_range(max(ix.min(), last - pd.Timedelta(days=days)), last, freq="D")
        miss = want.difference(ix).union(want.intersection(_vuoti(d, k)))
        if len(miss):
            out[k] = [str(x.date()) for x in miss]
    return out


def trades_sig(wcur: dict | None) -> dict[str, list]:
    """Firma dei trade della simulazione: {segnale: [lato, ingresso, uscita, motivo]} (uscita e motivo None se aperto)."""
    out = {}
    for t in ((wcur or {}).get("history") or {}).get("trades", []):
        is_open = t.get("reason") == "open" or not t.get("exit")
        out[str(t.get("signal"))] = [t.get("side"), t.get("entry"), None if is_open else t.get("exit"),
                                     None if is_open else t.get("reason")]
    return out


def history_changes(prev: dict, cur: dict, rif=None) -> list[str]:
    """Trade già visti che non sono più uguali. Un trade aperto che si chiude e un trade nuovo sono normali. `rif` = giorno
    del messaggio per la regola delle date (_g)."""
    out = []
    for sig, p in sorted((prev or {}).items()):
        c = cur.get(sig)
        if c is None:
            out.append(f"trade con segnale del {_g(sig, rif)} ({str(p[0] or '').upper()}) non più presente nello storico")
        elif list(c[:2]) != list(p[:2]):
            out.append(f"trade con segnale del {_g(sig, rif)}: era {str(p[0] or '').upper()} con ingresso {_g(p[1], rif)}, ora {str(c[0] or '').upper()} con ingresso {_g(c[1], rif)}")
        elif p[2] is not None and list(c[2:]) != list(p[2:]):
            out.append(f"trade con segnale del {_g(sig, rif)}: uscita {_g(p[2], rif)} ({_why(p[3])}) diventata "
                       f"{_g(c[2], rif) if c[2] else 'aperto'}" + (f" ({_why(c[3])})" if c[3] else ""))
    return out


def prov_changes(prov: dict | None) -> list[dict]:
    return [r for r in (prov or {}).get("last") or [] if r.get("changed") in (True, "True")]


def format_alert(lines: list[str], asset: str = "BTC") -> str:
    from . import telegram as tg
    return tg.msg(tg.head("⚠️", asset, "Dati da verificare prima della prossima decisione"),
                  *[f"• {tg.esc(x)}" for x in lines], "Nessuna azione automatica.")


def update(d: dict, wcur: dict | None, prov: dict | None, st: dict, send=None, asset: str = "BTC") -> dict:
    """Esegue i controlli, avvisa una volta per evento e ritorna {"problems": [...], "gaps": {...}, "history": [...]}.
    Altri asset di W3.2 (ETH): buchi nelle loro fonti (spot, perp, funding) e storico riscritto, chiave st["coherence_eth"]."""
    cs = st.setdefault("coherence" if asset == "BTC" else f"coherence_{asset.lower()}", {})
    sent = list(cs.get("sent", []))
    events: list[tuple[str | None, str]] = []          # (marker o None, riga del messaggio)
    g = gaps(d) if asset == "BTC" else gaps(d, names=("spot", "perp", "funding"))
    from .telegram import nome_fonte
    rif = (wcur or {}).get("date") or max((str(pd.DatetimeIndex(v.index).max().date()) for v in (d or {}).values()
                                          if v is not None and len(v)), default=None)   # giorno dei dati: regola delle date
    # buchi già detti: i giorni mancanti annunciati, fonte per fonte (cs["gaps"]). Prima il marcatore era il primo giorno
    # mancante: quando usciva dalla finestra di GAP_DAYS giorni la chiave cambiava e lo stesso buco si riannunciava, mentre un
    # buco nuovo dopo uno già detto passava in silenzio. I marcatori vecchi ("gap:fonte:giorno" in "sent") valgono per i
    # giorni mancanti in quel momento
    told = {k: list(v) for k, v in (cs.get("gaps") or {}).items()}
    for k, miss in g.items():
        if k not in told and f"gap:{k}:{miss[0]}" in sent:
            told[k] = list(miss)
    gap_new = {k: [x for x in miss if x not in told.get(k, [])] for k, miss in g.items()}
    for k, miss in g.items():
        n = len(miss)
        events.append((f"gapday:{k}" if gap_new[k] else f"gapold:{k}",
                       f"fonte {nome_fonte(k)}: {n} giorn{'o' if n == 1 else 'i'} mancant{'e' if n == 1 else 'i'} negli ultimi {GAP_DAYS} "
                       f"({', '.join(_gm(x) for x in miss[-5:])}{'; i più recenti' if n > 5 else ''}){_conseguenza(k, miss)}"))
    sig = trades_sig(wcur)
    hist = history_changes(cs.get("trades") or {}, sig, rif) if wcur else []
    events += [(None, "storico W3.2 riscritto · " + x) for x in hist]
    for r in prov_changes(prov):
        events.append((f"prov:{r.get('date')}", f"decisione del {_g(r.get('date'), rif)}: con i dati provvisori "
                       f"«{r.get('decision_p')}», con i definitivi «{r.get('decision_d')}»"))
    new = [(m, line) for m, line in events
           if m is None or (m.startswith("gapday:") or (not m.startswith("gapold:") and m not in sent))]
    confirmed = True
    if new:
        if send is None:
            from .telegram import send
        confirmed = bool(send(format_alert([line for _, line in new], asset)))
        if confirmed:
            cs["sent"] = (sent + [m for m, _ in new if m and not m.startswith("gap")])[-40:]
            told = {k: list(miss) for k, miss in g.items()}
            print(f"[coherence] avviso inviato: {len(new)} eventi")
        else:
            print("[coherence] avviso non confermato da Telegram: si riprova al prossimo giro")
    # giorni annunciati ancora mancanti (quelli tornati o usciti dalla finestra si tolgono); con l'invio fallito restano i vecchi
    cs["gaps"] = {k: [x for x in told.get(k, []) if x in miss] for k, miss in g.items() if told.get(k)}
    if wcur and (confirmed or not hist):                # storico di riferimento: si aggiorna solo dopo aver avvisato
        cs["trades"] = sig
    problems = [line for _, line in events]
    print(f"[coherence] buchi {sum(len(v) for v in g.values())}, storico riscritto {len(hist)}, "
          f"decisioni cambiate {len(prov_changes(prov))}")
    return {"problems": problems, "gaps": g, "history": hist}
