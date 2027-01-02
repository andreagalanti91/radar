"""Sentinella: volumi insoliti e movimenti improvvisi, in salita e in discesa, su BTC, ETH, SOL e ZEC (studio in research/balzo).
Ogni ~20 secondi legge prezzi, scambi, book, posizioni aperte e liquidazioni.
- 🟢/🔴  movimento improvviso con volume insolito, a 5 minuti: punteggio = movimento × √volume. Movimento = rendimento diviso
         (σ giornaliera di 30 giorni × √(5/1440)); volume = quante volte la mediana di 7 giorni. Due soglie: normale e «strappo».
- 🟡     volume insolito a prezzo fermo (15 minuti): si registra ma NON si manda, salvo RADAR_SENTINELLA_FERMO=1. Nello storico un
         balzo segue più spesso del solito, ma poco più che in ogni altro momento altrettanto agitato (1,2 volte): non è un preavviso.
Soglie in radar/sentinella_soglie.json, tarate solo sulla frequenza. Sono AVVISI, non ingressi: nello studio né seguire né
contrastare il balzo rende dopo i costi. W3.2, posizioni e ordini non cambiano.
Fonti pubbliche: OKX (perp: prezzo, volume, book, open interest, liquidazioni), data-api.binance.vision (spot: acquisti a mercato).
Uso: python -m radar.sentinella ciclo --minuti 320 [--stato CARTELLA] [--prova]    (--prova: messaggio nel log, nessun invio)
     python -m radar.sentinella registro [--stato CARTELLA]                          (eventi conclusi → data/sentinella.jsonl)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

from . import telegram as tg

OKX, BIN = "https://www.okx.com/api/v5/", "https://data-api.binance.vision/api/v3/"
MIN_MS, BASE_MIN, PASSO_S = 60_000, 10_080, 20
FINESTRE = (5, 15)
Z_MIN, VOL_MIN, FERMO_Z = 1.5, 2.0, 1.0                  # sotto non è un movimento, non è un volume insolito; «fermo» = movimento < 1
RIPROVA_GIRI = 3                                         # storia non riuscita all'avvio: si riprova ogni minuto
PAUSA_MS = 4 * 3_600_000                                 # stesso avviso: di nuovo solo dopo 4 ore senza vederlo
BOOK_BASE, BOOK_OGNI_MS, BOOK_MIN = 2016, 5 * MIN_MS, 36  # normale del book: mediana dei campioni a 5 minuti, almeno 3 ore
SOGLIE_FILE = Path(__file__).with_name("sentinella_soglie.json")
SPENTI = ("0", "no", "off", "false")


# ---------------------------------------------------------------- misure (pure)
def misura(k: np.ndarray, sg: float | None, taker: dict[int, tuple[float, float]] | None = None) -> dict | None:
    """k = candele al minuto [inizio ms, chiusura, volume $] ordinate; l'ultima può essere in corso: così il volume è sottostimato,
    mai gonfiato. sg = σ giornaliera. taker = {inizio ms: (acquisti a mercato $, totale $)}. None se manca storia o c'è un buco."""
    if not sg or len(k) < 7000 or k[-1, 0] - k[-61, 0] != 60 * MIN_MS:
        return None
    lc, v = np.log(k[:, 1]), k[:, 2]
    m = {"px": float(k[-1, 1]), "r60": float(lc[-1] - lc[-61]), "sg": sg}
    for w in FINESTRE:
        p = v[:-w][-BASE_MIN:]
        p = p[len(p) % w:].reshape(-1, w).sum(1)
        med, r = float(np.median(p)), float(lc[-1] - lc[-1 - w])
        if med <= 0:
            return None
        t = [taker[x] for x in (int(y) for y in k[-w:, 0]) if x in taker] if taker else []
        tot = sum(x[1] for x in t)
        m |= {f"V{w}": float(v[-w:].sum() / med), f"vol{w}": float(v[-w:].sum()), f"r{w}": r, f"z{w}": r / (sg * math.sqrt(w / 1440)), f"q{w}": sum(x[0] for x in t) / tot if tot > 0 and len(t) >= 2 else None}
    return m


