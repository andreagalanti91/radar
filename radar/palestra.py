"""Palestra giornaliera sulla carta (research/palestra: PREREG 1–3, risultati.txt, risultati2.txt, risultati3.txt).
Dieci regole giornaliere su BTC, ETH, SOL e TRX, ognuna con TP ≤ 15% e SL ≤ 10%. Ogni giorno chiuso: (1) si seguono le operazioni virtuali di TUTTE le regole con i dati dell'archivio Binance (prezzi, volume,
flusso perp, open interest) e il funding di OKX; (2) si aggiornano le pagelle; (3) una regola diventa titolare o torna riserva da sola; (4) solo le titolari aprono operazioni nel conto di carta da 10.000 $.
Nessun ordine, nessun avviso, W3.2 non cambia. Il passato non si riscrive. Stato: data/palestra.json, data/palestra_dati.csv (450 giorni di candele); partono da research/palestra/seme*.
"""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import data as D

FILE, STORIA, SEME = "palestra.json", "palestra_dati.csv", Path(__file__).resolve().parents[1] / "research" / "palestra"
MONETE = ("BTC", "ETH", "SOL", "TRX")
COL = ["open", "high", "low", "close", "volume", "tbv", "funding", "oi", "w"]
GIORNI_STORIA = 450
# costanti dello studio (research/palestra/pal.py, run3.py): non si cambiano senza un nuovo PREREG
SL_ATR, RAPPORTO, TEMPO, COSTO = 1.5, 1.5, 20, 0.0015
SL_MIN, SL_MAX, TP_MIN, TP_MAX = 0.03, 0.10, 0.05, 0.15
META, PRUDENZA, DEV, MINIMO = 2 * 365, 30, 1.1, 40
SU, GIU, CANDIDATA = 0.975, 0.80, 0.95
CAPITALE, RISCHIO, CALO, FRENO_MIN = 10000.0, 0.01, 0.10, 0.25
ORA_MAX = 18                     # dopo quest'ora UTC il segnale di ieri è vecchio: non si entra
CON_FLUSSO = ("R6", "R7", "R9")  # serve l'archivio Binance del giorno (arriva verso le 10 UTC)
NOMI = {"R1": "Rottura dei 20 giorni con volume", "R2": "Rottura dei 55 giorni", "R3": "Compressione e rottura", "R4": "Ritracciamento nel trend", "R5": "Capitolazione",
        "R6": "Spinta del flusso perp", "R7": "Assorbimento", "R8": "Funding estremo", "R9": "Pulizia dell'open interest", "R12": "Ritracciamento nel verso di W3.2"}
RIF = {"dal": "2022-01-01", "al": "2026-12-21", "cagr": 4.6, "calo": -6.5, "n": 164, "vinte": 54, "vinta": 7.8, "persa": -6.4, "w32_cagr": 14.5, "insieme_cagr": 18.4, "insieme_calo": -10.0, "p_insieme": 0.17}
REGOLE = [
    "Dieci regole osservano ogni giorno BTC, ETH, SOL e TRX. Usano prezzo, volume, flusso dei perpetui, funding e open interest.",
    "Ogni operazione ha uno stop fra 3% e 10% e un obiettivo fra 5% e 15%, secondo quanto si muove la moneta. Dopo 20 giorni si chiude comunque.",
    "Ogni giorno si guarda com'è finita ogni operazione, anche di prova, e si aggiorna il voto della regola. I risultati più vecchi contano meno.",
    "Solo le regole titolari operano nel conto. Una riserva è promossa da sola con almeno il 97,5% di probabilità di avere un vantaggio; una titolare torna riserva sotto l'80%.",
    "Si rischia l'1% del conto a operazione, meno se il conto è in calo. L'obiettivo è restare entro il 10% di calo: non è una garanzia.",
    "È tutto sulla carta: nessun ordine viene inviato e W3.2 non cambia."]


