# Predittore dei setup Dwell: risultati (27/12/2026)
**In breve**: il predittore riaddestrato ogni giorno non batte la regola attuale (prendere tutti i tocchi forti: 60.000 → 77.639 $ dal 2021) e la conferma su sei monete nuove **non passa**. Va online come informazione in prova, con questi numeri accanto; livelli, verso, ordini, stop e obiettivi non cambiano.

**A. Tutte le entrate passate del pannello**, BTC 2018 - 24/12/2026, 7.477 tocchi, 60.000 $, rischio 0,5%, un ordine:
| Tocco | Operazioni | In utile | Conto | Calo |
|---|---|---|---|---|
| Forte | 528 | 50% | 85.532 $ | 7,0% |
| Forte, solo long | 287 | 53% | 80.074 $ | 4,7% |
| Forte, solo short | 244 | 48% | 64.242 $ | 5,1% |
| Medio | 1.078 | 52% | 49.473 $ | 25,0% |
| Debole | 2.834 | 48% | 16.476 $ | 74,0% |

Entrare a mercato con il prezzo già 0,5% oltre il livello: deboli 3.006 operazioni, 31%, 5.573 $; medi 928, 34%, 37.657 $; forti 439, 33%, 69.342 $.

**Errori**: vanno peggio i tocchi con corsa e volume alti nell'ultima ora, lo stesso livello già andato bene, open interest in aumento. La regola «arrivo calmo» ricavata da qui è bocciata su sei monete nuove (p 0,084).

**B. Predittore giornaliero con tutte le fonti**, BTC 2021-26: 0 regole su 4 promosse (`giudizio.json`).
| Regola | Operazioni | In utile | Conto | Calo | p |
|---|---|---|---|---|---|
| Attuale: tutti i forti | 296 | 52% | 77.639 $ | 4,8% | |
| Qualunque grado se la previsione è buona | 216 | 54% | 61.981 $ | 7,7% | 0,97 |
| Respingere o seguire la corsa | 526 | 51% | 65.422 $ | 10,5% | 0,87 |
| Forti con previsione favorevole | 105 | 59% | 71.339 $ | 2,2% | 0,85 |
| Media degli ultimi 3 anni per grado e verso | 291 | 51% | 70.221 $ | 6,6% | 0,95 |

Open interest, premio, conti long/short, funding, paura e avidità, MVRV e volatilità implicita non aggiungono niente a prezzo e volume (`separa.json`).

**Versione online** (solo prezzo, volume, forma, memoria degli errori; `online_esito.txt`), BTC 2021-26:
| Tocchi | Operazioni | In utile | Conto | Calo |
|---|---|---|---|---|
| Forti favorevoli | 97 | 59% | 68.913 $ | 3,5% |
| Forti contrari | 208 | 50% | 69.516 $ | 6,9% |
| Medi favorevoli | 123 | 46% | 54.352 $ | 11,3% |
| Deboli favorevoli | 476 | 53% | 58.723 $ | 12,7% |

- **Prova unica (aggiunta 4), forti di ADA DOGE LINK BCH TRX AVAX**: favorevoli +0,015R su 1.341 (p dell'utile 0,33), contrari −0,043R su 3.509 (p della differenza 0,079). **Non passa.**
- BTC: 2021-23 favorevoli 62% e +0,36R contro 49% e +0,06R; 2024-26 al contrario, 46% e −0,08R (26 casi) contro 54% e +0,21R (92). Differenza su tutto il periodo p 0,17.
- Sulle cinque monete seguite (addestramento fuori campione nel tempo, stesse monete) separa: +0,153R contro −0,034R, p 0,0001. Il vantaggio non si trasferisce a monete non viste.

**C. Prossimo livello**: il più vicino arriva primo 66 volte su 100 (10.900 casi, attesa mediana 2,5 ore). Il modello, anche riaddestrato ogni giorno, non fa meglio della sola distanza (Brier 0,2120 contro 0,2109, p 0,94): in pagina c'è la probabilità data dalla distanza.

**Controlli del codice online**: 235 tocchi su 235 uguali allo studio (20/11 - 10/12/2026, sei monete: livello, grado, esito, dati); nel rigioco 8-23/12 236 su 236, stesso segno della previsione 235 su 236 (i modelli differiscono per l'ordine delle righe nel campionamento). Esclusi 6 tocchi tagliati a fine dati nello studio.
**Deviazioni**: conferma dell'aggiunta 3 fermata prima di vedere esiti e rifatta sulla versione online (aggiunta 4). `test_online.py` corretto dopo il primo esito rosso: errore del test, non del codice.
Operazioni e tabelle in `Dwell_predittore.xlsx`.