def punteggio(m: dict) -> float:
    return abs(m["z5"]) * math.sqrt(m["V5"]) if abs(m["z5"]) >= Z_MIN and m["V5"] >= VOL_MIN else 0.0


def livello(m: dict | None, sg: dict) -> tuple[int, str, int] | None:
    """(verso, avviso, minuti della finestra) o None. sg = {'su': {'giallo': S, 'rosso': S}, 'giù': …, 'fermo': V}."""
    if not m:
        return None
    s, d = punteggio(m), 1 if m["z5"] > 0 else -1
    for liv in ("rosso", "giallo"):
        if s >= sg["su" if d > 0 else "giù"][liv]:
            return d, liv, 5
    if m["V15"] >= sg["fermo"] and abs(m["z15"]) < FERMO_Z:
        return 0, "fermo", 15
    return None


def fasce(bids: list, asks: list, mult: float = 1.0, pct: float = 1.0) -> dict:
    """Dollari in attesa entro ±pct% dal prezzo medio."""
    b, a = [[(float(x[0]), float(x[1]) * mult) for x in y] for y in (bids, asks)]
    mid = (b[0][0] + a[0][0]) / 2
    return {"mid": mid, "bid": sum(p * q for p, q in b if p >= mid * (1 - pct / 100)), "ask": sum(p * q for p, q in a if p <= mid * (1 + pct / 100))}


def decide(st: dict, a: str, m: dict | None, sg: dict, ora: int) -> dict | None:
    """Evento da avvisare. Stesso avviso: silenzio finché passano 4 ore dall'ultima volta VISTO, salvo il passaggio da giallo a rosso.
    «Fermo» tace anche se nelle 4 ore prima c'è stato un movimento: quel volume è già spiegato."""
    e = livello(m, sg)
    if not e:
        return None
    d, liv, w = e
    ep = st.setdefault("episodi", {})
    if d == 0 and any(ora - ep.get(a + x, {"t": 0})["t"] < PAUSA_MS for x in "+-"):
        return None
    c = ep.setdefault(a + "-0+"[d + 1], {"t": 0, "liv": None})
    nuovo = ora - c["t"] >= PAUSA_MS
    sale = not nuovo and c["liv"] == "giallo" and liv == "rosso"
    c["t"] = ora
    if nuovo or sale:
        c["liv"] = liv
        return {"a": a, "d": d, "liv": liv, "w": w, "t": ora, "sale": sale, **m}
    return None


def book_norma(st: dict, a: str, b: dict | None, ora: int) -> dict | None:
    """Book di adesso contro la sua mediana; aggiorna la storia ogni 5 minuti (il campione in corso non entra nella propria mediana)."""
    h = st.setdefault("book", {}).setdefault(a, [])
    out = None
    if b:
        out = {"bid": b["bid"], "ask": b["ask"], "sq": (b["bid"] - b["ask"]) / (b["bid"] + b["ask"])}
        if len(h) >= BOOK_MIN:
            out |= {"xb": b["bid"] / float(np.median([x[1] for x in h])), "xa": b["ask"] / float(np.median([x[2] for x in h]))}
        if not h or ora - h[-1][0] >= BOOK_OGNI_MS:
            h.append([ora, round(b["bid"]), round(b["ask"])])
            del h[:-BOOK_BASE]
    return out


# ---------------------------------------------------------------- messaggio
def _pc(x: float, d: int = 1) -> str:
    return f"{'+' if x >= 0 else '−'}{abs(100 * (math.expm1(x))):.{d}f}%".replace(".", ",")


def _m(x: float) -> str:
    return (f"${x / 1e6:.1f}M" if x < 1e8 else f"${x / 1e6:.0f}M").replace(".", ",")


