"""uscite_ideali · VARIANTI PRIMARIE, VICINI E SENSIBILITÀ (PREREG.md §4). Fissate prima di qualsiasi rendimento.

Ogni voce: id → dict(fam, nome, regola, vicini [Regola, Regola], att (attivazione del placebo: guadagno in chiusura come
frazione, oppure ("R", m) = m volte la distanza dello stop iniziale), solo_principali (opzioni: solo BTC/ETH)).
Percentuali sul prezzo d'ingresso eseguito; quote della quantità iniziale; long e short a specchio.
"""
from __future__ import annotations

from dataclasses import replace

from ui_engine import Regola

M12, M8 = (12, 26, 9), (8, 21, 5)


def _v(fam, nome, regola, vicini, att, solo_principali=False):
    return dict(fam=fam, nome=nome, regola=replace(regola, nome=nome), vicini=[replace(r, nome=f"{nome} · vicino {k + 1}") for k, r in enumerate(vicini)],
                att=att, solo_principali=solo_principali)


def _tp(*x):
    return tuple(x)


def _tetto(scaglioni, quota=1.0):
    return (tuple(scaglioni), quota)


PRIMARIE = {
    # ------------------------------------------------------------------ A · già provate, rifatte sul nuovo universo
    "A01": _v("A", "A01 metà a +15% (base da battere)", Regola(tp=_tp((0.15, 0.5))),
              [Regola(tp=_tp((0.10, 0.5))), Regola(tp=_tp((0.20, 0.5)))], 0.15),
    "A02": _v("A", "A02 metà a +30%", Regola(tp=_tp((0.30, 0.5))),
              [Regola(tp=_tp((0.25, 0.5))), Regola(tp=_tp((0.40, 0.5)))], 0.30),
    "A03": _v("A", "A03 1/3 a +10% e 1/3 a +20% (F1-G1)", Regola(tp=_tp((0.10, 1 / 3), (0.20, 1 / 3))),
              [Regola(tp=_tp((0.075, 1 / 3), (0.15, 1 / 3))), Regola(tp=_tp((0.125, 1 / 3), (0.25, 1 / 3)))], 0.10),
    "A04": _v("A", "A04 tutto a +15%, rientro alla decisione settimanale", Regola(tp=_tp((0.15, 1.0))),
              [Regola(tp=_tp((0.125, 1.0))), Regola(tp=_tp((0.20, 1.0)))], 0.15),
    "A05": _v("A", "A05 scalini +30%/−10% (F2 scelto in IS)", Regola(scal=(0.30, 0.10, 0.10)),
              [Regola(scal=(0.30, 0.15, 0.10)), Regola(scal=(0.20, 0.10, 0.10))], 0.30),
    "A06": _v("A", "A06 scalini +20%/−15% (esempio)", Regola(scal=(0.20, 0.15, 0.10)),
              [Regola(scal=(0.20, 0.10, 0.10)), Regola(scal=(0.30, 0.15, 0.10))], 0.20),
    "A07": _v("A", "A07 F3-M50 del registro (con stop −20%)", Regola(sl=0.20, tetto=_tetto([(0.15, 0.5)], 0.5)),
              [Regola(sl=0.20, tetto=_tetto([(0.15, 0.6)], 0.5)), Regola(sl=0.20, tetto=_tetto([(0.15, 0.4)], 0.5))], 0.15),
    "A08": _v("A", "A08 META-30G del registro", Regola(cal=(0.15, 30, 0.5)),
              [Regola(cal=(0.15, 14, 0.5)), Regola(cal=(0.15, 45, 0.5))], 0.15),
    "A09": _v("A", "A09 F4-FLOW del registro (con stop −20%)", Regola(sl=0.20, dati=("FLOW", 0.15, 0.5, (("n", 14),))),
              [Regola(sl=0.20, dati=("FLOW", 0.15, 0.5, (("n", 7),))), Regola(sl=0.20, dati=("FLOW", 0.15, 0.5, (("n", 21),)))], 0.15),
    "A10": _v("A", "A10 metà con funding affollato dal proprio lato", Regola(dati=("FUND", 0.15, 0.5, (("q", 0.90),))),
              [Regola(dati=("FUND", 0.15, 0.5, (("q", 0.80),))), Regola(dati=("FUND", 0.15, 0.5, (("q", 0.95),)))], 0.15),
    "A11": _v("A", "A11 eccesso short A1,5|B3, metà (lezione 141)", Regola(ecc=("S", 1.5, 3.0, 0.5)),
              [Regola(ecc=("S", 2.0, 4.0, 0.5)), Regola(ecc=("S", 1.25, 2.5, 0.5))], 0.0),
    "A12": _v("A", "A12 eccesso A2|B4 long e short, metà", Regola(ecc=("LS", 2.0, 4.0, 0.5)),
              [Regola(ecc=("LS", 1.5, 3.0, 0.5)), Regola(ecc=("LS", 2.5, 5.0, 0.5))], 0.0),
    # ------------------------------------------------------------------ B · nuove
    "B01": _v("B", "B01 tetto: da +20% conserva il 50%, tutto", Regola(tetto=_tetto([(0.20, 0.5)])),
              [Regola(tetto=_tetto([(0.15, 0.5)])), Regola(tetto=_tetto([(0.30, 0.5)]))], 0.20),
    "B02": _v("B", "B02 tetto: da +30% conserva il 50%, tutto", Regola(tetto=_tetto([(0.30, 0.5)])),
              [Regola(tetto=_tetto([(0.30, 0.4)])), Regola(tetto=_tetto([(0.30, 0.6)]))], 0.30),
    "B03": _v("B", "B03 tetto: da +30% conserva il 50%, metà", Regola(tetto=_tetto([(0.30, 0.5)], 0.5)),
              [Regola(tetto=_tetto([(0.20, 0.5)], 0.5)), Regola(tetto=_tetto([(0.40, 0.5)], 0.5))], 0.30),
    "B04": _v("B", "B04 tetto progressivo 25/50/75% da +20/+40/+80%", Regola(tetto=_tetto([(0.20, 0.25), (0.40, 0.50), (0.80, 0.75)])),
              [Regola(tetto=_tetto([(0.15, 0.25), (0.30, 0.50), (0.60, 0.75)])), Regola(tetto=_tetto([(0.25, 0.25), (0.50, 0.50), (1.00, 0.75)]))], 0.20),
    "B05": _v("B", "B05 chiusura settimanale oltre EMA10 con ≥ +20%, tutto", Regola(veloce=("ema", 10, 0.20, 1.0), rientro="C"),
              [Regola(veloce=("ema", 10, 0.15, 1.0), rientro="C"), Regola(veloce=("ema", 10, 0.30, 1.0), rientro="C")], 0.20),
    "B06": _v("B", "B06 chiusura settimanale oltre EMA10 con ≥ +40%, tutto", Regola(veloce=("ema", 10, 0.40, 1.0), rientro="C"),
              [Regola(veloce=("ema", 10, 0.30, 1.0), rientro="C"), Regola(veloce=("ema", 10, 0.50, 1.0), rientro="C")], 0.40),
    "B07": _v("B", "B07 incrocio MACD 12/26/9 contro con ≥ +20%, tutto", Regola(veloce=("macd", M12, 0.20, 1.0), rientro="C"),
              [Regola(veloce=("macd", M8, 0.20, 1.0), rientro="C"), Regola(veloce=("macd", M12, 0.30, 1.0), rientro="C")], 0.20),
    "B08": _v("B", "B08 incrocio MACD 12/26/9 contro con ≥ +40%, tutto", Regola(veloce=("macd", M12, 0.40, 1.0), rientro="C"),
              [Regola(veloce=("macd", M12, 0.30, 1.0), rientro="C"), Regola(veloce=("macd", M12, 0.50, 1.0), rientro="C")], 0.40),
    "B09": _v("B", "B09 trailing 1,5 ATRw dopo +30%", Regola(trail2=(0.30, 1.5, "w", 1.0)),
              [Regola(trail2=(0.30, 1.25, "w", 1.0)), Regola(trail2=(0.30, 1.75, "w", 1.0))], 0.30),
    "B10": _v("B", "B10 trailing 1,5 ATRw dopo +50%", Regola(trail2=(0.50, 1.5, "w", 1.0)),
              [Regola(trail2=(0.40, 1.5, "w", 1.0)), Regola(trail2=(0.60, 1.5, "w", 1.0))], 0.50),
    "B11": _v("B", "B11 trailing 3 ATR giornalieri dopo +30%", Regola(trail2=(0.30, 3.0, "d", 1.0)),
              [Regola(trail2=(0.30, 2.5, "d", 1.0)), Regola(trail2=(0.30, 3.5, "d", 1.0))], 0.30),
    "B12": _v("B", "B12 trailing 3 ATR giornalieri dopo +50%", Regola(trail2=(0.50, 3.0, "d", 1.0)),
              [Regola(trail2=(0.40, 3.0, "d", 1.0)), Regola(trail2=(0.60, 3.0, "d", 1.0))], 0.50),
    "B13": _v("B", "B13 opzione 10% fuori dal denaro, 30 g, da +20%", Regola(opz=(0.20, 30, ("otm", 0.10))),
              [Regola(opz=(0.20, 30, ("otm", 0.05))), Regola(opz=(0.20, 30, ("otm", 0.15)))], 0.20, True),
    "B14": _v("B", "B14 opzione allo strike che conserva il 50%, 45 g, da +30%", Regola(opz=(0.30, 45, ("blocco", 0.5))),
              [Regola(opz=(0.30, 30, ("blocco", 0.5))), Regola(opz=(0.30, 60, ("blocco", 0.5)))], 0.30, True),
    "B15": _v("B", "B15 trailing 1,5 ATRw dopo +30% sulla metà", Regola(trail2=(0.30, 1.5, "w", 0.5)),
              [Regola(trail2=(0.30, 1.25, "w", 0.5)), Regola(trail2=(0.30, 1.75, "w", 0.5))], 0.30),
    "B16": _v("B", "B16 tetto su chiusura settimanale: da +30% conserva il 50%", Regola(tetto_s=(0.30, 0.5)),
              [Regola(tetto_s=(0.30, 0.4)), Regola(tetto_s=(0.30, 0.6))], 0.30),
    # ------------------------------------------------------------------ C · altre motivate
    "C01": _v("C", "C01 metà dopo 13 settimane con ≥ +15%", Regola(tempo=(13, 0.15, 0.5)),
              [Regola(tempo=(9, 0.15, 0.5)), Regola(tempo=(17, 0.15, 0.5))], 0.15),
    "C02": _v("C", "C02 metà dopo 26 settimane con ≥ +15%", Regola(tempo=(26, 0.15, 0.5)),
              [Regola(tempo=(20, 0.15, 0.5)), Regola(tempo=(32, 0.15, 0.5))], 0.15),
    "C03": _v("C", "C03 metà a +2R", Regola(tp_r=_tp((2.0, 0.5))),
              [Regola(tp_r=_tp((1.5, 0.5))), Regola(tp_r=_tp((2.5, 0.5)))], ("R", 2.0)),
    "C04": _v("C", "C04 metà a +3R", Regola(tp_r=_tp((3.0, 0.5))),
              [Regola(tp_r=_tp((2.5, 0.5))), Regola(tp_r=_tp((3.5, 0.5)))], ("R", 3.0)),
    "C05": _v("C", "C05 metà a +15% e tetto B02 sul resto", Regola(tp=_tp((0.15, 0.5)), tetto=_tetto([(0.30, 0.5)])),
              [Regola(tp=_tp((0.10, 0.5)), tetto=_tetto([(0.30, 0.5)])), Regola(tp=_tp((0.20, 0.5)), tetto=_tetto([(0.30, 0.5)]))], 0.15),
    "C06": _v("C", "C06 metà a +15% e trailing B09 sul resto", Regola(tp=_tp((0.15, 0.5)), trail2=(0.30, 1.5, "w", 1.0)),
              [Regola(tp=_tp((0.15, 0.5)), trail2=(0.30, 1.25, "w", 1.0)), Regola(tp=_tp((0.15, 0.5)), trail2=(0.30, 1.75, "w", 1.0))], 0.15),
    "C07": _v("C", "C07 metà alla chiusura oltre EMA10 con ≥ +20%", Regola(veloce=("ema", 10, 0.20, 0.5)),
              [Regola(veloce=("ema", 10, 0.15, 0.5)), Regola(veloce=("ema", 10, 0.30, 0.5))], 0.20),
    "C08": _v("C", "C08 metà sull'incrocio MACD contro con ≥ +20%", Regola(veloce=("macd", M12, 0.20, 0.5)),
              [Regola(veloce=("macd", M8, 0.20, 0.5)), Regola(veloce=("macd", M12, 0.30, 0.5))], 0.20),
    "C09": _v("C", "C09 trailing che accelera (−0,2 ATRw a ogni nuovo massimo settimanale, min 1,5) da +20%", Regola(sar=(0.20, 0.2, 1.5)),
              [Regola(sar=(0.20, 0.1, 1.5)), Regola(sar=(0.20, 0.3, 1.5))], 0.20),
    "C10": _v("C", "C10 trailing 1,5 ATRw dopo un'espansione dell'ATR giornaliero (2× la mediana a 90 g) da +20%", Regola(volx=(0.20, 2.0, 90, 1.5)),
              [Regola(volx=(0.20, 1.5, 90, 1.5)), Regola(volx=(0.20, 2.5, 90, 1.5))], 0.20),
}
M_HOLM = len(PRIMARIE)          # 38
assert M_HOLM == 38

