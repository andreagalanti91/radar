# Range letto dai volumi · RISULTATI (01/01/2027)
Preregistrazione: `PREREG4.md`, commit ed781ba7, esecuzione unica, nessuna deviazione. BTC ed ETH, range a 1h e 4h.

## Operazioni: 0 su 4
| Variante | 2018–2024 | n | placebo | 2025–11/2026 | n | placebo | Come il primo giro, bordi da massimi e minimi |
|---|---|---|---|---|---|---|---|
| A1 rientro semplice | −0,32R | 1.565 | −0,29 | −0,20R | 401 | −0,30 | V1: −0,29 / −0,18 |
| A2 con rottura sui 15 minuti e retest | −0,18R | 854 | −0,12 | −0,35R | 228 | −0,15 | V2: −0,16 / −0,11 |
| A3 = A2 + trend | −0,14R | 326 | −0,09 | −0,29R | 121 | −0,19 | V3: +0,10 / −0,19 |
| A4 = A2 con area più stretta | −0,19R | 525 | −0,16 | −0,55R | 152 | −0,19 | |

Tutte respinte (Holm 1). In sviluppo il lordo è circa zero: non sono solo i costi, manca il vantaggio. I bordi dai volumi non migliorano quelli da massimi e minimi.

## Affermazioni: 2 confermate su 3, nessuna utile per operare
| | 2018–2024 | n | Holm | 2025–11/2026 | n | Giudizio |
|---|---|---|---|---|---|---|
| M1 il prezzo più scambiato attira | 53,9 casi su 100 | 1.433 | 0,029 | 53,3 su 100 | 382 | confermata, effetto piccolo |
| M2 se tiene fuori con volume, prosegue (24 candele) | +0,65% | 814 | 0,027 | +0,13% | 209 | confermata dalla regola, non utile |
| M3 se rientra in fretta, va verso l'interno | −0,51% | 2.655 | 1 | −0,17% | 697 | non confermata: il segno è opposto |

- **M1**: 50 su 100 sarebbe il caso. La metà del range non attira (47,2 e 48,7). In denaro vale +0,11% e +0,05% lordi a operazione, sotto i costi di 0,14% (calcolo fatto dopo l'esito). Nel 2025–26 l'intervallo comprende lo zero.
- **M2**: il guadagno viene dal 2018–2020; dal 2021 la media annua sta fra −0,2% e +0,6%. La mediana è negativa: pochi movimenti grandi fanno la media.
- **M3**: dopo un rientro veloce il prezzo è tornato più spesso con forza verso l'esterno. È l'idea su cui si regge la range deviation. Operare al contrario sarebbe una regola scelta dopo aver visto i numeri: non si fa.

## Controlli
- Ricalcolo con codice separato, dati a 1 minuto e profilo costruito in altro modo, 240 casi per affermazione: M1 92% di esiti uguali; M2 e M3 correlazione 0,999 e 0,998 sui casi ritrovati (220 e 209).
- Il prezzo più scambiato è instabile: in 19 casi su 100 si sposta di oltre lo 0,3% solo cambiando il modo di costruire il profilo. I bordi sono molto più stabili.
- Revisione indipendente da parte di un altro agente: non fatta.

## Limiti
- Volumi spot Binance; lui usa il perpetuo Bybit. I range li trova il nostro motore, non la sua mano.
- Nella prova finale i range non sono vergini. A1 a 4h è appena positiva (+0,06R su 414): taglio guardato dopo, non un risultato.
