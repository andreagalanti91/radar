"""Prossimi setup sui livelli Dwell di BTC (25/12/2026, richiesta dell'utente: vedere bene le entrate, con aiuto su stop e obiettivo; le operazioni le apre a mano).

Per ogni livello: verso al tocco (da sotto = short, da sopra = long), grado e piano. Numeri dallo studio research/dwell_scaletta (ramo di ricerca, BTC
2018 - 24/12/2026, 240 piani, scelta 2018-22 e verifica 2023-26):
- grado «forte» = livello del giorno, corsa di almeno il 3% in 24 ore verso il livello, non già toccato nelle ultime 24 ore: l'unico in utile nel passato;
  «medio» = corsa giusta ma livello in memoria, tracciato dall'utente o già toccato; «debole» = senza corsa. Medio e debole nel passato perdono;
- ingresso unico 0,1% prima del livello, oppure tre ordini uguali fino allo 0,8% oltre (la scaletta dell'utente: 50.600 -> 51.000);
- stop 1,5% oltre il livello; obiettivo il livello dopo, se dista dal prezzo medio fra 0,8% e 6%, altrimenti 2%.
La pagina rifà gli stessi conti col prezzo dal vivo (funzioni fra <setupDw> in dashboard_template.html, confrontate con queste in tests/test_setup_dwell.py).
Nessun ordine viene inviato, W3.2 e Infraday sulla carta non cambiano."""
from __future__ import annotations
import time
import pandas as pd
from . import telegram as tg

ANTICIPO, PASSI, SL, CORSA, OB, OB_MIN, OB_MAX = .001, (.004, .008), .015, .03, .02, .008, .06
CM, CT, H24, Q, RAGGIO, N_CANDELE = .0002, .0007, 86_400_000, 900_000, .15, 288
# quote: su 100 tocchi, quante volte il prezzo fa +1, +1,5, +2, +3% prima dello stop (entro 3 giorni). Conti da 60.000 $, rischio 0,5%, 2018-26:
# [operazioni, vinte %, conto finale, calo %] per ingresso (unico, scala) e uscita (0 = tutto all'obiettivo, 1 = metà a +1% e resto in pari)
DATI = {"dal": "01/01/2018", "al": "24/12/2026", "pari": [64, 53, 45, 35],
        "forte": {"casi": 611, "quote": [68, 58, 49, 40], "unico0": [524, 48, 81514, 8.7], "unico1": [542, 66, 66888, 6.4], "scala0": [524, 49, 73568, 7.1], "scala1": [545, 70, 62928, 7.7]},
        "medio": {"casi": 1519, "quote": [62, 52, 44, 33], "unico0": [1070, 50, 47755, 29.0], "unico1": [1111, 62, 45310, 25.7], "scala0": [1072, 51, 42492, 36.2], "scala1": [1126, 66, 45405, 27.5]},
        "debole": {"casi": 2727, "quote": [61, 51, 42, 30], "unico0": [1874, 43, 24859, 59.5], "unico1": [2090, 60, 28811, 53.5], "scala0": [1889, 44, 20888, 66.2], "scala1": [2130, 65, 29541, 51.5]}}


def grado(x: dict, corsa: float | None, ora: int) -> str:
    """x: livello di dwell_vivi.calcola. corsa: movimento di 24 ore verso il livello (positivo = ci sta arrivando di corsa)."""
    if corsa is None or corsa < CORSA: return "debole"
    return "forte" if x.get("giorno") and not (x.get("tocco") and ora - x["tocco"] < H24) else "medio"


def piano(x: dict, d: int, L: list[dict], scala: bool = True) -> dict:
    """d: +1 long, -1 short. L: tutti i livelli. ordini: [prezzo, quota]; perdita: quota del nozionale persa se si riempie tutto e va allo stop, costi compresi."""
    l = x["prezzo"]; px = [l * (1 + d * ANTICIPO)] + ([l * (1 - d * p) for p in PASSI] if scala else []); n = len(px); m = sum(px) / n; sl = l * (1 - d * SL)
    v = sorted((y["prezzo"] for y in L if (y["prezzo"] / l - 1) * d >= OB_MIN and (y.get("giorno") or not x.get("giorno"))), key=lambda p: p * d)      # un livello del giorno punta a un altro del giorno, come nello studio
    u = (v[0] / m - 1) * d if v else 0; liv = OB_MIN <= u <= OB_MAX; tp = v[0] if liv else m * (1 + d * OB)
    return {"ordini": [[p, 1 / n] for p in px], "medio": m, "sl": sl, "tp": tp, "livello": liv, "perdita": (m - sl) * d / m + CM + CT, "guadagno": (tp - m) * d / m - 2 * CM}


def corsa24(c, p: float, d: int, ora: int) -> float | None:
    """Corsa di 24 ore verso il livello se lo toccasse adesso. c: candele da 15 minuti [apertura ms, massimo, minimo, chiusura, volume]."""
    v = [k for k in c[-200:].tolist() if k[0] + Q <= ora - H24 + Q // 2] if c is not None and len(c) else []
    return (p / v[-1][3] - 1) * -d if v and ora - H24 - v[-1][0] < 4 * Q else None


def righe(x: dict, L: list[dict], c, ora: int) -> list[str]:
    """Le righe del piano nell'avviso «BTC vicino a un livello» (radar/dwell_vivi.py)."""
    d = -1 if x["lato"] == "sotto" else 1; r = corsa24(c, x["prezzo"], d, ora)
    if r is None: return []
    g = grado(x, r, ora); p = piano(x, d, L); f = DATI[g]["scala0"]; pc = lambda v: f"{'+' if v >= 0 else '−'}{abs(100 * v):.1f}%".replace(".", ",")
    perche = "" if g != "medio" else ", ma " + ("è già stato toccato nelle ultime 24 ore" if x.get("giorno") else "il livello non è fra quelli del giorno")
    return [f"{ {'forte': '🟢', 'medio': '🟡', 'debole': '⚪'}[g] } <b>Tocco {g}</b>: corsa {pc(r * -d)} in 24 ore{perche}. Nel passato {'in utile' if f[2] > 60_000 else 'in perdita'}: {f[1]}% vinte, da $60.000 a {tg.usd(f[2])}",
            "Scaletta: " + " · ".join(tg.usd(o[0]) for o in p["ordini"]) + f" (medio {tg.usd(p['medio'])})", f"Stop {tg.usd(p['sl'])} · obiettivo {tg.usd(p['tp'])} ({pc(p['tp'] / p['medio'] - 1)}{', livello dopo' if p['livello'] else ''})"]


def build(c, L: list[dict], ora: int) -> dict:
    """Blocco report["setup_dwell"]: livelli entro il 15%, tre giorni di candele da 15 minuti (inizio, poi [massimo, minimo, chiusura]) e i numeri dello studio."""
    k = c[-N_CANDELE:]; px = float(c[-1, 3])
    return {"calcolato": int(c[-1, 0]) + Q, "prezzo": px, "livelli": [{a: x.get(a) for a in ("prezzo", "tipo", "giorno", "tocco", "lato")} for x in L if abs(x["prezzo"] / px - 1) <= RAGGIO],
            "t0": int(k[0, 0]), "k": [[round(float(v)) for v in r[1:4]] for r in k], "dati": DATI}


def giro(now=None, get=None) -> dict:
    from .dwell_vivi import calcola, candele, miei
    if get is None:
        import requests
        get = requests.get
    ora = int(pd.Timestamp(now).value // 10**6) if now is not None else int(time.time() * 1000); c = candele(ora, get)
    return build(c, calcola(c, miei()), ora)
