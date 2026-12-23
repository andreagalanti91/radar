"""Scanner delle prime 50 crypto: strappi con volume insolito e quante anomalie sono accese insieme (studio: research/balzo, PREREG-4).
Ogni minuto legge le candele perp OKX di 50 monete e, in una richiesta sola, posizioni aperte e funding.
- Fa scattare l'avviso il punteggio della sentinella (movimento a 5 minuti × √volume) con una soglia unica per tutte le monete.
- Le nove anomalie si contano e si elencano nel messaggio, ma NON fanno scattare l'avviso: nello studio, a parità di avvisi, sceglierli
  per numero di confluenze è peggio (51% dentro un vero balzo contro 62%).
- Quattro o più anomalie a prezzo fermo: si registra ma non si manda (1,7 volte il normale, sotto la soglia di 2 fissata prima).
Le monete partite nello stesso verso entro 30 minuti stanno insieme: un messaggio subito, uno solo di aggiornamento alla fine.
BTC e ZEC li avvisa già radar/sentinella.py con soglie loro: qui contano solo per la «compagnia». Sono AVVISI, non ingressi.
Uso: python -m radar.confluenze ciclo --minuti 320 [--stato CARTELLA] [--prova]   ·   python -m radar.confluenze registro
"""
from __future__ import annotations

import argparse
import json
import math
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

from . import sentinella as S
from . import telegram as tg

CONF_FILE = Path(__file__).with_name("confluenze.json")          # soglie dello studio ed elenco di riserva delle monete
GECKO = "https://api.coingecko.com/api/v3/coins/markets"
FUORI = {"USDC", "USDT", "DAI", "USDE", "USDS", "USD1", "PYUSD", "RLUSD", "USDG", "FDUSD", "TUSD", "XAUT", "PAXG"}
PASSO_S, N_MONETE, M5, ORA, PAUSA_MS, GRUPPO_MS = 60, 50, 300_000, 3_600_000, S.PAUSA_MS, 30 * S.MIN_MS
BASE5, MIN_OI = 2016, 1000                                       # 7 giorni di candele a 5 minuti; campioni minimi per le posizioni
NOMI = ["prezzo", "volume a 5 minuti", "volume di un'ora", "volume spot", "flusso spot", "posizioni aperte", "rottura delle 24 ore", "compagnia", "affollamento"]


# ---------------------------------------------------------------- misure (pure)
def base(k5: np.ndarray, ora: int) -> dict | None:
    """Normale della moneta da candele a 5 minuti CHIUSE [inizio, chiusura, volume $, massimo, minimo]. None con meno di 5 giorni."""
    k = k5[k5[:, 0] + M5 <= ora][-BASE5:]
    if len(k) < 1440:
        return None
    v = k[:, 2]
    v60 = v[len(v) % 12:].reshape(-1, 12).sum(1)
    g = k[(k[:, 0] >= ora - 86_400_000 - M5) & (k[:, 0] + M5 <= ora - M5)]    # 24 ore, senza gli ultimi 5 minuti
    m5, m60 = float(np.median(v)), float(np.median(v60))
    return {"m5": m5, "m60": m60, "su": float(g[:, 3].max()), "giù": float(g[:, 4].min())} if m5 > 0 and m60 > 0 and len(g) >= 280 else None


def misura(k: np.ndarray, sg: float | None, b: dict | None) -> dict | None:
    """k = candele al minuto; l'ultima può essere in corso (volume sottostimato, mai gonfiato). None se c'è un buco nell'ultima ora."""
    if not sg or not b or len(k) < 61 or k[-1, 0] - k[-61, 0] != 60 * S.MIN_MS:
        return None
    lc, v = np.log(k[:, 1]), k[:, 2]
    r = {w: float(lc[-1] - lc[-1 - w]) for w in (5, 15, 60)}
    return {"px": float(k[-1, 1]), "sg": sg, "r5": r[5], "r60": r[60], "vol5": float(v[-5:].sum()), "V5": float(v[-5:].sum()) / b["m5"], "V60": float(v[-60:].sum()) / b["m60"],
            **{f"z{w}": r[w] / (sg * math.sqrt(w / 1440)) for w in r}, "su24": bool(k[-1, 1] > b["su"]), "giu24": bool(k[-1, 1] < b["giù"])}


