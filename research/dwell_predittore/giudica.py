"""Giudizio della versione giornaliera (quella che conta) e confronto con la trimestrale."""
import json, pickle, sys, numpy as np, pr as p, esegui as E, ogni_giorno as O
T = pickle.load(open(p.K / "T.pkl", "rb")); VG = pickle.load(open(p.K / "VG.pkl", "rb")); V = pickle.load(open(p.K / "V.pkl", "rb")); f = lambda c: f"n {c['n']:3d} v {c['vinte']*100:.0f}% {c['fine']:6.0f}$ calo {c['dd']*100:4.1f}% PF {c['pf']:.2f} R {c['R']:+.3f}"
def mostra(nome, o):
    print("==", nome)
    for n, x in o.items():
        if n[0] != "_": print(f"{n:17s} {f(x['tutto'])} | 21-23 {x['prima']['fine']:.0f} | 24-26 {x['dopo']['fine']:.0f} | diff t {x['t']:+.2f} p {x['p']:.3f} | altre n {x['altre']['n']} R {x['altre']['R']:+.3f} t {x['altre']['t']:+.2f} | long {x['long']} | anni {[round(v[2]) for v in x['anni'].values()]}")
    for n, x in o["_quinti"].items(): print(f"  {n:22s} quinti {' '.join(f'{v:+.3f}' for v in x['quinti'])} corr {x['corr']:+.4f} t {x['t']:+.2f}")
tr = p.correggi; W = dict(VG, prezzo=V["prezzo"]); p.correggi = O.correggi; g = E.giudizio(T, W, False); p.correggi = tr; t = E.giudizio(T, V, False); mostra("ogni giorno", g); mostra("ogni trimestre", t); json.dump(dict(giorno=g, trimestre=t), open("giudizio.json", "w"), indent=1, default=float)
