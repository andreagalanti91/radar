"""Prossimi setup sui livelli Dwell di BTC (25/12/2026, richiesta dell'utente: vedere bene le entrate, con aiuto su stop e obiettivo; le operazioni le apre a mano).

Per ogni livello: verso al tocco (da sotto = short, da sopra = long), grado e piano. Numeri dallo studio research/dwell_scaletta (ramo di ricerca, BTC
2018 - 24/12/2026, 240 piani, scelta 2018-22 e verifica 2023-26):
- grado «forte» = livello del giorno, corsa di almeno il 3% in 24 ore verso il livello, non già toccato nelle ultime 24 ore: l'unico in utile nel passato;
  «medio» = corsa giusta ma livello in memoria, tracciato dall'utente o già toccato; «debole» = senza corsa. Medio e debole nel passato perdono;
- ingresso unico 0,1% prima del livello, oppure tre ordini uguali fino allo 0,8% oltre (la scaletta dell'utente: 50.600 -> 51.000);
- stop 1,5% oltre il livello; obiettivo 0,1% prima del livello dopo (dal 26/12/2026: è il prezzo dove parte l'operazione opposta, research/dwell_revisione), se il livello
  dista dal prezzo medio fra 0,8% e 6%, altrimenti 2%.
La pagina rifà gli stessi conti col prezzo dal vivo (funzioni fra <setupDw> in dashboard_template.html, confrontate con queste in tests/test_setup_dwell.py).
Nessun ordine viene inviato, W3.2 e Infraday sulla carta non cambiano."""
from __future__ import annotations
import time
import numpy as np
import pandas as pd
from . import arrivo_dwell, predittore, telegram as tg, voto_dwell

ANTICIPO, PASSI, SL, CORSA, OB, OB_MIN, OB_MAX = .001, (.004, .008), .015, .03, .02, .008, .06
CM, CT, H24, Q, RAGGIO, N_CANDELE = .0002, .0007, 86_400_000, 900_000, .15, 288
# quote: su 100 tocchi, quante volte il prezzo fa +1, +1,5, +2, +3% prima dello stop (entro 3 giorni). Conti da 60.000 $, rischio 0,5%, 2018-26:
# [operazioni, vinte %, conto finale, calo %] per ingresso (unico, scala) e uscita (0 = tutto all'obiettivo, 1 = metà a +1% e resto in pari)
DATI = {"dal": "01/01/2018", "al": "24/12/2026", "pari": [64, 53, 45, 35],
        "forte": {"casi": 611, "quote": [68, 58, 49, 40], "unico0": [528, 50, 85514, 7.0], "unico1": [543, 66, 68092, 5.9], "scala0": [528, 51, 76678, 6.2], "scala1": [546, 70, 64160, 7.0]},
        "medio": {"casi": 1519, "quote": [62, 52, 44, 33], "unico0": [1078, 52, 49459, 25.0], "unico1": [1113, 62, 46103, 24.2], "scala0": [1080, 53, 43272, 32.8], "scala1": [1127, 67, 45259, 27.4]},
        "debole": {"casi": 2727, "quote": [61, 51, 42, 30], "unico0": [1905, 44, 25203, 58.9], "unico1": [2117, 60, 29230, 53.4], "scala0": [1919, 45, 21303, 65.4], "scala1": [2156, 65, 29417, 51.6]}}
# predittore riaddestrato ogni giorno (radar/predittore.py), BTC 2021 - 24/12/2026, un ordine: [operazioni, in utile %, conto finale, calo %]. si/no = tocchi forti con previsione favorevole/contraria,
# medio e debole = quelli favorevoli. recenti: tocchi forti 2024-26 [casi, in utile %]. La conferma su sei monete nuove NON è passata (p 0,33 e 0,08): informazione in prova, mai un filtro.
# tardi = a mercato quando il prezzo è già lo 0,5% oltre il livello, 2018-26. Fonte: research/dwell_predittore/online.json e passato.json
DATI["predittore"] = {"tutti": [296, 52, 77639, 4.8], "si": [97, 59, 68913, 3.5], "no": [208, 50, 69516, 6.9], "medio": [123, 46, 54352, 11.3], "debole": [476, 53, 58723, 12.7], "recenti": {"si": [26, 46], "no": [92, 54]},
                      "tardi": {"forte": [439, 33, 69342], "medio": [928, 34, 37657], "debole": [3006, 31, 5573]}}


