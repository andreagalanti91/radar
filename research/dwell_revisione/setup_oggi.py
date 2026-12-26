"""Setup attuali del pannello, piano online e con la correzione a. Uso: python setup_oggi.py CARTELLA_SITO"""
import sys, json; sys.path.insert(0, sys.argv[1]); from radar import setup_dwell as S
b = S.giro(); L = b["livelli"]; px = b["prezzo"]; c24 = b["k"][-97][2]; o = []
for x in sorted(L, key=lambda y: -y["prezzo"]):
    l = x["prezzo"]; d = (-1 if x["lato"] == "sotto" else 1) if abs(px / l - 1) < .01 and x["lato"] else (-1 if px < l else 1); g = S.grado(x, (l / c24 - 1) * -d, b["calcolato"]); a, s = S.piano(x, d, L, False), S.piano(x, d, L, True); T = a["tp"] * (1 - d * .001) if a["livello"] else a["tp"]
    o.append(dict(l=l, d=d, g=g, tuo=x["tipo"] == "tuo", ing=a["medio"], sl=a["sl"], tp=a["tp"], tpa=T, medio3=s["medio"], tp3=s["tp"], dentro=[y["prezzo"] for y in L if y is not x and 1e-6 < (y["prezzo"] / l - 1) * -d <= .015], salta=[y["prezzo"] for y in L if y is not x and (y["prezzo"] - a["medio"]) * d > 0 and (a["tp"] - y["prezzo"]) * d > 1]))
json.dump(dict(prezzo=px, quando=b["calcolato"], setup=o), open("setup_oggi.json", "w")); gp = [((x["tp"] / x["ing"] - 1) * x["d"] - .0004) / ((1 - x["sl"] / x["ing"]) * x["d"] + .0009) for x in o]
print(len(o), "setup; G/P sotto 1 con un ordine:", sum(v < 1 for v in gp), "| con livelli dentro lo stop:", sum(bool(x["dentro"]) for x in o), "| che saltano un livello:", sum(bool(x["salta"]) for x in o), "prezzo", px)
