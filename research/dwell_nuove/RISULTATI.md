# Otto strategie nuove sui livelli Dwell: risultati (25/12/2026)
**Conclusione.** 72 varianti su BTC ed ETH, 2018-26: nessuna strategia supera tutte le condizioni fissate prima. La **migrazione** (comprare quando il prezzo a maggior permanenza sale e il prezzo gli sta sopra) è in utile in 11 varianti su 12:
60.000 → 79.928 $ (+33,2%), calo giornaliero 5,9%, 383 operazioni (43 l'anno), 32% vinte, vincita media +9,1%, perdita media −3,1%, durata media 3 giorni. Dal 2021 però +10%, con 2025 e 2026 in lieve perdita.

| Strategia | Varianti in utile | Variante mostrata, 2018-26 | Calo | Op | Imparata sul solo passato, 2021-26 |
|---|---|---|---|---|---|
| **migrazione** | 11/12 | **79.928** | 5,2% | 383 | 66.074 (calo 5,0%, t +0,91) |
| accettazione | 4/8 | 76.791 | 15,9% | 476 | 55.138 |
| compressione | 2/8 | 71.514 | 11,9% | 473 | 64.121 (calo 11,9%, t +0,52) |
| rientro nella fascia | 2/12 | 66.191 | 28,9% | 1.583 | mai accesa |
| corsa lunga | 0/8 | 55.791 | 11,7% | 140 | mai accesa |
| vuoto | 0/8 | 52.633 | 20,2% | 427 | mai accesa |
| calamita | 0/8 | 45.836 | 33,5% | 2.118 | mai accesa |
| falsa rottura | 0/8 | 32.753 | 58,8% | 2.560 | mai accesa |

Variante mostrata: la migliore a posteriori, tranne migrazione (5 giorni, soglia 1, solo long: scelta dall'apprendimento in 5 anni su 6; la migliore a posteriori, soglia 0, fa 88.026 con calo 8,1% e 632 operazioni). Holm su 9 = 1 per tutte.
`run.py` conta gli anni alla data di uscita (migrazione 68.137); qui l'ultima colonna conta dall'ingresso, perché un'operazione di fine 2020 chiusa nel 2021 vale circa 2.000 $.

**Controlli sulla migrazione (a posteriori)**
- Riscritta da zero: stessi ingressi e stop; differenze solo sul prezzo di chiusura, perché il motore esce un minuto dopo (media 0,01-0,02% a operazione, a sfavore del motore).
- Momenti a caso con le stesse durate: batte 300 serie su 300 sul 2018-26, l'88% sul 2021-26 (non basta).
- Media semplice di 5 giorni al posto del livello: 78.372 contro 80.162. **Il guadagno viene dalla tendenza, il livello Dwell aggiunge poco.**
- Senza modifiche su monete nuove: BNB 65.621, SOL 69.717, XRP 81.569, LTC 58.690.
- Costi doppi 76.673; senza le 5 operazioni migliori 69.296; **obiettivo massimo 15% (tetto dell'utente) 68.754, dal 2021 60.951**: tagliare le corse toglie più di metà del guadagno.
- Rischio 1%: 103.808 con calo 11,5%, oltre il limite del 10%.

Limiti: prezzi spot e finanziamento fisso 0,03% al giorno, non quello vero; livelli finti non lanciati per le altre perché nessuna era ammessa. Excel: `Dwell_strategie_nuove.xlsx` (24.600 formule, 0 errori, 8.160 operazioni).

## La regola dell'utente a ogni tocco (25/12/2026, `ogni_tocco.py`, descrittivo sull'intero periodo)
BTC 2018-26, da sotto short e da sopra long, 600 setup (stop 0,5-3%, obiettivo livello dopo o 1-5%, uscita unica, metà a +1% o stop in pari), rischio 0,5%.
| Livelli del giorno | Setup in utile | Conto mediano | Migliore | Calo |
|---|---|---|---|---|
| ogni tocco | 0/75 | 31.014 | 47.270 | 28% |
| corsa ≥1% in 24 ore | 34/75 | 57.898 | 79.423 | 23% |
| corsa ≥2% | 29/75 | 57.828 | 75.269 | 15% |
| **corsa ≥3%** | **44/75** | **61.280** | **84.457 (Infraday)** | **9%** |

Coi livelli in memoria a ogni tocco 0/75 (mediano 22.718). Prima dei costi il tocco rende +0,01% a operazione, dopo i costi −0,08%; con corsa ≥3% +0,30% e +0,21%. Con memoria, stop 3%, obiettivo 3% e metà a +1% si vince il 76% delle volte e il conto scende a 53.231.
