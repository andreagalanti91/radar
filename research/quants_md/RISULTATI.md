# quants.md/opus-5.6 · risultati · 23/12/2026 · **0 regole nuove su 5**

94 schede lette: sono istruzioni per far fare i conti a Claude, non strategie con risultati propri. Il motore riproduce la curva in uso (158.644 $) al centesimo.

| Dal 2021, 10.000 $ | Finale | All'anno | Calo | Rendimento/calo | Esito |
|---|---|---|---|---|---|
| **W3.2 + opzioni BTC (in uso)** | 158.644 | 58,9% | −21,7% | 2,71 | riferimento |
| B1 spread al posto dell'opzione | 108.473 | 49,1% | −25,6% | 1,91 | no: taglia i guadagni grandi (moltiplicatore medio 1,79 contro 2,77) |
| B2 freno sul calo del conto | 58.250 | 34,3% | −13,4% | 2,57 | no: a pari calo 58,3% contro 58,9% |
| B3 niente ingressi senza tendenza (Hurst) | 138.985 | 55,4% | −19,5% | 2,83 | no: blocca 4 ingressi su 29, peggiora nel 2021–23 e con 200 giorni (1,98) |
| B4 termometro del ciclo | 97.562 | 46,4% | −19,5% | 2,38 | no: p 0,63 |
| B5 spurgo dell'open interest e recupero | – | – | – | – | no: 23 casi, +0,70% medio, ETH −0,50% |

## Verifiche sulla strategia in uso
- **Costi:** con costi doppi 55,6% l'anno, tripli 52,5%. Regge.
- **Impostazioni:** Sharpe 0,90–1,23 nelle nove combinazioni vicine, caduta 0,24 (soglia 0,40). Regge.
- **Scegliere ogni anno la variante migliore del passato:** 20,6% l'anno contro 34,2% di W3.2 ferma. Non ritoccare i parametri.
- **Fortuna:** Sharpe corretto 0,91 con 100 prove, 0,79 con 500, 0,73 con 1.000: «incerta», sotto 0,95. Con la varianza vera fra le 99 strategie provate, molto diverse fra loro, scende a 0,07: il risultato non è distinguibile dalla migliore di tante prove. Probabilità di adattamento 0,09 fra 72 strategie (buona), 0,42 fra le 27 varianti di W3.2 (quasi uguali fra loro).
- **Concentrazione:** le prime 3 operazioni fanno il 44% dell'utile.
- **Calo atteso** (10.000 storie rimescolate): in un anno mediano −17%, 95° percentile −28%; oltre −10% nel 96% dei casi; anno in perdita 9%. Per restare entro −10% nel 95% dei casi: 30% del conto su un anno, 20% su sei.

## Che cosa conviene portare nel tool
Costo delle opzioni (volatilità implicita contro storica e contro l'ultimo anno, protezione al ribasso, scadenze), contratti con volumi anomali, tabella «se BTC fa ±5/10%» sull'opzione aperta, calo atteso accanto al rendimento; Sharpe corretto e PBO come controllo fisso delle prossime ricerche. Sono informazioni, non segnali. Lasciata fuori la gamma dei market maker (GEX): richiede di supporre chi ha venduto, dato che non esiste.
File: `PREREG.md`, `risultati.txt`, `spread.csv`, `curve.csv`.
