"""Sentinella: volumi insoliti in salita e in discesa, minuto per minuto, su BTC, ETH, SOL e ZEC (research/balzo, PREREG-2.md).
Ogni ~20 secondi legge scambi, book, posizioni aperte e liquidazioni. Avvisa quando in 3 minuti il volume è molte volte il normale, il prezzo si muove molto e gli scambi a mercato vanno nello
stesso verso. È un AVVISO, non un segnale d'ingresso: W3.2, posizioni e ordini non cambiano.
Fonti pubbliche: OKX (perp: prezzo, volume, book, open interest, liquidazioni), data-api.binance.vision (spot: acquisti a mercato, book).
Uso: python -m radar.sentinella ciclo --minuti 320 [--stato CARTELLA] [--prova]    (--prova: scrive il messaggio nel log, non lo invia)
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
QUOTA, PAUSA_MS = 0.55, 4 * 3_600_000                    # acquisti a mercato ≥ 55% (o ≤ 45%); stesso verso: un avviso ogni 4 ore
BOOK_BASE, BOOK_OGNI_MS, BOOK_MIN = 2016, 5 * MIN_MS, 36  # normale del book: mediana dei campioni a 5 minuti, almeno 3 ore
SOGLIE_FILE = Path(__file__).resolve().parents[1] / "research" / "balzo" / "soglie.json"
SPENTI = ("0", "no", "off", "false")


# ---------------------------------------------------------------- misure (pure)
def misura(k: np.ndarray, taker: tuple[float, float] | None) -> dict | None:
    """k = candele al minuto [inizio ms, chiusura, volume $] ordinate, l'ultima può essere in corso. taker = (acquisti a mercato $, totale $) degli stessi 3 minuti.
    La finestra è l'ultima candela più le due prima: con la candela in corso il volume è sottostimato, mai gonfiato."""
    if len(k) < 7000 or k[-1, 0] - k[-4, 0] != 3 * MIN_MS:
        return None
    lc, v = np.log(k[:, 1]), k[:, 2]
    r = np.diff(lc)[:-3][-BASE_MIN:]
    p = v[:-3][-BASE_MIN:]
    p = p[len(p) % 3:].reshape(-1, 3).sum(1)
    s, med = float(np.std(r, ddof=1)), float(np.median(p))
    if not (s > 0 and med > 0):
        return None
    q = taker[0] / taker[1] if taker and taker[1] > 0 else None
    r3 = float(lc[-1] - lc[-4])
    return {"px": float(k[-1, 1]), "V": float(v[-3:].sum() / med), "Z": r3 / (s * 3 ** .5), "Q": q, "vol3": float(v[-3:].sum()), "r3": r3, "r15": float(lc[-1] - lc[-16]), "r60": float(lc[-1] - lc[-61])}


def livello(m: dict | None, sg: dict) -> tuple[int, str] | None:
    """(verso, 'rosso'|'giallo') o None. sg = {'su': {'giallo': [v, z], 'rosso': [v, z]}, 'giù': …}"""
    if not m or m["Q"] is None:
        return None
    d = 1 if m["Z"] > 0 else -1
    if (m["Q"] < QUOTA) if d > 0 else (m["Q"] > 1 - QUOTA):
        return None
    for liv in ("rosso", "giallo"):
        v, z = sg["su" if d > 0 else "giù"][liv]
        if m["V"] >= v and abs(m["Z"]) >= z:
            return d, liv
    return None


def fasce(bids: list, asks: list, mult: float = 1.0, pct: float = 1.0) -> dict:
    """Dollari in attesa entro ±pct% dal prezzo medio."""
    b, a = [[(float(x[0]), float(x[1]) * mult) for x in y] for y in (bids, asks)]
    mid = (b[0][0] + a[0][0]) / 2
    return {"mid": mid, "bid": sum(p * q for p, q in b if p >= mid * (1 - pct / 100)), "ask": sum(p * q for p, q in a if p <= mid * (1 + pct / 100))}


