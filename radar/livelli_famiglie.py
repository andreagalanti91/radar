"""Famiglie di livelli L1–L6 di BTC per il selettore del Grafico (report["livelli_famiglie"]). SOLO INFORMATIVO: W3.2 non cambia,
nessun avviso Telegram.

Definizioni identiche allo studio research/dwell_time (PREREG.md sez. 4, livelli_fam.py), portate qui come funzioni pure (nessun
import da research/ a runtime). I livelli del giorno t (UTC) usano SOLO dati con apertura < t 00:00 (giornaliero fino a t-1, ore
fino alle 23:00 di t-1) e restano fissi per tutto il giorno, come nello studio:
- L1 struttura: radar.livelli.struttura(giornaliero fino a t-1, chiusura di t-1) (la stessa funzione di report["livelli"])
- L2 massimi e minimi dei 20 e dei 55 giorni completi precedenti
- L3 EMA(21, adjust=False) delle chiusure settimanali W-SUN complete fino a t-1 (la EMA21w di W3.2)
- L4 multipli di 5.000 $ entro ±20% dalla chiusura di t-1 (nel report i 3 più vicini per lato)
- L5 profilo di volume delle ultime 720 ore: griglia logaritmica fissa a passi dello 0,5%, volume in USDT ripartito sulla parte del
  range orario in ogni fascia; POC, VAH, VAL (area di valore 70%, espansione classica dal POC)
- L6 tempo al prezzo 30 giorni: per fascia le ore il cui range la tocca; fino a 3 picchi locali distanti almeno 4 fasce
Fonti: giornaliero = feature del tool (spot Binance, data.binance.vision); orario = radar/avvisi_mercato.hourly_giro (760 ore da
data-api.binance.vision, riserva Coinbase; riusa il download degli avvisi dello stesso giro). Orario assente o incompleto: L5/L6
senza livelli e con il motivo; il resto c'è. Affidabilità storica: radar/affidabilita_livelli.json (copia di
research/dwell_time/affidabilita_famiglie.json): nessuna famiglia ha battuto i livelli casuali.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import livelli

AFFIDABILITA_FILE = Path(__file__).with_name("affidabilita_livelli.json")
FONTE_AFFIDABILITA = "research/dwell_time (Lezione 140)"
ASSET = "BTC"
PASSO_TONDO = 5000.0
RAGGIO_TONDO = 0.20
GIORNI_PROFILO = 30
B = float(np.log(1.005))           # fascia della griglia logaritmica fissa
QUOTA_VA = 0.70
TPO_PICCHI, TPO_DIST = 3, 4
EXT = (20, 55)
EMA_W = 21
MAX_LIVELLI = 6                    # per famiglia, i più vicini al prezzo
RAGGIO_REPORT = 0.50               # entro ±50% dal prezzo (dopo una capitolazione EMA21w e TPO stanno anche a +40–50%)
TONDI_PER_LATO = 3
MIN_COPERTURA = 0.90               # ore presenti nella finestra di 720 ore sotto cui il profilo non si calcola
MAX_ETA_H = 2.0                    # ultima ora chiusa più vecchia di così: prezzo dal giornaliero
POCHI_TEST = 100                   # sotto: la frase segnala il campione piccolo (L3 BTC: 67 test)
MAX_SCARTO = 0.01                  # chiusura oraria delle 23:00 di t-1 contro chiusura giornaliera di t-1

NOMI = {"L1": "Struttura", "L2": "Massimi e minimi 20/55 g", "L3": "EMA 21 settimane", "L4": "Numeri tondi",
        "L5": "Profilo di volume 30 g", "L6": "Tempo al prezzo 30 g"}
DESCRIZIONI = {
    "L1": "Supporti e resistenze di struttura: massimi e minimi di swing settimanali (la mappa del tool).",
    "L2": "Massimo e minimo degli ultimi 20 e 55 giorni completi.",
    "L3": "Media esponenziale a 21 settimane delle chiusure settimanali: la stessa media di W3.2.",
    "L4": "Multipli di 5.000 $ vicini al prezzo.",
    "L5": "Profilo di volume delle ultime 720 ore: prezzo con più volume (POC) e area dove è passato il 70% del volume (VAH-VAL).",
    "L6": "Tempo al prezzo delle ultime 720 ore: fino a 3 prezzi dove il mercato è rimasto più ore.",
}


# ------------------------------------------------------------------------------------------------------------ funzioni pure
def profilo(lo: np.ndarray, hi: np.ndarray, cl: np.ndarray, vol: np.ndarray):
    """Volume e TPO per fascia della griglia fissa (come livelli_fam.profilo). Ritorna (k, volume, tpo)."""
    ll, lh = np.log(lo), np.log(hi)
    k0, k1 = int(np.floor(ll.min() / B)), int(np.floor(lh.max() / B))
    k = np.arange(k0, k1 + 1)
    e0, e1 = k * B, (k + 1) * B
    ov = np.clip(np.minimum(lh[:, None], e1[None, :]) - np.maximum(ll[:, None], e0[None, :]), 0.0, None)
    span = lh - ll
    zero = span <= 0
    w = ov / np.where(zero, 1.0, span)[:, None]
    tocca = ov > 0
    if zero.any():
        kc = np.clip(np.floor(np.log(cl[zero]) / B).astype(int) - k[0], 0, len(k) - 1)
        w[zero] = 0.0
        tocca[zero] = False
        w[np.nonzero(zero)[0], kc] = 1.0
        tocca[np.nonzero(zero)[0], kc] = True
    return k, (w * vol[:, None]).sum(axis=0), tocca.sum(axis=0)


def _centro(k: int) -> float:
    return float(np.exp((k + 0.5) * B))


def livelli_profilo(lo, hi, cl, vol, px: float) -> tuple[list[float], list[float]]:
    """(L5: [POC, VAH, VAL] o [] senza volume) e (L6: fino a 3 picchi TPO, il più alto per primo)."""
    k, v, tpo = profilo(lo, hi, cl, vol)
    l5: list[float] = []
    if np.isfinite(v).all() and v.sum() > 0:
        p = int(np.argmax(v))
        a = b = p
        tot, acc = v.sum(), v[p]
        while acc < QUOTA_VA * tot and (a > 0 or b < len(v) - 1):
            su = v[b + 1] if b < len(v) - 1 else -1.0
            giu = v[a - 1] if a > 0 else -1.0
            if su >= giu:
                b += 1
                acc += v[b]
            else:
                a -= 1
                acc += v[a]
        l5 = [_centro(k[p]), float(np.exp((k[b] + 1) * B)), float(np.exp(k[a] * B))]
    pad = np.r_[-1, tpo, -1]
    loc = np.nonzero((tpo >= pad[:-2]) & (tpo >= pad[2:]) & (tpo > 0))[0]
    kpx = np.floor(np.log(px) / B)
    loc = sorted(loc, key=lambda i: (-tpo[i], abs(k[i] - kpx)))
    sel: list[int] = []
    for i in loc:
        if all(abs(i - j) >= TPO_DIST for j in sel):
            sel.append(int(i))
        if len(sel) == TPO_PICCHI:
            break
    return l5, [_centro(k[i]) for i in sel]


def tondi(px: float, passo: float = PASSO_TONDO) -> list[float]:
    a, b = int(np.ceil(px * (1 - RAGGIO_TONDO) / passo)), int(np.floor(px * (1 + RAGGIO_TONDO) / passo))
    return [float(m * passo) for m in range(max(a, 1), b + 1)]


def _usd(v: float) -> str:
    return f"{v:,.0f}".replace(",", ".")


def livelli_giorno(d: pd.DataFrame, h: pd.DataFrame | None, t: pd.Timestamp) -> dict[str, list[tuple[float, str]]]:
    """Livelli del giorno t: {famiglia: [(prezzo, etichetta)]}. d = giornaliero OHLC (indice = giorno UTC), h = orario con
    quote_volume (indice = apertura) o None. Si usano solo le righe con indice < t (nessun dato del giorno t o successivo).
    L5/L6 mancano dal dizionario se h è None o vuoto nella finestra."""
    d = d.loc[d.index < t, ["open", "high", "low", "close"]].dropna()
    if not len(d):
        raise ValueError("nessuna candela giornaliera prima del giorno richiesto")
    px = float(d["close"].iloc[-1])
    out: dict[str, list[tuple[float, str]]] = {}
    l1 = []
    for z in livelli.struttura(d, px):
        kind = "max" if z.get("cosa", "").startswith("massimo") else "min"
        l1.append((float(z["prezzo"]), f"Swing {kind} {pd.Timestamp(z['formato']).strftime('%m/%Y')}"))
    out["L1"] = l1
    l2 = []
    for n in EXT:
        if len(d) >= n:
            l2 += [(float(d["high"].iloc[-n:].max()), f"Max {n} g"), (float(d["low"].iloc[-n:].min()), f"Min {n} g")]
    out["L2"] = l2
    wk = d["close"].resample("W-SUN").last()
    wk = wk[wk.index <= d.index[-1]]
    e = wk.ewm(span=EMA_W, adjust=False, min_periods=EMA_W).mean().dropna()
    out["L3"] = [(float(e.iloc[-1]), "EMA 21 sett.")] if len(e) else []
    out["L4"] = [(v, _usd(v)) for v in tondi(px)]
    if h is not None:
        x = h[(h.index >= t - pd.Timedelta(days=GIORNI_PROFILO)) & (h.index < t)]
        if len(x):
            vol = x["quote_volume"].to_numpy(float) if "quote_volume" in x else np.full(len(x), np.nan)
            l5, l6 = livelli_profilo(x["low"].to_numpy(float), x["high"].to_numpy(float), x["close"].to_numpy(float), vol, px)
            out["L5"] = list(zip(l5, ("POC", "VAH", "VAL")))
            out["L6"] = [(v, f"TPO {i + 1}") for i, v in enumerate(l6)]
    return out


def scegli(fam: str, vals: list[tuple[float, str]], prezzo: float) -> list[dict]:
    """Livelli per il report: entro ±RAGGIO_REPORT, uniti se uguali, i MAX_LIVELLI più vicini (L4: TONDI_PER_LATO per lato),
    ordinati dal più alto."""
    uniti: dict[float, list[str]] = {}
    for v, et in vals:
        if np.isfinite(v) and v > 0 and abs(v / prezzo - 1) <= RAGGIO_REPORT:
            uniti.setdefault(round(float(v), 2), []).append(et)
    righe = [{"prezzo": v, "etichetta": " / ".join(dict.fromkeys(e)), "lato": "sopra" if v >= prezzo else "sotto",
              "dist_pct": round((v / prezzo - 1) * 100, 2)} for v, e in uniti.items()]
    righe.sort(key=lambda r: abs(r["dist_pct"]))
    if fam == "L4":
        righe = ([r for r in righe if r["lato"] == "sopra"][:TONDI_PER_LATO]
                 + [r for r in righe if r["lato"] == "sotto"][:TONDI_PER_LATO])
    righe = righe[:MAX_LIVELLI]
    return sorted(righe, key=lambda r: -r["prezzo"])


def _fuori(vals: list[tuple[float, str]], prezzo: float) -> str:
    """Nota quando tutti i livelli della famiglia sono oltre ±RAGGIO_REPORT: il più vicino, con la distanza (non sparisce in silenzio)."""
    v, et = min(vals, key=lambda x: abs(x[0] / prezzo - 1))
    pct = f"{(v / prezzo - 1) * 100:+.1f}".replace(".", ",")
    return f"Nessun livello entro ±{RAGGIO_REPORT * 100:.0f}% dal prezzo: il più vicino è {et} a {_usd(v)} $ ({pct}%)."


# ------------------------------------------------------------------------------------------------------------ affidabilità
def _pct(v) -> str:
    return f"{float(v):.0f}%"


def frase(fam: str, aff: dict) -> dict:
    """Affidabilità storica di BTC per la legenda: frase prudente e numeri (None se mancano: nessun numero inventato)."""
    voce = (aff.get("famiglie") or {}).get(fam) or {}
    b = voce.get("BTC") or {}
    tutto = b.get("tutto") or {}
    t, c, n = tutto.get("tenute_pct"), b.get("placebo_tenute_pct_mediana"), tutto.get("test")
    if t is None or c is None or not n:
        return {"frase": "Affidabilità storica non disponibile.", "tenute_pct": None, "caso_pct": None, "test": None}
    anni = f"{str(aff.get('dal', ''))[:4]}–{str(aff.get('fino', ''))[:4]}".strip("–")
    # solo la tenuta contro i livelli casuali: il dato «rotture accettate che proseguono» non si usa (revisione indipendente:
    # nel 53–77% dei casi il movimento era già avvenuto quando l'accettazione diventava nota, non è una previsione)
    s = f"Tiene nel {_pct(t)} dei {n} test (incluse false rotture) contro il {_pct(c)} di livelli casuali: "
    if voce.get("meglio_del_caso"):
        s += "meglio dei livelli casuali nello studio, ma resta contesto e non un segnale"
    elif float(t) > float(c):
        s += "nessun vantaggio dimostrato, differenza non significativa"
    else:
        s += "nessun vantaggio dimostrato"
    s += f" ({anni})." if anni else "."
    if int(n) < POCHI_TEST:
        s += f" Pochi casi ({n} test): numeri poco stabili."
    return {"frase": s, "tenute_pct": float(t), "caso_pct": float(c), "test": int(n)}


def carica_affidabilita(path: Path = AFFIDABILITA_FILE) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception as e:  # noqa: BLE001
        print(f"[livelli_famiglie] affidabilità non letta ({path.name}: {e!r})")
        return {}


# ------------------------------------------------------------------------------------------------------------ giro orario
def controlla_orario(h: pd.DataFrame | None, src: str | None, d: pd.DataFrame, t: pd.Timestamp) -> tuple[pd.DataFrame | None, str | None]:
    """Controlli di qualità dell'orario per L5/L6. Ritorna (orario utilizzabile o None, nota per la legenda o None)."""
    if h is None or not len(h):
        return None, "Candele orarie non disponibili (Binance spot e Coinbase): profilo non calcolato in questo giro."
    x = h[(h.index >= t - pd.Timedelta(days=GIORNI_PROFILO)) & (h.index < t)]
    attese = GIORNI_PROFILO * 24
    if len(x) < MIN_COPERTURA * attese:
        return None, f"Solo {len(x)} ore su {attese} nella finestra di 30 giorni ({src}): profilo non calcolato."
    note = []
    if len(x) < attese:
        note.append(f"{attese - len(x)} ore mancanti su {attese} ({src})")
    ieri = t - pd.Timedelta(days=1)
    t23 = t - pd.Timedelta(hours=1)
    if ieri in d.index and t23 in x.index:
        sc = abs(float(x.loc[t23, "close"]) / float(d.loc[ieri, "close"]) - 1)
        if sc > MAX_SCARTO:
            print(f"[livelli_famiglie] ATTENZIONE: chiusura oraria 23:00 diversa dalla giornaliera del {ieri:%d/%m} di {sc:.1%}")
            note.append(f"orario e giornaliero del {ieri:%d/%m} differiscono del {sc * 100:.1f}%")
    if src and src != "Binance spot":
        note.append(f"orario da {src} (lo studio usa Binance spot): profilo indicativo")
    if not note:
        return x, None
    s = "; ".join(note)
    return x, s[0].upper() + s[1:] + "."


