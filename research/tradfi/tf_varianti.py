"""TradFi · VARIANTI, CLASSI E COSTI (PREREG.md §4–§6). Tutto fissato prima di qualunque esito; nessuna scelta dipende dai dati.

Varianti primarie (test con p-value, Holm m = 8, PREREG §7):
  P  = W3.2 solo prezzo: regime SMA40/EMA20, ingresso EMA21, filtro F1 (MACD 8/21/5 nei trend ≥ 16 settimane), stop e trailing
       2,5 ATRw a cricchetto, uscita EMA21, rischio 25% allo stop; senza flusso e senza distribuzione.
  RS = P + forza relativa a 26 settimane contro il riferimento della classe (long solo se sopra, short solo se sotto).
  V  = P + pressione di volume (tf_engine.pressione_volume, 14 sedute, z su 180) al posto del flusso perp (> 0 long, < 0 short).
Vicini fissati (non sono test: servono al criterio K4): P: stop/trailing 2,0 e 3,0 ATRw, SMA 30 e 50; RS: 13 e 52 settimane;
V: finestre 7 e 28 sedute.
Confronti: B&H (compra e tieni) e T40 (tendenza banale: long 1x se la chiusura settimanale è sopra la SMA40, altrimenti fuori).
"""
from __future__ import annotations

from dataclasses import replace

import tf_engine as E

SVILUPPO = ("2000-01-01", "2017-12-31")
PROVA = ("2018-01-01", "2026-12-18")
DAL_2021 = ("2021-01-01", "2026-12-18")           # tabella per l'utente (descrittiva)
FETTE = (("2018-01-01", "2020-12-31"), ("2021-01-01", "2023-12-31"), ("2024-01-01", "2026-12-18"))   # descrittive

# costi per classe: commissione e slittamento per lato (0,05% + 0,05%), prestito annuo sugli short
COSTI = {
    "indice":  dict(fee_long=0.0005, fee_short=0.0005, slip=0.0005, prestito=0.005),
    "settore": dict(fee_long=0.0005, fee_short=0.0005, slip=0.0005, prestito=0.005),
    "energia": dict(fee_long=0.0005, fee_short=0.0005, slip=0.0005, prestito=0.0),
    "valuta":  dict(fee_long=0.0005, fee_short=0.0005, slip=0.0005, prestito=0.0),
    "azione":  dict(fee_long=0.0005, fee_short=0.0005, slip=0.0005, prestito=0.01),
    # perp HIP-3 (solo descrittivo): commissione taker prudente 0,09% (da verificare per dex), funding reale su long e short
    "hip3":    dict(fee_long=0.0009, fee_short=0.0009, slip=0.0005, prestito=0.0, funding_long=True),
}

# asset delle classi a storia lunga (tf_dati.LUNGHI). Esclusi per qualità PRIMA di ogni esito (DATI.md §3): WTI (prezzo
# negativo il 20/04/2020), gas Henry Hub (spot non negoziabile: 65 salti giornalieri oltre il 25%, buchi fino a 41 giorni).
CLASSI = {
    "indice": ["SPX", "OEX", "DJX"],
    "settore": [f"KF_{s}" for s in ("NoDur", "Durbl", "Manuf", "Enrgy", "Chems", "BusEq", "Telcm", "Utils", "Shops", "Hlth",
                                    "Money", "Other")],
    "energia": ["BRENT", "HEATOIL"],
    "valuta": ["EURUSD", "USDJPY", "GBPUSD", "USDCHF", "AUDUSD", "USDCAD"],
}
RIF_RS = {"settore": "KF_MKT", "azione": "KF_MKT"}   # RS sugli indici non si testa: OEX e DJX sono quasi l'S&P 500

BASE = E.Cfg(nome="P", sett="W-FRI", flusso=None, dist=False)


def cfg_classe(c: E.Cfg, classe: str, dividendo: float = 0.0) -> E.Cfg:
    return replace(c, **COSTI[classe], dividendo=dividendo)


def varianti() -> dict[str, E.Cfg]:
    """Nome → configurazione senza costi di classe (si aggiungono con cfg_classe)."""
    P = BASE
    RS = replace(P, nome="RS", rs_sett=26)
    V = replace(P, nome="V", flusso="vp14z")
    return {
        "P": P, "RS": RS, "V": V,
        "P_k20": replace(P, nome="P_k20", stop_k=2.0, trail_k=2.0), "P_k30": replace(P, nome="P_k30", stop_k=3.0, trail_k=3.0),
        "P_sma30": replace(P, nome="P_sma30", sma=30), "P_sma50": replace(P, nome="P_sma50", sma=50),
        "RS_13": replace(RS, nome="RS_13", rs_sett=13), "RS_52": replace(RS, nome="RS_52", rs_sett=52),
        "V_7": replace(V, nome="V_7", flusso="vp7z"), "V_28": replace(V, nome="V_28", flusso="vp28z"),
        "BH": replace(P, nome="BH", regola="bh"), "T40": replace(P, nome="T40", regola="sma"),
    }


VICINI = {"P": ["P_k20", "P_k30", "P_sma30", "P_sma50"], "RS": ["RS_13", "RS_52"], "V": ["V_7", "V_28"]}
VICINI_MIN = {"P": 3, "RS": 2, "V": 2}

# famiglia dei test (Holm m = 8): (variante, classe). La classe azioni gira solo con una fonte di prezzi (DATI.md §1.3);
# senza, i suoi 3 test restano nella famiglia con p = 1 (non respingono nulla e non allentano gli altri).
TEST = [("P", "indice"), ("P", "settore"), ("P", "energia"), ("P", "valuta"), ("P", "azione"),
        ("RS", "settore"), ("RS", "azione"), ("V", "azione")]
M_HOLM = len(TEST)
