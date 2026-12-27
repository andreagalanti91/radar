"""I setup di adesso con il codice e i modelli del sito. Uso: oggi.py CARTELLA_SITO"""
import json, sys; sys.path.insert(0, sys.argv[1]); from radar import setup_dwell as S
b = S.giro(); L = b["livelli"]; px = b["prezzo"]; c24 = b["k"][-97][2]; o = []
for x in sorted(L, key=lambda y: -y["prezzo"]):
    l = x["prezzo"]; d = (-1 if x["lato"] == "sotto" else 1) if abs(px / l - 1) < .01 and x["lato"] else (-1 if px < l else 1); r = (l / c24 - 1) * -d; g = S.grado(x, r, b["calcolato"]); p = S.piano(x, d, L, False); q = abs(l / px - 1) / b["vol"]; o.append(dict(l=l, d=d, g=g, corsa=r, voto=x["voto"], ing=p["medio"], sl=p["sl"], tp=p["tp"], tipo="tuo" if x["tipo"] == "tuo" else "del giorno" if x["giorno"] else "memoria", dist=l / px - 1))
json.dump(dict(prezzo=px, quando=b["calcolato"], previsione=b["previsione"], primo=S.primo(L, px), setup=o), open("oggi.json", "w"), indent=1); print(px, b["previsione"], S.primo(L, px))
for x in o: print(f"{x['l']:9.1f} {100*x['dist']:+5.1f}% {'long ' if x['d']>0 else 'short'} {x['g']:7s} {x['tipo']:10s} corsa {100*x['corsa']:+.1f}% previsione {x['voto'] if x['voto'] is None else round(x['voto'],3)} ing {x['ing']:.0f} sl {x['sl']:.0f} tp {x['tp']:.0f}")
