import json; from pathlib import Path; K=Path("cache"); f=lambda x:f"n {x['n']:4d} R {x['R']:+.3f} t {x['t']:+.2f} v {x['vinte']*100:.0f}%"; c=lambda x:f"n {x['n']} {x['fine']:.0f}$ calo {x['dd']*100:.1f}% PF {x['pf']:.2f} R {x['R']:+.3f}"
o=json.load(open("filtri.json")); print("BASE",f(o["base"]["tutto"]),"| BTC",c(o["base"]["btc"]))
for n,x in o.items():
    if n=="base": continue
    print(f"\n{n}: p caso {x['p_caso']:.4f} t diff {x['t_diff']:+.2f} p {x['p_t']:.4f} tocchi {x['tocchi']} R {x['R_soli'][0]:+.3f}/{x['R_soli'][1]:+.3f}\n  si {f(x['tutto'])} | {' | '.join(f(p) for p in x['periodi'])}\n  no {f(x['contrario'])} | {' | '.join(f(p) for p in x['contrario_periodi'])}\n  monete "+" ".join(f"{m} {v['R']:+.2f}({v['n']})" for m,v in x["monete"].items())+f"\n  BTC si {c(x['btc'])} | no {c(x['btc_contrario'])} | base {c(x['btc_base'])}")
L=[json.load(open(p)) for p in sorted(K.glob("posizioni_*.json"))]
if L:
    v=next(x["vera"] for x in L if "vera" in x); z=[r for x in L for r in x["caso"]]; print("\nLIVELLI POSIZIONI",f(v["tutto"]),"|"," | ".join(f(p) for p in v["periodi"]),"\n  base stesso periodo",f(v["base"]),"|"," | ".join(f(p) for p in v["base_periodi"]),"\n  monete"," ".join(f"{m} {q['R']:+.2f}({q['n']})" for m,q in v["monete"].items()),"\n  BTC",c(v["btc"]),"| base",c(v["btc_base"]),f"\n  p {(1+sum(r>=v['tutto']['R'] for r in z))/(1+len(z)):.3f} caso medio {sum(z)/len(z):+.3f} su {len(z)}")
L=[json.load(open(p)) for p in sorted(K.glob("largo_*.json"))]
if L:
    v=next(x["vera"] for x in L if "vera" in x); z=[r for x in L for r in x["caso"]]; print("\nLARGO scelta",v["scelta"],f(v["scelta_dati"]),"| prova",f(v["prova"]),"| BTC",f(v["btc"]),"| ETH",f(v["eth"]),"\n  conto",c(v["conto_btc"]),"| prova",c(v["conto_prova"]),f"p {(1+sum(r>=v['prova']['R'] for r in z))/(1+len(z)):.3f} caso {sum(z)/len(z):+.3f} su {len(z)}")
    for q in v["varianti"]: print("  ",q["v"],f(q["scelta"]),"|",f(q["prova"]),"|",c(q["conto"]))
