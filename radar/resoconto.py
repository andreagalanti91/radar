"""Resoconto del lunedì nel formato dei messaggi di W3.2 (stato/BOT-STATI.md, C3, 05/12/2026).

Sostituisce il vecchio testo libero «RADAR SIGNAL BTC · Settimana» (scritto per W2/W3.1): una riga con l'azione del lunedì, BTC
ed ETH come nel riepilogo "Oggi", una riga per lo Scanner e una per i registri sulla carta (Scommesse, Short emergenti, TRX),
lo storico dal 2021 nei dettagli. Legge solo file locali (cache di data/ e registri): nessuna rete, nessun calcolo nuovo,
nessuna regola di W3.2 toccata. Non è nel giro orario: lo lancia l'attività pianificata del lunedì (deploy/RESOCONTO-SETTIMANALE.md).

Uso: python3 -m radar.resoconto            stampa il testo (nessun invio)
     python3 -m radar.resoconto --invia    lo invia anche su Telegram, solo se TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID sono già
                                           nell'ambiente (telegram.send; altrimenti resta stampato)
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from . import telegram as tg
from .data import DATA_DIR

FILES = {"scanner": "scanner.json", "scommesse": "scommesse_carta.json", "emergenti_carta": "emergenti_carta.json",
         "trx_carta": "trx_carta.json"}


def carica(data_dir=DATA_DIR) -> dict:
    """Stato di W3.2 su BTC ed ETH dalle cache di data/ e registri salvati dall'ultimo giro. Quello che manca resta assente."""
    from . import weekly
    from .data import load_all, load_asset
    from .features import build_features
    rep: dict = {}
    for key, asset in (("weekly", "BTC"), ("weekly_eth", "ETH")):
        try:
            rep[key] = weekly.evaluate(build_features(load_all() if asset == "BTC" else load_asset(asset)), asset=asset)
        except Exception as e:  # noqa: BLE001
            print(f"[resoconto] W3.2 {asset} non calcolato: {e!r}")
    for key, name in FILES.items():
        try:
            rep[key] = json.loads((data_dir / name).read_text())
        except Exception as e:  # noqa: BLE001
            print(f"[resoconto] {name} non letto: {e!r}")
    return rep


def _domenica(today) -> pd.Timestamp:
    d = pd.Timestamp(today).normalize()
    return d - pd.Timedelta(days=(d.dayofweek + 1) % 7)


def _n(n: int, uno: str, molti: str) -> str:
    return f"{n} {uno if n == 1 else molti}"


def _usd2(x: float) -> str:
    """Dollari con segno, centesimi solo sotto i 100 $ (regola comune dei dollari, telegram.usd_c)."""
    return tg.usd_c(x, sign=True)


def _scanner(sc: dict | None) -> str:
    if not sc or not sc.get("conteggi"):
        return "Scanner: non disponibile"
    c = sc["conteggi"]
    out = f"Scanner ({tg.dm(sc.get('settimana'))}): {c.get('long', 0)} long · {c.get('short', 0)} short · {c.get('flat', 0)} fuori"
    for lab, k in (("nuovi", "nuovi"), ("usciti", "uscite")):
        v = [str(x) for x in sc.get(k) or []]
        if v:
            out += f" · {lab}: {', '.join(v[:6])}{'…' if len(v) > 6 else ''}"
    return tg.esc(out + (" (provvisorio)" if sc.get("provvisorio") else ""))