def oi_anomalo(h: list, ora: int) -> tuple[float | None, float | None]:
    """h = [[ms, posizioni]] ogni 5 minuti. (variazione a 15 minuti, stessa in deviazioni a 7 giorni o None se la storia è corta)."""
    p = [x for x in h if 14 * S.MIN_MS <= h[-1][0] - x[0] <= 20 * S.MIN_MS] if h and ora - h[-1][0] <= 6 * S.MIN_MS else []
    if not p:
        return None, None
    d = h[-1][1] / p[-1][1] - 1
    t, v = np.array([x[0] for x in h]), np.array([x[1] for x in h], float)
    ok = np.abs(t[3:] - t[:-3] - 3 * M5) <= 2 * S.MIN_MS
    q = (v[3:] / v[:-3] - 1)[ok][:-3]
    s = float(np.std(q)) if len(q) >= MIN_OI else 0.0
    return d, d / s if s > 0 else None


def accese(m: dict, d: int, sg: dict, spot: dict | None, zoi: float | None, compagnia: int, fund: float | None) -> list[bool | None]:
    """Le nove anomalie nel verso d, nell'ordine di NOMI. None = dato che manca."""
    return [d * m["z5"] >= sg["z5"], m["V5"] >= sg["V5"], m["V60"] >= sg["V60"], None if not spot else spot["Vs"] >= sg["Vs"], None if not spot else d * spot["fl"] >= sg["fl"],
            None if zoi is None else abs(zoi) >= sg["oi"], m["su24"] if d > 0 else m["giu24"], compagnia >= 3, None if fund is None else fund != 0 and (fund <= sg["fu_giu"] if d > 0 else fund >= sg["fu_su"])]


def ferme(m: dict, sg: dict, spot: dict | None, zoi: float | None, fund: float | None) -> int:
    """Quante anomalie a prezzo fermo (0 se il prezzo si muove)."""
    if abs(m["z15"]) >= 1 or abs(m["z60"]) >= 1:
        return 0
    return sum((m["V5"] >= sg["V5"], m["V60"] >= sg["V60"], bool(spot) and spot["Vs"] >= sg["Vs"], bool(spot) and abs(spot["fl"]) >= sg["fl"], zoi is not None and abs(zoi) >= sg["oi"], bool(fund) and (fund <= sg["fu_giu"] or fund >= sg["fu_su"])))


# ---------------------------------------------------------------- messaggio
def messaggio(E: list[dict], storia: dict, seguito: bool = False, solo: bool = True) -> str:
    """Un messaggio per le monete partite insieme. seguito = aggiornamento a fine gruppo."""
    d, n = E[0]["d"], len(E)
    pal, verso = ("🟢", "salita") if d > 0 else ("🔴", "discesa")
    if n == 1 and not seguito:
        L = [f"{pal} <b>{E[0]['a']}: strappo in {verso}, volume insolito</b>"]
    elif seguito:
        L = [f"{pal} <b>In {verso} si {'è aggiunta' if n == 1 else 'sono aggiunte'} {n} {'moneta' if n == 1 else 'monete'}</b>"]
    else:
        L = [f"{pal} <b>{n} monete in {verso} insieme</b>"]
    for e in sorted(E, key=lambda x: -x["p"])[:8]:
        si = [x for x in e["A"] if x]
        if n > 1 or seguito:
            L.append(f"<b>{e['a']}</b> {S._px(e['px'])} · {S._pc(e['r5'])} in 5 minuti · volume {e['V5']:.0f} volte · {len(si)} confluenze")
        else:
            L += [f"Prezzo: {S._px(e['px'])} · {S._pc(e['r5'])} in 5 minuti, {S._pc(e['r60'])} in un'ora", f"Volume: {e['V5']:.0f} volte il normale ({S._m(e['vol5'])} in 5 minuti, perp OKX)"]
            if e.get("book"):
                L.append(f"Book entro l'1%: {S._m(e['book']['bid'])} in acquisto, {S._m(e['book']['ask'])} in vendita")
            if e.get("doi") is not None:
                L.append(f"Posizioni aperte: {S._pc(math.log1p(e['doi']))} in 15 minuti")
            L.append(riga(e["A"]))
    if n > 8:
        L.append(f"e altre {n - 8}")
    if not seguito:
        L.append(f"<i>Nello storico fa parte di un grande movimento {S._nel(storia['grande'])} dei casi; da qui prosegue {S._nel(storia['prosegue'])}, torna indietro {S._nel(storia['torna'])}. È un avviso, non un ingresso.</i>")
    return "\n".join(L)


