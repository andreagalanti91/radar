"""Prova sulla carta del range settimanale (24/12/2026): riconquista del mid, versioni 4h e 1h. Sola osservazione: nessun ordine, nessun avviso,
nessun effetto su W3.2. Regole e verdetto: research/range_swing/PREREG_CARTA.md; studio: research/range_swing/RISULTATI.md.

Ogni giro: candele spot da 15 minuti CHIUSE (data-api.binance.vision), chiusura delle operazioni aperte, ricerca di segnali nuovi. Un segnale visto al giro
delle hh:mm entra all'apertura della candela da 15 minuti successiva. Stato in data/range_carta.json (scrittura atomica; ciò che è scritto non si ricalcola).

Uso: python -m radar.range_carta"""
from __future__ import annotations
import json, math, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
import requests

FILE = Path(__file__).resolve().parents[1] / "data" / "range_carta.json"
URL = "https://data-api.binance.vision/api/v3/klines"
CONTROLLO = ["ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "LTC", "LINK", "BCH", "TRX", "AVAX"]
VERS = {"4h": dict(ore=4, giorni=30), "1h": dict(ore=1, giorni=14)}
CAP, RISCHIO, COSTO, FUND, Q15 = 10000.0, .02, .0014, .0003, pd.Timedelta(minutes=15)
ETA_MAX = pd.Timedelta(hours=3)          # un segnale più vecchio, visto in ritardo, si conta come perso
COLT = ["t", "open", "high", "low", "close", "q", "tbq"]


def candele(sym, intervallo, n, ora, get=requests.get):
    """Ultime n candele CHIUSE a `ora` (UTC)."""
    passo = pd.Timedelta(intervallo.replace("m", "min")); fine = pd.Timestamp(ora).floor(passo); da = fine - n * passo; out = []
    while da < fine:
        r = get(URL, params=dict(symbol=f"{sym}USDT", interval=intervallo, startTime=int(da.timestamp() * 1000), endTime=int(fine.timestamp() * 1000) - 1, limit=1000), timeout=15)
        r.raise_for_status(); k = r.json()
        if not k: break
        out += k; da = pd.Timestamp(k[-1][0], unit="ms") + passo
        if len(k) < 1000: break
    d = pd.DataFrame([[pd.Timestamp(x[0], unit="ms"), *(float(x[j]) for j in (1, 2, 3, 4, 7, 10))] for x in out], columns=COLT).drop_duplicates("t").set_index("t")
    if not len(d) or d.index[-1] < fine - 2 * passo: raise ValueError(f"{sym}: candele {intervallo} non aggiornate")
    return d


def piena(d):
    """Griglia continua: una candela mancante vale il prezzo precedente, senza volume."""
    d = d.reindex(pd.date_range(d.index[0], d.index[-1], freq=Q15)); d["close"] = d.close.ffill()
    for k in ("open", "high", "low"): d[k] = d[k].fillna(d.close)
    return d.fillna({"q": 0.0, "tbq": 0.0})


def segnali(d, giorni_c, vers):
    """d: 15 minuti continui che iniziano a mezzanotte UTC; giorni_c: chiusure giornaliere complete. Ritorna i segnali con l'istante in cui diventano validi."""
    ore = VERS[vers]["ore"]; f = 4 * ore; n = len(d) // f; d = d.iloc[:n * f]; H, L, C, V, B = (d[k].values.reshape(n, f) for k in ("high", "low", "close", "q", "tbq"))
    h, l, c, v, b = H.max(1), L.min(1), C[:, -1], V.sum(1), B.sum(1); pc = np.r_[np.nan, c[:-1]]; tr = np.where(np.isnan(pc), h - l, np.fmax(h, pc) - np.fmin(l, pc)); atr = tr.copy()
    for i in range(1, n): atr[i] = (atr[i - 1] * 13 + tr[i]) / 14
    tp = (d.high + d.low + d.close) / 3; pv = tp * d.q
    vw = lambda k: (pv.groupby(k).cumsum() / d.q.groupby(k).cumsum()).ffill().values[f - 1::f]
    vm, vg = vw(d.index.year * 12 + d.index.month), vw(d.index.normalize()); lun = d.index.normalize() - pd.to_timedelta(d.index.weekday, unit="D")
    W = {}                                                    # settimane complete: massimo, minimo, POC, spostamento/ampiezza
    for g, x in d.groupby(lun):
        if len(x) < 7 * 96: continue
        hi, lo = x.high.max(), x.low.min(); j = ((tp[x.index] - lo) / (hi - lo) * 60).astype(int).clip(0, 59); k = np.bincount(j, x.q, 60).argmax(); W[g] = (hi, lo, lo + (k + .5) * (hi - lo) / 60, abs(x.close.iloc[-1] - x.close.iloc[0]) / (hi - lo))
    apre = d.index[::f]; sett = lun[::f] - pd.Timedelta(days=7); sma = giorni_c.rolling(200).mean(); T = np.sign(giorni_c - sma).fillna(0); out = []
    for s in (1, -1):
        pronto = False
        for i in range(max(30, 2), n):
            w = W.get(sett[i])
            if w is None or W.get(sett[i - 2]) is None: continue
            hi, lo, poc, lat = w; q = (hi - lo) / 4; m = (hi + lo) / 2; seg = pronto and (pc[i] - m) * s <= 0 < (c[i] - m) * s
            basso, alto = l[i] <= lo + q, h[i] >= hi - q; vicino, lontano = (basso, alto) if s > 0 else (alto, basso)
            if seg: pronto = False
            if vicino and not lontano: pronto = True
            elif lontano: pronto = False
            if not seg: continue
            fine = apre[i] + pd.Timedelta(hours=ore); g = fine.normalize() - pd.Timedelta(days=1); t = T.get(g, 0)
            conf = [v[i] > 1.5 * v[i - 20:i].mean(), v[i] > 0 and (2 * b[i] / v[i] - 1) * s > 0, (c[i] - vm[i]) * s > 0, (c[i] - vg[i]) * s > 0, (poc - c[i]) * s > 0, t == s, lat <= .3]
            if (vers == "4h" and not conf[2]) or (vers == "1h" and sum(conf) < 4): continue
            stop = l[i - 4:i + 1].min() - atr[i] / 4 if s > 0 else h[i - 4:i + 1].max() + atr[i] / 4
            out.append(dict(t=fine, lato=s, stop=float(stop), tp=float(hi if s > 0 else lo) if vers == "4h" else None, conferme=int(sum(conf))))
    return sorted(out, key=lambda x: x["t"])


def apri(sg, p, vers):
    """Prezzo d'ingresso noto: distanze di stop e obiettivo, o None se l'operazione non è ammessa."""
    s = sg["lato"]; r = (p - sg["stop"]) * s / p
    if r <= 0: return None
    r = max(r, .005); g = 2 * r if sg["tp"] is None else (sg["tp"] - p) * s / p
    return None if r > .10 or g < .007 else (r, g)


def segui(o, d, vers):
    """Avanza un'operazione aperta sulle candele chiuse. True se è finita."""
    s, p = o["lato"], o["prezzo"]; S, G = p * (1 - s * o["sd"]), p * (1 + s * o["td"]); t0 = pd.Timestamp(o["ingresso"]); fine = t0 + pd.Timedelta(days=VERS[vers]["giorni"])
    for t, k in d[d.index >= pd.Timestamp(o["letta"])].iterrows():
        esce = None
        if (k.low <= S) if s > 0 else (k.high >= S): esce, m = (min(S, k.open) if s > 0 else max(S, k.open)), "stop"
        elif (k.high >= G) if s > 0 else (k.low <= G): esce, m = G, "obiettivo"
        elif t + Q15 >= fine: esce, m = k.close, "scadenza"
        gg = ((t - t0) / Q15) / 96 * FUND if s > 0 else 0.0; o["peggio"] = min(o["peggio"], ((esce if esce and m == "stop" else k.low if s > 0 else k.high) - p) * s / p - COSTO - gg); o["letta"] = str(t + Q15); o["ultimo"] = k.close
        if esce is not None: o.update(uscita=str(t + Q15), prezzo_uscita=round(float(esce), 8), motivo=m, r=(esce - p) * s / p - COSTO - gg); return True
    return False


def vuoto(): return dict(conto=CAP, picco=CAP, calo=0.0, attesa=None, aperta=None, chiuse=[], visto=None, persi=0, scartati=0)


def passo(st, d, giorni_c, vers, ora, avvio):
    """Un giro su una moneta e una versione. d: solo candele chiuse a `ora`."""
    ora = pd.Timestamp(ora); libera = pd.Timestamp(st["chiuse"][-1]["uscita"]) if st["chiuse"] else pd.Timestamp(avvio)
    def entra():
        a = st["attesa"]; t = pd.Timestamp(a["entra"])
        if t < d.index[0]: st["attesa"] = None; st["persi"] += 1   # giri fermi per settimane
        if t not in d.index: return
        p = float(d.open[t]); z = apri(a, p, vers); st["attesa"] = None
        if z is None: st["scartati"] += 1; return
        st["aperta"] = dict(lato=a["lato"], segnale=a["t"], ingresso=str(t), prezzo=p, sd=z[0], td=z[1], conferme=a["conferme"], quota=min(1.0, RISCHIO / z[0]), letta=str(t), peggio=0.0, ultimo=p)
    def chiudi():
        nonlocal libera
        o = st["aperta"]
        if o is None or not segui(o, d, vers): return
        e, q = st["conto"], o["quota"]; st["calo"] = max(st["calo"], 1 - e * (1 + q * o["peggio"]) / st["picco"]); st["conto"] = e * (1 + q * o["r"]); st["picco"] = max(st["picco"], st["conto"]); st["calo"] = max(st["calo"], 1 - st["conto"] / st["picco"])
        o["conto"] = st["conto"]; [o.pop(k) for k in ("letta", "ultimo")]; st["chiuse"].append(o); st["aperta"] = None; libera = pd.Timestamp(o["uscita"])
    if st["attesa"]: entra()
    chiudi(); visto = pd.Timestamp(st["visto"] or avvio)
    for g in segnali(d, giorni_c, vers):
        if g["t"] <= visto: continue
        st["visto"] = str(g["t"])
        if st["aperta"] or st["attesa"] or g["t"] < libera: continue
        if ora - g["t"] > ETA_MAX: st["persi"] += 1; continue
        st["attesa"] = {**g, "t": str(g["t"]), "entra": str(ora.floor(Q15) + Q15)}


def riassunto(st):
    c = st["chiuse"]; v = [o["quota"] * o["r"] for o in c]; p = -sum(x for x in v if x < 0)
    return dict(operazioni=len(c), vinte=sum(o["r"] > 0 for o in c), conto=round(st["conto"], 2), calo=round(st["calo"], 4), rapporto=round(sum(x for x in v if x > 0) / p, 2) if p else None)


def t_settimana(ops):
    """Media per operazione sul conto e t con errori raggruppati per settimana."""
    if len(ops) < 2: return (None, None)
    d = pd.DataFrame([(pd.Timestamp(o["ingresso"]).to_period("W"), o["quota"] * o["r"]) for o in ops], columns=["w", "v"]); m = d.v.mean(); g = (d.v - m).groupby(d.w).sum(); s = math.sqrt((g ** 2).sum()) / len(d)
    return float(m), (float(m / s) if s else None)


def verdetto(btc, ctrl):
    r = riassunto(btc); m, t = t_settimana(ctrl)
    if r["calo"] > .15 or (len(ctrl) >= 100 and t is not None and t < -2): return "fermata"
    if r["operazioni"] < 20 or len(ctrl) < 150: return "in prova"
    return "regge" if r["conto"] > CAP and (r["rapporto"] is None or r["rapporto"] >= 1.2) and m > 0 else "non regge"


def livelli(d):
    """Range della settimana scorsa e VWAP mensile di adesso (solo per mostrarli)."""
    lun = d.index[-1].normalize() - pd.Timedelta(days=d.index[-1].weekday()); w = d[(d.index >= lun - pd.Timedelta(days=7)) & (d.index < lun)]; m = d[(d.index.year == d.index[-1].year) & (d.index.month == d.index[-1].month)]
    hi, lo = float(w.high.max()), float(w.low.min()); return dict(basso=lo, mid=(hi + lo) / 2, alto=hi, vwap_mese=float(((m.high + m.low + m.close) / 3 * m.q).sum() / m.q.sum()), prezzo=float(d.close.iloc[-1]))


def giro(S, ora):
    ora = pd.Timestamp(ora); S = S or dict(versione=1, avvio=str(ora.floor("s")), monete={}); errori = []
    def uno(m):
        try:
            n = 40 * 96 + int((ora - ora.normalize()) / Q15); return m, piena(candele(m, "15m", n, ora)), candele(m, "1d", 260, ora).close
        except Exception as e: return m, e, None
    with ThreadPoolExecutor(4) as ex: dati = list(ex.map(uno, ["BTC", *CONTROLLO]))
    for m, d, gc in dati:
        if isinstance(d, Exception): errori.append(f"{m}: {type(d).__name__}"); continue
        x = S["monete"].setdefault(m, {k: vuoto() for k in VERS})
        for k in VERS: passo(x[k], d, gc, k, ora, S["avvio"])
        if m == "BTC": S["livelli"] = livelli(d)
    S["riepilogo"] = {}
    for k in VERS:
        ct = [o for m in CONTROLLO if m in S["monete"] for o in S["monete"][m][k]["chiuse"]]; b = S["monete"].get("BTC", {}).get(k) or vuoto(); md, t = t_settimana(ct)
        S["riepilogo"][k] = {**riassunto(b), "controllo": dict(operazioni=len(ct), vinte=sum(o["r"] > 0 for o in ct), media=md, t=t), "verdetto": verdetto(b, ct)}
    S["aggiornato"] = str(ora.floor("s")); S["errori"] = errori; return S


def main(file=FILE):
    t0 = time.time(); S = json.loads(file.read_text(encoding="utf-8")) if file.exists() else None; S = giro(S, pd.Timestamp.now("UTC").tz_localize(None))
    if "BTC" not in S["monete"]: print("[range_carta] BTC non disponibile: stato non scritto", S["errori"]); return 1
    tmp = file.with_suffix(".tmp"); tmp.write_text(json.dumps(S, ensure_ascii=False, separators=(",", ":"), default=float), encoding="utf-8"); os.replace(tmp, file)
    for k, r in S["riepilogo"].items(): b = S["monete"]["BTC"][k]; print(f"[range_carta] {k}: BTC {r['operazioni']} chiuse, conto {r['conto']:.0f} $, {'aperta' if b['aperta'] else 'in attesa di ingresso' if b['attesa'] else 'nessuna posizione'}; controllo {r['controllo']['operazioni']} chiuse; {r['verdetto']}")
    if S["errori"]: print("[range_carta] non lette:", ", ".join(S["errori"]))
    print(f"[range_carta] {time.time() - t0:.0f} s"); return 0


if __name__ == "__main__":
    sys.exit(main())