def _carta(rep: dict) -> list[str]:
    """Una voce per registro sulla carta presente: Scommesse, Short emergenti, TRX. Mai numeri inventati."""
    out = []
    sm = rep.get("scommesse")
    if sm and isinstance(sm.get("operazioni"), list):
        vive = [o for o in sm["operazioni"] if o.get("stato") in ("aperta", "chiusa")]
        ap = sum(o["stato"] == "aperta" for o in vive)
        tot = sum(o.get("pnl_usd") or 0 for o in vive)
        out.append(f"Scommesse {_usd2(tot)} ({_n(ap, 'aperta', 'aperte')}, {_n(len(vive) - ap, 'chiusa', 'chiuse')})")
    em = rep.get("emergenti_carta")
    if em and em.get("rendimento") is not None:
        ap = len(em.get("posizioni") or [])
        out.append(f"Short emergenti {tg.pc(em['rendimento'], 1)} ({_n(ap, 'aperta', 'aperte')}, "
                   f"{_n(int(em.get('n_chiuse') or 0), 'chiusa', 'chiuse')})")
    tx = rep.get("trx_carta")
    if tx and tx.get("stato"):
        lato = (tx["stato"] or {}).get("lato")
        cap, ora = tx.get("capitale"), tx.get("capitale_ora")
        res = f" {tg.pc((ora / cap - 1) * 100, 1)}" if cap and ora is not None else ""
        out.append(f"TRX {'nessuna posizione' if lato in (None, 'flat') else tg.side_up(lato)}{res}")
    return out


def _storico(a: str, w: dict | None) -> str | None:
    h = (w or {}).get("history") or {}
    m = h.get("m1") or {}
    if not m or h.get("final_10k_1x") is None:
        return None
    return (f"{a} dal 2021: {tg.usd(10000)} → {tg.usd(h['final_10k_1x'])} · {m.get('n')} operazioni · "
            f"{tg.num(m.get('win_rate') or 0, 0)}% vinte · calo massimo {tg.pc(m.get('max_dd_pct') or 0, 1)}")


def build(rep: dict | None, today=None) -> str:
    """Testo HTML del resoconto. Mai eccezioni sui dati mancanti: quello che manca si dice."""
    rep = rep or {}
    wk, eth = rep.get("weekly"), rep.get("weekly_eth")
    today = today or pd.Timestamp.now("UTC").date()
    if not wk and not eth:
        return tg.msg(tg.head("📋", None, "Settimana · dati non disponibili"),
                      "W3.2 non calcolato su BTC né su ETH: nessun resoconto. Controlla l'ultimo giro.", tg.foot())
    lines, states = [], []
    if wk:
        bl, st = tg._btc_lines({}, wk, today)   # di lunedì: «oggi all'apertura (00:00 UTC)»
        lines += bl
        states.append(("BTC", st, wk.get("side")))
    else:
        lines.append("⚪ <b>BTC</b>: non calcolato")
    if eth:
        el, st = tg._asset_lines(eth, today)
        lines += el
        states.append((eth.get("asset") or "ETH", st, eth.get("side")))
    else:
        lines.append("⚪ <b>ETH</b>: non calcolato")
    lines.append(_scanner(rep.get("scanner")))
    carta = _carta(rep)
    if carta:
        lines.append(tg.esc("Sulla carta: " + " · ".join(carta)))
    data_day = (wk or eth or {}).get("date")
    dom = _domenica(today)
    if data_day and pd.Timestamp(data_day) < dom:   # cache non aggiornata: il resoconto non descrive la settimana appena chiusa
        lines.insert(0, f"⚠️ Dati fermi al {tg.dm(data_day)}: non arrivano alla chiusura di {tg.gdm(dom)}")
    det = [tg.esc(x) for x in (_storico("BTC", wk), _storico("ETH", eth)) if x]
    det.append((f"Prezzi alla chiusura del {tg.dm(data_day)}. " if data_day else "")
               + "Scanner e registri sulla carta: solo informativi, nessun capitale. Decide W3.2.")
    return tg.msg(tg.head("📋", None, f"Settimana chiusa {tg.gdm(dom)} · {tg._todo(states, today)}"),
                  *lines, tg.details(*det), tg.foot())


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    text = build(carica())
    print(text)
    if "--invia" in argv:
        print("[resoconto] inviato su Telegram" if tg.send(text) else "[resoconto] non inviato (segreti assenti o errore): resta qui sopra")


if __name__ == "__main__":
    main()
