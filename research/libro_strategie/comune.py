"""Libro delle strategie · parti comuni. Ogni raccoglitore ricalcola una strategia dal suo motore e salva curva giornaliera in $ (partenza 10.000) e operazioni in $.
Controlli: somma dei guadagni = saldo finale − 10.000; saldo finale = quello già pubblicato nello studio."""
import os, sys, pickle, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); QUI = Path(__file__).resolve().parent; RIC = QUI.parent; ROOT = RIC.parent; sys.path[:0] = [str(ROOT)]
FUORI = Path(os.environ["LIBRO"]); K0 = 10000.0; T = pd.Timestamp
COL = ["Moneta", "Lato", "Entrata", "Uscita", "Prezzo entrata", "Prezzo uscita", "Importo $", "Guadagno $", "Motivo uscita"]
MOT = {"ema": "chiusura oltre la media a 21 settimane", "dist": "distribuzione", "trail": "stop che segue il prezzo", "stop": "stop iniziale", "open": "ancora aperta", "end": "ancora aperta", None: "ancora aperta"}


def op(moneta, lato, entra, esce, pin, pout, importo, usd, motivo): return dict(zip(COL, (moneta, "Long" if lato in (1, "long", "Long") else "Short" if lato in (-1, "short", "Short") else lato, T(entra), None if esce is None else T(esce), pin, pout, importo, usd, motivo)))


def salva(id, nome, gruppo, regole, curva, ops=None, atteso=None, tolleranza=1.0, nota="", quadra=True):
    c = curva.dropna().astype(float); c.index = pd.to_datetime(c.index); fin = float(c.iloc[-1]); o = None
    if ops is not None: o = pd.DataFrame(ops, columns=COL).sort_values(["Entrata", "Moneta"], kind="stable").reset_index(drop=True)
    sc = None if o is None or not quadra else float(o["Guadagno $"].sum()) - (fin - K0)
    ok = (atteso is None or min(abs(fin - atteso), abs(fin / float(c.iloc[0]) * K0 - atteso)) <= tolleranza) and (sc is None or abs(sc) < max(2.0, 2e-4 * fin))
    print(f"{'ok ' if ok else 'NO '} {id:<14} finale {fin:>10.0f} pubblicato {atteso if atteso is not None else '—'} | operazioni {0 if o is None else len(o)} scarto somma {'—' if sc is None else round(sc, 2)} | {c.index[0].date()} → {c.index[-1].date()}", flush=True)
    pickle.dump(dict(id=id, nome=nome, gruppo=gruppo, regole=regole, curva=c, ops=o, nota=nota, atteso=atteso, ok=ok), open(FUORI / f"{id}.pkl", "wb"))
