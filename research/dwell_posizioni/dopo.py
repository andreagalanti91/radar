"""Solo BTC, descrittivo: base e base con «scarica» negli stessi anni; piano a un ordine e a tre ordini come nel pannello."""
import numpy as np, pos as P, esegui as E, prova_btc as B; r = P.r
z = E.mon("BTC"); F = r.forti(z); c = P.condizioni(z, F)[:, 0]
for n, k in (("base", np.isfinite(c)), ("scarica", c == 1), ("carica", c == 0)):
    t = r.corri(z, P.sub(F, k), "1,5%", "a")
    for ris in (.005, .01): q = r.conto(t, ris=ris); g = np.minimum(1, ris / t["per"]) * t["r"]; print(f"{n:8s} rischio {ris*100}% n {q['n']} ({q['n']/6.32:.0f}/anno) vinte {q['vinte']*100:.0f}% {q['fine']:.0f}$ {((q['fine']/6e4)**(1/6.32)-1)*100:+.1f}%/anno calo {q['dd']*100:.1f}% PF {q['pf']:.2f} media vinta {g[g>0].mean()*100:.2f}% persa {g[g<0].mean()*100:.2f}%")
