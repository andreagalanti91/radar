"""I livelli di adesso uno per uno: tocchi e respinte dell'1% dal 2018 nella stessa zona (±0,3%), e quota di respinte per lato."""
import sys, json, numpy as np, v, m
sys.path.append("/tmp/claude-0/s/531790966300/scratchpad/wt"); import requests
from radar import dwell_vivi as V
def prove(B, p):
    """Arrivi da almeno l'1% di distanza fino al livello: respinto = torna indietro dell'1% prima di passare oltre dell'1%."""
    H, L = B.H, B.L; n = B.n; M = np.flatnonzero((L <= p * 1.01) & (H >= p * .99)); out = []; st = 0; lato = 0
    if not len(M): return out
    ex = np.flatnonzero((H >= p * 1.01) | (L <= p * .99)); tk = np.flatnonzero((L <= p) & (H >= p)); i = 0
    while True:
        a = np.searchsorted(tk, i)
        if a >= len(tk): return out
        t = tk[a]; k = np.searchsorted(ex, t) - 1
        if k < 0: i = t + 1; continue
        lato = 1 if B.C[ex[k]] < p else -1; k = np.searchsorted(ex, t + 1)
        if k >= len(ex): return out
        e = ex[k]; su, giu = H[e] >= p * 1.01, L[e] <= p * .99
        out.append((int(B.anno[t]), lato, bool(giu if lato > 0 else su) and not (su and giu))); i = e + 1
if __name__ == "__main__":
    B = m.Min("BTC"); g = V.giro(); px = g["prezzo"]; R = []
    for x in g["livelli"]:
        q = prove(B, x["prezzo"]); s = [z for z in q if z[1] == (1 if x["prezzo"] > px else -1)]; r = [z for z in s if z[0] == 2026]
        R.append(dict(x, dista=x["prezzo"] / px - 1, prove=len(s), respinte=sum(z[2] for z in s), prove26=len(r), respinte26=sum(z[2] for z in r)))
    json.dump(dict(prezzo=px, calcolato=g["calcolato"], livelli=R), open(m.Path(__file__).parent / "cache/tabella.json", "w")); print("BTC", px)
    for r in R: print(f"{r['prezzo']:9.0f} {r['dista']*100:+6.1f}% {r['tipo']:8s} {'short' if r['dista']>0 else 'long ':5s} dal 2018 {r['respinte']:3d}/{r['prove']:3d} {r['respinte']/max(1,r['prove'])*100:3.0f}% | 2026 {r['respinte26']}/{r['prove26']}")
    a = sum(r["prove"] for r in R); print("insieme", sum(r["respinte"] for r in R), "/", a)