def _px(x: float) -> str:
    return tg.usd(x) if x >= 1000 else tg.usd_c(x) if x < 100 else f"${x:.1f}".replace(".", ",")


def _nel(x: float) -> str:
    n = f"{x:.0f}"
    return f"{'nell' + chr(39) if n[0] == '8' or n == '11' else 'nel '}{n}%"


def _strato(x: float | None) -> str:
    return "" if x is None else " (metà del normale o meno)" if x <= .5 else " (più sottile del normale)" if x < .85 else " (nella norma)" if x < 1.2 else " (più spesso del normale)"


def messaggio(e: dict, ctx: dict, storia: dict | None = None) -> str:
    """Testo Telegram. storia = {'su': %, 'giù': %, …} dello studio per quell'avviso (sentinella_soglie.json, «storia»)."""
    d, w, q, b = e["d"], e["w"], e[f"q{e['w']}"], ctx.get("book")
    if d == 0:
        L = [f"🟡 <b>{e['a']}: volume insolito, prezzo ancora fermo</b>", f"Prezzo: {_px(e['px'])} · {_pc(e['r15'])} in 15 minuti"]
    else:
        L = [f"{'🟢' if d > 0 else '🔴'} <b>{e['a']}: {'strappo' if e['liv'] == 'rosso' else 'movimento improvviso'} in {'salita' if d > 0 else 'discesa'}, volume insolito</b>",
             f"Prezzo: {_px(e['px'])} · {_pc(e[f'r{w}'])} in {w} minuti, {_pc(e['r60'])} in un'ora"]
    L.append(f"Volume: {e[f'V{w}']:.0f} volte il normale ({_m(e[f'vol{w}'])} in {w} minuti, perp OKX)")
    if q is not None:
        c = q >= .5
        L.append(f"A mercato: {'comprano' if c else 'vendono'} {_nel(100 * (q if c else 1 - q))} degli scambi (spot Binance)")
    if b:
        L.append(f"Book entro l'1%: {_m(b['bid'])} in acquisto{_strato(b.get('xb'))}, {_m(b['ask'])} in vendita{_strato(b.get('xa'))}")
    if ctx.get("doi") is not None:
        o = ctx["doi"]
        chi = "" if abs(o) <= .003 else ": entrano posizioni nuove" if o > 0 else ": si chiudono posizioni" if d == 0 else f": {'gli short' if d > 0 else 'i long'} stanno chiudendo"
        L.append(f"Posizioni aperte: {_pc(math.log1p(o))} in 15 minuti{chi}")
    if ctx.get("liq"):
        L.append(f"Liquidati {'short' if d > 0 else 'long'}: {_m(ctx['liq'])} in 15 minuti su OKX")
    if ctx.get("altre"):
        L.append("Già partite: " + ", ".join(ctx["altre"]))
    if ctx.get("confluenze"):
        L.append(ctx["confluenze"])
    if storia and d == 0:
        L.append(f"<i>Nello storico un balzo entro 4 ore segue {_nel(storia['balzo'])} dei casi; con il mercato agitato allo stesso modo {_nel(storia['norma'])}. Il verso non si sa.</i>")
    elif storia:
        L.append(f"<i>Nello storico fa parte di un grande movimento {_nel(storia['grande'])} dei casi; da qui prosegue {_nel(storia['prosegue'])}, torna indietro {_nel(storia['torna'])}. È un avviso, non un ingresso.</i>")
    return "\n".join(L)