def build(f: pd.DataFrame, now: pd.Timestamp | None = None, h: pd.DataFrame | None = None, src: str | None = None,
          scarica: bool = True, aff: dict | None = None) -> dict:
    """report["livelli_famiglie"]. f = feature giornaliere (open/high/low/close); h, src = candele orarie già lette (altrimenti
    avvisi_mercato.hourly_giro se scarica=True). Livelli del giorno UTC di `now`, calcolati con dati fino al giorno prima."""
    now = now if now is not None else pd.Timestamp.now("UTC").tz_localize(None)
    t = now.floor("D")
    d = f[["open", "high", "low", "close"]].dropna()
    d = d[d.index < t]
    if not len(d):
        raise ValueError("feature giornaliere vuote")
    if h is None and scarica:
        from .avvisi_mercato import hourly_giro
        h, src = hourly_giro(ASSET, now)
    hx, nota_h = controlla_orario(h, src, d, t)
    ultimo = d.index[-1]
    nota_d = None
    if ultimo < t - pd.Timedelta(days=1):
        nota_d = f"Dati giornalieri fermi al {ultimo:%d/%m/%Y}: livelli calcolati fino a quel giorno."
        print(f"[livelli_famiglie] ATTENZIONE: giornaliero fermo al {ultimo.date()} (atteso {(t - pd.Timedelta(days=1)).date()})")
    prezzo, fonte_px = float(d["close"].iloc[-1]), "chiusura giornaliera"
    if h is not None and len(h):
        eta = (now - (h.index[-1] + pd.Timedelta(hours=1))) / pd.Timedelta(hours=1)
        if eta <= MAX_ETA_H:
            prezzo, fonte_px = float(h["close"].iloc[-1]), f"ultima ora chiusa ({src})"
    lv = livelli_giorno(d, hx, ultimo + pd.Timedelta(days=1))
    aff = carica_affidabilita() if aff is None else aff
    fams = []
    for fam in ("L1", "L2", "L3", "L4", "L5", "L6"):
        nota = nota_d
        if fam in ("L5", "L6"):
            if hx is None:
                nota = nota_h
            elif nota_h:
                nota = " ".join(x for x in (nota_d, nota_h) if x)
        righe = scegli(fam, lv.get(fam) or [], prezzo)
        if fam == "L5" and hx is not None and not lv.get("L5"):
            nota = " ".join(x for x in (nota, "Volume orario non disponibile: profilo di volume non calcolato.") if x)
        if not righe and nota is None:
            nota = (_fuori(lv[fam], prezzo) if lv.get(fam) else
                    "Livello non calcolabile (storia troppo corta)." if fam in ("L2", "L3") else "Nessun livello calcolato.")
        fams.append({"id": fam, "nome": NOMI[fam], "descrizione": DESCRIZIONI[fam], "affidabilita": frase(fam, aff),
                     "livelli": righe, "nota": nota})
    n = {x["id"]: len(x["livelli"]) for x in fams}
    print(f"[livelli_famiglie] BTC {_usd(prezzo)} ({fonte_px}), livelli del {(ultimo + pd.Timedelta(days=1)).date()} "
          f"con dati fino al {ultimo.date()}: {n}" + (f" · L5/L6: {nota_h}" if nota_h else ""))
    return {"asset": ASSET, "prezzo": round(prezzo, 2), "calcolato_al": now.strftime("%Y-%m-%d %H:%M UTC"),
            "fonte_affidabilita": FONTE_AFFIDABILITA, "famiglie": fams}