# ---------------------------------------------------------------- fonti
class Rete(S.Rete):
    """Fonti OKX con un passo massimo: 17 richieste al secondo per le candele, 5 per lo storico (limiti pubblici 20 e 10,
    divisi con la sentinella che gira accanto)."""
    def __init__(self):
        super().__init__()
        self._l, self._t = threading.Lock(), {}

    def j(self, u: str, **p):
        """Come la sentinella, ma se la fonte dice «troppe richieste» (429) aspetta e riprova due volte."""
        for n in range(3):
            try:
                return super().j(u, **p)
            except requests.HTTPError as e:
                if n == 2 or e.response is None or e.response.status_code != 429:
                    raise
                time.sleep(1 + 2 * n)

    def _passo(self, chi: str, al_s: float) -> None:
        with self._l:
            t = max(time.monotonic(), self._t.get(chi, 0.0))
            self._t[chi] = t + 1 / al_s
        time.sleep(max(0.0, t - time.monotonic()))

    def candele(self, a: str, bar: str = "1m", prima: int | None = None, n: int = 100) -> list[list[float]]:
        """[inizio, chiusura, volume $, massimo, minimo]."""
        vecchie = bool(prima) and prima < time.time() * 1000 - 1400 * (S.MIN_MS if bar == "1m" else M5)      # «candles» tiene le ultime 1440
        self._passo("storia" if vecchie else "candele", 5 if vecchie else 17)
        u = "market/history-candles" if vecchie else "market/candles"
        return sorted([int(x[0]), float(x[4]), float(x[7]), float(x[2]), float(x[3])] for x in self.j(S.OKX + u, instId=f"{a}-USDT-SWAP", bar=bar, limit=n, **({"after": prima} if prima else {})))

    def sigma(self, a: str) -> float:
        self._passo("candele", 17)
        return super().sigma(a)

    def tutte_oi(self) -> dict[str, float]:
        return {x["instId"][:-10]: float(x["oiCcy"]) for x in self.j(S.OKX + "public/open-interest", instType="SWAP") if x["instId"].endswith("-USDT-SWAP") and float(x["oiCcy"] or 0) > 0}

    def storia_oi(self, a: str, ora: int) -> list[list[float]]:
        """Posizioni aperte ogni 5 minuti degli ultimi 5 giorni (quanto OKX conserva)."""
        d: dict[int, float] = {}
        for i in range(15):
            self._passo("oi", 4)
            q = self.j(S.OKX + "rubik/stat/contracts/open-interest-history", instId=f"{a}-USDT-SWAP", period="5m", limit=100, end=ora - i * 100 * M5)
            if not q:
                break
            d |= {int(x[0]): float(x[2]) for x in q if float(x[2] or 0) > 0}
        return [[t, d[t]] for t in sorted(d)]

    def tutti_funding(self) -> dict[str, float]:
        return {x["instId"][:-10]: float(x["settFundingRate"] or x["fundingRate"] or 0) for x in self.j(S.OKX + "public/funding-rate", instId="ANY") if x["instId"].endswith("-USDT-SWAP")}

    def spot(self, a: str, ora: int) -> dict:
        """Volume spot degli ultimi 5 minuti contro la mediana di 7 giorni e flusso (2q−1)·√volume. Binance."""
        s = a + "USDT"
        b = [float(x[7]) for p in (ora - 7 * 86_400_000, ora - 7 * 86_400_000 + 1000 * M5, ora - 7 * 86_400_000 + 2000 * M5) for x in self.j(S.BIN + "klines", symbol=s, interval="5m", startTime=p, limit=1000)][:-1]
        u = self.j(S.BIN + "klines", symbol=s, interval="1m", limit=5)
        v, q, med = sum(float(x[7]) for x in u), sum(float(x[10]) for x in u), float(np.median(b))
        if med <= 0 or v <= 0:
            raise ValueError("spot senza scambi")
        return {"Vs": v / med, "q": q / v, "fl": (2 * q / v - 1) * math.sqrt(v / med)}

    def universo(self) -> list[str]:
        """Prime 50 per capitalizzazione con perp crypto su OKX. Il prezzo deve coincidere (±5%): lo stesso simbolo può essere un'altra moneta."""
        ok = {x["instId"][:-10] for x in self.j(S.OKX + "public/instruments", instType="SWAP") if x["instId"].endswith("-USDT-SWAP") and x.get("instCategory") == "1" and x.get("state", "live") == "live"}
        px = {x["instId"][:-10]: float(x["last"] or 0) for x in self.j(S.OKX + "market/tickers", instType="SWAP") if x["instId"].endswith("-USDT-SWAP")}
        return scegli(self.j(GECKO, vs_currency="usd", order="market_cap_desc", per_page=150, page=1), ok, px)


