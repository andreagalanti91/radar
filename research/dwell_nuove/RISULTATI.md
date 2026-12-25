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
