"""Rivive un tratto con lo scanner vero (radar/confluenze.py) scaricando i minuti OKX. Senza book, spot e posizioni. Uso: python rivivi50.py DA A (UTC)"""
import sys, json, pandas as pd; sys.path.insert(0, "../.."); from concurrent.futures import ThreadPoolExecutor as TP; from radar import confluenze as C, sentinella as S
da, a = (int(pd.Timestamp(t).timestamp() * 1000) for t in sys.argv[1:3]); V = C.Rete(); conf = json.loads(C.CONF_FILE.read_text()); L = V.universo(); print(len(L), "monete:", " ".join(L)); M, K5, SG, msg = {}, {}, {}, []


def scarica(m):
    for prova in range(3):
        try:
            d, p = {}, a + 60_000
            while p > da - 3_700_000: q = V.candele(m, "1m", p); d |= {x[0]: x for x in q}; p = min(x[0] for x in q)
            e, p = {}, a // C.M5 * C.M5
            while p > da - (C.BASE5 + 14) * C.M5:
                q = V.candele(m, "5m", p)
                if not q: break
                e |= {x[0]: x for x in q}; p = min(x[0] for x in q)
            M[m], K5[m], SG[m] = d, e, V.sigma(m); return
        except Exception as x: err = x
    print("persa", m, type(err).__name__)


class Passata:
    ora = 0
    def candele(self, m, bar="1m", prima=None, n=100): d, q = (M, 60_000) if bar == "1m" else (K5, C.M5); return sorted(x for t, x in d[m].items() if t < (prima or self.ora) and (bar == "1m" or t + q <= self.ora))[-n:]
    def sigma(self, m): return SG[m]
    def _no(self, *q): raise RuntimeError
    spot = book = tutte_oi = storia_oi = tutti_funding = _no


import os, pickle; cache = os.environ.get("RIVIVI_CACHE")
if cache and os.path.exists(cache): M, K5, SG = pickle.load(open(cache, "rb"))
else:
    with TP(8) as ex: list(ex.map(scarica, L))
    if cache: pickle.dump((M, K5, SG), open(cache, "wb"))
import numpy as np; TOP = {}; vera = S.punteggio
r = Passata(); s = C.Scanner(conf, r, {}, lambda t, **k: (msg.append((r.ora, t)), True)[1], lambda *q: None); s.monete = [m for m in L if m in M]
mis = C.misura
def spia(k, sg, b):
    m = mis(k, sg, b)
    if m: nome = next(x for x in SG if SG[x] == sg); v = "su" if m["z5"] > 0 else "giù"; TOP[nome, v] = max(TOP.get((nome, v), (0,)), (round(S.punteggio(m), 1), pd.Timestamp(r.ora, unit="ms").strftime("%d/%m %H:%M"), round(100 * m["r5"], 1), round(m["V5"], 1)))
    return m
C.misura = spia
for t in range(da, a, 60_000): r.ora = t; s.passo(t)
print("punteggi più alti (UTC), soglia", conf["soglie"]["scatta"])
for k, v in sorted(TOP.items(), key=lambda x: -x[1][0])[:15]: print(k, v)
for t, x in msg: print("===", pd.Timestamp(t, unit="ms", tz="UTC").tz_convert("Europe/Rome").strftime("%d/%m %H:%M")); print(x)
