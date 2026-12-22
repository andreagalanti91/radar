# Modello che impara dalle strategie · risultati (22/12/2026; PREREG 76e7f18)

**0/8: nessun modello batte W3.2 e il caso. Dividere in parti uguali fra strategie diverse funziona meglio che cercare di indovinare la migliore.** Settimanale, 10.000 $, costi compresi.

| Gruppo | Conto | Finale | CAGR | Calo | Sharpe | p contro il caso |
|---|---|---|---|---|---|---|
| G1 classiche (22), 2021–26 | W3.2 | 62.319 | 36,3% | −18,1% | 1,28 | |
| | parti uguali | 19.334 | 11,8% | −22,5% | 0,72 | |
| | L1 fiducia progressiva | 17.832 | 10,3% | −26,4% | 0,57 | 0,999 |
| | L2 le migliori tre | 10.162 | 0,3% | −62,4% | 0,21 | 0,788 |
| | L3 fiducia prudente | 25.369 | 17,1% | −28,9% | 0,75 | 0,227 |
| | L4 modello con contesto | 11.394 | 2,2% | −35,2% | 0,21 | 0,875 |
| G2 archivio (27), 2022–26 | W3.2 | 31.462 | 26,3% | −18,1% | 0,99 | |
| | parti uguali | 17.507 | 12,1% | −4,0% | 1,43 | |
| | L1 | 16.383 | 10,6% | −6,1% | 1,11 | 0,919 |
| | L2 | 16.153 | 10,3% | −17,5% | 0,62 | 0,505 |
| | L3 | 15.167 | 8,9% | −3,0% | 1,43 | 0,077 |
| | L4 | 14.277 | 7,5% | −8,2% | 0,77 | 0,336 |

## Perché non impara (`dopo.txt`, controlli successivi)
- Servono anni: una strategia buona (Sharpe 1,3) fra 22 è riconosciuta da L3 nel 27% dei casi dopo 1 anno, 50% dopo 3, 86% dopo 10. Per distinguerla da zero da sola: 3,7 anni di risultati.
- La classifica di un anno dice poco o nulla di quella dell'anno dopo (correlazioni in `dopo.txt`).
- Le parti uguali dell'archivio vanno bene perché le strategie sono quasi scorrelate (0,09), ma dentro c'è il senno di poi: senza W3.2, opzioni e sblocchi lo Sharpe scende da 1,43 a 0,66.

## Precisazioni
- I vicini di L3 coincidono con la base: la prudenza si semplifica quando i pesi si normalizzano a 1, quindi il criterio 5 per L3 non prova nulla. Il giudizio non cambia (mancano 2, 3 e 4).
- La prima tabella «quanto serve» in `risultati.txt` favoriva la strategia buona nei pareggi (L1 «100%» a 1 anno): vale quella di `dopo.txt` e `quanto_serve.csv`.
- TRX non è nel gruppo G2 (curva non salvata nei file).