def decide(st: dict, a: str, m: dict | None, sg: dict, ora: int) -> dict | None:
    """Evento da avvisare. Stesso verso: silenzio finché passano 4 ore dall'ultimo allarme VISTO, salvo il passaggio da giallo a rosso."""
    e = livello(m, sg)
    if not e:
        return None
    d, liv = e
    c = st.setdefault("episodi", {}).setdefault(f"{a}{'+' if d > 0 else '-'}", {"t": 0, "liv": None})
    nuovo = ora - c["t"] >= PAUSA_MS
    sale = not nuovo and c["liv"] == "giallo" and liv == "rosso"
    c["t"] = ora
    if nuovo or sale:
        c["liv"] = liv
        return {"a": a, "d": d, "liv": liv, "t": ora, "sale": sale, **m}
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


def messaggio(e: dict, ctx: dict, sg: dict) -> str:
    su = e["d"] > 0
    q = e["Q"] if su else 1 - e["Q"]
    L = [f"{'🟢' if su else '🔴'} <b>{e['a']}: volume insolito in {'salita' if su else 'discesa'}{' · forte' if e['liv'] == 'rosso' else ''}</b>",
         f"Prezzo: {_px(e['px'])} · {_pc(e['r3'])} in 3 minuti, {_pc(e['r60'])} in un'ora",
         f"Volume: {e['V']:.0f} volte il normale ({_m(e['vol3'])} sul perp OKX)",
         f"{'Acquisti' if su else 'Vendite'} a mercato: {100 * q:.0f}% degli scambi spot"]
    b = ctx.get("book")
    if b:
        x, usd = (b.get("xa"), b["ask"]) if su else (b.get("xb"), b["bid"])
        nota = "" if x is None else " · metà del normale o meno" if x <= .5 else " · più sottile del normale" if x < .85 else " · nella norma" if x < 1.2 else " · più spesso del normale"
        L.append(f"Book: {_m(usd)} in {'vendita' if su else 'acquisto'} entro l'1%{nota}")
    if ctx.get("doi") is not None:
        o = ctx["doi"]
        L.append(f"Posizioni aperte: {_pc(math.log1p(o))} in 15 minuti" + (f" ({'gli short' if su else 'i long'} stanno chiudendo)" if o < -.003 else " (entrano posizioni nuove)" if o > .003 else ""))
    if ctx.get("liq"):
        L.append(f"Liquidati {'short' if su else 'long'}: {_m(ctx['liq'])} in 15 minuti su OKX")
    if ctx.get("altre"):
        L.append("Già partite: " + ", ".join(ctx["altre"]))
    s = (sg.get("storia") or {}).get(e["liv"])
    if s:
        L.append(f"<i>Nel passato ha proseguito nel {s['si']}% dei casi (a caso: {s['caso']}%). È un avviso, non un ingresso.</i>")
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
        return {int(x[0]): (float(x[10]), float(x[7])) for x in self.j(BIN + "klines", symbol=a + "USDT", interval="1m", limit=6)}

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
    def __init__(self, soglie: dict, rete=None, stato: dict | None = None, invia=None, log=print):
        self.sg, self.rete, self.st, self.invia, self.log, self.k, self.eventi = soglie, rete or Rete(), stato if stato is not None else {}, invia or tg.send, log, {}, []
        self.err: dict[str, int] = {}

    def storia(self, a: str, ora: int) -> None:
        """7 giorni di candele al minuto: 101 richieste, solo all'avvio."""
        d = {x[0]: x for x in self.rete.candele(a)}
        while min(d) > ora - (BASE_MIN + 240) * MIN_MS:
            q = self.rete.candele(a, min(d))
            if not q:
                break
            d |= {x[0]: x for x in q}
            time.sleep(.11)
        self.k[a] = d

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
        t = self._prova(f"scambi {a}", self.rete.taker, a)
        w = [t[x] for x in (int(y) for y in k[-3:, 0]) if t and x in t]
        m = misura(k, (sum(x[0] for x in w), sum(x[1] for x in w)) if w else None)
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

    def passo(self, ora: int) -> list[dict]:
        out = []
        with ThreadPoolExecutor(4) as ex:
            R = dict(zip(self.sg["monete"], ex.map(lambda a: self.moneta(a, ora), self.sg["monete"])))
        for a, r in R.items():
            e = decide(self.st, a, r["m"], self.sg["monete"][a], ora) if r else None
            if not e:
                continue
            seg = "+" if e["d"] > 0 else "-"
            altre = [f"{x} {round((ora - v['t0']) / MIN_MS)} minuti prima" for x in self.sg["monete"] if x != a and (v := self.st.get("partenze", {}).get(x + seg)) and MIN_MS <= ora - v["t0"] <= 2 * 3_600_000]
            self.st.setdefault("partenze", {}).setdefault(a + seg, {"t0": ora})
            if not e["sale"]:
                self.st["partenze"][a + seg] = {"t0": ora}
            liq = self._prova(f"liquidazioni {a}", self.rete.liq, a, "short" if e["d"] > 0 else "long", ora - 15 * MIN_MS)
            testo = messaggio(e, {**r, "liq": liq, "altre": altre}, self.sg["monete"][a]["su" if e["d"] > 0 else "giù"])
            ok = bool(self.invia(testo, disable_notification=e["liv"] != "rosso"))
            b = r["book"] or {}
            self.log(f"[sentinella] {a} {'su' if e['d'] > 0 else 'giù'} {e['liv']} V {e['V']:.1f} Z {e['Z']:.1f} Q {e['Q']:.2f} · inviato {ok}")
            out.append({"t": ora, "a": a, "d": e["d"], "liv": e["liv"], "px": e["px"], "V": round(e["V"], 2), "Z": round(e["Z"], 2), "Q": round(e["Q"], 3), "doi": r["doi"], "xb": b.get("xb"), "xa": b.get("xa"), "liq": liq, "inviato": ok})
        self.eventi += out
        return out