# quante volte BTC ha toccato un prezzo lontano x volatilità giornaliere (30 giorni) entro 24 e 72 ore, 2018 - 24/12/2026. Verifica 2024-26 sui livelli veri: scarto medio 1-2 punti (research/dwell_schemi/arrivo.py)
ARRIVO = {"x": [.1, .2, .3, .4, .5, .6, .8, 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4, 5, 6, 8],
          "su24": [.901, .801, .703, .612, .531, .461, .346, .262, .185, .131, .095, .07, .04, .025, .012, .006, .003, .002], "giu24": [.898, .799, .702, .615, .536, .465, .351, .267, .19, .136, .099, .074, .042, .028, .014, .007, .004, .002],
          "su72": [.946, .893, .839, .788, .736, .687, .592, .508, .417, .343, .279, .226, .149, .102, .058, .033, .022, .012], "giu72": [.944, .89, .836, .784, .732, .681, .586, .501, .409, .331, .267, .214, .142, .099, .055, .031, .021, .01]}


def volatilita(c) -> float | None:
    """Volatilità giornaliera degli ultimi 30 giorni chiusi, dalle candele da 15 minuti (limiti dello studio: 0,8% - 15%)."""
    v = c[(c[:, 0] + Q) % H24 == 0, 3][-31:]
    return float(np.clip(np.diff(np.log(v)).std(ddof=1), .008, .15)) if len(v) == 31 else None


def grado(x: dict, corsa: float | None, ora: int) -> str:
    """x: livello di dwell_vivi.calcola. corsa: movimento di 24 ore verso il livello (positivo = ci sta arrivando di corsa)."""
    if corsa is None or corsa < CORSA: return "debole"
    return "forte" if x.get("giorno") and not (x.get("tocco") and ora - x["tocco"] < H24) else "medio"


def piano(x: dict, d: int, L: list[dict], scala: bool = True) -> dict:
    """d: +1 long, -1 short. L: tutti i livelli. ordini: [prezzo, quota]; perdita: quota del nozionale persa se si riempie tutto e va allo stop, costi compresi."""
    l = x["prezzo"]; px = [l * (1 + d * ANTICIPO)] + ([l * (1 - d * p) for p in PASSI] if scala else []); n = len(px); m = sum(px) / n; sl = l * (1 - d * SL)
    v = sorted((y["prezzo"] for y in L if (y["prezzo"] / l - 1) * d >= OB_MIN and (y.get("giorno") or not x.get("giorno"))), key=lambda p: p * d)      # un livello del giorno punta a un altro del giorno, come nello studio
    u = (v[0] / m - 1) * d if v else 0; liv = OB_MIN <= u <= OB_MAX; tp = v[0] * (1 - d * ANTICIPO) if liv else m * (1 + d * OB)
    return {"ordini": [[p, 1 / n] for p in px], "medio": m, "sl": sl, "tp": tp, "livello": liv, "dopo": v[0] if liv else None, "perdita": (m - sl) * d / m + CM + CT, "guadagno": (tp - m) * d / m - 2 * CM}