def scegli(top: list[dict], ok: set[str], px: dict[str, float]) -> list[str]:
    L: list[str] = []
    for x in top:
        a = str(x["symbol"]).upper()
        if a in ok and a not in FUORI and a not in L and px.get(a) and x.get("current_price") and abs(px[a] / x["current_price"] - 1) <= .05:
            L.append(a)
    return L[:N_MONETE]


class Contatore:
    """Le nove anomalie per un avviso della sentinella (BTC, ETH, SOL). «Compagnia» resta senza dati: chiede altre 3 monete su 50.
    Ogni fonte che manca vale None: il conteggio informa, non decide."""
    def __init__(self, rete=None):
        self.rete = rete or Rete()

    def __call__(self, a: str, d: int, m: dict, k: np.ndarray, ora: int) -> list[bool | None]:
        sg = json.loads(CONF_FILE.read_text())["soglie"]

        def sicuro(f, *q):
            try:
                return f(*q)
            except Exception:  # noqa: BLE001
                return None
        with ThreadPoolExecutor(4) as ex:
            f5, fs, fo, ff = (ex.submit(sicuro, *q) for q in ((self.rete.candele, a, "5m", None, 300), (self.rete.spot, a, ora), (self.rete.storia_oi, a, ora), (self.rete.tutti_funding,)))
        g = [x for x in f5.result() or [] if ora - 86_400_000 - M5 <= x[0] and x[0] + M5 <= ora - M5]
        v = k[:-60, 2][-10_080:]
        med = float(np.median(v[len(v) % 60:].reshape(-1, 60).sum(1)))
        zoi = oi_anomalo(h, ora)[1] if (h := fo.result()) else None
        q = {**m, "V60": float(k[-60:, 2].sum()) / med if med > 0 else 0.0, "su24": bool(g) and m["px"] > max(x[3] for x in g), "giu24": bool(g) and m["px"] < min(x[4] for x in g)}
        A = accese(q, d, sg, fs.result(), zoi, 0, (ff.result() or {}).get(a))
        A[7] = None
        if len(g) < 280:
            A[6] = None
        return A


def riga(A: list[bool | None]) -> str:
    """«Confluenze: 5 su 8 (1 senza dati) · prezzo, …». La compagnia che manca per scelta non si conta fra i dati assenti."""
    si, no = [x for x, y in zip(NOMI, A) if y], sum(y is None for i, y in enumerate(A) if i != 7)
    tot = sum(y is not None for y in A)
    return f"Confluenze: {len(si)} su {tot}" + (f" ({no} senza dati)" if no else "") + (f" · {', '.join(si)}" if si else "")