def scrivi(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False))
    os.replace(t, p)


def ciclo(minuti: float, cart: Path, prova: bool = False, rete=None, dorme=time.sleep, adesso=time.time) -> int:
    if os.environ.get("RADAR_SENTINELLA", "1").strip().lower() in SPENTI:
        print("[sentinella] spenta (RADAR_SENTINELLA)")
        return 0
    f, reg = cart / "stato.json", cart / "eventi.jsonl"
    try:
        st = json.loads(f.read_text())
    except (OSError, ValueError):
        st = {}
    s = Sentinella(json.loads(SOGLIE_FILE.read_text()), rete, st, (lambda t, **k: print("--- messaggio di prova\n" + t) or True) if prova else None)
    fine, ora = adesso() + minuti * 60, int(adesso() * 1000)
    for a in s.sg["monete"]:
        for n in range(3):
            if s._prova(f"storia {a}", lambda: (s.storia(a, ora), True)[1]):
                break
            dorme(5)
        s.k.setdefault(a, {})
    n = vuoti = 0
    while adesso() < fine:
        t = adesso()
        try:
            for e in s.passo(int(t * 1000)):
                cart.mkdir(parents=True, exist_ok=True)
                with reg.open("a") as h:
                    h.write(json.dumps(e, ensure_ascii=False) + "\n")
        except Exception as e:  # noqa: BLE001 — il ciclo non si ferma per un giro storto
            vuoti += 1
            print(f"[sentinella] giro non riuscito: {type(e).__name__}: {e}")
        scrivi(f, st)
        n += 1
        if n % 90 == 0:
            print(f"[sentinella] viva: {n} giri, {len(s.eventi)} avvisi, {vuoti} giri falliti, fonti ferme {sorted(s.err)}", flush=True)
        dorme(max(0.0, PASSO_S - (adesso() - t)))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("cosa", choices=["ciclo"])
    p.add_argument("--minuti", type=float, default=320)
    p.add_argument("--stato", default="data/sentinella")
    p.add_argument("--prova", action="store_true")
    a = p.parse_args(argv)
    return ciclo(a.minuti, Path(a.stato), a.prova)


if __name__ == "__main__":
    raise SystemExit(main())
