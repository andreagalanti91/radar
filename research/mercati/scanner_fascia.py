"""La fascia probabile di radar/mercati.py regge sulle monete dello Scanner fuori dall'elenco delle 45 più scambiate? (29/12/2026, unione Scanner e Mercati)
Criterio scelto prima di guardare: copertura fra 75 e 85 volte su 100 sia a 7 sia a 30 giorni nell'ultimo anno; se no la fascia non si mostra su quelle monete.
Quantili: quelli del seme (radar/mercati_seme.json), uguali per tutte. Uso: python research/mercati/scanner_fascia.py"""
import json, sys, time
from pathlib import Path
import numpy as np, requests
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R))
from radar import mercati as M
s = requests.Session(); s.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=8)); st = json.loads(M.SEME.read_text()); ora = int(time.time() * 1000)
c = {x["symbol"] for x in M.leggi(s, "ticker/price")}; sc = json.loads((R / "data/scanner.json").read_text()); sc = sc.get("scanner", sc)
gia = {*st["lista"]["monete"], *M.FISSE, *M.AZIONI}; nomi = [r["t"] for r in sc["righe"] if r["t"] not in gia and r["t"] + "USDT" in c]
D, giu = M.tutte(lambda a: M.candele(s, a, "1d", ora), nomi); print("candidate", len(nomi), "lette", len(D), "non lette", giu)
dom = {r["t"]: r.get("ult") for r in sc["righe"]}; g0 = (np.datetime64(sc["settimana"]) - np.datetime64("1970-01-01")).astype(int)
for a, d in D.items():
    x = d[d[:, 0] == g0 * M.G, 4]; r = x[0] / dom[a] - 1 if len(x) and dom[a] else None
    if r is None or abs(r) > .01: print("  chiusura di domenica diversa o assente:", a, r)
def prova(X, tit):
    for o in M.FASCE:
        lo, hi = M.quantile(st, o, .1), M.quantile(st, o, .9); ok = n = 0; per = []
        for a, d in X.items():
            k = m = 0
            for i in range(max(250, len(d) - 365 - o), len(d) - o):
                v = M.volatilita(d[:i + 1])
                if not v: continue
                z = np.log(d[i + o, 4] / d[i, 4]) / (v * o ** .5); k += lo <= z <= hi; m += 1
            ok += k; n += m
            if m > 100: per.append(k / m)
        print(f"{tit}: {o} giorni, dentro {100 * ok / n:.1f} su 100 ({n} casi, {len(per)} monete; quartili per moneta {np.round(100 * np.quantile(per, [.25, .5, .75]), 1)})")
prova(D, "Scanner fuori elenco"); prova(M.tutte(lambda a: M.candele(s, a, "1d", ora), st["lista"]["monete"])[0], "Elenco delle 45")
