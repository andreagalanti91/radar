# Formula dei livelli Dwell: risultati (01/01/2027, solo BTC)

**Conclusione.** La formula «ombre × tempo» sulle candele giornaliere ritrova le linee tracciate a mano, ma usata come segnale perde. Online va come mappa: Infraday, Rottura, avvisi e W3.2 non cambiano.

## Formula
Per ogni fascia di prezzo dello 0,05%: tempo = giorni che la coprono, ombre = giorni in cui il prezzo sta fuori dal corpo della candela. Punteggio = √(ombre × tempo), lisciato allo 0,1%.
Livelli = picchi distanti almeno l'1,2%. Forza = punteggio diviso la media fra −3% e +3% (forte da 1,2, medio da 1,0). Storia: ultimi 1.500 giorni esclusi gli ultimi 90.

## Passo 1, quante linee ritrova (8 di riferimento)
| Prova | Trovate | A caso |
|---|---|---|
| 84 formule, Binance, entro 0,25% | 7 su 8 (p 0,014 corretto per la scelta) | la migliore di 84: 4,75 |
| 84 formule, Bybit, entro 0,25% | 6 su 8 (p 0,089: sotto il criterio del 95%) | |
| Versione online, Binance, entro 0,25% / 0,5% | 6 e 8 su 8 | 2,3 e 4,5 |

La versione online (sito.py) è stata definita dopo aver visto le linee: i suoi p (0,009) NON tengono conto della scelta. Va confermata su linee nuove.
Le soglie di forza non aiutano a riconoscere le linee di riferimento: con i soli «forti» se ne ritrovano 3 su 8 (mappa.py, versione precedente della griglia).

## Passo 2, come segnale (60.000 $, rischio 0,5%, costi compresi)
| Livelli | Regole | 2026: n, utile, conto, calo | 2018-2026: n, utile, conto, calo |
|---|---|---|---|
| a 10 giorni (oggi) | Infraday | 26, 50,0%, 59.977 $, 3,3% | 528, 50,4%, 85.532 $, 7,7% |
| a 10 giorni (oggi) | Rottura | 23, 60,9%, 60.267 $, 2,5% | 343, 65,0%, 71.394 $, 5,4% |
| formula, versione online | Infraday | 121, 42,1%, 54.704 $, 11,1% | 1.306, 44,6%, 33.476 $, 46,4% |
| formula, versione online | Rottura | 99, 60,6%, 58.732 $, 4,1% | 959, 64,8%, 59.062 $, 9,6% |
| formula, 16 livelli «memoria» | Infraday | 112, 42,9%, 56.707 $, 8,4% | 1.257, 43,6%, 36.168 $, 42,8% |
| formula, 16 livelli «memoria» | Rottura | 91, 57,1%, 57.740 $, 4,3% | 896, 64,2%, 62.179 $, 8,7% |

Con i 16 livelli «memoria» i tocchi rendono come prezzi a caso: 40,4% contro 40,2%; quelli di corsa 42,2% contro 42,0%. Nessun vantaggio sul caso: bocciata come segnale.
Nel backtest online i livelli sono cercati a ±15% dal prezzo del giorno prima, sul sito a ±20%.

File: formula.py, passo2.py, mappa.py, sito.py; dati in passo1_*.json, passo2.json, passo2_memoria.json, sito.json.