# ---------------------------------------------------------------- fonti (sostituibili nei test)
class Rete:
    OKX = "https://www.okx.com/api/v5/"

    def _okx(self, via: str, **p) -> list:
        j = D._get(self.OKX + via, p).json()
        if j.get("code") != "0":
            raise RuntimeError(f"OKX {via}: {j.get('msg')}")
        return j["data"]

    def archivio(self, a: str, g: date) -> dict | None:
        """Giorno chiuso dell'archivio Binance; None se non è ancora pubblicato."""
        k = D._zip_csv(f"{D.ARCHIVE}/daily/klines/{a}USDT/1d/{a}USDT-1d-{g}.zip", "open_time")
        if k is None or not len(k):
            return None
        k = D._klines_to_daily(k).iloc[-1]
        m = D._zip_csv(f"{D.ARCHIVE}/daily/metrics/{a}USDT/{a}USDT-metrics-{g}.zip", "create_time")
        oi = pd.to_numeric(m["sum_open_interest"], errors="coerce") if m is not None and len(m) else pd.Series(dtype=float)
        oi = oi[oi > 0]
        return {**{c: float(k[c]) for c in ("open", "high", "low", "close", "volume")}, "tbv": float(k["taker_buy_volume"]), "oi": float(oi.iloc[-1]) if len(oi) else math.nan}

    def candele(self, a: str) -> pd.DataFrame:
        """Candele giornaliere UTC di OKX già chiuse."""
        d = pd.DataFrame([r[:9] for r in self._okx("market/candles", instId=f"{a}-USDT-SWAP", bar="1Dutc", limit=60)], columns=["t", "open", "high", "low", "close", "c", "volume", "q", "chiusa"])
        d = d[d["chiusa"] == "1"]
        d.index = pd.to_datetime(d["t"].astype("int64"), unit="ms")
        return d[["open", "high", "low", "close", "volume"]].astype(float).sort_index()

    def orarie(self, a: str) -> list[list[float]]:
        """[inizio in ms, apertura, massimo, minimo, chiusura] dalla più vecchia; l'ultima può essere in corso."""
        return sorted([int(r[0]), *map(float, r[1:5])] for r in self._okx("market/candles", instId=f"{a}-USDT-SWAP", bar="1H", limit=300))

    def funding(self, a: str) -> list[tuple[int, float]]:
        return sorted((int(r["fundingTime"]), float(r["realizedRate"] or r["fundingRate"])) for r in self._okx("public/funding-rate-history", instId=f"{a}-USDT-SWAP", limit=100))

    def prezzo(self, a: str) -> float:
        return float(self._okx("market/ticker", instId=f"{a}-USDT-SWAP")[0]["last"])