# ---------------------------------------------------------------- fonti
class Rete:
    def __init__(self):
        self.s = requests.Session()
        self.ct: dict[str, float] = {}

    def j(self, u: str, **p):
        r = self.s.get(u, params=p, timeout=6)
        r.raise_for_status()
        r = r.json()
        if isinstance(r, dict) and "code" in r:
            if r["code"] != "0":
                raise RuntimeError(f"OKX: {r.get('msg')}")
            return r["data"]
        return r

    def contratto(self, a: str) -> float:
        if a not in self.ct:
            self.ct[a] = float(self.j(OKX + "public/instruments", instType="SWAP", instId=f"{a}-USDT-SWAP")[0]["ctVal"])
        return self.ct[a]

    def candele(self, a: str, prima: int | None = None) -> list[list[float]]:
        """300 candele perp al minuto (100 se `prima`: storia): [inizio, chiusura, volume $]."""
        q = {"instId": f"{a}-USDT-SWAP", "bar": "1m", **({"after": prima, "limit": 100} if prima else {"limit": 300})}
        return sorted([int(x[0]), float(x[4]), float(x[7])] for x in self.j(OKX + ("market/history-candles" if prima else "market/candles"), **q))

    def taker(self, a: str) -> dict[int, tuple[float, float]]:
        return {int(x[0]): (float(x[10]), float(x[7])) for x in self.j(BIN + "klines", symbol=a + "USDT", interval="1m", limit=16)}

    def sigma(self, a: str) -> float:
        """Deviazione standard degli ultimi 30 rendimenti giornalieri chiusi (00:00 UTC)."""
        c = [float(x[4]) for x in self.j(OKX + "market/candles", instId=f"{a}-USDT-SWAP", bar="1Dutc", limit=40) if x[8] == "1"][:31]
        if len(c) < 31:
            raise ValueError("storia giornaliera corta")
        return float(np.std(np.diff(np.log(c)), ddof=1))

    def book(self, a: str) -> dict:
        d = self.j(OKX + "market/books-full", instId=f"{a}-USDT-SWAP", sz=5000)[0]
        return fasce(d["bids"], d["asks"], self.contratto(a))

    def oi(self, a: str) -> float:
        return float(self.j(OKX + "public/open-interest", instType="SWAP", instId=f"{a}-USDT-SWAP")[0]["oiCcy"])

    def liq(self, a: str, lato: str, da: int) -> float:
        x = [y for z in self.j(OKX + "public/liquidation-orders", instType="SWAP", uly=f"{a}-USDT", state="filled", limit=100) for y in z["details"]]
        return sum(float(y["sz"]) * self.contratto(a) * float(y["bkPx"]) for y in x if y["posSide"] == lato and int(y["ts"]) >= da)


