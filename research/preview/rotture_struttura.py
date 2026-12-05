"""Dopo la rottura di un supporto di STRUTTURA (radar/livelli.struttura, la mappa del tool dal 05/12/2026): quanto scende ancora il
prezzo e quanto spesso rientra. Stesso metodo dello studio precedente (research/livelli_import/LIVELLI_BTC.md, sezione 4, tabella
rotture.csv), cambia solo la fonte dei livelli:
- rottura = chiusura giornaliera sotto il prezzo del livello, con la chiusura del giorno prima sopra; i livelli del giorno t sono
  quelli di livelli.struttura calcolati con i soli dati fino a t-1 sul prezzo di chiusura di t-1 (nessun dato futuro);
- ext14 = minimo dei 14 giorni dopo (minimi giornalieri t+1..t+14) rispetto alla chiusura della rottura;
- rientro5 = almeno una chiusura sopra il livello nei 5 giorni dopo;
- riferimento = giorni con calo giornaliero oltre il 6% senza rottura di un supporto di struttura (stesso ext14).
Differenze dichiarate rispetto allo studio precedente: i livelli di struttura non spariscono dopo la rottura (cambiano ruolo),
quindi un caso per giorno (il supporto rotto più vicino al prezzo del giorno prima) e nessun nuovo caso nei 14 giorni dopo un caso
già contato (finestre che non si sovrappongono). Dati: data/spot.csv del tool (Binance spot dal 09/2019), casi dal 01/01/2020.
Uscita: research/preview/rotture_struttura.json (letto dai test per la nota di radar/livelli.py).
Uso: python3 research/preview/rotture_struttura.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from radar import livelli  # noqa: E402
from radar.data import load_all  # noqa: E402

DAL, H, R, CALO = "2020-01-01", 14, 5, -0.06


def main() -> None:
    d = load_all()["spot"][["open", "high", "low", "close"]].dropna().sort_index()
    c, lo, idx = d["close"].to_numpy(float), d["low"].to_numpy(float), d.index
    casi, rotti_giorno, ultimo = [], set(), None
    for i in range(1, len(d) - H):
        if idx[i] < pd.Timestamp(DAL):
            continue
        px = c[i - 1]
        sup = [z for z in livelli.struttura(d.iloc[:i], px) if z["tipo"] == "supporto"]
        rotti = [z for z in sup if c[i] < z["prezzo"] <= px]
        if not rotti:
            continue
        rotti_giorno.add(i)
        if ultimo is not None and i - ultimo <= H:
            continue
        z = max(rotti, key=lambda q: q["prezzo"])
        ultimo = i
        casi.append({"data": str(idx[i].date()), "livello": round(z["prezzo"], 2), "giorno": c[i] / c[i - 1] - 1,
                     "sotto_livello": c[i] / z["prezzo"] - 1, "ext14": lo[i + 1:i + 1 + H].min() / c[i] - 1,
                     "rientro5": bool((c[i + 1:i + 1 + R] > z["prezzo"]).any())})
    rif = [lo[i + 1:i + 1 + H].min() / c[i] - 1 for i in range(1, len(d) - H)
           if idx[i] >= pd.Timestamp(DAL) and c[i] / c[i - 1] - 1 < CALO and i not in rotti_giorno]
    n, rie = len(casi), sum(x["rientro5"] for x in casi)
    out = {"source": "research/preview/rotture_struttura.py: supporti di struttura (radar/livelli.struttura) su data/spot.csv, casi dal "
                     f"{pd.Timestamp(DAL).strftime('%d/%m/%Y')} al {casi[-1]['data'] if casi else '-'}; metodo di LIVELLI_BTC.md sezione 4, "
                     "un caso per giorno e finestre di 14 giorni non sovrapposte.",
           "casi": n, "dal": casi[0]["data"][:4] if casi else None,
           "ext14_mediana_pct": round(float(np.median([x["ext14"] for x in casi])) * 100, 1),
           "rientro5": int(rie),
           "rif_calo6_casi": len(rif), "rif_calo6_ext14_mediana_pct": round(float(np.median(rif)) * 100, 1),
           "eventi": [{**x, **{k: round(x[k], 4) for k in ("giorno", "sotto_livello", "ext14")}} for x in casi]}
    (HERE / "rotture_struttura.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print({k: v for k, v in out.items() if k != "eventi"})


if __name__ == "__main__":
    main()
