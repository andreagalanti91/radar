"""Allarme strategia di W3.2: un solo messaggio Telegram a due livelli (stato/BOT-STATI.md, C1, approvato il 05/12/2026).

Unisce i due avvisi di prima, che potevano arrivare insieme per lo stesso calo:
  livello 1 «attenzione»          soglie di radar/guard.py: conto del modello −15% dal massimo dal vivo, 2 stop di fila in perdita;
  livello 2 «fuori dal backtest»  limiti storici di radar/limiti.py: calo, perdite di fila o singola operazione oltre il peggiore
                                  dello storico, sul conto del modello e sulle operazioni vere del diario.
Soglie, eventi e marcatori sono quelli dei due moduli e non cambiano (st["guard"], st["guard_eth"], st["limiti"]): chi ha già
ricevuto un avviso non lo riceve di nuovo. Un messaggio per asset e per giro con gli eventi nuovi; il livello è 2 se c'è un
evento nuovo dei limiti o se i limiti sono già superati (anche quando l'evento nuovo è solo delle soglie d'attenzione: chi è
già fuori dal backtest non torna ad «attenzione»), altrimenti 1; i marcatori si scrivono solo se Telegram conferma. Solo avviso: segnali, stop, posizione e capitale non cambiano.
"""
from __future__ import annotations

from . import guard, limiti
from . import telegram as tg

ASSETS = ("BTC", "ETH")
LEVEL = {1: "attenzione", 2: "fuori dal backtest"}


def _cap(x: str) -> str:
    return x[:1].upper() + x[1:]


DD_MODELLO = "Calo del conto del modello dal massimo"   # inizio della riga del calo in limiti.model_check


def _facts(level: int, g: dict | None, lim: dict | None) -> list[str]:
    """Righe dei fatti, una per fatto (INCOERENZE.md, voce 3): al livello 2 lo stesso calo del conto del modello (stesso
    valore e stesso massimo nei due controlli) non si ripete con due nomi, la riga dei limiti porta anche la soglia
    d'attenzione; «equity» delle soglie si legge «calo del conto del modello». Solo testo: eventi e marcatori invariati."""
    g = g or {}
    lw = list((lim or {}).get("why") or []) if level == 2 else []
    m = (lim or {}).get("model") or {}
    out = []
    for x in g.get("why") or []:
        if x.startswith("equity "):
            same = (level == 2 and m.get("dd_pct") is not None and g.get("dd_pct") is not None
                    and round(m["dd_pct"], 1) == round(g["dd_pct"], 1) and m.get("peak_date") == g.get("peak_date")
                    and any(y.startswith(DD_MODELLO) for y in lw))
            if same:
                soglia = f" (soglia {guard._pct(guard.DD_ALARM, 0)}, peggiore storico"
                lw = [y.replace(" (peggiore storico", soglia, 1) if y.startswith(DD_MODELLO) else y for y in lw]
                continue
            x = "calo del conto del modello " + x[len("equity "):]
        out.append(_cap(x))
    return lw + out


def format_alarm(asset: str, level: int, g: dict | None, lim: dict | None, rif=None) -> str:
    """Riga 1 = asset e livello; poi i fatti (prima quelli del livello più alto), il consiglio e i dettagli richiudibili.
    `rif` = giorno del messaggio: date con la regola comune (telegram.anni_brevi: l'anno solo oltre 6 mesi), le stesse per
    tutte le date del messaggio; senza `rif` tutte con l'anno, come prima. Solo testo."""
    L = (lim or {}).get("limits") or limiti.LIMITS[asset]
    lines = _facts(level, g, lim)
    soglie = f"conto {guard._pct(guard.DD_ALARM, 0)} dal massimo, {guard.STOPS_ALARM} stop di fila in perdita"
    storici = (f"calo {limiti._pc(L['dd_pct'])} · perdite di fila {L['losses']} · peggiore operazione {limiti._pc(L['trade_pct'])}")
    S = (lim or {}).get("soglie") or limiti.SOGLIE[asset]
    soglie2 = f"calo {limiti._pc(S['dd_pct'])} · perdite di fila {S['losses']} · una operazione {limiti._pc(S['trade_pct'])}"
    if level == 2:
        det = [f"Livello 2 di 2. Non è un ordine: la strategia sta uscendo dai suoi limiti storici ({tg.esc(L['src'])}); "
               "rivedere con calma.",
               f"Conto del modello: W3.2 dal 2021 a 1x; operazioni vere: diario del bot dal {limiti._dm((lim or {}).get('since'))}. "
               f"Livello 1 (attenzione): {soglie}."]
    else:
        det = [f"Livello 1 di 2. Soglie di attenzione: {soglie}, sullo storico dal vivo dal {guard._gma((g or {}).get('since'))}.",
               f"Livello 2 (fuori dal backtest): oltre {soglie2}."]
    if rif is not None:
        lines = [tg.anni_brevi(x, rif) for x in lines]
        det = [tg.anni_brevi(x, rif) for x in det]
    return tg.msg(tg.head("🚨", asset, f"Allarme strategia: {LEVEL[level]}"),
                  *[f"• {tg.esc(x)}" for x in lines],
                  f"Soglie dell'avviso: {tg.esc(soglie2)}" if level == 2 else None,
                  f"Peggiore storico: {tg.esc(storici)}" if level == 2 else None,
                  "Consigliato: revisione e rischio dimezzato (decidi tu).",
                  tg.details(*det, "Nessuna azione automatica: segnali, stop, posizione e capitale non cambiano."),
                  tg.foot())


def _soft(label: str, fn, errori: list):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001   un controllo rotto non ferma l'altro né il giro
        print(f"[allarme] {label} non calcolato: {e!r}")
        errori.append(label)   # va nella riga di salute (cli.daily): senza, il riepilogo diceva «Sistema ok» (A3, 22/12/2026)
        return None, []


def update(curs: dict, st: dict, journal: dict | None = None, send=None) -> dict:
    """curs = {"BTC": weekly.evaluate(...), "ETH": ...}. Restituisce {"guard": stato BTC, "guard_eth": stato ETH,
    "limiti": {asset: stato per la pagina}, "errori": [controlli non riusciti]} (None / assente se non calcolato)."""
    if send is None:
        send = tg.send
    out: dict = {"guard": None, "guard_eth": None, "limiti": {}, "errori": []}
    for a in ASSETS:
        w = (curs or {}).get(a)
        if not w:
            continue
        # il diario conta per l'avvio dal vivo di BTC (guard) e per le operazioni vere di ogni asset (limiti), come prima
        g, new_g = _soft(f"soglie d'attenzione {a}", lambda: guard.check(w, st, journal if a == "BTC" else None, a), out["errori"])
        lim, new_l = _soft(f"limiti del backtest {a}", lambda: limiti.check(w, a, st, journal), out["errori"])
        out[guard.state_key(a)] = g
        if lim:
            out["limiti"][a] = limiti.view(lim)
        if not (new_g or new_l):
            continue
        level = 2 if new_l or (lim is not None and not lim.get("inside", True)) else 1
        if send(format_alarm(a, level, g, lim, w.get("date"))):   # date con la regola comune, riferite al giorno dei dati
            if new_g:
                guard.mark(st, a, new_g)
            if new_l:
                limiti.mark(st, a, new_l)
            print(f"[allarme] {a} livello {level} inviato: {new_g + new_l}")
        else:
            print(f"[allarme] {a} avviso non confermato da Telegram: si riprova al prossimo giro")
    return out
