# Dwell con copertura: risultati (25/12/2026)
**Conclusione.** Coprire la posizione non migliora la strategia Dwell: abbassa il calo solo perché la posizione è più piccola, e ogni copertura paga altri costi. Entrare a ogni tocco perde.
Entrare al tocco **solo dopo una corsa ≥3% in 24 ore**, con stop e senza copertura, è in utile su BTC ed ETH in entrambi i periodi, ma la prova su altre quattro monete non la conferma: non promossa.

## Ricerca dichiarata (1.440 combinazioni)
72 ammesse nel 2018-22, 6 finaliste, **0 promosse** nel 2023-26 (migliore +1,3%, Holm 0,86). In utile 2018-26: 170 su 1.440; nei due periodi 79; anche su ETH 6, tutte senza copertura e con corsa 3%.

| Difesa (288 combinazioni ciascuna) | in utile | conto mediano da 10.000 | calo mediano | batte lo stop |
|---|---|---|---|---|
| stop, nessuna copertura | 24% | 6.957 | 35,4% | – |
| blocco 100%, tolto al rientro | 0% | 7.464 | 29,3% | 49% |
| blocco 100%, incassato al livello dopo | 11% | 7.355 | 28,9% | 57% |
| mezza copertura | 7% | 6.954 | 33,8% | 32% |
| rovescio doppio | 18% | 8.436 | 22,0% | 60% |

Dove lo stop perde, la copertura perde meno (posizione più piccola); dove lo stop guadagna, la copertura toglie il guadagno.

## «Quando tocca un livello entra long o short» (stop 1,5%, da 10.000 $, rischio 1%, 2018-26)
| Regola | BTC | ETH |
|---|---|---|
| ogni tocco, obiettivo 1% | 1.922 (2.864 operazioni) | 1.390 |
| ogni ritorno su livello in memoria, obiettivo 1% | 4.213 | 1.587 |
| **dopo corsa 3%, obiettivo 2%** | **12.635** (528 op, 47% vinte, calo 16,2%, PF 1,10) | **15.183** (838 op, calo 14,2%, PF 1,11) |
| dopo corsa 3%, obiettivo livello dopo | 19.384 (calo 17,1%, PF 1,25) | 9.100 |

La regola in grassetto: media +8,0 pb su BTC (livelli a caso −6,7, p 0,025) e +8,9 pb su ETH (a caso −9,6, p 0,008); i p sono ottimisti perché la regola è stata scelta sugli stessi dati.
Con costi doppi: 10.015 e 10.499. **Prova su monete nuove** (regola fissata prima): BNB 5.028, SOL 9.361, XRP 13.054, LTC 6.245; 3.747 operazioni, media −3,1 pb, a caso −4,8, p 0,28; positive 1/4
(ne servivano 3). Non regge.

## Altri controlli
- **Studio senza copertura** (`../dwell_strategia2`, 13.230 combinazioni): 400 ammesse, 6 finaliste, 0 promosse. La più vicina (corsa 3% + VWAP del mese contrario, stop 1,5%, livello dopo): BTC 15.612 nel 2018-26,
  2023-26 +10,5% con Holm 0,04, ma ETH 7.995 e solo 1 anno su 4 in utile nella prova. Ripetendo la ricerca su 10 serie di livelli a caso, in 2 casi una finalista fa altrettanto o meglio.
- **Spot coperto con short Dwell**: chi tiene BTC e apre short sulle resistenze fa meglio di chi tiene e basta in 17 combinazioni su 72 (ETH 8); la migliore 3,95 volte contro 3,43 con metà capitale; mediana peggiore.
- **«Apprendere» i livelli** (`apprende.py`): chi nei 60 giorni prima ha respinto almeno il 60% delle volte respinge poi il 46,6% (tutti 49,1%). I livelli si aggiornano, ma non meritano voti.