# ---------------------------------------------------------------- giro
class Sentinella:
    def __init__(self, soglie: dict, rete=None, stato: dict | None = None, invia=None, log=print, dorme=time.sleep):
        self.sg, self.rete, self.st, self.invia, self.log, self.k, self.eventi = soglie, rete or Rete(), stato if stato is not None else {}, invia or tg.send, log, {}, []
        self.err: dict[str, int] = {}
        self.sig: dict[str, tuple[int, float]] = {}      # moneta -> (giorno UTC, σ)
        self.dorme = dorme
        self.conta = None                                # radar.confluenze.Contatore: quante anomalie sono accese insieme (solo nel messaggio)
        self.fermo = os.environ.get("RADAR_SENTINELLA_FERMO", "").strip() == "1"
        x = os.environ.get("RADAR_SENTINELLA_MONETE") or ",".join(soglie.get("avvisa") or soglie["monete"])
        self.avvisa = [y.strip().upper() for y in x.split(",")]   # le altre si leggono solo per dire chi è partito prima

    def storia(self, a: str, ora: int, prima: list | None = None) -> None:
        """7 giorni di candele al minuto: ~100 richieste al primo avvio, poi solo quelle che mancano rispetto a `prima` (candele salvate)."""
        d = {x[0]: x for x in self.rete.candele(a)}
        da = ora - (BASE_MIN + 240) * MIN_MS
        if prima and prima[0][0] <= da and all(y[0] - x[0] == MIN_MS for x, y in zip(prima, prima[1:])):
            da = prima[-1][0] - 2 * MIN_MS                # le ultime salvate potevano essere in corso: si rileggono
        while min(d) > da:
            for n in range(3):                            # un intoppo di rete non fa ricominciare da capo le ~100 richieste
                try:
                    q = self.rete.candele(a, min(d))
                    break
                except Exception:  # noqa: BLE001
                    if n == 2:
                        raise
                    self.dorme(1)
            if not q:
                break
            d |= {x[0]: x for x in q}
            self.dorme(.11)
        self.k[a] = {x[0]: x for x in prima or [] if x[0] > ora - (BASE_MIN + 260) * MIN_MS} | d

    def _serie(self, a: str) -> np.ndarray:
        d = self.k[a]
        for t in sorted(d)[:-(BASE_MIN + 240)]:
            del d[t]
        return np.array([d[t] for t in sorted(d)], dtype=float)

    def _prova(self, nome: str, f, *q):
        try:
            v = f(*q)
            self.err.pop(nome, None)
            return v
        except Exception as e:  # noqa: BLE001 — una fonte che manca non ferma le altre
            self.err[nome] = self.err.get(nome, 0) + 1
            if self.err[nome] in (1, 10, 100):
                self.log(f"[sentinella] {nome} non disponibile ({type(e).__name__}), {self.err[nome]} volte")
            return None

    def moneta(self, a: str, ora: int) -> dict | None:
        c = self._prova(f"prezzi {a}", self.rete.candele, a)
        if c is None:
            return None
        self.k[a] |= {x[0]: x for x in c}
        k = self._serie(a)
        if ora - k[-1, 0] > 3 * MIN_MS:
            return None                                  # dati vecchi: nessun avviso
        g = ora // 86_400_000
        if self.sig.get(a, (0, 0))[0] != g and (v := self._prova(f"volatilità {a}", self.rete.sigma, a)):
            self.sig[a] = (g, v)
        m = misura(k, self.sig.get(a, (0, None))[1], self._prova(f"scambi {a}", self.rete.taker, a))
        b = book_norma(self.st, a, self._prova(f"book {a}", self.rete.book, a), ora)
        o = self._prova(f"posizioni {a}", self.rete.oi, a)
        h = self.st.setdefault("oi", {}).setdefault(a, [])
        doi = None
        if o:
            p = [x for x in h if 14 * MIN_MS <= ora - x[0] <= 20 * MIN_MS]
            doi = o / p[-1][1] - 1 if p else None
            if not h or ora - h[-1][0] >= MIN_MS:
                h.append([ora, o])
                del h[:-25]
        return {"m": m, "book": b, "doi": doi}

    def _confluenze(self, a: str, d: int, e: dict, ora: int) -> tuple[str, list]:
        from . import confluenze as C                    # qui: confluenze importa questo modulo
        A = [None if x is None else bool(x) for x in self.conta(a, d, e, self._serie(a), ora)]
        return C.riga(A), A

    def passo(self, ora: int) -> list[dict]:
        out = []
        with ThreadPoolExecutor(4) as ex:
            R = dict(zip(self.sg["monete"], ex.map(lambda a: self.moneta(a, ora), self.sg["monete"])))
        for a, r in R.items():
            e = decide(self.st, a, r["m"], self.sg["monete"][a], ora) if r else None
            if not e:
                continue
            seg, d = "-0+"[e["d"] + 1], e["d"]
            pa = self.st.setdefault("partenze", {})
            altre = [f"{x} {round((ora - pa[x + seg]) / MIN_MS)} minuti prima" for x in self.sg["monete"] if d and x != a and x + seg in pa and MIN_MS <= ora - pa[x + seg] <= 2 * 3_600_000]
            if not e["sale"]:
                pa[a + seg] = ora
            if a not in self.avvisa:
                continue
            liq = self._prova(f"liquidazioni {a}", self.rete.liq, a, "short" if d > 0 else "long", ora - 15 * MIN_MS) if d else None
            conf = self._prova(f"confluenze {a}", self._confluenze, a, d, e, ora) if d and self.conta else None
            testo = messaggio(e, {**r, "liq": liq, "altre": altre, "confluenze": conf and conf[0]}, (self.sg.get("storia") or {}).get(e["liv"]))
            ok = bool((d or self.fermo) and self.invia(testo, disable_notification=e["liv"] != "rosso"))
            b, w = r["book"] or {}, e["w"]
            self.log(f"[sentinella] {a} {e['liv']} {seg} V {e[f'V{w}']:.1f} z {e[f'z{w}']:.1f} · inviato {ok}")
            out.append({"t": ora, "a": a, "d": d, "liv": e["liv"], "px": e["px"], "sg": round(e["sg"], 5), "V": round(e[f"V{w}"], 2), "z": round(e[f"z{w}"], 2), "q": e[f"q{w}"], "doi": r["doi"], "xb": b.get("xb"), "xa": b.get("xa"), "liq": liq, "conf": conf and conf[1], "inviato": ok})
        self.eventi += out
        self.st["attesa"] = self.st.get("attesa", []) + out
        return out

    def esiti(self, ora: int) -> list[dict]:
        """Eventi di almeno 4 ore fa con ciò che è successo dopo, dalle candele già in memoria: rendimento a 1 e 4 ore, massimo e
        minimo, se ha proseguito (+1), è tornato indietro (−1) o nessuno dei due (0) di mezza σ giornaliera. Una sola volta."""
        out, resta = [], []
        for e in self.st.get("attesa", []):
            if ora - e["t"] < PAUSA_MS + 2 * MIN_MS:
                resta.append(e)
                continue
            d, t = self.k.get(e["a"], {}), e["t"] // MIN_MS * MIN_MS
            r = [math.log(d[t + i * MIN_MS][1] / e["px"]) for i in range(1, 241) if t + i * MIN_MS in d]
            if len(r) == 240:
                v = np.array(r) * (e["d"] or 1)
                su, giu = np.flatnonzero(v >= e["sg"] / 2), np.flatnonzero(v <= -e["sg"] / 2)
                x, y = su[0] if len(su) else 999, giu[0] if len(giu) else 999
                e = e | {"r1h": round(r[59], 5), "r4h": round(r[239], 5), "max": round(max(r), 5), "min": round(min(r), 5), "esito": 0 if x == y else 1 if x < y else -1}
            out.append(e)
        self.st["attesa"] = resta
        return out