# ---------------------------------------------------------------- regole (identiche a research/palestra/pal.py)
def _z(s: pd.Series, n: int) -> pd.Series:
    r = s.rolling(n, min_periods=n // 2)
    return (s - r.mean()) / r.std()


def _rsi(c: pd.Series, n: int) -> pd.Series:
    d = c.diff()
    u, g = (v.ewm(alpha=1 / n, adjust=False).mean() for v in (d.clip(lower=0), -d.clip(upper=0)))
    return 100 - 100 / (1 + u / g.replace(0, 1e-12))


def segnali(x: pd.DataFrame) -> pd.DataFrame:
    """Una colonna per regola (+1 long, −1 short, 0 niente) alla chiusura di ogni giorno, più `atr` (parte del prezzo)."""
    c, h, lo, v = x["close"], x["high"], x["low"], x["volume"]
    atr = pd.concat([h - lo, (h - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1).rolling(14).mean() / c
    s20, s100, sd = c.rolling(20).mean(), c.rolling(100).mean(), c.rolling(20).std()
    r3, r5, sig, rsi = c.pct_change(3), c.pct_change(5), c.pct_change().rolling(20).std(), _rsi(c, 3)
    vz, vr = _z(np.log(v.replace(0, np.nan)), 60).fillna(0), v / v.rolling(20).mean().shift()
    fz = _z((2 * x["tbv"] - v).rolling(3).sum() / v.rolling(3).sum(), 180)
    fq = x["funding"].fillna(0).rolling(7).sum().rolling(365, min_periods=120).rank(pct=True)
    oi3 = x["oi"].ffill(limit=2).pct_change(3, fill_method=None)
    sq = (4 * sd / s20).rolling(120).rank(pct=True).shift() <= .2
    g3 = r3 / (sig.shift(3) * 3 ** .5)
    ok = atr.notna() & s100.notna()
    R = {"R1": ((c > h.rolling(20).max().shift()) & (vr > 1.5), (c < lo.rolling(20).min().shift()) & (vr > 1.5)),
         "R2": (c > h.rolling(55).max().shift(), c < lo.rolling(55).min().shift()),
         "R3": (sq & (c > s20 + 2 * sd), sq & (c < s20 - 2 * sd)),
         "R4": ((c > s100) & (s20 > s100) & (rsi < 15), (c < s100) & (s20 < s100) & (rsi > 85)),
         "R5": ((g3 < -2.5) & (vz > 1.5), (g3 > 2.5) & (vz > 1.5)),
         "R6": ((fz > 1.5) & (r3 > 0), (fz < -1.5) & (r3 < 0)),
         "R7": ((r5 < 0) & (fz > 1), (r5 > 0) & (fz < -1)),
         "R8": ((fq < .1) & (c > s20) & (c.shift() <= s20.shift()), (fq > .9) & (c < s20) & (c.shift() >= s20.shift())),
         "R9": ((oi3 < -.1) & (r3 < -.05), (oi3 < -.1) & (r3 > .05)),
         "R12": ((x["w"] > 0) & (rsi < 30), (x["w"] < 0) & (rsi > 70))}
    return pd.DataFrame({k: (a & ok).astype(int) - (b & ok).astype(int) for k, (a, b) in R.items()}).assign(atr=atr)


def misure(atr: float) -> tuple[float, float]:
    """(stop, obiettivo) in parte del prezzo."""
    sl = min(max(SL_ATR * atr, SL_MIN), SL_MAX)
    return round(sl, 6), round(min(max(RAPPORTO * sl, TP_MIN), TP_MAX), 6)


def tocca(d: int, base: float, sl: float, tp: float, o: float, h: float, lo: float) -> float | None:
    """Rendimento all'uscita dentro una candela, None se non esce. Apertura oltre lo stop = si esce lì; toccati entrambi = stop."""
    ro, rs, rt = (d * (p / base - 1) for p in (o, lo if d > 0 else h, h if d > 0 else lo))
    return ro if ro <= -sl else -sl if rs <= -sl else tp if rt >= tp else None


# ---------------------------------------------------------------- apprendimento: un giorno chiuso
def prob(p: dict) -> float:
    return 0.5 * (1 + math.erf(p["s"] / math.sqrt(p["w"] + PRUDENZA) / DEV / math.sqrt(2)))


def impara(reg: dict, X: dict[str, pd.DataFrame], g: date) -> list[tuple[str, str, int, float]]:
    """Porta avanti di un giorno operazioni virtuali, pagelle e promozioni. Ritorna i segnali nuovi (regola, moneta, verso, atr)."""
    t, k, chiusi, vivi = pd.Timestamp(g), 0.5 ** (1 / META), [], []
    for v in reg["virtuali"]:
        r = X[v["a"]].loc[t]
        if v["ing"] is None:
            v["ing"] = float(r["open"])
        v["giorni"] += 1
        v["car"] += v["d"] * (0.0 if pd.isna(r["funding"]) else float(r["funding"]))
        e = tocca(v["d"], v["ing"], v["sl"], v["tp"], r["open"], r["high"], r["low"])
        if e is None and v["giorni"] >= TEMPO:
            e = v["d"] * (r["close"] / v["ing"] - 1)
        if e is None:
            vivi.append(v)
        else:
            chiusi.append({"r": v["r"], "a": v["a"], "d": v["d"], "g": v["g"], "R": round((e - v["car"] - 2 * COSTO) / v["sl"], 3)})
    reg["virtuali"] = vivi
    P = reg["punteggi"]
    for p in P.values():
        p["s"] *= k
        p["w"] *= k
    for c in chiusi:
        p = P[c["r"]]
        p["s"] += min(max(c["R"], -1.5), 1.6)
        p["w"] += 1
        p["n"] += 1
    cambi = []
    for n, p in P.items():
        q = prob(p)
        nuovo = "titolare" if p["stato"] == "riserva" and q >= SU and p["w"] >= MINIMO else "riserva" if p["stato"] == "titolare" and q < GIU else None
        if nuovo:
            p["stato"] = nuovo
            cambi.append([str(g), n, nuovo, round(q, 3)])
    reg["promozioni"] += cambi
    nuovi, aperte = [], {(v["r"], v["a"], v["d"]) for v in vivi}
    for a in MONETE:
        s = segnali(X[a].loc[:t]).iloc[-1]
        for n in NOMI:
            d = int(s[n])
            if d and (n, a, d) not in aperte:
                sl, tp = misure(float(s["atr"]))
                reg["virtuali"].append({"r": n, "a": a, "d": d, "g": str(g), "ing": None, "sl": sl, "tp": tp, "giorni": 0, "car": 0.0})
                nuovi.append((n, a, d, float(s["atr"])))
    reg["fino"] = str(g)
    reg["diario"] = (reg["diario"] + [{"g": str(g), "nuovi": len(nuovi), "chiusi": chiusi, "cambi": [c[1:] for c in cambi]}])[-60:]
    return nuovi


# ---------------------------------------------------------------- conto di carta
def _ms(s: str) -> int:
    return int(datetime.fromisoformat(s).timestamp() * 1000)


def _utile(p: dict, rend: float, fund: float) -> float:
    return p["noz"] * (rend - fund - 2 * COSTO)


def controlla(reg: dict, rete: Rete, now: datetime) -> bool:
    """Uscite delle operazioni aperte sulle candele orarie dall'ora dopo l'ingresso. True se cambia qualcosa."""
    C, cambia, vive = reg["conto"], False, []
    for p in C["aperte"]:
        t0, fine = _ms(p["entrata"]), _ms(p["scade"])
        pag = [(t, r) for t, r in rete.funding(p["a"]) if t > t0]
        esito = None
        for t, o, h, lo, c in rete.orarie(p["a"]):
            if t <= t0 or t < p["visto"]:
                continue
            if t >= fine:
                esito = (p["d"] * (o / p["px"] - 1), "tempo", t)
            else:
                e = tocca(p["d"], p["px"], p["sl"], p["tp"], o, h, lo)
                esito = None if e is None else (e, "obiettivo" if e > 0 else "stop", t)
            p["visto"], p["ora"] = t, c
            cambia = True
            if esito:
                break
        if not esito:
            p["fund"] = round(p["d"] * sum(r for _, r in pag), 6)
            vive.append(p)
            continue
        rend, perche, t = esito
        f = p["d"] * sum(r for q, r in pag if q <= t)
        u = _utile(p, rend, f)
        C["cassa"] += u
        C["chiuse"].append({k: p[k] for k in ("a", "d", "r", "entrata", "px", "sl", "tp")} | {"uscita": datetime.fromtimestamp(t / 1000, timezone.utc).isoformat(timespec="minutes"),
                           "perche": perche, "pct": round(100 * (rend - f - 2 * COSTO), 2), "utile": round(u, 2)})
    C["aperte"] = vive
    return cambia


def valore(C: dict) -> float:
    return C["cassa"] + sum(_utile(p, p["d"] * (p["ora"] / p["px"] - 1), p["fund"]) for p in C["aperte"])


def entra(reg: dict, seg: list[tuple[str, str, int, float]], g: date, rete: Rete, now: datetime) -> bool:
    """Apre nel conto i segnali delle regole titolari del giorno `g`, una posizione per moneta, al prezzo di adesso."""
    C, cambia, P = reg["conto"], False, reg["punteggi"]
    for n, a, d, atr in sorted((s for s in seg if P[s[0]]["stato"] == "titolare"), key=lambda s: -prob(P[s[0]])):
        k = f"{g}|{n}|{a}"
        if k in reg["visti"]:
            continue
        reg["visti"] = (reg["visti"] + [k])[-200:]
        cambia = True
        if any(p["a"] == a for p in C["aperte"]):
            continue
        if now.date() != g + timedelta(days=1) or now.hour >= ORA_MAX:
            reg["saltati"] = (reg["saltati"] + [{"g": str(g), "r": n, "a": a, "d": d}])[-30:]
            continue
        px, (sl, tp), v = rete.prezzo(a), misure(atr), valore(C)
        freno = max(FRENO_MIN, 1 + (v / C["picco"] - 1) / CALO)
        C["aperte"].append({"a": a, "d": d, "r": n, "g": str(g), "entrata": now.astimezone(timezone.utc).isoformat(timespec="minutes"), "px": px, "sl": sl, "tp": tp, "noz": round(RISCHIO * freno * v / sl, 2),
                            "scade": f"{g + timedelta(days=1 + TEMPO)}T00:00+00:00", "visto": 0, "ora": px, "fund": 0.0})
        print(f"[radar] palestra sulla carta: {n} {'long' if d > 0 else 'short'} {a} a {px}")
    return cambia


# ---------------------------------------------------------------- giro
def _verso(report: dict, a: str) -> int:
    w = (report or {}).get("weekly_eth" if a == "ETH" else "weekly") or {}
    return {"long": 1, "short": -1}.get(w.get("side"), 0) if w.get("status") in ("aperto", "uscita") else 0


def _leggi(dd: Path) -> tuple[dict, dict[str, pd.DataFrame], bool]:
    f, s = dd / FILE, dd / STORIA
    nuovo = not f.exists()
    if nuovo:                    # primo giro: da ciò che lo studio ha imparato fino al 21/12/2026
        reg = {"versione": 1, "avvio": None, **json.loads((SEME / "seme.json").read_text()), "diario": [], "visti": [], "saltati": [],
               "conto": {"capitale": CAPITALE, "cassa": CAPITALE, "picco": CAPITALE, "aperte": [], "chiuse": [], "righe": []}}
        s = SEME / "seme_dati.csv"
    else:
        reg = json.loads(f.read_text())      # file illeggibile = errore: mai ripartire da capo
    d = pd.read_csv(s, parse_dates=["date"])
    return reg, {a: d[d["moneta"] == a].drop_duplicates("date", keep="last").set_index("date")[COL].astype(float).sort_index() for a in MONETE}, nuovo


def _salva(dd: Path, reg: dict, X: dict[str, pd.DataFrame], dati: bool) -> None:
    if dati:
        t = pd.concat([x.tail(GIORNI_STORIA).assign(moneta=a) for a, x in X.items()]).rename_axis("date").reset_index()
        D.write_atomic(dd / STORIA, t[["date", "moneta", *COL]].to_csv(index=False, float_format="%.8g", date_format="%Y-%m-%d"))
    D.write_atomic(dd / FILE, json.dumps(reg, ensure_ascii=False, indent=1) + "\n")


def _riga_okx(a: str, x: pd.DataFrame, k: pd.DataFrame, g: date) -> dict | None:
    """Il giorno `g` dalle candele OKX, col volume riportato alla scala di Binance. Senza flusso e open interest."""
    t = pd.Timestamp(g)
    if t not in k.index:
        return None
    com = x.index.intersection(k.index)[-28:]
    q = float((x.loc[com, "volume"] / k.loc[com, "volume"]).median()) if len(com) >= 10 else math.nan
    return {**k.loc[t, ["open", "high", "low", "close"]].to_dict(), "volume": k.loc[t, "volume"] * q, "tbv": math.nan, "oi": math.nan}


def giro(report: dict | None, data_dir, now: datetime, rete: Rete | None = None) -> dict:
    dd, rete = Path(data_dir), rete or Rete()
    now = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    reg, X, nuovo = _leggi(dd)
    ieri, dati, cambia = now.date() - timedelta(days=1), False, nuovo
    if nuovo:
        reg["avvio"] = str(now.date())
        reg["conto"]["righe"] = [[str(now.date()), CAPITALE]]
    cambia |= controlla(reg, rete, now)
    C = reg["conto"]
    C["picco"] = max(C["picco"], valore(C))
    fund = {}

    def riga(a: str, r: dict, g: date) -> pd.DataFrame:
        if a not in fund:
            f = pd.Series({t: v for t, v in rete.funding(a)}, dtype=float)
            fund[a] = f.groupby(pd.to_datetime(f.index, unit="ms").normalize()).sum() if len(f) else f
        r = {**r, "funding": float(fund[a].get(pd.Timestamp(g), math.nan)), "w": _verso(report, a)}
        x = X[a].copy()
        x.loc[pd.Timestamp(g)] = [r[c] for c in COL]
        return x.sort_index()

    okx: dict[str, pd.DataFrame] = {}
    # 1 · giorni chiusi dell'archivio: si impara (dopo 3 giorni senza archivio valgono le candele OKX, senza flusso)
    for i in range(10):
        g = date.fromisoformat(reg["fino"]) + timedelta(days=1)
        if g > ieri:
            break
        R = {}
        for a in MONETE:
            R[a] = rete.archivio(a, g)
            if R[a] is None and (now.date() - g).days > 3:
                okx.setdefault(a, rete.candele(a))
                R[a] = _riga_okx(a, X[a], okx[a], g)
            if R[a] is None:
                break
        if any(R.get(a) is None for a in MONETE):
            break
        X = {a: riga(a, R[a], g) for a in MONETE}
        seg = impara(reg, X, g)
        dati = cambia = True
        entra(reg, seg if g == ieri else [], g, rete, now)
    # 2 · ieri, subito dopo la chiusura, con le candele OKX: solo per entrare in tempo, non per imparare
    if reg["fino"] < str(ieri) and reg.get("provati") != str(ieri) and reg["fino"] == str(ieri - timedelta(days=1)):
        for a in MONETE:
            okx.setdefault(a, rete.candele(a))
        R = {a: _riga_okx(a, X[a], okx[a], ieri) for a in MONETE}
        if all(R.values()):
            ap, seg = {(v["r"], v["a"], v["d"]) for v in reg["virtuali"]}, []
            for a in MONETE:
                s = segnali(riga(a, R[a], ieri)).iloc[-1]
                seg += [(n, a, int(s[n]), float(s["atr"])) for n in NOMI if n not in CON_FLUSSO and s[n] and (n, a, int(s[n])) not in ap]
            entra(reg, seg, ieri, rete, now)
            reg["provati"], cambia = str(ieri), True
    if C["righe"][-1][0] < str(now.date()):          # una riga al giorno, al primo giro del giorno
        C["righe"].append([str(now.date()), round(valore(C), 2)])
        cambia = True
    if cambia:
        _salva(dd, reg, X, dati or nuovo)
    return build(reg, now)


def build(reg: dict, now: datetime) -> dict:
    """Sezione per la dashboard."""
    C, P = reg["conto"], reg["punteggi"]
    v, serie = valore(C), pd.Series([r[1] for r in C["righe"]] + [valore(C)])
    pag = [{"r": n, "n": NOMI[n], "stato": "candidata" if p["stato"] == "riserva" and prob(p) >= CANDIDATA else p["stato"], "p": round(100 * min(.99, max(.01, prob(p)))), "R": round(p["s"] / (p["w"] + PRUDENZA), 2),
            "casi": p["n"], "ora": sum(x["r"] == n for x in reg["virtuali"])} for n, p in P.items()]
    pag.sort(key=lambda x: (x["stato"] != "titolare", -x["p"]))
    ap = [{**{k: p[k] for k in ("a", "d", "r", "entrata", "px", "ora", "noz")}, "sl": p["px"] * (1 - p["d"] * p["sl"]), "tp": p["px"] * (1 + p["d"] * p["tp"]), "slp": round(-100 * p["sl"], 1), "tpp": round(100 * p["tp"], 1),
           "scade": p["scade"][:10], "utile": round(_utile(p, p["d"] * (p["ora"] / p["px"] - 1), p["fund"]), 2), "pct": round(100 * (p["d"] * (p["ora"] / p["px"] - 1) - p["fund"] - 2 * COSTO), 1)} for p in C["aperte"]]
    dia = [{"g": x["g"], "nuovi": x["nuovi"], "chiusi": len(x["chiusi"]), "buoni": sum(c["R"] > 0 for c in x["chiusi"]), "cambi": [[c[0], c[1]] for c in x["cambi"]]} for x in reg["diario"][-7:]][::-1]
    return {"avvio": reg["avvio"], "fino": reg["fino"], "capitale": C["capitale"], "valore": round(v, 2), "ris": round(v - C["capitale"], 2), "pct": round(100 * (v / C["capitale"] - 1), 2),
            "calo": round(100 * float((serie / serie.cummax() - 1).min()), 1), "calo_max": -100 * CALO, "aperte": ap, "chiuse": C["chiuse"][-12:][::-1], "n_chiuse": len(C["chiuse"]), "righe": C["righe"][-120:], "pagelle": pag, "diario": dia,
            "promozioni": reg["promozioni"][-6:][::-1], "saltati": len(reg["saltati"]), "nomi": NOMI, "regole": REGOLE, "rif": RIF, "ritardo": (now.date() - date.fromisoformat(reg["fino"])).days > 3}