# ---------------------------------------------------------------- giro
class Scanner:
    def __init__(self, conf: dict, rete=None, stato: dict | None = None, invia=None, log=print):
        self.c, self.rete, self.st, self.invia, self.log = conf, rete or Rete(), stato if stato is not None else {}, invia or tg.send, log
        self.k5: dict[str, dict] = {}                            # candele a 5 minuti, 7 giorni
        self.sig: dict[str, tuple[int, float]] = {}
        self.fund: dict[str, float] = {}
        self.err: dict[str, int] = {}
        self.cieche: dict[str, str] = {}
        self.t5 = 0
        self.oi_chieste: set[str] = set()
        self.monete: list[str] = []
        x = os.environ.get("RADAR_CONFLUENZE_TACE") or ",".join(conf["tace"])
        self.tace = {y.strip().upper() for y in x.split(",")}

    def _prova(self, nome: str, f, *q):
        """Una fonte che manca non ferma le altre. Nel registro solo la prima, la decima e la centesima volta di fila."""
        try:
            v = f(*q)
            self.err.pop(nome, None)
            return v
        except Exception as e:  # noqa: BLE001
            self.err[nome] = self.err.get(nome, 0) + 1
            if self.err[nome] in (1, 10, 100):
                self.log(f"[confluenze] {nome} non disponibile ({type(e).__name__}), {self.err[nome]} volte")
            return None

    def _tutte(self, f) -> dict:
        with ThreadPoolExecutor(8) as ex:
            return dict(zip(self.monete, ex.map(f, self.monete)))

    def scegli_monete(self) -> None:
        L = self._prova("elenco monete", self.rete.universo)
        self.monete = L if L and len(L) >= 30 else self.st.get("monete") or self.c["monete"]
        self.st["monete"] = self.monete

    def _storia(self, a: str, ora: int) -> None:
        """Candele a 5 minuti: 7 giorni la prima volta (~11 richieste), poi solo le ultime."""
        d = self.k5.setdefault(a, {})
        q = self.rete.candele(a, "5m", None, 300)
        d |= {x[0]: x for x in q}
        da = ora - (BASE5 + 12) * M5
        t = min(x[0] for x in q)
        while t > da and not (t - M5 in d and len(d) >= BASE5):
            q = self.rete.candele(a, "5m", t, 300)
            if not q:
                break
            d |= {x[0]: x for x in q}
            t = min(x[0] for x in q)
        for x in [x for x in d if x < da - ORA]:
            del d[x]

    def aggiorna(self, ora: int) -> None:
        """Ogni ora: candele a 5 minuti, funding e, a giorno nuovo, volatilità. Una moneta non letta si riprova al giro dopo."""
        nuova = ora - self.t5 >= ORA
        g = ora // 86_400_000

        def una(a: str) -> None:
            if nuova or a in self.cieche:
                fatto = self._prova(f"storia {a}", lambda: (self._storia(a, ora), True)[1])
                if self.sig.get(a, (0, 0))[0] != g and (v := self._prova(f"volatilità {a}", self.rete.sigma, a)):
                    self.sig[a] = (g, v)
                manca = "storia" if not fatto and len(self.k5.get(a, {})) < 1440 else "volatilità" if a not in self.sig else None
                self.cieche.pop(a, None) if manca is None else self.cieche.__setitem__(a, manca)
        self._tutte(una)
        H = self.st.setdefault("oi", {})
        corte = [a for a in self.monete if len(H.get(a, [])) < MIN_OI and a not in self.oi_chieste][:4]
        if corte:                                                # poche per giro, una volta per avvio: non devono ritardare gli avvisi
            self.oi_chieste |= set(corte)
            with ThreadPoolExecutor(4) as ex:
                for a, h in zip(corte, ex.map(lambda a: self._prova(f"storia posizioni {a}", self.rete.storia_oi, a, ora), corte)):
                    v = H.get(a, [])
                    H[a] = [x for x in h or [] if not v or x[0] < v[0][0]] + v
        if nuova:
            self.t5 = ora
            self.log(f"[confluenze] {len(self.monete)} monete, senza dati {self.cieche or 'nessuna'}")
        if nuova and (f := self._prova("funding", self.rete.tutti_funding)):
            self.fund = f

    def passo(self, ora: int) -> list[dict]:
        sg, st = self.c["soglie"], self.st
        self.aggiorna(ora)
        K = self._tutte(lambda a: None if a in self.cieche else self._prova(f"prezzi {a}", self.rete.candele, a))
        oi = self._prova("posizioni", self.rete.tutte_oi) or {}
        H = st.setdefault("oi", {})
        M: dict[str, dict] = {}
        for a in self.monete:
            h = H.setdefault(a, [])
            if a in oi and (not h or ora - h[-1][0] >= M5 - 20_000):
                h.append([ora, oi[a]])
                del h[:-BASE5]
            if not K[a] or ora - K[a][-1][0] > 3 * S.MIN_MS:
                continue                                         # dati vecchi o mancanti: nessun avviso
            k5 = np.array([self.k5[a][x] for x in sorted(self.k5[a])], float)
            if m := misura(np.array(K[a], float), self.sig.get(a, (0, None))[1], base(k5, ora)):
                M[a] = m
        for a in [a for a in H if a not in self.monete]:
            del H[a]
        gialli, ep, nuovi = st.setdefault("gialli", {}), st.setdefault("episodi", {}), []
        for a, m in M.items():
            if S.punteggio(m) >= sg["giallo"]:
                gialli[a + ("+" if m["z5"] > 0 else "-")] = ora
        for a, m in M.items():
            p, d = S.punteggio(m), 1 if m["z5"] > 0 else -1
            doi, zoi = oi_anomalo(H[a], ora)
            f = self.fund.get(a)
            if p >= sg["scatta"]:
                seg = a + ("+" if d > 0 else "-")
                visto, ep[seg] = ep.get(seg, 0), ora
                if ora - visto < PAUSA_MS or a in self.tace:
                    continue
                comp = sum(1 for x, t in gialli.items() if x[-1] == seg[-1] and x[:-1] != a and ora - t < GRUPPO_MS)
                spot = self._prova(f"spot {a}", self.rete.spot, a, ora)
                nuovi.append({"t": ora, "a": a, "d": d, "liv": "strappo", "p": round(p, 1), **{x: m[x] for x in ("px", "sg", "r5", "r60", "V5", "V60", "vol5", "z5")}, "A": accese(m, d, sg, spot, zoi, comp, f), "doi": doi, "zoi": zoi, "fund": f, "spot": spot, "book": self._prova(f"book {a}", self.rete.book, a)})
            elif ferme(m, sg, None, zoi, f) >= 2 and ora - ep.get(a + "0", 0) >= PAUSA_MS:
                spot = self._prova(f"spot {a}", self.rete.spot, a, ora)
                if (n := ferme(m, sg, spot, zoi, f)) >= 4:
                    ep[a + "0"] = ora
                    self._segna([{"t": ora, "a": a, "d": 0, "liv": "fermo", "px": m["px"], "sg": m["sg"], "V5": m["V5"], "V60": m["V60"], "n": n, "zoi": zoi, "fund": f, "spot": spot}])
        for x in [x for x, t in gialli.items() if ora - t > ORA]:
            del gialli[x]
        for d in (1, -1):
            self._gruppo(d, [e for e in nuovi if e["d"] == d], ora)
        self._segna(nuovi)
        return nuovi

    def _gruppo(self, d: int, E: list[dict], ora: int) -> None:
        """Primo messaggio subito; chi parte nei 30 minuti dopo l'ultimo si raccoglie in un solo aggiornamento silenzioso."""
        g = self.st.setdefault("gruppi", {}).get(str(d))
        if g and ora - g["ultimo"] > GRUPPO_MS:
            if g["coda"]:
                self._manda(g["coda"], True)
            del self.st["gruppi"][str(d)]
            g = None
        if not E:
            return
        if g:
            g["ultimo"], g["coda"] = ora, g["coda"] + E
        else:
            self._manda(E, False)
            self.st["gruppi"][str(d)] = {"ultimo": ora, "coda": []}

    def _manda(self, E: list[dict], seguito: bool) -> None:
        ok = bool(self.invia(messaggio(E, self.c["storia"], seguito), disable_notification=seguito))
        self.log(f"[confluenze] {'aggiornamento' if seguito else 'avviso'} {'+' if E[0]['d'] > 0 else '-'} {', '.join(e['a'] for e in E)} · inviato {ok}")
        for e in E:
            e["inviato"] = ok

    def _segna(self, E: list[dict]) -> None:
        self.st.setdefault("attesa", []).extend(E)

    def esiti(self, ora: int) -> list[dict]:
        """Eventi di 4 ore fa con ciò che è successo dopo (stesse definizioni della sentinella). Una fonte che manca: si riprova, fino a un giorno."""
        out, resta = [], []
        for e in self.st.get("attesa", []):
            if ora - e["t"] < PAUSA_MS + 2 * S.MIN_MS:
                resta.append(e)
                continue
            t, d = e["t"] // S.MIN_MS * S.MIN_MS, {}
            for i in (1, 2, 3):
                d |= {x[0]: x for x in self._prova(f"esito {e['a']}", self.rete.candele, e["a"], "1m", t + min(i * 100, 241) * S.MIN_MS) or []}
            r = [math.log(d[t + i * S.MIN_MS][1] / e["px"]) for i in range(1, 241) if t + i * S.MIN_MS in d]
            if len(r) < 240 and ora - e["t"] < 86_400_000:
                resta.append(e)
                continue
            if len(r) == 240:
                v = np.array(r) * (e["d"] or 1)
                su, giu = np.flatnonzero(v >= e["sg"] / 2), np.flatnonzero(v <= -e["sg"] / 2)
                x, y = su[0] if len(su) else 999, giu[0] if len(giu) else 999
                e = e | {"r1h": round(r[59], 5), "r4h": round(r[239], 5), "max": round(max(r), 5), "min": round(min(r), 5), "esito": 0 if x == y else 1 if x < y else -1}
            out.append(e)
        self.st["attesa"] = resta
        return out


