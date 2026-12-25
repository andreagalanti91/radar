# Otto strategie nuove sui livelli Dwell (scritto il 25/12/2026, prima dei risultati)
Richiesta: «strategie basate su dwell level, backtesta tutto». Il rimbalzo al livello è già stato provato in ogni forma (lezioni 140, 149, 150, 164, 174, 175, 176, 179). Qui il livello serve ad altro.
Dati: BTC ed ETH, candele da 1 minuto Binance spot, 2018 → 24/12/2026. Livelli del giorno: gli stessi del tool (10 giorni chiusi a mezzanotte UTC). «Tempo al prezzo»: permanenza sui 15 minuti in fasce dello 0,1%.

| | Strategia | Regola | Varianti |
|---|---|---|---|
| 1 | vuoto | fra due livelli vicini c'è uno spazio ≥2,5% o ≥4%: quando una chiusura a 15 minuti vi entra dello 0,3% o 0,6% si va verso l'altro livello; stop 0,5% dietro il livello lasciato; 5 giorni | × con o senza verso dei 20 giorni = 8 |
| 2 | falsa rottura | il prezzo supera un livello dello 0,3% o 0,8% e entro 4 o 12 ore richiude indietro: si va dalla parte opposta; stop oltre l'estremo; obiettivo livello dopo o 2 volte lo stop; 2 giorni | 8 |
| 3 | calamita | livello non toccato da almeno 3 o 7 giorni (memoria 60 giorni), il prezzo gli arriva a 2% o 4% muovendosi verso di lui: si entra verso il livello, che è l'obiettivo; stop metà o uguale alla distanza; 5 giorni | 8 |
| 4 | migrazione | il prezzo dove BTC passa più tempo (5, 10 o 20 giorni) è salito o sceso negli ultimi 5 giorni di almeno 0 o 1 volta la volatilità e il prezzo sta dalla stessa parte: si segue finché dura; stop 2 volte la volatilità | × long/short o solo long = 12 |
| 5 | rientro nella fascia | fascia col 70% centrale del tempo di 1, 5 o 10 giorni: dopo almeno un'ora fuori, 2 chiusure a 15 minuti o a 1 ora dentro → si va al lato opposto; stop 30% della fascia oltre il bordo; 5 giorni | × ogni fascia o solo ≥1,5% = 12 |
| 6 | accettazione | dopo 24 ore dall'altra parte, il prezzo resta 8 o 24 ore oltre un livello: si segue; stop 0,5% dietro il livello; 3 o 10 giorni | × verso dei 20 giorni = 8 |
| 7 | corsa lunga | tocco del livello dopo una corsa di 3 o 7 giorni ≥1,5 o ≥2 volte la volatilità attesa: contro la corsa; stop 1 volta la volatilità; obiettivo livello dopo (≥0,8%) o 1,5 volte lo stop; 10 giorni | 8 |
| 8 | compressione | prezzo fra due livelli distanti ≤2% o ≤3% da 12 o 24 ore: si segue la prima chiusura a 15 minuti fuori dello 0,2%; stop a metà; obiettivo 2 volte l'ampiezza o livello dopo; 3 giorni | 8 |

Costi: 0,07% a mercato per lato (anche all'ingresso ai livelli, prudente), 0,02% sull'obiettivo, 0,03% al giorno sui long. Stop fra 0,4% e 6%. Una posizione alla volta per moneta e strategia.
**Apprendimento** come in `../orari_e_coppie/PREREG.md`: per ogni anno 2021-26 e strategia si usa la variante col t più alto sulle sole operazioni chiuse prima del 1° gennaio (BTC ed ETH insieme); con t < 1 o meno di 30 operazioni la strategia resta ferma. Nona: **insieme**, tutte le attive in un conto.
**Giudizio** 2021-26 fuori campione, conto unico 60.000 $, rischio 0,5%: promossa se in utile, p < 0,05 con Holm su 9, calo ≤10%, almeno 4 anni su 6 in utile, e media sopra il 95% di 60 serie di livelli spostati a caso con la stessa procedura (non per 4 e 5, che non usano i livelli). Poi conferma congelata su BNB, SOL, XRP, LTC (3 su 4).
Si riporta anche tutto il resto: ogni variante sul 2018-26, per moneta. Una promossa va solo sulla carta e dopo il sì dell'utente. Infraday resta com'è.

## Aggiunta 1 (25/12/2026, dopo i primi risultati, prima dei controlli)
Nessuna strategia promossa. La 4 (migrazione) è la sola in utile quasi ovunque (11 varianti su 12): controlli **a posteriori**, che non cambiano il giudizio. Variante sotto esame: 5 giorni, 1 volta la volatilità, solo long, perché è quella scelta dall'apprendimento in 5 anni su 6.
1. Regola riscritta da zero e conto giornaliero con le due posizioni aperte insieme (calo vero).
2. Stessa regola, senza modifiche, su BNB, SOL, XRP, LTC.
3. 300 serie con gli stessi periodi di permanenza spostati a caso nel tempo: dice se conta il momento o solo l'essere long.
4. Prezzo dominante sostituito dalla media semplice dei 5 giorni: dice se il livello Dwell aggiunge qualcosa.
5. Costi doppi; tutte le 12 varianti; rischio 1%.