# sensibilità descrittive (non giudicate, non nel conteggio di Holm)
CON_USCITA_TOTALE = ["A04", "A05", "A06", "B01", "B02", "B04", "B05", "B06", "B07", "B08", "B09", "B10", "B11", "B12", "B16", "C05", "C06",
                     "C09", "C10"]


def sensibilita() -> dict:
    """id → [Regola]: rientro N per le varianti con uscite totali; senza stop −20% per A07 e A09."""
    out = {}
    for k in CON_USCITA_TOTALE:
        r = PRIMARIE[k]["regola"]
        out.setdefault(k, []).append(replace(r, nome=r.nome + " · rientro N", rientro="N"))
    for k in ("A07", "A09"):
        r = PRIMARIE[k]["regola"]
        out.setdefault(k, []).append(replace(r, nome=r.nome + " · senza stop −20%", sl=None))
    return out


def regola_placebo(k: str) -> Regola:
    """Regola del placebo: stessa gestione del rientro (e per le opzioni stessa costruzione dello strike e del rinnovo), nessun
    innesco proprio; le uscite (o gli acquisti) arrivano dal calendario casuale `forz` / `forz_opz`."""
    r = PRIMARIE[k]["regola"]
    if r.opz is not None:
        return Regola(nome=f"placebo {k}", opz=(9.99, r.opz[1], r.opz[2]))
    if r.rientro == "C":
        v = r.veloce
        return Regola(nome=f"placebo {k}", veloce=(v[0], v[1], 9.99, v[3]), rientro="C")
    return Regola(nome=f"placebo {k}", rientro=r.rientro)
