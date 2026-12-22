# Short sui perp appena quotati · risultati · 22/12/2026
PREREG d56b448, deviazione 1 ed esecuzione 4acfa67 (Holm m = 2). Verdetto: **0/2, W3.2 invariata**. Controllo indipendente dei segni con uno studio di eventi
scritto da zero (`controllo.py`); revisione da parte di un secondo agente non fatta.

| Regola | Alfa netta 2020–26 | S 2020–23 | P 2024–26 | D dal 10/02/2025 | Holm | Placebo p | Conto 10.000 $ | Calo massimo | Verdetto |
|---|---|---|---|---|---|---|---|---|---|
| N1 età 15–180 giorni | −3,6 ± 9,7 | −1,7 | −5,8 | −24,3 | 0,64 | 0,96 | 6.008 $ | −72,6% | respinta |
| N2 solo sotto il primo giorno | +8,2 ± 9,3 | +4,2 | +10,9 | +0,8 | 0,38 | 0,08 | 13.197 $ | −68,1% | respinta |

Punti % l'anno sul capitale, dopo costi e funding, sopra monete mature e BTC.

## Perché non funziona, anche se il racconto è vero
- **Il racconto è vero per la moneta tipica**: su 644 quotazioni, dal 15° al 180° giorno il 79% rende meno di BTC; la moneta mediana perde il 43%.
- **Le code lo annullano**: il 36% raddoppia almeno una volta nella finestra. Per lo short l'evento mediano rende +42%, quello medio −20%.
- **Il funding lo incassa qualcun altro**: neutro nel 2020–23 (−0,2 punti), −11,7 nel 2024–26, **−19,1 dal 02/2025**. L'idea è diventata nota e chi è short paga per esserlo.
- Il 2021 da solo costa −70% (N1): stagione delle alt, short senza limite di perdita.

## Limiti
- La potenza dichiarata era troppo ottimista: ES 3,5 dai portafogli di monete mature, 9,7 quello vero (le monete nuove sono molto più volatili). Il minimo rilevabile
  reale è circa 25 punti, non 10. «Respinta» = non dimostrata; per N2 l'intervallo al 90% va da circa −7 a +24.
- N2 abbinata a W3.2 (80/20, descrittivo) porta il CAGR/DD da 2,47 a 2,88 con correlazione −0,07, ma il suo rendimento non si distingue da zero: non è un motivo per usarla.

## Si impara
1. La potenza si calcola su portafogli con la **stessa volatilità** della regola, non solo con le stesse date e gli stessi pesi.
2. Un effetto vero sulla mediana può essere perdente in media: per gli short contano le code e il funding, non la percentuale di volte in cui si ha ragione.
3. Uso pratico: **non comprare per tenere** un perp quotato da 2 settimane a 6 mesi. È un avvertimento, non un segnale.
Non riproporre: short sistematico delle quotazioni nuove con altre età, soglie o coperture sugli stessi dati.