def corsa24(c, p: float, d: int, ora: int) -> float | None:
    """Corsa di 24 ore verso il livello se lo toccasse adesso. c: candele da 15 minuti [apertura ms, massimo, minimo, chiusura, volume]."""
    v = [k for k in c[-200:].tolist() if k[0] + Q <= ora - H24 + Q // 2] if c is not None and len(c) else []
    return (p / v[-1][3] - 1) * -d if v and ora - H24 - v[-1][0] < 4 * Q else None


def quanto(v: float, prep: str = "") -> str:
    """Percentuale con l'articolo: «lo 0,2%», «l'1,1%», «il 3,0%»; con prep="de": «dello 0,2%», «dell'1,1%», «del 3,0%»."""
    n = f"{abs(100 * v):.1f}".replace(".", ","); i = n.split(",")[0]; a = 0 if i == "0" else 1 if i in ("1", "8", "11") else 2
    return (("dello ", "dell'", "del ") if prep else ("lo ", "l'", "il "))[a] + n + "%"


def ordini(p: dict) -> list[str]:
    """Il piano in un messaggio Telegram, un dato per riga (stesse cifre della pagina Infraday)."""
    return ["", "Ordini: " + " · ".join(f"<b>{tg.usd(o[0])}</b>" for o in p["ordini"]), f"Stop: <b>{tg.usd(p['sl'])}</b>", f"Obiettivo: <b>{tg.usd(p['tp'])}</b>",
            f"Guadagno possibile: {p['guadagno'] / p['perdita']:.1f} volte il rischio".replace(".", ","), ""]


def dettagli(p: dict, f: list) -> list[str]:
    pc = lambda v: f"{'+' if v >= 0 else '−'}{abs(100 * v):.1f}%".replace(".", ",")
    return [f"Prezzo medio se si riempiono tutti: {tg.usd(p['medio'])}. Da lì stop {pc(p['sl'] / p['medio'] - 1)}, obiettivo {pc(p['tp'] / p['medio'] - 1)}" + (f", 0,1% prima di {tg.usd(p['dopo'])}" if p["livello"] else ""),
            f"Dal 2018, tre ordini su tocchi così: da $60.000 a {tg.usd(f[2])}"]


def storia(f: list) -> str: return f"Nel passato: {'in utile' if f[2] > 60_000 else 'in perdita'}, {f[1]}% vinte"


def righe(x: dict, L: list[dict], c, ora: int) -> tuple[str | None, list[str], list[str]]:
    """(grado, righe in vista, dettagli) per l'avviso al livello (radar/dwell_vivi.py). Senza candele: (None, [], [])."""
    d = -1 if x["lato"] == "sotto" else 1; r = corsa24(c, x["prezzo"], d, ora)
    if r is None: return None, [], []
    g = grado(x, r, ora); p = piano(x, d, L); f = DATI[g]["scala0"]; v = f"{'+' if r * -d >= 0 else '−'}{abs(100 * r):.1f}%".replace(".", ",")
    perche = f"livello del giorno, corsa {v} in 24 ore" if g == "forte" else f"corsa {v} in 24 ore, serve almeno il 3% verso il livello" if g == "debole" else f"la corsa c'è ({v}), ma il livello " + ("è già stato toccato nelle ultime 24 ore" if x.get("giorno") else "non è fra quelli del giorno")
    voto = [f"Previsione in prova: {'favorevole' if x['voto'] > 0 else 'contraria'}. Da sola non basta per saltare un tocco forte"] if g == "forte" and x.get("voto") is not None else []
    return g, [storia(f), *ordini(p)], [f"Perché {g}: {perche}", *voto, *dettagli(p, f)]


def passati(c, giorni: int = 30) -> list[list]:
    """I setup degli ultimi giorni ricostruiti dalle candele da 15 minuti: tocchi dei livelli del giorno, ordine unico, stop 1,5% oltre, obiettivo 0,1% prima del livello dopo.
    Riga: [ora ms, verso, livello, corsa di 24 ore, esito %, uscita ms, motivo]. motivo 0 = ancora aperto (esito al prezzo attuale). Nella stessa candela conta prima lo stop."""
    from .dwell_vivi import _finestra, G
    from .dwell_levels import LevelCfg
    cfg = LevelCfg(); t, H, L, C = c[:, 0], c[:, 1], c[:, 2], c[:, 3]; g0 = int(t[-1]) // G - giorni; out, visti = [], []
    for g in range(g0, int(t[-1]) // G + 1):
        P = sorted(_finestra(c, g * G, cfg))
        for i in np.flatnonzero((t >= g * G) & (t < (g + 1) * G)):
            for l in P:
                v = 1 if C[i - 1] < l * (1 - ANTICIPO) else -1 if C[i - 1] > l * (1 + ANTICIPO) else 0; p = l * (1 - v * ANTICIPO)
                if not v or not (H[i] >= p * 1.0002 if v > 0 else L[i] <= p * .9998) or ((p - C[i - 4:i]) * v <= 0).any() or any(t[i] - a < H24 and abs(l / b - 1) < .005 for a, b in visti): continue
                visti.append((t[i], l)); d = -v; q = [y for y in P if (y / l - 1) * d >= OB_MIN]; ld = (min(q) if d > 0 else max(q)) if q else 0; u = (ld / p - 1) * d if q else 0; T, S = (ld * (1 - d * ANTICIPO) if OB_MIN <= u <= OB_MAX else p * (1 + d * OB)), l * (1 - d * SL); r, x, m = (C[-1] / p - 1) * d - CM - CT, t[-1] + Q, 0
                for j in range(i, len(c)):
                    if (L[j] <= S) if d > 0 else (H[j] >= S): r, x, m = (S / p - 1) * d - CM - CT, t[j] + Q, 1; break
                    if j > i and ((H[j] >= T) if d > 0 else (L[j] <= T)): r, x, m = (T / p - 1) * d - 2 * CM, t[j] + Q, 2; break
                    if t[j] - t[i] >= 10 * G: r, x, m = (C[j] / p - 1) * d - CM - CT, t[j] + Q, 4; break
                out.append([int(t[i]), int(d), round(l, 1), round(float((C[i - 1] / C[i - 97] - 1) * v), 4), round(float(r) * 100, 2), int(x), m])
    return out[::-1]


def primo(L: list[dict], px: float) -> dict | None:
    """Quale livello viene toccato per primo fra i due più vicini (almeno 0,3%): probabilità = distanza dell'altro / somma delle distanze. Nello studio (research/dwell_predittore, parte C)
    nessun modello con altri dati fa meglio; su 10.900 casi 2021-26 vince il più vicino 66 volte su 100."""
    su, giu = min((x["prezzo"] for x in L if x["prezzo"] >= px * 1.003), default=None), max((x["prezzo"] for x in L if x["prezzo"] <= px * .997), default=None)
    return {"su": su, "giu": giu, "p": (1 - giu / px) / ((su / px - 1) + (1 - giu / px))} if su and giu else None


def build(c, L: list[dict], ora: int, prev: dict | None = None) -> dict:
    """Blocco report["setup_dwell"]: livelli entro il 15%, tre giorni di candele da 15 minuti (inizio, poi [massimo, minimo, chiusura]) e i numeri dello studio."""
    k = c[-N_CANDELE:]; px = float(c[-1, 3])
    return {"calcolato": int(c[-1, 0]) + Q, "prezzo": px, "livelli": [{a: x.get(a) for a in ("prezzo", "tipo", "giorno", "tocco", "lato", "voto")} for x in L if abs(x["prezzo"] / px - 1) <= RAGGIO],
            "t0": int(k[0, 0]), "k": [[round(float(v)) for v in r[1:4]] for r in k], "dati": DATI, "arrivo": ARRIVO, "vol": volatilita(c), "passati": passati(c), "previsione": prev}


def giro(now=None, get=None, data_dir=None) -> dict:
    from .dwell_vivi import calcola, candele, miei
    if get is None:
        import requests
        get = requests.get
    ora = int(pd.Timestamp(now).value // 10**6) if now is not None else int(time.time() * 1000); c = candele(ora, get); L = calcola(c, miei())
    prev = None
    try: prev = predittore.voti(L, *voto_dwell.leggi(ora, get), float(c[-1, 3]), ora, data_dir)
    except Exception as e: print(f"[setup] previsione non disponibile ({type(e).__name__})")   # noqa: BLE001 - il pannello resta, senza previsione
    b = build(c, L, ora, prev)
    try: b["tocchi"] = arrivo_dwell.previsioni(b["livelli"], ora, get, data_dir)      # posti riferiti ai livelli mandati in pagina
    except Exception as e: print(f"[setup] prossimi tocchi non disponibili ({type(e).__name__})"); b["tocchi"] = None   # noqa: BLE001 - la pagina torna alla tabella
    return b
