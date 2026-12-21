"""premi · PIANO DI ACCUMULO in BTC (solo descrittivo, nessun test). Funzioni pure.

Ogni piano riceve gli stessi 100 $ ogni lunedì. Cambia solo QUANDO il denaro ricevuto diventa BTC; quello fermo rende la liquidità.
  semplice   : 100 $ in BTC ogni lunedì.
  doppio200  : 75 $ a settimana sopra la media a 200 settimane; 150 $ sotto, finché la riserva accumulata basta (poi 100 $).
  fermo40    : niente acquisti sotto la media a 40 settimane; alla prima chiusura settimanale sopra investe tutto l'accumulato.
Segnale = chiusura di domenica, acquisto all'apertura di lunedì. Costo 0,15% su ogni acquisto (commissione + slittamento).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

COSTO = 0.0015
PIANI = ("semplice", "doppio200", "fermo40")


def settimanale(f: pd.DataFrame) -> pd.DataFrame:
    """Per ogni lunedì: apertura, chiusura della domenica prima, medie a 40 e 200 settimane di chiusure domenicali."""
    dom = f["close"][f.index.day_of_week == 6]
    d = pd.DataFrame({"dom": dom, "s40": dom.rolling(40).mean(), "s200": dom.rolling(200).mean()})
    d.index = d.index + pd.Timedelta(days=1)
    d["open"] = f["open"].reindex(d.index)
    return d.dropna(subset=["open"])


def piano(w: pd.DataFrame, rf: pd.Series, nome: str) -> dict:
    """w: righe dei lunedì del piano, più l'ultima riga usata solo per valutare. Ritorna valori settimanali e versato."""
    o, dom, s40, s200 = (w[c].to_numpy(float) for c in ("open", "dom", "s40", "s200"))
    r = rf.reindex(w.index).to_numpy(float)
    q = cassa = vers = 0.0; val, ver = [], []
    for k in range(len(w)):
        cassa *= 1 + r[k] * 7 / 365 if k else 1.0
        val.append(q * o[k] + cassa); ver.append(vers)          # prima del versamento
        if k == len(w) - 1:
            break
        cassa += 100; vers += 100
        if nome == "semplice": x = cassa
        elif nome == "doppio200": x = min(cassa, 150.0) if dom[k] < s200[k] else 75.0
        else: x = 0.0 if dom[k] < s40[k] else cassa
        q += x * (1 - COSTO) / o[k]; cassa -= x
    return dict(val=np.array(val), ver=np.array(ver), btc=q, cassa=cassa)


def irr(n: int, finale: float, rata: float = 100.0) -> float:
    """Tasso interno annuo di n versamenti settimanali uguali con valore finale una settimana dopo l'ultimo."""
    k = np.arange(n, 0, -1)
    a, b = -0.2, 0.2                                             # tasso settimanale
    for _ in range(100):
        m = (a + b) / 2
        a, b = (a, m) if (rata * (1 + m) ** k).sum() > finale else (m, b)
    return float((1 + (a + b) / 2) ** (365.25 / 7) - 1)


def sintesi(p: dict) -> dict:
    v, u = p["val"][1:], p["ver"][1:]
    n = len(v)
    return dict(settimane=n, versato=float(u[-1]), finale=round(float(v[-1])), multiplo=round(float(v[-1] / u[-1]), 3),
                tir=round(100 * irr(n, float(v[-1])), 1), calo_su_versato=round(100 * float(min(0.0, (v / u - 1)[8:].min())), 1),
                sett_sotto=round(100 * float((v < u).mean()), 1))


def tutti(w: pd.DataFrame, rf: pd.Series, da: str, durata: int | None = None, min_sett: int = 104) -> pd.DataFrame:
    """Tutti gli inizi mensili (primo lunedì del mese) da `da`: fino alla fine dei dati, oppure per `durata` settimane."""
    x = w[w.index >= da]
    ini = [g.index[0] for _, g in x.groupby(x.index.to_period("M"))]
    out = []
    for t in ini:
        k = w.index.get_loc(t); fine = len(w) if durata is None else k + durata + 1
        if fine > len(w) or fine - k - 1 < min_sett:
            continue
        for nome in PIANI:
            out.append(dict(inizio=str(t.date()), piano=nome, **sintesi(piano(w.iloc[k:fine], rf, nome))))
    return pd.DataFrame(out)