def ciclo(minuti: float, cart: Path, prova: bool = False, rete=None, dorme=time.sleep, adesso=time.time) -> int:
    if os.environ.get("RADAR_CONFLUENZE", "1").strip().lower() in S.SPENTI:
        print("[confluenze] spento (RADAR_CONFLUENZE)")
        return 0
    f, reg = cart / "stato.json", cart / "eventi.jsonl"
    st = S._leggi(f)
    s = Scanner(json.loads(CONF_FILE.read_text()), rete, st, (lambda t, **k: print("--- messaggio di prova\n" + t) or True) if prova else None)
    fine = adesso() + minuti * 60
    s.scegli_monete()
    n = vuoti = avvisi = 0
    while adesso() < fine:
        t = adesso()
        try:
            avvisi += len(s.passo(int(t * 1000)))
            if fatti := s.esiti(int(t * 1000)):
                cart.mkdir(parents=True, exist_ok=True)
                with reg.open("a") as h:
                    h.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in fatti)
        except Exception as e:  # noqa: BLE001 — il ciclo non si ferma per un giro storto
            vuoti += 1
            print(f"[confluenze] giro non riuscito: {type(e).__name__}: {e}", flush=True)
        S.scrivi(f, st)
        n += 1
        if n % 30 == 0:
            print(f"[confluenze] vivo: {n} giri, {avvisi} avvisi, {vuoti} giri falliti, senza dati {s.cieche or 'nessuna'}, fonti ferme {sorted(s.err)}", flush=True)
        dorme(max(0.0, PASSO_S - (adesso() - t)))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("cosa", choices=["ciclo", "registro"])
    p.add_argument("--minuti", type=float, default=320)
    p.add_argument("--stato", default="data/confluenze")
    p.add_argument("--prova", action="store_true")
    p.add_argument("--registro", default="data/confluenze.jsonl")
    a = p.parse_args(argv)
    return S.registro(Path(a.stato), Path(a.registro)) if a.cosa == "registro" else ciclo(a.minuti, Path(a.stato), a.prova)


if __name__ == "__main__":
    raise SystemExit(main())
