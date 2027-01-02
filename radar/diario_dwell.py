"""Diario delle operazioni Dwell su BTC (01/01/2027, richiesta dell'utente: «Dimmi performance e lista di tutte operazioni. Teniamo diario»).

Legge i due registri di carta che restano per sempre nel ramo, data/infraday.json (dal 26/12/2026) e data/rottura.json (dal 02/01/2027), e li mette in un elenco unico con il conto
«insieme»: due ordini separati sullo stesso conto da 60.000 $, rischio 0,5% ciascuno, posizione calcolata sul conto all'entrata. Il 2026 è backtest (radar/diario_2026.json, 49
operazioni, research/dwell_2026/diario.py sul ramo di ricerca). Solo lettura: non decide, non avvisa, non scrive."""
from __future__ import annotations
import json
from pathlib import Path
from .infraday import CAPITALE, DURATA, FILE as F_INF, M, STOP
from .rottura import FILE as F_ROT, RIF

STORICO = Path(__file__).with_name("diario_2026.json")      # [entrata ms, uscita ms, 0 Infraday | 1 Rottura, verso, prezzo, risultato %, rischio allo stop %, o obiettivo | s stop | t tempo]


def conto(ops: list[dict]) -> tuple[float, float]:
    """(conto finale, calo massimo alle chiusure) con le operazioni {entrata, uscita, r, quota}: la posizione si misura sul conto al momento dell'entrata."""
    ev = sorted([(o["entrata"], 1, i) for i, o in enumerate(ops)] + [(o["uscita"], 0, i) for i, o in enumerate(ops)]); c = p = CAPITALE; n: dict[int, float] = {}; calo = 0.0
    for _, entra, i in ev:
        if entra: n[i] = c * ops[i]["quota"]
        else: c += n[i] * ops[i]["r"]; p = max(p, c); calo = max(calo, 1 - c / p)
    return c, calo


def sunto(ops: list[dict]) -> list:
    """[operazioni, in utile, conto $, calo %]"""
    c, k = conto(ops); return [len(ops), sum(o["r"] > 0 for o in ops), round(c), round(100 * k, 1)]


def riga(o: dict, k: int) -> list: return [o["entrata"], o["uscita"], k, o["d"], round(o["px"]), round(100 * o["r"], 2), o["perche"][0]]


def aperta(o: dict, k: int) -> list:
    """[entrata, None, regola, verso, prezzo, obiettivo, stop, scadenza]: dove chiude l'operazione aperta (01/01/2027, l'utente: «che strategia di chiusura hai?»)."""
    return [o["entrata"], None, k, o["d"], round(o["px"]), round(o["px"] * (1 + o["d"] * o["ob"])), round(o["px"] * (1 - o["d"] * o.get("stop", STOP))), o["entrata"] + DURATA * M]


def giro(data_dir) -> dict:
    vivi, avvii, aperte, px = [], [], [], (0, None)
    for k, f in enumerate((F_INF, F_ROT)):
        st = json.loads((Path(data_dir) / f).read_text(encoding="utf-8")); avvii.append(st["avvio"]); vivi.append(st["chiuse"]); o = st["aperta"]      # registro mancante o illeggibile = blocco assente, mai un diario a metà
        if o: aperte.append(aperta(o, k))
        if st.get("px"): px = max(px, (st["visto"], st["px"]))
    tutte = sorted([riga(o, k) for k, C in enumerate(vivi) for o in C], key=lambda x: -x[1])
    return {"avvii": avvii, "prezzo": px[1], "aperte": aperte, "chiuse": tutte, "vivo": {"infraday": sunto(vivi[0]), "rottura": sunto(vivi[1]), "insieme": sunto(vivi[0] + vivi[1])}, "storico": [x[:6] + [x[7]] for x in json.loads(STORICO.read_text(encoding="utf-8"))][::-1], "rif": RIF}