def scrivi(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False))
    os.replace(t, p)


def _leggi(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def ciclo(minuti: float, cart: Path, prova: bool = False, rete=None, dorme=time.sleep, adesso=time.time, livelli=None, infraday=None, rottura=None) -> int:
    if os.environ.get("RADAR_SENTINELLA", "1").strip().lower() in SPENTI:
        print("[sentinella] spenta (RADAR_SENTINELLA)")
        return 0
    f, fk, reg = cart / "stato.json", cart / "candele.json", cart / "eventi.jsonl"
    st, vecchie = _leggi(f), _leggi(fk)
    s = Sentinella(json.loads(SOGLIE_FILE.read_text()), rete, st, (lambda t, **k: print("--- messaggio di prova\n" + t) or True) if prova else None, dorme=dorme)
    if rete is None:
        from .confluenze import Contatore
        s.conta = Contatore()
    vivi = None                                          # avviso «BTC vicino a un livello Dwell» (radar/dwell_vivi.py, 25/12/2026)
    if rete is None or livelli is not None:
        from .dwell_vivi import Vivi
        vivi = livelli or Vivi(s.rete.s.get, s.invia)
    infra = infraday                                     # strategia Infraday sulla carta: ordine da preparare, ingresso, uscita (radar/infraday.py, 25/12/2026)
    if rete is None and infra is None:
        from .infraday import Avvisi
        infra = Avvisi(s.rete.s.get, s.invia, Path(__file__).resolve().parents[1] / "data")
    rott = rottura                                       # Rottura, in prova: un avviso all'entrata (radar/rottura.py, 01/01/2027)
    if rete is None and rott is None:
        from .rottura import Avvisi as AvvisiRottura
        rott = AvvisiRottura(s.rete.s.get, s.invia, Path(__file__).resolve().parents[1] / "data")
    fine, ora = adesso() + minuti * 60, int(adesso() * 1000)
    cieche = set()                                       # monete senza la settimana di candele: non possono dare avvisi

    def leggi_storia(a: str, t: int, volte: int) -> None:
        for n in range(volte):
            if s._prova(f"storia {a}", lambda: (s.storia(a, t, vecchie.get(a)), True)[1]):
                if a in cieche:
                    print(f"[sentinella] {a} di nuovo coperta", flush=True)
                    cieche.discard(a)
                return
            if n < volte - 1:
                dorme(5)
        if a not in cieche:
            print(f"[sentinella] {a} senza storia completa: si riprova ogni minuto", flush=True)
        cieche.add(a)
        s.k.setdefault(a, {x[0]: x for x in vecchie.get(a) or []})     # quelle salvate restano: non si riscrive la cache con poche candele

    for a in s.sg["monete"]:
        leggi_storia(a, ora, 3)
    n = vuoti = 0
    while adesso() < fine:
        t = adesso()
        if n and n % RIPROVA_GIRI == 0:
            for a in sorted(cieche):
                leggi_storia(a, int(t * 1000), 1)
        try:
            s.passo(int(t * 1000))
            if fatti := s.esiti(int(t * 1000)):
                cart.mkdir(parents=True, exist_ok=True)
                with reg.open("a") as h:
                    h.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in fatti)
        except Exception as e:  # noqa: BLE001 — il ciclo non si ferma per un giro storto
            vuoti += 1
            print(f"[sentinella] giro non riuscito: {type(e).__name__}: {e}")
        if vivi and (k := s.k.get("BTC")) and int(t * 1000) - (u := max(k)) <= 3 * MIN_MS:   # prezzo fresco: ultima candela al minuto
            s._prova("livelli Dwell", vivi.passo, st, k[u][1], int(t * 1000))
        if infra:
            s._prova("Infraday", infra.passo, st, int(t * 1000))
        if rott:
            s._prova("Rottura", rott.passo, st, int(t * 1000))
        scrivi(f, st)
        if n % 30 == 0:
            scrivi(fk, {a: [s.k[a][x] for x in sorted(s.k[a])] for a in s.k})
        n += 1
        if n % 90 == 0:
            print(f"[sentinella] viva: {n} giri, {len(s.eventi)} avvisi, {vuoti} giri falliti, fonti ferme {sorted(s.err)}{f', SENZA STORIA {sorted(cieche)}' if cieche else ''}", flush=True)
        dorme(max(0.0, PASSO_S - (adesso() - t)))
    return 0


def registro(cart: Path, dst: Path) -> int:
    """Aggiunge al registro del repository gli eventi conclusi che non ha ancora. Solo aggiunte: niente si riscrive."""
    def righe(p: Path) -> list[dict]:
        try:
            return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        except (OSError, ValueError):
            return []
    ha = {(x["a"], x["d"], x["t"]) for x in righe(dst)}
    nuovi = [x for x in righe(cart / "eventi.jsonl") if (x["a"], x["d"], x["t"]) not in ha]
    if nuovi:
        with dst.open("a") as h:
            h.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in nuovi)
    print(f"[sentinella] registro: {len(nuovi)} eventi nuovi")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("cosa", choices=["ciclo", "registro"])
    p.add_argument("--minuti", type=float, default=320)
    p.add_argument("--stato", default="data/sentinella")
    p.add_argument("--prova", action="store_true")
    p.add_argument("--registro", default="data/sentinella.jsonl")
    a = p.parse_args(argv)
    return registro(Path(a.stato), Path(a.registro)) if a.cosa == "registro" else ciclo(a.minuti, Path(a.stato), a.prova)


if __name__ == "__main__":
    raise SystemExit(main())
